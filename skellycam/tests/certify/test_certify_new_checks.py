"""The new checks of format 1.13.0 in the run (specs/certify.md 3.5.11, 3.6.2, 3.6.11, 3.7 [new checks Q2, Q5 to
Q9]): the failure facts of a `fail` row, the `usb-controller` and `codec` items, the JPEG encode rate rows, the
disk rows, `host.os.key`, `host.recording_disk`, the `id` of the report and the log windows.

The fixtures of conftest.py replace the CPU encode rate (an encoder that keeps up), the disk check (a fast SSD) and
the place of each camera (unknown). A test gives other values itself.
"""

import importlib
import sys
import types

import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.report_rules import UUID4, assert_valid
from skellycam.tests.certify.test_certify import by_name, good, labels, run_with

RUN = "skellycam.core.certify.run"
CHECK_ROWS = "skellycam.core.certify.check_rows"
SESSION_HOST = "skellycam.core.certify.session_host"
FACTS = "skellycam.core.certify.facts"
CATALOG = "skellycam.core.certify.catalog"
USB = "skellycam.core.device_detection.usb_connection"


def product(name):
    return importlib.import_module(name)


# ----- the failure facts (3.4, 5.8 rule 9) -----

def test_facts_are_on_a_fail_row_and_on_a_row_with_a_reason():
    """Format 1.13.0-alpha.3 (ADR-9BCA): a `not-run` row with a reason also gets its facts; a row with no reason
    that is not `fail` keeps its `numbers`; a class name as a reason becomes `raised` with the fact `error`."""
    facts = product(FACTS)
    row = dict(name="x", result="not-run", reason="crashed", numbers=dict(exit_code=3))
    assert facts.with_facts(row) == dict(name="x", result="not-run", reason="crashed", facts=dict(exit_code=3))
    row = dict(name="x", result="record-only", reason=None, numbers=dict(stage="open", fps=30))
    assert facts.with_facts(row) == row
    row = dict(name="x", result="not-run", reason="KeyboardInterrupt")
    assert facts.with_facts(row) == dict(name="x", result="not-run", reason="raised",
                                         facts=dict(error="KeyboardInterrupt"))


def test_the_numbers_of_a_failure_move_into_facts():
    """`exit_code`, `failure` (as `error`), `stage`, `call` and `failed_index` move; a native code with the domain
    `hresult` becomes the unsigned `hresult`; a value of another form and each other number stay in `numbers`; a
    fact with no value is not written."""
    facts = product(FACTS)
    row = dict(name="cam.x.0:opens", result="fail", reason="open-failed",
               numbers=dict(exit_code=-11, failure="OSError", stage="start", call="MFCreateSourceReader",
                            failed_index=None, native_code=-2147024891, native_domain="hresult", width=1280,
                            error_text="free text"))
    out = facts.with_facts(row)
    assert out["facts"] == dict(exit_code=-11, error="OSError", stage="start", call="MFCreateSourceReader",
                                hresult=0x80070005)
    assert out["numbers"] == dict(width=1280, error_text="free text")
    errno = facts.with_facts(dict(name="x", result="fail", reason="r", numbers=dict(native_code=16,
                                                                                    native_domain="errno")))
    assert errno["facts"] == dict(errno=16) and "numbers" not in errno
    bad = facts.with_facts(dict(name="x", result="fail", reason="r", numbers=dict(failure="not a word!")))
    assert "facts" not in bad and bad["numbers"] == dict(failure="not a word!")


def test_a_camera_row_gets_the_controller_and_the_hub_depth():
    """3.7 "USB controller": the fact `controller` (a PCI id or an Apple controller name) and `hub_depth`; a value of
    another form is left out; facts that the row already has stay; at most 16 facts."""
    facts, usb = product(FACTS), product(USB)
    row = dict(name="cam.x.0:rate", result="fail", reason="rate-low", facts=dict(stage="ready"))
    assert facts.with_facts(row, usb.UsbPlace("8086:a36d", 2))["facts"] == dict(stage="ready",
                                                                                 controller="8086:a36d", hub_depth=2)
    assert facts.with_facts(row, usb.UsbPlace("AppleT8103USBXHCI", 0))["facts"]["controller"] == "AppleT8103USBXHCI"
    assert facts.with_facts(row, usb.UsbPlace("0000:00:14.0", None))["facts"] == dict(stage="ready")
    many = dict(row, facts={f"k{i}": i for i in range(20)})
    assert "facts" not in facts.with_facts(many)  # unknown keys are not facts of the word list


