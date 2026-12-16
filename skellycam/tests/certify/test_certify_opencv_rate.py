"""T-CERT-154 to T-CERT-162: the block of the OpenCV source of specs/certify.md 10.8 (Q1065 to Q1076, ADR-V54P,
ADR-G770). Each test uses pull fakes (`PullFakeSource`) on the virtual clock in a thread of the test process, or a
picklable fake in a probe child; the backend is patched, so each test runs on the three systems. No test enumerates
or opens a real camera: each run gives the seam `opencv` with its own devices and factory. The seam does not
request the block: a test that wants the block passes `opencv_checks=True` (Q1224, ADR-V87Y)."""

import threading
import time
from types import SimpleNamespace

import cv2
import psutil
import pytest

from skellycam.core.certify import opencv_block, phase_g, session_host
from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.fake_source import FakeScript, FakeSourceFactory, PullFakeSource, VirtualClock
from skellycam.tests.certify.report_rules import assert_valid, camera_items
from skellycam.tests.certify.test_certify import CATALOG, IDENTITY, RUN, by_name, good, paths, product, run_with

RATE = "skellycam.core.certify.opencv_rate"
MODE = ((1280, 720, 30, 1, "MJPG"),)
VALUES = tuple(range(-12, -4))
LINUX_UNITS = (2, 5, 10, 20, 39, 78, 156, 313)
ROWS = ("opencv-rate:auto", "opencv-rate:sweep", "opencv-rate:chosen", "opencv-controls")  # Q1082


def key(value):
    return f"m{-value}"


@pytest.fixture
def backend(monkeypatch):
    identity = product(IDENTITY)

    def set_backend(name):
        monkeypatch.setattr(identity, "system_backend", lambda: name)
    set_backend("v4l2")
    return set_backend


def script(rates=(), brightness=(), **changes):
    """A pull fake at 1280x720@30 in its own auto exposure (-7, auto) with a rate and a brightness for each set
    value (keys in the unit of the backend)."""
    values = dict(modes=MODE, controls=(("exposure", True, True, -7), ("gain", True, False, 0)),
                  rate_by_exposure=tuple(rates), brightness=tuple(brightness), exposure_range=(-13, 400))
    values.update(changes)
    return FakeScript(**values)


def kiyo_like(units=VALUES):
    """The Kiyo Pro of cap 10.5 at 30 fps: 29.9 at -7, 28.7 at -6, 23.1 at -5; the image at -5 is nearest to 127.5,
    so the choice of 1.3c is one step darker: -6."""
    rates = dict(zip(units, (30, 30, 30, 30, 30, 29.9, 28.7, 23.1)))
    gray = dict(zip(units, (20, 30, 45, 60, 75, 90, 100, 128)))
    return script(tuple(rates.items()), tuple(gray.items()))


def c922_like(units=VALUES):
    return script(tuple((u, 30) for u in units), tuple(zip(units, (20, 30, 45, 60, 75, 90, 100, 128))))


def fakes(*scripts, source_class=PullFakeSource, clock=True):
    return FakeSourceFactory(list(scripts), clock=VirtualClock() if clock else None, source_class=source_class)


def devices_of(factory, *ids):
    """The detection result of the fakes, with (vendor, product, name) for each camera where given."""
    out = []
    for device, change in zip(factory.device_infos(), ids + (None,) * len(factory.scripts)):
        if change is not None:
            vendor, product_id, name = change
            device = device.model_copy(update=dict(vendor_id=vendor, product_id=product_id, name=name,
                                                          virtual="virtual" in name.lower()))
        out.append(device)
    return out


def block(level, tmp_path, factory, devices, **options):
    (tmp_path / "recordings").mkdir(exist_ok=True)
    seam = dict(devices=devices, factory=factory, thread=True)
    seam.update(options.pop("seam", {}))
    options.setdefault("opencv_checks", True)  # Q1224: the block runs only on request
    return product(RUN).run(level, devices=[], opencv=seam, **paths(tmp_path), **options)


def opencv_label(device, n=0):
    ids = "nousb-nousb" if device.vendor_id is None else f"{device.vendor_id:04x}-{device.product_id:04x}"
    return f"cam.opencv.{ids}.{n}"


def collect(source, request, kind="rate", backend="media-foundation"):
    events = []
    product(RATE).measure(source, request, kind, backend, events.append, source.clock.now_ns)
    return events


def rows_of(events):
    return {event[1]: event for event in events if event[0] == "row"}


def request():
    from skellycam.core.camera.capture.source import CaptureRequest
    return CaptureRequest(camera_id="0", width=1280, height=720, framerate=30.0, capture_fourcc="MJPG")


def one_source(fake_script, source_class=PullFakeSource):
    factory = fakes(fake_script, source_class=source_class)
    from skellycam.core.camera.config.camera_config import CameraConfig
    return factory(CameraConfig(camera_id=factory.camera_ids[0], camera_index=0)), factory


# ---------------------------------------------------------------------------
# T-CERT-154: the plan
# ---------------------------------------------------------------------------

def plan_devices():
    factory = fakes(*(c922_like() for _ in range(6)))
    devices = devices_of(factory, (0x1532, 0x0E05, "Razer Kiyo Pro"), (0xFEED, 0, "Cam X"), (0xFEED, 0, "Cam X"),
                         (None, None, "USB Camera"), (0xFEED, 7, "Virtual camera"), (None, None, "Alex's iPhone Camera"))
    return factory, devices


def expected_names():
    kiyo, x0, nousb, phone = ("cam.opencv.1532-0e05.0", "cam.opencv.feed-0000.0", "cam.opencv.nousb-nousb.0",
                              "cam.opencv.nousb-nousb.1")
    return (["opencv:detect"] + [f"{x0}:{r}" for r in ROWS] + [f"{nousb}:{r}" for r in ROWS]
            + [f"{phone}:opencv-controls"] + [f"{kiyo}:{r}" for r in ROWS])


@pytest.mark.parametrize("system", ["v4l2", "avfoundation"])
def test_t_cert_154_the_full_plan_on_linux_and_macos(tmp_path, backend, system):
    """T-CERT-154: full on Linux and macOS lists `opencv:detect`, the three rows of each first unit of a model and of
    the camera with no USB ids, one `opencv-controls` row for the iPhone, the Kiyo Pro last; no row for the virtual
    camera and the second unit; `total` counts them; 40 s more for each camera; no source is created."""
    backend(system)
    factory, devices = plan_devices()
    plan = product(RUN).plan("full", devices=[], opencv=dict(devices=devices, factory=factory),
                             checks_path=tmp_path / "camera_checks.json", opencv_checks=True)
    names = [n for n in plan["details"]["checks"] if n.startswith(("opencv:", "cam.opencv."))]
    assert names == expected_names(), names
    assert plan["total"] == len(plan["details"]["checks"])
    base = product(CATALOG).seconds_estimate("full", 0, 0)
    assert plan["seconds_estimate"] == base + 40 * 4
    assert not factory.sources
    quick = product(RUN).plan("quick", devices=[], opencv=dict(devices=devices, factory=factory),
                              checks_path=tmp_path / "camera_checks.json", opencv_checks=True)
    assert not [n for n in quick["details"]["checks"] if "opencv" in n]


@pytest.mark.parametrize("setting", [None, "media_foundation", "opencv"])
def test_t_cert_154_windows_runs_the_block_on_request_with_each_setting(monkeypatch, tmp_path, backend, setting):
    """T-CERT-154, Q1224 (changes Q1073): on Windows the full plan with `opencv_checks=True` has the block with each
    value of `SKELLYCAM_WINDOWS_CAPTURE`. T-CERT-220 has the plan with no request."""
    backend("media-foundation")
    if setting is None:
        monkeypatch.delenv("SKELLYCAM_WINDOWS_CAPTURE", raising=False)
    else:
        monkeypatch.setenv("SKELLYCAM_WINDOWS_CAPTURE", setting)
    factory, devices = plan_devices()
    plan = product(RUN).plan("full", devices=[], opencv=dict(devices=devices, factory=factory),
                             checks_path=tmp_path / "camera_checks.json", opencv_checks=True)
    names = [n for n in plan["details"]["checks"] if n.startswith(("opencv:", "cam.opencv."))]
    assert names == expected_names(), names


def test_t_cert_154_a_test_with_devices_and_no_seam_has_no_block(tmp_path, backend):
    """G770 item 9: a plan or a run of a test that gives `devices` and no `opencv` has no block, so no test
    enumerates a real camera, also with `opencv_checks=True`."""
    plan = product(RUN).plan("full", devices=[], checks_path=tmp_path / "camera_checks.json", opencv_checks=True)
    assert not [n for n in plan["details"]["checks"] if "opencv" in n]


# ---------------------------------------------------------------------------
# T-CERT-155: the measure of one camera alone
# ---------------------------------------------------------------------------

def test_t_cert_155_the_rates_and_the_brightness():
    """T-CERT-155: each rate is within 0.1 fps of the fake; the brightness is that of the 10th frame after the set;
    the auto window is the camera's own auto exposure."""
    source, _ = one_source(kiyo_like())
    rows = rows_of(collect(source, request()))
    auto = rows["opencv-rate:auto"]
    assert auto[2] == "pass" and abs(auto[4]["measured_fps"] - 29.9) < 0.1, auto  # its own state: -7, 29.9 fps
    assert abs(auto[4]["startup_fps"] - 29.9) < 0.1, auto
    sweep = rows["opencv-rate:sweep"][4]
    for value, rate in zip(VALUES, (30, 30, 30, 30, 30, 29.9, 28.7, 23.1)):
        assert abs(sweep[f"fps_at_{key(value)}"] - rate) < 0.1, (value, sweep)
    assert sweep["brightness_at_m5"] == 128.0 and sweep["brightness_at_m6"] == 100.0, sweep


