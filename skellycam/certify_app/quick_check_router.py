"""The start check of every package (decisions 13 to 17) and the full benchmark (fifth grilling): their plans and
starts, and the cancel of the running check (an app's own check of one item too, freemocap's quick check of one EP on
one GPU).

The running check and its progress ride the `certification` field of the app's state. A refusal answers this request
with the current reason (other work runs, a check runs); nothing is queued. `admitted` is the route side of the busy
rule for the starts that have no admission point in the application.
"""
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from .app import current
from .quick_check import StartRefused
from .state import CertificationRun

quick_check_router = APIRouter(prefix="/certify", tags=["Certification"])


def _admission(kind_of):
    def dependency(request: Request):
        kind = kind_of(request)
        try:
            checks = None if kind is None else current().manager()
        except RuntimeError:  # no application, so no quick check (routers served on their own, as in tests)
            checks = None
        if checks is None:
            yield
            return
        try:
            claim = checks.claim(kind)
        except StartRefused as error:
            raise HTTPException(status_code=error.status, detail=error.detail) from None
        try:
            yield
        finally:
            checks.release(claim)
    return Depends(dependency)


def admitted(kind: str):
    """A route dependency: refuse this start of work with `quick-check-running` while a check runs, else hold its
    claim for the request so a check admitted meanwhile is refused (H1, H2)."""
    return _admission(lambda request: kind)


# The skellycam routes that start work; closing, stopping and pausing stay allowed. A Detect activates the cameras, so
# the start check and the full benchmark refuse it (ADR-D5NG; `QuickCheckManager.refuse_pipeline_start`).
_CAMERA_STARTS = {"/camera/group/apply": "cameras", "/camera/group/all/record/start": "recording",
                  "/camera/detect": "detect"}


def _refuse_hung_cameras(what: str) -> None:
    """ADR-D5NG: refuse the start check and the full benchmark while skellycam keeps a camera whose mode read hung. The only
    read of `hung_camera_ids` (`CertifyApp.hung_cameras`), a plain field of skellycam's manager and not a decided host
    API field: read, never set."""
    hung = sorted(str(camera_id) for camera_id in current().hung_cameras())
    if hung:
        raise HTTPException(status_code=409, detail={
            "code": "camera-not-responding", "camera_ids": hung,
            "message": f"The {what} cannot start: a camera stopped responding ({', '.join(hung)}). Replug it. If the "
                       f"{what} is still refused, start {current().display_name} again."})


# skellycam's CUT_CODES (failure_codes.py): the camera's process could not be closed or killed, so only a restart of the
# computer frees it. A copy, so that the shared folder imports no app; freemocap's test checks it against skellycam.
CLOSE_FAILED_CODES = ("camera-close-cut", "not-killed")


def _refuse_wedged_cameras(what: str) -> None:
    """Refuse the start check and the full benchmark while a camera is wedged (`CertifyApp.wedged_cameras`): the
    check's detection would open it again. Read only. The answer names each camera by its name, never by its id, and
    says first which check (`what`) cannot start: the dialog shows the server's sentence alone."""
    wedged = sorted((str(camera_id), name, code) for camera_id, (name, code) in current().wedged_cameras().items())
    if wedged:
        # A camera whose process could not be closed needs a restart of the computer, which also frees the others:
        # then the answer names only those cameras.
        cut = [camera for camera in wedged if camera[2] in CLOSE_FAILED_CODES]
        labels = [f"{f'camera {name}' if name else 'a camera'} ({code})" for _, name, code in cut or wedged]
        one = len(labels) == 1
        named = labels[0] if one else ", ".join(labels[:-1]) + " and " + labels[-1]
        message = (f"The {what} cannot start: {named} could not be closed. Restart the computer, then start the {what} "
                   f"again.") if cut else (
            f"The {what} cannot start: {named} stopped sending images. Replug {'it' if one else 'them'}, "
            f"turn {'it' if one else 'them'} on again, then start the {what} again.")
        raise HTTPException(status_code=409, detail={
            "code": "camera-wedged", "camera_ids": [camera_id for camera_id, _, _ in wedged], "message": message})
camera_starts_admitted = _admission(lambda request: next(
    (kind for path, kind in _CAMERA_STARTS.items() if request.url.path.endswith(path)), None))


class QuickCheckPairState(BaseModel):
    execution_provider: str
    device_key: str | None


