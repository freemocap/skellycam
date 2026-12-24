import logging
import asyncio
from collections.abc import Callable
import multiprocessing
import time
from queue import Empty
from multiprocessing.sharedctypes import Synchronized
from dataclasses import dataclass, field

import numpy as np
from pydantic import BaseModel, ConfigDict

from skellycam.core.camera.camera_manager import CameraManager
from skellycam.core.camera.camera_worker import CameraState
from skellycam.core.camera.config.camera_config import CameraConfigs, CameraConfig, MixedCameraFrameRates, validate_camera_configs, validate_group_frame_rate
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_errors import CameraConfigurationError
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes
from skellycam.core.ipc.pubsub.pubsub_topics import (
    DeviceExtractedConfigMessage,
    UpdateCamerasSettingsMessage,
    RecordingInfoMessage,
    RecordingFinishedMessage,
)
from skellycam.core.ipc.shared_memory.camera_group_shared_memory import CameraGroupSharedMemory
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.recorders.recording_finalizer import RecordingFinalizer
from skellycam.core.recorders.lost_camera_recording import fill_blank_frame_timestamps, set_aside_unusable_video
from skellycam.core.recorders.audio.audio_recorder import AudioRecorder
from skellycam.core.recorders.videos.recording_info import RecordingInfo
from skellycam.core.timestamps.recording_timestamp_stats import RecordingTimestampsStats
from skellycam.core.types.frontend_payload_bytearray import create_frontend_payload
from skellycam.core.types.type_overloads import (
    CameraIdString,
    CameraGroupIdString,
    FrameNumberInt,
    MultiframeTimestampFloat,
)
from skellycam.utilities.wait_functions import await_100ms, await_10ms
from skellycam.core.camera_group.camera_status import CameraStatus

logger = logging.getLogger(__name__)


async def await_owned_camera_task(task: asyncio.Task):
    """Drain owned work through cancellation before its resources are released."""
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            continue
    return task.result()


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
    recording_in_progress: bool
    paused: bool


# A lost camera's worker can hang inside the driver; the other cameras' recording must not wait for it forever.
LOST_CAMERA_SAVE_SECONDS = 30.0


