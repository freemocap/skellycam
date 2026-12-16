"""T-CAP-313 to T-CAP-337 and T-CAP-339 (with no T-CAP-319, 322 and 323): the memory of failed cameras and the Detect
hold (specs/windows-capture.md 7.6 item 17, 8.3, 11.3; specs/host-api.md 6a; ADR-GN2W, ADR-6M27).

The close writes the memory at its end, also after a raise; a cut close and an ended process with no failure get an
entry.
"""
import asyncio
import logging
import multiprocessing
import threading
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from skellycam.core.camera.camera_manager import CamerasNotClosed, CameraManager
from skellycam.core.camera.camera_worker import CameraWorker
from skellycam.core.camera.capture.failure_codes import CUT_CODES, blocks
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
CLOSING = "The close of the cameras runs now or failed. Close the cameras, then send the request again."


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


def remembered(camera_id, code):
    """A blocking memory entry, as a close writes it."""
    return "failed", dict(camera_id=camera_id, stage="close", reason=f"reason {code}", code=code)


def code_of(cameras, camera_id):
    return cameras.closed_failures[camera_id][1]["code"]


def test_t_cap_313_a_cut_close_writes_the_memory(quiet):
    """T-CAP-313: a worker that ends after the terminate or after the kill is cut (`camera-close-cut`); one that never
    ends is `not-killed`. An unselected worker and an old worker of a retry are cut too. Each cut camera has a memory
    entry that replaces its copied `stalled`, written before the raise."""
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
    assert {camera_id: code_of(cameras, camera_id) for camera_id in cameras.closed_failures} == {
        "clean": "camera-close-cut", "term": "camera-close-cut", "kill": "camera-close-cut",
        "unticked": "camera-close-cut", "zombie": "not-killed"}, "the cut entry replaces the copied stalled"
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


def test_t_cap_314_a_second_close_attempt_keeps_the_cut_entry_of_the_first(quiet):
    """T-CAP-314, 11.3: a close that raises writes the cut entries; the process ends before the second attempt of the
    same group, which cuts nothing; the `not-killed` entry of the first attempt stays."""
    cgm = group_manager()
    cameras = manager({"a": status(), "z": status()}, {"a": Worker("kill"), "z": Worker("never")})

    async def close_group():
        await asyncio.to_thread(cameras.close)

    cgm.camera_groups["g"] = stand_in_group("g", cameras, close_group)
    with pytest.raises(CamerasNotClosed):
        asyncio.run(cgm.close_all_camera_groups())
    assert code_of(cameras, "a") == "camera-close-cut" and code_of(cameras, "z") == "not-killed"
    cameras.camera_workers["z"].worker.alive = False  # it ends at last; the second attempt cuts nothing
    asyncio.run(cgm.close_all_camera_groups())
    assert code_of(cameras, "a") == "camera-close-cut" and code_of(cameras, "z") == "not-killed"


def test_t_cap_314_a_cancel_still_gets_the_later_writes_of_the_close_thread(quiet):
    """T-CAP-314, 11.3: a cancel of the call while the close thread runs; the thread then cuts a camera and writes its
    memory entry."""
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
        assert "a" not in cameras.closed_failures
        release.set()
        for _ in range(100):  # the thread ends its close
            if "a" in cameras.closed_failures:
                break
            await asyncio.sleep(0.05)

    asyncio.run(main())
    assert code_of(cameras, "a") == "camera-close-cut"


def test_t_cap_315_a_failure_in_the_close_of_a_camera_is_in_the_memory(quiet):
    """T-CAP-315, 11.3: the status becomes `dead` with `device-removed` while the close joins the process."""
    camera = status()

    def removed():
        camera.update_info(failure=dict(camera_id="a", stage="close", reason="gone", code="device-removed"))
        camera.set_state("dead")

    cameras = manager({"a": camera}, {"a": Worker("join", on_join=removed)})
    cameras.close()
    assert cameras.closed_failures["a"][0] == "dead" and code_of(cameras, "a") == "device-removed"


def test_t_cap_316_the_copy_keeps_a_blocking_entry(quiet):
    """T-CAP-316, 11.3: a blocking entry stays over a `camera-in-use` status; a non-blocking entry is replaced."""
    memory = {"a": remembered("a", "stalled"),
              "b": ("failed", dict(camera_id="b", stage="open", reason="busy", code="camera-in-use"))}
    cameras = manager({"a": status("failed", "camera-in-use", "open"), "b": status("dead", "stalled")},
                      {"a": Worker(), "b": Worker()}, memory)
    cameras.close()
    assert cameras.closed_failures["a"] == remembered("a", "stalled")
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
    assert code_of(cameras, "live") == "not-killed"


