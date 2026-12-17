"""T-CERT-276, T-CERT-277, T-CERT-284, T-CERT-286, T-CERT-287, T-CERT-290, T-CERT-291, T-CERT-293 and T-CERT-294: the
stops of a run in the auto focus step (specs/certify.md 5.4.1, "A stop of the run in the step", "The caller", the end
table). The causes are a cancel, an abandon, the Ctrl-C handler of `skellycam certify`, the time limit of the session
child, a caller that dies, a `KeyboardInterrupt`, a kill of the session child from outside, and the OpenCV block after
the step.

Each test uses fake sources only (`skellycam/tests/capture/fake_source.py`); no test opens a camera. Most tests use
the child seam: a spawn session child with real camera processes and a picklable fake factory. The caller sees the
session only through its events, so the tests watch `session_host._well_formed` (the caller calls it for each event,
before `handle`) and set each cause at an event, plus a delay where a step has no event. The fake logs its sets in its
`set_log` file, also from a camera process. The backend is patched to `media-foundation`, so the step is planned on
each system.
"""

import contextlib
import importlib
import json
import multiprocessing
import signal
import sys
import threading
import time
from collections import namedtuple
from pathlib import Path

import psutil
import pytest

from skellycam.core.certify import phase_g, processes, session_host
from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.fake_source import FakeSourceFactory, PullFakeSource, VirtualClock
from skellycam.tests.certify.report_rules import assert_valid_report
from skellycam.tests.certify.test_certify import CATALOG, IDENTITY, RUN, by_name, good, labels, paths, product, run_with
from skellycam.tests.certify.test_certify_review import (JumpingClock, _same, assert_no_new_process, descendants,
                                                        patch_clock)

pytestmark = pytest.mark.certify_slow  # each test runs a full run with real clocks (10 s to 60 s)

FOCUS_ON = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 30))
WRITE, AUTO = [False, 30], [True, 30]  # the focus sets of the fake: the write, and step 5 or the close restore
HELD = ((2, 2),)  # `live_set_delays`: the write (live change 2) waits 2 s, so a cause can come while it is held
Event = namedtuple("Event", "at wall event stop pending current windows refused")


def focus(set_log, **changes):
    """A fake that gets the write of the step: focus `auto: true` at 30, and a detailed pattern at each focus state."""
    values = dict(controls=FOCUS_ON, control_ranges=(("focus", 0, 255, 1, 30, True),), detail_by_focus=(0, 32, 8),
                  set_log=str(set_log))
    values.update(changes)
    return good(**values)


def focus_sets(path, control="focus"):
    """(wall time, [auto, value]) of each set of a control (focus) of a fake, in order."""
    path = Path(path)
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
    return [(line["t"], line["changes"][control]) for line in lines if control in line["changes"]]


def fakes(tmp_path, count=1, warm_up_frames=20, **first):
    """`count` fakes of different models that get the write; `first` changes the first. Returns the factory and the
    set log of each fake. `warm_up_frames` goes to the factory (None: 90)."""
    logs = [tmp_path / f"sets{n}.jsonl" for n in range(count)]
    scripts = [focus(logs[0], **first)] + [focus(log) for log in logs[1:]]
    factory = FakeSourceFactory(scripts, warm_up_frames=warm_up_frames)
    return factory, logs


def names(label):
    return f"{label}:auto-off:af", f"{label}:control:autofocus"


def child_run(tmp_path, factory, progress=None, cancel=None, **options):
    return product(RUN).run("full", progress, cancel, devices=factory.device_infos(), source_factory=factory,
                            **paths(tmp_path), **options)


def begin(name):
    return lambda event: event == ("begin", name)


def done(name):
    return lambda event: event[0] == "done" and isinstance(event[1], dict) and event[1].get("name") == name


def on(label):
    return lambda event: event == ("fact", ("focus", (label, "on")))


def closing(event):
    return event == ("fact", ("closing", None))


def end(event):
    return event[0] == "end"


def row_of(report, name):
    """(result, reason) of a check. A filled check that no progress message named stands in the `not-reached` row of
    its camera (3.6.1); then the reason of that row."""
    checks = by_name(report)
    if name in checks:
        return checks[name]["result"], checks[name]["reason"]
    reached = checks.get(name.split(":", 1)[0] + ":not-reached")
    assert reached is not None, f"no row for {name}"
    return reached["result"], reached["reason"]


def cleanup_of(report):
    return [(c["name"], c["reason"]) for c in report["cleanup"]]


def notices_of(report):
    return [(n["code"], n["values"]["camera"]) for n in report.get("notices", [])]


def no_over_budget(report):
    rows = report["checks"] + report["cleanup"]
    assert not [r for r in rows if r["reason"] == "over-budget"] and "over-budget" not in report["evidence"]["reasons"]


def cancel_bound(cameras, grace=False):
    """9.3: a cancel returns in about 1 s plus 6.5 s (phase G) for each touched camera; a held cause adds at most
    `FOCUS_RESTORE_LIMIT_S` and the close limit; then the exit wait. Only a hold that reaches its limit (`grace`) adds
    the wait of the camera processes, `GRACE_S`. 5 s of margin for a loaded machine."""
    return (1.0 + 6.5 * cameras + session_host.FOCUS_RESTORE_LIMIT_S + session_host.CLOSE_BASE_S
            + session_host.CLOSE_PER_CAMERA_S * cameras + processes.EXIT_LIMIT_S + 5.0
            + (session_host.GRACE_S if grace else 0.0))


def crash_bound(cameras):
    """9.3: after a crash or a time-out, the wait of the camera processes, 20 s for each camera in phase G, and two exit
    waits; 5 s of margin."""
    return session_host.GRACE_S + phase_g.RECHECK_CRASH_LIMIT_S * cameras + 2 * processes.EXIT_LIMIT_S + 5.0


def _drive_out():
    """The `_Driven` of the running `_drive` (a frame above the caller)."""
    frame = sys._getframe(2)
    while frame is not None:
        out = frame.f_locals.get("out")
        if type(out).__name__ == "_Driven":
            return out
        frame = frame.f_back
    return None


@pytest.fixture(autouse=True)
def media_foundation(monkeypatch):
    """The step is planned only on the native source of Windows (5.4.1). The session child gets `unix` from the
    caller, so the patch in the caller is enough."""
    monkeypatch.setattr(product(IDENTITY), "system_backend", lambda: "media-foundation")


