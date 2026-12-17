"""T-CERT-248 to T-CERT-261: Ctrl-C and the child processes of a certify run (specs/certify.md 9.3.1, ADR-BRH4).

No test opens or activates a real camera (rule 15). The spawn children run the product targets with picklable fakes.
The console tests (`certify_slow`) run `ctrl_c_child.py` with fake devices, a fake factory and the paths of the run in
`tmp_path`, so a run never takes the real `certify.lock` and never writes the real record (rule 15.1). A console
interrupt goes only to the console of that script, as `test_second_ctrl_c.py` sends it: on Windows a detached helper
attaches to the hidden console of the script (`CREATE_NEW_CONSOLE`) and calls `GenerateConsoleCtrlEvent`, or
`CTRL_BREAK_EVENT` goes to the process group of the script (`CREATE_NEW_PROCESS_GROUP`); elsewhere `SIGINT` goes to
the process group of the script (`start_new_session=True`) [NV on Linux and macOS]. Each test has its own time
limit: a hang ends the run with a traceback (`faulthandler`), never a wait for ever.
"""

import ast
import contextlib
import faulthandler
import json
import multiprocessing
import os
import pickle
import queue
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest

from skellycam.core.certify import children, opencv_block, phase_g, processes, session_host
from skellycam.tests.capture.fake_source import FakeSourceFactory
from skellycam.tests.certify.test_certify import RUN, by_name, good, paths, product, run_with

WINDOWS = sys.platform == "win32"
SIGNALS = (signal.SIGINT, signal.SIGBREAK) if WINDOWS else (signal.SIGINT,)
IGNORED = repr(signal.SIG_IGN)
CHILD = Path(__file__).with_name("ctrl_c_child.py")
ROOT = Path(__file__).resolve().parents[3]
CHILDREN = "skellycam.core.certify.children"
BOUNDED = "skellycam.core.camera.capture.bounded"
RULE_1 = ("_session_child", "_recheck_child", "_opencv_child")
WAIT_S = 60.0  # the wait of a test for a message of a spawn child
KINDS = ["ctrl-c", "ctrl-break"] if WINDOWS else ["sigint"]
CONSOLE_LIMIT_S, LIMIT_S = 240.0, 150.0  # the time limit of a console test, and of each other test


@pytest.fixture(autouse=True)
def time_limit(request):
    """Each test has its own time limit: a hang dumps the stacks and ends the run."""
    faulthandler.dump_traceback_later(CONSOLE_LIMIT_S if request.node.get_closest_marker("certify_slow") else LIMIT_S,
                                      exit=True)
    yield
    faulthandler.cancel_dump_traceback_later()


def handlers():
    """The handler of each signal of 9.3.1 in this process, as text."""
    return {signal.Signals(number).name: repr(signal.getsignal(number)) for number in SIGNALS}


def a_unit(device, label="cam.x.0"):
    session = product("skellycam.core.certify.session")
    return session.Unit(label=label, camera_id=device.camera_id, index=device.index, base=(640, 480, 30.0),
                        module="Fake camera", device=device)


# ---------------------------------------------------------------------------
# T-CERT-248: each child of rule 1 and rule 2 ignores the signals
# ---------------------------------------------------------------------------

class SignalReport:
    """A picklable stand-in: at its first call it sends the handlers of its process, then it ends the work of the
    child. It is the `events` queue of a session child, or the source factory of the other children."""

    def __init__(self, sender):
        self.sender, self.sent = sender, False

    def _report(self):
        if self.sent:
            return False
        self.sent = True
        self.sender.send(handlers())
        return True

    def put(self, item):  # the `events` queue of the session child: the first `begin` ends the session
        if self._report():
            raise SystemExit(0)

    def __call__(self, config):  # the source factory
        self._report()
        raise RuntimeError("the fake factory ends the child here")


def report_target(argument, sender):
    """The fake target of `in_child`: its argument and the handlers of its process."""
    sender.send(("ok", (argument, handlers())))


def _first_message(target, args, receiver):
    context = multiprocessing.get_context("spawn")
    child = context.Process(target=target, args=args, name="skellycam certify test child")
    child.start()
    try:
        assert receiver.poll(WAIT_S), f"{target.__name__}: no message in {WAIT_S:g} s"
        return receiver.recv(), receiver
    finally:
        child.join(WAIT_S)
        if child.is_alive():
            child.kill()
            child.join(5)


def test_t_cert_248_each_child_ignores_ctrl_c(tmp_path):
    """T-CERT-248 (rules 1 and 2): each target runs in a spawn child; at the first call of the fake it reports
    `SIG_IGN` for `SIGINT` and, on Windows, `SIGBREAK`. The target of `in_child` with `ignore_ctrl_c=True` still gets
    its arguments and its `sender`, and its answer comes back. With no flag (the server, Q1372) the child of `in_child`
    keeps the default handlers: `default_int_handler` for `SIGINT` and `SIG_DFL` for `SIGBREAK`."""
    children = product(CHILDREN)
    factory = FakeSourceFactory([good()])
    unit = a_unit(factory.device_infos()[0])
    context = multiprocessing.get_context("spawn")
    seen = {}

    receiver, sender = context.Pipe(duplex=False)
    seen["_session_child"], _ = _first_message(
        children._session_child, (SignalReport(sender), None, (session_host.plain_unit(unit),), str(tmp_path / "work"),
                                  "quick", False, factory), receiver)
    receiver, sender = context.Pipe(duplex=False)
    seen["_opencv_child"], _ = _first_message(
        children._opencv_child, (SignalReport(sender), unit.camera_id, unit.index, (1280, 720, 30.0), "rate",
                                 "media-foundation", context.Pipe(duplex=False)[1], context.Pipe(duplex=False)[0]),
        receiver)
    receiver, sender = context.Pipe(duplex=False)
    answers, answer_sender = context.Pipe(duplex=False)
    seen["_recheck_child"], _ = _first_message(
        children._recheck_child, (SignalReport(sender), unit.camera_id, unit.index, unit.base, {}, answer_sender),
        receiver)
    assert [answers.recv() for _ in range(2)] == ["ready", "replug"]  # the fake factory raised after its report
    for name, got in seen.items():
        assert got == {sig: IGNORED for sig in got} and len(got) == len(SIGNALS), (name, got)

    kind, (argument, got) = product(BOUNDED).in_child("test", "the fake child", report_target, ("an argument",),
                                                      limit_s=WAIT_S, name="skellycam certify test in_child",
                                                      ignore_ctrl_c=True)
    assert (kind, argument) == ("ok", "an argument")
    assert got == {sig: IGNORED for sig in got} and len(got) == len(SIGNALS), got
    kind, (argument, got) = product(BOUNDED).in_child("test", "the fake child", report_target, ("an argument",),
                                                      limit_s=WAIT_S, name="skellycam server test in_child")
    assert (kind, argument) == ("ok", "an argument")
    default = {"SIGINT": repr(signal.default_int_handler), "SIGBREAK": repr(signal.SIG_DFL)}
    assert got == {sig: default[sig] for sig in got} and len(got) == len(SIGNALS), got