# ----- the summary items (3.7) -----

def unit(label, base=(1280, 720, 30.0)):
    return product("skellycam.core.certify.session").Unit(label=label, camera_id=label, index=0, base=base,
                                                         module="m", device=None)


def rate_rows(**results):
    return {f"{label}:rate": dict(name=f"{label}:rate", result=result, reason=None) for label, result in
            results.items()}


@pytest.mark.parametrize(("alone", "fps", "result"), [
    (dict(a="pass", b="pass"), dict(a=30.0, b=29.8), "pass"),
    (dict(a="pass", b="pass"), dict(a=30.0, b=21.4), "fail"),  # the controller is the limit
    (dict(a="fail", b="pass"), dict(a=24.0, b=30.0), "partial"),  # a camera cannot hold its rate alone
    (dict(a="pass", b="fail"), dict(a=30.0, b=30.0), "pass"),
])
def test_usb_controller_item_result(alone, fps, result):
    """[new checks Q5]: pass when each camera of the controller held its rate together (99 % of the mode rate),
    fail when each held it alone but not each together, else partial."""
    usb, check_rows = product(USB), product(CHECK_ROWS)
    places = {"a": usb.UsbPlace("8086:a36d", 1), "b": usb.UsbPlace("8086:a36d", 0)}
    items = check_rows._usb_controller_items(rate_rows(**alone), [unit("a"), unit("b")], places, fps)
    assert items == [dict(group="usb-controller", name="USB controller", device="8086:a36d", result=result,
                          capacity=[dict(cameras=2, mode="1280x720@30/MJPG", fps_held=min(fps.values()))])]


def test_usb_controller_items_by_controller_and_mode():
    """One item for each controller; one `capacity` entry for each mode on it; a camera with no controller, no mode
    or no rate in the take gives no item."""
    usb, check_rows = product(USB), product(CHECK_ROWS)
    units = [unit("a"), unit("b", (640, 480, 29.97)), unit("c"), unit("d"), unit("e", None)]
    places = {"a": usb.UsbPlace("8086:a36d", 1), "b": usb.UsbPlace("8086:a36d", 1),
              "c": usb.UsbPlace("AppleT8103USBXHCI", 0), "d": usb.UsbPlace(None, 0), "e": usb.UsbPlace("1022:15b6")}
    fps = dict(a=30.0, b=29.97, c=None, d=30.0, e=30.0)
    items = check_rows._usb_controller_items(rate_rows(a="pass", b="pass", c="pass", d="pass", e="pass"), units,
                                             places, fps)
    assert [(i["device"], i["capacity"]) for i in items] == [
        ("8086:a36d", [dict(cameras=1, mode="1280x720@30/MJPG", fps_held=30.0),
                       dict(cameras=1, mode="640x480@29.97/MJPG", fps_held=30.0)])]


@pytest.mark.parametrize(("results", "item"), [
    (["pass"] * 8, "pass"), (["pass", "fail"] + ["pass"] * 6, "partial"), (["fail"] * 8, "fail"),
    (["not-run"] * 8, None),
])
def test_codec_item_of_the_cpu_encode(results, item):
    """[new checks Q6]: the `codec` item of `libjpeg-turbo` on no device, from the `@30` and `@60` rows: pass when
    each judged row passed, fail when none passed, else partial; no item when no row was judged."""
    catalog, check_rows = product(CATALOG), product(CHECK_ROWS)
    names = [n for case in catalog.JPEG_ENCODE_RATE_CASES for n in catalog.jpeg_encode_rate_names(case)[:2]]
    rows = {name: dict(name=name, result=result, reason=None) for name, result in zip(names, results)}
    expected = [] if item is None else [dict(group="codec", name="JPEG encode", device=None, codec="jpeg",
                                             direction="encode", implementation="libjpeg-turbo", result=item)]
    assert check_rows._codec_items(rows) == expected