def test_t_cap_326_an_ended_process_with_no_failure_is_process_ended(quiet):
    """T-CAP-326, 11.3 (M2): exit code 3 and no failure gives `process-ended`; 0 gives nothing; 3 with a
    `camera-in-use` failure keeps that failure; a healthy camera that hung in its close (the hard end: the hang flag,
    then exit code 1) gives `hung`."""
    hung = status()
    hung.update_info(hung=True)
    cameras = manager({"crash": status(), "fine": status(), "busy": status("failed", "camera-in-use", "open"),
                       "hang": hung},
                      {"crash": Worker(exitcode=3), "fine": Worker(exitcode=0), "busy": Worker(exitcode=3),
                       "hang": Worker(exitcode=1)})
    cameras.close()
    assert cameras.closed_failures["hang"] == ("failed", dict(camera_id="hang", stage="close", code="hung",
                                                              reason="the camera process hung"))
    assert code_of(cameras, "crash") == "process-ended"
    assert cameras.closed_failures["crash"][1]["stage"] == "close"
    assert "fine" not in cameras.closed_failures
    assert code_of(cameras, "busy") == "camera-in-use"


def test_t_cap_330_a_thread_that_ends_after_its_flag_is_cut(quiet):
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
    assert code_of(cameras, "a") == "camera-close-cut"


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
    camera is `failed` with `previous-process-alive`, stage `open` (unix-capture.md A-13), and its later failure is
    `not-killed`, so it blocks and `wedged_camera_ids()` lists it; a second retry refuses too; the close names the old
    process and writes `not-killed` into the memory; when the old process ended, a retry starts."""
    old = Worker("never")
    cameras = manager({"a": status("dead", "stalled")}, {"a": old})
    cameras._create_worker = Mock(side_effect=lambda camera_id, config: CameraWorker(
        camera_id=camera_id, worker=Worker(), ipc=cameras.ipc, orchestrator=cameras.orchestrator))
    for _ in range(2):
        cameras.restart_camera("a", CameraConfig(camera_id="a"))
        cameras._create_worker.assert_not_called()
        camera = cameras.orchestrator.camera_statuses["a"]
        assert camera.state == "failed"
        info = camera.info_dict()
        assert info["failure"] == dict(camera_id="a", stage="open", reason=ZOMBIE, code="previous-process-alive")
        assert info["later_failure"] == dict(camera_id="a", stage="close", reason=ZOMBIE, code="not-killed")
        cgm = group_manager()
        cgm.camera_groups["g"] = group_of(cameras)
        assert cgm.wedged_camera_ids()["a"]["code"] == "not-killed"
    with pytest.raises(CamerasNotClosed) as raised:
        cameras.close()
    assert raised.value.failures == {"a": ZOMBIE}, "the close names the old process"
    assert cameras.closed_failures["a"][1]["code"] == "not-killed"
    old.alive = False
    cameras.restart_camera("a", CameraConfig(camera_id="a"))
    cameras._create_worker.assert_called_once()


def test_t_cap_331_the_memory_blocks_when_the_old_process_ends_in_the_close(quiet):
    """T-CAP-331, 8.3, 11.3: a `stalled` camera whose restart was refused; its old process ends in the first join of
    the next close. The memory entry still blocks, so a tick does not open the camera."""
    old = Worker("never")
    cameras = manager({"a": status("dead", "stalled")}, {"a": old})
    cameras._create_worker = Mock(side_effect=lambda camera_id, config: CameraWorker(
        camera_id=camera_id, worker=Worker(), ipc=cameras.ipc, orchestrator=cameras.orchestrator))
    cameras.restart_camera("a", CameraConfig(camera_id="a"))
    cameras._create_worker.assert_not_called()
    old.ends, old.end_code = "join", -9  # the stuck driver call returns: the old process ends in the first join
    cameras.close()
    assert cameras.closed_failures["a"] == ("failed", dict(camera_id="a", stage="close", reason=ZOMBIE,
                                                           code="not-killed"))
    assert blocks(cameras.closed_failures["a"][1])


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
    hang flag too) and an unselected camera; only a failure that blocks (a code of `CUT_CODES` or `WEDGE_CODES`); the
    memory first; the name rule."""
    cgm = group_manager()
    cgm.closed_failures.update({
        "m1": remembered("m1", "stalled"),
        "m2": ("failed", dict(camera_id="m2", stage="open", reason="busy", code="camera-in-use")),
        "g1": remembered("g1", "state-unknown"),  # no blocking code: the status of g1 in the group decides
        "m3": ("failed", dict(camera_id="m3", stage="close", reason="reason a-new-code", code="a-new-code"))})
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
        "m1": {"code": "stalled", "name": ""}, "g1": {"code": "stalled", "name": ""},
        "c1": {"code": "camera-close-cut", "name": ""},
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
        app.manager.closed_failures[second] = remembered(second, "stalled")
        assert app.apply([app.config(first)]).status_code == 200
        assert app.manager.wedged_camera_ids() == {} and not app.manager.closed_failures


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
        app.manager.closed_failures.update({second: remembered(second, "stalled"), third: remembered(third, "hung")})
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
    """T-CAP-329, 11.3 (Q12): the create clears only the entries that it saw. A write during the start replaces one
    entry and adds one: both stay; the entry that the create carried is gone."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second, third = app.factory.camera_ids
        dead_group(app, [first, second, third], [third])
        assert app.client.delete(CLOSE).status_code == 200
        app.manager.closed_failures[second] = ("failed", dict(camera_id=second, stage="open", reason="busy",
                                                               code="camera-in-use"))
        start = type(app.manager)._create_and_start

        async def start_then_remember(self, *args, **kwargs):
            result = await start(self, *args, **kwargs)
            self.closed_failures.update({second: remembered(second, "stalled"), "other": remembered("other", "not-killed")})
            return result

        monkeypatch.setattr(type(app.manager), "_create_and_start", start_then_remember)
        response = app.apply([app.config(first), app.config(third)], carry=True)
        assert response.status_code == 200, response.text
        assert app.state(third) == "dead"
        assert set(app.manager.closed_failures) == {second, "other"}
        assert app.manager.closed_failures[second][1]["code"] == "stalled"


@pytest.mark.parametrize("named", ["unselected", "not-in-request"])
def test_t_cap_333_a_retry_that_does_not_open_a_camera_keeps_its_entry(monkeypatch, named):
    """T-CAP-333, 11.3: a create with the carry names a remembered camera in `retry_camera_ids` but does not select it
    (unselected, or not in the request). The create does not open it, so its entry stays; a later tick of it with no
    retry keeps it closed."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="stall")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.client.delete(CLOSE).status_code == 200
        entry = app.manager.closed_failures[second]
        assert entry[1]["code"] == "stalled"
        opens = app.factory.logs[second].opens.value
        configs = [app.config(first)] + ([app.config(second, use_this_camera=False)] if named == "unselected" else [])
        response = app.apply(configs, carry=True, retry=[second])
        assert response.status_code == 200, response.text
        app.wait_state(first, "ready")
        assert app.manager.closed_failures.get(second) is entry
        assert second in app.manager.wedged_camera_ids()
        response = app.apply([app.config(first), app.config(second)])
        assert response.status_code == 200, response.text
        assert app.state(second) == entry[0] and app.factory.logs[second].opens.value == opens