def test_t_cert_155_the_frames_before_the_set_do_not_count():
    """T-CERT-155: a camera at 10 fps at -12 and 30 fps at -11: the window of -11 holds no frame of -12."""
    rates = ((-12, 10.0),) + tuple((v, 30.0) for v in VALUES[1:])
    source, _ = one_source(script(rates))
    sweep = rows_of(collect(source, request()))["opencv-rate:sweep"][4]
    assert abs(sweep["fps_at_m12"] - 10.0) < 0.1 and abs(sweep["fps_at_m11"] - 30.0) < 0.1, sweep
    # a driver queue that still holds 40 frames of before the set (dark, 10 fps) when the probe reads again
    backlog = Backlog(set_ns=10**9, old=40)
    numbers, _ = product(RATE).read_window(backlog, backlog.set_ns, 15, 105, 10, lambda: False)
    assert numbers["brightness"] == 200.0 and abs(numbers["fps"] - 30.0) < 0.1, numbers


class Backlog:
    """A source whose first reads give `old` frames that arrived before `set_ns` (10 fps, black), then new frames
    at 30 fps (brightness 200)."""

    def __init__(self, set_ns, old):
        import numpy as np
        from skellycam.core.camera.capture.source import CapturedFrame
        self.set_ns, self.old, self.n = set_ns, old, 0
        self.frame, self.dark, self.light = CapturedFrame, np.zeros((4, 4, 3), np.uint8), np.full((4, 4, 3), 200, np.uint8)

    def read_frame(self, timeout_s):
        k, self.n = self.n, self.n + 1
        old = k < self.old
        arrival = self.set_ns - (self.old - k) * 100_000_000 if old else self.set_ns + (k - self.old + 1) * 33_333_333
        return self.frame(payload=self.dark if old else self.light, format="BGR", arrival_ns=arrival, sample_ns=0,
                          delivered_len=0, driver_error=False, source_frame_number=k, discontinuity=False)


def test_t_cert_155_the_value_of_each_os():
    """T-CERT-155: Linux sets `floor(2^v x 10000 + 0.5)` (ux A-18); Windows and macOS set v."""
    rate = product(RATE)
    assert [rate.exposure_value(v, "v4l2") for v in VALUES] == list(LINUX_UNITS)
    assert [rate.exposure_value(v, "media-foundation") for v in VALUES] == list(VALUES)
    assert [rate.exposure_value(v, "avfoundation") for v in VALUES] == list(VALUES)


class FakeCapture:
    """The `cv2.VideoCapture` of a fake source: properties that a test sets; each set is logged."""

    def __init__(self, props, refuse=(), sticky=()):
        self.props, self.refuse, self.sticky, self.sets = dict(props), set(refuse), set(sticky), []
        self.changed = set()

    def get(self, prop):
        return self.props.get(prop, -1)

    def set(self, prop, value):
        self.sets.append((prop, value))
        if prop in self.refuse or prop not in self.props:
            return False
        if prop in self.sticky and prop in self.changed:
            return True  # the change does not go back
        self.changed.add(prop)
        self.props[prop] = value
        return True


def test_t_cert_155_linux_sets_the_manual_value_on_the_capture():
    """T-CERT-155, Q1068: on Linux and macOS the probe sets `CAP_PROP_AUTO_EXPOSURE` 1, then `CAP_PROP_EXPOSURE`,
    on the capture of the source under its lock; the read-back decides."""
    source = PullFakeSource(script())
    source._capture = FakeCapture({cv2.CAP_PROP_AUTO_EXPOSURE: 3, cv2.CAP_PROP_EXPOSURE: 0})
    set_manual, _ = product(RATE).exposure_calls(source, "v4l2")
    assert set_manual(78) == (True, 78)
    assert source._capture.sets == [(cv2.CAP_PROP_AUTO_EXPOSURE, 1), (cv2.CAP_PROP_EXPOSURE, 78.0)]
    source._capture.refuse.add(cv2.CAP_PROP_EXPOSURE)
    assert set_manual(156)[0] is False


# ---------------------------------------------------------------------------
# T-CERT-156: full runs on Linux
# ---------------------------------------------------------------------------

def test_t_cert_156_a_kiyo_pro_like_camera_and_a_c922_like_camera(tmp_path, backend):
    """T-CERT-156: the Kiyo Pro: `auto` `pass`, the sweep with each key, `chosen` `fail` `rate-low` at -6 with
    about 28.7 fps; the C922: `chosen` `pass`. No `module`, no summary item, no gate, no record row."""
    factory = fakes(kiyo_like(LINUX_UNITS), c922_like(LINUX_UNITS))
    devices = devices_of(factory, (0xFEED, 1, "Kiyo like"), (0xFEED, 2, "C922 like"))
    report = block("full", tmp_path, factory, devices)
    assert_valid(report)
    checks = by_name(report)
    kiyo, c922 = opencv_label(devices[0]), opencv_label(devices[1])
    assert checks[f"{kiyo}:opencv-rate:auto"]["result"] == "pass"
    sweep = checks[f"{kiyo}:opencv-rate:sweep"]
    assert sweep["result"] == "record-only" and sweep["numbers"]["values_set"] == 8
    for value, unit in zip(VALUES, LINUX_UNITS):
        assert {f"fps_at_{key(value)}", f"brightness_at_{key(value)}"} <= set(sweep["numbers"])
        assert sweep["numbers"][f"readback_at_{key(value)}"] == unit
    chosen = checks[f"{kiyo}:opencv-rate:chosen"]
    assert (chosen["result"], chosen["reason"], chosen["numbers"]["chosen"]) == ("fail", "rate-low", -6), chosen
    assert abs(chosen["numbers"]["measured_fps"] - 28.7) < 0.1
    assert checks[f"{c922}:opencv-rate:chosen"]["result"] == "pass"
    block_rows = [c for c in report["checks"] if c["name"].startswith(("opencv:", "cam.opencv."))]
    assert block_rows and not [c for c in block_rows if "module" in c]
    assert not camera_items(report) and not [c for c in report["checks"] if ":gate" in c["name"]]
    assert not (tmp_path / "camera_checks.json").exists()
    details = report["details"]["opencv"]
    assert [c["label"] for c in details["cameras"]] == [kiyo, c922]
    assert details["exposure_unit"] == "100us" and details["limits"]["rate_tolerance"] == 0.03
    assert checks["opencv:detect"]["numbers"] == {"cameras": 2, "virtual": 0}


# ---------------------------------------------------------------------------
# T-CERT-157: a camera that refuses the manual sets
# ---------------------------------------------------------------------------

def test_t_cert_157_each_set_refused(tmp_path, backend):
    """T-CERT-157: no value set: no `fps_at_*`, `values_set` 0, `chosen` `not-run` `no-manual-exposure`; `auto` is
    still judged."""
    backend("avfoundation")
    factory = fakes(script(exposure_range=(0, 1)))
    devices = devices_of(factory, (0xFEED, 1, "Mac camera"))
    report = block("full", tmp_path, factory, devices)
    checks = by_name(report)
    label = opencv_label(devices[0])
    sweep = checks[f"{label}:opencv-rate:sweep"]["numbers"]
    assert sweep["values_set"] == 0 and not [k for k in sweep if k.startswith("fps_at_")], sweep
    chosen = checks[f"{label}:opencv-rate:chosen"]
    assert (chosen["result"], chosen["reason"]) == ("not-run", "no-manual-exposure")
    assert checks[f"{label}:opencv-rate:auto"]["result"] == "pass"


def test_t_cert_157_a_value_that_reads_back_another_value(tmp_path, backend):
    """T-CERT-157: -12 clamps to -11 and reads back -11: it has no rate and takes no part in the choice."""
    backend("avfoundation")
    gray = tuple(zip(VALUES, (126, 60, 45, 40, 35, 30, 25, 20)))  # -12 would be the nearest to 127.5
    factory = fakes(script(tuple((v, 30) for v in VALUES), gray, exposure_range=(-11, 0), out_of_range="clamp"))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    checks = by_name(report)
    label = opencv_label(devices[0])
    sweep = checks[f"{label}:opencv-rate:sweep"]["numbers"]
    assert "fps_at_m12" not in sweep and sweep["readback_at_m12"] == -11 and sweep["values_set"] == 7, sweep
    assert checks[f"{label}:opencv-rate:chosen"]["numbers"]["chosen"] == -11


# ---------------------------------------------------------------------------
# T-CERT-158: the rule of `auto` (Q1070)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("rate, gray, reason", [(25.74, 120, "rate-low"), (31.5, 120, "rate-high"),
                                                 (15.0, 10, "rate-low")])
