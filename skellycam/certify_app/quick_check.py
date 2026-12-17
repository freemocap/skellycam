"""The certify checks of the app: one at a time, each in a child process (decision 9, F7 to F9).

A check is a job that the app gives: a module-level child function and its options. The start check and the full
benchmark are the app's `CertifyApp.jobs` (`start_check.run_start_check` and `run_full_check` with the app's packages);
an app can run its own job of one item too (freemocap: the quick check of one EP on one GPU, `CheckManager.start` with
a `pair`). Progress comes back through a queue, cancel is a `multiprocessing.Event`, and the latest complete progress
message is the job state (decision 9). A check is refused while anything that does work runs (the app's holds), and
every such start is refused while a check runs (F7, decision 20, H1); both sides check and register under one lock (H2).
Nothing is queued (F8). The child must not be daemonic: `certify()` runs its probe and image run in `spawn` children of
its own.

The full benchmark (fifth grilling, "Full benchmark") is the same job at level full: every package's `certify("full")`
in the run order, started only once the start check passed, with the same refusals, crash record and cancel. Its
progress has one row per package, or per group of its checks that the app names (`row_group`, `row_pair`), and a count
of every package's finished checks.

The app's own parts of the state (freemocap: skellytracker's EP items and its Auto choice) come from `read_status`,
whose `items` and `auto` this module only passes on, and from the hooks that an app's subclass gives.
"""
import logging
import multiprocessing
import multiprocessing.queues
import multiprocessing.synchronize
import os
import signal
import sys
import threading
import time
import uuid
from collections.abc import Callable, Collection
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, fields, replace
from multiprocessing.sharedctypes import Synchronized
from queue import Empty

from fastapi import HTTPException
from skellycam.core.ipc.process_management.managed_worker import ManagedWorker, WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.types.type_overloads import SharedValue

from . import crash_record
from .app import current
from .state import (
    CertificationHost,
    CertificationPair,
    CertificationRun,
    CertificationRunRow,
    CertifyState,
    PendingReport,
    PipelineHold,
    StartCheckResult,
    UncheckedCamera,
)

logger = logging.getLogger(__name__)

STATUS_REFRESH_SECONDS = 5.0  # the store can also change outside a check (a CLI check, an install, unclean exits)
# While the check's process is alive, `run.heartbeat` counts up this often: a "still running" signal for the dialog's
# hung line, also while a check sends no progress (owner Q330, ADR-X57J).
HEARTBEAT_SECONDS = 30.0
CANCEL_GRACE_SECONDS = 5.0  # a set cancel stops certify()'s own child within about a second, then it writes its report
# While skellycam's certify() runs, a stop waits for its return: it restores the camera controls in the calling process,
# and a kill loses that restore. skellycam's bound is 52.5 s + 14.5 s for each checked camera: at most 23 s for the end
# of the running check, the close (5 s + 8 s for each camera), 14 s before its own kill, and the re-check (6.5 s for
# each camera); shortcut: sized for 8 cameras, as the camera count is not known here. The kill after it stays as the
# last resort; the owner decides it (ADR-CK2N).
CAMERA_CANCEL_GRACE_SECONDS = 53 + 14.5 * 8
# The check child ends its check when the backend's heartbeat is older than this (the backend's own rule for its
# children; the parent's death is seen at once, `_run`).
BACKEND_HEARTBEAT_TIMEOUT_SECONDS = 300.0
# On Windows a spawn child re-imports the module tree; a short wait before the start keeps spawns apart.
SPAWN_STAGGER_SECONDS = 0.25 if sys.platform == "win32" else 0.0


class StartRefused(HTTPException):
    """A refused start, of a check or of a pipeline. `status` is the HTTP status, `detail` the self-describing body.
    FastAPI answers a raised one with that status and `{"detail": detail}`."""

    def __init__(self, status: int, detail: dict) -> None:
        super().__init__(status_code=status, detail=detail)
        Exception.__init__(self, detail["message"])  # `args`, `str()` and `repr()` stay the message, as before
        self.status = status

    __str__ = Exception.__str__
    __repr__ = Exception.__repr__


def _whole_package(package: str) -> Callable[[str], str]:
    return lambda name: package


def _no_pair(name: str, package: str, items: tuple) -> tuple[str | None, str | None] | None:
    return None


