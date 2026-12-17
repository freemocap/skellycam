"""The values module of a fake second app, "CamApp", for the tests of `skellycam/certify_app/` (specs/certify.md 22.1
item 4, specs/shared-packages.md 5.5).

A host other than SkellyCam names its values module in `SKELLYCAM_CERTIFY_VALUES`. This module stands for such a host
(FreeMoCap): one package, no other store, no skellytracker. A spawn child of a check imports it by name, so it imports
only the standard library and the folder. `data_folder` is `CAMAPP_DATA_FOLDER`.
"""
import os
import uuid
from pathlib import Path
from types import SimpleNamespace

from skellycam.certify_app import start_check
from skellycam.certify_app.app import CertifyApp
from skellycam.certify_app.state import CertificationRun

KEY = "ubuntu-24.04-x86_64"
PLAN = {"package": "camapp", "seconds_estimate": 20, "total": 2, "risks": [], "downloads": [], "system_changes": [],
        "details": {"checks": ["detect", "record"]}}


def passes(level, progress, cancel, earlier):
    return {"schema": "skellycertify.report/1.13.0-alpha.2", "id": str(uuid.uuid4()), "kind": level,
            "package": {"name": "camapp"}, "created_utc": "2026-12-14T10:00:00Z",
            "checks": [{"name": "detect", "result": "pass"}], "evidence": {"valid": True, "reasons": []}}


def camapp_job(progress, cancel, wrap, **options):  # module-level: a check child imports it
    return start_check.run_start_check(progress, cancel, (start_check.PackageRun("camapp", passes, keep_report=True),))


def stand_in_manager() -> SimpleNamespace:
    """A check manager that records each start."""
    manager = SimpleNamespace(started=[], holds=(), cancel=lambda: None)

    def start(**options):
        manager.started.append(options)
        return CertificationRun(level=options.get("level", "quick"), seconds_estimate=options["seconds_estimate"])

    manager.start = start
    return manager


def certify_app(data_folder=None, manager=None, cameras=None) -> CertifyApp:
    manager = manager or stand_in_manager()
    cameras = cameras if cameras is not None else {"detected": True}
    return CertifyApp(
        name="camapp", display_name="CamApp",
        data_folder=data_folder or (lambda: Path(os.environ["CAMAPP_DATA_FOLDER"])),
        app_block=lambda: {"name": "camapp", "version": "1.0.0", "commit": None},
        host_block=lambda: {"os": {"key": KEY, "label": "Ubuntu 24.04"}}, versions=lambda: {"camapp": "1.0.0"},
        own_identity=lambda full: ({"name": "camapp", "version": "1.0.0", "commit": None, "tree_modified": None}, [], {}),
        interrupted_media=lambda checks: [], own_reason_texts={}, exception_text="The check stopped.",
        stores=lambda: {}, relay_url="", relay_url_env_var="CAMAPP_CERTIFY_RELAY_URL",
        relay_repository="example/camapp-reports", has_checks=lambda: True, jobs={"quick": camapp_job},
        plans=lambda level, **options: (PLAN,), manager=lambda: manager, holds=lambda: manager.holds,
        hung_cameras=lambda: [], wedged_cameras=lambda: {}, lock_condition=lambda: cameras["detected"])


def app_name_in_child(answers) -> None:  # module-level: a spawn child imports it
    from skellycam.certify_app.app import current
    answers.put(current().name)