@dataclass
class CameraGroup:
    ipc: CameraGroupIPC
    configs: CameraConfigs
    cameras: CameraManager
    shm: CameraGroupSharedMemory | None = None
    started: bool = False
    # Camera workers write their own frames into shared memory; no separate transport can fail.
    transport_error: str | None = None
    _audio_recorder: AudioRecorder | None = None
    _recording_configs: CameraConfigs | None = field(default=None, init=False, repr=False)
    _close_task: asyncio.Task | None = field(default=None, init=False, repr=False)

    @property
    def id(self) -> CameraGroupIdString:
        return self.ipc.group_id

    @property
    def alive(self) -> bool:
        return (
            self.ipc.should_continue
            and bool(self.cameras.camera_workers)
            and bool(self.cameras.orchestrator.active_statuses)
            and all(
                status.connected.value and not status.closed.value
                and not status.closing.value and not status.error.value
                for status in self.cameras.orchestrator.active_statuses.values()
            )
            and all(worker.is_alive() for camera_id, worker in self.cameras.camera_workers.items()
                    if camera_id in self.cameras.orchestrator.active_statuses)
        )

    @classmethod
    def create(
        cls,
        *,
        camera_configs: CameraConfigs,
        heartbeat_timestamp: Synchronized,
        global_kill_flag: Synchronized,
        worker_registry: WorkerRegistry,
    ) -> "CameraGroup":
        try:
            validate_camera_configs(camera_configs)
            validate_group_frame_rate(camera_configs)
            ipc = CameraGroupIPC.create(
                global_kill_flag=global_kill_flag,
                heartbeat_timestamp=heartbeat_timestamp,
            )

            cameras = CameraManager.create(
                ipc=ipc,
                worker_registry=worker_registry,
                camera_configs=camera_configs,
            )
        except Exception as e:
            logger.error(f"Error creating camera group: {type(e).__name__} - {e}")
            global_kill_flag.value = True
            raise

        return cls(
            ipc=ipc,
            cameras=cameras,
            configs=camera_configs,
        )

    async def start(self) -> CameraConfigs:
        operation = asyncio.create_task(self._start())
        try:
            return await asyncio.shield(operation)
        except asyncio.CancelledError as cancelled:
            # A worker.start()/allocation call may still be executing. Signal
            # owned children, then drain it before joining/unmapping resources.
            self.ipc.should_continue = False
            try:
                await await_owned_camera_task(operation)
            except Exception:
                logger.debug("Camera startup ended while cancellation was pending", exc_info=True)
            try:
                await await_owned_camera_task(asyncio.create_task(self.close()))
            except Exception as cleanup_error:
                raise BaseExceptionGroup("Camera startup cancellation cleanup failed", [cancelled, cleanup_error])
            raise
        except Exception:
            await await_owned_camera_task(asyncio.create_task(self.close()))
            raise

    async def _start(self) -> CameraConfigs:
        if not self.ipc.should_continue:
            raise CameraConfigurationError("Camera group stopped before starting camera workers")
        self.started = True
        logger.info(f"Starting camera group ID: {self.id} with cameras: {list(self.configs.keys())}")
        await asyncio.to_thread(self.cameras.start)
        if not self.ipc.should_continue:
            raise CameraConfigurationError("Camera group stopped while starting camera workers")
        logger.debug("Awaiting extracted configs so we can create shared memory...")
        extracted_configs: CameraConfigs = await await_extracted_configs(
            ipc=self.ipc, requested_configs=self.configs
        )
        validate_group_frame_rate(extracted_configs)
        if not self.ipc.should_continue:
            raise CameraConfigurationError("Camera group stopped before allocating shared memory")
        self.shm = await asyncio.to_thread(
            CameraGroupSharedMemory.create,
            camera_configs=extracted_configs,
            timebase_mapping=self.ipc.timebase_mapping,
            read_only=True,
        )
        if not self.ipc.should_continue:
            raise CameraConfigurationError("Camera group stopped while allocating shared memory")
        await asyncio.to_thread(self.ipc.publish_shm_message, shm_dto=self.shm.to_dto())
        self.configs = extracted_configs
        return extracted_configs

    @property
    def camera_ids(self) -> list[CameraIdString]:
        return list(self.configs.keys())

    @property
    def recording_in_progress(self) -> bool:
        return any(status.recording_in_progress.value for status in self.cameras.orchestrator.camera_statuses.values())

    @property
    def camera_stalls(self) -> dict[CameraIdString, float]:
        """Seconds each capturing camera has been waiting for its current frame."""
        now = time.perf_counter()
        stalls = {}
        for camera_id, status in self.cameras.orchestrator.active_statuses.items():
            reading_since = status.reading_since.value
            if reading_since > 0:
                stalls[camera_id] = now - reading_since
        return stalls

    def mark_camera_lost(self, camera_id: CameraIdString) -> None:
        """Stop waiting for this camera; the others continue at once, and its worker winds down on its own."""
        self.cameras.orchestrator.camera_statuses[camera_id].lost.value = True

    @property
    def has_unretired_lost_cameras(self) -> bool:
        return any(camera_id in self.configs for camera_id in self.cameras.orchestrator.lost_camera_ids)

    def retire_lost_cameras(self) -> CameraConfigs:
        """Remove lost cameras from the group's membership and return their last configurations."""
        lost = {camera_id: self.configs[camera_id] for camera_id in self.cameras.orchestrator.lost_camera_ids
                if camera_id in self.configs}
        self.configs = {camera_id: config for camera_id, config in self.configs.items() if camera_id not in lost}
        if self.shm is not None:
            for camera_id in lost:
                self.shm.retire_camera(camera_id)
        return lost

    def get_latest_frames(self) -> dict[CameraIdString, np.recarray] | None:
        if self.shm is None or not self.shm.valid:
            return None
        latest_frames = self.shm.get_latest_multiframe()
        if not latest_frames:
            return None
        return latest_frames

    def get_latest_frontend_payload(
        self,
        if_newer_than: int,
        display_image_sizes: dict[CameraIdString, dict[str, float]] | None = None,
    ) -> tuple[FrameNumberInt, MultiframeTimestampFloat, memoryview] | None:
        if not self.cameras.all_ready:
            return None
        if self.shm is None or not self.shm.valid or self.shm.latest_multiframe_number <= if_newer_than:
            return None
        latest_frames = self.get_latest_frames()
        if not latest_frames:
            return None
        if int(next(iter(latest_frames.values())).frame_metadata.frame_number[0]) <= if_newer_than:
            return None
        return create_frontend_payload(
            latest_frames=latest_frames,
            display_image_sizes=display_image_sizes,
        )

    def get_frontend_payload_by_frame_number(
        self,
        frame_number: FrameNumberInt,
        display_image_sizes: dict[CameraIdString, dict[str, float]] | None = None,
    ) -> tuple[memoryview, MultiframeTimestampFloat] | None:
        if not self.cameras.all_ready:
            return None
        if frame_number > self.shm.latest_multiframe_number:
            return None
        latest_frames = self.shm.get_images_by_frame_number(frame_number=frame_number)
        if not latest_frames:
            return None
        frame_number_out, mf_timestamp, frames_bytearray = create_frontend_payload(
            latest_frames=latest_frames,
            display_image_sizes=display_image_sizes,
        )
        if frame_number_out != frame_number:
            logger.warning(f"Requested frame number {frame_number} but got {frame_number_out}")
        return frames_bytearray, float(mf_timestamp)

    async def set_paused(self, *, paused: bool, await_state_change: bool = True) -> None:
        if paused:
            await self.cameras.pause(await_paused=await_state_change)
        else:
            await self.cameras.unpause(await_unpaused=await_state_change)

    async def pause_unpause(self, await_state_change: bool = True) -> None:
        await self.cameras.pause_unpause(await_state_change)

    async def update_camera_settings(self, requested_configs: CameraConfigs) -> CameraConfigs:
        """Update camera settings and await the extracted configurations."""
        validate_group_frame_rate(requested_configs)
        self.ipc.pubsub.topics[TopicTypes.UPDATE_CAMERA_SETTINGS].publish(
            UpdateCamerasSettingsMessage(requested_configs=requested_configs)
        )
        updated_configs = await await_extracted_configs(
            ipc=self.ipc, requested_configs=requested_configs,
            lost_camera_ids=lambda: self.cameras.orchestrator.lost_camera_ids,
        )
        try:
            validate_group_frame_rate(updated_configs)
        except MixedCameraFrameRates:
            await self.close()
            raise
        self.configs = updated_configs
        logger.info(f"Updated camera configs - {list(requested_configs.keys())}")
        return self.configs

    async def start_recording(self, recording_info: RecordingInfo) -> None:
        """Start recording for the camera group."""
        await self.cameras.pause(await_paused=True)
        self._recording_configs = {camera_id: self.configs[camera_id]
                                   for camera_id in self.cameras.orchestrator.active_statuses}
        logger.info("Publishing recording info message...")
        frame_count = max(
            status.frame_count.value
            for status in self.cameras.orchestrator.camera_statuses.values()
        )
        self.cameras.orchestrator.last_recording_frame_number.value = -1
        self.cameras.orchestrator.first_recording_frame_number.value = frame_count + 3
        self.ipc.pubsub.topics[TopicTypes.RECORDING_INFO].publish(
            RecordingInfoMessage(recording_info=recording_info)
        )

        # Start audio recording if a microphone is selected
        if recording_info.mic_device_index >= 0:
            self._audio_recorder = AudioRecorder(
                audio_file_path=recording_info.audio_file_path,
                mic_device_index=recording_info.mic_device_index,
                timebase_mapping=self.ipc.timebase_mapping,
            )
            self._audio_recorder.start()
            logger.info(f"Audio recording started (mic device {recording_info.mic_device_index})")

        await await_10ms()
        await self.cameras.unpause(await_unpaused=True)
        logger.info("Camera group unpaused - Recording successfully started.")
        logger.info(
            f"Started recording for camera group ID: {self.id} "
            f"with recording name: {recording_info.recording_name}"
        )

    async def stop_recording(self) -> tuple[RecordingInfo, RecordingTimestampsStats]:
        """Stop recording for the camera group."""
        logger.debug("Stopping recording for all cameras in orchestrator...")
        cameras_remain = bool(self.cameras.orchestrator.active_statuses)
        if cameras_remain:
            await self.cameras.pause(await_paused=True)

        # Stop audio before finalizing video
        if self._audio_recorder is not None:
            self._audio_recorder.stop()
            logger.info("Audio recording stopped.")
            self._audio_recorder = None

        frame_count = max(
            status.frame_count.value
            for status in self.cameras.orchestrator.camera_statuses.values()
        )
        self.cameras.orchestrator.first_recording_frame_number.value = -1
        if cameras_remain:
            self.cameras.orchestrator.last_recording_frame_number.value = frame_count + 3
            await self.cameras.unpause(await_unpaused=True)
        else:
            # Every camera was lost: the recording ends with the last frame any of them captured.
            self.cameras.orchestrator.last_recording_frame_number.value = frame_count + 1
        recording_configs = {camera_id: self.configs.get(camera_id, config)
                             for camera_id, config in (self._recording_configs or self.configs).items()}
        recording_info, timestamp_stats = await finalize_recording(
            ipc=self.ipc, cameras=self.cameras, camera_configs=recording_configs)
        self._recording_configs = None
        logger.info(
            f"Stopped recording for camera group ID: {self.id} "
            f"with recording name: {recording_info.recording_name}"
        )
        return recording_info, timestamp_stats

    async def close(self) -> None:
        # Concurrent close callers share the same owned cleanup; a failed close
        # remains retryable rather than discarding the still-owned resources.
        if self._close_task is None or (self._close_task.done() and self._close_task.exception() is not None):
            self._close_task = asyncio.create_task(self._close())
        try:
            await asyncio.shield(self._close_task)
        except asyncio.CancelledError:
            await await_owned_camera_task(self._close_task)
            raise

    async def _close(self) -> None:
        logger.debug("Closing camera group")

        if any(
            status.recording_in_progress.value
            for status in self.cameras.orchestrator.camera_statuses.values()
        ):
            logger.info("Recording in progress — stopping recording before closing cameras")
            try:
                await self.stop_recording()
            except Exception as e:
                logger.error(f"Error stopping recording during close: {type(e).__name__} - {e}")

        # Stop audio if still running (e.g. error during stop_recording)
        if self._audio_recorder is not None:
            try:
                await asyncio.to_thread(self._audio_recorder.stop)
            except Exception as e:
                logger.error(f"Error stopping audio during close: {type(e).__name__} - {e}")
            self._audio_recorder = None

        self.ipc.should_continue = False
        await asyncio.to_thread(self.cameras.close)

        if self.shm is not None:
            try:
                await asyncio.to_thread(self.shm.unlink_and_close)
            except Exception as e:
                logger.error(f"Error closing shared memory: {type(e).__name__} - {e}")
                raise
            logger.success("Shared memory closed and unlinked if applicable.")

        self.started = False
        logger.success("Camera group closed successfully.")

    def to_state(self) -> CameraGroupState:
        orchestrator = self.cameras.orchestrator
        return CameraGroupState(
            id=self.id,
            configs=self.configs,
            cameras={
                camera_id: worker.to_state()
                for camera_id, worker in self.cameras.camera_workers.items()
                if camera_id in self.configs
            },
            alive=self.alive,
            recording_in_progress=self.recording_in_progress,
            paused=orchestrator.any_cameras_paused,
        )