class QuickCheckRunRow(BaseModel):
    """A full benchmark's progress row (`CertificationRunRow`)."""
    name: str
    package: str
    execution_provider: str | None
    device_key: str | None
    state: str
    result: str | None
    reason: str | None = Field(default=None, description="`cancelled` for a check that a cancel stopped, else the reason that its progress gave (freemocap's), or null.")


class QuickCheckRunState(BaseModel):
    """The running check, as the `certification.run` field of `app_state` carries it."""
    level: str
    items: list[QuickCheckPairState]
    state: str
    done: int
    total: int | None
    seconds_estimate: int | None
    rows: list[QuickCheckRunRow] = Field(default_factory=list, description="Level full only: one row per EP and GPU.")
    cameras_only: bool = Field(default=False, description="Only the camera part runs (\"Check now\").")

    @classmethod
    def of(cls, run: CertificationRun) -> "QuickCheckRunState":
        return cls(level=run.level, items=[QuickCheckPairState(execution_provider=item.execution_provider,
                                                               device_key=item.device_key) for item in run.items],
                   state=run.state, done=run.done, total=run.total, seconds_estimate=run.seconds_estimate,
                   rows=[QuickCheckRunRow(**asdict(row)) for row in run.rows], cameras_only=run.cameras_only)


class QuickCheckCancel(BaseModel):
    run: QuickCheckRunState | None = Field(description="The check that was asked to stop; null when none was running.")


@quick_check_router.delete("/quick_check")
def cancel_quick_check() -> QuickCheckCancel:
    """Stop the running check; it ends within about a second, its report says `cancelled`, and the stored result of
    the EP does not change."""
    run = current().manager().cancel()
    return QuickCheckCancel(run=None if run is None else QuickCheckRunState.of(run))


class UncheckedPlanCamera(BaseModel):
    """A camera model that the plan checks because no certify row covers it on this system."""
    label: str = Field(description="The certify label of one camera of the model: the `cameras` field of a start takes it.")
    name: str


class PackagePlan(BaseModel):
    """One package's `certify_plan(level)`, as the start check (quick) or the full benchmark (full) runs it. A download
    item has `name`, `bytes`, and where the package gives them `source` and `sha256`."""
    package: str
    seconds_estimate: int = Field(description="A one-off upper estimate of the package's checks, in seconds.")
    total: int = Field(description="The count of checks that the run will do (report format 2.6).")
    risks: list[str] = Field(description="One fixed sentence for each thing the run can do to a device; empty at quick.")
    downloads: list[dict]
    system_changes: list[str]
    checks: list[str] = Field(description="The checks it runs: skellycam's camera check names, freemocap's check names, "
                              "skellytracker's EP check names.")
    unchecked: list[UncheckedPlanCamera] = Field(default_factory=list, description="skellycam: each detected camera model "
                                                 "with no certify row on this system (`details.unchecked`).")


class StartCheckPlan(BaseModel):
    packages: list[PackagePlan] = Field(description="Each package's plan in its run order.")


def _raw_plans(level: str, blender_exe_path: str | None = None, cameras: list[str] | None = None) -> tuple[dict, ...]:
    """Each package's plan in its run order (`CertifyApp.plans`); `cameras`: the camera labels of the run."""
    return current().plans(level, blender_exe_path=blender_exe_path, cameras=cameras)


def _plans(level: str = "quick", blender_exe_path: str | None = None, cameras: list[str] | None = None) -> list[PackagePlan]:
    return [PackagePlan(package=plan["package"], seconds_estimate=plan["seconds_estimate"], total=plan["total"],
                        risks=plan.get("risks", []), downloads=plan["downloads"], system_changes=plan.get("system_changes", []),
                        checks=(plan.get("details") or {}).get("checks", []),
                        unchecked=[UncheckedPlanCamera(label=item["label"], name=item["name"])
                                   for item in (plan.get("details") or {}).get("unchecked") or ()])
            for plan in _raw_plans(level, blender_exe_path, cameras)]


@quick_check_router.get("/start_check/plan")
def get_start_check_plan() -> StartCheckPlan:
    """What the start check runs on this machine: each package's checks, estimate, downloads and changes."""
    return StartCheckPlan(packages=_plans())


class StartCheckRequest(BaseModel):
    blender_exe_path: str | None = Field(alias="blenderExePath", default=None, description="The Blender path chosen in "
                                         "Blender settings; null uses freemocap's best guess.")
    cameras: list[str] | None = Field(default=None, description="The certify labels of the cameras to check; null: each "
                                      "camera; empty: no camera.")
    only_cameras: bool = Field(default=False, description="Run only the camera part, for \"Check now\" of an unchecked "
                               "camera model: its result is `camera_results`, and it writes no start check record.")


