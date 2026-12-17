"""Part 1 of specs/camera-requests.md (exposure): the tests T-REQ of code step 3 with the fake sources.

Each test runs THREAD workers with the virtual clock of `capture_session`, unless it says else. The fixture
`no_camera_auto_exposure` is the spy of T-REQ-15: no exposure set of a test in this file has `auto=True`,
except the restore at the close.
"""

import cv2
import pytest

from skellycam.core.ipc.frame_ring import ReadResult
from skellycam.tests.capture.capture_session import (
    capture_app, ready_app_steps, spy_check_anchors, too_slow_after_the_window_start)
from skellycam.tests.capture.fake_source import FakeScript

pytestmark = pytest.mark.usefixtures("no_camera_auto_exposure")


def exposure_sets(app, camera_id):
    """(auto, value) of each exposure set of the fake, in order."""
    return [(s["exposure"].auto, s["exposure"].value) for s in app.factory.logs[camera_id].settings if "exposure" in s]


def shows_a_frame(app, camera_id):
    """The camera is in the gate and its ring gives a frame to show: the lock, gate check and read of the group's
    interim relay read, which Q871 deleted."""
    group = app.group
    with group._ring_lock:
        status = group.cameras.orchestrator.camera_statuses.get(camera_id)
        reader = group.ring_readers.get(camera_id)
        return (status is not None and status.in_gate and reader is not None
                and reader.read_newest().result is ReadResult.OK)


# ---------------------------------------------------------------------------
# 1.1, 1.5: the config and the modes (T-REQ-14, T-REQ-15)
# ---------------------------------------------------------------------------

def test_t_req_14_default_config_and_the_mode_values():
    """T-REQ-14, 1.5 [G1, G6, H7]: the default of `CameraConfig()` is `AUTO`, -7, `exposure_found_at_fps` None;
    `RECOMMEND` is read as `AUTO`; each other mode value is refused."""
    from pydantic import ValidationError

    from skellycam.core.camera.config.camera_config import CameraConfig

    config = CameraConfig()
    assert (config.exposure_mode, config.exposure, config.exposure_found_at_fps) == ("AUTO", -7, None)
    assert CameraConfig(exposure_mode="RECOMMEND").exposure_mode == "AUTO"
    assert CameraConfig(exposure_mode="MANUAL").exposure_mode == "MANUAL"
    with pytest.raises(ValidationError):
        CameraConfig(exposure_mode="CAMERA")