class Seen:
    """What the caller saw: each event with the state of `_drive` before `handle` (`events`), each answer of the
    caller (`acks`: time, the `begin` name, the answer, `windows` when the answer leaves), each stop of the child
    session (`stops`: time, mode, an `end` seen before), each phase G call (`rechecks`: labels), the session and the
    result of `_drive`. `on(condition, action, delay_s)` calls `action` at the first event that meets `condition`,
    in its own thread after `delay_s`, or at once before `handle` with no delay. `before_ack` and `after_ack` are
    callables `(name, ok, session)` around each answer of a child session."""

    def __init__(self, monkeypatch):
        self.events, self.acks, self.stops, self.rechecks, self.hooks = [], [], [], [], []
        self.before_ack, self.after_ack = [], []
        self.session = self.driven = None
        self.cause_at = self.cause_wall = None
        well_formed, ack, stop, recheck, drive = (session_host._well_formed, session_host._ChildSession.ack,
                                                  session_host._ChildSession.stop, phase_g._recheck,
                                                  session_host._drive)

        def spy_well_formed(event, rows):
            out = _drive_out()
            self.events.append(Event(time.monotonic(), time.time(), event, out.stop, list(out.pending), out.current,
                                     set(out.windows), out.refused))
            for hook in list(self.hooks):
                condition, action, delay_s = hook
                if isinstance(event, tuple) and len(event) == 2 and condition(event):
                    self.hooks.remove(hook)
                    if delay_s:
                        threading.Thread(target=lambda a=action, d=delay_s: (time.sleep(d), a()), daemon=True).start()
                    else:
                        action()
            return well_formed(event, rows)

        def spy_ack(session, ok):
            last = self.events[-1].event if self.events else None
            name = last[1] if last and last[0] == "begin" else None
            for hook in self.before_ack:
                hook(name, ok, session)
            out = _drive_out()
            self.acks.append((time.monotonic(), name, ok, set(out.windows) if out else None))
            ack(session, ok)
            for hook in self.after_ack:
                hook(name, ok, session)

        def spy_stop(session, mode="kill"):
            self.stops.append((time.monotonic(), mode, self.at(end) is not None))
            stop(session, mode)

        def spy_recheck(unit, *args, **kwargs):
            self.rechecks.append(unit.label)
            return recheck(unit, *args, **kwargs)

        def spy_drive(session, *args, **kwargs):
            self.session = session
            self.driven = drive(session, *args, **kwargs)
            return self.driven
        monkeypatch.setattr(session_host, "_well_formed", spy_well_formed)
        monkeypatch.setattr(session_host._ChildSession, "ack", spy_ack)
        monkeypatch.setattr(session_host._ChildSession, "stop", spy_stop)
        monkeypatch.setattr(phase_g, "_recheck", spy_recheck)
        monkeypatch.setattr(session_host, "_drive", spy_drive)

    def on(self, condition, action, delay_s=0.0):
        self.hooks.append((condition, action, delay_s))

    def cause(self, action):
        """An action that also records the time of the cause."""
        def act():
            self.cause_at, self.cause_wall = time.monotonic(), time.time()
            action()
        return act

    def first(self, condition):
        return next((e for e in self.events if condition(e.event)), None)

    def at(self, condition):
        found = self.first(condition)
        return None if found is None else found.at

    def ack_for(self, name):
        """(time, answer, windows) of the first answer to `begin(name)`, or None."""
        return next(((t, ok, windows) for t, n, ok, windows in self.acks if n == name), None)

    def kill_tree_from_outside(self):
        """The test kills the session child and its camera processes (not through the caller)."""
        parent = psutil.Process(self.session.process.pid)
        processes = parent.children(recursive=True) + [parent]
        for process in processes:
            with contextlib.suppress(psutil.Error):
                process.kill()
        # Not the session child: it is our own child, and on POSIX psutil would reap it, so its exit code is lost.
        psutil.wait_procs(processes[:-1], timeout=5)


def assert_held_until_the_end(seen):
    """No kill before the end: `out.stop` stays None at each event before `end`, and each stop of the session comes
    after `end` (the stop of the `finally` of `_run`, a no-op)."""
    assert seen.at(end) is not None
    assert all(e.stop is None for e in seen.events if not end(e.event)), [(e.event[0], e.stop) for e in seen.events]
    assert all(after_end for _, _, after_end in seen.stops), seen.stops


def assert_clean_close(seen, label, log):
    """The session sent `"on"` from step 5 and `closing`, and the close ran to its end; one `"auto"` set before the
    close."""
    assert seen.first(on(label)) is not None and seen.first(closing) is not None
    assert seen.driven.clean and seen.driven.windows == set()
    closed_wall = seen.first(closing).wall
    assert [values for t, values in focus_sets(log) if t < closed_wall] == [WRITE, AUTO], focus_sets(log)


# ---------------------------------------------------------------------------
# T-CERT-276: the stops in the step
# ---------------------------------------------------------------------------

