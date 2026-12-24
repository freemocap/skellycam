import logging

from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera.opencv.opencv_camera_loop import run_opencv_camera_loop
from skellycam.core.camera.opencv.opencv_helpers.setup_opencv_camera_loop import (
    setup_opencv_camera_loop,
    CameraSetupFailedException,
)
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.types.type_overloads import CameraIdString, TopicSubscriptionQueue
from skellycam.core.camera_group.camera_status import CameraStatus  # noqa: TC001 - beartype resolves annotations at runtime
from skellycam.core.ipc.shared_memory.camera_shared_memory_ring_buffer import CameraSharedMemoryRingBuffer  # noqa: TC001 - beartype resolves annotations at runtime

logger = logging.getLogger(__name__)


def opencv_camera_worker_method(
    camera_id: CameraIdString,
    config: CameraConfig,
    ipc: CameraGroupIPC,
    orchestrator: CameraOrchestrator,
    update_camera_settings_subscription: TopicSubscriptionQueue,
    shm_subscription: TopicSubscriptionQueue,
    recording_info_subscription: TopicSubscriptionQueue,
) -> None:

    logger.trace(f"Camera {camera_id} worker started")
    self_status: CameraStatus = orchestrator.camera_statuses[camera_id]
    camera_shm: CameraSharedMemoryRingBuffer | None = None
    cv2_video_capture = None

    try:
        (camera_shm,
         config,
         cv2_video_capture,
         frame_rec_array) = setup_opencv_camera_loop(
            camera_shm=camera_shm,
            config=config,
            ipc=ipc,
            orchestrator=orchestrator,
            self_status=self_status,
            shm_subscription=shm_subscription,
        )

        logger.debug(f"Camera {config.camera_id} frame grab loop starting...")
        run_opencv_camera_loop(
            camera_shm=camera_shm,
            config=config,
            cv2_video_capture=cv2_video_capture,
            frame_rec_array=frame_rec_array,
            ipc=ipc,
            orchestrator=orchestrator,
            self_status=self_status,
            update_camera_settings_subscription=update_camera_settings_subscription,
            recording_info_subscription=recording_info_subscription,
        )

    except CameraSetupFailedException as e:
        # Expected, recoverable startup failure (this camera couldn't open, or a
        # sibling in the same group failed and aborted the group's startup).
        # await_extracted_configs() already reports a clean error to the HTTP
        # caller — exit quietly instead of raising, so the parent's child
        # monitor doesn't mistake this for a crash and kill the whole backend.
        logger.error(f"Camera {camera_id} setup failed: {e}")
    except Exception as e:
        ipc.report_camera_failure(camera_id, config.camera_index, "capture/configuration update", e)
        self_status.signal_error()
        logger.exception(
            f"Exception occurred when running Camera Process for Camera: {camera_id} - {e}"
        )
        ipc.should_continue = False
        raise
    finally:
        logger.debug(f"Releasing camera {camera_id} `cv2.VideoCapture` and shutting down CameraProcess")
        self_status.signal_closing()
        if not self_status.lost.value:
            ipc.should_continue = False
        if cv2_video_capture:
            cv2_video_capture.release()
        if camera_shm:
            logger.trace(f"Closing camera {config.camera_index} shared memory")
            camera_shm.close()  # close, don't unlink - parent will unlink
        self_status.closed.value = True
        logger.debug(f"Camera {config.camera_index} process completed")
