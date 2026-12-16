"""The tests of the review fixes of the certify code and of format 1.6.0 (specs/certify.md 2.1, 2.3, 2.5, 8.3, 9.3,
9.5; contract `report-format.md` 1.6.0 2.4). Fake sources only; no test opens a camera.

The session-child tests use the real kill: a thread session cannot be killed, so it hides what a kill leaves.
"""

import json
import multiprocessing
import queue
import sys
import threading
import time
import traceback
from pathlib import Path

import psutil
import pytest

from skellycam.core.certify import processes, session_host
from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.fake_source import FakeSourceFactory
from skellycam.tests.certify.report_rules import camera_items, assert_valid, assert_valid_report, problems
from skellycam.tests.certify.test_certify import (
    CATALOG, IDENTITY, RUN, SOURCE_FACTS, by_name, good, group_checks, labels, paths, product, run_with, unit)


def descendants():
    return {p.pid for p in psutil.Process().children(recursive=True)}


def assert_no_new_process(before, wait_s=3.0):
    deadline = time.monotonic() + wait_s
    while (left := descendants() - before) and time.monotonic() < deadline:
        time.sleep(0.2)
    assert not left, left


def record(tmp_path):
    path = tmp_path / "camera_checks.json"
    return json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []


class AtOpen:
    """A stop in the middle of the open of a fake with `open_delay_s`, made by an event, not by a timer (ADR-V9YH): a
    loaded machine starts the camera process late. `progress` starts a thread at `<label>:modes:granted`; the thread
    runs `action` when the fake open has begun (its shared count `opens` is 1 or more). Give the run `budget_s=
    BUDGET_S`, so that the quick budget of 30 s does not end it before the open. Call `check()` after the run."""

    BUDGET_S = 120.0

    def __init__(self, log, label, action):
        self.log, self.label, self.action = log, label, action
        self.ended, self.during = threading.Event(), []
        self.thread = threading.Thread(target=self._wait, daemon=True)

    def _wait(self):
        while self.log.opens.value < 1:
            if self.ended.wait(0.01):  # the run returned: the open never began
                return
        self.action()
        self.during.append(self.log.first_read_sample_ns.value == 0)  # 0: the open had not passed its wait

    def progress(self, message):
        if (message.get("step") or {}).get("name", "").startswith(f"{self.label}:modes:granted") \
                and not self.thread.ident:
            self.thread.start()

    def check(self):
        self.ended.set()
        assert self.thread.ident, f"no progress message of {self.label}:modes:granted"
        self.thread.join()
        assert self.log.opens.value >= 1, "the open of the camera did not begin before the run ended: no stop came"
        assert self.during == [True], "the stop came after the open"


# ---------------------------------------------------------------------------
# Finding 4: the record is keyed by model
# ---------------------------------------------------------------------------

def test_review_4_two_models_with_one_name_write_their_own_rows(monkeypatch, tmp_path):
    """2.5: each model gets the row of its own summary item, also when two models have one cleaned name."""
    scripts = [good(name="USB Video Device", rate=25.0), good(name="USB Video Device")]
    with capture_app(monkeypatch, scripts) as app:
        report = run_with(app, tmp_path)
    assert [(i["device"], i["result"]) for i in camera_items(report)] == [("feed:0000", "fail"), ("feed:0001", "pass")]
    assert sorted((r["device"], r["item"]) for r in record(tmp_path)) == [("feed:0000", "fail"), ("feed:0001", "pass")]


# ---------------------------------------------------------------------------
# Finding 1: a wedge after the open
# ---------------------------------------------------------------------------