def test_t_cert_248_only_a_certify_run_asks_for_the_ignore(monkeypatch):
    """T-CERT-248 (rule 2, Q1372): each call of `in_child` from a certify run (the device list of the plan, the
    detection, the Quick Sync check and the Quick Sync rate) asks for the ignore; the detection of the server does
    not."""
    run, bounded = product(RUN), product(BOUNDED)
    detect = product("skellycam.core.camera.capture.media_foundation.detect")
    encoder = product("skellycam.core.camera.capture.encoder")
    failure = product("skellycam.core.camera.capture.source").CaptureFailure
    seen = []

    def in_child(stage, what, target, args=(), **kwargs):
        seen.append((stage, kwargs.get("ignore_ctrl_c", False)))
        raise failure(stage, "the fake child of the test", code="hung")
    monkeypatch.setattr(bounded, "in_child", in_child)
    with contextlib.suppress(Exception):  # the server: the call of `detect_available_cameras` on Windows
        detect.detect_media_foundation_cameras(modes=True, known=None, hold=frozenset())
    if WINDOWS:
        devices = product("skellycam.core.device_detection.detect_cameras_devices")
        with contextlib.suppress(Exception):
            devices.detect_available_cameras(modes=False)
    server = list(seen)
    assert server and all(ignore is False for _, ignore in server), server
    seen.clear()
    assert run._enumerate("media-foundation") == []
    run._detect("media-foundation", run._Stops(None, None), time.monotonic() + 60, "over-budget")
    asked = []
    monkeypatch.setattr(encoder, "check_quick_sync",
                        lambda **kwargs: asked.append(("quick sync", kwargs.get("ignore_ctrl_c"))) or SimpleNamespace(
                            works=True, failure=None, check_ms=1.0, encode_ms=1.0, exit_code=None))
    monkeypatch.setattr(encoder, "check_quick_sync_rate",
                        lambda *case, **kwargs: asked.append(("quick sync rate", kwargs.get("ignore_ctrl_c"))) or dict(
                            failure="crashed", exit_code=1, open_error=None, rows={}))
    run._quick_sync(run._Stops(None, None))
    run._quick_sync_rate({}, run._Stops(None, None))
    assert seen == [("detection", True)] * 2, seen
    rate_cases = len(product("skellycam.core.certify.catalog").QUICK_SYNC_RATE_CASES)
    assert asked == [("quick sync", True)] + [("quick sync rate", True)] * rate_cases, asked


# ---------------------------------------------------------------------------
# T-CERT-249: a child that ends with no message while the cancel is set (rule 5)
# ---------------------------------------------------------------------------

class SilentSession:
    """A session child that ends: with no message, or after one `begin`. The cancel comes as it ends (the caller's
    handler and the end of the child at the same moment)."""

    def __init__(self, cancel, first=None):
        self.events, self.cancel, self.first, self.dead = queue.Queue(), cancel, first, False
        self.acks = []
        if first is not None:
            self.events.put(("begin", first))
        self.events.get = self._get
        self._real_get = queue.Queue.get.__get__(self.events)

    def _get(self, timeout=None, block=True):
        try:
            return self._real_get(timeout=0)
        except queue.Empty:
            if self.cancel is not None:
                self.cancel.set()
            self.dead = True
            raise

    def alive(self):
        return not self.dead

    def remember(self):
        pass

    def ack(self, ok):
        self.acks.append(ok)

    def stop(self, mode="kill"):
        pass

    def finish(self):
        return False

    def exit_code(self):
        return None


def _drive(session, cancel):
    run = product(RUN)
    rows = {"cam.x.0:opens": None}
    return session_host._drive(session, rows, run._Progress(None, "quick"), run._Stops(cancel, None),
                               time.monotonic() + 60, "over-budget")


def _probe_case(monkeypatch, cancel, first):
    """`_opencv_camera` with a fake probe that ends with no message, or after one `stage` `open`."""
    run = product(RUN)
    events = [("stage", "open")] if first else []

    class Probe:
        def __init__(self, *args):
            self.dead = False

        def get(self, timeout):
            if events:
                return events.pop(0)
            if cancel is not None:
                cancel.set()
            self.dead = True
            return None

        def alive(self):
            return not self.dead

        def stop(self):
            pass

        def finish(self):
            pass

    device = FakeSourceFactory([good()]).device_infos()[0]
    unit = dict(device=device, kind="rate", label="cam.opencv.0", name="Cam")
    names = product("skellycam.core.certify.catalog").opencv_names(unit["label"], "rate")
    rows = {name: None for name in names}
    monkeypatch.setattr(opencv_block, "_ThreadProbe", Probe)
    outcome, _, codes = opencv_block._opencv_camera(unit, "media-foundation", dict(thread=True),
                                                    run._Stops(cancel, None), run._Progress(None, "full"), rows, names)
    return outcome, codes, rows


def silent_target(sender):
    """A target of `in_child` that ends with no message."""


def alive_then_end(sender):
    """A target of `in_child` that sends `alive`, then ends with no answer."""
    sender.send(("alive", None))


def _detect_case(monkeypatch, target, cancel):
    """`_detect` with a detection whose child of `in_child` ends; the cancel comes as it ends."""
    run, bounded = product(RUN), product(BOUNDED)
    detect = product("skellycam.core.camera.capture.media_foundation.detect")

    def detection(**kwargs):
        try:
            return bounded.in_child("detection", "the fake detection", target, limit_s=WAIT_S, name="skellycam fake")
        finally:
            if cancel is not None:
                cancel.set()
    monkeypatch.setattr(detect, "detect_media_foundation_cameras", detection)
    row, _ = run._detect("media-foundation", run._Stops(cancel, None), time.monotonic() + 60, "over-budget")
    return row


