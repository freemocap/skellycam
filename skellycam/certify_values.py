"""SkellyCam's values for the shared certify folder `skellycam/certify_app` (`CertifyApp`, `certify_app.app.current`).

SkellyCam holds the original of the folder, and FreeMoCap imports it (`specs/certify.md` 22.1); this module holds the
values of SkellyCam (22.2). The folder reads it in each process, also in the spawn child of a check, so the heavy parts
are imported only inside the functions that need them.
"""
from functools import cache
from pathlib import Path

import skellycam
from skellycam.certify_app.app import CertifyApp


# Git-ignored: a developer or the installer build writes it; with no file, reporting is off (specs/certify.md 22.7).
RELAY_URL_FILE = Path(__file__).parent / "certify_relay_url.txt"


def _relay_url_from_file() -> str:
    """The relay address in `RELAY_URL_FILE`, or "" (reporting off) when the file is missing or empty."""
    try:
        return RELAY_URL_FILE.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""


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
    # Before the first Detect, and while one runs, it locks: the shared code reads it only each 5 s, so a condition that
    # waited for a found camera would admit a Connect in the seconds after the first Detect.
    manager = _cameras()
    return manager.detected_changes is None or manager.detect_lock.locked() or bool(manager.detected_cameras)


def _hung_cameras() -> list:
    return list(_cameras().hung_camera_ids)


def _wedged_cameras() -> dict:
    """`{camera_id: (name, code)}` of each camera whose failure blocks (`wedged_camera_ids()`, host-api.md 6a). Read
    only."""
    return {str(camera_id): (camera["name"], camera["code"])
            for camera_id, camera in _cameras().wedged_camera_ids().items()}


def _unchecked_cameras() -> list:
    """Each unchecked camera model of the stored detection (`unchecked_models()`): it reads no device."""
    return _cameras().unchecked_models()


def _cameras_checked(end: dict) -> None:
    """After a run with a camera part (22.6 item 6): hold each camera that the run left wedged (the ids of certify,
    else rule (a) for the wedged labels; after a stop that is not clean also each camera of the selected models, None:
    each camera), then mark the detected cameras again. The shared code calls it in the thread of the refresh while
    `run` still refuses each apply and Detect: `camera_ids_for_labels` runs a child on Windows."""
    manager = _cameras()
    held = set(end["wedged_ids"]) if end["wedged_ids"] is not None else (
        manager.camera_ids_for_labels(end["wedged_labels"]) if end["wedged_labels"] else set())
    run = _check_manager().run
    selected = end["selected"]
    if selected == [] and not (run is not None and run.cameras_only):
        selected = None  # [U Q1642]: "Run quick checks" with no unchecked model sends [] and opened each camera
    if end["stopped_badly"] and selected != []:
        held |= manager.camera_ids_for_labels(selected)
    if held:  # before the mark: a fault of the record must not lose the hold
        manager.hold_hung(held)
    manager.refresh_checked()


def _log_queue():
    from skellylogs import get_websocket_log_queue
    try:
        return get_websocket_log_queue()
    except ValueError:  # no queue in this process: the check child logs only to its own handlers
        return None


def _plans(level: str, cameras: list[str] | None = None, **_) -> tuple:
    """The plan of the cameras of the start (`cameras`: certify labels; None or no label: each camera) [U Q1629,
    Q1642]."""
    return (skellycam.certify_plan(level, cameras=cameras or None),)


def _camera_run(wrap, camera_certify, cameras: list[str] | None = None):
    from skellycam.certify_app.app import certify_folder
    from skellycam.certify_app.start_check import PackageRun
    camera = wrap(camera_certify or skellycam.certify, True)
    wedged = set()  # one set for each job: certify fills it, and `camera_end` gives it to `cameras_checked` (2.4)
    return PackageRun("skellycam", lambda level, progress, cancel, earlier: camera(
        level, progress, cancel, recording_folder=str(certify_folder()), cameras=cameras, wedged_out=wedged),
        keep_report=True, cameras=True, wedged_out=wedged)


def start_check_job(progress, cancel, wrap=lambda certify, cameras_part=False: certify, *, camera_certify=None,
                    cameras: list[str] | None = None, only_cameras: bool = False, **_) -> tuple:
    """The quick check of SkellyCam (`run_start_check` with one package) of `cameras` (certify labels; None: each
    camera) [U Q1629]. `only_cameras`: "Check now" of the pop-up, which writes no start check record. `**_` takes the
    other options that the shared route always sends (`ui_remote`, `blender_exe_path`)."""
    from skellycam.certify_app.start_check import run_start_check
    # No unchecked model: "Run quick checks" checks each camera [U Q1642]. "Check now" keeps its own list.
    selected = cameras if (cameras or only_cameras) else None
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
        relay_url=_relay_url_from_file(), relay_url_env_var="SKELLYCAM_CERTIFY_RELAY_URL",
        relay_repository="domisjustanumber/skellycertify",
        # A plan enumerates the cameras in a child, and the shared code reads this every 5 s (22.2).
        has_checks=lambda: True,
        jobs={"quick": start_check_job, "full": full_check_job}, plans=_plans,
        manager=_check_manager, holds=_holds, hung_cameras=_hung_cameras,
        wedged_cameras=_wedged_cameras, unchecked_cameras=_unchecked_cameras, cameras_checked=_cameras_checked,
        log_queue=_log_queue, reviewed_rows=(),
        lock_condition=_camera_detected, platform_key=_platform_key)  # 22.5 item 2 [U Q1597]: the default lock
