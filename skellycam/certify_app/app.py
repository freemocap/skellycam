"""The values that the app gives to this folder (`CertifyApp`), and where the folder finds them.

The folder holds the certify code that freemocap and SkellyCam share. It imports only the standard library, fastapi,
pydantic, httpx, psutil and skellycam (`tools/tests/test_certify_app_boundary.py`). Everything that is the app's own (its
name, its packages and their order, its data folder, its build identity, its host block, the stores of other packages,
its relay address) comes in through one `CertifyApp`.

The app gives its values in a module, as the function `certify_app() -> CertifyApp`: the module that
`SKELLYCAM_CERTIFY_VALUES` names (FreeMoCap: `freemocap.certify_values`), else `<root package>.certify_values`
(`skellycam.certify_values`). `current()` imports it on first use, so the values are there in each process of the app,
also in a spawn child of a check, which gets the environment of its parent. `configure()` replaces them (the tests).
"""
import importlib
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

INTERFACE_VERSION = 4  # a change of `CertifyApp` or of a public function of the folder changes it


class ReportStore(Protocol):
    """A package's hand-in list (the shape of skellytracker's `pending_reports`, `read_report` and `mark_reports`)."""

    def pending_reports(self, include_handed_in: bool = False) -> list[dict]: ...

    def read_report(self, report_id: str) -> dict: ...

    def mark_reports(self, report_ids, state: str, *, reference: str | None = None) -> None: ...


def _no_lock_condition() -> bool:
    return True


@dataclass(frozen=True)
class CertifyApp:
    name: str
    """The app's package name, for example `freemocap`: the store of the folder holds its reports under this name, and
    a report of an interrupted run with no package is its own."""
    display_name: str
    """The app's name in the texts, for example `FreeMoCap`."""
    data_folder: Callable[[], Path]
    """The base data folder of the app; the folder writes in `<data_folder>/certify`."""
    app_block: Callable[[], dict]
    """The `app` block of the report file: `{name, version, commit}`."""
    host_block: Callable[[], dict]
    """The `host` block of a module report (report format 1.13.0, 3.3); `["os"]["key"]` is the platform key (3.10)."""
    versions: Callable[[], dict]
    """`{package: version}` of each package that the app checks: a fact of the start check record and of a crash
    report of another package."""
    own_identity: Callable[[bool], tuple]
    """`(package, evidence reasons, details)` of the app's own module report, at level full when True."""
    interrupted_media: Callable[[list], list]
    """The `test_media` items of an interrupted run of the app's own checks."""
    own_reason_texts: Mapping[str, str | None]
    """The texts for the person of the app's own reason codes (format 1.12.0, 5.4)."""
    exception_text: str
    """The text of a code of the app that is an exception class name."""
    stores: Callable[[], Mapping[str, Any]]
    """The `ReportStore` of each other package whose reports the app hands in; the folder adds its own store."""
    relay_url: str
    """The relay address; empty: reporting is off (`relay.reporting_enabled`)."""
    relay_url_env_var: str
    """The environment variable that replaces `relay_url` when it is set, also to empty."""
    relay_repository: str
    """`<owner>/<repo>` of the issues that the relay files."""
    has_checks: Callable[[], bool]
    """Some package's quick plan has a check to run (format 2.6, 2.7)."""
    jobs: Mapping[str, Callable]
    """The child function of each level (`quick`: the start check, `full`: the full benchmark), module-level so that
    a spawn child can import it: `job(progress, cancel, wrap, **options) -> ("start" | "full", rows)`. `wrap(certify,
    cameras=False)` gives a package's `certify` its `abandon` (format 2.4)."""
    plans: Callable[..., tuple]
    """`plans(level, **options)`: each package's `certify_plan(level)` in its run order."""
    manager: Callable[[], Any]
    """The app's `CheckManager`; it raises `RuntimeError` while the app has none."""
    holds: Callable[[], tuple]
    """What work runs now (`PipelineHold`): a check is refused while any runs."""
    hung_cameras: Callable[[], list]
    """The camera ids whose mode read hung (skellycam's `hung_camera_ids`): a check that opens cameras is refused."""
    wedged_cameras: Callable[[], Mapping[str, tuple[str, str]]]
    """`{camera_id: (name, code)}` of each camera whose failure blocks (skellycam's `wedged_camera_ids()`): a check that
    opens cameras is refused. The name is empty when the app does not know it."""
    log_queue: Callable[[], Any] = lambda: None
    """The queue that a check child sends its log records to, or None."""
    reviewed_rows: tuple[dict, ...] = ()
    """The reviewed rows "this platform is certified for the app": `{"platform", "kind": "full", "issue", "reviewed"}`."""
    lock_on_new_platform: bool = True
    """The app is locked until the start check ran on a new platform (C8)."""
    lock_condition: Callable[[], bool] = _no_lock_condition
    """An extra condition of the lock, for example "at least one camera is detected"."""
    platform_key: Callable[[], str | None] | None = None
    """This system's platform key; None: `host_block()["os"]["key"]`. Called often: the app caches it."""
    gated_kinds: Mapping[str, str] = field(default_factory=lambda: {"cameras": "cameras", "realtime": "processing",
                                                                    "posthoc": "processing"})
    """The claim kinds that the lock refuses, with their words in the refusal."""
    on_crash: Callable[[dict, str | None], None] | None = None
    """`on_crash(record, crashed check)`: the app's own work after a crash of a check child (freemocap: the failed EP
    pair)."""
    unchecked_cameras: Callable[[], list[dict]] = lambda: []
    """Each unchecked camera model of the last detection: `{device, product, name, label, camera_ids, not_now}`
    (skellycam's `unchecked_models()`). Read at each state snapshot, so it must do no I/O. Default: none."""
    cameras_checked: Callable[[dict], None] | None = None
    """`cameras_checked(end)`: once after each run with a camera part ends (start check, full benchmark, camera only),
    before a camera can open again. `end` has `wedged_ids` (the camera ids that certify left wedged, or None when it
    gave none), `wedged_labels` (the labels of its `release:<label>` rows of `camera-wedged`), `selected` (the camera
    labels of the run; None: each camera) and `stopped_badly`. freemocap: mark the cameras again and hold the wedged
    ones. It runs off the event loop."""


_app: CertifyApp | None = None
VALUES_ENV_VAR = "SKELLYCAM_CERTIFY_VALUES"


def configure(app: CertifyApp | None) -> None:
    """Use these values; None: read the app's `certify_values` module again at the next use."""
    global _app
    _app = app


def current() -> CertifyApp:
    global _app
    if _app is None:
        # A host that imports this folder names its module: the root package here is `skellycam` in each host. A
        # module that does not import raises, with no fall back to the values of SkellyCam.
        module = os.environ.get(VALUES_ENV_VAR) or f"{__name__.split('.')[0]}.certify_values"
        _app = importlib.import_module(module).certify_app()
    return _app


def certify_folder() -> Path:
    return Path(current().data_folder()) / "certify"
