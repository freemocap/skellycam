"""The tests of the second review of the certify code (specs/certify.md 8.3, 9.3, 9.5; C 1.6.0 2.4). Fake sources
only; no test opens a camera. A session-child test is used where a kill matters."""

import contextlib
import multiprocessing
import os
import queue
import subprocess
import sys
import threading
import time

import psutil
import pytest

from skellycam.core.certify import processes, session_host
from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.fake_source import FakeSourceFactory
from skellycam.tests.certify.report_rules import assert_valid
from skellycam.tests.certify.test_certify import CATALOG, RUN, by_name, good, labels, paths, product, run_with
from skellycam.tests.certify.test_certify_review import AtOpen, assert_no_new_process, descendants, record


def last_camera_check(label, base=(640, 480, 30.0)):
    catalog = product(CATALOG)
    names = catalog.camera_names(label, base, "quick", catalog.system_backend() != "media-foundation")
    return (names["clock"] or names["take"])[-1]


@pytest.mark.capture_timing
def test_review2_n1_the_live_change_never_reopens_a_wedged_camera(monkeypatch, tmp_path):
    """2.3: a camera whose process ended after `ready` is wedged; the live change of 4.3 does not apply to it, so it
    is opened one time only."""
    with capture_app(monkeypatch, [good(exit_at="frame:110"), good()], workers="process") as app:
        ended, fine = labels(app.factory.device_infos())
        report = run_with(app, tmp_path)
        opens = app.factory.logs[app.factory.camera_ids[0]].opens.value
    assert_valid(report)
    checks = by_name(report)
    assert opens == 1
    # the crash gives one `fail` row (B1): on a check of the ready step, or on the read-back when the settings step
    # finds it; no check of the settings step has a progress message, so no `not-run` row of it stays (3.6.1)
    fails = [c for c in report["checks"] if c["name"].startswith(ended + ":") and c["result"] == "fail"]
    assert [(c["reason"]) for c in fails] == ["crashed"], fails
    assert fails[0]["name"].split(":", 1)[1] in ("native-jpeg:format", "native-jpeg:not-reencoded",
                                                 "native-jpeg:source-equals-ring", "settings-stick:readback"), fails
    assert not [c for c in report["checks"] if c["name"].startswith(ended + ":settings-stick")
                and c["result"] == "not-run"]
    assert checks[f"{ended}:not-reached"]["reason"] == "prior-failure"
    assert {"code": "camera-wedged", "values": {"camera": "Fake camera 0"}} in report["notices"]
    assert checks[f"{fine}:settings-stick:readback"]["result"] == "pass"


def test_the_live_change_does_not_reopen_a_camera_that_died_after_the_scan(monkeypatch, tmp_path):
    """4.3, windows-capture.md 8.3 [Z7F3]: a camera is `ready` at the scan of the live change and dies before its apply
    (the race of N1, made certain: the apply waits until the camera is `dead`). The apply names no retry list, so the
    product does not open the dead camera again: it is opened one time only."""
    import asyncio

    with capture_app(monkeypatch, [good(), good()]) as app:
        dying = app.factory.camera_ids[0]
        apply = app.manager.create_or_update_camera_group

        async def dies_first(configs, *args, **kwargs):
            if any(config.exposure == -8 for config in configs.values()):  # the live change of 4.3
                app.factory.sources[dying].stop_now()
                deadline = time.monotonic() + 30
                while app.state(dying) != "dead":
                    assert time.monotonic() < deadline, "the camera did not die"
                    await asyncio.sleep(0.01)
            return await apply(configs, *args, **kwargs)
        monkeypatch.setattr(app.manager, "create_or_update_camera_group", dies_first)
        report = run_with(app, tmp_path)
        opens = app.factory.logs[dying].opens.value
    assert_valid(report)
    assert opens == 1


def when(condition, then, delay_s=0.0, limit_s=30.0):
    """Start a thread that calls `then` when `condition()` is true (after `delay_s`), or at `limit_s`."""
    def wait():
        deadline = time.monotonic() + limit_s
        while not condition() and time.monotonic() < deadline:
            time.sleep(0.01)
        time.sleep(delay_s)
        then()
    threading.Thread(target=wait, name="certify test: when", daemon=True).start()