# ----- the rows of a run -----

def test_a_quick_run_writes_the_quick_rows_of_the_new_checks(monkeypatch, tmp_path, fake_jpeg_encode_rate):
    """Quick writes the two 1080p `@30` encode rows (the child measures only "30"), `system:recording-space` with
    the kind of the disk, `host.os.key`, `host.recording_disk` with no speed, and a version 4 `id`."""
    with capture_app(monkeypatch, [good()]) as app:
        report = run_with(app, tmp_path)
    assert_valid(report)
    checks = by_name(report)
    encode = [name for name in checks if name.startswith("system:jpeg-encode-rate:")]
    assert encode == ["system:jpeg-encode-rate:YUY2:1920x1080@30", "system:jpeg-encode-rate:NV12:1920x1080@30"]
    assert all(checks[name]["result"] == "pass" for name in encode)
    assert [keys for _, keys in fake_jpeg_encode_rate] == [("30",), ("30",)]
    assert checks["system:recording-space"] == dict(name="system:recording-space", result="record-only",
                                                    reason=None, numbers=dict(volume_kind="ssd"))
    assert report["host"]["recording_disk"] == dict(kind="ssd", write_mib_s=None)
    assert "key" in report["host"]["os"] and UUID4.match(report["id"])
    assert "system:disk" not in checks
    assert [i["group"] for i in report["summary"]] == ["camera", "codec"]


def test_a_full_run_writes_the_disk_row_with_the_load_of_the_cameras(monkeypatch, tmp_path, fake_disk_check):
    """Full writes the three encode rows of each case and `system:disk` after the cameras, with one load for each
    camera whose rate check passed (its base mode and its mean JPEG size); `host.recording_disk` takes the speed."""
    with capture_app(monkeypatch, [good(), good(rate=25.0)]) as app:
        devices = app.factory.device_infos()
        report = run_with(app, tmp_path, level="full")
    assert_valid(report)
    checks = by_name(report)
    catalog = product(CATALOG)
    assert [n for n in checks if n.startswith("system:jpeg-encode-rate:")] == list(catalog.JPEG_ENCODE_RATE)
    assert checks["system:disk"]["result"] == "pass"
    fine, slow = labels(devices)
    assert checks[f"{slow}:rate"]["result"] == "fail"
    (loads,) = fake_disk_check
    assert len(loads) == 1 and loads[0][:3] == (640, 480, 30.0) and loads[0][3] > 0
    assert report["host"]["recording_disk"] == dict(kind="ssd", write_mib_s=380)


def test_a_full_run_with_no_camera_that_held_its_rate_does_not_write(monkeypatch, tmp_path, fake_disk_check):
    """`system:disk` with no load: `not-run` `prior-check-failed`, and no write."""
    with capture_app(monkeypatch, [good(rate=25.0)]) as app:
        report = run_with(app, tmp_path, level="full")
    assert by_name(report)["system:disk"]["reason"] == "prior-check-failed" and fake_disk_check == []


def test_a_full_run_gives_the_usb_controller_item(monkeypatch, tmp_path):
    """3.7 "USB controller": two cameras on one controller in the take of the group give one item with their
    load; a failed camera row names the controller in its facts."""
    usb = product(USB)
    monkeypatch.setattr(usb, "usb_place", lambda path: usb.UsbPlace(controller="8086:a36d", hub_depth=1))
    with capture_app(monkeypatch, [good(), good()]) as app:
        report = run_with(app, tmp_path, level="quick")
    assert_valid(report)
    items = [i for i in report["summary"] if i["group"] == "usb-controller"]
    assert len(items) == 1 and items[0]["device"] == "8086:a36d", report["summary"]
    assert items[0]["capacity"][0]["cameras"] == 2 and items[0]["result"] in ("pass", "fail", "partial")


# ----- the log windows (3.5.11 [new checks Q8, Q9]) -----

