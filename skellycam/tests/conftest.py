"""
Shared test fixtures for the skellycam test suite.

Builds a lightweight FastAPI app with the same routes as the real app
but WITHOUT the heavy lifespan (bytecode compilation, logging setup, etc).
"""
import asyncio
import multiprocessing
import os

# unix-capture.md 4.12 [ADR-HQE5]: the test session sets "spawn" first, as the entry point of the app does.
if multiprocessing.get_start_method(allow_none=True) != "spawn":
    multiprocessing.set_start_method("spawn", force=True)

import logging  # noqa: E402
from unittest.mock import MagicMock, patch, AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import skellycam
from skellycam.api.http.app.health import health_router
from skellycam.api.http.app.shutdown import shutdown_router
from skellycam.api.routers import SKELLYCAM_ROUTERS
from skellycam.tests import skip_guard

# ---------------------------------------------------------------------------
# The skip guard of the workflows (unix-capture.md 4.11): a skip under a path of SKELLYCAM_NO_SKIP fails the run
# ---------------------------------------------------------------------------

_GUARDED_SKIPS: list[str] = []

# The time limit of a quick test (ADR-9NRJ). test.yml sets it, so that the quick set that runs before each push stays
# short. A test that needs longer gets a slow marker.
QUICK_LIMIT_SETTING = "SKELLYCAM_QUICK_LIMIT_S"
NOT_QUICK = {"pace", "capture_timing", "capture_local", "ring_slow", "recorder_slow", "certify_slow", "sample_data", "real_data"}
_OVER_LIMIT: list[str] = []


def pytest_runtest_logreport(report):
    if skip_guard.is_guarded_skip(report, skip_guard.guarded_paths()):
        _GUARDED_SKIPS.append(report.nodeid)
    limit = float(os.environ.get(QUICK_LIMIT_SETTING) or "inf")
    if report.duration > limit and not NOT_QUICK & set(report.keywords):
        _OVER_LIMIT.append(f"{report.nodeid} ({report.when}: {report.duration:.1f} s)")


def pytest_collectreport(report):
    """A skip of a whole module (`pytest.skip(..., allow_module_level=True)`, `pytest.importorskip`) gives a collect
    report, not a run report."""
    if skip_guard.is_guarded_skip(report, skip_guard.guarded_paths()):
        _GUARDED_SKIPS.append(report.nodeid)


