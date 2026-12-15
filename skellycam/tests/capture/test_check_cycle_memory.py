"""T-CAP-313 to T-CAP-332: the memory of failed cameras for a host check (specs/windows-capture.md 8.3, 11.3;
specs/host-api.md 6a; ADR-GN2W).

The close writes the memory at its end, also after a raise; a cut close and an ended process with no failure get an
entry; `cut_camera_ids()` names the processes that a close ended by force.
"""
import asyncio
import contextlib
import logging
import multiprocessing
import threading
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from skellycam.core.camera.camera_manager import CamerasNotClosed, CameraManager
from skellycam.core.camera.camera_worker import CameraWorker
from skellycam.core.camera.capture.failure_codes import LEFT_OUT_REASONS, blocks
from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera_group.camera_group import CameraGroup
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_status import CameraStatus
from skellycam.core.ipc.process_management.managed_worker import ManagedThread, ManagedWorker
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.ipc.pubsub.pubsub_manager import PubSubTopicManager
from skellycam.core.types.type_overloads import TopicSubscriptionQueue
from skellycam.tests.capture.capture_session import capture_app, ready_app_steps
from skellycam.tests.capture.fake_source import FakeScript
from skellycam.tests.capture.test_spare_places import CLOSE, dead_group

ZOMBIE = "the camera process still runs after a kill"


class Worker(ManagedWorker):
    """A stand-in camera process: `ends` says when it ends ("join", "terminate", "kill" or "never")."""
    pid, exitcode = 123, None

    def __init__(self, ends="join", exitcode=0, on_join=None, join_raises=None, alive=True):
        super().__init__(name="stand-in", shutdown_flag=multiprocessing.Value("b", False))
        self.ends, self.end_code, self.on_join, self.join_raises = ends, exitcode, on_join, join_raises
        self.alive, self.exitcode = alive, None if alive else exitcode
        self.terminated = self.killed = False

    def start(self):
        pass

    def is_alive(self):
        return self.alive

    def join(self, timeout=None):
        if self.join_raises is not None:
            raise self.join_raises
        if self.on_join is not None:
            self.on_join()
        if (self.ends == "join" or (self.ends == "terminate" and self.terminated)
                or (self.ends == "kill" and self.killed)):
            self.alive = False
            self.exitcode = self.end_code if self.ends == "join" else -15 if self.ends == "terminate" else -9

    def terminate(self):
        self.terminated = True

    def kill(self):
        self.killed = True


@pytest.fixture
def quiet(monkeypatch):
    for name in ("trace", "success"):
        monkeypatch.setattr(logging.Logger, name, logging.Logger.debug, raising=False)


def ipc():
    subscription = Mock(spec=TopicSubscriptionQueue)
    return CameraGroupIPC(group_id="memory-test", pubsub=Mock(spec=PubSubTopicManager),
                          extracted_config_subscription=subscription, recording_finished_subscription=subscription,
                          diagnostics_subscription=multiprocessing.Queue(),
                          global_kill_flag=multiprocessing.Value("b", False),
                          heartbeat_timestamp=multiprocessing.Value("d", time.perf_counter()))


def status(state="ready", code=None, stage="streaming"):
    out = CameraStatus()
    out.set_state(state)
    if code is not None:
        out.update_info(failure=dict(camera_id="x", stage=stage, reason=f"reason {code}", code=code))
    return out


def manager(statuses: dict, workers: dict, memory=None) -> CameraManager:
    """A `CameraManager` with these statuses and stand-in workers; `memory` is the shared `closed_failures`."""
    cameras = CameraManager(ipc=ipc(), orchestrator=CameraOrchestrator.from_statuses(statuses), camera_workers={},
                            closed_failures={} if memory is None else memory)
    for camera_id, worker in workers.items():
        cameras.camera_workers[camera_id] = CameraWorker(camera_id=camera_id, worker=worker, ipc=cameras.ipc,
                                                         orchestrator=cameras.orchestrator)
    return cameras


def code_of(cameras, camera_id):
    return cameras.closed_failures[camera_id][1]["code"]