def test_t_cert_158_the_auto_rule(tmp_path, backend, rate, gray, reason):
    """T-CERT-158, Q1070: a slow or fast camera at its own auto exposure is `fail`; in a dim room (brightness 10) it
    stays `fail` `rate-low` with the brightness in the row, never `not-run` `too-dark`."""
    factory = fakes(script(rate=rate, brightness=((-7, gray),)))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    auto = by_name(report)[f"{opencv_label(devices[0])}:opencv-rate:auto"]
    assert (auto["result"], auto["reason"]) == ("fail", reason), auto
    assert auto["numbers"]["brightness"] == float(gray)
    assert abs(auto["numbers"]["measured_fps"] - rate) < 0.1
    assert {"startup_fps", "interval_max_ms", "retrieve_ms_p95", "mode_fps", "granted_w", "granted_h"} <= set(
        auto["numbers"])


def test_t_cert_158_the_rule_is_one_function():
    """T-CERT-158: the pass rule of `auto` and `chosen` is the 3 % limit of the start-up check, with no dark rule."""
    rule = product(RATE).rate_result
    assert rule(29.2, 30.0) == ("pass", None)
    assert rule(29.0, 30.0) == ("fail", "rate-low")
    assert rule(31.0, 30.0) == ("fail", "rate-high")


# ---------------------------------------------------------------------------
# T-CERT-159: failures
# ---------------------------------------------------------------------------

def test_t_cert_159_an_open_that_fails(tmp_path, backend):
    """T-CERT-159: `auto` `not-run` `open-failed`; the other rows `not-run` `prior-check-failed`; no cleanup."""
    factory = fakes(script(fail_opens=(1,)))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    checks = by_name(report)
    label = opencv_label(devices[0])
    assert (checks[f"{label}:opencv-rate:auto"]["result"], checks[f"{label}:opencv-rate:auto"]["reason"]) == (
        "not-run", "open-failed")
    for row in ROWS[1:]:
        assert (checks[f"{label}:{row}"]["result"], checks[f"{label}:{row}"]["reason"]) == (
            "not-run", "prior-check-failed")
    assert not report["cleanup"]


def test_t_cert_159_a_stall_at_minus_8(tmp_path, backend):
    """T-CERT-159, 2.3: no frame for 2 s while -8 is measured: `sweep` `fail` `stalled` with the stage and the
    value; `chosen` `prior-failure`; `camera-wedged`; one open, no restore set."""
    backend("avfoundation")
    factory = fakes(script(tuple((v, 30) for v in VALUES), stop_at_s=21.5))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    checks = by_name(report)
    label = opencv_label(devices[0])
    sweep = checks[f"{label}:opencv-rate:sweep"]
    assert (sweep["result"], sweep["reason"]) == ("fail", "stalled"), sweep
    assert sweep["facts"]["stage"] == "sweep" and sweep["numbers"]["value"] == -8
    chosen = checks[f"{label}:opencv-rate:chosen"]
    assert (chosen["result"], chosen["reason"]) == ("not-run", "prior-failure")
    assert report["cleanup"] == [{"name": f"release:{label}", "result": "fail", "reason": "camera-wedged"}]
    assert report["notices"] == [{"code": "camera-wedged", "values": {"camera": "Cam"}}]
    log = factory.logs[factory.camera_ids[0]]
    assert log.opens.value == 1
    assert not [s for s in log.settings if s.get("exposure") is not None and s["exposure"].auto]


def test_t_cert_159_an_open_that_hangs_in_a_probe_child(tmp_path, backend):
    """T-CERT-159, 9.3: an open that hangs in the probe child is killed at the limit: `auto` `fail` `timed-out`,
    `camera-wedged`, and no process is left."""
    factory = fakes(script(hang_at="open", hang_armed=True), clock=False)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    before = {p.pid for p in psutil.Process().children(recursive=True)}
    report = block("full", tmp_path, factory, devices, seam=dict(thread=False, limit_s=2.0))
    checks = by_name(report)
    label = opencv_label(devices[0])
    auto = checks[f"{label}:opencv-rate:auto"]
    assert (auto["result"], auto["reason"]) == ("fail", "timed-out"), auto
    assert report["cleanup"] == [{"name": f"release:{label}", "result": "fail", "reason": "camera-wedged"}]
    deadline = time.monotonic() + 10
    while {p.pid for p in psutil.Process().children(recursive=True)} - before and time.monotonic() < deadline:
        time.sleep(0.2)
    assert not {p.pid for p in psutil.Process().children(recursive=True)} - before


# ---------------------------------------------------------------------------
# T-CERT-160: the restore (Q1075)
# ---------------------------------------------------------------------------

class KeepsManual(PullFakeSource):
    """A fake that stays in manual exposure when the probe asks for its own auto exposure."""

    def set_controls(self, changes):
        setting = changes.get("exposure")
        if setting is not None and setting.auto:
            changes = {**changes, "exposure": type(setting)(auto=False, value=None)}
        return super().set_controls(changes)


def test_t_cert_160_the_restore_on_linux(tmp_path, backend):
    """T-CERT-160: the last set of the probe is the camera's own auto exposure; no cleanup row."""
    factory = fakes(c922_like(LINUX_UNITS))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    settings = [s for s in factory.logs[factory.camera_ids[0]].settings if s.get("exposure") is not None]
    assert settings[-1]["exposure"].auto is True
    assert not report["cleanup"]


def test_t_cert_160_a_restore_that_fails(tmp_path, backend):
    """T-CERT-160: a camera that stays manual gives `release:<label>` `camera-not-restored` and its notice."""
    factory = fakes(c922_like(LINUX_UNITS), source_class=KeepsManual)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    label = opencv_label(devices[0])
    assert report["cleanup"] == [{"name": f"release:{label}", "result": "fail", "reason": "camera-not-restored"}]
    assert report["notices"] == [{"code": "camera-not-restored", "values": {"camera": "Cam"}}]


def test_t_cert_160_windows_also_runs_the_media_foundation_recheck(monkeypatch, tmp_path, backend):
    """T-CERT-160: on Windows the block then runs the re-check of 8.3 with the first "before" values of the
    session for that camera."""
    backend("media-foundation")
    run = product(RUN)
    calls = []
    monkeypatch.setattr(phase_g, "_recheck",
                        lambda unit, before, *args: calls.append((unit.camera_id, before)) or "healthy")
    factory = fakes(c922_like())
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    before = {"exposure": {"value": -5, "auto": False}}
    out = opencv_block.opencv_block([dict(label=opencv_label(devices[0]), device=devices[0], name="Cam", kind="rate")],
                                    "media-foundation", dict(factory=factory, thread=True), run._Stops(None, None),
                                    run._Progress(None, "full"), {}, {devices[0].camera_id: before})
    assert calls == [(devices[0].camera_id, before)]
    assert out == ([], [])


# ---------------------------------------------------------------------------
# T-CERT-161: a cancel and an abandon
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("stop", ["cancel", "abandon"])
def test_t_cert_161_a_cancel_during_the_sweep(tmp_path, backend, stop):
    """T-CERT-161, 9.3, 10.8 [U CR34]: the probe gets a halt, restores its own auto exposure, closes the camera and
    sends `end`; the running row and the later rows are `not-run` `cancelled`; the camera is not opened again; no
    cleanup row and no notice (the restore worked); the run returns within 2 s of the cancel (with 4 s more for CI);
    no record row."""
    factory = fakes(c922_like(LINUX_UNITS))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    label = opencv_label(devices[0])
    flag, at = threading.Event(), []

    def progress(message):
        if (message.get("step") or {}).get("name") == f"{label}:opencv-rate:sweep":
            at.append(time.monotonic())
            flag.set()

    report = block("full", tmp_path, factory, devices, progress=progress,
                   **({"cancel": flag} if stop == "cancel" else {"abandon": flag}))
    assert time.monotonic() - at[0] < 2.0 + 4.0  # 2 s of the spec, 4 s for a loaded CI runner
    checks = by_name(report)
    assert checks[f"{label}:opencv-rate:auto"]["result"] == "pass"
    for row in ROWS[1:]:
        assert (checks[f"{label}:{row}"]["result"], checks[f"{label}:{row}"]["reason"]) == ("not-run", "cancelled")
    log = factory.logs[factory.camera_ids[0]]
    assert (log.opens.value, log.closes.value) == (1, 1)
    assert log.settings[-1]["exposure"].auto is True  # the restore of the probe, before its close
    assert report["cleanup"] == [] and not report.get("notices")
    assert "cancelled" in report["evidence"]["reasons"]
    assert not (tmp_path / "camera_checks.json").exists()


class StallsInRealTime(PullFakeSource):
    """After 400 reads, one read blocks 3 s of real time (a stall not yet declared) and sets CANCEL (review r1)."""
    CANCEL = threading.Event()

    def read_frame(self, timeout_s):
        self._n = getattr(self, "_n", 0) + 1
        if self._n == 400:
            StallsInRealTime.CANCEL.set()
            time.sleep(3)
        return super().read_frame(timeout_s)


def test_t_cert_161_a_cancel_during_a_stall_that_is_not_declared(monkeypatch, tmp_path, backend):
    """T-CERT-161, review r1, 10.8 [U CR34]: a cancel while a read hangs longer than `GRACE_S` (patched to 1 s): the
    probe does not end in the grace, so it is killed; the camera is never created again, and it gets
    `camera-not-restored`."""
    monkeypatch.setattr(session_host, "GRACE_S", 1.0)
    StallsInRealTime.CANCEL.clear()
    factory = fakes(c922_like(LINUX_UNITS), source_class=StallsInRealTime)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    calls = []
    seam = dict(factory=lambda config: calls.append(config.camera_id) or factory(config))
    report = block("full", tmp_path, factory, devices, cancel=StallsInRealTime.CANCEL, seam=seam)
    assert len(calls) == 1, calls
    assert [c["reason"] for c in report["cleanup"]] == ["camera-not-restored"]