def test_review2_n2_a_cancel_in_a_hung_control_call_waits_for_the_hang(tmp_path):
    """8.3, 9.3 [U CR29]: a cancel when a control call hung (the product needs 5 s to declare it): the cancel waits
    for the next check, so the product declares the hang; the camera is never opened again, and it gets
    `camera-wedged` (2.3). T-CERT-408 tests a camera with a step running at the limit of the hold."""
    factory = FakeSourceFactory([good(hang_at="set_controls")], warm_up_frames=20)
    (label,) = labels(factory.device_infos())
    log = factory.logs[factory.camera_ids[0]]
    cancel = threading.Event()

    def progress(message):
        if (message.get("step") or {}).get("name") == f"{label}:settings-stick:readback":
            log.arm_hang()
            when(lambda: log.hang_started_ns.value != 0, cancel.set)  # the cancel comes in the hang of 5 s
    before = descendants()
    report = product(RUN).run("quick", progress, cancel, devices=factory.device_infos(), source_factory=factory,
                              **paths(tmp_path))
    assert_valid(report)
    assert log.hang_started_ns.value != 0, "the control call did not hang"
    assert log.opens.value == 1
    assert [c["reason"] for c in report["cleanup"]] == ["camera-wedged"]
    assert "cancelled" in report["evidence"]["reasons"]
    assert_no_new_process(before)


@pytest.mark.certify_slow
def test_review2_n3_a_cancel_during_the_close_does_not_kill_the_restore(monkeypatch, tmp_path):
    """8.3, 9.3: a cancel that comes while the session closes its group (each close restores a camera) waits for the
    close: the source is closed one time, no camera is opened again, and no row of phase G comes. N6 (9.5), in the
    same run (ADR-J0T5 "Merge review2 N6 into N3"): a certify run writes no log file outside its work folder: the
    camera processes log into `logs` of it."""
    monkeypatch.delenv("SKELLYLOGS_LOG_DIR", raising=False)
    # 2 s: within the join of 3 s of the product. A close that the product must end is a hang (live-at-close `hung`
    # and `camera-wedged`, ADR-0Z6Q item 15), which is not the case of this test.
    factory = FakeSourceFactory([good(close_delay_s=2.0)], warm_up_frames=20)
    (label,) = labels(factory.device_infos())
    log = factory.logs[factory.camera_ids[0]]
    cancel = threading.Event()
    seen = []

    def progress(message):
        step = (message.get("step") or {}).get("name")
        if step == "group:take:finished":
            seen.extend(str(p) for p in (tmp_path / "recordings").glob("skellycam-certify-*/logs/**/*.log"))
        if step == last_camera_check(label):
            # the fake counts the close at its start; 0.2 s: the caller then has the `closing` fact of the session
            when(lambda: log.closes.value >= 1, cancel.set, delay_s=0.2)
    before = descendants()
    report = product(RUN).run("quick", progress, cancel, devices=factory.device_infos(), source_factory=factory,
                              **paths(tmp_path))
    assert_valid(report)
    assert (log.opens.value, log.closes.value) == (1, 1)
    assert report["cleanup"] == []
    assert "cancelled" in report["evidence"]["reasons"]
    assert_no_new_process(before)
    assert seen, "no camera process log in the work folder"


def test_review2_n4_a_crash_of_the_session_child_during_the_open(monkeypatch, tmp_path):
    """8.3: the session child dies while the camera opens: no check blames the camera, the camera is not opened
    again, it gets `camera-not-restored`, and no record row is written. `GRACE_S` 0.5: the stop kills the camera
    process, which no assert needs to end by itself (test_review_9 keeps the real grace)."""
    monkeypatch.setattr(session_host, "GRACE_S", 0.5)
    factory = FakeSourceFactory([good(open_delay_s=4.0)])
    (label,) = labels(factory.device_infos())
    known = {child.pid for child in psutil.Process().children()}  # e.g. the resource tracker of an earlier test
    killed = []

    def kill_session_child():
        # The main process of the session child only (a crash): the new spawn child of this process. Not by
        # `create_time`: on Linux psutil counts it from a boot time in whole seconds, up to 1 s early (CI 45984632727).
        for child in psutil.Process().children():
            try:
                if child.pid not in known and "spawn_main" in " ".join(child.cmdline()):
                    child.kill()
                    killed.append(child.pid)
            except psutil.Error:
                continue
    at_open = AtOpen(factory.logs[factory.camera_ids[0]], label, kill_session_child)
    before = descendants()
    report = product(RUN).run("quick", at_open.progress, devices=factory.device_infos(), source_factory=factory,
                              budget_s=AtOpen.BUDGET_S, **paths(tmp_path))
    at_open.check()  # the kill came after the open began and before its 4 s wait ended
    assert len(killed) == 1, killed  # the crash happened
    assert_valid(report)
    assert by_name(report)[f"{label}:opens"] == {**by_name(report)[f"{label}:opens"], "result": "not-run"}
    assert not [c for c in report["checks"] if c["result"] == "fail"]
    assert factory.logs[factory.camera_ids[0]].opens.value == 1
    assert [c["reason"] for c in report["cleanup"]] == ["camera-not-restored"]
    assert record(tmp_path) == []
    assert_no_new_process(before)


