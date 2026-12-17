"""The camera model is the USB id and the product text (specs/certify.md 3.9, skellyspecs ADR-ABF7): the product text
of a model, the label of a model, the list of known cameras, the local record, the evidence file and a run
(T-CERT-300 to T-CERT-304, T-CERT-320 to T-CERT-322).

The conftest gives each certify test the product text `null`. These tests give the real `model_product` back, with a
fake firmware text (the seam `identity.firmware_text`) and made-up private terms. No test opens or lists a real camera.
"""

import hashlib
import importlib
import json
import sys
from types import SimpleNamespace

import pytest

from skellycam.core.certify import opencv_block
from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.report_rules import camera_items, assert_valid
from skellycam.tests.certify.test_certify import ABI, CATALOG, IDENTITY, OS_KEY, RUN, good, paths, product, run_with

CHECKS_MODULE = "skellycam.core.camera.capture.camera_checks"
identity = importlib.import_module(IDENTITY)
REAL_MODEL_PRODUCT = identity.model_product  # before the conftest replaces it
TERMS = ("someone", "box-42")  # placeholders, not the names of a machine


def mark(text: str) -> str:
    return "-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:6]


def device(firmware=None, vendor=0x1234, product_id=0x5678, name="Display name", path="fake-path"):
    return SimpleNamespace(name=name, vendor_id=vendor, product_id=product_id, path=path, virtual=False,
                           firmware=firmware)


@pytest.fixture
def catalog(monkeypatch):
    """The catalog, and in `identity` the real product text of a model, from the field `firmware` of each fake device."""
    monkeypatch.setattr(identity, "model_product", REAL_MODEL_PRODUCT)
    monkeypatch.setattr(identity, "firmware_text", lambda d: d.firmware)
    return product(CATALOG)


# ---------------------------------------------------------------------------
# T-CERT-300: the product text of a model
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("firmware", "vendor", "expected"), [
    ("HD Webcam", 0x1234, "HD Webcam"),
    ("HD Webcam SN12AB34CD56", 0x1234, "HD Webcam"),  # 9.4 step 6: the serial number goes
    ("Logitech® C920", 0x1234, "Logitech C920"),
    (None, 0x1234, None),  # the text cannot be read
    ("", 0x1234, None),
    ("HD Webcam", None, None),  # no USB id
    ("iPhone Camera", 0x1234, None),  # rule 2: a personal device
    ("Cam <x>", 0x1234, None),  # refused by step 8
    ("Webcam of someone", 0x1234, None),  # refused by step 10
])
def test_t_cert_300_the_product_text_of_a_model(catalog, firmware, vendor, expected):
    """T-CERT-300, 3.9 item 1: the firmware text after the filter of 9.4; `null` with no USB id, for an Apple word,
    for a text that cannot be read and for a refused text."""
    assert identity.model_product(device(firmware, vendor=vendor), TERMS) == expected


# ---------------------------------------------------------------------------
# T-CERT-301: the label of a model
# ---------------------------------------------------------------------------

def test_t_cert_301_the_label_of_a_model(catalog):
    """T-CERT-301, 3.1, 3.9 item 2: two cameras of one USB id with two product texts are two models, each with `.0`;
    two units with one text are one model with `.0` and `.1`; a camera with no text and a camera with no USB id
    have no mark. The mark is `-` and the first 6 hex digits of the SHA-256 of the UTF-8 of the text."""
    devices = [device("HD Webcam", path="a"), device("Laptop Camera", path="b"), device("HD Webcam", path="c"),
               device(None, path="d"), device("HD Webcam", vendor=None, product_id=None, path="e")]
    units = identity.camera_units(devices, "v4l2", TERMS)
    assert [(lab, text) for lab, _, text in units] == [
        (f"cam.v4l2.1234-5678{mark('HD Webcam')}.0", "HD Webcam"),
        (f"cam.v4l2.1234-5678{mark('Laptop Camera')}.0", "Laptop Camera"),
        (f"cam.v4l2.1234-5678{mark('HD Webcam')}.1", "HD Webcam"),
        ("cam.v4l2.1234-5678.0", None),
        ("cam.v4l2.nousb-nousb.0", None)]
    assert identity.model_of(units[2][0]) == identity.model_of(units[0][0])
    longest = identity.label("media-foundation", 0xFFFF, 0xFFFF, 9, "x")
    name = f"{longest}:auto-exposure:holds-rate:{catalog.mode_name(1920, 1080, 29.97)}"
    assert len(name) == 80 and catalog.NAME.match(name)
    assert catalog.NAME.match(f"{identity.model_of(longest)}:gate:no-hang")