def test_t_cert_249_a_child_with_no_message_at_a_cancel_is_cancelled(monkeypatch, tmp_path):
    """T-CERT-249 (rule 5): a session child before its first `begin`, a probe child before `stage` `open`, an
    `in_child` child before `alive`, and the Quick Sync check child, each with the cancel set as it ends: `cancelled`,
    no `crashed`, no `process-ended` and no `camera-wedged`. With no cancel: the results of today. After a first
    message, with the cancel set: the results of today. The Quick Sync rate: a crash of case 1 before the cancel keeps
    its `crashed` rows; a crash of case 2 at the cancel gives no rows (`_fill` gives them the stop)."""
    run = product(RUN)
    # the session child
    cancel = threading.Event()
    assert _drive(SilentSession(cancel), cancel).stop == "cancelled"
    assert _drive(SilentSession(None), None).stop == "crashed"
    cancel = threading.Event()
    assert _drive(SilentSession(cancel, first="cam.x.0:opens"), cancel).stop == "crashed"

    # the session child in a run: the rows of the report
    cancel = threading.Event()
    factory = FakeSourceFactory([good()])
    monkeypatch.setattr(session_host, "_ChildSession", lambda *args: SilentSession(cancel))
    report = run.run("quick", None, cancel, devices=factory.device_infos(), source_factory=factory, **paths(tmp_path))
    assert "cancelled" in report["evidence"]["reasons"], report["evidence"]
    reasons = {check["reason"] for check in report["checks"] if check["result"] == "not-run"}
    assert reasons == {"cancelled"}, reasons
    assert not [c for c in report["checks"] + report["cleanup"] if c["reason"] in ("crashed", "process-ended",
                                                                                     "camera-wedged")]

    # the OpenCV probe child
    cancel = threading.Event()
    outcome, codes, rows = _probe_case(monkeypatch, cancel, first=False)
    assert outcome == "cancelled" and "camera-wedged" not in codes, (outcome, codes)
    assert {(r["result"], r["reason"]) for r in rows.values()} == {("not-run", "cancelled")}, rows
    outcome, codes, rows = _probe_case(monkeypatch, None, first=False)
    assert outcome == "crashed" and "camera-wedged" in codes, (outcome, codes)
    outcome, codes, _ = _probe_case(monkeypatch, threading.Event(), first=True)
    assert outcome == "crashed" and "camera-wedged" in codes, (outcome, codes)

    # a child of `in_child` (the detection)
    assert _detect_case(monkeypatch, silent_target, threading.Event()) == dict(name="detect", result="not-run",
                                                                                reason="cancelled")
    assert _detect_case(monkeypatch, silent_target, None) == dict(name="detect", result="fail", reason="crashed")
    assert _detect_case(monkeypatch, alive_then_end, threading.Event()) == dict(name="detect", result="fail",
                                                                                 reason="crashed")

    # the Quick Sync check child: its one message is its answer; `crashed` is an end with no message
    encoder = product("skellycam.core.camera.capture.encoder")
    for cancelled in (True, False):
        stop = threading.Event()

        def crashed(**kwargs):
            if cancelled:
                stop.set()
            return SimpleNamespace(works=False, failure="crashed", check_ms=10.0, encode_ms=None, exit_code=1)
        monkeypatch.setattr(encoder, "check_quick_sync", crashed)
        row, _ = run._quick_sync(run._Stops(stop, None))
        expected = ("not-run", "cancelled") if cancelled else ("record-only", None)
        assert (row["result"], row["reason"]) == expected, row

    # the Quick Sync rate children: case 1 crashes with no cancel, case 2 crashes as the cancel comes. The cancel of
    # each case is the cancel at its end, not at the read of all the cases.
    catalog = product("skellycam.core.certify.catalog")
    late = LateCancel()

    def rate(*case, **kwargs):
        if case == catalog.QUICK_SYNC_RATE_CASES[1]:
            late.armed = True
        return dict(failure="crashed", exit_code=1, open_error=None, rows={})
    monkeypatch.setattr(encoder, "check_quick_sync_rate", rate)
    rows = {}
    assert run._quick_sync_rate(rows, run._Stops(late, None)) == "cancelled"
    first, second = (catalog.quick_sync_rate_names(case) for case in catalog.QUICK_SYNC_RATE_CASES[:2])
    assert {name: rows.get(name, {}).get("reason") for name in first} == dict.fromkeys(first, "crashed"), rows
    assert not set(second) & set(rows), rows


class LateCancel:
    """A cancel that call 2 of the rate sets. The rate thread sees it at once; the wait of the caller sees it only
    after the rate thread ended, so that the caller reads each result that the thread stored."""
    thread = "certify quick sync rate"  # the name of the rate thread (run.py)

    def __init__(self):
        self.armed = False

    def is_set(self):
        return self.armed and (threading.current_thread().name == self.thread
                               or not any(t.name == self.thread for t in threading.enumerate()))


# ---------------------------------------------------------------------------
# T-CERT-252: phase G starts a child again only after its end with no `ready` (rule 7)
# ---------------------------------------------------------------------------

class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class Child:
    """A fake phase G child. `script`: what each wait gives: a message, "end" (the sentinel shows the end), or None
    (the wait times out and the sentinel shows the child alive). Each wait moves the clock by `step_s`. `wait_end`
    records its timeout; with `ends` the child ends in it."""

    def __init__(self, clock, script, step_s, ends=False):
        self.clock, self.script, self.step_s, self.ends = clock, list(script), step_s, ends
        self.pending, self.dead, self.killed, self.end_waits = [], False, False, []

    def wait(self, timeout):
        self.clock.now += min(self.step_s, timeout)
        if self.script and not self.dead:
            item = self.script.pop(0)
            if item == "end":
                self.dead = True
            elif item is not None:
                self.pending.append(item)

    def message(self):
        return self.pending.pop(0) if self.pending else None

    def ended(self):
        return self.dead

    def wait_end(self, timeout):
        self.end_waits.append(timeout)
        self.dead = self.dead or self.ends

    def kill(self):
        self.killed = True

    def close(self):
        pass


def _loop(scripts, limit_s, step_s=0.5, most=50, ends=False):
    clock, started = Clock(), []

    def start():
        assert len(started) < most, "a new child with no end of the limit"
        assert all(child.dead for child in started), "a new child while the sentinel shows the old one alive"
        started.append(Child(clock, scripts[min(len(started), len(scripts) - 1)], step_s, ends))
        return started[-1]
    return phase_g._recheck_loop(start, limit_s, clock), started, clock


class FlagFactory:
    """A picklable fake factory: its call blocks until the file `flag` exists."""

    def __init__(self, flag):
        self.flag = str(flag)
        self.inner = FakeSourceFactory([good()])

    def __call__(self, config):
        deadline = time.monotonic() + WAIT_S
        while not Path(self.flag).exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        return self.inner(config)


def test_t_cert_252_phase_g_starts_again_only_after_an_end_with_no_ready(monkeypatch, tmp_path):
    """T-CERT-252 (rule 7): (a) two ends with no `ready`, then `healthy`; (b) ends with no `ready` up to the limit:
    `not-restored` at 5 s and at 20 s, no start after it; (c) `ready` then an end: `replug`; (d) `ready`, `restored`;
    (e) a wait that times out while the child lives: no second start until the end; (f) the child target sends
    `ready` before the call of the source factory, and a real spawn child sends it while that call blocks; (g) after
    an answer the caller waits 1 s for the end of the child, then kills a child that still lives (it is not a daemon:
    the exit of the caller would wait for it)."""
    state, started, _ = _loop([["end"], ["end"], ["ready", "healthy"]], phase_g.RECHECK_LIMIT_S)
    assert (state, len(started)) == ("healthy", 3)
    for limit in (phase_g.RECHECK_LIMIT_S, phase_g.RECHECK_CRASH_LIMIT_S):
        state, started, clock = _loop([["end"]], limit)
        assert state == "not-restored", (limit, state)
        assert clock.now == pytest.approx(limit) and len(started) == limit / 0.5, (limit, clock.now, len(started))
    state, started, _ = _loop([["ready", "end"]], phase_g.RECHECK_LIMIT_S)
    assert (state, len(started)) == ("replug", 1)
    state, started, _ = _loop([["ready", "restored"]], phase_g.RECHECK_LIMIT_S)
    assert (state, len(started)) == ("restored", 1)
    state, started, _ = _loop([[None, None, None, "end"], ["ready", "healthy"]], phase_g.RECHECK_LIMIT_S)
    assert (state, len(started)) == ("healthy", 2)
    state, started, _ = _loop([[None] * 40], phase_g.RECHECK_LIMIT_S)
    assert (state, len(started), started[0].killed) == ("not-restored", 1, True)
    state, started, _ = _loop([["ready"] + [None] * 40], phase_g.RECHECK_LIMIT_S)
    assert (state, len(started), started[0].killed) == ("replug", 1, True)
    # (g) the answer: a child that lives on is killed after 1 s; a child that ends in that 1 s is not
    for ends in (False, True):
        state, started, _ = _loop([["ready", "healthy"]], phase_g.RECHECK_LIMIT_S, ends=ends)
        assert (state, started[0].end_waits, started[0].killed) == ("healthy", [1.0], not ends), (ends, started[0])

    # (f) the order in the child target, in this process: from outside, a fast child can call the factory before the
    # caller has read `ready`
    flag = tmp_path / "go"
    factory = FlagFactory(flag)
    unit = a_unit(factory.inner.device_infos()[0])
    events = []

    def recording_factory(config):
        events.append("factory")
        return factory.inner(config)

    monkeypatch.setattr(children, "_ignore_ctrl_c", lambda: None)  # it would change the handlers of the test process
    children._recheck_child(recording_factory, unit.camera_id, unit.index, tuple(unit.base), {},
                            SimpleNamespace(send=events.append))
    assert events == ["ready", "factory", "healthy"]

    # (f) a real spawn child
    child = phase_g._RecheckChild(factory, unit, {})
    try:
        deadline = time.monotonic() + WAIT_S
        message = None
        while message is None and time.monotonic() < deadline:
            child.wait(1.0)
            message = child.message()
        assert message == "ready"
        flag.write_text("", encoding="utf-8")
        while (message := child.message()) is None and time.monotonic() < deadline:
            child.wait(1.0)
        assert message == "healthy"
    finally:
        child.wait_end(WAIT_S)
        if not child.ended():
            child.kill()
        child.close()


