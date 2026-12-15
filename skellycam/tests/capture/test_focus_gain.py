"""T-CAP-269 to T-CAP-285, T-CAP-295 to T-CAP-297, T-CAP-299 and T-CAP-303, and the loop-level cases of T-CAP-292 and T-CAP-301:
focus and gain through the camera loop (step 3c; specs/windows-capture.md 9.1 step 5, 11.3, 11.5 and 16.8).

Each test runs fake cameras through the HTTP endpoints, with THREAD workers and the virtual clock, unless it says
else. The source-level tests of the restore record are in `test_restore_focus_gain.py`.
"""

import contextlib
import json
import logging
import threading
import time
from dataclasses import replace

import pytest

from skellycam.core.camera.capture.source import ControlSetting, ControlValue
from skellycam.tests.capture.capture_session import (
    CaptureApp, OpenCVFakeFactory, StateTracker, camera_key_of, capture_app, capture_logs, product, ready_app_steps)
from skellycam.tests.capture.fake_source import FakeScript, FakeSource, FakeSourceFactory, VirtualClock

FOCUS_RANGE = ("focus", 0, 250, 5, 0, True)
GAIN_RANGE = ("gain", 0, 255, 1, 0, True)
FOCUS_AUTO = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 30))
FOCUS_GAIN_AUTO = (("exposure", True, False, -6), ("gain", True, True, 12), ("focus", True, True, 30))
TWO_MODES = ((640, 480, 30, 1, "MJPG"), (1280, 720, 30, 1, "MJPG"))
BRIGHTNESS = ((-12, 10), (-11, 20), (-10, 40), (-9, 70), (-8, 110), (-7, 150), (-6, 190), (-5, 230))  # T-REQ-01
CONTROL_KINDS = ("control_change_failed", "control_value_clamped")


def focus_script(**changes):
    """The camera of T-CAP-269: focus auto on, 30, range 0 to 250, step 5."""
    return FakeScript(**{"controls": FOCUS_AUTO, "control_ranges": (FOCUS_RANGE,), **changes})


@contextlib.contextmanager
def folder_app(monkeypatch, scripts, folder, track=False):
    """A `CaptureApp` with a restore folder (4.7.1), THREAD workers and the virtual clock."""
    factory = FakeSourceFactory(list(scripts), clock=VirtualClock(), on_read=StateTracker() if track else None)
    app = CaptureApp(monkeypatch, factory, restore_store=folder)
    app.tracker = factory.on_read
    try:
        yield app
    finally:
        app.close()


def sets_of(log, name, start=0):
    """The settings of `name` in the set calls of the fake, from event `start`, in order."""
    return [detail[name] for event, _, detail in log.events[start:] if event == "set_controls" and name in detail]


def last_event(log, name):
    return max(i for i, (event, _, _) in enumerate(log.events) if event == name)


def status_object(app, camera_id):
    return app.group.cameras.orchestrator.camera_statuses[camera_id]


def items(app, camera_id, kind, control):
    return [item for item in app.status(camera_id)["warnings"] if item["kind"] == kind and item.get("control") == control]


def close_all(app, closes=1, camera_id=None):
    camera_id = camera_id or app.factory.camera_ids[0]
    log = app.factory.logs[camera_id]
    assert app.client.delete("/skellycam/camera/group/close/all").status_code == 200
    app.wait(lambda: log.closes.value >= closes, "the close")


def states_since(app, camera_id, mark):
    return [state for _, cid, state, _ in app.tracker.history[mark:] if cid == camera_id]


def open_one(app, **config):
    app.detect()
    camera_id = app.factory.camera_ids[0]
    response = app.apply([app.config(camera_id, **config)])
    assert response.status_code == 200, response.text
    app.wait_state(camera_id, "ready", "failed")
    return camera_id


# ---------------------------------------------------------------------------
# The open (11.5.2, 11.5.5)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("focus", [None, 30])
def test_t_cap_269_the_open_writes_focus_only_for_a_value(monkeypatch, tmp_path, focus):
    """T-CAP-269 [GXE9 1]: focus reads auto on, 30, range 0 to 250, step 5. (1) `focus: None`: no set names focus; the
    status gives auto on, 30, the range and `auto_supported` true; the config holds None; the record does not name
    focus; `af_off_ok` is null. (2) `focus: 30`: the settings are the read, the exposure call, then focus auto off at
    30, each before warm-up frame 1; the status gives auto off, 30; the config holds 30; the record names focus with
    "before" auto on; `af_off_ok` is true."""
    with folder_app(monkeypatch, [focus_script()], tmp_path) as app:
        camera_id = open_one(app, focus=focus)
        log = app.factory.logs[camera_id]
        status = app.status(camera_id)["controls"]["focus"]
        assert status == {"present": True, "auto": focus is None, "value": 30, "min": 0, "max": 250, "step": 5,
                          "default": 0, "settable": True, "auto_supported": True}
        assert app.group.configs[camera_id].focus == focus
        record = status_object(app, camera_id).restore_record()
        app.wait(lambda: "af_off_ok" in app.group.diagnostics(camera_id), "the diagnostics")
        if focus is None:
            assert not sets_of(log, "focus") and log.settings[:2] == [{}, {"exposure": ControlSetting(auto=False, value=-7)}]
            assert "focus" not in record.get("names", []) and "focus" not in record.get("before", {}), record
            assert app.group.diagnostics(camera_id)["af_off_ok"] is None
            return
        assert log.settings[:3] == [{}, {"exposure": ControlSetting(auto=False, value=-7)},
                                    {"focus": ControlSetting(auto=False, value=30)}]
        focus_set = next(t for event, t, detail in log.events if event == "set_controls" and "focus" in detail)
        assert focus_set <= log.frames[log.first_sfn_after_readback][0]  # before warm-up frame 1
        assert record["before"]["focus"] == [True, True, 30]
        app.wait(lambda: app.group.diagnostics(camera_id).get("af_off_ok") is True, "af_off_ok true")


@pytest.mark.parametrize("focus", [30, None])
def test_t_cap_270_the_close_turns_auto_focus_on_again(monkeypatch, tmp_path, focus):
    """T-CAP-270: (2) the camera of T-CAP-269 (2) closes with no failure. The restore sets focus auto on, 30 one time, in
    the close and before the stream stops, and reads it back; `restore_ok` is true; the record is empty and its file
    is removed. (1) The camera of T-CAP-269 (1): no set of the close names focus, and the camera still reads auto
    on."""
    with folder_app(monkeypatch, [focus_script()], tmp_path) as app:
        camera_id = open_one(app, focus=focus)
        log, source, status = app.factory.logs[camera_id], app.factory.sources[camera_id], status_object(app, camera_id)
        assert [path for path in tmp_path.iterdir() if path.suffix == ".json"]
        close_all(app)
        close = last_event(log, "close")
        assert source._controls["focus"][1:] == [True, 30]
        if focus is None:
            assert sets_of(log, "focus") == []
            return
        assert sets_of(log, "focus", close) == [ControlSetting(auto=True, value=30)]
        assert sets_of(log, "focus").count(ControlSetting(auto=True, value=30)) == 1
        assert source.diagnostics()["restore_ok"] is True
        assert status.restore_record() == {}
        assert not [path for path in tmp_path.iterdir() if path.suffix == ".json"]


@pytest.mark.parametrize("focus", [None, 80])
def test_t_cap_271_auto_focus_off_before_the_open(monkeypatch, focus):
    """T-CAP-271: focus reads auto off, 50. (1) `focus: None`: no focus set at the open, and the restore names no
    focus. (2) `focus: 80`: the open sets manual 80; the close sets manual 50 (the state found) [AP5N 1]."""
    script = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 50)),
                        control_ranges=(FOCUS_RANGE,))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app, focus=focus)
        log = app.factory.logs[camera_id]
        assert sets_of(log, "focus") == ([] if focus is None else [ControlSetting(auto=False, value=80)])
        close_all(app)
        assert sets_of(log, "focus", last_event(log, "close")) == (
            [] if focus is None else [ControlSetting(auto=False, value=50)])


def test_t_cap_272_a_camera_with_no_focus_control(monkeypatch):
    """T-CAP-272: focus is absent. (1) `focus: None` and (2) `focus: 40` at the open: no set names focus; `ready`; no
    warning item; (2) logs the line of 11.5.2 item 4 one time. (3) A live apply with `focus: 40` while `ready`: no
    set, HTTP 200, one log line, nothing changes."""
    absent = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", False, False, None))
    for focus in (None, 40):
        with capture_logs() as logs, capture_app(monkeypatch, [FakeScript(controls=absent)]) as app:
            camera_id = open_one(app, focus=focus)
            line = f"Camera {camera_id} has no focus control. SkellyCam does not set its focus."
            assert app.state(camera_id) == "ready" and app.status(camera_id)["warnings"] == []
            assert not sets_of(app.factory.logs[camera_id], "focus")
            assert logs.messages().count(line) == (0 if focus is None else 1)
            if focus is None:
                config = app.group.configs[camera_id]
                response = app.apply([app.config(camera_id, focus=40)])
                assert response.status_code == 200, response.text
                assert not sets_of(app.factory.logs[camera_id], "focus")
                assert logs.messages().count(line) == 1
                assert app.group.configs[camera_id] == config and app.state(camera_id) == "ready"