async def await_extracted_configs(
    ipc: CameraGroupIPC,
    requested_configs: CameraConfigs,
    timeout_seconds: float = 30.0,
    lost_camera_ids: Callable[[], list[CameraIdString]] = list,
) -> CameraConfigs:
    updated_configs: CameraConfigs = {}
    deadline = time.monotonic() + timeout_seconds
    while True:
        lost = lost_camera_ids()
        missing = [camera_id for camera_id in requested_configs
                   if camera_id not in updated_configs and camera_id not in lost]
        if not ipc.should_continue:
            detail = ipc.failure_message or "Camera group stopped before configuration completed"
            raise CameraConfigurationError(f"{detail}. Missing configurations: {missing}")
        if not missing:
            break
        if time.monotonic() >= deadline:
            ipc.should_continue = False
            raise CameraConfigurationError(
                f"Timed out after {timeout_seconds:g}s waiting for camera configurations: {missing}"
            )
        try:
            extracted_config_message = ipc.extracted_config_subscription.get_nowait()
        except Empty:
            await await_100ms()
        else:
            if not isinstance(extracted_config_message, DeviceExtractedConfigMessage):
                raise RuntimeError(
                    f"Received unexpected message type: {type(extracted_config_message)}"
                )
            config = extracted_config_message.extracted_config
            if not isinstance(config, CameraConfig):
                raise CameraConfigurationError(f"Camera worker returned an invalid configuration: {type(config)}")
            if config.camera_id not in requested_configs:
                raise CameraConfigurationError(f"Received configuration for unexpected camera {config.camera_id}")
            updated_configs[config.camera_id] = config

    validate_camera_configs(updated_configs)

    return updated_configs