@pytest.mark.capture_timing
def test_review_1_a_hang_after_the_open_gives_camera_wedged(monkeypatch, tmp_path):
    """2.3, 8.3: a camera that hangs at the live change: the running check `fail` `hung`, the later checks
    `not-run` `prior-failure`, `gate:no-hang` `fail`, the cleanup row and the notice `camera-wedged`."""
    with capture_app(monkeypatch, [good(hang_at="set_controls"), good()], workers="process", warm_up_frames=20) as app:
        hung, fine = labels(app.factory.device_infos())
        log = app.factory.logs[app.factory.camera_ids[0]]

        def progress(message):
            if (message.get("step") or {}).get("name") == f"{hung}:settings-stick:readback":
                log.arm_hang()
        report = run_with(app, tmp_path, level="full", progress=progress)
        opens = log.opens.value
    assert_valid(report)
    checks = by_name(report)
    assert (checks[f"{hung}:settings-stick:readback"]["result"], checks[f"{hung}:settings-stick:readback"]["reason"]) \
        == ("fail", "hung")
    # the settings step named `holds` and `image-effect`: each keeps its own row; the take rows are not reached
    for name in ("settings-stick:holds", "settings-stick:image-effect", "not-reached"):
        check = checks[f"{hung}:{name}"]
        assert (check["result"], check["reason"]) == ("not-run", "prior-failure"), check
    names = [c["name"].split(":", 1)[1] for c in report["checks"] if c["name"].startswith(hung + ":")]
    assert names[names.index("settings-stick:readback"):] == [
        "settings-stick:readback", "settings-stick:holds", "settings-stick:image-effect", "not-reached"], names
    assert checks[f"{hung.rsplit('.', 1)[0]}:gate:no-hang"]["result"] == "fail"
    assert {"name": f"release:{hung}", "result": "fail", "reason": "camera-wedged", "module": "Fake camera 0"} \
        in report["cleanup"]
    assert {"code": "camera-wedged", "values": {"camera": "Fake camera 0"}} in report["notices"]
    assert opens == 1
    assert checks[f"{fine}:records:rows-complete"]["result"] == "pass"


# ---------------------------------------------------------------------------
# Findings 2 and 5: a stop during the open
# ---------------------------------------------------------------------------

def test_review_2_and_5_a_cancel_during_the_open_in_a_session_child(tmp_path):
    """T-CERT-409, 2.5 [U CR33], 8.3, 9.3 [U CR29]: a full run, and a cancel while the camera is in the middle of its
    open. The cancel waits for the next check, so the open ends and `opens` gets its result. The session closes the
    camera itself: phase G opens no camera, and no cleanup row and no notice come. The run writes the row of the model
    by the rule of 2.5, and that row is no local pass. Review2 N4 tests a camera in the middle of its open at a stop
    that is not clean (a crash): it is never opened again and gets `camera-not-restored`."""
    cancel = threading.Event()
    factory = FakeSourceFactory([good(open_delay_s=1.0)])
    (label,) = labels(factory.device_infos())
    at_open = AtOpen(factory.logs[factory.camera_ids[0]], label, cancel.set)
    before = descendants()
    report = product(RUN).run("full", at_open.progress, cancel, devices=factory.device_infos(),
                              source_factory=factory, **paths(tmp_path))
    at_open.check()
    assert_valid_report(report)
    assert by_name(report)[f"{label}:opens"]["result"] == "pass"
    assert "cancelled" in report["evidence"]["reasons"]
    assert factory.logs[factory.camera_ids[0]].opens.value == 1
    assert report["cleanup"] == [] and not report.get("notices")
    (row,) = record(tmp_path)
    checks_module = product("skellycam.core.camera.capture.camera_checks")
    assert row["level"] == "full"
    assert not checks_module.local_pass([row], row["device"], row["backend"], row["os_key"], row["abi"],
                                        product=row.get("product"))
    assert_no_new_process(before)