def test_review2_n5_an_abandon_that_comes_late_stores_no_row(monkeypatch, tmp_path):
    """C 1.6.0 2.4: an abandon set after the session ended (at the computed check `<model>:units`) still stops each
    store of a result: no record row."""
    abandon = threading.Event()

    def progress(message):
        if (message.get("step") or {}).get("name", "").endswith(":units"):
            abandon.set()
    with capture_app(monkeypatch, [good()]) as app:
        report = run_with(app, tmp_path, progress=progress, abandon=abandon)
    assert_valid(report)
    assert record(tmp_path) == []
    assert "cancelled" in report["evidence"]["reasons"]


def test_review2_n9_a_lock_error_that_is_not_a_held_lock(tmp_path):
    """9.5: only a held lock gives `cameras-busy`; another error of the lock file gives `raised` with its class name in
    the fact `error` (ADR-9BCA), and the evidence reason `raised`."""
    (tmp_path / product(RUN).LOCK_FILE).mkdir()  # a folder where the lock file must be: the open fails
    factory = FakeSourceFactory([good()])
    report = product(RUN).run("quick", devices=factory.device_infos(), source_factory=factory, **paths(tmp_path))
    assert_valid(report)
    reasons = {c["reason"] for c in report["checks"]}
    assert reasons == {"raised"}, reasons
    assert all(c["facts"]["error"].endswith("Error") for c in report["checks"])
    assert "raised" in report["evidence"]["reasons"]


def test_review2_n9_a_failed_record_write_leaves_no_temporary_file(tmp_path):
    """2.5: a record write that fails removes its `.tmp` file."""
    checks = product("skellycam.core.camera.capture.camera_checks")
    target = tmp_path / "camera_checks.json"
    target.mkdir()
    with pytest.raises(OSError):
        checks.write_record(target, [checks.record_row("feed:0000", "media-foundation", "11 26H2", "lp64", "quick",
                                                         "pass", "2.0.0", "2026-11-21", None, {})])
    assert not (tmp_path / "camera_checks.json.tmp").exists()


def test_review2_n11_the_next_run_deletes_a_left_work_folder(monkeypatch, tmp_path):
    """9.5: a work folder that a dead caller left in the recording folder (marked) goes at the next run; a folder of
    the person stays."""
    left = tmp_path / "recordings" / "skellycam-certify-left"
    left.mkdir(parents=True)
    (left / ".skellycam-certify").write_text("", encoding="utf-8")
    mine = tmp_path / "recordings" / "skellycam-certify-mine"
    mine.mkdir()
    with capture_app(monkeypatch, [good()]) as app:
        run_with(app, tmp_path)
    assert not left.exists() and mine.exists()


# ---------------------------------------------------------------------------
# 9.3: the camera processes that the caller did not see (Q1218, ADR-8V1N, ADR-5PZ6)
# ---------------------------------------------------------------------------

UNSEEN_END_LIMIT_S = 30.0  # POSIX: the open delay of 4 s + the heartbeat limit of 10 s + the close, with margin


def _runs(process):
    """A zombie counts as ended: on POSIX a dead process stays in the table until its parent reaps it."""
    try:
        return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
    except psutil.Error:
        return False


