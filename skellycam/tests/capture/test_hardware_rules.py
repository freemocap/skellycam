"""The parts of the hardware tests of step 3c that need no camera (specs/windows-capture.md 16.8): the sharpness
number, the pass rules, the summary, the in-process source session and the stop rule of ADR-JHK0 rule 8. They use
synthetic images and `FakeSource`, so that a reviewer can check the code of T-CAP-77, T-CAP-78, T-CAP-287 and
T-CAP-288 with no hardware. No image is written to a file."""

import json
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from skellycam.tests.capture import capture_hardware as hw
from skellycam.tests.capture.fake_source import FakeScript, FakeSource, fake_link

HD = ((1280, 720, 30, 1, "MJPG"),)


@pytest.fixture
def run_state(monkeypatch, tmp_path):
    """A clean stop list, dead set and results file for each test."""
    monkeypatch.setattr(hw, "STOPPED", [])
    monkeypatch.setattr(hw, "DEAD", set())
    monkeypatch.setattr(hw, "HAND_RESTORE", [], raising=False)
    monkeypatch.setattr(hw, "RESULTS", tmp_path / "results.jsonl")
    return hw


def results(state):
    return [json.loads(line) for line in state.RESULTS.read_text(encoding="utf-8").splitlines()]


def jpeg(image):
    return cv2.imencode(".jpg", image)[1].tobytes()


