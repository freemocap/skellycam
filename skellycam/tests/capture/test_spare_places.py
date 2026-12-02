"""T-CAP-180, T-CAP-181, T-CAP-183 to T-CAP-186: the spare places of a group (specs/windows-capture.md 5.2, 8.3 and 11.3; Q1055
of ADR-H6MG). T-CAP-182 is in test_camera_requests.py, beside the other test of `cameras_left_out`."""

import itertools
import json
import time

from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_status import STATES, CameraStatus
from skellycam.tests.capture.capture_session import CaptureApp, capture_app, ready_app_steps, take_rows
from skellycam.tests.capture.fake_source import FakeScript, FakeSourceFactory, VirtualClock
from skellycam.tests.capture.test_restore_store import AUTO_BEFORE, file_of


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


def gate_snapshot(statuses, first, second):
    """The gate counts of two cameras in one snapshot: A read before and after B, unchanged."""
    for _ in range(1000):
        a, b = statuses[first].frame_count.value, statuses[second].frame_count.value
        if statuses[first].frame_count.value == a:
            return a, b
    raise AssertionError("no snapshot of the two gate counts in 1000 reads")


def test_t_cap_181_a_camera_never_in_the_group_joins_through_a_spare(monkeypatch, tmp_path):
    """T-CAP-181, 5.2, 11.3: in camera processes, a camera that was never in the group joins it with no reopen of the
    other camera, at the largest gate count, and a take records both."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()], workers="process") as app:
        first, second = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(first)]).status_code == 200
        app.wait_state(first, "ready")
        pid, ring, opens = app.worker(first).worker.pid, app.ring_name(first), app.factory.logs[first].opens.value
        sets = app.factory.logs[first].sets.value
        statuses = app.group.cameras.orchestrator.camera_statuses
        before = statuses[first].frame_count.value
        response = app.apply([app.config(second)])
        assert response.status_code == 200, response.text
        assert not [item for item in response.json()["warnings"] if item["kind"] == "cameras_left_out"]
        assert second in app.group.configs
        app.wait_state(second, "ready")
        app.wait(lambda: statuses[first].frame_count.value > before + 10, "frames of the two cameras in one gate")
        a, b = gate_snapshot(statuses, first, second)
        assert b > before and abs(a - b) <= 1, (before, a, b)
        assert (app.worker(first).worker.pid, app.ring_name(first)) == (pid, ring)
        assert app.factory.logs[first].opens.value == opens
        assert app.factory.logs[first].sets.value == sets, "A gets no set call"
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


def test_t_cap_184_the_first_camera_waits_at_the_gate_for_a_joining_camera(monkeypatch):
    """T-CAP-184, 5.2, 11.3: the spare that B takes is the status that A's camera process holds. While B stalls and is
    still in the gate, A takes at most one frame in 0.5 s; after B is `dead` (2 s with no frame), A takes frames
    again."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="stall")], workers="process") as app:
        first, second = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(first)]).status_code == 200
        app.wait_state(first, "ready")
        assert app.apply([app.config(second)]).status_code == 200
        app.wait_state(second, "ready")
        statuses = app.group.cameras.orchestrator.camera_statuses
        joined = statuses[second].frame_count.value
        app.wait(lambda: statuses[second].frame_count.value > joined + 10, "frames of B in the gate")
        app.factory.logs[second].arm()
        time.sleep(0.2)
        held = statuses[first].frame_count.value
        time.sleep(0.5)
        moved = statuses[first].frame_count.value - held
        # read after A: `dead` is final, so B in the gate now means B was in the gate for the whole window (it has
        # 2 s to go `dead`; the window ends 0.7 s after the stall), and a loaded runner only shortens the margin
        assert app.state(second) in ("ready", "checking", "too_slow"), "B is still in the gate"
        assert moved <= 1, f"A waits at the gate for B: it took {moved} frames"
        app.wait_state(second, "dead")
        after = statuses[first].frame_count.value
        app.wait(lambda: statuses[first].frame_count.value > after + 10, "A takes frames again")


def test_t_cap_185_a_joining_camera_writes_its_restore_file(monkeypatch, tmp_path):
    """T-CAP-185, 11.3 (unix-capture.md 4.7.1): a camera that joins through a spare gets the identity of its restore
    file, so its camera process writes the file at its first set."""
    factory = FakeSourceFactory([FakeScript(controls=AUTO_BEFORE, keeps_controls=True),
                                 FakeScript(controls=AUTO_BEFORE, keeps_controls=True)], clock=VirtualClock())
    first, second = factory.camera_ids
    path = file_of(tmp_path, factory, second)
    app = CaptureApp(monkeypatch, factory, restore_store=tmp_path)
    try:
        app.detect()
        assert app.apply([app.config(first)]).status_code == 200
        app.wait_state(first, "ready")
        assert not path.exists()
        assert app.apply([app.config(second)]).status_code == 200
        app.wait_state(second, "ready")
        entry = json.loads(path.read_text(encoding="utf-8"))
        assert entry["record"]["before"]["exposure"] == [True, True, -6]
    finally:
        app.close()


def test_t_cap_186_the_failed_cameras_of_a_closed_group_are_carried_into_the_reopen(monkeypatch):
    """T-CAP-186, 11.3 [U Q1078]: after a close of all groups, an apply with `carry_failures` puts the camera that was
    `dead` into the new group as `dead`, with its failure, no camera process and no open; a healthy camera opens; a
    retry opens the carried camera in its place. With no flag (Close All, then Connect) the camera opens."""
    scripts = [FakeScript(), FakeScript(removed_after_frame=120)]
    with capture_app(monkeypatch, scripts) as app:
        first, second = app.factory.camera_ids
        ready_app_steps_until_dead(app, first, second)
        opens = {camera_id: app.factory.logs[camera_id].opens.value for camera_id in (first, second)}
        assert app.client.delete("/skellycam/camera/group/close/all").status_code == 200
        response = app.apply([app.config(first), app.config(second)], carry=True)
        assert response.status_code == 200, response.text
        app.wait_state(first, "ready")
        assert app.factory.logs[first].opens.value == opens[first] + 1, "a healthy camera is a plain open"
        assert app.state(second) == "dead" and app.status(second)["failure"]["code"] == "device-removed"
        assert second not in app.group.cameras.camera_workers, "no camera process"
        assert app.factory.logs[second].opens.value == opens[second], "no open"
        state = app.manager.to_state_dict()
        assert any(group["cameras"].get(second, {}).get("status", {}).get("state") == "dead" for group in state["camera_groups"].values())
        assert app.apply([app.config(second, use_this_camera=False)]).status_code == 200  # an untick, then a tick
        assert app.apply([app.config(second)]).status_code == 200
        assert app.state(second) == "dead" and app.factory.logs[second].opens.value == opens[second]
        response = app.apply([app.config(second)], retry=[second])
        assert response.status_code == 200, response.text
        app.wait(lambda: app.factory.logs[second].opens.value == opens[second] + 1, "the retry opens it")
    with capture_app(monkeypatch, scripts) as app:
        first, second = app.factory.camera_ids
        ready_app_steps_until_dead(app, first, second)
        opens = app.factory.logs[second].opens.value
        assert app.client.delete("/skellycam/camera/group/close/all").status_code == 200
        assert app.apply([app.config(first), app.config(second)]).status_code == 200
        app.wait(lambda: app.factory.logs[second].opens.value == opens + 1, "no flag: a new start")


def ready_app_steps_until_dead(app, first, second):
    app.detect()
    assert app.apply([app.config(first), app.config(second)]).status_code == 200
    app.wait_state(first, "ready")
    app.wait_state(second, "dead")
