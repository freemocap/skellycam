import contextlib
import dataclasses
import logging
import sys
import time
from dataclasses import dataclass, field
from collections.abc import Callable

from skellycam.core.camera.camera_worker import CameraWorker, CameraState
from skellycam.core.camera.capture.failure_codes import blocks, memory_failure
from skellycam.core.camera.capture.source import BOUNDED_CALL_LIMIT_S
from skellycam.core.camera.config.camera_config import CameraConfig, CameraConfigs
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_status import FAILED_STATES, CameraStatus
from skellycam.core.ipc.process_management.managed_worker import ManagedProcess
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes
from skellycam.core.types.type_overloads import CameraIdString

logger = logging.getLogger(__name__)

# windows-capture.md 11.3 (Q1055 of ADR-H6MG): the statuses that a group makes for cameras that join it later
SPARE_PLACES = 4
NOT_KILLED = "the camera process still runs after a kill"  # host-api.md 6


class CamerasNotClosed(RuntimeError):
    """A close that did not close each camera (host-api.md 6): `failures` is {camera_id: error text}."""

    def __init__(self, failures: dict[str, str], text: str | None = None):
        self.failures = dict(failures)
        super().__init__(text or "Cameras did not close: " + "; ".join(f"{k}: {v}" for k, v in self.failures.items()))


def add_failure(failures: dict[str, str], camera_id: str, text: str) -> None:
    """host-api.md 6: two texts of one camera are joined with "; "; a text that is there already is not added."""
    old = failures.get(camera_id)
    if old is None:
        failures[camera_id] = text
    elif text not in old.split("; "):
        failures[camera_id] = f"{old}; {text}"