def checkerboard(square=64):
    y, x = np.mgrid[0:720, 0:1280]
    return (((y // square + x // square) % 2) * 255).astype(np.uint8)


def test_gray_numbers_give_the_laplacian_variance_and_the_mean_of_the_eighth_frame():
    sharp = hw.gray_numbers(jpeg(checkerboard()))
    blurred = hw.gray_numbers(jpeg(cv2.GaussianBlur(checkerboard(), (0, 0), 24)))
    flat = hw.gray_numbers(jpeg(np.full((720, 1280, 3), 100, np.uint8)))
    assert sharp[0] > 10 * blurred[0] > 0
    assert abs(sharp[1] - 127.5) < 2 and abs(flat[1] - 100) < 1 and flat[0] < 1
    assert hw.gray_numbers(b"not a jpeg") is None


def test_frame_numbers_take_the_means_of_the_frames_that_decode():
    frames = iter([b"bad", jpeg(np.full((720, 1280), 50, np.uint8)), jpeg(np.full((720, 1280), 150, np.uint8))])
    source = SimpleNamespace(read_frame=lambda timeout_s: SimpleNamespace(payload=next(frames)))
    numbers = hw.frame_numbers(source, count=2)
    assert numbers["frames"] == 2 and abs(numbers["mean"] - 100) < 1 and numbers["sharpness"] < 1
    with pytest.raises(AssertionError, match="no frame"):
        hw.frame_numbers(SimpleNamespace(read_frame=lambda timeout_s: None), count=1)
    with pytest.raises(AssertionError, match="decoded"):
        hw.frame_numbers(SimpleNamespace(read_frame=lambda timeout_s: SimpleNamespace(payload=b"bad")), count=1)


def test_the_written_value_is_the_first_ask_that_names_the_control():
    records = [dict(names=["exposure"], ask={"exposure": [False, -7]}),
               dict(names=["focus"], ask={"focus": [False, 42]}), dict(names=["focus"], ask={})]
    assert hw.written_value(records, "focus") == 42 and hw.written_value(records, "gain") is None


def test_the_focus_gate_of_t_cap_77():
    before = dict(sharpness=100.0)
    assert hw.focus_gate(42, [False, 42], before, dict(sharpness=80.0)) == []
    assert len(hw.focus_gate(42, [False, 42], before, dict(sharpness=79.9))) == 1
    assert len(hw.focus_gate(42, [True, 42], before, dict(sharpness=100.0))) == 1
    assert len(hw.focus_gate(42, [False, 40], before, dict(sharpness=50.0))) == 2


def test_differs_compares_the_value_only_with_auto_off():
    def control(auto, value, present=True):
        return dict(present=present, auto=auto, value=value)
    before = dict(exposure=control(True, -6), focus=control(True, 30), gain=control(False, 0))
    assert hw.differs(before, dict(exposure=control(True, -7), focus=control(True, 99), gain=control(False, 0))) == []
    assert hw.differs(before, dict(exposure=control(False, -6), focus=control(True, 30), gain=control(False, 4))) == [
        "exposure", "gain"]
    assert hw.differs(before, dict(exposure=control(True, -6), gain=control(False, 0))) == ["focus"]


def test_held_state_and_restore_before_give_the_form_of_recheck():
    from skellycam.core.camera.capture.source import ControlValue

    state = {"exposure": ControlValue(True, True, -6), "white_balance": ControlValue(True, True, 4000)}
    assert hw.held_state(state) == {"exposure": dict(present=True, auto=True, value=-6)}
    diagnostics = dict(exposure_before=-6, exposure_before_auto=True, focus_before=30, focus_before_auto=False,
                       gain_before=None, gain_before_auto=False, white_balance_before=4000)
    assert hw.restore_before(diagnostics) == {"exposure": dict(present=True, auto=True, value=-6),
                                              "focus": dict(present=True, auto=False, value=30)}


def test_the_search_rule_of_t_cap_288():
    good = dict(state="done", reason=None, gain=100)
    assert hw.search_problems(good, 12.0, (0, 255, 1), "ready", 40.0) == []
    assert hw.search_problems(good, 12.0, None, "too_slow", 40.0) == []
    assert hw.search_problems(dict(state="failed", reason="no-value-kept-rate"), 12.0, None, "ready", 40.0) == []
    assert hw.search_problems(dict(state="failed", reason="stalled"), 12.0, None, "too_slow", 40.0) == []
    assert len(hw.search_problems(dict(state="failed", reason="odd"), 12.0, None, "ready", 40.0)) == 1
    assert len(hw.search_problems(dict(good, gain=128), 12.0, (0, 255, 1), "ready", 40.0)) == 1  # the cap is 127
    assert len(hw.search_problems(good, 40.1, (0, 255, 1), "ready", 40.0)) == 1
    assert len(hw.search_problems(good, None, (0, 255, 1), "failed", 40.0)) == 2
    assert hw.search_problems(None, 1.0, None, "ready", 40.0) == ["no search result"]


def test_the_change_rule_of_t_cap_78():
    focus = dict(control="focus", value=0, readback=dict(auto=False, value=0), state="ready", states=["ready"],
                 rate_before=30.0, rate_after=29.2)
    assert hw.change_problems(focus) == []
    assert len(hw.change_problems(dict(focus, rate_after=29.0))) == 1  # more than 3 % lower
    assert len(hw.change_problems(dict(focus, states=["ready", "checking"]))) == 1
    assert len(hw.change_problems(dict(focus, readback=dict(auto=True, value=0)))) == 1
    gain = dict(control="gain", value=4, readback=dict(auto=False, value=4), state="ready", states=["checking"],
                reads=[dict(value=4, auto=False)], rate_before=None, rate_after=None)
    assert hw.change_problems(gain) == []
    assert len(hw.change_problems(dict(gain, state="too_slow", reads=[dict(auto=False, value=5)]))) == 2


def test_rate_of_ring_frames():
    assert hw.rate_of([(k, k * 33_333_333) for k in range(31)]) == pytest.approx(30.0, rel=1e-6)
    assert hw.rate_of([(0, 5)]) is None


def test_the_summary_is_json_in_the_given_folder(tmp_path, capsys):
    path = hw.write_summary(tmp_path, "T-CAP-77", dict(camera="C922", before=dict(sharpness=1.5)))
    assert path.parent == tmp_path and json.loads(path.read_text(encoding="utf-8")) == dict(
        test="T-CAP-77", camera="C922", before=dict(sharpness=1.5))
    assert str(path) in capsys.readouterr().out


def test_a_wedge_stops_all_and_gets_no_call(run_state):
    def no_call():
        raise AssertionError("a wedged camera gets no call")
    for diagnostics, error in (({"fail_code": "stalled", "restore_ok": None}, None),
                               ({"restore_ok": False}, SimpleNamespace(hung=True))):
        assert hw.check_restore("T-CAP-78", "C922", "cam", diagnostics, error, make_source=no_call) == "wedged"
    assert len(run_state.STOPPED) == 2


def test_a_good_restore_does_not_stop(run_state):
    """A restore that read back, and a close with no first read (nothing was read, so nothing was set), do not stop."""
    assert hw.check_restore("T-CAP-78", "C922", "cam", {"restore_ok": True}) == "ok"
    assert hw.check_restore("T-CAP-78", "C922", "cam", {"restore_ok": None, "focus_before_auto": None}) == (
        "nothing to restore")
    assert run_state.STOPPED == []


def test_a_restore_that_did_not_run_after_a_first_read_stops_all_with_no_call(run_state, capsys):
    """H2: `restore_ok` null after a first read (for example `control_stuck`, or a close with restore=False) is a
    failed restore. It stops all, and the camera gets no further call."""
    def no_call():
        raise AssertionError("a restore that did not run gets no further call")
    diagnostics = dict(restore_ok=None, focus_before=30, focus_before_auto=True, focus_present=True, focus_auto=False,
                       focus_value=30)
    assert hw.check_restore("T-CAP-78", "C922", "cam", diagnostics, make_source=no_call) == "not run"
    assert len(run_state.STOPPED) == 1
    block = run_state.HAND_RESTORE[-1]
    assert block["controls"]["focus"] == dict(before=dict(present=True, auto=True, value=30),
                                              last=dict(present=True, auto=False, value=30))
    assert "restore by hand" in capsys.readouterr().out


def test_close_and_check_stops_all_when_the_close_fails(run_state):
    """H2: a group close that does not give HTTP 200 (for example CamerasNotClosed) stops all: the product can still
    hold the camera."""
    def app_of(code, diagnostics):
        return SimpleNamespace(client=SimpleNamespace(delete=lambda path: SimpleNamespace(status_code=code)),
                               manager=SimpleNamespace(diagnostics=lambda: diagnostics))
    assert hw.close_and_check(app_of(200, {"cam": {"restore_ok": True}}), "C922", "T-CAP-78", "cam") == (
        {"restore_ok": True}, "ok")
    assert run_state.STOPPED == []
    assert hw.close_and_check(app_of(500, {}), "C922", "T-CAP-78", "cam")[1] == "close failed"
    assert len(run_state.STOPPED) == 1 and run_state.HAND_RESTORE[-1]["action"] == "restore by hand"


def test_stop_all_prints_the_hand_restore_block_and_the_summary_holds_it(run_state, tmp_path, capsys):
    """M2: each stop gives one block (the camera, each control with its state before and its last known state, and
    "restore by hand"), printed and in the JSON summary."""
    before = {"gain": dict(present=True, auto=True, value=12)}
    last = {"gain": dict(present=True, auto=False, value=12)}
    hw.stop_all("T-CAP-287", "C930e", "failed restore", before=before, last=last)
    out = capsys.readouterr().out
    assert "C930e" in out and "gain" in out and "restore by hand" in out
    path = hw.write_summary(tmp_path, "T-CAP-287", dict(camera="C930e"))
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["hand_restore"][0]["controls"]["gain"] == dict(before=before["gain"], last=last["gain"])
    assert saved["stopped"] == run_state.STOPPED


def test_a_failed_restore_gets_one_restore_with_the_product_call_then_stops_all(run_state):
    """ADR-JHK0 rule 8: the camera still answers (it reads focus auto off, 80, after the failed restore). One more
    restore with `recheck` of certify sets focus auto on again and reads it back; both results are recorded."""
    sources = []

    def make_source():
        sources.append(FakeSource(FakeScript(modes=HD, controls=(("focus", True, False, 80),)), camera_id="cam"))
        return sources[-1]
    diagnostics = dict(restore_ok=False, restore_failed=1, focus_before=80, focus_before_auto=True)
    assert hw.check_restore("T-CAP-287", "C930e", "cam", diagnostics, make_source=make_source) == "restored"
    from skellycam.core.camera.capture.source import ControlSetting
    assert len(sources) == 1 and [s for s in sources[0].log.settings if s] == [
        {"focus": ControlSetting(auto=True, value=80)}]
    assert len(run_state.STOPPED) == 1
    record = results(run_state)[-1]
    assert record["stop_all"] == "failed restore" and record["first"]["restore_ok"] is False
    assert record["second"] == "restored"


def test_a_kiyo_pro_that_still_answers_gets_the_one_second_restore(run_state):
    """Q1380 (the owner, 2026-12-09): a Kiyo Pro whose restore failed while it still answers gets the one extra
    restore call of ADR-JHK0 rule 8, as each other camera. Both results are recorded, and the run stops (Q1381)."""
    sources = []

    def make_source():
        sources.append(FakeSource(FakeScript(modes=HD, controls=(("focus", True, False, 80),)), camera_id="cam"))
        return sources[-1]
    diagnostics = dict(restore_ok=False, restore_failed=1, focus_before=80, focus_before_auto=True)
    assert hw.check_restore("T-CAP-77", "Kiyo Pro", "cam", diagnostics, make_source=make_source) == "restored"
    assert len(sources) == 1 and len(run_state.STOPPED) == 1
    record = results(run_state)[-1]
    assert (record["first"]["restore_ok"], record["second"]) == (False, "restored")


def test_a_wedged_kiyo_pro_gets_no_second_restore(run_state):
    def no_call():
        raise AssertionError("a wedged camera gets no call")
    diagnostics = dict(restore_ok=False, fail_code="stalled", focus_before=80, focus_before_auto=True)
    assert hw.check_restore("T-CAP-77", "Kiyo Pro", "cam", diagnostics, make_source=no_call) == "wedged"
    assert len(run_state.STOPPED) == 1


def test_the_kiyo_pro_rule_stops_all_on_a_wedge_of_any_camera(run_state):
    statuses = {"cam": {"state": "ready", "failure": None}}
    app = SimpleNamespace(devices={"C922": {"camera_id": "cam"}}, status=lambda camera_id: statuses[camera_id])
    with hw.kiyo_pro_rule(app, "C922", "T-CAP-78"):
        pass
    with pytest.raises(AssertionError):
        with hw.kiyo_pro_rule(app, "C922", "T-CAP-78"):
            raise AssertionError("not a wedge")
    assert run_state.STOPPED == []
    statuses["cam"] = {"state": "dead", "failure": {"code": "stalled"}}
    with pytest.raises(AssertionError):
        with hw.kiyo_pro_rule(app, "C922", "T-CAP-78"):
            raise AssertionError("the wait ended")
    with hw.kiyo_pro_rule(app, "C922", "T-CAP-78"):
        pass
    assert len(run_state.STOPPED) == 2 and run_state.DEAD == set()


def test_the_conftest_skips_each_hardware_test_after_a_stop(run_state):
    from skellycam.tests.capture import conftest

    hardware, other = SimpleNamespace(keywords={"camera_hardware": True}), SimpleNamespace(keywords={})
    conftest.pytest_runtest_setup(hardware)
    run_state.stop_all("T-CAP-77", "C930e", "wedged")
    conftest.pytest_runtest_setup(other)
    with pytest.raises(pytest.skip.Exception, match="ADR-JHK0 rule 8"):
        conftest.pytest_runtest_setup(hardware)


def device(camera_id="cam"):
    return dict(camera_id=camera_id, path=fake_link(0), vendor_id=0xFEED, product_id=0)


def test_the_source_session_keeps_a_restore_file_until_the_restore(monkeypatch, tmp_path, run_state):
    """T-CAP-77 steps on a fake: the focus write puts a record in the restore folder (a crash keeps it); the close
    restores auto focus, the record goes, and the session gives the restore result."""
    from skellycam.core.camera.capture import source as shared
    from skellycam.core.camera.capture.source import ControlSetting

    folder = tmp_path / "camera_restore"
    script = FakeScript(modes=HD, controls=(("focus", True, True, 30),))
    made = []
    with hw.source_in_process(monkeypatch, "C922", "T-CAP-77", device(), folder,
                              make_source=lambda: made.append(FakeSource(script, camera_id="cam")) or made[-1]) as session:
        assert shared.RESTORE_RECORDS["cam"].restore_record() == {}
        assert session.source.set_controls({})["focus"].auto is True
        numbers = hw.frame_numbers(session.source, count=3)
        got = session.source.set_controls({"focus": ControlSetting(auto=False, value=None)})["focus"]
        assert (got.auto, got.value, hw.written_value(session.records, "focus")) == (False, 30, 30)
        assert len(list(folder.glob("*.json"))) == 1
    assert abs(numbers["mean"] - 128) < 2
    assert session.restore == "ok" and session.diagnostics["restore_ok"] is True
    assert list(folder.glob("*.json")) == [] and run_state.STOPPED == []
    assert [s for s in made[0].log.settings if s][-1] == {"focus": ControlSetting(auto=True, value=30)}


def test_a_kiyo_pro_fault_in_the_source_session_marks_it_dead(monkeypatch, tmp_path, run_state):
    script = FakeScript(modes=HD, controls=(("focus", True, True, 30),))
    with pytest.raises(RuntimeError, match="a fault"):
        with hw.source_in_process(monkeypatch, "Kiyo Pro", "T-CAP-77", device(), tmp_path,
                                  make_source=lambda: FakeSource(script, camera_id="cam")):
            raise RuntimeError("a fault")
    assert run_state.DEAD == {"Kiyo Pro"}
    record = next(r for r in results(run_state) if "kiyo_pro_fault" in r)
    assert "a fault" in record["kiyo_pro_fault"] and "restore_ok" in record["diagnostics"]  # the source diagnostics
    assert len(run_state.STOPPED) == 1  # H1: each Kiyo Pro fault stops all, also one with no wedge code


def test_each_kiyo_pro_fault_in_the_kiyo_pro_rule_stops_all(run_state):
    """H1: a Kiyo Pro fault with no wedge code (here a failed assertion, or a `first-frame-timeout` failure) marks it
    dead and stops all, so that no later detection activates it."""
    statuses = {"cam": {"state": "failed", "failure": {"code": "first-frame-timeout"}}}
    app = SimpleNamespace(devices={"Kiyo Pro": {"camera_id": "cam"}}, status=lambda camera_id: statuses[camera_id])
    with hw.kiyo_pro_rule(app, "Kiyo Pro", "T-CAP-78"):
        pass
    assert run_state.DEAD == {"Kiyo Pro"} and len(run_state.STOPPED) == 1
    run_state.STOPPED.clear()
    run_state.DEAD.clear()
    statuses["cam"] = {"state": "ready", "failure": None}
    with pytest.raises(AssertionError):
        with hw.kiyo_pro_rule(app, "Kiyo Pro", "T-CAP-78"):
            raise AssertionError("not a wedge")
    assert run_state.DEAD == {"Kiyo Pro"} and len(run_state.STOPPED) == 1


@pytest.mark.parametrize("state", ["dead", "stopped"])
def test_detection_is_never_reached_after_a_dead_camera_or_a_stop(monkeypatch, run_state, state):
    """H1: a detection activates each camera, so after a dead camera or a stop no test makes a `HardwareApp`."""
    made = []
    monkeypatch.setattr(hw, "HardwareApp", lambda *args, **kwargs: made.append(args) or pytest.fail("a detection"))
    if state == "dead":
        run_state.DEAD.add("Kiyo Pro")
    else:
        run_state.STOPPED.append("T-CAP-77 C930e: wedged")
    with pytest.raises(pytest.skip.Exception):
        with hw.hardware_app(monkeypatch):
            pass
    assert made == []


def test_a_hung_call_in_the_source_session_stops_all_with_no_close(monkeypatch, tmp_path, run_state):
    """M1: a hung call in pytest stops all, and the session makes no call after it (no close, 6.8)."""
    from skellycam.core.camera.capture.source import CaptureFailure

    source = FakeSource(FakeScript(modes=HD, controls=(("focus", True, True, 30),)), camera_id="cam")
    closes = []
    original_close = source.close
    monkeypatch.setattr(source, "close", lambda *a, **k: closes.append(a) or original_close(*a, **k))

    def hang(changes):
        raise CaptureFailure("set controls", "a control call did not return", hung=True)
    with pytest.raises(CaptureFailure):
        with hw.source_in_process(monkeypatch, "C922", "T-CAP-77", device(), tmp_path, make_source=lambda: source):
            monkeypatch.setattr(source, "set_controls", hang)
            source.set_controls({})
    assert closes == [] and len(run_state.STOPPED) == 1
    source._stop.set()  # the fake delivery thread ends (a real hung source ends with the process, M1)


def test_a_failed_close_in_the_source_session_stops_all(monkeypatch, tmp_path, run_state):
    """A close that fails after the first read: the restore did not run, so the session stops all and raises."""
    from skellycam.core.camera.capture.source import CaptureFailure

    source = FakeSource(FakeScript(modes=HD, controls=(("focus", True, True, 30),)), camera_id="cam")

    def failing_close(restore=True, keep=()):
        source._stop.set()
        raise CaptureFailure("close", "Flush failed")
    with pytest.raises(CaptureFailure, match="Flush failed"):
        with hw.source_in_process(monkeypatch, "C922", "T-CAP-77", device(), tmp_path, make_source=lambda: source) as s:
            s.source.set_controls({})
            monkeypatch.setattr(source, "close", failing_close)
    assert s.restore == "not run" and len(run_state.STOPPED) == 1


def test_the_session_end_exits_hard_after_an_abandoned_call(monkeypatch):
    """M1: after a hung bounded call in a hardware run, the session end flushes the output and ends the process with
    the exit status (as the product does, camera_loop.py), so that the exit cannot block with the camera held. A run
    with no hardware (the fake hang tests of the quick set) ends as usual."""
    import os
    import sys

    from skellycam.tests.capture import conftest

    exits = []
    monkeypatch.setattr(os, "_exit", lambda code: exits.append(code))
    session = SimpleNamespace(exitstatus=1)
    for hardware, abandoned, expected in ((True, 0, []), (False, 1, []), (True, 1, [1])):
        monkeypatch.setattr(conftest, "HARDWARE", hardware)
        monkeypatch.setitem(sys.modules, "skellycam.core.camera.capture.bounded",
                            SimpleNamespace(abandoned=lambda count=abandoned: count))
        step = conftest.pytest_sessionfinish(session, 1)
        next(step)
        with pytest.raises(StopIteration):
            step.send(None)
        assert exits == expected


def test_live_changes_stop_when_the_camera_is_not_ready():
    """L2: T-CAP-78 makes no further live change after a change that leaves the camera not `ready`."""
    controls = {"focus": dict(present=True, min=0, max=250, step=5, default=30, value=30),
                "gain": dict(present=True, min=0, max=255, step=1, default=64, value=64),
                "white_balance": dict(present=True)}
    made = []

    def change(name, value):
        made.append((name, value))
        return dict(control=name, value=value, readback=dict(auto=False, value=value), state="ready", states=["ready"],
                    reads=[dict(value=value, auto=False)], rate_before=30.0, rate_after=30.0)
    changes, problems, notes = hw.run_live_changes(controls, change)
    assert made == [("focus", 0), ("focus", 30), ("gain", 0), ("gain", 64)] and problems == [] and notes == {}
    made.clear()

    def slow(name, value):
        return dict(change(name, value), state="too_slow")
    changes, problems, notes = hw.run_live_changes(controls, slow)
    assert made == [("focus", 0)] and len(problems) == 1 and "not ready" in notes["stopped"]
    _, problems, notes = hw.run_live_changes({"focus": dict(present=False), "gain": dict(present=True, min=5, max=5,
                                                                                         default=5, value=5)}, change)
    assert problems == [] and "gain_not_changed" in notes
    assert hw.run_live_changes({}, change)[1] == ["the status gives no `present: false` for focus",
                                                  "the status gives no `present: false` for gain"]


def test_the_replug_wait_detects_with_no_mode_list():
    """L1: the wait for the unplug and the plug lists the devices only (`modes=False`, which activates no camera)."""
    kiyo = SimpleNamespace(model_dump=lambda: dict(name="USB Video Device", vendor_id=0x1532, product_id=0x0E05,
                                                   camera_id="k1", path="p"))
    seen, answers = [], iter([[kiyo], [], [], [kiyo]])

    def detect(**kwargs):
        seen.append(kwargs)
        return next(answers)
    assert hw.wait_for_detection("Kiyo Pro", False, detect=detect, pause_s=0) is None
    assert hw.wait_for_detection("Kiyo Pro", True, detect=detect, pause_s=0)["camera_id"] == "k1"
    assert seen and all(kwargs == {"modes": False} for kwargs in seen)
    with pytest.raises(AssertionError, match="after"):
        hw.wait_for_detection("Kiyo Pro", True, detect=lambda **kwargs: [], timeout_s=0.0, pause_s=0)


KIYO_ID = "skellycam/tests/capture/test_hardware_focus_gain.py::test_t_cap_77_focus_holds_after_auto_off[Kiyo Pro]"


def test_each_kiyo_pro_hardware_item_comes_last_also_with_failed_first(tmp_path):
    """H1: a real collection of the hardware files, with `--ff` and a last failure of a Kiyo Pro item in the cache:
    each item whose `label` is the Kiyo Pro comes after each other hardware item; the other items keep their order."""
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    cache = tmp_path / "cache"
    (cache / "v" / "cache").mkdir(parents=True)
    (cache / "v" / "cache" / "lastfailed").write_text(json.dumps({KIYO_ID: True}), encoding="utf-8")
    files = [f"skellycam/tests/capture/{name}.py" for name in ("test_hardware", "test_hardware_focus_gain")]
    run = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "--ff", "-o", f"cache_dir={cache}",
                          "-p", "no:randomly", *files], cwd=root, capture_output=True, text=True, timeout=120)
    ids = [line for line in run.stdout.splitlines() if "::" in line]
    assert ids and KIYO_ID in ids, run.stdout + run.stderr
    kiyo = [k for k, node in enumerate(ids) if "Kiyo Pro" in node.partition("[")[2]]
    assert kiyo == list(range(len(ids) - len(kiyo), len(ids))), ids
    print("\n".join(ids))


def test_close_and_check_stops_all_with_no_close_dict(run_state):
    """Round 3, item 1: a group that was torn down gives HTTP 200 and no close dict of the camera. The restore is not
    known, so the run stops."""
    app = SimpleNamespace(client=SimpleNamespace(delete=lambda path: SimpleNamespace(status_code=200)),
                          manager=SimpleNamespace(diagnostics=lambda: {}))
    assert hw.close_and_check(app, "C922", "T-CAP-78", "cam")[1] == "no close dict"
    assert run_state.STOPPED == ["T-CAP-78 C922: no close dict: the restore is not known"]


@pytest.mark.parametrize("failure, dead", [({"stage": "rate check", "code": "rate-low"}, False),
                                           ({"stage": "first frame", "code": "first-frame-timeout"}, True)])
def test_the_kiyo_pro_exemption_of_the_result_tests_is_only_the_rate_check(run_state, failure, dead):
    """Round 3, item 2: in T-CAP-54, T-CAP-55 and T-CAP-57 a Kiyo Pro that fails the rate check is a result. Each other
    failure marks it dead and stops all."""
    app = SimpleNamespace(devices={"Kiyo Pro": {"camera_id": "cam"}},
                          status=lambda camera_id: {"state": "failed", "failure": failure})
    with hw.kiyo_pro_rule(app, "Kiyo Pro", "T-CAP-54"):
        pass
    assert (run_state.DEAD == {"Kiyo Pro"}) is dead and bool(run_state.STOPPED) is dead


def test_a_kiyo_pro_fault_writes_one_hand_restore_block(monkeypatch, tmp_path, run_state, capsys):
    """Round 3: a hung call of the Kiyo Pro is a Kiyo Pro fault and a wedge. It gives one block for the owner, not
    two; the second reason goes into the same block."""
    from skellycam.core.camera.capture.source import CaptureFailure

    source = FakeSource(FakeScript(modes=HD, controls=(("focus", True, True, 30),)), camera_id="cam")

    def hang(changes):
        raise CaptureFailure("set controls", "a control call did not return", hung=True)
    with pytest.raises(CaptureFailure):
        with hw.source_in_process(monkeypatch, "Kiyo Pro", "T-CAP-77", device(), tmp_path, make_source=lambda: source):
            monkeypatch.setattr(source, "set_controls", hang)
            source.set_controls({})
    source._stop.set()
    assert len(run_state.HAND_RESTORE) == 1 and "wedged" in run_state.HAND_RESTORE[0]["reason"]
    assert capsys.readouterr().out.count("restore by hand") == 1
    statuses = {"cam": {"state": "dead", "failure": {"code": "stalled"}}}
    app = SimpleNamespace(devices={"C922": {"camera_id": "cam"}}, status=lambda camera_id: statuses[camera_id])
    with hw.kiyo_pro_rule(app, "C922", "T-CAP-78"):
        pass
    assert len(run_state.HAND_RESTORE) == 2  # another camera gets its own block


def recorder(made, fail_at=None):
    """A `change` of `run_live_changes` that records each change; it raises at the change number `fail_at`."""
    def change(name, value):
        made.append((name, value))
        if len(made) == fail_at:
            raise AssertionError("timed out: checking")
        return dict(control=name, value=value, readback=dict(auto=False, value=value), state="ready",
                    states=["ready", "checking"], reads=[dict(value=value, auto=False)], rate_before=30.0,
                    rate_after=30.0)
    return change


@pytest.mark.parametrize("gain, made", [
    (dict(min=0, max=255, step=1, default=0, value=0), [("gain", 1), ("gain", 0)]),  # the C922: it holds the min
    (dict(min=0, max=255, step=1, default=0, value=51), [("gain", 0), ("gain", 51)]),  # the C930e
    (dict(min=0, max=3, step=5, default=0, value=0), [("gain", 3), ("gain", 0)]),  # min + step, clamped to the range
])
def test_live_changes_never_send_the_held_value_and_end_on_the_value_of_the_open(gain, made):
    """Round 4: a change to the value that the camera holds is the same config (windows-capture.md 8.3, T-CAP-283):
    no set and no `checking`. The first value differs from the held value; the second is the value of the open."""
    seen = []
    changes, problems, notes = hw.run_live_changes({"focus": dict(present=False), "gain": dict(present=True, **gain)},
                                                   recorder(seen))
    assert seen == made and problems == [] and notes == {}


def test_live_changes_make_none_when_no_other_value_exists():
    seen = []
    controls = {"focus": dict(present=False), "gain": dict(present=True, min=0, max=0, step=1, default=0, value=0)}
    _, problems, notes = hw.run_live_changes(controls, recorder(seen))
    assert seen == [] and problems == [] and notes == {"gain_not_changed": "no change possible"}


def test_the_changes_before_a_raise_stay_in_the_summary():
    """Round 4: when a change raises, the changes made before it are still in the list of the summary."""
    seen, changes = [], []
    controls = {"focus": dict(present=True, min=0, max=250, step=5, default=30, value=30), "gain": dict(present=False)}
    with pytest.raises(AssertionError, match="timed out"):
        hw.run_live_changes(controls, recorder(seen, fail_at=2), changes)
    assert [c["value"] for c in changes] == [0] and seen == [("focus", 0), ("focus", 30)]


def test_a_live_change_refuses_the_held_value():
    """Round 4: `live_change` reads the value of the status before the apply; the held value is never sent."""
    from skellycam.tests.capture import test_hardware_focus_gain as hardware

    applied = []
    app = SimpleNamespace(status=lambda camera_id: {"controls": {"gain": dict(present=True, auto=False, value=0)}},
                          apply=lambda configs: applied.append(configs), config=lambda camera_id, **c: c)
    with pytest.raises(AssertionError, match="holds gain 0"):
        hardware.live_change(app, "cam", SimpleNamespace(frames=[]), "gain", 0)
    assert applied == []


class Applied(Exception):
    """Raised by the fake apply of `focus_app`: the test stops after the apply."""


def focus_app(focus, applied):
    """A fake app for `live_change` whose status gives `focus`; its apply records the config and raises `Applied`."""
    def apply(configs):
        applied.append(configs)
        raise Applied
    return SimpleNamespace(status=lambda camera_id: {"controls": {"focus": dict(present=True, **focus)}},
                           apply=apply, config=lambda camera_id, **c: c, group_or_none=lambda: None)


@pytest.mark.parametrize("focus, value, sent", [
    (dict(auto=True, auto_supported=True, value=0), 0, True),  # the hw_run7 failure: auto focus moved the lens to 0
    (dict(auto=False, auto_supported=True, value=0), "auto", True),
    (dict(auto=False, auto_supported=True, value=0), 0, False),  # auto off: the lens holds still, the read counts
    (dict(auto=True, auto_supported=False, value=0), 0, True),  # auto on with no auto support: the lens moves too
])
def test_a_live_focus_change_compares_with_the_read_only_while_auto_focus_is_off(focus, value, sent):
    """T-CAP-78 [ADR-01TC]: each T-CAP-78 camera opens with config focus None (11.5.2 item 1), so a number is a real
    change (8.3 compares the config, 11.5.4). The guard compares with the read only while the status reads focus auto
    off: then the lens holds still, and the read is the value that the last change set. While auto focus is on, the lens
    moves by itself, and the read can equal the target with no change sent."""
    from skellycam.tests.capture import test_hardware_focus_gain as hardware

    applied = []
    with pytest.raises(Applied if sent else AssertionError):
        hardware.live_change(focus_app(focus, applied), "cam", SimpleNamespace(frames=[]), "focus", value)
    assert applied == ([[{"focus": value}]] if sent else [])


def auto_change(made):
    """A `change` of `run_live_changes` whose focus "auto" reads back auto on."""
    def change(name, value):
        made.append((name, value))
        readback = dict(auto=True, value=40) if value == "auto" else dict(auto=False, value=value)
        return dict(control=name, value=value, readback=readback, state="ready", states=["ready"],
                    reads=[readback], rate_before=30.0, rate_after=30.0)
    return change


FOCUS_RANGE = dict(present=True, min=0, max=255, step=5, default=0)


@pytest.mark.parametrize("focus, made", [
    (dict(auto=True, auto_supported=True, value=65), [("focus", 0), ("focus", "auto")]),  # the C930e of hw_run7
    (dict(auto=True, auto_supported=True, value=0), [("focus", 0), ("focus", "auto")]),  # the lens reads the minimum
    (dict(auto=False, auto_supported=True, value=65), [("focus", 0), ("focus", 65)]),  # found with auto off
    (dict(auto=True, auto_supported=False, value=65), [("focus", 0), ("focus", 65)]),  # no auto support
    (dict(auto=False, auto_supported=True, value=0), [("focus", 5), ("focus", 0)]),
])
def test_live_focus_changes_of_a_camera_opened_with_auto_focus_on_end_on_auto(focus, made):
    """T-CAP-78 [ADR-01TC]: a camera whose status at the open gives focus `auto: true` and `auto_supported: true` gets
    the range minimum, then `"auto"` (the state of the open). Each other camera keeps the number rule. Two focus
    changes at most."""
    seen = []
    _, problems, notes = hw.run_live_changes({"focus": dict(FOCUS_RANGE, **focus), "gain": dict(present=False)},
                                             auto_change(seen))
    assert seen == made and problems == [] and notes == {}


def test_the_change_rule_of_focus_back_to_auto():
    """T-CAP-78 [ADR-01TC]: a change to "auto" passes when the read-back gives `auto: true` (any value), the camera is
    `ready`, no check starts and the rate does not drop."""
    back = dict(control="focus", value="auto", readback=dict(auto=True, value=40), state="ready", states=["ready"],
                rate_before=30.0, rate_after=30.0)
    assert hw.change_problems(back) == []
    assert len(hw.change_problems(dict(back, readback=dict(auto=False, value=0)))) == 1
    assert len(hw.change_problems(dict(back, states=["ready", "checking"]))) == 1
    assert len(hw.change_problems(dict(back, rate_after=29.0))) == 1
    assert len(hw.change_problems(dict(back, state="too_slow"))) == 1


def state(exposure_auto, gain, focus=45, gain_auto=False):
    return {"exposure": dict(present=True, auto=exposure_auto, value=-7), "focus": dict(present=True, auto=True,
                                                                                     value=focus),
            "gain": dict(present=True, auto=gain_auto, value=gain)}


def test_the_gain_value_is_not_compared_while_auto_exposure_is_on(run_state):
    """Q1403 (a): the C930e moves its gain itself while its auto exposure is on, and its gain has no auto flag. With
    auto exposure on before and after the close, the gain value is recorded, not compared: no difference, no second
    restore, no stop; a note gives both values."""
    def no_call():
        raise AssertionError("no second restore")
    summary = dict(before=state(True, 35), after=state(True, 34, focus=50))
    hw.compare_after_close("T-CAP-287", "C930e", "cam", summary, make_source=no_call)
    assert summary["differs"] == [] and run_state.STOPPED == [] and "second_restore" not in summary
    assert "35" in summary["notes"]["gain"] and "34" in summary["notes"]["gain"] and "Q1403" in summary["notes"]["gain"]


def test_the_gain_value_is_compared_while_auto_exposure_is_off(run_state):
    """Q1403 (b): with auto exposure off, a gain value that moved is a failed restore, as before."""
    def make_source():
        return FakeSource(FakeScript(modes=HD, controls=(("exposure", True, False, -7), ("gain", True, False, 34))),
                          camera_id="cam")
    summary = dict(before=state(False, 35), after=state(False, 34))
    hw.compare_after_close("T-CAP-287", "C930e", "cam", summary, make_source=make_source)
    assert summary["differs"] == ["gain"] and summary["second_restore"] == "restored" and len(run_state.STOPPED) == 1


def test_auto_exposure_that_went_off_differs(run_state):
    """Q1403 (c): auto exposure on before and off after: exposure differs, as before (and the gain is compared)."""
    def failing():
        raise RuntimeError("the fake gives no second open")
    summary = dict(before=state(True, 35), after=state(False, 35))
    hw.compare_after_close("T-CAP-287", "C930e", "cam", summary, make_source=failing)
    assert summary["differs"] == ["exposure"] and summary["second_restore"].startswith("failed")
    assert len(run_state.STOPPED) == 1


def gain_change(reads_of):
    """A `change` of `run_live_changes` for gain whose status reads after the set are `reads_of[value]`."""
    def change(name, value):
        reads = [dict(t_s=0.1 * k, value=v, auto=False, exposure=None) for k, v in enumerate(reads_of[value])]
        return dict(control=name, value=value, readback=dict(auto=False, value=reads[-1]["value"]), state="ready",
                    states=["ready", "checking"], reads=reads, rate_before=None, rate_after=None)
    return change


CONTROLS_1407 = {"focus": dict(present=False), "gain": dict(present=True, min=15, max=255, step=1, default=0, value=20)}


@pytest.mark.parametrize("reads_15, problems, note", [
    ([15, 14], 0, "the camera moved gain from 15 to 14 after the set"),  # (a) the C930e settles one step lower
    ([14, 14], 1, None),  # (b) the first read-back is not the value set
    ([14, 15], 1, None),  # (b) also when the camera reads the value set later
    ([15, 15], 0, None),  # (c)
])
def test_a_gain_set_passes_on_its_first_read_back(reads_15, problems, note):
    """Q1407: a gain set passes when the first read-back after the set equals the set value. A later move of the camera
    is a note in the summary, not a failure. No tolerance on the first read-back."""
    changes, found, _ = hw.run_live_changes(CONTROLS_1407, gain_change({15: reads_15, 20: [20, 20]}))
    assert [c["value"] for c in changes] == [15, 20] and len(found) == problems, found
    assert changes[0].get("note") == note and changes[1].get("note") is None


def test_a_gain_set_with_a_product_warning_fails():
    """Q1407: a `control_change_failed` item for gain in the apply response is a failure, also with good status reads."""
    change = gain_change({15: [15, 15]})("gain", 15)
    change["warnings"] = [dict(kind="control_change_failed", camera_ids=[0], control="gain", text="t")]
    assert len(hw.change_problems(change)) == 1 and "note" not in change
