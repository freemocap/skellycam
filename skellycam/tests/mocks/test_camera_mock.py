import time
import cv2
import pytest
import numpy as np

from skellycam.tests.mocks.camera_mock import MockVideoCapture

class TestMockVideoCapture:
    def test_initialization(self):
        """Verify mock initializes with defaults and is opened."""
        cap = MockVideoCapture()
        assert cap.isOpened()
        assert cap.get(cv2.CAP_PROP_FPS) == 30.0
        assert cap.get(cv2.CAP_PROP_FRAME_WIDTH) == 640.0
        assert cap.get(cv2.CAP_PROP_FRAME_HEIGHT) == 480.0
        cap.release()
        assert not cap.isOpened()

    @pytest.mark.alone  # Q1620: a bound of 0.25 s of real time
    def test_blocking_behavior(self):
        """Verify the read() method blocks to maintain FPS."""
        # Using a higher FPS for faster test, but low enough to notice blocking
        fps = 60.0
        cap = MockVideoCapture()
        cap.set(cv2.CAP_PROP_FPS, fps)
        
        num_frames = 10
        start_time = time.time()
        for _ in range(num_frames):
            ret, frame = cap.read()
            assert ret
            assert frame is not None
        end_time = time.time()
        
        elapsed = end_time - start_time
        expected_duration = num_frames / fps
        
        # Allow some small overhead, but it should be at least the expected duration
        assert elapsed >= expected_duration * 0.95 
        # Also shouldn't take too much longer (e.g., 20% overhead max)
        assert elapsed <= expected_duration * 1.5

        cap.release()

    def test_rate_holds_under_late_wakes(self, monkeypatch):
        """ADR-4H48: with a fake clock whose each sleep wakes 10 ms late, a 1 s gap from the open to the
        first read, and one 0.2 s stall between two reads, the first read still waits one interval and 60 reads
        keep the set rate within 1 %. The stall is longer than one interval: a late read does not sleep, and the
        next due time does not move."""
        from types import SimpleNamespace

        from skellycam.tests.mocks import camera_mock

        clock = [100.0]

        def late_sleep(seconds):
            clock[0] += seconds + 0.010

        monkeypatch.setattr(camera_mock, "time", SimpleNamespace(
            time=lambda: clock[0], perf_counter=lambda: clock[0], sleep=late_sleep))
        fps = 30.0
        cap = MockVideoCapture()
        clock[0] += 1.0
        start = clock[0]
        assert cap.read()[0]
        assert clock[0] - start >= 1 / fps, "the first read did not wait one interval"
        for index in range(59):
            if index == 30:
                clock[0] += 0.2
            assert cap.read()[0]
        assert abs(60 / (clock[0] - start) - fps) <= 0.01 * fps, 60 / (clock[0] - start)
        cap.release()

    def test_frame_content(self):
        """Verify the frame contains expected data and overlays."""
        cap = MockVideoCapture()
        ret, frame = cap.read()
        
        assert ret
        assert isinstance(frame, np.ndarray)
        assert frame.shape == (480, 640, 3)
        assert frame.dtype == np.uint8
        
        # Check if the frame is not completely black (should have text)
        assert np.sum(frame) > 0
        cap.release()

    def test_set_get_configuration(self):
        """Verify setting and getting properties."""
        cap = MockVideoCapture()
        
        # Test valid FPS
        assert cap.set(cv2.CAP_PROP_FPS, 60.0)
        assert cap.get(cv2.CAP_PROP_FPS) == 60.0
        
        # Test valid Resolution
        assert cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920.0)
        assert cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080.0)
        assert cap.get(cv2.CAP_PROP_FRAME_WIDTH) == 1920
        assert cap.get(cv2.CAP_PROP_FRAME_HEIGHT) == 1080
        
        # Test Exposure
        assert cap.set(cv2.CAP_PROP_EXPOSURE, -10.0)
        assert cap.get(cv2.CAP_PROP_EXPOSURE) == -10.0
        
        cap.release()

    def test_invalid_configuration(self):
        """Verify error handling for invalid configurations."""
        cap = MockVideoCapture()
        
        # Invalid FPS
        assert not cap.set(cv2.CAP_PROP_FPS, 1000.0)  # Too high
        assert not cap.set(cv2.CAP_PROP_FPS, -1.0)    # Negative
        assert cap.get(cv2.CAP_PROP_FPS) == 30.0      # Should remain default

        # Invalid Width
        assert not cap.set(cv2.CAP_PROP_FRAME_WIDTH, 10000.0)
        assert not cap.set(cv2.CAP_PROP_FRAME_WIDTH, 0.0)
        assert cap.get(cv2.CAP_PROP_FRAME_WIDTH) == 640.0

        # Invalid Height
        assert not cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 5000.0)
        assert not cap.set(cv2.CAP_PROP_FRAME_HEIGHT, -100.0)
        assert cap.get(cv2.CAP_PROP_FRAME_HEIGHT) == 480.0
        
        cap.release()

    def test_read_after_release(self):
        """Verify read() fails after release."""
        cap = MockVideoCapture()
        cap.release()
        ret, frame = cap.read()
        assert not ret
        assert frame is None
