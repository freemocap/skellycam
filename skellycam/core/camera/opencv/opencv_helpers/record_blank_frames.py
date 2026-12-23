import logging

import numpy as np

from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_status import CameraStatus
from skellycam.core.recorders.videos.video_recorder import VideoRecorder
from skellycam.utilities.wait_functions import wait_10ms

logger = logging.getLogger(__name__)


def record_blank_frames_until_stopped(frame_rec_array: np.recarray,
                                      ipc: CameraGroupIPC,
                                      orchestrator: CameraOrchestrator,
                                      self_status: CameraStatus,
                                      video_recorder: VideoRecorder) -> int | None:
    """Keep a lost camera's video as long as the others by recording black frames until the recording stops.

    Every consumer of a recording requires equal frame counts and matching frame numbers. Lifecycle
    timestamps stay 0 here; the group fills them from a camera that did capture the frame.
    Returns the first blank frame number, or None if the recording needed none.
    """
    frame_rec_array.image[:] = 0
    metadata = frame_rec_array.frame_metadata
    metadata.timestamps[0] = np.zeros((), dtype=metadata.timestamps.dtype)
    number = int(metadata.frame_number[0])
    first_recording_frame = orchestrator.first_recording_frame_number.value
    first_blank: int | None = None
    logger.warning(f"Camera {video_recorder.camera_id} was lost at frame {number} mid-recording; "
                   f"recording black frames in its place")
    while ipc.should_continue and not self_status.should_close.value:
        last_recording_frame = orchestrator.last_recording_frame_number.value
        if last_recording_frame != -1:
            target = last_recording_frame - 1
        else:
            target = max(orchestrator.camera_frame_counts.values(), default=number)
        while number < target:
            number += 1
            if number >= first_recording_frame:
                metadata.frame_number[0] = number
                video_recorder.record_frame(frame=frame_rec_array)
                if first_blank is None:
                    first_blank = number
            self_status.frame_count.value = number
        if last_recording_frame != -1:
            break
        wait_10ms()
    return first_blank
