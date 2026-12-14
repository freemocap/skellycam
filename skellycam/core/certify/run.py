"""The caller part of a certify run of skellycam (specs/certify.md 2.1, 2.5, 4.1, 8.3, 9; contract `report-format.md`
of `skellyspecs`, format 1.13.0-alpha.3): the plan, the progress, the cancel, the time limits, phase G, the local
record and the module report.

The caller imports no `comtypes` and opens no camera. The camera steps (`session.py`) run in a spawn session child
with the product `CameraGroupManager` and its camera processes. A test can give `manager` (the session then runs in
a thread of the test process) or a picklable `source_factory` (fake sources in the session child).
"""

import asyncio
import contextlib
import dataclasses
import datetime
import importlib
import json
import logging
import multiprocessing
import os
import platform
import queue
import re
import shutil
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

import psutil

from skellycam.core.camera.capture import camera_checks
from skellycam.core.camera.capture.source import CaptureRequest, ControlSetting
from skellycam.core.certify import catalog, children, disk, opencv_rate, source_tree
from skellycam.core.certify.facts import RAISED, with_facts
from skellycam.core.certify.facts import REASON as REASON_FORM
from skellycam.core.certify.session import Stopped, Unit, run_session
from skellycam.core.device_detection import usb_connection

try:  # 3.5.11 [U Q9 of the new checks]: the log window of skellylogs; an older skellylogs has none, and then the run
    # writes no window
    from skellylogs import LogWindow, Scrubber, prune_windows
except ImportError:  # pragma: no cover - depends on the installed skellylogs
    LogWindow = Scrubber = prune_windows = None

logger = logging.getLogger(__name__)

SCHEMA = "skellycertify.report/1.13.0-alpha.3"  # 3.6.1, 3.7, 3.9 [skellyspecs ADR-ABF7]
PACKAGE = "skellycam"
WINDOW_REASONS = ("crashed", "timed-out", "hung", "bad-output")  # 3.5.11: a `not-run` row with a window
MIB = 1048576  # 3.7: `memory_bytes` in whole MiB (format 1.10.0)
HELD = 0.99  # 3.7 "USB controller": a camera held its rate in the take of the group at 99 % of its mode rate or more
CAPACITY_MAX = 8  # 3.7 "USB controller": at most 8 loads in `capacity`
LEVELS = ("quick", "full")
QUICK_BUDGET_S = float(catalog.QUICK_BUDGET_SECONDS)  # 4.1 [new checks Q6]: 30 s and the encode rate rows
FULL_SESSION_LIMIT_S = 240.0  # 9.3: the limit of a camera block, for the session of this step
DETECT_LIMIT_S = 20.0  # 9.3
RECHECK_LIMIT_S = 5.0  # 8.3: after a cancel, at most 5 s for each touched camera
RECHECK_CRASH_LIMIT_S = 20.0  # 8.3: after a crash or a time-out, at most 20 s for each camera
ANSWER_END_S = 1.0  # 9.3.1 rule 7.4: after its answer a phase G child gets this long to end, then the kill
GRACE_S = 12.0  # 9.3: after a time-out, the camera processes get this long to finish and restore
EXIT_LIMIT_S = 5.0
REAP_LIMIT_S = 1.0  # 2.1.1: an ended child gets this long to give its exit code
ACK_POLL_S = 1.0  # the session child looks for a dead caller at least this often
CALLER_GONE_CLOSE_S = 15.0  # the session child closes its group within this time after its caller died
FOCUS_RESTORE_LIMIT_S = 23.0  # 5.4.1: a stop cause in a window of the auto focus step waits at most this long
FOCUS_STEP_S = 120.0  # 5.4.1, 9.3: the time limit of the session grows by this for each camera of the step
LOCK_FILE = "certify.lock"  # 9.5: one run at a time, beside the record in the base folder
# 9.3: the product closes the camera processes one after the other: a join of 3 s, a terminate and 3 s, a kill and 2 s
CLOSE_BASE_S, CLOSE_PER_CAMERA_S = 5.0, 8.0
PROGRESS_GAP_S = 0.1  # 9.6: at most 10 messages each second
MARKER = ".skellycam-certify"  # 9.5
STOPS = {"cancelled": "cancelled", "abandoned": "cancelled", "over-budget": "over-budget"}  # stop: reason
QUESTIONS = [{"section": None, "id": "lit-as-usual", "text": "Was the room lit as it is when you record?"},
             {"section": None, "id": "all-cameras", "text": "Were all the cameras that you record with attached?"}]
QUESTION_FULL = {"section": None, "id": "camera-ok-after",
                 "text": "Do all the cameras still work in other programs after the run?"}
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
COMMIT = re.compile(r"[0-9a-f]{40}")
TREE_RULE = re.compile(r"[1-9][0-9]*\.[1-9][0-9]*")  # 3.5.16: "<shared>.<repo>"
BUILD_INFO = Path(__file__).resolve().parents[2] / "build_info.json"  # 3.5.2: `skellycam/build_info.json` (P7)


# ---------------------------------------------------------------------------
# The public functions (C 2.1, C 2.6, C 2.8; certify.md 1, 9.1)
# ---------------------------------------------------------------------------

def certify(level: str, progress=None, cancel=None, *, cameras=None, recording_folder=None,
            test_media_dir=None, abandon=None, opencv_checks: bool = False, setups=None) -> dict:
    """Run the certify checks of skellycam and return one module report. skellycam reads and writes nothing in
    `test_media_dir` (2.4). `abandon` (C 1.6.0 2.4) stops the run as a cancel does, and the run stores no result.
    skellycam has no setup check, so `setups` changes nothing (3.7)."""
    return run(level, progress, cancel, cameras=cameras, recording_folder=recording_folder, abandon=abandon,
               opencv_checks=opencv_checks)


def certify_plan(level: str, *, cameras=None, recording_folder=None, test_media_dir=None,
                 opencv_checks: bool = False, setups=None) -> dict:
    """The plan of a run (9.1). It opens no camera and activates no device. `setups` changes nothing (3.7)."""
    return plan(level, cameras=cameras, opencv_checks=opencv_checks)


def _check_level(level):
    if level not in LEVELS:
        raise ValueError(f"level must be 'quick' or 'full', not {level!r}")


def _version() -> str:
    import skellycam
    return skellycam.__version__.lstrip("v")


def _private_terms() -> tuple:
    return catalog.machine_terms()


def _enumerate(backend: str) -> list:
    """The device list with no activation (cap 6.2 step 1); Linux and macOS: the native detection is not built."""
    if backend != "media-foundation":
        return []
    from skellycam.core.camera.capture.media_foundation.detect import detect_media_foundation_cameras
    try:
        return detect_media_foundation_cameras(modes=False, ignore_ctrl_c=True)  # 9.3.1 rule 2
    except Exception as error:
        logger.warning(f"certify plan: the device list failed: {error!r}")
        return []


class _Context:
    """The cameras of a run or a plan: labels, names (9.4), models, the record and the evidence file."""

    def __init__(self, level, devices, cameras, backend, checks_path, evidence_path, os_key, abi, private_terms):
        self.level, self.backend = level, backend
        self.os_key, self.abi = os_key or camera_checks.current_os_key(), abi or camera_checks.current_abi()
        self.platform_key = camera_checks.current_platform()  # 2.5 [ADR-99EA]: only for `checked`
        terms = _private_terms() if private_terms is None else private_terms
        rows, evidence = camera_checks.read_rows(checks_path), camera_checks.read_evidence(evidence_path)
        self.cameras, self.models = [], {}
        for unit_label, device, product in catalog.camera_units(devices, backend, terms):
            key = catalog.device_key(device)
            name = catalog.camera_name(device, terms)
            record_key = key or f"nousb:{device.name}"  # 2.5: the raw display name; the record never leaves the system
            model = catalog.model_of(unit_label)  # the USB id and the product text [skellyspecs ADR-ABF7]
            info = dict(label=unit_label, name=name, device=key, product=product, record_key=record_key, model=model,
                        raw=device,
                        evidence=camera_checks.evidence_state(evidence, key, backend, self.os_key, self.abi,
                                                              product=product) if key else "unknown",
                        checked=camera_checks.checked(rows, record_key, backend, self.os_key, self.abi,
                                                      platform_key=self.platform_key, product=product),
                        base=catalog.base_mode(device))
            self.cameras.append(info)
            self.models.setdefault(model, dict(module=name, device=key, product=product, record_key=record_key,
                                               units=[]))
            self.models[model]["units"].append(info)
        self.virtual = sum(1 for d in devices if d.virtual)
        selected = set(cameras) if cameras is not None else None
        self.reviewed = [] if selected is not None or level == "full" else [
            model for model, m in self.models.items() if m["units"][0]["evidence"] == "verified"]
        self.units = [c for c in self.cameras if (selected is None and c["model"] not in self.reviewed)
                      or (selected is not None and c["label"] in selected)]
        for c in self.units:
            c["module"], c["selected"] = self.models[c["model"]]["module"], True
        self.checked_models = list(dict.fromkeys(c["model"] for c in self.units))

    def unit_specs(self):
        return [(c["label"], c["base"], c["module"]) for c in self.units]

    def kiyo_labels(self):
        """5.4.1: the Kiyo Pros, whose focus rows come last."""
        return tuple(c["label"] for c in self.units if catalog.kiyo_pro(c["raw"]))


def _focus_rows(names) -> int:
    """The count of the planned `<label>:control:autofocus` rows (5.4.1)."""
    return sum(1 for name in names if name.endswith(":" + catalog.FOCUS[1]))


def plan(level, *, cameras=None, devices=None, checks_path=None, evidence_path=camera_checks.EVIDENCE_PATH,
         os_key=None, abi=None, private_terms=None, opencv=None, opencv_checks=False) -> dict:
    """`opencv`: the seam of the block of 10.8 for a test (`devices`); see `run`."""
    _check_level(level)
    backend = catalog.system_backend()
    block = opencv_on(level, opencv_checks, devices, opencv)
    if devices is None:
        devices = _enumerate(backend)
    context = _Context(level, devices, cameras, backend, checks_path, evidence_path, os_key, abi, private_terms)
    # 9.1 [U Q1458]: a quick run with no camera to check checks nothing (C 2.7)
    checks = [] if _nothing_to_check(level, context) else [
        name for name, _ in catalog.planned_checks(level, context.unit_specs(), backend, context.kiyo_labels())]
    focus = _focus_rows(checks)
    opencv_units = []
    if block:
        _, found = _opencv_devices(backend, devices, opencv, _Stops(None, None))
        opencv_units = catalog.opencv_units(found, _private_terms() if private_terms is None else private_terms,
                                            _opencv_keep(cameras, context))
        checks += _opencv_planned(opencv_units)
    unchecked = [dict(label=m["units"][0]["label"], name=m["module"], device=m["device"], product=m["product"])
                 for model, m in context.models.items()
                 if not m["units"][0]["checked"] and m["units"][0]["evidence"] != "verified"]
    risks = [] if level == "quick" else [catalog.RISK] + ([catalog.RISK_FOCUS] if focus else []) + (
        [catalog.RISK_MACOS] if backend == "avfoundation" else [])
    systems = camera_checks._read(evidence_path, "systems", lambda data: data.get("schema") == 1)
    system = next((r for r in reversed(systems) if (r.get("os_key"), r.get("backend")) == (context.os_key, backend)
                   and r.get("state") in ("verified", "known-bad")), None)
    return {
        "package": "skellycam",
        "kind": level,
        "seconds_estimate": catalog.seconds_estimate(level, len(context.units), len(context.checked_models), focus)
        + catalog.OPENCV_SECONDS * len(opencv_units),
        "total": len(checks),  # 3.6.1 [U Q1429, C 2.6]: exact; no row that only an event writes (`session:exit`)
        "risks": risks,
        "downloads": [],
        "system_changes": [],
        "questions": QUESTIONS + ([QUESTION_FULL] if level == "full" else []),
        "setups": [],  # 3.7: no setup check
        "details": {
            "cameras": [dict(label=c["label"], name=c["name"], device=c["device"], product=c["product"],
                             evidence=c["evidence"], checked=c["checked"]) for c in context.cameras],
            "unchecked": unchecked,
            "system_evidence": system["state"] if system else "unknown",
            "virtual": context.virtual,
            "checks": checks,
            **_limits(focus),
        },
    }