def test_t_cert_301_the_opencv_block_keeps_one_unit_for_each_model(catalog):
    """T-CERT-301, 10.8, 3.9 item 2: the block keeps the first unit of each model, so two cameras of one USB id with
    two product texts both stay; a second unit with the same text goes."""
    devices = [device("HD Webcam", path="a"), device("Laptop Camera", path="b"), device("HD Webcam", path="c")]
    units = catalog.opencv_units(devices, TERMS)
    assert [(u["label"], u["product"]) for u in units] == [
        (f"cam.opencv.1234-5678{mark('HD Webcam')}.0", "HD Webcam"),
        (f"cam.opencv.1234-5678{mark('Laptop Camera')}.0", "Laptop Camera")]


# ---------------------------------------------------------------------------
# T-CERT-302: the list of known cameras
# ---------------------------------------------------------------------------

def test_t_cert_302_the_known_list_by_usb_id_and_product_text(catalog, monkeypatch, tmp_path):
    """T-CERT-302, 9.4 rule 1, 3.9 item 3: an entry of the USB id and the product text comes before the entry of the
    USB id alone; a camera with another text gets the entry of the USB id; with no such entry, the filtered text."""
    shipped = json.loads(identity.KNOWN_CAMERAS.read_text(encoding="utf-8"))["cameras"]
    for key in shipped:  # the shipped keys have one of the two forms
        ids, bar, text = key.partition("|")
        assert len(ids) == 9 and ids[4] == ":" and (not bar or (text and text == " ".join(text.split()))), key
    path = tmp_path / "known_cameras.json"
    path.write_text(json.dumps({"format": 1, "cameras": {
        "1234:5678|Laptop Camera": {"name": "Maker A Laptop Camera", "usb3_capable": False},
        "1234:5678": {"name": "Generic Camera", "usb3_capable": False}}}), encoding="utf-8")
    monkeypatch.setattr(identity, "KNOWN_CAMERAS", path)
    identity.known_cameras.cache_clear()
    try:
        assert identity.camera_name(device("Laptop Camera"), TERMS) == "Maker A Laptop Camera"
        assert identity.camera_name(device("HD Webcam"), TERMS) == "Generic Camera"
        assert identity.camera_name(device("HD Webcam", product_id=0x5679), TERMS) == "HD Webcam"
        assert identity.known_entry("1234:5678", None) == {"name": "Generic Camera", "usb3_capable": False}
    finally:
        identity.known_cameras.cache_clear()


# ---------------------------------------------------------------------------
# T-CERT-303: the local record and the evidence file
# ---------------------------------------------------------------------------