@pytest.mark.parametrize("end", ["by-itself", "killed", "before-open"])
def test_t_cert_161_windows_rechecks_only_a_probe_that_ended(monkeypatch, tmp_path, backend, end):
    """T-CERT-161, 10.8 [U CR34]: on Windows a cancelled probe that ended by itself takes the path of a probe that
    ended: the re-check of 8.3 with the "before" values, and no cleanup row when the re-check is `healthy`. A probe
    that does not end in `GRACE_S` (a stall, `GRACE_S` patched to 1 s) is killed: no re-check, `camera-not-restored`,
    and the camera is held (2.4). A probe halted before its first stage (a cancel in the start of its child) never
    opened the camera: no re-check, no cleanup row, not held."""
    run = product(RUN)
    calls = []
    monkeypatch.setattr(phase_g, "_recheck", lambda unit, before, *args: calls.append(unit.camera_id) or "healthy")
    monkeypatch.setattr(session_host, "GRACE_S", 1.0)
    StallsInRealTime.CANCEL.clear()
    made = fakes(c922_like(), source_class=StallsInRealTime if end == "killed" else PullFakeSource)
    devices = devices_of(made, (0xFEED, 1, "Cam"))
    label = opencv_label(devices[0])
    cancel = StallsInRealTime.CANCEL if end == "killed" else threading.Event()
    factory = made
    if end == "before-open":  # the cancel comes in the start of the probe; `measure` begins only after the halt
        rate = product(RATE)
        measure = rate.measure

        def factory(config):
            cancel.set()
            return made(config)

        def late(*args):
            deadline = time.monotonic() + 5
            while not args[-1]() and time.monotonic() < deadline:
                time.sleep(0.01)
            return measure(*args)
        monkeypatch.setattr(rate, "measure", late)

    def progress(message):
        if end == "by-itself" and (message.get("step") or {}).get("name") == f"{label}:opencv-rate:sweep":
            cancel.set()
    rows, held = {}, set()
    cleanup, notices = opencv_block.opencv_block([dict(label=label, device=devices[0], name="Cam", kind="rate")],
                                                 "media-foundation", dict(factory=factory, thread=True),
                                                 run._Stops(cancel, None), run._Progress(progress, "full"), rows,
                                                 {devices[0].camera_id: {"exposure": {"value": -5, "auto": False}}},
                                                 held=held)
    assert rows[f"{label}:opencv-rate:chosen"]["reason"] == "cancelled"
    if end == "by-itself":
        assert calls == [devices[0].camera_id] and cleanup == [] and held == set()
    elif end == "before-open":
        assert not calls and cleanup == [] and held == set()
        assert made.logs[made.camera_ids[0]].opens.value == 0
    else:
        assert not calls and held == {devices[0].camera_id}
        assert [c["reason"] for c in cleanup] == ["camera-not-restored"]


# ---------------------------------------------------------------------------
# T-CERT-403 to T-CERT-405: the halt of the probe (9.3, 10.8 [U CR34])
# ---------------------------------------------------------------------------

def _halted_measure(halt_when):
    """`measure` on one fake with a halt when `halt_when(events)` is true. Returns the events, the source, its log and
    the exposure auto flag at each close."""
    source, factory = one_source(c922_like())
    log = factory.logs[factory.camera_ids[0]]
    events, at_close = [], []
    close = source.close

    def spy_close(*args, **kwargs):
        at_close.append(source._controls["exposure"][1])
        return close(*args, **kwargs)
    source.close = spy_close
    product(RATE).measure(source, request(), "rate", "media-foundation", events.append, source.clock.now_ns,
                          lambda: halt_when(events))
    return events, log, at_close


def test_t_cert_403_a_halt_in_the_sweep_restores_then_closes():
    """T-CERT-403 (a): a halt in the sweep: no row after the halt; the restore of the probe, then one close with auto
    exposure on, then `end`."""
    events, log, at_close = _halted_measure(lambda events: ("stage", "sweep") in events)
    assert events[-1] == ("end", None)
    assert [e for e in events if e[0] == "row"] == [e for e in events[:events.index(("stage", "sweep"))]
                                                    if e[0] == "row"]
    assert at_close == [True] and log.closes.value == 1
    assert not [e for e in events if e[0] == "cleanup"]


def test_t_cert_403_a_halt_at_the_stage_chosen_starts_no_check():
    """T-CERT-403 (b), review M1: a halt that comes after the sweep: the probe starts no new stage (no `chosen`, no
    `controls`), and its only control set after the halt is the restore."""
    seen = {}

    def halt_when(events):
        if any(e[0] == "row" and e[1] == "opencv-rate:sweep" for e in events):
            seen.setdefault("sets", len(log_ref[0].settings))
            return True
        return False
    log_ref = []
    source, factory = one_source(c922_like())
    log_ref.append(factory.logs[factory.camera_ids[0]])
    events = []
    product(RATE).measure(source, request(), "rate", "media-foundation", events.append, source.clock.now_ns,
                          lambda: halt_when(events))
    stages = [e[1] for e in events if e[0] == "stage"]
    assert "sweep" in stages and "chosen" not in stages and "controls" not in stages, stages
    after = log_ref[0].settings[seen["sets"]:]
    assert [list(changes) for changes in after] == [["exposure"]] and after[0]["exposure"].auto is True, after
    assert events[-1] == ("end", None)


def test_t_cert_404_the_halt_pipe_halts_the_child(monkeypatch):
    """T-CERT-404: `opencv_in_child` gives `measure` a halt that is false at the start, true after the caller sends
    on the halt pipe, and true when the caller closes its end (a dead caller)."""
    import multiprocessing
    stops = []
    monkeypatch.setattr(product(RATE), "measure", lambda *args, should_stop, **kwargs: stops.append(should_stop))
    factory = fakes(c922_like())
    for case in ("send", "close"):
        halt, caller = multiprocessing.Pipe(duplex=False)
        _, sender = multiprocessing.Pipe(duplex=False)
        opencv_block.opencv_in_child(factory, factory.camera_ids[0], 0, (1280, 720, 30.0), "rate",
                                     "media-foundation", sender, halt)
        assert stops[-1]() is False
        caller.send(None) if case == "send" else caller.close()
        assert stops[-1]() is True, case


class _ScriptedProbe:
    """A probe for `_opencv_camera` (the seam `thread`): a stage, then, after `halt()`, an `end` or silence."""
    ENDS = True

    def __init__(self, *args):
        self.events = [("stage", "sweep")]
        self.halted = self.stopped = 0

    def get(self, timeout):
        if self.events:
            return self.events.pop(0)
        time.sleep(timeout)
        return None

    def alive(self):
        return True

    def halt(self):
        self.halted += 1
        if _ScriptedProbe.ENDS:
            self.events.append(("end", None))

    def stop(self):
        self.stopped += 1

    def finish(self, limit_s=None):
        pass


# alone, Q1584: the probe that ends is bounded to 0.5 s of real time
@pytest.mark.parametrize("ends", [pytest.param(True, marks=pytest.mark.alone), False])
def test_t_cert_404_a_halted_probe_drains_to_its_end_or_is_killed(monkeypatch, ends):
    """T-CERT-404: at a cancel the block sends one halt and reads the probe until `end` (outcome `halted`, no kill),
    or kills it at `GRACE_S` (patched to 0.5 s) (outcome `cancelled`). The rows that did not end are `cancelled`."""
    run = product(RUN)
    monkeypatch.setattr(session_host, "GRACE_S", 0.5)
    monkeypatch.setattr(_ScriptedProbe, "ENDS", ends)
    probes = []
    monkeypatch.setattr(opencv_block, "_ThreadProbe", lambda *args: probes.append(_ScriptedProbe()) or probes[-1])
    factory = fakes(c922_like())
    device = devices_of(factory, (0xFEED, 1, "Cam"))[0]
    label = opencv_label(device)
    names = product(CATALOG).opencv_names(label, "rate")
    cancel = threading.Event()
    cancel.set()
    rows, t0 = {}, time.monotonic()
    outcome, _, codes = opencv_block._opencv_camera(dict(label=label, device=device, name="Cam", kind="rate"),
                                                    "media-foundation", dict(thread=True), run._Stops(cancel, None),
                                                    run._Progress(None, "full"), rows, names)
    (probe,) = probes
    assert probe.halted == 1
    assert {(r["result"], r["reason"]) for r in rows.values()} == {("not-run", "cancelled")}
    if ends:
        assert (outcome, probe.stopped, codes) == ("halted", 0, []) and time.monotonic() - t0 < 0.5
    else:
        assert (outcome, probe.stopped) == ("cancelled", 1) and time.monotonic() - t0 >= 0.5


