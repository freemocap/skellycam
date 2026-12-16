"""SkellyCam's values for the shared certify folder `skellycam/certify_app` (`CertifyApp`, `certify_app.app.current`).

The folder is a copy of FreeMoCap (`tools/certify_copy.py`, `specs/certify.md` 22.1); this module is SkellyCam's own
(22.2). The folder reads it in each process, also in the spawn child of a check, so the heavy parts are imported only
inside the functions that need them.
"""
from functools import cache
from pathlib import Path

import skellycam
from skellycam.certify_app.app import CertifyApp


def _data_folder() -> str:
    from skellycam.system.default_paths import get_default_skellycam_base_folder_path
    return get_default_skellycam_base_folder_path()


def _version() -> str:
    from skellycam.core.certify.run import _version
    return _version()


@cache  # the status refresh reads it every few seconds; it does not change while the server runs
def _host_block() -> dict:
    from skellycam.core.certify.run import _host
    return _host()


@cache
def _platform_key() -> str | None:
    return skellycam.platform_key()


def _app_block() -> dict:
    from skellycam.core.certify.run import BUILD_INFO, build_values
    return {"name": "skellycam", "version": _version(), "commit": build_values(BUILD_INFO)[0]}


def _own_identity(full: bool) -> tuple:
    """`(package, evidence reasons, details)` as `run._report` makes them (T-CERT-348 keeps the two equal)."""
    from skellycam.core.certify.run import BUILD_INFO, build_values, evidence_reasons
    version = _version()
    commit, tree_modified, _, tree_read, rule_sha256 = build_values(BUILD_INFO)
    tree_check = "none" if tree_modified is None else "git" if tree_read == "git" else "build-file"
    package = {"name": "skellycam", "version": version, "commit": commit, "tree_modified": tree_modified,
               "tree_check": tree_check}
    if tree_read in ("git", "no-rule"):
        package["tree_rule"] = rule_sha256
    return package, evidence_reasons(version, commit, tree_modified, tree_check, []), {}


def _check_manager():
    from skellycam.api.certify_checks import check_manager
    return check_manager()


def _holds() -> tuple:
    from skellycam.api.certify_checks import holds
    return holds()


def _cameras():
    return _check_manager().camera_group_manager


def _camera_detected() -> bool:
    """The lock condition (22.5 item 2): false only after a Detect of this server found no camera."""
    # Before the first Detect, and while one runs, it locks: the copy reads it only each 5 s, so a condition that
    # waited for a found camera would admit a Connect in the seconds after the first Detect.
    manager = _cameras()
    return manager.detected_changes is None or manager.detect_lock.locked() or bool(manager.detected_cameras)


def _hung_cameras() -> list:
    return list(_cameras().hung_camera_ids)


def _wedged_cameras() -> dict:
    """`{camera_id: (name, code)}`: each camera of a closed group (`closed_failures`) or of an open group (state failed
    or dead) with a failure code of `WEDGE_CODES`. Read only."""
    # shortcut: reads to_state_dict() and closed_failures, as FreeMoCap does; use wedged_camera_ids() when it exists.
    from skellycam.core.camera.capture.failure_codes import WEDGE_CODES
    manager = _cameras()
    failures = {camera_id: failure for camera_id, (_, failure) in list(manager.closed_failures.items())}
    names = {camera_id: device.name for camera_id, device in list(manager.detected_cameras.items())}
    for group in manager.to_state_dict()["camera_groups"].values():
        names |= {camera_id: config["camera_name"] for camera_id, config in group["configs"].items()}
        failures |= {camera_id: camera["status"]["failure"] for camera_id, camera in group["cameras"].items()
                     if camera["status"]["state"] in ("failed", "dead")}
    return {str(camera_id): (names.get(camera_id, ""), failure["code"]) for camera_id, failure in failures.items()
            if (failure or {}).get("code") in WEDGE_CODES}


def _log_queue():
    from skellylogs import get_websocket_log_queue
    try:
        return get_websocket_log_queue()
    except ValueError:  # no queue in this process: the check child logs only to its own handlers
        return None


def _plans(level: str, **_) -> tuple:
    """The plan of each camera: the quick job ignores `cameras` of "Run quick checks" (22.4 item 5), and so does the
    estimate."""
    return (skellycam.certify_plan(level),)


def _camera_run(wrap, camera_certify, cameras: list[str] | None = None):
    from skellycam.certify_app.app import certify_folder
    from skellycam.certify_app.start_check import PackageRun
    camera = wrap(camera_certify or skellycam.certify, True)
    return PackageRun("skellycam", lambda level, progress, cancel, earlier: camera(
        level, progress, cancel, recording_folder=str(certify_folder()), cameras=cameras), keep_report=True,
        cameras=True)


def start_check_job(progress, cancel, wrap=lambda certify, cameras_part=False: certify, *, camera_certify=None,
                    cameras: list[str] | None = None, only_cameras: bool = False, **_) -> tuple:
    """The quick check of SkellyCam (`run_start_check` with one package). `only_cameras`: "Check now" of the pop-up,
    which checks only `cameras` (certify labels) and writes no start check record. `**_` takes the other options that
    the shared route always sends (`ui_remote`, `blender_exe_path`)."""
    from skellycam.certify_app.start_check import run_start_check
    # With the gate off [U Q1615] a start check of only the planned labels could skip a new model (22.4 item 5).
    selected = cameras if only_cameras else None
    return run_start_check(progress, cancel, (_camera_run(wrap, camera_certify, selected),), only_cameras=only_cameras)


def full_check_job(progress, cancel, wrap=lambda certify, cameras_part=False: certify, *, camera_certify=None, **_) -> tuple:
    """The full benchmark of SkellyCam (`run_full_check` with one package)."""
    from skellycam.certify_app.start_check import run_full_check
    return run_full_check(progress, cancel, (_camera_run(wrap, camera_certify),))


def certify_app() -> CertifyApp:
    from skellycam.certify_app.report_file import code_texts
    return CertifyApp(
        name="skellycam", display_name="SkellyCam", data_folder=_data_folder, app_block=_app_block,
        host_block=_host_block, versions=lambda: {"skellycam": _version()}, own_identity=_own_identity,
        interrupted_media=lambda checks: [],  # a run of SkellyCam writes nothing in `test_media_dir`
        own_reason_texts=code_texts(Path(skellycam.__package_root__) / "REASON_CODES.md"),
        exception_text="The check stopped with an error.", stores=dict,
        relay_url="https://skellycertify-relay.dom-dd0.workers.dev", relay_url_env_var="SKELLYCAM_CERTIFY_RELAY_URL",
        relay_repository="domisjustanumber/skellycertify",
        # A plan enumerates the cameras in a child, and the copy reads this every 5 s (22.2).
        has_checks=lambda: True,
        jobs={"quick": start_check_job, "full": full_check_job}, plans=_plans,
        manager=_check_manager, holds=_holds, hung_cameras=_hung_cameras,
        wedged_cameras=_wedged_cameras, log_queue=_log_queue, reviewed_rows=(),
        lock_condition=_camera_detected, platform_key=_platform_key)  # 22.5 item 2 [U Q1597]: the default lock
    # `unchecked_cameras` and `cameras_checked` keep their defaults (no model, no hook): the gate is off [U Q1615].
