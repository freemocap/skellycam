"""T-CERT-305 to T-CERT-310: the caller of a certify run collects each child that ended (specs/certify.md 2.1.1, Q1500).

On Linux and macOS a child that ended stays in the process table as a zombie until its parent asks for its exit code.
Windows has no zombie: there the tests see only whether the caller asked.

No test here hides the fault. `exitcode`, `is_alive()`, `join()`, `active_children()` and each start of a
`multiprocessing` process collect an ended child, so a test must not call them before its assert. `not_collected`
only looks: the process table, and the plain attribute `returncode` of the `Popen` of `multiprocessing`.

No test opens a real camera.
"""

import contextlib
import multiprocessing
import os
import subprocess
import sys
import threading

import psutil
import pytest

from skellycam.core.certify import processes
from skellycam.tests.capture.fake_source import FakeSourceFactory
from skellycam.tests.certify.test_certify import RUN, good, product
from skellycam.tests.certify.test_certify_ctrl_c import BlockingFactory, a_unit, time_limit  # noqa: F401
from skellycam.tests.certify.test_certify_review2 import _lookup_session

POSIX = os.name == "posix"
BEFORE = {"exposure": {"auto": False, "value": -8}}


def not_collected(processes):
    """The pids of the ended children that the caller did not collect. POSIX: the child is still in the process table.
    Windows: nobody asked for its exit code."""
    table = {child.pid for child in psutil.Process().children()}
    return [p.pid for p in processes if (p.pid in table if POSIX else p._popen.returncode is None)]


def end(processes):
    """The clean-up of a test, after its asserts."""
    for process in processes:
        process.kill()
        process.join(10)


# ---------------------------------------------------------------------------
# T-CERT-305: the phase G child
# ---------------------------------------------------------------------------

class ExitingFactory:
    """A picklable fake factory that ends the child after its `ready`, with no answer."""

    def __call__(self, config):
        os._exit(3)


@pytest.mark.parametrize("case, factory, limit_s, state", [
    ("answer", None, 60.0, "restored"),
    ("no-answer", ExitingFactory(), 60.0, "replug"),
    ("interrupt", None, 60.0, None),
    pytest.param("limit", BlockingFactory(), 20.0, "replug", marks=pytest.mark.certify_slow),
])
def test_t_cert_305_a_phase_g_child_is_collected(monkeypatch, case, factory, limit_s, state):
    """T-CERT-305: `_recheck` with a real child leaves no ended child behind: after an answer, after an end with no
    answer, after a `KeyboardInterrupt` with the end of the child by itself, and after the kill at the limit."""
    run = product(RUN)
    started = []
    real_init, real_message = run._RecheckChild.__init__, run._RecheckChild.message

    def init(self, *args):
        real_init(self, *args)
        started.append(self.process)

    def interrupted(self):
        if real_message(self) == "ready":
            raise KeyboardInterrupt
    monkeypatch.setattr(run._RecheckChild, "__init__", init)
    if case == "interrupt":
        monkeypatch.setattr(run._RecheckChild, "message", interrupted)
    fakes = FakeSourceFactory([good()])
    unit = a_unit(fakes.device_infos()[0])
    try:
        with pytest.raises(KeyboardInterrupt) if case == "interrupt" else contextlib.nullcontext():
            got = run._recheck(unit, BEFORE, factory or fakes, None, limit_s)
        left = not_collected(started)
        assert len(started) == 1 and (case == "interrupt" or got == state), (started, case)
        assert left == [], f"the ended child {left} was not collected"
    finally:
        end(started)


# ---------------------------------------------------------------------------
# T-CERT-306: the session child, when no `finish()` follows the stop (a KeyboardInterrupt)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", ["grace", "kill", "second-interrupt"])
def test_t_cert_306_a_stopped_session_child_is_collected(monkeypatch, tmp_path, case):
    """T-CERT-306: `stop()` alone collects the session child: 9.3.1 rule 9.1 calls no `finish()`. A second
    `KeyboardInterrupt`, in the wait of `GRACE_S`, comes after the collect. Windows: the lookup of 9.3 runs, before
    the collect. POSIX: the child ended, so there is no lookup."""
    run = product(RUN)
    factory = FakeSourceFactory([good()])
    at_lookup = []
    real_lookup = run._ChildSession._find_unseen

    def lookup(session):
        at_lookup.append(session.process._popen.returncode)
        real_lookup(session)

    def interrupted(processes, timeout=None):
        raise KeyboardInterrupt
    session = run._ChildSession([a_unit(factory.device_infos()[0])], tmp_path, "quick", POSIX, factory)
    try:
        with monkeypatch.context() as patch:
            patch.setattr(run._ChildSession, "_find_unseen", lookup)
            if case == "second-interrupt":
                patch.setattr(psutil, "wait_procs", interrupted)
            with pytest.raises(KeyboardInterrupt) if case == "second-interrupt" else contextlib.nullcontext():
                session.stop("kill" if case == "kill" else "grace")
        left = not_collected([session.process])
        assert at_lookup == ([] if POSIX else [None]), f"the exit code at each lookup: {at_lookup}"
        assert left == [], f"the ended session child {left} was not collected"
    finally:
        end([session.process])
        session.finish()


# ---------------------------------------------------------------------------
# T-CERT-307: the collect never blocks
# ---------------------------------------------------------------------------

class FakeProcess:
    """A `multiprocessing.Process` with no process. `codes` are the answers of `exitcode`, the last one for ever. The
    sentinel is a pipe end: it shows the end when its other end is closed."""

    def __init__(self, pid, codes, ended=True):
        self.pid, self.codes, self.answers, self.joins = pid, codes, [], []
        self.sentinel, self.sender = multiprocessing.Pipe(duplex=False)
        if ended:
            self.sender.close()

    @property
    def exitcode(self):
        self.answers.append(self.codes.pop(0) if len(self.codes) > 1 else self.codes[0])
        return self.answers[-1]

    def join(self, timeout=None):
        self.joins.append(timeout)