def test_t_cap_333_a_connect_clears_the_memory_also_with_a_retry_list(monkeypatch):
    """T-CAP-333, 11.3: a create with no carry (a Connect) clears the memory, also the entry of a camera that its
    `retry_camera_ids` names and that it does not select."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="stall")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.client.delete(CLOSE).status_code == 200
        assert second in app.manager.closed_failures
        response = app.apply([app.config(first)], retry=[second])
        assert response.status_code == 200, response.text
        app.wait_state(first, "ready")
        assert not app.manager.closed_failures and app.manager.wedged_camera_ids() == {}


def test_t_cap_333_a_carry_create_that_opens_a_retry_camera_clears_its_entry(monkeypatch):
    """T-CAP-333, 11.3: a create with the carry whose `retry_camera_ids` names a remembered camera that it selects
    opens that camera and clears its entry."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="stall")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.client.delete(CLOSE).status_code == 200
        opens = app.factory.logs[second].opens.value
        response = app.apply([app.config(first), app.config(second)], carry=True, retry=[second])
        assert response.status_code == 200, response.text
        app.wait_state(first, "ready")
        assert app.factory.logs[second].opens.value == opens + 1
        assert second not in app.manager.closed_failures


def test_t_cap_335_a_detection_holds_a_camera_whose_old_process_runs(quiet):
    """T-CAP-335, 7.6 item 17: a `failed` camera whose restart was refused because its old process still runs is in
    `open_camera_ids()`, so a user Detect reads no mode of it; when the old process ended, it is not."""
    old = Worker("never")
    cameras = manager({"a": status("dead", "stalled"), "b": status("dead", "stalled")}, {"a": old})
    cameras._create_worker = Mock(side_effect=lambda camera_id, config: CameraWorker(
        camera_id=camera_id, worker=Worker(), ipc=cameras.ipc, orchestrator=cameras.orchestrator))
    cameras.restart_camera("a", CameraConfig(camera_id="a"))
    cgm = group_manager()
    cgm.camera_groups["g"] = group_of(cameras)
    assert cgm.open_camera_ids() == {"a"}
    old.alive = False
    assert cgm.open_camera_ids() == set()


