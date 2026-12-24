"""Complete a recording in which a camera was lost partway through."""
import logging
from pathlib import Path

import numpy as np

from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.ipc.pubsub.pubsub_topics import RecordingFinishedMessage
from skellycam.core.recorders.videos.recording_info import RecordingInfo
from skellycam.core.types.type_overloads import CameraIdString

logger = logging.getLogger(__name__)

UNUSABLE_VIDEOS_FOLDER_NAME = "unusable_videos"


def fill_blank_frame_timestamps(
        messages: dict[CameraIdString, RecordingFinishedMessage],
) -> dict[CameraIdString, list[np.recarray]]:
    """Give a lost camera's black frames the timestamps of a camera that captured the same frame."""
    captured_times: dict[int, np.ndarray] = {}
    for message in messages.values():
        for metadata in message.frame_metadatas:
            number = int(metadata.frame_number[0])
            if message.first_blank_frame_number is None or number < message.first_blank_frame_number:
                captured_times.setdefault(number, metadata.timestamps[0])
    for message in messages.values():
        if message.first_blank_frame_number is None:
            continue
        for metadata in message.frame_metadatas:
            number = int(metadata.frame_number[0])
            if number >= message.first_blank_frame_number:
                metadata.timestamps[0] = captured_times[number]
    return {camera_id: message.frame_metadatas for camera_id, message in messages.items()}


def set_aside_unusable_video(recording_info: RecordingInfo, config: CameraConfig) -> None:
    """Move a video its camera never finished out of the folder that processing reads."""
    video = Path(recording_info.video_file_path_from_camera_config(config=config))
    if not video.is_file():
        return
    folder = Path(recording_info.full_recording_path) / UNUSABLE_VIDEOS_FOLDER_NAME
    folder.mkdir(exist_ok=True)
    video.rename(folder / video.name)
    logger.warning(f"Camera {config.camera_id} did not finish its video; moved it to {folder}")