@pytest.mark.parametrize("case", ["late", "never", "reaped", "alive"])
def test_t_cert_307_the_collect_has_a_limit(monkeypatch, case):
    """T-CERT-307: `close()` of a phase G child. `late`: the sentinel shows the end before the exit code is there: the
    caller asks again until it has the code. `never`: no exit code comes: the caller gives up at `REAP_LIMIT_S`.
    `reaped`: `kill_tree` took the exit code, so the pid is gone: no wait. `alive`: the child did not end: no wait. In
    no case a `join` with another timeout than 0: on POSIX that is a `waitpid` with no limit once the sentinel
    shows the end."""
    run = product(RUN)
    monkeypatch.setattr(processes, "REAP_LIMIT_S", 0.2 if case == "never" else 3600.0)
    gone = subprocess.Popen([sys.executable, "-c", ""])
    gone.wait(60)
    # `close()` kills nothing, so the pid of this process is a safe live pid
    process = FakeProcess(gone.pid if case == "reaped" else os.getpid(), [None, None, -9] if case == "late" else [None],
                          ended=case != "alive")
    child = object.__new__(run._RecheckChild)
    child.receiver, other = multiprocessing.Pipe(duplex=False)
    other.close()
    child.process = process
    call = threading.Thread(target=child.close, name="certify reap test", daemon=True)
    call.start()
    call.join(20)
    assert not call.is_alive(), "the collect did not return"
    assert all(timeout == 0 for timeout in process.joins), process.joins  # None is a wait for ever
    if case == "late":
        assert process.answers[-1:] == [-9], process.answers
    elif case != "alive":
        assert process.answers, "the caller never asked for the exit code"


# ---------------------------------------------------------------------------
# T-CERT-308, T-CERT-309: each later stop, over the fake process table of T-CERT-219 (nothing real is killed)
# ---------------------------------------------------------------------------

def test_t_cert_308_a_later_stop_after_the_collect(monkeypatch):
    """T-CERT-308: the first stop collects the session child (pid 1000). Windows: the caller still holds the handle, so
    the pid stays with the child, and a second stop still finds a camera process that came late. POSIX: the system can
    give pid 1000 to another program with a child of its own. Then no stop makes a lookup after the end, and neither
    `remember()` nor a stop touches that child."""
    process = FakeProcess(1000, [-9])
    session, table, killed, calls = _lookup_session(monkeypatch, process=process, waited=False)
    session.stop("grace")
    assert process.answers, "the first stop did not collect the child"
    if POSIX:
        table[1000] = (1, 900.0, [2000])
        table[2000] = (1000, 901.0, [])
        session.remember()
        session.stop("grace")
        assert (calls, session.tree, killed) == ([], {}, [])
    else:
        assert sorted(killed) == [1002, 1005], "the first stop made no lookup"
        table[1006] = (1000, 503.0, [])
        session.stop("grace")
        assert 1006 in killed, "the second stop made no lookup"


def test_t_cert_309_a_stop_after_a_failed_snapshot(monkeypatch):
    """T-CERT-309: the snapshot of the first stop raises `OSError`, and that stop collects the child. Windows: the next
    stop still finds and kills the camera processes that the caller did not see. POSIX: no stop makes a lookup."""
    parents = {1001: 1000, 1002: 1000, 1005: 1002}

    def snapshot():
        if len(calls) == 1:
            raise OSError("snapshot")
        return parents
    process = FakeProcess(1000, [-9])
    session, _, killed, calls = _lookup_session(monkeypatch, process=process, ppid_map=snapshot, waited=False)
    session.stop("kill")
    assert process.answers and killed == [], (process.answers, killed)
    session.stop("grace")
    assert (len(calls), sorted(killed)) == ((0, []) if POSIX else (2, [1002, 1005]))


# ---------------------------------------------------------------------------
# T-CERT-310: a KeyboardInterrupt before the collect ended
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("where", ["wait", "collect"])
def test_t_cert_310_the_next_stop_collects_after_an_interrupt(monkeypatch, tmp_path, where):
    """T-CERT-310: a `KeyboardInterrupt` in the first wait of a stop for the end of the session child, or while that
    stop asks for the exit code. The next stop (the `finally` of `_run`) collects the child."""
    run = product(RUN)
    factory = FakeSourceFactory([good()])
    real_wait = processes._sentinels
    session = run._ChildSession([a_unit(factory.device_infos()[0])], tmp_path, "quick", POSIX, factory)

    def interrupted_wait(objects, timeout):
        got = real_wait(objects, timeout)
        if timeout == processes.EXIT_LIMIT_S:  # not the questions of `alive()`
            assert got, "the killed child did not end"
            raise KeyboardInterrupt
        return got

    def interrupted_question(*args, **kwargs):
        raise KeyboardInterrupt
    try:
        with monkeypatch.context() as patch:
            if where == "wait":
                patch.setattr(processes, "_sentinels", interrupted_wait)
            else:  # `exitcode` asks `poll` of the `Popen`
                patch.setattr(session.process._popen, "poll", interrupted_question)
            with pytest.raises(KeyboardInterrupt):
                session.stop("grace")
        assert not_collected([session.process]), "the interrupt came after the collect"
        session.stop("grace")
        left = not_collected([session.process])
        assert left == [], f"the ended session child {left} was not collected"
    finally:
        end([session.process])
        session.finish()
