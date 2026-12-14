"""The camera model is the USB id and the product text (specs/certify.md 3.9, skellyspecs ADR-ABF7): the product text
of a model, the label of a model, the list of known cameras, the local record, the evidence file and a run
(T-CERT-300 to T-CERT-304).

The conftest gives each certify test the product text `null`. These tests give the real `model_product` back, with a
fake firmware text (the seam `catalog.firmware_text`) and made-up private terms. No test opens or lists a real camera.
"""

import hashlib
import importlib
import json
from types import SimpleNamespace

import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.report_rules import assert_valid
from skellycam.tests.certify.test_certify import ABI, CATALOG, OS_KEY, RUN, good, paths, product, run_with

CHECKS_MODULE = "skellycam.core.camera.capture.camera_checks"
REAL_MODEL_PRODUCT = importlib.import_module(CATALOG).model_product  # before the conftest replaces it
TERMS = ("someone", "box-42")  # placeholders, not the names of a machine


def mark(text: str) -> str:
    return "-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:6]


def device(firmware=None, vendor=0x1234, product_id=0x5678, name="Display name", path="fake-path"):
    return SimpleNamespace(name=name, vendor_id=vendor, product_id=product_id, path=path, virtual=False,
                           firmware=firmware)


@pytest.fixture
def catalog(monkeypatch):
    """The catalog with the real product text of a model, from the field `firmware` of each fake device."""
    module = product(CATALOG)
    monkeypatch.setattr(module, "model_product", REAL_MODEL_PRODUCT)
    monkeypatch.setattr(module, "firmware_text", lambda d: d.firmware)
    return module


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
    assert catalog.model_product(device(firmware, vendor=vendor), TERMS) == expected


# ---------------------------------------------------------------------------
# T-CERT-301: the label of a model
# ---------------------------------------------------------------------------

def test_t_cert_301_the_label_of_a_model(catalog):
    """T-CERT-301, 3.1, 3.9 item 2: two cameras of one USB id with two product texts are two models, each with `.0`;
    two units with one text are one model with `.0` and `.1`; a camera with no text and a camera with no USB id
    have no mark. The mark is `-` and the first 6 hex digits of the SHA-256 of the UTF-8 of the text."""
    devices = [device("HD Webcam", path="a"), device("Laptop Camera", path="b"), device("HD Webcam", path="c"),
               device(None, path="d"), device("HD Webcam", vendor=None, product_id=None, path="e")]
    units = catalog.camera_units(devices, "v4l2", TERMS)
    assert [(lab, text) for lab, _, text in units] == [
        (f"cam.v4l2.1234-5678{mark('HD Webcam')}.0", "HD Webcam"),
        (f"cam.v4l2.1234-5678{mark('Laptop Camera')}.0", "Laptop Camera"),
        (f"cam.v4l2.1234-5678{mark('HD Webcam')}.1", "HD Webcam"),
        ("cam.v4l2.1234-5678.0", None),
        ("cam.v4l2.nousb-nousb.0", None)]
    assert [lab for lab, _ in catalog.camera_labels(devices, "v4l2", TERMS)] == [lab for lab, _, _ in units]
    assert catalog.model_of(units[2][0]) == catalog.model_of(units[0][0])
    longest = catalog.label("media-foundation", 0xFFFF, 0xFFFF, 9, "x")
    name = f"{longest}:auto-exposure:holds-rate:{catalog.mode_name(1920, 1080, 29.97)}"
    assert len(name) == 80 and catalog.NAME.match(name)
    assert catalog.NAME.match(f"{catalog.model_of(longest)}:gate:no-hang")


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
    shipped = json.loads(catalog.KNOWN_CAMERAS.read_text(encoding="utf-8"))["cameras"]
    for key in shipped:  # the shipped keys have one of the two forms
        ids, bar, text = key.partition("|")
        assert len(ids) == 9 and ids[4] == ":" and (not bar or (text and text == " ".join(text.split()))), key
    path = tmp_path / "known_cameras.json"
    path.write_text(json.dumps({"format": 1, "cameras": {
        "1234:5678|Laptop Camera": {"name": "Maker A Laptop Camera", "usb3_capable": False},
        "1234:5678": {"name": "Generic Camera", "usb3_capable": False}}}), encoding="utf-8")
    monkeypatch.setattr(catalog, "KNOWN_CAMERAS", path)
    catalog.known_cameras.cache_clear()
    try:
        assert catalog.camera_name(device("Laptop Camera"), TERMS) == "Maker A Laptop Camera"
        assert catalog.camera_name(device("HD Webcam"), TERMS) == "Generic Camera"
        assert catalog.camera_name(device("HD Webcam", product_id=0x5679), TERMS) == "HD Webcam"
        assert catalog.known_entry("1234:5678", None) == {"name": "Generic Camera", "usb3_capable": False}
    finally:
        catalog.known_cameras.cache_clear()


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
    assert checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI)
    assert not checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI, product="HD Webcam")
    for text, item in (("HD Webcam", "pass"), ("Laptop Camera", "fail"), ("HD Webcam", "fail")):
        catalog.write_record(path, [catalog.record_row("1234:5678", "v4l2", OS_KEY, ABI, "quick", item, "2.0.0",
                                                       "2026-12-14", None, {}, product=text)])
    rows = checks.read_rows(path)
    assert [(r.get("product"), r["item"]) for r in rows] == [(None, "pass"), ("Laptop Camera", "fail"),
                                                             ("HD Webcam", "fail")]
    assert "product" not in catalog.record_row("1234:5678", "v4l2", OS_KEY, ABI, "quick", "pass", "2.0.0",
                                               "2026-12-14", None, {})
    assert all(checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI, product=t)
               for t in (None, "HD Webcam", "Laptop Camera"))
    assert not checks.checked(rows, "1234:5678", "v4l2", OS_KEY, ABI, product="Other Camera")

    evidence = [{"device": "1234:5678", "product": "HD Webcam", "backend": "v4l2", "os_key": OS_KEY, "abi": ABI,
                 "state": "verified"},
                {"device": "1234:5678", "backend": "v4l2", "os_key": OS_KEY, "abi": ABI, "state": "known-bad"}]
    assert checks.evidence_state(evidence, "1234:5678", "v4l2", OS_KEY, ABI, product="HD Webcam") == "verified"
    assert checks.evidence_state(evidence, "1234:5678", "v4l2", OS_KEY, ABI) == "known-bad"
    assert checks.evidence_state(evidence, "1234:5678", "v4l2", OS_KEY, ABI, product="Laptop Camera") == "unknown"

    evidence_path = tmp_path / "camera_evidence.json"
    evidence_path.write_text(json.dumps({"schema": 1, "systems": [], "cameras": evidence}), encoding="utf-8")
    found = [SimpleNamespace(backend="v4l2", vendor_id=0x1234, product_id=0x5678, firmware=text)
             for text in ("HD Webcam", "Other Camera", None)]
    marked = checks.mark_devices(found, checks_path=path, evidence_path=evidence_path, os_key=OS_KEY, abi=ABI,
                                 product=lambda d: d.firmware)
    assert [(d.evidence, d.checked) for d in marked] == [("verified", True), ("unknown", False), ("known-bad", True)]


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
        monkeypatch.setattr(catalog, "firmware_text", lambda d: firmware.get(d.path))
        report = run_with(app, tmp_path, devices=devices, private_terms=TERMS)
    assert_valid(report)
    assert report["schema"] == "skellycertify.report/1.13.0-alpha.2"
    assert [(i["device"], i["product"], i["result"]) for i in report["summary"]] == [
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
