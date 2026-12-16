"""The plan, the steps, the choice of the cameras and the caller rules of the auto focus step of certify
(specs/certify.md 5.4.1, section 17): T-CERT-265 to T-CERT-270, T-CERT-278 to T-CERT-283, T-CERT-288,
T-CERT-299 and T-CERT-394 to T-CERT-396.

Each test uses fake sources (`skellycam/tests/capture/fake_source.py`) and the certify test seams only. No test opens
a camera. A run gives the detection result and runs the session in a thread of the test process (`capture_app`:
THREAD workers on the virtual clock, or PROCESS workers on the real clock for a hang or a stall). The backend is
`media-foundation` in each run test, so that the step is in the plan on each system.
"""

import asyncio
import importlib
import json
import queue
import sys
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.capture.fake_source import FakeSourceFactory
from skellycam.tests.certify.report_rules import camera_items, assert_valid
from skellycam.tests.certify.test_certify import by_name, good, labels, paths, run_with

RUN = importlib.import_module("skellycam.core.certify.run")
SESSION_HOST = importlib.import_module("skellycam.core.certify.session_host")
CHECK_ROWS = importlib.import_module("skellycam.core.certify.check_rows")
SESSION = importlib.import_module("skellycam.core.certify.session")
FOCUS = importlib.import_module("skellycam.core.certify.focus")
CATALOG = importlib.import_module("skellycam.core.certify.catalog")
IDENTITY = importlib.import_module("skellycam.core.camera.identity")
FOCUS_ON = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 30))
FOCUS_OFF = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 30))
AF, AUTOFOCUS = "auto-off:af", "control:autofocus"
RISK = ("The full run turns off the auto focus of each camera for a few seconds and turns it on again. If a camera "
        "stops answering at that moment, its auto focus can stay off until you press Auto in SkellyCam or replug the "
        "camera.")  # 5.4.1, the risks of the plan


@pytest.fixture(autouse=True)
def media_foundation(monkeypatch):
    monkeypatch.setattr(IDENTITY, "system_backend", lambda: "media-foundation")


def focus(**changes):
    """A fake whose focus is auto on, with a detailed pattern at each focus state: it gets the write."""
    values = dict(controls=FOCUS_ON, control_ranges=(("focus", 0, 255, 1, 30, True),), detail_by_focus=(0, 32, 8))
    values.update(changes)
    return good(**values)


def rows_of(report, label):
    """A filled check that no progress message named stands in the `not-reached` row of its camera (3.6.1)."""
    checks = by_name(report)
    return [(r["result"], r["reason"]) for r in
            (checks.get(f"{label}:{c}") or checks[f"{label}:not-reached"] for c in (AF, AUTOFOCUS))]


def focus_settings(log, before_close=True):
    """The focus sets of a fake in this process (THREAD workers), before its first close."""
    out = []
    for name, _, detail in log.events:
        if name == "close" and before_close:
            break
        if name == "set_controls" and "focus" in detail:
            out.append(detail)
    return out


class Watch:
    """The order of the session in this process: each `done` row and `begin` of the session, each focus request, the
    focus status after each scan of the step, and the facts that the caller got."""

    def __init__(self, monkeypatch, manager=None):
        self.order, self.scans, self.facts, self.begins = [], [], [], []
        done, begin, step_scan = SESSION.Session.done, SESSION.Session.begin, FOCUS.step_scan
        well_formed = SESSION_HOST._well_formed

        def on_done(session, result):
            self.order.append(("done", result["name"]))
            return done(session, result)

        def on_begin(session, name):
            self.order.append(("begin", name))
            self.begins.append(name)
            return begin(session, name)

        def on_scan(session, unit, running):
            step_scan(session, unit, running)
            self.scans.append((unit.label, session.status(unit).get("state"), FOCUS.focus_status(session, unit)))

        def on_event(event, rows):
            if isinstance(event, tuple) and len(event) == 2 and event[0] == "fact":
                self.facts.append(event[1])
            return well_formed(event, rows)
        monkeypatch.setattr(SESSION.Session, "done", on_done)
        monkeypatch.setattr(SESSION.Session, "begin", on_begin)
        monkeypatch.setattr(FOCUS, "step_scan", on_scan)
        monkeypatch.setattr(SESSION_HOST, "_well_formed", on_event)
        if manager is not None:
            self.responses = []
            create = manager.create_or_update_camera_group

            async def request(configs, *args, **kwargs):
                asked = {cid: config.focus for cid, config in configs.items() if config.focus is not None}
                if asked:
                    self.order.append(("focus", asked))
                answer = await create(configs, *args, **kwargs)
                if asked:
                    self.responses.append((asked, answer))
                return answer
            monkeypatch.setattr(manager, "create_or_update_camera_group", request)

    def asked(self):
        return [asked for kind, asked in self.order if kind == "focus"]

    def on(self, label):
        return ("focus", (label, "on")) in self.facts


def full_run(monkeypatch, tmp_path, scripts, devices=None, workers="thread", prepare=None):
    with capture_app(monkeypatch, scripts, workers=workers,
                     warm_up_frames=20 if workers == "process" else None) as app:
        found = devices(app.factory.device_infos()) if devices else app.factory.device_infos()
        out = SimpleNamespace(labels=labels(found), ids=app.factory.camera_ids, app=app,
                              watch=Watch(monkeypatch, app.manager))
        if prepare is not None:
            prepare(app, out)
        out.report = run_with(app, tmp_path, level="full", devices=found)
        out.logs = [app.factory.logs[cid] for cid in app.factory.camera_ids]
    assert_valid(out.report)
    out.checks = by_name(out.report)
    return out


# ---------------------------------------------------------------------------
# T-CERT-265: the plan
# ---------------------------------------------------------------------------

LOGITECH, RAZER = 0x046D, 0x1532
C922, C930E, KIYO_PRO = 0x085C, 0x0843, 0x0E05


def plan_devices():
    """A Kiyo Pro listed first, a C922, a second C922, and a C930e (fake detection results; no camera)."""
    factory = FakeSourceFactory([good(), good(), good(), good()])
    ids = [(RAZER, KIYO_PRO), (LOGITECH, C922), (LOGITECH, C922), (LOGITECH, C930E)]
    return [d.model_copy(update=dict(vendor_id=v, product_id=p)) for d, (v, p) in zip(factory.device_infos(), ids)]


