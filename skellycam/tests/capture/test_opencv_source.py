"""T-CAP-99 to T-CAP-104 and T-CAP-111: the rules of phase 3 for the OpenCV source, with the OpenCV fake [U23]
(specs/windows-capture.md, sections 7.5, 8, 9.5, 10.1, 11.3 and 14.1).

Each test runs the product `OpenCVSource` with the OpenCV fake (`OpenCVFakeFactory`) under the real
camera group manager, with THREAD workers and the virtual clock of the factory (ADR-BM73): the
results do not depend on the speed of the machine. The detection result of the fake has
`supported_modes = []`, as on Linux and macOS, so the whole-request check compares the requested
rates. These tests run on Windows, Linux and macOS (U20). Each takes about 1 to 5 s.
"""

import logging
import sys
import time

import pytest

from skellycam.tests.capture.capture_hardware import SLOW_REASON
from skellycam.tests.capture.capture_session import (
    CaptureApp, OpenCVFakeFactory, Spies, StateWatcher, camera_key_of, capture_logs, ready_app_steps, take_warnings)


class OpenCVApp:
    """A `CaptureApp` with `OpenCVFakeFactory`. Closes the app on exit."""

    def __init__(self, monkeypatch, count=1, **factory_args):
        self.factory = OpenCVFakeFactory(monkeypatch, count=count, **factory_args)
        self.app = CaptureApp(monkeypatch, self.factory)

    def __enter__(self):
        return self.app

    def __exit__(self, *exc):
        self.app.close()


def detail(response):
    return str(response.json().get("detail"))


@pytest.mark.parametrize("case", ["request 25", "reports 24", "reports no rate"])
def test_t_cap_99_floor_of_30_fps_with_opencv(monkeypatch, case):
    """T-CAP-99, sections 7.5 and 14.1 [U11, U23, agent 55, agent 59]: the OpenCV fake: (1) a request of
    25; (2) a request of 30, and OpenCV reports a real rate of 24 after the open; (3) a request of 30,
    and OpenCV reports no rate (0). (1) gets 422 and opens no camera; (2) fails, stage `set mode`,
    "no mode at 30 fps or more"; (3) reaches `ready` with no floor check; the rate check uses the
    requested rate, and `measured_fps` is within 3 % of 30 (ADR-PDD3 W2)."""
    reported = {"request 25": 30.0, "reports 24": 24.0, "reports no rate": 0.0}[case]
    with OpenCVApp(monkeypatch, reported_fps=reported, delivered_fps=30.0) as app:
        app.detect()
        camera_id = app.factory.camera_ids[0]
        response = app.apply([app.config(camera_id, framerate=25.0 if case == "request 25" else 30.0)])
        if case == "request 25":
            assert response.status_code == 422, response.text
            assert app.factory.opens[camera_id] == 0
            return
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready", "failed")
        status = app.status(camera_id)
        if case == "reports 24":
            assert status["failure"] == {"camera_id": camera_id, "stage": "set mode",
                                         "reason": "no mode at 30 fps or more", "code": "below-floor"}
        else:
            assert status["state"] == "ready" and abs(status["measured_fps"] - 30.0) <= 0.9, status


def test_t_cap_100_one_rate_rule_on_requested_rates(monkeypatch):
    """T-CAP-100, section 7.5 [D18, U7, U23, agent 56]: two OpenCV fakes. (1) Requests of 30 and 60: 422,
    and no camera opens. (2) Both requests auto (-1), and after the open OpenCV reports 30 for one
    and 60 for the other: a warning only; both reach `ready`, and no camera is closed.

    The warning is a log record at WARNING that names both camera IDs, and an item of the kind
    `mixed_rate` in the `warnings` list of the apply response (ADR-PDD3 W3)."""
    with capture_logs() as logs, OpenCVApp(monkeypatch, count=2, per_camera={1: dict(reported_fps=60.0)}) as app:
        app.detect()
        first, second = app.factory.camera_ids
        refused = app.apply([app.config(first, framerate=30.0), app.config(second, framerate=60.0)])
        assert refused.status_code == 422, refused.text
        assert app.factory.opens == {first: 0, second: 0}
        response = app.apply([app.config(first, framerate=-1.0), app.config(second, framerate=-1.0)])
        assert response.status_code == 200, response.text
        for camera_id in (first, second):
            app.wait_state(camera_id, "ready")
        assert any(first in m and second in m for m in logs.messages(logging.WARNING)), "no warning names both cameras"
        items = [w for w in response.json()["warnings"] if w["kind"] == "mixed_rate"]
        assert len(items) == 1 and set(items[0]["camera_ids"]) == {first, second}, response.json()["warnings"]
        time.sleep(1.0)
        assert [app.state(cid) for cid in (first, second)] == ["ready", "ready"]
        assert app.factory.opens == {first: 1, second: 1}


