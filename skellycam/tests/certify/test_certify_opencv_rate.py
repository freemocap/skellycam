"""T-CERT-154 to T-CERT-162: the block of the OpenCV source of specs/certify.md 10.8 (Q1065 to Q1076, ADR-V54P,
ADR-G770). Each test uses pull fakes (`PullFakeSource`) on the virtual clock in a thread of the test process, or a
picklable fake in a probe child; the backend is patched, so each test runs on the three systems. No test enumerates
or opens a real camera: each run gives the seam `opencv` with its own devices and factory."""

import threading
import time

import cv2
import psutil
import pytest

from skellycam.tests.capture.fake_source import FakeScript, FakeSourceFactory, PullFakeSource, VirtualClock
from skellycam.tests.certify.report_rules import assert_valid
from skellycam.tests.certify.test_certify import CATALOG, RUN, by_name, paths, product

RATE = "skellycam.core.certify.opencv_rate"
MODE = ((1280, 720, 30, 1, "MJPG"),)
VALUES = tuple(range(-12, -4))
LINUX_UNITS = (2, 5, 10, 20, 39, 78, 156, 313)
ROWS = ("opencv-rate:auto", "opencv-rate:sweep", "opencv-rate:chosen")


def key(value):
    return f"m{-value}"


@pytest.fixture
def backend(monkeypatch):
    catalog = product(CATALOG)

    def set_backend(name):
        monkeypatch.setattr(catalog, "system_backend", lambda: name)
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


def one_source(fake_script):
    factory = fakes(fake_script)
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
                             checks_path=tmp_path / "camera_checks.json")
    names = [n for n in plan["details"]["checks"] if n.startswith(("opencv:", "cam.opencv."))]
    assert names == expected_names(), names
    assert plan["total"] == len(plan["details"]["checks"])
    base = product(CATALOG).seconds_estimate("full", 0, 0)
    assert plan["seconds_estimate"] == base + 40 * 4
    assert not factory.sources
    quick = product(RUN).plan("quick", devices=[], opencv=dict(devices=devices, factory=factory),
                              checks_path=tmp_path / "camera_checks.json")
    assert not [n for n in quick["details"]["checks"] if "opencv" in n]


@pytest.mark.parametrize("setting", [None, "media_foundation", "opencv"])
def test_t_cert_154_windows_runs_the_block_only_with_the_setting(monkeypatch, tmp_path, backend, setting):
    """T-CERT-154, Q1073: on Windows the full plan has the block only with `SKELLYCAM_WINDOWS_CAPTURE=opencv`."""
    backend("media-foundation")
    if setting is None:
        monkeypatch.delenv("SKELLYCAM_WINDOWS_CAPTURE", raising=False)
    else:
        monkeypatch.setenv("SKELLYCAM_WINDOWS_CAPTURE", setting)
    factory, devices = plan_devices()
    plan = product(RUN).plan("full", devices=[], opencv=dict(devices=devices, factory=factory),
                             checks_path=tmp_path / "camera_checks.json")
    names = [n for n in plan["details"]["checks"] if n.startswith(("opencv:", "cam.opencv."))]
    assert names == (expected_names() if setting == "opencv" else []), names


def test_t_cert_154_a_test_with_devices_and_no_seam_has_no_block(tmp_path, backend):
    """G770 item 9: a plan or a run of a test that gives `devices` and no `opencv` has no block, so no test
    enumerates a real camera."""
    plan = product(RUN).plan("full", devices=[], checks_path=tmp_path / "camera_checks.json")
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
    assert not report.get("summary") and not [c for c in report["checks"] if ":gate" in c["name"]]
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
    """T-CERT-159: `auto` `not-run` `open-failed`; the two other rows `not-run` `prior-check-failed`; no cleanup."""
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
    assert sweep["numbers"]["stage"] == "sweep" and sweep["numbers"]["value"] == -8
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
    monkeypatch.setattr(run, "_recheck", lambda unit, before, *args: calls.append((unit.camera_id, before)) or "healthy")
    factory = fakes(c922_like())
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    before = {"exposure": {"value": -5, "auto": False}}
    out = run.opencv_block([dict(label=opencv_label(devices[0]), device=devices[0], name="Cam", kind="rate")],
                           "media-foundation", dict(factory=factory, thread=True), run._Stops(None, None),
                           run._Progress(None, "full"), {}, {devices[0].camera_id: before})
    assert calls == [(devices[0].camera_id, before)]
    assert out == ([], [])


# ---------------------------------------------------------------------------
# T-CERT-161: a cancel and an abandon
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("stop", ["cancel", "abandon"])
def test_t_cert_161_a_cancel_during_the_sweep(tmp_path, backend, stop):
    """T-CERT-161, 9.3: the running row and the later rows are `not-run` `cancelled`; the camera gets one plain
    open and close (the re-check with the OpenCV source); the run returns soon; no record row."""
    factory = fakes(c922_like(LINUX_UNITS))
    devices = devices_of(factory, (0xFEED, 1, "Cam"))
    label = opencv_label(devices[0])
    flag = threading.Event()

    def progress(message):
        if (message.get("step") or {}).get("name") == f"{label}:opencv-rate:sweep":
            flag.set()

    t0 = time.monotonic()
    report = block("full", tmp_path, factory, devices, progress=progress,
                   **({"cancel": flag} if stop == "cancel" else {"abandon": flag}))
    assert time.monotonic() - t0 < 30
    checks = by_name(report)
    assert checks[f"{label}:opencv-rate:auto"]["result"] == "pass"
    for row in ROWS[1:]:
        assert (checks[f"{label}:{row}"]["result"], checks[f"{label}:{row}"]["reason"]) == ("not-run", "cancelled")
    assert factory.logs[factory.camera_ids[0]].opens.value == 2
    assert "cancelled" in report["evidence"]["reasons"]
    assert not (tmp_path / "camera_checks.json").exists()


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
