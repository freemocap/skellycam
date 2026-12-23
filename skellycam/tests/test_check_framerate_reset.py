"""Regression tests for check_framerate_reset target frame duration calculation."""

from unittest.mock import ANY, Mock, patch

import cv2
import pytest
import numpy as np

from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera.opencv import opencv_camera_loop
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_status import CameraStatus
from skellycam.core.types.frame_dtype_factories import create_frame_dtype


def _make_frame_recarray(config: CameraConfig, frame_number: int) -> np.recarray:
    frame = np.zeros(1, dtype=create_frame_dtype(config)).view(np.recarray)
    frame.frame_metadata.frame_number[0] = frame_number
    return frame


def test_check_framerate_reset_respects_configured_low_framerate():
    config = CameraConfig(camera_id="cam0", camera_index=0, framerate=6.0)
    capture = cv2.VideoCapture()
    frame = _make_frame_recarray(config, frame_number=150)

    # 100 ms per frame is well within 2x of 166.67 ms (6 FPS), even though it exceeds 2x of 33.33 ms (30 FPS).
    with (
        patch.object(opencv_camera_loop.time, "perf_counter_ns", return_value=200_000_000),
        patch.object(opencv_camera_loop, "create_cv2_video_capture") as mock_reopen,
    ):
        _, _, outside = opencv_camera_loop.check_framerate_reset(
            config=config,
            cv2_video_capture=capture,
            frame_rec_array=frame,
            number_of_frames_outside_acceptable_range=35,
            previous_tik=100_000_000,
            ipc=Mock(spec=CameraGroupIPC),
            self_status=CameraStatus(),
        )

    assert outside == 0
    mock_reopen.assert_not_called()


@pytest.mark.parametrize("continues", [True, False])
def test_check_framerate_reset_reopens_when_exceeding_configured_framerate_budget(monkeypatch, continues):
    monkeypatch.setattr(opencv_camera_loop, "continues_without_lost_cameras", lambda: continues)
    config = CameraConfig(camera_id="cam0", camera_index=0, framerate=30.0)
    capture = cv2.VideoCapture()
    replacement = cv2.VideoCapture()
    frame = _make_frame_recarray(config, frame_number=150)

    # 100 ms per frame exceeds 2x of 33.33 ms (66.67 ms) for 30 FPS.
    with (
        patch.object(opencv_camera_loop.time, "perf_counter_ns", return_value=200_000_000),
        patch.object(
            opencv_camera_loop,
            "create_cv2_video_capture",
            return_value=(replacement, config),
        ) as mock_reopen,
    ):
        _, new_capture, outside = opencv_camera_loop.check_framerate_reset(
            config=config,
            cv2_video_capture=capture,
            frame_rec_array=frame,
            number_of_frames_outside_acceptable_range=30,
            previous_tik=100_000_000,
            ipc=Mock(spec=CameraGroupIPC),
            self_status=CameraStatus(),
        )

    assert outside == 0
    assert new_capture is replacement
    mock_reopen.assert_called_once_with(config, **({"should_continue": ANY} if continues else {}))
