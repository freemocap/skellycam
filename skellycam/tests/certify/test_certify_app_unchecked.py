"""The pop-up of an unchecked camera model in `skellycam/certify_app/`, the server side (ADR-E9BT), with the fake second
app "CamApp" (specs/certify.md 22.1 item 4, specs/shared-packages.md 5.5). The tests came from FreeMoCap
`freemocap/tests/test_unchecked_cameras.py` at `0766df7b`.

The tests cover the unchecked models in the state, "Check now" (a start check of the camera part only, which writes no
start check record), the wedged cameras that a run gives back, and the order of the reap of an ended run (the hold is
in place before `run` clears). No camera opens, and no test calls the real `skellycam.certify`. The last test reads the
unchecked models of the real `CameraGroupManager` of SkellyCam with a stand-in detection and a stand-in record: it
reads no device.
"""
import dataclasses
import multiprocessing
import threading
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry

from skellycam.certify_app import app as app_module
from skellycam.certify_app import quick_check, start_check
from skellycam.certify_app.quick_check import CheckManager, StartRefused
from skellycam.certify_app.quick_check_router import quick_check_router
from skellycam.certify_app.state import (
    CertificationHost,
    CertificationRun,
    StartCheckCamera,
    StartCheckResult,
    UncheckedCamera,
    to_plain,
)
from skellycam.tests.certify.certify_app_start_check_stand_ins import start_check_job

LABEL, TWIN = "cam.media-foundation.046d-085c.0", "cam.media-foundation.046d-085c.1"
MODEL = {"device": "046d:085c", "product": "C922 Pro Stream Webcam", "name": "Logitech C922", "label": LABEL,
         "camera_ids": ["a", "b"], "not_now": True}


FLAG = multiprocessing.Value("b", False, lock=False)  # skellycam's kill flag has no lock: beartype must take it


@pytest.fixture
def base(camapp):
    return camapp.folder


def _values(monkeypatch, **changes):
    monkeypatch.setattr(app_module, "_app", dataclasses.replace(app_module.current(), **changes))


def _manager(**fields) -> CheckManager:
    manager = CheckManager(global_kill_flag=FLAG, worker_registry=WorkerRegistry(global_kill_flag=FLAG, worker_mode=WorkerMode.PROCESS),
                           read_status=lambda: (CertificationHost(), (), None, ()), read_start_needed=lambda: False,
                           **fields)
    manager._start_needed = False
    return manager


# - the state -

def test_t_cert_530_the_state_lists_each_unchecked_model_with_its_label_and_not_now(base, monkeypatch):
    _values(monkeypatch, unchecked_cameras=lambda: [MODEL])
    manager = _manager()
    manager.refresh()
    state = manager.shared_state(())
    assert state.unchecked_cameras == (UncheckedCamera("046d:085c", "C922 Pro Stream Webcam", "Logitech C922", LABEL,
                                                       ("a", "b"), True),)
    assert to_plain(state)["unchecked_cameras"] == [MODEL] and to_plain(state)["camera_results"] == []


def test_t_cert_531_the_default_value_lists_no_model(base, monkeypatch):
    monkeypatch.setattr(app_module, "_app", dataclasses.replace(app_module.current(),
                                                                unchecked_cameras=app_module.CertifyApp.unchecked_cameras))
    manager = _manager()
    manager.refresh()
    assert manager.shared_state(()).unchecked_cameras == ()


# - the start route -

PLANS = ({"package": "skellycam", "seconds_estimate": 30, "total": 2, "downloads": [],
          "details": {"checks": ["detect"], "unchecked": [{"label": LABEL, "name": "Logitech C922", "device": "046d:085c",
                                                           "product": None}]}},
         {"package": "camapp", "seconds_estimate": 60, "total": 9, "downloads": []})