def test_t_cap_273_focus_with_no_auto_mode(monkeypatch):
    """T-CAP-273: the focus range has `auto_supported` false, and focus reads auto off; `focus: None`. No set names
    focus; `af_off_ok` is null (no focus value, 11.5.2 item 5); the status gives `auto_supported` false."""
    script = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 30)),
                        control_ranges=(("focus", 0, 250, 5, 0, False),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app)
        assert not sets_of(app.factory.logs[camera_id], "focus")
        assert app.status(camera_id)["controls"]["focus"]["auto_supported"] is False
        app.wait(lambda: app.group.diagnostics(camera_id).get("frames") is not None, "diagnostics")
        assert app.group.diagnostics(camera_id)["af_off_ok"] is None


@pytest.mark.parametrize("fault", ["refuse_auto_off", "sticky_auto"])
def test_t_cap_274_a_failed_focus_write_does_not_fail_the_open(monkeypatch, tmp_path, fault):
    """T-CAP-274: (1) the camera refuses auto off; (2) it takes the set and still reads auto on. The camera is
    `ready`; `camera_warnings` has one `control_change_failed` for focus with the text of 11.5.2 item 6; `af_off_ok` is
    false in (2); the record start gives `auto_control` for focus (D37). Config `focus: 30`: the config keeps 30 [T34V
    2]. The next open clears the item when the set works."""
    script = focus_script(modes=TWO_MODES, **({"refuse_auto_off": (("focus", 1),)} if fault == "refuse_auto_off"
                                              else {"sticky_auto": ("focus",)}))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app, focus=30)
        assert app.state(camera_id) == "ready" and app.group.configs[camera_id].focus == 30
        failed = items(app, camera_id, "control_change_failed", "focus")
        assert len(failed) == 1, app.status(camera_id)["warnings"]
        text = failed[0]["text"]
        assert text.startswith(f"Camera {camera_id}: the focus could not be fixed: ") and text.endswith(
            ". Auto focus can still be on."), text
        assert failed[0]["camera_ids"] == [camera_id]
        if fault == "sticky_auto":
            app.wait(lambda: app.group.diagnostics(camera_id).get("af_off_ok") is False, "af_off_ok false")
        started = app.record_start(tmp_path)
        assert started.status_code == 200, started.text
        assert {"kind": "auto_control", "camera_ids": [camera_id], "control": "focus",
                "text": f"Camera {camera_id}: focus is in auto mode at the start of the recording"} in started.json()["warnings"]
        assert app.record_stop().status_code == 200
        script.sticky_auto = ()  # the set works at the next open
        response = app.apply([app.config(camera_id, width=1280, height=720, focus=30)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert items(app, camera_id, "control_change_failed", "focus") == []
        assert app.status(camera_id)["controls"]["focus"]["auto"] is False


@pytest.mark.parametrize("case", ["open", "live"])
def test_t_cap_275_a_hang_of_the_focus_write(monkeypatch, case):
    """T-CAP-275: the focus set hangs after `changed()` (`hang_s` 1.5). Open case: `failed`, stage `set controls`, code
    `hung`. Live case (a focus change while `ready`): `dead`, stage `streaming`, code `hung`. In both: after the hang no
    call of the source comes; the record names focus with "before" auto on, 30 and the ask of the hung call (never a
    null value). The open case has `focus: 30`; the live case is the camera of T-CAP-269 (1). The hard end of the
    process is the path of 6.6, which the hang tests cover (THREAD workers here)."""
    script = focus_script(hang_on_control="focus", hang_s=1.5)
    with capture_app(monkeypatch, [script]) as app:
        camera_id = app.factory.camera_ids[0]
        log = app.factory.logs[camera_id]
        app.detect()
        if case == "open":
            log.arm_hang()
            assert app.apply([app.config(camera_id, focus=30)]).status_code == 200
            app.wait_state(camera_id, "failed")
            expected = {"stage": "set controls", "code": "hung"}
            ask = [False, 30]
        else:
            assert app.apply([app.config(camera_id)]).status_code == 200
            app.wait_state(camera_id, "ready")
            log.arm_hang()
            app.apply([app.config(camera_id, focus=60)])
            app.wait_state(camera_id, "dead")
            expected = {"stage": "streaming", "code": "hung"}
            ask = [False, 60]
        failure = app.status(camera_id)["failure"]
        assert {key: failure[key] for key in expected} == expected, failure
        app.wait(lambda: app.status(camera_id)["closed"], "the loop ends")
        taken = len(log.taken)
        time.sleep(0.3)
        hang = last_event(log, "hang")
        assert [event for event, _, _ in log.events[hang + 1:] if event in ("set_controls", "close")] == []
        assert len(log.taken) == taken
        record = status_object(app, camera_id).restore_record()
        assert record["before"]["focus"] == [True, True, 30] and record["ask"]["focus"] == ask, record


@pytest.mark.parametrize("replug", [False, True])
def test_t_cap_276_the_record_after_a_kill_of_the_camera_process(monkeypatch, tmp_path, replug):
    """T-CAP-276: a camera process with `focus: 30` ends with os._exit after the focus call (`exit_at` `frame:100`),
    with a restore folder. A new group opens the same camera with `focus: None`: (1) it still reads auto off, 30: the
    open takes "before" auto on from the record file, makes no focus call, and its close sets focus auto on; (2) it
    reads auto on again (a replug): the record drops focus, the read is the state found, the open makes no focus call
    and its close sets no focus [GXE9 1, GXE9 3]."""
    factory = FakeSourceFactory([focus_script(exit_at="frame:100")])
    camera_id = factory.camera_ids[0]
    first = CaptureApp(monkeypatch, factory, workers="process", restore_store=tmp_path)
    try:
        first.detect()
        assert first.apply([first.config(camera_id, focus=30)]).status_code == 200
        worker = first.worker(camera_id)
        first.wait(lambda: not worker.is_alive(), "the camera process ends", timeout=60)
    finally:
        first.close()
    entry = json.loads(next(path for path in tmp_path.iterdir() if path.suffix == ".json").read_text(encoding="utf-8"))
    assert entry["record"]["before"]["focus"] == [True, True, 30], entry
    focus = ("focus", True, True, 30) if replug else ("focus", True, False, 30)
    again = FakeScript(controls=(("exposure", True, False, -7), ("gain", True, False, 0), focus),
                       control_ranges=(FOCUS_RANGE,))
    with folder_app(monkeypatch, [again], tmp_path) as app:
        open_one(app)
        source, log = app.factory.sources[camera_id], app.factory.logs[camera_id]
        assert source._restore.before["focus"] == ControlValue(True, True, 30)
        assert sets_of(log, "focus") == [] and app.group.configs[camera_id].focus is None
        assert ("focus" in source._restore.names) is not replug
        close_all(app)
        assert sets_of(log, "focus", last_event(log, "close")) == ([] if replug else [ControlSetting(auto=True, value=30)])


def test_t_cap_277_a_reopen_keeps_focus(monkeypatch, tmp_path):
    """T-CAP-277 [AP5N 14]: the camera of T-CAP-269 (2) (a camera that keeps its state) is `ready`; an apply changes its
    resolution and gives `focus: 30`. One focus setting before the last close: auto off at 30 (open 1). The close of the
    reopen sets no focus; the new open reads auto off, 30, and makes no focus call; the status gives auto off, 30;
    the last close sets focus auto on."""
    with folder_app(monkeypatch, [focus_script(modes=TWO_MODES, keeps_controls=True)], tmp_path) as app:
        camera_id = open_one(app, focus=30)
        log = app.factory.logs[camera_id]
        response = app.apply([app.config(camera_id, width=1280, height=720, focus=30)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert log.opens.value == 2
        assert app.status(camera_id)["controls"]["focus"]["auto"] is False
        assert app.status(camera_id)["controls"]["focus"]["value"] == 30
        close_all(app, closes=2)
        last = last_event(log, "close")
        before_last = [d["focus"] for event, _, d in log.events[:last] if event == "set_controls" and "focus" in d]
        assert before_last == [ControlSetting(auto=False, value=30)]
        assert sets_of(log, "focus", last) == [ControlSetting(auto=True, value=30)]


def test_t_cap_278_no_restore_after_a_removal(monkeypatch, tmp_path):
    """T-CAP-278: the camera of T-CAP-269 (2) is `ready`; the fake gives device removed. `dead` with `device-removed`;
    no restore set; the record still names focus."""
    with folder_app(monkeypatch, [focus_script()], tmp_path) as app:
        camera_id = open_one(app, focus=30)
        log, status = app.factory.logs[camera_id], status_object(app, camera_id)
        app.factory.sources[camera_id].remove_now()
        app.wait_state(camera_id, "dead")
        app.wait(lambda: log.closes.value == 1, "the close of the dead camera")
        assert app.status(camera_id)["failure"]["code"] == "device-removed"
        assert [event for event, _, _ in log.events[last_event(log, "close"):] if event == "set_controls"] == []
        assert "focus" in status.restore_record()["names"]


def test_t_cap_279_live_focus_changes(monkeypatch, tmp_path):
    """T-CAP-279 [AP5N 3, AP5N 15, D36]: the camera of T-CAP-269 (1) is `ready`, with no focus write at its open. (1)
    `focus: 60`: no reopen; the set of 60; `ready` with no `checking`; the config and the status give 60; this first
    focus write puts focus in the record with "before" auto on, 30. A second camera in `too_slow` takes a live focus
    change and stays `too_slow`. (2) `focus: 300`: the set of 250 and `control_value_clamped` with the text of 11.5.4.
    (3) `focus: 62`: the set of 60 and `control_value_clamped`. (4) `focus: 60` during a recording: HTTP 409; nothing
    changes. (5) `focus: None`: the same config, no set, no `checking`."""
    slow = focus_script(rate_after_change=(25.0, 30.0))  # it gets 30 fps again at its second change
    with capture_app(monkeypatch, [focus_script(), slow], track=True) as app:
        first, second = app.factory.camera_ids
        ready_app_steps(app)
        log = app.factory.logs[first]
        assert not sets_of(log, "focus") and app.group.configs[first].focus is None

        def change(camera_id, **config):
            mark, count = len(app.tracker.history), len(log.settings)
            response = app.apply([app.config(camera_id, **config)])
            assert response.status_code == 200, response.text
            app.wait_clock(1.0)
            return mark, count, response

        mark, count, _ = change(first, focus=60)
        assert [s for s in log.settings[count:] if s] == [{"focus": ControlSetting(auto=False, value=60)}]
        assert log.opens.value == 1 and app.state(first) == "ready" and "checking" not in states_since(app, first, mark)
        assert app.group.configs[first].focus == 60 and app.status(first)["controls"]["focus"]["value"] == 60
        assert status_object(app, first).restore_record()["before"]["focus"] == [True, True, 30]

        assert app.apply([app.config(second, exposure=-8)]).status_code == 200
        app.wait_state(second, "too_slow")
        mark, _, _ = change(second, exposure=-8, focus=60)  # the same exposure: a focus change only
        assert app.state(second) == "too_slow" and "checking" not in states_since(app, second, mark)
        assert app.group.configs[second].focus == 60

        mark, count, response = change(first, focus=300)
        assert [s for s in log.settings[count:] if s] == [{"focus": ControlSetting(auto=False, value=250)}]
        item = {"kind": "control_value_clamped", "camera_ids": [first], "control": "focus",
                "text": f"Camera {first}: focus 300 is outside the range 0 to 250. SkellyCam set 250."}
        assert item in response.json()["warnings"] and item in app.status(first)["warnings"]
        assert app.group.configs[first].focus == 250

        mark, count, response = change(first, focus=62)
        assert [s for s in log.settings[count:] if s] == [{"focus": ControlSetting(auto=False, value=60)}]
        assert [w["kind"] for w in response.json()["warnings"]] == ["control_value_clamped"]
        assert len(items(app, first, "control_value_clamped", "focus")) == 1

        assert app.apply([app.config(second, focus=60)]).status_code == 200  # an exposure change: ready again
        app.wait_state(second, "ready")
        started = app.record_start(tmp_path)
        assert started.status_code == 200, started.text
        count = len(log.settings)
        refused = app.apply([app.config(first, focus=90)])
        assert refused.status_code == 409, refused.text
        assert not [s for s in log.settings[count:] if s] and app.group.configs[first].focus == 60
        assert app.record_stop().status_code == 200
        app.wait_state(first, "ready")

        mark, count, _ = change(first, focus=None)
        assert not [s for s in log.settings[count:] if s] and "checking" not in states_since(app, first, mark)
        assert app.group.configs[first].focus == 60


@pytest.mark.parametrize("fault", ["error", "readback:40"])
def test_t_cap_280_a_failed_live_focus_change(monkeypatch, fault):
    """T-CAP-280 [U14]: the camera of T-CAP-269 (1); a live focus change to 60: (1) the set returns an error; (2) the
    read-back is 40. The camera stays `ready` with `focus: None` in its config; the response `warnings` and `camera_warnings` have
    `control_change_failed` for focus."""
    with capture_app(monkeypatch, [focus_script(live_set_faults=(fault,))]) as app:
        camera_id = open_one(app)
        response = app.apply([app.config(camera_id, focus=60)])
        assert response.status_code == 200, response.text
        assert app.state(camera_id) == "ready"
        assert app.group.configs[camera_id].focus is None
        assert [w["control"] for w in response.json()["warnings"] if w["kind"] == "control_change_failed"] == ["focus"]
        assert len(items(app, camera_id, "control_change_failed", "focus")) == 1


def test_t_cap_281_the_open_turns_auto_gain_off(monkeypatch):
    """T-CAP-281 [AP5N 2]: gain reads auto on, 12, range 0 to 255; `MANUAL`, `gain: None`. The open makes no focus call
    (`focus: None`) and sets gain auto off with no value after the exposure call; the status gives gain auto off, 12; the close sets gain auto on, 12. A second
    fake with no gain control gets no call that names gain and opens `ready`."""
    no_gain = FakeScript(controls=(("exposure", True, False, -6), ("gain", False, False, None), ("focus", True, False, 30)))
    with capture_app(monkeypatch, [FakeScript(controls=FOCUS_GAIN_AUTO, control_ranges=(FOCUS_RANGE, GAIN_RANGE)),
                                   no_gain]) as app:
        first, second = app.factory.camera_ids
        ready_app_steps(app)
        log = app.factory.logs[first]
        assert [s for s in log.settings if s][:2] == [{"exposure": ControlSetting(auto=False, value=-7)},
                                                       {"gain": ControlSetting(auto=False, value=None)}]
        assert not sets_of(log, "focus")
        gain = app.status(first)["controls"]["gain"]
        assert (gain["auto"], gain["value"]) == (False, 12)
        assert not sets_of(app.factory.logs[second], "gain") and app.state(second) == "ready"
        close_all(app, camera_id=first)
        assert sets_of(log, "gain", last_event(log, "close")) == [ControlSetting(auto=True, value=12)]


def test_t_cap_282_manual_gain_and_live_gain_changes(monkeypatch):
    """T-CAP-282 [AP5N 15]: gain reads auto off, 0; `MANUAL`, `gain: 4`. The open sets manual 4; a live apply with
    `gain: 8` sets manual 8 with no reopen, `checking`, then `ready`; `gain: 999` sets 255 with
    `control_value_clamped`, `checking`, then `ready`."""
    with capture_app(monkeypatch, [FakeScript(control_ranges=(GAIN_RANGE,))], track=True) as app:
        camera_id = open_one(app, gain=4)
        log = app.factory.logs[camera_id]
        assert sets_of(log, "gain") == [ControlSetting(auto=False, value=4)]
        for asked, set_value in ((8, 8), (999, 255)):
            mark, count = len(app.tracker.history), len(log.settings)
            response = app.apply([app.config(camera_id, gain=asked)])
            assert response.status_code == 200, response.text
            app.wait_state(camera_id, "ready")
            app.wait_clock(0.5)
            assert [s for s in log.settings[count:] if s] == [{"gain": ControlSetting(auto=False, value=set_value)}]
            assert "checking" in states_since(app, camera_id, mark) and log.opens.value == 1
            assert app.group.configs[camera_id].gain == set_value
        assert [w["kind"] for w in response.json()["warnings"]] == ["control_value_clamped"]
        assert items(app, camera_id, "control_value_clamped", "gain")[0]["text"] == (
            f"Camera {camera_id}: gain 999 is outside the range 0 to 255. SkellyCam set 255.")


def test_t_cap_283_requests_that_are_the_same_config(monkeypatch):
    """T-CAP-283 [8KWZ 9]: a camera in `AUTO` with the held gain 32 is `ready`; apply requests with `gain: None`, with
    `gain: 10` and with `focus: None`. Each is the same config: no set, no `checking`, HTTP 200; the config keeps 32.
    The held gain is the result of the gain search (camera-requests.md 1.3d): a dark scene where the walk at -6
    (b_e 45, 2.25 gray values for each gain step) stops at 48 (153) and chooses 32 (117)."""
    dark = ((-12, 5), (-11, 8), (-10, 12), (-9, 18), (-8, 25), (-7, 35), (-6, 45), (-5, 55))
    script = FakeScript(brightness=dark, gain_brightness=2.25, control_ranges=(GAIN_RANGE,))
    with capture_app(monkeypatch, [script], track=True) as app:
        camera_id = open_one(app, exposure_mode="AUTO", gain=32)
        log = app.factory.logs[camera_id]
        assert app.group.configs[camera_id].gain == 32
        held = app.group.configs[camera_id]
        for changes in (dict(gain=None), dict(gain=10), dict(focus=None)):
            mark, count = len(app.tracker.history), len(log.settings)
            request = held.model_copy(update=changes)
            response = app.apply([request])
            assert response.status_code == 200, response.text
            app.wait_clock(0.5)
            assert not [s for s in log.settings[count:] if s], changes
            assert "checking" not in states_since(app, camera_id, mark)
            assert app.group.configs[camera_id].gain == 32


def test_t_cap_284_the_ranges_in_the_status_and_the_diagnostics(monkeypatch):
    """T-CAP-284: the status `controls.<name>` gives `min`, `max`, `step` and `default` from the range, and null for a
    control with no range; the diagnostics D-4 keys agree."""
    with capture_app(monkeypatch, [FakeScript(control_ranges=(FOCUS_RANGE, GAIN_RANGE)), FakeScript()]) as app:
        ranged, plain = app.factory.camera_ids
        ready_app_steps(app)
        for camera_id, focus, gain in ((ranged, FOCUS_RANGE, GAIN_RANGE), (plain, None, None)):
            app.wait(lambda: app.group.diagnostics(camera_id).get("frames") is not None, "diagnostics")
            data = app.group.diagnostics(camera_id)
            for name, values in (("focus", focus), ("gain", gain)):
                expected = dict(zip(("min", "max", "step", "default"), values[1:5] if values else (None,) * 4))
                control = app.status(camera_id)["controls"][name]
                assert {key: control[key] for key in expected} == expected, (camera_id, name, control)
                assert {key: data[f"{name}_{key}"] for key in expected} == expected, (camera_id, name)
                assert data[f"{name}_auto_supported"] == (values[5] if values else None)
                if name == "focus":  # 8.4 [T34V 12]
                    assert control["auto_supported"] == (values[5] if values else None), control


@pytest.mark.parametrize("focus", [30, None])
def test_t_cap_285_the_capture_info_has_focus_and_gain(monkeypatch, tmp_path, focus):
    """T-CAP-285: a take of 3 s with `MANUAL`, `gain: 4`. (1) The camera of T-CAP-269 (2): the capture info has
    `controls.focus` (30, auto false) and `controls.gain` (4, auto false); no `auto_control` warning. (2) The camera of
    T-CAP-269 (1): `controls.focus` is (30, auto true); the record start gives no `auto_control` for focus (11.3
    [T34V 7])."""
    with capture_app(monkeypatch, [focus_script(control_ranges=(FOCUS_RANGE, GAIN_RANGE))]) as app:
        camera_id = open_one(app, gain=4, focus=focus)
        started = app.record_start(tmp_path)
        assert started.status_code == 200 and started.json()["warnings"] == [], started.text
        app.wait_clock(3.0)
        assert app.record_stop().status_code == 200
    info = json.loads((tmp_path / "take" / "take_info.json").read_text(encoding="utf-8"))
    controls = info["camera_configs"][camera_key_of(tmp_path, camera_id)]["controls"]
    assert controls["focus"] == {"value": 30, "auto": focus is None} and controls["gain"] == {"value": 4, "auto": False}


# ---------------------------------------------------------------------------
# The record paths through the loop (11.5.3 item 6)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("new_open", ["open_failure", "rate-low"])
def test_t_cap_292_a_reopen_whose_new_open_fails_through_the_loop(monkeypatch, tmp_path, new_open):
    """T-CAP-292, the loop: focus and gain auto on before, `focus: 30`; `ready`; an apply changes the resolution and the new open
    fails: (1) with `open_failure` (before the first control read); (2) at the start-up rate check (`rate-low` at 30
    fps). The close of the reopen names no focus or gain. (1) No restore of focus or gain runs; the record keeps both
    with "before" auto on; a new group takes them from the record, and its close sets both auto on. (2) The close of
    the failed loop sets focus and gain auto on and clears the record."""
    script = FakeScript(controls=FOCUS_GAIN_AUTO, modes=TWO_MODES, keeps_controls=True,
                        fail_opens=(2,) if new_open == "open_failure" else ())
    with folder_app(monkeypatch, [script], tmp_path) as app:
        camera_id = open_one(app, focus=30)
        log, status = app.factory.logs[camera_id], status_object(app, camera_id)
        if new_open == "rate-low":
            script.rate = 25.0  # the new open delivers 25 fps in its 30 fps mode
        app.apply([app.config(camera_id, width=1280, height=720)])
        app.wait_state(camera_id, "failed")
        app.wait(lambda: log.closes.value == 2, "the close of the failed loop")
        assert app.status(camera_id)["failure"]["code"] == ("rate-low" if new_open == "rate-low" else "open-failed")
        events = [i for i, (event, _, _) in enumerate(log.events) if event in ("close", "open")]
        reopen_close, second_open = events[1], events[2]
        between = [detail for event, _, detail in log.events[reopen_close:second_open] if event == "set_controls"]
        assert not [d for d in between if set(d) & {"focus", "gain"}], between
        failed_close = last_event(log, "close")
        closing = [detail for event, _, detail in log.events[failed_close:] if event == "set_controls" and detail]
        record = status.restore_record()
        if new_open == "rate-low":
            assert closing[:2] == [{"focus": ControlSetting(auto=True, value=30)},
                                   {"gain": ControlSetting(auto=True, value=12)}]
            assert record == {} and not [p for p in tmp_path.iterdir() if p.suffix == ".json"]
            return
        assert closing == []
        assert (record["before"]["focus"], record["before"]["gain"]) == ([True, True, 30], [True, True, 12])
        close_all(app, closes=2)
        response = app.apply([app.config(camera_id)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        source = app.factory.sources[camera_id]
        assert source._restore.before["focus"] == ControlValue(True, True, 30)
        assert source._restore.before["gain"] == ControlValue(True, True, 12)
        close_all(app, closes=3)
        last = last_event(log, "close")
        assert [d for event, _, d in log.events[last:] if event == "set_controls" and d][:2] == [
            {"focus": ControlSetting(auto=True, value=30)}, {"gain": ControlSetting(auto=True, value=12)}]
        assert not [p for p in tmp_path.iterdir() if p.suffix == ".json"]


def test_t_cap_301_a_reopen_writes_the_kept_values_again_through_the_loop(monkeypatch, tmp_path):
    """T-CAP-301, the loop [AP5N 17, 8KWZ 37]: gain auto on 12 and focus auto on 30; `MANUAL -7`, `gain: None`, `focus:
    30`; a reopen for a resolution change, and the camera gives gain 40 and focus 90, both manual, at the first read
    of the new open. The new open writes gain 12 and focus 30 again; its "before" state of both is auto on, from
    `kept_before`; the last close sets focus auto on and gain auto on."""
    script = FakeScript(controls=FOCUS_GAIN_AUTO, modes=TWO_MODES, keeps_controls=True,
                        reopen_shift=(("gain", 28), ("focus", 60)))
    with folder_app(monkeypatch, [script], tmp_path) as app:
        camera_id = open_one(app, focus=30)
        log = app.factory.logs[camera_id]
        response = app.apply([app.config(camera_id, width=1280, height=720)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        reopen = [i for i, (event, _, _) in enumerate(log.events) if event == "open"][1]
        writes = [d for event, _, d in log.events[reopen:] if event == "set_controls" and set(d) & {"focus", "gain"}]
        assert writes == [{"focus": ControlSetting(auto=False, value=30)}, {"gain": ControlSetting(auto=False, value=12)}]
        source = app.factory.sources[camera_id]
        assert source._restore.before["gain"] == ControlValue(True, True, 12)
        assert source._restore.before["focus"] == ControlValue(True, True, 30)
        close_all(app, closes=2)
        last = last_event(log, "close")
        assert [d for event, _, d in log.events[last:] if event == "set_controls" and d][:2] == [
            {"focus": ControlSetting(auto=True, value=30)}, {"gain": ControlSetting(auto=True, value=12)}]


# ---------------------------------------------------------------------------
# Sources that do not take focus and gain (11.5.1, 11.5.7)
# ---------------------------------------------------------------------------

def test_t_cap_295_a_source_that_does_not_take_focus_and_gain(monkeypatch):
    """T-CAP-295 [8KWZ 24]: `takes_focus_gain` false; focus and gain read auto on; one camera in `AUTO`. Open; a live
    apply with `focus: 40`; close. No set names focus or gain (also in the search); no `control_change_failed`, no
    `gain_search_failed`; the status gives `settable: false` for both; the apply gives HTTP 200 and no set; the
    restore names neither."""
    script = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, True, 12), ("focus", True, True, 30)),
                        control_ranges=(FOCUS_RANGE, GAIN_RANGE), takes_focus_gain=False, brightness=BRIGHTNESS)
    with capture_app(monkeypatch, [script, replace(script)]) as app:
        manual, searching = app.factory.camera_ids
        app.detect()
        response = app.apply([app.config(manual), app.config(searching, exposure_mode="AUTO")])
        assert response.status_code == 200, response.text
        app.wait_state(manual, "ready")
        app.wait_state(searching, "ready", "too_slow")
        count = len(app.factory.logs[manual].settings)
        response = app.apply([app.config(manual, focus=40)])
        assert response.status_code == 200, response.text
        assert not [s for s in app.factory.logs[manual].settings[count:] if s]
        for camera_id in (manual, searching):
            controls = app.status(camera_id)["controls"]
            assert controls["focus"]["settable"] is False and controls["gain"]["settable"] is False
            kinds = [w["kind"] for w in app.status(camera_id)["warnings"]]
            assert "control_change_failed" not in kinds and "gain_search_failed" not in kinds, kinds
            assert "focus" not in (status_object(app, camera_id).restore_record().get("names") or [])
        close_all(app)
        for camera_id in (manual, searching):
            log = app.factory.logs[camera_id]
            app.wait(lambda: log.closes.value >= 1, "the close")
            assert not sets_of(log, "focus") and not sets_of(log, "gain"), camera_id


def test_t_cap_296_the_opencv_source_takes_no_focus_or_gain_write(monkeypatch, tmp_path):
    """T-CAP-296 [8KWZ 24]: through `OpenCVFakeFactory`, with a `MockVideoCapture` whose focus reads 30 and
    `CAP_PROP_AUTOFOCUS` 1. `OpenCVSource.takes_focus_gain` is false; no `set_controls` call names focus or gain; the
    camera is `ready`; `camera_warnings` holds no new item; the record start gives no `auto_control` for focus or
    gain."""
    import cv2

    from skellycam.core.camera.capture.opencv_source import OpenCVSource
    from skellycam.tests.frame_ring import ring_session
    from skellycam.tests.mocks.camera_mock import MockVideoCapture

    class FocusMock(MockVideoCapture):
        def get(self, prop_id):
            return {cv2.CAP_PROP_FOCUS: 30.0, cv2.CAP_PROP_AUTOFOCUS: 1.0}.get(prop_id, super().get(prop_id))

    monkeypatch.setattr(ring_session, "MockVideoCapture", FocusMock)
    calls = []
    set_controls = OpenCVSource.set_controls

    def spy(source, changes):
        calls.append(dict(changes))
        return set_controls(source, changes)

    monkeypatch.setattr(OpenCVSource, "set_controls", spy)
    assert OpenCVSource.takes_focus_gain is False
    factory = OpenCVFakeFactory(monkeypatch)
    app = CaptureApp(monkeypatch, factory)
    try:
        camera_id = factory.camera_ids[0]
        ready_app_steps(app)
        status = app.status(camera_id)
        assert status["controls"]["focus"]["auto"] is True and status["controls"]["focus"]["settable"] is False
        assert not [c for c in calls if set(c) & {"focus", "gain"}], calls
        assert status_object(app, camera_id).warning_items("camera_warnings") == []
        started = app.record_start(tmp_path)
        assert started.status_code == 200, started.text
        assert not [w for w in started.json()["warnings"] if w.get("control") in ("focus", "gain")]
        assert app.record_stop().status_code == 200
    finally:
        app.close()


# ---------------------------------------------------------------------------
# The current focus and gain across requests (11.5.4 [8KWZ 25]) and the read-back (11.5.2 item 6)
# ---------------------------------------------------------------------------

def test_t_cap_297_the_loop_keeps_focus_and_gain_for_a_request_with_none(monkeypatch):
    """T-CAP-297: the camera of T-CAP-269 in `MANUAL` with `focus: 120` and `gain: 8` is `ready`. (1) An apply that
    changes only the resolution with `focus: None`, `gain: None`: the reopen sets neither; the config and the status
    keep 120 and 8. (2) A live exposure change with `focus: None`: no set names focus; the config keeps 120. (3) A
    resolution change with `focus: 60`: the new open sets 60; the config and the status give 60."""
    script = focus_script(modes=TWO_MODES, keeps_controls=True, control_ranges=(FOCUS_RANGE, GAIN_RANGE))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app, focus=120, gain=8)
        log = app.factory.logs[camera_id]
        assert (app.group.configs[camera_id].focus, app.group.configs[camera_id].gain) == (120, 8)
        start = len(log.events)
        response = app.apply([app.config(camera_id, width=1280, height=720)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert log.opens.value == 2
        assert not sets_of(log, "focus", start) and not sets_of(log, "gain", start)
        config, controls = app.group.configs[camera_id], app.status(camera_id)["controls"]
        assert (config.focus, config.gain, controls["focus"]["value"], controls["gain"]["value"]) == (120, 8, 120, 8)

        start = len(log.events)
        response = app.apply([app.config(camera_id, width=1280, height=720, exposure=-8)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert sets_of(log, "exposure", start) == [ControlSetting(auto=False, value=-8)]
        assert not sets_of(log, "focus", start) and app.group.configs[camera_id].focus == 120

        start = len(log.events)
        response = app.apply([app.config(camera_id, exposure=-8, focus=60)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert sets_of(log, "focus", start) == [ControlSetting(auto=False, value=60)]
        assert app.group.configs[camera_id].focus == 60 and app.status(camera_id)["controls"]["focus"]["value"] == 60


def test_t_cap_297_a_reopen_writes_focus_again_after_a_failed_write(monkeypatch):
    """T-CAP-297 (4): config `focus: 30`; the first focus write of the camera returns an error, and the config keeps 30
    [T34V 2]; then an apply changes the resolution. The new open reads auto on and writes focus auto off at 30 again
    (11.5.2 item 1); `control_change_failed` clears."""
    script = focus_script(modes=TWO_MODES, keeps_controls=True, refuse_auto_off=(("focus", 1),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app, focus=30)
        log = app.factory.logs[camera_id]
        assert len(items(app, camera_id, "control_change_failed", "focus")) == 1
        assert app.group.configs[camera_id].focus == 30
        start = len(log.events)
        response = app.apply([app.config(camera_id, width=1280, height=720)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert sets_of(log, "focus", start) == [ControlSetting(auto=False, value=30)]
        assert items(app, camera_id, "control_change_failed", "focus") == []
        assert app.status(camera_id)["controls"]["focus"]["auto"] is False


class RoundingFakeSource(FakeSource):
    """A camera that reports focus 125 when it holds 120 (it rounds by one step of its grid)."""

    def _read_back(self):
        state = super()._read_back()
        focus = state.get("focus")
        if focus is not None and focus.value == 120:
            state["focus"] = ControlValue(focus.present, focus.auto, 125)
        return state


def test_t_cap_299_the_read_back_of_a_live_change_and_of_an_open(monkeypatch):
    """T-CAP-299 [AP5N 16]: (1) the camera of T-CAP-269 (1): a live focus set reads back 65 for an ask of 60: a failed
    change (U14), the config keeps `focus: None`, `control_change_failed`. (2) An open with `focus: 120` whose read-back is 125: the open goes on with no warning,
    and the config stores 125 (11.5.2 item 6)."""
    with capture_app(monkeypatch, [focus_script(live_set_faults=("readback:65",))]) as app:
        camera_id = open_one(app)
        response = app.apply([app.config(camera_id, focus=60)])
        assert response.status_code == 200, response.text
        assert app.group.configs[camera_id].focus is None
        assert len(items(app, camera_id, "control_change_failed", "focus")) == 1
    with capture_app(monkeypatch, [focus_script()], source_class=RoundingFakeSource) as app:
        camera_id = open_one(app, focus=120)
        assert app.state(camera_id) == "ready" and app.status(camera_id)["warnings"] == []
        assert app.group.configs[camera_id].focus == 125


# ---------------------------------------------------------------------------
# Back to auto: the request value `focus: "auto"` (11.5.2 item 4, 11.5.4 [T34V 4])
# ---------------------------------------------------------------------------

AUTO_FOCUS = {"focus": ControlSetting(auto=True, value=None)}
FOCUS_OFF_50 = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 50))


def focus_settings(log, start=0):
    return [setting for setting in log.settings[start:] if "focus" in setting]


def live(app, camera_id, **config):
    """A live apply; returns the tracker mark, the settings count before it, and the response."""
    mark, count = len(app.tracker.history), len(app.factory.logs[camera_id].settings)
    response = app.apply([app.config(camera_id, **config)])
    assert response.status_code == 200, response.text
    app.wait_clock(1.0)
    return mark, count, response


def auto_text(camera_id, reason):
    return f"Camera {camera_id}: auto focus could not be turned on: {reason}."


@pytest.mark.parametrize("case", ["1 auto on", "2 back to auto", "3 found auto off", "4 auto set fails",
                                  "11 auto stays off"])
def test_t_cap_303_back_to_auto_while_the_camera_is_open(monkeypatch, tmp_path, case):
    """T-CAP-303 (1) to (4) and (11): the camera of T-CAP-269 (1) is `ready`, with a restore folder. (1) `focus: "auto"`
    on a camera that reads auto on: no set, the config holds None. (2) 60, then "auto": one set auto on with no value
    and no `checking`; the status gives auto on; the config holds None; the close makes one focus set, auto on, 30. (3)
    A camera found auto off, 50: the close sets auto off, 50. (4) The auto set returns an error and (11) the read stays
    auto off: `control_change_failed` with the text of 11.5.4; the config keeps 60."""
    number = case.split()[0]
    script = {"3": FakeScript(controls=FOCUS_OFF_50, control_ranges=(FOCUS_RANGE,)),
              "4": focus_script(live_set_faults=(None, "error")),
              "11": focus_script(refuse_auto_on=("focus",))}.get(number, focus_script())
    with folder_app(monkeypatch, [script], tmp_path, track=True) as app:
        camera_id = open_one(app)
        log = app.factory.logs[camera_id]
        if number == "1":
            _, count, _ = live(app, camera_id, focus="auto")
            assert not [s for s in log.settings[count:] if s] and app.group.configs[camera_id].focus is None
            return
        live(app, camera_id, focus=60)
        assert app.group.configs[camera_id].focus == 60
        mark, count, response = live(app, camera_id, focus="auto")
        assert [s for s in log.settings[count:] if s] == [AUTO_FOCUS]
        assert "checking" not in states_since(app, camera_id, mark)
        if number in ("4", "11"):
            reason = "the camera refused the value" if number == "4" else "it still reads auto off"
            item = {"kind": "control_change_failed", "camera_ids": [camera_id], "control": "focus",
                    "text": auto_text(camera_id, reason)}
            assert item in response.json()["warnings"] and items(app, camera_id, "control_change_failed", "focus") == [item]
            assert app.group.configs[camera_id].focus == 60
            return
        assert app.group.configs[camera_id].focus is None
        assert app.status(camera_id)["controls"]["focus"]["auto"] is True
        # 11.5.3 item 5: the saved record keeps the ask of the auto set (its read-back equals it, so no second write)
        record = status_object(app, camera_id).restore_record()
        before = [True, True, 30] if number == "2" else [True, False, 50]
        assert record["ask"]["focus"] == [True, 60] and record["before"]["focus"] == before, record
        close_all(app)
        found = ControlSetting(auto=True, value=30) if number == "2" else ControlSetting(auto=False, value=50)
        assert sets_of(log, "focus", last_event(log, "close")) == [found]


def test_t_cap_303_a_reopen_with_auto(monkeypatch, tmp_path):
    """T-CAP-303 (5): 60, then a resolution change with `focus: "auto"`. The close of the reopen sets no focus; the new
    open reads auto off, 60, and sets focus auto on; the config holds None."""
    with folder_app(monkeypatch, [focus_script(modes=TWO_MODES, keeps_controls=True)], tmp_path) as app:
        camera_id = open_one(app)
        log = app.factory.logs[camera_id]
        response = app.apply([app.config(camera_id, focus=60)])
        assert response.status_code == 200, response.text
        app.wait_clock(1.0)
        response = app.apply([app.config(camera_id, width=1280, height=720, focus="auto")])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert log.opens.value == 2
        close, second_open = last_event(log, "close"), last_event(log, "open")
        assert not [d for event, _, d in log.events[close:second_open] if event == "set_controls" and "focus" in d]
        assert [d for event, _, d in log.events[second_open:] if event == "set_controls" and "focus" in d] == [AUTO_FOCUS]
        assert app.group.configs[camera_id].focus is None
        assert app.status(camera_id)["controls"]["focus"]["auto"] is True


def test_t_cap_303_auto_is_never_the_same_config():
    """T-CAP-303 (6): `same_config` with `focus: "auto"` against a current `focus: None` (or a number) is false."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera_group.camera_group import same_config

    current = CameraConfig(camera_id="a1b2", exposure_mode="MANUAL", exposure=-7)
    request = current.model_copy(update=dict(focus="auto"))
    assert not same_config(request, current) and not same_config(request, current.model_copy(update=dict(focus=30)))


def test_t_cap_303_auto_where_it_cannot_be_set(monkeypatch):
    """T-CAP-303 (7) and (9): `focus: "auto"` for a camera whose range gives `auto_supported` false (reads auto off,
    50), for a camera with focus absent, and for a source with `takes_focus_gain` false: no set names focus, one log
    line each, no warning item; the config holds None."""
    unsupported = FakeScript(controls=FOCUS_OFF_50, control_ranges=(("focus", 0, 250, 5, 0, False),))
    absent = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", False, False, None)))
    not_taken = FakeScript(controls=FOCUS_OFF_50, control_ranges=(FOCUS_RANGE,), takes_focus_gain=False)
    for script, line in ((unsupported, "Camera {} does not support auto focus. SkellyCam does not set it."),
                         (absent, "Camera {} has no focus control. SkellyCam does not set its focus."),
                         (not_taken, "Camera {}: this source does not set the focus. SkellyCam ignores focus auto.")):
        with capture_logs() as logs, capture_app(monkeypatch, [script]) as app:
            camera_id = open_one(app)
            response = app.apply([app.config(camera_id, focus="auto")])
            assert response.status_code == 200, response.text
            app.wait_clock(1.0)
            assert not sets_of(app.factory.logs[camera_id], "focus"), line
            assert logs.messages().count(line.format(camera_id)) == 1, (line, logs.messages())
            assert app.group.configs[camera_id].focus is None and app.status(camera_id)["warnings"] == []


def test_t_cap_303_a_first_open_with_auto(monkeypatch, tmp_path):
    """T-CAP-303 (8): a first open with `focus: "auto"` of a camera that reads auto off, 50: the open sets focus auto on
    after the exposure call; the config holds None; the close sets auto off, 50 (the state found)."""
    with folder_app(monkeypatch, [FakeScript(controls=FOCUS_OFF_50, control_ranges=(FOCUS_RANGE,))], tmp_path) as app:
        camera_id = open_one(app, focus="auto")
        log = app.factory.logs[camera_id]
        assert log.settings[:3] == [{}, {"exposure": ControlSetting(auto=False, value=-7)}, AUTO_FOCUS]
        assert app.group.configs[camera_id].focus is None and app.state(camera_id) == "ready"
        close_all(app)
        assert sets_of(log, "focus", last_event(log, "close")) == [ControlSetting(auto=False, value=50)]


@pytest.mark.parametrize("case", ["reads auto on", "no auto mode", "source takes no focus"])
def test_t_cap_305_a_first_open_with_auto_and_no_call(monkeypatch, case):
    """T-CAP-305 (11.5.2 item 4 [T34V 4]): a first open with `focus: "auto"` of (1) a camera that reads auto on; (2) a
    camera whose range gives `auto_supported` false (reads auto off, 50); (3) a source with `takes_focus_gain` false.
    No set call names focus; the config holds None; (2) and (3) log one line."""
    script = {"reads auto on": focus_script(),
              "no auto mode": FakeScript(controls=FOCUS_OFF_50, control_ranges=(("focus", 0, 250, 5, 0, False),)),
              "source takes no focus": FakeScript(controls=FOCUS_OFF_50, control_ranges=(FOCUS_RANGE,),
                                                  takes_focus_gain=False)}[case]
    with capture_logs() as logs, capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app, focus="auto")
        assert not sets_of(app.factory.logs[camera_id], "focus")
        assert app.group.configs[camera_id].focus is None and app.state(camera_id) == "ready"
        line = {"no auto mode": f"Camera {camera_id} does not support auto focus. SkellyCam does not set it.",
                "source takes no focus": f"Camera {camera_id}: this source does not set the focus. SkellyCam ignores focus auto."}
        if case in line:
            assert logs.messages().count(line[case]) == 1, logs.messages()


@pytest.mark.parametrize("fails", ["exposure", "gain"])
def test_t_cap_306_auto_that_works_beside_a_failed_change(monkeypatch, tmp_path, fails):
    """T-CAP-306 (11.5.4 [T34V 4], U14): `focus: 60`, then one request with `focus: "auto"` and (1) an exposure change
    whose set fails, (2) a gain change whose set fails. The auto set works: the status reads auto on; the server config
    and the response give `focus: None`; the record start gives no `auto_control` for focus."""
    faults = (None, "error") if fails == "exposure" else (None, None, "error")  # live changes: 60, then in order
    script = focus_script(control_ranges=(FOCUS_RANGE, GAIN_RANGE), live_set_faults=faults)
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app)
        assert app.apply([app.config(camera_id, focus=60)]).status_code == 200
        app.wait_clock(1.0)
        change = dict(exposure=-8) if fails == "exposure" else dict(gain=8)
        response = app.apply([app.config(camera_id, focus="auto", **change)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        app.wait_clock(1.0)
        assert app.status(camera_id)["controls"]["focus"]["auto"] is True
        assert response.json()["camera_configs"][camera_id]["focus"] is None, response.text
        assert app.group.configs[camera_id].focus is None
        started = app.record_start(tmp_path)
        assert started.status_code == 200, started.text
        assert not [w for w in started.json()["warnings"] if w.get("control") == "focus"], started.text
        assert app.record_stop().status_code == 200


def test_t_cap_307_auto_with_no_call_clears_the_focus_items(monkeypatch):
    """T-CAP-307 (11.5.4 [T34V 4]): an open with `focus: 60` whose write fails (the camera still reads auto on) gives
    `control_change_failed` for focus; then `focus: "auto"`: no call (the camera reads auto on), the config holds None,
    and the focus items clear."""
    with capture_app(monkeypatch, [focus_script(refuse_auto_off=(("focus", 1),))], track=True) as app:
        camera_id = open_one(app, focus=60)
        assert len(items(app, camera_id, "control_change_failed", "focus")) == 1
        _, count, _ = live(app, camera_id, focus="auto")
        assert not [s for s in app.factory.logs[camera_id].settings[count:] if s]
        assert app.group.configs[camera_id].focus is None
        assert items(app, camera_id, "control_change_failed", "focus") == []


def test_t_cap_308_a_hang_of_the_live_auto_set(monkeypatch):
    """T-CAP-308 (11.5.4, 6.6; camera safety): `focus: 60`, then `focus: "auto"` whose set hangs after `changed()`
    (`hang_s` 1.5). The camera is `dead`, stage `streaming`, code `hung`; after the hang no call of the source comes; the
    record holds "before" auto on, 30 and the ask `[true, 60]`."""
    with capture_app(monkeypatch, [focus_script(hang_on_control="focus", hang_s=1.5)]) as app:
        camera_id = open_one(app)
        log = app.factory.logs[camera_id]
        assert app.apply([app.config(camera_id, focus=60)]).status_code == 200
        app.wait_clock(1.0)
        log.arm_hang()
        app.apply([app.config(camera_id, focus="auto")])
        app.wait_state(camera_id, "dead")
        failure = app.status(camera_id)["failure"]
        assert (failure["stage"], failure["code"]) == ("streaming", "hung"), failure
        app.wait(lambda: app.status(camera_id)["closed"], "the loop ends")
        taken = len(log.taken)
        time.sleep(0.3)
        hang = last_event(log, "hang")
        assert [event for event, _, _ in log.events[hang + 1:] if event in ("set_controls", "close")] == []
        assert len(log.taken) == taken
        record = status_object(app, camera_id).restore_record()
        assert record["before"]["focus"] == [True, True, 30] and record["ask"]["focus"] == [True, 60], record


@pytest.mark.parametrize("path", ["create", "spare", "keep_failed", "carry_failed"])
def test_t_cap_309_the_group_never_stores_auto(monkeypatch, path):
    """T-CAP-309 (11.5.4 [T34V 13]): the places where the group keeps a request with no camera loop store `focus:
    "auto"` as None: (1) a first connect whose open fails (`CameraGroup.create`); (2) a failed camera that an unselect
    and a select keep failed (`keep_failed`); (3) a failed camera of a closed group carried into the new group
    (`carry_failed`); (4) a new camera of a running group that takes a spare status, and whose open fails. The apply
    response gives None too."""
    from skellycam.tests.capture.test_spare_places import CLOSE, dead_group

    if path == "create":
        with capture_app(monkeypatch, [focus_script(fail_opens=(1,))]) as app:
            app.detect()
            camera_id = app.factory.camera_ids[0]
            response = app.apply([app.config(camera_id, focus="auto")])
            assert response.status_code == 200, response.text
            app.wait_state(camera_id, "failed")
            assert app.group.configs[camera_id].focus is None
            assert response.json()["camera_configs"][camera_id]["focus"] is None, response.text
        return
    if path == "spare":
        with capture_app(monkeypatch, [FakeScript(), focus_script(fail_opens=(1,))]) as app:
            first, second = app.factory.camera_ids
            open_one(app)
            response = app.apply([app.config(first), app.config(second, focus="auto")])
            assert response.status_code == 200, response.text
            app.wait_state(second, "failed")
            assert app.group.configs[second].focus is None
            assert response.json()["camera_configs"][second]["focus"] is None, response.text
        return
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove")]) as app:
        first, second = app.factory.camera_ids
        dead_group(app, [first, second], [second])
        assert app.apply([app.config(second, use_this_camera=False)]).status_code == 200
        response = app.apply([app.config(second, focus="auto" if path == "keep_failed" else None)])
        assert response.status_code == 200, response.text
        assert app.state(second) == "dead" and app.group.configs[second].focus is None
        assert response.json()["camera_configs"][second]["focus"] is None, response.text
        if path == "keep_failed":
            return
        assert app.client.delete(CLOSE).status_code == 200
        response = app.apply([app.config(first), app.config(second, focus="auto")], carry=True)
        assert response.status_code == 200, response.text
        assert app.state(second) == "dead" and app.group.configs[second].focus is None
        assert response.json()["camera_configs"][second]["focus"] is None, response.text


def test_t_cap_303_auto_during_a_recording(monkeypatch, tmp_path):
    """T-CAP-303 (10): 60, then `focus: "auto"` while a recording runs: HTTP 409; no set; the config keeps 60."""
    with capture_app(monkeypatch, [focus_script()]) as app:
        camera_id = open_one(app, focus=60)
        log = app.factory.logs[camera_id]
        started = app.record_start(tmp_path)
        assert started.status_code == 200, started.text
        count = len(log.settings)
        refused = app.apply([app.config(camera_id, focus="auto")])
        assert refused.status_code == 409, refused.text
        assert not [s for s in log.settings[count:] if s] and app.group.configs[camera_id].focus == 60
        assert app.record_stop().status_code == 200


def test_the_grid_clamp_of_a_focus_or_gain_value():
    """11.5.2 item 4 and 11.5.4 [AP5N 15]: a value outside the range goes to its end; a value off the grid goes to the
    nearest value of the grid (half up); with no range the value stays."""
    clamp = product("skellycam.core.camera.capture.camera_loop").grid_value
    assert [clamp(v, (0, 250, 5, 0, True)) for v in (300, -3, 62, 63, 250, 0)] == [250, 0, 60, 65, 250, 0]
    assert clamp(7, (1, 10, 3, 1, True)) == 7 and clamp(9, (1, 10, 3, 1, True)) == 10 and clamp(11, (1, 10, 3, 1, True)) == 10
    assert clamp(42, None) == 42 and clamp(42, (0, 100, 0, 0, True)) == 42


def test_the_status_controls_of_the_record_start_check_skip_unsettable_focus(monkeypatch, tmp_path):
    """11.3 [8KWZ]: the record start check covers exposure, gain and focus. A camera whose gain still reads auto on
    after the open gives one `auto_control` item for gain, with the text of 11.3."""
    script = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 30)),
                        reports_auto=("gain",))
    with capture_logs() as logs, capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app)
        started = app.record_start(tmp_path)
        assert started.status_code == 200, started.text
        item = {"kind": "auto_control", "camera_ids": [camera_id], "control": "gain",
                "text": f"Camera {camera_id}: gain is in auto mode at the start of the recording"}
        assert started.json()["warnings"] == [item]
        assert any(item["text"] in message for message in logs.messages(logging.WARNING))
        assert app.record_stop().status_code == 200


# ---------------------------------------------------------------------------
# The fix round of the review of lane 3c-B
# ---------------------------------------------------------------------------

@pytest.mark.alone  # Q1584: a no-trip window of 5 s of real time
@pytest.mark.capture_timing
def test_no_control_call_after_the_stop_of_the_control_thread(monkeypatch):
    """6.6, 11.5.3 item 5 [AP5N 2]: a live change of exposure and gain whose exposure set takes 3 s and gain set 4 s (real
    time); the group closes while the exposure set runs. No gain set comes after the stop: the wait of the stop covers
    the one call. The close restores the exposure, and the record is empty. The gain is reported as not applied."""
    script = FakeScript(control_ranges=(GAIN_RANGE,), live_set_delays=((1, 3.0), (2, 4.0)))
    with capture_app(monkeypatch, [script], virtual=False) as app:
        camera_id = open_one(app)
        log, source, status = app.factory.logs[camera_id], app.factory.sources[camera_id], status_object(app, camera_id)
        start, result = len(log.events), {}
        apply = threading.Thread(target=lambda: result.update(
            response=app.apply([app.config(camera_id, exposure=-8, gain=4)])), daemon=True)
        apply.start()
        app.wait(lambda: sets_of(log, "exposure", start), "the live exposure set starts")
        closed = app.client.delete("/skellycam/camera/group/close/all")
        app.wait(lambda: log.closes.value >= 1, "the close")
        time.sleep(5.0)  # a late gain call of the control thread is done now
        apply.join(30)
        assert sets_of(log, "gain", start) == [], log.events[start:]
        close = last_event(log, "close")
        after = [detail for event, _, detail in log.events[close:] if event == "set_controls"]
        assert after == [{"exposure": ControlSetting(auto=False, value=-6)}], after
        record = status.restore_record()
        assert source.diagnostics()["restore_ok"] is True and record == {}, record
        assert closed.status_code == 200, closed.text
        assert any(item["control"] == "gain" and item["kind"] == "control_change_failed" and "not applied" in item["text"]
                   for item in status.warning_items("camera_warnings")), status.warning_items("camera_warnings")
        response = result["response"]  # the camera ends before its answer: the config keeps the earlier gain
        assert response.status_code == 200 and response.json()["camera_configs"][camera_id]["gain"] == 0, response.text


def stuck_loop(monkeypatch, config, source):
    """A hand-built loop whose control thread is still in a call after the wait of the stop (1.05 s here)."""
    import queue
    from types import SimpleNamespace

    from skellycam.core.camera.capture import camera_loop
    from skellycam.tests.capture.test_camera_requests import bare_loop

    monkeypatch.setattr(camera_loop, "BOUNDED_CALL_LIMIT_S", 0.05)
    release = threading.Event()
    busy = threading.Thread(target=lambda: release.wait(10), daemon=True)  # a control call that runs on
    busy.start()
    loop = bare_loop(config)
    loop.control = SimpleNamespace(stop=threading.Event(), requests=queue.Queue(), thread=busy)
    loop.source, loop.starts = source, []
    loop._start_up = lambda: loop.starts.append(1)
    loop._close_rings = loop._add_replaced = loop._close_encoder = lambda: None
    loop._retire = lambda role: None
    loop._publish_diagnostics = loop._flush_diagnostics = loop._stop_decode = lambda: None
    loop.failure_code, loop.end_state, loop.replaced_total, loop.failed = None, None, 0, False
    return loop, release


def test_the_close_does_not_restore_while_a_control_call_still_runs(monkeypatch):
    """6.6, 11.5.3 item 5: the control thread is still in a call after the wait of the stop. `_end` closes the source
    with no restore, so no restore set meets the late write, and the record stays."""
    from types import SimpleNamespace

    from skellycam.core.camera.config.camera_config import CameraConfig

    closes = []
    loop, release = stuck_loop(monkeypatch, CameraConfig(camera_id="a1b2", exposure_mode="MANUAL", exposure=-7),
                               SimpleNamespace(close=lambda **kwargs: closes.append(kwargs)))
    loop._end(False)
    release.set()
    assert closes and closes[0]["restore"] is False, closes


def test_a_reopen_while_a_control_call_still_runs_fails_the_camera(monkeypatch, tmp_path):
    """11.5.3 items 5 and 6: a reopen whose control thread is still in a call after the wait of the stop. The loop does
    not open the camera again: `_reopen` raises `control-failed`, and the later `_end` closes the source with no restore
    (the camera failure is not a wedge code). The restore record stays on disk, complete: focus with "before" auto on."""
    from skellycam.core.camera.capture.source import CaptureFailure
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.tests.capture.test_restore_focus_gain import Camera, open_like_the_loop

    camera = Camera(focus_script(), tmp_path)
    camera.keeper(monkeypatch)
    source = camera.source()
    open_like_the_loop(source, focus=30)
    entry = camera.entry()
    assert entry["record"]["before"]["focus"] == [True, True, 30], entry
    config = CameraConfig(camera_id=camera.camera_id, exposure_mode="MANUAL", exposure=-7)
    loop, release = stuck_loop(monkeypatch, config, source)
    try:
        with pytest.raises(CaptureFailure) as failure:
            loop._reopen(config.model_copy(update=dict(resolution=dict(width=1280, height=720))))
        assert failure.value.code == "control-failed" and "did not end" in failure.value.reason, failure.value
        assert loop.starts == [] and camera.log.closes.value == 0
        loop.failure_code = failure.value.code  # as `_fail` does in `run`
        loop._end(False)
    finally:
        release.set()
    close = last_event(camera.log, "close")
    assert camera.log.opens.value == 1 and camera.log.closes.value == 1
    assert [event for event, _, _ in camera.log.events[close:] if event == "set_controls"] == []
    assert camera.entry() == entry


def test_a_switch_to_auto_applies_the_focus_of_the_request(monkeypatch):
    """The owner, 2026-12-08 ("agree, apply the focus"): a request that changes `MANUAL` to `AUTO` and gives focus 60.
    The control thread sets focus 60 before the first exposure trial of the search; the config then holds 60."""
    with capture_app(monkeypatch, [focus_script(brightness=BRIGHTNESS)]) as app:
        camera_id = open_one(app)
        log = app.factory.logs[camera_id]
        start = len(log.settings)
        response = app.apply([app.config(camera_id, exposure_mode="AUTO", focus=60)])
        assert response.status_code == 200, response.text
        assert response.json()["camera_configs"][camera_id]["focus"] == 60, response.text
        app.wait_state(camera_id, "ready", "too_slow")
        later = [s for s in log.settings[start:] if s]
        assert later[0] == {"focus": ControlSetting(auto=False, value=60)}, later
        assert sets_of(log, "focus", 0)[-1:] == [ControlSetting(auto=False, value=60)] and len(later) > 1
        app.wait(lambda: app.group.configs[camera_id].focus == 60, "the config holds focus 60")


def test_no_focus_write_at_an_open_within_one_step(monkeypatch):
    """11.5.2 item 1 [AP5N 14]: (1) a reopen whose read is one step (5) from the config value writes nothing and stores
    the read; (2) a control with no range (step 0) whose read equals the config value gets no write."""
    script = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 30)),
                        control_ranges=(FOCUS_RANGE,), modes=TWO_MODES, keeps_controls=True, reopen_shift=(("focus", 5),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app, focus=30)
        log = app.factory.logs[camera_id]
        response = app.apply([app.config(camera_id, width=1280, height=720, focus=30)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert log.opens.value == 2 and sets_of(log, "focus") == []
        assert app.group.configs[camera_id].focus == 35
    no_range = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 30)))
    with capture_app(monkeypatch, [no_range]) as app:
        camera_id = open_one(app, focus=30)
        assert sets_of(app.factory.logs[camera_id], "focus") == []


def test_the_grid_clamp_rounds_a_half_up():
    """11.5.2 item 4 [AP5N 15]: a value exactly at a half step goes up."""
    clamp = product("skellycam.core.camera.capture.camera_loop").grid_value
    assert clamp(5, (0, 20, 10, 0, True)) == 10 and clamp(15, (0, 20, 10, 0, True)) == 20


def test_a_focus_change_during_a_rate_check_does_not_hold_its_verdict():
    """11.5.4 [AP5N 3]: a focus change ("config") waits in the signals when the rate check of an earlier change ends;
    the check still sets its verdict. A waiting change that starts a check holds it (agent 27)."""
    from skellycam.core.camera.capture import rate_check
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.tests.capture.test_camera_requests import bare_loop

    config = CameraConfig(camera_id="a1b2", exposure_mode="MANUAL", exposure=-7)
    for kind, state in (("config", "ready"), ("check", "checking")):
        loop = bare_loop(config, state="checking")
        period = round(1e9 / 30)
        first = rate_check.CHECK_SKIP + 1
        loop.check = dict(after=0, first=1, start=(first, first * period), deadline=10**18)
        loop.signals.put((kind, 0, config))
        last = first + rate_check.CHECK_FRAMES - 1
        loop._feed_check(last, last * period)
        assert loop.status.state == state, kind


def test_a_fixed_lens_gets_no_focus_call(monkeypatch):
    """11.5.2 item 4: focus with a range whose min equals its max (a fixed lens) gets no call, also when it reads auto
    on; the config holds `focus: None` (changed on 2026-12-09) [T34V 14], also for a focus value."""
    script = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 40)),
                        control_ranges=(("focus", 40, 40, 0, 40, True),))
    for focus in (None, 40):
        with capture_app(monkeypatch, [replace(script)]) as app:
            camera_id = open_one(app, focus=focus)
            assert sets_of(app.factory.logs[camera_id], "focus") == []
            assert app.group.configs[camera_id].focus is None


def test_the_open_clamps_a_config_value_outside_the_range(monkeypatch):
    """11.5.2 item 4, 11.5.4 [AP5N 15]: an open with focus 300 on a range 0 to 250 sets 250, gives
    `control_value_clamped` in `camera_warnings`, and the config stores 250."""
    with capture_app(monkeypatch, [focus_script()]) as app:
        camera_id = open_one(app, focus=300)
        assert sets_of(app.factory.logs[camera_id], "focus") == [ControlSetting(auto=False, value=250)]
        assert items(app, camera_id, "control_value_clamped", "focus")[0]["text"] == (
            f"Camera {camera_id}: focus 300 is outside the range 0 to 250. SkellyCam set 250.")
        assert app.group.configs[camera_id].focus == 250 and app.state(camera_id) == "ready"


def test_the_gain_failure_text_at_the_open(monkeypatch):
    """11.5.5: the camera refuses gain auto off at the open. The open goes on; `camera_warnings` has
    `control_change_failed` for gain with the text of 11.5.5."""
    script = FakeScript(controls=(("exposure", True, False, -6), ("gain", True, True, 12), ("focus", True, False, 30)),
                        control_ranges=(GAIN_RANGE,), refuse_auto_off=(("gain", 1),))
    with capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app)
        assert app.state(camera_id) == "ready"
        assert [item["text"] for item in items(app, camera_id, "control_change_failed", "gain")] == [
            f"Camera {camera_id}: the gain could not be set: the camera refused auto off for gain."]


def test_a_failed_live_gain_change(monkeypatch):
    """11.5.5, U14: a live gain change to 8 whose set returns an error. The camera stays `ready` with gain 4; the
    response and `camera_warnings` have `control_change_failed` for gain."""
    with capture_app(monkeypatch, [FakeScript(control_ranges=(GAIN_RANGE,), live_set_faults=("error",))]) as app:
        camera_id = open_one(app, gain=4)
        response = app.apply([app.config(camera_id, gain=8)])
        assert response.status_code == 200, response.text
        assert [w["control"] for w in response.json()["warnings"] if w["kind"] == "control_change_failed"] == ["gain"]
        assert len(items(app, camera_id, "control_change_failed", "gain")) == 1
        app.wait_clock(1.0)
        assert app.group.configs[camera_id].gain == 4 and app.state(camera_id) == "ready"


def test_a_live_change_of_two_controls_where_one_fails(monkeypatch):
    """11.5.4: a live change of exposure -8 and focus 60; the exposure set works, the focus set fails. The exposure
    stays changed (with its rate check); the focus keeps its earlier value (None); only focus has
    `control_change_failed`."""
    with capture_app(monkeypatch, [focus_script(live_set_faults=(None, "error"))]) as app:
        camera_id = open_one(app)
        log = app.factory.logs[camera_id]
        count = len(log.settings)
        response = app.apply([app.config(camera_id, exposure=-8, focus=60)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert [s for s in log.settings[count:] if s] == [{"exposure": ControlSetting(auto=False, value=-8)},
                                                         {"focus": ControlSetting(auto=False, value=60)}]
        assert [(w["kind"], w["control"]) for w in response.json()["warnings"]] == [("control_change_failed", "focus")]
        app.wait(lambda: app.group.configs[camera_id].exposure == -8, "the exposure change lands")
        assert app.group.configs[camera_id].focus is None
        assert len(items(app, camera_id, "control_change_failed", "focus")) == 1


def test_one_log_line_for_a_live_value_on_a_source_that_takes_no_focus(monkeypatch):
    """11.5.4: a live apply with focus 40 on a source with `takes_focus_gain` false: one log line, no set."""
    script = FakeScript(control_ranges=(FOCUS_RANGE,), takes_focus_gain=False)
    with capture_logs() as logs, capture_app(monkeypatch, [script]) as app:
        camera_id = open_one(app)
        assert app.apply([app.config(camera_id, focus=40)]).status_code == 200
        line = f"Camera {camera_id}: this source does not set the focus. SkellyCam ignores focus 40."
        assert logs.messages().count(line) == 1


def test_a_clamp_item_of_a_control_that_keeps_its_value_reaches_camera_warnings(monkeypatch):
    """11.5.4 [AP5N 15]: focus is 250; a live change of exposure -8 and focus 300. Focus clamps to 250 (no set); the
    clamp item goes into the response and into `camera_warnings`."""
    with capture_app(monkeypatch, [focus_script()]) as app:
        camera_id = open_one(app, focus=250)
        log = app.factory.logs[camera_id]
        count = len(log.settings)
        response = app.apply([app.config(camera_id, exposure=-8, focus=300)])
        assert response.status_code == 200, response.text
        app.wait_state(camera_id, "ready")
        assert [s for s in log.settings[count:] if s] == [{"exposure": ControlSetting(auto=False, value=-8)}]
        item = {"kind": "control_value_clamped", "camera_ids": [camera_id], "control": "focus",
                "text": f"Camera {camera_id}: focus 300 is outside the range 0 to 250. SkellyCam set 250."}
        assert item in response.json()["warnings"] and item in app.status(camera_id)["warnings"]