def test_review_5_and_6_the_end_of_the_budget_during_the_open(tmp_path):
    """4.1, 8.3, 9.3: the budget ends while the camera opens: `over-budget`, no second open, `camera-not-restored`,
    and the call returns within its bound (budget, phase G with no open, the exit wait)."""
    factory = FakeSourceFactory([good(open_delay_s=30.0)])
    (label,) = labels(factory.device_infos())
    before = descendants()
    t0 = time.monotonic()
    report = product(RUN).run("quick", devices=factory.device_infos(), source_factory=factory, budget_s=8.0,
                              **paths(tmp_path))
    elapsed = time.monotonic() - t0
    assert_valid(report)
    assert by_name(report)[f"{label}:opens"]["reason"] == "over-budget"
    assert factory.logs[factory.camera_ids[0]].opens.value == 1
    assert [c["reason"] for c in report["cleanup"]] == ["camera-not-restored"]
    assert elapsed < 8.0 + processes.EXIT_LIMIT_S + 3.0, elapsed
    assert_no_new_process(before)


@pytest.mark.parametrize("script, flagged", [
    (dict(rate=25.0), False), (dict(stop_after_frame=100), True),
    # finding 9 [Z7F3]: a later dict of the camera holds another `fail_code`; the status code `stalled` decides
    (dict(stop_after_frame=100, diagnostics={**SOURCE_FACTS, "fail_code": "stream-error"}), True)])
def test_review_2_a_failed_camera_that_was_set_is_flagged_only_when_the_product_does_not_restore_it(
        monkeypatch, tmp_path, script, flagged):
    """8.3, unix-capture.md 4.7 [Z7F3]: the product restores a camera whose loop failed for a reason that is not a
    wedge (a failed rate check, `rate-low`), so that camera gets no cleanup row. It does not restore a camera that
    stalled (`stalled`, no frame for 2 s) after its controls were set: that camera gets `camera-not-restored`."""
    with capture_app(monkeypatch, [good(**script), good()]) as app:
        failed, _ = labels(app.factory.device_infos())
        report = run_with(app, tmp_path)
    assert_valid(report)
    assert report["cleanup"] == ([{"name": f"release:{failed}", "result": "fail", "reason": "camera-not-restored",
                                   "module": "Fake camera 0"}] if flagged else [])


# ---------------------------------------------------------------------------
# Finding 3: the session child does not outlive its caller
# ---------------------------------------------------------------------------

def _caller_that_dies(factory, folder, pids_path):
    """A caller process that dies (os._exit) in the middle of a run."""
    import os
    from skellycam.core.certify import run
    (label,) = [lab for lab, _, _ in product(IDENTITY).camera_units(factory.device_infos(),
                                                                     product(IDENTITY).system_backend(), ())]

    def progress(message):
        if (message.get("step") or {}).get("name") == f"{label}:native-jpeg:format":
            kids = [dict(pid=p.pid, created=p.create_time()) for p in psutil.Process().children(recursive=True)]
            Path(pids_path).write_text(json.dumps(kids), encoding="utf-8")
            os._exit(1)
    folder = Path(folder)
    run.run("quick", progress, devices=factory.device_infos(), source_factory=factory,
            recording_folder=folder / "recordings", checks_path=folder / "camera_checks.json",
            evidence_path=folder / "camera_evidence.json", os_key="11 26H2", abi="lp64")


@pytest.mark.certify_slow
def test_review_3_the_session_child_ends_when_its_caller_dies(tmp_path):
    """2.1: when the caller dies, the session child closes the camera group (the close restores each camera) and
    ends, with its camera processes, within the limit."""
    factory = FakeSourceFactory([good()], warm_up_frames=20)
    pids_path = tmp_path / "pids.json"
    caller = multiprocessing.get_context("spawn").Process(target=_caller_that_dies,
                                                          args=(factory, str(tmp_path), str(pids_path)))
    caller.start()
    caller.join(120)
    kids = json.loads(pids_path.read_text(encoding="utf-8"))
    assert kids, "the caller recorded no child"
    left = []
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            left = [k for k in kids if psutil.pid_exists(k["pid"]) and _same(k)]
            if not left:
                break
            time.sleep(0.5)
        assert not left, f"the session tree outlived its caller: {left}"
        assert factory.logs[factory.camera_ids[0]].closes.value >= 1
    finally:
        for k in left:  # only the processes of this run (same pid and create time)
            try:
                psutil.Process(k["pid"]).kill()
            except psutil.NoSuchProcess:
                pass


