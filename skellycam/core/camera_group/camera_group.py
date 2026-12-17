import asyncio
import logging
import os
import queue
import threading
import time

from skellycam.core.camera_group.camera_setup_failure import CameraSetupFailedException
from dataclasses import dataclass, field
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ConfigDict

from skellycam.core import capture_timings
from skellycam.core.camera.camera_manager import CameraManager, CamerasNotClosed, add_failure
from skellycam.core.camera.camera_worker import CameraState
from skellycam.core.camera.capture.failure_codes import WEDGE_CODES, blocks
from skellycam.core.camera.capture.source import COUNTER_KEYS
from skellycam.core.camera.capture.camera_loop import SEARCH_WARNINGS, needs_reopen
from skellycam.core.camera.capture.exposure_search import GAIN_LIMIT_NS
from skellycam.core.camera.config.camera_config import CameraConfigs, CameraConfig, validate_camera_configs
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
# Re-exported: FreeMoCap and the manager import these names from this module.
from skellycam.core.camera_group.refusals import CLOSING, REQUEST_RUNS, RequestRefused  # noqa: F401
from skellycam.core.camera_group.camera_status import FAILED_STATES, SETTLED_STATES
from skellycam.core.camera_group.group_take import GroupTake
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes, close_camera_group_pubsub_manager
from skellycam.core.ipc.pubsub.pubsub_topics import (
    DeviceExtractedConfigMessage,
    UpdateCamerasSettingsMessage,
)
from skellycam.core.take_recorder import TakeSummary  # noqa: TC001 — beartype checks annotations at runtime
from skellycam.core.ipc.frame_ring import (
    CameraRingInfo,
    FrameRingCreator,
    FrameRingReader,
    camera_ring_info,
    create_session_rings,
    sweep_stale_rings,
)
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.recorders.videos.recording_info import RecordingInfo
from skellycam.core.types.type_overloads import (
    CameraIdString,
    CameraGroupIdString,
    SharedValue,
)
from skellycam.utilities.wait_functions import await_10ms

logger = logging.getLogger(__name__)

WATCH_INTERVAL_S = 0.1
# The parent waits this long for a camera process at the start, as sfn26 549217112. The camera process has its own
# limit of 15 s (9.3); this one ends a wait on a camera process that does not answer at all.
PARENT_WAIT_LIMIT_S = 30.0
# The endpoint of the exposure search waits for its worst case (camera-requests.md 1.3b) [GEH0]: the limit of 20 s of a
# search, the limit of the gain phase (1.3d item 7), the last set (a bounded call of 5 s, 6.6) and one more set of the
# held value after a failed last set (5 s), with a margin of 5 s: 40 s.
SEARCH_WAIT_LIMIT_S = 20.0 + GAIN_LIMIT_NS / 1e9 + 2 * 5.0 + 5.0
# The main-process stall watch (unix-capture.md 4.10): the states it watches, its limit, the wait before a kill.
WATCHED_STATES = ("waiting", "adjusting", "checking", "too_slow", "ready")
# camera-requests.md 1.3b [H1, AC5B]: the apply waits for a camera in AUTO until it is in one of these states.
AUTO_SETTLED_STATES = ("adjusting", "ready", "too_slow", "failed", "dead")
STALL_WATCH_S = 2.0  # the 2 s of the in-process rule (W 9.5) too (ADR-22EJ item 14, Q850)
# Q863, Q874 [ADR-3RJJ, ADR-EQ3K]: the last loop pass is never before the last arrival, so the in-process rule fires at
# most STALL_WATCH_S after it; this head start lets that rule set `dead` first, and the watch decides only a hang.
STALL_HEAD_START_S = 0.5
STALL_REASON = f"no loop pass for {STALL_WATCH_S + STALL_HEAD_START_S:g} s"
KILL_AFTER_S = 1.0
STALL_WATCH_SETTING = "SKELLYCAM_STALL_WATCH"  # "0" turns the watch off; read when a group is made


def no_auto_focus(config: CameraConfig) -> CameraConfig:
    """windows-capture.md 11.5.4 [T34V 13]: the config never stores the request value `focus: "auto"`."""
    return config.model_copy(update=dict(focus=None)) if config.focus == "auto" else config


def same_config(requested: CameraConfig, current: CameraConfig) -> bool:
    """The same config in an apply request has no effect (8.3). "Auto" matches the mode rate (D17). The found rate,
    the number and the name are not compared; in `AUTO` the server holds the value (camera-requests.md 1.5)."""
    update = dict(exposure_found_at_fps=current.exposure_found_at_fps, camera_index=current.camera_index,
                  camera_name=current.camera_name)
    if requested.framerate in (-1, 0):
        update["framerate"] = current.framerate
    if requested.exposure_mode == "AUTO":
        update["exposure"] = current.exposure
    if requested.focus is None:  # windows-capture.md 11.5.4, 11.5.5 [8KWZ 9]: None is each current value
        update["focus"] = current.focus
    if requested.gain is None or requested.exposure_mode == "AUTO":
        update["gain"] = current.gain
    return requested.model_copy(update=update) == current


class CameraGroupState(BaseModel):
    """Serializable representation of a camera group state."""
    model_config = ConfigDict(
        validate_assignment=True,
        frozen=True,
    )
    id: CameraGroupIdString
    configs: dict[CameraIdString, CameraConfig]
    cameras: dict[CameraIdString, CameraState]
    alive: bool
    recording_in_progress: bool  # only for `take_state` "recording" (recorder.md 8.4)
    take_state: str = "none"  # "none", "recording" or "ended_with_error" (recorder.md 8.4)
    ended_take_summary: dict | None = None  # take_error, camera_id and summary while "ended_with_error"
    ring_generation: int = 0  # host-api.md 3: one more at each change of the ring infos