def test_t_cap_336_a_detection_holds_an_unselected_camera_whose_process_runs(quiet):
    """T-CAP-336, 7.6 item 17 [U Q1614]: the process of the unselected camera A outlived its join, so a user Detect
    holds A as well as the open B; when the process of A ended, it holds only B."""
    late = Worker("never")
    cameras = manager({"b": status()}, {"b": Worker("never")})
    cameras.removed_workers["a"] = CameraWorker(camera_id="a", worker=late, ipc=cameras.ipc,
                                                orchestrator=cameras.orchestrator)
    cameras.removed_statuses["a"] = status("failed", "camera-close-cut", stage="close")
    cgm = group_manager()
    cgm.camera_groups["g"] = group_of(cameras)
    assert cgm.open_camera_ids() == {"a", "b"}
    late.alive = False
    assert cgm.open_camera_ids() == {"b"}


def test_t_cap_337_a_detection_holds_a_dead_camera_whose_own_process_runs(quiet):
    """T-CAP-337, 7.6 item 17 [U Q1614]: A is `dead` and its own process still runs; B is `dead` and carried, with no
    process. `open_camera_ids()` holds A and not B; after the process of A ends, it holds neither."""
    own = Worker("never")
    cameras = manager({"a": status("dead", "stalled"), "b": status("dead", "stalled")}, {"a": own})
    cgm = group_manager()
    cgm.camera_groups["g"] = group_of(cameras)
    assert cgm.open_camera_ids() == {"a"}
    own.alive = False
    assert cgm.open_camera_ids() == set()


async def test_t_cap_339_update_camera_settings_never_opens_a_new_camera():
    """T-CAP-339, certify.md 2.5.1 item 2: `CameraGroup.update_camera_settings` changes only the cameras of the group.
    A selected camera that is not in its configs gets 409 before `apply`, which would take a spare place and start a
    camera process with no gate; an unselected new camera and a known camera go on to `apply`."""
    from skellycam.core.camera_group.camera_group import RequestRefused

    group = SimpleNamespace(configs={"a": CameraConfig(camera_id="a")}, apply=AsyncMock(return_value=({}, [])))
    with pytest.raises(RequestRefused) as refused:
        await CameraGroup.update_camera_settings(group, {"a": CameraConfig(camera_id="a"),
                                                         "n": CameraConfig(camera_id="n", camera_index=1)})
    assert refused.value.status_code == 409 and "n" in refused.value.detail
    group.apply.assert_not_called()
    await CameraGroup.update_camera_settings(group, {"a": CameraConfig(camera_id="a", exposure=-6),
                                                     "n": CameraConfig(camera_id="n", use_this_camera=False)})
    group.apply.assert_called_once()


def test_t_cap_332_a_failed_start_whose_close_raised_keeps_its_group(quiet, monkeypatch):
    """T-CAP-332, 11.3: the start of a new group raises and its close raises too. The group stays listed, so its
    cameras stay held and a later close tries again; the start error goes to the caller."""
    cgm = group_manager()
    group = Mock(spec=CameraGroup, id="g", camera_ids=["a"], start=AsyncMock(side_effect=RuntimeError("start failed")),
                 close=AsyncMock(side_effect=CamerasNotClosed({"a": ZOMBIE})))
    group.cameras, group.ipc = manager({"a": status()}, {}), Mock()
    monkeypatch.setattr(CameraGroup, "create", Mock(return_value=group))
    with pytest.raises(RuntimeError, match="start failed"):
        asyncio.run(cgm._create_and_start({"a": CameraConfig(camera_id="a")}))
    assert cgm.camera_groups == {"g": group}
    assert "a" in cgm.held_camera_ids()


