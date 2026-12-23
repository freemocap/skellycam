"""Tests for the camera router endpoints."""
import subprocess
import sys
from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from skellycam.core.camera.config.camera_config import CameraConfig, DEFAULT_CAMERA_ID
from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo


def test_camera_router_imports_without_an_audio_backend():
    subprocess.run(
        [sys.executable, "-c", (
            "import sys\n"
            "sys.modules['sounddevice'] = None\n"
            "from skellycam.api.http.cameras import camera_router\n"
            "from skellycam.core.recorders.audio.audio_recorder import AudioRecorder\n"
            "AudioRecorder()\n"
        )],
        check=True,
    )


class TestDetectCameras:
    def test_detect_cameras_returns_list(self, client):
        """POST /skellycam/camera/detect returns detected cameras."""
        mock_camera = CameraDeviceInfo(
            index=0,
            name="Test Camera",
            vendor_id=1234,
            product_id=5678,
            path="/dev/video0",
            backend_id=200,
            backend_name="V4L2",
        )
        
        with patch(
            "skellycam.api.http.cameras.camera_router.detect_available_cameras",
            return_value=[mock_camera],
        ):
            response = client.post("/skellycam/camera/detect")
        assert response.status_code == 200
        data = response.json()
        assert "cameras" in data
        assert len(data["cameras"]) == 1

    def test_detect_cameras_empty(self, client):
        """POST /skellycam/camera/detect returns empty list when no cameras."""
        with patch(
            "skellycam.api.http.cameras.camera_router.detect_available_cameras",
            return_value=[],
        ):
            response = client.post("/skellycam/camera/detect")
        assert response.status_code == 200
        data = response.json()
        assert data["cameras"] == []

    def test_detect_cameras_error(self, client):
        """POST /skellycam/camera/detect returns 500 on detection error."""
        with patch(
            "skellycam.api.http.cameras.camera_router.detect_available_cameras",
            side_effect=RuntimeError("Camera detection failed"),
        ):
            response = client.post("/skellycam/camera/detect")
        assert response.status_code == 500

    def test_detect_drains_macos_run_loop_before_enumerating(self, client):
        """POST /skellycam/camera/detect drains the macOS main run loop before detecting."""
        events: list[str] = []

        def record_drain():
            events.append("drain")
            return 0

        def record_detect(**kwargs):
            events.append("detect")
            return []

        with patch(
            "skellycam.api.http.cameras.camera_router.drain_macos_main_run_loop",
            side_effect=record_drain,
        ), patch(
            "skellycam.api.http.cameras.camera_router.detect_available_cameras",
            side_effect=record_detect,
        ):
            response = client.post("/skellycam/camera/detect")

        assert response.status_code == 200
        assert events == ["drain", "detect"]


class TestCameraGroupApply:
    def test_apply_creates_group(self, client, mock_camera_group_manager):
        """POST /skellycam/camera/group/apply creates a camera group."""
        mock_group = MagicMock()
        mock_group.id = "group-0"
        mock_group.configs = {DEFAULT_CAMERA_ID: CameraConfig()}
        mock_camera_group_manager.create_or_update_camera_group = AsyncMock(
            return_value=mock_group
        )

        response = client.post(
            "/skellycam/camera/group/apply",
            json={"camera_configs": {DEFAULT_CAMERA_ID: CameraConfig().model_dump()}},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["group_id"] == "group-0"
        assert DEFAULT_CAMERA_ID in data["camera_configs"]

    def test_apply_error(self, client, mock_camera_group_manager):
        """POST /skellycam/camera/group/apply returns 500 on error."""
        mock_camera_group_manager.create_or_update_camera_group = AsyncMock(
            side_effect=RuntimeError("Something went wrong")
        )
        response = client.post(
            "/skellycam/camera/group/apply",
            json={"camera_configs": {DEFAULT_CAMERA_ID: CameraConfig().model_dump()}},
        )
        assert response.status_code == 500

    def test_apply_drains_macos_run_loop_before_opening_cameras(self, client, mock_camera_group_manager):
        """POST /skellycam/camera/group/apply drains the macOS main run loop before opening cameras."""
        events: list[str] = []
        mock_group = MagicMock()
        mock_group.id = "group-0"
        mock_group.configs = {DEFAULT_CAMERA_ID: CameraConfig()}

        def record_drain():
            events.append("drain")
            return 0

        async def record_apply(**kwargs):
            events.append("apply")
            return mock_group

        mock_camera_group_manager.create_or_update_camera_group = AsyncMock(side_effect=record_apply)

        with patch(
            "skellycam.api.http.cameras.camera_router.drain_macos_main_run_loop",
            side_effect=record_drain,
        ):
            response = client.post(
                "/skellycam/camera/group/apply",
                json={"camera_configs": {DEFAULT_CAMERA_ID: CameraConfig().model_dump()}},
            )

        assert response.status_code == 200
        assert events == ["drain", "apply"]


class TestRecording:
    def test_start_recording(self, client, mock_camera_group_manager):
        """POST /skellycam/camera/group/all/record/start returns true."""
        response = client.post(
            "/skellycam/camera/group/all/record/start",
            json={},
        )
        assert response.status_code == 200
        assert response.json() is True

    def test_stop_recording(self, client, mock_camera_group_manager):
        """POST /skellycam/camera/group/all/record/stop returns list of StopRecordingResponse."""
        response = client.post("/skellycam/camera/group/all/record/stop")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["recording_name"] == "test_recording"
        assert data[0]["number_of_cameras"] == 1
        assert data[0]["number_of_frames"] == 100


class TestCameraGroupManagement:
    def test_close_all(self, client, mock_camera_group_manager):
        """DELETE /skellycam/camera/group/close/all returns true."""
        response = client.request("DELETE", "/skellycam/camera/group/close/all")
        assert response.status_code == 200
        assert response.json() is True

    def test_pause_unpause(self, client, mock_camera_group_manager):
        """PUT explicitly sets pause state."""
        response = client.put("/skellycam/camera/group/all/pause", json={"paused": True})
        assert response.status_code == 200
        assert response.json() == {"paused": True}
        mock_camera_group_manager.set_paused_all_groups.assert_awaited_once_with(paused=True)