@pytest.mark.parametrize("backend", ["media-foundation", "v4l2", "avfoundation"])
@pytest.mark.parametrize("level", ["quick", "full"])
def test_t_cert_265_the_plan(monkeypatch, tmp_path, backend, level):
    """T-CERT-265: full on `media-foundation`: both focus checks for the first unit of each model only, after the take
    and clock rows and before `live-at-close`, the Kiyo Pro pair last; `total` counts them; `details.limits` and the
    risk sentence. Full on the OpenCV source of Linux and macOS, and quick: none of it."""
    monkeypatch.setattr(IDENTITY, "system_backend", lambda: backend)
    devices = plan_devices()
    options = {k: v for k, v in paths(tmp_path).items() if k != "recording_folder"}
    plan = RUN.plan(level, devices=devices, private_terms=(), **options)
    checks = plan["details"]["checks"]
    kiyo, c922, second, c930e = [lab for lab, _, _ in IDENTITY.camera_units(devices, backend, ())]
    focus_rows = [n for n in checks if n.endswith(f":{AF}") or n.endswith(f":{AUTOFOCUS}")]
    if level == "quick" or backend != "media-foundation":
        assert focus_rows == [] and RISK not in plan["risks"] and "limits" not in plan["details"]
        return
    assert focus_rows == [f"{lab}:{c}" for lab in (c922, c930e, kiyo) for c in (AF, AUTOFOCUS)]
    assert plan["total"] == len(checks)
    first, last = checks.index(focus_rows[0]), checks.index(focus_rows[-1])
    assert max(i for i, n in enumerate(checks) if ":records:" in n or ":time-gaps" in n) < first
    assert min(i for i, n in enumerate(checks) if n.endswith(":live-at-close")) > last
    assert plan["details"]["limits"] == {"sharpness_floor": 100, "sharpness_ratio_min": 0.8}
    assert RISK in plan["risks"]
    assert not any(n.startswith(second + ":auto-off") for n in checks)


# ---------------------------------------------------------------------------
# T-CERT-266, T-CERT-267: the steps and the flag
# ---------------------------------------------------------------------------

def item_and_gate(out):
    model = out.labels[0].rsplit(".", 1)[0]
    gate = {n: (r["result"], r["reason"]) for n, r in out.checks.items() if n.startswith(f"{model}:gate")}
    return [item["result"] for item in camera_items(out.report)], gate


def without_step(out):
    """The summary item and the gate that the rows give with the two focus rows left out (one model, one unit). A
    second run in the same test is not used: the take of a second `capture_app` in one test does not finish."""
    label, model = out.labels[0], out.labels[0].rsplit(".", 1)[0]
    unit = {n: r for n, r in out.checks.items() if n.startswith(label + ":")
            and not n.endswith(f":{AF}") and not n.endswith(f":{AUTOFOCUS}")}
    gate = {r["name"]: (r["result"], r["reason"]) for r in CATALOG.gate_rows(model, [unit], "Fake camera 0")}
    return [CATALOG.item_result([unit])], gate


def test_t_cert_266_the_steps(monkeypatch, tmp_path):
    """T-CERT-266: `auto-off:af` `pass` with `focus_value` 30 only; `control:autofocus` `pass` with the flag and the
    four numbers, each with at most 4 significant digits, and no ratio key; exactly two focus sets in the step,
    `auto=False, value=30` then `auto=True`, and no exposure or gain set in the step; the state stays `ready`; the
    status ends `auto: true`; no cleanup row and no notice; the summary item and the gate as with no write."""
    out = full_run(monkeypatch, tmp_path, [focus()])
    label = out.labels[0]
    af, autofocus = out.checks[f"{label}:{AF}"], out.checks[f"{label}:{AUTOFOCUS}"]
    assert (af["result"], af["numbers"]) == ("pass", {"focus_value": 30})
    assert autofocus["result"] == "pass"
    numbers = autofocus["numbers"]
    assert set(numbers) == {"focus_read_true", "sharpness_auto", "sharpness_off", "sharpness_auto_again", "luma_mean"}
    assert numbers["focus_read_true"] is None or isinstance(numbers["focus_read_true"], bool)
    for key in ("sharpness_auto", "sharpness_off", "sharpness_auto_again", "luma_mean"):
        assert numbers[key] == float(f"{numbers[key]:.4g}"), key
    sets = focus_settings(out.logs[0])
    assert [(s["focus"].auto, s["focus"].value) for s in sets] == [(False, 30), (True, None)]
    events = [e for e in out.logs[0].events if e[0] == "set_controls"]
    first = next(i for i, e in enumerate(events) if "focus" in e[2])
    last = max(i for i, e in enumerate(events) if "focus" in e[2] and e[2]["focus"].auto)
    assert not [e for e in events[first:last + 1] if {"exposure", "gain"} & set(e[2])]
    states = [state for lab, state, _ in out.watch.scans if lab == label]
    assert states and set(states) == {"ready"}
    assert out.watch.scans[-1][2]["auto"] is True and out.watch.on(label)
    assert out.report["cleanup"] == [] and not out.report.get("notices")
    assert item_and_gate(out) == without_step(out) and item_and_gate(out)[0] == ["pass"]


@pytest.mark.parametrize("case, blurs, fault, flag", [
    ("a", (0, 32, 0), (), False),
    ("c", (0, 32, 32), (), None),
    ("d", (0, 32, 0), (((("focus", 30),), 2, "error"),), None)])
def test_t_cert_267_the_flag(monkeypatch, tmp_path, case, blurs, fault, flag):
    """T-CERT-267 (a), (c), (d): `control:autofocus` `pass`; `focus_read_true` false, null, null; in (d) the
    `"auto"` change fails, so `sharpness_auto_again` is null; no `fail` row; the summary item and the gate do not
    change."""
    out = full_run(monkeypatch, tmp_path, [focus(detail_by_focus=blurs, set_faults=fault)])
    row = out.checks[f"{out.labels[0]}:{AUTOFOCUS}"]
    assert row["result"] == "pass" and row["numbers"]["focus_read_true"] is flag
    assert (row["numbers"]["sharpness_auto_again"] is None) == (case == "d")
    assert not [c for c in out.report["checks"] if c["result"] == "fail"]
    assert item_and_gate(out) == without_step(out) and item_and_gate(out)[0] == ["pass"]


def test_t_cert_267_b_the_flag_at_the_ratio():
    """T-CERT-267 (b): B at exactly 0.8 of A, C equal to A, gives true (the rule of the flag, with no image)."""
    assert FOCUS.focus_read_true(1000.0, 800.0, 1000.0) is True
    assert FOCUS.focus_read_true(1000.0, 799.9, 1000.0) is False
    assert FOCUS.focus_read_true(1000.0, 900.0, 799.9) is None
    assert FOCUS.focus_read_true(1000.0, 900.0, None) is None