def test_t_cert_405_an_interrupted_wait_still_waits_for_the_child(monkeypatch):
    """T-CERT-405, 9.3.1 rule 9.3: `_ChildProbe.finish(limit)` whose first wait ends at once with nothing (a Windows
    Ctrl-C with a handler) still waits for the end of the child, and kills nothing. T-CERT-159 tests the kill of a
    probe at its time limit."""
    import multiprocessing
    from skellycam.core.certify import processes
    context = multiprocessing.get_context("spawn")
    probe = object.__new__(opencv_block._ChildProbe)
    probe.process = context.Process(target=time.sleep, args=(1.5,))
    probe.process.start()
    probe.receiver, probe.halt_sender = context.Pipe(duplex=False)
    real, waits, kills = processes._sentinels, [], []

    def interrupted_once(objects, timeout):
        waits.append(timeout)
        return [] if len(waits) == 1 else real(objects, timeout)
    monkeypatch.setattr(processes, "_sentinels", interrupted_once)
    monkeypatch.setattr(processes, "kill_tree", lambda pid: kills.append(pid))
    t0 = time.monotonic()
    probe.finish(20.0)
    assert kills == [] and probe.process.exitcode == 0 and time.monotonic() - t0 < 15.0


# ---------------------------------------------------------------------------
# T-CERT-163: the option `cameras` (2.4, Q627)
# ---------------------------------------------------------------------------

def test_t_cert_163_the_plan_and_the_run_take_only_the_named_cameras(tmp_path, backend):
    """T-CERT-163: a named label of the block; a native label of the same device; nothing else is planned or
    created."""
    factory = fakes(c922_like(LINUX_UNITS), c922_like(LINUX_UNITS), c922_like(LINUX_UNITS))
    devices = devices_of(factory, (0xFEED, 1, "A"), (0xFEED, 2, "B"), (0xFEED, 3, "C"))
    native = [label for label, _, _ in product(IDENTITY).camera_units(devices, "v4l2", ())]
    block_labels = [opencv_label(d) for d in devices]
    options = dict(checks_path=tmp_path / "camera_checks.json", opencv=dict(devices=devices, factory=factory),
                   opencv_checks=True)
    plan = product(RUN).plan("full", devices=devices, cameras=[native[0], block_labels[2]], **options)
    names = [n for n in plan["details"]["checks"] if n.startswith("cam.opencv.")]
    assert {n.split(":", 1)[0] for n in names} == {block_labels[0], block_labels[2]}, names
    report = block("full", tmp_path, factory, devices, cameras=[block_labels[1]])
    assert [c["label"] for c in report["details"]["opencv"]["cameras"]] == [block_labels[1]]
    assert list(factory.sources) == [devices[1].camera_id]


def test_t_cert_163_an_unknown_label_opens_nothing(tmp_path, backend):
    """T-CERT-163: a list that names no camera of the block opens none (review r3)."""
    factory = fakes(c922_like(LINUX_UNITS))
    devices = devices_of(factory, (0xFEED, 1, "A"))
    report = block("full", tmp_path, factory, devices, cameras=["cam.opencv.1532-0e05.0"])
    assert not factory.sources and report["details"]["opencv"]["cameras"] == []


# ---------------------------------------------------------------------------
# T-CERT-164: wedged cameras and a stopped run (2.3)
# ---------------------------------------------------------------------------

def test_t_cert_164_the_cameras_that_the_block_does_not_open():
    """T-CERT-164: the device of a wedged session camera; with no sure match, the same model or no USB ids; a
    device of another model with no match is taken; with no wedge in the session, each device is taken."""
    factory = fakes(*(c922_like() for _ in range(5)))
    devices = devices_of(factory, (0xFEED, 1, "A"), (0xFEED, 2, "B"), (0xFEED, 1, "A2"), (None, None, "N"),
                         (0xFEED, 9, "Z"))
    native = [SimpleNamespace(label="cam.x.feed-0001.0", camera_id=devices[0].camera_id, device=devices[0]),
              SimpleNamespace(label="cam.x.feed-0002.0", camera_id=devices[1].camera_id, device=devices[1])]
    skip = opencv_block.opencv_skip(native, {"cam.x.feed-0001.0": "camera-wedged"})
    assert skip(devices[0]) and not skip(devices[1]) and skip(devices[2]) and skip(devices[3])
    assert not skip(devices[4])
    assert not any(opencv_block.opencv_skip(native, {})(d) for d in devices)


def test_t_cert_164_a_skipped_camera_is_never_created(tmp_path, backend):
    """T-CERT-164: the block gives a skipped camera `not-run` `prior-failure` and never creates its source."""
    run = product(RUN)
    factory = fakes(c922_like())
    devices = devices_of(factory, (0xFEED, 1, "A"))
    label = opencv_label(devices[0])
    rows = {}
    opencv_block.opencv_block([dict(label=label, device=devices[0], name="A", kind="rate")], "v4l2",
                              dict(factory=factory, thread=True), run._Stops(None, None), run._Progress(None, "full"),
                              rows, {}, skip=lambda device: True)
    assert {n: (r["result"], r["reason"]) for n, r in rows.items()} == {
        f"{label}:{row}": ("not-run", "prior-failure") for row in ROWS}
    assert not factory.sources


def test_t_cert_164_the_block_wedge_goes_to_phase_g_and_gets_no_recheck(monkeypatch, tmp_path, backend):
    """T-CERT-164, review M1: a camera that the block wedges gets no re-check of 8.3, also on Windows with "before"
    values; its code goes to phase G with the session label, and the block gives no row of its own."""
    run = product(RUN)
    calls = []
    monkeypatch.setattr(phase_g, "_recheck", lambda unit, before, *args: calls.append(unit.camera_id) or "healthy")
    factory = fakes(script(tuple((v, 30) for v in VALUES), stop_at_s=21.5))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    label, release = opencv_label(devices[0]), {}
    cleanup, notices = opencv_block.opencv_block(
        [dict(label=label, device=devices[0], name="Cam", kind="rate")], "media-foundation",
        dict(factory=factory, thread=True), run._Stops(None, None), run._Progress(None, "full"), {},
        {devices[0].camera_id: {"exposure": {"value": -5, "auto": False}}},
        mapped={devices[0].camera_id: "cam.media-foundation.feed-0001.0"}, release=release)
    assert not calls
    assert release == {"cam.media-foundation.feed-0001.0": "camera-wedged"}
    assert (cleanup, notices) == ([], [])


def test_t_cert_164_a_stopped_run_starts_no_probe(monkeypatch, tmp_path, backend):
    """T-CERT-164, review M4: a run that stopped in the session (the end of the time) starts no probe; the rows of
    the block are `not-run`."""
    created = []
    with capture_app(monkeypatch, [good()]) as app:
        devices = app.factory.device_infos()
        seam = dict(devices=devices, thread=True, factory=lambda config: created.append(config) or app.factory(config))
        report = run_with(app, tmp_path, level="full", budget_s=0.0, opencv=seam, opencv_checks=True)
    assert not created
    rows = [c for c in report["checks"] if c["name"].startswith("cam.opencv.")]
    assert rows and all(c["result"] == "not-run" for c in rows), rows


def test_t_cert_164_a_camera_wedged_in_the_session_is_not_opened(monkeypatch, tmp_path, backend):
    """T-CERT-164, review r5, 2.3: a camera that hung in the session is never opened again by the block; the other
    camera is. A stand-in session gives the hung camera a `fail` `hung` row and the fact `release` `camera-wedged`, as
    the session does (session.py), and as T-CERT-172 does for a stall (ADR-J0T5 "T-CERT-164 stand-in"). The
    session with a real hang is test_review_1."""
    backend("media-foundation")
    run = product(RUN)

    async def hung_session(manager, units, work, level, unix, begin, done, fact, sleep=time.sleep):
        name = f"{units[0].label}:opens"
        begin(name)
        done(dict(name=name, result="fail", reason="hung", module=units[0].module))
        fact("release", (units[0].label, "camera-wedged"))
    monkeypatch.setattr(session_host, "run_session", hung_session)
    factory = fakes(c922_like(), good())  # the other camera: no 1280x720 mode, so its probe ends at once (`no-mode`)
    devices = devices_of(factory, (0xFEED, 1, "Cam"), (0xFEED, 2, "Other cam"))
    created = []
    seam = dict(devices=devices, thread=True, factory=lambda config: created.append(config.camera_id) or factory(config))
    (tmp_path / "recordings").mkdir()
    report = run.run("full", devices=devices, manager=SimpleNamespace(source_factory=factory), opencv=seam,
                     opencv_checks=True, **paths(tmp_path))
    assert devices[0].camera_id not in created and devices[1].camera_id in created, created
    hung_block = next(c["label"] for c in report["details"]["opencv"]["cameras"]
                      if c["device"] == product(CATALOG).device_key(devices[0]))
    rows = [c for c in report["checks"] if c["name"].startswith(hung_block + ":")]
    assert rows and all((c["result"], c["reason"]) == ("not-run", "prior-failure") for c in rows), rows


# ---------------------------------------------------------------------------
# T-CERT-165: the silence limit and the total cap
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("limits, timed_out", [pytest.param(dict(limit_s=5.0), False, marks=pytest.mark.certify_slow),
                                               (dict(limit_s=5.0, total_s=5.0), True)])
def test_t_cert_165_a_camera_that_keeps_sending_frames(tmp_path, backend, limits, timed_out):
    """T-CERT-165: a probe that runs for longer than the silence limit but sends a message at least each 10 frames
    is not killed; the total cap still ends it."""
    factory = fakes(script(rate=100.0), clock=False)  # about 11 s in all, a message each 0.1 s
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    try:
        report = block("full", tmp_path, factory, devices, seam=limits)
    finally:  # a wedged camera is never closed: stop the delivery thread of the fake, else it runs on in later tests
        for source in factory.sources.values():
            source._stop.set()
            if source._thread is not None:
                source._thread.join(timeout=2.0)
    rows = [c for c in report["checks"] if c["name"].startswith("cam.opencv.")]
    assert any(c["reason"] == "timed-out" for c in rows) is timed_out, rows
    assert ([c["reason"] for c in report["cleanup"]] == ["camera-wedged"]) is timed_out, report["cleanup"]