async def finalize_recording(
    ipc: CameraGroupIPC,
    cameras: CameraManager,
    camera_configs: CameraConfigs,
) -> tuple[RecordingInfo, RecordingTimestampsStats]:
    messages = await await_recording_finished_messages(ipc=ipc, cameras=cameras, camera_ids=list(camera_configs))
    if not messages:
        raise RuntimeError("No camera saved any frames for this recording.")
    recording_info = next(iter(messages.values())).recording_info
    for message in messages.values():
        if message.recording_info != recording_info:
            raise RuntimeError(
                f"Received multiple recording info messages with different recording names: "
                f"{recording_info.recording_name} and {message.recording_info.recording_name}"
            )
    for camera_id, config in camera_configs.items():
        if camera_id not in messages:
            set_aside_unusable_video(recording_info=recording_info, config=config)

    recording_finalizer = RecordingFinalizer.create(
        recording_info=recording_info,
        camera_configs={camera_id: config for camera_id, config in camera_configs.items() if camera_id in messages},
        frame_metadatas_by_camera=fill_blank_frame_timestamps(messages),
        first_blank_frame_by_camera={
            camera_id: message.first_blank_frame_number for camera_id, message in messages.items()
            if message.first_blank_frame_number is not None
        },
    )
    timestamp_stats = await recording_finalizer.finalize_recording()
    return recording_info, timestamp_stats