@dataclass
class CameraManager:
    ipc: CameraGroupIPC
    orchestrator: CameraOrchestrator
    camera_workers: dict[CameraIdString, CameraWorker]
    worker_registry: WorkerRegistry | None = None
    source_factory: Callable | None = None
    # The status of an unselected camera. The other camera processes keep it, so a camera that is
    # selected again joins their gate with it (8.3).
    removed_statuses: dict[CameraIdString, CameraStatus] = field(default_factory=dict)
    removed_workers: dict[CameraIdString, CameraWorker] = field(default_factory=dict)  # a restart joins them first
    # 8.3 [ADR-6YX0]: camera_id -> "failed" or "dead", the state of a camera at its unselect
    removed_failed: dict[CameraIdString, str] = field(default_factory=dict)
    # 11.3: each camera process gets these at its spawn, so a camera that was never in the group can join its gate
    spare_statuses: list[CameraStatus] = field(default_factory=list)
    # unix-capture.md 4.7 [NYT6]: camera_id -> the restore record that a closed group left; the group manager keeps it
    restore_records: dict = field(default_factory=dict)
    # windows-capture.md 11.3 [U Q1078]: camera_id -> (state, failure) of each failed or dead camera, also an unselected
    # one, and each camera whose process the close cut or that ended with no failure. The group manager owns the dict;
    # a Connect, a create with the carry and a retry that opens a camera clear entries (11.3)
    closed_failures: dict = field(default_factory=dict)
    # unix-capture.md 4.7.1 [HQE5]: the folder of the restore files (None: no file) and the key and USB IDs of each camera
    restore_store: object = None
    restore_identities: dict = field(default_factory=dict)
    # host-api.md 6: the old workers that a restart could not end; the close checks them
    lost_workers: list[CameraWorker] = field(default_factory=list)

    @property
    def all_ready(self) -> bool:
        return self.orchestrator.all_ready

    @classmethod
    def create(
        cls,
        *,
        ipc: CameraGroupIPC,
        worker_registry: WorkerRegistry,
        camera_configs: CameraConfigs,
        source_factory: Callable | None = None,
        restore_records: dict | None = None,
        restore_store=None,
        restore_identities: dict | None = None,
        closed_failures: dict | None = None,
        extra_spares: int = 0,
    ) -> "CameraManager":
        """`extra_spares`: one more spare status for each camera carried as failed (windows-capture.md 11.3)."""
        logger.info(f"Starting camera manager process with {len(camera_configs)} cameras")

        camera_statuses: dict[CameraIdString, CameraStatus] = {
            camera_id: CameraStatus() for camera_id in camera_configs.keys()
        }
        restore_records = {} if restore_records is None else restore_records
        for camera_id, status in camera_statuses.items():
            status.set_restore_record(restore_records.get(camera_id, {}))
        orchestrator = CameraOrchestrator.from_statuses(camera_statuses=camera_statuses)

        manager = cls(ipc=ipc, camera_workers={}, orchestrator=orchestrator, worker_registry=worker_registry,
                      source_factory=source_factory, restore_records=restore_records,
                      restore_store=restore_store, restore_identities=dict(restore_identities or {}),
                      spare_statuses=[CameraStatus() for _ in range(SPARE_PLACES + extra_spares)],
                      closed_failures={} if closed_failures is None else closed_failures)
        for camera_id, camera_config in camera_configs.items():
            manager.camera_workers[camera_id] = manager._create_worker(camera_id, camera_config)
        return manager

    def _create_worker(self, camera_id: CameraIdString, config: CameraConfig) -> CameraWorker:
        topics = self.ipc.pubsub.topics
        # A camera process keeps the status table of its start. It also gets the status of each unselected
        # camera, so that it gates on that camera when it is selected again (5.2, 8.3), and the spare statuses (11.3).
        # The gate reads the other statuses only by value, so the key of a spare does not matter (5.2).
        spares = {f"spare place {i}": status for i, status in enumerate(self.spare_statuses)}
        orchestrator = dataclasses.replace(
            self.orchestrator, camera_statuses={**self.orchestrator.camera_statuses, **self.removed_statuses, **spares})
        worker = CameraWorker.create(
            camera_id=camera_id,
            ipc=self.ipc,
            worker_registry=self.worker_registry,
            orchestrator=orchestrator,
            config=config,
            update_camera_settings_subscription=topics[TopicTypes.UPDATE_CAMERA_SETTINGS].get_subscription(),
            shm_subscription=topics[TopicTypes.SHM_UPDATES].get_subscription(),
            recording_info_subscription=topics[TopicTypes.RECORDING_INFO].get_subscription(),
            source_factory=self.source_factory,
            restore_store=self.restore_store,
            restore_identity=self.restore_identities.get(camera_id),
        )
        orchestrator.camera_statuses[camera_id].owner = worker.worker  # the status tells a slow lock from a dead one
        return worker

    def restart_camera(self, camera_id: CameraIdString, config: CameraConfig) -> None:
        """"Apply again" for a `failed` or `dead` camera, or a camera selected again after an unselect: a new
        camera process with the same status (8.2, 8.3, D23)."""
        self.removed_failed.pop(camera_id, None)
        if camera_id in self.removed_statuses:
            self.orchestrator.camera_statuses[camera_id] = self.removed_statuses.pop(camera_id)
            old = self.removed_workers.pop(camera_id, None)
        else:
            old = self.camera_workers.get(camera_id)  # none for a camera carried as failed (11.3)
        if old is not None:
            # The old process can still hold the device, for example while its close steps run (6.9), and
            # `reset_for_start` clears its stop flag, so an old loop that still runs would go on.
            worker = old.worker
            worker.join(timeout=2 * BOUNDED_CALL_LIMIT_S)
            if worker.is_alive() and isinstance(worker, ManagedProcess):
                logger.error(f"The old process of camera {camera_id} still runs; it is killed before the restart")
                worker.kill()
                worker.join(timeout=BOUNDED_CALL_LIMIT_S)
            elif worker.is_alive():
                logger.error(f"The old thread of camera {camera_id} still runs; a thread cannot be killed")
            if worker.is_alive():
                self.lost_workers.append(old)  # host-api.md 6: the close reports it
                self.camera_workers.pop(camera_id, None)
        status = self.orchestrator.camera_statuses[camera_id]
        if any(lost.camera_id == camera_id and lost.worker.is_alive() for lost in self.lost_workers):
            # 8.3 [ADR-GN2W], unix-capture.md A-13: two processes must never open one camera
            logger.error(f"Camera {camera_id} does not start again: its old process still runs")
            # the later failure blocks (11.3): a stalled camera keeps blocking also when its old process ends later
            status.update_info(failure=dict(camera_id=camera_id, stage="open", reason=NOT_KILLED,
                                            code="previous-process-alive"),
                               later_failure=dict(camera_id=camera_id, stage="close", reason=NOT_KILLED,
                                                  code="not-killed"))
            status.set_state("failed")
            return
        status.reset_for_start()
        self.camera_workers[camera_id] = self._create_worker(camera_id, config)
        self.camera_workers[camera_id].start()

    def remove_camera(self, camera_id: CameraIdString) -> None:
        """Unselect (8.3, agent 24): close the camera and remove it from the gate and the record check."""
        status = self.orchestrator.camera_statuses[camera_id]
        state = status.state if status.state in FAILED_STATES else None
        status.should_close.value = True
        worker = self.camera_workers.pop(camera_id, None)  # none for a camera carried as failed (11.3)
        if worker is not None:
            self.removed_workers[camera_id] = worker
            worker.worker.mark_stopping()
            worker.join(timeout=2 * BOUNDED_CALL_LIMIT_S)
        # [ADR-GN2W]: a process that outlived the join, or a wedge in the join, keeps the camera failed
        if (worker is not None and worker.is_alive()) or blocks(memory_failure(status.info_dict())):
            state = "dead"
        if state is not None:
            self.removed_failed[camera_id] = state
        status.set_state("failed")  # not in the gate of the other camera processes, which keep this status
        self.removed_statuses[camera_id] = self.orchestrator.camera_statuses.pop(camera_id)

    def keep_failed(self, camera_id: CameraIdString) -> None:
        """8.3 [ADR-6YX0]: a camera that was `failed` or `dead` at its unselect comes back in that state, with its
        failure and its ended process, when a request selects it again with no retry."""
        status = self.orchestrator.camera_statuses[camera_id] = self.removed_statuses.pop(camera_id)
        status.set_state(self.removed_failed.pop(camera_id))
        worker = self.removed_workers.pop(camera_id, None)  # none for a camera carried as failed (11.3)
        if worker is not None:
            self.camera_workers[camera_id] = worker

    def keep_remembered(self, camera_id: CameraIdString, state: str, failure: dict | None) -> bool:
        """windows-capture.md 11.3 [ADR-GN2W]: a camera that the memory blocks joins the group in its remembered state,
        with no camera process: an unselected camera gets its status back as `keep_failed` does, another camera takes a
        spare. False when no spare is left."""
        if camera_id not in self.removed_statuses:
            return self.carry_failed(camera_id, state, failure, selected=True)
        self.removed_statuses[camera_id].update_info(failure=failure)
        self.removed_failed[camera_id] = state
        self.keep_failed(camera_id)
        return True

    def take_spare(self, camera_id: CameraIdString) -> bool:
        """11.3: give a spare status to a camera that was never in the group, as the status of an unselected camera,
        so that `restart_camera` starts it. False when no spare is left. With its restore record, as at the creation
        of a group (unix-capture.md 4.7); the group manager has put the identity of its restore file in
        `restore_identities` (4.7.1)."""
        if not self.spare_statuses:
            return False
        status = self.spare_statuses.pop()
        status.set_restore_record(self.restore_records.get(camera_id, {}))
        self.removed_statuses[camera_id] = status
        return True

    def carry_failed(self, camera_id: CameraIdString, state: str, failure: dict | None, selected: bool) -> bool:
        """windows-capture.md 11.3 [U Q1078]: a camera that was `failed` or `dead` in the closed group joins this group
        in that state, with its failure and no camera process, in a spare status: a later retry starts it with
        `restart_camera`, and the gate of the other cameras holds its status. A camera that the request does not select
        is in the state of an unselected failed camera, so that a later select keeps it failed (8.3). False when no
        spare is left."""
        if not self.take_spare(camera_id):
            return False
        status = self.removed_statuses[camera_id]
        status.update_info(failure=failure)
        status.set_state(state)
        if selected:
            self.orchestrator.camera_statuses[camera_id] = self.removed_statuses.pop(camera_id)
        else:
            self.removed_failed[camera_id] = state
        return True

    def start(self) -> None:
        logger.info("Starting camera processes...")
        # On Windows, multiprocessing.spawn causes each child process to
        # re-import the full module tree. Spawning many children simultaneously
        # creates a file-locking race (PermissionError) because Windows holds
        # brief exclusive locks during file reads, and antivirus real-time
        # scanning amplifies the contention. Staggering spawns lets each child
        # finish its import phase before the next one starts.
        _SPAWN_STAGGER_SECONDS: float = 0.25 if sys.platform == "win32" else 0.0

        for status in self.orchestrator.camera_statuses.values():
            status.set_state("starting")  # each camera, so that no camera joins the gate before the others start
        for worker in list(self.camera_workers.values()):
            if isinstance(worker.worker, ManagedProcess):  # threads do not import again
                time.sleep(_SPAWN_STAGGER_SECONDS)
            if not self.ipc.running:  # a close started: it waits for this loop (CameraGroup._life_lock)
                break
            worker.start()

    async def pause(self, await_paused: bool) -> None:
        await self._set_paused(paused=True, await_state=await_paused)

    async def unpause(self, await_unpaused: bool) -> None:
        await self._set_paused(paused=False, await_state=await_unpaused)

    async def _set_paused(self, paused: bool, await_state: bool) -> None:
        try:
            if not self.ipc.running:
                raise RuntimeError("Cannot change camera state: camera group has stopped.")
            if paused:
                await self.orchestrator.pause(await_paused=await_state)
            else:
                await self.orchestrator.unpause(await_unpaused=await_state)
            if not self.ipc.running:
                raise RuntimeError("Camera group stopped while changing camera state.")
        except (RuntimeError, TimeoutError):
            self.ipc.should_continue = False
            self.orchestrator.close()
            raise

    def close(self) -> None:
        logger.info("Closing camera manager and all camera processes...")
        # An unselected camera whose process outlived the join of the unselect ends here too
        workers = list(self.camera_workers.values()) + list(self.removed_workers.values()) + self.lost_workers
        terminated, killed = [], []
        try:
            self.ipc.should_continue = False
            self.orchestrator.close()

            # Mark all workers as intentionally terminated before shutdown
            # so the child monitor doesn't trigger a cascade kill
            for camera_worker in workers:
                camera_worker.worker.mark_stopping()

            for camera_worker in workers:
                camera_worker.worker.wait_for_recording_save()

            # Phase 1: Wait for all processes to exit on their own (parallel)
            for camera_worker in workers:
                if camera_worker.worker.pid is not None:
                    camera_worker.worker.join(timeout=3.0)

            # Phase 2: SIGTERM any stragglers (parallel)
            still_alive = [w for w in workers if w.worker.is_alive()]
            if still_alive:
                logger.warning(
                    f"{len(still_alive)} camera process(es) didn't exit in time, sending SIGTERM"
                )
                terminated += still_alive
                for camera_worker in still_alive:
                    camera_worker.worker.terminate()
                for camera_worker in still_alive:
                    camera_worker.worker.join(timeout=3.0)

            # Phase 3: SIGKILL any remaining (parallel)
            still_alive = [w for w in workers if w.worker.is_alive()]
            if still_alive:
                logger.error(
                    f"{len(still_alive)} camera process(es) didn't respond to SIGTERM, sending SIGKILL"
                )
                killed += still_alive
                for camera_worker in still_alive:
                    camera_worker.worker.kill()
                for camera_worker in still_alive:
                    camera_worker.worker.join(timeout=2.0)
        finally:
            # windows-capture.md 11.3: after the joins, so a failure during the close is in it; also after a raise
            self._remember_close(workers, terminated, killed)

        # For the next group, also when the check below raises (unix-capture.md 4.7) [NYT6]
        for camera_id, status in list(self.orchestrator.camera_statuses.items()) + list(self.removed_statuses.items()):
            self.restore_records[camera_id] = status.restore_record()

        zombies = [w for w in workers if w.worker.is_alive()]
        if zombies:
            failures = {}
            for w in zombies:
                add_failure(failures, w.camera_id, NOT_KILLED)
            raise CamerasNotClosed(failures, f"{len(zombies)} camera process(es) could not be killed: "
                                             f"{[w.camera_id for w in zombies]}")

        # A forcibly stopped or never-started worker cannot acknowledge closure.
        # Only update these flags after confirming that every worker has exited.
        for status in list(self.orchestrator.camera_statuses.values()) + list(self.removed_statuses.values()):
            status.signal_closing()
            status.closed.value = True
        self.camera_workers.clear()
        self.removed_workers.clear()
        self.lost_workers.clear()
        logger.success("Camera manager closed all camera processes successfully.")

    def _remember_close(self, workers: list, terminated: list, killed: list) -> None:
        """windows-capture.md 11.3 [ADR-GN2W]: the memory of the failed cameras, also the unselected ones (8.3), and
        the cameras that this close cut. A blocking entry stays."""
        def remember(camera_id, state, failure, replace=False):
            if replace or not blocks((self.closed_failures.get(camera_id) or (None, None))[1]):
                self.closed_failures[camera_id] = (state, failure)

        for camera_id, status in list(self.orchestrator.camera_statuses.items()):
            with contextlib.suppress(Exception):  # one bad read does not stop the others
                if status.state in FAILED_STATES:
                    remember(camera_id, status.state, memory_failure(status.info_dict()))
        for camera_id, status in list(self.removed_statuses.items()):  # its status says `failed` since the unselect
            with contextlib.suppress(Exception):
                failure = memory_failure(status.info_dict())
                if camera_id in self.removed_failed or blocks(failure):
                    remember(camera_id, self.removed_failed.get(camera_id, "failed"), failure)
        # Weakest first, so `not-killed` wins for a camera with two workers (an old worker of a retry).
        # A thread cannot be ended by force; one that ended only after its stop flag counts as `terminated`.
        cut = {}
        for camera_worker in terminated:
            cut[camera_worker.camera_id] = "terminated"
        for camera_worker in killed:
            cut[camera_worker.camera_id] = "killed"
        for camera_worker in workers:
            with contextlib.suppress(Exception):
                if camera_worker.worker.is_alive():
                    cut[camera_worker.camera_id] = "not-killed"
        for camera_worker in workers:
            with contextlib.suppress(Exception):
                camera_id = camera_worker.camera_id
                exitcode = camera_worker.worker.exitcode
                status = self.orchestrator.camera_statuses.get(camera_id) or self.removed_statuses.get(camera_id)
                info = status.info_dict() if status is not None else None
                if (isinstance(exitcode, int) and exitcode != 0 and camera_id not in cut and info is not None
                        and not info.get("failure")):
                    # a healthy camera that hung in its close: the hard end sets the flag, then exits with 1
                    remember(camera_id, "failed", dict(camera_id=camera_id, stage="close", code="hung",
                                                       reason="the camera process hung") if info.get("hung") else
                             dict(camera_id=camera_id, stage="close", code="process-ended",
                                  reason=f"the camera process ended with exit code {exitcode}"))
        for camera_id, kind in cut.items():
            not_killed = kind == "not-killed"
            remember(camera_id, "failed", dict(
                camera_id=camera_id, stage="close", code="not-killed" if not_killed else "camera-close-cut",
                reason=NOT_KILLED if not_killed else "the close ended the camera process by force"), replace=True)

    def to_state(self) -> dict[CameraIdString, CameraState]:
        return {
            camera_id: self.camera_workers[camera_id].to_state()
            for camera_id in self.camera_workers
        }