def test_t_cap_334_an_apply_to_a_group_whose_close_failed_gets_a_true_409(monkeypatch):
    """T-CAP-334, camera-requests.md 2.4a item 7: the start of a new group fails and its teardown close raises, so the
    group stays listed (T-CAP-332). An apply to it gets 409 with the text of a close that runs or failed, not the text
    of a change that runs; a close that succeeds then removes the group, and a Connect works."""
    with capture_app(monkeypatch, [FakeScript()]) as app:
        camera_id = app.factory.camera_ids[0]
        app.detect()
        with monkeypatch.context() as patch:
            patch.setattr(CameraGroup, "start", AsyncMock(side_effect=RuntimeError("start failed")))
            patch.setattr(CameraGroup, "_close_cameras", Mock(side_effect=CamerasNotClosed({camera_id: ZOMBIE})))
            response = app.apply([app.config(camera_id)])
            assert response.status_code == 500 and "start failed" in response.text, response.text
            group = app.group
            assert group.request_runs  # ADR-GN2W item 8: the request kept the flag of a group whose start failed
            response = app.apply([app.config(camera_id, exposure=-6)])
            assert response.status_code == 409 and response.json()["detail"] == CLOSING, response.text
        assert app.client.delete(CLOSE).status_code == 200 and app.group_or_none() is None
        assert group not in app.manager.camera_groups.values()
        assert app.apply([app.config(camera_id)]).status_code == 200
        app.wait_state(camera_id, "ready")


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
        assert not [entry for entry in app.manager.closed_failures.values() if entry[1].get("code") in CUT_CODES]



def _group_spy(patch) -> list:
    """Each `CameraGroup` that `CameraGroup.create` makes, in order."""
    made, create = [], CameraGroup.create.__func__
    patch.setattr(CameraGroup, "create", classmethod(lambda cls, **kw: made.append(create(cls, **kw)) or made[-1]))
    return made