def _limits(focus) -> dict:
    """3.6.3 `details.limits`: the limits of the auto focus step when a row of it is planned (5.4.1)."""
    return {"limits": dict(sharpness_floor=catalog.SHARPNESS_FLOOR,
                           sharpness_ratio_min=catalog.SHARPNESS_RATIO_MIN)} if focus else {}


# ---------------------------------------------------------------------------
# Progress (C 2.3, 9.6)
# ---------------------------------------------------------------------------

class _Progress:
    def __init__(self, callback, level, total=None):
        self.callback, self.level, self.total = callback, level, total
        self.last = 0.0
        self.broken = False
        self.named: set[str] = set()  # each check that a progress message named (3.6.1 `not-reached`)

    def done(self, rows) -> int:
        """3.6.1: the ended checks; a `<label>:not-reached` row counts as the checks that it stands for, and a
        `session:exit` row, which the plan does not count [U Q1429], does not count, so `done` equals `total` at the
        end."""
        return sum((r.get("numbers") or {}).get("checks", 1) if name.endswith(":not-reached") else 1
                   for name, r in rows.items() if r is not None and name != "session:exit")

    def send(self, state, rows, step=None):
        if step is not None:
            self.named.add(step)
        if self.callback is None or self.broken:
            return
        wait = self.last + PROGRESS_GAP_S - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        checks = [dict(section=None, name=name, result=None) if r is None else dict(r, section=None)
                  for name, r in rows.items()]
        message = {"package": "skellycam", "kind": self.level, "state": state,
                   "step": None if step is None else {"section": None, "name": step}, "checks": checks,
                   "done": self.done(rows), "total": self.total, "seconds_left": None}
        self.last = time.monotonic()
        try:
            self.callback(message)
        except Exception as error:  # C 2.3: stop calling it and go on
            logger.warning(f"certify: the progress callable raised {type(error).__name__}; no more progress")
            self.broken = True
        except BaseException:  # for example KeyboardInterrupt: it goes to the caller, and the run stops its session
            self.broken = True
            raise


# ---------------------------------------------------------------------------
# The session in a spawn child, or in a thread (2.1)
# ---------------------------------------------------------------------------

def kill_tree(pid: int) -> None:
    """Kill a process and each of its children (C 2.4, C 2.5)."""
    try:
        parent = psutil.Process(pid)
        processes = parent.children(recursive=True) + [parent]
    except psutil.NoSuchProcess:
        return
    _kill(processes)


def _kill(processes) -> None:
    for process in processes:
        with contextlib.suppress(psutil.NoSuchProcess):
            process.kill()
    psutil.wait_procs(processes, timeout=5)


def _sentinels(objects, timeout) -> list:
    """`multiprocessing.connection.wait`. Windows: a console Ctrl-C with a handler in the caller ends a wait of the
    main thread with `InterruptedError` (9.3.1): that wait then gives nothing, and the caller looks again."""
    from multiprocessing.connection import wait
    try:
        return wait(objects, timeout)
    except InterruptedError:
        return []


def _reap(process) -> None:
    """2.1.1: collect a child whose sentinel shows its end: else a zombie stays on Linux and macOS. The sentinel can
    show the end a moment before the exit code is there, so ask again, at most `REAP_LIMIT_S`. `exitcode` never blocks;
    `join` with a timeout above 0 waits with no limit there. A child that `kill_tree` collected has no pid any more."""
    deadline = time.monotonic() + REAP_LIMIT_S
    while process.exitcode is None and psutil.pid_exists(process.pid) and time.monotonic() < deadline:
        time.sleep(0.01)


def _watch_caller(parent, kill, manager, loop_box) -> None:
    """2.1: the session child must not outlive its caller. On the death of the caller: set the kill flag (each camera
    loop ends and its close restores the camera), close the group within a limit, and end the child."""
    from multiprocessing.connection import wait

    wait([parent.sentinel])
    logger.warning("certify: the caller of the session ended; the session closes its cameras and ends")
    kill.value = True
    loop = loop_box.get("loop")
    if loop is not None and loop.is_running():
        with contextlib.suppress(Exception):
            asyncio.run_coroutine_threadsafe(manager.close_all_camera_groups(), loop).result(CALLER_GONE_CLOSE_S)
    os._exit(3)


def _native_capture(source_factory):
    """2.1: certify always uses the native source. With no source factory, the product factory then creates
    `MediaFoundationSource` on Windows, whatever `SKELLYCAM_WINDOWS_CAPTURE` says (T-CERT-32). Linux and macOS have
    no native source before phase 7. Returns a callable that puts the old value back."""
    if source_factory is not None:
        return lambda: None
    old = os.environ.get("SKELLYCAM_WINDOWS_CAPTURE")
    os.environ["SKELLYCAM_WINDOWS_CAPTURE"] = "media_foundation"

    def restore():
        if old is None:
            os.environ.pop("SKELLYCAM_WINDOWS_CAPTURE", None)
        else:
            os.environ["SKELLYCAM_WINDOWS_CAPTURE"] = old
    return restore


def plain_unit(unit: Unit) -> dict:
    """9.3.1 rule 7.1: a `Unit` as plain data for a child. The device is its class (module, name) and its fields."""
    device = unit.device
    return dict(label=unit.label, camera_id=unit.camera_id, index=unit.index, base=unit.base, module=unit.module,
                device=(type(device).__module__, type(device).__qualname__, device.model_dump(mode="json")))


def _unit_of_plain(item: dict) -> Unit:
    module, name, fields = item["device"]
    return Unit(**{**item, "device": getattr(importlib.import_module(module), name).model_validate(fields)})


def _window(devices):
    """3.5.11 [U Q9 of the new checks]: a log window of skellylogs (the warnings and above, the last 200 lines) whose
    scrubber knows the names and the device paths of `devices` (units or detected devices). None when the installed
    skellylogs has no window."""
    if LogWindow is None:
        return None
    devices = [getattr(d, "device", d) for d in devices or ()]
    return LogWindow(Scrubber.for_this_system(camera_names=[d.name for d in devices if getattr(d, "name", None)],
                                              device_paths=[d.path for d in devices if getattr(d, "path", None)]))


def _wants_window(row) -> bool:
    """3.5.11: a check that did not pass writes a window: each `fail`, and a `not-run` of a fault of the run."""
    return row.get("result") == "fail" or (row.get("result") == "not-run" and row.get("reason") in WINDOW_REASONS)


def write_windows(window, rows, child_lines, data_folder, report_id, devices=()) -> list:
    """3.5.11: one file `<data folder>/certify/logs/<report id>/skellycam/<check>.log` for each check row that did not
    pass: the lines that the session child sent for that check, then the lines of this process (the window keeps the
    last 200). Then only the windows of the 5 newest reports stay. Returns the written paths. Never raises: a window
    is a help for a failure issue, not a part of the result."""
    if window is None or LogWindow is None:
        return []
    written = []
    try:
        own = window.lines()
        for row in rows:
            if not _wants_window(row):
                continue
            one = _window(devices) or LogWindow(window.scrubber)  # scrubbed again with the camera names
            one.extend(list(child_lines.get(row["name"], [])) + own)
            path = one.write(data_folder, report_id, PACKAGE, row["name"])
            if path is not None:
                written.append(path)
        prune_windows(data_folder, protect=(report_id,))
    except Exception as error:  # noqa: BLE001 - 3.5.11: a window never breaks the report
        logger.warning(f"certify: the log windows were not written: {type(error).__name__}")
    return written