def test_t_cap_313_a_cut_close_names_each_class_and_writes_the_memory(quiet):
    """T-CAP-313: a worker that ends in the first join is not cut; after the terminate, `terminated`; after the kill,
    `killed`; never, `not-killed`. An unselected worker and an old worker of a retry are named too. Each cut camera has
    a memory entry that replaces its copied `stalled`, written before the raise."""
    ids = ["clean", "term", "kill", "zombie"]
    cameras = manager({camera_id: status() for camera_id in ids},
                      {"clean": Worker("join"), "term": Worker("terminate"), "kill": Worker("kill"),
                       "zombie": Worker("never")})
    cameras.orchestrator.camera_statuses["term"].set_state("dead")
    cameras.orchestrator.camera_statuses["term"].update_info(failure=dict(camera_id="term", stage="streaming",
                                                                          reason="no frame", code="stalled"))
    removed = CameraWorker(camera_id="unticked", worker=Worker("kill"), ipc=cameras.ipc,
                           orchestrator=cameras.orchestrator)
    cameras.removed_workers["unticked"] = removed
    cameras.removed_statuses["unticked"] = status("failed")
    cameras.lost_workers.append(CameraWorker(camera_id="clean", worker=Worker("terminate"), ipc=cameras.ipc,
                                             orchestrator=cameras.orchestrator))
    with pytest.raises(CamerasNotClosed) as raised:
        cameras.close()
    assert raised.value.failures == {"zombie": ZOMBIE}
    assert cameras.cut == {"clean": "terminated", "term": "terminated", "kill": "killed", "unticked": "killed",
                           "zombie": "not-killed"}
    assert code_of(cameras, "term") == "camera-close-cut", "the cut entry replaces the copied stalled"
    assert code_of(cameras, "kill") == "camera-close-cut" and code_of(cameras, "unticked") == "camera-close-cut"
    assert code_of(cameras, "zombie") == "not-killed"
    entry = cameras.closed_failures["zombie"]
    assert entry[0] == "failed" and entry[1]["stage"] == "close" and entry[1]["reason"] == ZOMBIE
    assert entry[1]["camera_id"] == "zombie"


def stand_in_group(group_id, cameras, close):
    group = Mock(spec=CameraGroup, id=group_id, camera_ids=list(cameras.orchestrator.camera_statuses),
                 close=close, await_take_end=AsyncMock())
    group.cameras = cameras
    group.diagnostics.return_value = {}
    return group


def group_manager():
    return CameraGroupManager(global_kill_flag=multiprocessing.Value("b", False),
                              worker_registry=Mock(spec=WorkerRegistry))


def test_t_cap_314_cut_camera_ids_of_the_last_close_call(quiet):
    """T-CAP-314, host-api.md 6a: the call with no group clears it; a close that raises still names its cut cameras; a
    second attempt of the same group keeps the cut of the first; the result is a copy."""
    cgm = group_manager()
    cameras = manager({"a": status(), "z": status()}, {"a": Worker("kill"), "z": Worker("never")})

    async def close_group():
        await asyncio.to_thread(cameras.close)

    cgm.camera_groups["g"] = stand_in_group("g", cameras, close_group)
    with pytest.raises(CamerasNotClosed):
        asyncio.run(cgm.close_all_camera_groups())
    assert cgm.cut_camera_ids() == {"a": "killed", "z": "not-killed"}
    cameras.camera_workers["z"].worker.alive = False  # it ends at last; the second attempt cuts nothing
    asyncio.run(cgm.close_all_camera_groups())
    result = cgm.cut_camera_ids()
    assert result == {"a": "killed", "z": "not-killed"}, "the cut of the first attempt stays"
    result["a"] = "changed"
    assert cgm.cut_camera_ids()["a"] == "killed", "a copy"
    asyncio.run(cgm.close_all_camera_groups())  # no group now
    assert cgm.cut_camera_ids() == {}