@pytest.mark.parametrize("where", ["start loop", "settle"])
@pytest.mark.parametrize("workers", ["process", "thread"])
def test_t_cap_341_a_cancelled_start_of_a_new_group_closes_its_cameras(monkeypatch, workers, where):
    """T-CAP-341 (a), (b), camera-requests.md 2.4a item 7: an apply that makes a group is cancelled in the start loop of
    its group, or in `_await_settled` after the rings are open, and no close follows. The cancel reaches the caller;
    no group, subscription, worker or ring that a reader can attach is left; the flags are clear; the next apply
    makes a group whose cameras are `ready`."""
    from skellycam.tests.take_recorder.test_requests_at_shutdown import _nothing_left
    from skellycam.tests.take_recorder.test_take_end_cancel import _cancel_when

    reached, start, settle, names = threading.Event(), CameraWorker.start, CameraGroup._await_settled, []

    def slow_start(worker):
        reached.set()
        time.sleep(0.5)  # in the start loop, under the life lock of the group
        return start(worker)

    async def held_settle(group, camera_ids):
        names.extend(name for info in group.ring_infos.values() for name in (info.jpeg_ring_name, info.bgr_ring_name)
                     if name)
        reached.set()
        await asyncio.sleep(60)  # the cancel lands here, after `_open_rings`
        return await settle(group, camera_ids)

    with capture_app(monkeypatch, [FakeScript(), FakeScript()], workers=workers) as app:
        app.detect()
        configs = {cid: app.config(cid) for cid in app.factory.camera_ids}
        with monkeypatch.context() as patch:
            made = _group_spy(patch)
            if where == "start loop":
                patch.setattr(CameraWorker, "start", slow_start)
            else:
                patch.setattr(CameraGroup, "_await_settled", held_settle)
            ended = app.client.portal.call(_cancel_when, lambda: app.manager.create_or_update_camera_group(configs),
                                           reached.is_set)
            with made[0]._life_lock:  # a start loop that the cancel did not stop has ended
                pass
        flags = {"creating": app.manager.creating, "opening": set(app.manager.opening_camera_ids),
                 "subscriptions": list(app.manager.camera_group_framerate_subscriptions)}
        left = _nothing_left(app, names)
        response = app.apply([app.config(cid) for cid in app.factory.camera_ids])
        for cid in app.factory.camera_ids:
            app.wait_state(cid, "ready")
    assert ended == "cancelled"
    assert names or where == "start loop", "no ring was open: the cancel came before `_open_rings`"
    assert (flags, left) == ({"creating": False, "opening": set(), "subscriptions": []},
                             {"groups": [], "rings": []}), (flags, left)
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("second", ["lifespan", "teardown"])
def test_t_cap_341c_the_teardown_close_and_the_lifespan_close_overlap(monkeypatch, second):
    """T-CAP-341 (c), recorder.md 9.1 item 8 [ADR-5XBK]: as uvicorn at its limit, an apply is cancelled in the start
    loop, then the close of all groups runs with no wait for the request. Its close and the teardown close overlap; the
    life lock orders their joins. `second` is the close that ends last. No close names a camera as not closed, the
    teardown logs no close error, and nothing is left."""
    import skellycam.core.camera_group.camera_group_manager as manager_module
    from skellycam.tests.take_recorder.test_requests_at_shutdown import _cancel_then_close, _nothing_left

    starting, calls, first_may_go, teardown_ended = threading.Event(), [], threading.Event(), threading.Event()
    start, close_cameras = CameraWorker.start, CameraGroup._close_cameras

    def slow_start(worker):
        starting.set()
        time.sleep(0.5)
        return start(worker)

    def ordered_close_cameras(group):
        calls.append(1)
        call = len(calls)  # 1: the teardown close; 2: the close of all groups
        if call == 1 and second == "teardown":  # the teardown close comes first: hold it until the other ended
            assert first_may_go.wait(30), "the close of all groups did not end"
            return close_cameras(group)
        try:
            return close_cameras(group)
        finally:
            if call == 2 and second == "lifespan":
                # the teardown close ends, with its queue close, before this one goes on
                assert teardown_ended.wait(30), "the teardown close did not end"

    errors = []
    error = manager_module.logger.error
    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        app.detect()
        configs = {cid: app.config(cid) for cid in app.factory.camera_ids}

        async def lifespan_close():
            for teardown in list(app.manager._teardowns):
                teardown.add_done_callback(lambda _: teardown_ended.set())
            try:
                await app.manager.close_all_camera_groups()
            finally:
                first_may_go.set()

        with monkeypatch.context() as patch:
            patch.setattr(CameraWorker, "start", slow_start)
            patch.setattr(CameraGroup, "_close_cameras", ordered_close_cameras)
            patch.setattr(manager_module.logger, "error", lambda text, *a, **k: errors.append(text) or error(text, *a, **k))
            closed, ended = app.client.portal.call(
                _cancel_then_close, lambda: app.manager.create_or_update_camera_group(configs), starting.is_set,
                lifespan_close, lambda: calls)
            left = _nothing_left(app, [])
    assert (ended, len(calls)) == ("cancelled", 2), (ended, calls)
    assert closed is None, repr(closed)
    assert not [text for text in errors if "Error closing" in text or "did not close" in text], errors
    assert left == {"groups": [], "rings": []}, left


def _stand_in(monkeypatch, close, start=None) -> tuple:
    """T-CAP-342: a manager and a stand-in group whose `start` waits until it is cancelled (or runs `start`)."""
    cgm, entered = group_manager(), []

    async def waits():
        entered.append(1)
        await asyncio.Event().wait()

    group = Mock(spec=CameraGroup, id="g", camera_ids=["a"], start=start or waits, close=close)
    group.cameras, group.ipc = manager({"a": status()}, {}), Mock()
    monkeypatch.setattr(CameraGroup, "create", Mock(return_value=group))
    return cgm, group, entered


async def _until(predicate, what="the stand-in step"):
    for _ in range(2000):
        if predicate():
            return
        await asyncio.sleep(0.001)
    raise AssertionError(f"{what} did not come")


def _errors(monkeypatch) -> list:
    import skellycam.core.camera_group.camera_group_manager as manager_module

    errors = []
    monkeypatch.setattr(manager_module.logger, "error", lambda text, *a, **k: errors.append(text))
    return errors