def _config_and_request(camera_id, index, base, **extra) -> tuple:
    """The `CameraConfig` and the `CaptureRequest` of one camera at `base` (width, height, rate)."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.config.image_resolution import ImageResolution

    width, height, rate = base
    return (CameraConfig(camera_id=camera_id, camera_index=index, resolution=ImageResolution(width=width, height=height),
                         framerate=rate, **extra),
            CaptureRequest(camera_id=camera_id, width=width, height=height, framerate=rate, **extra))


def session_in_child(events, acks, units, work, level, unix, source_factory) -> None:
    """The work of the session child (`children._session_child`): one `CameraGroupManager` with real camera processes
    and the native source (2.1). `units` are plain dicts (`plain_unit`)."""
    from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
    from skellycam.core.ipc.process_management.managed_worker import WorkerMode
    from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry

    units = [_unit_of_plain(item) for item in units]
    _native_capture(source_factory)
    # 9.5: the log file of each camera process goes into the work folder (a log folder that the caller set stays)
    os.environ.setdefault("SKELLYLOGS_LOG_DIR", str(Path(work) / "logs"))
    # The product makes a camera group only in a main process (`parent_process() is None`, the pubsub guards). The
    # session child is the main process of its camera processes (2.1), so it clears its own parent mark. It keeps the
    # handle of its caller first: `_watch_caller` ends the child when the caller dies.
    parent = multiprocessing.parent_process()
    multiprocessing.process._parent_process = None
    from skellylogs import configure_logging
    from skellylogs.handlers.websocket_log_queue_handler import create_websocket_log_queue

    from skellycam import LOG_LEVEL
    # as a camera process does (managed_worker.py): the custom levels, and the log queue of the logs topic
    configure_logging(LOG_LEVEL, ws_queue=create_websocket_log_queue(), use_file_handler=False)
    # recorder.md 9.1 item 1: nothing reads this queue in the session child; no exit waits for its feeder thread
    create_websocket_log_queue().cancel_join_thread()
    error = None
    registry = None
    try:
        kill = multiprocessing.Value("b", False)
        registry = WorkerRegistry(global_kill_flag=kill, worker_mode=WorkerMode.PROCESS)
        registry.start_heartbeat()
        manager = CameraGroupManager(global_kill_flag=kill, worker_registry=registry, source_factory=source_factory)
        manager.detected_cameras = {unit.camera_id: unit.device for unit in units}
        loop_box = {}
        if parent is not None:
            threading.Thread(target=_watch_caller, args=(parent, kill, manager, loop_box), name="certify caller watch",
                             daemon=True).start()

        def begin(name):
            events.put(("begin", name))
            while True:  # a bounded wait: a caller that died gives no answer
                try:
                    ok = acks.get(timeout=ACK_POLL_S)
                    break
                except queue.Empty:
                    if parent is not None and not parent.is_alive():
                        raise Stopped() from None
            if not ok:
                raise Stopped()

        window = _window(units)

        def done(result):  # 3.5.11: the window of the session child goes before the row of a check that did not pass
            if window is not None and _wants_window(result):
                events.put(("fact", ("log", (result["name"], window.lines()))))
            events.put(("done", result))

        async def main():
            loop_box["loop"] = asyncio.get_running_loop()
            with window.capture() if window is not None else contextlib.nullcontext():
                await run_session(manager, units, work, level, unix, begin, done,
                                  lambda kind, value: events.put(("fact", (kind, value))), time.sleep)

        asyncio.run(main())
    except Stopped:
        pass
    except BaseException as caught:  # a fault of the session: its class name is the reason (15)
        logger.exception("certify: the session failed")
        error = type(caught).__name__
    finally:
        if registry is not None:
            with contextlib.suppress(Exception):
                registry.shutdown_all()
        events.put(("end", error))


class _ChildSession:
    def __init__(self, units, work, level, unix, source_factory):
        context = multiprocessing.get_context("spawn")
        self.events, self.acks = context.Queue(), context.Queue()
        self.process = context.Process(target=children._session_child, name="skellycam certify session",
                                       args=(self.events, self.acks, tuple(plain_unit(u) for u in units), str(work),
                                             level, unix, source_factory))
        self.process.start()
        self.tree: dict[int, psutil.Process] = {}  # each process of the tree that the caller has seen
        self.closed = False
        self.waited = False  # the one wait of a stop for the end of the main process (9.3)
        self.born = None  # the create time of the main process: rule 2 of the lookup (9.3)
        with contextlib.suppress(psutil.Error):
            self.born = psutil.Process(self.process.pid).create_time()

    def alive(self):
        # The sentinel, not `is_alive()`: `kill_tree` reaps the child with psutil, and on POSIX `is_alive()` of a child
        # that another call reaped stays True for ever (the drive loop then never ended on Linux) [ADR-HQE5].
        return not _sentinels([self.process.sentinel], 0)

    def remember(self):
        """Keep the camera processes of the child: after the child ends, its children have no parent to find."""
        if not self.alive():  # 2.1.1 rule 7: on POSIX its pid can belong to another process
            return
        with contextlib.suppress(psutil.Error):
            for process in psutil.Process(self.process.pid).children(recursive=True):
                self.tree.setdefault(process.pid, process)

    def _find_unseen(self):
        """9.3: add the processes of the session child that `remember()` did not see, and their children. Windows keeps
        the pid of a dead parent as the parent pid; on Linux and macOS a stop asks only while it lives (Q1220)."""
        try:
            pid = self.process.pid  # rule 3: ValueError when the handle is closed, so the pid can be reused
        except ValueError:
            return
        if self.born is None:
            return
        with contextlib.suppress(psutil.Error, OSError):
            parents = psutil._ppid_map()  # private: one snapshot, held by the pin psutil==7.2.2 and T-CERT-219
            for child, parent in parents.items():
                if parent != pid or child in self.tree:  # rule 1
                    continue
                with contextlib.suppress(psutil.Error):
                    process = psutil.Process(child)
                    if process.create_time() >= self.born:  # rule 2: not an older orphan of a reused pid
                        for found in [process, *process.children(recursive=True)]:
                            self.tree.setdefault(found.pid, found)

    def ack(self, ok):
        self.acks.put(ok)

    def _left(self):
        return [p for p in self.tree.values() if p.is_running()]

    def stop(self, mode="kill"):
        """`kill`: the tree at once (a cancel, the end of the budget, C 2.4). `grace`: 9.3, the main process of the
        child first; each camera process sees the dead server, finishes its files and restores its camera; after
        GRACE_S the rest of the tree is killed. Nothing is left after a stop."""
        self.remember()
        if self.alive():
            if mode == "kill":
                kill_tree(self.process.pid)
            else:
                self.process.kill()
        if not self.waited:  # one wait for each session, not in each stop
            self.waited = True
            with contextlib.suppress(ValueError):  # a closed handle: the lookup finds nothing
                _sentinels([self.process.sentinel], EXIT_LIMIT_S)
        if os.name == "nt" or self.alive():  # 2.1.1 rule 7: as in `remember()`; Windows keeps the pid
            self._find_unseen()
        if not self.alive():  # before the grace wait: a Ctrl-C can end that wait, and no stop follows
            _reap(self.process)
        if mode == "grace":
            with contextlib.suppress(psutil.Error):
                psutil.wait_procs(self._left(), timeout=GRACE_S)
        _kill(self._left())

    def exit_code(self):
        return self.process.exitcode

    def finish(self) -> bool:
        """True when the child gave its result and did not end (C 2.5 `exit`)."""
        self.process.join(EXIT_LIMIT_S)
        hung = self.alive()
        if hung:
            self.stop("kill")
        self.process.join(EXIT_LIMIT_S)
        if not self.closed:
            self.closed = True
            for channel in (self.events, self.acks):
                channel.close()
                channel.cancel_join_thread()
        return hung


class _ThreadSession:
    """The session in a thread of this process, for the tests (no kill: a stop takes effect at the next `begin`)."""

    def __init__(self, manager, units, work, level, unix, sleep):
        self.events, self.acks, self.stopped = queue.Queue(), queue.Queue(), threading.Event()
        self.restore_capture = _native_capture(manager.source_factory)  # put back at `stop` and `finish`

        def begin(name):
            if self.stopped.is_set():
                raise Stopped()
            self.events.put(("begin", name))
            if not self.acks.get():
                raise Stopped()

        def target():
            error = None
            try:
                asyncio.run(run_session(manager, units, work, level, unix, begin,
                                        lambda r: self.events.put(("done", r)),
                                        lambda kind, value: self.events.put(("fact", (kind, value))), sleep))
            except Stopped:
                pass
            except BaseException as caught:
                logger.exception("certify: the session failed")
                error = type(caught).__name__
            self.events.put(("end", error))

        self.thread = threading.Thread(target=target, name="certify session", daemon=True)
        self.thread.start()

    def alive(self):
        return self.thread.is_alive()

    def remember(self):
        pass

    def ack(self, ok):
        self.acks.put(ok)

    def stop(self, mode="kill"):
        self.stopped.set()
        self.acks.put(False)
        self.restore_capture()

    def exit_code(self):
        return None

    def finish(self) -> bool:
        self.thread.join(120)
        self.restore_capture()
        return False


class _Stops:
    """The stop of the caller: `abandoned` (C 1.6.0 2.4: it wins over a cancel), `cancelled`, or None."""

    def __init__(self, cancel, abandon):
        self.cancel, self.abandon = cancel, abandon

    def cause(self):
        if self.abandon is not None and _is_set(self.abandon):
            return "abandoned"
        if self.cancel is not None and _is_set(self.cancel):
            return "cancelled"
        return None


@dataclasses.dataclass
class _Driven:
    current: str | None
    stop: str | None
    error: str | None
    facts: dict
    pending: list  # each check that started and has no result, in order
    closing: bool = False  # the session started the close of its group
    clean: bool = False  # the session closed its group itself and ended: the close restored each camera
    # 5.4.1: the labels whose auto focus can be off (the answer True to `begin("<label>:auto-off:af")`, no "on" yet),
    # and whether the caller refused a `begin` in such a window
    windows: set = dataclasses.field(default_factory=set)
    refused: bool = False


RESULTS = ("pass", "fail", "not-run", "record-only")  # C 3.4
_PAIR = lambda item: isinstance(item, tuple) and len(item) == 2 and isinstance(item[0], str)  # noqa: E731
FACTS = {"closing": lambda item: item is None, "touched": lambda item: isinstance(item, list),
         "before": _PAIR, "release": _PAIR, "prior": _PAIR,
         "focus": lambda item: _PAIR(item) and item[1] == "on",  # 5.4.1
         # 3.4.2: the frame rate of each camera in the group take; 3.5.11: the log window of a check that did not pass
         "take_fps": lambda item: _PAIR(item) and (item[1] is None or isinstance(item[1], (int, float))),
         "log": lambda item: _PAIR(item) and isinstance(item[1], list) and all(isinstance(x, str) for x in item[1])}


def _well_formed(event, rows) -> bool:
    """C 2.5 `bad-output`: each event of the session is a pair of a known kind and a value of its form: a `begin`
    names a check; a `done` is a row of a planned check with a result of C 3.4; a `fact` is a known fact with an item
    of its form; an `end` has no value or the class name of an error."""
    if not (isinstance(event, tuple) and len(event) == 2):
        return False
    kind, value = event
    if kind == "begin":
        return isinstance(value, str)
    if kind == "done":
        return isinstance(value, dict) and value.get("name") in rows and value.get("result") in RESULTS
    if kind == "fact":
        return isinstance(value, tuple) and len(value) == 2 and value[0] in FACTS and FACTS[value[0]](value[1])
    return kind == "end" and (value is None or isinstance(value, str))


def _drive(session, rows, reporter, stops, deadline, over, close_limit_s=CLOSE_BASE_S) -> _Driven:
    """Serve the session until its end, a stop of the caller or the end of the time (9.3). A stop cause in a window of
    the auto focus step is held (5.4.1, "The caller"): it applies when the windows are empty and no `begin` was
    refused in them, at `closing` (then the close rule N3), or `FOCUS_RESTORE_LIMIT_S` after the cause."""
    out = _Driven(None, None, None, dict(touched=[], before={}, release={}, prior={}, take_fps={}, log={}), [])
    stopped = False
    deadline = [deadline]  # 5.4.1: it grows for each camera of the auto focus step
    held_at = [None]  # the time at which the caller saw a cause in a window
    granted = set()  # the labels whose af begin added FOCUS_STEP_S

    def hold(cause):
        nonlocal deferred
        deferred = cause
        if held_at[0] is None:
            held_at[0] = time.monotonic()

    def handle(kind, value, *, before_stop):
        if kind == "begin":
            if out.stop is not None:
                session.ack(False)
                return
            if deferred is not None and (out.windows or out.refused):  # a held stop: no check starts
                out.refused = True
                session.ack(False)
                return
            current, out.current = out.current, value
            reporter.send("running", rows, step=value)
            cause = stops.cause() or (over if time.monotonic() > deadline[0] else None)  # a passed deadline: no window
            if cause is not None and out.windows:  # 5.4.1 item 3: held, the check does not start
                hold(cause)
                out.current, out.refused = current, True
                session.ack(False)
                return
            if cause is not None:  # a stop during the progress call: the check does not start
                if value.endswith(":" + catalog.FOCUS[0]):  # no write came: `_blame` must not blame it [6NQA 9]
                    out.current = current
                out.stop = cause
                return
            out.pending.append(value)
            if value.endswith(":" + catalog.FOCUS[0]):  # 5.4.1 item 1: the window is open when the answer leaves
                label = value.split(":", 1)[0]
                if value in rows and label not in granted:  # a repeated begin does not grow the deadline
                    granted.add(label)
                    deadline[0] += FOCUS_STEP_S
                out.windows.add(label)
            session.ack(True)
        elif kind == "done" and (out.stop is None or before_stop):  # C 2.4: a check that had ended keeps its result
            rows[value["name"]] = value
            if value["name"] in out.pending:
                out.pending.remove(value["name"])
        elif kind == "fact":
            name, item = value
            if name == "closing":
                out.closing = True
                closing_at[0] = time.monotonic()
            elif name == "touched":
                out.facts["touched"] += item
            elif name in ("before", "release", "prior"):
                out.facts[name].setdefault(item[0], item[1])
            elif name in ("take_fps", "log"):
                out.facts[name][item[0]] = item[1]
            elif name == "focus":
                out.windows.discard(item[0])

    last_seen = 0.0
    closing_at = [None]
    deferred = None
    heard = False  # 9.3.1 rule 5: a message came from the session child
    while True:
        if out.stop is None:
            cause = stops.cause() or (over if time.monotonic() > deadline[0] else None)
            if cause is not None and closing_at[0] is not None and time.monotonic() < closing_at[0] + close_limit_s:
                deferred = cause  # N3: never kill a camera in the middle of its restore; wait for the close
            elif cause is not None and closing_at[0] is None and (out.windows or out.refused) and (
                    held_at[0] is None or time.monotonic() < held_at[0] + FOCUS_RESTORE_LIMIT_S):
                hold(cause)  # 5.4.1: step 5 turns auto focus on again first
            elif cause is not None:
                out.stop = cause
        if out.stop is not None and not stopped:
            stopped = True
            while True:  # the events that came before the stop
                try:
                    event = session.events.get_nowait()
                except Exception:  # empty, closed, or bytes that do not unpickle
                    break
                if not _well_formed(event, rows) or event[0] == "end":
                    break
                handle(*event, before_stop=True)
            session.stop("grace" if out.stop == "timed-out" else "kill")
        if time.monotonic() - last_seen > 1.0:
            session.remember()
            last_seen = time.monotonic()
        try:
            event = session.events.get(timeout=0.2)
        except InterruptedError:  # Windows: a console Ctrl-C with a handler in the caller (9.3.1); the loop reads the stop
            continue
        except queue.Empty:
            if not session.alive():
                out.stop = out.stop or _silent_end(heard, stops)
                break
            continue
        except (EOFError, OSError):
            out.stop = out.stop or _silent_end(heard, stops)
            break
        except Exception:  # bytes that do not unpickle
            event = None
        heard = True
        if not _well_formed(event, rows):  # C 2.5: output that is not a result
            out.stop = out.stop or "bad-output"
            session.stop("grace")
            break
        kind, value = event
        if kind == "end":
            if value is not None and out.stop is None:
                out.stop, out.error = "crashed", value
            out.clean = out.closing and value is None  # the close of the group ran to its end
            if out.stop is None:
                out.stop = stops.cause() or deferred
            break
        handle(kind, value, before_stop=False)
    return out


def _silent_end(heard, stops):
    """9.3.1 rule 5: a child that ended with no message while the cancel is set gives the stop of the caller; else (also
    after a first message, which can come after a camera call) it is `crashed`."""
    cause = stops.cause()
    return cause if not heard and cause is not None else "crashed"


def _is_set(flag) -> bool:
    try:
        return bool(flag.is_set())
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Phase G after a stop, a time-out or a crash (8.3)
# ---------------------------------------------------------------------------

def recheck(source, request, before) -> str:
    """A plain open; a control that differs from its first "before" value is set back. Returns `healthy`,
    `restored` or `not-restored`; an open that fails raises."""
    source.open(request)
    try:
        now = source.set_controls({})
        changes = {name: ControlSetting(auto=b["auto"], value=b["value"]) for name, b in before.items()
                   if name in now and now[name].present and (now[name].auto != b["auto"]
                                                             or (not b["auto"] and now[name].value != b["value"]))}
        if not changes:
            return "healthy"
        got = source.set_controls(changes)
        ok = all(got[name].auto == s.auto and (s.auto or got[name].value == s.value) for name, s in changes.items())
        return "restored" if ok else "not-restored"
    finally:
        source.close(restore=False)


def recheck_in_child(source_factory, camera_id, index, base, before) -> str:
    """The work of the phase G child (`children._recheck_child`), after its `ready`; an open that fails raises."""
    from skellycam.core.camera.camera_worker import media_foundation_process

    config, request = _config_and_request(camera_id, index, base)
    with media_foundation_process(source_factory is None):
        if source_factory is None:
            from skellycam.core.camera.capture.media_foundation.source import MediaFoundationSource
            source = MediaFoundationSource()
        else:
            source = source_factory(config)
        return recheck(source, request, before)


class _RecheckChild:
    """One phase G child: its pipe and its sentinel (9.3.1 rule 7)."""

    def __init__(self, source_factory, unit: Unit, before: dict):
        context = multiprocessing.get_context("spawn")
        self.receiver, sender = context.Pipe(duplex=False)
        self.process = context.Process(target=children._recheck_child, name="skellycam certify recheck",
                                       args=(source_factory, unit.camera_id, unit.index, tuple(unit.base), before,
                                             sender))
        self.eof = False
        try:
            self.process.start()
        finally:
            sender.close()

    def wait(self, timeout):
        """Until a message, the end of the child or `timeout`."""
        _sentinels([self.process.sentinel] if self.eof else [self.receiver, self.process.sentinel], max(0.0, timeout))

    def message(self):
        """The next message, or None."""
        if self.eof:
            return None
        try:
            return self.receiver.recv() if self.receiver.poll(0) else None
        except (EOFError, OSError):
            self.eof = True
            return None

    def ended(self) -> bool:
        return bool(_sentinels([self.process.sentinel], 0))

    def wait_end(self, timeout):
        from multiprocessing.connection import wait
        wait([self.process.sentinel], max(0.0, timeout))

    def kill(self):
        kill_tree(self.process.pid)

    def close(self):
        self.receiver.close()
        if self.ended():
            _reap(self.process)


def _recheck_loop(start, limit_s: float, clock=time.monotonic) -> str:
    """9.3.1 rule 7: `start()` gives a new child. The limit holds for all the children of the camera together. A child
    that ended with no `ready` (its sentinel shows the end) is started again within the limit. At the limit with no
    `ready`: `not-restored`; after a `ready` with no answer: `replug`. Rule 9.2: at a `BaseException` the child gets
    the rest of the limit to end by itself, and only then the kill. After an answer the child gets `ANSWER_END_S` to
    end, and then the kill."""
    deadline = clock() + limit_s
    child, ready = start(), False
    try:
        while True:
            if clock() >= deadline:
                child.kill()
                return "replug" if ready else "not-restored"
            child.wait(deadline - clock())
            message = child.message()
            if message == "ready":
                ready = True
            elif message is not None:
                child.wait_end(ANSWER_END_S)  # not a daemon: the exit of the caller would wait for it with no limit
                if not child.ended():
                    child.kill()
                return message
            elif child.ended() and ready:
                return "replug"  # it touched the camera and gave no answer
            elif child.ended() and clock() < deadline:
                child.close()
                child = start()
    except BaseException:
        child.wait_end(deadline - clock())  # a second Ctrl-C ends this wait: the child ignores it and ends by itself
        if not child.ended():
            child.kill()
        raise
    finally:
        child.close()


def _recheck(unit: Unit, before: dict, source_factory, manager, limit_s: float) -> str:
    """One camera, at most `limit_s` for all its children (`_recheck_loop`), or in a thread with the source factory
    of the test manager."""
    if manager is not None:
        config, request = _config_and_request(unit.camera_id, unit.index, unit.base)
        box = []

        def target():
            try:
                box.append(recheck(manager.source_factory(config), request, before))
            except BaseException:
                box.append("replug")
        thread = threading.Thread(target=target, name="certify recheck", daemon=True)
        thread.start()
        thread.join(limit_s)
        return box[0] if box else "replug"
    return _recheck_loop(lambda: _RecheckChild(source_factory, unit, before), limit_s)


# ---------------------------------------------------------------------------
# The block of the OpenCV source (10.8)
# ---------------------------------------------------------------------------

OPENCV_BASE = catalog.DEFAULT_BASE  # 10.8: the OpenCV detection reads no mode list


def opencv_on(level, requested, devices, seam) -> bool:
    """10.8 [U Q1224]: `full` with `opencv_checks=True`, on each system; no environment variable turns it on, and
    `quick` ignores the request (5PD7). A test that gives `devices` and no seam `opencv` has no block, so that no
    test enumerates a real camera (G770)."""
    return level == "full" and bool(requested) and (devices is None or seam is not None)


def _opencv_planned(units) -> list:
    return [catalog.OPENCV_DETECT] + [name for unit in units for name in catalog.opencv_names(unit["label"], unit["kind"])]


def _opencv_keep(cameras, context):
    """2.4 [U Q627]: with `cameras`, the block takes a camera named by its label of the block, or the same device as
    a native camera of the list; no other camera (also none that it cannot match for sure)."""
    if cameras is None:
        return None
    named, native = set(cameras), {c["raw"].camera_id for c in context.units}
    return lambda label, device: label in named or device.camera_id in native


def opencv_skip(native_units, release, stalled=(), windows=()):
    """2.3: a camera that wedged in the session is never opened again (Q1084); a camera that stalled in the session
    (`stalled`, its labels) counts as wedged too (G770), and so does a camera whose window of the auto focus step is
    still open (`windows`, 5.4.1 item 9). With such a camera, an OpenCV camera with no sure match (its
    `camera_id` is no camera of the session) is skipped too when it has the model of that camera or no USB ids."""
    wedged = [u for u in native_units if release.get(u.label) == "camera-wedged" or u.label in stalled
              or u.label in windows]
    ids, models = {u.camera_id for u in wedged}, {catalog.device_key(u.device) for u in wedged}
    known = {u.camera_id for u in native_units}

    def skip(device):
        if device.camera_id in ids:
            return True
        if not wedged or device.camera_id in known:
            return False
        key = catalog.device_key(device)
        return key is None or key in models
    return skip


def _stalled(rows, units) -> set:
    """The labels of the session cameras with a row `fail` `stalled` (G770: a stall counts as a wedge for the block)."""
    return {unit.label for unit in units for name, row in rows.items() if row is not None
            and name.startswith(unit.label + ":") and row["result"] == "fail" and row["reason"] == "stalled"}


def _opencv_devices(backend, devices, seam, stops) -> tuple:
    """10.8: (the row `opencv:detect`, the devices of the block): the devices of the seam; on Windows the detection of
    the run; on Linux and macOS the OpenCV detection of the product, in a thread with the limit of 20 s."""
    if seam is not None and seam.get("devices") is not None:
        found = list(seam["devices"])
    elif backend == "media-foundation":
        found = list(devices)
    else:
        box = {}

        def target():
            from skellycam.core.device_detection.detect_cameras_devices import detect_available_cameras
            try:
                box["devices"] = detect_available_cameras(modes=False)
            except BaseException as error:
                box["error"] = error
        thread = threading.Thread(target=target, name="certify opencv detection", daemon=True)
        t0 = time.monotonic()
        thread.start()
        while thread.is_alive() and time.monotonic() - t0 < DETECT_LIMIT_S and stops.cause() is None:
            thread.join(0.05)
        if "devices" not in box:
            reason = "cancelled" if stops.cause() else "crashed" if "error" in box else "timed-out"
            return _row(catalog.OPENCV_DETECT, "not-run" if reason == "cancelled" else "fail", reason), []
        found = box["devices"]
    return _row(catalog.OPENCV_DETECT, "record-only", None, cameras=sum(1 for d in found if not d.virtual),
                virtual=sum(1 for d in found if d.virtual)), found


def opencv_in_child(factory, camera_id, index, base, kind, backend, sender) -> None:
    """The work of the probe child of one camera (10.8, `children._opencv_child`): the product `OpenCVSource`, or the
    fake of a test."""
    if factory is None:
        from skellycam.core.camera.capture.opencv_source import OpenCVSource
        factory = OpenCVSource
    config, request = _config_and_request(camera_id, index, base, capture_fourcc="MJPG")
    opencv_rate.measure(factory(config), request, kind, backend, sender.send)


class _ChildProbe:
    def __init__(self, factory, config, request, kind, backend):
        context = multiprocessing.get_context("spawn")
        self.receiver, sender = context.Pipe(duplex=False)
        self.process = context.Process(target=children._opencv_child, name="skellycam certify opencv probe",
                                       args=(factory, request.camera_id, config.camera_index,
                                             (request.width, request.height, request.framerate), kind, backend, sender))
        self.process.start()
        sender.close()

    def get(self, timeout):
        try:
            return self.receiver.recv() if self.receiver.poll(timeout) else None
        except (EOFError, OSError):
            time.sleep(timeout)
            return None

    def alive(self):
        return not _sentinels([self.process.sentinel], 0)

    def stop(self):
        kill_tree(self.process.pid)

    def finish(self):
        self.process.join(EXIT_LIMIT_S)
        if self.alive():
            kill_tree(self.process.pid)
        self.receiver.close()


class _ThreadProbe:
    """The probe in a thread of this process, for the tests: a stop takes effect at the next frame."""

    def __init__(self, factory, config, request, kind, backend):
        from skellycam.core.certify import opencv_rate
        self.events, self.halt = queue.Queue(), threading.Event()
        source = factory(config)
        clock = getattr(getattr(factory, "clock", None), "now_ns", None) or time.perf_counter_ns
        self.thread = threading.Thread(target=opencv_rate.measure, name="certify opencv probe", daemon=True,
                                       args=(source, request, kind, backend, self.events.put, clock, self.halt.is_set))
        self.thread.start()

    def get(self, timeout):
        try:
            return self.events.get(timeout=timeout)
        except queue.Empty:
            return None

    def alive(self):
        return self.thread.is_alive()

    def stop(self):
        self.halt.set()
        self.thread.join(1.0)

    def finish(self):
        self.thread.join(EXIT_LIMIT_S)


def _opencv_camera(unit, backend, seam, stops, reporter, rows, names) -> tuple:
    """One camera of the block: (outcome, the stage reached, the cleanup codes of the probe). The rows of the camera
    are in `rows` after the call (9.3: a cancel gives `cancelled`; a time-out or a crash is a wedge, 2.3)."""
    device = unit["device"]
    config, request = _config_and_request(device.camera_id, device.index, OPENCV_BASE, capture_fourcc="MJPG")
    by_suffix = {name.split(":", 1)[1]: name for name in names}
    probe = (_ThreadProbe if seam.get("thread") else _ChildProbe)(seam.get("factory"), config, request, unit["kind"],
                                                                  backend)
    silence, total = seam.get("limit_s", opencv_rate.SILENCE_S), seam.get("total_s", opencv_rate.TOTAL_S)
    started, last_at, stage, codes, outcome = time.monotonic(), None, None, [], None
    try:
        while outcome is None:
            if stops.cause() is not None:
                probe.stop()
                outcome = "cancelled"
                break
            event = probe.get(0.2)
            now = time.monotonic()
            if event is not None:
                last_at = now
                if event[0] == "stage":
                    stage = event[1]
                    running = opencv_rate.stage_row(stage, unit["kind"])
                    if running is not None and rows.get(by_suffix[running]) is None:
                        reporter.send("running", rows, step=by_suffix[running])  # 9.6
                elif event[0] == "row":
                    name = by_suffix[event[1]]
                    rows[name] = _row(name, event[2], event[3], None, **event[4])
                elif event[0] == "cleanup":
                    codes.append(event[1])
                elif event[0] == "end":
                    outcome = "ended"
                    break
            # 9.3: a limit with no message (the probe sends one at least each 10 frames) and a limit in all
            if now - started > total or (now - last_at > silence if last_at is not None
                                         else now - started > opencv_rate.START_LIMIT_S):
                probe.stop()
                outcome = "timed-out"
            elif event is None and not probe.alive():  # 9.3.1 rule 5: with no message at a cancel, `cancelled`
                outcome = "cancelled" if last_at is None and stops.cause() is not None else "crashed"
    finally:
        if outcome is None:  # 9.3.1 rule 9.3: an exception (a KeyboardInterrupt) leaves no probe child behind
            probe.stop()
        probe.finish()
    running = by_suffix.get(opencv_rate.stage_row(stage, unit["kind"])) if stage else None
    for name in names:
        if rows.get(name) is not None:
            continue
        if outcome in ("timed-out", "crashed"):  # 2.3: a call that does not return, or a process that ended
            rows[name] = (_row(name, "fail", outcome, None, stage=stage) if name == running
                          else _row(name, "not-run", "prior-failure"))
        else:
            rows[name] = _row(name, "not-run", "cancelled" if outcome == "cancelled" else "prior-failure")
    if outcome in ("timed-out", "crashed"):
        codes.append("camera-wedged")
    return outcome, stage, codes


def opencv_block(units, backend, seam, stops, reporter, rows, before_by_id, source_factory=None, manager=None,
                 skip=None, mapped=None, release=None) -> tuple:
    """10.8: each camera of the block alone, one after the other, after the session. Returns (cleanup rows,
    notices). `skip(device)` names a camera that is not opened (2.3, `opencv_skip`). On Windows, after a probe that
    ended, each camera gets the re-check of 8.3 with Media Foundation and the first "before" values of the session
    (`source_factory` and `manager` are the seams of the run). A cancelled camera is not opened again (8.3 item 14,
    X8XE q6): it is `camera-not-restored`. The code of a camera that the session also had (`mapped`: its
    `camera_id` to its session label) goes into `release` (the facts of phase G), so that phase G gives its one row
    and never opens it again; each other code gives a cleanup row of the block."""
    seam, mapped = seam or {}, mapped or {}
    release = release if release is not None else {}
    cleanup, notices = [], []
    for unit in units:
        names = catalog.opencv_names(unit["label"], unit["kind"])
        device = unit["device"]
        if stops.cause() is not None:
            for name in names:
                rows[name] = _row(name, "not-run", "cancelled")
            continue
        if skip is not None and skip(device):
            for name in names:
                rows[name] = _row(name, "not-run", "prior-failure")
            continue
        outcome, _, codes = _opencv_camera(unit, backend, seam, stops, reporter, rows, names)
        before = before_by_id.get(device.camera_id)
        if outcome == "cancelled":
            codes.append("camera-not-restored")
        elif outcome == "ended" and "camera-wedged" not in codes and backend == "media-foundation" and before:
            target = Unit(label=unit["label"], camera_id=device.camera_id, index=device.index, base=OPENCV_BASE,
                          module=unit["name"], device=device)
            state = _recheck(target, before, source_factory, manager, RECHECK_LIMIT_S)
            if state in ("replug", "not-restored"):  # as phase G: `replug` is a wedge
                codes.append("camera-wedged" if state == "replug" else "camera-not-restored")
        code = "camera-wedged" if "camera-wedged" in codes else "camera-not-restored" if codes else None
        if code is None:
            continue
        if device.camera_id in mapped:  # the wedge wins over an earlier code of that camera
            if code == "camera-wedged":
                release[mapped[device.camera_id]] = code
            else:
                release.setdefault(mapped[device.camera_id], code)
        else:
            cleanup.append(_row(f"release:{unit['label']}", "fail", code))
            notices.append({"code": code, "values": {"camera": unit["name"]}})
    return cleanup, notices


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------

def _work_folder(recording_folder) -> Path:
    """9.5: a new marked work folder; earlier marked folders of certify go first (the run lock makes them old)."""
    root = Path(recording_folder) if recording_folder is not None else Path(tempfile.gettempdir())
    root.mkdir(parents=True, exist_ok=True)
    for old in root.glob("skellycam-certify-*"):
        if (old / MARKER).exists():
            shutil.rmtree(old, ignore_errors=True)
    work = root / f"skellycam-certify-{uuid.uuid4()}"
    work.mkdir()
    (work / MARKER).write_text("", encoding="utf-8")
    return work


def _run_lock(checks_path: Path, stack: contextlib.ExitStack) -> str | None:
    """9.5: one run at a time. The lock file is beside the record in the base folder; the OS frees it when the
    process ends. None when the run holds the lock; `cameras-busy` when another run holds it; else the class name
    of the error of the lock file."""
    from skellycam.core.take_recorder import folder_files

    path = checks_path.with_name(LOCK_FILE)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)
        stack.enter_context(folder_files.take_lock(path, 0.0))
        return None
    except TimeoutError:
        return "cameras-busy"
    except OSError as error:
        return type(error).__name__


def _group_open() -> bool:
    """9.7: a camera group of skellycam is open in the calling process."""
    module = __import__("sys").modules.get("skellycam.core.camera_group.camera_group_manager")
    manager = getattr(module, "_CAMERA_GROUP_MANAGER", None) if module is not None else None
    return bool(manager is not None and manager.camera_groups)


def _detect(backend, stops, deadline, over, modes=True):
    """(the `detect` row or None, the devices). Windows: the product detection, which has its own child (cap 7.1). It
    ends at its limit of 20 s, at the end of the budget or at a stop of the caller."""
    if backend != "media-foundation":
        return dict(name="detect", result="not-run", reason="not-built"), []
    from skellycam.core.camera.capture.media_foundation import detect

    box = {}

    def target():
        try:
            box["devices"] = detect.detect_media_foundation_cameras(modes=modes, ignore_ctrl_c=True)  # 9.3.1 rule 2
        except BaseException as error:
            box["error"] = error
    t0 = time.monotonic()
    limit = min(DETECT_LIMIT_S, max(0.0, deadline - t0))
    thread = threading.Thread(target=target, name="certify detection", daemon=True)
    thread.start()
    while thread.is_alive() and time.monotonic() - t0 < limit and stops.cause() is None:
        thread.join(0.05)
    if "devices" in box:
        return None, box["devices"]
    error = box.get("error")
    if error is not None and not (getattr(error, "silent", False) and stops.cause() is not None):  # 9.3.1 rule 5
        return dict(name="detect", result="fail", reason="timed-out" if getattr(error, "code", None) == "hung"
                    else "crashed"), []
    if stops.cause() is not None:
        return dict(name="detect", result="not-run", reason="cancelled"), []
    if limit < DETECT_LIMIT_S:
        return dict(name="detect", result="not-run", reason=over), []
    return dict(name="detect", result="fail", reason="timed-out"), []


def _quick_sync(stops):
    """(the row `system:quick-sync`, the stop): the product check of cap 22.7 (2.2), waited for on a thread, so that a
    cancel gives `not-run` `cancelled` at once (9.3); the check child then ends at its own limit."""
    from skellycam.core.camera.capture import encoder

    box = {}
    thread = threading.Thread(target=lambda: box.setdefault("check", encoder.check_quick_sync(ignore_ctrl_c=True)),
                              name="certify quick sync", daemon=True)
    thread.start()
    while thread.is_alive() and stops.cause() is None:
        thread.join(0.05)
    check = box.get("check")
    # a cancel, else the call ended with no answer; 9.3.1 rule 5: `crashed` is an end with no message (its one
    # message is its answer), at a cancel `cancelled`
    if check is None or (check.failure == "crashed" and stops.cause() is not None):
        return _row(catalog.QUICK_SYNC, "not-run", "cancelled" if stops.cause() else "crashed"), stops.cause()
    return _row(catalog.QUICK_SYNC, "record-only", None, works=check.works, check_ms=round(check.check_ms, 1),
                encode_ms=None if check.encode_ms is None else round(check.encode_ms, 1), failure=check.failure,
                exit_code=check.exit_code), None


def _camera_links(devices):
    """The row `system:camera-links` (3.6.2) [31CX 3]: is the link of a device notification the Media Foundation
    link (windows-capture.md 7.6 item 18)? Counts only: a link can hold a serial number."""
    from skellycam.core.device_detection import device_notifications

    try:
        interfaces = set(device_notifications.interface_links())
    except Exception:
        return _row(catalog.CAMERA_LINKS, "not-run", "crashed")
    listed = [device.path.lower() for device in devices or () if device.path]
    return _row(catalog.CAMERA_LINKS, "record-only", None, interfaces=len(interfaces), devices=len(listed),
                matched=sum(link in interfaces for link in listed))


def _quick_sync_rate(rows, stops):
    """3.6.2 [U Q1146]: the rate rows of full, one bounded product call for each case (cap 22.7 item 10), on a thread,
    so that a cancel stops the wait at once (9.3); a rate child then ends at its own limit. The rows of a case that
    did not end stay None: `_fill` gives them the stop. Returns the stop."""
    from skellycam.core.camera.capture import encoder

    done = []

    def work():
        for case in catalog.QUICK_SYNC_RATE_CASES:
            if stops.cause() is not None:
                return
            result = encoder.check_quick_sync_rate(*case, ignore_ctrl_c=True)  # 9.3.1 rule 2
            done.append((case, result, stops.cause()))  # 9.3.1 rule 5: the cancel at the end of this case
    thread = threading.Thread(target=work, name="certify quick sync rate", daemon=True)
    thread.start()
    while thread.is_alive() and stops.cause() is None:
        thread.join(0.05)
    for case, result, cause in list(done):
        if not (result["failure"] == "crashed" and cause is not None):  # 9.3.1 rule 5, as `_quick_sync`
            rows.update(_rate_rows(result, catalog.quick_sync_rate_names(case)))
    return stops.cause()


def _jpeg_encode_rate(rows, stops, reporter):
    """3.6.2 [new checks Q6]: the rows `system:jpeg-encode-rate:...` of the plan. Full has the three rows of each
    case; quick has only the row `@30` of the two 1080p cases, and its child measures only that row. One bounded call
    for each case on a thread, as `_quick_sync_rate`. When a case starts, the progress names each of its rows (9.6).
    Returns the stop."""
    from skellycam.core.camera.capture import encoder

    cases = []
    for case in catalog.JPEG_ENCODE_RATE_CASES:
        names = catalog.jpeg_encode_rate_names(case)
        keys = tuple(key for (key, _), name in zip(catalog.QUICK_SYNC_RATE_SUFFIXES, names) if name in rows)
        if keys:
            cases.append((case, names, keys))
    done, begun = [], []

    def work():
        for case, names, keys in cases:
            if stops.cause() is not None:
                return
            begun.append(names)
            result = encoder.check_jpeg_encode_rate(*case, ignore_ctrl_c=True,  # 9.3.1 rule 2
                                                    keys=None if len(keys) == len(names) else keys)
            done.append((names, result, stops.cause()))
    thread = threading.Thread(target=work, name="certify jpeg encode rate", daemon=True)
    thread.start()
    named = 0
    while stops.cause() is None:
        alive = thread.is_alive()  # before the names: a case that starts after this is named in the next pass
        for names in begun[named:]:
            named += 1
            for name in names:
                if name in rows:
                    reporter.send("running", rows, step=name)
        if not alive:
            break
        thread.join(0.05)
    for names, result, cause in list(done):
        if not (result["failure"] == "crashed" and cause is not None):  # 9.3.1 rule 5, as `_quick_sync`
            rows.update({name: r for name, r in _rate_rows(result, names).items() if name in rows})
    return stops.cause()


def _rate_rows(result, names) -> dict:
    """3.6.2: the three rows of one case (`names`, in the order of `QUICK_SYNC_RATE_SUFFIXES`) from the answer of
    `check_quick_sync_rate` or `check_jpeg_encode_rate`. A row that the answer does not have and no failure: the
    open of Quick Sync raised (the CPU encoder opens no device)."""
    out = {}
    for (key, _), name in zip(catalog.QUICK_SYNC_RATE_SUFFIXES, names):
        paced = key != "max"
        numbers = result["rows"].get(key)
        if result["failure"]:  # a hang, a crash or an error of the child call
            out[name] = _row(name, "fail" if paced else "not-run", result["failure"], exit_code=result["exit_code"])
        elif numbers is None:  # the open raised: no Quick Sync here
            out[name] = _row(name, "not-run", "no-quick-sync", failure=result["open_error"])
        else:
            numbers = {k: v for k, v in numbers.items() if v is not None or k != "failure"}
            if "failure" in numbers:
                out[name] = _row(name, "fail" if paced else "not-run", numbers["failure"], **numbers)
            elif not paced:
                out[name] = _row(name, "record-only", None, **numbers)
            elif numbers["late_frames"] <= catalog.QUICK_SYNC_LATE_MAX:
                out[name] = _row(name, "pass", None, **numbers)
            else:
                out[name] = _row(name, "fail", "frames-late", **numbers)
    return out


def _detect_row(devices, seconds):
    return dict(name="detect", result="pass", reason=None,
                numbers=dict(seconds=round(seconds, 2), cameras=sum(1 for d in devices if not d.virtual),
                             virtual=sum(1 for d in devices if d.virtual),
                             modes_read=all(d.modes_read for d in devices if not d.virtual)))


def _host(recording_disk=None) -> dict:
    """3.3 of the format. From 1.13.0 also `os.key` (3.10), `os.distro` (Linux) and `recording_disk`."""
    system = platform.system()
    name = {"Windows": "Windows", "Linux": "Linux", "Darwin": "macOS"}.get(system)
    machine = camera_checks.native_machine().lower()
    arch = camera_checks.ARCHES.get(machine, machine or None)  # the table of `host.os.key`, so the two agree (C 3.10)
    os_info = dict(name=name, release=platform.release() or None, version=platform.version() or None, build=None,
                   label=None, arch=arch, key=camera_checks.current_platform(), distro=None)  # C 3.10
    cpu = platform.processor() or None
    if system == "Windows":
        with contextlib.suppress(Exception):
            os_info["build"] = int(platform.version().split(".")[-1])
            os_info["label"] = f"Windows {camera_checks.windows_feature_label()}"
        with contextlib.suppress(Exception):
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    elif system == "Darwin":
        os_info["label"] = f"macOS {platform.mac_ver()[0]}"
    elif system == "Linux":
        with contextlib.suppress(Exception):
            release = platform.freedesktop_os_release()
            os_info["label"] = release.get("PRETTY_NAME")
            os_info["distro"] = (release.get("ID") or "").lower() or None
        with contextlib.suppress(Exception):
            cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                       if line.startswith("model name"))
    memory = None
    with contextlib.suppress(Exception):
        memory = int(psutil.virtual_memory().total) // MIB * MIB
    return dict(os=os_info, cpu=dict(name=cpu), memory_bytes=memory, recording_disk=recording_disk)


def run(level, progress=None, cancel=None, *, cameras=None, recording_folder=None, abandon=None, devices=None,
        manager=None, source_factory=None, sleep=time.sleep, checks_path=None,
        evidence_path=camera_checks.EVIDENCE_PATH, os_key=None, abi=None, budget_s=None, private_terms=None,
        opencv=None, opencv_checks=False) -> dict:
    """`certify()` with the seams of the tests: `devices` (the detection result), `manager` (a session in a thread
    of this process), `source_factory` (the fakes of a session child), the paths of the record and the evidence
    file, the OS key and the ABI, `budget_s` (the budget of quick, or the session limit of full), and `opencv` (the
    block of 10.8: `devices`, `factory`, `thread`, `limit_s`). The seam does not request the block: only
    `opencv_checks` does (10.8, Q1224)."""
    _check_level(level)
    start = time.monotonic()
    created = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    backend = catalog.system_backend()
    if checks_path is None:
        from skellycam.system.default_paths import get_default_skellycam_base_folder_path
        checks_path = Path(get_default_skellycam_base_folder_path()) / camera_checks.CHECKS_FILE
    checks_path = Path(checks_path)
    reporter = _Progress(progress, level)
    reporter.send("starting", {})
    stops = _Stops(cancel, abandon)
    limit = budget_s if budget_s is not None else QUICK_BUDGET_S if level == "quick" else FULL_SESSION_LIMIT_S
    out = dict(rows={"detect": None}, reasons=[], cleanup=[], notices=[], summary=[], context=None, stop=None,
               items=[], recording_disk=None, places={}, child_log={}, session_exit_code=None)
    work = None
    report_id = str(uuid.uuid4())  # 3.1 of the format: the `id` of this module report and of its log windows
    window = _window(())
    with contextlib.ExitStack() as stack:
        if window is not None:
            stack.enter_context(window.capture())
        refused = _run_lock(checks_path, stack)
        try:
            if refused is None:
                work = _work_folder(recording_folder)
            _run(out, level, reporter, stops, cameras, devices, manager, source_factory, sleep, checks_path,
                 evidence_path, os_key, abi, private_terms, backend, work, refused, start + limit,
                 "over-budget" if level == "quick" else "timed-out", opencv, opencv_checks)
        finally:
            reporter.send("cleaning-up", out["rows"])
            if work is not None:
                shutil.rmtree(work, ignore_errors=True)
                if work.exists():
                    out["cleanup"].append(_row("delete-work-folder", "fail", "not-deleted"))
    report = _report(level, created, out, backend, skip_git=stops.cause() is not None, report_id=report_id)
    context = out["context"]
    write_windows(window, report["checks"] + report["cleanup"], out["child_log"], checks_path.parent, report_id,
                  [c["raw"] for c in context.cameras] if context else ())
    reporter.send("done", out["rows"])
    return report


def _nothing_to_check(level, context) -> bool:
    return level == "quick" and not context.units


def _unit_of(name, units):
    return next((unit.label for unit in units if name.startswith(unit.label + ":")), None)


def _run(out, level, reporter, stops, cameras, devices, manager, source_factory, sleep, checks_path, evidence_path,
         os_key, abi, private_terms, backend, work, refused, deadline, over, opencv=None, opencv_checks=False):
    unix = backend != "media-foundation"
    refused = refused or ("cameras-busy" if _group_open() else None)
    busy = refused is not None
    block = opencv_on(level, opencv_checks, devices, opencv)
    reporter.send("running", out["rows"], step="detect")
    t0 = time.monotonic()
    detect_row = None
    if devices is None:
        detect_row, devices = _detect(backend, stops, deadline, over, modes=not busy)
    context = out["context"] = _Context(level, devices, cameras, backend, checks_path, evidence_path, os_key, abi,
                                        private_terms)
    # 9.1 [U Q1458]: with no camera to check, quick writes no row; a failed or stopped detection is an event and keeps
    # its rows, so the report tells why no camera was found (3.6.1)
    nothing = _nothing_to_check(level, context) and (detect_row is None or detect_row["reason"] == "not-built")
    planned = [] if nothing else catalog.planned_checks(level, context.unit_specs(), backend, context.kiyo_labels())
    out["focus"] = _focus_rows(name for name, _ in planned)
    opencv_row, opencv_units = None, []
    if block and not busy:
        reporter.send("running", out["rows"], step=catalog.OPENCV_DETECT)
        opencv_row, found = _opencv_devices(backend, devices, opencv, stops)
        opencv_units = catalog.opencv_units(found, _private_terms() if private_terms is None else private_terms,
                                            _opencv_keep(cameras, context))
        out["opencv"] = dict(cameras=[dict(label=u["label"], name=u["name"], device=catalog.device_key(u["device"]),
                                           product=u["product"]) for u in opencv_units],
                             exposure_unit=opencv_rate.UNITS.get(backend), limits=dict(opencv_rate.LIMITS))
    if block:
        planned += [(name, None) for name in _opencv_planned(opencv_units)]
    modules = dict(planned)
    rows = out["rows"] = {name: None for name, _ in planned}
    reporter.total = len(rows)  # 3.6.1: also after a failed detection, `done` ends at `total`
    if busy:  # 9.5, 9.7: the run is refused; it opens no camera. No summary item, so no `module` (C 3.4)
        out["rows"] = {name: _row(name, "not-run", refused) for name in rows}
        out["reasons"].append(refused if REASON_FORM.fullmatch(refused) else RAISED)  # ADR-9BCA: no class name
        return
    detect = detect_row or _detect_row(devices, time.monotonic() - t0)
    if not nothing:
        rows["detect"] = detect
    if block:
        rows[catalog.OPENCV_DETECT] = opencv_row
    stop = stops.cause() if detect["reason"] == "cancelled" else None
    if detect["reason"] == over:
        stop = over
    if detect["result"] == "pass" and not any(not d.virtual for d in devices):
        out["reasons"].append("no-camera")
    if catalog.QUICK_SYNC in rows and stop is None:  # 3.6.2 [U Q879]: also with no camera and after a failed detect
        reporter.send("running", rows, step=catalog.QUICK_SYNC)
        rows[catalog.QUICK_SYNC], stop = _quick_sync(stops)
    if catalog.CAMERA_LINKS in rows and stop is None:  # 3.6.2 [31CX 3]: also with no camera; it activates none
        reporter.send("running", rows, step=catalog.CAMERA_LINKS)
        rows[catalog.CAMERA_LINKS] = _camera_links(devices)
    if catalog.QUICK_SYNC_RATE[0] in rows and stop is None:  # 3.6.2 [U Q1146]: full, each system, also with no camera
        reporter.send("running", rows, step=catalog.QUICK_SYNC_RATE[0])
        stop = _quick_sync_rate(rows, stops)
    jpeg_names = [name for name in rows if name.startswith(catalog.JPEG_ENCODE_RATE[0].rsplit(":", 2)[0] + ":")]
    if jpeg_names and stop is None:  # 3.6.2 [new checks Q6]: each level, each system, also with no camera
        stop = _jpeg_encode_rate(rows, stops, reporter)
    if catalog.RECORDING_SPACE in rows and stop is None:  # 3.6.11 [new checks Q2]: the kind of the disk only
        reporter.send("running", rows, step=catalog.RECORDING_SPACE)
        rows[catalog.RECORDING_SPACE] = disk.recording_space_row(work)
        out["recording_disk"] = dict(kind=rows[catalog.RECORDING_SPACE]["numbers"]["volume_kind"], write_mib_s=None)
    out["places"] = _places(context.units)
    units = [Unit(label=c["label"], camera_id=c["raw"].camera_id, index=c["raw"].index, base=c["base"],
                  module=c["module"], device=c["raw"]) for c in context.units]
    facts = dict(touched=[], before={}, release={}, prior={}, take_fps={}, log={})
    if units and stop is None:
        session = (_ThreadSession(manager, units, work, level, unix, sleep) if manager is not None else
                   _ChildSession(units, work, level, unix, source_factory))
        try:
            driven = _drive(session, rows, reporter, stops, deadline, over,
                            CLOSE_BASE_S + CLOSE_PER_CAMERA_S * len(units))
            if session.finish() and driven.stop is None:
                rows["session:exit"] = _row("session:exit", "record-only", "hung-at-exit")
        finally:  # never leave the session behind (2.1): after an end it is a no-op
            session.stop("grace")
        stop, facts = driven.stop, driven.facts
    else:
        driven = None
    block_cleanup = block_notices = ()
    if opencv_units and stop is None and stops.cause() is None:  # 10.8: after the session; a stopped run does not start it
        before = {unit.camera_id: facts["before"][unit.label] for unit in units if unit.label in facts["before"]}
        block_cleanup, block_notices = opencv_block(opencv_units, backend, opencv, stops, reporter, rows, before,
                                                    source_factory, manager,
                                                    skip=opencv_skip(units, facts["release"], _stalled(rows, units),
                                                                     driven.windows if driven else ()),
                                                    mapped={unit.camera_id: unit.label for unit in units},
                                                    release=facts["release"])
        stop = stops.cause()
    out["child_log"] = facts["log"]
    if catalog.DISK in rows and stop is None and stops.cause() is None:  # 3.6.11 [new checks Q2]: after the cameras
        loads = _disk_loads(rows, units)
        if loads:  # with no camera that held its rate, `_fill` gives `prior-check-failed`
            reporter.send("running", rows, step=catalog.DISK)
            rows[catalog.DISK], recording_disk = disk.disk_row(work, loads, stop=lambda: stops.cause() is not None)
            if recording_disk is not None:
                out["recording_disk"] = recording_disk
            stop = stops.cause()
    # N4: before `_blame`, so that a camera in the middle of its open does not count as judged
    judged = {unit.label for unit in units if rows.get(f"{unit.label}:opens") is not None}
    if driven is not None and stop in ("crashed", "timed-out", "bad-output"):
        _blame(rows, modules, driven, units, session.exit_code())
    # N2: a camera with a step running at the stop can be in a hang that the product has not yet declared
    running = _running(driven, units, facts["touched"])
    computed = {name for name in rows if name.endswith(":units") or ":gate" in name}
    filled = _fill(rows, modules, context, level, stop, facts["prior"], skip=computed)
    _not_reached(rows, context, reporter.named, filled)
    if stop not in STOPS:
        _computed_rows(rows, context, level, reporter)
    _fill(rows, modules, context, level, stop, facts["prior"], skip=set())
    out["summary"] = _summary(rows, context, level, unix)
    out["items"] = _usb_controller_items(rows, units, out["places"], facts["take_fps"]) + _codec_items(rows)
    clean = driven is not None and driven.clean
    _phase_g(context, units, facts, stop, judged - running, clean, source_factory, manager, out["cleanup"],
             out["notices"])
    names = {c["label"]: c["name"] for c in context.cameras}
    for unit in units if driven is not None else ():  # 5.4.1 [U Q1468]: auto focus can still be off
        if unit.label in driven.windows:
            out["notices"].append({"code": "camera-focus-off", "values": {"camera": names[unit.label]}})
    out["cleanup"] += block_cleanup
    out["notices"] += block_notices
    if stops.cause() == "abandoned":  # N5: an abandon that came late still stops each store of a result
        stop = "abandoned"
    out["stop"] = stop
    if stop in ("cancelled", "abandoned") and "cancelled" not in out["reasons"]:
        out["reasons"].append("cancelled")
    if stop in ("crashed", "timed-out", "bad-output", "abandoned"):  # C 1.6.0 2.4; a fault of the run blames no model
        return
    try:
        _write_record(rows, context, level, out["summary"], checks_path)
    except Exception as error:  # C 2.5: a failed cleanup step is a row, and the report still returns
        logger.exception("certify: the record of checked models could not be written")
        out["cleanup"].append(_row("write-record", "fail", type(error).__name__))


def _running(driven, units, touched) -> set:
    """N2: the labels of the cameras with a step running at the stop: the cameras of `pending` (all for a group check),
    each label still in a window of the auto focus step, and each touched label after a refused `begin` in a window
    (5.4.1 item 5). None after a clean end."""
    if driven is None or driven.clean:
        return set()
    out = {label for name in driven.pending for label in ([_unit_of(name, units)] if _unit_of(name, units) else
                                                          [unit.label for unit in units])}
    return out | driven.windows | (set(touched) if driven.refused else set())


def _blame(rows, modules, driven, units, exit_code):
    """A crash, a time-out or output that is not a result (`bad-output`) in the session. A crash is a fault of the
    session, never of a camera: each running check is `not-run` `crashed`, with `exit_code`. At a time-out or a
    `bad-output` the running check is `fail` only when the checks that ran belong to one camera (or to the group) and
    are not the open (the one apply for all cameras); else none is blamed."""
    pending = [name for name in driven.pending if rows.get(name) is None]
    if not pending and driven.current is not None and rows.get(driven.current) is None:
        pending = [driven.current]
    cause = driven.error or driven.stop
    open_names = {name for unit in units if unit.base is not None
                  for name in catalog.camera_names(unit.label, unit.base, "quick", False)["open"]}
    opening = any(name in open_names for name in pending)
    numbers = {"exit_code": exit_code}  # 3.5.3: on each `crashed` row, also `null`
    if driven.stop in ("timed-out", "bad-output") and not opening and len(
            {_unit_of(name, units) for name in pending}) == 1:
        rows[pending[0]] = _row(pending[0], "fail", cause, modules.get(pending[0]),
                                **(numbers if driven.stop == "timed-out" and exit_code is not None else {}))
    for name in pending:  # T-CERT-78 (3.6): `exit_code` on each `crashed` row
        if rows.get(name) is None:
            rows[name] = _row(name, "not-run", cause, modules.get(name), **(numbers if cause == "crashed" else {}))


def _row(name, result, reason=None, module=None, **numbers) -> dict:
    out = dict(name=name, result=result, reason=reason)
    if module is not None:
        out["module"] = module
    if numbers:
        out["numbers"] = numbers
    return out


def _fill(rows, modules, context, level, stop, prior, skip):
    """Each planned check with no result: the stop cause (C 2.4, 4.1), or the reason that the session gave for its
    camera (`prior-failure`, `camera-in-use`, ...). A check with no code is not planned (3.6.1). Returns the names
    that it filled."""
    filled = set()
    for name in rows:
        if rows[name] is not None or name in skip:
            continue
        unit_label = next((c["label"] for c in context.units if name.startswith(c["label"] + ":")), None)
        if stop in STOPS:
            reason = STOPS[stop]
        elif unit_label in prior:
            reason = prior[unit_label]
        elif name.startswith("group:") and "group" in prior:
            reason = prior["group"]
        else:
            reason = "prior-check-failed"
        rows[name] = _row(name, "not-run", reason, modules.get(name))
        filled.add(name)
    return filled


NOT_REACHED = ("prior-check-failed", "prior-failure", "camera-in-use", "no-mjpg-mode", "cancelled", "over-budget",
               "interrupted")  # 3.6.1: the reasons of a camera that cannot go on


def _not_reached(rows, context, named, filled) -> None:
    """3.6.1: the filled rows of a camera (`_fill` wrote them; no step gave a result) with a reason of a camera that
    could not go on (NOT_REACHED) and that no progress message named give one row `<label>:not-reached` in their
    place, wherever they stand [ADR-0Z6Q item 11]: `not-run`, the reason of the first of them, the `module` of the
    camera and `numbers.checks`. The row stands at the place of the last of them, so after a fail row that caused
    them. A check that a progress message
    named, and a row that the session gave, keep their own rows. A check counts as named when the run announced it,
    also with no progress callable [ADR-0Z6Q item 13]."""
    tails = {}
    for camera in context.units:
        tail = [name for name in rows if name.startswith(camera["label"] + ":") and name in filled
                and name not in named and rows[name]["result"] == "not-run" and rows[name]["reason"] in NOT_REACHED]
        if tail:
            tails[tail[-1]] = (camera["label"], tail)
    if not tails:
        return
    merged = {}
    gone = {name for _, tail in tails.values() for name in tail}
    for name, r in rows.items():
        if name in tails:
            label, tail = tails[name]
            first = rows[tail[0]]  # the reason of the first check that the row stands for
            merged[f"{label}:not-reached"] = _row(f"{label}:not-reached", "not-run", first["reason"],
                                                  first.get("module"), checks=len(tail))
        if name not in gone:
            merged[name] = r
    rows.clear()
    rows.update(merged)


def _unit_rows(rows, unit_label):
    return {name: r for name, r in rows.items() if name.startswith(unit_label + ":") and r is not None}


def _selected(context, model):
    return [c for c in context.models[model]["units"] if c.get("selected")]


def _computed_rows(rows, context, level, reporter):
    """`<model>:units` (3.4) and, in full, the gate of 11.3: computed checks, each with its progress message (9.6)."""
    for model, m in context.models.items():
        name = f"{model}:units"
        if name not in rows:
            continue
        units = _selected(context, model)
        reporter.send("running", rows, step=name)
        opens = [rows.get(f"{c['label']}:opens") or {} for c in units]
        rows[name] = _row(name, "record-only", None, m["module"], units=len(m["units"]),
                          units_tested=sum(1 for r in opens if r.get("result") in ("pass", "fail")),
                          units_busy=sum(1 for r in opens if r.get("reason") == "camera-in-use"))
        if level != "full":
            continue
        for gate_row in catalog.gate_rows(model, [_unit_rows(rows, c["label"]) for c in units], m["module"]):
            reporter.send("running", rows, step=gate_row["name"])
            rows[gate_row["name"]] = gate_row


def _places(cameras) -> dict:
    """{label: `UsbPlace`} of each camera unit, before the session opens a camera (3.7 "USB controller"). A camera
    whose place the OS does not give has an empty place."""
    out = {}
    for camera in cameras:
        try:
            out[camera["label"]] = usb_connection.usb_place(getattr(camera["raw"], "path", None))
        except Exception:  # noqa: BLE001 - a place is a help for a failure, never a stop of the run
            out[camera["label"]] = usb_connection.UsbPlace()
    return out


def _disk_loads(rows, units) -> list:
    """3.6.11 [new checks Q2]: the load of the disk check, one (width, height, rate, JPEG bytes) for each camera
    whose rate check passed, from the mean JPEG size of its rate row."""
    loads = []
    for unit in units:
        row = rows.get(f"{unit.label}:rate") or {}
        size = (row.get("numbers") or {}).get("jpeg_kb_mean")
        if row.get("result") == "pass" and unit.base is not None and size:
            width, height, rate = unit.base
            loads.append((width, height, rate, int(size * 1000)))
    return loads


def _mode(base) -> str:
    width, height, rate = base
    return f"{width}x{height}@{round(float(rate), 3):g}/MJPG"


def _usb_controller_items(rows, units, places, take_fps) -> list:
    """3.7 "USB controller" [new checks Q5]: one item for each controller with a camera in the take of the group.
    The load is the take of the group: all the cameras of the controller at their modes. A camera held its rate
    alone when its rate check passed, and together when its rate in the take is 99 % of its mode rate or more.
    `pass`: each camera of the controller held its rate together. `fail`: each held its rate alone but not each
    together, so the controller is the limit. `partial`: each other case, for example a camera that cannot hold its
    rate alone. One `capacity` entry for each mode in the load, with the count of cameras at that mode."""
    groups = {}
    for unit in units:
        controller = getattr(places.get(unit.label), "controller", None)
        if controller is not None and unit.base is not None and take_fps.get(unit.label) is not None:
            groups.setdefault(controller, []).append(unit)
    items = []
    for controller, members in groups.items():
        alone = all((rows.get(f"{u.label}:rate") or {}).get("result") == "pass" for u in members)
        together = all(take_fps[u.label] >= HELD * u.base[2] for u in members)
        by_mode = {}
        for unit in members:
            by_mode.setdefault(_mode(unit.base), []).append(take_fps[unit.label])
        capacity = [dict(cameras=len(fps), mode=mode, fps_held=round(max(0.0, min(fps)), 1))
                    for mode, fps in by_mode.items()][:CAPACITY_MAX]
        items.append(dict(group="usb-controller", name=catalog.USB_CONTROLLER_NAME, device=controller,
                          result="pass" if together else "fail" if alone else "partial", capacity=capacity))
    return items


def _codec_items(rows) -> list:
    """3.7 "Codec" [new checks Q6]: the item of the CPU JPEG encode (`libjpeg-turbo`, on no device), from its paced
    rows (`@30` and `@60`): `pass` when each judged row passed, `fail` when none passed, else `partial`. No item when
    no paced row was judged. The Quick Sync encode gives no item yet: its `device` must be a GPU of `host.gpus`, and
    skellycam does not write `host.gpus`."""
    names = [name for case in catalog.JPEG_ENCODE_RATE_CASES for name in catalog.jpeg_encode_rate_names(case)[:2]]
    results = [rows[name]["result"] for name in names if rows.get(name) and rows[name]["result"] in ("pass", "fail")]
    if not results:
        return []
    result = "pass" if all(r == "pass" for r in results) else "fail" if "pass" not in results else "partial"
    return [dict(group="codec", name="JPEG encode", device=None, codec="jpeg", direction="encode",
                 implementation=catalog.JPEG_ENCODE_IMPLEMENTATION, result=result)]


def _summary(rows, context, level, unix) -> list:
    """One `camera` item for each model (3.4), with the private key `_model` that the record uses."""
    items = []
    for model, m in context.models.items():
        item = dict(group="camera", name=m["module"], device=m["device"], product=m["product"], _model=model)
        if model in context.reviewed:
            items.append(dict(item, result="skipped", reason="reviewed"))
            continue
        units = _selected(context, model)
        if not units:
            continue
        item["result"] = catalog.item_result([_unit_rows(rows, c["label"]) for c in units], unix=unix)
        if item["result"] == "skipped":
            item["reason"] = "busy"
        if level == "full":
            item["gate"] = f"{model}:gate"
        items.append(item)
    return items


def _phase_g(context, units, facts, stop, judged, clean, source_factory, manager, cleanup, notices):
    """8.3: a cleanup row and a notice for each camera that is not healthy after the run.

    When the session closed its group itself (`clean`), the close facts decide, as in quick with no stop. Else,
    after a stop, a time-out or a crash, each touched camera that is not wedged is judged again:
    - a camera whose `opens` has no result was in the middle of its open, and a camera with a step running at the
      stop can be in a hang that is not yet declared: it is never opened again, and it is `camera-not-restored`;
    - a camera in use by another program, or one with no known "before" values (no control was set), needs nothing;
    - else a plain open of at most 5 s (20 s after a crash or a time-out) sets each control back.
    """
    states = {label: "replug" if code == "camera-wedged" else "not-restored"
              for label, code in facts["release"].items()}
    if stop is not None and not clean:
        limit = RECHECK_CRASH_LIMIT_S if stop in ("crashed", "timed-out", "bad-output") else RECHECK_LIMIT_S
        for unit in units:
            if unit.label not in facts["touched"] or unit.label in states or unit.base is None:
                continue
            before = facts["before"].get(unit.label)
            if unit.label not in judged:
                states[unit.label] = "not-restored"
            elif before:
                state = _recheck(unit, before, source_factory, manager, limit)
                if state in ("replug", "not-restored"):
                    states[unit.label] = state
    names = {c["label"]: c["name"] for c in context.cameras}
    for unit in units:
        state = states.get(unit.label)
        if state is None:
            continue
        code = "camera-wedged" if state == "replug" else "camera-not-restored"
        cleanup.append(_row(f"release:{unit.label}", "fail", code, unit.module))
        notices.append({"code": code, "values": {"camera": names[unit.label]}})


def _write_record(rows, context, level, summary, checks_path):
    """2.5: one row for each model by the rule of `catalog.writes_row`, from the summary item of that model."""
    by_model = {item["_model"]: item for item in summary if item.get("reason") != "reviewed"}
    out = []
    date = datetime.date.today().isoformat()
    for model, m in context.models.items():
        units = _selected(context, model)
        item = by_model.get(model)
        if not units or item is None:
            continue
        opens = [(rows.get(f"{c['label']}:opens") or {}).get("result") for c in units]
        if not catalog.writes_row(item["result"], opens):
            continue
        gate = {step: rows[f"{model}:gate:{step}"]["result"] for step in catalog.GATE_STEPS} if level == "full" else None
        first = units[0]["label"]
        # 3.6.1: a settings check in the `not-reached` row is `not-run` with the reason of that row
        missing = rows.get(f"{first}:not-reached") or dict(result="not-run", reason="not-built")
        settings = [rows.get(f"{first}:settings-stick:{c}") or missing for c in ("readback", "holds", "image-effect")]
        if level != "full":  # 2.5 [U Q627, MEE1 20; Q902]: quick has no image check, so `unproven` at most
            settings[2] = dict(result="not-run", reason=None)
        path = (settings[0].get("numbers") or {}).get("control_path")
        result = catalog.control_result(settings[0].get("result"), settings[1].get("result"),
                                        {"result": settings[2].get("result"), "reason": settings[2].get("reason")})
        controls = {"exposure": {path: result}} if path not in (None, "none") and result else {}
        for record_key in dict.fromkeys(c["record_key"] for c in units):  # 2.5: one row for each raw name with no USB id
            out.append(catalog.record_row(record_key, context.backend, context.os_key, context.abi, level,
                                          item["result"], _version(), date, gate, controls, product=m["product"],
                                          platform_key=context.platform_key))
    if out:
        catalog.write_record(checks_path, out)


def read_build_info(path) -> tuple:
    """3.5.2, 3.5.16: (commit, tree_modified, tree_rule) from the build file that the wheel build writes (P7). A file
    of two keys (an older build) gives `tree_rule` None. (None, None, None) with no file, a file that does not parse
    or a file of another form."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None, None
    if not (isinstance(data, dict) and {"commit", "tree_modified"} <= set(data)
            <= {"commit", "tree_modified", "tree_rule"}):
        return None, None, None
    commit, modified, rule = data["commit"], data["tree_modified"], data.get("tree_rule")
    if (isinstance(commit, str) and COMMIT.fullmatch(commit) and isinstance(modified, bool)
            and (rule is None or (isinstance(rule, str) and TREE_RULE.fullmatch(rule)))):
        return commit, modified, rule
    return None, None, None