@pytest.mark.parametrize("body", [{}, {"cameras": []}, {"cameras": [LABEL]}, {"cameras": [LABEL], "only_cameras": True}])
def test_t_cert_532_the_start_route_passes_the_cameras_to_the_plan_and_to_the_job(camapp, monkeypatch, body):
    planned, started = [], []
    manager = SimpleNamespace(start=lambda **options: started.append(options) or CertificationRun(
        seconds_estimate=options["seconds_estimate"], cameras_only=options["only_cameras"]))
    _values(monkeypatch, plans=lambda level, **options: planned.append(options) or PLANS, manager=lambda: manager,
            holds=lambda: (), hung_cameras=lambda: [], wedged_cameras=lambda: {})
    app = FastAPI()
    app.include_router(quick_check_router)
    client = TestClient(app)
    response = client.post("/certify/start_check", json=body)
    assert response.status_code == 202, response.text
    only = body.get("only_cameras", False)
    assert planned[-1]["cameras"] == body.get("cameras") and started[0]["cameras"] == body.get("cameras")
    assert started[0]["only_cameras"] is only and response.json()["cameras_only"] is only
    assert response.json()["seconds_estimate"] == (30 if only else 90), "a camera-only run takes the camera plan's estimate"
    plan = client.get("/certify/start_check/plan").json()["packages"]
    assert plan[0]["unchecked"] == [{"label": LABEL, "name": "Logitech C922"}] and plan[1]["unchecked"] == []


# - the run in the check's child -

def _report(*cleanup, reasons=()):
    return {"checks": [{"name": "detect", "result": "pass"}], "cleanup": list(cleanup), "evidence": {"reasons": list(reasons)}}


def _release(label, reason="camera-wedged"):
    return {"name": f"release:{label}", "result": "fail", "reason": reason, "module": "Logitech C922"}


def test_t_cert_533_check_now_runs_only_the_camera_part_and_keeps_the_start_check_record(base):
    record = start_check.record_path()
    record.parent.mkdir(parents=True)
    record.write_bytes(b'{"format": 2, "platform": "windows-11-x86_64", "results": [["camapp", "pass", null]]}')
    before = record.read_bytes()
    ran = []

    def package(name, cameras=False):
        return start_check.PackageRun(name, lambda level, progress, cancel, earlier: ran.append(name) or _report(),
                                      cameras=cameras)
    result = start_check.run_start_check(None, threading.Event(), (
        package("skellycam", cameras=True), package("camapp"), package("skellytracker")), only_cameras=True)
    assert ran == ["skellycam"] and result[:2] == ("start", (("skellycam", "pass", None),))
    assert record.read_bytes() == before


@pytest.mark.parametrize("ending", ["return", "raise", "cancel", "stopped"])
def test_t_cert_534_the_ids_that_certify_left_wedged_come_back_in_the_result_and_in_no_file(base, ending):
    cancel, given = threading.Event(), {}

    def camera(level, progress, cancel_, *, wedged_out, cameras, **options):
        given["cameras"] = cameras
        wedged_out.add("camera-id-a")  # certify fills the set in place, also before a raise
        if ending == "raise":
            raise OSError("C:/private")
        if ending == "cancel":
            cancel.set()
            return _report(reasons=["cancelled"])
        return _report(_release(LABEL), _release(TWIN, "camera-not-restored"),
                       reasons=["timed-out"] if ending == "stopped" else [])
    result = start_check_job(lambda message: None, cancel, ui_remote=False, cameras=[LABEL], only_cameras=True,
                             camera_certify=camera)
    assert given["cameras"] == [LABEL]
    assert result[2] == {"wedged_ids": ["camera-id-a"],
                         "wedged_labels": [LABEL] if ending in ("return", "stopped") else [],
                         "stopped_badly": ending in ("raise", "stopped")}
    assert not start_check.record_path().exists()
    assert not any("camera-id-a" in path.read_text(encoding="utf-8", errors="replace")
                   for path in base.rglob("*") if path.is_file()), "the ids never go in a report or a record"


def test_t_cert_535_the_dialog_names_each_wedged_camera_with_its_label():
    report = {**_report(_release(LABEL), _release(TWIN, "camera-not-restored")),
              "summary": [{"group": "camera", "name": "Logitech C922", "device": "046d:085c", "result": "pass"}]}
    assert start_check.camera_presentation(report) == ("warning", (StartCheckCamera("Logitech C922", "camera-wedged", LABEL),))


