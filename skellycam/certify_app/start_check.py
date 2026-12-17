"""The start check (decisions 12 to 15 and 17; ADR-KW7P): every package's quick check of this machine, and whether the UI needs it.

The UI needs it while no reviewed row covers this platform, no finished start check is recorded for this platform (the
versions take no part), some package's quick plan has a check to run (report format 2.6: `total` above 0), and no start
check finished in this server session (decision 14: any finished check, pass or fail, releases the UI; a cancel does
not). The platform is `host.os.key` of report format 3.10, for example `windows-11-x86_64` (`platform_key`). An app
can turn the lock off, or give it an extra condition (`CertifyApp.lock_on_new_platform`, `lock_condition`; C8).

`run_start_check` runs in the check's spawn child the packages that the app gives (`PackageRun`), in its order: for
freemocap skellycam's `certify("quick")` (it opens each detected camera and records a test take), freemocap's own
checks, then skellytracker's `certify("quick")` with no EP named (every GPU EP with no reviewed row, the field-test ones
included: a pass is their opt-in, decision 17). At its end, when no row is `cancelled`, it writes one record under
`<data folder>/certify/start-check.json`; a crash of the check child, in any package's part, writes one too
(`crash_record.recover`). `run_full_check` runs the full benchmark in the same child, every package's level full in
turn. A package with no store of its own (skellycam) has its reports kept in the app's hand-in list (`keep_report`).
"""
import json
import logging
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from .app import certify_folder, current
from .report_store import keep_report, module_result
from .state import StartCheckCamera

logger = logging.getLogger(__name__)

RECORD_FORMAT = 2
# Report format 1.13.0, 3.10: `<id>-<version>-<arch>`, for example `windows-11-x86_64`.
OS_KEY = re.compile(r"^[a-z0-9][a-z0-9._-]{0,31}-[a-z0-9][a-z0-9._]{0,31}-(x86_64|arm64)$")


@dataclass(frozen=True)
class PackageRun:
    """One package of a run, in the run order. `certify(level, progress, cancel, earlier)` runs its level with its
    options bound (`earlier`: the rows of the packages before it). `keep_report`: the app's store keeps its reports (a
    package with no store of its own). `cameras`: the dialog shows its cameras (`camera_presentation`), and it is the
    camera part of the run. `skip()`: at level full, the package does not run (its full plan has no check).
    `wedged_out`: the set that the package's `certify` fills with the camera id of each camera that it leaves wedged
    (skellycam's `wedged_out`, also after a raise or a cancel); the run's result gives them back (`camera_end`)."""
    name: str
    certify: Callable
    keep_report: bool = False
    cameras: bool = False
    skip: Callable[[], bool] | None = None
    wedged_out: set | None = None


def platform_key() -> str | None:
    """This system's platform: `host.os.key` of report format 3.10, or None when a part is not known. The one call site
    of the key: the app's `platform_key`, else its host block."""
    app = current()
    return app.platform_key() if app.platform_key is not None else app.host_block()["os"]["key"]