@pytest.mark.alone  # Q1584: bounds of 0.5 s to 2.6 s of real time
@pytest.mark.parametrize("cause", ["cancel", "abandon", "ctrl-c-handler", "timed-out"])
def test_t_cert_276_a_stop_cause_while_the_write_is_held(monkeypatch, tmp_path, cause):
    """T-CERT-276, held write: a cause 0.5 s into the write that waits 2 s. No kill; `out.stop` stays None up to the
    end; the `begin` of `control:autofocus` gets `False` at once and is not in `pending`; no step 3, 4 or 6; one
    `"auto"` set before the close; `"on"`; `closing`, and the close runs to its end (`clean`); phase G opens no
    camera; no cleanup row and no notice; the stop is `cancelled` (`control:autofocus` `not-run` `cancelled`) or
    `timed-out` (`prior-check-failed`); no `over-budget`. A second camera of another model that the step did not reach
    gets no focus set. The Ctrl-C case installs the handler of `command.py` and calls it, as a console Ctrl-C does
    (no real signal). The time-out case jumps the caller clock past the session limit (`JumpingClock`)."""
    command = product("skellycam.core.certify.command")
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 2, live_set_delays=HELD)
    first, second = labels(factory.device_infos())
    af, autofocus = names(first)
    cancel, abandon, clock = threading.Event(), threading.Event(), JumpingClock()
    if cause == "timed-out":
        patch_clock(monkeypatch, clock)
    actions = {"cancel": cancel.set, "abandon": abandon.set,
               "ctrl-c-handler": lambda: signal.getsignal(signal.SIGINT)(signal.SIGINT, None),
               "timed-out": lambda: setattr(clock, "offset", 1e6)}
    seen.on(begin(af), seen.cause(actions[cause]), delay_s=0.5)
    before, t0 = descendants(), time.monotonic()
    with command._cancel_on_ctrl_c(cancel) if cause == "ctrl-c-handler" else contextlib.nullcontext():
        report = child_run(tmp_path, factory, cancel=cancel, abandon=abandon)
    returned = time.monotonic()
    assert_valid_report(report)
    (asked, ok, _) = seen.ack_for(af)
    assert ok and asked < seen.cause_at < seen.at(done(af)), "the cause did not come while the write was held"
    assert row_of(report, af) == ("pass", None)
    refused_at, ok, _ = seen.ack_for(autofocus)
    assert ok is False and refused_at - seen.at(begin(autofocus)) < 0.5
    assert all(autofocus not in e.pending for e in seen.events), "the refused begin is in pending"
    assert all(not ok for t, _, ok, _ in seen.acks if t > seen.cause_at), "a check started after the cause"
    assert_held_until_the_end(seen)
    # steps 3 and 4 take at least 60 frames (2 s), step 6 at least 90 frames (3 s)
    assert seen.at(on(first)) - refused_at < 2.6 and seen.at(closing) - seen.at(on(first)) < 2.0
    assert_clean_close(seen, first, logs[0])
    assert focus_sets(logs[1]) == []
    assert seen.rechecks == [] and [factory.logs[c].opens.value for c in factory.camera_ids] == [1, 1]
    assert report["cleanup"] == [] and not report.get("notices")
    stop = {"cancel": "cancelled", "abandon": "abandoned", "ctrl-c-handler": "cancelled"}.get(cause, "timed-out")
    assert seen.driven.stop == stop
    assert row_of(report, autofocus) == ("not-run", "prior-check-failed" if cause == "timed-out" else "cancelled")
    no_over_budget(report)
    assert returned - t0 < 120 and returned - seen.cause_at < cancel_bound(2)
    assert_no_new_process(before)


def assert_closed_by_the_session(seen, factory, report):
    """9.3 [U CR29]: no kill before the end, `closing`, a clean close, no open of phase G, no cleanup row and no
    notice."""
    assert_held_until_the_end(seen)
    assert seen.first(closing) is not None and seen.driven.clean and not seen.driven.refused
    assert seen.rechecks == [] and [factory.logs[c].opens.value for c in factory.camera_ids] == [1] * len(
        factory.camera_ids)
    assert report["cleanup"] == [] and not report.get("notices")
    assert seen.driven.stop == "cancelled"


@pytest.mark.alone  # Q1584: a bound of real time
def test_t_cert_276_a_cancel_in_step_1(monkeypatch, tmp_path):
    """T-CERT-276, step 1: a cancel 1 s after the last row before the step (in step 1, or in the wait of step 2 before
    the `begin`): held (9.3 [U CR29]); the `begin` of the write gets `False`, so no write; the session closes its group
    (`clean`), and phase G opens no camera; no cleanup row and no `camera-focus-off`."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 2)
    first, second = labels(factory.device_infos())
    cancel = threading.Event()
    seen.on(done(f"{second}:time-gaps"), seen.cause(cancel.set), delay_s=1.0)
    before = descendants()
    report = child_run(tmp_path, factory, cancel=cancel)
    returned = time.monotonic()
    assert_valid_report(report)
    assert seen.cause_at is not None and seen.at(done(f"{first}:time-gaps")) < seen.cause_at
    assert seen.ack_for(names(first)[0])[1] is False
    assert focus_sets(logs[0]) == [] and focus_sets(logs[1]) == []
    assert_closed_by_the_session(seen, factory, report)
    no_over_budget(report)
    assert returned - seen.cause_at < cancel_bound(2)
    assert_no_new_process(before)


@pytest.mark.alone  # Q1584: a bound of real time
@pytest.mark.parametrize("step", [4, 6])
def test_t_cert_276_a_cancel_in_step_4_or_6(monkeypatch, tmp_path, step):
    """T-CERT-276, step 4: a cancel 1.5 s after the answer `True` to the `begin` of `control:autofocus` (step 3 is 30
    frames); step 6: a cancel 0.5 s after `"on"`. Held (9.3 [U CR29]): the steps run to the end of the check, which
    keeps its row; the next `begin` gets `False`; the session closes its group with the restore (`clean`), and phase G
    opens no camera; no cleanup row and no notice. The second camera gets no focus set. A time-out at `"on"`:
    T-CERT-288."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 2)
    first, second = labels(factory.device_infos())
    af, autofocus = names(first)
    cancel = threading.Event()
    if step == 4:
        seen.on(begin(autofocus), seen.cause(cancel.set), delay_s=1.5)
    else:
        seen.on(on(first), seen.cause(cancel.set), delay_s=0.5)
    before = descendants()
    report = child_run(tmp_path, factory, cancel=cancel)
    returned = time.monotonic()
    assert_valid_report(report)
    assert seen.ack_for(autofocus)[1] and seen.ack_for(autofocus)[0] < seen.cause_at
    assert (seen.cause_at < seen.at(on(first))) is (step == 4)
    assert [values for _, values in focus_sets(logs[0])][:2] == [WRITE, AUTO] and focus_sets(logs[1]) == []
    assert all(not ok for t, _, ok, _ in seen.acks if t > seen.cause_at), "a check started after the cause"
    assert seen.at(done(autofocus)) is not None and row_of(report, autofocus)[0] != "not-run"
    assert_closed_by_the_session(seen, factory, report)
    no_over_budget(report)
    assert returned - seen.cause_at < cancel_bound(2)
    assert_no_new_process(before)