# ---------------------------------------------------------------------------
# T-CERT-166: another error in the probe
# ---------------------------------------------------------------------------

class RaisesInSweep(PullFakeSource):
    """A read that raises a plain error during the sweep (review r2)."""

    def read_frame(self, timeout_s):
        self._n = getattr(self, "_n", 0) + 1
        if self._n == 400:
            raise RuntimeError("decode")
        return super().read_frame(timeout_s)


def test_t_cert_166_a_plain_error_names_its_class_and_still_restores(tmp_path, backend):
    """T-CERT-166: `sweep` `fail` `RuntimeError` with `stage`; `chosen` `not-run` `prior-check-failed`; the last set
    is the camera's own auto exposure; no cleanup row."""
    factory = fakes(c922_like(LINUX_UNITS), source_class=RaisesInSweep)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    assert_valid(report)
    checks = by_name(report)
    label = opencv_label(devices[0])
    sweep = checks[f"{label}:opencv-rate:sweep"]
    assert (sweep["result"], sweep["reason"], sweep["facts"]["stage"]) == ("fail", "raised", "sweep"), sweep
    assert sweep["facts"]["error"] == "RuntimeError", sweep  # ADR-9BCA
    chosen = checks[f"{label}:opencv-rate:chosen"]
    assert (chosen["result"], chosen["reason"]) == ("not-run", "prior-check-failed")
    settings = [s for s in factory.logs[factory.camera_ids[0]].settings if s.get("exposure") is not None]
    assert settings[-1]["exposure"].auto is True
    assert report["cleanup"] == []


# ---------------------------------------------------------------------------
# T-CERT-167: the Kiyo Pro with no USB ids
# ---------------------------------------------------------------------------

def test_t_cert_167_a_kiyo_pro_with_no_usb_ids_runs_last():
    """T-CERT-167, 8.1: with no USB ids, the name `Kiyo Pro` puts the camera last."""
    factory = fakes(c922_like(), c922_like())
    devices = devices_of(factory, (None, None, "Razer Kiyo Pro"), (None, None, "USB Camera"))
    units = product(CATALOG).opencv_units(devices)
    assert [u["device"].name for u in units] == ["USB Camera", "Razer Kiyo Pro"]


# ---------------------------------------------------------------------------
# T-CERT-162: an iPhone used as a camera (Q1076)
# ---------------------------------------------------------------------------

FOURCC_MJPG = cv2.VideoWriter.fourcc(*"MJPG")


class Phone(PullFakeSource):
    """An iPhone used as a camera: its OpenCV capture reads exposure, auto exposure, frame rate, size and format;
    the gain refuses each change; the brightness cannot be read (-1); the frame rate does not go back."""

    def open(self, request):
        opened = super().open(request)
        self._capture = FakeCapture(
            {cv2.CAP_PROP_EXPOSURE: -6, cv2.CAP_PROP_AUTO_EXPOSURE: 3, cv2.CAP_PROP_GAIN: 2,
             cv2.CAP_PROP_FPS: 30, cv2.CAP_PROP_FRAME_WIDTH: 1280, cv2.CAP_PROP_FRAME_HEIGHT: 720,
             cv2.CAP_PROP_FOURCC: FOURCC_MJPG},
            refuse={cv2.CAP_PROP_GAIN}, sticky={cv2.CAP_PROP_FPS})
        return opened


def test_t_cert_162_the_controls_of_an_iphone(tmp_path, backend):
    """T-CERT-162, Q1076: one `record-only` row with the rate and, for each control, read, accepted and restored;
    no set of a control that cannot be read; each change set back; a control that does not come back gives
    `camera-not-restored`; the camera ends on its own auto exposure."""
    backend("avfoundation")
    factory = fakes(script(rate=30.0, brightness=((-7, 90),)), source_class=Phone)
    devices = devices_of(factory, (None, None, "Alex's iPhone Camera"))
    report = block("full", tmp_path, factory, devices)
    assert_valid(report)
    label = opencv_label(devices[0])
    names = [c["name"] for c in report["checks"] if c["name"].startswith(label)]
    assert names == [f"{label}:opencv-controls"], names
    row = by_name(report)[f"{label}:opencv-controls"]
    assert (row["result"], row["reason"]) == ("record-only", None), row
    n = row["numbers"]
    assert abs(n["measured_fps"] - 30.0) < 0.1 and n["brightness"] == 90.0
    assert (n["exposure_read"], n["exposure_accepted"], n["exposure_restored"]) == (-6, True, True)
    assert (n["auto_exposure_read"], n["auto_exposure_accepted"], n["auto_exposure_restored"]) == (3, True, True)
    assert (n["gain_read"], n["gain_accepted"], n["gain_restored"]) == (2, False, True)
    assert (n["brightness_read"], n["brightness_accepted"], n["brightness_restored"]) == (-1, None, None)
    assert (n["fps_read"], n["fps_accepted"], n["fps_restored"]) == (30, True, False)
    assert (n["frame_w_read"], n["frame_h_read"], n["frame_size_accepted"], n["frame_size_restored"]) == (
        1280, 720, True, True)
    assert (n["format_read"], n["format_accepted"], n["format_restored"]) == (FOURCC_MJPG, True, True)
    capture = factory.sources[factory.camera_ids[0]]._capture
    assert not [s for s in capture.sets if s[0] == cv2.CAP_PROP_BRIGHTNESS]
    assert capture.props[cv2.CAP_PROP_EXPOSURE] == -6 and capture.props[cv2.CAP_PROP_FRAME_WIDTH] == 1280
    assert report["cleanup"] == [{"name": f"release:{label}", "result": "fail", "reason": "camera-not-restored"}]
    assert report["details"]["opencv"]["cameras"][0]["name"] == "iPhone used as camera"
    settings = [s for s in factory.logs[factory.camera_ids[0]].settings if s.get("exposure") is not None]
    assert settings[-1]["exposure"].auto is True


# ---------------------------------------------------------------------------
# T-CERT-168: the controls row of each camera (Q1082)
# ---------------------------------------------------------------------------

class Webcam(Phone):
    """A webcam (not an iPhone) whose OpenCV capture reads and accepts each control, and puts each back."""

    def open(self, request):
        opened = super().open(request)
        self._capture.refuse, self._capture.sticky = set(), set()
        self._capture.props[cv2.CAP_PROP_BRIGHTNESS] = 128
        return opened

    def set_controls(self, changes):
        """As the product source on Linux and macOS: a set with `auto` turns the auto exposure of the capture on."""
        setting = changes.get("exposure")
        if setting is not None and setting.auto and getattr(self, "_capture", None) is not None:
            self._capture.props[cv2.CAP_PROP_AUTO_EXPOSURE] = 3
        return super().set_controls(changes)


@pytest.mark.parametrize("source_class", [Webcam, PullFakeSource])
def test_t_cert_168_each_camera_has_the_controls_row(tmp_path, backend, source_class):
    """T-CERT-168, Q1082: four rows in this order; the controls row is `record-only` with the controls only; each
    change is back (a capture with no controls: none tried); the camera ends on its own auto exposure."""
    factory = fakes(c922_like(LINUX_UNITS), source_class=source_class)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    assert_valid(report)
    label = opencv_label(devices[0])
    assert [c["name"] for c in report["checks"] if c["name"].startswith(label)] == [f"{label}:{r}" for r in ROWS]
    row = by_name(report)[f"{label}:opencv-controls"]
    assert (row["result"], row["reason"]) == ("record-only", None), row
    n = row["numbers"]
    assert "measured_fps" not in n and "brightness" not in n, n
    names = ("exposure", "auto_exposure", "gain", "brightness", "fps", "frame_size", "format")
    if source_class is Webcam:
        assert all(n[f"{c}_accepted"] is True and n[f"{c}_restored"] is True for c in names), n
    else:
        assert all(n[f"{c}_accepted"] is None and n[f"{c}_restored"] is None for c in names), n
    assert report["cleanup"] == []
    settings = [s for s in factory.logs[factory.camera_ids[0]].settings if s.get("exposure") is not None]
    assert settings[-1]["exposure"].auto is True


def test_t_cert_168_the_plan_lists_four_rows_and_an_iphone_one():
    """T-CERT-168: the names of a camera of the rate rows and of an iPhone."""
    catalog = product(CATALOG)
    assert catalog.opencv_names("cam.opencv.feed-0001.0", "rate") == [f"cam.opencv.feed-0001.0:{r}" for r in ROWS]
    assert catalog.opencv_names("cam.opencv.nousb-nousb.0", "phone") == ["cam.opencv.nousb-nousb.0:opencv-controls"]


# ---------------------------------------------------------------------------
# Second review: T-CERT-169 to T-CERT-174
# ---------------------------------------------------------------------------

def one_camera_block(run, factory, devices, backend_name="media-foundation", before=None, **options):
    label = opencv_label(devices[0])
    rows = {}
    out = opencv_block.opencv_block([dict(label=label, device=devices[0], name="Cam", kind="rate")], backend_name,
                                    dict(factory=factory, thread=True), run._Stops(None, None),
                                    run._Progress(None, "full"), rows, before or {}, **options)
    return label, rows, out


