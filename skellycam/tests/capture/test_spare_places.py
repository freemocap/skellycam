"""T-CAP-180, T-CAP-181, T-CAP-183 to T-CAP-186: the spare places of a group (specs/windows-capture.md 5.2, 8.3 and 11.3; Q1055
of ADR-H6MG). T-CAP-182 is in test_camera_requests.py, beside the other test of `cameras_left_out`."""

import itertools
import json
import time

import pytest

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


@pytest.mark.capture_timing
def test_t_cap_181_a_camera_never_in_the_group_joins_through_a_spare(monkeypatch, tmp_path):
    """T-CAP-181, 5.2, 11.3: in camera processes, a camera that was never in the group joins it with no reopen of the
    other camera, at the largest gate count, and a take records both."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript()], workers="process", warm_up_frames=20) as app:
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
        app.detect()
        assert app.apply([app.config(first), app.config(second)]).status_code == 200
        app.wait_state(first, "ready")
        # no wait for `ready` of the second camera: on the virtual clock its time in `ready` can be shorter than one poll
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


@pytest.mark.capture_timing
def test_t_cap_184_the_first_camera_waits_at_the_gate_for_a_joining_camera(monkeypatch):
    """T-CAP-184, 5.2, 11.3: the spare that B takes is the status that A's camera process holds. While B stalls and is
    still in the gate, A takes at most one frame in 0.5 s; after B is `dead` (2 s with no frame), A takes frames
    again."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="stall")], workers="process",
                     warm_up_frames=20) as app:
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


CLOSE = "/skellycam/camera/group/close/all"


def dead_group(app, ids, dead):
    """Open `ids`; each camera of `dead` (a fake with `on_arm="remove"`) is then removed: `dead`, device-removed."""
    app.detect()
    assert app.apply([app.config(camera_id) for camera_id in ids]).status_code == 200
    for camera_id in ids:
        app.wait_state(camera_id, "ready")
    for camera_id in dead:
        app.factory.logs[camera_id].arm()
    for camera_id in dead:
        app.wait_state(camera_id, "dead")


def left_out(response):
    return [i for item in response.json()["warnings"] if item["kind"] == "cameras_left_out" for i in item["camera_ids"]]


def opens(app, camera_id):
    return app.factory.logs[camera_id].opens.value


def test_t_cap_186_the_failed_cameras_of_a_closed_group_are_carried_into_the_reopen(monkeypatch):
    """T-CAP-186, 11.3 [U Q1078]: after a close of all groups, an apply with `carry_failures` puts the camera that was
    `dead` into the new group as `dead`, with its failure, no camera process and no open; a healthy camera opens; an
    untick and a tick keep it `dead`; the retry opens it exactly once, and it reaches `ready`."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        before = {camera_id: opens(app, camera_id) for camera_id in (first, second)}
        assert app.client.delete(CLOSE).status_code == 200
        response = app.apply([app.config(first), app.config(second)], carry=True)
        assert response.status_code == 200, response.text
        app.wait_state(first, "ready")
        assert opens(app, first) == before[first] + 1, "a healthy camera is a plain open"
        assert app.state(second) == "dead" and app.status(second)["failure"]["code"] == "device-removed"
        assert second not in app.group.cameras.camera_workers, "no camera process"
        assert opens(app, second) == before[second], "no open"
        state = app.manager.to_state_dict()
        assert any(group["cameras"].get(second, {}).get("status", {}).get("state") == "dead"
                   for group in state["camera_groups"].values())
        assert app.apply([app.config(second, use_this_camera=False)]).status_code == 200  # an untick, then a tick
        assert app.apply([app.config(second)]).status_code == 200
        assert app.state(second) == "dead" and opens(app, second) == before[second]
        app.factory.logs[second].armed.value = 0  # the camera works again
        response = app.apply([app.config(second)], retry=[second])
        assert response.status_code == 200, response.text
        app.wait_state(second, "ready")
        app.wait_clock(1.0)
        assert opens(app, second) == before[second] + 1, "the retry opens it exactly once"
        assert app.state(second) == "ready"


def test_t_cap_186_a_connect_with_no_flag_is_a_new_start(monkeypatch):
    """T-CAP-186, 11.3: Close All, then Connect with no `carry_failures`, opens the camera that had failed."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        app.factory.logs[second].armed.value = 0
        before = opens(app, second)
        assert app.client.delete(CLOSE).status_code == 200
        assert app.apply([app.config(first), app.config(second)]).status_code == 200
        app.wait(lambda: opens(app, second) == before + 1, "no flag: a new start")