def _full_rows(message: dict, items: tuple, row_group: Callable = _whole_package,
               row_pair: Callable = _no_pair) -> tuple[CertificationRunRow, ...]:
    """A full benchmark's progress rows from one package's progress message: one per group of its check names that
    `row_group(package)` gives (by default the whole package), each with the EP key and device key that `row_pair` gives
    (None: no pair)."""
    package = str(message.get("package"))
    step = message.get("step") if message.get("state") == "running" and isinstance(message.get("step"), dict) else {}
    group = row_group(package)
    groups: dict[str, list[dict]] = {}
    for row in message.get("checks") or ():
        if isinstance(row, dict) and isinstance(row.get("name"), str):
            groups.setdefault(group(row["name"]), []).append(row)
    from .start_check import REPORTED_ONLY
    rows = []
    for name, checks in groups.items():
        results = [check.get("result") for check in checks]
        # the roll-up check of a pair: `<label>:pair` from report format 1.11.0, `<label>` before (skellycertify ADR-J96E)
        source = next((check for check in checks if check["name"] in (name, f"{name}:pair")), None)
        rollup = source and source.get("result")
        key, device_key = row_pair(name, package, items) or (None, None)
        # partly-done: some of its checks ended and the rest come later in the run (the CPU's timings follow the pairs)
        state = "running" if isinstance(step.get("name"), str) and group(step["name"]) == name \
            else "done" if None not in results else "waiting" if set(results) == {None} else "partly-done"
        # a row with no roll-up check (the CPU) takes no result from its reported-only checks (owner, Q62)
        counted = [check.get("result") for check in checks if not REPORTED_ONLY.match(check["name"])] or results
        result = rollup or next((result for result in ("fail", "pass", "record-only", "not-run") if result in counted), None)
        if any(check.get("crashed") for check in checks):  # a crashed timing check fails its row, not its pair (owner: TBC)
            result = "fail"
        source = source or next((check for check in checks if check.get("result") == result), {})
        rows.append(CertificationRunRow(name=name, package=package, execution_provider=key, device_key=device_key,
                                        state=state, result=result if state == "done" else None,
                                        reason=source.get("reason") if state == "done" and result == "not-run" else None))
    return tuple(rows)


def _ended(message: dict, crashed: bool, cancelled: Collection[str] = ()) -> dict:
    """A package's newest progress message as its run ended, for the final rows: each unfinished check `not-run`, and the
    running one `fail` after a crash, as the crash record has them, marked so that its row reads failed. `cancelled`: the
    checks that had not ended when a cancel was asked; those that ended `not-run` get the reason `cancelled` (progress
    messages carry no reasons)."""
    step = message.get("step") if crashed and message.get("state") == "running" else None
    step = step.get("name") if isinstance(step, dict) else None

    def end(row):
        if not isinstance(row, dict):
            return row
        if row.get("name") == step:
            return {**row, "result": "fail", "crashed": True}
        row = {**row, "result": "not-run"} if row.get("result") is None else row
        return {**row, "reason": "cancelled"} if row["result"] == "not-run" and row.get("name") in cancelled else row
    return {**message, "state": "done", "checks": [end(row) for row in message.get("checks") or ()]}


def _counted(message: dict) -> tuple[int, int]:
    """(done, total) of the rows that a package's `certify_plan("full")["total"]` counts (format 1.10.0, 2.6): each row
    of its `checks`, also skellytracker's `<label>:jpeg:<name>` rows and the `not-run` rows of a pair that cannot run,
    but no `<check>:exit` row, which the run writes only after an event."""
    rows = [row for row in message.get("checks") or () if isinstance(row, dict) and isinstance(row.get("name"), str)
            and not row["name"].endswith(":exit")]
    return sum(row.get("result") is not None for row in rows), len(rows)


def _end_orphan() -> None:
    """The backend died: end now with certify()'s own children and write no report. The backend's crash record becomes
    the run's one report at the next launch; a cancel here would write a second, `cancelled` one. A running certify()
    of each package got `abandon` first (`_abandonable`), so its clean-up ran unless it outlived the grace."""
    import psutil
    try:
        for child in psutil.Process().children(recursive=True):
            child.kill()
    except psutil.Error:
        pass
    os._exit(1)


def _abandonable(certify, abandon: threading.Event, *running: threading.Event):
    """`certify` given `abandon` (format 1.6.0, 2.4): while it runs, a backend's death sets `abandon` instead of ending the
    child at once, so the run stops its sessions as for a cancel and writes nothing; then the child ends. Each of
    `running` is set while it runs."""
    def run(*args, **options):
        for event in running:
            event.set()
        try:
            return certify(*args, abandon=abandon, **options)
        finally:
            for event in running:
                event.clear()
            if abandon.is_set():
                _end_orphan()
    return run