def test_t_cap_314_a_cancel_still_shows_the_later_writes_of_the_close_thread(quiet):
    """T-CAP-314, L4: a cancel of the call while the close thread runs; the thread then cuts a camera."""
    cgm = group_manager()
    release = threading.Event()
    cameras = manager({"a": status()}, {"a": Worker("kill", on_join=lambda: release.wait(5))})
    started = threading.Event()

    def close_in_thread():
        started.set()
        cameras.close()

    async def close_group():
        await asyncio.to_thread(close_in_thread)

    cgm.camera_groups["g"] = stand_in_group("g", cameras, close_group)

    async def main():
        task = asyncio.ensure_future(cgm.close_all_camera_groups())
        await asyncio.to_thread(started.wait, 5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        release.set()
        for _ in range(100):  # the thread ends its close
            if "a" in cgm.cut_camera_ids():
                break
            await asyncio.sleep(0.05)

    asyncio.run(main())
    assert cgm.cut_camera_ids() == {"a": "killed"}


def test_t_cap_315_a_failure_in_the_close_of_a_camera_is_in_the_memory(quiet):
    """T-CAP-315, 11.3: the status becomes `dead` with `device-removed` while the close joins the process."""
    camera = status()

    def removed():
        camera.update_info(failure=dict(camera_id="a", stage="close", reason="gone", code="device-removed"))
        camera.set_state("dead")

    cameras = manager({"a": camera}, {"a": Worker("join", on_join=removed)})
    cameras.close()
    assert cameras.closed_failures["a"][0] == "dead" and code_of(cameras, "a") == "device-removed"
    assert cameras.cut == {}


def test_t_cap_316_the_copy_keeps_a_blocking_entry(quiet):
    """T-CAP-316, 11.3: a blocking entry stays over a `camera-in-use` status; a non-blocking entry is replaced."""
    memory = {"a": ("failed", dict(camera_id="a", stage="check", reason="left off", code="stalled")),
              "b": ("failed", dict(camera_id="b", stage="open", reason="busy", code="camera-in-use"))}
    cameras = manager({"a": status("failed", "camera-in-use", "open"), "b": status("dead", "stalled")},
                      {"a": Worker(), "b": Worker()}, memory)
    cameras.close()
    assert code_of(cameras, "a") == "stalled" and cameras.closed_failures["a"][1]["stage"] == "check"
    assert code_of(cameras, "b") == "stalled"


@pytest.mark.parametrize("step", ["join", "orchestrator", "save"])
def test_t_cap_325_a_close_step_that_raises_still_writes_the_memory(quiet, monkeypatch, step):
    """T-CAP-325, 11.3 (B1): the first error goes out; the memory holds the `stalled` camera and the live worker."""
    error = RuntimeError(f"{step} failed")
    live = Worker("never", join_raises=error if step == "join" else None)
    cameras = manager({"live": status(), "dead": status("dead", "stalled")},
                      {"live": live, "dead": Worker(alive=False)})  # its process ended before the close
    if step == "orchestrator":
        monkeypatch.setattr(cameras.orchestrator, "close", Mock(side_effect=error))
    if step == "save":
        live.wait_for_recording_save = Mock(side_effect=error)
    with pytest.raises(RuntimeError) as raised:
        cameras.close()
    assert raised.value is error
    assert code_of(cameras, "dead") == "stalled"
    assert code_of(cameras, "live") == "not-killed" and cameras.cut["live"] == "not-killed"


def test_t_cap_326_an_ended_process_with_no_failure_is_process_ended(quiet):
    """T-CAP-326, 11.3 (M2): exit code 3 and no failure gives `process-ended`; 0 gives nothing; 3 with a
    `camera-in-use` failure keeps that failure."""
    cameras = manager({"crash": status(), "fine": status(), "busy": status("failed", "camera-in-use", "open")},
                      {"crash": Worker(exitcode=3), "fine": Worker(exitcode=0), "busy": Worker(exitcode=3)})
    cameras.close()
    assert code_of(cameras, "crash") == "process-ended"
    assert cameras.closed_failures["crash"][1]["stage"] == "close"
    assert "fine" not in cameras.closed_failures
    assert code_of(cameras, "busy") == "camera-in-use"


def test_t_cap_330_a_thread_that_ends_after_its_flag_is_terminated(quiet):
    """T-CAP-330, 11.3 (L3): a THREAD worker cannot be ended by force; one that ends only after its stop flag counts
    as ended by force."""
    flag = multiprocessing.Value("b", False)

    def target():
        while not flag.value:
            time.sleep(0.01)

    thread = ManagedThread(target=target, name="memory-test-thread", shutdown_flag=flag, log_queue=None)
    thread.start()
    cameras = manager({"a": status()}, {"a": thread})
    cameras.close()
    assert cameras.cut == {"a": "terminated"} and code_of(cameras, "a") == "camera-close-cut"


def test_t_cap_327_an_unselect_remembers_a_camera_that_did_not_end_or_failed_in_its_join(quiet):
    """T-CAP-327, 8.3: a process that outlives the join and a camera that became `dead` with `hung` in the join are
    kept failed (`dead`); a camera that ends cleanly is not; one `failed` at the start keeps `failed`. A tick of each
    (no retry) keeps it `dead` with its old process and no new one. The close then has them in the memory."""
    camera = status()

    def removed():
        camera.update_info(failure=dict(camera_id="b", stage="close", reason="no return", code="hung"))
        camera.set_state("dead")

    cameras = manager({"a": status(), "b": camera, "c": status(), "d": status("failed", "camera-in-use", "open")},
                      {"a": Worker("never"), "b": Worker(on_join=removed), "c": Worker(), "d": Worker()})
    for camera_id in "abcd":
        cameras.remove_camera(camera_id)
    assert cameras.removed_failed == {"a": "dead", "b": "dead", "d": "failed"}
    old = {camera_id: cameras.removed_workers[camera_id] for camera_id in "ab"}
    cameras._create_worker = Mock()
    for camera_id in "ab":  # the tick of `CameraGroup.apply` for a camera of `removed_failed` with no retry
        cameras.keep_failed(camera_id)
        assert cameras.orchestrator.camera_statuses[camera_id].state == "dead"
        assert cameras.camera_workers[camera_id] is old[camera_id]
    cameras._create_worker.assert_not_called()
    with pytest.raises(CamerasNotClosed):
        cameras.close()
    assert code_of(cameras, "a") == "not-killed" and code_of(cameras, "b") == "hung"
    assert "c" not in cameras.closed_failures


def test_t_cap_331_a_restart_starts_no_second_process_while_the_old_one_runs(quiet):
    """T-CAP-331, 8.3: two processes never open one camera. The old process outlives its kill: no new worker, the
    camera is `failed` with `not-killed`; a second retry refuses too; when the old process ended, a retry starts."""
    old = Worker("never")
    cameras = manager({"a": status("dead", "stalled")}, {"a": old})
    cameras._create_worker = Mock(side_effect=lambda camera_id, config: CameraWorker(
        camera_id=camera_id, worker=Worker(), ipc=cameras.ipc, orchestrator=cameras.orchestrator))
    for _ in range(2):
        cameras.restart_camera("a", CameraConfig(camera_id="a"))
        cameras._create_worker.assert_not_called()
        camera = cameras.orchestrator.camera_statuses["a"]
        assert camera.state == "failed"
        failure = camera.info_dict()["failure"]
        assert failure["code"] == "not-killed" and failure["stage"] == "close" and failure["reason"] == ZOMBIE
    with pytest.raises(CamerasNotClosed) as raised:
        cameras.close()
    assert raised.value.failures == {"a": ZOMBIE}, "the close names the old process"
    old.alive = False
    cameras.restart_camera("a", CameraConfig(camera_id="a"))
    cameras._create_worker.assert_called_once()


def test_t_cap_328_a_wedge_after_a_first_failure_reaches_the_memory(monkeypatch):
    """T-CAP-328, 11.3: the camera fails with `stream-error` (no wedge), then the close of its source hangs. The camera
    process keeps its first failure and adds the later `hung`; the memory keeps `hung`, which blocks."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove", removed_code="stream-error",
                                                            hang_at="close", hang_armed=True, hang_s=1.5)]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.status(second)["failure"]["code"] == "stream-error"
        assert app.client.delete(CLOSE).status_code == 200
        state, failure = app.manager.closed_failures[second]
        assert failure["code"] == "hung" and blocks(failure), failure
        assert app.manager.wedged_camera_ids()[second]["code"] == "hung"


def group_of(cameras, configs=None):
    group = Mock(spec=CameraGroup, id="g", camera_ids=list(cameras.orchestrator.camera_statuses))
    group.cameras, group.configs = cameras, configs or {}
    return group


def test_t_cap_317_wedged_camera_ids_reads_each_source(quiet):
    """T-CAP-317, host-api.md 6a: the memory, the failed and dead cameras of an open group (a later failure and the
    hang flag too) and an unselected camera; only a failure that blocks; the memory first; the name rule."""
    cgm = group_manager()
    cgm.closed_failures.update({
        "m1": ("failed", dict(camera_id="m1", stage="check", reason="left off", code="stalled")),
        "m2": ("failed", dict(camera_id="m2", stage="open", reason="busy", code="camera-in-use")),
        "g1": ("failed", dict(camera_id="g1", stage="check", reason="left off", code="state-unknown")),
        "m3": ("failed", dict(camera_id="m3", stage="check", reason="left off", code="a-new-code"))})
    later = status("dead", "stream-error")
    later.update_info(later_failure=dict(camera_id="g3", stage="close", reason="gone", code="device-removed"))
    hung = status("dead", "stream-error")
    hung.update_info(hung=True)
    cameras = manager({"g1": status("dead", "stalled"), "g2": status("failed", "camera-in-use", "open"), "g3": later,
                       "g4": status(), "g5": hung, "g6": status("dead", "rate-low"),
                       "c1": status("failed", "camera-close-cut", "close")}, {})  # c1: carried from the memory
    cameras.removed_statuses["r1"] = status("failed", "not-killed", "close")
    cgm.camera_groups["g"] = group_of(cameras, {"g3": CameraConfig(camera_id="g3"),
                                                "g5": CameraConfig(camera_id="g5", camera_name="Left camera")})
    cgm.detected_cameras = {"g3": SimpleNamespace(name="Fake camera 3")}
    assert cgm.wedged_camera_ids() == {
        "m1": {"code": "stalled", "name": ""}, "g1": {"code": "state-unknown", "name": ""},
        "m3": {"code": "a-new-code", "name": ""}, "c1": {"code": "camera-close-cut", "name": ""},
        "g3": {"code": "device-removed", "name": "Fake camera 3"}, "g5": {"code": "hung", "name": "Left camera"},
        "r1": {"code": "not-killed", "name": ""}}


def test_t_cap_318_a_wedged_camera_stays_listed_until_a_connect(monkeypatch):
    """T-CAP-318, 11.3: a camera that stalls is listed while the group is open, after the close, after a Detect and
    after a device notification; a carry keeps it listed; a retry that opens it clears it; a Connect (a new group with
    no carry) clears the memory."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="stall")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        expected = {second: {"code": "stalled", "name": "Fake camera 1"}}
        assert app.manager.wedged_camera_ids() == expected
        assert app.client.delete(CLOSE).status_code == 200
        assert app.manager.wedged_camera_ids() == expected
        app.detect()
        assert app.manager.wedged_camera_ids() == expected
        app.client.portal.call(app.manager.device_changed)
        assert app.manager.wedged_camera_ids() == expected
        assert app.apply([app.config(first), app.config(second)], carry=True).status_code == 200
        app.wait_state(first, "ready")
        assert app.state(second) == "dead" and app.manager.wedged_camera_ids() == expected
        assert app.apply([app.config(first), app.config(second)], retry=[second]).status_code == 200
        app.wait_state(second, "ready")
        assert app.manager.wedged_camera_ids() == {}
        assert app.client.delete(CLOSE).status_code == 200
        app.manager.remember_left_out({second: "stalled"})
        assert app.apply([app.config(first)]).status_code == 200
        assert app.manager.wedged_camera_ids() == {} and not app.manager.closed_failures


def test_t_cap_319_remember_left_out_writes_a_blocking_entry(quiet):
    """T-CAP-319, host-api.md 6a: with no group; it replaces each entry, also a blocking one; the entry has a reason
    (the UI reads it); the camera is held and listed."""
    cgm = group_manager()
    cgm.closed_failures["a"] = ("dead", dict(camera_id="a", stage="streaming", reason="gone", code="device-removed"))
    cgm.remember_left_out({"a": "stalled", "b": "not-closed"})
    assert cgm.closed_failures["a"] == ("failed", dict(camera_id="a", stage="check", code="stalled",
                                                       reason="the last check left it off (stalled)"))
    assert cgm.closed_failures["b"][1]["code"] == "not-closed" and blocks(cgm.closed_failures["b"][1])
    assert {"a", "b"} <= cgm.held_camera_ids()
    assert set(cgm.wedged_camera_ids()) == {"a", "b"}


def test_t_cap_319_a_reopen_carries_each_remembered_camera(monkeypatch):
    """T-CAP-319, host-api.md 6a: `remember_left_out` with no group over a `camera-in-use` entry; a create that raises
    keeps the entries; then a reopen with `carry_failures` carries each remembered camera, also one with no config,
    and no fake of them opens."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(), FakeScript()]) as app:
        first, second, third = app.factory.camera_ids
        app.detect()
        app.manager.closed_failures[second] = ("failed", dict(camera_id=second, stage="open", reason="busy",
                                                               code="camera-in-use"))
        app.manager.remember_left_out({second: "stalled", third: "not-closed"})
        with monkeypatch.context() as patch:
            patch.setattr(type(app.manager), "_create_and_start", AsyncMock(side_effect=RuntimeError("start failed")))
            response = app.apply([app.config(first), app.config(second)], carry=True)
        assert response.status_code == 500 and "start failed" in response.text, response.text
        assert set(app.manager.closed_failures) == {second, third}
        opens = {camera_id: app.factory.logs[camera_id].opens.value for camera_id in (second, third)}
        response = app.apply([app.config(first), app.config(second)], carry=True)
        assert response.status_code == 200, response.text
        app.wait_state(first, "ready")
        assert app.state(second) == "failed" and app.status(second)["failure"]["code"] == "stalled"
        assert app.status(second)["failure"]["stage"] == "check"
        cameras = app.group.cameras
        assert third in cameras.removed_statuses and cameras.removed_failed[third] == "failed", "no config: unselected"
        assert {camera_id: app.factory.logs[camera_id].opens.value for camera_id in (second, third)} == opens


def test_t_cap_319_the_codes_of_a_host_check_block_and_are_listed_unchanged(quiet):
    """T-CAP-319, host-api.md 6a: `check-ended-badly` and `check-process-alive` (written by a host after its check) are
    left-out reasons and block also with no stage; `remember_left_out` takes them and any other code, and
    `wedged_camera_ids` gives each code unchanged."""
    for code in ("check-ended-badly", "check-process-alive"):
        assert code in LEFT_OUT_REASONS and blocks(dict(code=code))
    cgm = group_manager()
    cgm.remember_left_out({"a": "check-ended-badly", "b": "check-process-alive", "c": "a-new-code"})
    assert {camera_id: item["code"] for camera_id, item in cgm.wedged_camera_ids().items()} == {
        "a": "check-ended-badly", "b": "check-process-alive", "c": "a-new-code"}


def test_t_cap_320_a_tick_keeps_a_remembered_camera_closed_and_a_retry_opens_it(monkeypatch):
    """T-CAP-320, 8.3, 11.3: a remembered camera that a request ticks joins failed with no open: a camera never in the
    group takes a spare, an unselected one gets its status back with no spare. Only a retry opens it and clears it."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(), FakeScript()]) as app:
        first, second, third = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(first), app.config(third)]).status_code == 200
        for camera_id in (first, third):
            app.wait_state(camera_id, "ready")
        assert app.apply([app.config(third, use_this_camera=False)]).status_code == 200
        app.manager.remember_left_out({second: "stalled", third: "hung"})
        spares = len(app.group.cameras.spare_statuses)
        opens = {camera_id: app.factory.logs[camera_id].opens.value for camera_id in (second, third)}
        response = app.apply([app.config(first), app.config(second), app.config(third)])
        assert response.status_code == 200, response.text
        assert [item["camera_ids"] for item in response.json()["warnings"]
                if item["kind"] == "camera_not_retried"] == [[second, third]]
        for camera_id, code in ((second, "stalled"), (third, "hung")):
            assert app.state(camera_id) == "failed" and app.status(camera_id)["failure"]["code"] == code
            assert app.factory.logs[camera_id].opens.value == opens[camera_id]
            assert camera_id in app.manager.closed_failures
        assert len(app.group.cameras.spare_statuses) == spares - 1, "only the camera never in the group takes a spare"
        response = app.apply([app.config(first), app.config(second), app.config(third)], retry=[second, third])
        assert response.status_code == 200, response.text
        for camera_id in (second, third):
            app.wait_state(camera_id, "ready")
            assert app.factory.logs[camera_id].opens.value == opens[camera_id] + 1
            assert camera_id not in app.manager.closed_failures


