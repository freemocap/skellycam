"""The values module of the host and the reporting switch of `skellycam/certify_app/` (T-CERT-411 to T-CERT-416,
`specs/certify.md` 22.2, 22.3 and 22.7).

No test sends a request to the relay: an address that reporting needs is `http://127.0.0.1:9`, where no server
answers, and no test here sends a report.
"""
from __future__ import annotations

import multiprocessing
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest

import skellycam

ROOT = Path(skellycam.__file__).resolve().parents[1]
CAMAPP = "skellycam.tests.certify.camapp_values"
NO_SERVER = "http://127.0.0.1:9"
PLAN = {"package": "skellycam", "seconds_estimate": 30, "total": 3, "downloads": [], "details": {"checks": []}}


@pytest.fixture
def shared(monkeypatch):
    from skellycam.certify_app import app
    monkeypatch.setattr(app, "_app", None)
    monkeypatch.delenv("SKELLYCAM_CERTIFY_VALUES", raising=False)
    return app


def test_t_cert_411_the_variable_names_the_values_module_also_in_a_spawn_child(shared, monkeypatch):
    from skellycam.tests.certify.camapp_values import app_name_in_child
    assert shared.current().name == "skellycam"  # no variable: `<root>.certify_values`
    monkeypatch.setattr(shared, "_app", None)
    monkeypatch.setenv("SKELLYCAM_CERTIFY_VALUES", "")
    assert shared.current().name == "skellycam"  # an empty value is no value
    monkeypatch.setattr(shared, "_app", None)
    monkeypatch.setenv("SKELLYCAM_CERTIFY_VALUES", CAMAPP)
    app = shared.current()
    assert (app.name, app.display_name) == ("camapp", "CamApp") and shared.current() is app
    assert shared.INTERFACE_VERSION == 4
    context = multiprocessing.get_context("spawn")
    answers = context.Queue()
    child = context.Process(target=app_name_in_child, args=(answers,))
    child.start()
    try:
        assert answers.get(timeout=60) == "camapp"
    finally:
        child.join(30)
    assert child.exitcode == 0


@pytest.mark.parametrize("module", ["skellycam.tests.certify.no_such_values", "skellycam.tests.certify.camapp_values.x"])
def test_t_cert_412_a_values_module_that_does_not_import_raises_with_no_fall_back(shared, monkeypatch, module):
    monkeypatch.setenv("SKELLYCAM_CERTIFY_VALUES", module)
    with pytest.raises(ImportError):
        shared.current()
    assert shared._app is None
    with pytest.raises(ImportError):  # the next use raises again: no `skellycam.certify_values` in between
        shared.current()


def test_t_cert_413_the_relay_address_comes_from_the_variable_else_from_the_ignored_file(shared, monkeypatch,
                                                                                         tmp_path):
    import skellycam.certify_values as values
    from skellycam.certify_app import relay
    assert values.RELAY_URL_FILE == ROOT / "skellycam" / "certify_relay_url.txt"
    address = tmp_path / "certify_relay_url.txt"
    monkeypatch.setattr(values, "RELAY_URL_FILE", address)
    monkeypatch.delenv("SKELLYCAM_CERTIFY_RELAY_URL")
    assert values._relay_url_from_file() == "" and values.certify_app().relay_url == ""  # no file: off
    assert relay.relay_url() == "" and relay.reporting_enabled() is False
    address.write_text(f"  {NO_SERVER}/ \n", encoding="utf-8")
    monkeypatch.setattr(shared, "_app", None)
    assert values._relay_url_from_file() == f"{NO_SERVER}/" and values.certify_app().relay_url == f"{NO_SERVER}/"
    assert relay.relay_url() == NO_SERVER and relay.reporting_enabled() is True
    monkeypatch.setenv("SKELLYCAM_CERTIFY_RELAY_URL", "")  # an empty variable turns reporting off over the file
    assert relay.relay_url() == "" and relay.reporting_enabled() is False
    monkeypatch.setenv("SKELLYCAM_CERTIFY_RELAY_URL", "http://127.0.0.1:8/")
    assert relay.relay_url() == "http://127.0.0.1:8"
    address.write_text("", encoding="utf-8")
    monkeypatch.setattr(shared, "_app", None)
    monkeypatch.delenv("SKELLYCAM_CERTIFY_RELAY_URL")
    assert relay.reporting_enabled() is False  # an empty file: off


def test_t_cert_414_git_ignores_the_address_file_and_the_build_takes_it_only_when_it_exists():
    ignored = subprocess.run(["git", "check-ignore", "-q", "skellycam/certify_relay_url.txt"], cwd=ROOT)
    assert ignored.returncode == 0
    spec = (ROOT / "skellycam.spec").read_text(encoding="utf-8")
    assert '"skellycam.certify_values"' in spec
    assert "certify_relay_url.txt" in spec and "os.path.isfile(relay_file)" in spec
    workflow = (ROOT / ".github" / "workflows" / "build-installers-pyinstaller.yml").read_text(encoding="utf-8")
    assert "${{ vars.CERTIFY_RELAY_URL }}" in workflow and '> skellycam/certify_relay_url.txt' in workflow
    assert workflow.index("certify_relay_url.txt") < workflow.index("pyinstaller ./skellycam.spec")


def reporting_routes(client) -> dict:
    return {"hand_in": client.get("/skellycam/certify/hand_in"),
            "send": client.post("/skellycam/certify/hand_in/send", json={"report_ids": [], "sha256": "0" * 64}),
            "full plan": client.get("/skellycam/certify/full_benchmark/plan"),
            "full start": client.post("/skellycam/certify/full_benchmark", json={"remove_data": False})}


def test_t_cert_415_reporting_off_refuses_the_hand_in_and_the_full_benchmark_only(shared, monkeypatch, client,
                                                                                  mock_camera_group_manager):
    from skellycam.tests.certify.test_certify_app_screens import installed, make_manager
    monkeypatch.setattr(skellycam, "certify_plan", lambda level, **_: dict(PLAN))
    mock_camera_group_manager.closed_failures, mock_camera_group_manager.hung_camera_ids = {}, set()
    mock_camera_group_manager.unchecked_models = MagicMock(return_value=[])  # the shared mock gives a MagicMock
    with installed(make_manager(mock_camera_group_manager)) as manager:
        for name, answer in reporting_routes(client).items():
            assert answer.status_code == 409, name
            assert answer.json()["detail"]["code"] == "reporting-off", name
        assert client.get("/skellycam/certify/start_check/plan").status_code == 200
        manager.refresh()
        assert manager.shared_state(()).reporting_enabled is False


def test_t_cert_416_reporting_on_admits_the_routes_and_the_state_says_so(shared, monkeypatch, client,
                                                                         mock_camera_group_manager):
    from skellycam.tests.certify.test_certify_app_screens import installed, make_manager
    monkeypatch.setenv("SKELLYCAM_CERTIFY_RELAY_URL", NO_SERVER)
    monkeypatch.setattr(skellycam, "certify_plan", lambda level, **_: dict(PLAN))
    mock_camera_group_manager.closed_failures, mock_camera_group_manager.hung_camera_ids = {}, set()
    mock_camera_group_manager.unchecked_models = MagicMock(return_value=[])  # the shared mock gives a MagicMock
    with installed(make_manager(mock_camera_group_manager)) as manager:
        assert client.get("/skellycam/certify/hand_in").status_code == 200
        plan = client.get("/skellycam/certify/full_benchmark/plan")
        assert plan.status_code == 200 and plan.json()["packages"][0]["package"] == "skellycam"
        manager.refresh()
        assert manager.shared_state(()).reporting_enabled is True
