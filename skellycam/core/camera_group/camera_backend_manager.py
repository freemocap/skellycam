"""Keep the application's manager stable while choosing a new group's engine."""
from collections.abc import Awaitable, Callable
from typing import Literal
import asyncio
import logging
import sys
import time
import uuid

from pydantic import BaseModel, Field

from skellycam.core.camera.config.camera_config import max_exposure

from skellycam.core.camera_group.tasks.recommend_exposure import recommend_exposure

from skellycam.core.camera_group.rust_camera_group import RustCameraGroupManager
from skellycam.core.camera_group.camera_errors import CameraConnectionCancelled, CameraStartFailed, CameraStateConflict
from skellycam.core.camera_group.camera_start_failure import describe_start_failure
from skellycam.core.camera_group.lost_camera_policy import STALLED_CAMERA_SECONDS, continues_without_lost_cameras
from skellycam.core.device_detection.detect_cameras_devices import attached_camera_indexes
from skellycam.core.device_detection.macos_runloop import drain_macos_main_run_loop
from datetime import datetime, timezone

CameraBackend = Literal["python", "rust"]
logger = logging.getLogger(__name__)

WATCH_INTERVAL_SECONDS = 0.25
# A camera that is still on USB may only be dropping frames, so it gets STALLED_CAMERA_SECONDS.
UNPLUGGED_CAMERA_SECONDS = 1.5
# A group that fails again this soon after an automatic restart is not restarted another time.
RESTART_COOLDOWN_SECONDS = 30.0


class CameraLoss(BaseModel):
    """What the server did about cameras that disconnected, for the UI to show."""
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    lost_cameras: dict[str, str]
    remaining_camera_ids: list[str]
    recording_continues: bool = False
    saved_recording_path: str | None = None
    recording_error: str | None = None
    restart_error: str | None = None


CameraGroupsChangedCallback = Callable[[], Awaitable[None]]


class CameraBackendInUseError(ValueError):
    """A new engine was requested while the existing engine owns cameras."""