def _old_platform(os: dict) -> str | None:
    """The platform of a record written before format 2 (`os` = `os_name`, `os_release`, `os_arch`, `build_family`,
    `freemocap`), by the rule of `host.os.key`: Windows 11 from build 22000, the macOS major, the Linux `ID-VERSION_ID`."""
    arch = str(os.get("os_arch") or "").lower()
    arch = {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(arch, arch)
    family = str(os.get("build_family") or "")
    if os.get("os_name") == "Windows":
        key = f"windows-{'11' if int(family) >= 22000 else '10'}-{arch}" if family.isdigit() else ""
    elif os.get("os_name") == "Darwin":
        key = f"macos-{family}-{arch}"
    else:  # shortcut: a VERSION_ID with "-" splits at its last "-", so that record locks once; exact if one is seen
        distro, _, version = family.rpartition("-")
        key = f"{distro.lower()}-{(version or 'rolling').lower()}-{arch}"
    return key if OS_KEY.match(key) else None


def version_set() -> dict:
    """The version of each package that the app checks: a fact of the record only."""
    return current().versions()


def record_path() -> Path:
    return certify_folder() / "start-check.json"


def _has_checks() -> bool:
    """Some package's quick plan has a check to run: the app never asks for a run that checks nothing (format 2.6, 2.7)."""
    return current().has_checks()


def stored_record() -> tuple[str | None, bool] | None:
    """`(platform, the app's own row passed)` of the recorded start check, or None. One reader for both shapes: format 2
    (`platform`, `results`) and the older one (`os`, and `report` for a pass or `crashed`)."""
    try:
        record = json.loads(record_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict):
        return None
    if record.get("format") == RECORD_FORMAT:
        rows = record.get("results") if isinstance(record.get("results"), list) else ()
        return record.get("platform"), any(isinstance(row, list) and row[:2] == [current().name, "pass"] for row in rows)
    return (_old_platform(record["os"]), "report" in record) if isinstance(record.get("os"), dict) else None


def start_check_needed(*, full: bool = False) -> bool:
    """No reviewed row covers this platform, no finished start check is recorded for it (any versions), and some
    package's quick plan has a check to run. With `full` (the full benchmark's gate, owner Q79): the recorded check
    counts only when the app's own row passed. A None platform never matches a reviewed row, but it matches a record of
    a None platform, so it does not lock at each start. Without `full`, an app whose lock is off, or whose
    `lock_condition()` is false, needs no start check (C8). Without `full`, no relay address (reporting off) also
    needs none: with certify off, the start check never locks anything."""
    from .relay import reporting_enabled
    app = current()
    if not full and not (reporting_enabled() and app.lock_on_new_platform and app.lock_condition()):
        return False
    key = platform_key()
    if key is not None and any(row.get("kind") == "full" and row.get("platform") == key for row in app.reviewed_rows):
        return False
    stored = stored_record()
    if stored is not None and stored[0] == key and (stored[1] or not full):
        return False
    return _has_checks()


def record_finished(results) -> None:
    """Keep a start check that ended with no `cancelled` row, or whose check child crashed: this platform, each row's
    `(package, result, reason)` and, as a fact only, the version set. It replaces the record before it. An unwritable
    data folder loses only the record."""
    path = record_path()
    record = {"format": RECORD_FORMAT, "platform": platform_key(),
              "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "results": [list(row[:3]) for row in results], "versions": version_set()}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(record, indent=1), encoding="utf-8")
        temporary.replace(path)
    except OSError:
        logger.warning("The record of the finished start check could not be written", exc_info=True)


# Owner, Q314: reason codes that are notes for the team only. A camera whose only non-pass checks carry them shows to
# the user as a pass; the report file keeps them. `focus-not-settable` is not here: the report cannot tell if the camera
# has auto focus (the focus step stops before it reads that), so it stays a reason.
INFO_CODES = frozenset({"not-built", "same-model", "no-native-jpeg", "no-sequence", "no-quick-sync", "no-auto-focus",
                        "auto-off-as-found", "focus-before-unknown"})


def camera_presentation(report: dict) -> tuple:
    """`_camera_presentation`, with each camera that the check left wedged (a `release:<label>` row of `camera-wedged`)
    given its `label`; a wedged camera that is not listed yet is added with the reason `camera-wedged`. A pass with a
    wedged camera is a warning."""
    shown = _camera_presentation(report)
    wedged = wedged_labels(report)
    if not wedged:
        return shown
    if not shown:
        result = module_result(report)[0]
        if result not in ("pass", "fail"):
            return ()
        shown = ("fail" if result == "fail" else "warning", ())
    outcome, cameras = shown[0], list(shown[1])
    for name, label in wedged:
        index = next((index for index, camera in enumerate(cameras) if camera.name == name and camera.label is None), None)
        if index is None:
            cameras.append(StartCheckCamera(name, "camera-wedged", label))
        else:
            cameras[index] = replace(cameras[index], label=label)
    return "warning" if outcome == "pass" else outcome, tuple(cameras)


def wedged_labels(report: dict) -> list[tuple[str, str]]:
    """`(camera name, label)` of each `release:<label>` cleanup row of `camera-wedged` (not `camera-not-restored`)."""
    return [(str(row.get("module")), str(row["name"]).split(":", 1)[1]) for row in report.get("cleanup") or ()
            if isinstance(row, dict) and str(row.get("name")).startswith("release:")
            and row.get("reason") == "camera-wedged"]


# A run of skellycam that stopped before its end (its report's reasons): the hold of the cameras falls back to each
# camera of the checked models (ADR-E9BT).
STOPPED_BADLY = frozenset({"crashed", "timed-out", "bad-output", "abandoned"})


def _run_camera_part(package: PackageRun, level: str, progress, cancel, earlier: tuple, camera_end: dict) -> dict:
    """The package's report; for the camera part also its wedged cameras in `camera_end` (`wedged_ids`, from
    `wedged_out` also after a raise; `wedged_labels`; `stopped_badly`, also for a raise)."""
    if not package.cameras:
        return package.certify(level, progress, cancel, earlier)
    try:
        report = package.certify(level, progress, cancel, earlier)
    except BaseException:
        camera_end["stopped_badly"] = True
        raise
    finally:
        if package.wedged_out is not None:
            camera_end["wedged_ids"] = sorted(str(camera_id) for camera_id in package.wedged_out)
    camera_end["wedged_labels"] += [label for _, label in wedged_labels(report)]
    camera_end["stopped_badly"] |= bool(STOPPED_BADLY & set((report.get("evidence") or {}).get("reasons") or ()))
    return report


def _camera_end() -> dict:
    return {"wedged_ids": None, "wedged_labels": [], "stopped_badly": False}


def _camera_presentation(report: dict) -> tuple:
    """How the dialog shows skellycam's cameras (owner, Q312, Q313, Q316, Q318; ADR-3BJ7): `(outcome, cameras)`, or
    `()` when the row shows its result as before. A camera is not usable when its summary item is `fail` or `partial`
    with a reason that is not in `INFO_CODES` (its first failed check, else its first not-run check with a reason), or
    `skipped` because it is busy (`camera-in-use`). A `pass` or reviewed camera, or one with only `INFO_CODES`, passed.
    The outcome is `fail` when no camera passed and a camera that is not usable has a failed check, else `warning`;
    `pass` when no camera is unusable and only checks with `INFO_CODES` failed. A failed check of no unusable camera
    keeps the result as before. The report keeps every `fail`."""
    result = module_result(report)[0]
    cameras = [item for item in report.get("summary") or () if isinstance(item, dict) and item.get("group") == "camera"]
    checks = [check for check in report.get("checks") or () if isinstance(check, dict)]
    if not cameras or result not in ("pass", "fail"):
        return ()

    def problem(item: dict) -> tuple | None:  # (reason, failed) of a camera that is not usable
        if item.get("result") == "skipped":
            return ("camera-in-use", False) if item.get("reason") == "busy" else None
        if item.get("result") not in ("fail", "partial"):
            return None
        own = [check for check in checks if check.get("module") == item.get("name") and check.get("reason") not in INFO_CODES]
        row = next((check for check in own if check.get("result") == "fail"), None) or next(
            (check for check in own if check.get("result") == "not-run" and check.get("reason")), None)
        return (row.get("reason"), row.get("result") == "fail") if row else None

    problems = {str(item.get("name")): problem(item) for item in cameras}
    unusable = {name: found for name, found in problems.items() if found is not None}
    if any(check.get("result") == "fail" and check.get("reason") not in INFO_CODES and check.get("module") not in unusable
           for check in checks):
        return ()
    if not unusable:
        return ("pass", ()) if result == "fail" else ()
    passed = len(unusable) < len(problems)
    outcome = "fail" if not passed and any(failed for _, failed in unusable.values()) else "warning"
    return outcome, tuple(StartCheckCamera(name, reason) for name, (reason, _) in unusable.items())


def run_start_check(progress, cancel, packages: Sequence[PackageRun], only_cameras: bool = False) -> tuple:
    """Each package's quick check in turn; `("start", ((package, result, reason), ...), camera_end)`, and a row of a
    package with `cameras` also has `((), outcome, cameras)` when the dialog shows its cameras (`camera_presentation`).
    `camera_end`: the wedged cameras of the camera part (`_run_camera_part`). A module that raises is `error` with the
    exception class name; after a cancel each later module is `not-run` with `cancelled`. A run with no `cancelled` row
    is recorded at its end (`record_finished`), whatever its results. `only_cameras` ("Check now" of an unchecked camera
    model): only the camera part runs, and the run writes no record, because a record replaces the one before it."""
    results, camera_end = [], _camera_end()
    packages = [package for package in packages if package.cameras or not only_cameras]
    for index, package in enumerate(packages):
        if index and cancel.is_set():
            results.append((package.name, "not-run", "cancelled"))
            continue
        try:
            report = _run_camera_part(package, "quick", progress, cancel, tuple(results), camera_end)
            if package.keep_report:
                keep_report(report)
            shown = camera_presentation(report) if package.cameras else ()
            results.append((package.name, *module_result(report), *(((), *shown) if shown else ())))
        except Exception as error:  # noqa: BLE001 - the class name only: an error text can hold a path
            logger.exception("%s's quick check raised", package.name)
            results.append((package.name, "error", type(error).__name__))
    if not only_cameras and all(row[2] != "cancelled" for row in results):  # a finished run, whatever its results
        record_finished(results)
    return "start", tuple(results), camera_end


# Owner, Q62: a full benchmark's failed JPEG checks and timings are reported only. They are known by the shape of their
# names (report format 3.6: `<label>:jpeg`, `<label>:jpeg:<name>` and `<label>:pipeline-<n>`, which never change the
# pair's roll-up check), never by an EP's name.
REPORTED_ONLY = re.compile(r"^[^:]+:(?:jpeg(?::.+)?|pipeline-\d+)$")


def full_result(report: dict) -> tuple[str, str | None, tuple[str, ...]]:
    """A package's result at level full: `module_result`, except that when every failed check is reported only, the
    result of its other checks and the names of those failed checks."""
    checks = [check for check in report.get("checks") or () if isinstance(check, dict)]
    failed = [str(check.get("name")) for check in checks if check.get("result") == "fail"]
    reported = tuple(name for name in failed if REPORTED_ONLY.match(name))
    if not failed or len(reported) < len(failed):
        return (*module_result(report), ())
    return (*module_result({**report, "checks": [check for check in checks if check.get("result") != "fail"]}), reported)


def run_full_check(progress, cancel, packages: Sequence[PackageRun]) -> tuple:
    """Each package's level full in the run order (fifth grilling; freemocap: skellycam, skellytracker, then freemocap);
    `("full", ((package, result, reason, reported_only), ...), camera_end)` (`full_result`, `_run_camera_part`), and a
    row of a package with `cameras` also has `outcome, cameras` when the dialog shows its cameras
    (`camera_presentation`). A package whose `skip()` is true (its full plan has no check) does not run; after a cancel
    each later package is `not-run` with `cancelled`."""
    results, camera_end = [], _camera_end()
    for package in packages:
        if cancel.is_set():
            results.append((package.name, "not-run", "cancelled"))
            continue
        if package.skip is not None and package.skip():
            continue
        try:
            report = _run_camera_part(package, "full", progress, cancel, tuple(results), camera_end)
            if package.keep_report:
                keep_report(report)
            shown = camera_presentation(report) if package.cameras else ()
            results.append((package.name, *full_result(report), *shown))
        except Exception as error:  # noqa: BLE001 - the class name only: an error text can hold a path
            logger.exception("%s's full level raised", package.name)
            results.append((package.name, "error", type(error).__name__))
    return "full", tuple(results), camera_end