@quick_check_router.post("/start_check", status_code=202, responses={
    409: {"description": "`pipelines-running` (with `gpu_held_by`: any work, not only pipelines), `quick-check-running`"
                         ", `camera-not-responding` or `camera-wedged` (with `camera_ids`)"}})
def start_start_check(request: Request, body: StartCheckRequest | None = None) -> QuickCheckRunState:
    """Start the quick check of this machine: skellycam's camera check, freemocap's own checks, then skellytracker's
    quick check of every GPU EP with no reviewed row (field-test EPs included), in a child process. Refused like a quick check; stop it with
    `DELETE /certify/quick_check`. Follow it in `app_state.certification.run` (no `items`); `start_results` says how it
    ended, and `start_required` turns false once it ended other than by a cancel."""
    body = body or StartCheckRequest()
    plans = _plans(cameras=body.cameras)
    # the camera part runs first (`CheckJob.cameras`), so a camera-only run takes the first plan's estimate
    seconds = plans[0].seconds_estimate if body.only_cameras and plans else sum(plan.seconds_estimate for plan in plans)
    client = request.client.host if request.client else None
    app = current()
    _refuse_hung_cameras("quick check")
    _refuse_wedged_cameras("quick check")
    try:
        run = app.manager().start(pair=None, seconds_estimate=seconds, holds=app.holds,
                                  blender_exe_path=body.blender_exe_path, cameras=body.cameras,
                                  only_cameras=body.only_cameras,
                                  ui_remote=None if client is None else client not in ("127.0.0.1", "::1", "localhost"))
    except StartRefused as error:
        raise HTTPException(status_code=error.status, detail=error.detail) from None
    return QuickCheckRunState.of(run)


@quick_check_router.get("/full_benchmark/plan")
def get_full_benchmark_plan(blender_exe_path: str | None = Query(None, alias="blenderExePath", description=
                            "The Blender path chosen in Blender settings; absent uses freemocap's best guess.")) -> StartCheckPlan:
    """What the full benchmark runs on this system, for the consent step: each package's checks, estimate, downloads,
    risks and changes, in the run order. Nothing is downloaded before the start."""
    return StartCheckPlan(packages=_plans("full", blender_exe_path))


class FullBenchmarkRequest(BaseModel):
    remove_data: bool = Field(description="Remove what the run downloaded and its processing output after a successful "
                              "run; the report, bundled test images and files that were there before stay.")
    blender_exe_path: str | None = Field(alias="blenderExePath", default=None, description="The Blender path chosen in "
                                         "Blender settings; null uses freemocap's best guess.")
    downloads: list[str] = Field(default_factory=list, description="The `name` of each download that the consent step "
                                 "listed; the start is refused when the current plan needs another one.")


@quick_check_router.post("/full_benchmark", status_code=202, responses={
    409: {"description": "`downloads-changed`, `start-check-not-passed`, `pipelines-running` (with `gpu_held_by`), "
                         "`quick-check-running`, `camera-not-responding` or `camera-wedged` (with `camera_ids`)"}})
def start_full_benchmark(body: FullBenchmarkRequest) -> QuickCheckRunState:
    """Start every package's level full in a child process, once the start check passed on this system. Refused like the
    start check, and every start of work is refused while it runs; stop it with `DELETE /certify/quick_check`. Follow it
    in `app_state.certification.run` (level full, with `rows`); `full_results` says how it ended, and its reports join
    the hand-in list."""
    app = current()
    plans = _raw_plans("full", body.blender_exe_path)
    # Nothing downloads without consent: the archive the consent step saw may since have been removed (format 2.6).
    unlisted = [name for plan in plans for name in (str(item.get("name") or "") for item in plan.get("downloads", ()))
                if name not in body.downloads]
    if unlisted:
        raise HTTPException(status_code=409, detail={
            "code": "downloads-changed", "message": f"The full benchmark now needs a download you did not agree to "
                                                   f"({', '.join(unlisted)}); check the downloads and start again."})
    _refuse_hung_cameras("full benchmark")
    _refuse_wedged_cameras("full benchmark")
    try:
        run = app.manager().start(pair=None, seconds_estimate=sum(plan["seconds_estimate"] for plan in plans),
                                  holds=app.holds, level="full", remove_data=body.remove_data,
                                  blender_exe_path=body.blender_exe_path)
    except StartRefused as error:
        raise HTTPException(status_code=error.status, detail=error.detail) from None
    return QuickCheckRunState.of(run)