def test_t_cap_321_a_carry_that_raises_keeps_the_memory(monkeypatch):
    """T-CAP-321, 11.3 (L-1): the carry of a reopen raises after the group is made. The memory keeps its entry, and the
    next request is not refused as one that still runs."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.client.delete(CLOSE).status_code == 200
        entry = app.manager.closed_failures[second]
        monkeypatch.setattr(CameraGroup, "carry_failed", Mock(side_effect=OSError("carry failed")))
        response = app.apply([app.config(first), app.config(second)], carry=True)
        assert response.status_code == 500 and "carry failed" in response.text, response.text
        assert app.manager.closed_failures.get(second) is entry
        assert not app.group.request_runs and not app.manager.creating
        app.wait_state(first, "ready")
        assert app.apply([app.config(first, exposure=-6)]).status_code == 200
        assert app.client.delete(CLOSE).status_code == 200 and app.group_or_none() is None
        assert app.apply([app.config(first)]).status_code == 200
        app.wait_state(first, "ready")


def test_t_cap_329_an_entry_written_during_a_create_stays(monkeypatch):
    """T-CAP-329, 11.3 (Q12): the create clears only the entries that it saw. `remember_left_out` during the start
    replaces one entry and adds one: both stay; the entry that the create carried is gone."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second, third = app.factory.camera_ids
        dead_group(app, [first, second, third], [third])
        assert app.client.delete(CLOSE).status_code == 200
        app.manager.closed_failures[second] = ("failed", dict(camera_id=second, stage="open", reason="busy",
                                                               code="camera-in-use"))
        start = type(app.manager)._create_and_start

        async def start_then_remember(self, *args, **kwargs):
            result = await start(self, *args, **kwargs)
            self.remember_left_out({second: "stalled", "other": "not-closed"})
            return result

        monkeypatch.setattr(type(app.manager), "_create_and_start", start_then_remember)
        response = app.apply([app.config(first), app.config(third)], carry=True)
        assert response.status_code == 200, response.text
        assert app.state(third) == "dead"
        assert set(app.manager.closed_failures) == {second, "other"}
        assert app.manager.closed_failures[second][1]["code"] == "stalled"