def _same(kid):
    """The process of `kid` is still alive: the same pid and a create time within 1.5 s (one tick of the boot time of
    Linux, Q932). shortcut: a clock step over 1.5 s between the two reads still hides the process; psutil 7.2.2 has
    no public monotonic create time (only the private `_proc.create_time(monotonic=True)`), use it when one comes."""
    try:
        return abs(psutil.Process(kid["pid"]).create_time() - kid["created"]) < 1.5
    except psutil.NoSuchProcess:
        return False


def test_same_finds_a_live_process_across_a_tick_of_the_boot_time():
    """Q932: on Linux `create_time()` adds the boot time of `/proc/stat`, in whole seconds, read again at each call;
    a tick of it between the two reads moves the value by 1 s. `_same` must still find the live process (else a
    leak hides), and must not take another process of that pid (created at another time) or a pid that is gone."""
    me = psutil.Process()
    created = me.create_time()
    assert _same(dict(pid=me.pid, created=created))
    assert _same(dict(pid=me.pid, created=created - 1.0)) and _same(dict(pid=me.pid, created=created + 1.0))
    assert not _same(dict(pid=me.pid, created=created + 2.0))
    assert not _same(dict(pid=me.pid, created=created - 60.0))
    child = multiprocessing.get_context("spawn").Process(target=time.sleep, args=(0,))
    child.start()
    child.join(30)
    assert not _same(dict(pid=child.pid, created=created))


# ---------------------------------------------------------------------------
# Finding 9: a time-out ends the main process of the session child, and the cameras restore
# ---------------------------------------------------------------------------

class JumpingClock:
    """`time` for the caller modules (`patch_clock`): `monotonic` is the real clock plus `offset`, so a test can end
    the session limit at an event, with the real compare of the limit."""

    def __init__(self):
        self.offset = 0.0

    def __getattr__(self, name):
        return getattr(time, name)

    def monotonic(self):
        return time.monotonic() + self.offset


CLOCK_MODULES = tuple(f"skellycam.core.certify.{name}" for name in (  # the caller modules that import `time`
    "run", "processes", "phase_g", "opencv_block", "session_host"))


def patch_clock(monkeypatch, clock):
    """Give `clock` as `time` to each caller module of a run (before the split, the one `time` of run.py)."""
    for name in CLOCK_MODULES:
        monkeypatch.setattr(product(name), "time", clock)


@pytest.mark.certify_slow
def test_review_9_a_time_out_lets_the_camera_processes_restore(monkeypatch, tmp_path):
    """9.3: at a time-out, the caller ends the main process of the session child only; each camera process sees
    the dead server, closes its source (with the restore) and ends; then the rest of the tree is killed. The time-out
    comes at an event, not at a fixed time: at the first step after the result of `<label>:opens`, the clock of the
    caller jumps past the session limit, so the limit ends while a step of the open camera runs."""
    run, clock, limit_s = product(RUN), JumpingClock(), 600.0
    patch_clock(monkeypatch, clock)
    factory = FakeSourceFactory([good()], warm_up_frames=20)
    (label,) = labels(factory.device_infos())

    def progress(message):
        opened = any(c["name"] == f"{label}:opens" and c["result"] is not None for c in message["checks"])
        if opened and message.get("step") and not clock.offset:
            clock.offset = limit_s
    before = descendants()
    report = run.run("full", progress, devices=factory.device_infos(), source_factory=factory, budget_s=limit_s,
                     **paths(tmp_path))
    assert clock.offset, "the open did not end"
    assert_valid(report)
    assert any(c["reason"] == "timed-out" for c in report["checks"]), "no time-out stop"
    timed_out = [c for c in report["checks"] if c["reason"] == "timed-out" and c["result"] == "fail"]
    assert len(timed_out) <= 1
    assert by_name(report)[f"{label}:opens"]["result"] == "pass"
    assert factory.logs[factory.camera_ids[0]].closes.value >= 1, "the camera process did not close its source"
    assert record(tmp_path) == []
    assert_no_new_process(before)


