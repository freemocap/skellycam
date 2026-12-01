"""The rate verdict by kind of source, the line of a slow window and the OpenCV stamp (specs/windows-capture.md
10.6 and 10.7, specs/camera-requests.md 1.3c): T-REQ-103, T-REQ-104, T-CAP-176 to T-CAP-178 (ADR-N5HR).

Each test runs THREAD workers with the virtual clock of `capture_session`, except T-CAP-177, which calls the product
`OpenCVSource` with a stand-in capture. `PullFakeSource` (fake_source.py) is the schedule of the push fake behind a
pull read, as the OpenCV source.
"""

import re
import time

import pytest

from skellycam.tests.capture.capture_session import capture_app, capture_logs, ready_app_steps
from skellycam.tests.capture.fake_source import FakeScript, PullFakeSource

pytestmark = pytest.mark.usefixtures("no_camera_auto_exposure")

DARK = ((-12, 3), (-11, 5), (-10, 8), (-9, 12), (-8, 18), (-7, 25), (-6, 40), (-5, 60))
SLOW_AWAY_FROM_MINUS_7 = tuple((value, 28.5) for value in range(-12, -4) if value != -7)
WINDOW_LINE = re.compile(
    r"Camera (\w+): (.+) measures (\d+\.\d\d) fps at 30 fps: (\d+) frames taken in (\d+\.\d\d) s; (\d+) ms waited at "
    r"the gate; (\d+) ms waited in the read; longest gap between takes (\d+) ms")


def press(app):
    response = app.client.post("/skellycam/camera/group/exposure/auto", json=None)
    assert response.status_code == 200, response.text
    return response


def pair_scripts():
    return [FakeScript(brightness=DARK), FakeScript(brightness=DARK, rate_by_exposure=SLOW_AWAY_FROM_MINUS_7)]


def search_of(app, camera_id):
    return app.status(camera_id)["exposure_search"]


def kinds(app, camera_id):
    return [item["kind"] for item in app.status(camera_id)["warnings"]]


def test_t_req_103_a_push_pair_keeps_its_own_rates_and_its_verdicts(monkeypatch):
    """T-REQ-103, 1.3 [ADR-N5HR]: two push fakes; B is slow at each value but -7. A reads 30.00 fps at each value
    under the gate and keeps each; B keeps only -7. Both end `ready` with `add_light` (a dark image)."""
    with capture_app(monkeypatch, pair_scripts()) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        press(app)
        for camera_id in (a, b):
            app.wait_state(camera_id, "ready", "too_slow")
        trials_a, trials_b = search_of(app, a)["trials"], search_of(app, b)["trials"]
        assert [t["value"] for t in trials_a] == list(range(-12, -4))
        assert all(t["kept_rate"] and abs(t["measured_fps"] - 30.0) < 0.05 for t in trials_a), trials_a
        assert [t["value"] for t in trials_b if t["kept_rate"]] == [-7], trials_b
        assert (search_of(app, a)["chosen"], search_of(app, a)["add_light"]) == (-6, True)
        assert (search_of(app, b)["chosen"], search_of(app, b)["add_light"]) == (-7, True)
        assert (app.state(a), app.state(b)) == ("ready", "ready")
        assert "add_light" in kinds(app, a) and "add_light" in kinds(app, b)


def test_t_req_104_a_pull_pair_gives_no_rate_verdict(monkeypatch):
    """T-REQ-104, 1.3c, cap 10.6 (Q1043) [ADR-N5HR]: the pair of T-REQ-103 on the pull fake. Under the gate the rate of
    A falls under the limit where B is slow. No value is dropped or measured again, no `add_light`, result -6 for
    both, never `too_slow`; the search and the check log the measured rate."""
    with capture_logs() as logs, capture_app(monkeypatch, pair_scripts(), source_class=PullFakeSource,
                                             track=True) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        press(app)
        for camera_id in (a, b):
            app.wait_state(camera_id, "ready", "too_slow")
        trials_a = search_of(app, a)["trials"]
        assert any(t["measured_fps"] < 29.1 for t in trials_a), trials_a  # the drag of the gate happened
        for camera_id in (a, b):
            search = search_of(app, camera_id)
            assert all(t["kept_rate"] and t["first_fps"] is None for t in search["trials"]), search["trials"]
            assert (search["state"], search["chosen"], search["add_light"]) == ("done", -6, False), search
            assert "add_light" not in kinds(app, camera_id)
            assert app.state(camera_id) == "ready"
            assert "too_slow" not in [state for _, state in app.tracker.states(camera_id)]
        values = sorted(int(m.group(1)) for m in (re.fullmatch(
            r"The exposure search measures (-?\d+): \d+\.\d\d fps at 30 fps; no rate verdict on this source", line)
            for line in logs.messages()) if m)
        assert values == sorted(list(range(-12, -4)) * 2), logs.messages()

        def check_lines(camera_id):
            return [m for m in logs.messages()
                    if m.startswith(f"Camera {camera_id}: the rate check measures") and not WINDOW_LINE.fullmatch(m)]

        app.wait(lambda: check_lines(a) and check_lines(b), "the check line of each camera", timeout=10)
        for camera_id in (a, b):
            assert [re.fullmatch(rf"Camera {camera_id}: the rate check measures \d+\.\d\d fps at 30 fps; no rate "
                                 r"verdict on this source", m) is not None for m in check_lines(camera_id)] == [True]