def build_values(path, skip_git=False) -> tuple:
    """3.5.16: (commit, tree_modified, tree_rule, tree_read, rule_sha256) for the build file at `path`. Only a read
    of git gives `rule_sha256` (3.7). A frozen build and an
    installed package read only the file (`build-file`). A source checkout (a `.git` folder, or the `.git` file of a
    worktree, beside the package folder) ignores the file and reads git in the source root; with `skip_git` (a
    cancel or an abandon) it reads nothing (`skipped`)."""
    root = Path(path).parents[1]
    if not getattr(sys, "frozen", False) and (root / ".git").exists():
        return (None, None, None, "skipped", None) if skip_git else source_tree.read(root)
    return (*read_build_info(path), "build-file", None)


def evidence_reasons(version, commit, tree_modified, tree_check, reasons) -> list:
    """C 7.1: `no-version`, `no-commit`, `modified-tree` and `tree-not-checked` only when they apply (3.5.2, 3.7),
    then the reasons of the run, each one time."""
    common = (["no-version"] if not SEMVER.match(version) else []) + (
        ["no-commit"] if not (isinstance(commit, str) and COMMIT.fullmatch(commit)) else []) + (
        ["modified-tree"] if tree_modified is not False else []) + (
        ["tree-not-checked"] if tree_modified is False and tree_check != "git" else [])
    return list(dict.fromkeys(common + list(reasons)))