# ---------------------------------------------------------------------------
# Finding 7: a cancel keeps each check that had ended
# ---------------------------------------------------------------------------

class FakeSession:
    def __init__(self, events):
        self.events, self.acked, self.stopped = queue.Queue(), [], None
        for event in events:
            self.events.put(event)

    def ack(self, ok):
        self.acked.append(ok)

    def stop(self, mode="kill"):
        self.stopped = mode

    def alive(self):
        return self.stopped is None

    def remember(self):
        pass


def test_review_7_a_cancel_keeps_the_checks_that_had_ended():
    """C 2.4: a `done` that was in the queue when the cancel came keeps its result; a check that starts later
    does not start. 9.3 [U CR29]: the cancel is held, so the caller stops nothing, and the session ends by itself."""
    run = product(RUN)
    rows = {"a": None, "b": None}
    session = FakeSession([("begin", "a"), ("done", {"name": "a", "result": "pass", "reason": None}),
                           ("begin", "b"), ("end", None)])

    class Cancel:
        def is_set(self):
            return bool(session.acked)  # set right after the caller let `a` start
    stops = run._Stops(Cancel(), None)
    result = session_host._drive(session, rows, run._Progress(None, "quick"), stops, time.monotonic() + 60,
                                 "over-budget")
    assert result.stop == "cancelled"
    assert rows["a"] == {"name": "a", "result": "pass", "reason": None}
    assert rows["b"] is None and session.acked == [True, False]  # `b` is refused: it never starts
    assert session.stopped is None


# ---------------------------------------------------------------------------
# Finding 8: a crash or a refused apply during the one group open
# ---------------------------------------------------------------------------

def test_review_8_a_crash_in_the_group_open_blames_no_camera(monkeypatch, tmp_path):
    """A crash of the session in the one apply: each open check is `not-run` with the cause; no `fail`; no record."""
    with capture_app(monkeypatch, [good(), good()]) as app:
        async def crash(configs):
            raise KeyboardInterrupt  # a fault that the session does not catch
        monkeypatch.setattr(app.manager, "create_or_update_camera_group", crash)
        report = run_with(app, tmp_path)
    assert_valid(report)
    assert not [c for c in report["checks"] if c["result"] == "fail"]
    first, _ = labels(app.factory.device_infos())
    opens = by_name(report)[f"{first}:opens"]
    assert (opens["reason"], opens["facts"]["error"]) == ("raised", "KeyboardInterrupt"), opens
    assert record(tmp_path) == []


def test_review_8_a_refused_apply_blames_no_camera(monkeypatch, tmp_path):
    """A refused apply: each `opens` is `not-run` with the class name of the refusal; no `fail`; no record row."""
    from skellycam.core.camera_group.camera_group import RequestRefused
    with capture_app(monkeypatch, [good(), good()]) as app:
        async def refuse(configs):
            raise RequestRefused(422, "test")
        monkeypatch.setattr(app.manager, "create_or_update_camera_group", refuse)
        report = run_with(app, tmp_path)
    assert_valid(report)
    assert not [c for c in report["checks"] if c["result"] == "fail"]
    first, _ = labels(app.factory.device_infos())
    opens = by_name(report)[f"{first}:opens"]
    assert (opens["reason"], opens["facts"]["error"]) == ("raised", "RequestRefused"), opens  # ADR-9BCA
    assert record(tmp_path) == []


# ---------------------------------------------------------------------------
# Finding 10: one run at a time; a failed record write
# ---------------------------------------------------------------------------