@pytest.mark.alone  # Q1584: a close of 2 s inside a join of 3 s of real time
@pytest.mark.parametrize("where", ["held-write", "step-6"])
def test_t_cert_276_a_cancel_with_a_close_past_its_limit(monkeypatch, tmp_path, where):
    """T-CERT-276, a close past the N3 limit: the close of the first fake takes 2 s (`close_delay_s`, inside the join
    of 3 s of the product), and the close limit of the caller is patched to 0.5 s, so the close passes it. The stop at
    the limit is `grace` (9.3.1 rule 10). Held write (a refused `begin` in a window): `refused` and not `clean`, so each
    touched camera counts as running and phase G makes no `_recheck` call; `camera-not-restored` and its notice for
    each touched camera (the close facts cover none); no `camera-focus-off` (step 5 sent `"on"`). Step 6: the cancel is
    held to the next `begin` outside a window, so `refused` stays false; the stop comes in the close; phase G
    re-checks each touched camera with no step running."""
    monkeypatch.setattr(session_host, "CLOSE_BASE_S", 0.5)
    monkeypatch.setattr(session_host, "CLOSE_PER_CAMERA_S", 0.0)
    seen = Seen(monkeypatch)
    held = dict(live_set_delays=HELD) if where == "held-write" else {}
    factory, logs = fakes(tmp_path, 2, **held, close_delay_s=2.0)
    first, second = labels(factory.device_infos())
    af, autofocus = names(first)
    cancel = threading.Event()
    seen.on(begin(af) if where == "held-write" else on(first), seen.cause(cancel.set), delay_s=0.5)
    before = descendants()
    report = child_run(tmp_path, factory, cancel=cancel)
    assert_valid_report(report)
    assert focus_sets(logs[1]) == []
    assert ("camera-focus-off", "Fake camera 0") not in notices_of(report)
    stopped_at, mode, after_end = seen.stops[0]
    assert mode == "grace" and not after_end and seen.driven.stop == "cancelled" and not seen.driven.clean
    assert seen.at(closing) is not None and seen.at(closing) <= stopped_at, "the stop did not come in the close"
    if where == "held-write":
        assert seen.ack_for(autofocus)[1] is False and seen.driven.refused
        assert seen.rechecks == [] and [factory.logs[c].opens.value for c in factory.camera_ids] == [1, 1]
        assert cleanup_of(report) == [(f"release:{first}", "camera-not-restored"),
                                      (f"release:{second}", "camera-not-restored")]
        assert notices_of(report) == [("camera-not-restored", "Fake camera 0"), ("camera-not-restored", "Fake camera 1")]
    else:
        assert not seen.driven.refused
        assert seen.rechecks == [first, second], seen.rechecks
    assert_no_new_process(before)