# ---------------------------------------------------------------------------
# T-CERT-253: certify() and certify_plan() never change the signal handling of the caller (rule 8)
# ---------------------------------------------------------------------------

def test_t_cert_253_the_caller_keeps_its_signal_handling(monkeypatch, tmp_path):
    """T-CERT-253 (rule 8): with the thread seam and with the child seam, in the main thread and in another thread,
    with a cancel during the run: no `signal.signal` call in the test process, the same handlers before and after,
    and no `ValueError` in the other thread."""
    from skellycam.tests.capture.capture_session import capture_app

    run = product(RUN)
    calls = []
    real = signal.signal
    monkeypatch.setattr(signal, "signal", lambda *args: calls.append(args) or real(*args))
    before = handlers()

    def cancelled_at_first_step():
        cancel = threading.Event()
        return cancel, lambda message: (message.get("step") or {}).get("name", "").endswith(":opens") and cancel.set()

    def child_seam(folder):
        factory = FakeSourceFactory([good()])
        cancel, progress = cancelled_at_first_step()
        report = run.run("quick", progress, cancel, devices=factory.device_infos(), source_factory=factory,
                         **paths(folder))
        assert "cancelled" in report["evidence"]["reasons"]
        run.plan("quick", devices=factory.device_infos(), checks_path=folder / "camera_checks.json")

    def thread_seam(folder):
        with capture_app(monkeypatch, [good()]) as app:
            cancel, progress = cancelled_at_first_step()
            report = run_with(app, folder, progress=progress, cancel=cancel)
            assert "cancelled" in report["evidence"]["reasons"]
        run.plan("quick", devices=[], checks_path=folder / "camera_checks.json")

    for index, work in enumerate((child_seam, thread_seam)):
        folder = tmp_path / f"main-{index}"
        folder.mkdir()
        work(folder)
        errors = []
        folder = tmp_path / f"thread-{index}"
        folder.mkdir()

        def other(work=work, folder=folder):
            try:
                work(folder)
            except BaseException as error:
                errors.append(error)
        thread = threading.Thread(target=other, name="certify caller test")
        thread.start()
        thread.join(120)
        assert not thread.is_alive(), "the run in the other thread did not end"
        assert errors == [], errors
    assert calls == [], calls
    assert handlers() == before


# ---------------------------------------------------------------------------
# T-CERT-255, unit: the wait of `in_child` after an `InterruptedError` (rule 2)
# ---------------------------------------------------------------------------

class InterruptedReceiver:
    """A pipe end whose first `poll` raises `InterruptedError` after `first_s`, as a console Ctrl-C does in a wait of
    the main thread on Windows. It records the timeout of each `poll`."""

    def __init__(self, first_s):
        self.first_s, self.timeouts = first_s, []

    def poll(self, timeout):
        self.timeouts.append(timeout)
        if len(self.timeouts) == 1:
            time.sleep(self.first_s)
            raise InterruptedError
        return False


def test_t_cert_255_the_wait_of_in_child_keeps_its_limit_after_an_interrupt():
    """T-CERT-255 (rule 2), unit: `skellycam.certify_plan()` can call the detection in the main thread of the caller.
    After an `InterruptedError` the wait of `in_child` goes on for the rest of its limit, not for a new limit."""
    bounded = product(BOUNDED)
    receiver = InterruptedReceiver(first_s=0.4)
    assert bounded._poll(receiver, 1.0) is False
    assert len(receiver.timeouts) == 2 and receiver.timeouts[0] == pytest.approx(1.0, abs=0.05), receiver.timeouts
    assert receiver.timeouts[1] <= 1.0 - 0.4 + 0.05, receiver.timeouts


# ---------------------------------------------------------------------------
# T-CERT-257: each child target ignores the signals as its first statement (rules 1, 2 and 7.1)
# ---------------------------------------------------------------------------

def _first_statement(function):
    body = function.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        body = body[1:]  # the docstring is no statement of the code
    return body[0] if body else None


def _is_ignore_call(statement):
    return (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
            and isinstance(statement.value.func, ast.Name) and statement.value.func.id == "_ignore_ctrl_c")


def _ignores_both(tree):
    """The function `_ignore_ctrl_c` of the module sets `SIG_IGN` for `SIGINT` and `SIGBREAK`."""
    function = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_ignore_ctrl_c")
    text = ast.unparse(function)
    return ("signal.signal(signal.SIGINT, signal.SIG_IGN)" in text
            and "signal.signal(signal.SIGBREAK, signal.SIG_IGN)" in text)


