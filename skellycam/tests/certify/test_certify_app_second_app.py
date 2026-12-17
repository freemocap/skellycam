"""The shared certify folder `skellycam/certify_app` with the values of a second app that is not SkellyCam.

These tests use the fake second app "CamApp" (`camapp_values.py`). CamApp has one package and no other store. Each test
checks that the folder takes a value from CamApp: its name, its data folder, its platform key, its versions, its lock,
its relay values, its plans, its job and its texts. The tests came from FreeMoCap `freemocap/tests/test_certify_app_second_app.py`
at `0766df7b`.
"""
import json
import multiprocessing
import threading
from typing import get_type_hints

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from skellycam.certify_app import relay, report_store, start_check
from skellycam.certify_app.quick_check import CheckManager, StartRefused
from skellycam.certify_app.state import CertificationHost, CertifyState, PipelineHold, to_plain
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.tests.certify.camapp_values import KEY, camapp_job, passes

FLAG = multiprocessing.Value("b", False, lock=False)  # skellycam's kill flag has no lock: beartype must take it


def test_t_cert_417_the_start_check_of_a_second_app_is_recorded_under_its_name_platform_and_folder(camapp):
    assert start_check.start_check_needed() is True
    assert camapp_job(lambda message: None, threading.Event(), None)[:2] == ("start", (("camapp", "pass", None),))
    record = json.loads((camapp.folder / "certify" / "start-check.json").read_text(encoding="utf-8"))
    assert (record["platform"], record["results"], record["versions"]) == (KEY, [["camapp", "pass", None]],
                                                                          {"camapp": "1.0.0"})
    assert start_check.stored_record() == (KEY, True)
    assert start_check.start_check_needed() is False and start_check.start_check_needed(full=True) is False
    (row,) = report_store.pending_reports()
    assert row["package"] == "camapp" and (camapp.folder / "certify" / "reports" / f"{row['report_id']}.json").exists()
    assert [item["report_id"] for item in relay.hand_in_reports()] == [row["report_id"]]  # no other store


def test_t_cert_418_the_lock_is_an_option_with_a_condition_of_the_app(camapp):
    """CamApp locks only while a camera is detected; an app can turn the lock off. The full benchmark's gate stays."""
    assert start_check.start_check_needed() is True
    camapp.cameras["detected"] = False
    assert start_check.start_check_needed() is False and start_check.start_check_needed(full=True) is True
    camapp.cameras["detected"] = True
    camapp.replace(lock_on_new_platform=False)
    assert start_check.start_check_needed() is False and start_check.start_check_needed(full=True) is True
    camapp.replace(lock_on_new_platform=True, reviewed_rows=({"platform": KEY, "kind": "full"},))
    assert start_check.start_check_needed() is False


def test_t_cert_419_the_relay_values_are_the_apps(camapp, monkeypatch):
    monkeypatch.delenv("CAMAPP_CERTIFY_RELAY_URL")
    assert relay.relay_url() == "" and relay.reporting_enabled() is False
    monkeypatch.setenv("CAMAPP_CERTIFY_RELAY_URL", "http://127.0.0.1:9/")
    assert relay.relay_url() == "http://127.0.0.1:9" and relay.reporting_enabled() is True
    assert relay.issue_url_or_none("https://github.com/example/camapp-reports/issues/4") is not None
    assert relay.issue_url_or_none("https://github.com/domisjustanumber/skellycertify/issues/4") is None


def test_t_cert_420_a_refusal_names_the_app_and_its_claim_kinds(camapp):
    flag = multiprocessing.Value("b", False, lock=False)  # skellycam's kill flag has no lock: beartype must take it
    manager = CheckManager(global_kill_flag=flag, worker_registry=WorkerRegistry(global_kill_flag=flag,
                                                                                 worker_mode=WorkerMode.PROCESS),
                           read_status=lambda: (CertificationHost("h", "Ubuntu 24.04"), (), None, ()))
    with pytest.raises(StartRefused) as refused:
        manager.refuse_pipeline_start("cameras")
    assert refused.value.detail["message"] == "CamApp is still starting; try again in a moment."
    manager.refresh()  # the first status read: the start check is needed here
    with pytest.raises(StartRefused) as refused:
        manager.refuse_pipeline_start("realtime")
    assert refused.value.detail["message"] == "CamApp must finish its system checks before processing can start."
    camapp.replace(gated_kinds={"cameras": "the cameras"})
    manager.refuse_pipeline_start("realtime")  # not a kind of CamApp's lock
    state = manager.shared_state((PipelineHold("cameras", "c1"),))
    assert isinstance(state, CertifyState) and state.start_required and state.gpu_held_by == (PipelineHold("cameras", "c1"),)