def test_t_cert_303_the_record_and_the_evidence_by_product_text(catalog, tmp_path):
    """T-CERT-303, 2.5, 11.2, 3.9 items 4 and 5: the record key holds the product text; a row with no `product` (from
    before 3.9) has the product `null`, so it marks only a model with no text; the writer replaces only the row of
    the same text; the evidence file and `mark_devices` match the text too."""
    checks = product(CHECKS_MODULE)
    path = tmp_path / "camera_checks.json"
    old = dict(device="1234:5678", backend="v4l2", os_key=OS_KEY, abi=ABI, level="quick", item="pass",
               skellycam="2.0.0", date="2026-11-21")
    path.write_text(json.dumps({"format": 1, "rows": [old]}), encoding="utf-8")
    rows = checks.read_rows(path)
    assert checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI, platform_key=None)
    assert not checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI, platform_key=None, product="HD Webcam")
    for text, item in (("HD Webcam", "pass"), ("Laptop Camera", "fail"), ("HD Webcam", "fail")):
        checks.write_record(path, [checks.record_row("1234:5678", "v4l2", OS_KEY, ABI, "quick", item, "2.0.0",
                                                       "2026-12-14", None, {}, product=text)])
    rows = checks.read_rows(path)
    assert [(r.get("product"), r["item"]) for r in rows] == [(None, "pass"), ("Laptop Camera", "fail"),
                                                             ("HD Webcam", "fail")]
    assert "product" not in checks.record_row("1234:5678", "v4l2", OS_KEY, ABI, "quick", "pass", "2.0.0",
                                               "2026-12-14", None, {})
    assert all(checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI, platform_key=None, product=t)
               for t in (None, "HD Webcam", "Laptop Camera"))
    assert not checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI, platform_key=None, product="Other Camera")

    evidence = [{"device": "1234:5678", "product": "HD Webcam", "backend": "v4l2", "os_key": OS_KEY, "abi": ABI,
                 "state": "verified"},
                {"device": "1234:5678", "backend": "v4l2", "os_key": OS_KEY, "abi": ABI, "state": "verified"}]
    assert checks.evidence_state(evidence, "1234:5678", "v4l2", OS_KEY, ABI, product="HD Webcam") == "verified"
    assert checks.evidence_state(evidence, "1234:5678", "v4l2", OS_KEY, ABI) == "verified"
    assert checks.evidence_state(evidence, "1234:5678", "v4l2", OS_KEY, ABI, product="Laptop Camera") == "unknown"

    evidence_path = tmp_path / "camera_evidence.json"
    evidence_path.write_text(json.dumps({"schema": 1, "systems": [], "cameras": evidence}), encoding="utf-8")
    found = [SimpleNamespace(backend="v4l2", vendor_id=0x1234, product_id=0x5678, firmware=text)
             for text in ("HD Webcam", "Other Camera", None)]
    marked = checks.mark_devices(found, checks_path=path, evidence_path=evidence_path, os_key=OS_KEY, abi=ABI,
                                 product=lambda d: d.firmware)
    assert [(d.evidence, d.checked) for d in marked] == [("verified", True), ("unknown", False), ("verified", True)]


# ---------------------------------------------------------------------------
# T-CERT-304: a run and its plan
# ---------------------------------------------------------------------------

def test_t_cert_304_a_run_gives_one_item_for_each_usb_id_and_product_text(catalog, monkeypatch, tmp_path):
    """T-CERT-304, 3.4, 3.9 items 2, 4 and 6: three good fakes of one USB id, two with one firmware text and one
    with another. The report obeys format 1.13.0: two `camera` items with `device` and `product`; the record has one
    row for each; the plan gives `product` in `details.cameras` and shows both models as checked."""
    texts = ["HD Webcam", "HD Webcam", "Laptop Camera"]
    with capture_app(monkeypatch, [good(), good(), good()]) as app:
        devices = [d.model_copy(update=dict(product_id=0)) for d in app.factory.device_infos()]
        firmware = {d.path: text for d, text in zip(devices, texts)}
        monkeypatch.setattr(identity, "firmware_text", lambda d: firmware.get(d.path))
        report = run_with(app, tmp_path, devices=devices, private_terms=TERMS)
    assert_valid(report)
    assert report["schema"] == "skellycertify.report/1.13.0-alpha.3"
    assert [(i["device"], i["product"], i["result"]) for i in camera_items(report)] == [
        ("feed:0000", "HD Webcam", "pass"), ("feed:0000", "Laptop Camera", "pass")]
    names = {c["name"] for c in report["checks"]}
    backend = catalog.system_backend()
    assert f"cam.{backend}.feed-0000{mark('HD Webcam')}:units" in names
    assert f"cam.{backend}.feed-0000{mark('Laptop Camera')}:units" in names
    record = json.loads((tmp_path / "camera_checks.json").read_text(encoding="utf-8"))["rows"]
    assert sorted((r["device"], r["product"]) for r in record) == [("feed:0000", "HD Webcam"),
                                                                   ("feed:0000", "Laptop Camera")]
    plan = product(RUN).plan("quick", devices=devices, private_terms=TERMS,
                             **{k: v for k, v in paths(tmp_path).items() if k != "recording_folder"})
    assert [(c["product"], c["checked"]) for c in plan["details"]["cameras"]] == [
        ("HD Webcam", True), ("HD Webcam", True), ("Laptop Camera", True)]
    assert plan["details"]["unchecked"] == []


