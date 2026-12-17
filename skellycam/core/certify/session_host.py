"""The host of the certify session: the session in a spawn child or in a thread of a test, the drive of its events
into the rows of the report, and the log windows of the checks that did not pass (specs/certify.md 2.1, 3.5.11,
5.4.1, 9.3, 9.3.1)."""

import asyncio
import contextlib
import dataclasses
import importlib
import logging
import multiprocessing
import os
import queue
import threading
import time
from pathlib import Path

import psutil

from skellycam.core.certify import catalog, children, processes
from skellycam.core.certify.session import Stopped, Unit, run_session

try:  # 3.5.11 [U Q9 of the new checks]: the log window of skellylogs; an older skellylogs has none, and then the run
    # writes no window
    from skellylogs import LogWindow, Scrubber, prune_windows
except ImportError:  # pragma: no cover - depends on the installed skellylogs
    LogWindow = Scrubber = prune_windows = None

logger = logging.getLogger(__name__)

PACKAGE = "skellycam"
WINDOW_REASONS = ("crashed", "timed-out", "hung", "bad-output")  # 3.5.11: a `not-run` row with a window

# 9.3 [U CR32]: after a grace stop, the camera processes get this long to finish and restore: the heartbeat lapse
# (up to 10 s), one stall read (2 s) and the restore and close of the Kiyo Pro (up to 1.3 s, measured 2026-12-16)
GRACE_S = 14.0
ACK_POLL_S = 1.0  # the session child looks for a dead caller at least this often
CALLER_GONE_CLOSE_S = 15.0  # the session child closes its group within this time after its caller died
FOCUS_RESTORE_LIMIT_S = 23.0  # 5.4.1: a stop cause in a window of the auto focus step waits at most this long
FOCUS_STEP_S = 120.0  # 5.4.1, 9.3: the time limit of the session grows by this for each camera of the step
# 9.3: the product closes the camera processes one after the other: a join of 3 s, a terminate and 3 s, a kill and 2 s
CLOSE_BASE_S, CLOSE_PER_CAMERA_S = 5.0, 8.0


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
        return not processes._sentinels([self.process.sentinel], 0)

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
        """`kill`: the tree at once (the end of the budget of quick, C 2.4). `grace`: 9.3, the main process of the
        child first; each camera process sees the dead server, finishes its files and restores its camera; after
        GRACE_S the rest of the tree is killed. Nothing is left after a stop."""
        self.remember()
        if self.alive():
            if mode == "kill":
                processes.kill_tree(self.process.pid)
            else:
                self.process.kill()
        if not self.waited:  # one wait for each session, not in each stop
            self.waited = True
            with contextlib.suppress(ValueError):  # a closed handle: the lookup finds nothing
                processes._sentinels([self.process.sentinel], processes.EXIT_LIMIT_S)
        if os.name == "nt" or self.alive():  # 2.1.1 rule 7: as in `remember()`; Windows keeps the pid
            self._find_unseen()
        if not self.alive():  # before the grace wait: a Ctrl-C can end that wait, and no stop follows
            processes._reap(self.process)
        if mode == "grace":
            with contextlib.suppress(psutil.Error):
                psutil.wait_procs(self._left(), timeout=GRACE_S)
        processes._kill(self._left())

    def exit_code(self):
        return self.process.exitcode

    def finish(self) -> bool:
        """True when the child gave its result and did not end (C 2.5 `exit`)."""
        self.process.join(processes.EXIT_LIMIT_S)
        hung = self.alive()
        if hung:
            self.stop("kill")
        self.process.join(processes.EXIT_LIMIT_S)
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
         "unclosed": lambda item: isinstance(item, str),  # 2.4 `wedged_out`: a camera whose close did not end
         # 3.7 "USB controller": the rate of each camera in the group take; 3.5.11: the log window of a check that
         # did not pass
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
    refused in them, at `closing` (then the close rule N3), or `FOCUS_RESTORE_LIMIT_S` after the cause. A cancel or
    an abandon before the deadline is held in the same way outside a window too (9.3 [U CR29]): the next `begin` gets
    `False`, and the session closes its group itself."""
    out = _Driven(None, None, None, dict(touched=[], before={}, release={}, prior={}, unclosed=[], take_fps={},
                                                log={}), [])
    stopped = False
    deadline = [deadline]  # 5.4.1: it grows for each camera of the auto focus step
    held_at = [None]  # the time at which the caller saw a cause in a window
    granted = set()  # the labels whose af begin added FOCUS_STEP_S

    def held():  # 9.3 [U CR29]: a cancel or an abandon waits for the next check boundary; a passed deadline does not
        return stops.cause() is not None and time.monotonic() <= deadline[0]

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
            if deferred is not None and (out.windows or out.refused or held()):  # a held stop: no check starts
                out.refused = out.refused or bool(out.windows)  # 5.4.1 item 5: only a refusal in a window counts
                session.ack(False)
                return
            current, out.current = out.current, value
            reporter.send("running", rows, step=value)
            cause = stops.cause() or (over if time.monotonic() > deadline[0] else None)  # a passed deadline: no window
            if cause is not None and (out.windows or held()):  # 5.4.1 item 3, 9.3: held, the check does not start
                hold(cause)
                out.current, out.refused = current, out.refused or bool(out.windows)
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
            elif name == "unclosed":
                out.facts["unclosed"].append(item)

    last_seen = 0.0
    closing_at = [None]
    deferred = None
    heard = False  # 9.3.1 rule 5: a message came from the session child
    while True:
        if out.stop is None:
            cause = stops.cause() or (over if time.monotonic() > deadline[0] else None)
            if cause is not None and closing_at[0] is not None and time.monotonic() < closing_at[0] + close_limit_s:
                deferred = cause  # N3: never kill a camera in the middle of its restore; wait for the close
            elif cause is not None and closing_at[0] is None and (out.windows or out.refused or held()) and (
                    held_at[0] is None or time.monotonic() < held_at[0] + FOCUS_RESTORE_LIMIT_S):
                hold(cause)  # 5.4.1: step 5 turns auto focus on again first; 9.3: the session closes its group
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
            session.stop("kill" if out.stop == "over-budget" else "grace")  # 9.3.1 rule 10: a kill only for the budget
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
