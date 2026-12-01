"""T-CAP-180, T-CAP-181 and T-CAP-183: the spare places of a group (specs/windows-capture.md 5.2, 8.3 and 11.3; Q1055
of ADR-H6MG). T-CAP-182 is in test_camera_requests.py, beside the other test of `cameras_left_out`."""

import itertools

from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_status import STATES, CameraStatus
from skellycam.tests.capture.capture_session import capture_app, ready_app_steps, take_rows
from skellycam.tests.capture.fake_source import FakeScript


def test_t_cap_180_the_spare_statuses_never_hold_the_gate(monkeypatch):
    """T-CAP-180, 5.2: a spare status (state none) changes no gate decision in any state of two cameras, and a camera
    process that holds the spares of its group reaches `ready` and takes frames. A spare that stayed `starting` would
    stop each camera at `waiting`."""
    from skellycam.core.camera.camera_manager import SPARE_PLACES

    assert SPARE_PLACES == 4
    a, b = CameraStatus(), CameraStatus()
    a.frame_count.value, b.frame_count.value = 5, 7
    spares = {f"spare-{i}": CameraStatus() for i in range(SPARE_PLACES)}
    bare = CameraOrchestrator.from_statuses({"a": a, "b": b})
    spared = CameraOrchestrator.from_statuses({"a": a, "b": b, **spares})
    for state_a, state_b in itertools.product((None, *STATES), repeat=2):
        a.set_state(state_a)
        b.set_state(state_b)
        for camera_id in ("a", "b"):
            assert spared.should_grab_by_id(camera_id) == bare.should_grab_by_id(camera_id), (state_a, state_b)
        assert spared.largest_gate_count() == bare.largest_gate_count()

    with capture_app(monkeypatch, [FakeScript()]) as app:
        ready_app_steps(app)
        camera_id = app.factory.camera_ids[0]
        held = app.worker(camera_id).orchestrator.camera_statuses
        assert len(held) == 1 + SPARE_PLACES
        assert [status.state for key, status in held.items() if key != camera_id] == [None] * SPARE_PLACES
        status = app.group.cameras.orchestrator.camera_statuses[camera_id]
        start = status.frame_count.value
        app.wait_clock(1.0)
        assert status.frame_count.value >= start + 30


def test_t_cap_181_a_camera_never_in_the_group_joins_through_a_spare(monkeypatch, tmp_path):
    """T-CAP-181, 5.2, 11.3: in camera processes, a camera that was never in the group joins it with no reopen of the
    other camera, at the largest gate count, and a take records both."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()], workers="process") as app:
        first, second = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(first)]).status_code == 200
        app.wait_state(first, "ready")
        pid, ring, opens = app.worker(first).worker.pid, app.ring_name(first), app.factory.logs[first].opens.value
        statuses = app.group.cameras.orchestrator.camera_statuses
        before = statuses[first].frame_count.value
        response = app.apply([app.config(second)])
        assert response.status_code == 200, response.text
        assert not [item for item in response.json()["warnings"] if item["kind"] == "cameras_left_out"]
        assert second in app.group.configs
        app.wait_state(second, "ready")
        assert statuses[second].frame_count.value >= before
        app.wait(lambda: statuses[second].frame_count.value > statuses[first].frame_count.value - 2
                 and statuses[first].frame_count.value > before + 10, "the two cameras in one gate")
        assert abs(statuses[first].frame_count.value - statuses[second].frame_count.value) <= 1
        assert (app.worker(first).worker.pid, app.ring_name(first)) == (pid, ring)
        assert app.factory.logs[first].opens.value == opens
        assert app.record_start(tmp_path).status_code == 200
        started = statuses[first].frame_count.value
        app.wait(lambda: statuses[first].frame_count.value > started + 30, "frames of the take")
        assert app.record_stop().status_code == 200
        assert take_rows(tmp_path, first) and take_rows(tmp_path, second)


def test_t_cap_183_an_unselect_and_a_select_do_not_reopen_a_dead_camera(monkeypatch):
    """T-CAP-183, 8.3 [ADR-6YX0, proposed]: a camera that was `dead` (device removed, a wedge code) when it was
    unselected comes back `dead` with its failure and no new process when a request selects it again; only
    `retry_camera_ids` opens it again."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(removed_after_frame=120)]) as app:
        first, second = app.factory.camera_ids
        ready_app_steps(app)
        app.wait_state(second, "dead")
        def opens_now():
            return {camera_id: app.factory.logs[camera_id].opens.value for camera_id in (first, second)}

        opens = opens_now()
        assert app.apply([app.config(second, use_this_camera=False)]).status_code == 200
        assert second not in app.group.configs
        response = app.apply([app.config(second)])
        assert response.status_code == 200, response.text
        assert second in app.group.configs and app.state(second) == "dead"
        assert app.status(second)["failure"]["code"] == "device-removed"
        assert [item["camera_ids"] for item in response.json()["warnings"] if item["kind"] == "camera_not_retried"] == [[second]]
        assert opens_now() == opens
        response = app.apply([app.config(second)], retry=[second])
        assert response.status_code == 200, response.text
        app.wait_state(second, "ready", "dead")
        assert opens_now() == {first: opens[first], second: opens[second] + 1}