# ---------------------------------------------------------------------------
# T-CERT-320: the detection of the server gives the product text to the record
# ---------------------------------------------------------------------------

def test_t_cert_320_the_detection_marks_a_model_by_its_product_text(catalog, monkeypatch, tmp_path):
    """T-CERT-320, 3.9 items 1 and 4: `detect_available_cameras` on Windows (a stand-in for the Media Foundation
    list, so the test runs on each OS) gives `mark_devices` the product text of each camera, filtered with the terms
    of the machine: of two cameras of one USB id, only the one with the text of the record row is checked; a text
    with a private term is `null`, so the row with no `product` marks it."""
    import skellycam.core.device_detection.detect_cameras_devices as detection
    import skellycam.system.default_paths as default_paths

    checks = product(CHECKS_MODULE)
    firmware = {"a": "HD Webcam", "b": "Laptop Camera", "c": "Webcam of someone"}
    found = [detection.CameraDeviceInfo(index=i, name="Display name", path=path, vendor_id=0x1234,
                                        product_id=usb_product, backend="media-foundation")
             for i, (path, usb_product) in enumerate((("a", 0x5678), ("b", 0x5678), ("c", 0x5679)))]
    monkeypatch.setattr(identity, "firmware_text", lambda d: firmware[d.path])
    monkeypatch.setitem(sys.modules, "skellycam.core.camera.capture.media_foundation.detect",
                        SimpleNamespace(detect_media_foundation_cameras=lambda **_: found))
    monkeypatch.setattr(detection, "platform", SimpleNamespace(system=lambda: "Windows"))
    monkeypatch.setattr(default_paths, "get_default_skellycam_base_folder_path", lambda: str(tmp_path))
    monkeypatch.setattr(identity, "machine_terms", lambda: TERMS)
    checks.write_record(tmp_path / "camera_checks.json", [
        checks.record_row(usb_id, "media-foundation", checks.current_os_key(), checks.current_abi(), "quick", "pass",
                           "2.0.0", "2026-12-14", None, {}, product=text)
        for usb_id, text in (("1234:5678", "HD Webcam"), ("1234:5679", None))])
    assert [d.checked for d in detection.detect_available_cameras(modes=False)] == [True, False, True]


# ---------------------------------------------------------------------------
# T-CERT-321: the skip of the OpenCV block compares the USB id alone
# ---------------------------------------------------------------------------

def test_t_cert_321_a_wedged_camera_skips_its_usb_id_with_each_product_text(catalog):
    """T-CERT-321, 2.3, 3.9 item 6: after a wedge, an OpenCV camera with no sure match is skipped when it has the USB
    id of the wedged camera, also with another product text or with none. A healthy camera of the session and
    another USB id are not skipped."""
    wedged, healthy, other, unread, other_id = (
        device("HD Webcam", path="a"), device("Laptop Camera", path="b"), device("Laptop Camera", path="c"),
        device(None, path="d"), device("HD Webcam", product_id=0x5679, path="e"))
    for d in (wedged, healthy, other, unread, other_id):
        d.camera_id = d.path
    native = [SimpleNamespace(label=lab, camera_id=d.camera_id, device=d)
              for lab, d, _ in identity.camera_units([wedged, healthy], "v4l2", TERMS)]
    skip = opencv_block.opencv_skip(native, {native[0].label: "camera-wedged"})
    assert [skip(d) for d in (wedged, healthy, other, unread, other_id)] == [True, False, True, True, False]