def test_t_cert_218_a_crash_ends_the_camera_processes_that_the_caller_did_not_see(monkeypatch, tmp_path):
    """T-CERT-218, 9.3, 9.5: the crash of N4 with `remember` a no-op. Windows: the stop finds the camera process below
    the dead session child and ends it before `run()` returns. Linux and macOS (ADR-Y49B rule 1): no change; the
    orphan gets a new parent, the camera process can still run at the return and ends at its heartbeat limit. On
    each system the work folder goes, and a child of the test process that starts after the session child (so rule 1
    of the lookup, the parent pid, protects it, not rule 2) is not touched. `GRACE_S` 0.5: on Windows only the
    lookup ends the camera process before the return; it cannot end by itself at its heartbeat limit of 10 s."""
    run = product(RUN)
    monkeypatch.setattr(session_host._ChildSession, "remember", lambda self: None)  # the caller sees no camera process
    monkeypatch.setattr(session_host, "GRACE_S", 0.5)
    factory = FakeSourceFactory([good(open_delay_s=4.0)])
    (label,) = labels(factory.device_infos())
    known = {child.pid for child in psutil.Process().children()}
    kept, killed, others, crashed = [], [], [], []

    def kill_session_child():
        other = multiprocessing.get_context("spawn").Process(target=time.sleep, args=(300,), daemon=True)
        other.start()  # after the session child: its create time passes rule 2
        others.append(other)
        known.add(other.pid)
        for child in psutil.Process().children():
            try:
                if child.pid not in known and "spawn_main" in " ".join(child.cmdline()):
                    kept.extend(child.children(recursive=True))
                    crashed.append(time.monotonic())
                    child.kill()
                    killed.append(child.pid)
            except psutil.Error:
                continue
    try:
        at_open = AtOpen(factory.logs[factory.camera_ids[0]], label, kill_session_child)
        report = run.run("quick", at_open.progress, devices=factory.device_infos(), source_factory=factory,
                         budget_s=AtOpen.BUDGET_S, **paths(tmp_path))
        left = [p.pid for p in kept if _runs(p)]
        folders = list((tmp_path / "recordings").glob("skellycam-certify-*"))
        at_open.check()
        assert len(killed) == 1 and kept, (killed, kept)
        reasons = [c["reason"] for c in report["cleanup"]]
        if sys.platform == "win32":
            # (the kept processes that still run, the cleanup reasons): the code before the lookup gave
            # ([<camera pid>], [..., "not-deleted"])
            assert (left, reasons) == ([], ["camera-not-restored"])
        else:
            assert reasons == ["camera-not-restored"]
            while (left := [p.pid for p in kept if _runs(p)]) and time.monotonic() < crashed[0] + UNSEEN_END_LIMIT_S:
                time.sleep(0.2)
            assert left == [], f"kept processes run {UNSEEN_END_LIMIT_S} s after the crash: {left}"
        assert folders == []
        assert len(others) == 1 and others[0].is_alive()
    finally:
        for process in kept:
            with contextlib.suppress(psutil.Error):
                process.kill()
        for other in others:
            other.kill()
            other.join(5)


class _FakeProcess:
    """A `psutil.Process` of the fake table of T-CERT-219: pid -> (parent, create time, children)."""

    def __init__(self, table, killed, pid):
        if pid not in table:
            raise psutil.NoSuchProcess(pid)
        self.pid, self.table, self.killed = pid, table, killed

    def create_time(self):
        if self.table[self.pid][1] is None:  # the process ended before the lookup read its create time
            raise psutil.NoSuchProcess(self.pid)
        return self.table[self.pid][1]

    def children(self, recursive=False):
        direct = [_FakeProcess(self.table, self.killed, pid) for pid in self.table[self.pid][2]]
        return direct + [g for c in direct for g in c.children(True)] if recursive else direct

    def is_running(self):
        return True

    def kill(self):
        self.killed.append(self.pid)


class _Closed:
    @property
    def pid(self):
        raise ValueError("process object is closed")

    sentinel = pid


class _D:
    pid, sentinel, exitcode = 1000, 5, -9


# 9.3: Windows makes the lookup at each stop; Linux and macOS only while the main process still lives (2.1.1 rule 7)
LOOKUP_AFTER_THE_END = sys.platform == "win32"