def test_t_req_14_same_config_ignores_the_found_rate_number_and_name():
    """T-REQ-14, 1.5 [H6, AC5B]: `same_config` ignores `exposure_found_at_fps`, `camera_index` and
    `camera_name`; for `AUTO` it ignores `exposure` (the held value of the server)."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera_group.camera_group import same_config

    current = CameraConfig(camera_id="a1", camera_index=0, camera_name="one", exposure_mode="AUTO", exposure=-9,
                           exposure_found_at_fps=30.0, framerate=30.0)
    request = current.model_copy(update=dict(camera_index=3, camera_name="three", exposure_found_at_fps=None,
                                             exposure=-7))
    assert same_config(request, current)
    assert not same_config(request.model_copy(update=dict(exposure_mode="MANUAL")), current)
    assert not same_config(request.model_copy(update=dict(framerate=60.0)), current)


def test_t_req_14_the_apply_request_reads_recommend_as_auto_and_refuses_other_modes(monkeypatch):
    """T-REQ-14 [G6]: an apply request with `RECOMMEND` stores `AUTO`; `CAMERA` gets 422. A same config with
    another `camera_index` and `camera_name` makes no set call, and the new number and name are stored."""
    with capture_app(monkeypatch, [FakeScript()]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        bad = app.config(camera_id).model_dump(mode="json")
        bad["exposure_mode"] = "CAMERA"
        refused = app.client.post("/skellycam/camera/group/apply", json={"camera_configs": {camera_id: bad}})
        assert refused.status_code == 422, refused.text
        ready_app_steps(app)
        settings = len(app.factory.logs[camera_id].settings)
        same = app.apply([app.config(camera_id, camera_index=4, camera_name="renamed", exposure_found_at_fps=30.0)])
        assert same.status_code == 200, same.text
        stored = app.group.configs[camera_id]
        assert (stored.camera_index, stored.camera_name) == (4, "renamed")
        assert not [s for s in app.factory.logs[camera_id].settings[settings:] if s]
        body = app.config(camera_id).model_dump(mode="json")
        body["exposure_mode"] = "RECOMMEND"
        response = app.client.post("/skellycam/camera/group/apply", json={"camera_configs": {camera_id: body}})
        assert response.status_code == 200, response.text
        assert response.json()["camera_configs"][camera_id]["exposure_mode"] == "AUTO"


def test_t_req_15_an_auto_open_sets_its_held_value_as_a_manual_value(monkeypatch):
    """T-REQ-15, 1.3a [A7, G1]: a camera in `AUTO` held at -9 sets -9 with `auto=False` at the open (9.1 step 5).
    The camera's own auto exposure is never requested (the spy of this file)."""
    with capture_app(monkeypatch, [FakeScript()]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        response = app.apply([app.config(camera_id, exposure_mode="AUTO", exposure=-9, exposure_found_at_fps=30.0)])
        assert response.status_code == 200, response.text
        assert exposure_sets(app, camera_id)[0] == (False, -9)
        assert response.json()["camera_configs"][camera_id]["exposure_mode"] == "AUTO"


# ---------------------------------------------------------------------------
# 1.7: the OpenCV exposure on each system
# ---------------------------------------------------------------------------

def _capture():
    """A stand-in `cv2.VideoCapture` (the beartype check of the product wants the type) that keeps each call."""
    from unittest.mock import Mock

    capture = Mock(spec=cv2.VideoCapture)
    capture.get.side_effect = lambda prop: -8.0 if prop == cv2.CAP_PROP_EXPOSURE else -1
    return capture


@pytest.mark.parametrize("platform", ["win32", "linux", "darwin"])
@pytest.mark.parametrize("mode", ["MANUAL", "AUTO"])
def test_t_req_21_opencv_apply_exposure_on_each_system(monkeypatch, platform, mode):
    """T-REQ-21 (1), 1.7 [Q11, K2, AC5B]: on Linux and macOS `_apply_exposure` sets the camera's auto exposure for
    `MANUAL` and `AUTO`. On Windows `AUTO` makes no exposure call (the loop sets the held value, then searches),
    and `MANUAL` sets the manual value."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.opencv.opencv_helpers import opencv_apply_config as module

    monkeypatch.setattr(module.sys, "platform", platform)
    capture = _capture()
    module._apply_exposure(capture, CameraConfig(exposure_mode=mode, exposure=-8))
    calls = [c.args for c in capture.set.call_args_list]
    if platform != "win32":
        assert calls == [(cv2.CAP_PROP_AUTO_EXPOSURE, module.AUTO_EXPOSURE_SETTING)]
    elif mode == "AUTO":
        assert calls == []
    else:
        assert calls == [(cv2.CAP_PROP_AUTO_EXPOSURE, module.MANUAL_EXPOSURE_SETTING),
                                 (cv2.CAP_PROP_EXPOSURE, -8.0)]


@pytest.mark.parametrize("platform", ["win32", "linux", "darwin"])
def test_opencv_source_forces_auto_exposure_on_linux_and_macos_only(monkeypatch, platform):
    """1.7 [AC5B]: the OpenCV source sets the camera's auto exposure on Linux and macOS for each set; on Windows a
    manual set stays manual. It searches only on Windows."""
    from skellycam.core.camera.capture import opencv_source
    from skellycam.core.camera.capture.source import ControlSetting
    from skellycam.core.camera.config.camera_config import CameraConfig

    monkeypatch.setattr(opencv_source.sys, "platform", platform)
    source = opencv_source.OpenCVSource(CameraConfig())
    source._capture = _capture()
    readback = source.set_controls({"exposure": ControlSetting(auto=False, value=-8)})
    assert readback["exposure"].auto is (platform != "win32")
    assert source.searches is (platform == "win32")


# ---------------------------------------------------------------------------
# 1.3b, 1.4: the search at an open (T-REQ-06, 12, 18, 19, 42 to 47, 62 to 65, 68, 74)
# ---------------------------------------------------------------------------

MODEL = ((-12, 10), (-11, 20), (-10, 40), (-9, 70), (-8, 110), (-7, 150), (-6, 190), (-5, 230))  # T-REQ-01
SEARCH = [(False, value) for value in range(-12, -4)]
SLOW_TEXT = "Camera is slow. Try adding more light"


def auto(app, camera_id, **changes):
    return app.config(camera_id, **{"exposure_mode": "AUTO", **changes})


def group_state(app):
    return next(iter(app.manager.to_state_dict()["camera_groups"].values()))


def run_of_states(app, camera_id):
    """The states of the tracker, with each run of one state as one item."""
    states = [state for _, state in app.tracker.states(camera_id)]
    return [state for i, state in enumerate(states) if i == 0 or states[i - 1] != state]


def wait_run_end(app, camera_id, state):
    """Wait (bounded) until the tracker saw `state` as the last state of the camera. The tracker keeps a state only
    at the next read of a fake, so it can be one state behind the status when `wait_state` returns."""
    app.wait(lambda: run_of_states(app, camera_id)[-1:] == [state], f"the tracker sees camera {camera_id} {state}")


def open_sets(app, camera_id):
    """The first exposure set of each open, from the events of the fake."""
    firsts, opened = [], False
    for name, _, detail in app.factory.logs[camera_id].events:
        if name == "open":
            opened = True
        elif name == "set_controls" and opened and "exposure" in detail:
            firsts.append((detail["exposure"].auto, detail["exposure"].value))
            opened = False
    return firsts


def search_sets_after(app, camera_id, index):
    return [(s["exposure"].auto, s["exposure"].value) for s in app.factory.logs[camera_id].settings[index:]
            if "exposure" in s]


def test_t_req_06_a_connect_in_auto_answers_in_adjusting_and_searches(monkeypatch):
    """T-REQ-06, 1.3b [G1, G2, B1, H1, B20]: one set of -7 at step 5; no start-up rate check; the states
    `starting`, `waiting`, `adjusting`, `checking`, `ready`; the apply answers when the camera is `adjusting`
    (the fake holds its frames after the first set of the search), with -7 and `exposure_found_at_fps` None;
    then the sets -12 to -5, then -9; open count 1; the ring gets frames during the search; the live state holds
    `AUTO`, -9, 30 and `exposure_search.count` 1."""
    from skellycam.tests.capture.capture_session import Spies

    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, hold_first_change=True)], track=True) as app:
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        app.detect()
        response = app.apply([auto(app, camera_id)])
        assert response.status_code == 200, response.text
        assert app.state(camera_id) == "adjusting"
        config = response.json()["camera_configs"][camera_id]
        assert (config["exposure_mode"], config["exposure"], config["exposure_found_at_fps"]) == ("AUTO", -7, None)
        assert app.status(camera_id)["exposure_search"]["state"] == "running"
        app.factory.sources[camera_id].release()
        app.wait_state(camera_id, "ready")
        assert exposure_sets(app, camera_id) == [(False, -7)] + SEARCH + [(False, -9)]
        assert app.factory.logs[camera_id].opens.value == 1
        wait_run_end(app, camera_id, "ready")
        assert run_of_states(app, camera_id) == ["starting", "waiting", "adjusting", "checking", "ready"]
        sets = [t for name, t, detail in app.factory.logs[camera_id].events if name == "set_controls" and detail]
        assert any(sets[1] < e["arrival_ns"] < sets[-1] for e in spies.of("jpeg")), "no ring frame in the search"
        state = group_state(app)
        held = state["configs"][camera_id]
        assert (held["exposure_mode"], held["exposure"], held["exposure_found_at_fps"]) == ("AUTO", -9, 30.0)
        search = state["cameras"][camera_id]["status"]["exposure_search"]
        assert (search["state"], search["chosen"], search["count"], search["reason"]) == ("done", -9, 1, None)


def test_t_req_12_and_74_each_open_sets_the_held_value_then_searches(monkeypatch):
    """T-REQ-12 and T-REQ-74, 1.3a [A8, G1], 1.5 [B20]: a connect, a reopen by a size change, a reopen by a rate
    change (the requests hold `exposure` -5), "apply again" after a failed open, and an unselect and a reselect.
    Each open sets the held value -9 first, then searches; each ends with -9 found at its mode rate;
    `exposure_search.count` is 1 to 5; a new group starts at 1."""
    modes = ((640, 480, 30, 1, "MJPG"), (1280, 720, 30, 1, "MJPG"), (640, 480, 60, 1, "MJPG"))
    script = FakeScript(modes=modes, brightness=MODEL, fail_opens=(4,))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()

        def step(config, count, rate, retry=()):
            response = app.apply([config], retry=retry)
            assert response.status_code == 200, response.text
            app.wait_state(camera_id, "ready")
            held = group_state(app)["configs"][camera_id]
            search = app.status(camera_id)["exposure_search"]
            assert (held["exposure"], held["exposure_found_at_fps"], search["count"]) == (-9, rate, count), held

        held = dict(exposure=-9, exposure_found_at_fps=30.0)
        step(auto(app, camera_id, **held), 1, 30.0)
        step(auto(app, camera_id, width=1280, height=720, exposure=-5), 2, 30.0)
        step(auto(app, camera_id, framerate=60.0, exposure=-5), 3, 60.0)
        failed = app.apply([auto(app, camera_id, exposure=-5)])
        assert failed.status_code == 200 and camera_id in failed.json()["camera_failures"], failed.text
        step(auto(app, camera_id, exposure=-9, exposure_found_at_fps=60.0), 4, 30.0, retry=[camera_id])  # [Z7F3]
        assert app.apply([auto(app, camera_id, use_this_camera=False)]).status_code == 200
        step(auto(app, camera_id, exposure=-9), 5, 30.0)
        assert open_sets(app, camera_id) == [(False, -9)] * 5  # open 4 failed before its set
        app.client.delete("/skellycam/camera/group/close/all")
        step(auto(app, camera_id, **held), 1, 30.0)


def test_t_req_19_the_server_reason_of_a_slow_camera_in_manual(monkeypatch):
    """T-REQ-19 (the `MANUAL` cameras), 1.5a [G3, H5, B8]: a camera in `MANUAL` that fails the start-up rate check
    at 60 fps gets the reason `declared 60.00 fps, measured ... fps. Camera is slow. Try adding more light`, to the
    character, with no ` Or choose 30 fps.`. T-CAP-18 holds the case at 30 fps. The fall back of 2.4 follows, so the
    test reads the reason at 60 fps in the log line of the failure (2.4a item 8)."""
    import re

    from skellycam.tests.capture.capture_session import capture_logs

    with capture_logs() as logs, capture_app(monkeypatch, [FakeScript(modes=((640, 480, 60, 1, "MJPG"),), rate=51.5)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([app.config(camera_id)]).status_code == 200
        app.wait_state(camera_id, "failed")
        line = re.escape(f"Camera {camera_id} failed during rate check: ")
        assert [m for m in logs.messages() if re.fullmatch(
            line + r"declared 60\.00 fps, measured \d+\.\d\d fps\. " + re.escape(SLOW_TEXT), m)], logs.messages()


def test_t_req_44_a_failed_search_at_an_open_keeps_the_camera(monkeypatch):
    """T-REQ-44 and T-REQ-19 (the `AUTO` camera), 1.3b [H3], 1.5a: the generic camera (25.76 fps at each value)
    in `AUTO` held at -7 found at 30: no `failed` state and no start-up reason; the search fails with
    `exposure_search_failed`; the last set is -7; `exposure_found_at_fps` stays 30; the check gives `too_slow`;
    the camera keeps its preview."""
    with capture_app(monkeypatch, [FakeScript(rate=25.76, brightness=MODEL)]) as app:
        generic = app.factory.camera_ids[0]
        app.detect()
        response = app.apply([auto(app, generic, exposure=-7, exposure_found_at_fps=30.0)])
        assert response.status_code == 200 and not response.json()["camera_failures"], response.text
        app.wait_state(generic, "too_slow", "failed")
        status = app.status(generic)
        assert status["state"] == "too_slow" and status["failure"] is None, status
        assert status["exposure_search"]["reason"] == "no-value-kept-rate"
        assert exposure_sets(app, generic)[-1] == (False, -7)
        assert group_state(app)["configs"][generic]["exposure_found_at_fps"] == 30.0
        items = [w for w in status["warnings"] if w["kind"] == "exposure_search_failed"]
        assert items == [{"kind": "exposure_search_failed", "camera_ids": [generic], "control": "exposure",
                          "text": f"Camera {generic}: the exposure search failed: no exposure from -12 to -5 keeps "
                                  f"30 fps. The exposure is -7 again."}]
        assert shows_a_frame(app, generic)


def test_t_req_42_cameras_that_open_together_search_together(monkeypatch, tmp_path):
    """T-REQ-42, 1.3b [G2, B1, H1]: three fakes in `AUTO`, one opens 1 s later. No camera is `adjusting` before
    the last leaves `starting`; the apply answers with the three in `adjusting`; a record start gets 409 that
    names each camera and `adjusting`; `exposure_search.state` is `running`; the live state holds the three
    results after the searches."""
    brighter = tuple((value, min(gray + 40, 255)) for value, gray in MODEL)
    scripts = [FakeScript(brightness=MODEL, hold_first_change=True),
               FakeScript(brightness=brighter, hold_first_change=True),
               FakeScript(brightness=MODEL, hold_first_change=True, open_delay_s=1.0)]
    with capture_app(monkeypatch, scripts, track=True) as app:
        ids = app.factory.camera_ids
        app.detect()
        response = app.apply([auto(app, camera_id) for camera_id in ids])
        assert response.status_code == 200, response.text
        assert [app.state(camera_id) for camera_id in ids] == ["adjusting"] * 3
        assert all(app.status(camera_id)["exposure_search"]["state"] == "running" for camera_id in ids)
        last_waiting = app.tracker.first(ids[2], "waiting")
        assert all(app.tracker.first(camera_id, "adjusting") >= last_waiting for camera_id in ids)
        refused = app.record_start(tmp_path)
        assert refused.status_code == 409, refused.text
        assert all(f"camera {camera_id} is adjusting" in refused.text for camera_id in ids), refused.text
        for camera_id in ids:
            app.factory.sources[camera_id].release()
        for camera_id in ids:
            app.wait_state(camera_id, "ready")
        configs = group_state(app)["configs"]
        assert [configs[camera_id]["exposure"] for camera_id in ids] == [-9, -10, -9]


def test_t_req_43_a_reselected_camera_searches_alone(monkeypatch, tmp_path):
    """T-REQ-43, 1.3b [H2]: three fakes `ready` in `AUTO`; the third is unselected, then selected again. Only the
    third camera searches; the two others get no set call and stay `ready`; a record start during the search
    gets 409 that names the third camera."""
    scripts = [FakeScript(brightness=MODEL), FakeScript(brightness=MODEL),
               FakeScript(brightness=MODEL, hold_first_change=True)]
    with capture_app(monkeypatch, scripts) as app:
        ids = app.factory.camera_ids
        app.detect()
        assert app.apply([auto(app, camera_id) for camera_id in ids]).status_code == 200
        app.factory.sources[ids[2]].release()
        for camera_id in ids:
            app.wait_state(camera_id, "ready")
        assert app.apply([auto(app, ids[2], use_this_camera=False)]).status_code == 200
        before = {camera_id: len(app.factory.logs[camera_id].settings) for camera_id in ids[:2]}
        response = app.apply([auto(app, ids[2])])
        assert response.status_code == 200 and app.state(ids[2]) == "adjusting", response.text
        refused = app.record_start(tmp_path)
        assert refused.status_code == 409 and f"camera {ids[2]} is adjusting" in refused.text, refused.text
        app.factory.sources[ids[2]].release()
        app.wait_state(ids[2], "ready")
        for camera_id in ids[:2]:
            assert not [s for s in app.factory.logs[camera_id].settings[before[camera_id]:] if s]
            assert app.state(camera_id) == "ready"


def test_t_req_43_an_added_camera_searches_alone(monkeypatch, tmp_path):
    """T-REQ-43, 1.3b [H2] (must 6 of ADR-H6MG): two fakes `ready` in `AUTO`, held at -9 and -8; a third that was
    never in the group is added (a spare place, windows-capture.md 11.3). Only the third camera searches; the two
    others get no set call and keep their search count; a record start during the search gets 409
    that names the third camera."""
    scripts = [FakeScript(brightness=MODEL), FakeScript(brightness=MODEL),
               FakeScript(brightness=MODEL, hold_first_change=True)]
    with capture_app(monkeypatch, scripts) as app:
        ids = app.factory.camera_ids
        app.detect()
        held = [auto(app, ids[0], exposure=-9, exposure_found_at_fps=30.0),
                auto(app, ids[1], exposure=-8, exposure_found_at_fps=30.0)]
        assert app.apply(held).status_code == 200
        for camera_id in ids[:2]:
            app.wait_state(camera_id, "ready")
        statuses = app.group.cameras.orchestrator.camera_statuses
        before = {camera_id: len(app.factory.logs[camera_id].settings) for camera_id in ids[:2]}
        counts = {camera_id: statuses[camera_id].search_count.value for camera_id in ids[:2]}
        response = app.apply([auto(app, ids[2])])
        assert response.status_code == 200 and app.state(ids[2]) == "adjusting", response.text
        refused = app.record_start(tmp_path)
        assert refused.status_code == 409 and f"camera {ids[2]} is adjusting" in refused.text, refused.text
        app.factory.sources[ids[2]].release()
        app.wait_state(ids[2], "ready")
        assert statuses[ids[2]].search_count.value == 1
        for camera_id in ids[:2]:
            assert not [s for s in app.factory.logs[camera_id].settings[before[camera_id]:] if s]
            assert app.state(camera_id) == "ready"
            assert statuses[camera_id].search_count.value == counts[camera_id]


MODES_60 = ((640, 480, 30, 1, "MJPG"), (640, 480, 60, 1, "MJPG"))


def test_t_req_118_a_rate_change_with_a_dead_camera_in_the_group(monkeypatch):
    """T-REQ-118, 1.8 (Q1053) [ADR-6YX0, proposed], from the reviewer's probe: a group at 60 fps holds a `dead` camera.
    A tick of a camera at 30 fps that sends only the live camera at 30 fps gets 422: the server counts the `dead`
    camera at 60 fps. With the `dead` camera also at 30 fps: 200; it stays `dead` with no new open and its config
    takes 30 fps; the new camera joins."""
    scripts = [FakeScript(modes=MODES_60), FakeScript(modes=MODES_60, removed_after_frame=120), FakeScript()]
    with capture_app(monkeypatch, scripts) as app:
        good, dead, slow = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(good, framerate=60.0), app.config(dead, framerate=60.0)]).status_code == 200
        app.wait_state(good, "ready")
        app.wait_state(dead, "dead")
        opens = app.factory.logs[dead].opens.value
        refused = app.apply([app.config(slow, framerate=30.0), app.config(good, framerate=30.0)])
        assert refused.status_code == 422, refused.text
        response = app.apply([app.config(slow, framerate=30.0), app.config(good, framerate=30.0),
                              app.config(dead, framerate=30.0)])
        assert response.status_code == 200, response.text
        assert [item["camera_ids"] for item in response.json()["warnings"] if item["kind"] == "camera_not_retried"] == [[dead]]
        assert app.state(dead) == "dead" and app.factory.logs[dead].opens.value == opens
        assert app.group.configs[dead].framerate == 30.0
        app.wait_state(slow, "ready")


def closes(app, camera_id):
    return [name for name, _, _ in app.factory.logs[camera_id].events].count("close")


def test_t_req_216_a_second_retry_of_a_camera_that_starts_again_does_nothing(monkeypatch):
    """T-REQ-216, 1.8 [U Q1708] [ADR-J3FH] item 1.8: two clients (the app and a browser tab) each send the reopen of
    one `dead` camera after a rescan. The first retry opens it again; the second, while the camera starts or streams,
    neither closes nor opens it and does not fail."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        ready_app_steps(app)
        alive, dying = app.factory.camera_ids
        app.factory.sources[dying].stop_now()
        app.wait_state(dying, "dead")
        configs = [app.config(cid) for cid in app.factory.camera_ids]
        assert app.apply(configs, retry=[dying]).status_code == 200
        assert app.state(dying) not in ("failed", "dead")
        before = (app.factory.logs[dying].opens.value, closes(app, dying), app.factory.logs[alive].opens.value)
        second = app.apply(configs, retry=[dying])
        assert second.status_code == 200, second.text
        assert not second.json()["camera_failures"], second.text
        assert (app.factory.logs[dying].opens.value, closes(app, dying), app.factory.logs[alive].opens.value) == before
        app.wait_state(dying, "ready")


def test_t_req_217_an_apply_that_carries_a_dead_camera_absent_from_the_detection_leaves_it_alone(monkeypatch):
    """T-REQ-217, 1.8 [U Q1708] [ADR-J3FH] item 1.9: a camera is `dead` and the last detection no longer lists it (an
    unplug). An apply for the other camera (a settings change, or the real-time start of a host, which sends each
    ticked config) carries the config of the `dead` camera, with no `retry_camera_ids`. The answer is 200; it names
    the `dead` camera only in `camera_failures` and the warning `camera_not_retried`; the `dead` camera stays `dead` with no open and no close; the other camera takes the change."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        ready_app_steps(app)
        alive, dying = app.factory.camera_ids
        app.factory.sources[dying].stop_now()
        app.wait_state(dying, "dead")
        present = app.factory.device_infos
        monkeypatch.setattr(app.factory, "device_infos", lambda: [i for i in present() if i.camera_id != dying])
        assert [camera["camera_id"] for camera in app.detect()["cameras"]] == [alive]
        before = (app.factory.logs[dying].opens.value, closes(app, dying), closes(app, alive))
        response = app.apply([app.config(alive, exposure=-8), app.config(dying)])
        assert response.status_code == 200, response.text
        # the answer names the `dead` camera with its reason, as each answer does [Z7F3]; it is no failure of this request
        assert list(response.json()["camera_failures"]) == [dying], response.text
        assert [item["kind"] for item in response.json()["warnings"]] == ["camera_not_retried"], response.text
        assert [item["camera_ids"] for item in response.json()["warnings"]] == [[dying]]
        assert app.state(dying) == "dead"
        assert (app.factory.logs[dying].opens.value, closes(app, dying), closes(app, alive)) == before
        assert app.group.configs[alive].exposure == -8


def _dead_and_closed(app):
    """Two cameras streaming; the second goes `dead` (its device stops), and the user closes its tile (an untick)."""
    ready_app_steps(app)
    alive, dying = app.factory.camera_ids
    app.factory.sources[dying].stop_now()
    app.wait_state(dying, "dead")
    assert app.apply([app.config(dying, use_this_camera=False)]).status_code == 200
    return alive, dying


def _unplug(app, monkeypatch, camera_id):
    """The detection no longer lists the camera; give back the function that lists it again (the replug)."""
    present = app.factory.device_infos
    monkeypatch.setattr(app.factory, "device_infos", lambda: [i for i in present() if i.camera_id != camera_id])
    return lambda: monkeypatch.setattr(app.factory, "device_infos", present)


def _not_retried(response):
    return [item["camera_ids"] for item in response.json()["warnings"] if item["kind"] == "camera_not_retried"]


def test_t_req_225_a_tick_after_a_replug_opens_a_dead_camera_that_the_user_closed(monkeypatch):
    """T-REQ-225, 1.8 [U Q1711]: a `dead` camera that the user closed, then a detection that does not list it and one
    that lists it again (a replug). A tick (an apply with no retry) opens it: no `camera_not_retried`, one more open,
    and the camera streams."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        _, dying = _dead_and_closed(app)
        replug = _unplug(app, monkeypatch, dying)
        app.detect()
        replug()
        app.detect()
        opens = app.factory.logs[dying].opens.value
        response = app.apply([app.config(dying)])
        assert response.status_code == 200, response.text
        assert _not_retried(response) == [], response.text
        app.wait_state(dying, "ready")
        assert app.factory.logs[dying].opens.value == opens + 1


def test_t_req_226_a_removal_notice_before_the_failure_and_a_detection_count_as_a_replug(monkeypatch):
    """T-REQ-226, 1.8 [U Q1711]: the other order of T-REQ-225. While the camera streams, the device notice of its
    removal names its link; then it goes `dead`, the user closes it, and a detection lists it. A tick opens it: the
    mark means that the device left and came back since the last open attempt, whatever the order of the failure."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        ready_app_steps(app)
        _, dying = app.factory.camera_ids
        link = next(i.path for i in app.factory.device_infos() if i.camera_id == dying)
        app.manager.device_changed(removed=frozenset({link.lower()}))
        app.factory.sources[dying].stop_now()
        app.wait_state(dying, "dead")
        assert app.apply([app.config(dying, use_this_camera=False)]).status_code == 200
        app.detect()
        response = app.apply([app.config(dying)])
        assert response.status_code == 200, response.text
        assert _not_retried(response) == [], response.text
        app.wait_state(dying, "ready")


def test_t_req_227_with_no_replug_a_tick_keeps_a_dead_camera_dead(monkeypatch):
    """T-REQ-227, 1.8 [U Q1078, Q1711], the wedge rule: a `dead` camera that the user closed and that no detection
    and no notice saw leave. A detection that lists it, then a tick: it stays `dead`, with `camera_not_retried` and no
    open."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        _, dying = _dead_and_closed(app)
        app.detect()
        opens = app.factory.logs[dying].opens.value
        response = app.apply([app.config(dying)])
        assert response.status_code == 200, response.text
        assert _not_retried(response) == [[dying]]
        assert app.state(dying) == "dead" and app.factory.logs[dying].opens.value == opens


def test_t_req_228_a_replug_opens_on_one_tick_only(monkeypatch):
    """T-REQ-228, 1.8 [U Q1711]: after T-REQ-225 the camera streams and goes `dead` again, with no new replug. An untick
    and a tick keep it `dead`: the replug served one open."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        _, dying = _dead_and_closed(app)
        replug = _unplug(app, monkeypatch, dying)
        app.detect()
        replug()
        app.detect()
        assert app.apply([app.config(dying)]).status_code == 200
        app.wait_state(dying, "ready")
        app.factory.sources[dying].stop_now()
        app.wait_state(dying, "dead")
        assert app.apply([app.config(dying, use_this_camera=False)]).status_code == 200
        app.detect()
        opens = app.factory.logs[dying].opens.value
        response = app.apply([app.config(dying)])
        assert _not_retried(response) == [[dying]], response.text
        assert app.state(dying) == "dead" and app.factory.logs[dying].opens.value == opens


def test_t_req_229_an_apply_for_another_camera_does_not_open_a_ticked_dead_camera_after_a_replug(monkeypatch):
    """T-REQ-229, 1.8 [U Q1708, Q1711]: a `dead` camera that stays ticked (in the group) is unplugged and plugged in
    again. An apply for the other camera that carries its config, with no retry, leaves it `dead`: only the reopen
    after an unplug (a retry) or the user opens it, and a tick is the select of a camera that is not in the group."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        ready_app_steps(app)
        alive, dying = app.factory.camera_ids
        app.factory.sources[dying].stop_now()
        app.wait_state(dying, "dead")
        replug = _unplug(app, monkeypatch, dying)
        app.detect()
        replug()
        app.detect()
        opens = app.factory.logs[dying].opens.value
        response = app.apply([app.config(alive, exposure=-8), app.config(dying)])
        assert response.status_code == 200, response.text
        assert _not_retried(response) == [[dying]]
        assert app.state(dying) == "dead" and app.factory.logs[dying].opens.value == opens


def test_t_req_230_an_open_after_a_replug_ends_the_mark(monkeypatch):
    """T-REQ-230, 1.8 [U Q1711]: a closed healthy camera is unplugged and plugged in again, then a tick opens it (a plain
    open). It streams, then goes `dead` with no new replug. An untick and a tick keep it `dead`: each open attempt ends
    the mark."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        ready_app_steps(app)
        _, cam = app.factory.camera_ids
        assert app.apply([app.config(cam, use_this_camera=False)]).status_code == 200
        replug = _unplug(app, monkeypatch, cam)
        app.detect()
        replug()
        app.detect()
        assert app.apply([app.config(cam)]).status_code == 200
        app.wait_state(cam, "ready")
        app.factory.sources[cam].stop_now()
        app.wait_state(cam, "dead")
        assert app.apply([app.config(cam, use_this_camera=False)]).status_code == 200
        opens = app.factory.logs[cam].opens.value
        response = app.apply([app.config(cam)])
        assert _not_retried(response) == [[cam]], response.text
        assert app.state(cam) == "dead" and app.factory.logs[cam].opens.value == opens


def test_t_req_231_a_detection_that_fails_marks_no_camera_gone(monkeypatch):
    """T-REQ-231, 1.8 [U Q1711]: a `dead` camera that the user closed; a detection that raises (it lists no camera),
    then a detection that lists each camera. A tick keeps the camera `dead`: only a detection that completed and did
    not list the device, or a removal notice, tells that the device left."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        _, dying = _dead_and_closed(app)
        present = app.factory.device_infos

        def broken():
            raise RuntimeError("the device list failed")
        monkeypatch.setattr(app.factory, "device_infos", broken)
        assert app.client.post("/skellycam/camera/detect").status_code == 500
        monkeypatch.setattr(app.factory, "device_infos", present)
        app.detect()
        opens = app.factory.logs[dying].opens.value
        response = app.apply([app.config(dying)])
        assert _not_retried(response) == [[dying]], response.text
        assert app.state(dying) == "dead" and app.factory.logs[dying].opens.value == opens


def test_t_req_45_manual_never_searches(monkeypatch):
    """T-REQ-45, 1.3b [G1]: one fake in `MANUAL -6`: a connect and a reopen by a rate change. No search; one set
    of -6 at each open; the start-up rate check judges each open; `waiting`, then `ready`."""
    modes = ((640, 480, 30, 1, "MJPG"), (640, 480, 60, 1, "MJPG"))
    with capture_app(monkeypatch, [FakeScript(modes=modes)], track=True) as app:
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, exposure=-6)])
        assert app.apply([app.config(camera_id, exposure=-6, framerate=60.0)]).status_code == 200
        app.wait_state(camera_id, "ready")
        assert open_sets(app, camera_id) == [(False, -6), (False, -6)]
        assert set(exposure_sets(app, camera_id)) == {(False, -6)}  # also the restore at the close of the reopen
        assert "adjusting" not in run_of_states(app, camera_id)
        status = app.status(camera_id)
        assert status["exposure_search"] is None and status["measured_fps"], status