class CameraBackendManager:
    def __init__(self, *, global_kill_flag, worker_registry):
        from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
        self._arguments = dict(global_kill_flag=global_kill_flag, worker_registry=worker_registry)
        self._manager = CameraGroupManager(**self._arguments)
        self.backend: CameraBackend = "python"
        self._configuration_lock = asyncio.Lock()
        self._recording_requested = False
        self._watch_task: asyncio.Task | None = None
        self._restarted_at: float | None = None
        self._unclaimed_recordings: list = []
        self.camera_loss: CameraLoss | None = None
        # Called after a group lost cameras or was replaced, so its users can follow.
        self.on_groups_changed: CameraGroupsChangedCallback | None = None
        self._notifications: set[asyncio.Task] = set()

    async def create_or_update_camera_group(self, camera_configs, backend: CameraBackend = "python"):
        async with self._configuration_lock:
            previous_ids = set(self.camera_groups)
            if continues_without_lost_cameras():
                await self._discard_dead_groups()
            group = await self._create_or_update(camera_configs, backend)
            if not continues_without_lost_cameras():
                return group
            self.camera_loss = None
            self._ensure_watching()
            if previous_ids - set(self.camera_groups):
                self._notify_groups_changed()
            return group

    async def _create_or_update(self, camera_configs, backend):
        if backend != self.backend:
            if self._manager.camera_groups:
                raise CameraBackendInUseError("Close the current cameras before choosing another camera backend")
            from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
            implementation = CameraGroupManager if backend == "python" else RustCameraGroupManager
            self._manager = implementation(**self._arguments)
            self.backend = backend
        selected = {key for key, config in camera_configs.items()
                    if config.exposure_mode == "RECOMMEND" and config.use_this_camera}
        configs = {key: config.model_copy(deep=True) for key, config in camera_configs.items()}
        for key in selected:
            # Preserve the existing Linux device-auto policy: log2 exposure
            # candidates are not V4L2 absolute exposure units.
            configs[key].exposure_mode = "AUTO" if sys.platform == "linux" else "MANUAL"
        for key, config in configs.items():
            if config.use_this_camera and config.exposure_mode == "MANUAL" and config.exposure > max_exposure():
                logger.warning("Camera %s: limiting requested manual exposure %s to %s",
                               key, config.exposure, max_exposure())
                config.exposure = max_exposure()
        started = datetime.now(timezone.utc)
        try:
            group = await self._manager.create_or_update_camera_group(configs)
        except (CameraConnectionCancelled, CameraStartFailed):
            raise
        except (RuntimeError, TimeoutError) as error:
            # Both backends fail here: say what was requested, what happened, why, and what to try.
            drain_macos_main_run_loop()
            explanation = await asyncio.to_thread(describe_start_failure, error, configs, started)
            raise CameraStartFailed(explanation) from error
        # A camera whose exposure cannot be set reports automatic exposure; trying values on it is pointless.
        if sys.platform == "darwin":
            selected = {key for key in selected
                        if key in group.configs and group.configs[key].exposure_mode == "MANUAL"}
        if selected and sys.platform != "linux":
            await recommend_exposure(group, selected)
        return group

    @property
    def camera_groups(self):
        return self._manager.camera_groups

    @property
    def closing(self):
        return self._manager.closing

    def get_camera_group(self, camera_group_id):
        return self._manager.get_camera_group(camera_group_id)

    async def close_all_camera_groups(self):
        async with self._configuration_lock:
            await self._manager.close_all_camera_groups()
            self._recording_requested = False
            self._unclaimed_recordings = []
            self.camera_loss = None

    async def start_recording_all_groups(self, recording_info):
        async with self._configuration_lock:
            if self._recording_requested:
                raise CameraStateConflict('Recording is already running or starting')
            if not self.camera_groups:
                raise CameraStateConflict('No open cameras to record')
            # Reserve before awaiting: worker recording flags can lag the request.
            # A failed start must be stopped/closed before another can overwrite it.
            self._recording_requested = True
            self._unclaimed_recordings = []
            await self._manager.start_recording_all_groups(recording_info)

    async def stop_recording_all_groups(self):
        async with self._configuration_lock:
            if not self._recording_requested:
                if self._unclaimed_recordings:
                    # Losing every camera already ended and saved this recording.
                    results, self._unclaimed_recordings = self._unclaimed_recordings, []
                    return results
                raise CameraStateConflict('No recording is running')
            result = await self._manager.stop_recording_all_groups()
            self._recording_requested = False
            return result

    def get_latest_frontend_payloads(self, if_newer_than, display_image_sizes=None):
        return self._manager.get_latest_frontend_payloads(if_newer_than, display_image_sizes)

    def get_backend_framerate_updates(self):
        return self._manager.get_backend_framerate_updates()

    def get_latest_performance_data(self, session_start_perf_ns):
        return self._manager.get_latest_performance_data(session_start_perf_ns)

    def pause_all_groups(self, await_paused=True):
        self._manager.pause_all_groups(await_paused)

    def unpause_all_groups(self, await_unpaused=True):
        self._manager.unpause_all_groups(await_unpaused)

    async def set_paused_all_groups(self, *, paused: bool, await_state_change: bool = True) -> None:
        await self._manager.set_paused_all_groups(paused=paused, await_state_change=await_state_change)

    async def pause_unpause_all_groups(self, await_state_change=True):
        await self._manager.pause_unpause_all_groups(await_state_change)

    def find_camera_group_by_camera_ids(self, camera_ids):
        return self._manager.find_camera_group_by_camera_ids(camera_ids)

    def to_state_dict(self):
        state = self._manager.to_state_dict()
        for group in state["camera_groups"].values():
            group["backend"] = self.backend
        state["camera_loss"] = None if self.camera_loss is None else self.camera_loss.model_dump()
        return state

    # ── Losing cameras ──────────────────────────────────────────────────

    def _ensure_watching(self):
        if self._watch_task is None or self._watch_task.done():
            self._watch_task = asyncio.create_task(self._watch_cameras(), name="CameraWatch")

    async def _watch_cameras(self):
        while self.camera_groups:
            await asyncio.sleep(WATCH_INTERVAL_SECONDS)
            if self._arguments["global_kill_flag"].value or self.closing:
                continue
            try:
                for group in list(self.camera_groups.values()):
                    await self._mark_lost_cameras(group)
                # Marking must go on while a recording stop holds the lock and waits for a stalled camera.
                if not self._configuration_lock.locked():
                    await self._handle_lost_cameras()
            except Exception:
                logger.exception("Could not recover from a lost camera")

    async def _mark_lost_cameras(self, group):
        stalls = {key: seconds for key, seconds in group.camera_stalls.items() if seconds > UNPLUGGED_CAMERA_SECONDS}
        if not stalls:
            if self.backend == "rust" and group.seconds_without_frames > STALLED_CAMERA_SECONDS:
                logger.warning(f"Camera group {group.id} delivers no frames although it waits for no camera")
                group.mark_stalled()
            return
        drain_macos_main_run_loop()
        attached = await asyncio.to_thread(attached_camera_indexes)
        for camera_id, seconds in stalls.items():
            if camera_id not in attached or seconds > STALLED_CAMERA_SECONDS:
                reason = "unplugged" if camera_id not in attached else f"no frame for {seconds:.0f} seconds"
                logger.warning(f"Camera {camera_id} is lost ({reason})")
                group.mark_camera_lost(camera_id)

    async def _handle_lost_cameras(self):
        async with self._configuration_lock:
            for group in list(self.camera_groups.values()):
                if group.has_unretired_lost_cameras or not group.alive:
                    self.camera_loss = await self._recover_group(group)
                    self._notify_groups_changed()

    def _notify_groups_changed(self):
        # A task, so a slow or failing user neither holds the configuration lock nor delays the watch.
        async def notify():
            try:
                await self.on_groups_changed()
            except Exception:
                logger.exception("Could not follow a camera group change")

        if self.on_groups_changed is not None:
            task = asyncio.create_task(notify(), name="CameraGroupsChanged")
            self._notifications.add(task)
            task.add_done_callback(self._notifications.discard)

    async def _recover_group(self, group) -> CameraLoss:
        lost = group.retire_lost_cameras()
        loss = CameraLoss(
            lost_cameras={camera_id: config.camera_name for camera_id, config in lost.items()},
            remaining_camera_ids=list(group.configs) if group.alive else [],
            recording_continues=self._recording_requested and group.alive,
        )
        if group.alive:
            logger.warning(f"Lost cameras {list(lost)}; continuing with {loss.remaining_camera_ids}")
            return loss
        survivors = dict(group.configs)
        loss.saved_recording_path, loss.recording_error = await self._end_recording(group)
        await self._manager.discard_camera_group(group.id)
        if survivors and (lost or not self._recently_restarted):
            self._restarted_at = time.monotonic()
            try:
                drain_macos_main_run_loop()
                # Removing a camera renumbers the ones after it.
                indexes = await asyncio.to_thread(attached_camera_indexes)
                present = {key: config.model_copy(update={"camera_index": indexes[key]})
                           for key, config in survivors.items() if key in indexes}
                loss.lost_cameras |= {key: config.camera_name for key, config in survivors.items()
                                      if key not in indexes}
                if not present:
                    return loss
                restarted = await self._manager.create_and_start_camera_group(present)
                loss.remaining_camera_ids = list(restarted.configs)
            except Exception as error:
                logger.exception(f"Could not restart the remaining cameras {list(survivors)}")
                loss.restart_error = str(error)
        elif survivors:
            loss.restart_error = "The cameras stopped unexpectedly"
        return loss

    @property
    def _recently_restarted(self) -> bool:
        return self._restarted_at is not None and time.monotonic() - self._restarted_at < RESTART_COOLDOWN_SECONDS

    async def _discard_dead_groups(self):
        """A camera session that already ended must never block or fail the next request."""
        for group in list(self.camera_groups.values()):
            if not group.alive:
                logger.warning(f"Clearing camera group {group.id}, which is no longer running")
                await self._end_recording(group)
                await self._manager.discard_camera_group(group.id)

    async def _end_recording(self, group) -> tuple[str | None, str | None]:
        """Save what a finished group recorded. Returns the recording's path, or why it could not be saved."""
        if not self._recording_requested:
            return None, None
        self._recording_requested = False
        try:
            info, stats = await group.stop_recording()
        except Exception as error:
            logger.exception("Could not finish the recording of a camera group that is no longer running")
            return None, str(error)
        self._unclaimed_recordings.append((info, stats))
        return info.full_recording_path, None