BEFORE = {"exposure": {"value": -5, "auto": False}}


def test_t_cert_169_the_wedge_code_wins_over_an_earlier_code(backend):
    """T-CERT-169, review P1: a session camera that phase G would give `camera-not-restored`, which the block then
    stalls: phase G gets `camera-wedged`."""
    run = product(RUN)
    factory = fakes(script(tuple((v, 30) for v in VALUES), stop_at_s=21.5))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    release = {"cam.media-foundation.feed-0001.0": "camera-not-restored"}
    _, rows, _ = one_camera_block(run, factory, devices, mapped={devices[0].camera_id: "cam.media-foundation.feed-0001.0"},
                                  release=release)
    assert any(r["reason"] == "stalled" for r in rows.values()), rows
    assert release == {"cam.media-foundation.feed-0001.0": "camera-wedged"}


def test_t_cert_169_a_recheck_that_gives_replug_is_a_wedge(monkeypatch, backend):
    """T-CERT-169, review P2: a re-check of 8.3 that gives `replug` gives `camera-wedged`, as in phase G."""
    run = product(RUN)
    monkeypatch.setattr(phase_g, "_recheck", lambda *args: "replug")
    factory = fakes(c922_like())
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    _, _, (cleanup, notices) = one_camera_block(run, factory, devices, before={devices[0].camera_id: BEFORE})
    assert [c["reason"] for c in cleanup] == ["camera-wedged"], cleanup
    assert [n["code"] for n in notices] == ["camera-wedged"]


class NoFrameCapture:
    """A stand-in of `cv2.VideoCapture` that opens and never gives a frame (review P4). No camera."""
    made = 0

    def __init__(self, *args):
        NoFrameCapture.made += 1

    def isOpened(self):
        return True

    def set(self, *args):
        return True

    def get(self, *args):
        return 0.0

    def read(self):
        return False, None

    def release(self):
        pass


@pytest.fixture
def no_frame_capture(monkeypatch):
    """The product `OpenCVSource` and `create_cv2_video_capture` with the stand-in capture (no camera, no wait)."""
    from skellycam.core.camera.capture import opencv_source
    from skellycam.core.camera.opencv.opencv_helpers import create_cv2_video_capture as module
    monkeypatch.setattr(module, "determine_opencv_camera_backend", lambda: SimpleNamespace(id=cv2.CAP_V4L2, name="V4L2"))
    monkeypatch.setattr(module, "wait_1s", lambda: None)
    monkeypatch.setattr(module.cv2, "VideoCapture", NoFrameCapture)
    monkeypatch.setattr(opencv_source, "opened_device_path", lambda index: str(index))
    NoFrameCapture.made = 0
    return opencv_source.OpenCVSource


def test_t_cert_170_an_open_with_no_first_frame_is_one_open_and_a_wedge(monkeypatch, backend, no_frame_capture):
    """T-CERT-170, review P4: the block opens the camera one time; `auto` `fail` `first-frame-timeout` with `stage`
    `open`; no re-check; `camera-wedged`."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    run = product(RUN)
    calls = []
    monkeypatch.setattr(phase_g, "_recheck", lambda unit, *args: calls.append(unit.camera_id) or "healthy")
    factory = fakes(c922_like())
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    label, rows = opencv_label(devices[0]), {}
    cleanup, notices = opencv_block.opencv_block(
        [dict(label=label, device=devices[0], name="Cam", kind="rate")], "media-foundation",
        dict(factory=lambda config: no_frame_capture(CameraConfig(camera_id="0", camera_index=0)), thread=True),
        run._Stops(None, None), run._Progress(None, "full"), rows, {devices[0].camera_id: BEFORE})
    assert NoFrameCapture.made == 1, NoFrameCapture.made
    auto = rows[f"{label}:opencv-rate:auto"]
    assert (auto["result"], auto["reason"], auto["numbers"]["stage"]) == ("fail", "first-frame-timeout", "open"), auto
    assert not calls
    assert [c["reason"] for c in cleanup] == ["camera-wedged"]


def test_t_cert_170_the_product_open_keeps_its_retries(backend, no_frame_capture):
    """T-CERT-170: the default of the product source does not change: 6 opens (5 retries), then a failure."""
    from skellycam.core.camera.capture.source import CaptureFailure, CaptureRequest
    from skellycam.core.camera.config.camera_config import CameraConfig
    source = no_frame_capture(CameraConfig(camera_id="0", camera_index=0))
    assert source.open_retries == 5
    with pytest.raises(CaptureFailure):
        source.open(CaptureRequest(camera_id="0", width=1280, height=720, framerate=30.0, capture_fourcc="MJPG"))
    assert NoFrameCapture.made == 6


class ErrorThenHungRestore(PullFakeSource):
    """A plain error in the sweep, then a restore that reports a hung call (review P3)."""

    def read_frame(self, timeout_s):
        self._n = getattr(self, "_n", 0) + 1
        if self._n == 400:
            raise RuntimeError("decode")
        return super().read_frame(timeout_s)

    def set_controls(self, changes):
        setting = changes.get("exposure")
        if setting is not None and setting.auto:
            raise self.types.CaptureFailure("set controls", "did not return", hung=True)
        return super().set_controls(changes)


def test_t_cert_171_a_hung_restore_after_an_error_is_a_wedge(monkeypatch, backend):
    """T-CERT-171, review P3: `camera-wedged`, and no re-check of a camera that just reported a hang."""
    run = product(RUN)
    calls = []
    monkeypatch.setattr(phase_g, "_recheck", lambda unit, *args: calls.append(unit.camera_id) or "healthy")
    factory = fakes(c922_like(), source_class=ErrorThenHungRestore)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    _, rows, (cleanup, _) = one_camera_block(run, factory, devices, before={devices[0].camera_id: BEFORE})
    assert not calls
    assert [c["reason"] for c in cleanup] == ["camera-wedged"], cleanup


def test_t_cert_172_opencv_skip_also_takes_a_camera_that_stalled():
    """T-CERT-172: a camera that stalled in the session counts as wedged, with the same matching."""
    factory = fakes(*(c922_like() for _ in range(3)))
    devices = devices_of(factory, (0xFEED, 1, "A"), (0xFEED, 2, "B"), (0xFEED, 1, "A2"))
    native = [SimpleNamespace(label="cam.x.feed-0001.0", camera_id=devices[0].camera_id, device=devices[0]),
              SimpleNamespace(label="cam.x.feed-0002.0", camera_id=devices[1].camera_id, device=devices[1])]
    skip = opencv_block.opencv_skip(native, {}, stalled={"cam.x.feed-0001.0"})
    assert skip(devices[0]) and not skip(devices[1]) and skip(devices[2])


def test_t_cert_172_a_camera_that_stalled_in_the_session_is_not_opened(monkeypatch, tmp_path, backend):
    """T-CERT-172: a stand-in session gives the native camera a `fail` `stalled` row; the block then does not create
    that camera, and its rows are `not-run` `prior-failure`."""
    run = product(RUN)

    async def stalled_session(manager, units, work, level, unix, begin, done, fact, sleep=time.sleep):
        name = f"{units[0].label}:opens"
        begin(name)
        done(dict(name=name, result="fail", reason="stalled", module=units[0].module))
    monkeypatch.setattr(session_host, "run_session", stalled_session)
    factory = fakes(c922_like(LINUX_UNITS))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    created = []
    seam = dict(devices=devices, thread=True, factory=lambda config: created.append(config.camera_id) or factory(config))
    (tmp_path / "recordings").mkdir()
    report = run.run("full", devices=devices, manager=SimpleNamespace(source_factory=factory), opencv=seam,
                     opencv_checks=True, **paths(tmp_path))
    assert not created, created
    rows = [c for c in report["checks"] if c["name"].startswith("cam.opencv.")]
    assert rows and all((c["result"], c["reason"]) == ("not-run", "prior-failure") for c in rows), rows


class BreaksOnSize(Webcam):
    """A webcam whose stream stops when its frame size changes (no hang, no error)."""

    def open(self, request):
        opened = super().open(request)
        capture, source = self._capture, self
        real = capture.set

        def set_and_break(prop, value):
            if prop == cv2.CAP_PROP_FRAME_WIDTH and value == 640:
                source.stop_now()
            return real(prop, value)
        capture.set = set_and_break
        return opened


def test_t_cert_173_a_change_that_stops_the_stream_is_a_wedge(tmp_path, backend):
    """T-CERT-173: the controls row is `fail` `stalled` with `stage` `controls`; `camera-wedged`; no restore."""
    factory = fakes(c922_like(LINUX_UNITS), source_class=BreaksOnSize)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    label = opencv_label(devices[0])
    row = by_name(report)[f"{label}:opencv-controls"]
    assert (row["result"], row["reason"], row["facts"]["stage"]) == ("fail", "stalled", "controls"), row
    assert [c["reason"] for c in report["cleanup"]] == ["camera-wedged"]
    settings = [s for s in factory.logs[factory.camera_ids[0]].settings if s.get("exposure") is not None]
    assert not settings or not settings[-1]["exposure"].auto


class Timeline(Webcam):
    """A webcam that logs its capture sets and its product sets on one time line; its gain can be set to a
    value that `lies` makes the capture keep (a set that returns true and changes nothing)."""
    lies = False
    sticky_fps = False

    def open(self, request):
        opened = super().open(request)
        self.timeline, capture = [], self._capture
        if self.sticky_fps:
            capture.sticky = {cv2.CAP_PROP_FPS}
        real = capture.set

        def logged(prop, value):
            self.timeline.append(("capture", prop))
            if self.lies and prop == cv2.CAP_PROP_GAIN:
                return True
            return real(prop, value)
        capture.set = logged
        return opened

    def set_controls(self, changes):
        setting = changes.get("exposure")
        if setting is not None and setting.auto:
            getattr(self, "timeline", []).append(("restore", None))
        return super().set_controls(changes)


def test_t_cert_174_the_controls_come_before_the_restore(tmp_path, backend):
    """T-CERT-174, review X1: each change of the controls row comes before the restore."""
    factory = fakes(c922_like(LINUX_UNITS), source_class=Timeline)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    block("full", tmp_path, factory, devices)
    timeline = factory.sources[factory.camera_ids[0]].timeline
    restore = timeline.index(("restore", None))
    assert any(kind == "capture" for kind, _ in timeline[:restore])
    assert not [item for item in timeline[restore:] if item[0] == "capture" and item[1] != cv2.CAP_PROP_AUTO_EXPOSURE]


def test_t_cert_174_a_control_that_is_not_back(tmp_path, backend):
    """T-CERT-174, review X2: a camera of the rate rows whose frame rate does not come back: `camera-not-restored`."""
    class Sticky(Timeline):
        sticky_fps = True
    factory = fakes(c922_like(LINUX_UNITS), source_class=Sticky)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    label = opencv_label(devices[0])
    assert by_name(report)[f"{label}:opencv-controls"]["numbers"]["fps_restored"] is False
    assert [c["reason"] for c in report["cleanup"]] == ["camera-not-restored"]


def test_t_cert_174_accepted_needs_the_read_back(tmp_path, backend):
    """T-CERT-174, review X3: a set that returns true and changes nothing is not accepted."""
    class Lies(Timeline):
        lies = True
    factory = fakes(c922_like(LINUX_UNITS), source_class=Lies)
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    report = block("full", tmp_path, factory, devices)
    n = by_name(report)[f"{opencv_label(devices[0])}:opencv-controls"]["numbers"]
    assert (n["gain_accepted"], n["gain_restored"]) == (False, True), n


class CloseRaises(PullFakeSource):
    """A fake whose close raises and whose camera stays manual at the restore."""

    def close(self, restore=True, keep=()):
        raise RuntimeError("close")

    def set_controls(self, changes):
        setting = changes.get("exposure")
        if setting is not None and setting.auto:
            self.restores = getattr(self, "restores", 0) + 1
            changes = {**changes, "exposure": type(setting)(auto=False, value=None)}
        return super().set_controls(changes)


def test_t_cert_174_a_close_that_raises_restores_one_time():
    """T-CERT-174, nit of the review: one restore and at most one `camera-not-restored` when the close raises."""
    source, _ = one_source(c922_like(), source_class=CloseRaises)
    events = collect(source, request())
    assert source.restores == 1
    assert [e for e in events if e[0] == "cleanup"] == [("cleanup", "camera-not-restored")]


def test_t_cert_170_a_product_source_with_no_open_retries_is_not_opened(monkeypatch, backend, no_frame_capture):
    """T-CERT-170, third review R1 d: when the product source has no `open_retries` (a rename), the probe does not
    open it with the five retries: `auto` `fail` `AttributeError`, no open."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    run = product(RUN)
    monkeypatch.delattr(no_frame_capture, "open_retries")
    factory = fakes(c922_like())
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    label, rows = opencv_label(devices[0]), {}
    opencv_block.opencv_block([dict(label=label, device=devices[0], name="Cam", kind="rate")], "v4l2",
                              dict(factory=lambda config: no_frame_capture(CameraConfig(camera_id="0", camera_index=0)),
                                   thread=True), run._Stops(None, None), run._Progress(None, "full"), rows, {})
    assert NoFrameCapture.made == 0, NoFrameCapture.made
    assert (rows[f"{label}:opencv-rate:auto"]["result"], rows[f"{label}:opencv-rate:auto"]["reason"]) == (
        "fail", "AttributeError")