def test_t_cap_176_the_line_of_a_failed_check(monkeypatch):
    """T-CAP-176, 10.7 (Q1045) [ADR-N5HR]: a push fake at 15 fps after a live change is `too_slow`; the check gives one
    line with the frames taken, the waits at the gate and in the read, and the longest gap."""
    with capture_logs() as logs, capture_app(monkeypatch, [FakeScript(rate_after_change=(15.0,))]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app)
        response = app.apply([app.config(camera_id, exposure=-8)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "too_slow")
        app.wait(lambda: any(WINDOW_LINE.fullmatch(m) for m in logs.messages()), "the line of 10.7", timeout=10)
        lines = [WINDOW_LINE.fullmatch(m) for m in logs.messages() if WINDOW_LINE.fullmatch(m)]
        assert len(lines) == 1, [m.group(0) for m in lines]
        cid, window, _, taken, _, gate, read, gap = lines[0].groups()
        assert (cid, window) == (camera_id, "the rate check")
        assert 29 <= int(taken) <= 32 and int(gate) == 0 and int(read) >= 1500 and 66 <= int(gap) <= 68, lines[0].group(0)


def test_t_cap_177_the_opencv_stamp_comes_after_the_retrieve(monkeypatch):
    """T-CAP-177, 10.6 (Q1044) [ADR-N5HR]: `grab()` returns at once and `retrieve()` waits 20 ms; the `arrival_ns` of
    each frame is at or after the end of its `retrieve()`."""
    import cv2
    import numpy as np

    from skellycam.core.camera.capture import opencv_source
    from skellycam.core.camera.capture.source import CaptureRequest
    from skellycam.core.camera.config.camera_config import CameraConfig

    class WaitingRetrieve:
        def __init__(self):
            self.ends = []

        def grab(self):
            return True

        def retrieve(self):
            time.sleep(0.02)
            self.ends.append(time.perf_counter_ns())
            return True, np.zeros((4, 4, 3), np.uint8)

        def get(self, prop):
            return {cv2.CAP_PROP_FPS: 30.0, cv2.CAP_PROP_FRAME_WIDTH: 4.0, cv2.CAP_PROP_FRAME_HEIGHT: 4.0}.get(prop, 0.0)

        def set(self, prop, value):
            return True

        def release(self):
            pass

    capture = WaitingRetrieve()
    monkeypatch.setattr(opencv_source, "create_cv2_video_capture", lambda config: (capture, config))
    source = opencv_source.OpenCVSource(CameraConfig(camera_id="a1b2", camera_index=0))
    source.open(CaptureRequest(camera_id="a1b2", width=4, height=4, framerate=30.0))
    try:
        stamps = [source.read_frame(1.0).arrival_ns for _ in range(5)]
    finally:
        source.close()
    assert all(stamp >= end for stamp, end in zip(stamps, capture.ends)), (stamps, capture.ends)


def test_t_cap_178_a_slow_block_of_a_pull_source_gives_no_slow_warning(monkeypatch, tmp_path):
    """T-CAP-178, 10.3, 10.6, 10.7 (Q1043) [ADR-N5HR]: a pull fake records; it delivers 20 fps for 5 s. No "slow during
    the recording" warning; the line of 10.7 for the recording block."""
    with capture_logs() as logs, capture_app(monkeypatch, [FakeScript()], source_class=PullFakeSource) as app:
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app)
        assert app.record_start(tmp_path).status_code == 200
        app.wait_clock(1.0)
        app.factory.sources[camera_id].slow_period(rate=20.0, seconds=5.0)
        app.wait_clock(7.0)
        assert app.record_stop().status_code == 200
        messages = logs.messages()
        assert not [m for m in messages if "slow during the recording" in m], messages
        assert [m for m in messages if (line := WINDOW_LINE.fullmatch(m)) and line.group(2) == "the recording block"], \
            messages