# ---------------------------------------------------------------------------
# T-CERT-268 to T-CERT-270: the cameras that get no write
# ---------------------------------------------------------------------------

def test_t_cert_268_a_camera_found_with_no_auto_focus_to_restore(monkeypatch, tmp_path):
    """T-CERT-268: auto off with `auto_supported` true; auto off with `auto_supported` false; `min` equal to `max`;
    auto on with `auto_supported` false; auto on with no range; auto off at the open and on from a frame after the
    take (`focus_before_auto` false). Each gets `not-run` on both checks with no number, and no focus set in the run."""
    scripts = [
        focus(controls=FOCUS_OFF),
        focus(controls=FOCUS_OFF, control_ranges=(("focus", 0, 255, 1, 30, False),)),
        focus(control_ranges=(("focus", 30, 30, 1, 30, True),)),
        focus(control_ranges=(("focus", 0, 255, 1, 30, False),)),
        focus(control_ranges=()),
        focus(controls=FOCUS_OFF, control_at_frame=(("focus", True, 30, 150),))]
    out = full_run(monkeypatch, tmp_path, scripts)
    reasons = ["auto-off-as-found", "no-auto-focus", "no-auto-focus", "no-auto-focus", "no-auto-focus",
               "auto-off-as-found"]
    for label, reason in zip(out.labels, reasons):
        assert rows_of(out.report, label) == [("not-run", reason)] * 2, label
        assert all("numbers" not in out.checks[f"{label}:{c}"] for c in (AF, AUTOFOCUS))
    assert out.watch.scans == []  # no camera got to step 1
    for log in out.logs:
        assert focus_settings(log, before_close=False) == []
    assert out.logs[5].frames and max(out.logs[5].frames) > 150  # the late change came before the step


def test_t_cert_269_a_camera_with_no_focus_to_write(monkeypatch, tmp_path):
    """T-CERT-269: no focus control; a source factory with `takes_focus_gain` false; a status with focus value null;
    `skip_before` focus. `control-absent`, `focus-not-settable`, `no-focus-value` after step 1,
    `focus-before-unknown`; no focus set and no `begin` of a focus check in each case."""
    scripts = [
        focus(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", False, False, 0))),
        focus(takes_focus_gain=False),
        focus(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, None))),
        focus(skip_before=("focus",))]
    out = full_run(monkeypatch, tmp_path, scripts)
    reasons = ["control-absent", "focus-not-settable", "no-focus-value", "focus-before-unknown"]
    for label, reason in zip(out.labels, reasons):
        assert rows_of(out.report, label) == [("not-run", reason)] * 2, label
    assert [lab for lab, _, _ in out.watch.scans] and {lab for lab, _, _ in out.watch.scans} == {out.labels[2]}
    assert not [b for b in out.watch.begins if AF in b or AUTOFOCUS in b]
    for log in out.logs:
        assert focus_settings(log, before_close=False) == []


def test_t_cert_299_a_camera_with_no_auto_focus_before_the_settable_row(monkeypatch, tmp_path):
    """T-CERT-299 (3.8 item 5): with `takes_focus_gain` false, `auto_supported` false and `min` equal to `max` give
    `no-auto-focus`, and a range with auto focus, or no range, gives `focus-not-settable`. With it true: `no-auto-focus`,
    `no-auto-focus`, the steps of T-CERT-266, `no-auto-focus`. No focus set and no `begin` of a focus check, except
    for the camera that gets the steps."""
    ranges = [(("focus", 0, 255, 1, 30, False),), (("focus", 30, 30, 1, 30, True),), (("focus", 0, 255, 1, 30, True),),
              ()]
    scripts = [focus(takes_focus_gain=takes, control_ranges=r) for takes in (False, True) for r in ranges]
    out = full_run(monkeypatch, tmp_path, scripts)
    reasons = ["no-auto-focus", "no-auto-focus", "focus-not-settable", "focus-not-settable",
               "no-auto-focus", "no-auto-focus", None, "no-auto-focus"]
    steps = out.labels[6]
    for label, reason, log in zip(out.labels, reasons, out.logs):
        if reason is None:
            af = out.checks[f"{label}:{AF}"]
            assert (af["result"], af["numbers"]) == ("pass", {"focus_value": 30})
            assert out.checks[f"{label}:{AUTOFOCUS}"]["result"] == "pass"
            continue
        assert rows_of(out.report, label) == [("not-run", reason)] * 2, label
        assert focus_settings(log, before_close=False) == [], label
    assert [(s["focus"].auto, s["focus"].value) for s in focus_settings(out.logs[6])] == [(False, 30), (True, None)]
    assert {b.rsplit(":", 2)[0] for b in out.watch.begins if AF in b or AUTOFOCUS in b} == {steps}


@pytest.mark.parametrize("case, script, reason", [
    ("flat", dict(detail_by_focus=()), "too-little-detail"),
    ("dark", dict(detail_by_focus=(), brightness=((-7, 10), (-8, 10))), "too-dark"),
    ("bright", dict(detail_by_focus=(), brightness=((-7, 245), (-8, 245))), "too-bright"),
    ("no-decode", {}, "no-frame")])
def test_t_cert_270_the_scene(monkeypatch, tmp_path, case, script, reason):
    """T-CERT-270: a flat grey image, a dark image, a bright image, payloads that do not decode: both checks
    `not-run` with the reason of the scene; `control:autofocus` holds `luma_mean` and `sharpness_auto` where step 1
    measured them; no focus set."""
    if case == "no-decode":
        monkeypatch.setattr(FOCUS, "gray_eighth", lambda payload: None)
    out = full_run(monkeypatch, tmp_path, [focus(**script)])
    label = out.labels[0]
    assert rows_of(out.report, label) == [("not-run", reason)] * 2
    numbers = out.checks[f"{label}:{AUTOFOCUS}"].get("numbers")
    if case == "no-decode":
        assert numbers is None
    else:
        assert set(numbers) == {"sharpness_auto", "luma_mean"}
        assert numbers["sharpness_auto"] < 100 if case == "flat" else numbers["luma_mean"] is not None
    assert "numbers" not in out.checks[f"{label}:{AF}"]
    assert focus_settings(out.logs[0], before_close=False) == []


# ---------------------------------------------------------------------------
# T-CERT-278 to T-CERT-282: the order, the cameras of the step, the value of the write
# ---------------------------------------------------------------------------