# - the end of a run in the backend -

class FakeJob:
    """An ended check job: its result, and an `end()` that can block or raise."""

    def __init__(self, result, *, level="quick", cameras_only=False, selected=None, end=lambda: None, pair=None):
        self.result, self._end, self.ended = result, end, 0
        self.pair, self.level, self.cameras_only, self.selected_cameras = pair, level, cameras_only, selected
        self.record, self.worker, self.cancel = {"level": level}, SimpleNamespace(exitcode=1), threading.Event()
        self.packages, self.cancelled, self.progress_received, self.is_alive = {}, {}, 0, False

    def poll_result(self):
        result, self.result = self.result, None
        return result

    def drain_progress(self):
        return None

    def end(self):
        self.ended += 1
        self._end()


@pytest.fixture
def no_crash_record(monkeypatch):
    monkeypatch.setattr(quick_check.crash_record, "recover", lambda *args: None)
    monkeypatch.setattr(quick_check.crash_record, "remove", lambda: None)


def _ended(job, monkeypatch, hook=None):
    calls = []
    _values(monkeypatch, cameras_checked=hook or calls.append)
    manager = _manager()
    manager.job, manager.run = job, CertificationRun(level=job.level, cameras_only=job.cameras_only)
    return manager, calls


CAMERA_END = {"wedged_ids": ["camera-id-a"], "wedged_labels": [LABEL], "stopped_badly": False}


def test_t_cert_536_a_camera_only_run_ends_in_camera_results_and_leaves_the_start_check_alone(base, monkeypatch, no_crash_record):
    manager, _ = _ended(FakeJob(("start", (("skellycam", "pass", None),), CAMERA_END), cameras_only=True), monkeypatch)
    manager._start_needed = True
    manager.refresh()
    assert manager.camera_results == (StartCheckResult("skellycam", "pass"),)
    assert manager.start_results == () and not manager.start_released and manager.run is None


@pytest.mark.parametrize(("job", "end"), [
    (FakeJob(("start", (("skellycam", "pass", None),), CAMERA_END), cameras_only=True, selected=[LABEL]),
     {**CAMERA_END, "selected": [LABEL]}),
    (FakeJob(("full", (("skellycam", "pass", None, ()),), {**CAMERA_END, "stopped_badly": True}), level="full"),
     {**CAMERA_END, "selected": None, "stopped_badly": True}),
    (FakeJob(("crashed", "exit-code-1"), selected=[LABEL]),  # the child crashed: no ids
     {"wedged_ids": None, "wedged_labels": [], "selected": [LABEL], "stopped_badly": True}),
    (FakeJob(("error", "TypeError"), selected=[]), {"wedged_ids": None, "wedged_labels": [], "selected": [], "stopped_badly": True}),
])
def test_t_cert_537_each_run_with_a_camera_part_calls_the_hook_once_with_what_it_left_wedged(base, monkeypatch, no_crash_record,
                                                                                    job, end):
    manager, calls = _ended(job, monkeypatch)
    manager.refresh()
    manager.refresh()
    assert calls == [end] and job.ended == 1


def test_t_cert_538_the_check_of_one_ep_has_no_camera_part(base, monkeypatch, no_crash_record):
    from skellycam.certify_app.state import CertificationPair
    manager, calls = _ended(FakeJob(("pass", None), pair=CertificationPair("dml", "gpu")), monkeypatch)
    manager.refresh()
    assert calls == [] and manager.run is None