def test_t_req_46_the_ready_limit_ends_at_the_warm_up(monkeypatch):
    """T-REQ-46, 1.3b [B3]: the warm-up ends about 4 s after the open, and the search takes about 13 s (-9 kept,
    each other value slow). The camera does not fail with "not ready in 15 s"; the search ends with -9."""
    slow = tuple((value, 15.0) for value in range(-12, -4) if value != -9)
    script = FakeScript(brightness=MODEL, rate_by_exposure=slow, open_delay_s=1.0)
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, exposure=-9)]).status_code == 200
        app.wait_state(camera_id, "ready", "failed", "too_slow")
        status = app.status(camera_id)
        assert status["state"] == "ready" and status["failure"] is None, status
        assert status["exposure_search"]["chosen"] == -9


def test_a_slow_hand_over_to_the_control_thread_takes_no_virtual_time(monkeypatch):
    """The test clock (CI run 45278395951, ubuntu-24.04; reproduced in WSL on 2 cores): the control thread does
    each set of the search. It does not wait on the virtual clock. A hand-over of 20 ms of real time (the GIL
    on a busy runner) must take no virtual time, else the search of T-REQ-46 passes its limit of 20 s."""
    import time

    from skellycam.core.camera.capture import camera_loop

    search_set = camera_loop._ControlThread._search_set

    def late_search_set(self, value):
        time.sleep(0.02)
        search_set(self, value)

    monkeypatch.setattr(camera_loop._ControlThread, "_search_set", late_search_set)
    slow = tuple((value, 15.0) for value in range(-12, -4) if value != -9)
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, rate_by_exposure=slow)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, exposure=-9)]).status_code == 200
        app.wait_state(camera_id, "ready", "failed", "too_slow")
        search = app.status(camera_id)["exposure_search"]
        assert (search["state"], search["chosen"], len(search["trials"])) == ("done", -9, 8), search


def test_t_req_47_the_state_route_gives_the_live_state(monkeypatch):
    """T-REQ-47, 1.5 [H1, B15, K1]: a client with no websocket reads `GET /camera/group/state` from the apply to
    the end of the check. Each body equals `to_state_dict()` of the same read; the camera is `adjusting` with
    `exposure_search.state` `running`, then `ready`; the last read holds -9 and 30; no body has `paused`."""
    import json

    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, hold_first_change=True)]) as app:
        camera_id = app.factory.camera_ids[0]
        hooked = []
        to_state_dict = app.manager.to_state_dict

        def hook():
            hooked.append(to_state_dict())
            return hooked[-1]

        monkeypatch.setattr(app.manager, "to_state_dict", hook)
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        bodies = []

        def read():
            response = app.client.get("/skellycam/camera/group/state")
            assert response.status_code == 200, response.text
            bodies.append(response.json())
            assert json.loads(json.dumps(hooked[-1], default=str)) == bodies[-1]
            return next(iter(bodies[-1]["camera_groups"].values()))

        first = read()["cameras"][camera_id]["status"]
        assert (first["state"], first["exposure_search"]["state"]) == ("adjusting", "running")
        app.factory.sources[camera_id].release()
        app.wait(lambda: read()["cameras"][camera_id]["status"]["state"] == "ready", "ready in the state route")
        last = next(iter(bodies[-1]["camera_groups"].values()))["configs"][camera_id]
        assert (last["exposure"], last["exposure_found_at_fps"]) == (-9, 30.0)
        assert '"paused":' not in json.dumps(bodies)


def test_t_req_62_an_unselect_and_a_close_during_a_search(monkeypatch):
    """T-REQ-62, 1.9 [H3]: two fakes `adjusting` at an open. The unselected camera closes, its search stops with
    the reason `camera-closed`, and it gets no set of its old value: only the restore of the close. The other
    search goes on until the group closes, with no set of its own after that."""
    scripts = [FakeScript(brightness=MODEL, hold_first_change=True) for _ in range(2)]
    with capture_app(monkeypatch, scripts) as app:
        first, second = app.factory.camera_ids
        app.detect()
        assert app.apply([auto(app, first), auto(app, second)]).status_code == 200
        app.factory.sources[first].release()
        response = app.apply([auto(app, first, use_this_camera=False)])
        assert response.status_code == 200, response.text
        removed = app.group.cameras.removed_statuses[first].serialize()["exposure_search"]
        assert (removed["state"], removed["reason"]) == ("failed", "camera-closed")
        app.factory.sources[second].release()
        app.wait(lambda: len(exposure_sets(app, second)) >= 4, "the search of the other camera runs")
        assert app.state(second) == "adjusting"
        app.client.delete("/skellycam/camera/group/close/all")
    for camera_id in (first, second):
        log = app.factory.logs[camera_id]
        close = [t for name, t, _ in log.events if name == "close"][-1]
        sets = [(t, d["exposure"]) for name, t, d in log.events if name == "set_controls" and "exposure" in d]
        assert all(t >= close or s.value in range(-12, -4) for t, s in sets[1:]), sets
        assert not [s for t, s in sets if t >= close and s.value == -7], "the search set its old value"


def test_t_req_63_a_hung_set_of_the_search_ends_the_camera_with_no_restore(monkeypatch):
    """T-REQ-63, 1.3 item 7: a set call of the search hangs. The camera dies by 6.6, and no restore set comes."""
    script = FakeScript(brightness=MODEL, hold_first_change=True, hang_at="set_controls")
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        log = app.factory.logs[camera_id]
        log.arm_hang()
        app.factory.sources[camera_id].release()
        app.wait_state(camera_id, "dead")
        app.wait(lambda: app.status(camera_id)["closed"], "the camera ends")
        assert app.status(camera_id)["failure"]["code"] == "hung", app.status(camera_id)["failure"]
    names = log.names()
    assert "set_controls" not in names[names.index("hang") + 1:], "a set came after the hang"


def test_t_req_64_no_control_read_during_a_search(monkeypatch):
    """T-REQ-64, 1.3 [A4]: the read each second (`set_controls({})`) waits while the search runs, and comes again
    after it. The fake holds its frames for 1.5 s (real time) after the first set of the search."""
    import time

    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, hold_first_change=True)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        time.sleep(1.5)
        app.factory.sources[camera_id].release()
        app.wait_state(camera_id, "ready")
        settings = app.factory.logs[camera_id].settings
        app.wait(lambda: not settings[-1], "a read after the search")
        first = next(i for i, s in enumerate(settings) if s.get("exposure") and s["exposure"].value == -12)
        last = next(i for i, s in enumerate(settings) if i > first and s.get("exposure") and s["exposure"].value == -5)
        assert all(settings[first:last + 2]), "a control read came during the search"  # + 2: the set of the result


def test_t_req_65_a_frame_that_waits_at_the_gate_gives_no_early_decision(monkeypatch):
    """T-REQ-65, 1.3, 10.2 agent 88: two push fakes at 30 fps search at the same time; B delivers 15 fps at -6 and
    -5. The trials of A keep the rate at each value."""
    scripts = [FakeScript(brightness=MODEL), FakeScript(brightness=MODEL, rate_by_exposure=((-6, 15.0), (-5, 15.0)))]
    with capture_app(monkeypatch, scripts) as app:
        a, b = app.factory.camera_ids
        app.detect()
        assert app.apply([auto(app, a), auto(app, b)]).status_code == 200
        app.wait(lambda: app.status(a)["exposure_search"]["state"] == "done"
                 and app.status(b)["exposure_search"]["state"] == "done", "the two searches end")
        assert [t["kept_rate"] for t in app.status(a)["exposure_search"]["trials"]] == [True] * 8
        assert [t["kept_rate"] for t in app.status(b)["exposure_search"]["trials"]][-2:] == [False, False]


def test_t_req_18_a_camera_removed_during_its_search(monkeypatch):
    """T-REQ-18 (at an open), 1.9: two fakes search; one gives device removed during its search. That camera is
    `dead`, with no restore set; the other ends its search."""
    scripts = [FakeScript(brightness=MODEL), FakeScript(brightness=MODEL, removed_after_frame=150)]
    with capture_app(monkeypatch, scripts) as app:
        good, removed = app.factory.camera_ids
        app.detect()
        assert app.apply([auto(app, good), auto(app, removed)]).status_code == 200
        app.wait_state(removed, "dead")
        app.wait_state(good, "ready")
        log = app.factory.logs[removed]
        app.wait(lambda: log.closes.value == 1, "the close of the removed camera")
        close = [t for name, t, _ in log.events if name == "close"][-1]
        assert not [d for name, t, d in log.events if name == "set_controls" and d and t >= close]
        assert app.status(good)["exposure_search"]["state"] == "done"
        status = app.status(removed)  # [GEH0]: its own failure code, not `camera-closed`
        assert status["exposure_search"]["reason"] == status["failure"]["code"] != "camera-closed", status