def test_t_cert_421_each_parameter_that_takes_the_apps_kill_flag_takes_a_flag_with_no_lock():
    """skellycam makes its kill flag with `Value("b", False, lock=False)`, a ctypes value, not a `Synchronized`."""
    from beartype.door import is_bearable

    from skellycam.certify_app import quick_check
    flag = multiprocessing.Value("b", False, lock=False)
    for function in (quick_check._backend_beats, quick_check.CheckJob.create, quick_check.CheckJob._run, CheckManager):
        assert is_bearable(flag, get_type_hints(function)["global_kill_flag"]), function


def test_t_cert_422_the_routes_give_the_apps_plans_and_start_its_job(camapp):
    from skellycam.certify_app.quick_check_router import quick_check_router
    app = FastAPI()
    app.include_router(quick_check_router)
    client = TestClient(app)
    assert client.get("/certify/start_check/plan").json()["packages"][0]["checks"] == ["detect", "record"]
    answer = client.post("/certify/start_check")
    assert answer.status_code == 202 and answer.json()["seconds_estimate"] == 20
    (options,) = camapp.manager.started
    assert options["pair"] is None and options["holds"]() == () and options["blender_exe_path"] is None
    camapp.replace(hung_cameras=lambda: ["2"])
    answer = client.post("/certify/start_check")
    assert answer.status_code == 409 and answer.json()["detail"]["message"].endswith("start CamApp again.")
    camapp.replace(hung_cameras=lambda: [], wedged_cameras=lambda: {"7": ("", "hung")})
    answer = client.post("/certify/start_check")
    assert answer.status_code == 409 and answer.json()["detail"]["code"] == "camera-wedged"


def wedges(level, progress, cancel, earlier):
    return {**passes(level, progress, cancel, earlier), "cleanup": [
        {"name": "release:cam.v4l2.046d-085c.0", "result": "fail", "reason": "camera-wedged", "module": "C922"}]}


def test_t_cert_423_check_now_of_a_second_app_writes_no_record_and_lists_its_models_and_its_wedged_cameras(camapp):
    """FreeMoCap ADR-E9BT: CamApp's unchecked models in the state, its camera-only run, and its end hook."""
    model = {"device": "046d:085c", "product": None, "name": "C922", "label": "cam.v4l2.046d-085c.0",
             "camera_ids": ["c"], "not_now": False}
    ended = []
    camapp.replace(unchecked_cameras=lambda: [model], cameras_checked=ended.append)
    held = {"c"}
    result = start_check.run_start_check(None, threading.Event(), (
        start_check.PackageRun("camapp", wedges, keep_report=True, cameras=True, wedged_out=held),), only_cameras=True)
    assert not (camapp.folder / "certify" / "start-check.json").exists()
    assert result[2] == {"wedged_ids": ["c"], "wedged_labels": ["cam.v4l2.046d-085c.0"], "stopped_badly": False}
    manager = CheckManager(global_kill_flag=FLAG, worker_registry=WorkerRegistry(global_kill_flag=FLAG, worker_mode=WorkerMode.PROCESS),
                           read_status=lambda: (CertificationHost(), (), None, ()), read_start_needed=lambda: False)
    manager.refresh()
    assert to_plain(manager.shared_state(()))["unchecked_cameras"] == [model]
    CheckManager._cameras_checked(["cam.v4l2.046d-085c.0"], result)
    assert ended == [{**result[2], "selected": ["cam.v4l2.046d-085c.0"]}]