def test_t_cap_342a_a_cancelled_start_whose_close_raises_keeps_the_group(monkeypatch):
    """T-CAP-342 (a), [ADR-GN2W] item 8 after a cancel: the group stays listed with its flag set and held."""
    cgm, group, entered = _stand_in(monkeypatch, AsyncMock(side_effect=CamerasNotClosed({"a": ZOMBIE})))

    async def run():
        task = asyncio.ensure_future(cgm._create_and_start({"a": CameraConfig(camera_id="a")}))
        await _until(lambda: entered)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())
    assert cgm.camera_groups == {"g": group} and group.request_runs
    assert "a" in cgm.held_camera_ids()


@pytest.mark.parametrize("close_raises", [False, True])
def test_t_cap_342bc_a_second_cancel_does_not_cut_the_teardown_close(monkeypatch, close_raises):
    """T-CAP-342 (b), (c): a second cancel while the teardown close runs ends the request at once; the close runs on,
    held by the manager. After it, the group goes (b), or stays listed with one close error (c)."""
    errors, closing = _errors(monkeypatch), []
    holder = {}

    async def close():
        closing.append(1)
        await holder["release"].wait()
        if close_raises:
            raise CamerasNotClosed({"a": ZOMBIE})
        return {}

    cgm, group, entered = _stand_in(monkeypatch, close)

    async def run():
        holder["release"] = asyncio.Event()
        task = asyncio.ensure_future(cgm._create_and_start({"a": CameraConfig(camera_id="a")}))
        await _until(lambda: entered)
        task.cancel()
        await _until(lambda: closing, "the teardown close")
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        during = ("g" in cgm.camera_groups, len(cgm._teardowns))
        holder["release"].set()
        await _until(lambda: not cgm._teardowns, "the end of the teardown")
        return during

    assert asyncio.run(run()) == (True, 1)
    if close_raises:
        assert cgm.camera_groups == {"g": group} and group.request_runs
        assert len([text for text in errors if "Error closing" in text]) == 1, errors
    else:
        assert not cgm.camera_groups and "g" not in cgm.camera_group_framerate_subscriptions
        assert not [text for text in errors if "Error closing" in text], errors


def test_t_cap_342d_a_cancelled_caller_waits_for_the_teardown_close(monkeypatch):
    """T-CAP-342 (d): one cancel (for example the timeout of a library caller); the caller is not done until the
    teardown close ends, so its next apply finds no group."""
    holder = {}

    async def close():
        await holder["release"].wait()
        return {}

    cgm, group, entered = _stand_in(monkeypatch, close)

    async def run():
        holder["release"] = asyncio.Event()
        task = asyncio.ensure_future(cgm._create_and_start({"a": CameraConfig(camera_id="a")}))
        await _until(lambda: entered)
        task.cancel()
        for _ in range(50):
            await asyncio.sleep(0)
        waiting = not task.done()
        holder["release"].set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    assert asyncio.run(run()) is True
    assert not cgm.camera_groups and not cgm._teardowns


def test_t_cap_342e_a_cancelled_teardown_close_keeps_the_group(monkeypatch):
    """T-CAP-342 (e): the teardown task is cancelled (the end of the event loop). The group stays listed; one close
    error is logged, and the loop reports no other error."""
    errors, closing = _errors(monkeypatch), []

    async def close():
        closing.append(1)
        await asyncio.Event().wait()

    cgm, group, entered = _stand_in(monkeypatch, close)

    async def run():
        reported = []
        asyncio.get_running_loop().set_exception_handler(lambda loop, context: reported.append(context))
        task = asyncio.ensure_future(cgm._create_and_start({"a": CameraConfig(camera_id="a")}))
        await _until(lambda: entered)
        task.cancel()
        await _until(lambda: closing, "the teardown close")
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        next(iter(cgm._teardowns)).cancel()
        await _until(lambda: not cgm._teardowns, "the end of the teardown")
        return reported

    assert asyncio.run(run()) == []
    assert cgm.camera_groups == {"g": group}
    assert len([text for text in errors if "Error closing" in text]) == 1, errors


def test_t_cap_342f_a_failed_start_raises_its_own_error(monkeypatch):
    """T-CAP-342 (f): the start raises and its close raises; the caller gets the start error, not the close error."""
    cgm, group, _ = _stand_in(monkeypatch, AsyncMock(side_effect=CamerasNotClosed({"a": ZOMBIE})),
                              start=AsyncMock(side_effect=RuntimeError("start failed")))
    with pytest.raises(RuntimeError, match="start failed"):
        asyncio.run(cgm._create_and_start({"a": CameraConfig(camera_id="a")}))
    assert cgm.camera_groups == {"g": group}