def test_review_10_a_second_run_is_refused(tmp_path):
    """9.5: a run holds a lock in the base folder; a second run is refused with `cameras-busy` and makes no work
    folder."""
    from skellycam.core.take_recorder import folder_files
    lock = tmp_path / product(RUN).LOCK_FILE
    lock.touch()
    factory = FakeSourceFactory([good()])
    (tmp_path / "recordings").mkdir()
    with folder_files.take_lock(lock, 1.0):
        report = product(RUN).run("quick", devices=factory.device_infos(), source_factory=factory,
                                  **paths(tmp_path))
    assert_valid(report)
    assert all(c["reason"] == "cameras-busy" for c in report["checks"])
    assert "cameras-busy" in report["evidence"]["reasons"]
    assert not list((tmp_path / "recordings").iterdir())
    assert not factory.sources


def test_review_10_a_failed_record_write_gives_a_cleanup_row(monkeypatch, tmp_path):
    """C 2.2, C 2.5: a record file that cannot be written gives the cleanup row `write-record`; the report returns."""
    target = tmp_path / "camera_checks.json"
    target.mkdir()  # a folder where the file must go: the replace fails
    with capture_app(monkeypatch, [good()]) as app:
        report = run_with(app, tmp_path)
    assert_valid(report)
    rows = [c for c in report["cleanup"] if c["name"] == "write-record"]
    assert len(rows) == 1 and rows[0]["result"] == "fail" and rows[0]["reason"] == "raised"  # ADR-9BCA
    assert rows[0]["facts"]["error"].endswith("Error"), rows


# ---------------------------------------------------------------------------
# Finding 6: the detection is inside the budget
# ---------------------------------------------------------------------------

def _hold_watch(wake, ended, stacks):
    """The time and the stack of each live thread at `wake`, while the run is still held. One `time.sleep` until
    `wake`: the watch takes the GIL no time before it, so it cannot wake a held run inside the bound. It shares no lock
    with the product. It reads the clock before `ended`: a watch that a GIL hold made late still dumps, and its time
    shows how late it was. All frames are extracted first, then formatted."""
    time.sleep(max(0.0, wake - time.monotonic()))
    at = time.monotonic()
    if ended and ended[0] < wake:
        return
    summaries = {ident: traceback.StackSummary.extract(traceback.walk_stack(frame), limit=8, lookup_lines=False)
                 for ident, frame in sys._current_frames().items()}
    threads = {t.ident: t for t in threading.enumerate()}
    stacks.append(at)
    for ident, summary in summaries.items():
        t = threads.get(ident)
        stacks.append(f"--- {t.name if t else '?'} (daemon {t.daemon if t else '?'}):\n"
                      + "".join(reversed(summary.format())))