# ---------------------------------------------------------------------------
# T-CERT-322: a known-bad evidence row of a USB id
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("rows", "expected"), [
    # (product, state) of each row in file order; the state of "HD Webcam", of "Laptop Camera" and of no text
    ([(None, "known-bad")], ("known-bad", "known-bad", "known-bad")),
    ([("HD Webcam", "verified"), (None, "known-bad")], ("known-bad", "known-bad", "known-bad")),
    ([(None, "known-bad"), ("HD Webcam", "verified")], ("known-bad", "known-bad", "known-bad")),
    ([(None, "verified")], ("unknown", "unknown", "verified")),
    ([("HD Webcam", "known-bad"), (None, "verified")], ("known-bad", "unknown", "verified")),
    ([(None, "known-bad"), (None, "verified")], ("unknown", "unknown", "verified")),  # 2.5: the newer row of one key
])
def test_t_cert_322_a_known_bad_row_with_no_product_covers_the_usb_id(catalog, tmp_path, rows, expected):
    """T-CERT-322, 11.2 [U Q1552]: a `known-bad` row with no `product` applies to each camera of the USB id, also when
    an exact row says `verified`; a `verified` row applies only to the exact model; another USB id, backend, OS key
    or ABI is `unknown`. A row of the local record with no `product` never marks a model with a text."""
    checks = product(CHECKS_MODULE)
    evidence = [dict(device="1234:5678", backend="v4l2", os_key=OS_KEY, abi=ABI, state=state,
                     **({"product": text} if text else {})) for text, state in rows]
    texts = ("HD Webcam", "Laptop Camera", None)
    assert tuple(checks.evidence_state(evidence, "1234:5678", "v4l2", OS_KEY, ABI, product=t) for t in texts) == expected
    for key in (("1234:5679", "v4l2", OS_KEY, ABI), ("1234:5678", "avfoundation", OS_KEY, ABI),
                ("1234:5678", "v4l2", "other", ABI), ("1234:5678", "v4l2", OS_KEY, "ilp32")):
        assert {checks.evidence_state(evidence, *key, product=t) for t in texts} == {"unknown"}
    (tmp_path / "evidence.json").write_text(json.dumps({"schema": 1, "systems": [], "cameras": evidence}),
                                            encoding="utf-8")
    (tmp_path / "checks.json").write_text(json.dumps({"format": 1, "rows": [
        dict(device="1234:5678", backend="v4l2", os_key=OS_KEY, abi=ABI, level="full", item="fail", state="known-bad",
             gate={"opens": "pass"}, controls={"exposure": {"v4l2": "works"}})]}), encoding="utf-8")
    found = [SimpleNamespace(backend="v4l2", vendor_id=0x1234, product_id=0x5678, firmware=t) for t in texts]
    checks.mark_devices(found, checks_path=tmp_path / "checks.json", evidence_path=tmp_path / "evidence.json",
                        os_key=OS_KEY, abi=ABI, product=lambda d: d.firmware)
    assert [(d.evidence, d.checked) for d in found] == list(zip(expected, (False, False, True)))
    local = checks.read_rows(tmp_path / "checks.json")
    assert not checks.local_pass(local, "1234:5678", "v4l2", OS_KEY, ABI, product="HD Webcam")
    assert checks.control_routes(local, "1234:5678", "v4l2", OS_KEY, ABI, product="HD Webcam") == {}