@pytest.mark.certify_slow
def test_t_cert_278_one_camera_at_a_time_the_kiyo_pro_last(monkeypatch, tmp_path):
    """T-CERT-278: three models with focus auto on, the Kiyo Pro listed first: its focus sets come after the sets of
    each other camera; one camera at a time has focus off; no set while the step of another camera runs; no focus
    set before the rows of the take end."""
    kiyo = lambda devices: [devices[0].model_copy(update=dict(vendor_id=RAZER, product_id=KIYO_PRO)), *devices[1:]]  # noqa: E731
    out = full_run(monkeypatch, tmp_path, [focus(), focus(), focus()], devices=kiyo)
    asked = [(next(iter(a)), next(iter(a.values()))) for a in out.watch.asked()]
    ids = out.ids
    assert asked == [(ids[1], 30), (ids[1], "auto"), (ids[2], 30), (ids[2], "auto"), (ids[0], 30), (ids[0], "auto")]
    order = out.watch.order
    first_focus = next(i for i, (kind, _) in enumerate(order) if kind == "focus")
    take_done = max(i for i, (kind, name) in enumerate(order) if kind == "done"
                    and (":records:" in name or ":time-gaps" in name or name.startswith("group:take")))
    assert take_done < first_focus
    for i, j in ((1, 2), (2, 0)):  # each later camera: its first set after the last set of the one before
        before = [t for name, t, d in out.logs[i].events if name == "set_controls" and "focus" in d][:2]
        after = [t for name, t, d in out.logs[j].events if name == "set_controls" and "focus" in d][:2]
        assert len(before) == len(after) == 2 and before[-1] <= after[0]
    for label in out.labels:
        assert rows_of(out.report, label) == [("pass", None)] * 2


def until_taking(arm):
    """A `prepare` that runs `arm(out)` when the take starts."""
    def prepare(app, out):
        start = app.manager.start_recording_all_groups

        async def starting(*args, **kwargs):
            arm(out)
            return await start(*args, **kwargs)
        app.manager.start_recording_all_groups = starting
    return prepare


@pytest.mark.certify_slow
def test_t_cert_279_cameras_that_failed_earlier(monkeypatch, tmp_path):
    """T-CERT-279: a camera that hung in the take: `prior-failure`; one that stalled in the take:
    `prior-check-failed`; one that failed `settings-stick:readback` and a `too_slow` camera: the step runs, and both
    checks `pass`. No focus set on the first two cameras. In the run of today a camera that is `too_slow` at the
    take leaves the group (`take_step`), and nothing later starts a rate check, so the test gives the fourth camera
    the state `too_slow` in its status from the start of the step (the rule of the step, not a product state)."""
    logs = [tmp_path / f"sets{i}.jsonl" for i in range(4)]
    scripts = [focus(hang_at="set_controls", hang_s=1.5, set_log=str(logs[0])),
               focus(on_arm="stall", set_log=str(logs[1])),
               focus(set_faults=(((("exposure", -8),), 1, "readback:exposure=-7"),), set_log=str(logs[2])),
               focus(set_log=str(logs[3]))]

    def arm(out):
        out.logs_now = [out.app.factory.logs[cid] for cid in out.ids]
        out.logs_now[0].arm_hang()
        out.logs_now[1].arm()
    status, step = SESSION.Session.status, FOCUS.focus_step

    def slow_status(session, unit):
        found = status(session, unit)
        if getattr(session, "in_step", False) and unit.label == slow and found.get("state") == "ready":
            found = {**found, "state": "too_slow"}
        return found

    async def in_step(session):
        session.in_step = True
        return await step(session)
    monkeypatch.setattr(SESSION.Session, "status", slow_status)
    monkeypatch.setattr(FOCUS, "focus_step", in_step)
    slow = labels(FakeSourceFactory(scripts).device_infos())[3]
    out = full_run(monkeypatch, tmp_path, scripts, workers="process", prepare=until_taking(arm))
    hung, stalled, readback, slow = out.labels
    assert "hung" in [c["reason"] for c in out.report["checks"] if c["name"].startswith(hung + ":")]
    assert "stalled" in [c["reason"] for c in out.report["checks"] if c["name"].startswith(stalled + ":")]
    assert out.checks[f"{readback}:settings-stick:readback"]["result"] == "fail"
    assert rows_of(out.report, hung) == [("not-run", "prior-failure")] * 2
    assert rows_of(out.report, stalled) == [("not-run", "prior-check-failed")] * 2
    assert rows_of(out.report, readback) == [("pass", None)] * 2
    assert [state for lab, state, _ in out.watch.scans if lab == slow][0] == "too_slow"
    assert rows_of(out.report, slow) == [("pass", None)] * 2
    for path in logs[:2]:
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        assert not [line for line in lines if "focus" in json.loads(line)["changes"]]


@pytest.mark.certify_slow
def test_t_cert_280_another_camera_stalls_in_the_step(monkeypatch, tmp_path):
    """T-CERT-280: the second model stalls during step 4 of the first: its B1 row is on its own `live-at-close`, not
    on its `auto-off:af`; its focus checks are `prior-check-failed` with no focus set; the stop rule does not fire,
    and the first camera gets its two rows and its restore."""
    def prepare(app, out):
        begin = SESSION.Session.begin

        def on_begin(session, name):
            begin(session, name)
            if name.endswith(AUTOFOCUS):  # steps 3 and 4 come next
                app.factory.logs[out.ids[1]].arm()
        monkeypatch.setattr(SESSION.Session, "begin", on_begin)
    logs = [tmp_path / "sets0.jsonl", tmp_path / "sets1.jsonl"]
    out = full_run(monkeypatch, tmp_path, [focus(set_log=str(logs[0])), focus(on_arm="stall", set_log=str(logs[1]))],
                   workers="process", prepare=prepare)
    first, second = out.labels
    assert rows_of(out.report, first) == [("pass", None)] * 2
    assert out.watch.on(first)
    assert (out.checks[f"{second}:live-at-close"]["result"], out.checks[f"{second}:live-at-close"]["reason"]) == (
        "fail", "stalled")
    assert rows_of(out.report, second) == [("not-run", "prior-check-failed")] * 2
    assert "focus" not in logs[1].read_text(encoding="utf-8")