def test_t_req_68_add_light_stays_until_the_next_exposure_change(monkeypatch, tmp_path):
    """T-REQ-68 (the parts of code step 3), 1.5 [AC5B]: a search at an open ends with `add_light`. The item stays
    after an apply with the same config and after a record start and stop; it goes after an apply with
    `MANUAL -7`."""
    dark = tuple((value, 50 - 5 * (-5 - value)) for value in range(-12, -4))
    with capture_app(monkeypatch, [FakeScript(brightness=dark)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready")

        def kinds():
            return [w["kind"] for w in app.status(camera_id)["warnings"]]

        item = next(w for w in app.status(camera_id)["warnings"] if w["kind"] == "add_light")
        assert item["text"].startswith(f"Camera {camera_id}: add light. At 30 fps the brightest exposure")
        assert app.apply([auto(app, camera_id)]).status_code == 200
        assert app.record_start(tmp_path).status_code == 200
        assert app.record_stop().status_code == 200
        assert kinds() == ["add_light"]
        assert app.apply([app.config(camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready")
        assert kinds() == []


def test_t_req_78_the_clamp_of_a_manual_exposure_gives_a_warning(monkeypatch):
    """T-REQ-78, 1.1 and 1.5 [NYT6]: `MANUAL -2` is clamped to -5. The apply response and the status of the camera
    hold the item `exposure_clamped` with its text; the next apply request with `MANUAL -7` clears it. The button
    "Auto-set exposure" (no apply) moves the camera to `AUTO`, and its held value clears the item too."""
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        response = app.apply([app.config(camera_id, exposure=-2)])
        assert response.status_code == 200, response.text
        item = {"kind": "exposure_clamped", "camera_ids": [camera_id], "control": "exposure",
                "text": f"Camera {camera_id}: manual exposure -2 is above the limit -5. The exposure is -5."}
        assert item in response.json()["warnings"]
        app.wait_state(camera_id, "ready")
        assert app.group.configs[camera_id].exposure == -5
        assert item in app.status(camera_id)["warnings"]
        assert app.client.post("/skellycam/camera/group/exposure/auto", json=None).status_code == 200
        app.wait_state(camera_id, "ready")
        assert app.group.configs[camera_id].exposure_mode == "AUTO"
        assert "exposure_clamped" not in [w["kind"] for w in app.status(camera_id)["warnings"]]
        assert item in app.apply([app.config(camera_id, exposure=-2)]).json()["warnings"]
        app.wait_state(camera_id, "ready")
        assert item in app.status(camera_id)["warnings"]
        assert app.apply([app.config(camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready")
        assert "exposure_clamped" not in [w["kind"] for w in app.status(camera_id)["warnings"]]


# ---------------------------------------------------------------------------
# 1.2 (c), 1.5: the search on request (T-REQ-01, 02, 04, 05, 10, 11, 13, 16, 17, 22, 66, 69, 72)
# ---------------------------------------------------------------------------

def press(app, camera_ids=None):
    """POST /camera/group/exposure/auto: the button (no body), or "Search again" (`camera_ids`)."""
    body = None if camera_ids is None else {"camera_ids": list(camera_ids)}
    return app.client.post("/skellycam/camera/group/exposure/auto", json=body)


def ready_manual(app, **changes):
    ready_app_steps(app, [app.config(camera_id, **changes) for camera_id in app.factory.camera_ids])


def test_t_req_01_a_switch_to_auto_searches_on_the_open_stream(monkeypatch):
    """T-REQ-01, 1.2 (c), 1.3: one fake `ready` in `MANUAL -7`; apply `AUTO`. The response has the camera in
    `adjusting`; the fake gets the sets -12 to -5 in order, then -9; the config holds `AUTO`, -9, 30; no
    `add_light`; the states `adjusting`, `checking`, `ready`."""
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, hold_first_change=True)], track=True) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        response = app.apply([auto(app, camera_id, exposure=-7)])
        assert response.status_code == 200 and app.state(camera_id) == "adjusting", response.text
        app.factory.sources[camera_id].release()
        app.wait_state(camera_id, "ready")
        assert exposure_sets(app, camera_id) == [(False, -7)] + SEARCH + [(False, -9)]
        held = group_state(app)["configs"][camera_id]
        assert (held["exposure_mode"], held["exposure"], held["exposure_found_at_fps"]) == ("AUTO", -9, 30.0)
        assert not app.status(camera_id)["warnings"]
        wait_run_end(app, camera_id, "ready")
        assert run_of_states(app, camera_id)[-4:] == ["ready", "adjusting", "checking", "ready"]


def test_t_req_99_the_skip_after_a_search_counts_the_frames_of_the_last_set(monkeypatch):
    """T-REQ-99, cap 10.2 [ADR-JWZ1]: each set takes 0.2 s of clock time, so frames arrive during the last set of
    the search, and the loop takes them before it reads the result. The fake keeps 30 fps for the 8 values and
    goes to 20 fps at the last set (the 9th set). The search ends `done` at -9; the check skips from the time
    read just before the last set, so the window starts at the 16th frame from it, and `too_slow` comes at
    t_a + 2.0275 s, within +/-25 ms."""
    script = FakeScript(brightness=MODEL, rate_after_change=(30.0,) * 8 + (20.0,), live_set_delay_s=0.2)
    with capture_app(monkeypatch, [script], track=True) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        anchors = spy_check_anchors(monkeypatch)
        assert press(app).status_code == 200
        app.wait_state(camera_id, "too_slow")
        search = app.status(camera_id)["exposure_search"]
        assert (search["state"], search["chosen"], len(search["trials"])) == ("done", -9, 8), search
        log = app.factory.logs[camera_id]
        sets = [t for name, t, d in log.events if name == "set_controls" and d.get("exposure")]
        t_set = sets[-1]
        during = [k for k, (arrival, _) in log.frames.items() if t_set < arrival <= t_set + 200_000_000]
        assert len(during) >= 5, during  # frames came during the last set
        # The result exists only after the frame that ended the last trial (1.3 items 2.2 and 2.4): settle frame 10
        # and 30 intervals after the 8th set returned, 0.2 s or more after its start. A later return only moves
        # that frame later, so this is a lower bound of the anchor.
        first = min(k for k, (arrival, _) in log.frames.items() if arrival > sets[-2] + 200_000_000)
        too_slow_after_the_window_start(app, camera_id, anchors, not_before=log.frames[first + 9 + 30][0])


def test_t_req_100_a_last_set_with_no_answer_checks_from_the_time_out(monkeypatch):
    """T-REQ-100, cap 10.2 [ADR-0R76]: the last set of the search (the 9th set) waits 7 s of clock time, longer than
    the limit of 6 s for its answer. The fake keeps 30 fps (the exposure of the last trial) until that set lands,
    then delivers 20 fps. The search fails with `set-failed`; the check starts at the time-out and counts no frame
    from before it, so it judges the camera at 20 fps: `too_slow`, not `ready`."""
    from skellycam.core.camera.capture.camera_loop import FINAL_SET_LIMIT_NS

    script = FakeScript(brightness=MODEL, rate_after_change=(30.0,) * 8 + (20.0,), live_set_delays=((9, 7.0),))
    with capture_app(monkeypatch, [script], track=True) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        anchors = spy_check_anchors(monkeypatch)
        assert press(app).status_code == 200
        app.wait(lambda: app.state(camera_id) in ("ready", "too_slow"), "the check decides")
        search = app.status(camera_id)["exposure_search"]
        assert (search["state"], search["reason"]) == ("failed", "set-failed"), search
        log = app.factory.logs[camera_id]
        t_set = [t for name, t, d in log.events if name == "set_controls" and d.get("exposure")][-1]
        assert anchors[-1] >= t_set + FINAL_SET_LIMIT_NS - 100_000_000, (anchors[-1], t_set)
        assert app.state(camera_id) == "too_slow", app.status(camera_id)


def test_t_req_02_the_button_searches_with_no_reopen(monkeypatch):
    """T-REQ-02, 1.3 [E7]: -6 and -5 at 15 fps; press the button. The open count stays 1; the ring name does not
    change; the ring gets frames during the search; `ready`, `adjusting`, `checking`, `ready`; the result is -9;
    the trials of -6 and -5 have `kept_rate` false. The response has the configs and the results."""
    from skellycam.tests.capture.capture_session import Spies

    script = FakeScript(brightness=MODEL, rate_by_exposure=((-6, 15.0), (-5, 15.0)))
    with capture_app(monkeypatch, [script], track=True) as app:
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        ring = app.ring_name(camera_id)
        response = press(app)
        assert response.status_code == 200, response.text
        body = response.json()
        result = body["results"][camera_id]
        assert (result["state"], result["chosen"], result["count"]) == ("done", -9, 1)
        assert [t["kept_rate"] for t in result["trials"]][-2:] == [False, False]
        config = body["camera_configs"][camera_id]
        assert (config["exposure_mode"], config["exposure"], config["exposure_found_at_fps"]) == ("AUTO", -9, 30.0)
        assert body["camera_failures"] == {} and body["warnings"] == []
        app.wait_state(camera_id, "ready")
        assert app.factory.logs[camera_id].opens.value == 1 and app.ring_name(camera_id) == ring
        sets = [t for name, t, detail in app.factory.logs[camera_id].events if name == "set_controls" and detail]
        assert any(sets[1] < e["arrival_ns"] < sets[-1] for e in spies.of("jpeg")), "no ring frame in the search"
        wait_run_end(app, camera_id, "ready")
        assert run_of_states(app, camera_id)[-4:] == ["ready", "adjusting", "checking", "ready"]


def test_t_req_04_add_light_in_the_response_and_the_status(monkeypatch):
    """T-REQ-04, 1.3 item 5 [Q6]: brightness 50 at -5, darker below; press the button. The result is -6 with
    `add_light`; the response and the status `warnings` hold `add_light`; the camera is `ready`."""
    dark = tuple((value, 50 - 5 * (-5 - value)) for value in range(-12, -4))
    with capture_app(monkeypatch, [FakeScript(brightness=dark)]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        response = press(app)
        assert response.status_code == 200, response.text
        body = response.json()
        assert (body["results"][camera_id]["chosen"], body["results"][camera_id]["add_light"]) == (-6, True)
        assert [w["kind"] for w in body["warnings"]] == ["add_light"]
        app.wait_state(camera_id, "ready")
        assert body["warnings"][0] in app.status(camera_id)["warnings"]


def test_t_req_05_a_failed_search_sets_the_old_value_again(monkeypatch):
    """T-REQ-05, 1.3 item 6: the camera slows to 25.76 fps after it is `ready` in `MANUAL -7`; press the button.
    The search fails; the last set is -7; the config is `AUTO -7` (Auto is the stored mode; the camera keeps its held
    value [GEH0]); `exposure_search_failed` with its text; the check gives `too_slow`, and the camera keeps its
    preview."""
    script = FakeScript(brightness=MODEL, rate_windows=((6.0, 1000.0, 25.76),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        app.wait(lambda: app.clock.now_ns() > app.clock.START_NS + 6.5e9, "the camera is slow")
        response = press(app)
        assert response.status_code == 200, response.text
        body = response.json()
        assert (body["results"][camera_id]["state"], body["results"][camera_id]["reason"]) == (
            "failed", "no-value-kept-rate")
        assert exposure_sets(app, camera_id)[-1] == (False, -7)
        config = body["camera_configs"][camera_id]
        assert (config["exposure_mode"], config["exposure"]) == ("AUTO", -7)
        assert [w["kind"] for w in body["warnings"]] == ["exposure_search_failed"]
        assert body["warnings"][0]["text"].endswith("keeps 30 fps. The exposure is -7 again.")
        app.wait_state(camera_id, "too_slow")
        assert shows_a_frame(app, camera_id)


def test_t_req_10_a_switch_of_one_camera_leaves_the_others(monkeypatch, tmp_path):
    """T-REQ-10, 1.2, 1.4: two fakes `ready` in `MANUAL`; apply B with `AUTO` only. During the search of B a record
    start gets 409 that names B and `adjusting`, and an apply that changes the size of B gets 409. Only B
    searches; A gets no set call; the rings of A and B get frames during the search."""
    from skellycam.tests.capture.capture_session import Spies

    modes = ((640, 480, 30, 1, "MJPG"), (1280, 720, 30, 1, "MJPG"))
    scripts = [FakeScript(modes=modes), FakeScript(modes=modes, brightness=MODEL, hold_first_change=True)]
    with capture_app(monkeypatch, scripts) as app:
        spies = Spies(monkeypatch, app)
        a, b = app.factory.camera_ids
        ready_manual(app)
        before = len(app.factory.logs[a].settings)
        assert app.apply([auto(app, b)]).status_code == 200
        assert app.state(b) == "adjusting"
        refused = app.record_start(tmp_path)
        assert refused.status_code == 409 and f"camera {b} is adjusting" in refused.text, refused.text
        assert app.apply([auto(app, b, width=1280, height=720)]).status_code == 409
        app.factory.sources[b].release()
        app.wait_state(b, "ready")
        assert not [s for s in app.factory.logs[a].settings[before:] if s]
        sets = [t for name, t, detail in app.factory.logs[b].events if name == "set_controls" and detail]
        for camera_id in (a, b):
            assert any(sets[1] < e["arrival_ns"] < sets[-1] for e in spies.of("jpeg", camera_id)), camera_id


def test_t_req_11_no_search_during_a_take(monkeypatch, tmp_path):
    """T-REQ-11, 1.1 [E3, G4], 1.5 [D36]: a recording runs with two fakes. The button, "Search again" for one
    camera and an apply with `AUTO` for one camera each get 409; the fakes get no set call; the configs do not
    change."""
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL), FakeScript(brightness=MODEL)]) as app:
        a, b = app.factory.camera_ids
        ready_manual(app)
        configs = dict(app.group.configs)
        before = {camera_id: len(app.factory.logs[camera_id].settings) for camera_id in (a, b)}
        assert app.record_start(tmp_path).status_code == 200
        try:
            assert press(app).status_code == 409
            assert press(app, [a]).status_code == 409
            assert app.apply([auto(app, a)]).status_code == 409
            for camera_id in (a, b):
                assert not [s for s in app.factory.logs[camera_id].settings[before[camera_id]:] if s]
            assert app.group.configs == configs
        finally:
            assert app.record_stop().status_code == 200


def test_t_req_13_and_22_the_button_and_search_again(monkeypatch):
    """T-REQ-13 and T-REQ-22, 1.2 (c), 1.5 [B20]: three fakes `ready`, two in `MANUAL` and one in `AUTO`. "Search
    again" for one camera searches only that camera; a camera ID that is not selected gets 422. The button
    searches each camera one time, each ends in `AUTO` with its own value, the response has `results` for the
    three, a second press while it runs gets 409, and each `exposure_search.count` is one more than before."""
    import threading

    models = [MODEL, tuple((value, min(gray + 40, 255)) for value, gray in MODEL), MODEL]
    with capture_app(monkeypatch, [FakeScript(brightness=model) for model in models]) as app:
        ids = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(ids[0]), app.config(ids[1]), auto(app, ids[2])]).status_code == 200
        for camera_id in ids:
            app.wait_state(camera_id, "ready")
        before = {camera_id: len(app.factory.logs[camera_id].settings) for camera_id in ids}
        again = press(app, [ids[0]])
        assert again.status_code == 200 and list(again.json()["results"]) == [ids[0]], again.text
        assert all(not [s for s in app.factory.logs[c].settings[before[c]:] if s] for c in ids[1:])
        assert press(app, ["ffff"]).status_code == 422
        app.wait_state(ids[0], "ready")
        counts = {camera_id: (app.status(camera_id)["exposure_search"] or {"count": 0})["count"] for camera_id in ids}
        responses = []
        thread = threading.Thread(target=lambda: responses.append(press(app)))
        thread.start()
        app.wait(lambda: any(app.state(camera_id) == "adjusting" for camera_id in ids), "a search runs")
        second = press(app)
        thread.join(60)
        assert second.status_code == 409, second.text
        body = responses[0].json()
        assert responses[0].status_code == 200 and sorted(body["results"]) == sorted(ids), body
        configs = body["camera_configs"]
        assert [configs[c]["exposure_mode"] for c in ids] == ["AUTO"] * 3
        assert [configs[c]["exposure"] for c in ids] == [-9, -10, -9]
        assert [body["results"][c]["count"] for c in ids] == [counts[c] + 1 for c in ids]


def test_t_req_16_a_switch_to_manual_is_a_live_set(monkeypatch):
    """T-REQ-16, 1.3a, 11.2: `ready` in `AUTO` held at -9 found at 30; apply `MANUAL -7`. One live set of -7; no
    search; `checking`, then `ready`; `exposure_found_at_fps` is None."""
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL)], track=True) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, exposure=-9, exposure_found_at_fps=30.0)]).status_code == 200
        app.wait_state(camera_id, "ready")
        count = len(exposure_sets(app, camera_id))
        response = app.apply([app.config(camera_id, exposure=-7, exposure_found_at_fps=30.0)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert exposure_sets(app, camera_id)[count:] == [(False, -7)]
        config = response.json()["camera_configs"][camera_id]
        assert (config["exposure_mode"], config["exposure"], config["exposure_found_at_fps"]) == ("MANUAL", -7, None)
        wait_run_end(app, camera_id, "ready")
        assert run_of_states(app, camera_id)[-3:] == ["ready", "checking", "ready"]


def test_t_req_17_failed_sets_and_the_limit_with_the_loop(monkeypatch):
    """T-REQ-17, 1.3 item 6, 1.5: the set of -9 returns an error; then the set of -9 reads back -8; then each
    value is slow so that the search passes 20 s. Each search fails with `set-failed`, `readback-differs`,
    `timed-out` and the text of 1.5; the last set is the old setting; the camera stays open."""
    faults = (None, None, None, "error", None, None, None, None, "readback:-8")
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, live_set_faults=faults)]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        texts = {"set-failed": "the camera refused exposure -9 (the camera refused the value)",
                 "readback-differs": "exposure -9 read back as -8", "timed-out": "it took more than 20 s"}
        for reason in ("set-failed", "readback-differs", "timed-out"):
            if reason == "timed-out":
                # from the first set of the search, not from now: the request takes real time [ADR-7GC1]
                app.factory.sources[camera_id].slow_period(rate=5.0, seconds=60.0, at_next_set=True)
            response = press(app)
            assert response.status_code == 200, response.text
            body = response.json()
            assert (body["results"][camera_id]["state"], body["results"][camera_id]["reason"]) == ("failed", reason)
            assert body["warnings"][0]["text"] == (f"Camera {camera_id}: the exposure search failed: {texts[reason]}. "
                                                   f"The exposure is -7 again.")
            assert exposure_sets(app, camera_id)[-1] == (False, -7)
            app.wait_state(camera_id, "ready", "too_slow")