# ---------------------------------------------------------------------------
# T-CERT-220 to T-CERT-223: the block runs only on the request of `opencv_checks` (Q1224, ADR-V87Y, ADR-5PD7)
# ---------------------------------------------------------------------------

SYSTEMS = [("v4l2", None), ("avfoundation", None), ("media-foundation", None),
           ("media-foundation", "media_foundation"), ("media-foundation", "opencv")]


def block_names(names):
    return [n for n in names if n.startswith(("opencv:", "cam.opencv."))]


def one_camera(system):
    factory = fakes(c922_like(LINUX_UNITS if system == "v4l2" else VALUES))
    return factory, devices_of(factory, (0xFEED, 1, "Cam"))


def plan_and_run(monkeypatch, tmp_path, backend, system, setting, level, **options):
    backend(system)
    if setting is None:
        monkeypatch.delenv("SKELLYCAM_WINDOWS_CAPTURE", raising=False)
    else:
        monkeypatch.setenv("SKELLYCAM_WINDOWS_CAPTURE", setting)
    factory, devices = one_camera(system)
    seam = dict(devices=devices, factory=factory, thread=True)
    (tmp_path / "recordings").mkdir(exist_ok=True)
    plan = product(RUN).plan(level, devices=[], opencv=seam, checks_path=tmp_path / "camera_checks.json", **options)
    report = product(RUN).run(level, devices=[], opencv=seam, **paths(tmp_path), **options)
    return factory, devices, plan, report


@pytest.mark.parametrize("system, setting", SYSTEMS)
def test_t_cert_220_no_block_by_default(monkeypatch, tmp_path, backend, system, setting):
    """T-CERT-220, Q1224 rules 2 and 3: `full` with no `opencv_checks` has no block on any system, also on Windows
    with `SKELLYCAM_WINDOWS_CAPTURE=opencv`; the seam gives the devices and the factory, so only the request is
    missing."""
    factory, _, plan, report = plan_and_run(monkeypatch, tmp_path, backend, system, setting, "full")
    assert block_names(plan["details"]["checks"]) == [], plan["details"]["checks"]
    assert plan["total"] == len(plan["details"]["checks"])
    assert block_names(c["name"] for c in report["checks"]) == []
    assert "opencv" not in report["details"]
    assert "partial-run" not in report["evidence"]["reasons"]  # contract 2.2: full with no block is complete
    assert not factory.sources


@pytest.mark.parametrize("system, setting", SYSTEMS)
def test_t_cert_221_the_request_runs_the_block_on_each_system(monkeypatch, tmp_path, backend, system, setting):
    """T-CERT-221, Q1224: `full` with `opencv_checks=True` runs the block on Windows, Linux and macOS, on Windows with
    each value of `SKELLYCAM_WINDOWS_CAPTURE`; the plan names the same checks of the block in the same order."""
    factory, devices, plan, report = plan_and_run(monkeypatch, tmp_path, backend, system, setting, "full",
                                                  opencv_checks=True)
    assert_valid(report)
    label = opencv_label(devices[0])
    names = block_names(c["name"] for c in report["checks"])
    assert names == ["opencv:detect"] + [f"{label}:{row}" for row in ROWS], names
    assert block_names(plan["details"]["checks"]) == names
    rows = by_name(report)
    assert all(rows[n]["result"] in ("pass", "fail", "record-only") for n in names), [rows[n] for n in names]
    assert [c["label"] for c in report["details"]["opencv"]["cameras"]] == [label]
    assert "partial-run" not in report["evidence"]["reasons"]  # contract 2.2: the option adds checks
    assert list(factory.sources) == [devices[0].camera_id]


@pytest.mark.parametrize("system, setting", SYSTEMS)
def test_t_cert_222_the_request_has_no_effect_in_quick(monkeypatch, tmp_path, backend, system, setting):
    """T-CERT-222, ADR-5PD7: `quick` with `opencv_checks=True` raises no error and has no block, as `long_take`."""
    factory, _, plan, report = plan_and_run(monkeypatch, tmp_path, backend, system, setting, "quick",
                                            opencv_checks=True)
    assert block_names(plan["details"]["checks"]) == []
    assert block_names(c["name"] for c in report["checks"]) == []
    assert "opencv" not in report["details"]
    assert not factory.sources


def test_t_cert_223_the_public_functions_pass_the_request(monkeypatch):
    """T-CERT-223, Q1224: `opencv_checks` is keyword-only with the default `False` on `skellycam.certify`,
    `skellycam.certify_plan` and the functions of `run.py`; each call gives its value to `run` or `plan`."""
    import inspect

    import skellycam
    run = product(RUN)
    for function in (skellycam.certify, skellycam.certify_plan, run.certify, run.certify_plan):
        parameter = inspect.signature(function).parameters["opencv_checks"]
        assert (parameter.kind, parameter.default) == (inspect.Parameter.KEYWORD_ONLY, False), function
    calls = []
    monkeypatch.setattr(run, "run", lambda level, *args, **options: calls.append(("run", options["opencv_checks"]))
                        or {})
    monkeypatch.setattr(run, "plan", lambda level, **options: calls.append(("plan", options["opencv_checks"])) or {})
    skellycam.certify("full")
    skellycam.certify("full", opencv_checks=True)
    skellycam.certify_plan("full")
    skellycam.certify_plan("full", opencv_checks=True)
    assert calls == [("run", False), ("run", True), ("plan", False), ("plan", True)], calls