class FakeWindow:
    """The interface of skellylogs `LogWindow` that the run uses."""
    written = []

    def __init__(self, scrubber=None, lines=()):
        self.scrubber, self._lines = scrubber, list(lines)

    def lines(self):
        return list(self._lines)

    def extend(self, lines):
        self._lines += list(lines)

    def write(self, data_folder, report_id, package, check):
        FakeWindow.written.append((report_id, package, check, list(self._lines)))
        return None if not self._lines else data_folder / "certify" / "logs" / report_id / package / f"{check}.log"


def test_a_window_for_each_check_that_did_not_pass(monkeypatch, tmp_path):
    """Each `fail` row and each `not-run` row of a fault of the run gets a window: the lines of the session child for
    that check, then the lines of this process. Then the windows of the 5 newest reports stay."""
    session_host = product(SESSION_HOST)
    pruned = []
    FakeWindow.written = []
    monkeypatch.setattr(session_host, "LogWindow", FakeWindow)
    monkeypatch.setattr(session_host, "Scrubber", None)
    monkeypatch.setattr(session_host, "_window", lambda devices: None)
    monkeypatch.setattr(session_host, "prune_windows", lambda folder, protect=(): pruned.append(protect))
    rows = [dict(name="a", result="pass", reason=None), dict(name="b", result="fail", reason="rate-low"),
            dict(name="c", result="not-run", reason="crashed"), dict(name="d", result="not-run",
                                                                       reason="prior-check-failed")]
    paths = session_host.write_windows(FakeWindow(lines=["parent"]), rows, {"b": ["child"]}, tmp_path, "id-1")
    assert [(c, lines) for _, _, c, lines in FakeWindow.written] == [("b", ["child", "parent"]), ("c", ["parent"])]
    assert all(p == "skellycam" for _, p, _, _ in FakeWindow.written) and len(paths) == 2
    assert pruned == [("id-1",)]


def test_no_window_with_an_older_skellylogs(monkeypatch, tmp_path):
    """With a skellylogs that has no `LogWindow`, the run writes no window and raises nothing."""
    session_host = product(SESSION_HOST)
    monkeypatch.setattr(session_host, "LogWindow", None)
    assert session_host._window(()) is None
    assert session_host.write_windows(None, [dict(name="b", result="fail", reason="x")], {}, tmp_path, "id") == []


# ----- host.os.label (3.3 of the format) -----

def windows_host(monkeypatch, os_key):
    """`_host` on a faked Windows: the version, the release and the OS key are fakes; the CPU name read stays."""
    run = product(RUN)
    checks = importlib.import_module("skellycam.core.camera.capture.camera_checks")
    monkeypatch.setattr(run.platform, "system", lambda: "Windows")
    monkeypatch.setattr(run.platform, "release", lambda: "11")
    monkeypatch.setattr(run.platform, "version", lambda: "10.0.26200")
    monkeypatch.setattr(checks, "native_machine", lambda *a, **k: "AMD64")
    monkeypatch.setattr(checks, "current_platform", lambda: "windows-11-x86_64")
    monkeypatch.setattr(checks, "current_os_key", os_key)
    return run._host(None)["os"]


def test_the_windows_label_has_the_feature_release(monkeypatch):
    """Format 3.3: `os.label` is the OS as a person reads it and keeps the feature release (format 3.10), from
    `current_os_key` (certify.md 11.2). A missing helper must not leave the label null in silence."""
    os_info = windows_host(monkeypatch, lambda: "11 26H2")
    assert os_info["label"] == "Windows 11 26H2"
    assert os_info["build"] == 26200


def test_a_failed_registry_read_gives_the_feature_unknown_and_no_raise(monkeypatch):
    """`_host` never raises into the report: through the real `current_os_key`, a registry read that fails gives
    the feature release `unknown` (certify.md 11.2). A fake `winreg` lets the test run on each OS."""
    checks = importlib.import_module("skellycam.core.camera.capture.camera_checks")
    real = checks.current_os_key

    def fail(*args, **kwargs):
        raise OSError("no key")

    monkeypatch.setitem(sys.modules, "winreg", types.SimpleNamespace(HKEY_LOCAL_MACHINE=0, OpenKey=fail,
                                                                     QueryValueEx=fail))
    os_info = windows_host(monkeypatch, real)
    assert os_info["label"] == "Windows 11 unknown" and os_info["build"] == 26200
