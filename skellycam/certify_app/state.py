"""The shared part of the `certification` object of the app state: plain frozen dataclasses with the field names of
the wire, and `to_plain()`, their plain-dict encoding.

Each app sends the object in its own state message. freemocap keeps one `CertificationSnapshot` that holds these fields
and its own GPU fields, so its wire does not change. An app with no GPU part can send `to_plain(CertifyState)`.
"""
from dataclasses import dataclass, field, fields, is_dataclass


@dataclass(frozen=True, slots=True)
class CertificationHost:
    name: str = ""
    os: str = ""
    """skellytracker's OS label of the backend host, for example "Windows 11 Home 26H2"."""


@dataclass(frozen=True, slots=True)
class CertificationPair:
    """One EP on one GPU, by skellytracker's EP key and device key (None: the EP selects no GPU)."""
    execution_provider: str = ""
    device_key: str | None = None


@dataclass(frozen=True, slots=True)
class CertificationRunRow:
    """One row of a full benchmark's progress: an EP on a GPU, or the CPU, by skellytracker's check label (`name`, with
    its EP key and device key), or one other package as a whole. `state` is waiting, running, partly-done (some of its
    checks ended, the rest come later in the run) or done; `result` is the row's result once done (its EP check's, else
    by the section rule of its checks); `reason` is `cancelled` for a check that a cancel stopped, else the reason that its progress gave (freemocap's), or null."""
    name: str = ""
    package: str = ""
    execution_provider: str | None = None
    device_key: str | None = None
    state: str = "waiting"
    result: str | None = None
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class CertificationRun:
    """The running check: skellytracker's latest progress, checks done of total, and the plan's one-off estimate."""
    level: str = "quick"
    """quick (one EP on one GPU, or the start check) or full (the full benchmark of every package)."""
    items: tuple[CertificationPair, ...] = ()
    state: str = "starting"
    """The package's progress state: starting, running, cleaning-up or done; cancelling once a cancel was asked."""
    done: int = 0
    """Checks done: of the running package, or at level full of every package so far."""
    total: int | None = None
    """None until the first progress message."""
    seconds_estimate: int | None = None
    package: str | None = None
    """The package whose checks run now (a start check runs freemocap's, then skellytracker's); None until the first
    progress message. A start check has no `items`."""
    rows: tuple[CertificationRunRow, ...] = ()
    """Level full only: one row per EP and GPU of every package so far, in the run's order."""
    heartbeat: int = 0
    """Counts up every 30 s while the check's process is alive: each new value is a "still running" signal, also while
    no progress comes (ADR-X57J)."""
    cameras_only: bool = False
    """A start check of the camera part only ("Check now" of the pop-up of an unchecked camera model): its result goes
    to `camera_results`, and it writes no start check record."""


@dataclass(frozen=True, slots=True)
class StartCheckCamera:
    """A camera of skellycam that is not usable, as the start check's skellycam row shows it (ADR-3BJ7): its model name
    from skellycam's summary item and its reason code (`start_check.camera_presentation`; None when it has none). The
    UI words the code. `label` is the certify label of a camera that the check left wedged (its `release:<label>` row),
    else None."""
    name: str = ""
    reason: str | None = None
    label: str | None = None


@dataclass(frozen=True, slots=True)
class StartCheckResult:
    """How one package's part of the last start check of this server session ended: `pass`, `fail`, `record-only` or
    `not-run` (a cancel gives `cancelled`) by the section rule of its report, `error` (`reason` is the exception class),
    or, with no package, `crashed` / `error` of the whole check. `reason` of a fail is the first failed check's name.
    At level full, `reported_only` names the failed checks that do not change `result` (JPEG checks and timings, owner
    Q62): when they are the only failed checks, `result` is that of the other checks. `camera_outcome` (`pass`,
    `warning` or `fail`) and `cameras`: how the dialog shows skellycam's cameras, with each camera that is not usable
    (`start_check.camera_presentation`); None and empty when the row shows its result as before. `result` stays the
    report's."""
    package: str | None = None
    result: str = ""
    reason: str | None = None
    reported_only: tuple[str, ...] = ()
    camera_outcome: str | None = None
    cameras: tuple[StartCheckCamera, ...] = ()


@dataclass(frozen=True, slots=True)
class UncheckedCamera:
    """A detected camera model with no certify row on this platform and no `verified` evidence (skellycam's
    `unchecked_models()`): the pop-up of an unchecked camera model and the mark of the Certification button."""
    device: str = ""
    """The USB id, for example "046d:085c"."""
    product: str | None = None
    """The product text of the model."""
    name: str = ""
    """The model name for the person."""
    label: str = ""
    """The certify label of one camera of the model: "Check now" sends it."""
    camera_ids: tuple[str, ...] = ()
    not_now: bool = False
    """The person answered "Not now" for this model in this server session."""


@dataclass(frozen=True, slots=True)
class PipelineHold:
    """Running work that refuses a quick check (the class name is historical): `kind` is realtime, recording, cameras,
    posthoc, sync, export or ep-pack (an EP install or remove; `id` is its EP key); `id` is its id, or `starting`
    while its start is admitted."""
    kind: str = ""
    id: str = ""


@dataclass(frozen=True, slots=True)
class PendingReport:
    report_id: str = ""
    has_failure: bool = False


@dataclass(frozen=True, slots=True)
class CertifyState:
    """The shared fields of the `certification` object, with the field names and meaning of freemocap's
    `CertificationSnapshot`."""
    host: CertificationHost = field(default_factory=CertificationHost)
    run: CertificationRun | None = None
    gpu_held_by: tuple[PipelineHold, ...] = ()
    """Every running work: a check is refused while any runs."""
    pending_reports: tuple[PendingReport, ...] = ()
    """The hand-in list, pending reports only."""
    start_required: bool = False
    """The start check is needed (decisions 13 to 15): the UI greys out and shows the Certification dialog for it."""
    start_results: tuple[StartCheckResult, ...] = ()
    full_results: tuple[StartCheckResult, ...] = ()
    """How each package's part of the last full benchmark of this server session ended."""
    full_rows: tuple[CertificationRunRow, ...] = ()
    """The rows of the last full benchmark of this server session as it ended (each done), until the next one starts."""
    unchecked_cameras: tuple[UncheckedCamera, ...] = ()
    """Each unchecked camera model of the last detection (`CertifyApp.unchecked_cameras`)."""
    camera_results: tuple[StartCheckResult, ...] = ()
    """How the last camera-only check ("Check now") of this server session ended."""
    reporting_enabled: bool = False
    """The reporting switch: false hides the full benchmark and each hand-in and issue form option in the UI, and their
    routes answer 409 `reporting-off`."""


def to_plain(value):
    """A dataclass as a dict of its fields, a tuple or list as a list, each item encoded the same way."""
    if is_dataclass(value) and not isinstance(value, type):
        return {item.name: to_plain(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, (list, tuple)):
        return [to_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: to_plain(item) for key, item in value.items()}
    return value
