"""Opt-in regression for state polling during native camera lifecycle calls."""
import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest


@pytest.mark.skipif(
    "SKELLYCAM_TEST_NATIVE_CAMERA_INDEX" not in os.environ,
    reason="Requires an explicitly selected, available physical camera",
)
def test_polling_during_native_group_creation_and_closure():
    import _skellycam_rust

    manager = _skellycam_rust.CameraGroupManager()
    configs = {"polling-test": {
        "camera_index": int(os.environ["SKELLYCAM_TEST_NATIVE_CAMERA_INDEX"]),
        "width": 640, "height": 480, "framerate": 30.0,
    }}

    def await_with_polling(future):
        deadline = time.monotonic() + 30
        polls = 0
        while not future.done():
            assert time.monotonic() < deadline, "Native lifecycle call timed out"
            manager.to_state_dict()
            manager.get_latest_frame_payloads()
            manager.list_groups()
            polls += 1
            time.sleep(0.001)
        return future.result(), polls

    with ThreadPoolExecutor(max_workers=1) as executor:
        try:
            group_id, creation_polls = await_with_polling(
                executor.submit(manager.create_or_update_group, configs)
            )
            assert creation_polls > 0
            deadline = time.monotonic() + 10
            while not manager.get_latest_frame_payloads():
                assert time.monotonic() < deadline, "Camera did not deliver a frame"
                time.sleep(0.01)
            _, closure_polls = await_with_polling(
                executor.submit(manager.close_group, group_id)
            )
            assert closure_polls > 0
            assert manager.list_groups() == []
        finally:
            # Wait for outstanding work before final cleanup on a test failure.
            executor.shutdown(wait=True)
            manager.close_all_groups()


@pytest.mark.skipif(
    "SKELLYCAM_TEST_MJPEG_720P_CAMERA_INDEX" not in os.environ,
    reason="Requires a selected camera with a 1280x720 MJPEG mode at 30 fps",
)
def test_native_preview_continues_across_720p_mjpeg_frames():
    import _skellycam_rust

    manager = _skellycam_rust.CameraGroupManager()
    config = {"camera_index": int(os.environ["SKELLYCAM_TEST_MJPEG_720P_CAMERA_INDEX"]),
              "width": 1280, "height": 720, "framerate": 30.0, "exposure": -6}
    try:
        group = manager.create_or_update_group({"preview-test": config})
        deadline = time.monotonic() + 15
        previous = -1
        for _ in range(90):
            while True:
                assert time.monotonic() < deadline, "Timed out waiting for native preview frames"
                frames = manager.get_latest_frame_payloads(if_newer_than=previous)
                if group in frames:
                    break
                time.sleep(0.005)
            number, _, payload = frames[group]
            assert number > previous
            assert memoryview(payload).nbytes > 0
            previous = number
    finally:
        manager.close_all_groups()