@pytest.mark.alone  # Q1584: a stop within 1 s of real time
def test_t_cert_407_a_cancel_in_the_settings_step_closes_with_the_restore(monkeypatch, tmp_path):
    """T-CERT-407, 9.3 [U CR29]: a cancel 0.3 s after the `begin` of `<label>:settings-stick:readback`, outside a
    window. The settings step ends; the next `begin` gets `False`; no kill; the session closes its group, and the close
    sets the first "before" exposure back after the cause; the end is clean; phase G opens no camera; no cleanup
    row."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    cancel = threading.Event()
    seen.on(begin(f"{label}:settings-stick:readback"), seen.cause(cancel.set), delay_s=0.3)
    before = descendants()
    report = child_run(tmp_path, factory, cancel=cancel)
    returned = time.monotonic()
    assert_valid_report(report)
    assert seen.cause_at is not None
    assert all(not ok for t, _, ok, _ in seen.acks if t > seen.cause_at), "a check started after the cause"
    assert_closed_by_the_session(seen, factory, report)
    exposure = focus_sets(logs[0], "exposure")
    assert exposure[-1][0] > seen.cause_wall and exposure[-1][1] == [False, -6], exposure  # FOCUS_ON: the "before"
    assert returned - seen.cause_at < cancel_bound(1)
    assert_no_new_process(before)


@pytest.mark.alone  # Q1584: a stop within 1 s of real time
def test_t_cert_408_a_hold_outside_a_window_at_its_limit(monkeypatch, tmp_path):
    """T-CERT-408, 9.3, 9.3.1 rule 10: `FOCUS_RESTORE_LIMIT_S` patched to 1 s, and a cancel 0.5 s after the `begin` of
    the take (at least 3 s with no `begin`). The hold reaches its limit, and the stop is `grace`, about 1 s after the
    cause. The cameras of the running take count as running (`pending`), so phase G opens no camera, and each gets
    `release:<label>` `camera-not-restored` with its notice."""
    monkeypatch.setattr(session_host, "FOCUS_RESTORE_LIMIT_S", 1.0)
    catalog = product(CATALOG)
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 2)
    first, second = labels(factory.device_infos())
    cancel = threading.Event()
    seen.on(begin(catalog.TAKE[0]), seen.cause(cancel.set), delay_s=0.5)
    before = descendants()
    report = child_run(tmp_path, factory, cancel=cancel)
    returned = time.monotonic()
    assert_valid_report(report)
    stopped_at, mode, after_end = seen.stops[0]
    assert mode == "grace" and not after_end and 1.0 <= stopped_at - seen.cause_at < 2.0, stopped_at - seen.cause_at
    assert seen.driven.stop == "cancelled" and not seen.driven.clean and not seen.driven.refused
    assert catalog.TAKE[0] in seen.driven.pending
    assert seen.rechecks == [] and [factory.logs[c].opens.value for c in factory.camera_ids] == [1, 1]
    assert cleanup_of(report) == [(f"release:{first}", "camera-not-restored"),
                                  (f"release:{second}", "camera-not-restored")]
    assert notices_of(report) == [("camera-not-restored", "Fake camera 0"), ("camera-not-restored", "Fake camera 1")]
    assert returned - seen.cause_at < cancel_bound(2, grace=True)
    assert_no_new_process(before)


# ---------------------------------------------------------------------------
# T-CERT-277: the caller dies, and the time-outs in step 1 and step 6
# ---------------------------------------------------------------------------

def _as_the_test_fixtures():
    """In a caller process: the patches of the autouse fixtures (conftest.py) and of `media_foundation`."""
    from types import SimpleNamespace

    from skellycam.tests.certify.conftest import WORKS, rate_answer
    encoder = importlib.import_module("skellycam.core.camera.capture.encoder")
    encoder.check_quick_sync = lambda **kwargs: SimpleNamespace(**WORKS)
    encoder.check_quick_sync_rate = lambda *args, **kwargs: rate_answer()
    importlib.import_module("skellycam.core.device_detection.device_notifications").interface_links = lambda: []
    identity, run = product(IDENTITY), product(RUN)
    identity.firmware_text = lambda device: device.name
    identity.model_product = lambda device, private_terms=(): None
    identity.system_backend = lambda: "media-foundation"
    run._private_terms = lambda: ()
    run.PROGRESS_GAP_S = 0.0


def _caller_that_dies_in_the_step(factory, folder, info_path, trigger, delay_s):
    """A caller process that dies (`os._exit`) `delay_s` after the event `trigger`. Before it dies, it writes its
    pid, its processes and the wall time of its death to `info_path`, and it waits 0.5 s so that the test can open
    the handle of the session child."""
    import os
    _as_the_test_fixtures()
    run = product(RUN)
    well_formed = session_host._well_formed

    def die():
        time.sleep(delay_s)
        kids = []
        for process in psutil.Process().children(recursive=True):
            with contextlib.suppress(psutil.Error):
                kids.append(dict(pid=process.pid, created=process.create_time(), parent=process.ppid(),
                                 cmdline=" ".join(process.cmdline())))
        Path(info_path).write_text(json.dumps(dict(me=os.getpid(), kids=kids, died=time.time() + 0.5)),
                                   encoding="utf-8")
        time.sleep(0.5)
        os._exit(1)

    def spy(event, rows):
        if event == tuple(trigger):
            threading.Thread(target=die, daemon=True).start()
        return well_formed(event, rows)
    session_host._well_formed = spy
    run.run("full", devices=factory.device_infos(), source_factory=factory, **paths(Path(folder)))


class _ExitCode:
    """Windows: the exit code of a process that is not a child of the test process, through a handle opened while it
    lives. POSIX gives the exit code only to the parent (the caller, which is dead): there it is None."""

    def __init__(self, pid):
        self.handle = None
        if sys.platform == "win32":
            import _winapi
            self.handle = _winapi.OpenProcess(0x00100000 | 0x1000, False, pid)  # SYNCHRONIZE, QUERY_LIMITED_INFORMATION

    def get(self, timeout_s):
        if self.handle is None:
            return None
        import _winapi
        try:
            _winapi.WaitForSingleObject(self.handle, int(timeout_s * 1000))
            return _winapi.GetExitCodeProcess(self.handle)
        finally:
            _winapi.CloseHandle(self.handle)


@pytest.mark.alone  # Q1584: the close limit plus 2 s of real time
@pytest.mark.parametrize("where", ["step-4", "held-write"])
def test_t_cert_277_the_caller_dies_in_the_step(tmp_path, where):
    """T-CERT-277: the caller dies 1.5 s after the answer `True` to the `begin` of `control:autofocus` (step 4), or
    0.5 s into the write that waits 2 s. The session child closes its group and ends within 15 s; the fake log has the
    restore set `auto=True` after the death. Held write: the fake logs the write after the death (the hold); the
    session makes no step 5 (the kill flag is set), so the
    restore of the close of `_watch_caller` is the one `"auto"` set, and the child ends with exit code 3 (Windows
    only: on POSIX the test process cannot read the exit code of a process that is not its child)."""
    held = dict(live_set_delays=HELD) if where == "held-write" else {}
    factory, logs = fakes(tmp_path, 1, **held)
    (label,) = labels(factory.device_infos())
    af, autofocus = names(label)
    # step-4: the caller waits 0.5 s more before its death (`_caller_that_dies_in_the_step`), so the death comes 1.5 s
    # after the `begin`, inside step 4 (1 s to 2 s); 1.5 + 0.5 put it at the earliest start of step 5
    trigger, delay_s = (("begin", autofocus), 1.0) if where == "step-4" else (("begin", af), 0.5)
    info_path = tmp_path / "caller.json"
    caller = multiprocessing.get_context("spawn").Process(
        target=_caller_that_dies_in_the_step, args=(factory, str(tmp_path), str(info_path), trigger, delay_s))
    caller.start()
    deadline = time.monotonic() + 180
    while not info_path.exists() and caller.is_alive() and time.monotonic() < deadline:
        time.sleep(0.05)
    time.sleep(0.05)  # the file is written in one call; a short wait for its end
    info = json.loads(info_path.read_text(encoding="utf-8"))
    (session,) = [k for k in info["kids"] if k["parent"] == info["me"] and "spawn_main" in k["cmdline"]]
    exit_code = _ExitCode(session["pid"])
    caller.join(30)
    left = []
    try:
        while _same(session) and time.time() < info["died"] + 30:
            time.sleep(0.1)
        ended = time.time() - info["died"]
        assert ended < session_host.CALLER_GONE_CLOSE_S + 2.0, f"the session child ended {ended:.1f} s after the death"
        code = exit_code.get(5.0)
        deadline = time.monotonic() + 30
        while (left := [k for k in info["kids"] if _same(k)]) and time.monotonic() < deadline:
            time.sleep(0.2)
        assert not left, left
        sets = focus_sets(logs[0])
        assert sets and sets[0][1] == WRITE
        assert sets[-1][1] == AUTO and sets[-1][0] > info["died"], f"no restore set after the death: {sets}"
        if where == "step-4":
            assert [values for t, values in sets if t > info["died"]] == [AUTO], sets
        if where == "held-write":
            # the fake logs a set after its delay: a write logged before the death was not held over it
            assert sets[0][0] > info["died"], f"the write was not held at the death: {sets[0][0] - info['died']:.2f} s"
            assert [values for _, values in sets] == [WRITE, AUTO], "a step 5 after the death of the caller"
            assert code in (3, None) and (code is not None) == (sys.platform == "win32"), code
    finally:
        for k in left:
            with contextlib.suppress(psutil.Error):
                psutil.Process(k["pid"]).kill()


@pytest.mark.alone  # Q1584: a stop within 1 s of real time
@pytest.mark.parametrize("where", ["step-1", "step-6"])
def test_t_cert_277_a_time_out_in_step_1_or_step_6(monkeypatch, tmp_path, where):
    """T-CERT-277: the end of the time limit of the session child in step 1 (1 s after the last row before the step)
    or in step 6 (0.5 s after `"on"`); the caller clock jumps past the limit (`JumpingClock`). Both: a `grace` stop
    with no window, no `camera-focus-off`. Step 1: no focus set, phase G gives the plain open, no cleanup row from the
    step. Step 6: the fake log has the `"auto"` set of step 5; `control:autofocus` `fail` `timed-out` (`_blame`); phase
    G does not open the camera; `release:<label>` `camera-not-restored` and its notice."""
    clock = JumpingClock()
    patch_clock(monkeypatch, clock)
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    af, autofocus = names(label)
    seen.on(done(f"{label}:time-gaps") if where == "step-1" else on(label),
            seen.cause(lambda: setattr(clock, "offset", 1e6)), delay_s=1.0 if where == "step-1" else 0.5)
    before = descendants()
    report = child_run(tmp_path, factory)
    returned = time.monotonic()
    assert_valid_report(report)
    stopped_at, mode, _ = seen.stops[0]
    assert mode == "grace" and stopped_at - seen.cause_at < 1.0, "the time-out waited"
    assert seen.driven.stop == "timed-out" and seen.driven.windows == set()
    assert ("camera-focus-off", "Fake camera 0") not in notices_of(report)
    opens = factory.logs[factory.camera_ids[0]].opens.value
    if where == "step-1":
        assert seen.first(begin(af)) is None and focus_sets(logs[0]) == []
        assert seen.rechecks == [label] and opens == 2
        assert report["cleanup"] == []
    else:
        assert [values for _, values in focus_sets(logs[0])][:2] == [WRITE, AUTO]
        assert row_of(report, autofocus) == ("fail", "timed-out")
        assert seen.rechecks == [] and opens == 1
        assert cleanup_of(report) == [(f"release:{label}", "camera-not-restored")]
        assert notices_of(report) == [("camera-not-restored", "Fake camera 0")]
    assert returned - seen.cause_at < crash_bound(1)
    assert_no_new_process(before)


@pytest.mark.alone  # Q1584: a stop within 1 s of real time after "on"
def test_t_cert_277_a_time_out_in_step_4_applies_at_on(monkeypatch, tmp_path):
    """T-CERT-277, step 4 (5.4.1 item 4 (a), the end table): the caller clock jumps past the limit 1.5 s after the
    answer `True` to the `begin` of `control:autofocus`, in the window. Steps 4 and 5 run, and the `grace` stop applies
    at `"on"`, before `closing`; `control:autofocus` is in `pending`, so phase G does not open the camera:
    `camera-not-restored` and its notice, no `camera-focus-off`."""
    clock = JumpingClock()
    patch_clock(monkeypatch, clock)
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    af, autofocus = names(label)
    seen.on(begin(autofocus), seen.cause(lambda: setattr(clock, "offset", 1e6)), delay_s=1.5)
    before = descendants()
    report = child_run(tmp_path, factory)
    returned = time.monotonic()
    assert_valid_report(report)
    assert seen.ack_for(autofocus)[1] and seen.ack_for(autofocus)[0] < seen.cause_at < seen.at(on(label))
    stopped_at, mode, _ = seen.stops[0]
    assert mode == "grace" and 0 <= stopped_at - seen.at(on(label)) < 1.0, "the stop did not apply at the fact on"
    assert seen.first(closing) is None and seen.driven.stop == "timed-out"
    assert row_of(report, autofocus) == ("fail", "timed-out")  # `_blame`: the current check
    assert autofocus in seen.first(on(label)).pending and autofocus in seen.driven.pending
    assert [values for _, values in focus_sets(logs[0])][:2] == [WRITE, AUTO]
    assert seen.rechecks == [] and factory.logs[factory.camera_ids[0]].opens.value == 1
    assert cleanup_of(report) == [(f"release:{label}", "camera-not-restored")]
    assert notices_of(report) == [("camera-not-restored", "Fake camera 0")]
    assert returned - seen.cause_at < crash_bound(1)
    assert_no_new_process(before)


# ---------------------------------------------------------------------------
# T-CERT-284: a cancel in the progress call of `begin("<label>:auto-off:af")`, or inside its answer
# ---------------------------------------------------------------------------

def test_t_cert_284_a_cancel_in_the_progress_call_of_the_write(monkeypatch, tmp_path):
    """T-CERT-284 (a): out of a window: the cancel is held (9.3 [U CR29]), the `begin` gets `False`, the label is not
    in `windows`, and no kill comes; no focus set; the session closes its group (`clean`), so phase G opens no camera;
    no cleanup row and no `camera-focus-off`."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    af, _ = names(label)
    cancel = threading.Event()

    def progress(message):
        if (message.get("step") or {}).get("name") == af:
            cancel.set()
    before = descendants()
    report = child_run(tmp_path, factory, progress, cancel)
    assert_valid_report(report)
    assert seen.first(begin(af)) is not None and seen.ack_for(af)[1:] == (False, set())
    assert seen.driven.stop == "cancelled" and seen.driven.windows == set() and not seen.driven.refused
    assert_held_until_the_end(seen)
    assert focus_sets(logs[0]) == []
    assert seen.first(closing) is not None and seen.driven.clean
    assert seen.rechecks == [] and factory.logs[factory.camera_ids[0]].opens.value == 1
    assert report["cleanup"] == [] and not report.get("notices")
    assert_no_new_process(before)