def test_t_cert_281_the_value_of_the_write(monkeypatch, tmp_path):
    """T-CERT-281 case 1: the focus value moves from 30 to 34 in step 1: the write uses 34, the value of the status
    read after step 1. Case 2: the status gives 31 on a range with step 2: `focus_value` 32, the response has
    `control_value_clamped`, and `auto-off:af` `pass` with a read-back of 32."""
    def prepare(app, out):
        measure = FOCUS.measure
        moved = []

        async def on_measure(session, unit):
            if unit.camera_id == out.ids[0] and not moved:  # the lens moves in step 1 (auto focus on)
                moved.append(1)
                app.factory.sources[out.ids[0]].drift(focus=34)
            return await measure(session, unit)
        monkeypatch.setattr(FOCUS, "measure", on_measure)
    scripts = [focus(),
               focus(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 31)),
                     control_ranges=(("focus", 0, 254, 2, 30, True),), product_id=7)]
    out = full_run(monkeypatch, tmp_path, scripts, prepare=prepare)
    moved, clamped = out.labels
    assert out.watch.asked()[0] == {out.ids[0]: 34}
    assert out.checks[f"{moved}:{AF}"]["numbers"] == {"focus_value": 34}
    assert {out.ids[1]: 31} in out.watch.asked()
    response = next(answer for asked, answer in out.watch.responses if asked == {out.ids[1]: 31})
    assert "control_value_clamped" in str(response)
    assert (out.checks[f"{clamped}:{AF}"]["result"], out.checks[f"{clamped}:{AF}"]["numbers"]) == (
        "pass", {"focus_value": 32})


def test_t_cert_282_step_5_after_a_read_back_that_stays_auto(monkeypatch, tmp_path):
    """T-CERT-282: the read-back gives focus `auto: true` after the write: `fail` `auto-not-off`; one request with
    `focus: "auto"` after the write and before the close; `"on"`; no `camera-focus-off`; the next model stopped."""
    def prepare(app, out):
        close = app.manager.close_all_camera_groups

        async def closing(*args, **kwargs):
            out.watch.order.append(("close", None))
            return await close(*args, **kwargs)
        app.manager.close_all_camera_groups = closing
    out = full_run(monkeypatch, tmp_path, [focus(reports_auto=("focus",)), focus()], prepare=prepare)
    first, second = out.labels
    assert out.checks[f"{first}:{AF}"]["reason"] == "auto-not-off"
    kinds = [(kind, value) for kind, value in out.watch.order if kind in ("focus", "close")]
    first_close = kinds.index(("close", None))  # the app closes its groups again at its end
    assert kinds[:first_close + 1] == [("focus", {out.ids[0]: 30}), ("focus", {out.ids[0]: "auto"}), ("close", None)]
    assert out.watch.on(first)
    assert not [n for n in out.report.get("notices", []) if n["code"] == "camera-focus-off"]
    assert rows_of(out.report, second) == [("not-run", "focus-step-stopped")] * 2


def test_t_cert_282_b_step_5_after_an_error_in_step_4(monkeypatch, tmp_path):
    """Safety property (b): an unexpected error in measure B, after the answered write: step 5 still sends
    `focus: "auto"` before the close, the caller gets `"on"`, and then the error ends the session [6NQA 7]."""
    measure, calls = FOCUS.measure, []

    async def failing(session, unit):
        calls.append(unit.label)
        if len(calls) == 2:  # measure A is call 1; measure B is call 2
            raise RuntimeError("an error in measure B")
        return await measure(session, unit)
    monkeypatch.setattr(FOCUS, "measure", failing)

    def prepare(app, out):
        close = app.manager.close_all_camera_groups

        async def closing(*args, **kwargs):
            out.watch.order.append(("close", None))
            return await close(*args, **kwargs)
        app.manager.close_all_camera_groups = closing
    out = full_run(monkeypatch, tmp_path, [focus()], prepare=prepare)
    label = out.labels[0]
    kinds = [(kind, value) for kind, value in out.watch.order if kind in ("focus", "close")]
    assert len(calls) == 2 and kinds[:2] == [("focus", {out.ids[0]: 30}), ("focus", {out.ids[0]: "auto"})], kinds
    assert out.watch.on(label)
    assert not [n for n in out.report.get("notices", []) if n["code"] == "camera-focus-off"]


def test_t_cert_282_c_no_step_5_when_the_scan_after_the_write_raises(monkeypatch, tmp_path):
    """Safety property (b): the scan after the answered write raises, and the scan before step 5 raises too: the
    camera is not checked, so step 5 sends no `focus: "auto"` before the close; `camera-focus-off` comes only when
    the close did not confirm auto focus on [6NQA 9]."""
    scan, raises = SESSION.Session.scan, []

    def failing(session, *args, **kwargs):
        if raises:
            raises.pop()
            raise RuntimeError("an error in the scan")
        return scan(session, *args, **kwargs)
    monkeypatch.setattr(SESSION.Session, "scan", failing)

    def prepare(app, out):
        done = SESSION.Session.done  # the one of `Watch`

        def on_done(session, result):
            if result["name"].endswith(":" + AF) and result["result"] == "pass":
                raises.extend([True, True])  # the scan of step 3 and the scan before step 5
            return done(session, result)
        monkeypatch.setattr(SESSION.Session, "done", on_done)
        close = app.manager.close_all_camera_groups

        async def closing(*args, **kwargs):
            out.watch.order.append(("close", None))
            return await close(*args, **kwargs)
        app.manager.close_all_camera_groups = closing
    out = full_run(monkeypatch, tmp_path, [focus()], prepare=prepare)
    label = out.labels[0]
    kinds = [(kind, value) for kind, value in out.watch.order if kind in ("focus", "close")]
    assert raises == [] and kinds[:2] == [("focus", {out.ids[0]: 30}), ("close", None)], kinds
    focus_off = [n for n in out.report.get("notices", []) if n["code"] == "camera-focus-off"]
    assert bool(focus_off) == (not out.watch.on(label))