def _backend_beats(heartbeat_timestamp, global_kill_flag: SharedValue) -> bool:
    """The backend still beats: its heartbeat is at most `BACKEND_HEARTBEAT_TIMEOUT_SECONDS` old. When it is older,
    the whole app ends, as each child of the backend does."""
    since = time.perf_counter() - heartbeat_timestamp.value
    if since <= BACKEND_HEARTBEAT_TIMEOUT_SECONDS:
        return True
    logger.error(f"Main process heartbeat timeout! Last heartbeat was {since:.1f}s ago "
                 f"(timeout: {BACKEND_HEARTBEAT_TIMEOUT_SECONDS}s)")
    global_kill_flag.value = True
    os.kill(os.getpid(), signal.SIGTERM)
    return False


@dataclass
class CheckJob:
    """One check in its child process: the job's progress and result queues, its cancel, and what the backend took."""
    shutdown_self_flag: Synchronized = field(repr=False)
    worker: ManagedWorker = field(repr=False)
    owner_shutdown_flag: Synchronized | None = field(default=None, repr=False)
    pair: CertificationPair | None = None  # None: the start check or the full benchmark of every package
    progress_subscription: multiprocessing.queues.Queue | None = None
    result_subscription: multiprocessing.queues.Queue | None = None
    cancel: multiprocessing.synchronize.Event | None = None
    progress_received: int = 0
    record: dict | None = None  # the crash record's content (crash_record.py)
    level: str = "quick"
    packages: dict = field(default_factory=dict)  # level full: each package's newest progress message
    cancelled: dict = field(default_factory=dict)  # level full: each package's checks that had not ended at the cancel
    package: str | None = None  # the package of the newest progress message taken
    selected_cameras: list | None = None  # the camera labels of the run (`cameras`); None: each camera
    cameras_only: bool = False  # only the camera part runs ("Check now"); its result goes to `camera_results`

    @classmethod
    def create(cls, *, pair: CertificationPair | None, level: str, target: Callable, options: dict,
               worker_registry: WorkerRegistry, global_kill_flag: SharedValue) -> "CheckJob":
        """`target(progress, cancel, wrap, **options)` runs in the child (a module-level function)."""
        owner_shutdown_flag: Synchronized = multiprocessing.Value("b", False)
        shutdown_self_flag: Synchronized = multiprocessing.Value("b", False)
        progress_queue: multiprocessing.queues.Queue = multiprocessing.Queue()
        result_queue: multiprocessing.queues.Queue = multiprocessing.Queue()
        cancel = multiprocessing.Event()
        # shortcut: the app's default start method (spawn on Windows and macOS, as decision 9 asks); Linux forks
        # until skellycam's ManagedProcess takes a context.
        worker = worker_registry.create_worker(
            shutdown_flag=owner_shutdown_flag, worker_mode=WorkerMode.PROCESS, target=cls._run,
            name=f"QuickCheck-{uuid.uuid4().hex[:6]}", log_queue=current().log_queue(), daemon=False,
            kwargs=dict(target=target, options=options, progress_pub=progress_queue, result_pub=result_queue,
                        cancel=cancel, shutdown_self_flag=shutdown_self_flag, owner_shutdown_flag=owner_shutdown_flag,
                        global_kill_flag=global_kill_flag, heartbeat_timestamp=worker_registry.heartbeat_timestamp))
        return cls(shutdown_self_flag=shutdown_self_flag, worker=worker, owner_shutdown_flag=owner_shutdown_flag,
                   pair=pair, progress_subscription=progress_queue, result_subscription=result_queue, cancel=cancel,
                   level=level)

    @staticmethod
    def _run(*, target: Callable, options: dict, progress_pub, result_pub, cancel, shutdown_self_flag: Synchronized,
             owner_shutdown_flag: Synchronized, global_kill_flag: SharedValue, heartbeat_timestamp) -> None:
        # skellycam's camera processes refuse a fork, and a spawn child takes this method from its parent; this child
        # itself forks on Linux (see `create`)
        multiprocessing.set_start_method("spawn", force=True)
        abandon, running, cameras = threading.Event(), threading.Event(), threading.Event()  # cameras: skellycam's runs

        def wrap(certify, cameras_part: bool = False):
            """A package's `certify` given `abandon`; `cameras_part`: it opens cameras, with their longer grace."""
            return _abandonable(certify, abandon, running, *((cameras,) if cameras_part else ()))

        def watch() -> None:  # a stop or the backend's exit sets the cancel that certify() polls; its death abandons the run
            parent = multiprocessing.parent_process()
            abandoned = None
            # Poll, never `cancel.wait()`: a process that dies while waiting on a multiprocessing.Event makes the next
            # `set()` block forever (its Condition waits for the dead waiter to wake).
            while True:
                if abandoned is None and parent is not None and not parent.is_alive():
                    abandoned = time.monotonic()
                    abandon.set()
                # with no certify() running (between packages) it ends at once; a running one gets the cancel's grace
                grace = CAMERA_CANCEL_GRACE_SECONDS if cameras.is_set() else CANCEL_GRACE_SECONDS
                if abandoned is not None and (not running.is_set() or time.monotonic() - abandoned > grace):
                    _end_orphan()
                go_on = not global_kill_flag.value and not owner_shutdown_flag.value \
                    and _backend_beats(heartbeat_timestamp, global_kill_flag)
                if not cancel.is_set() and (shutdown_self_flag.value or not go_on):
                    cancel.set()
                time.sleep(0.2)

        threading.Thread(target=watch, name="QuickCheckWatch", daemon=True).start()

        def publish(result) -> None:
            # Each queue has its own feeder thread: flush every progress message (the last one says each check ended)
            # into its pipe before the result, which the backend reads first and then ends the run.
            progress_pub.close()
            progress_pub.join_thread()
            result_pub.put(result)

        try:
            publish(target(progress_pub.put, cancel, wrap, **options))
        except Exception as error:  # noqa: BLE001 - the class name only: an error text can hold a path
            logger.exception("The check %s raised", getattr(target, "__name__", target))
            publish(("error", type(error).__name__))

    @property
    def is_alive(self) -> bool:
        return self.worker.is_alive()

    def start(self) -> None:
        if self.worker.is_alive():
            raise RuntimeError(f"the check worker '{self.worker.name}' is already running")
        if SPAWN_STAGGER_SECONDS > 0:
            time.sleep(SPAWN_STAGGER_SECONDS)
        self.worker.start()

    def shutdown(self) -> None:
        """Signal the child to stop, then end it (SIGTERM, then SIGKILL), and let its queues go without a flush."""
        self.worker.mark_stopping()
        self.shutdown_self_flag.value = True
        if self.worker.is_alive():
            self.worker.terminate_gracefully()
        else:
            self.worker._reap()
        for item in fields(self):  # an untimed atexit join of a queue of a dead child would hang the exit
            value = getattr(self, item.name, None)
            if hasattr(value, "close") and hasattr(value, "cancel_join_thread"):
                value.close()
                value.cancel_join_thread()

    def drain_progress(self) -> dict | None:
        """The newest of the waiting progress messages (each is the complete state of its package), or None; at level
        full each package's newest goes to `packages`, so one package's last message is not lost to the next's first."""
        latest = None
        while True:
            try:
                latest = self.progress_subscription.get_nowait()
            except (Empty, OSError, ValueError):
                return latest
            self.progress_received += 1
            self.package = latest.get("package")
            if self.level == "full":
                self.packages[latest.get("package")] = latest

    def poll_result(self) -> tuple | None:  # (result, reason), or ("start" | "full", per-package rows)
        try:
            return self.result_subscription.get_nowait()
        except (Empty, OSError, ValueError):
            return None

    @property
    def cameras(self) -> bool:
        """skellycam's part can run: it runs first, so until another package's progress comes."""
        return self.pair is None and self.package in (None, "skellycam")

    def end(self) -> None:
        """Cancel, give certify() time to stop its own children and write its report, then end the process tree. skellycam
        runs first, so before another package's progress its part can run, with its longer grace."""
        # A child that died while its watch thread held the Event's lock makes `set()` block forever; a dead child needs
        # no cancel. shortcut: a death between this check and `set()` can still block; a timed lock would close that gap.
        if self.worker.is_alive():
            self.cancel.set()
        self.worker.join(timeout=CAMERA_CANCEL_GRACE_SECONDS if self.cameras else CANCEL_GRACE_SECONDS)
        if self.worker.is_alive() and self.worker.pid is not None:
            import psutil
            try:
                parent = psutil.Process(self.worker.pid)
                for child in parent.children(recursive=True):
                    child.kill()
            except psutil.Error:
                pass
        self.shutdown()