def test_t_cert_284_b_a_cancel_inside_the_answer_true_of_the_write(monkeypatch, tmp_path):
    """T-CERT-284 (b): a wrapper on `session.ack(True)` of `begin("<label>:auto-off:af")` sets the cancel before it
    passes the answer on. The label is in `windows` when `ack(True)` is called; no kill before `closing`; the write and
    step 5 run; the end is clean; no `camera-focus-off`."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    af, _ = names(label)
    cancel, open_at_answer = threading.Event(), []

    def at_answer(name, ok, session):
        if name == af and ok:
            open_at_answer.append(label in _drive_out().windows)
            cancel.set()
    seen.before_ack.append(at_answer)
    before = descendants()
    report = child_run(tmp_path, factory, cancel=cancel)
    assert_valid_report(report)
    assert open_at_answer == [True], "the window was not open when the answer True left"
    assert_held_until_the_end(seen)
    assert_clean_close(seen, label, logs[0])
    assert seen.driven.stop == "cancelled" and report["cleanup"] == [] and not report.get("notices")
    assert seen.rechecks == []
    assert_no_new_process(before)


def test_t_cert_284_a_thread_session(monkeypatch, tmp_path):
    """T-CERT-284, a thread session in case (a): no write, `close_step` runs, the end is clean, no cleanup row."""
    seen = Seen(monkeypatch)
    log = tmp_path / "sets0.jsonl"
    cancel = threading.Event()
    with capture_app(monkeypatch, [focus(log)]) as app:
        (label,) = labels(app.factory.device_infos())
        af, _ = names(label)

        def progress(message):
            if (message.get("step") or {}).get("name") == af:
                cancel.set()
        report = run_with(app, tmp_path, level="full", progress=progress, cancel=cancel)
    assert_valid_report(report)
    assert seen.first(begin(af)) is not None and seen.driven.stop == "cancelled"
    assert focus_sets(log) == []
    assert seen.first(closing) is not None and seen.driven.clean
    assert report["cleanup"] == [] and not report.get("notices")


# ---------------------------------------------------------------------------
# T-CERT-286 and T-CERT-287: a KeyboardInterrupt in the caller, and a kill from outside, in step 4
# ---------------------------------------------------------------------------

@pytest.mark.alone  # Q1584: a stop within 1 s of real time
def test_t_cert_286_a_keyboard_interrupt_in_step_4(monkeypatch, tmp_path):
    """T-CERT-286: a `KeyboardInterrupt` in the caller 1.5 s after the answer `True` to the `begin` of
    `control:autofocus` (step 4), with no handler: the next read of the causes in `_drive` raises it. `run()` raises
    `KeyboardInterrupt`; the session child gets a `grace` stop at once (no wait for the window); the camera process
    ends at its heartbeat limit (before the wait of `GRACE_S` ends), and its log has the restore set `auto=True`; no
    process is left."""
    run = product(RUN)
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    _, autofocus = names(label)
    armed, raised = threading.Event(), []
    cause = run._Stops.cause

    def interrupted(stops):
        if armed.is_set() and not raised:
            raised.append((time.monotonic(), time.time()))
            raise KeyboardInterrupt
        return cause(stops)
    monkeypatch.setattr(run._Stops, "cause", interrupted)
    seen.on(begin(autofocus), armed.set, delay_s=1.5)
    before = descendants()
    with pytest.raises(KeyboardInterrupt):
        child_run(tmp_path, factory)
    returned = time.monotonic()
    (raised_at, raised_wall), = raised
    assert seen.ack_for(autofocus)[1] and seen.first(on(label)) is None, "the interrupt did not come in step 4"
    stopped_at, mode, _ = seen.stops[0]
    assert mode == "grace" and stopped_at - raised_at < 1.0
    assert returned - raised_at < session_host.GRACE_S + processes.EXIT_LIMIT_S, (
        "the camera process did not end by itself")
    sets = focus_sets(logs[0])
    assert [values for t, values in sets if t < raised_wall] == [WRITE], sets
    assert [values for t, values in sets if t >= raised_wall] == [AUTO], "no restore set after the interrupt"
    assert factory.logs[factory.camera_ids[0]].closes.value >= 1
    assert_no_new_process(before)


def test_t_cert_287_a_kill_from_outside_in_step_4(monkeypatch, tmp_path):
    """T-CERT-287: the test kills the session child and its camera process 1.5 s after the answer `True` to the
    `begin` of `control:autofocus`; the caller lives. The stop is `crashed` (`_silent_end`); `control:autofocus`
    `not-run` `crashed` with `exit_code`; phase G does not open the camera; `release:<label>` `camera-not-restored`,
    its notice and `camera-focus-off`; the run returns within the bound of 9.3."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    _, autofocus = names(label)
    seen.on(begin(autofocus), seen.cause(lambda: seen.kill_tree_from_outside()), delay_s=1.5)
    before = descendants()
    report = child_run(tmp_path, factory)
    returned = time.monotonic()
    assert_valid_report(report)
    assert seen.first(on(label)) is None and seen.driven.stop == "crashed"
    check = by_name(report)[autofocus]
    # 3.10 item 7: a row with a reason has its failure facts in `facts`
    assert (check["result"], check["reason"]) == ("not-run", "crashed") and "exit_code" in check["facts"]
    assert seen.rechecks == [] and factory.logs[factory.camera_ids[0]].opens.value == 1
    assert cleanup_of(report) == [(f"release:{label}", "camera-not-restored")]
    assert notices_of(report) == [("camera-not-restored", "Fake camera 0"), ("camera-focus-off", "Fake camera 0")]
    assert returned - seen.cause_at < crash_bound(1)
    assert_no_new_process(before)