@pytest.mark.alone  # Q1584: each wait is just under its real limit
@pytest.mark.certify_slow
def test_t_cert_283_each_wait_just_under_its_limit(monkeypatch, tmp_path):
    """T-CERT-283: each frame wait and each apply just under its limit: the step ends within the sum of the limits
    plus 2 s, with no `timed-out`, and step 5 runs. The limits are scaled by 1/10 (0.5 s and 3.5 s) to keep the test
    short; the waits of 2.2 s and 1.1 s stay."""
    monkeypatch.setattr(FOCUS, "FOCUS_WAIT_S", 0.5)
    monkeypatch.setattr(FOCUS, "FOCUS_APPLY_LIMIT_S", 3.5)
    y, x = np.indices((60, 80))
    image = np.where((x // 4 + y // 4) % 2, 168, 88).astype(np.uint8)  # sharpness far above the floor

    async def slow_frames(session, unit, usable, most, limit_s=None):
        await asyncio.sleep(0.48)
        return [image] * usable
    monkeypatch.setattr(FOCUS, "next_frames", slow_frames)
    times = {}

    def prepare(app, out):
        create, focus_camera = app.manager.create_or_update_camera_group, FOCUS.focus_camera

        async def slow(configs, *args, **kwargs):
            if any(c.focus is not None for c in configs.values()):
                await asyncio.sleep(3.4)
            return await create(configs, *args, **kwargs)
        app.manager.create_or_update_camera_group = slow

        async def timed(session, unit, *names):
            times["start"] = time.monotonic()
            try:
                return await focus_camera(session, unit, *names)
            finally:
                times["end"] = time.monotonic()
        monkeypatch.setattr(FOCUS, "focus_camera", timed)
    out = full_run(monkeypatch, tmp_path, [focus()], prepare=prepare)
    limit = 5 * 0.5 + 2 * 3.5 + FOCUS.FOCUS_READ_WAIT_S + FOCUS.CONTROL_READ_S
    assert times["end"] - times["start"] <= limit + 2.0
    assert not [c for c in out.report["checks"] if c["reason"] == "timed-out"]
    assert out.watch.on(out.labels[0]) and rows_of(out.report, out.labels[0]) == [("pass", None)] * 2


def test_t_cert_283_the_deadline_grows_for_each_camera_of_the_step():
    """T-CERT-283: `_drive` gets a deadline 120 s later for each answer True to `begin("<label>:auto-off:af")`: a
    deadline that passes in the window does not stop the run after `"on"`."""
    session = Scripted([("begin", "cam.0:auto-off:af"), ("wait", 0.6), ("fact", ("focus", ("cam.0", "on"))),
                        ("wait", 0.4), ("end", None)])
    out = SESSION_HOST._drive(session, {"cam.0:auto-off:af": None}, RUN._Progress(None, "full"), RUN._Stops(None, None),
                              time.monotonic() + 0.3, "timed-out")
    assert out.stop is None and session.acked == [True]


class SlowProgress(RUN._Progress):
    """The progress call of the first `running` message takes `delay` seconds (a slow UI)."""

    def __init__(self, delay):
        super().__init__(None, "full")
        self.delay = delay

    def send(self, kind, *args, **kwargs):
        if kind == "running" and self.delay:
            time.sleep(self.delay)
            self.delay = 0
        return super().send(kind, *args, **kwargs)


def test_t_cert_283_a_deadline_that_passes_just_before_the_begin():
    """The deadline passes in the progress call of `begin("<label>:auto-off:af")`: no answer True, no window, no
    added time, and the time-out applies at once [6NQA 8]."""
    session = Scripted([("begin", "cam.0:auto-off:af"), ("wait", 1.0), ("end", None)])
    session.alive()
    out = SESSION_HOST._drive(session, {"cam.0:auto-off:af": None}, SlowProgress(0.4), RUN._Stops(None, None),
                              time.monotonic() + 0.2, "timed-out")
    assert True not in session.acked and out.windows == set() and out.pending == []
    assert out.stop == "timed-out" and session.stops == ["grace"]
    rows = {"cam.0:auto-off:af": None}  # `_blame` does not blame the check that did not start [6NQA 9]
    CHECK_ROWS._blame(rows, {}, out, [SimpleNamespace(label="cam.0", base=None)], None)
    assert out.current is None and rows["cam.0:auto-off:af"] is None  # `_fill` gives `not-run` `prior-check-failed`


def test_t_cert_283_a_repeated_begin_adds_no_time(monkeypatch):
    """A second `begin` of the same `auto-off:af` does not grow the deadline again [6NQA 8]: with 0.5 s for each
    camera, the time-out comes 0.5 s after the first deadline, not 1 s after it."""
    monkeypatch.setattr(SESSION_HOST, "FOCUS_STEP_S", 0.5)
    session, out = drive([("begin", "c:auto-off:af"), ("begin", "c:auto-off:af"), ("fact", ("focus", ("c", "on"))),
                          ("wait", 0.9), ("end", None)], limit=0.1)
    assert session.acked[:2] == [True, True]
    assert out.stop == "timed-out" and session.stops == ["grace"]


# ---------------------------------------------------------------------------
# T-CERT-288: the fact and the caller
# ---------------------------------------------------------------------------

class Scripted:
    """A session of `_drive` with a script: events, and ("wait", seconds) or ("until", callable) between them. `ack`
    records each answer with the windows of the caller at that time."""

    def __init__(self, script):
        self.events, self.acked, self.windows_at_ack, self.stops = queue.Queue(), [], [], []
        self.put_at, self.stop_at = [], []  # (event, time) of each event; the time of each stop
        self.thread = threading.Thread(target=self._feed, args=(script,), daemon=True)
        self.started = False

    def _feed(self, script):
        for item in script:
            if item[0] == "wait":
                time.sleep(item[1])
            elif item[0] == "until":
                deadline = time.monotonic() + 10
                while not item[1]() and time.monotonic() < deadline:
                    time.sleep(0.01)
            else:
                self.put_at.append((item, time.monotonic()))
                self.events.put(item)

    def ack(self, ok):
        self.acked.append(ok)
        self.windows_at_ack.append(set(sys._getframe(1).f_locals["out"].windows))

    def stop(self, mode="kill"):
        self.stops.append(mode)
        self.stop_at.append(time.monotonic())

    def alive(self):
        if not self.started:
            self.started = True
            self.thread.start()
        return self.thread.is_alive() or not self.events.empty()

    def remember(self):
        self.alive()


def drive(script, cause=None, limit=None, rows=None):
    session = Scripted(script)
    session.alive()
    stops = RUN._Stops(cause, None)
    names = rows or ["c:auto-off:af", "c:control:autofocus", "c:live-at-close", "d:auto-off:af"]
    out = SESSION_HOST._drive(session, {n: None for n in names}, RUN._Progress(None, "full"), stops,
                              time.monotonic() + (limit or 60), "timed-out")
    return session, out


def done(name):
    return ("done", {"name": name, "result": "pass", "reason": None})


def test_t_cert_288_the_fact_is_well_formed():
    rows = {"x": None}
    assert SESSION_HOST._well_formed(("fact", ("focus", ("cam0", "on"))), rows)
    for item in (("cam0", "written"), ("cam0", "other"), "cam0"):
        assert not SESSION_HOST._well_formed(("fact", ("focus", item)), rows)


def test_t_cert_288_the_window_opens_before_the_answer_and_closes_at_on():
    session, out = drive([("begin", "c:auto-off:af"), done("c:auto-off:af"), ("begin", "c:control:autofocus"),
                          ("fact", ("focus", ("c", "on"))), ("end", None)])
    assert session.acked == [True, True] and session.windows_at_ack[0] == {"c"}
    assert out.windows == set() and out.current == "c:control:autofocus" and out.pending == ["c:control:autofocus"]
    assert out.stop is None


class Flag:
    def __init__(self):
        self.on = False

    def is_set(self):
        return self.on


# alone, Q1584: the time-out case bounds the stop to 1 s of real time after "on"
@pytest.mark.parametrize("cause", ["cancel", pytest.param("time-out", marks=pytest.mark.alone)])
def test_t_cert_288_a_cause_in_a_window_with_no_refused_begin(monkeypatch, cause):
    """In a window the stop stays `None` and a `done` row is kept. A time-out applies at `"on"`, when the window is
    empty (5.4.1 item 4(a)), with `grace` (9.3.1 rule 10). A cancel stays held after `"on"` (9.3 [U CR29]): no stop
    of the session, and the run stop is the cancel at the end."""
    monkeypatch.setattr(SESSION_HOST, "FOCUS_STEP_S", 0.0)  # the time-out: the deadline passes in the window
    cancel = Flag()
    script = [("begin", "c:auto-off:af"), ("until", lambda: cancel.on), ("wait", 0.5), done("c:auto-off:af"),
              ("wait", 0.5), ("fact", ("focus", ("c", "on"))), ("wait", 2.0), ("end", None)]
    if cause == "cancel":
        session, out = drive(script, cause=_SetAfter(cancel, 0.2))
    else:
        session, out = drive([("begin", "c:auto-off:af"), ("wait", 0.8)] + script[2:], limit=0.3)
    on_at = next(t for event, t in session.put_at if event == ("fact", ("focus", ("c", "on"))))
    assert out.windows == set() and not out.refused
    assert out.current == "c:auto-off:af" and "c:auto-off:af" not in out.pending  # the done row was kept
    if cause == "cancel":
        assert out.stop == "cancelled" and session.stops == []
    else:
        assert out.stop == "timed-out" and session.stops == ["grace"]
        assert on_at < session.stop_at[0] < on_at + 1.0  # the stop waits for "on", and comes at it


class _SetAfter:
    """A cancel that turns on `delay` seconds after the first read."""

    def __init__(self, flag, delay):
        self.flag, self.delay, self.first = flag, delay, None

    def is_set(self):
        now = time.monotonic()
        self.first = self.first or now
        if now - self.first >= self.delay:
            self.flag.on = True
        return self.flag.on


def test_t_cert_288_a_refused_begin_in_a_window_waits_for_closing():
    """A cause in the window: the next `begin` gets `False` at once and is not in `pending`; `current` stays; after
    the refused `begin` the stop waits for `closing` (then N3) even when the window is empty."""
    cancel = Flag()
    session, out = drive([("begin", "c:auto-off:af"), done("c:auto-off:af"), ("until", lambda: cancel.on),
                          ("wait", 0.5), ("begin", "c:control:autofocus"), ("wait", 0.3),
                          ("fact", ("focus", ("c", "on"))), ("wait", 1.0), ("fact", ("closing", None)),
                          ("wait", 0.3), ("end", None)], cause=_SetAfter(cancel, 0.1))
    assert session.acked == [True, False]
    assert out.refused and out.current == "c:auto-off:af" and out.pending == []
    assert rows_ok(out) and out.stop == "cancelled" and session.stops == []  # the stop came at the end: no kill
    assert out.clean


def rows_ok(out):
    return out.windows == set()


def test_t_cert_288_the_limit_applies_the_held_stop(monkeypatch):
    monkeypatch.setattr(SESSION_HOST, "FOCUS_RESTORE_LIMIT_S", 0.5)
    cancel = Flag()
    session, out = drive([("begin", "c:auto-off:af"), ("wait", 3.0), ("end", None)], cause=_SetAfter(cancel, 0.1))
    assert out.stop == "cancelled" and session.stops and session.stops[0] == "grace"  # 9.3.1 rule 10: the fallback
    assert out.windows == {"c"}


def test_t_cert_288_running():
    """`running` holds a label still in a window; each touched label only when a `begin` was refused and the end is
    not clean; only `pending` and `windows` with no refused `begin`; nothing after a clean end."""
    units = [SimpleNamespace(label="c"), SimpleNamespace(label="d"), SimpleNamespace(label="e")]

    def driven(**values):
        base = SESSION_HOST._Driven(None, None, None, {}, [])
        for key, value in values.items():
            setattr(base, key, value)
        return base
    assert CHECK_ROWS._running(driven(windows={"c"}), units, ["c", "d"]) == {"c"}
    assert CHECK_ROWS._running(driven(windows={"c"}, refused=True), units, ["c", "d"]) == {"c", "d"}
    assert CHECK_ROWS._running(driven(refused=True, closing=True), units, ["c", "d"]) == {"c", "d"}
    assert CHECK_ROWS._running(driven(closing=True, pending=["e:live-at-close"], windows={"c"}), units,
                               ["c", "d", "e"]) == {"c", "e"}
    assert CHECK_ROWS._running(driven(refused=True, windows={"c"}, clean=True), units, ["c", "d"]) == set()


# ---------------------------------------------------------------------------
# T-CERT-406: a cancel or an abandon outside a window waits for the next check (9.3 [U CR29], ADR-BE76)
# ---------------------------------------------------------------------------

def _outside(cause, flag, delay=None, progress=None, script=None, rows=("c:opens", "c:rate", "c:live-at-close")):
    """`_drive` with a scripted session that sends `begin("c:opens")`, its row, then (after the cause) the next
    `begin`, `closing` and a clean `end`. The cause is a cancel or an abandon: `flag`, which turns on `delay` seconds
    after the first read when `delay` is given."""
    session = Scripted(script or [("begin", "c:opens"), done("c:opens"), ("until", lambda: flag.on), ("wait", 0.5),
                                  ("begin", "c:rate"), ("wait", 0.3), ("fact", ("closing", None)), ("wait", 0.3),
                                  ("end", None)])
    session.alive()
    trigger = flag if delay is None else _SetAfter(flag, delay)
    stops = RUN._Stops(trigger, None) if cause == "cancel" else RUN._Stops(None, trigger)
    out = SESSION_HOST._drive(session, {n: None for n in rows}, RUN._Progress(progress, "full"), stops,
                              time.monotonic() + 60, "timed-out")
    return session, out


@pytest.mark.parametrize("cause", ["cancel", "abandon"])
def test_t_cert_406_a_stop_outside_a_window_waits_for_the_next_begin(cause):
    """(a) The cause comes between two checks: no stop of the session, the next `begin` gets `False` and is not in
    `pending`, `refused` stays false (5.4.1 item 5: only a refusal in a window counts), and the run stop is the cause
    at the clean end."""
    flag, steps = Flag(), []
    session, out = _outside(cause, flag, delay=0.2,
                            progress=lambda message: steps.append((message.get("step") or {}).get("name")))
    assert session.acked == [True, False] and session.stops == []
    assert "c:rate" not in steps  # a held stop: the refused check is not named (no progress message)
    assert out.refused is False and out.pending == [] and out.current == "c:opens"
    assert out.stop == ("cancelled" if cause == "cancel" else "abandoned") and out.clean


def test_t_cert_406_a_cancel_in_the_progress_call_of_a_begin():
    """(b) The cancel comes in the progress call of the next `begin`: that `begin` gets `False`, `current` stays, no
    stop of the session, and `refused` stays false."""
    flag = Flag()

    def progress(message):
        if (message.get("step") or {}).get("name") == "c:rate":
            flag.on = True
    session, out = _outside("cancel", flag, progress=progress,
                            script=[("begin", "c:opens"), done("c:opens"), ("begin", "c:rate"), ("wait", 0.5),
                                    ("fact", ("closing", None)), ("wait", 0.3), ("end", None)])
    assert session.acked == [True, False] and session.stops == []
    assert out.refused is False and out.current == "c:opens" and out.pending == []
    assert out.stop == "cancelled" and out.clean


@pytest.mark.alone  # Q1584: a stop within 0.5 s of real time
@pytest.mark.parametrize("budget", [None, "over-budget"])
def test_t_cert_406_a_passed_deadline_ends_the_hold(budget):
    """(c) M4: a cancel when the deadline has passed is not held: the stop is the cancel (a cancel wins over the end
    of the budget), at once, with `grace`; the next `begin` gets no `True`."""
    flag = Flag()
    flag.on = True
    session = Scripted([("wait", 1.0), ("begin", "c:rate"), ("wait", 0.3), ("end", None)])
    session.alive()
    t0 = time.monotonic()
    out = SESSION_HOST._drive(session, {"c:opens": None, "c:rate": None}, RUN._Progress(None, "quick"),
                              RUN._Stops(flag, None), t0 - 1.0, budget or "timed-out")
    assert out.stop == "cancelled" and session.stops == ["grace"] and session.stop_at[0] - t0 < 0.5
    assert True not in session.acked


@pytest.mark.alone  # Q1584: a stop 0.5 s to 1.5 s of real time after the begin
def test_t_cert_406_the_limit_applies_a_hold_outside_a_window(monkeypatch):
    """(d) The session sends no `begin` and no `closing` after the cause: the hold ends at `FOCUS_RESTORE_LIMIT_S`
    from the cause with `grace` (9.3.1 rule 10), and `refused` stays false."""
    monkeypatch.setattr(SESSION_HOST, "FOCUS_RESTORE_LIMIT_S", 0.5)
    flag = Flag()
    session, out = _outside("cancel", flag, delay=0.1,
                            script=[("begin", "c:opens"), done("c:opens"), ("wait", 2.5), ("end", None)])
    (_, opens_at), *_ = session.put_at
    assert out.stop == "cancelled" and session.stops == ["grace"]
    assert 0.5 <= session.stop_at[0] - opens_at < 1.5 and out.refused is False


# ---------------------------------------------------------------------------
# T-CERT-394 to T-CERT-396: the held stops of `_drive` at the end of a quick budget, a crash and bad output
# ---------------------------------------------------------------------------

def test_t_cert_394_a_quick_budget_that_ends_in_the_close_waits_then_kills():
    """T-CERT-394, 9.3 (the close of the group is never cut): the budget of quick ends after `closing`: the caller
    kills nothing before the close limit, it kills at the limit (a quick stop is never `grace`), and the stop stays
    `over-budget`."""
    session = Scripted([("fact", ("closing", None)), ("wait", 4.0), ("end", None)])
    session.alive()
    out = SESSION_HOST._drive(session, {"c:live-at-close": None}, RUN._Progress(None, "quick"), RUN._Stops(None, None),
                              time.monotonic() + 0.5, "over-budget", close_limit_s=1.5)
    (_, closing_at), (_, end_at) = session.put_at
    assert out.closing and out.stop == "over-budget"
    assert session.stops == ["kill"], "no kill at the close limit"
    assert session.stop_at[0] >= closing_at + 1.5, "the kill came before the close limit"
    assert session.stop_at[0] < end_at


@pytest.mark.parametrize("hold", ["window", "close"])
def test_t_cert_395_a_crash_wins_over_a_held_stop(hold):
    """T-CERT-395, 9.3 and 5.4.1 the caller item 6: the session ends with an error while the caller holds a cancel
    (in a window of the auto focus step, or after `closing`): the stop is `crashed` with the class name of the error,
    not the held cancel, and the caller sent no kill."""
    start = ("begin", "c:auto-off:af") if hold == "window" else ("fact", ("closing", None))
    cancel = Flag()
    session, out = drive([start, ("until", lambda: cancel.on), ("wait", 0.5), ("end", "RuntimeError")],
                         cause=_SetAfter(cancel, 0.1))
    assert (out.stop, out.error) == ("crashed", "RuntimeError"), "the held stop won over the crash"
    assert session.stops == []


def test_t_cert_396_bad_output_in_a_window_stops_with_grace_at_once():
    """T-CERT-396, 5.4.1 the caller item 8: output that is not a result in a window (a `focus` fact with an item that
    is not `"on"`) ends `_drive` at once with a `grace` stop and `bad-output`, before the session ends. The label
    stays in `windows`, which gives the notice `camera-focus-off` (`_run`), and `running` holds it, so phase G does
    not open the camera."""
    session, out = drive([("begin", "c:auto-off:af"), ("wait", 0.3), ("fact", ("focus", ("c", "written"))),
                          ("wait", 3.0), ("end", None)])
    assert out.stop == "bad-output" and session.stops == ["grace"], "no grace stop at the bad output"
    assert len(session.put_at) == 2, "the stop waited for the end of the session"
    assert out.windows == {"c"}, "the label left `windows`"
    assert CHECK_ROWS._running(out, [SimpleNamespace(label="c"), SimpleNamespace(label="d")], []) == {"c"}
