"""The certify screens of the SkellyCam app (T-CERT-338 to T-CERT-350, T-CERT-352 to T-CERT-354 and T-CERT-371 to
T-CERT-375, `specs/certify.md` 22.2 to 22.6).

No test opens a camera, calls the real `skellycam.certify` or sends a request to the relay. The data folder of the
copy is a temporary folder. The modules of the copy and of the app are imported inside each test, so that each test
fails by itself while a module is missing.
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import multiprocessing
import threading
import time
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

import skellycam
from skellycam.core.camera.config.camera_config import DEFAULT_CAMERA_ID, CameraConfig
from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.tests.certify.test_certify_gate import record  # noqa: F401 - a fixture: the record of checked models

APPLY = "/skellycam/camera/group/apply"
RECORD_START = "/skellycam/camera/group/all/record/start"
DETECT = "/skellycam/camera/detect"
PLAN = {"package": "skellycam", "seconds_estimate": 30, "total": 3, "downloads": [], "details": {"checks": []}}


def values_env(monkeypatch, tmp_path, relay=False):
    """`skellycam.certify_values` with the data folder `tmp_path`, the relay off (or on with `relay`), and no cached app."""
    import skellycam.certify_values as values
    from skellycam.certify_app import app as shared
    monkeypatch.setattr(values, "_data_folder", lambda: tmp_path)
    monkeypatch.setenv("SKELLYCAM_CERTIFY_RELAY_URL", "https://relay.example.test/certify" if relay else "")
    monkeypatch.setattr(shared, "_app", None)
    return values, shared


def stand_in_cameras(groups: dict | None = None) -> MagicMock:
    """A camera group manager with the groups of `to_state_dict()` and no failure."""
    cgm = MagicMock(spec=CameraGroupManager)
    cgm.to_state_dict = MagicMock(return_value={"camera_groups": groups or {}})
    cgm.closed_failures, cgm.hung_camera_ids, cgm.detected_cameras = {}, set(), {}
    cgm.wedged_camera_ids = MagicMock(return_value={})
    cgm.unchecked_models = MagicMock(return_value=[])
    cgm.detect_lock = SimpleNamespace(locked=lambda: False)
    cgm.create_or_update_camera_group = AsyncMock(return_value=(SimpleNamespace(
        id="group-0", configs={DEFAULT_CAMERA_ID: CameraConfig()}), {}, []))
    cgm.start_recording_all_groups = AsyncMock(return_value=[])
    return cgm


def group(*, recording: bool = False, configs: dict | None = None, cameras: dict | None = None) -> dict:
    return {"configs": configs or {}, "cameras": cameras or {}, "recording_in_progress": recording}


def make_manager(cameras, **fields):
    """A check manager of the server with a stand-in status read."""
    from skellycam.api import certify_checks
    from skellycam.certify_app.state import CertificationHost
    flag = multiprocessing.Value("b", False, lock=False)  # the flag type of `skellycam/__main__.py`
    fields.setdefault("read_status", lambda: (CertificationHost(), (), None, ()))
    fields.setdefault("read_start_needed", lambda: False)
    return certify_checks.SkellyCamCheckManager(
        global_kill_flag=flag, worker_registry=WorkerRegistry(global_kill_flag=flag, worker_mode=WorkerMode.THREAD),
        camera_group_manager=cameras, **fields)


@contextmanager
def installed(manager):
    from skellycam.api import certify_checks
    certify_checks.set_check_manager(manager)
    try:
        yield manager
    finally:
        certify_checks.set_check_manager(None)


def a_running_check(cameras_only: bool = False):
    from skellycam.certify_app.state import CertificationRun
    return CertificationRun(level="quick", seconds_estimate=30, cameras_only=cameras_only)


@contextmanager
def skellycam_app(cameras):
    """The app of `create_fastapi_app` with its own mounts, without its lifespan."""
    from skellycam.app import create_fastapi_app
    flag = multiprocessing.Value("b", False, lock=False)
    app = create_fastapi_app(global_kill_flag=flag,
                             worker_registry=WorkerRegistry(global_kill_flag=flag, worker_mode=WorkerMode.THREAD))
    with patch("skellycam.api.http.cameras.camera_router.get_or_create_camera_group_manager", return_value=cameras), \
            patch("skellycam.api.http.cameras.camera_router.detect_available_cameras", return_value=[]):
        yield TestClient(app, raise_server_exceptions=False)


def apply(client):
    return client.post(APPLY, json={"camera_configs": {DEFAULT_CAMERA_ID: CameraConfig().model_dump()}})


def lifespan_env(monkeypatch, tmp_path, events: list):
    """The real lifespan with a worker registry: its heavy parts and the camera close are stand-ins."""
    import skellycam.app as app_module
    import skellycam.core.camera_group.camera_group_manager as cgm_module
    from fastapi import FastAPI

    async def close():
        events.append(("close", bool(app.state.global_kill_flag.value)))

    for name in ("ensure_bytecode_compiled", "initialize_telemetry", "shutdown_telemetry"):
        monkeypatch.setattr(app_module, name, lambda: None)
    monkeypatch.setattr(app_module, "get_default_skellycam_base_folder_path", lambda: tmp_path)
    monkeypatch.setattr(app_module, "close_camera_groups_before_exit", close)
    monkeypatch.setattr(cgm_module, "_CAMERA_GROUP_MANAGER", None)
    monkeypatch.setattr(cgm_module.restore_files, "default_folder", lambda: None)
    app = FastAPI()
    flag = multiprocessing.Value("b", False, lock=False)  # B1: the flag type of `skellycam/__main__.py`
    app.state.global_kill_flag = flag
    app.state.worker_registry = WorkerRegistry(global_kill_flag=flag, worker_mode=WorkerMode.THREAD)
    return app_module, app


# - 22.2: the values -


def test_t_cert_338_the_values_of_skellycam(monkeypatch, tmp_path):
    values, shared = values_env(monkeypatch, tmp_path)
    app = shared.current()
    assert app is not None and shared.current() is app
    assert type(app) is shared.CertifyApp
    assert (app.name, app.display_name) == ("skellycam", "SkellyCam")
    assert str(app.data_folder()) == str(tmp_path)
    assert shared.certify_folder() == tmp_path / "certify"
    assert app.platform_key() == skellycam.platform_key()
    assert app.lock_on_new_platform is True
    assert dict(app.gated_kinds) == {"cameras": "cameras", "realtime": "processing", "posthoc": "processing"}
    assert app.lock_condition is values._camera_detected
    assert set(app.jobs) == {"quick", "full"}
    assert app.relay_url_env_var == "SKELLYCAM_CERTIFY_RELAY_URL"
    assert app.unchecked_cameras is values._unchecked_cameras  # 22.6: the gate is on [U Q1628]
    assert app.cameras_checked is values._cameras_checked
    assert shared.INTERFACE_VERSION == 4


def test_t_cert_339_hung_and_wedged_cameras(monkeypatch, tmp_path):
    """22.2: `wedged_cameras` is `wedged_camera_ids()` [U Q1628]; the stop-gap that read `closed_failures` is gone.
    `unchecked_cameras` is `unchecked_models()`."""
    values, shared = values_env(monkeypatch, tmp_path)
    cameras = stand_in_cameras()
    cameras.closed_failures = {"c9": ("failed", {"code": "stalled"})}  # not in `wedged_camera_ids()`: not read
    cameras.wedged_camera_ids.return_value = {"c1": {"code": "stalled", "name": "Cam One"},
                                              "c4": {"code": "camera-close-cut", "name": ""}}
    cameras.hung_camera_ids = {"c9"}
    model = dict(device="feed:0001", product=None, name="Cam", label="cam.x.feed-0001.0", camera_ids=["c1"],
                 not_now=False)
    cameras.unchecked_models.return_value = [model]
    with installed(make_manager(cameras)):
        app = shared.current()
        assert list(app.hung_cameras()) == ["c9"]
        assert dict(app.wedged_cameras()) == {"c1": ("Cam One", "stalled"), "c4": ("", "camera-close-cut")}
        assert list(app.unchecked_cameras()) == [model]


def _options(calls) -> list:
    """The calls of a stand-in certify without `wedged_out`, after a check that each call got a set."""
    assert all(isinstance(options.get("wedged_out"), set) for _, options in calls), calls
    return [(level, {key: value for key, value in options.items() if key != "wedged_out"}) for level, options in calls]


def test_t_cert_341_the_quick_job_runs_skellycam_certify(monkeypatch, tmp_path):
    """22.2 `jobs` [U Q1629, Q1642]: `cameras` of the start route goes to certify in each quick run; with no label
    "Run quick checks" checks each camera."""
    values, shared = values_env(monkeypatch, tmp_path)
    from skellycam.certify_app import start_check
    calls = []

    def camera_certify(level, progress, cancel, **options):
        calls.append((level, options))
        return {"id": f"r{len(calls)}", "package": {"name": "skellycam"}, "kind": level,
                "checks": [{"name": "detect", "result": "pass"}], "evidence": {"reasons": []}}

    def job(**options):
        calls.clear()
        values.start_check_job(lambda message: None, threading.Event(), lambda certify, cameras=False: certify,
                               camera_certify=camera_certify, ui_remote=False, blender_exe_path=None, **options)
        return _options(calls)

    folder = str(tmp_path / "certify")
    kind, rows, _ = values.start_check_job(lambda message: None, threading.Event(),
                                           lambda certify, cameras=False: certify, camera_certify=camera_certify,
                                           ui_remote=False, blender_exe_path=None)
    assert kind == "start" and rows[0][:2] == ("skellycam", "pass")
    assert _options(calls) == [("quick", {"recording_folder": folder, "cameras": None})]
    assert (tmp_path / "certify" / "reports" / "r1.json").is_file()
    assert json.loads(start_check.record_path().read_text(encoding="utf-8"))["platform"] == skellycam.platform_key()

    # "Run quick checks" sends the planned unchecked labels; certify checks only them [U Q1629]
    assert job(cameras=["cam-a"], only_cameras=False) == [("quick", {"recording_folder": folder, "cameras": ["cam-a"]})]
    assert start_check.record_path().is_file()
    # no unchecked model in the plan: each camera, so that the record has a row of the cameras [U Q1642]
    assert job(cameras=[], only_cameras=False) == [("quick", {"recording_folder": folder, "cameras": None})]

    start_check.record_path().unlink()  # "Check now" of the pop-up: the labels go to certify, and no record is written
    assert job(cameras=["cam-a"], only_cameras=True) == [("quick", {"recording_folder": folder, "cameras": ["cam-a"]})]
    assert not start_check.record_path().exists()


def test_t_cert_341_the_plan_takes_the_labels(monkeypatch, tmp_path):
    """22.2 `plans` [U Q1629, Q1642]: the estimate is for the cameras of the start; no label: each camera."""
    values, shared = values_env(monkeypatch, tmp_path)
    seen = []
    monkeypatch.setattr(skellycam, "certify_plan", lambda level, **options: seen.append((level, options)) or dict(PLAN))
    assert shared.current().plans("quick", blender_exe_path=None, cameras=["cam-a"]) == (PLAN,)
    assert shared.current().plans("quick") == (PLAN,)
    assert shared.current().plans("quick", cameras=[]) == (PLAN,)  # no unchecked model: each camera [U Q1642]
    assert seen == [("quick", {"cameras": ["cam-a"]}), ("quick", {"cameras": None}), ("quick", {"cameras": None})]


def test_t_cert_348_the_identity_is_the_package_block_of_the_report(monkeypatch, tmp_path):
    values, shared = values_env(monkeypatch, tmp_path)
    from skellycam.core.certify import run
    monkeypatch.setattr(run, "build_values", lambda path, skip_git=False: ("0" * 40, False, None, "build-file", None))
    monkeypatch.setattr(run, "_host", lambda recording_disk=None: {})
    out = run._RunState()
    report = run._report("quick", "2026-12-15T00:00:00Z", out, "media-foundation")
    package, reasons, _ = shared.current().own_identity(False)
    assert package == report["package"]
    assert list(reasons) == report["evidence"]["reasons"]
    assert "limits" not in report["details"]  # no focus row is planned before `_run` plans the checks


def test_t_cert_350_no_log_queue_gives_none(monkeypatch, tmp_path):
    values, shared = values_env(monkeypatch, tmp_path)
    from skellylogs.handlers import websocket_log_queue_handler
    monkeypatch.setattr(websocket_log_queue_handler, "WEBSOCKET_LOG_QUEUE", None)
    assert shared.current().log_queue() is None


# - 22.3: the server -


def test_t_cert_340_the_holds(monkeypatch, tmp_path):
    values_env(monkeypatch, tmp_path)
    from skellycam.api import certify_checks
    from skellycam.certify_app.state import PipelineHold
    cameras = stand_in_cameras({"g1": group(), "g2": group(recording=True)})
    cameras.detect_lock = SimpleNamespace(locked=lambda: True)
    with installed(make_manager(cameras)) as manager:
        manager.claims[:] = [PipelineHold("cameras", "starting")]
        held = certify_checks.holds()
        assert {(hold.kind, hold.id) for hold in held if hold.kind != "detect"} == {("cameras", "g1"),
                                                                                  ("recording", "g2")}
        assert [hold.kind for hold in held].count("detect") == 1
        assert manager.hold_text(PipelineHold("cameras", "g1")) == "the live view (press Close all cameras to turn it off)"
        assert manager.hold_text(PipelineHold("recording", "g2")) == "a recording (press Stop Recording first)"
        cameras.to_state_dict.return_value = {"camera_groups": {}}
        cameras.detect_lock = SimpleNamespace(locked=lambda: False)
        assert certify_checks.holds() == (PipelineHold("cameras", "starting"),)


def test_t_cert_342_the_routes_and_the_refusal_during_the_live_view(monkeypatch, tmp_path, client,
                                                                    mock_camera_group_manager):
    values_env(monkeypatch, tmp_path)
    monkeypatch.setenv("SKELLYCAM_CERTIFY_RELAY_URL", "http://127.0.0.1:9")  # reporting on (22.7); no server answers
    from skellycam.api.routers import SKELLYCAM_ROUTERS
    from skellycam.certify_app.certify_router import certify_router
    from skellycam.certify_app.quick_check_router import quick_check_router
    assert certify_router in SKELLYCAM_ROUTERS and quick_check_router in SKELLYCAM_ROUTERS
    monkeypatch.setattr(skellycam, "certify_plan", lambda level, **_: dict(PLAN))
    mock_camera_group_manager.to_state_dict.return_value = {"camera_groups": {"g1": group()}}
    mock_camera_group_manager.closed_failures, mock_camera_group_manager.hung_camera_ids = {}, set()
    with installed(make_manager(mock_camera_group_manager)):
        plan = client.get("/skellycam/certify/start_check/plan")
        assert plan.status_code == 200 and plan.json()["packages"][0]["package"] == "skellycam"
        assert client.get("/skellycam/certify/hand_in").status_code == 200
        refused = client.post("/skellycam/certify/start_check", json={})
        assert refused.status_code == 409
        assert refused.json()["detail"]["code"] == "pipelines-running"
        assert refused.json()["detail"]["message"].endswith(
            ": the live view (press Close all cameras to turn it off). Stop it first.")
        cancelled = client.delete("/skellycam/certify/quick_check")
        assert cancelled.status_code == 200 and cancelled.json()["run"] is None


def test_t_cert_343_camera_starts_are_refused_while_a_check_runs(monkeypatch, tmp_path, logging_runtime):
    values_env(monkeypatch, tmp_path)
    from skellycam.api.http.cameras.camera_router import camera_router
    cameras = stand_in_cameras()
    with installed(make_manager(cameras)) as manager, skellycam_app(cameras) as client:
        manager.refresh()  # the first good status read: no start check needed
        manager.run = a_running_check()
        for response in (apply(client), client.post(RECORD_START, json={}), client.post(DETECT)):
            assert response.status_code == 409, response.text
            assert response.json()["detail"]["code"] == "quick-check-running"
    assert camera_router.dependencies == []


def test_t_cert_344_app_state_holds_certification(monkeypatch, tmp_path, client, mock_camera_group_manager):
    values_env(monkeypatch, tmp_path)
    mock_camera_group_manager.closed_failures, mock_camera_group_manager.hung_camera_ids = {}, set()
    mock_camera_group_manager.unchecked_models = MagicMock(return_value=[])  # the shared mock gives a MagicMock
    manager = make_manager(mock_camera_group_manager)

    def next_state(ws, want):
        for _ in range(100):
            data = ws.receive_json()
            if data.get("message_type") == "app_state" and want(data["state"]):
                return data["state"]
        pytest.fail("no such app_state message")

    with client.websocket_connect("/skellycam/websocket/connect") as ws:
        assert next_state(ws, lambda state: "certification" in state)["certification"] is None
        with installed(manager):
            manager.run = a_running_check()
            manager.refresh()
            state = next_state(ws, lambda state: state.get("certification") is not None)
            assert state["certification"]["run"]["level"] == "quick"
        assert next_state(ws, lambda state: state.get("certification") is None)["certification"] is None


def test_t_cert_344_no_state_before_the_first_status_read(monkeypatch, tmp_path):
    values_env(monkeypatch, tmp_path)
    from skellycam.api import certify_checks
    assert certify_checks.certification_state() is None
    with installed(make_manager(stand_in_cameras())) as manager:
        assert certify_checks.certification_state() is None
        manager.refresh()
        assert certify_checks.certification_state()["run"] is None


def test_t_cert_345_shutdown_ends_the_check_before_the_close_and_the_kill_flag(monkeypatch, client,
                                                                              mock_global_kill_flag):
    import skellycam.api.http.app.shutdown as shutdown_module
    from skellycam.api import certify_checks
    events = []

    async def end_check():
        events.append(("end_check", bool(mock_global_kill_flag.value)))

    async def close():
        events.append(("close", bool(mock_global_kill_flag.value)))
        return {}

    monkeypatch.setattr(certify_checks, "end_check", end_check)
    monkeypatch.setattr(shutdown_module, "end_check", end_check, raising=False)
    monkeypatch.setattr(shutdown_module, "close_camera_groups_before_exit", close)
    monkeypatch.setattr(logging.Logger, "api", logging.Logger.info, raising=False)
    assert client.get("/shutdown").status_code == 200
    deadline = time.monotonic() + 5
    while not mock_global_kill_flag.value and time.monotonic() < deadline:
        time.sleep(0.01)
    assert events == [("end_check", False), ("close", False)]
    assert mock_global_kill_flag.value


def test_t_cert_345_the_lifespan_end_ends_the_check_first(monkeypatch, tmp_path, logging_runtime):
    values_env(monkeypatch, tmp_path)
    from skellycam.api import certify_checks
    events = []
    app_module, app = lifespan_env(monkeypatch, tmp_path, events)

    async def end_check():
        events.append(("end_check", bool(app.state.global_kill_flag.value)))

    monkeypatch.setattr(certify_checks, "end_check", end_check)
    monkeypatch.setattr(app_module, "end_check", end_check, raising=False)

    async def run():
        async with app_module.app_lifespan(app):
            pass

    asyncio.run(run())
    assert events == [("end_check", False), ("close", False)]
    assert app.state.global_kill_flag.value


def test_t_cert_345_a_camera_start_is_refused_until_the_check_ended(monkeypatch, tmp_path, logging_runtime):
    values_env(monkeypatch, tmp_path)
    from skellycam.api import certify_checks
    cameras = stand_in_cameras()
    result = []
    ended = threading.Event()
    job = SimpleNamespace(cancel=threading.Event(), packages={}, cancelled={}, drain_progress=lambda: None,
                          poll_result=lambda: ("start", ()) if ended.is_set() else None, is_alive=True, cameras=True,
                          end=lambda: None, record={}, pair=None, level="quick", progress_received=0,
                          worker=SimpleNamespace(exitcode=None))
    with installed(make_manager(cameras)) as manager, skellycam_app(cameras) as client:
        manager.job, manager.run = job, a_running_check()
        waiting = threading.Thread(target=lambda: result.append(asyncio.run(certify_checks.end_check())))
        waiting.start()
        time.sleep(0.5)
        assert waiting.is_alive()
        assert job.cancel.is_set()
        refused = apply(client)
        assert refused.status_code == 409 and refused.json()["detail"]["code"] == "quick-check-running"
        ended.set()
        waiting.join(10)
        assert not waiting.is_alive()
        assert manager.run is None and manager.job is None
        assert apply(client).status_code == 200


def test_t_cert_346_the_lifespan_with_the_real_flag_type_under_beartype(monkeypatch, tmp_path, logging_runtime):
    values_env(monkeypatch, tmp_path)
    from skellycam.api import certify_checks
    app_module, app = lifespan_env(monkeypatch, tmp_path, [])

    async def run():
        async with app_module.app_lifespan(app):
            manager = certify_checks.check_manager()
            assert isinstance(manager, certify_checks.SkellyCamCheckManager)
            for _ in range(200):
                if certify_checks.certification_state() is not None:
                    break
                await asyncio.sleep(0.05)
            assert certify_checks.certification_state() is not None
            assert manager.run is None

    asyncio.run(run())
    with pytest.raises(RuntimeError):
        certify_checks.check_manager()


def test_t_cert_347_a_connect_waits_for_the_first_good_status_read(monkeypatch, tmp_path, logging_runtime):
    values_env(monkeypatch, tmp_path)
    cameras = stand_in_cameras()
    reads = []

    def status():
        reads.append(1)
        if len(reads) == 1:
            raise OSError("the store cannot be read")
        from skellycam.certify_app.state import CertificationHost
        return CertificationHost(), (), None, ()

    with installed(make_manager(cameras, read_status=status)) as manager, skellycam_app(cameras) as client:
        for _ in range(2):  # before the first read, and after a read that raised
            refused = apply(client)
            assert refused.status_code == 409 and refused.json()["detail"]["code"] == "start-check-required"
            assert "still starting" in refused.json()["detail"]["message"]
            manager.refresh()
        assert apply(client).status_code == 200


def test_t_cert_349_the_refresh_loop_logs_an_error_and_goes_on(monkeypatch, tmp_path, caplog):
    values_env(monkeypatch, tmp_path)
    from skellycam.api import certify_checks
    monkeypatch.setattr(certify_checks, "REFRESH_SECONDS", 0.01)
    manager = make_manager(stand_in_cameras())
    passes = []

    def refresh():
        passes.append(bool(manager.global_kill_flag.value))
        if len(passes) == 1:
            raise RuntimeError("one bad pass")
        if len(passes) >= 3:
            manager.global_kill_flag.value = True  # the test ends the loop

    monkeypatch.setattr(manager, "refresh", refresh)
    with installed(manager), caplog.at_level(logging.ERROR, logger=certify_checks.__name__):
        asyncio.run(asyncio.wait_for(certify_checks.refresh_loop(manager.global_kill_flag), 5))
    assert passes == [False, False, False]  # the failed pass did not set the kill flag, and the loop went on
    assert any("one bad pass" in record.getMessage() or (record.exc_info and "one bad pass" in str(record.exc_info[1]))
               for record in caplog.records)


# - 22.5 item 2: the lock on an unseen platform [U Q1597] -


def test_t_cert_352_the_lock_on_an_unseen_platform(monkeypatch, tmp_path, logging_runtime):
    values_env(monkeypatch, tmp_path, relay=True)
    from skellycam.api import certify_checks
    from skellycam.certify_app import start_check
    cameras = stand_in_cameras()
    one_camera = {DEFAULT_CAMERA_ID: SimpleNamespace(name="Cam Zero")}

    def connect(detected_changes, detected, job=None) -> tuple[int, bool]:
        """A new manager (the copy reads the store only each 5 s) with the real `start_check_needed`: the code of an
        apply, and `start_required` of the state, after one status read (and the end of `job`)."""
        cameras.detected_changes, cameras.detected_cameras = detected_changes, detected
        with installed(make_manager(cameras, read_start_needed=None)) as manager, skellycam_app(cameras) as client:
            manager.refresh()
            if job is not None:
                manager.job, manager.run = job, a_running_check()
                manager.refresh()
            response = apply(client)
            if response.status_code == 409:
                assert response.json()["detail"]["code"] == "start-check-required"
                assert "must finish its system checks before cameras can start" in response.json()["detail"]["message"]
                assert client.post(DETECT).status_code != 409  # a Detect is not locked: it finds the cameras
            return response.status_code, certify_checks.certification_state()["start_required"]

    assert connect(None, {}) == (409, True)  # no Detect yet
    assert connect(1, one_camera) == (409, True)  # a camera is detected
    assert connect(1, {}) == (200, False)  # a Detect found no camera: no lock
    ended = SimpleNamespace(cancel=threading.Event(), packages={}, cancelled={}, drain_progress=lambda: None,
                            poll_result=lambda: ("start", (("skellycam", "pass", None),),
                                                 {"wedged_ids": None, "wedged_labels": [], "stopped_badly": False}),
                            is_alive=False, cameras=True, end=lambda: None, record={}, pair=None, level="quick",
                            progress_received=0, worker=SimpleNamespace(exitcode=0), cameras_only=False,
                            selected_cameras=None)
    assert connect(1, one_camera, job=ended) == (200, False)  # the start check ended: the app opens
    start_check.record_finished((("skellycam", "pass", None),))
    assert connect(1, one_camera) == (200, False)  # a seen platform: no lock


# - 22.3 items 6 and 7: a certify fault does not stop the camera app -


def test_t_cert_353_end_check_never_raises_and_the_camera_close_still_runs(monkeypatch, tmp_path, client,
                                                                          mock_global_kill_flag):
    values_env(monkeypatch, tmp_path)
    import skellycam.api.http.app.shutdown as shutdown_module
    from skellycam.api import certify_checks
    events = []

    async def close():
        events.append("close")
        return {}

    def broken():
        raise RuntimeError("the check child could not be reaped")

    monkeypatch.setattr(shutdown_module, "close_camera_groups_before_exit", close)
    monkeypatch.setattr(logging.Logger, "api", logging.Logger.info, raising=False)
    manager = make_manager(stand_in_cameras())
    monkeypatch.setattr(manager, "shutdown", broken)
    with installed(manager):
        asyncio.run(certify_checks.end_check())  # no exception
        assert client.get("/shutdown").status_code == 200
        deadline = time.monotonic() + 5
        while not mock_global_kill_flag.value and time.monotonic() < deadline:
            time.sleep(0.01)
    assert events == ["close"]
    assert mock_global_kill_flag.value


def test_t_cert_354_a_certify_read_fault_gives_null(monkeypatch, tmp_path):
    values_env(monkeypatch, tmp_path)
    from skellycam.api import certify_checks
    manager = make_manager(stand_in_cameras())
    manager.refresh()

    def broken(holds):
        raise RuntimeError("the certify state cannot be read")

    with installed(manager):
        assert certify_checks.certification_state() is not None
        monkeypatch.setattr(manager, "shared_state", broken)
        assert certify_checks.certification_state() is None


# - 22.6: the gate in the SkellyCam app [U Q1628, Q1629] -


def test_t_cert_371_the_app_turns_the_gate_on(monkeypatch, tmp_path, logging_runtime):
    """22.6, 2.5.1 item 1: the lifespan of an app with a worker registry turns the switch on with the check manager
    and off at its end; with no registry (no check manager, so no pop-up) it stays off."""
    values_env(monkeypatch, tmp_path, relay=True)
    import skellycam.core.camera_group.camera_group_manager as cgm_module
    app_module, app = lifespan_env(monkeypatch, tmp_path, [])
    seen = []

    async def run():
        async with app_module.app_lifespan(app):
            seen.append(cgm_module.get_or_create_camera_group_manager(app).ask_unchecked)

    asyncio.run(run())
    assert seen == [True]
    assert cgm_module._CAMERA_GROUP_MANAGER.ask_unchecked is False

    manager = CameraGroupManager(global_kill_flag=app.state.global_kill_flag, worker_registry=app.state.worker_registry)
    monkeypatch.setattr(cgm_module, "_CAMERA_GROUP_MANAGER", manager)
    del app.state.worker_registry
    seen.clear()

    async def run_with_no_registry():
        async with app_module.app_lifespan(app):
            seen.append(manager.ask_unchecked)

    asyncio.run(run_with_no_registry())
    assert seen == [False]


def test_t_cert_372_the_app_refuses_an_unchecked_model_until_not_now(monkeypatch, tmp_path, logging_runtime, record):
    """22.6, 2.5.1 items 3 to 5: an apply through the SkellyCam app gets 409 `camera-unchecked` and opens nothing;
    the same apply with "Not now" for the model passes the gate. `_create_and_start` is a stand-in: no camera opens."""
    from fastapi import FastAPI
    import skellycam.core.camera_group.camera_group_manager as cgm_module
    from skellycam.api import certify_checks
    from skellycam.certify_app.state import CertificationHost
    from skellycam.core.camera_group.camera_group import RequestRefused
    from skellycam.tests.capture.test_device_notifications import _config
    from skellycam.tests.certify.test_certify_gate import cam, model
    values_env(monkeypatch, tmp_path, relay=True)
    flag = multiprocessing.Value("b", False, lock=False)
    registry = WorkerRegistry(global_kill_flag=flag, worker_mode=WorkerMode.THREAD)
    manager = CameraGroupManager(global_kill_flag=flag, worker_registry=registry)
    # certify_checks.start takes the manager from its own import of get_or_create_camera_group_manager
    monkeypatch.setattr(cgm_module, "_CAMERA_GROUP_MANAGER", manager)
    camera = cam("u1")
    manager.detected_cameras = {camera.camera_id: camera}
    opens = []

    async def stand_in_open(camera_configs, extra_spares=0):
        opens.append(sorted(camera_configs))
        raise RequestRefused(409, {"code": "stand-in-open"})

    monkeypatch.setattr(manager, "_create_and_start", stand_in_open)
    monkeypatch.setattr(manager, "_check_request", lambda *_: ([], True))  # the content checks of 8.3
    app = FastAPI()
    app.state.global_kill_flag, app.state.worker_registry = flag, registry
    body = {"camera_configs": {camera.camera_id: _config(camera, 0).model_dump(mode="json")}}
    checks = certify_checks.start(app)
    try:
        checks.read_status = lambda: (CertificationHost(), (), None, ())
        checks.read_start_needed = lambda: False
        checks.refresh()  # a good status read and no lock
        with skellycam_app(manager) as client:
            refused = client.post(APPLY, json=body)
            assert refused.status_code == 409, refused.text
            assert refused.json()["detail"]["code"] == "camera-unchecked"
            assert [item["camera_ids"] for item in refused.json()["detail"]["models"]] == [[camera.camera_id]]
            assert opens == []
            passed = client.post(APPLY, json={**body, "unchecked": "not-now", "not_now_models": [model(camera)]})
            assert passed.json()["detail"]["code"] == "stand-in-open", passed.text
            assert opens == [[camera.camera_id]]
            assert manager.not_now_models == {(model(camera)["device"], camera.product)}
    finally:
        asyncio.run(certify_checks.stop(None))
    assert manager.ask_unchecked is False


@pytest.mark.parametrize("raises", [False, True], ids=["returns", "raises"])
def test_t_cert_373_each_job_passes_one_wedged_out_set(monkeypatch, tmp_path, raises):
    """22.6, 2.4 [U Q1604, Q1628]: certify and the `PackageRun` get the same new `wedged_out` set, so the ids that
    certify adds reach `camera_end["wedged_ids"]`, also after a raise."""
    values, shared = values_env(monkeypatch, tmp_path)
    sets = []

    def camera_certify(level, progress, cancel, **options):
        sets.append(options["wedged_out"])
        options["wedged_out"].add("c7")
        if raises:
            raise RuntimeError("the session raised")
        return {"id": f"r{len(sets)}", "package": {"name": "skellycam"}, "kind": level,
                "checks": [{"name": "detect", "result": "pass"}], "evidence": {"reasons": []}}

    for job in (values.start_check_job, values.full_check_job):
        _, _, camera_end = job(lambda message: None, threading.Event(), lambda certify, cameras=False: certify,
                               camera_certify=camera_certify)
        assert camera_end["wedged_ids"] == ["c7"]
        assert camera_end["stopped_badly"] is raises
    assert len(sets) == 2 and sets[0] is not sets[1]
    package = values._camera_run(lambda certify, cameras=False: certify, camera_certify)
    with contextlib.suppress(RuntimeError):
        package.certify("quick", lambda message: None, threading.Event(), ())
    assert sets[-1] is package.wedged_out


def test_t_cert_374_the_hook_holds_the_wedged_cameras(monkeypatch, tmp_path):
    """22.6 item 6 (6M27, Q1604): the ids of certify, else rule (a) for the wedged labels; after a stop that is not
    clean also each camera of the selected models (None: each camera; []: each camera, except after "Check now"
    [U Q1642]). The hold comes before `refresh_checked`, so a fault of the mark does not lose it."""
    values, shared = values_env(monkeypatch, tmp_path)
    cameras = stand_in_cameras()
    cameras.camera_ids_for_labels = MagicMock(
        side_effect=lambda labels: {"each"} if labels is None else {f"id-{label}" for label in labels})

    def hook(wedged_ids=None, wedged_labels=(), stopped_badly=False, selected=None) -> list:
        cameras.reset_mock()
        shared.current().cameras_checked({"wedged_ids": wedged_ids, "wedged_labels": list(wedged_labels),
                                          "stopped_badly": stopped_badly, "selected": selected})
        assert cameras.refresh_checked.called
        held = [call.args[0] for call in cameras.hold_hung.call_args_list]
        names = [call[0] for call in cameras.method_calls if call[0] in ("hold_hung", "refresh_checked")]
        assert names[-1] == "refresh_checked", names  # the hold first
        return held

    with installed(make_manager(cameras)) as manager:
        assert hook(wedged_ids=["c1"]) == [{"c1"}]
        assert not cameras.camera_ids_for_labels.called  # the ids of certify name the camera itself
        assert hook(wedged_labels=["L"]) == [{"id-L"}]
        assert hook(wedged_labels=["L"], stopped_badly=True, selected=["L2"]) == [{"id-L", "id-L2"}]
        assert hook(stopped_badly=True, selected=None) == [{"each"}]
        # "Run quick checks" with no unchecked model sends [] and checks each camera [U Q1642]; no run: the safe side
        assert hook(stopped_badly=True, selected=[]) == [{"each"}]
        manager.run = a_running_check()
        assert hook(stopped_badly=True, selected=[]) == [{"each"}]
        manager.run = a_running_check(cameras_only=True)  # "Check now" of no camera opened none
        assert hook(stopped_badly=True, selected=[]) == []
        manager.run = None
        assert hook(wedged_ids=[]) == []
        cameras.refresh_checked.side_effect = OSError("the record cannot be read")
        with pytest.raises(OSError):
            shared.current().cameras_checked({"wedged_ids": ["c3"], "wedged_labels": [], "stopped_badly": False,
                                              "selected": None})
        assert cameras.hold_hung.call_args.args[0] == {"c3"}


def test_t_cert_375_the_end_of_a_check_holds_the_cameras_in_the_real_manager(monkeypatch, tmp_path, record):
    """22.6 item 6: `refresh()` of the check manager runs the hook with the real camera group manager while `run` is
    still set: the wedged id of a clean end; after a crash each camera of the selected model, or of each model for
    no selection or for [] of "Run quick checks" [U Q1642]. The device list of rule (a) is a stand-in."""
    import skellycam.core.camera_group.camera_group_manager as cgm_module
    from skellycam.core.camera import identity
    from skellycam.tests.certify.test_certify_gate import BACKEND, cam
    values, shared = values_env(monkeypatch, tmp_path)
    monkeypatch.setattr(cgm_module, "detect_available_cameras", lambda **options: [])
    flag = multiprocessing.Value("b", False, lock=False)
    cameras = CameraGroupManager(global_kill_flag=flag,
                                 worker_registry=WorkerRegistry(global_kill_flag=flag, worker_mode=WorkerMode.THREAD))
    m1, m2, n1 = cam("m1", product_id=1), cam("m2", product_id=1), cam("n1", product_id=2)
    cameras.detected_cameras = {camera.camera_id: camera for camera in (m1, m2, n1)}
    label_of_m = identity.label(BACKEND, m1.vendor_id, m1.product_id, 0)
    hook = values._cameras_checked
    run_during_hook = []

    def watched(end):
        run_during_hook.append(manager.run is not None)
        hook(end)

    monkeypatch.setattr(values, "_cameras_checked", watched)

    def ended(result, selected, cameras_only=False):
        cameras.hung_camera_ids.clear()
        manager.job = SimpleNamespace(
            cancel=threading.Event(), packages={}, cancelled={}, drain_progress=lambda: None,
            poll_result=lambda: result, is_alive=False, cameras=True, end=lambda: None, record={}, pair=None,
            level="quick", progress_received=0, worker=SimpleNamespace(exitcode=1), cameras_only=cameras_only,
            selected_cameras=selected)
        manager.run = a_running_check(cameras_only)
        manager.refresh()
        assert manager.run is None
        return set(cameras.hung_camera_ids)

    with installed(make_manager(cameras)) as manager:
        monkeypatch.setattr(shared, "_app", None)  # the app of the patched hook
        clean = ("start", (("skellycam", "pass", None),),
                 {"wedged_ids": [m2.camera_id], "wedged_labels": [], "stopped_badly": False})
        assert ended(clean, [label_of_m]) == {m2.camera_id}
        assert ended(None, [label_of_m]) == {m1.camera_id, m2.camera_id}  # a crash: each camera of the model
        assert ended(None, None) == {m1.camera_id, m2.camera_id, n1.camera_id}
        assert ended(None, []) == {m1.camera_id, m2.camera_id, n1.camera_id}  # "Run quick checks", none unchecked
        assert ended(None, [], cameras_only=True) == set()  # "Check now" of no camera
    assert run_during_hook == [True, True, True, True, True]


def test_t_cert_373_no_relay_address_turns_the_gate_and_the_lock_off(monkeypatch, tmp_path, logging_runtime):
    """With no relay address certify is off: the start check never locks, and the pop-up gate stays off."""
    values_env(monkeypatch, tmp_path)
    from skellycam.certify_app import start_check
    assert start_check.start_check_needed() is False