def _lookup_session(monkeypatch, process=None, born=500.0, ppid_map=None, waited=True, alive=False):
    """A `_ChildSession` of a session child D (pid 1000, created at T = 500.0) with no spawn, over a fake table.
    `alive`: D still lives after its kill."""
    table = {1000: (1, 500.0, []),
             1001: (1000, 499.0, []),  # an old orphan of a reused pid D
             1004: (1000, None, []),  # ends before the lookup reads its create time; before 1002, so an error of it
             1002: (1000, 500.1, [1005]),  # must not end the lookup. A camera process that the caller did not see
             1005: (1002, 500.2, []),  # and its child
             1003: (7, 501.0, [])}  # another parent
    killed, calls = [], []

    def snapshot():
        calls.append(1)
        return ppid_map() if ppid_map else {pid: row[0] for pid, row in table.items()}
    monkeypatch.setattr(psutil, "_ppid_map", snapshot)
    monkeypatch.setattr(psutil, "Process", lambda pid: _FakeProcess(table, killed, pid))
    monkeypatch.setattr(psutil, "wait_procs", lambda processes, timeout=None: ([], list(processes)))
    session = object.__new__(session_host._ChildSession)
    session.process = process or _D()
    session.tree, session.born, session.waited, session.closed = {}, born, waited, False
    monkeypatch.setattr(session, "alive", lambda: alive)
    return session, table, killed, calls


@pytest.mark.parametrize("alive", [False, True], ids=["ended", "lives"])
def test_t_cert_219_the_lookup_adds_only_the_processes_of_the_session_child(monkeypatch, alive):
    """T-CERT-219, 9.3: only a process with parent D, created after D, and its child are added and killed. Linux and
    macOS, D ended: no lookup, so nothing is added or killed."""
    session, table, killed, calls = _lookup_session(monkeypatch, alive=alive)
    session.stop("kill")
    found = [1002, 1005] if alive or LOOKUP_AFTER_THE_END else []
    assert bool(calls) == bool(found), "the stop made no lookup" if found else "a lookup after the end"
    assert sorted(session.tree) == found
    assert sorted(killed) == ([1000] if alive else []) + found


@pytest.mark.parametrize("case", ["no-create-time", "closed"])
def test_t_cert_219_a_lookup_without_identity_adds_nothing(monkeypatch, case):
    """T-CERT-219, 9.3: with no create time of D, or with a closed handle of D (rule 3), the lookup adds nothing."""
    session, *_ = _lookup_session(monkeypatch, process=_Closed() if case == "closed" else None,
                                  born=None if case == "no-create-time" else 500.0)
    session._find_unseen()
    assert session.tree == {}


@pytest.mark.parametrize("alive", [False, True], ids=["ended", "lives"])
def test_t_cert_219_an_error_of_the_snapshot_does_not_stop_the_stop(monkeypatch, alive):
    """T-CERT-219, 9.3: an `OSError` of the snapshot: the stop completes and the seen process is still killed. Linux and
    macOS, D ended: no snapshot, and the seen process is still killed."""
    def broken():
        raise OSError("snapshot")
    session, table, killed, calls = _lookup_session(monkeypatch, ppid_map=broken, alive=alive)
    table[1010] = (1000, 500.3, [])
    session.tree[1010] = _FakeProcess(table, killed, 1010)
    session.stop("kill")
    assert bool(calls) == (alive or LOOKUP_AFTER_THE_END), calls
    assert killed == ([1000] if alive else []) + [1010]


def test_t_cert_219_a_session_waits_one_time_for_the_main_process(monkeypatch):
    """T-CERT-219, 9.3: three stops of one session make one wait on the sentinel, with the limit EXIT_LIMIT_S."""
    import multiprocessing.connection
    waits = []
    monkeypatch.setattr(multiprocessing.connection, "wait",
                        lambda objects, timeout=None: waits.append((list(objects), timeout)) or [])
    session, *_ = _lookup_session(monkeypatch, waited=False)
    for mode in ("grace", "kill", "kill"):
        session.stop(mode)
    assert waits == [([_D.sentinel], processes.EXIT_LIMIT_S)]


def test_t_cert_219_the_snapshot_of_the_pinned_psutil():
    """T-CERT-219: `psutil._ppid_map()` (private, pinned psutil==7.2.2) gives a dict of pid to parent pid."""
    parents = psutil._ppid_map()
    assert isinstance(parents, dict) and parents[os.getpid()] == os.getppid()


# ---------------------------------------------------------------------------
# T-CERT-392, T-CERT-393: the grace stop of a time-out, and the kill of a whole tree (9.3, C 2.4)
# ---------------------------------------------------------------------------