@pytest.mark.parametrize("reported", [30.0, 0.0], ids=["reports 30", "reports no rate"])
def test_t_cap_101_start_up_rate_check_only_with_a_reported_rate(monkeypatch, reported):
    """T-CAP-101, sections 10.1 and 14.1 [D22, D46, U23]: the OpenCV fake delivers 25 fps. (1) OpenCV
    reports 30. (2) OpenCV reports no rate: the check uses the requested rate (ADR-PDD3 W2). In both
    cases the camera fails, stage `rate check`, with the reason of 10.4 (declared 30.00, measured
    25 +/- 0.75)."""
    with OpenCVApp(monkeypatch, reported_fps=reported, delivered_fps=25.0) as app:
        app.detect()
        camera_id = app.factory.camera_ids[0]
        assert app.apply([app.config(camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready", "failed")
        status = app.status(camera_id)
        assert status["state"] == "failed" and status["failure"]["stage"] == "rate check", status
        match = SLOW_REASON.match(status["failure"]["reason"])
        assert match and match.group(1) == "30.00" and abs(float(match.group(2)) - 25.0) <= 0.75


def test_t_cap_102_a_camera_that_cannot_open_fails_alone(monkeypatch, tmp_path):
    """T-CAP-102, sections 8.2, 8.3 and 14.1 [D23, D46, U23]: three OpenCV fakes; one cannot open. That
    camera is `failed` with stage `open`; the other two reach `ready` with preview; a record start
    returns 409 and names it."""
    with OpenCVApp(monkeypatch, count=3, fail_open=(2,)) as app:
        app.detect()
        response = app.apply([app.config(cid) for cid in app.factory.camera_ids])
        assert response.status_code == 200, response.text
        good, failed = app.factory.camera_ids[:2], app.factory.camera_ids[2]
        for camera_id in good:
            app.wait_state(camera_id, "ready")
        app.wait_state(failed, "failed")
        assert app.status(failed)["failure"]["stage"] == "open"
        assert response.json()["camera_failures"][failed]["stage"] == "open"
        for camera_id in good:
            grabs = app.factory.captures[camera_id].grabs
            app.wait(lambda: app.factory.captures[camera_id].grabs > grabs + 10, f"preview of {camera_id}")
        refused = app.record_start(tmp_path)
        assert refused.status_code == 409 and failed in detail(refused)


def test_t_cap_103_a_camera_that_stops_during_a_recording(monkeypatch, tmp_path):
    """T-CAP-103, sections 5.7, 8.2, 9.5 and 14.1 [D38, U4, U23]: two OpenCV fakes record; the grabs of
    one start to fail (as after an unplug). That camera is `dead` 2.0 to 2.25 s after its last ring
    frame; the other camera keeps recording to the stop; the manifest has `camera_dead` for it (changed
    by step 5a from `dead_cameras` of the recording info [M8, R5])."""
    with OpenCVApp(monkeypatch, count=2) as app:
        spies = Spies(monkeypatch, app)
        ready_app_steps(app)
        stopping, other = app.factory.camera_ids
        watcher = StateWatcher(app, stopping)
        try:
            assert app.record_start(tmp_path).status_code == 200
            app.wait(lambda: len(spies.of("record", stopping)) >= 30, "30 recorded frames")
            app.factory.captures[stopping].stop()
            app.wait(lambda: "dead" in watcher.first, "the camera is dead")
            last = spies.of("jpeg", stopping)[-1]["arrival_ns"]
            elapsed = (watcher.first["dead"] - last) / 1e9
            assert 2.0 <= elapsed <= 2.25, f"dead {elapsed:.3f} s after its last frame"
            dead_ns = watcher.first["dead"]
            app.wait(lambda: any(e["arrival_ns"] > dead_ns + 10**9 for e in spies.of("record", other)),
                     "the other camera records on")
            assert app.record_stop().status_code == 200
        finally:
            watcher.stop()
        assert [w["camera_key"] for w in take_warnings(tmp_path, "camera_dead")] == [camera_key_of(tmp_path, stopping)]


@pytest.mark.parametrize("case", ["AUTO config", "MANUAL config on Linux"])
def test_t_cap_104_auto_exposure_warning_once_per_camera_per_recording(monkeypatch, tmp_path, case):
    """T-CAP-104, sections 11.3 and 14.1 [D37, U23], changed by camera-requests.md 1.10 (16.2): two OpenCV
    fakes, two recordings. Case 1: the config asks for `AUTO`. On Windows the OpenCV source searches (1.7), so no
    `auto_control` comes; on Linux and macOS each record start gives the warning one time for each camera.
    Case 2: the config asks for `MANUAL`, and the OpenCV source forces auto exposure on Linux and macOS (1.7);
    Linux and macOS only."""
    forced = sys.platform.startswith("linux") or sys.platform == "darwin"
    if case == "MANUAL config on Linux" and not forced:
        pytest.skip("the OpenCV source forces auto exposure on Linux and macOS only (camera-requests.md 1.7)")
    mode = "AUTO" if case == "AUTO config" else "MANUAL"
    with OpenCVApp(monkeypatch, count=2) as app:
        ready_app_steps(app, [app.config(cid, exposure_mode=mode) for cid in app.factory.camera_ids])
        for take in ("take1", "take2"):
            started = app.record_start(tmp_path, name=take)
            assert started.status_code == 200, started.text
            items = [w for w in started.json()["warnings"] if w["kind"] == "auto_control" and w["control"] == "exposure"]
            named = [cid for item in items for cid in item["camera_ids"]]
            assert sorted(named) == (sorted(app.factory.camera_ids) if forced else []), f"{take}: {named}"
            time.sleep(1.0)
            assert app.record_stop().status_code == 200


def test_t_cap_111_one_opencv_call_at_a_time(monkeypatch):
    """T-CAP-111, sections 4.3 and 14.1 [U16, ADR-PDD3]: the loop thread reads frames while the control
    thread reads the controls, on one `OpenCVSource`. `cv2.VideoCapture` is not thread-safe, so no two
    calls on the capture overlap. The stand-in capture counts the calls that run at one time."""
    import threading

    import cv2
    import numpy as np

    from skellycam.core.camera.capture import opencv_source
    from skellycam.core.camera.capture.source import CaptureRequest
    from skellycam.core.camera.config.camera_config import CameraConfig

    class CountingCapture:
        def __init__(self):
            self.inside = self.most = 0
            self.lock = threading.Lock()

        def _call(self, result):
            with self.lock:
                self.inside += 1
                self.most = max(self.most, self.inside)
            time.sleep(0.001)
            with self.lock:
                self.inside -= 1
            return result

        def grab(self):
            return self._call(True)

        def retrieve(self):
            return self._call((True, np.zeros((4, 4, 3), np.uint8)))

        def get(self, prop):
            return self._call({cv2.CAP_PROP_FPS: 30.0, cv2.CAP_PROP_FRAME_WIDTH: 4.0,
                               cv2.CAP_PROP_FRAME_HEIGHT: 4.0}.get(prop, 0.0))

        def set(self, prop, value):
            return self._call(True)

        def release(self):
            pass

    capture = CountingCapture()
    monkeypatch.setattr(opencv_source, "create_cv2_video_capture", lambda config: (capture, config))
    source = opencv_source.OpenCVSource(CameraConfig(camera_id="a1b2", camera_index=0))
    source.open(CaptureRequest(camera_id="a1b2", width=4, height=4, framerate=30.0))
    stop = threading.Event()

    def read_controls():
        while not stop.is_set():
            source.set_controls({})

    controls = threading.Thread(target=read_controls, daemon=True)
    controls.start()
    try:
        for _ in range(300):
            assert source.read_frame(0.1) is not None
    finally:
        stop.set()
        controls.join(5)
        source.close()
    assert capture.most == 1, f"{capture.most} calls on the capture ran at one time"


def test_opencv_source_reports_the_directshow_path_it_opened(monkeypatch):
    """Sections 4.1 and 14.2 [U1], the fake part of T-CAP-88: on DirectShow, `OpenedMode.device_path` is the
    DirectShow device path of the index that the lookup by link opened, not the index of the detection
    result. The first hardware run (2026-11-20) found the detection index there."""
    from types import SimpleNamespace

    import cv2
    import cv2_enumerate_cameras

    from skellycam.core.camera import determine_backend
    from skellycam.core.camera.capture import opencv_source
    from skellycam.core.camera.capture.source import CaptureRequest
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.opencv.opencv_helpers import create_cv2_video_capture as helpers

    class StandInCapture:
        def get(self, prop):
            return {cv2.CAP_PROP_FPS: 30.0, cv2.CAP_PROP_FRAME_WIDTH: 4.0, cv2.CAP_PROP_FRAME_HEIGHT: 4.0}.get(prop, 0.0)

    monkeypatch.setattr(helpers, "determine_opencv_camera_backend",
                        lambda: determine_backend.OpenCVBackend.from_backend_id(cv2.CAP_DSHOW))
    monkeypatch.setattr(cv2_enumerate_cameras, "enumerate_cameras", lambda backend: [
        SimpleNamespace(index=0, path="ds-path-0"), SimpleNamespace(index=3, path="ds-path-3")])
    monkeypatch.setattr(opencv_source, "create_cv2_video_capture",
                        lambda config: (StandInCapture(), config.model_copy(update=dict(camera_index=3))))
    source = opencv_source.OpenCVSource(CameraConfig(camera_id="a1b2", camera_index=6))
    opened = source.open(CaptureRequest(camera_id="a1b2", width=4, height=4, framerate=30.0))
    assert opened.device_path == "ds-path-3"


from skellycam.tests.frame_ring.ring_session import _LIVE_CAPTURES  # noqa: E402


def fake_capture(fourcc="YUY2"):
    """A `cv2.VideoCapture` that opens no device: it is open and gives `fourcc` for `CAP_PROP_FOURCC`."""
    import cv2

    values = {cv2.CAP_PROP_FRAME_WIDTH: 640, cv2.CAP_PROP_FRAME_HEIGHT: 480, cv2.CAP_PROP_EXPOSURE: -6,
              cv2.CAP_PROP_FPS: 30.0, cv2.CAP_PROP_FOURCC: float(
                  fourcc if isinstance(fourcc, int) else cv2.VideoWriter.fourcc(*fourcc) if fourcc else 0)}

    class Capture(cv2.VideoCapture):
        released = 0

        def __init__(self, *args):  # the arguments of an open: no device opens
            super().__init__()
            _LIVE_CAPTURES.append(self)  # as `ring_session.py`: OpenCV 5.1.0 crashes when the GC frees one

        def isOpened(self):
            return True

        def get(self, prop):
            return values.get(prop, -1)

        def set(self, prop, value):
            return True

        def read(self):
            return True, object()

        def release(self):
            self.released += 1

    return Capture()


@pytest.mark.parametrize(("delivered", "reported", "mode"), [("YUY2", "YUY2", "YUY2"), (None, "MJPG", "BGR"),
                                                             (-1, "MJPG", "BGR")])
def test_the_opened_mode_reports_the_fourcc_that_the_camera_delivers(monkeypatch, delivered, reported, mode):
    """windows-capture.md 14 (e): the opened mode of the OpenCV source (the `mode` of the status, 8.4) and the config
    that OpenCV reports have the FOURCC of `CAP_PROP_FOURCC`. A backend that gives 0 or a negative value fails no
    open: the mode says `BGR` and the config keeps its default (MJPG)."""
    from skellycam.core.camera.capture import opencv_source
    from skellycam.core.camera.capture.source import CaptureRequest
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.opencv.opencv_helpers.opencv_extract_config import extract_config_from_cv2_capture

    config = extract_config_from_cv2_capture(camera_index=0, camera_id="c1", camera_name="camera",
                                             cv2_capture=fake_capture(delivered))
    assert config.capture_fourcc == reported
    monkeypatch.setattr(opencv_source, "create_cv2_video_capture", lambda config: (fake_capture(delivered), config))
    monkeypatch.setattr(opencv_source, "opened_device_path", lambda index: str(index))
    source = opencv_source.OpenCVSource(CameraConfig(camera_id="c1", camera_index=0))
    opened = source.open(CaptureRequest(camera_id="c1", width=640, height=480, framerate=30.0, capture_fourcc="MJPG"))
    assert opened.format == mode


def test_the_apply_logs_without_the_trace_level_and_a_failed_apply_releases_the_capture(monkeypatch):
    """Fix lane I: `apply_camera_configuration` works with no `logger.trace` (outside the logging set-up of the
    server); when it raises in `create_cv2_video_capture`, the capture is released."""
    import logging

    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.opencv.opencv_helpers import create_cv2_video_capture as create_module
    from skellycam.core.camera.opencv.opencv_helpers.opencv_apply_config import apply_camera_configuration

    monkeypatch.delattr(logging.Logger, "trace", raising=False)
    config = CameraConfig(camera_id="c1", camera_index=0)
    assert apply_camera_configuration(fake_capture(), None, config).camera_id == "c1"
    opened = []

    class OneCapture(type(fake_capture())):  # a class, so that the type hints that name cv2.VideoCapture still work
        def __init__(self, *args):
            super().__init__()
            opened.append(self)

    monkeypatch.setattr(create_module.cv2, "VideoCapture", OneCapture)
    monkeypatch.setattr(create_module, "determine_opencv_camera_backend", lambda: type("B", (), {"id": -1, "name": "x"}))

    def failing_apply(**kwargs):
        raise RuntimeError("test: the apply fails")

    monkeypatch.setattr(create_module, "apply_camera_configuration", failing_apply)
    with pytest.raises(RuntimeError, match="the apply fails"):
        create_module.create_cv2_video_capture(config)
    assert [capture.released for capture in opened] == [1]


def test_the_opencv_source_opens_with_the_default_retry_count(monkeypatch):
    """Section 14 [ADR-G770, proposed]: the product source opens with the default retry count of
    `create_cv2_video_capture` (5), with the same call as before `open_retries` existed; only the probe of
    certify.md 10.8 sets 0."""
    import inspect

    import cv2

    from skellycam.core.camera.capture import opencv_source
    from skellycam.core.camera.capture.source import CaptureRequest
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.opencv.opencv_helpers import create_cv2_video_capture as helpers

    class StandInCapture:
        def get(self, prop):
            return {cv2.CAP_PROP_FPS: 30.0, cv2.CAP_PROP_FRAME_WIDTH: 4.0, cv2.CAP_PROP_FRAME_HEIGHT: 4.0}.get(prop, 0.0)

    calls = []
    monkeypatch.setattr(opencv_source, "create_cv2_video_capture",
                        lambda config, **kwargs: calls.append(kwargs) or (StandInCapture(), config))
    monkeypatch.setattr(opencv_source, "opened_device_path", lambda index: str(index))
    default = inspect.signature(helpers.create_cv2_video_capture).parameters["retry_count"].default
    source = opencv_source.OpenCVSource(CameraConfig(camera_id="a1b2", camera_index=0))
    source.open(CaptureRequest(camera_id="a1b2", width=4, height=4, framerate=30.0))
    assert source.open_retries == default == 5 and calls == [{}], (source.open_retries, default, calls)