def pytest_sessionfinish(session, exitstatus):
    if _GUARDED_SKIPS:
        print(f"\n{skip_guard.NO_SKIP_SETTING}: {len(_GUARDED_SKIPS)} test(s) skipped under a guarded path: "
              f"{', '.join(_GUARDED_SKIPS[:10])}")
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
    if _OVER_LIMIT:
        print(f"\n{QUICK_LIMIT_SETTING}: {len(_OVER_LIMIT)} test(s) with no slow marker over the limit, make each faster or "
              f"give it a slow marker: {', '.join(_OVER_LIMIT[:10])}")
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture(autouse=True, scope="session")
def log_folder(tmp_path_factory):
    """Each spawned camera process logs with skellylogs, by default into ~/skellylogs_data: the variable reaches
    each child."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SKELLYLOGS_LOG_DIR", str(tmp_path_factory.mktemp("skellylogs")))
        yield


@pytest.fixture(autouse=True)
def certify_data_folder(tmp_path_factory, monkeypatch):
    """specs/certify.md 22: no test writes the real data folder (recordings, restore files, the record of checks, the
    certify folder) or reaches the relay. A spawned child still sees the real folder; no child of the quick set
    wrote there in a run with the home folder redirected (2026-12-16)."""
    import skellycam.certify_values as values
    from skellycam.certify_app import app as shared
    from skellycam.system import default_paths
    folder = tmp_path_factory.mktemp("certify_data")
    monkeypatch.setattr(default_paths, "os_independent_home_dir", lambda: str(folder))
    monkeypatch.setattr(values, "_data_folder", lambda: folder)
    monkeypatch.setenv("SKELLYCAM_CERTIFY_RELAY_URL", "")
    monkeypatch.setattr(shared, "_app", None)


@pytest.fixture()
def mock_global_kill_flag():
    """A real multiprocessing.Value used as the global kill flag."""
    return multiprocessing.Value("b", False)


@pytest.fixture()
def mock_worker_registry(mock_global_kill_flag):
    """A MagicMock standing in for WorkerRegistry (no real threads/processes)."""
    registry = MagicMock()
    registry.heartbeat_timestamp = multiprocessing.Value("d", 0.0)
    return registry


@pytest.fixture()
def mock_camera_group_manager():
    """
    A MagicMock standing in for CameraGroupManager.

    All async methods are AsyncMock so they can be awaited without error.
    Sync methods return sensible defaults.
    """
    from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
    mgr = MagicMock(spec=CameraGroupManager)  # beartype checks the type of the manager in WebsocketServer
    # Async methods
    mgr.create_or_update_camera_group = AsyncMock()
    mgr.create_and_start_camera_group = AsyncMock()
    mgr.start_recording_all_groups = AsyncMock()
    def _stats(mean=30.0):
        return {"median": mean, "mean": mean, "std": 1.0, "min": mean - 2.0, "max": mean + 2.0}

    from skellycam.core.take_recorder import TakeSummary

    stop_response = {"recording_name": "test_recording", "recording_path": "/tmp/test_recording",
                     "number_of_cameras": 1, "number_of_frames": 100, "total_duration_sec": 10.0,
                     "mean_framerate": 30.0, "mean_inter_camera_sync_ms": 2.0, "framerate_stats": _stats(30.0),
                     "frame_duration_stats": _stats(33.3), "inter_camera_grab_range_ms_stats": _stats(2.0)}
    mgr.stop_recording_all_groups = AsyncMock(
        return_value=[TakeSummary(stop_response=stop_response, results=[], warnings=[])])
    mgr.close_all_camera_groups = AsyncMock()

    # Sync methods
    mgr.closing = False  # the preview sender of each connection reads it (preview-4b.md 3.2)
    mgr.detect_lock = asyncio.Lock()  # windows-capture.md 7.6 item 12: the detect endpoint holds it
    mgr.absent_held = {}  # 7.6 item 13 [ADR-9SG6]: no held camera left the device list
    # windows-capture.md 7.6 items 16 to 18: one pass of the detection that the router gives, with no hold
    mgr.detect_cameras = AsyncMock(side_effect=lambda detect, known=None, hold_all=True, retry_after_s=None, **options:
                                   detect(known=known, hold=set(), **options))
    mgr.detected_cameras = {}  # 7.6 item 17: an automatic Detect holds `held_camera_ids()` with their stored rows
    mgr.held_camera_ids = MagicMock(return_value=set())
    mgr.to_state_dict = MagicMock(return_value={"camera_groups": {}})
    mgr.camera_groups = {}
    # capture-timings.md 6.3: the switch is off (the `capture_timings` message of the websocket encodes this body)
    mgr.log_capture_times = False
    mgr.capture_timings = MagicMock(return_value={"version": 1, "log_capture_times": False, "summaries": []})
    return mgr


@pytest.fixture()
def app(mock_global_kill_flag, mock_worker_registry, mock_camera_group_manager, logging_runtime):
    """
    A lightweight FastAPI app with the same routes but no heavy lifespan.

    Patches `get_or_create_camera_group_manager` at every import site
    so all endpoints use the mock.
    """
    with patch(
        "skellycam.api.http.cameras.camera_router.get_or_create_camera_group_manager",
        return_value=mock_camera_group_manager,
    ), patch(
        "skellycam.api.websocket.websocket_server.get_or_create_camera_group_manager",
        return_value=mock_camera_group_manager,
    ), patch(
        "skellycam.api.websocket.websocket_server.WebsocketServer._logs_relay",
        new_callable=AsyncMock,
    ):
        test_app = FastAPI()
        test_app.state.global_kill_flag = mock_global_kill_flag
        test_app.state.worker_registry = mock_worker_registry

        # Register the same routes as the real app
        for router in [health_router, shutdown_router]:
            test_app.include_router(router)

        prefix = f"/{skellycam.__package_name__}"
        for router in SKELLYCAM_ROUTERS:
            test_app.include_router(router, prefix=prefix)

        yield test_app


@pytest.fixture()
def client(app):
    """Synchronous TestClient for HTTP endpoint tests."""
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def logging_runtime(monkeypatch):
    """Supply the normal logging prerequisites without files or global handlers."""
    from skellylogs.configure_logging import _register_custom_levels
    from skellylogs.handlers import websocket_log_queue_handler
    for name in ('loop', 'trace', 'success', 'api'):
        monkeypatch.setattr(logging.Logger, name, getattr(logging.Logger, name, None), raising=False)
    _register_custom_levels()
    queue = multiprocessing.Queue()
    monkeypatch.setattr(websocket_log_queue_handler, 'WEBSOCKET_LOG_QUEUE', queue)
    yield
    queue.close()
    queue.join_thread()