def test_t_cert_257_each_child_target_ignores_ctrl_c_first():
    """T-CERT-257 (rules 1, 2 and 7.1): an AST walk finds each `Process(target=...)` of `skellycam/core/certify/` and
    of `bounded.py`. Each target is a target of rule 1 in `children.py` or the entry of rule 2, and the first
    statement of each is the ignore (in the entry: when the caller asks for it). Each start of a child in `encoder.py`
    and `detect.py` goes through `in_child` and passes on the flag of its caller (default False); each call of the
    detection and of Quick Sync in `run.py` gives `ignore_ctrl_c=True`; the detection of the server gives no flag
    (Q1372)."""
    files = sorted((ROOT / "skellycam" / "core" / "certify").glob("*.py")) + [
        ROOT / "skellycam" / "core" / "camera" / "capture" / "bounded.py"]
    targets = []
    for path in files:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("Process"):
                for keyword in node.keywords:
                    if keyword.arg == "target":
                        targets.append((path.name, ast.unparse(keyword.value)))
    assert targets, "no child process found"
    rule_1 = {f"children.{name}" for name in RULE_1}
    for path, target in targets:
        assert (path != "bounded.py" and target in rule_1) or (path, target) == ("bounded.py", "_child_entry"), (
            path, target)
    assert {target for path, target in targets if path != "bounded.py"} == rule_1
    # the callers of `in_child`: each child of the detection, of Quick Sync and of the JPEG encode rate starts through `in_child`, which wraps
    # its target; these files start no other child
    capture = ROOT / "skellycam" / "core" / "camera" / "capture"
    calls = []
    for path in (capture / "encoder.py", capture / "media_foundation" / "detect.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                assert not ast.unparse(node.func).endswith(("Process", "Popen", "Pool")), (path.name, ast.unparse(node))
        for function in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
            for node in ast.walk(function):
                if not (isinstance(node, ast.Call) and ast.unparse(node.func).endswith("in_child")):
                    continue
                assert ast.unparse(node.func) == "capture_bounded.in_child", (path.name, ast.unparse(node))
                keywords = {k.arg: ast.unparse(k.value) for k in node.keywords}
                assert set(keywords) <= {"limit_s", "name", "times", "ignore_ctrl_c"}, (path.name, keywords)
                assert keywords.get("ignore_ctrl_c") == "ignore_ctrl_c", (path.name, function.name, keywords)
                flag = dict(zip((a.arg for a in function.args.kwonlyargs), function.args.kw_defaults)).get(
                    "ignore_ctrl_c")
                assert flag is not None and ast.unparse(flag) == "False", (path.name, function.name)
                calls.append((path.name, node.args[0].value, ast.unparse(node.args[2])))
    assert sorted(calls) == [("detect.py", "detection", "_detect_in_child"),
                             ("encoder.py", "jpeg encode rate", "_cpu_rate_in_child"),
                             ("encoder.py", "quick sync", "_check_in_child"),
                             ("encoder.py", "quick sync rate", "_rate_in_child")], calls
    # the callers: each call of a certify run asks for the ignore; the detection of the server does not (Q1372)
    asks = {"detect_media_foundation_cameras", "check_quick_sync", "check_quick_sync_rate", "check_jpeg_encode_rate"}
    for path, flag in ((ROOT / "skellycam" / "core" / "certify" / "run.py", "True"),
                       (ROOT / "skellycam" / "core" / "device_detection" / "detect_cameras_devices.py", None)):
        found = []
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and ast.unparse(node.func).split(".")[-1] in asks:
                given = {k.arg: ast.unparse(k.value) for k in node.keywords}.get("ignore_ctrl_c")
                assert given == flag, (path.name, ast.unparse(node))
                found.append(ast.unparse(node.func).split(".")[-1])
        assert found, path.name
    for path, names in ((ROOT / "skellycam" / "core" / "certify" / "children.py", RULE_1),
                        (ROOT / "skellycam" / "core" / "camera" / "capture" / "bounded.py", ("_child_entry",))):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        for name in names:
            first = _first_statement(functions[name])
            if name == "_child_entry":  # `if ignore_ctrl_c: _ignore_ctrl_c()`, then the target
                assert isinstance(first, ast.If) and ast.unparse(first.test) == "ignore_ctrl_c" and not first.orelse \
                    and len(first.body) == 1, ast.unparse(first)
                first = first.body[0]
            assert _is_ignore_call(first), f"{path.name} {name}: the ignore is not first"
        assert _ignores_both(tree), path.name


# ---------------------------------------------------------------------------
# T-CERT-258 and T-CERT-259: a KeyboardInterrupt in the caller (rules 9.2 and 9.3)
# ---------------------------------------------------------------------------

class SlowSetFactory:
    """A picklable fake factory whose set of the controls takes 1 s; it writes what it did in `folder`."""

    def __init__(self, folder):
        self.folder = str(folder)
        self.inner = FakeSourceFactory([good()])

    def __call__(self, config):
        source = self.inner(config)
        folder, real_set, real_close = Path(self.folder), source.set_controls, source.close

        def set_controls(changes):
            if not changes:
                return real_set(changes)
            (folder / "set-start").write_text("", encoding="utf-8")
            time.sleep(1.0)
            state = real_set(changes)
            (folder / "set-end").write_text(json.dumps(state["exposure"].value), encoding="utf-8")
            return state

        def close(restore=True, keep=()):
            real_close(restore, keep)
            (folder / "closed").write_text("", encoding="utf-8")
        source.set_controls, source.close = set_controls, close
        return source


def test_t_cert_258_recheck_waits_for_its_child_at_a_keyboard_interrupt(monkeypatch, tmp_path):
    """T-CERT-258 (rule 9.2): a `KeyboardInterrupt` in the wait of `_recheck` while the child sets the controls:
    `_recheck` waits for the child up to the rest of its limit, the set and the read-back end, `kill_tree` is not
    called, and the `KeyboardInterrupt` goes to the caller."""
    factory = SlowSetFactory(tmp_path)
    unit = a_unit(factory.inner.device_infos()[0])
    killed = []
    real_kill = processes.kill_tree
    monkeypatch.setattr(processes, "kill_tree", lambda pid: killed.append(pid) or real_kill(pid))
    real_wait = phase_g._RecheckChild.wait

    def wait(self, timeout):
        if (tmp_path / "set-start").exists():
            raise KeyboardInterrupt
        real_wait(self, min(timeout, 0.05))
    monkeypatch.setattr(phase_g._RecheckChild, "wait", wait)
    before = {"exposure": {"auto": False, "value": -8}}  # the fake reads -6: the child sets -8 back
    with pytest.raises(KeyboardInterrupt):
        phase_g._recheck(unit, before, factory, None, phase_g.RECHECK_LIMIT_S)
    assert (tmp_path / "set-end").exists() and (tmp_path / "closed").exists(), "the child did not end its set"
    assert json.loads((tmp_path / "set-end").read_text(encoding="utf-8")) == -8
    assert killed == [], "kill_tree was called while the limit had time left"


class BlockingFactory:
    """A picklable fake factory that blocks for `WAIT_S`, far past the limit of the test, and opens nothing."""

    def __call__(self, config):
        time.sleep(WAIT_S)
        raise RuntimeError("the blocking fake factory ends")


def test_t_cert_258_the_wait_at_a_keyboard_interrupt_ends_at_the_limit(monkeypatch):
    """T-CERT-258 (rule 9.2): a `KeyboardInterrupt` at the `ready` of a real child whose factory then blocks: `_recheck`
    raises it within the limit and a margin, and calls `kill_tree` exactly one time."""
    unit = a_unit(FakeSourceFactory([good()]).device_infos()[0])
    killed = []
    real_kill = processes.kill_tree
    monkeypatch.setattr(processes, "kill_tree", lambda pid: killed.append(pid) or real_kill(pid))
    real_message = phase_g._RecheckChild.message

    def message(self):
        if real_message(self) == "ready":
            raise KeyboardInterrupt
        return None
    monkeypatch.setattr(phase_g._RecheckChild, "message", message)
    limit_s, margin_s, box = 8.0, 5.0, {}
    before = {p.pid for p in psutil.Process().children(recursive=True)}

    def call():
        t0 = time.monotonic()
        try:
            box["state"] = phase_g._recheck(unit, {"exposure": {"auto": False, "value": -8}}, BlockingFactory(), None,
                                            limit_s)
        except BaseException as error:  # noqa: BLE001 - the test reads it
            box["error"] = error
        box["seconds"] = time.monotonic() - t0
    thread = threading.Thread(target=call, name="certify recheck test", daemon=True)
    thread.start()
    thread.join(limit_s + margin_s)
    if thread.is_alive():  # end the child of this test, so that the thread ends
        for process in psutil.Process().children(recursive=True):
            if process.pid not in before:
                with contextlib.suppress(psutil.Error):
                    process.kill()
        thread.join(10)
    assert "seconds" in box and box["seconds"] <= limit_s + margin_s, f"no raise in {limit_s + margin_s:g} s: {box}"
    assert isinstance(box.get("error"), KeyboardInterrupt), box
    assert len(killed) == 1, killed


def test_t_cert_259_the_opencv_probe_stops_at_a_keyboard_interrupt(monkeypatch):
    """T-CERT-259 (rule 9.3): a `KeyboardInterrupt` from `get` of the probe: `halt()`, then `finish(GRACE_S)`, one time
    each, and no `stop()`; the `KeyboardInterrupt` goes to the caller."""
    run = product(RUN)
    calls = []

    class Probe:
        def __init__(self, *args):
            pass

        def get(self, timeout):
            raise KeyboardInterrupt

        def alive(self):
            return True

        def halt(self):
            calls.append("halt")

        def stop(self):
            calls.append("stop")

        def finish(self, limit_s=None):
            calls.append(("finish", limit_s))

    device = FakeSourceFactory([good()]).device_infos()[0]
    unit = dict(device=device, kind="rate", label="cam.opencv.0", name="Cam")
    names = product("skellycam.core.certify.catalog").opencv_names(unit["label"], "rate")
    monkeypatch.setattr(opencv_block, "_ThreadProbe", Probe)
    with pytest.raises(KeyboardInterrupt):
        opencv_block._opencv_camera(unit, "media-foundation", dict(thread=True), run._Stops(None, None),
                                    run._Progress(None, "full"), {n: None for n in names}, names)
    assert calls == ["halt", ("finish", session_host.GRACE_S)], calls


# ---------------------------------------------------------------------------
# T-CERT-260: the start window of a child imports no capture module (rule 7.1)
# ---------------------------------------------------------------------------

class Captured(Exception):
    pass


FRESH = r"""
import json, pickle, sys
import skellycam
before = set(sys.modules)
for path in sys.argv[2:]:
    with open(path, "rb") as blob:
        pickle.load(blob)
import skellycam.core.certify.children
print(json.dumps(sorted(set(sys.modules) - before)))
"""


def _plain(value):
    """True when `value` is plain data (rule 7.1), or an object of `multiprocessing` (a queue or a pipe end)."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return True
    if isinstance(value, (tuple, list)):
        return all(_plain(v) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and _plain(v) for k, v in value.items())
    return type(value).__module__.startswith("multiprocessing.")


def test_t_cert_260_the_start_window_imports_no_capture_module(monkeypatch, tmp_path):
    """T-CERT-260 (rule 7.1): the arguments of each child of rule 1, as the product gives them to `Process`, are plain
    data, the objects of `multiprocessing` and the source factory (None in the product). A fresh interpreter, after
    `import skellycam`, unpickles them (with each object of `multiprocessing` left out: it pickles only while a child
    starts) and imports `children`: each new module is of the standard library, or the package
    `skellycam.core.certify` (a docstring only) and `children`."""
    context = multiprocessing.get_context("spawn")
    captured = {}

    class Process:
        def __init__(self, target=None, args=(), name=None, **kwargs):
            self.target, self.args = target, args

        def start(self):
            captured[self.target.__name__] = self.args
            raise Captured

    monkeypatch.setattr(type(context), "Process", Process)
    device = FakeSourceFactory([good()]).device_infos()[0]
    unit = a_unit(device)
    with pytest.raises(Captured):
        session_host._ChildSession([unit], tmp_path, "quick", False, None)
    with pytest.raises(Captured):
        phase_g._recheck(unit, {"exposure": {"auto": False, "value": -6}}, None, None, phase_g.RECHECK_LIMIT_S)
    config, request = phase_g._config_and_request(device.camera_id, device.index, opencv_block.OPENCV_BASE,
                                                  capture_fourcc="MJPG")
    with pytest.raises(Captured):
        opencv_block._ChildProbe(None, config, request, "rate", "media-foundation")
    assert set(captured) == set(RULE_1), captured
    blobs = []
    for name, args in captured.items():
        assert all(_plain(value) for value in args), (name, [type(v).__name__ for v in args])
        blob = tmp_path / f"{name}.pickle"
        blob.write_bytes(pickle.dumps(tuple(None if type(v).__module__.startswith("multiprocessing.") else v
                                            for v in args)))
        blobs.append(str(blob))
    done = subprocess.run([sys.executable, "-c", FRESH, "x", *blobs], capture_output=True, text=True, timeout=120,
                          cwd=tmp_path)
    assert done.returncode == 0, done.stderr[-3000:]
    new = json.loads(done.stdout.strip().splitlines()[-1])
    assert CHILDREN in new, new
    assert [m for m in new if m.split(".")[0] not in sys.stdlib_module_names
            and m not in ("skellycam.core.certify", CHILDREN)] == [], new


# ---------------------------------------------------------------------------
# T-CERT-261: a cancel sends no signal to a child (rule 6)
# ---------------------------------------------------------------------------

@pytest.mark.certify_slow
def test_t_cert_261_a_cancel_sends_no_signal_to_a_child(monkeypatch, tmp_path):
    """T-CERT-261 (rule 6): a cancelled run with the child seam: no `SIGINT`, `SIGBREAK` or `SIGTERM` goes to a child,
    and no child gets `terminate`; each child ends by its own end or by `kill_tree`."""
    sent = []
    real_kill, real_send = os.kill, psutil.Process.send_signal
    monkeypatch.setattr(os, "kill", lambda pid, sig: sent.append(("os.kill", sig)) or real_kill(pid, sig))
    monkeypatch.setattr(psutil.Process, "send_signal",
                        lambda self, sig: sent.append(("send_signal", sig)) or real_send(self, sig))
    terminated = []
    monkeypatch.setattr(multiprocessing.process.BaseProcess, "terminate", lambda self: terminated.append(self.name))
    cancel = threading.Event()
    factory = FakeSourceFactory([good()], warm_up_frames=20)

    def progress(message):
        if (message.get("step") or {}).get("name") == "group:take:finished":
            cancel.set()

    before = {p.pid for p in psutil.Process().children(recursive=True)}
    report = product(RUN).run("quick", progress, cancel, devices=factory.device_infos(), source_factory=factory,
                              **paths(tmp_path))
    assert "cancelled" in report["evidence"]["reasons"]
    # POSIX: `os.kill(pid, 0)` sends nothing, psutil asks with it whether a process exists (Q1502). Windows: 0 is
    # `signal.CTRL_C_EVENT`, a Ctrl-C to the console, so no signal is allowed there
    allowed = set() if WINDOWS else {0, signal.SIGKILL}
    assert [s for s in sent if s[1] not in allowed] == [], sent
    assert terminated == [], terminated
    deadline = time.monotonic() + 10
    while {p.pid for p in psutil.Process().children(recursive=True)} - before and time.monotonic() < deadline:
        time.sleep(0.2)
    assert not {p.pid for p in psutil.Process().children(recursive=True)} - before


# ---------------------------------------------------------------------------
# The console tests: T-CERT-250, T-CERT-251, T-CERT-254, T-CERT-255, T-CERT-256 (`certify_slow`)
# ---------------------------------------------------------------------------

def _start(folder, case, kind):
    """The flags of `_start_server` of `test_second_ctrl_c.py`."""
    if kind == "ctrl-c":  # its own hidden console, as a terminal window that gets the keyboard Ctrl-C
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = 0
        flags = dict(creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=info)
    elif kind == "ctrl-break":
        flags = dict(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    else:
        flags = dict(start_new_session=True)
    out = open(folder / "script.out", "w")
    try:
        return subprocess.Popen([sys.executable, str(CHILD), str(folder), case], stdout=out,
                                stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"}, **flags)
    finally:
        out.close()


def _interrupt(script, kind):
    """One interrupt to the console or the process group of the script only (as `test_second_ctrl_c.py`)."""
    from skellycam.tests.take_recorder.test_second_ctrl_c import _send
    _send(script, kind)
    return time.time()


def _lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


class Script:
    """The script of a console test, and each process of its tree that the test saw."""

    def __init__(self, folder, case, kind):
        self.folder, self.kind = folder, kind
        self.process = _start(folder, case, kind)
        self.tree = {}

    def remember(self):
        with contextlib.suppress(psutil.Error):
            for process in psutil.Process(self.process.pid).children(recursive=True):
                self.tree.setdefault(process.pid, process)

    def wait_for(self, check, limit_s=90.0, what="the event"):
        deadline = time.monotonic() + limit_s
        while not check():
            self.remember()
            assert self.process.poll() is None or check(), f"the script ended before {what}: {self.output()}"
            assert time.monotonic() < deadline, f"no {what} in {limit_s:g} s: {self.output()}"
            time.sleep(0.02)
        self.remember()

    def step_started(self, name):
        return any(line["step"] == name for line in _lines(self.folder / "steps.jsonl"))

    def end(self, limit_s=90.0):
        deadline = time.monotonic() + limit_s
        while self.process.poll() is None:
            self.remember()
            assert time.monotonic() < deadline, f"the script did not end in {limit_s:g} s: {self.output()}"
            time.sleep(0.05)
        path = self.folder / "report.json"
        assert path.exists(), self.output()
        return json.loads(path.read_text(encoding="utf-8"))

    def left_after(self, limit_s):
        deadline = time.monotonic() + limit_s
        while time.monotonic() < deadline:
            left = [p.pid for p in self.tree.values() if _running(p)]
            if not left:
                return []
            time.sleep(0.1)
        return [p.pid for p in self.tree.values() if _running(p)]

    def output(self):
        path = self.folder / "script.out"
        return path.read_text(errors="replace")[-3000:] if path.exists() else ""

    def close(self):
        for process in [*self.tree.values(), psutil.Process(self.process.pid) if self.process.poll() is None else None]:
            if process is not None:
                with contextlib.suppress(psutil.Error):
                    process.kill()  # a process of the tree of this test only
        if self.process.poll() is None:
            self.process.wait(10)


def _running(process) -> bool:
    """A process of the tree that runs and is not a zombie; a process that ends while the test looks does not run."""
    try:
        return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


class EndedProcess:
    """A process of the tree that ends between `is_running()` and `status()`."""
    pid = 1

    def is_running(self):
        return True

    def status(self):
        raise psutil.NoSuchProcess(self.pid)


def test_the_helper_counts_a_process_that_ends_during_the_look_as_ended():
    """The helper of the console tests: a process that ends while the test looks at it is not left (T-CERT-254 failed
    once with `NoSuchProcess` from `status()`)."""
    script = Script.__new__(Script)
    script.tree = {1: EndedProcess()}
    assert script.left_after(1.0) == []


@contextlib.contextmanager
def a_script(tmp_path, case, kind):
    folder = tmp_path / f"{case}-{kind}"
    folder.mkdir()
    script = Script(folder, case, kind)
    try:
        yield script
    finally:
        script.close()


def _no_crash(report):
    return [c for c in report["checks"] + report["cleanup"] if c.get("reason") in ("crashed", "process-ended")]


def _camera_labels(report):
    return [c["name"].split(":", 1)[0] for c in report["checks"] if c["name"].endswith(":opens")]


@pytest.mark.certify_slow
@pytest.mark.parametrize("kind", KINDS)
def test_t_cert_250_a_console_ctrl_c_in_the_take_gives_cancelled(tmp_path, kind):
    """T-CERT-250 (rules 1, 6, 10 and 12): the script has a handler that sets the cancel; the interrupt comes during
    the quick take. `cancelled`, no `crashed`; the take ends and keeps its rows, and the later checks are `not-run`
    `cancelled`; the session closes its group with the restore (9.3 [U CR29]), so phase G opens no camera and no
    cleanup row and no notice come; no process of the tree is left after the old bound of 9.3 (about 1 s and 5 s for
    each touched camera). T-CERT-408 tests a camera with a step running at the limit of the hold."""
    from skellycam.core.certify import catalog

    with a_script(tmp_path, "take", kind) as script:
        script.wait_for(lambda: script.step_started(catalog.TAKE[-1]), what="the take")
        sent = _interrupt(script.process, kind)
        report = script.end()
        assert script.left_after(1.0 + 5.0 * 2 + 5.0) == [], "a process of the tree is left"
        assert _lines(script.folder / "signals.jsonl"), "the handler of the script got no signal"
    assert "cancelled" in report["evidence"]["reasons"], report["evidence"]
    assert _no_crash(report) == [], _no_crash(report)
    checks = by_name(report)
    for name in catalog.TAKE:
        assert checks[name]["result"] != "not-run", checks[name]  # C 2.4: a check that ended keeps its result
    assert {c["reason"] for c in report["checks"] if c["result"] == "not-run"} == {"cancelled"}
    assert len(_camera_labels(report)) == 2
    assert report["cleanup"] == [] and not report.get("notices"), report["cleanup"]
    closes = [json.loads(path.read_text(encoding="utf-8")) for path in script.folder.glob("close-*.json")]
    assert sorted(c["restored"] for c in closes if c["time"] >= sent) == [True, True], closes  # the close of the group


@pytest.mark.certify_slow
@pytest.mark.parametrize("kind", KINDS)
def test_t_cert_251_an_interrupt_cannot_end_a_phase_g_child(tmp_path, kind):
    """T-CERT-251 (rule 7): the progress callable sets the cancel at the begin of the first check after
    `<label>:opens` of the first camera, after the deadline of the session (the script moves the clock of the caller),
    so the cancel is not held and the stop is `grace` (9.3). The phase G open of that camera blocks until the test sees its flag; the
    test then sends an interrupt. The phase G result of that camera is `restored`: no `camera-wedged` and no
    `camera-not-restored` for it, and its control is back to its "before" value."""
    with a_script(tmp_path, "phase-g", kind) as script:
        flags = lambda: list(script.folder.glob("phase-g-*.flag"))  # noqa: E731
        script.wait_for(lambda: bool(flags()), what="the phase G open")
        camera_id = flags()[0].stem.removeprefix("phase-g-")
        _interrupt(script.process, kind)
        time.sleep(0.5)  # the interrupt reaches the phase G child while it blocks in its open
        (script.folder / "go").write_text("", encoding="utf-8")
        report = script.end()
        assert script.left_after(15.0) == []
    assert "cancelled" in report["evidence"]["reasons"]
    first = _camera_labels(report)[0]
    assert not [c for c in report["cleanup"] if c["name"] == f"release:{first}"], report["cleanup"]
    assert _no_crash(report) == []
    set_back = json.loads((script.folder / f"phase-g-set-{camera_id}.json").read_text(encoding="utf-8"))
    assert set_back == {"exposure": -6, "auto": False}, set_back


@pytest.mark.certify_slow
@pytest.mark.parametrize("second", [False, True], ids=["one", "two"])
@pytest.mark.parametrize("kind", [k for k in KINDS if k != "ctrl-break"])
def test_t_cert_254_a_caller_with_no_handler(tmp_path, kind, second):
    """T-CERT-254 (rule 9.1): the script has no handler. One interrupt during the take; in a second case a second
    interrupt 2 s later. `certify()` raises `KeyboardInterrupt` and writes no report; each fake camera process records
    the restore of its controls at its end. One interrupt: the wait of the grace stop kills each camera process that is
    left at `GRACE_S`, so each restore comes before the raise, and no process is left when the script ended. Two
    interrupts: the second ends that wait, and each camera process restores and ends by itself at its heartbeat limit.
    The bounds follow the states of the script, not the time of the interrupt, so a slow system does not fail them.
    (Ctrl-Break with no handler ends a Python process with no `KeyboardInterrupt`: no case for it.)"""
    from skellycam.core.certify import catalog

    with a_script(tmp_path, "no-handler", kind) as script:
        script.wait_for(lambda: script.step_started(catalog.TAKE[-1]), what="the take")
        sent = _interrupt(script.process, kind)
        if second:
            time.sleep(2.0)
            _interrupt(script.process, kind)
        result = script.end()
        left = script.left_after(60.0 if second else 10.0)  # after the end of the script: only the exit of a process
    assert result.get("raised") == "KeyboardInterrupt", result
    assert not (script.folder / "camera_checks.json").exists()
    closes = {}  # camera_id: each close of the camera after the first interrupt
    for path in script.folder.glob("close-*.json"):
        close = json.loads(path.read_text(encoding="utf-8"))
        if close["time"] >= sent:
            closes.setdefault(path.name.split("-")[1], []).append(close)
    assert len(closes) == 2, closes
    assert all(c["restored"] for items in closes.values() for c in items), closes
    if not second:  # the grace stop waited for each restore
        assert all(c["time"] <= result["time"] for items in closes.values() for c in items), (result, closes)
    assert left == [], "a process of the tree is left"


@pytest.mark.certify_slow
@pytest.mark.parametrize("step", ["detect", "quick-sync"])
@pytest.mark.skipif(not WINDOWS, reason="rule 15.3: `detect` and `system:quick-sync` exist only with Media Foundation")
def test_t_cert_255_the_bounded_children_answer_after_an_interrupt(tmp_path, step):
    """T-CERT-255 (rule 2, rule 15.2), Windows: the fake child of the detection or of the Quick Sync check waits 2 s;
    the interrupt comes during the wait; the script has its handler. The fake child answers and ends; `detect` and
    `system:quick-sync` are `not-run` `cancelled`, not `crashed`."""
    from skellycam.core.certify import catalog

    with a_script(tmp_path, step, "ctrl-c") as script:
        script.wait_for(lambda: (script.folder / f"waiting-{step}.flag").exists(), what="the wait of the fake child")
        _interrupt(script.process, "ctrl-c")
        report = script.end()
        assert script.left_after(15.0) == []
    assert (script.folder / f"answered-{step}.json").exists(), "the fake child did not answer"
    checks = by_name(report)
    for name in ("detect", catalog.QUICK_SYNC) if step == "detect" else (catalog.QUICK_SYNC,):
        assert (checks[name]["result"], checks[name]["reason"]) == ("not-run", "cancelled"), checks[name]
    assert _no_crash(report) == []


@pytest.mark.certify_slow
@pytest.mark.parametrize("kind", KINDS)
def test_t_cert_255_in_child_answers_after_an_interrupt(tmp_path, kind):
    """T-CERT-255 (rule 2), 3 OS: `bounded.in_child` alone with the fake target that waits 2 s, under the interrupt of
    T-CERT-250: `in_child` returns the answer of the fake target."""
    with a_script(tmp_path, "in-child", kind) as script:
        script.wait_for(lambda: (script.folder / "waiting-in-child.flag").exists(), what="the wait of the fake child")
        _interrupt(script.process, kind)
        report = script.end()
        assert script.left_after(15.0) == []
    assert report == {"answer": ["ok", "in-child"]}, report


@pytest.mark.certify_slow
@pytest.mark.skipif(not WINDOWS, reason="rule 11: Linux and macOS have no Ctrl-Break")
def test_t_cert_255_in_child_ignores_a_ctrl_break_with_no_handler(tmp_path):
    """T-CERT-255 (rule 2), Windows: the script has no handler, so the Ctrl-Break ends the script at once with no
    `KeyboardInterrupt`. The child of `in_child` ignores it: it ends its wait after the end of the script, and then it
    ends by itself, because its pipe is closed."""
    with a_script(tmp_path, "in-child-no-handler", "ctrl-break") as script:
        script.wait_for(lambda: (script.folder / "waiting-in-child.flag").exists(), what="the wait of the fake child")
        _interrupt(script.process, "ctrl-break")
        script.process.wait(30)
        assert not (script.folder / "report.json").exists(), script.output()
        deadline = time.monotonic() + 30.0
        while not (script.folder / "slept-in-child.flag").exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert (script.folder / "slept-in-child.flag").exists(), "the Ctrl-Break ended the child of in_child"
        assert script.tree, "the test did not see the child of in_child"
        assert script.left_after(15.0) == []


@pytest.mark.alone  # Q1620: the rate check of the fake OpenCV feed has a limit of 3 % of real time
@pytest.mark.certify_slow
@pytest.mark.parametrize("kind", KINDS)
def test_t_cert_256_an_interrupt_in_the_opencv_probe(tmp_path, kind):
    """T-CERT-256 (rules 1 and 10): `opencv_checks=True` at `full` with the fake factory of the block; the interrupt
    comes during the probe after the fake set its manual exposure. The running row and the later rows of the block
    `not-run` `cancelled`; no `camera-wedged`; the probe child gets the halt, closes its camera (the fake records the
    close in the probe child) and ends, so no cleanup row and no notice come (10.8 [U CR34]); no process is left.
    T-CERT-161 and T-CERT-404 test a probe that does not end in the grace."""
    with a_script(tmp_path, "opencv", kind) as script:
        script.wait_for(lambda: (script.folder / "manual.flag").exists(), what="the manual exposure of the probe")
        _interrupt(script.process, kind)
        report = script.end()
        assert script.left_after(15.0) == []
    block = {c["name"].split(":", 1)[1]: c for c in report["checks"] if c["name"].startswith("cam.opencv.")}
    for name in ("opencv-rate:sweep", "opencv-rate:chosen", "opencv-controls"):  # the running row and the later
        assert (block[name]["result"], block[name]["reason"]) == ("not-run", "cancelled"), block
    assert not [c for c in block.values() if c["result"] == "fail"], block
    assert report["cleanup"] == [] and not report.get("notices"), report["cleanup"]
    closes = [json.loads(path.read_text(encoding="utf-8")) for path in script.folder.glob("close-*.json")]
    assert [c["process"] for c in closes] == ["skellycam certify opencv probe"], closes
    assert _no_crash(report) == []