def test_t_cert_539_the_run_stays_set_until_the_child_ended_and_the_cameras_are_held(base, monkeypatch, no_crash_record):
    """While `end()` waits for the child, which can still hold a camera, each camera apply is refused and the hook
    has not run; then the hook runs, then `run` clears. A second refresh meanwhile reaps nothing."""
    entered, release, order = threading.Event(), threading.Event(), []

    def end():
        entered.set()
        assert release.wait(5)
    job = FakeJob(("start", (("skellycam", "pass", None),), CAMERA_END), cameras_only=True, end=end)
    manager, _ = _ended(job, monkeypatch, hook=lambda end: order.append(("hook", manager.run is not None)))
    reaper = threading.Thread(target=manager.refresh)
    reaper.start()
    try:
        assert entered.wait(5)
        assert manager.run is not None and order == []
        with pytest.raises(StartRefused) as refused:
            manager.claim("cameras")
        assert refused.value.detail["code"] == "quick-check-running"
        manager.refresh()
    finally:
        release.set()
        reaper.join(5)
    assert order == [("hook", True)] and manager.run is None and job.ended == 1


@pytest.mark.parametrize("fault", ["end", "hook"])
def test_t_cert_540_a_raise_in_the_end_or_in_the_hook_still_clears_the_run(base, monkeypatch, no_crash_record, fault):
    def raises(*args):
        raise RuntimeError("broken")
    job = FakeJob(("start", (("skellycam", "pass", None),), CAMERA_END), end=raises if fault == "end" else lambda: None)
    manager, _ = _ended(job, monkeypatch, hook=raises if fault == "hook" else None)
    if fault == "end":
        with pytest.raises(RuntimeError):
            manager.refresh()
    else:
        manager.refresh()  # the hook's error is logged; the run ends
    assert manager.run is None and manager.job is None


# - the unchecked models of SkellyCam's real gate, with a stand-in detection and a stand-in record (no device is read) -

@pytest.fixture
def real_gate(monkeypatch):
    """SkellyCam's real `CameraGroupManager` with the switch on, one detected stand-in camera of an unchecked model, an
    empty record of checked models, and no device list."""
    from unittest.mock import MagicMock
    from skellycam.core.camera.capture import camera_checks
    from skellycam.core.camera_group import camera_group_manager as manager_module
    from skellycam.core.certify import catalog
    from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo
    record = SimpleNamespace(rows=[])
    monkeypatch.setattr(camera_checks, "read_rows", lambda path=None: list(record.rows))
    monkeypatch.setattr(camera_checks, "read_evidence", lambda path=camera_checks.EVIDENCE_PATH: [])
    monkeypatch.setattr(manager_module, "detect_available_cameras", lambda **kwargs: [])
    registry = MagicMock(spec=WorkerRegistry)
    registry.heartbeat_timestamp = multiprocessing.Value("d", 0.0)
    manager = manager_module.CameraGroupManager(global_kill_flag=multiprocessing.Value("b", False), worker_registry=registry)
    camera = CameraDeviceInfo(index=0, name="stand-in", path="stand-in", backend=catalog.system_backend(),
                              vendor_id=0xFEED, product_id=1, product="Stand-in Cam", modes_read=True)
    manager.detected_cameras = {camera.camera_id: camera}
    manager.ask_unchecked = True
    row = dict(device=catalog.device_key(camera), product=camera.product, backend=catalog.system_backend(), level="quick",
               os_key=camera_checks.current_os_key(), abi=camera_checks.current_abi(),
               platform=camera_checks.current_platform())
    return SimpleNamespace(manager=manager, camera=camera, record=record, row=row,
                           model={"device": catalog.device_key(camera), "product": camera.product})


def test_t_cert_541_the_state_lists_the_unchecked_models_of_skellycams_real_manager(base, monkeypatch, real_gate):
    _values(monkeypatch, unchecked_cameras=real_gate.manager.unchecked_models)
    (camera,) = quick_check.unchecked_cameras()
    assert (camera.device, camera.product, camera.camera_ids, camera.not_now) == (
        real_gate.model["device"], "Stand-in Cam", (real_gate.camera.camera_id,), False)
    assert camera.label.startswith("cam.") and camera.name
    real_gate.record.rows.append(real_gate.row)
    real_gate.manager.refresh_checked()
    assert quick_check.unchecked_cameras() == (), "a check that wrote its row leaves the list"
