"""The fault cases of the auto focus step of certify (specs/certify.md 5.4.1, section 17): T-CERT-271, T-CERT-272,
T-CERT-273, T-CERT-274, T-CERT-275, T-CERT-285, T-CERT-289 and T-CERT-292.

Each test uses fake sources (`skellycam/tests/capture/fake_source.py`) and the certify test seams only. No test opens
a camera. The session runs in a thread of the test process with the `CameraGroupManager` of `capture_app`: THREAD
workers on the virtual clock for a set fault or a delay, PROCESS workers on the real clock for a hang, an exit, a
removal, a stall or a give-up of the product. A test reads the sets of a fake from its `set_log` file (also across
processes), and the events of the session from a wrapper on `run._well_formed`.
"""

import asyncio
import importlib
import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.fake_source import LIVE_CHANGE_FIELDS, FakeSource
from skellycam.tests.certify.report_rules import assert_valid
from skellycam.tests.certify.test_certify import IDENTITY, by_name, good, labels, run_with

RUN = importlib.import_module("skellycam.core.certify.run")
SESSION = importlib.import_module("skellycam.core.certify.session")
FOCUS_ON = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 30))
AF, AUTOFOCUS = "auto-off:af", "control:autofocus"
FIRST, SECOND = "Fake camera 0", "Fake camera 1"  # the camera names of the notices


@pytest.fixture(autouse=True)
def media_foundation(monkeypatch):
    """The step is planned only on the native source of Windows (5.4.1). The backend is patched to `media-foundation`,
    so the step is planned on each system. The session runs in this process, so the patch here is enough."""
    monkeypatch.setattr(importlib.import_module(IDENTITY), "system_backend", lambda: "media-foundation")


def focus(set_log, **changes):
    """A fake whose focus is auto on, with a detailed pattern at each focus state: it gets the write."""
    values = dict(controls=FOCUS_ON, control_ranges=(("focus", 0, 255, 1, 30, True),), detail_by_focus=(0, 32, 8),
                  set_log=str(set_log))
    values.update(changes)
    return good(**values)