def _place_of(name, places):
    """The `UsbPlace` of the camera of a check row (`<label>:...` or `release:<label>`), or None."""
    label = name.split(":", 2)[1] if name.startswith("release:") else name.split(":", 1)[0]
    return places.get(label)


def _report(level, created, out, backend, skip_git=False, report_id=None) -> dict:
    version = _version()
    context = out["context"]
    commit, tree_modified, tree_rule, tree_read, rule_sha256 = build_values(BUILD_INFO, skip_git)  # 3.5.16: outside
    # the budget; 3.7: `tree_check` says which source gave the value
    tree_check = "none" if tree_modified is None else "git" if tree_read == "git" else "build-file"
    package = {"name": "skellycam", "version": version, "commit": commit, "tree_modified": tree_modified,
               "tree_check": tree_check}
    if tree_read in ("git", "no-rule"):  # only a read of the commit knows whether it holds a valid rule file
        package["tree_rule"] = rule_sha256
    evidence = evidence_reasons(version, commit, tree_modified, tree_check, out["reasons"])
    places = out.get("places") or {}
    report = {
        "schema": SCHEMA,
        "id": report_id or str(uuid.uuid4()),  # 3.1 of the format: the name of the folder of the log windows
        "package": package,
        "kind": level,
        "created_utc": created,
        "host": _host(out.get("recording_disk")),
        # 3.4, 5.8 rule 9: the failure facts of a `fail` row are in `facts`
        "checks": [with_facts(r, _place_of(r["name"], places)) for r in out["rows"].values() if r is not None],
        "cleanup": [with_facts(r, _place_of(r["name"], places)) for r in out["cleanup"]],
        "details": {"backend": backend, "os_key": context.os_key if context else None,
                    "abi": context.abi if context else None,
                    "not_built": catalog.not_built(level, context.unit_specs() if context else [], backend),
                    "tree_rule": tree_rule, "tree_read": tree_read,  # 3.5.16: the rule version; 3.7
                    **_limits(out.get("focus"))},
        "evidence": {"valid": not evidence, "reasons": evidence},
    }
    if out.get("opencv") is not None:  # 10.8
        report["details"]["opencv"] = out["opencv"]
    summary = [{k: v for k, v in item.items() if not k.startswith("_")} for item in out["summary"]]
    summary += out.get("items") or []
    if summary:
        report["summary"] = summary
    if out["notices"]:
        report["notices"] = out["notices"]
    return report