@pytest.mark.alone  # Q1584: a bound of 1.5 s of real time
def test_review_6_the_detection_is_inside_the_budget(monkeypatch):
    """4.1: a detection that does not end before the end of the budget is `not-run` `over-budget` at that time.

    Q1175 (ADR-3CRK): the test stays strict, with the bound 1.5 s and no marker. Its captured output, which pytest
    shows on a failure, is a timeline: the threads at the start, the start and end of the fake detection, each step of
    the wait loop (each call of `cause`), and the stack of each live thread at 1.51 s after a start mark just before
    `t0`, while the run is still held. A run that passes takes about 1 s more: the test joins the watch."""
    run = product(RUN)
    detect_module = product("skellycam.core.camera.capture.media_foundation.detect")
    marks = {}

    def fake(**kwargs):
        marks["detection start"] = time.monotonic()
        time.sleep(5)
        marks["detection end"] = time.monotonic()
        return []
    monkeypatch.setattr(detect_module, "detect_media_foundation_cameras", fake)
    stops, steps = run._Stops(None, None), []
    cause = stops.cause
    stops.cause = lambda: steps.append(time.monotonic()) or cause()
    at_start = [f"{t.name} (daemon {t.daemon})" for t in threading.enumerate()]
    ended, stacks = [], []
    mark = time.monotonic()
    # 10 ms past mark + 1.5 s, so that the wake is after t0 + 1.5 s while the start of the watch takes under 10 ms.
    watch = threading.Thread(target=_hold_watch, args=(mark + 1.51, ended, stacks), name="review 6 watch", daemon=True)
    watch.start()
    try:
        t0 = time.monotonic()
        detect_row, devices = run._detect("media-foundation", stops, t0 + 0.5, "over-budget")
        assert time.monotonic() - t0 < 1.5
        assert (detect_row["result"], detect_row["reason"]) == ("not-run", "over-budget") and devices == []
    finally:
        ended.append(time.monotonic())
        watch.join()
        base = locals().get("t0", mark)
        rel = lambda at: f"{at:.6f} (+{at - base:.3f} s)"  # noqa: E731
        print("review 6 timeline, time.monotonic() s, + from t0; threads at the start:", ", ".join(at_start))
        print("t0", rel(base), f"(start mark {1e6 * (base - mark):.0f} us before t0)")
        for name in ("detection start", "detection end"):
            print(name, rel(marks[name]) if name in marks else "not yet")
        print("wait loop steps (calls of cause):", ", ".join(f"+{at - base:.3f}" for at in steps))
        print("test end", rel(ended[0]))
        print("watch:", rel(stacks[0]) if stacks else "no dump: the test ended before the watch woke", *stacks[1:],
              sep="\n")


# ---------------------------------------------------------------------------
# Findings 12 and 13
# ---------------------------------------------------------------------------

def test_review_12_gaps_are_explained_by_the_replaced_frames_of_the_wide_window():
    """4.5: each gap needs a replaced frame; the window of the replaced count is wider than the rows of the take."""
    explained = product(CATALOG).gaps_explained
    assert explained(0, 0) and explained(2, 3) and explained(3, 3)
    assert not explained(3, 2)


def test_review_13_only_the_base_mode_counts_for_the_item_and_the_gate():
    """3.4, 11.3: a mode check above `<base>` changes neither the item nor `gate:mode`."""
    catalog = product(CATALOG)
    label = "cam.x.0001-0002.0"
    rows = unit(label)
    rows[f"{label}:modes:granted:1280x720@60"] = {"name": f"{label}:modes:granted:1280x720@60", "result": "fail",
                                                  "reason": "mode-not-granted"}
    assert catalog.item_result([rows]) == "pass"
    gate = {r["name"]: r for r in catalog.gate_rows("cam.x.0001-0002", [rows], "Fake")}
    assert gate["cam.x.0001-0002:gate:mode"]["result"] == "pass"


# ---------------------------------------------------------------------------
# Format 1.6.0: abandon, the schema, and the validator
# ---------------------------------------------------------------------------

def test_format_1_6_0_abandon(monkeypatch, tmp_path):
    """C 1.6.0 2.4: `abandon` stops the run as a cancel does, the record gets no row, and a report still returns;
    with `cancel` also set, the abandon rules apply; `certify_plan` does not take `abandon`."""
    import inspect

    import skellycam
    assert inspect.signature(skellycam.certify).parameters["abandon"].kind is inspect.Parameter.KEYWORD_ONLY
    assert "abandon" not in inspect.signature(skellycam.certify_plan).parameters
    abandon, cancel = threading.Event(), threading.Event()

    def progress(message):
        if (message.get("step") or {}).get("name") == "group:take:finished":
            abandon.set()
            cancel.set()
    with capture_app(monkeypatch, [good()]) as app:
        report = run_with(app, tmp_path, progress=progress, cancel=cancel, abandon=abandon)
    assert_valid(report)
    assert report["schema"] == "skellycertify.report/1.13.0-alpha.3"
    assert by_name(report)["group:take:finished"]["reason"] == "cancelled"
    assert "cancelled" in report["evidence"]["reasons"]
    assert record(tmp_path) == []