def unchecked_cameras() -> tuple[UncheckedCamera, ...]:
    """Each unchecked camera model of the last detection (`CertifyApp.unchecked_cameras`), read at each snapshot."""
    return tuple(UncheckedCamera(device=str(item["device"]), product=item.get("product"), name=str(item["name"]),
                                 label=str(item["label"]), camera_ids=tuple(str(camera_id) for camera_id in item["camera_ids"]),
                                 not_now=bool(item["not_now"]))
                 for item in current().unchecked_cameras())


def read_shared_status() -> tuple:
    """`(host, items, auto, pending reports)` with no item of the app's own: this host and the hand-in list."""
    import socket

    from .relay import hand_in_reports
    host = CertificationHost(name=socket.gethostname(), os=str((current().host_block().get("os") or {}).get("label") or ""))
    return host, (), None, tuple(PendingReport(report_id=row["report_id"], has_failure=bool(row["has_failure"]))
                                 for row in hand_in_reports())


@dataclass
class CheckManager:
    """At most one check, its state, and the cached status for the `certification` field."""
    global_kill_flag: SharedValue  # the app's flag: skellycam makes it with no lock
    worker_registry: WorkerRegistry
    lock: threading.Lock = field(default_factory=threading.Lock)
    # H2: the check's admission and every other start check and register under this lock, held only for that step.
    # A threading lock: the check starts in a thread-pool route, the other starts on the event loop or in threads.
    admission_lock: threading.Lock = field(default_factory=threading.Lock)
    claims: list[PipelineHold] = field(default_factory=list)  # starts admitted and not yet returned
    job: CheckJob | None = None
    run: CertificationRun | None = None
    read_status: object = read_shared_status  # `(host, items, auto, pending reports)`; items and auto are the app's
    start_results: tuple[StartCheckResult, ...] = ()  # how the last start check of this server session ended
    start_released: bool = False  # a start check ended other than by a cancel in this server session (decision 14)
    full_results: tuple[StartCheckResult, ...] = ()  # how the last full benchmark of this server session ended
    full_rows: tuple[CertificationRunRow, ...] = ()  # its rows as it ended, until the next one starts
    camera_results: tuple[StartCheckResult, ...] = ()  # how the last camera-only check of this server session ended
    read_start_needed: object = None  # tests: a stand-in for `start_check.start_check_needed`
    read_full_needed: object = None  # tests: a stand-in for it with `full=True`; else `read_start_needed`'s answer
    _start_needed: bool | None = None  # None until the first status read: the gated starts are refused until then
    _required_run: bool = False  # the running start check started while required: the lock holds until its end or cancel
    _full_needed: bool | None = None  # the same, but the recorded own row must pass: the full benchmark's gate (Q79)
    _parts: tuple | None = None
    _parts_read_at: float = 0.0
    heartbeat_seconds: float = HEARTBEAT_SECONDS  # tests: a short period
    _beat_at: float = 0.0

    def __post_init__(self) -> None:
        """A crash record left by the last server session: that check crashed. Its report is kept, the gated starts
        are released as after any ended start check, and nothing runs again by itself."""
        record = crash_record.read()
        if record is None:
            return
        package = crash_record.recover(record)
        crash_record.remove()
        pair = record.get("pair")
        if record.get("level") == "full":
            self.full_results = (StartCheckResult(package, "fail", "crashed"),)
        elif isinstance(pair, dict):
            self.item_ended(CertificationPair(str(pair.get("execution_provider")), pair.get("device_key")),
                            ("fail", "crashed"))
        else:
            self.start_results, self.start_released = (StartCheckResult(package, "fail", "crashed"),), True
        logger.warning("A certify check of %s crashed in the last server session; its report is kept", package)

    # - The app's hooks: freemocap's subclass gives its EP and GPU parts -

    def item_ended(self, pair: CertificationPair, result: tuple) -> None:
        """A check of one item ended with `(result, reason)`; the app keeps it in its own state."""

    def describe_item(self, pair: CertificationPair, items: tuple) -> str:
        """The check of one item in words, for the start of a sentence after "the"."""
        return f"the check of {pair.execution_provider}"

    def item_job(self, pair: CertificationPair, options: dict) -> tuple[Callable, dict]:
        """The child function and options of the check of one item."""
        raise NotImplementedError("this app has no check of one item")

    def job_options(self, level: str, options: dict) -> dict:
        """The options of the app's job of a level (`CertifyApp.jobs`)."""
        return options

    def row_group(self, package: str) -> Callable[[str], str]:
        """The row of a full benchmark that a check name of this package goes to (`_full_rows`)."""
        return _whole_package(package)

    def row_pair(self, name: str, package: str, items: tuple) -> tuple[str | None, str | None] | None:
        """The EP key and device key of a full benchmark row, or None."""
        return None

    def refuse_for_claims(self, kind: str) -> None:
        """Refuse a start of `kind` for a claim of the app's own kind."""

    def hold_text(self, hold: PipelineHold) -> str:
        return f"{hold.kind} {hold.id}"

    # - The manager -

    @property
    def items(self) -> tuple:
        return self._parts[1] if self._parts else ()

    @property
    def running(self) -> bool:
        return self.job is not None

    @property
    def camera_close_seconds(self) -> float | None:
        """How long an exit can wait for skellycam's part of the running check to close the cameras (`end`), or None
        when that part does not run. Electron waits that much longer before its kill (ADR-D5NG)."""
        job = self.job
        return CAMERA_CANCEL_GRACE_SECONDS if job is not None and job.cameras else None

    @property
    def start_required(self) -> bool:
        # the child writes the record at the run's end, before the backend reaps the run, so the store alone would
        # release the lock a moment before the run ends
        run = self.run
        if self._required_run and run is not None and run.state != "cancelling":
            return True
        return self._start_needed is not False and not self.start_released

    def refuse_pipeline_start(self, kind: str) -> None:
        """F7, H1: a start of work is refused while a check runs, and a camera or pipeline start while the start check is
        required. The refusal is this request's answer, not a stored gate."""
        app = current()
        if kind in app.gated_kinds and self.start_required:
            raise StartRefused(409, {
                "code": "start-check-required",
                "message": f"{app.display_name} is still starting; try again in a moment." if self._start_needed is None
                else f"{app.display_name} must finish its system checks before {app.gated_kinds[kind]} can start."})
        run = self.run
        if kind == "detect" and (run is None or run.items):
            return  # only the start check and the full benchmark open the cameras, so only they refuse a Detect (ADR-D5NG)
        if run is not None:
            item = run.items[0] if run.items else None
            raise StartRefused(409, {
                "code": "quick-check-running",
                "message": f"{self.describe_run(run)} is running; the {kind} start was refused. Start again when the "
                           "check ends.",
                "run": {"execution_provider": item and item.execution_provider, "device_key": item and item.device_key,
                        "done": run.done, "total": run.total}})
        self.refuse_for_claims(kind)

    def _what(self, pair: CertificationPair | None) -> str:
        return "the start check" if pair is None else self.describe_item(pair, self.items)

    def describe(self, pair: CertificationPair | None) -> str:
        """The check in words, capitalised for the start of a sentence."""
        text = self._what(pair)
        return text[0].upper() + text[1:]  # not str.capitalize(): it lowercases the labels

    def held_text(self, held: tuple[PipelineHold, ...]) -> str:
        """The running work in a refusal, each by the app's words (`hold_text`), each text once (two open groups)."""
        return ", ".join(dict.fromkeys(self.hold_text(hold) for hold in held))

    def describe_run(self, run: CertificationRun) -> str:
        return "The full benchmark" if run.level == "full" else self.describe(run.items[0] if run.items else None)

    def status_changed(self) -> None:
        """Read the status again at the next refresh (for example an EP pack install or remove ended)."""
        self._parts_read_at = float("-inf")

    def claim(self, kind: str) -> PipelineHold:
        """H2: refuse while a check runs, else register a claim that a check's admission sees until `release`."""
        with self.admission_lock:
            self.refuse_pipeline_start(kind)
            claim = PipelineHold(kind, "starting")
            self.claims.append(claim)
            return claim

    def release(self, claim: PipelineHold) -> None:
        with self.admission_lock:
            self.claims.remove(claim)

    @contextmanager
    def admit(self, kind: str):
        """Run one start of work under a claim: by its end the work itself is listed by `holds`, or it failed."""
        claim = self.claim(kind)
        try:
            yield
        finally:
            self.release(claim)

    def start(self, *, pair: CertificationPair | None = None, seconds_estimate: int | None,
              holds: Callable[[], tuple[PipelineHold, ...]], level: str = "quick", **options) -> CertificationRun:
        """`holds` lists what runs (claims included); it is read under the admission lock and must not take it.
        `pair` None starts the start check of every package; `level` full the full benchmark (`pair` None). `options`
        go to the job (freemocap: `blender_exe_path`, `ui_remote`, `remove_data`)."""
        what = "full benchmark" if level == "full" else "quick check"
        target, options = self.item_job(pair, options) if pair is not None else (current().jobs[level],
                                                                                 self.job_options(level, options))
        with self.lock:
            with self.admission_lock:
                if self.run is not None:
                    running = self.run.items[0] if self.run.items else None
                    raise StartRefused(409, {
                        "code": "quick-check-running",
                        "message": f"{self.describe_run(self.run)} is running; the {what} start was refused. Start "
                                   "again when the check ends.",
                        "run": {"execution_provider": running and running.execution_provider,
                                "device_key": running and running.device_key}})
                if level == "full" and self._full_needed is not False:  # a fact of now: a real pass is recorded (Q79)
                    raise StartRefused(409, {
                        "code": "start-check-not-passed",
                        "message": "The full benchmark can start once the start check has passed on this system."})
                held = holds()
                if held:  # the names `pipelines-running` and `gpu_held_by` are historical: they cover all work (H1)
                    raise StartRefused(409, {
                        "code": "pipelines-running",
                        "message": f"The {what} cannot start while other work runs: {self.held_text(held)}. Stop it "
                                   "first.",
                        "gpu_held_by": [{"kind": hold.kind, "id": hold.id} for hold in held]})
                self._required_run = pair is None and level == "quick" and self.start_required
                self.run = CertificationRun(level=level, items=(pair,) if pair else (), seconds_estimate=seconds_estimate,
                                            cameras_only=bool(options.get("only_cameras")))
                if level == "full":
                    self.full_rows = ()
            try:  # the spawn is outside the admission lock; the run set above refuses other starts meanwhile
                job = CheckJob.create(pair=pair, level=level, target=target, options=options,
                                      worker_registry=self.worker_registry, global_kill_flag=self.global_kill_flag)
                job.start()
            except BaseException:
                self.run = None
                raise
            job.selected_cameras, job.cameras_only = options.get("cameras"), self.run.cameras_only
            job.record = {"level": level, "pair": asdict(pair) if pair else None,
                          "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "message": None}
            crash_record.write(job.record)
            self.job, self._beat_at = job, time.monotonic()
            logger.info("%s started", self.describe_run(self.run))
            return self.run

    def cancel(self) -> CertificationRun | None:
        """Ask the running check to stop; it ends within about a second and its report says `cancelled`."""
        with self.lock:
            if self.job is not None:
                self.job.cancel.set()
                self.job.cancelled = {package: {row.get("name") for row in message.get("checks") or ()
                                                if isinstance(row, dict) and row.get("result") is None}
                                      for package, message in self.job.packages.items()}
                self.run = replace(self.run, state="cancelling")  # the UI's lock of a full benchmark ends at once
            return self.run

    def _rows(self, message: dict) -> tuple[CertificationRunRow, ...]:
        return _full_rows(message, self.items, self.row_group, self.row_pair)

    def refresh(self) -> None:
        """Take the newest progress, reap an ended check, and re-read the store after a check and every few seconds.

        An ended check is reaped in the order of `shutdown()` (ADR-E9BT): under the lock its results are set and
        `job` cleared (no second reap), then `job.end()`, the crash record and the app's `cameras_checked` run, and
        only then is `run` cleared. While `run` is set each camera apply and each Detect is refused, so the hold of a
        wedged camera is in place before a camera can open again; a raise there still clears `run`."""
        ended = False
        with self.lock:
            job = self.job
            if job is not None:
                result = job.poll_result()  # before the drain: the progress sent before the result is then taken too
                message = job.drain_progress()
                if message is not None:
                    job.record["message"] = message
                    crash_record.write(job.record)
                    done, total, rows = int(message.get("done", 0)), message.get("total"), ()
                    if job.level == "full":  # every package so far, counted as their plans count
                        counts = [_counted(package) for package in job.packages.values()]
                        done, total = sum(done for done, _ in counts), sum(total for _, total in counts)
                        rows = tuple(row for package in job.packages.values() for row in self._rows(package))
                    self.run = replace(self.run, state="cancelling" if job.cancel.is_set() else str(message.get("state")),
                                       done=done, total=total, package=message.get("package"), rows=rows)
                if result is None and not job.is_alive:
                    result = job.poll_result()  # a result sent just before the exit
                    if result is None:
                        result = ("crashed", f"exit-code-{job.worker.exitcode}")
                elif result is None and time.monotonic() - self._beat_at >= self.heartbeat_seconds:
                    self.run, self._beat_at = replace(self.run, heartbeat=self.run.heartbeat + 1), time.monotonic()
                if result is not None:
                    if job.pair is not None:
                        self.item_ended(job.pair, result)
                    elif job.level == "full":  # ("full", per-package results), or a crash or error of the whole child
                        self.full_results = tuple(StartCheckResult(*row) for row in result[1]) if result[0] == "full" \
                            else (StartCheckResult(None, *result),)
                        crashed = result[0] == "crashed"  # after a crash the unfinished checks stay `not-run`
                        self.full_rows = tuple(row for name, package in job.packages.items() for row in self._rows(
                            _ended(package, crashed, () if crashed else job.cancelled.get(name, ()))))
                    else:  # ("start", per-package results), or a crash or error of the whole child
                        results = tuple(StartCheckResult(*row) for row in result[1]) if result[0] == "start" \
                            else (StartCheckResult(None, *result[:2]),)
                        if job.cameras_only:  # "Check now": no start check result, and the lock does not change
                            self.camera_results = results
                        else:
                            self.start_results = results
                            self.start_released |= all(row.reason != "cancelled" for row in self.start_results)
                    self.job, ended = None, True
                    logger.info("%s ended: %s (%d progress messages)", "The full benchmark" if job.level == "full"
                                else self.describe(job.pair), result, job.progress_received)
        if ended:
            try:
                job.end()
                if result[0] == "crashed":  # the child died: the same record as after a crash of the app
                    crash_record.recover(job.record, job.worker.exitcode)
                crash_record.remove()
                if job.pair is None:  # the start check and the full benchmark have a camera part
                    self._cameras_checked(job.selected_cameras, result)
            finally:
                with self.lock:
                    self.run = None
        if ended or self._parts is None or time.monotonic() - self._parts_read_at >= STATUS_REFRESH_SECONDS:
            try:
                parts = self.read_status()
                from .start_check import start_check_needed
                needed = self.read_start_needed or start_check_needed
                full = self.read_full_needed or (needed if self.read_start_needed else
                                                 lambda: start_check_needed(full=True))
                self._start_needed = needed()
                self._full_needed = self._start_needed or full()
            except Exception:  # noqa: BLE001 - the last good status stays; a broken store must not stop progress
                logger.exception("The status could not be read for the certification state")
            else:
                self._parts, self._parts_read_at = parts, time.monotonic()

    @staticmethod
    def _cameras_checked(selected: list[str] | None, result: tuple) -> None:
        """The app's `cameras_checked(end)` after a run with a camera part (ADR-E9BT). A crash or an error of the whole
        child stopped the run badly and gave no wedged ids. `selected`: the camera labels of the run (None: each camera)."""
        hook = current().cameras_checked
        if hook is None:
            return
        camera_end = result[2] if result[0] in ("start", "full") and len(result) > 2 else {}
        end = {"wedged_ids": camera_end.get("wedged_ids"), "wedged_labels": list(camera_end.get("wedged_labels") or ()),
               "selected": selected,
               "stopped_badly": result[0] not in ("start", "full") or bool(camera_end.get("stopped_badly"))}
        try:
            hook(end)
        except Exception:  # noqa: BLE001 - the run must still end; nothing is held, and the log names it
            logger.exception("The cameras of the ended check could not be marked or held")

    def shared_state(self, holds: tuple[PipelineHold, ...]) -> CertifyState | None:
        """The shared part of the `certification` object, or None before the first status read."""
        from .relay import reporting_enabled
        parts = self._parts
        if parts is None:
            return None
        return CertifyState(host=parts[0], run=self.run, gpu_held_by=holds, pending_reports=parts[3],
                            start_required=self.start_required, start_results=self.start_results,
                            full_results=self.full_results, full_rows=self.full_rows,
                            unchecked_cameras=unchecked_cameras(), camera_results=self.camera_results,
                            reporting_enabled=reporting_enabled())

    def shutdown(self) -> None:
        with self.lock:
            job, self.job = self.job, None  # refresh() does not reap the job that the exit ends
        if job is not None:
            logger.info("Ending %s for the backend's exit", self._what(job.pair))
            job.end()
            crash_record.remove()
        with self.lock:  # the run refuses an apply and a Detect until the child, which can hold the cameras, has ended
            self.run = None