class _StopSession:
    """A session for `_drive` that records the mode of each stop and ends at the stop."""

    def __init__(self):
        self.events, self.modes = queue.Queue(), []

    def stop(self, mode="kill"):
        self.modes.append(mode)
        self.events.put(("end", None))

    def remember(self):
        pass

    def alive(self):
        return True

    def ack(self, ok):
        pass


class _On:
    def is_set(self):
        return True


@pytest.mark.parametrize(("over", "cause", "stop", "mode"), [
    ("timed-out", None, "timed-out", "grace"), ("over-budget", None, "over-budget", "kill"),
    ("over-budget", "cancel", "cancelled", "grace"), ("over-budget", "abandon", "abandoned", "grace")])
def test_t_cert_392_a_time_out_stops_the_session_with_grace(over, cause, stop, mode):
    """T-CERT-392, 9.3, 9.3.1 rule 10: the end of the time of a full run (`timed-out`) stops the session with `grace`;
    the end of the budget of a quick run kills the tree at once. A cancel or an abandon with a passed deadline is not
    held; it wins over the end of the budget, and its stop is `grace`."""
    run, session = product(RUN), _StopSession()
    stops = run._Stops(_On() if cause == "cancel" else None, _On() if cause == "abandon" else None)
    out = session_host._drive(session, {"cam.x.0:opens": None}, run._Progress(None, "full"), stops,
                              time.monotonic() - 1.0, over)
    assert (out.stop, session.modes) == (stop, [mode])


def test_t_cert_392_the_grace_stop_kills_the_main_process_first(monkeypatch):
    """T-CERT-392, 9.3, over the fake table of T-CERT-219: `stop("grace")` first kills only the main process D. Each
    camera process then sees the dead server, which is its stop request. The stop waits up to GRACE_S for the camera
    processes and kills only the one that did not end in that wait. No real wait."""
    session, _, events, _ = _lookup_session(monkeypatch, alive=True)
    ended = set()

    class Main(_D):
        def kill(self):
            events.append(self.pid)

    def wait_procs(waited, timeout=None):
        events.append(("wait", [p.pid for p in waited], timeout))
        ended.add(1002)  # this camera process ends inside the grace time
        return [], list(waited)
    session.process = Main()
    monkeypatch.setattr(_FakeProcess, "is_running", lambda self: self.pid not in ended)
    monkeypatch.setattr(psutil, "wait_procs", wait_procs)
    session.stop("grace")
    assert events == [1000, ("wait", [1002, 1005], session_host.GRACE_S), 1005, ("wait", [1005], 5)]


GRANDCHILD = ("import subprocess, sys, time\n"
              "grandchild = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
              "print(grandchild.pid, flush=True)\n"
              "time.sleep(60)\n")


def test_t_cert_393_kill_tree_kills_a_child_and_its_child():
    """T-CERT-393, C 2.4, 9.3: `kill_tree` of a child of the test that has a child of its own ends each process of
    that tree. On Windows the `python.exe` of a venv is a launcher that starts the interpreter as its child, so the tree
    is the launcher, the interpreter and the grandchild; elsewhere it is the child and the grandchild. The test holds a
    handle of each process before the kill and checks that the child is a parent of the grandchild, so it kills no
    process that it did not start."""
    with subprocess.Popen([sys.executable, "-c", GRANDCHILD], stdout=subprocess.PIPE, text=True) as child:
        tree = [psutil.Process(child.pid)]
        try:
            grandchild = psutil.Process(int(child.stdout.readline()))
            parents = grandchild.parents()
            pids = [parent.pid for parent in parents]
            assert child.pid in pids, f"the child of the test {child.pid} is not a parent of {grandchild.pid}: {pids}"
            tree = [*parents[:pids.index(child.pid) + 1], grandchild]
            processes.kill_tree(child.pid)
            _, alive = psutil.wait_procs(tree, timeout=10)
            assert grandchild not in alive, f"the grandchild {grandchild.pid} lives after kill_tree"
            assert not alive, f"left after kill_tree: {[p.pid for p in alive]}"
        finally:
            for process in tree:  # psutil checks the create time, so it does not kill a reused pid
                with contextlib.suppress(psutil.NoSuchProcess):
                    process.kill()