# ---------------------------------------------------------------------------
# T-CERT-290 and T-CERT-291: the limit of a held stop, and a cause in the progress call of `control:autofocus`
# ---------------------------------------------------------------------------

@pytest.mark.alone  # Q1584: a window of 1 s of real time
def test_t_cert_290_step_5_does_not_answer_within_the_limit(monkeypatch, tmp_path):
    """T-CERT-290: a cancel 0.5 s into the held write, and step 5 that does not answer (`live_set_delays`
    `((2, 2), (3, 60))`). The stop applies at 23 s plus 1 s after the cause (a `grace` stop, 9.3.1 rule 10), with the real
    `FOCUS_RESTORE_LIMIT_S`; the label is still in `windows`, so it is in `running`, and phase G makes no `_recheck`
    call; `release:<label>` `camera-not-restored` with its notice, and `camera-focus-off`."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1, live_set_delays=((2, 2), (3, 60)))
    (label,) = labels(factory.device_infos())
    af, autofocus = names(label)
    cancel = threading.Event()
    seen.on(begin(af), seen.cause(cancel.set), delay_s=0.5)
    before = descendants()
    report = child_run(tmp_path, factory, cancel=cancel)
    assert_valid_report(report)
    assert seen.ack_for(af)[0] < seen.cause_at < seen.at(done(af))
    assert seen.ack_for(autofocus)[1] is False and seen.first(on(label)) is None
    killed_at, mode, _ = seen.stops[0]
    waited = killed_at - seen.cause_at
    limit_s = session_host.FOCUS_RESTORE_LIMIT_S
    assert mode == "grace" and limit_s <= waited < limit_s + 1.0, waited
    assert label in seen.driven.windows and seen.rechecks == []
    assert factory.logs[factory.camera_ids[0]].opens.value == 1
    assert cleanup_of(report) == [(f"release:{label}", "camera-not-restored")]
    assert notices_of(report) == [("camera-not-restored", "Fake camera 0"), ("camera-focus-off", "Fake camera 0")]
    assert_no_new_process(before)


@pytest.mark.parametrize("cause", ["cancel", "timed-out"])
def test_t_cert_291_a_cause_in_the_progress_call_of_the_autofocus_check(monkeypatch, tmp_path, cause):
    """T-CERT-291: a cancel, or the end of the time limit (`JumpingClock`), in the progress call of
    `begin("<label>:control:autofocus")`, in the window. The `begin` gets `False`; `out.stop` stays None; `current` is
    back to `<label>:auto-off:af`; no kill before `closing`; step 5 runs; the end is clean; no `camera-focus-off`.
    The time-out: `control:autofocus` `not-run` `prior-check-failed`, not `fail` `timed-out`."""
    clock = JumpingClock()
    if cause == "timed-out":
        patch_clock(monkeypatch, clock)
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1)
    (label,) = labels(factory.device_infos())
    af, autofocus = names(label)
    cancel = threading.Event()

    def progress(message):
        if (message.get("step") or {}).get("name") == autofocus:
            cancel.set() if cause == "cancel" else setattr(clock, "offset", 1e6)
    before = descendants()
    report = child_run(tmp_path, factory, progress, cancel)
    assert_valid_report(report)
    assert seen.ack_for(autofocus)[1] is False
    assert seen.first(on(label)).current == af, "current did not go back to the write check"
    assert_held_until_the_end(seen)
    assert_clean_close(seen, label, logs[0])
    assert seen.driven.stop == ("cancelled" if cause == "cancel" else "timed-out")
    assert row_of(report, autofocus) == ("not-run", "cancelled" if cause == "cancel" else "prior-check-failed")
    assert report["cleanup"] == [] and not report.get("notices")
    assert_no_new_process(before)


# ---------------------------------------------------------------------------
# T-CERT-293: the OpenCV block skips a camera still in `windows`
# ---------------------------------------------------------------------------

def test_t_cert_293_the_opencv_block_skips_a_camera_still_in_a_window(monkeypatch, tmp_path):
    """T-CERT-293, as the lane decided: a stopped run never starts the block, so the test has no cancel. Step 5 of the
    first camera gets no answer (`live_set_delays` `((3, 60),)`): the product gives up at 30 s, the camera is in
    `left` with `open-failed`, and no `"on"` comes, so its label stays in `windows`. The second camera (another model)
    is `focus-step-stopped`, not in `windows`. The block (a probe in a thread of the test process) does not create the
    first camera and probes the second; the first gets `camera-not-restored`, its notice and `camera-focus-off`."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 2, warm_up_frames=None, live_set_delays=((3, 60),))
    devices = factory.device_infos()
    first, second = labels(devices)
    probes = FakeSourceFactory([good(), good()], clock=VirtualClock(), source_class=PullFakeSource)
    created = []
    seam = dict(devices=devices, thread=True, factory=lambda config: created.append(config.camera_id) or probes(config))
    before = descendants()
    report = child_run(tmp_path, factory, opencv=seam, opencv_checks=True)
    assert_valid_report(report)
    assert seen.driven.stop is None and seen.driven.windows == {first}
    assert row_of(report, names(second)[0]) == ("not-run", "focus-step-stopped") and focus_sets(logs[1]) == []
    assert created == [devices[1].camera_id], created
    blocks = {c["device"]: c["label"] for c in report["details"]["opencv"]["cameras"]}
    skipped = blocks[product(CATALOG).device_key(devices[0])]
    rows = [c for c in report["checks"] if c["name"].startswith(skipped + ":")]
    assert rows and all((c["result"], c["reason"]) == ("not-run", "prior-failure") for c in rows), rows
    assert (f"release:{first}", "camera-not-restored") in cleanup_of(report)
    assert ("camera-not-restored", "Fake camera 0") in notices_of(report)
    assert ("camera-focus-off", "Fake camera 0") in notices_of(report)
    # The second camera is not judged here: the fake has no 1280x720 mode, so its probe is `open-failed`, and the
    # re-check of the block after the probe (at `OPENCV_BASE`) gives it `camera-wedged`.
    assert ("camera-focus-off", "Fake camera 1") not in notices_of(report)
    assert_no_new_process(before)


