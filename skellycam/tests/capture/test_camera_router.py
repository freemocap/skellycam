"""Tests for the camera router endpoints."""
import asyncio
import logging
from unittest.mock import patch, MagicMock, AsyncMock

import pytest
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from skellycam.core.camera.config.camera_config import CameraConfig, DEFAULT_CAMERA_ID
from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo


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


class TestCameraGroupApply:
    def test_apply_creates_group(self, client, mock_camera_group_manager):
        """POST /skellycam/camera/group/apply creates a camera group."""
        mock_group = MagicMock()
        mock_group.id = "group-0"
        mock_group.configs = {DEFAULT_CAMERA_ID: CameraConfig()}
        # spec 8.4 and 11.3: the group, the failure of each camera and the warnings
        mock_camera_group_manager.create_or_update_camera_group = AsyncMock(
            return_value=(mock_group, {}, [])
        )

        response = client.post(
            "/skellycam/camera/group/apply",
            json={"camera_configs": {DEFAULT_CAMERA_ID: CameraConfig().model_dump()}},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["group_id"] == "group-0"
        assert DEFAULT_CAMERA_ID in data["camera_configs"]
        assert data["camera_failures"] == {} and data["warnings"] == []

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


class TestRecording:
    def test_start_recording(self, client, mock_camera_group_manager, tmp_path):
        """POST /skellycam/camera/group/all/record/start returns `started` and the warnings (spec 11.3)."""
        mock_camera_group_manager.start_recording_all_groups = AsyncMock(return_value=[])
        response = client.post(
            "/skellycam/camera/group/all/record/start",
            json={"recording_directory": str(tmp_path)},  # the default folder is in the real data folder
        )
        assert response.status_code == 200
        assert response.json() == {"started": True, "warnings": []}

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

    def test_there_is_no_pause_route(self, client, mock_camera_group_manager):
        """Q495 of the user: pause freezes the display of the UI only. The server has no pause route; the old
        toggle is gone too, and a GET does not stop a take."""
        assert client.put("/skellycam/camera/group/all/pause", json={"paused": True}).status_code == 404
        assert client.get("/skellycam/camera/group/all/pause_unpause").status_code == 404
        assert client.get("/skellycam/camera/group/all/record/stop").status_code == 405
        mock_camera_group_manager.stop_recording_all_groups.assert_not_awaited()


# ---------------------------------------------------------------------------
# The answer of an error, also on the mount of another app (the mount of FreeMoCap)
# ---------------------------------------------------------------------------

REFUSAL = {"code": "camera-unchecked", "models": [{"device": "046d:0825", "product": None}]}
# route: (method, path, the manager method that the route awaits)
ROUTES = {
    "detect": ("post", "/skellycam/camera/detect", "detect_cameras"),
    "apply": ("post", "/skellycam/camera/group/apply", "create_or_update_camera_group"),
    "exposure": ("post", "/skellycam/camera/group/exposure/auto", "search_exposure"),
    "record start": ("post", "/skellycam/camera/group/all/record/start", "start_recording_all_groups"),
    "record stop": ("post", "/skellycam/camera/group/all/record/stop", "stop_recording_all_groups"),
    "close": ("delete", "/skellycam/camera/group/close/all", "close_all_camera_groups"),
}


def _gate(request: Request) -> None:
    """A dependency of the mount, as the quick-check gate of FreeMoCap: it refuses before the route runs."""
    if request.headers.get("x-gate"):
        raise HTTPException(status_code=409, detail={"code": "gate"})


@pytest.fixture
def mounted(tmp_path):
    """`camera_router` on a plain app with a prefix and a dependency, as FreeMoCap mounts it: no exception handler of
    the SkellyCam app, so each answer of an error comes from the router itself."""
    from skellycam.api.http.cameras.camera_router import camera_router

    manager = MagicMock(detect_lock=asyncio.Lock(), detected_cameras={}, detected_changes=0, device_changes=0)
    manager.recording.return_value = False
    manager.held_camera_ids.return_value = set()
    app = FastAPI()
    app.include_router(camera_router, prefix="/skellycam", dependencies=[Depends(_gate)])
    bodies = {"apply": {"camera_configs": {DEFAULT_CAMERA_ID: CameraConfig().model_dump()}},
              "record start": {"recording_directory": str(tmp_path)}}
    with patch("skellycam.api.http.cameras.camera_router.get_or_create_camera_group_manager", return_value=manager):
        yield TestClient(app), manager, bodies


def _call(mounted, route, headers=None):
    client, _, bodies = mounted
    method, path, _ = ROUTES[route]
    return client.request(method.upper(), path, json=bodies.get(route), headers=headers)


@pytest.mark.parametrize("route", ["detect", "apply", "exposure", "record start", "record stop"])
def test_a_refusal_gives_its_status_and_its_detail(mounted, route):
    """8.3, certify.md 2.5.1 item 4: a `RequestRefused` gives its own status and its detail as it is, also a dict."""
    from skellycam.core.camera_group.camera_group import RequestRefused

    setattr(mounted[1], ROUTES[route][2], AsyncMock(side_effect=RequestRefused(409, REFUSAL)))
    response = _call(mounted, route)
    assert (response.status_code, response.json()) == (409, {"detail": REFUSAL}), response.text


@pytest.mark.parametrize("route", ["detect", "apply", "record start", "record stop", "close"])
def test_another_error_gives_500_with_its_text_and_one_error_line(mounted, route, caplog):
    """Another error of the route gives 500 with the text of the error, and one ERROR line with its traceback."""
    setattr(mounted[1], ROUTES[route][2], AsyncMock(side_effect=RuntimeError("test: z")))
    with caplog.at_level(logging.DEBUG):
        response = _call(mounted, route)
    assert (response.status_code, response.json()) == (500, {"detail": "test: z"}), response.text
    lines = [r for r in caplog.records if r.name == "skellycam.api.http.cameras.camera_router" and r.levelno >= logging.ERROR]
    assert [(r.getMessage(), bool(r.exc_info)) for r in lines] == [
        (f"Error in http://testserver{ROUTES[route][1]}: RuntimeError - test: z", True)]


@pytest.mark.parametrize("route", ["apply", "record stop", "close"])
def test_a_refusal_of_the_mount_and_a_bad_body_keep_their_answers(mounted, route):
    """A refusal of a dependency of the mount and a request body that fails validation do not reach the route:
    their answers stay those of the app."""
    call = getattr(mounted[1], ROUTES[route][2])
    response = _call(mounted, route, headers={"x-gate": "1"})
    assert (response.status_code, response.json()) == (409, {"detail": {"code": "gate"}}), response.text
    if route == "apply":
        response = mounted[0].post(ROUTES[route][1], json={"camera_configs": 5})
        assert response.status_code == 422 and isinstance(response.json()["detail"], list), response.text
    assert not call.called