def logged(path):
    """Each set with changes of a fake that passed the hang, in order: (time, changes)."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    return [(item["t"], item["changes"]) for item in map(json.loads, lines)]


def focus_sets(path, before=None, after=None):
    """The focus sets of a fake as (auto, value), between two times."""
    return [tuple(changes["focus"]) for t, changes in logged(path) if "focus" in changes
            and (before is None or t < before) and (after is None or t >= after)]


class Spy:
    """What the session sent and did, in this process: each event that `_drive` got (time, kind, value); the time at
    which `close_step` started, with (done, cancel requests) of each kept apply task then; each focus request of the session; the focus
    status after each `step_scan`; the exit code of each camera worker after the close; the close dicts that `focus_close` read. `arm(event, action)` runs `action` once
    when `_drive` gets that event, and keeps the count of the sets of the first fake at that time."""

    def __init__(self, monkeypatch, app, set_log):
        self.events, self.requests, self.scans, self.marks, self.triggers = [], [], [], {}, []
        well_formed = RUN._well_formed

        def spy(event, rows):
            if isinstance(event, tuple) and len(event) == 2:
                self.events.append((time.time(), *event))
                for trigger in [t for t in self.triggers if t[0] == event]:
                    self.triggers.remove(trigger)
                    trigger[1]()
                    self.marks["armed"] = len(logged(set_log))
            return well_formed(event, rows)
        monkeypatch.setattr(RUN, "_well_formed", spy)
        close_step, step_scan, focus_close = (SESSION.Session.close_step, SESSION.Session.step_scan,
                                              SESSION.Session.focus_close)

        async def close(session):
            self.marks["close"] = time.time()
            self.marks["applies"] = [(task.done(), task.cancelling()) for task in session.applies]
            workers = dict(session.group().cameras.camera_workers) if session.group() is not None else {}
            try:
                return await close_step(session)
            finally:
                self.marks["exit_codes"] = {cid: getattr(w.worker, "exitcode", None) for cid, w in workers.items()}

        def scan(session, unit, running):
            step_scan(session, unit, running)
            self.scans.append((time.time(), unit.label, session.gone(unit), session.focus_status(unit)))

        def close_facts(session, group):
            self.marks["close_dicts"] = {unit.label: dict(group.camera_diagnostics.get(unit.camera_id) or {})
                                         for unit in session.units}
            return focus_close(session, group)
        monkeypatch.setattr(SESSION.Session, "close_step", close)
        monkeypatch.setattr(SESSION.Session, "step_scan", scan)
        monkeypatch.setattr(SESSION.Session, "focus_close", close_facts)
        create = app.manager.create_or_update_camera_group

        async def request(configs, *args, **kwargs):
            asked = {cid: config.focus for cid, config in configs.items() if config.focus is not None}
            if asked:
                self.requests.append((time.time(), asked))
            return await create(configs, *args, **kwargs)
        monkeypatch.setattr(app.manager, "create_or_update_camera_group", request)

    def arm(self, event, action):
        self.triggers.append((event, action))

    def on(self, label):
        """The times of each fact `("focus", (label, "on"))`."""
        return [t for t, kind, value in self.events if kind == "fact" and value == ("focus", (label, "on"))]

    def done_at(self, name):
        return next(t for t, kind, value in self.events if kind == "done" and value["name"] == name)

    def begun_at(self, name):
        return next(t for t, kind, value in self.events if kind == "begin" and value == name)

    def asked(self, camera_id):
        """The times and values of each focus request for a camera."""
        return [(t, asked[camera_id]) for t, asked in self.requests if camera_id in asked]


def focus_run(monkeypatch, tmp_path, first, second=True, workers="thread", prepare=None, warm_up_frames=20):
    """A full run: `first(set_log)` gives the script of the first camera, which gets the write; with `second`, a
    second model with focus auto on too. `prepare(app, out)` runs before the run. Gives `out` with `report`,
    `checks`, `spy`, `first` and `second` (labels), `paths` (set logs), `ids` and `logs`. `warm_up_frames` is for
    PROCESS workers; a `live_set_*` script needs None (90), because the fake counts a live change only 90 frames after
    the read-back."""
    paths = [tmp_path / "sets0.jsonl", tmp_path / "sets1.jsonl"][:1 + second]
    scripts = [first(paths[0])] + ([focus(paths[1])] if second else [])
    warm_up_frames = warm_up_frames if workers == "process" else None
    assert warm_up_frames is None or warm_up_frames >= 90 or not any(
        getattr(s, f) for s in scripts for f in LIVE_CHANGE_FIELDS), "a live change field needs the 90-frame warm-up"
    with capture_app(monkeypatch, scripts, workers=workers, warm_up_frames=warm_up_frames) as app:
        names = labels(app.factory.device_infos())
        out = SimpleNamespace(spy=Spy(monkeypatch, app, paths[0]), first=names[0], second=names[1] if second else None,
                              paths=paths, ids=app.factory.camera_ids,
                              logs=[app.factory.logs[cid] for cid in app.factory.camera_ids])
        if prepare is not None:
            prepare(app, out)
        out.report = run_with(app, tmp_path, level="full")
    assert_valid(out.report)
    out.checks = by_name(out.report)
    return out


def result(out, check, label=None):
    label = label or out.first  # a filled check that no message named stands in the `not-reached` row (3.6.1)
    row = out.checks.get(f"{label}:{check}") or out.checks[f"{label}:not-reached"]
    return row["result"], row["reason"]


def numbers(out, check):
    return out.checks[f"{out.first}:{check}"].get("numbers") or {}


def notices(report, code):
    """The camera names of the notices of one code."""
    return [n["values"]["camera"] for n in report.get("notices", []) if n["code"] == code]


def release(report, label):
    return [row["reason"] for row in report.get("cleanup", []) if row["name"] == f"release:{label}"]


def assert_stopped(out):
    """The second model: `not-run` `focus-step-stopped` on both checks, and no focus set in the whole run."""
    for check in (AF, AUTOFOCUS):
        assert result(out, check, out.second) == ("not-run", "focus-step-stopped"), check
    assert focus_sets(out.paths[1]) == []


def assert_focus_off_notice(out, expected):
    """`camera-focus-off` for the first camera when `expected`, and never for the second."""
    assert notices(out.report, "camera-focus-off") == ([FIRST] if expected else [])


def gate_no_hang(out):
    return out.checks[f"{out.first.rsplit('.', 1)[0]}:gate:no-hang"]["result"]


def before_close(times, out):
    return [t for t in times if t < out.spy.marks["close"]]


def after_close(times, out):
    return [t for t in times if t >= out.spy.marks["close"]]


def close_dict(out):
    """The close dict of the first camera that `focus_close` read (for the message of a failed assert)."""
    return {k: v for k, v in out.spy.marks["close_dicts"][out.first].items() if k in ("t_close_ms", "restore_ok",
                                                                                      "focus_auto", "fail_code")}


def patch_close_dict(monkeypatch, changes, removed=(), gone=False):
    """A `prepare` that changes the close dict of the first camera when the close of the groups returns, where the
    fake cannot give it: `changes` added, the keys of `removed` taken out, or no close dict at all (`gone`)."""
    def prepare(app, out):
        close_all = app.manager.close_all_camera_groups

        async def close():
            groups = list(app.manager.camera_groups.values())
            await close_all()
            for group in groups:
                if gone:
                    group.camera_diagnostics.pop(out.ids[0], None)
                    continue
                data = {**group.camera_diagnostics.get(out.ids[0], {}), **changes}
                group.camera_diagnostics[out.ids[0]] = {k: v for k, v in data.items() if k not in removed}
        monkeypatch.setattr(app.manager, "close_all_camera_groups", close)
    return prepare


# ---------------------------------------------------------------------------
# T-CERT-271: the write fails
# ---------------------------------------------------------------------------

def test_t_cert_271_the_write_fails_and_the_read_stays_auto_on(monkeypatch, tmp_path):
    """T-CERT-271 case 1: the write raises, so the read stays `auto: true`: `auto-off:af` `fail` `auto-not-off` with
    `readback_auto` true; `control:autofocus` `prior-check-failed`; step 5 still sends the `"auto"` change, and the
    product makes no call for it; `"on"`; no cleanup row; the second model is stopped with no focus set."""
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, set_faults=(((("focus", 30),), 1, "error"),)))
    assert result(out, AF) == ("fail", "auto-not-off") and numbers(out, AF)["readback_auto"] is True
    assert result(out, AUTOFOCUS) == ("not-run", "prior-check-failed")
    close = out.spy.marks["close"]
    assert [value for t, value in out.spy.asked(out.ids[0]) if t < close] == [30, "auto"]  # step 5 sent the change
    assert focus_sets(out.paths[0], before=close) == [(False, 30)]  # only the write: no call for the `"auto"` change
    assert before_close(out.spy.on(out.first), out)
    assert out.report["cleanup"] == [] and not out.report.get("notices")
    assert_stopped(out)


def test_t_cert_271_the_write_reads_back_another_value(monkeypatch, tmp_path):
    """T-CERT-271 case 2: the read-back gives 31: `fail` `readback-differs` with `readback_value` 31;
    `prior-check-failed`; one `"auto"` change with a call; the status ends `auto: true`; `"on"`; no cleanup row; the
    second model is stopped with no focus set."""
    out = focus_run(monkeypatch, tmp_path,
                    lambda log: focus(log, set_faults=(((("focus", 30),), 1, "readback:focus=31"),)))
    assert result(out, AF) == ("fail", "readback-differs") and numbers(out, AF)["readback_value"] == 31
    assert result(out, AUTOFOCUS) == ("not-run", "prior-check-failed")
    close = out.spy.marks["close"]
    assert [value for t, value in out.spy.asked(out.ids[0]) if t < close] == [30, "auto"]
    assert focus_sets(out.paths[0], before=close) == [(False, 30), (True, 31)]
    step5 = [focus for t, label, gone, focus in out.spy.scans if label == out.first and t < close][-1]
    assert step5["auto"] is True  # the status at the end of the step
    assert before_close(out.spy.on(out.first), out)
    assert out.report["cleanup"] == [] and not out.report.get("notices")
    assert_stopped(out)


# ---------------------------------------------------------------------------
# T-CERT-273: the `"auto"` change of step 5 fails
# ---------------------------------------------------------------------------

@pytest.mark.certify_slow
@pytest.mark.parametrize("case", ["a", "b"])
def test_t_cert_273_step_5_fails(monkeypatch, tmp_path, case):
    """T-CERT-273: (a) the `"auto"` change raises, and the close restore (count 3) works; (b) the camera takes no
    auto on (`refuse_auto_on`), also at the close (`restore_ok` false). Both: `control:autofocus` `pass` with
    `sharpness_auto_again` and `focus_read_true` null; step 5 sends no `"on"`; no third focus call from certify; the
    close of the product sets `auto=True`; the second model is stopped. (a): the close sends `"on"`; no cleanup row
    and no notice. (b): no `"on"`; `camera-not-restored` with its notice, and `camera-focus-off`."""
    fault = (dict(set_faults=(((("focus", 30),), 2, "error"),)) if case == "a" else dict(refuse_auto_on=("focus",)))
    # PROCESS workers, as in a real run (the session child): with THREAD workers the last dict of a camera can miss
    # its close dict (the queue of the topic), so the close rules would read the periodic dict.
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, **fault), workers="process")
    row = numbers(out, AUTOFOCUS)
    assert result(out, AUTOFOCUS) == ("pass", None)
    assert row["sharpness_auto_again"] is None and row["focus_read_true"] is None, row
    assert before_close(out.spy.on(out.first), out) == []
    close = out.spy.marks["close"]
    assert [value for t, value in out.spy.asked(out.ids[0])] == [30, "auto"]  # no third call
    assert focus_sets(out.paths[0], before=close) == [(False, 30), (True, 30)]
    assert (True, 30) in focus_sets(out.paths[0], after=close)  # the restore of the close
    assert_stopped(out)
    if case == "a":
        assert after_close(out.spy.on(out.first), out)
        assert out.report["cleanup"] == [] and not out.report.get("notices")
    else:
        assert out.spy.on(out.first) == []
        assert release(out.report, out.first) == ["camera-not-restored"], close_dict(out)
        assert notices(out.report, "camera-not-restored") == [FIRST]
        assert_focus_off_notice(out, True)


# ---------------------------------------------------------------------------
# T-CERT-289: the notice rule of `close_step`
# ---------------------------------------------------------------------------

CLOSE_DICTS = {  # (changes, removed keys, no close dict)
    "a": (dict(t_close_ms=12.0, restore_ok=False, focus_auto=True), (), False),
    "b": (dict(t_close_ms=12.0, restore_ok=True), ("focus_auto",), False),
    "c": ({}, (), True),
    "d": (dict(t_close_ms=12.0, restore_ok=None, focus_auto=True), (), False),
}


@pytest.mark.parametrize("case", sorted(CLOSE_DICTS))
def test_t_cert_289_the_notice_rule_of_the_close(monkeypatch, tmp_path, case):
    """T-CERT-289: step 5 fails, and the close dict (patched when the close of the groups returns) has (a)
    `t_close_ms`, `restore_ok` false and `focus_auto` true: `"on"`, `camera-not-restored` with its notice, no
    `camera-focus-off`; (b) `restore_ok` true and no `focus_auto`, (c) no close dict, (d) `restore_ok` null and
    `focus_auto` true: no `"on"`, and `camera-focus-off`."""
    changes, removed, gone = CLOSE_DICTS[case]
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, set_faults=(((("focus", 30),), 2, "error"),)),
                    second=False, prepare=patch_close_dict(monkeypatch, changes, removed, gone))
    assert before_close(out.spy.on(out.first), out) == []  # step 5 failed: no "on" from step 5
    seen = out.spy.marks["close_dicts"][out.first]
    assert (seen == {}) if gone else all(seen.get(k) == v for k, v in changes.items()) and not set(removed) & set(seen)
    if case == "a":
        assert after_close(out.spy.on(out.first), out)
        assert release(out.report, out.first) == ["camera-not-restored"]
        assert notices(out.report, "camera-not-restored") == [FIRST]
        assert_focus_off_notice(out, False)
    else:
        assert out.spy.on(out.first) == []
        assert_focus_off_notice(out, True)


# ---------------------------------------------------------------------------
# T-CERT-292: the status read of step 5 waits one periodic read
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("wait", [True, False], ids=["wait", "no-wait"])
def test_t_cert_292_step_5_reads_the_status_after_one_periodic_read(monkeypatch, tmp_path, wait):
    """T-CERT-292: the `"auto"` set of step 5 takes `auto=True` and then raises a `CaptureFailure` that is not a hang,
    so the product publishes nothing. Step 5 waits 1.1 s after the call before its status read; that read gives
    `auto: true` from the periodic read; `"on"` comes from step 5; no `camera-focus-off`. A read at once gives
    `auto: false` from before; with `CONTROL_READ_S` patched to 0 the status read of step 5 gives `auto: false`, and
    step 5 sends no `"on"`."""
    set_controls = FakeSource.set_controls

    def took_then_raised(source, changes):
        state = set_controls(source, changes)
        setting = changes.get("focus")
        if setting is not None and setting.auto and source.focus_sets == 2:  # step 5 (the close restore is 3)
            raise source.types.CaptureFailure("set controls", "the camera took the value and then raised")
        return state
    monkeypatch.setattr(FakeSource, "set_controls", took_then_raised)
    if not wait:
        monkeypatch.setattr(SESSION, "CONTROL_READ_S", 0.0)
    reads = []

    def prepare(app, out):
        focus_apply, focus_status = SESSION.Session.focus_apply, SESSION.Session.focus_status

        async def apply(session, unit, value):
            answered = await focus_apply(session, unit, value)
            if value == "auto":
                reads.append(("returned", time.monotonic(), focus_status(session, unit).get("auto")))
            return answered

        def status(session, unit):
            state = focus_status(session, unit)
            reads.append(("read", time.monotonic(), state.get("auto")))
            return state
        monkeypatch.setattr(SESSION.Session, "focus_apply", apply)
        monkeypatch.setattr(SESSION.Session, "focus_status", status)
    out = focus_run(monkeypatch, tmp_path, focus, second=False, prepare=prepare)
    assert focus_sets(out.paths[0], before=out.spy.marks["close"]) == [(False, 30), (True, 30)]
    index = next(i for i, item in enumerate(reads) if item[0] == "returned")
    _, returned, at_once = reads[index]
    _, read_at, auto = next(item for item in reads[index + 1:] if item[0] == "read")  # the status read of step 5
    assert at_once is False  # with no wait the read gives the state from before
    if wait:
        assert read_at - returned >= SESSION.CONTROL_READ_S - 0.01
        assert auto is True
        assert before_close(out.spy.on(out.first), out)
        assert_focus_off_notice(out, False)
    else:
        assert auto is False
        assert before_close(out.spy.on(out.first), out) == []


# ---------------------------------------------------------------------------
# T-CERT-275: the waits of the step
# ---------------------------------------------------------------------------

def hang_after_apply(monkeypatch, value):
    """A `prepare` that patches the apply of the focus change of `value`: the request awaits the real apply and then
    waits for ever."""
    def prepare(app, out):
        create = app.manager.create_or_update_camera_group

        async def request(configs, *args, **kwargs):
            answer = await create(configs, *args, **kwargs)
            if any(config.focus == value for config in configs.values()):
                out.spy.marks["held"] = time.time()
                await asyncio.Event().wait()
            return answer
        monkeypatch.setattr(app.manager, "create_or_update_camera_group", request)
    return prepare


# The spec limit is 35 s plus 1 s; the tests patch it to 3 s to keep the run short.
SHORT_APPLY_LIMIT_S = 3.0


@pytest.mark.alone  # Q1584: a window of 1 s of real time
@pytest.mark.certify_slow
def test_t_cert_275_b_the_write_does_not_end(monkeypatch, tmp_path):
    """T-CERT-275 (b): the apply of the write awaits the real apply and then waits for ever: `auto-off:af` `fail`
    `timed-out` after the limit plus at most 1 s; the apply task is not cancelled; no step 5 and no further focus
    call from certify; the close runs while the task runs and restores focus (`auto=True` in the fake log); the close
    sends `"on"`, so no cleanup row and no `camera-focus-off`; the next model is stopped."""
    monkeypatch.setattr(SESSION, "FOCUS_APPLY_LIMIT_S", SHORT_APPLY_LIMIT_S)
    # PROCESS workers, as in a real run (the session child): with THREAD workers the last dict of a camera can miss
    # its close dict (the queue of the topic), so the close rules would read the periodic dict.
    out = focus_run(monkeypatch, tmp_path, focus, prepare=hang_after_apply(monkeypatch, 30), workers="process")
    assert result(out, AF) == ("fail", "timed-out")
    (asked_at, value), = out.spy.asked(out.ids[0])  # the write only: no step 5
    assert value == 30
    assert SHORT_APPLY_LIMIT_S <= out.spy.done_at(f"{out.first}:{AF}") - asked_at <= SHORT_APPLY_LIMIT_S + 1.0
    assert out.spy.marks["applies"] == [(False, 0)]  # at the close the task still runs, and nothing cancelled it
    close = out.spy.marks["close"]
    assert focus_sets(out.paths[0], before=close) == [(False, 30)]
    assert (True, 30) in focus_sets(out.paths[0], after=close)
    assert after_close(out.spy.on(out.first), out), close_dict(out)
    assert out.report["cleanup"] == []
    assert_focus_off_notice(out, False)
    assert_stopped(out)


@pytest.mark.certify_slow
def test_t_cert_275_c_the_auto_change_does_not_end(monkeypatch, tmp_path):
    """T-CERT-275 (c): the apply of the `"auto"` change awaits the real apply and then waits for ever:
    `control:autofocus` `fail` `timed-out`; the close restores; `camera-focus-off` only when the close sends no
    `"on"`."""
    monkeypatch.setattr(SESSION, "FOCUS_APPLY_LIMIT_S", SHORT_APPLY_LIMIT_S)
    # PROCESS workers, as in a real run (the session child): with THREAD workers the last dict of a camera can miss
    # its close dict (the queue of the topic), so the close rules would read the periodic dict.
    out = focus_run(monkeypatch, tmp_path, focus, prepare=hang_after_apply(monkeypatch, "auto"), workers="process")
    assert result(out, AUTOFOCUS) == ("fail", "timed-out")
    assert [value for _, value in out.spy.asked(out.ids[0])] == [30, "auto"]
    assert (True, 30) in focus_sets(out.paths[0], after=out.spy.marks["close"])
    assert before_close(out.spy.on(out.first), out) == []
    sent = bool(after_close(out.spy.on(out.first), out))
    assert_focus_off_notice(out, not sent)
    assert_stopped(out)


@pytest.mark.alone  # Q1584: a window of 1 s of real time
@pytest.mark.certify_slow
def test_t_cert_275_d_no_new_frame_in_step_3(monkeypatch, tmp_path):
    """T-CERT-275 (d): the ring gives no new frame in steps 3 and 4 (the watch is swapped for one with no frame) while
    the camera stays `ready`: `control:autofocus` `not-run` `no-frame`; each frame wait ends within 5 s plus 1 s;
    step 5 still runs (the `"auto"` change and `"on"`)."""
    waits = []

    def prepare(app, out):
        next_frames = SESSION.Session.next_frames

        async def frames(session, unit, usable, most, limit_s=SESSION.FOCUS_WAIT_S):
            index = sum(1 for wait in waits if wait[0] == unit.label) + 1  # 1: step 1, 2: step 3, 3: step 4
            start, watch = time.monotonic(), session.watches.get(unit.label)
            if index in (2, 3):
                session.watches[unit.label] = SimpleNamespace(taps=[])  # a ring with no new frame
            try:
                images = await next_frames(session, unit, usable, most, limit_s)
            finally:
                session.watches[unit.label] = watch
            waits.append((unit.label, time.monotonic() - start, len(images), session.status(unit).get("state")))
            return images
        monkeypatch.setattr(SESSION.Session, "next_frames", frames)
    out = focus_run(monkeypatch, tmp_path, focus, second=False, prepare=prepare)
    assert result(out, AUTOFOCUS) == ("not-run", "no-frame")
    for label, seconds, count, state in waits[1:3]:
        assert count == 0 and SESSION.FOCUS_WAIT_S <= seconds <= SESSION.FOCUS_WAIT_S + 1.0 and state == "ready", waits
    assert [value for _, value in out.spy.asked(out.ids[0])] == [30, "auto"]
    assert before_close(out.spy.on(out.first), out)


def test_t_cert_275_e_a_slow_set(monkeypatch, tmp_path):
    """T-CERT-275 (e): each live change waits 4.5 s before it sets (`live_set_delay_s`): both checks judge, with no
    `timed-out`."""
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, live_set_delay_s=4.5), second=False)
    assert result(out, AF) == ("pass", None)
    assert result(out, AUTOFOCUS) == ("pass", None)
    assert "timed-out" not in {row["reason"] for row in out.report["checks"]}


@pytest.mark.alone  # Q1584: a window of 29 s to 35 s of real time
@pytest.mark.certify_slow
@pytest.mark.parametrize("case", ["a", "f"])
def test_t_cert_275_a_and_f_the_product_gives_up_on_the_write(monkeypatch, tmp_path, case):
    """T-CERT-275 (a): the write waits 60 s (`live_set_delays` `((2, 60),)`), and the product gives up at 30 s:
    `auto-off:af` `fail` `open-failed` after about 30 s, not `timed-out`; the scan finds the camera in `left`, so no
    step 5 (no `"auto"` change before the close) and no `"on"`, although the status still gives `auto: true`; the
    camera closes; `camera-not-restored` with its notice, and `camera-focus-off`; `<model>:gate:no-hang` `pass`; the
    next model is stopped. (f): the same with a patched close dict (`t_close_ms`, `restore_ok` true, `focus_auto`
    true): the close sends `"on"`; no cleanup row and no `camera-focus-off`."""
    prepare = patch_close_dict(monkeypatch, dict(t_close_ms=12.0, restore_ok=True, focus_auto=True)) if case == "f" \
        else None
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, live_set_delays=((2, 60),)), workers="process",
                    warm_up_frames=None,
                    prepare=prepare)
    assert result(out, AF) == ("fail", "open-failed")
    took = out.spy.done_at(f"{out.first}:{AF}") - out.spy.begun_at(f"{out.first}:{AF}")
    assert 29.0 <= took <= 35.0, took
    close = out.spy.marks["close"]
    assert [value for _, value in out.spy.asked(out.ids[0])] == [30]
    assert focus_sets(out.paths[0], before=close) == []  # the write still waits at the close; no `"auto"` change
    _, _, gone, status = [scan for scan in out.spy.scans if scan[1] == out.first][-1]
    assert gone and status.get("auto") is True
    assert before_close(out.spy.on(out.first), out) == []
    # the camera closes: its process has ended after the close (the stuck set keeps the source close from running,
    # so the fake counts no close and there is no restore: cap 11.5.4)
    assert out.spy.marks["exit_codes"][out.ids[0]] is not None
    assert gate_no_hang(out) == "pass"
    assert_stopped(out)
    if case == "a":
        assert release(out.report, out.first) == ["camera-not-restored"]
        assert notices(out.report, "camera-not-restored") == [FIRST]
        assert_focus_off_notice(out, True)
    else:
        assert after_close(out.spy.on(out.first), out)
        assert out.report["cleanup"] == []
        assert_focus_off_notice(out, False)


@pytest.mark.certify_slow
def test_t_cert_275_a2_the_product_gives_up_on_step_5(monkeypatch, tmp_path):
    """T-CERT-275 (a2): the `"auto"` change waits 60 s (`live_set_delays` `((3, 60),)`), and the product gives up at
    30 s: `control:autofocus` `fail` `open-failed`; the status still gives the `controls` of the periodic read, but no
    `"on"`; `camera-not-restored` with its notice, and `camera-focus-off`."""
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, live_set_delays=((3, 60),)), workers="process",
                    warm_up_frames=None,
                    second=False)
    assert result(out, AF) == ("pass", None)
    assert result(out, AUTOFOCUS) == ("fail", "open-failed")
    _, _, gone, status = [scan for scan in out.spy.scans if scan[1] == out.first][-1]
    assert gone and status.get("present") is True and status.get("auto") is False  # the periodic read after the write
    assert out.spy.on(out.first) == []
    assert release(out.report, out.first) == ["camera-not-restored"]
    assert notices(out.report, "camera-not-restored") == [FIRST]
    assert_focus_off_notice(out, True)


# ---------------------------------------------------------------------------
# T-CERT-272, T-CERT-274, T-CERT-285: the camera hangs, ends, is removed or stalls
# ---------------------------------------------------------------------------

def arm_at(event, action):
    """A `prepare` that runs `action(out)` when `_drive` gets `event(out)`."""
    def prepare(app, out):
        out.spy.arm(event(out), lambda: action(out))
    return prepare


def begin_of(check):
    return lambda out: ("begin", f"{out.first}:{check}")


def at_on(out):
    return "fact", ("focus", (out.first, "on"))


def hang(out):
    out.logs[0].arm_hang()


def event(out):
    out.logs[0].arm()


@pytest.mark.certify_slow
@pytest.mark.parametrize("case", ["hang", "exit", "removal"])
def test_t_cert_272_the_camera_hangs_ends_or_is_removed_at_the_write(monkeypatch, tmp_path, case):
    """T-CERT-272: two models; the first hangs at the write (`hang_on_control` `focus` with `hang_s` 1.5, armed at
    the `begin` of `auto-off:af`), ends at the write (`exit_on_control` `focus`), or is removed after the write
    (armed at the `begin` of `control:autofocus`). The last dict before the fault gives `focus_auto` true. Hang and
    exit: `auto-off:af` `fail` `hung` (with its failure facts) or `crashed` (`exit_code` 3); `control:autofocus`
    `not-run` `prior-failure`; no call to that camera after the fault; no `"on"`; `camera-wedged` with its notice,
    and `camera-focus-off` also with the stale `focus_auto` true; `<model>:gate:no-hang` `fail`. Removal:
    `control:autofocus` `fail` `device-removed`, `camera-wedged`, `camera-focus-off`, `gate:no-hang` `pass`. Each:
    the second model is stopped with no focus set."""
    script = dict(hang=dict(hang_on_control="focus", hang_s=1.5), exit=dict(exit_on_control="focus"),
                  removal=dict(on_arm="remove"))[case]
    prepare = dict(hang=arm_at(begin_of(AF), hang), exit=None, removal=arm_at(begin_of(AUTOFOCUS), event))[case]
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, **script), workers="process", prepare=prepare)
    if case == "removal":
        assert result(out, AF) == ("pass", None)
        assert result(out, AUTOFOCUS) == ("fail", "device-removed")
        assert gate_no_hang(out) == "pass"
    else:
        reason = "hung" if case == "hang" else "crashed"
        assert result(out, AF) == ("fail", reason)
        assert numbers(out, AF).get("stage") is not None, numbers(out, AF)  # the failure facts of 3.5.3
        if case == "exit":
            assert numbers(out, AF)["exit_code"] == 3
        assert result(out, AUTOFOCUS) == ("not-run", "prior-failure")
        assert focus_sets(out.paths[0]) == []  # the write never passed: no focus call at all, no restore
        if case == "hang":
            assert len(logged(out.paths[0])) == out.spy.marks["armed"]  # no call after the hang
        assert gate_no_hang(out) == "fail"
        assert out.spy.marks["close_dicts"][out.first].get("focus_auto") is True  # the stale dict
    assert out.spy.on(out.first) == []
    assert release(out.report, out.first) == ["camera-wedged"]
    assert notices(out.report, "camera-wedged") == [FIRST]
    assert_focus_off_notice(out, True)
    assert_stopped(out)


@pytest.mark.certify_slow
@pytest.mark.parametrize("case", ["hang", "stall"])
def test_t_cert_274_the_camera_hangs_in_step_5_or_stalls_in_step_3(monkeypatch, tmp_path, case):
    """T-CERT-274: armed after the write (at the `begin` of `control:autofocus`): `hang_on_control` `focus` with
    `hang_s` 1.5 and `FakeLog.arm_hang()`, so the `"auto"` change of step 5 hangs; `on_arm` `stall` with
    `FakeLog.arm()`, so the camera stalls in step 3 or 4. Hang: `control:autofocus` `fail` `hung`; no `"on"`;
    `camera-wedged` with its notice, and `camera-focus-off`. Stall: `fail` `stalled`; step 5 sends no `"auto"`
    change and no `"on"`; `camera-not-restored` with its notice, and `camera-focus-off`. Both: no later call to that
    camera; the next model is stopped."""
    script, action = ((dict(hang_on_control="focus", hang_s=1.5), hang) if case == "hang"
                      else (dict(on_arm="stall"), event))
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, **script), workers="process",
                    prepare=arm_at(begin_of(AUTOFOCUS), action))
    assert result(out, AF) == ("pass", None)
    assert out.spy.on(out.first) == []
    assert len(logged(out.paths[0])) == out.spy.marks["armed"]  # no later call to that camera
    assert focus_sets(out.paths[0]) == [(False, 30)]
    if case == "hang":
        assert result(out, AUTOFOCUS) == ("fail", "hung")
        assert [value for _, value in out.spy.asked(out.ids[0])] == [30, "auto"]
        assert release(out.report, out.first) == ["camera-wedged"]
        assert notices(out.report, "camera-wedged") == [FIRST]
    else:
        assert result(out, AUTOFOCUS) == ("fail", "stalled")
        assert [value for _, value in out.spy.asked(out.ids[0])] == [30]
        assert release(out.report, out.first) == ["camera-not-restored"]
        assert notices(out.report, "camera-not-restored") == [FIRST]
    assert_focus_off_notice(out, True)
    assert_stopped(out)


@pytest.mark.certify_slow
@pytest.mark.parametrize("case", ["hang", "stall", "exit", "removal"])
def test_t_cert_285_the_camera_fails_after_step_5(monkeypatch, tmp_path, case):
    """T-CERT-285: armed after step 5 (when `_drive` gets the fact `"on"`): `hang_at` `set_controls` with
    `FakeLog.arm_hang()` (the next periodic read hangs; `hang_s` 0.5 so that the hang ends inside step 6);
    `on_arm` `stall`; `on_arm` `exit`; `on_arm` `remove`. `control:autofocus` `fail` `hung` with `camera-wedged`,
    `stalled` with `camera-not-restored`, `crashed` with `camera-wedged`, `device-removed` with `camera-wedged`, each
    with its notice. Each: step 5 sent `"on"`, so no `camera-focus-off`; the next model is stopped."""
    script, action, reason, code = dict(
        hang=(dict(hang_at="set_controls", hang_s=0.5), hang, "hung", "camera-wedged"),
        stall=(dict(on_arm="stall"), event, "stalled", "camera-not-restored"),
        exit=(dict(on_arm="exit"), event, "crashed", "camera-wedged"),
        removal=(dict(on_arm="remove"), event, "device-removed", "camera-wedged"))[case]
    out = focus_run(monkeypatch, tmp_path, lambda log: focus(log, **script), workers="process",
                    prepare=arm_at(at_on, action))
    assert result(out, AF) == ("pass", None)
    assert result(out, AUTOFOCUS) == ("fail", reason)
    assert before_close(out.spy.on(out.first), out)
    assert focus_sets(out.paths[0], before=out.spy.marks["close"]) == [(False, 30), (True, 30)]
    assert release(out.report, out.first) == [code]
    assert notices(out.report, code) == [FIRST]
    assert_focus_off_notice(out, False)
    assert_stopped(out)