def test_t_cap_323_reopen_configs_copies_the_selected_configs(monkeypatch):
    """T-CAP-323, host-api.md 6a: copies of the configs of the selected cameras (a dead one too), with a held exposure
    search result; no unselected camera; one dict for two groups; `{}` with no group."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove"), FakeScript()]) as app:
        first, second, third = app.factory.camera_ids
        dead_group(app, [first, second, third], [second])
        response = app.apply([app.config(first), app.config(second), app.config(third, use_this_camera=False)])
        assert response.status_code == 200, response.text
        app.group.cameras.orchestrator.camera_statuses[first].update_info(held=dict(count=99, exposure=-5))
        other = Mock(spec=CameraGroup, id="other", camera_ids=["x"])
        other.configs = {"x": CameraConfig(camera_id="x"), "y": CameraConfig(camera_id="y", use_this_camera=False)}
        app.manager.camera_groups["other"] = other
        try:
            configs = app.manager.reopen_configs()
        finally:
            del app.manager.camera_groups["other"]
        other.adopt_search_results.assert_called_once()
        assert set(configs) == {first, second, "x"}
        assert configs[first].exposure == -5 and app.group.configs[first].exposure == -5
        assert configs[second] == app.group.configs[second] and configs["x"] == other.configs["x"]
        assert all(configs[camera_id] is not app.group.configs[camera_id] for camera_id in (first, second))
        assert app.client.delete(CLOSE).status_code == 200
        assert app.manager.reopen_configs() == {}


@pytest.mark.parametrize("error", ["not-ended", "no-camera", "take-end", "cancel"])
def test_t_cap_322_a_close_that_raised_or_was_cancelled_sets_close_failed(monkeypatch, error):
    """T-CAP-322, host-api.md 6a, 8.3: a close whose process does not end, whose error names no camera, whose
    `await_take_end` raises, or whose call is cancelled, sets `close_failed` (also in the state); an apply to the group
    gets 409; a close that succeeds then removes the group, and a Connect works."""
    with capture_app(monkeypatch, [FakeScript()]) as app:
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app)
        group = app.group
        assert not group.close_failed and app.manager.to_state_dict()["camera_groups"][group.id]["close_failed"] is False
        release = threading.Event()
        with monkeypatch.context() as patch:
            if error == "not-ended":
                patch.setattr(CameraGroup, "_close_cameras", Mock(side_effect=CamerasNotClosed({camera_id: ZOMBIE})))
            elif error == "no-camera":
                patch.setattr(CameraGroup, "_close_cameras", Mock(side_effect=RuntimeError("join failed")))
            elif error == "take-end":
                patch.setattr(CameraGroup, "await_take_end", AsyncMock(side_effect=RuntimeError("take end failed")))
            else:
                patch.setattr(CameraGroup, "_close_cameras", lambda self: release.wait(10))
            if error == "cancel":
                async def cancel_close():
                    task = asyncio.ensure_future(app.manager.close_all_camera_groups())
                    await asyncio.sleep(0.2)
                    task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await task

                app.client.portal.call(cancel_close)
                release.set()
            else:
                app.client.delete(CLOSE)
        assert app.group is group and group.close_failed
        assert app.manager.to_state_dict()["camera_groups"][group.id]["close_failed"] is True
        response = app.apply([app.config(camera_id, exposure=-6)])
        assert response.status_code == 409 and "close the cameras again" in response.text, response.text
        assert app.client.delete(CLOSE).status_code == 200
        assert app.group_or_none() is None
        assert app.apply([app.config(camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready")


def test_t_cap_332_a_failed_start_whose_close_raised_keeps_its_group(quiet, monkeypatch):
    """T-CAP-332, host-api.md 6a: the start of a new group raises and its close raises too. The group stays listed
    with `close_failed`, so its cameras stay held and a later close tries again; the start error goes to the caller."""
    cgm = group_manager()
    group = Mock(spec=CameraGroup, id="g", camera_ids=["a"], start=AsyncMock(side_effect=RuntimeError("start failed")),
                 close=AsyncMock(side_effect=CamerasNotClosed({"a": ZOMBIE})))
    group.cameras, group.ipc, group.close_failed = manager({"a": status()}, {}), Mock(), False
    monkeypatch.setattr(CameraGroup, "create", Mock(return_value=group))
    with pytest.raises(RuntimeError, match="start failed"):
        asyncio.run(cgm._create_and_start({"a": CameraConfig(camera_id="a")}))
    assert cgm.camera_groups == {"g": group} and group.close_failed
    assert "a" in cgm.held_camera_ids()


def test_t_cap_324_the_close_ended_each_process_of_the_manager(monkeypatch):
    """T-CAP-324, host-api.md 6a (the close contract): when no group is listed after `close_all_camera_groups()`, no
    worker of the group is alive: the camera workers, the worker of an unselected camera and an old worker that a retry
    left. Nothing was cut."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(), FakeScript()]) as app:
        first, second, third = app.factory.camera_ids
        ready_app_steps(app)
        response = app.apply([app.config(first), app.config(second), app.config(third, use_this_camera=False)])
        assert response.status_code == 200, response.text
        cameras = app.group.cameras
        ipc = cameras.ipc

        def old_loop():  # an old camera loop: it ends 0.5 s after the stop of the group, so only a join waits for it
            while ipc.should_continue:
                time.sleep(0.01)
            time.sleep(0.5)

        old = ManagedThread(target=old_loop, name="old worker of a retry", shutdown_flag=multiprocessing.Value("b", False),
                            log_queue=None)
        old.start()
        cameras.lost_workers.append(CameraWorker(camera_id=first, worker=old, ipc=ipc, orchestrator=cameras.orchestrator))
        workers = [worker.worker for worker in [*cameras.camera_workers.values(), *cameras.removed_workers.values(),
                                                *cameras.lost_workers]]
        assert len(workers) == 4 and all(worker.is_alive() for worker in workers if worker is not workers[2])
        assert app.client.delete(CLOSE).status_code == 200
        assert not app.manager.camera_groups
        assert not [worker for worker in workers if worker.is_alive()]
        assert app.manager.cut_camera_ids() == {}