def test_t_cap_186_a_carried_camera_in_the_retry_list_opens(monkeypatch):
    """T-CAP-186, 11.3: a camera of the memory that `retry_camera_ids` names is not carried: it opens."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        app.factory.logs[second].armed.value = 0
        before = opens(app, second)
        assert app.client.delete(CLOSE).status_code == 200
        response = app.apply([app.config(first), app.config(second)], retry=[second], carry=True)
        assert response.status_code == 200, response.text
        app.wait_state(second, "ready")
        assert opens(app, second) == before + 1


def test_t_cap_186_a_plain_connect_clears_the_memory(monkeypatch):
    """T-CAP-186, 11.3: the memory of a close goes at the next group: after a plain connect of A and a second close
    (A healthy), a carry opens B."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        app.factory.logs[second].armed.value = 0
        assert app.client.delete(CLOSE).status_code == 200
        assert app.apply([app.config(first)]).status_code == 200
        app.wait_state(first, "ready")
        assert app.client.delete(CLOSE).status_code == 200
        before = opens(app, second)
        assert app.apply([app.config(first), app.config(second)], carry=True).status_code == 200
        app.wait(lambda: opens(app, second) == before + 1, "B opens: no memory from before the plain connect")


def test_t_cap_186_an_unselected_dead_camera_stays_dead_across_the_reopen(monkeypatch):
    """T-CAP-186, 11.3, 8.3 [U Q1078] (the fourth review, P2): B dies, B is unticked, the reopen carries with B not in
    the request; a later select of B with no retry keeps it `dead`, with no open."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove"), FakeScript()]) as app:
        first, second, third = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.apply([app.config(second, use_this_camera=False)]).status_code == 200
        before = opens(app, second)
        assert app.client.delete(CLOSE).status_code == 200
        assert app.apply([app.config(first), app.config(third)], carry=True).status_code == 200
        app.wait_state(first, "ready")
        response = app.apply([app.config(second)])
        assert response.status_code == 200, response.text
        app.wait_clock(1.0)
        assert app.state(second) == "dead" and opens(app, second) == before, "a tick opened the dead camera"
        assert [item["camera_ids"] for item in response.json()["warnings"] if item["kind"] == "camera_not_retried"] == [[second]]


def test_t_cap_186_a_carried_camera_leaves_4_places_for_new_cameras(monkeypatch):
    """T-CAP-186, 11.3 [U Q1080] (the fourth review, P1): with one carried camera, 4 new cameras still join."""
    scripts = [FakeScript(), FakeScript(on_arm="remove")] + [FakeScript() for _ in range(4)]
    with capture_app(monkeypatch, scripts) as app:
        first, second, *new = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.client.delete(CLOSE).status_code == 200
        assert app.apply([app.config(first), app.config(second)], carry=True).status_code == 200
        app.wait_state(first, "ready")
        for camera_id in new:
            response = app.apply([app.config(camera_id)])
            assert response.status_code == 200, response.text
            assert left_out(response) == [], camera_id
            app.wait_state(camera_id, "ready")


def test_t_cap_186_each_carried_camera_gets_a_place(monkeypatch):
    """T-CAP-186, 11.3 [U Q1078] (the fourth review, P6): 5 `dead` cameras are each carried, with no `cameras_left_out`,
    and none opens at a second reopen."""
    scripts = [FakeScript()] + [FakeScript(on_arm="remove") for _ in range(5)]
    with capture_app(monkeypatch, scripts) as app:
        first, *dead = app.factory.camera_ids
        dead_group(app, [first, *dead], dead)
        before = {camera_id: opens(app, camera_id) for camera_id in dead}
        for attempt in range(2):
            assert app.client.delete(CLOSE).status_code == 200
            response = app.apply([app.config(camera_id) for camera_id in [first, *dead]], carry=True)
            assert response.status_code == 200, response.text
            assert left_out(response) == []
            app.wait_state(first, "ready")
            assert [app.state(camera_id) for camera_id in dead] == ["dead"] * 5, attempt
        assert {camera_id: opens(app, camera_id) for camera_id in dead} == before


def test_t_cap_186_a_carried_camera_has_the_identity_of_its_restore_file(monkeypatch, tmp_path):
    """T-CAP-186, 11.3 (unix-capture.md 4.7.1) (the fourth review, P9): the carried camera gets its restore identity,
    so a retry writes and removes its restore file."""
    factory = FakeSourceFactory([FakeScript(), FakeScript(on_arm="remove")], clock=VirtualClock())
    first, second = factory.camera_ids
    app = CaptureApp(monkeypatch, factory, restore_store=tmp_path)
    try:
        dead_group(app, [first, second], [second])
        assert app.client.delete(CLOSE).status_code == 200
        assert app.apply([app.config(first), app.config(second)], carry=True).status_code == 200
        identities = app.group.cameras.restore_identities
        assert identities.get(second), "the carried camera has no restore identity"
    finally:
        app.close()




MODES_60 = ((640, 480, 30, 1, "MJPG"), (640, 480, 60, 1, "MJPG"))


def test_t_cap_186_a_carried_camera_takes_no_part_in_the_fall_back_at_60_fps(monkeypatch):
    """T-CAP-186, 11.3 [U Q1078] (the fifth review, R5-1): B failed at `set mode` (no wedge code) in a group at 60 fps;
    a carry reopen at 60 fps keeps B failed: the fall back to 30 fps does not retry it, the group stays at 60 fps,
    and the answer has no `rate_fallback` and no `start_failure` for B."""
    b_script = FakeScript(modes=MODES_60, fail_opens=(2, 3), open_failure=("set mode", "no such mode"))
    with capture_app(monkeypatch, [FakeScript(modes=MODES_60), b_script]) as app:
        first, second = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(first), app.config(second)]).status_code == 200
        app.wait_state(first, "ready")
        app.wait_state(second, "ready")
        assert app.apply([app.config(first, framerate=60.0), app.config(second, framerate=60.0)]).status_code == 200
        app.wait_state(first, "ready")
        app.wait_state(second, "failed")
        assert app.apply([app.config(first, framerate=60.0), app.config(second, framerate=60.0)]).status_code == 200
        app.wait_state(first, "ready")
        assert app.group.configs[first].framerate == 60.0
        assert app.client.delete(CLOSE).status_code == 200
        before = opens(app, second)
        response = app.apply([app.config(first, framerate=60.0), app.config(second, framerate=60.0)], carry=True)
        assert response.status_code == 200, response.text
        app.wait_state(first, "ready")
        app.wait_clock(1.0)
        assert opens(app, second) == before, "the fall back opened the carried camera"
        assert app.state(second) == "failed"
        assert app.group.configs[first].framerate == 60.0, "the carried failure made the group fall back"
        kinds = [item["kind"] for item in response.json()["warnings"]]
        assert "rate_fallback" not in kinds and "start_failure" not in kinds, kinds


def test_t_cap_186_a_start_that_raises_keeps_the_memory(monkeypatch):
    """T-CAP-186, 11.3 (the fifth review, R5-4): the memory is cleared only when the group is made: after a start that
    raises, the next carry still keeps B `dead`."""
    from skellycam.core.camera_group import camera_group as group_module

    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        app.factory.logs[second].armed.value = 0  # B would work if it were opened
        assert app.client.delete(CLOSE).status_code == 200
        real, calls = group_module.CameraGroup.start, []

        async def start_raises_once(self):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("the start raises")
            return await real(self)

        monkeypatch.setattr(group_module.CameraGroup, "start", start_raises_once)
        before = opens(app, second)
        assert app.apply([app.config(first), app.config(second)], carry=True).status_code == 500
        assert app.apply([app.config(first), app.config(second)], carry=True).status_code == 200
        app.wait_state(first, "ready")
        app.wait_clock(1.0)
        assert opens(app, second) == before and app.state(second) == "dead"