def base_report():
    return {"schema": "skellycertify.report/1.13.0-alpha.3",
            "package": {"name": "skellycam", "version": "2.0.0", "commit": None, "tree_modified": None},
            "kind": "quick", "created_utc": "2026-11-21T00:00:00Z", "host": {"os": None, "cpu": None},
            "checks": [{"name": "detect", "result": "pass", "reason": None}],
            "evidence": {"valid": False, "reasons": ["no-commit", "modified-tree"]}}


def test_the_validator_rules_of_the_review_and_of_1_6_0():
    """The validator refuses each form that the review and formats 1.6.0 and 1.7.0 name (3.6.1: the schema
    `skellycertify.report/1.7.0`; the name of a test media file is exempt from rule 7 only there)."""
    assert problems(base_report()) == []
    cases = {
        "no-commit missing": dict(evidence={"valid": False, "reasons": ["modified-tree"]}),
        "a cleanup row that passes": dict(cleanup=[{"name": "x", "result": "pass", "reason": None}]),
        "a camera device of another form": dict(summary=[{"group": "camera", "name": "C", "device": "feed",
                                                          "result": "pass"}]),
        "a gate that is not a roll-up": dict(
            checks=[{"name": "detect", "result": "fail", "reason": "timed-out"}],
            summary=[{"group": "camera", "name": "C", "device": "feed:0000", "result": "pass", "gate": "detect"}]),
        "not-installed on a camera": dict(summary=[{"group": "camera", "name": "C", "device": "feed:0000",
                                                    "result": "skipped", "reason": "not-installed"}]),
        "a bad test_media item": dict(test_media=[{"name": "x", "sha256": "abc", "bytes": -1, "source": "web"}]),
        "a bad shared_memory_bytes": dict(host={"gpus": [{"name": "G", "id": "10de:2484",
                                                          "shared_memory_bytes": -5}]}),
        "the schema of format 1.6.0": dict(schema="skellycertify.report/1.6.0"),
        "the schema of format 1.7.0": dict(schema="skellycertify.report/1.7.0"),
        "a tree_check of another word": dict(package={**base_report()["package"], "tree_check": "pip"}),
        "a tree_rule that is not a sha256": dict(package={**base_report()["package"], "tree_rule": "2.3"}),
        "a false of the build file with no tree-not-checked": dict(
            package={**base_report()["package"], "commit": "a" * 40, "tree_modified": False,
                     "tree_check": "build-file"}, evidence={"valid": True, "reasons": []}),
        "a media name outside test_media": dict(
            test_media=[{"name": "quick_frames.mp4", "sha256": "a" * 64, "bytes": 10, "source": "bundled"}],
            checks=[{"name": "detect", "result": "pass", "reason": None, "numbers": {"file": "quick_frames.mp4"}}]),
    }
    for what, change in cases.items():
        assert problems({**base_report(), **change}), what
    good_cases = [dict(summary=[{"group": "component", "name": "Blender", "device": None, "result": "skipped",
                                 "reason": "not-installed"}]),
                  dict(test_media=[{"name": "quick_frames.zip", "sha256": "a" * 64, "bytes": 10,
                                    "source": "bundled"}]),
                  dict(test_media=[{"name": "quick_frames.mp4", "sha256": "a" * 64, "bytes": 10,
                                    "source": "bundled"}]),
                  dict(package={**base_report()["package"], "commit": "a" * 40, "tree_modified": False,
                                "tree_check": "git", "tree_rule": "b" * 64}, evidence={"valid": True, "reasons": []}),
                  dict(package={**base_report()["package"], "commit": "a" * 40, "tree_modified": False,
                                "tree_check": "build-file"},
                       evidence={"valid": False, "reasons": ["tree-not-checked"]})]
    for change in good_cases:
        assert problems({**base_report(), **change}) == [], change
    assert group_checks  # the helper of the first test file stays importable
