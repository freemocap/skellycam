import logging
import asyncio
import multiprocessing
from multiprocessing.sharedctypes import Synchronized
from dataclasses import dataclass, field

import numpy as np
from fastapi import FastAPI

from skellycam.api.websocket.performance_data import extract_performance_data_from_frames
from skellycam.core.camera.config.camera_config import CameraConfigs, MixedCameraFrameRates, validate_group_frame_rate
from skellycam.core.camera.opencv.opencv_helpers.opencv_apply_config import frame_rate_changed
from skellycam.core.camera_group.camera_group import CameraGroup, await_owned_camera_task
from skellycam.core.camera_group.camera_errors import CameraStateConflict
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes
from skellycam.core.ipc.pubsub.pubsub_topics import FramerateMessage
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.recorders.framerate_tracker import CurrentFramerate
from skellycam.core.recorders.videos.recording_info import RecordingInfo
from skellycam.core.types.type_overloads import (
    CameraGroupIdString,
    CameraIdString,
    FrameNumberInt,
    MultiframeTimestampFloat,
    TopicSubscriptionQueue,
)
from skellycam.core.timestamps.recording_timestamp_stats import RecordingTimestampsStats  # noqa: TC001 - beartype resolves the recording return annotation

logger = logging.getLogger(__name__)