# ---------------------------------------------------------------------------
# T-CERT-294: the session child dies between the answer True and the write
# ---------------------------------------------------------------------------

def test_t_cert_294_a_kill_between_the_answer_true_and_the_write(monkeypatch, tmp_path):
    """T-CERT-294: a wrapper on `ack` kills the session child tree from outside after it sends `True` to
    `begin("<label>:auto-off:af")` and the fake has started the write call (the `sets` count of the fake log). The
    write of the fake waits 2 s (`live_set_delays` `((2, 2),)`), so the kill comes in the held write: the write call
    started and the fake log has no focus set. The label is in `windows`; the stop is `crashed`; phase G
    makes no `_recheck` call for the camera; `release:<label>` `camera-not-restored`, its notice and
    `camera-focus-off` (a false notice, on the safe side)."""
    seen = Seen(monkeypatch)
    factory, logs = fakes(tmp_path, 1, live_set_delays=HELD)
    (label,) = labels(factory.device_infos())
    af, _ = names(label)
    calls = factory.logs[factory.camera_ids[0]].sets  # the fake counts a set call before its delay
    at_answer, at_kill = [], []

    def before_answer(name, ok, session):
        if name == af and ok:
            at_answer.append(calls.value)

    def after_answer(name, ok, session):
        if name == af and ok:
            # the kill waits for the write call: a kill before it reaches the fake would pass with no hold
            # the 2 s hold starts when the fake counts the call, so a long wait for the call loses no strength
            deadline = time.monotonic() + 10.0
            while calls.value == at_answer[0] and time.monotonic() < deadline:
                time.sleep(0.01)
            at_kill.append(calls.value)
            seen.kill_tree_from_outside()
    seen.before_ack.append(before_answer)
    seen.after_ack.append(after_answer)
    before = descendants()
    report = child_run(tmp_path, factory)
    assert_valid_report(report)
    assert seen.ack_for(af)[1] is True
    assert at_kill == [at_answer[0] + 1] and focus_sets(logs[0]) == [], \
        f"the write was not held at the kill: calls {at_answer} -> {at_kill}, sets {focus_sets(logs[0])}"
    assert label in seen.driven.windows and seen.driven.stop == "crashed"
    assert seen.rechecks == [] and factory.logs[factory.camera_ids[0]].opens.value == 1
    assert cleanup_of(report) == [(f"release:{label}", "camera-not-restored")]
    assert notices_of(report) == [("camera-not-restored", "Fake camera 0"), ("camera-focus-off", "Fake camera 0")]
    assert_no_new_process(before)