def test_t_req_66_no_search_while_a_camera_starts(monkeypatch):
    """T-REQ-66, 1.5: one fake held in `starting`, and one in `waiting`. The button and "Search again" get 409;
    the detail names the camera and its state."""
    import threading

    scripts = [FakeScript(hold_opens=(1,)), FakeScript()]
    with capture_app(monkeypatch, scripts) as app:
        held, other = app.factory.camera_ids
        app.detect()
        thread = threading.Thread(target=lambda: app.apply([app.config(held), app.config(other)]))
        thread.start()
        try:
            app.wait(lambda: app.group_or_none() is not None and app.state(other) == "waiting", "one camera waits")
            for camera_ids in (None, [other]):
                refused = press(app, camera_ids)
                assert refused.status_code == 409, refused.text
                assert f"camera {held} is starting" in refused.text and f"camera {other} is waiting" in refused.text
        finally:
            app.factory.sources[held].release()
            thread.join(60)


def test_t_req_69_the_button_skips_a_camera_that_does_not_stream(monkeypatch):
    """T-REQ-69, 1.9: three fakes, one `ready`, one `failed`, one `dead`; press the button. Only the `ready` camera
    searches; the response names the two others as "not streaming"."""
    scripts = [FakeScript(brightness=MODEL), FakeScript(fail_opens=(1,)), FakeScript()]
    with capture_app(monkeypatch, scripts) as app:
        good, failed, dead = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(camera_id) for camera_id in (good, failed, dead)]).status_code == 200
        app.wait_state(good, "ready")
        app.factory.sources[dead].stop_now()
        app.wait_state(dead, "dead")
        response = press(app)
        assert response.status_code == 200, response.text
        body = response.json()
        assert list(body["results"]) == [good]
        assert sorted(body["not_streaming"]) == sorted([failed, dead])


def test_t_req_72_the_manager_call_and_the_route_give_the_same_response(monkeypatch):
    """T-REQ-72, 1.5 [B18]: `await CameraGroupManager.search_exposure(camera_ids=None)` with no HTTP request, then
    `POST /camera/group/exposure/auto` on a second group with the same fakes. The two responses are equal, apart
    from the measured rates; the count moves in the same way."""
    def strip(body):
        for result in body["results"].values():
            for trial in result["trials"]:
                trial.pop("measured_fps")
        return body

    bodies = []
    for via in ("manager", "route"):
        with capture_app(monkeypatch, [FakeScript(brightness=MODEL)]) as app:
            ready_manual(app)
            if via == "manager":
                body = app.client.portal.call(app.manager.search_exposure)
                body = __import__("json").loads(__import__("json").dumps(body, default=lambda o: o.model_dump(mode="json")))
            else:
                response = press(app)
                assert response.status_code == 200, response.text
                body = response.json()
            bodies.append(strip(body))
    first, second = bodies
    for body in bodies:
        body.pop("group_id", None)
        for config in body["camera_configs"].values():
            config.pop("camera_name", None)
    assert first == second


def test_t_req_21_the_opencv_source_of_linux_and_macos_does_not_search(monkeypatch):
    """T-REQ-21 (1), 1.7 [Q11, K2]: the OpenCV fake as on Linux and macOS (`OpenCVSource.searches` false; the unit
    test above checks it by the platform). A connect in `AUTO` runs no search, and the camera is never `adjusting`;
    the button and "Search again" get 422 with the text of 1.5."""
    from skellycam.core.camera.capture import opencv_source
    from skellycam.tests.capture.capture_session import CaptureApp, OpenCVFakeFactory

    monkeypatch.setattr(opencv_source.OpenCVSource, "searches", property(lambda source: False))
    factory = OpenCVFakeFactory(monkeypatch)
    app = CaptureApp(monkeypatch, factory)
    try:
        camera_id = factory.camera_ids[0]
        app.detect()
        assert app.apply([app.config(camera_id, exposure_mode="AUTO")]).status_code == 200
        app.wait_state(camera_id, "ready", "failed")
        assert app.state(camera_id) == "ready" and app.status(camera_id)["exposure_search"] is None
        for camera_ids in (None, [camera_id]):
            refused = press(app, camera_ids)
            assert refused.status_code == 422, refused.text
            assert "the exposure search does not run on the OpenCV source of this system" in refused.text
    finally:
        app.close()


# ---------------------------------------------------------------------------
# 1.9: a camera with no working exposure control (T-REQ-20)
# ---------------------------------------------------------------------------

def test_t_req_20_a_camera_with_no_manual_exposure(monkeypatch):
    """T-REQ-20, 1.9 [K3, B21]: a fake with no exposure control (`present: false`), connected in `AUTO` with a
    second fake. No search and no `adjusting` at the connect; the start-up rate check judges it as for `MANUAL`;
    the warning `no_manual_exposure` with the text of 1.5 at the open; the button skips it and names it with the
    warning; an apply of `MANUAL -7` for it gets no 422, and the fake gets no exposure set."""
    no_exposure = (("exposure", False, False, None), ("gain", True, False, 0), ("focus", True, True, 30))
    scripts = [FakeScript(controls=no_exposure), FakeScript(brightness=MODEL)]
    with capture_app(monkeypatch, scripts, track=True) as app:
        lacking, other = app.factory.camera_ids
        app.detect()
        assert app.apply([auto(app, lacking), app.config(other)]).status_code == 200
        app.wait_state(lacking, "ready", "failed")
        status = app.status(lacking)
        item = {"kind": "no_manual_exposure", "camera_ids": [lacking], "control": "exposure",
                "text": f"Camera {lacking} has no manual exposure. SkellyCam does not set its exposure."}
        assert status["state"] == "ready" and status["measured_fps"] and status["exposure_search"] is None, status
        assert item in status["warnings"]
        assert "adjusting" not in run_of_states(app, lacking)
        app.wait_state(other, "ready")
        response = press(app)
        assert response.status_code == 200, response.text
        body = response.json()
        assert list(body["results"]) == [other] and item in body["warnings"]
        app.wait_state(other, "ready")
        applied = app.apply([app.config(lacking)])
        assert applied.status_code == 200, applied.text
        assert not [s for s in app.factory.logs[lacking].settings if "exposure" in s]



# ---------------------------------------------------------------------------
# Review fixes of 2026-11-21 [GEH0]: the range of the camera, the take, the order of the updates, the stored mode
# ---------------------------------------------------------------------------

def search_values(app, camera_id):
    """The exposure values that the fake got after the first set of the open."""
    return [value for _, value in exposure_sets(app, camera_id)[1:]]


@pytest.mark.parametrize("out_of_range", ["refuse", "clamp"])
def test_the_search_keeps_to_the_range_of_the_camera(monkeypatch, out_of_range):
    """camera-requests.md 1.3 item 1 [GEH0]: a fake with the range -11 to -2 (the lab cameras), whose sets outside it
    are refused or clamped. The search tries -11 to -5, never -12, and finds a value."""
    script = FakeScript(brightness=MODEL, exposure_range=(-11, -2), out_of_range=out_of_range)
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready", "too_slow")
        search = app.status(camera_id)["exposure_search"]
        assert (search["state"], search["chosen"]) == ("done", -9), search
        assert search_values(app, camera_id) == list(range(-11, -4)) + [-9]


def test_the_generic_range_tries_minus_7_to_minus_5(monkeypatch):
    """camera-requests.md 1.3 item 1 [GEH0]: the range -7 to 3 of the generic camera: the search tries -7, -6, -5."""
    script = FakeScript(brightness=MODEL, exposure_range=(-7, 3), out_of_range="clamp")
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready", "too_slow")
        assert search_values(app, camera_id)[:3] == [-7, -6, -5]
        assert app.status(camera_id)["exposure_search"]["state"] == "done"


def test_a_new_camera_opens_inside_the_range_and_a_range_with_no_value_fails(monkeypatch):
    """camera-requests.md 1.3a, 1.3 item 6 [GEH0]: a new camera (AUTO, -7, no held value) on a camera whose range starts
    at -6 opens at -6 (the held value is set inside the range) and searches -6 and -5. A camera whose range has no
    value of -12 to -5 (-4 to 3) opens at -4; its search fails with `no-value-in-range` and sets -4 again; the camera
    keeps running."""
    scripts = [FakeScript(brightness=MODEL, exposure_range=(-6, 3)),
               FakeScript(brightness=MODEL, exposure_range=(-4, 3))]
    with capture_app(monkeypatch, scripts) as app:
        narrow, none = app.factory.camera_ids
        app.detect()
        assert app.apply([auto(app, narrow), auto(app, none)]).status_code == 200
        for camera_id in (narrow, none):
            app.wait_state(camera_id, "ready", "too_slow")
        assert exposure_sets(app, narrow)[:3] == [(False, -6), (False, -6), (False, -5)]
        assert open_sets(app, none) == [(False, -4)]
        status = app.status(none)
        assert (status["exposure_search"]["state"], status["exposure_search"]["reason"]) == ("failed", "no-value-in-range")
        assert exposure_sets(app, none)[-1] == (False, -4)
        item = next(w for w in status["warnings"] if w["kind"] == "exposure_search_failed")
        assert item["text"] == (f"Camera {none}: the exposure search failed: no exposure from -12 to -5 is in the range "
                                f"of the camera (-4 to 3). The exposure is -4 again.")
        held = group_state(app)["configs"][none]
        assert (held["exposure_mode"], held["exposure"], held["exposure_found_at_fps"]) == ("AUTO", -4, None)


def test_no_switch_to_auto_during_a_record_start(monkeypatch, tmp_path):
    """camera-requests.md 1.1 [G4], 1.5 [GEH0]: an apply of `AUTO` that comes while a slow record start runs gets
    409, and the fake gets no exposure set after the first recorded frame."""
    import threading

    from skellycam.core.camera_group import group_take as take_module
    from skellycam.tests.capture.capture_session import Spies

    with capture_app(monkeypatch, [FakeScript(brightness=MODEL)]) as app:
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        gate, start_take = threading.Event(), take_module.start_take

        def slow_start_take(*args, **kwargs):
            gate.wait(30)
            return start_take(*args, **kwargs)

        monkeypatch.setattr(take_module, "start_take", slow_start_take)
        started = []
        thread = threading.Thread(target=lambda: started.append(app.record_start(tmp_path)))
        thread.start()
        try:
            # The start holds the lock and has no take yet: a running take does not pass this wait (take_busy would).
            app.wait(lambda: app.group.group_take._end_lock.locked() and app.group.group_take.take is None,
                     "the record start runs")
            refused = app.apply([auto(app, camera_id)])
            assert refused.status_code == 409, refused.text
            assert press(app).status_code == 409
        finally:
            gate.set()
            thread.join(60)
        assert started[0].status_code == 200, started[0].text
        app.wait(lambda: spies.of("record", camera_id), "a recorded frame")
        first = spies.of("record", camera_id)[0]["arrival_ns"]
        assert app.record_stop().status_code == 200
        log = app.factory.logs[camera_id]
        assert not [d for name, t, d in log.events if name == "set_controls" and "exposure" in d and t >= first]


def test_take_busy_covers_a_running_take_and_a_held_take_lock():
    """camera-requests.md 1.1 [G4], 2.4a item 7, D36: `take_busy` is true while a take runs, also with the lock of the
    take free, and while a record start, a stop or an error end holds that lock; else it is false."""
    import asyncio

    from skellycam.tests.capture.test_group_watch import bare_group

    group = bare_group({}, {})
    take = group.group_take
    assert group.take_busy is False
    take.take = object()
    assert group.take_busy is True, "a take that runs, with the lock of the take free"
    take.take = None

    async def busy_under_the_lock():
        async with take._end_lock:
            return group.take_busy

    assert asyncio.run(busy_under_the_lock()) is True, "a start, a stop or an error end that holds the lock"


def bare_loop(config, state="ready"):
    """A `CameraLoop` with no source, rings or threads, for the unit tests of its update order."""
    import queue
    import time
    from collections import deque
    from types import SimpleNamespace

    from skellycam.core.camera.capture.camera_loop import RECENT_FRAMES, CameraLoop
    from skellycam.core.camera.capture.loop_timings import LoopTimings
    from skellycam.core.camera_group.camera_status import CameraStatus
    from skellycam.core.capture_timings import LOOP_STEPS, StepSet, TimingControl

    loop = CameraLoop.__new__(CameraLoop)
    loop.status, loop.config, loop.camera_id = CameraStatus(), config, "a1b2"
    loop.status.set_state(state)
    loop.update_sub, loop.recording_sub, loop.signals, loop.search_replies = (queue.Queue() for _ in range(4))
    loop.search = loop.search_before = loop.search_final = loop.check = loop.exposure_range = None
    loop.take = SimpleNamespace(writer=None)  # no take (recorder.md section 10)
    loop.no_exposure, loop.reference_rate = False, 30.0
    loop.controls_state = None  # no read of the controls: no gain in the search (1.3d)
    loop.recent_frames = deque(maxlen=RECENT_FRAMES)  # the taken frames that a new check gets (ADR-0R76)
    loop.take_log, loop.rate_verdict = deque(maxlen=RECENT_FRAMES), True  # windows-capture.md 10.6, 10.7 (ADR-N5HR)
    loop.gate_total_ns = loop.read_total_ns = 0
    loop.read_started = None
    timing = TimingControl(time.perf_counter_ns)  # off: no capture timings (capture-timings.md 5.1)
    loop.timings = LoopTimings(timing, StepSet(timing, LOOP_STEPS))
    return loop


@pytest.mark.parametrize("state", ["starting", "waiting", "failed", "checking", "too_slow", "ready", "dead", "adjusting"])
def test_a_requested_search_starts_only_on_a_stream_that_runs(state):
    """camera-requests.md 1.2 (c), 1.5: the button searches on `ready`, `too_slow` and `checking` (a slow camera is
    the case that needs a search most), and on no other state."""
    from skellycam.core.camera.config.camera_config import CameraConfig

    loop = bare_loop(CameraConfig(camera_id="a1b2", exposure_mode="MANUAL", exposure=-6), state=state)
    loop.status.search_requested.value = True
    loop._requested_search()
    assert (loop.search is not None) == (state in ("ready", "too_slow", "checking")), state
    assert not loop.status.search_requested.value