@dataclass
class CameraGroupManager:
    global_kill_flag: Synchronized
    worker_registry: WorkerRegistry
    closing: bool = False
    camera_groups: dict[CameraGroupIdString, CameraGroup] = field(default_factory=dict)
    camera_group_framerate_subscriptions: dict[CameraGroupIdString, TopicSubscriptionQueue] = field(
        default_factory=dict
    )

    async def create_and_start_camera_group(self, camera_configs: CameraConfigs) -> CameraGroup:
        """Create a camera group with the provided configuration settings."""
        validate_group_frame_rate(camera_configs)
        creation = asyncio.create_task(asyncio.to_thread(
            CameraGroup.create,
            camera_configs=camera_configs,
            heartbeat_timestamp=self.worker_registry.heartbeat_timestamp,
            global_kill_flag=self.global_kill_flag,
            worker_registry=self.worker_registry,
        ))
        try:
            camera_group = await asyncio.shield(creation)
        except asyncio.CancelledError:
            # Creation can allocate owned IPC even before child processes start.
            # Retrieve its actual result, register ownership, then clean it up.
            camera_group = await await_owned_camera_task(creation)
            self.camera_groups[camera_group.id] = camera_group
            await await_owned_camera_task(asyncio.create_task(camera_group.close()))
            self.camera_groups.pop(camera_group.id, None)
            raise
        self.camera_groups[camera_group.id] = camera_group
        try:
            self.camera_group_framerate_subscriptions[camera_group.id] = (
                camera_group.ipc.pubsub.get_subscription(TopicTypes.FRAMERATE)
            )
            await self.camera_groups[camera_group.id].start()
        except BaseException as error:
            # Startup failed (e.g. a camera couldn't open) — tear the
            # half-started group down so a retry creates a fresh group instead
            # of finding this one and trying to "update" a group whose workers
            # already exited.
            if isinstance(error, asyncio.CancelledError):
                logger.info(f"Camera group {camera_group.id} startup cancelled, completing cleanup")
            else:
                logger.error(f"Camera group {camera_group.id} failed to start, tearing it down")
            # CameraGroup.close coalesces successful cleanup. Keep a failed
            # cleanup registered for a subsequent close/retry.
            await await_owned_camera_task(asyncio.create_task(camera_group.close()))
            self.camera_groups.pop(camera_group.id, None)
            self.camera_group_framerate_subscriptions.pop(camera_group.id, None)
            raise

        logger.info(
            f"Creating camera group with ID: {camera_group.id} "
            f"and cameras: {camera_group.camera_ids}"
        )
        return camera_group

    async def create_or_update_camera_group(self, camera_configs: CameraConfigs) -> CameraGroup:
        """Create a camera group with the provided configuration settings."""
        validate_group_frame_rate(camera_configs)
        selected_configs = {key: config for key, config in camera_configs.items() if config.use_this_camera}
        if not selected_configs:
            raise ValueError('Select at least one camera; use close_all_camera_groups to disconnect all cameras')
        camera_groups = self._get_configs_by_group(camera_configs)
        if not camera_groups:
            return await self.create_and_start_camera_group(selected_configs)
        if len(camera_groups) > 1:
            raise NotImplementedError("Cannot update multiple camera groups at once (yet).")
        camera_group_id = next(iter(camera_groups))
        camera_group = self.get_camera_group(camera_group_id)
        # Shared-memory shapes and worker membership are fixed at group creation.
        rebuild = set(selected_configs) != set(camera_group.configs) or any(
            config.resolution != camera_group.configs[key].resolution
            or config.color_channels != camera_group.configs[key].color_channels
            or config.pixel_format != camera_group.configs[key].pixel_format
            for key, config in selected_configs.items() if key in camera_group.configs
        )
        if rebuild:
            if camera_group.recording_in_progress:
                raise CameraStateConflict('Stop recording before changing camera membership or image dimensions')
            await camera_group.close()
            self.camera_groups.pop(camera_group_id)
            self.camera_group_framerate_subscriptions.pop(camera_group_id, None)
            return await self.create_and_start_camera_group(selected_configs)
        # Cameras change frame rate in place; a recording's videos declare one frame rate.
        if camera_group.recording_in_progress and any(
            frame_rate_changed(camera_group.configs[key].framerate, config.framerate)
            for key, config in selected_configs.items()
        ):
            raise CameraStateConflict('Stop recording before changing the frame rate')
        try:
            await camera_group.update_camera_settings(requested_configs=selected_configs)
        except MixedCameraFrameRates:
            # A device negotiated a different rate. The group closed its workers.
            self.camera_groups.pop(camera_group_id)
            self.camera_group_framerate_subscriptions.pop(camera_group_id, None)
            raise
        return camera_group

    async def discard_camera_group(self, camera_group_id: CameraGroupIdString) -> None:
        await self.camera_groups[camera_group_id].close()
        self.camera_groups.pop(camera_group_id)
        self.camera_group_framerate_subscriptions.pop(camera_group_id, None)

    def get_camera_group(self, camera_group_id: CameraGroupIdString) -> CameraGroup:
        """Retrieve a camera group by its ID."""
        if camera_group_id not in self.camera_groups:
            raise ValueError(f"Camera group with ID {camera_group_id} does not exist.")
        return self.camera_groups[camera_group_id]

    def _get_configs_by_group(
        self, camera_configs: CameraConfigs
    ) -> dict[CameraGroupIdString, CameraConfigs]:
        configs_by_group: dict[CameraGroupIdString, CameraConfigs] = {}
        for camera_group in self.camera_groups.values():
            configs_by_group[camera_group.id] = {}
            for camera_id, camera_config in camera_configs.items():
                if camera_id in camera_group.camera_ids:
                    configs_by_group[camera_group.id][camera_id] = camera_config
        return configs_by_group

    async def close_all_camera_groups(self) -> None:
        """Close all camera groups."""
        self.closing = True
        try:
            for camera_group_id in list(self.camera_groups):
                await self.camera_groups[camera_group_id].close()
                self.camera_groups.pop(camera_group_id)
                self.camera_group_framerate_subscriptions.pop(camera_group_id, None)
        finally:
            self.closing = False

    async def start_recording_all_groups(self, recording_info: RecordingInfo) -> None:
        """Start recording for all camera groups."""
        for camera_group in self.camera_groups.values():
            await camera_group.start_recording(recording_info=recording_info)
            logger.info(f"Started recording for camera group ID: {camera_group.id}")

    async def stop_recording_all_groups(self) -> list[tuple["RecordingInfo", "RecordingTimestampsStats"]]:
        """Stop recording for all camera groups."""
        results: list[tuple[RecordingInfo, RecordingTimestampsStats]] = []
        for camera_group in self.camera_groups.values():
            results.append(await camera_group.stop_recording())
            logger.info(f"Stopped recording for camera group ID: {camera_group.id}")
        return results

    def get_latest_frontend_payloads(
        self,
        if_newer_than: dict[CameraGroupIdString, int],
        display_image_sizes: dict[CameraIdString, dict[str, float]] | None = None,
    ) -> dict[CameraGroupIdString, tuple[FrameNumberInt, MultiframeTimestampFloat, memoryview]]:
        if self.closing:
            return {}
        fe_payloads: dict[
            CameraGroupIdString, tuple[FrameNumberInt, MultiframeTimestampFloat, memoryview]
        ] = {}
        for camera_group in self.camera_groups.values():
            fe_return = camera_group.get_latest_frontend_payload(
                if_newer_than=if_newer_than.get(camera_group.id, -1),
                display_image_sizes=display_image_sizes,
            )
            if fe_return is None:
                continue
            frame_number, multiframe_timestamp, fe_payload = fe_return
            if fe_payload is None:
                continue
            fe_payloads[camera_group.id] = (frame_number, multiframe_timestamp, fe_payload)
        return fe_payloads

    def get_backend_framerate_updates(self) -> dict[CameraGroupIdString, CurrentFramerate]:
        """Get the latest framerate updates for all camera groups."""
        framerate_updates: dict[CameraGroupIdString, CurrentFramerate] = {}
        for camera_group_id, subscription in self.camera_group_framerate_subscriptions.items():
            if not subscription.empty():
                framerate_update = subscription.get()
                if isinstance(framerate_update, FramerateMessage):
                    framerate_updates[camera_group_id] = framerate_update.current_framerate
                else:
                    raise TypeError(
                        f"Received unexpected data type from framerate subscription: "
                        f"{type(framerate_update)}"
                    )
        return framerate_updates

    def get_latest_performance_data(
        self,
        session_start_perf_ns: int,
    ) -> dict[CameraGroupIdString, dict]:
        """
        Get per-camera frame lifecycle performance data for all camera groups.
        Returns a dict mapping camera_group_id to performance data dicts
        suitable for streaming to the frontend Perspective tables.
        """
        if self.closing:
            return {}
        result: dict[CameraGroupIdString, dict] = {}
        for camera_group in self.camera_groups.values():
            latest_frames = camera_group.get_latest_frames()
            if latest_frames is None:
                continue
            try:
                perf_data = extract_performance_data_from_frames(
                    latest_frames=latest_frames,
                    session_start_perf_ns=session_start_perf_ns,
                )
                result[camera_group.id] = perf_data
            except Exception as e:
                logger.debug(f"Error extracting performance data for group {camera_group.id}: {e}")
        return result

    def pause_all_groups(self, await_paused: bool = True) -> None:
        """Pause all camera groups."""
        for camera_group in self.camera_groups.values():
            camera_group.pause(await_paused=await_paused)
            logger.info(f"Paused camera group ID: {camera_group.id}")

    async def set_paused_all_groups(self, *, paused: bool, await_state_change: bool = True) -> None:
        for camera_group in self.camera_groups.values():
            await camera_group.set_paused(paused=paused, await_state_change=await_state_change)

    async def pause_unpause_all_groups(self, await_state_change: bool = True) -> None:
        """Pause/Unpause all camera groups."""
        for camera_group in self.camera_groups.values():
            await camera_group.pause_unpause(await_state_change=await_state_change)
            logger.info(f"Paused camera group ID: {camera_group.id}")

    def unpause_all_groups(self, await_unpaused: bool = True) -> None:
        """Unpause all camera groups."""
        for camera_group in self.camera_groups.values():
            camera_group.unpause(await_unpaused=await_unpaused)
            logger.info(f"Unpaused camera group ID: {camera_group.id}")

    def find_camera_group_by_camera_ids(
        self, camera_ids: list[CameraIdString]
    ) -> CameraGroup | None:
        """Find a camera group that contains all the specified camera IDs."""
        for camera_group in self.camera_groups.values():
            if all(camera_id in camera_group.camera_ids for camera_id in camera_ids):
                return camera_group
        return None

    def to_state_dict(self) -> dict[CameraGroupIdString, dict]:
        """Convert the CameraGroupManager to a serializable state dictionary."""
        return {
            "camera_groups": {
                cg_id: cg.to_state().model_dump() for cg_id, cg in self.camera_groups.items()
            }
        }


from skellycam.core.camera_group.camera_backend_manager import CameraBackendManager

_CAMERA_GROUP_MANAGER: CameraBackendManager | None = None


async def close_camera_groups() -> None:
    """Close every camera group, finishing recordings, before the worker monitor exits."""
    if _CAMERA_GROUP_MANAGER is not None:
        await _CAMERA_GROUP_MANAGER.close_all_camera_groups()


def get_or_create_camera_group_manager(app: FastAPI) -> CameraBackendManager:
    """Create the singleton CameraGroupManager instance."""
    global _CAMERA_GROUP_MANAGER

    if _CAMERA_GROUP_MANAGER is not None:
        return _CAMERA_GROUP_MANAGER

    _CAMERA_GROUP_MANAGER = CameraBackendManager(
        global_kill_flag=app.state.global_kill_flag,
        worker_registry=app.state.worker_registry,
    )
    return _CAMERA_GROUP_MANAGER