async def await_recording_finished_messages(
    ipc: CameraGroupIPC,
    cameras: CameraManager,
    camera_ids: list[CameraIdString],
) -> dict[CameraIdString, RecordingFinishedMessage]:
    """Collect each camera's saved recording. Only a lost camera that ended or hangs may be missing."""
    messages: dict[CameraIdString, RecordingFinishedMessage] = {}
    deadline = time.monotonic() + LOST_CAMERA_SAVE_SECONDS
    subscription = ipc.recording_finished_subscription
    while ipc.should_continue:
        pending = [camera_id for camera_id in camera_ids if camera_id not in messages]
        if not pending:
            return messages
        lost = cameras.orchestrator.lost_camera_ids
        # Checked before the queue: an ended worker has already flushed its message.
        only_ended_workers = all(
            camera_id in lost and (not cameras.camera_workers[camera_id].is_alive() or time.monotonic() > deadline)
            for camera_id in pending)
        try:
            message = subscription.get(timeout=0.5) if only_ended_workers else subscription.get_nowait()
        except Empty:
            if only_ended_workers:
                logger.warning(f"Lost cameras saved nothing for this recording: {pending}")
                return messages
            await await_100ms()
            continue
        if not isinstance(message, RecordingFinishedMessage):
            raise RuntimeError(f"Received unexpected message type: {type(message)}")
        if message.camera_id in messages:
            raise RuntimeError(f"Received multiple recording finished messages for camera {message.camera_id}.")
        logger.debug(f"Received recording finished message for camera {message.camera_id}.")
        messages[message.camera_id] = message
    raise RuntimeError("Not all cameras finished recording successfully.")