def test_a_queued_live_change_lands_before_a_requested_search():
    """[GEH0] (review item 3): a live change waits in `signals` when "Search again" comes. The change lands first, and
    the search then starts: the state is `adjusting`, no check runs, and the mode is AUTO."""
    from skellycam.core.camera.config.camera_config import CameraConfig

    manual = CameraConfig(camera_id="a1b2", exposure_mode="MANUAL", exposure=-6)
    loop = bare_loop(manual.model_copy(update=dict(exposure=-7)))
    loop.signals.put(("check", 0, manual))
    loop.status.search_requested.value = True
    loop._check_updates()
    assert loop.status.state == "adjusting" and loop.check is None and loop.search is not None
    assert (loop.config.exposure_mode, loop.config.exposure, loop.search_before["exposure"]) == ("AUTO", -6, -6)
    loop.signals.put(("check", 0, manual))  # a change during the search does nothing
    loop._check_updates()
    assert loop.status.state == "adjusting" and loop.check is None and loop.config.exposure_mode == "AUTO"


def test_only_the_reply_of_the_last_set_ends_the_search():
    """[GEH0] (review item 6): a late reply of a value tried before the result does not end the search; the reply of
    the last set does. A new search empties the replies of an earlier one."""
    from skellycam.core.camera.capture import camera_loop
    from skellycam.core.camera.config.camera_config import CameraConfig

    loop = bare_loop(CameraConfig(camera_id="a1b2", exposure_mode="AUTO", exposure=-7))
    loop._start_search()
    loop.search.result = dict(state="done", chosen=-9, add_light=False, reason=None, trials=[])
    loop.search_final, loop.search_final_ns = -9, camera_loop.perf_counter_ns()
    loop.search_replies.put((-5, 1, None, -5))
    loop._search_step()
    assert loop.search is not None and loop.status.state == "adjusting"
    loop.search_replies.put((-9, 2, None, -9))
    loop._search_step()
    assert loop.search is None and loop.status.state == "checking" and loop.config.exposure == -9
    loop.search_replies.put((-9, 3, None, -9))
    loop._start_search()
    assert loop.search_replies.empty()