def failure_keys(group) -> list:
    """host-api.md 6: the keys of an error that names no camera: the cameras of the group, else the unticked and the
    left processes, else `group:<group id>`, so that a failed close never reads as all closed. `cameras` by getattr:
    a stand-in group of a test has none."""
    cameras = getattr(group, "cameras", None)
    left = (list(cameras.removed_workers) + [worker.camera_id for worker in cameras.lost_workers]) if cameras else []
    return list(group.camera_ids) or left or [f"group:{group.id}"]


@dataclass
class CameraGroup:
    ipc: CameraGroupIPC
    configs: CameraConfigs
    cameras: CameraManager
    rings: dict[CameraIdString, FrameRingCreator] = field(default_factory=dict)
    ring_infos: dict[CameraIdString, CameraRingInfo] = field(default_factory=dict)
    ring_readers: dict[CameraIdString, FrameRingReader] = field(default_factory=dict)  # not for hosts (host-api.md 2)
    ring_generation: int = 0  # host-api.md 3: one more at each call that changes `ring_infos`
    close_failures: dict = field(default_factory=dict)  # host-api.md 6: camera_id -> text of a ring that did not close
    started: bool = False
    camera_diagnostics: dict = field(default_factory=dict)  # the newest diagnostics of each camera (unix 4.2 item 2)
    # capture-timings.md 6.2: camera_id: (newest summary, main-process clock at its receipt). The watch thread replaces
    # the whole dict at each change; a reader reads the attribute one time.
    camera_timings: dict = field(default_factory=dict)
    _passes: dict = field(default_factory=dict)  # camera_id: (alive_count, time.monotonic() of its last change)
    _adopted: dict = field(default_factory=dict)  # camera_id: the search count whose held value is in `configs`
    # (configs at 30 fps, search counts before the request, request count) after an apply request at 60 fps
    # (camera-requests.md 2.4a items 5 and 7)
    fall_back_armed: tuple | None = None
    hung_camera_ids: set = field(default_factory=set)  # windows-capture.md 7.6 item 19: the set of the manager itself
    request_count: int = 0  # one more at each apply request of the user (2.4a item 7)
    # A user apply with its start-up fall back, or a fall back, runs: an apply, a record start and a search get 409 (2.4a 7)
    request_runs: bool = False
    stall_watch: bool = True
    group_take: GroupTake = field(init=False, repr=False, compare=False)  # the take of the group (recorder.md 8 to 10)
    _closing: bool = False  # `close` runs: the watch thread reads the queues but watches no camera (F4)
    _ring_lock: Any = field(default_factory=threading.RLock)
    _life_lock: Any = field(default_factory=threading.Lock)  # a spawn and a close of camera processes, one at a time
    _cameras_closed: bool = False
    _stop_watch: Any = field(default_factory=threading.Event)
    _watch_thread: Any = None  # the watch reads the queues; the close of the queues waits for its end (5.9)
    _loop: Any = None  # the event loop of `start`: a ring reader is closed only on it (ADR-BM73)

    def __post_init__(self) -> None:
        self.group_take = GroupTake(self)

    @property
    def take_busy(self) -> bool:
        """A take runs, or a record start, a stop or an error end runs (it holds the lock of the take) (D36)."""
        return self.group_take.busy

    @property
    def id(self) -> CameraGroupIdString:
        return self.ipc.group_id

    @property
    def alive(self) -> bool:
        """The group runs and at least one selected camera lives: its process runs, and it is not `failed` or `dead`,
        not closing and not closed (camera-requests.md 1.5) [NYT6]."""
        statuses = self.cameras.orchestrator.camera_statuses
        return self.ipc.running and any(
            worker.is_alive() and (status := statuses.get(camera_id)) is not None
            and status.state not in FAILED_STATES and not status.closed.value
            and not status.closing.value and not status.error.value
            for camera_id, worker in list(self.cameras.camera_workers.items()))

    @classmethod
    def create(
        cls,
        *,
        camera_configs: CameraConfigs,
        heartbeat_timestamp: SharedValue,
        global_kill_flag: SharedValue,
        worker_registry: WorkerRegistry,
        source_factory: Callable | None = None,
        restore_records: dict | None = None,
        restore_store=None,
        restore_identities: dict | None = None,
        closed_failures: dict | None = None,
        extra_spares: int = 0,
    ) -> "CameraGroup":
        try:
            validate_camera_configs(camera_configs)
            ipc = CameraGroupIPC.create(
                global_kill_flag=global_kill_flag,
                heartbeat_timestamp=heartbeat_timestamp,
            )

            cameras = CameraManager.create(
                ipc=ipc,
                worker_registry=worker_registry,
                camera_configs=camera_configs,
                source_factory=source_factory,
                restore_records=restore_records,
                restore_store=restore_store,
                restore_identities=restore_identities,
                closed_failures=closed_failures,
                extra_spares=extra_spares,
            )
        except Exception as e:
            logger.error(f"Error creating camera group: {type(e).__name__} - {e}")
            global_kill_flag.value = True
            raise

        return cls(
            ipc=ipc,
            cameras=cameras,
            configs={camera_id: no_auto_focus(config) for camera_id, config in camera_configs.items()},
            stall_watch=os.environ.get(STALL_WATCH_SETTING) != "0",
        )

    async def start(self) -> dict:
        """Start each camera. Return the failure object of each camera that failed (8.4, section 12)."""
        self.started = True
        self._loop = asyncio.get_running_loop()
        if not self.stall_watch:
            logger.warning(f"The main-process stall watch is off ({STALL_WATCH_SETTING}=0)")
        logger.info(f"Starting camera group ID: {self.id} with cameras: {list(self.configs.keys())}")
        await asyncio.to_thread(self._spawn, self.cameras.start)  # seconds: not on the loop (sfn26 a4d610f62)
        self._watch_thread = threading.Thread(target=self._watch_workers, name=f"camera group {self.id} watch",
                                              daemon=True)
        self._watch_thread.start()
        configs, _ = await self._await_results(list(self.configs))
        if not self.ipc.running:
            raise CameraSetupFailedException("Camera group startup aborted")
        sweep_stale_rings()
        with self._ring_lock:
            self._open_rings(configs)
        self.configs.update(configs)
        await self._await_settled(list(self.configs))
        return self._failures(list(self.configs))

    async def apply(self, requested: CameraConfigs, retry=()) -> tuple[dict, list]:
        """Apply a checked request to each camera on its own (8.3, U10). Return the failures and the warnings.

        A `failed` or `dead` camera, or one whose process ended, starts again only when `retry` (the request's
        `retry_camera_ids`) names it; else the request leaves it as it is (8.3) [Z7F3]. That holds also for a
        camera that was `failed` or `dead` at its unselect: it comes back in that state [ADR-6YX0].
        A camera that was unselected and is selected again starts again (8.3). A selected camera of the request
        that was never in the group takes a spare status, which each camera process holds, and starts in the same
        way (11.3). With no spare left it is left out: the warnings then have one `cameras_left_out` item.
        """
        statuses = self.cameras.orchestrator.camera_statuses
        failed_rings: dict = {}  # host-api.md 6: the ring failures of this apply, for its warning item
        restart, changed, removed, left_out, left = [], {}, [], [], []
        for camera_id, config in requested.items():
            if camera_id not in self.configs:
                if not config.use_this_camera:
                    continue
                memory = self.cameras.closed_failures.get(camera_id)
                if camera_id not in retry and memory is not None and blocks(memory[1]):
                    # windows-capture.md 11.3 [ADR-GN2W]: a tick never opens a camera that the memory blocks
                    if self.cameras.keep_remembered(camera_id, *memory):
                        self.configs[camera_id] = no_auto_focus(config)
                        left.append(camera_id)
                    else:
                        left_out.append(camera_id)
                elif camera_id in self.cameras.removed_failed and camera_id not in retry:
                    self.cameras.keep_failed(camera_id)  # an unselect and a select never reopen it [ADR-6YX0]
                    self.configs[camera_id] = no_auto_focus(config)
                    left.append(camera_id)
                elif camera_id in self.cameras.removed_statuses or self.cameras.take_spare(camera_id):
                    self.configs[camera_id] = no_auto_focus(config)  # the camera process gets the request
                    restart.append(camera_id)
                else:
                    left_out.append(camera_id)
                continue
            worker = self.cameras.camera_workers.get(camera_id)
            if not config.use_this_camera:
                removed.append(camera_id)
            elif (statuses[camera_id].state in FAILED_STATES or worker is None
                  or worker.worker.exitcode is not None):
                if camera_id in retry:  # a live settings change never restarts a camera [Z7F3]
                    restart.append(camera_id)
                else:  # left alone; it keeps one rate with the group (the next retry sends its config)
                    left.append(camera_id)
                    self.configs[camera_id] = self.configs[camera_id].model_copy(update=dict(framerate=config.framerate))
            elif not same_config(config, self.configs[camera_id]):
                changed[camera_id] = config
            else:  # no effect on the camera; the number and the name of the request are kept (camera-requests.md 1.5)
                self.configs[camera_id] = self.configs[camera_id].model_copy(
                    update=dict(camera_index=config.camera_index, camera_name=config.camera_name))
        # The joins of a camera process take seconds: not on the event loop, which serves the preview.
        for camera_id in removed:
            await asyncio.to_thread(self._spawn, self.cameras.remove_camera, camera_id)
            with self._ring_lock:
                failed_rings.update(self._close_rings([camera_id]))
            del self.configs[camera_id]
        for camera_id in restart:
            self.cameras.closed_failures.pop(camera_id, None)  # 11.3 [ADR-GN2W]: a retry that opens it clears it
            with self._ring_lock:
                failed_rings.update(self._close_rings([camera_id]))
            await asyncio.to_thread(self._spawn, self.cameras.restart_camera, camera_id, requested[camera_id])
        if changed:
            self.ipc.pubsub.topics[TopicTypes.UPDATE_CAMERA_SETTINGS].publish(
                UpdateCamerasSettingsMessage(requested_configs=changed))
        reopened = restart + [camera_id for camera_id, config in changed.items()
                              if needs_reopen(config, self.configs[camera_id])]
        configs, warnings = await self._await_results(restart + list(changed))
        new_rings = {camera_id: config for camera_id, config in configs.items() if camera_id in reopened}
        with self._ring_lock:
            failed_rings.update(self._close_rings(list(new_rings)))  # a new mode gets a new ring under a new name (ring 7.5)
            self._open_rings(new_rings)
        self.configs.update(configs)
        await self._await_settled(list(new_rings))
        if left_out:  # windows-capture.md 11.3
            text = (f"{'Camera' if len(left_out) == 1 else 'Cameras'} {', '.join(left_out)} cannot join a running "
                    f"group: close the cameras and open them again")
            warnings.append(dict(kind="cameras_left_out", camera_ids=left_out, text=text))
            logger.warning(text)
        if left:  # 8.3 [Z7F3]: the answer names each failed camera that the request did not open again
            text = (f"{'Camera' if len(left) == 1 else 'Cameras'} {', '.join(left)} failed and did not open again: "
                    f"name {'it' if len(left) == 1 else 'them'} in retry_camera_ids to open {'it' if len(left) == 1 else 'them'} again")
            warnings.append(dict(kind="camera_not_retried", camera_ids=left, text=text))
            logger.warning(text)
        if failed_rings:  # host-api.md 6 [ADR-241P item 19, proposed]: the apply goes on; its caller learns it now
            warnings.append(dict(kind="ring_not_closed", camera_ids=sorted(failed_rings), text="; ".join(
                f"The frame ring of camera {camera_id} did not close: {text}"
                for camera_id, text in sorted(failed_rings.items()))))
        logger.info(f"Applied camera configs - {list(requested.keys())}")
        return self._failures(reopened + left), warnings

    def carry_failed(self, carried: dict) -> dict:
        """11.3 [U Q1078]: each camera of `carried` (camera_id -> (config, state, failure)) joins the group in its
        state, with its failure and no camera process, in a spare status; with no config (not selected) in the state
        of an unselected failed camera. The group has one spare status for each. Return the failure of each selected
        one."""
        for camera_id, (config, state, failure) in carried.items():
            if not self.cameras.carry_failed(camera_id, state, failure, selected=config is not None):
                logger.error(f"Camera {camera_id} failed before the close and no spare place is left: it stays out")
            elif config is not None:
                self.configs[camera_id] = no_auto_focus(config)
        return self._failures(list(carried))

    async def update_camera_settings(self, requested_configs: CameraConfigs) -> CameraConfigs:
        """The settings of the cameras of the group only (certify.md 2.5.1 item 2): `apply` opens a new camera with no
        gate, so a selected camera that is not in the configs gets 409."""
        new = [camera_id for camera_id, config in requested_configs.items()
               if config.use_this_camera and camera_id not in self.configs]
        if new:
            raise RequestRefused(409, "Only an apply request opens a camera. Not in the group: " + ", ".join(new))
        await self.apply(requested_configs)
        return self.configs

    async def _await_results(self, camera_ids: list) -> tuple[CameraConfigs, list]:
        """Wait until each camera published its config after the read-back (9.1 step 6), or failed."""
        pending, configs, warnings = set(camera_ids), {}, []
        statuses = self.cameras.orchestrator.camera_statuses
        subscription = self.ipc.extracted_config_subscription
        deadline = time.monotonic() + PARENT_WAIT_LIMIT_S
        while pending and self.ipc.running:
            if time.monotonic() >= deadline:
                self._give_up(pending, "open")
                break
            while not subscription.empty():
                message: DeviceExtractedConfigMessage = subscription.get()
                camera_id = message.extracted_config.camera_id
                if camera_id in pending:
                    pending.discard(camera_id)
                    configs[camera_id] = message.extracted_config
                    if message.control_change_failed:
                        warnings.append(dict(kind="control_change_failed", camera_ids=[camera_id],
                                             control="exposure", text=message.control_change_failed))
                    warnings.extend(message.warnings or ())  # focus and gain (windows-capture.md 11.5.4)
            for camera_id in list(pending):
                worker = self.cameras.camera_workers.get(camera_id)
                if worker is not None and worker.worker.exitcode is not None:
                    self._mark_ended(camera_id, worker)
                if worker is None or statuses[camera_id].state in FAILED_STATES:
                    pending.discard(camera_id)
            await await_10ms()
        return configs, warnings

    async def _await_settled(self, camera_ids: list) -> None:
        """Wait until each camera has passed its rate check or failed (9.1, 10.1). A camera in `AUTO` waits until it
        is `adjusting` or later: the apply does not wait for the search (camera-requests.md 1.3b) [H1]."""
        statuses = self.cameras.orchestrator.camera_statuses
        deadline = time.monotonic() + PARENT_WAIT_LIMIT_S
        while self.ipc.running:
            for camera_id in camera_ids:
                worker = self.cameras.camera_workers.get(camera_id)
                if worker is not None and worker.worker.exitcode is not None:
                    self._mark_ended(camera_id, worker)
            pending = [camera_id for camera_id in camera_ids if camera_id in statuses
                       and statuses[camera_id].state not in (AUTO_SETTLED_STATES if camera_id in self.configs
                                                             and self.configs[camera_id].exposure_mode == "AUTO"
                                                             else SETTLED_STATES)]
            if not pending:
                return
            if time.monotonic() >= deadline:
                self._give_up(pending, "warm-up")
                return
            await await_10ms()

    def _spawn(self, call: Callable, *args) -> None:
        """A start, restart or unselect of camera processes, never during a close; none after a close."""
        with self._life_lock:
            if self.ipc.running:
                call(*args)

    def _close_cameras(self) -> None:
        """A second close waits for the first, then has nothing to do. A close that raised can run again."""
        with self._life_lock:
            if not self._cameras_closed:
                self.cameras.close()
                self._cameras_closed = True

    def _give_up(self, camera_ids, stage: str, limit_s: float = PARENT_WAIT_LIMIT_S) -> None:
        """A camera process that gives no answer within `limit_s` is `failed`, and it must close."""
        reason = f"no answer from the camera process in {limit_s:g} s"
        for camera_id in list(camera_ids):
            status = self.cameras.orchestrator.camera_statuses.get(camera_id)
            if status is None:
                continue
            status.should_close.value = True
            code = "open-failed" if stage == "open" else "not-ready"
            status.update_info(failure=dict(camera_id=camera_id, stage=stage, reason=reason, code=code))
            self._note_failure(camera_id, code)
            status.set_state("failed")
            logger.error(f"Camera {camera_id} failed during {stage}: {reason}")

    def _failures(self, camera_ids: list) -> dict:
        statuses = self.cameras.orchestrator.camera_statuses
        return {camera_id: statuses[camera_id].info_dict().get("failure") for camera_id in camera_ids
                if camera_id in statuses and statuses[camera_id].state in FAILED_STATES
                and statuses[camera_id].info_dict().get("failure")}

    def _watch_workers(self) -> None:
        """6.6: the main process cleans up only the camera whose process ended: its state and rings (D10).

        It also reads the queues that the camera processes write, so that no write waits on a full pipe.
        An error in one step is logged, and the watch continues: else no later ended process is marked and
        no queue is read (ADR-BM73).
        """
        while not self._stop_watch.wait(WATCH_INTERVAL_S):
            try:
                while self.ipc.take_setup_failure() is not None:
                    pass  # the status of each camera holds its failure
                self.group_take.take_finished()
                self._take_diagnostics()
                self._watch_fall_back()
            except Exception as error:
                logger.exception(f"Camera group {self.id}: the watch could not read the camera queues: {error}")
            for camera_id, worker in list(self.cameras.camera_workers.items()):
                if self._closing:
                    break
                try:
                    self._watch_camera(camera_id, worker)
                except Exception as error:
                    logger.exception(f"Camera group {self.id}: the watch of camera {camera_id} failed: {error}")

    def _watch_camera(self, camera_id: CameraIdString, worker) -> None:
        if worker.worker.exitcode is None:
            self._watch_passes(camera_id, worker)
            return
        self._mark_ended(camera_id, worker)
        ring = self.rings.get(camera_id)
        if ring is not None:
            # The readers are read on the event loop (the relay), so they are closed there too (ADR-BM73).
            self._loop.call_soon_threadsafe(self._close_ended_ring, camera_id, ring)

    def _watch_passes(self, camera_id: CameraIdString, worker) -> None:
        """unix-capture.md 4.10: a live camera process whose loop made no pass for 2.5 s (2 s and the head start of
        the in-process rule) in a watched state, with no failure and no close, leaves the gate as `dead` with the code
        `stalled`, and its process ends."""
        status = self.cameras.orchestrator.camera_statuses.get(camera_id)
        if status is None:
            return
        # The counter has no lock: a process suspended or ended inside `alive_count += 1` kept it (review of 2026-11-20).
        count, now = status.alive_count.value, time.monotonic()
        watched = (self.stall_watch and status.state in WATCHED_STATES and not status.should_pause.value
                   and not status.should_close.value and not status.closing.value
                   and not status.info_dict().get("failure"))
        seen = self._passes.get(camera_id)
        if not watched or seen is None or seen[0] != count:
            self._passes[camera_id] = (count, now)
            return
        if now - seen[1] < STALL_WATCH_S + STALL_HEAD_START_S:
            return
        del self._passes[camera_id]
        status.should_close.value = True
        status.update_info(failure=dict(camera_id=camera_id, stage="streaming", reason=STALL_REASON, code="stalled"))
        self._note_failure(camera_id, "stalled")
        status.set_state("dead")  # out of the gate (5.2)
        logger.error(f"Camera {camera_id} failed during streaming: {STALL_REASON}")
        threading.Thread(target=self._end_process, args=(worker, status), name=f"end camera {camera_id}",
                         daemon=True).start()

    @staticmethod
    def _end_process(worker, status) -> None:
        """Terminate, then kill after 1 s (4.10). Off the watch thread, so the watch of the others goes on. As
        `GroupTake._end_stuck_camera`: `terminate` waits for no save of a take, and the registry logs no crash."""
        status.recording_in_progress.value = False  # the take level completes its files after the end (7.4)
        worker.worker.mark_stopping()
        worker.worker.terminate()
        worker.join(timeout=KILL_AFTER_S)
        if worker.is_alive():
            worker.worker.kill()

    def _close_ended_ring(self, camera_id: CameraIdString, ring: FrameRingCreator) -> None:
        """On the event loop: close the rings of a camera whose process ended, if the camera still has that
        ring. A restart before this call gives a new ring, which stays open."""
        with self._ring_lock:
            if self.rings.get(camera_id) is not ring:
                return
            logger.info(f"The process of camera {camera_id} ended; its rings close")
            self._close_rings([camera_id])

    def _mark_ended(self, camera_id: CameraIdString, worker) -> None:
        """A camera process that ended with no final state (a native crash, a kill, an error before the loop)
        gets one, so that the gate and the waits of the group do not wait for it (8.2)."""
        status = self.cameras.orchestrator.camera_statuses.get(camera_id)
        if status is None or self.cameras.camera_workers.get(camera_id) is not worker:
            return
        status.recording_in_progress.value = False  # an ended process cannot clear it; else each apply gets 409 (D36)
        if status.state in FAILED_STATES:
            return
        stage, state = ("open", "failed") if status.state in ("starting", None) else ("streaming", "dead")
        reason = f"camera process ended (exit code {worker.worker.exitcode})"
        status.update_info(failure=dict(camera_id=camera_id, stage=stage, reason=reason, code="process-ended"))
        self._note_failure(camera_id, "process-ended")
        status.set_state(state)
        logger.warning(f"Camera {camera_id} failed during {stage}: {reason}")

    def _take_diagnostics(self) -> None:
        """Keep the newest diagnostics of each camera; the status gets the counter subset (unix-capture.md 4.2)."""
        statuses = self.cameras.orchestrator.camera_statuses
        while True:
            try:
                message = self.ipc.diagnostics_subscription.get_nowait()
            except (queue.Empty, ValueError):  # ValueError: an earlier close of this group closed the queue [ADR-5XBK]
                return
            self.camera_diagnostics[message.camera_id] = message.diagnostics
            summary, kept = getattr(message, "timings", None), self.camera_timings
            if summary is not None:
                self.camera_timings = {**kept, message.camera_id: (summary, capture_timings.main_clock_ns())}
            elif message.camera_id in kept:
                self.camera_timings = {key: value for key, value in kept.items() if key != message.camera_id}
            status = statuses.get(message.camera_id)
            if status is not None:
                status.diagnostics = {key: message.diagnostics.get(key) for key in COUNTER_KEYS}

    def _note_failure(self, camera_id: CameraIdString, code: str) -> None:
        """A failure that the main process sets also goes into the kept diagnostics (F10)."""
        self.camera_diagnostics[camera_id] = {**self.camera_diagnostics.get(camera_id, {}), "fail_code": code}
        status = self.cameras.orchestrator.camera_statuses.get(camera_id)
        if status is not None:
            status.diagnostics = {**status.diagnostics, "fail_code": code}

    def diagnostics(self, camera_id: CameraIdString) -> dict:
        """The newest full diagnostics dict of a camera; `{}` before its first message (unix-capture.md 4.2)."""
        return self.camera_diagnostics.get(camera_id, {})

    def _open_rings(self, configs: CameraConfigs) -> None:
        """Create the ring of each camera in `configs`, attach a reader, and give the ring names to
        the camera processes (spec 7.1 and 7.3)."""
        if not configs:
            return
        before = dict(self.ring_infos)
        try:
            for camera_id, ring in create_session_rings(configs).items():
                self.rings[camera_id] = ring
                self.ring_readers[camera_id] = FrameRingReader.attach(ring.name)
                self.ring_infos[camera_id] = camera_ring_info(configs[camera_id], ring)
        finally:
            if self.ring_infos != before:  # host-api.md 3: also when the call raised after a change
                self.ring_generation += 1
        self.ipc.publish_shm_message(ring_infos=dict(self.ring_infos))

    def _close_rings(self, camera_ids: list) -> dict:
        """Close the reader, then set `closed`, close and unlink the ring of each camera (spec 7.4).

        A writer that has not detached keeps the block: a POSIX mapping stays after an unlink, and
        Windows frees the block when its last handle closes (spec 7.7). A failure is logged and kept in
        `close_failures` for the close result, and the next camera still closes (host-api.md 6). Return the failures
        of this call."""
        before, failed = dict(self.ring_infos), {}
        try:
            for camera_id in camera_ids:
                reader, ring = self.ring_readers.pop(camera_id, None), self.rings.pop(camera_id, None)
                self.ring_infos.pop(camera_id, None)
                for close in (reader.close if reader else None, ring.close_and_unlink if ring else None):
                    if close is None:
                        continue
                    try:
                        close()
                    except Exception as error:
                        text = f"{type(error).__name__}: {error}"
                        logger.error(f"The frame ring of camera {camera_id} did not close: {text}")
                        add_failure(self.close_failures, camera_id, text)
                        add_failure(failed, camera_id, text)
        finally:
            if self.ring_infos != before:  # host-api.md 3: also when the call raised after a change
                self.ring_generation += 1
        return failed

    def ring_snapshot(self) -> tuple[int, dict[CameraIdString, CameraRingInfo]]:
        """host-api.md 3: the ring generation and a copy of `ring_infos`, from one moment, on any thread."""
        with self._ring_lock:
            return self.ring_generation, dict(self.ring_infos)

    @property
    def camera_ids(self) -> list[CameraIdString]:
        return list(self.configs.keys())

    async def start_recording(self, recording_info: RecordingInfo, devices: dict | None = None) -> list:
        return await self.group_take.start_recording(recording_info, devices)

    async def stop_recording(self) -> TakeSummary:
        return await self.group_take.stop_recording()

    async def await_take_end(self) -> None:
        return await self.group_take.await_take_end()

    async def close(self) -> dict:
        """Close the group. Return {camera_id: text} of each ring that did not close, after the processes ended
        and the queues closed; raise `CamerasNotClosed` when a camera process did not close (host-api.md 6)."""
        logger.debug("Closing camera group")

        if self.group_take.take is not None:  # the take, not the status flags: a hard-ended process leaves its flag set
            logger.info("Recording in progress — stopping recording before closing cameras")
            try:
                await self.stop_recording()
            except RequestRefused as e:  # a stop or a close that ran at the same time ended the take first
                logger.info(f"The close found no take to stop: {e.detail}")
            except Exception as e:
                logger.error(f"Error stopping recording during close: {type(e).__name__} - {e}")

        self._closing = True  # the watch thread goes on reading the queues: each close dict arrives (F4)
        self.ipc.should_continue = False
        with self._ring_lock:
            for ring in self.rings.values():
                ring.set_closed()
        failures: dict = {}  # host-api.md 6: the cameras that did not close
        cameras_closed, camera_error = False, None
        try:
            await asyncio.to_thread(self._close_cameras)  # the joins take seconds: not on the loop
            cameras_closed = True
        except CamerasNotClosed as error:
            failures.update(error.failures)
            camera_error = error
        except Exception as error:  # an error that names no camera: each camera of the group has its text
            camera_error = error
            logger.exception(f"Camera group {self.id}: the close of the cameras failed: {error!r}")
            for camera_id in failure_keys(self):
                add_failure(failures, camera_id, f"{type(error).__name__}: {error}")
        finally:
            self._stop_watch.set()
            self._take_diagnostics()  # a dict that came after the last round of the watch
            with self._ring_lock:  # also after a raise: a camera that runs on keeps its own mapping (ring 7.5)
                self._close_rings(list(self.rings))
            logger.success("Frame rings closed and unlinked.")
        for camera_id, text in self.close_failures.items():  # each ring failure since the start (host-api.md 6)
            add_failure(failures, camera_id, text)
        self.close_failures = {}
        if not cameras_closed:  # windows-capture.md 5.9: a close that raises keeps the queues
            raise CamerasNotClosed(failures, f"Camera group {self.id}: {camera_error}")

        # windows-capture.md 5.9: the queues close last, when no camera writes and the watch reads no more
        watch = self._watch_thread
        if watch is not None:
            await asyncio.to_thread(watch.join, 2.0)
        if watch is None or not watch.is_alive():
            close_camera_group_pubsub_manager(self.id)
            self.ipc.setup_failures.close()
        else:
            logger.error(f"Camera group {self.id}: the watch did not end in 2 s; its queues stay open")
        if failures:  # only rings failed: the processes ended and the queues closed (host-api.md 6)
            logger.error(f"Camera group {self.id} closed; rings did not close: {failures}")
            return failures
        logger.success("Camera group closed successfully.")
        return {}

    def add_group_warning(self, item: dict) -> None:
        """An item of the main process (`start_failure`; `rate_fallback` of step 4) in the status of each camera that
        it names (camera-requests.md 1.5) [AC5B]."""
        statuses = self.cameras.orchestrator.camera_statuses
        for camera_id in item["camera_ids"]:
            if camera_id in statuses:
                statuses[camera_id].replace_warning_items("group_warnings", (item["kind"],), [item])

    def clear_group_warnings(self) -> None:
        """At each apply request of the user (camera-requests.md 1.5); the fall back of step 4 must not call it."""
        for status in list(self.cameras.orchestrator.camera_statuses.values()):
            status.set_warning_items([], "group_warnings")

    def mode_rate(self, camera_id: CameraIdString) -> float | None:
        """The rate of the opened mode of a camera, or None before a mode is open."""
        mode = self.cameras.orchestrator.camera_statuses[camera_id].info_dict().get("mode") or {}
        return mode["fps_num"] / mode["fps_den"] if mode.get("fps_num") else None

    async def fall_back(self, configs: CameraConfigs, slow: dict, restart: bool = True) -> tuple[dict, list]:
        """The one fall back of the group to 30 fps (camera-requests.md 2.4, 2.4a) [ADR-1T0S]: one `rate_fallback` item
        in the status of each camera of `slow`, then an apply of `configs`. `slow`: camera_id: (measured fps, exposure,
        mode rate), read when the failure was seen; the mode rate is None for a `set mode` failure. Return the failures
        and the warnings of that apply, after the items. Never during a take, a record start or a close (2.4a item 9).
        No camera of `hung_camera_ids` starts again (windows-capture.md 7.6 item 19) [31CX 6]. `restart` False (the
        watch, 2.4a item 5) [ADR-15CJ]: no camera process starts again, so each camera that changes is open (7.6 item 17)."""
        if self._closing or self.take_busy:
            logger.warning(f"The fall back of camera group {self.id} to 30 fps does not run during a take, a record start "
                           f"or a close")
            return {}, []
        runs, self.request_runs = self.request_runs, True  # inside a user apply (the start-up path) it is set already
        try:
            items = []
            for camera_id, (measured, exposure, fps) in slow.items():
                text = f"The group runs at 30 fps. Camera {camera_id} " + (
                    "could not set its 60 fps mode." if fps is None else f"found no exposure that keeps {fps:g} fps."
                    if measured is None else f"measured {measured:.2f} fps in its {fps:g} fps mode"
                    + ("." if exposure is None else f" at exposure {exposure:g}."))
                items.append(dict(kind="rate_fallback", camera_ids=[camera_id], text=text))
                logger.warning(text)
                self.add_group_warning(items[-1])
            statuses = self.cameras.orchestrator.camera_statuses  # [Z7F3]: never a camera with a wedge code now
            retry = [camera_id for camera_id in slow if restart and camera_id in statuses
                     and camera_id not in self.hung_camera_ids
                     and (statuses[camera_id].info_dict().get("failure") or {}).get("code") not in WEDGE_CODES]
            failures, warnings = await self.apply(configs, retry=retry)  # 2.4a item 3: only the cameras that failed
            return failures, items + warnings
        finally:
            self.request_runs = runs

    def _watch_fall_back(self) -> None:
        """camera-requests.md 2.4a item 5 [ADR-1T0S]: after an apply request at 60 fps, a camera in `AUTO` whose search
        of that request (`held.count`) found no value that keeps the rate, or whose check after it failed, starts the
        fall back. The watch stops when no camera starts, waits, searches or checks."""
        armed = self.fall_back_armed
        if armed is None or self._closing:
            return
        configs, counts, request = armed
        statuses = self.cameras.orchestrator.camera_statuses
        slow = {}
        for camera_id, status in list(statuses.items()):
            info, config = status.info_dict(), self.configs.get(camera_id)
            held = info.get("held") or {}
            if config is None or config.exposure_mode != "AUTO" or held.get("count", 0) <= counts.get(camera_id, 0):
                continue
            search = info.get("exposure_search") or {}
            if search.get("state") == "failed" and search.get("reason") == "no-value-kept-rate":
                best = max(search.get("trials") or [{}], key=lambda trial: trial.get("measured_fps") or 0)
                # [B7]: the trial with the highest rate
                slow[camera_id] = (best.get("measured_fps"), best.get("value"), self.mode_rate(camera_id) or config.framerate)
            elif status.state == "too_slow":
                slow[camera_id] = (info.get("measured_fps"), held.get("exposure"), self.mode_rate(camera_id) or config.framerate)
        busy = any(status.state in ("starting", "waiting", "adjusting", "checking") for status in list(statuses.values()))
        if (slow or not busy) and self.fall_back_armed is armed:  # an apply request of the user can have replaced it
            self.fall_back_armed = None
            if slow:
                asyncio.run_coroutine_threadsafe(self._fall_back_after_search(configs, slow, request), self._loop)

    async def _fall_back_after_search(self, configs: CameraConfigs, slow: dict, request: int) -> None:
        """On the event loop, as `_end_after_error`; no response carries the result, so the log gets a failure. The check
        of the request count and the flag of `fall_back` come with no wait between them (2.4a item 7)."""
        try:
            if request != self.request_count or self.request_runs:
                logger.warning(f"The fall back of camera group {self.id} to 30 fps does not run: a later request of the "
                               f"user replaced the request at 60 fps, or runs now")
            else:
                await self.fall_back(configs, slow, restart=False)  # it holds no `detect_lock` (7.6 item 17)
        except Exception as error:
            logger.exception(f"The fall back of camera group {self.id} to 30 fps failed: {error!r}")

    async def search_exposure(self, camera_ids: list) -> dict:
        """camera-requests.md 1.5: each camera of `camera_ids` (checked by the manager) searches on its open stream;
        return when each search has ended, within SEARCH_WAIT_LIMIT_S. The response of the endpoint. A camera whose
        process is alive and still `adjusting` at the limit is not marked `failed`: its result comes in the live state."""
        statuses = self.cameras.orchestrator.camera_statuses
        counts = {camera_id: statuses[camera_id].search_count.value for camera_id in camera_ids}
        for camera_id in camera_ids:
            statuses[camera_id].search_requested.value = True
        deadline = time.monotonic() + SEARCH_WAIT_LIMIT_S

        def ended(camera_id):
            status = statuses[camera_id]
            search = status.serialize()["exposure_search"] or {}
            return status.state in FAILED_STATES or (not status.search_requested.value and (
                status.search_count.value == counts[camera_id] or search.get("state") != "running"))

        while self.ipc.running and not all(ended(camera_id) for camera_id in camera_ids):
            for camera_id in camera_ids:
                worker = self.cameras.camera_workers.get(camera_id)
                if worker is not None and worker.worker.exitcode is not None:
                    self._mark_ended(camera_id, worker)
            if time.monotonic() >= deadline:
                self._give_up([camera_id for camera_id in camera_ids if not ended(camera_id)
                               and statuses[camera_id].state != "adjusting"], "streaming", SEARCH_WAIT_LIMIT_S)
                break
            await await_10ms()
        self.adopt_search_results()
        searched = [camera_id for camera_id in camera_ids if statuses[camera_id].search_count.value > counts[camera_id]]
        return dict(
            camera_configs={camera_id: config.model_dump(mode="json") for camera_id, config in self.configs.items()},
            results={camera_id: statuses[camera_id].serialize()["exposure_search"] for camera_id in searched},
            camera_failures=self._failures(camera_ids),
            warnings=[item for camera_id in searched for item in statuses[camera_id].warning_items(
                "camera_warnings") if item["kind"] in SEARCH_WARNINGS])

    def adopt_search_results(self) -> None:
        """Copy the held value of each ended search into `configs`, once for each search (camera-requests.md 1.3b):
        the camera process writes it into its status (`held`), with the search count."""
        for camera_id, status in list(self.cameras.orchestrator.camera_statuses.items()):
            held = status.info_dict().get("held")
            if held and camera_id in self.configs and held["count"] != self._adopted.get(camera_id):
                self._adopted[camera_id] = held.pop("count")
                self.configs[camera_id] = self.configs[camera_id].model_copy(update=held)
                # the camera left the clamped MANUAL value (camera-requests.md 1.5) [NYT6]
                status.replace_warning_items("group_warnings", ("exposure_clamped",), [])

    def to_state(self) -> CameraGroupState:
        self.adopt_search_results()
        # "ended_with_error" stays during a record start, until it succeeds (recorder.md 8.4)
        take = self.group_take
        take_state = "ended_with_error" if take.ended_take is not None else "none" if take.take is None else "recording"
        return CameraGroupState(
            id=self.id,
            configs=self.configs,
            cameras={
                **{camera_id: worker.to_state() for camera_id, worker in list(self.cameras.camera_workers.items())},
                # a camera with no process: carried as failed (11.3), or kept failed after an unselect (8.3)
                **{camera_id: CameraState(pid=-1, name=f"camera {camera_id}", alive=False, status=status.serialize())
                   for camera_id, status in list(self.cameras.orchestrator.camera_statuses.items())
                   if camera_id not in self.cameras.camera_workers},
            },
            alive=self.alive,
            recording_in_progress=take_state == "recording",  # also when each camera died during the take
            take_state=take_state,
            ended_take_summary=take.ended_take_summary if take_state == "ended_with_error" else None,
            ring_generation=self.ring_generation,
        )