def test_the_brightness_is_measured_on_the_checked_frame():
    """[GEH0] (review item 7): a truncated JPEG (error flags of the check) and bytes that do not decode give no
    brightness, not 0; a good frame gives the mean of its image."""
    from skellycam.core.camera.capture.exposure_search import brightness
    from skellycam.core.ipc.frame_ring import check_jpeg
    from skellycam.tests.capture.fake_source import synthetic_jpeg

    good = synthetic_jpeg(64, 48, gray=100)
    cut = good[:len(good) // 2]
    payload, flags = check_jpeg(cut, delivered_len=len(cut), driver_error=False)
    assert flags and brightness(payload, None, flags) is None
    assert brightness(b"\xff\xd8not a jpeg\xff\xd9", None, 0) is None
    payload, flags = check_jpeg(good, delivered_len=len(good), driver_error=False)
    assert abs(brightness(payload, None, flags) - 100) < 2


def test_a_failed_switch_to_auto_keeps_the_stored_mode_auto(monkeypatch):
    """[GEH0] (review item 4), 1.1 [G1]: a camera `ready` in `MANUAL -7` slows to 25.76 fps; an apply switches it to
    `AUTO`. The search fails, and the mode stays AUTO on both sides with the value -7. A second apply with AUTO (as
    "Update Cameras") starts no new search."""
    script = FakeScript(brightness=MODEL, rate_windows=((6.0, 1000.0, 25.76),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        app.wait(lambda: app.clock.now_ns() > app.clock.START_NS + 6.5e9, "the camera is slow")
        assert app.apply([auto(app, camera_id)]).status_code == 200
        app.wait(lambda: app.status(camera_id)["exposure_search"]["state"] == "failed", "the search fails")
        app.wait_state(camera_id, "too_slow", "ready")
        held = group_state(app)["configs"][camera_id]
        assert (held["exposure_mode"], held["exposure"]) == ("AUTO", -7)
        count = app.status(camera_id)["exposure_search"]["count"]
        again = app.apply([auto(app, camera_id)])
        assert again.status_code == 200, again.text
        assert again.json()["camera_configs"][camera_id]["exposure_mode"] == "AUTO"
        assert app.status(camera_id)["exposure_search"]["count"] == count


def test_the_state_route_runs_on_the_event_loop():
    """[GEH0] (review item 5): `GET /camera/group/state` writes `configs` (the held values): it is a coroutine
    function, so it runs on the event loop, as each other writer."""
    import inspect

    from skellycam.api.http.cameras.camera_router import camera_group_state

    assert inspect.iscoroutinefunction(camera_group_state)


@pytest.mark.capture_timing  # real time: the limit of the endpoint is 0.5 s of real time here
def test_the_endpoint_does_not_fail_a_camera_that_still_searches(monkeypatch):
    """[GEH0] (review item 8): the wait of the endpoint covers the worst case of a search; at its limit, a camera whose
    process is alive and still `adjusting` is not marked `failed`. "Apply again" clears a request of a search."""
    from skellycam.core.camera.capture.exposure_search import GAIN_LIMIT_NS, LIMIT_NS
    from skellycam.core.camera.capture.source import BOUNDED_CALL_LIMIT_S
    from skellycam.core.camera_group import camera_group as group_module
    from skellycam.core.camera_group.camera_status import CameraStatus

    # 1.3d item 7: the worst case of a search with the gain phase (25 s and two bounded set calls) and a margin
    assert group_module.SEARCH_WAIT_LIMIT_S > (LIMIT_NS + GAIN_LIMIT_NS) / 1e9 + 2 * BOUNDED_CALL_LIMIT_S
    assert group_module.SEARCH_WAIT_LIMIT_S == 40.0
    status = CameraStatus()
    status.search_requested.value = True
    status.reset_for_start()
    assert not status.search_requested.value
    monkeypatch.setattr(group_module, "SEARCH_WAIT_LIMIT_S", 0.5)
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, hold_first_change=True)]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        response = press(app)
        assert response.status_code == 200, response.text
        status = app.status(camera_id)
        assert status["state"] == "adjusting" and status["failure"] is None, status
        app.factory.sources[camera_id].release()
        app.wait_state(camera_id, "ready")



# ---------------------------------------------------------------------------
# Second review fixes of 2026-11-21 [GEH0]
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("out_of_range", ["refuse", "clamp"])
def test_a_source_with_no_range_skips_the_values_that_the_camera_cannot_set(monkeypatch, out_of_range):
    """camera-requests.md 1.3 item 6 [GEH0, supervisor]: a fake that gives no range (as OpenCV) and refuses or clamps
    below -11. The search skips -12, tries -11 to -5 and finds a value; the result lists -12 as skipped."""
    script = FakeScript(brightness=MODEL, exposure_range=(-11, -2), reported_range=False, out_of_range=out_of_range)
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready", "too_slow")
        search = app.status(camera_id)["exposure_search"]
        assert (search["state"], search["chosen"], search["skipped"]) == ("done", -9, [-12]), search
        assert [t["value"] for t in search["trials"]] == list(range(-11, -4))


def test_a_last_set_that_raises_another_error_ends_the_search(monkeypatch):
    """[GEH0] (review item 3): the last set (the result -9) raises an error that is not a `CaptureFailure`. The search
    ends failed (`set-failed`), the held value is set again, and the camera leaves `adjusting`."""
    script = FakeScript(brightness=MODEL, raise_on_set=((-9, 2),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready", "too_slow")
        search = app.status(camera_id)["exposure_search"]
        assert (search["state"], search["reason"]) == ("failed", "set-failed"), search
        assert exposure_sets(app, camera_id)[-1] == (False, -7)


def test_the_last_set_has_a_bounded_wait():
    """[GEH0] (review item 3): no reply of the last set within the bounded call limit and a margin: the search ends
    failed with `set-failed`, and the camera leaves `adjusting`."""
    from skellycam.core.camera.capture import camera_loop
    from skellycam.core.camera.config.camera_config import CameraConfig

    loop = bare_loop(CameraConfig(camera_id="a1b2", exposure_mode="AUTO", exposure=-7))
    loop._start_search()
    loop.search.result = dict(state="done", chosen=-9, add_light=False, reason=None, trials=[], skipped=[])
    loop.search_final, loop.search_final_ns = -9, camera_loop.perf_counter_ns() - 7_000_000_000
    loop._search_step()
    assert loop.search is None and loop.status.state == "checking"
    result = loop.status.info_dict()["exposure_search"]
    assert (result["state"], result["reason"]) == ("failed", "set-failed")


def test_a_live_change_during_a_search_keeps_its_other_fields():
    """[GEH0] (review item 4, `drop_signal.py`): a live change (exposure and rotation) whose signal lands during a
    search: the loop takes its rotation, keeps the held fields of the search, and changes no state."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.config.image_rotation_types import RotationTypes

    base = CameraConfig(camera_id="a1b2", exposure_mode="MANUAL", exposure=-7)
    loop = bare_loop(base)
    loop._start_search()
    rotated = next(r for r in RotationTypes if r != base.rotation)
    loop.signals.put(("check", 0, base.model_copy(update=dict(exposure=-6, rotation=rotated))))
    loop._check_updates()
    assert loop.config.rotation == rotated
    assert (loop.config.exposure, loop.config.exposure_mode) == (-7, "MANUAL")
    assert loop.status.state == "adjusting" and loop.check is None


def test_a_reopen_cancels_the_search_and_publishes_its_result():
    """[GEH0] (review item 5): a reopen during a search publishes the search as failed (`camera-closed`)."""
    from types import SimpleNamespace

    from skellycam.core.camera.config.camera_config import CameraConfig

    config = CameraConfig(camera_id="a1b2", exposure_mode="AUTO", exposure=-7)
    loop = bare_loop(config)
    loop._start_search()
    loop._stop_control = loop._close_rings = loop._add_replaced = loop._start_up = lambda: None
    loop.source = SimpleNamespace(close=lambda **_: None)  # close(keep=...): W 11.5.3 item 6
    loop._reopen(config)
    result = loop.status.info_dict()["exposure_search"]
    assert loop.search is None and (result["state"], result["reason"]) == ("failed", "camera-closed")


def test_a_changed_config_waits_for_a_requested_search(monkeypatch):
    """[GEH0] (review item 5): a camera whose `search_requested` is set (the loop has not started the search yet)
    refuses a changed config with 409."""
    from skellycam.core.camera.capture.camera_loop import CameraLoop

    with capture_app(monkeypatch, [FakeScript(brightness=MODEL)]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_manual(app)
        monkeypatch.setattr(CameraLoop, "_requested_search", lambda loop: None)
        app.group.cameras.orchestrator.camera_statuses[camera_id].search_requested.value = True
        refused = app.apply([app.config(camera_id, exposure=-6)])
        assert refused.status_code == 409, refused.text
        app.group.cameras.orchestrator.camera_statuses[camera_id].search_requested.value = False


def test_the_give_up_of_the_endpoint_names_its_own_limit():
    """[GEH0] (review item 6): a camera that the endpoint gives up gets the limit of the endpoint in its reason."""
    from types import SimpleNamespace

    from skellycam.core.camera_group.camera_group import SEARCH_WAIT_LIMIT_S, CameraGroup
    from skellycam.core.camera_group.camera_status import CameraStatus

    status = CameraStatus()
    group = SimpleNamespace(cameras=SimpleNamespace(orchestrator=SimpleNamespace(camera_statuses={"a1b2": status})),
                            _note_failure=lambda camera_id, code: None)
    CameraGroup._give_up(group, ["a1b2"], "streaming", SEARCH_WAIT_LIMIT_S)
    assert status.info_dict()["failure"]["reason"] == "no answer from the camera process in 40 s"  # 1.3d item 7
    assert status.state == "failed"


@pytest.mark.parametrize("guard", ["paused", "take writer"])
def test_the_loop_starts_no_search_in_a_take(guard):
    """[GEH0] (review items 2 and 6): the loop itself starts no search while the camera is paused or has a take writer,
    for a switch to AUTO and for a requested search; the camera keeps its state."""
    from types import SimpleNamespace

    from skellycam.core.camera.config.camera_config import CameraConfig

    loop = bare_loop(CameraConfig(camera_id="a1b2", exposure_mode="MANUAL", exposure=-7))
    loop.source, loop._publish_config = SimpleNamespace(searches=True, takes_focus_gain=True), lambda *args, **kwargs: None
    if guard == "paused":
        loop.status.should_pause.value = True
    else:
        loop.take.writer = object()
    loop._apply_change(loop.config.model_copy(update=dict(exposure_mode="AUTO")))
    loop.status.search_requested.value = True
    loop._requested_search()
    assert loop.search is None and loop.status.state == "ready" and loop.status.search_count.value == 0



# ---------------------------------------------------------------------------
# The shape of the range at an open (the real-camera run of 2026-11-21) [GEH0]
# ---------------------------------------------------------------------------

def test_the_fake_gives_the_range_in_the_shape_of_the_product_sources():
    """[GEH0]: `exposure_range()` gives (min, max, step) or None on each source; the fake too (step 1 by default)."""
    from skellycam.tests.capture.fake_source import FakeSource

    assert FakeSource(FakeScript(exposure_range=(-11, -2))).exposure_range() == (-11, -2, 1)
    assert FakeSource(FakeScript(exposure_range=(-11, -2, 2))).exposure_range() == (-11, -2, 2)
    assert FakeSource(FakeScript(exposure_range=None)).exposure_range() is None
    assert FakeSource(FakeScript(exposure_range=(-11, -2), reported_range=False)).exposure_range() is None


@pytest.mark.parametrize(("held", "opened"), [(-9, -9), (-12, -11), (-1, -5), (-3, -5)])
def test_an_open_in_auto_sets_the_held_value_inside_the_reported_range(monkeypatch, held, opened):
    """camera-requests.md 1.3a [GEH0, fix lane E]: a connect in `AUTO` on a camera that reports -11 to -2 (step 1): a
    held value that is a search value in the range opens at that value; another value opens at the nearest search
    value in the range (-11 to -5): -12 at -11, -1 and -3 at -5, not at -2 (a 250 ms exposure, 4 fps, seen on a real
    camera). The camera does not fail, and it then searches -11 to -5."""
    script = FakeScript(brightness=MODEL, exposure_range=(-11, -2, 1))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        response = app.apply([auto(app, camera_id, exposure=held, exposure_found_at_fps=30.0)])
        assert response.status_code == 200 and not response.json()["camera_failures"], response.text
        assert response.json()["camera_configs"][camera_id]["exposure"] == opened
        app.wait_state(camera_id, "ready", "too_slow")
        assert open_sets(app, camera_id) == [(False, opened)]
        assert search_values(app, camera_id) == list(range(-11, -4)) + [-9]


def test_a_reopen_in_auto_sets_the_held_value_inside_the_reported_range(monkeypatch):
    """camera-requests.md 1.3a [A8, GEH0]: a camera `ready` in `AUTO` on a camera that reports -11 to -2; a reopen for
    a resolution change opens with the held value inside the range, and searches again."""
    modes = ((640, 480, 30, 1, "MJPG"), (1280, 720, 30, 1, "MJPG"))
    with capture_app(monkeypatch, [FakeScript(modes=modes, brightness=MODEL, exposure_range=(-11, -2, 1))]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready", "too_slow")
        response = app.apply([auto(app, camera_id, width=1280, height=720)])
        assert response.status_code == 200 and not response.json()["camera_failures"], response.text
        app.wait_state(camera_id, "ready", "too_slow")
        assert open_sets(app, camera_id) == [(False, -7), (False, -9)]
        assert app.status(camera_id)["exposure_search"]["count"] == 2
        assert app.group.configs[camera_id].resolution.width == 1280


def test_the_refusal_of_a_changed_config_names_the_search(monkeypatch):
    """[GEH0]: the 409 for a changed config of a camera in `adjusting` says that the camera sets its exposure."""
    with capture_app(monkeypatch, [FakeScript(brightness=MODEL, hold_first_change=True)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id)]).status_code == 200
        refused = app.apply([auto(app, camera_id, rotation=0)])
        assert refused.status_code == 409, refused.text
        assert "cannot take a changed config while it starts or sets its exposure" in refused.text
        assert f"camera {camera_id} is adjusting" in refused.text
        app.factory.sources[camera_id].release()
        app.wait_state(camera_id, "ready", "too_slow")


def test_t_cap_182_a_new_camera_with_no_spare_place_left_gets_a_left_out_warning(monkeypatch):
    """T-CAP-182, windows-capture.md 11.3 (fix lane F; Q1055 of ADR-H6MG): the first four cameras that were never in
    the running group join it through its spare places; an apply that selects a fifth answers 200 with one
    `cameras_left_out` item; that camera stays out. The next apply has no such item."""
    with capture_app(monkeypatch, [FakeScript() for _ in range(6)]) as app:
        first, *joiners, second = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(first)]).status_code == 200
        app.wait_state(first, "ready")
        for camera_id in joiners:
            response = app.apply([app.config(camera_id)])
            assert response.status_code == 200, response.text
            assert not [item for item in response.json()["warnings"] if item["kind"] == "cameras_left_out"]
            app.wait_state(camera_id, "ready")
        response = app.apply([app.config(first), app.config(second)])
        assert response.status_code == 200, response.text
        items = [item for item in response.json()["warnings"] if item["kind"] == "cameras_left_out"]
        assert items == [dict(kind="cameras_left_out", camera_ids=[second],
                              text=f"Camera {second} cannot join a running group: close the cameras and open them "
                                   f"again")]
        assert second not in app.group.configs
        response = app.apply([app.config(first)])
        assert not [item for item in response.json()["warnings"] if item["kind"] == "cameras_left_out"]


# ---------------------------------------------------------------------------
# 1.3d: the gain in the search, through the loop (T-REQ-166 to T-REQ-169, T-REQ-178, T-REQ-179, T-REQ-182 to
# T-REQ-187)
# ---------------------------------------------------------------------------

GAIN_RANGE = ("gain", 0, 255, 1, 0, True)
GAIN_20 = (("exposure", True, False, -6), ("gain", True, False, 20), ("focus", True, False, 30))  # gain reads 20
# Each value keeps 30 fps; the longest kept value (-5) gives 55, below 64, so the gain walk runs (1.3d item 3). The
# choice is -6 (b_e 45); with 1 gray value for each gain step the walk sets 16 to 95 (61 to 140) and chooses 79.
DARK = ((-12, 5), (-11, 8), (-10, 12), (-9, 18), (-8, 25), (-7, 35), (-6, 45), (-5, 55))
HELD = dict(exposure=-8, gain=20, exposure_found_at_fps=30.0)


def gain_script(**changes):
    """A fake with the gain range 0 to 255, step 1, whose image adds 1 gray value for each gain step."""
    return FakeScript(**{"control_ranges": (GAIN_RANGE,), "brightness": DARK, "gain_brightness": 1.0, **changes})


def control_sets(app, camera_id, start=0):
    """Each set call of the fake with changes, from setting `start`, as {name: (auto, value)}."""
    return [{name: (setting.auto, setting.value) for name, setting in settings.items()}
            for settings in app.factory.logs[camera_id].settings[start:] if settings]


def search_of(app, camera_id):
    return app.status(camera_id)["exposure_search"] or {}


def spy_gain_trials(monkeypatch):
    """(gain, source frame number, brightness) of each gain trial of each search (1.3d item 3), and the return time
    that the loop gives the search for each set that holds the gain."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    trials, returns, gain_trial, set_done = [], [], ExposureSearch._gain_trial, ExposureSearch.set_done

    def spy(search, brightness):
        trials.append((search._value, search._last[0], brightness))
        return gain_trial(search, brightness)

    def spy_done(search, value, returned_ns, *args, **kwargs):
        if isinstance(value, dict) and "exposure" in value:
            returns.append(returned_ns)
        return set_done(search, value, returned_ns, *args, **kwargs)

    monkeypatch.setattr(ExposureSearch, "_gain_trial", spy)
    monkeypatch.setattr(ExposureSearch, "set_done", spy_done)
    return trials, returns


def test_t_req_166_the_gain_walk_through_the_loop(monkeypatch):
    """T-REQ-166, 1.3d items 1 to 5 and 9: one fake with a gain range in `AUTO`, held exposure -8 and held gain 20;
    connect. Step 5 of cap 9.1 sets -8, then gain 20; the search sets gain 0 first, tries -12 to -5 at gain 0 and
    chooses -6; the walk at -6 sets 16 to 95 and chooses 79; each gain trial takes the 10th frame after its set
    returned; each set that holds the gain sets the exposure first, in one call; the last set holds -6 and 79. The
    live state holds -6, 79 and 30; the status `exposure_search` has `gain` and `gain_trials`. A second fake whose
    search fails (each value slow) sets gain 0 first, and its last set holds -8 and gain 20 again."""
    trials, returns = spy_gain_trials(monkeypatch)
    with capture_app(monkeypatch, [gain_script()]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait_state(camera_id, "ready")
        walk = [16, 32, 48, 64, 79, 95]
        assert control_sets(app, camera_id) == (
            [{"exposure": (False, -8)}, {"gain": (False, 20)}, {"gain": (False, 0)}]
            + [{"exposure": (False, value)} for value in range(-12, -4)]
            + [{"exposure": (False, -6), "gain": (False, gain)} for gain in walk + [79]])
        log = app.factory.logs[camera_id]
        assert [list(s) for s in log.settings if len(s) > 1] == [["exposure", "gain"]] * 7, "the exposure first"
        set_times = [t for name, t, detail in log.events if name == "set_controls" and len(detail) > 1]
        assert [gain for gain, _, _ in trials] == walk and len(returns) == len(walk)
        for (gain, sfn, brightness), t_set, returned in zip(trials, set_times, returns):
            assert returned >= t_set, f"the return time of the set of gain {gain} is before the set"
            # 1.3 item 2.2: the 10th delivered frame, counted by its source frame number from the first frame that the
            # loop took after the set returned
            first = min(k for k in log.taken if log.frames[k][0] > returned)
            assert sfn == first + 9, f"the trial of gain {gain} took frame {sfn}, not the 10th frame after its set"
            assert abs(brightness - (45 + gain)) < 2, (gain, brightness)
        app.wait(lambda: group_state(app)["configs"][camera_id]["gain"] == 79, "the live state holds the chosen gain")
        held = group_state(app)["configs"][camera_id]
        assert (held["exposure_mode"], held["exposure"], held["gain"], held["exposure_found_at_fps"]) == (
            "AUTO", -6, 79, 30.0)
        search = search_of(app, camera_id)
        assert (search["state"], search["chosen"], search["gain"], search["gain_reason"]) == ("done", -6, 79, None)
        assert [trial["gain"] for trial in search["gain_trials"]] == walk
    with capture_app(monkeypatch, [gain_script(rate=25.76)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "failed", "the search of the slow camera fails")
        app.wait_state(camera_id, "ready", "too_slow")
        sets = control_sets(app, camera_id)
        assert sets[2] == {"gain": (False, 0)} and sets[-1] == {"exposure": (False, -8), "gain": (False, 20)}, sets
        assert app.factory.sources[camera_id]._controls["gain"][1:] == [False, 20]


def test_t_req_167_a_failed_gain_floor_leaves_the_exposure_search(monkeypatch):
    """T-REQ-167, 1.3d item 8: a fake with a gain range whose set of the gain floor returns an error, beside the same
    fake with no gain control (no range). The exposure sets and the choice are those of the fake with no gain
    control; the warning `gain_search_failed` with the text of 1.5; `gain_reason` `set-failed`, `gain` null; no
    other gain set: the one later set that names the gain is the last set, with `gain_before` (20)."""
    refused = gain_script(controls=GAIN_20, refuse_auto_off=(("gain", 1),))
    plain = FakeScript(controls=GAIN_20, brightness=DARK, gain_brightness=1.0)
    with capture_app(monkeypatch, [refused, plain]) as app:
        gain, no_gain = app.factory.camera_ids
        app.detect()
        assert app.apply([auto(app, gain, **HELD), auto(app, no_gain, **HELD)]).status_code == 200
        for camera_id in (gain, no_gain):
            app.wait_state(camera_id, "ready")
        assert exposure_sets(app, gain) == exposure_sets(app, no_gain)
        first, second = search_of(app, gain), search_of(app, no_gain)
        assert (first["state"], first["chosen"], first["add_light"]) == (second["state"], second["chosen"],
                                                                        second["add_light"])
        assert (first["state"], first["chosen"]) == ("done", -6)
        assert [(t["value"], t["kept_rate"], round(t["brightness"])) for t in first["trials"]] == [
            (t["value"], t["kept_rate"], round(t["brightness"])) for t in second["trials"]]
        assert (first["gain"], first["gain_trials"], first["gain_reason"]) == (None, [], "set-failed")
        assert [s["gain"] for s in control_sets(app, gain) if "gain" in s] == [(False, 0), (False, 20)]
        assert control_sets(app, gain)[-1] == {"exposure": (False, -6), "gain": (False, 20)}
        items = [item for item in app.status(gain)["warnings"] if item["kind"] == "gain_search_failed"]
        assert items == [{"kind": "gain_search_failed", "camera_ids": [gain], "control": "gain",
                          "text": f"Camera {gain}: the gain search failed: the camera refused the set of gain 0 (the "
                                  f"camera refused auto off for gain). The gain is 20."}]
        assert not [item for item in app.status(no_gain)["warnings"] if item["kind"] == "gain_search_failed"]


def test_t_req_168_manual_then_auto_then_manual_with_gain(monkeypatch):
    """T-REQ-168, 1.3d items 9 and 10: a fake with a gain range in `MANUAL` -7, `gain: 4`: no search, the open sets
    gain 4. A switch to `AUTO`: the search with gain runs (the floor first, the last set -6 and 79). A switch back to
    `MANUAL` with the held values (-6, 79): one live set of the exposure; the gain is the held 79 already, so no set
    names it; no search."""
    with capture_app(monkeypatch, [gain_script()]) as app:
        camera_id = app.factory.camera_ids[0]
        log = app.factory.logs[camera_id]
        app.detect()
        assert app.apply([app.config(camera_id, exposure=-7, gain=4)]).status_code == 200
        app.wait_state(camera_id, "ready")
        assert control_sets(app, camera_id) == [{"exposure": (False, -7)}, {"gain": (False, 4)}]
        assert app.status(camera_id)["exposure_search"] is None and app.group.configs[camera_id].gain == 4
        start = len(log.settings)
        assert app.apply([auto(app, camera_id, exposure=-7, gain=4)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "done", "the search ends")
        app.wait_state(camera_id, "ready")
        sets = control_sets(app, camera_id, start)
        assert sets[0] == {"gain": (False, 0)} and sets[-1] == {"exposure": (False, -6), "gain": (False, 79)}, sets
        search = search_of(app, camera_id)
        assert (search["chosen"], search["gain"], search["gain_reason"]) == (-6, 79, None)
        app.wait(lambda: group_state(app)["configs"][camera_id]["gain"] == 79, "the live state holds the chosen gain")
        start = len(log.settings)
        response = app.apply([app.config(camera_id, exposure=-6, gain=79)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert control_sets(app, camera_id, start) == [{"exposure": (False, -6)}]
        assert search_of(app, camera_id)["count"] == search["count"]
        config = response.json()["camera_configs"][camera_id]
        assert (config["exposure_mode"], config["exposure"], config["gain"]) == ("MANUAL", -6, 79)


def test_t_req_169_the_gain_walk_at_60_fps_and_the_fall_back(monkeypatch):
    """T-REQ-169, 1.3d item 11: (1) the C922 pattern of T-REQ-03 at 60 fps (60 at -7 only, 29.7 at each other value)
    with a gain range, in a darker scene: the result -7, then the gain walk at -7 (51 to 130), which chooses 95; the
    check of cap 10.2 starts after the last set of the walk, and the camera is `ready`. (2) A fake whose search keeps
    no value at 60: the fall back of 2.4 as before (three opens, `ready` at 30, one `rate_fallback`); its text names
    the exposure only, with no gain."""
    import re

    from skellycam.tests.capture.test_frame_rate import FALLBACK_TEXT, MODES, SLOW, fallback_items, rate

    rates = tuple((value, 60.0 if value == -7 else 29.7) for value in range(-12, -4))
    script = gain_script(modes=((640, 480, 60, 1, "MJPG"),), rate_by_exposure=rates)
    with capture_app(monkeypatch, [script], track=True) as app:
        camera_id = app.factory.camera_ids[0]
        anchors = spy_check_anchors(monkeypatch)
        app.detect()
        assert app.apply([auto(app, camera_id, exposure=-7, gain=20)]).status_code == 200
        app.wait_state(camera_id, "ready")
        search = search_of(app, camera_id)
        assert (search["state"], search["chosen"], search["gain"]) == ("done", -7, 95), search
        assert [trial["gain"] for trial in search["gain_trials"]] == [16, 32, 48, 64, 79, 95]
        log = app.factory.logs[camera_id]
        walk_times = [t for name, t, detail in log.events if name == "set_controls" and len(detail) > 1]
        assert len(walk_times) == 7 and walk_times[-2] < anchors[-1] <= walk_times[-1], (walk_times, anchors)
        wait_run_end(app, camera_id, "ready")
        assert run_of_states(app, camera_id)[-3:] == ["adjusting", "checking", "ready"]
    with capture_app(monkeypatch, [gain_script(modes=MODES, rate=SLOW)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: app.state(camera_id) == "ready" and rate(app, camera_id) == 30, "ready at 30")
        assert app.apply([auto(app, camera_id, framerate=60.0)]).status_code == 200
        app.wait(lambda: fallback_items(app, camera_id), "the fall back writes rate_fallback")
        app.wait(lambda: app.state(camera_id) == "ready" and rate(app, camera_id) == 30, "ready at 30 again")
        items = fallback_items(app, camera_id)
        assert len(items) == 1 and app.factory.logs[camera_id].opens.value == 3, items
        assert re.fullmatch(FALLBACK_TEXT.format(camera_id, r"\d+\.\d\d", r"-\d+"), items[0]["text"]), items
        assert "gain" not in items[0]["text"]


@pytest.mark.parametrize("case", ["no-value-kept-rate", "timed-out"])
def test_t_req_178_a_failed_search_gives_back_the_held_exposure_and_gain(monkeypatch, case):
    """T-REQ-178, 1.3d item 8: a fake with a gain range whose gain reads 20 before the search, `AUTO` with held
    exposure -8 and held gain 20; (1) each value is slow (`no-value-kept-rate`); (2) phase 1 passes the limit of 20 s
    (`timed-out`, the virtual clock: 5 fps after each set). The search sets gain 0 first; after the failure the last
    set holds -8 and gain 20 (`gain_before`) in one call; the warning `exposure_search_failed`; the camera, the
    status and the config give gain 20. Prevents: a camera left dark at the gain floor."""
    slow = dict(rate=25.76) if case == "no-value-kept-rate" else dict(rate_after_change=(5.0,) * 20)
    with capture_app(monkeypatch, [gain_script(controls=GAIN_20, **slow)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "failed", "the search fails")
        app.wait_state(camera_id, "ready", "too_slow")
        search = search_of(app, camera_id)
        assert (search["reason"], search["gain"]) == (case, None), search
        sets = control_sets(app, camera_id)
        assert sets[:2] == [{"exposure": (False, -8)}, {"gain": (False, 0)}], sets
        assert sets[-1] == {"exposure": (False, -8), "gain": (False, 20)}, sets
        items = [item for item in app.status(camera_id)["warnings"] if item["kind"] == "exposure_search_failed"]
        assert len(items) == 1 and items[0]["text"].endswith("The exposure is -8 again."), items
        assert app.factory.sources[camera_id]._controls["gain"][1:] == [False, 20]
        app.wait(lambda: app.status(camera_id)["controls"]["gain"]["value"] == 20, "the status gives gain 20")
        app.wait(lambda: group_state(app)["configs"][camera_id]["gain"] == 20, "the config holds gain 20")
        assert group_state(app)["configs"][camera_id]["exposure"] == -8


def test_t_req_179_a_failed_last_set_gives_back_the_held_exposure_and_gain(monkeypatch):
    """T-REQ-179, 1.3d item 8: as T-REQ-178 with a good phase 1 (the light of T-REQ-01: -9, no walk), but the last
    set of the search (-9 and gain 0) returns an error. The camera gets the held exposure -8 and gain 20 again; the
    search fails with `set-failed`; the warning `exposure_search_failed`; the gain is not left at 0."""
    script = gain_script(controls=GAIN_20, brightness=MODEL, gain_brightness=0.0, refuse_auto_off=(("gain", 2),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "failed", "the search fails")
        app.wait_state(camera_id, "ready", "too_slow")
        assert search_of(app, camera_id)["reason"] == "set-failed"
        assert control_sets(app, camera_id)[-2:] == [{"exposure": (False, -9), "gain": (False, 0)},
                                                     {"exposure": (False, -8), "gain": (False, 20)}]
        items = [item for item in app.status(camera_id)["warnings"] if item["kind"] == "exposure_search_failed"]
        assert items == [{"kind": "exposure_search_failed", "camera_ids": [camera_id], "control": "exposure",
                          "text": f"Camera {camera_id}: the exposure search failed: the camera refused the set of "
                                  f"exposure -9 and gain 0 (the camera refused auto off for gain). The exposure is -8 "
                                  f"again."}]
        assert app.factory.sources[camera_id]._controls["gain"][1:] == [False, 20]
        app.wait(lambda: app.status(camera_id)["controls"]["gain"]["value"] == 20, "the status gives gain 20")
        app.wait(lambda: group_state(app)["configs"][camera_id]["gain"] == 20, "the config holds gain 20")


def search_items(app, camera_id):
    """{kind: text} of the warnings of the search in the live status of the camera (1.5)."""
    return {item["kind"]: item["text"] for item in app.status(camera_id)["warnings"]
            if item["kind"] in ("add_light", "exposure_search_failed", "gain_search_failed")}


# 1.3d item 6: after a failed phase 2 the flag `add_light` is the flag of phase 1 (true in the light of DARK)
ADD_LIGHT_DARK = ("Camera {}: add light. At 30 fps the brightest exposure that keeps the rate is -5, and the image is "
                  "too dark (mean 55 of 255).")


def assert_search_end(app, camera_id, state, gain_reason, last_set, exposure, gain, texts):
    """The end of a search through the loop (1.3d items 5 and 8): `exposure_search`, the last set of the fake, the
    exposure and the gain of the camera, the config of the live state and the warnings of the search."""
    app.wait_state(camera_id, "ready", "too_slow")
    search = search_of(app, camera_id)
    assert (search["state"], search["gain_reason"]) == (state, gain_reason), search
    assert control_sets(app, camera_id)[-1] == last_set, control_sets(app, camera_id)
    controls = app.factory.sources[camera_id]._controls
    assert (controls["exposure"][1:], controls["gain"][1:]) == ([False, exposure], [False, gain]), controls
    app.wait(lambda: group_state(app)["configs"][camera_id]["gain"] == gain, f"the config holds gain {gain}")
    config = group_state(app)["configs"][camera_id]
    assert (config["exposure_mode"], config["exposure"], config["gain"]) == ("AUTO", exposure, gain), config
    assert app.status(camera_id)["controls"]["gain"]["value"] == gain
    assert search_items(app, camera_id) == {kind: text.format(camera_id) for kind, text in texts.items()}


def test_t_req_182_a_failed_walk_set_gives_the_chosen_exposure_at_the_gain_floor(monkeypatch):
    """T-REQ-182, 1.3d item 8: the walk of T-REQ-166; its set of gain 48 returns an error. No later walk set; the last
    set holds the chosen -6 and `gain_min` 0; `state` `done`, `gain_reason` `set-failed`; the camera and the config
    hold -6 and 0; the warning `gain_search_failed` names the set and gain 0; `add_light` of phase 1 stays."""
    with capture_app(monkeypatch, [gain_script(set_faults=(((("exposure", -6), ("gain", 48)), 1, "error"),))]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "done", "the search ends")
        assert_search_end(app, camera_id, "done", "set-failed", {"exposure": (False, -6), "gain": (False, 0)}, -6, 0, {
            "add_light": ADD_LIGHT_DARK,
            "gain_search_failed": "Camera {}: the gain search failed: the camera refused the set of exposure -6 and "
                                  "gain 48 (the camera refused the value). The gain is 0."})
        assert [s["gain"][1] for s in control_sets(app, camera_id) if len(s) > 1] == [16, 32, 48, 0]


def test_t_req_183_a_gain_walk_past_its_limit_gives_the_chosen_exposure_at_the_gain_floor(monkeypatch):
    """T-REQ-183, 1.3d items 7 and 8: the walk of T-REQ-166; after the set of gain 16 the fake delivers 1 fps (the
    virtual clock), so its 10th frame comes after `GAIN_LIMIT_S` (5 s). The last set holds -6 and 0 (the fake is at
    30 fps again); `state` `done`, `gain_reason` `timed-out`; the camera and the config hold -6 and 0; `add_light`
    of phase 1 stays."""
    faults = (((("exposure", -6), ("gain", 16)), 1, "rate:1"), ((("exposure", -6), ("gain", 0)), 1, "rate:30"))
    with capture_app(monkeypatch, [gain_script(set_faults=faults)]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "done", "the search ends")
        assert_search_end(app, camera_id, "done", "timed-out", {"exposure": (False, -6), "gain": (False, 0)}, -6, 0, {
            "add_light": ADD_LIGHT_DARK,
            "gain_search_failed": "Camera {}: the gain search failed: it took more than 5 s. The gain is 0."})
        assert [s["gain"][1] for s in control_sets(app, camera_id) if len(s) > 1] == [16, 0]
        assert search_of(app, camera_id)["gain_trials"] == []


def test_t_req_184_a_last_set_that_reads_back_another_gain(monkeypatch):
    """T-REQ-184, 1.3d item 5 [8KWZ 32]: the walk of T-REQ-166; its last set (-6 and 79) reads back -6 and gain 83.
    The search keeps -6; `gain_reason` `readback-differs`; no set after it; the camera and the config hold -6 and 83;
    the warning `gain_search_failed` with the gain of the read-back. Prevents: a loop that ignores that read-back."""
    script = gain_script(set_faults=(((("exposure", -6), ("gain", 79)), 2, "readback:gain=83"),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "done", "the search ends")
        assert_search_end(app, camera_id, "done", "readback-differs", {"exposure": (False, -6), "gain": (False, 79)},
                          -6, 83, {"gain_search_failed": "Camera {}: the gain search failed: gain 79 read back as 83. "
                                                         "The gain is 83."})
        assert (search_of(app, camera_id)["chosen"], search_of(app, camera_id)["gain"]) == (-6, 83)


def test_t_req_185_a_last_set_that_reads_back_another_exposure(monkeypatch):
    """T-REQ-185, 1.3d item 8: the walk of T-REQ-166; its last set (-6 and 79) reads back exposure -5. The search fails
    with `readback-differs`; the held set -8 and `gain_before` 20 follows; the camera and the config hold -8 and 20;
    the warning `exposure_search_failed`. Prevents: a last set accepted with another exposure."""
    script = gain_script(set_faults=(((("exposure", -6), ("gain", 79)), 2, "readback:exposure=-5"),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "failed", "the search fails")
        assert_search_end(app, camera_id, "failed", None, {"exposure": (False, -8), "gain": (False, 20)}, -8, 20, {
            "exposure_search_failed": "Camera {}: the exposure search failed: exposure -6 read back as -5. The "
                                      "exposure is -8 again."})
        assert search_of(app, camera_id)["reason"] == "readback-differs"
        assert control_sets(app, camera_id)[-2] == {"exposure": (False, -6), "gain": (False, 79)}


def test_t_req_186_the_config_holds_the_gain_that_the_search_set_and_the_response_has_its_warning(monkeypatch):
    """T-REQ-186, 1.3d items 1 and 8, 1.5: the search of T-REQ-166 ends at -6 and 79; then the camera moves its gain to
    50, and the read of the controls gives 50. The button starts a search whose gain floor returns an error: its last
    set holds `gain_before` 50, so the config holds 50, not the 79 of the config. The response of the button has the
    warning `gain_search_failed`, as the status."""
    with capture_app(monkeypatch, [gain_script(set_faults=(((("gain", 0),), 2, "error"),))]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("gain") == 79, "the first search ends")
        app.wait_state(camera_id, "ready")
        source = app.factory.sources[camera_id]
        with source._lock:
            source._controls["gain"][2] = 50  # the camera moves its gain (no set of SkellyCam)
        app.wait(lambda: app.status(camera_id)["controls"]["gain"]["value"] == 50, "the read gives gain 50")
        response = press(app)
        assert response.status_code == 200, response.text
        body = response.json()
        text = (f"Camera {camera_id}: the gain search failed: the camera refused the set of gain 0 (the camera refused "
                f"the value). The gain is 50.")
        assert body["results"][camera_id]["gain_reason"] == "set-failed"
        assert control_sets(app, camera_id)[-1] == {"exposure": (False, body["results"][camera_id]["chosen"]),
                                                    "gain": (False, 50)}
        assert body["camera_configs"][camera_id]["gain"] == 50
        assert [item for item in body["warnings"] if item["kind"] == "gain_search_failed"] == [
            {"kind": "gain_search_failed", "camera_ids": [camera_id], "control": "gain", "text": text}]
        assert search_items(app, camera_id)["gain_search_failed"] == text


@pytest.mark.parametrize("fault", ["readback", "error"])
def test_t_req_187_a_failed_held_set_gives_what_the_camera_has(monkeypatch, fault):
    """T-REQ-187, 1.3d item 8: the search of T-REQ-178 (each value slow) fails; its held set (-8 and gain 20) fails
    too, and the search ends with no retry. (1) The set reads back gain 0: the config and the status hold -8 and 0, and
    the text names them. (2) The set returns an error, so no read follows it: the text says that the camera did not
    confirm -8 and 20; the config holds -8 and 20, the values that the next open sets."""
    held_set = (("exposure", -8), ("gain", 20))
    script = gain_script(rate=25.76, set_faults=((held_set, 1, "readback:gain=0" if fault == "readback" else "error"),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        assert app.apply([auto(app, camera_id, **HELD)]).status_code == 200
        app.wait(lambda: search_of(app, camera_id).get("state") == "failed", "the search fails")
        detail = "no exposure from -12 to -5 keeps 30 fps"
        if fault == "readback":
            assert_search_end(app, camera_id, "failed", None, dict((name, (False, v)) for name, v in held_set), -8, 0, {
                "exposure_search_failed": f"Camera {{}}: the exposure search failed: {detail}; then gain 20 read back "
                                          f"as 0. The exposure is -8 and the gain is 0."})
            return
        app.wait_state(camera_id, "ready", "too_slow")
        assert control_sets(app, camera_id)[-1] == {"exposure": (False, -8), "gain": (False, 20)}
        assert search_items(app, camera_id) == {"exposure_search_failed": (
            f"Camera {camera_id}: the exposure search failed: {detail}; then the camera refused the set of exposure -8 "
            f"and gain 20 (the camera refused the value). The camera did not confirm exposure -8 and gain 20.")}
        config = group_state(app)["configs"][camera_id]
        assert (config["exposure"], config["gain"]) == (-8, 20)


def test_no_search_set_after_the_stop_of_the_control_thread():
    """windows-capture.md 11.5.4, camera-requests.md 1.3d item 14: the control thread makes no call after the stop, also
    for a set of the search (an exposure value, or a set that holds the gain); it sends no reply."""
    import queue
    import threading
    from types import SimpleNamespace

    from skellycam.core.camera.capture.camera_loop import _ControlThread

    calls = []
    control = _ControlThread.__new__(_ControlThread)
    control.stop = threading.Event()
    control.stop.set()
    control.loop = SimpleNamespace(source=SimpleNamespace(set_controls=lambda changes: calls.append(changes) or {}),
                                   search_replies=queue.Queue(), camera_id="a1b2", _publish_controls=lambda state: None)
    control._search_set(-8)
    control._search_set({"exposure": -8, "gain": 20})
    assert calls == [] and control.loop.search_replies.empty()


def test_the_clamp_and_the_hung_filter_of_an_apply_request():
    """camera-requests.md 1.1, 1.5 [NYT6]; windows-capture.md 7.6 item 19 [U Q1160]: `_clamp` gives one
    `exposure_clamped` item for each selected camera in MANUAL above `MAX_MANUAL_EXPOSURE` and clamps each such
    config; `_hung` gives one `camera_hung` item for each selected hung camera and drops only those configs."""
    from skellycam.core.camera.config.camera_config import MAX_MANUAL_EXPOSURE, CameraConfig
    from skellycam.core.camera_group.camera_group_manager import _clamp, _hung

    configs = {"a": CameraConfig(camera_id="a", exposure_mode="MANUAL", exposure=MAX_MANUAL_EXPOSURE + 2),
               "b": CameraConfig(camera_id="b", exposure_mode="MANUAL", exposure=MAX_MANUAL_EXPOSURE),
               "c": CameraConfig(camera_id="c", exposure_mode="AUTO", exposure=MAX_MANUAL_EXPOSURE + 2),
               "d": CameraConfig(camera_id="d", exposure_mode="MANUAL", exposure=MAX_MANUAL_EXPOSURE + 2,
                                 use_this_camera=False)}
    clamped, out = _clamp(configs)
    assert [item["camera_ids"] for item in clamped] == [["a"]]
    assert clamped[0]["text"] == (f"Camera a: manual exposure {MAX_MANUAL_EXPOSURE + 2} is above the limit "
                                  f"{MAX_MANUAL_EXPOSURE}. The exposure is {MAX_MANUAL_EXPOSURE}.")
    assert {cid: config.exposure for cid, config in out.items()} == {
        "a": MAX_MANUAL_EXPOSURE, "b": MAX_MANUAL_EXPOSURE, "c": MAX_MANUAL_EXPOSURE + 2, "d": MAX_MANUAL_EXPOSURE}
    assert out["b"] is configs["b"] and out["c"] is configs["c"]
    hung, kept = _hung(out, {"a", "d"})
    assert [(item["kind"], item["camera_ids"]) for item in hung] == [("camera_hung", ["a"])]
    assert list(kept) == ["b", "c", "d"]  # an unselected hung camera stays in the request
