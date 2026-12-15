"""Hardware tests of step 3c items 1 and 2: T-CAP-77, T-CAP-78, T-CAP-287 and T-CAP-288 (specs/windows-capture.md
16.8, 11.5; specs/camera-requests.md 1.3d).

Each test has the marker `camera_hardware` and runs only with `SKELLYCAM_HARDWARE=1`, on the word of the user.
Lights on and a fixed scene, unless a test says else. The dim-room part of T-CAP-288 runs only with
`SKELLYCAM_HARDWARE_DARK=1`, and then the lights-on part does not run. The replug part of T-CAP-287 runs only with
`SKELLYCAM_HARDWARE_UNPLUG=1`: the owner unplugs and plugs the camera by hand.

The cameras go one at a time: the C930e, the C922, the Kiyo Pro last (ADR-JHK0 rule 8). The generic camera gets
only what a row gives it (T-CAP-78 and T-CAP-287: its status only). Each test puts the camera back: the close is in
a `finally`, and `check_restore` applies the stop rule of ADR-JHK0 rule 8 after it. Each test writes a JSON summary
in its temporary folder and prints the path. No test saves an image.
T-CAP-51 and T-CAP-60 are not a part of a run with nobody at the machine: they use the Kiyo Pro with no
`kiyo_pro_rule` and no `close_and_check`.
"""

import os
import sys
import time

import pytest

from skellycam.tests.capture.capture_hardware import (
    GOOD_IN_ORDER, STOPPED, close_and_check, compare_after_close, focus_gate, frame_numbers, hardware_app, held_state,
    kiyo_pro_rule, rate_of, run_live_changes, search_problems, source_in_process, wait_for_detection,
    write_summary, written_value)
from skellycam.tests.capture.capture_session import RingWatcher, StateWatcher, product

pytestmark = [pytest.mark.camera_hardware,
              pytest.mark.skipif(sys.platform != "win32", reason="the step 3c cameras run on Windows")]

WITH_GENERIC = ("C930e", "C922", "generic", "Kiyo Pro")  # the Kiyo Pro last
DARK = os.environ.get("SKELLYCAM_HARDWARE_DARK") == "1"
UNPLUG = os.environ.get("SKELLYCAM_HARDWARE_UNPLUG") == "1"
OPEN_AND_SEARCH_S = 90.0  # the ready limit of 15 s, `SEARCH_WAIT_LIMIT_S` of 40 s, the check, and margin
RESTORE_PASSED = ("ok", "nothing to restore")  # `check_restore`: read back, or no first read (nothing was set)


def open_camera(app, camera_id, **config):
    """Apply one camera (`MANUAL` -7 unless `config` says else) and wait for its first settled state."""
    response = app.apply([app.config(camera_id, **config)])
    assert response.status_code == 200, response.text
    app.wait_state(camera_id, "ready", "failed", "dead")
    return app.status(camera_id)


def read_state(monkeypatch, label, test_id, device, folder):
    """The state of exposure, focus and gain, and the ranges of focus and gain, read with a source in the test
    process (a restore keeper; the close in a `finally`). The read sets nothing."""
    with source_in_process(monkeypatch, label, test_id, device, folder) as session:
        state = held_state(session.source.set_controls({}))
        ranges = session.source.control_ranges()
    return state, {name: ranges.get(name) for name in ("focus", "gain")}


@pytest.mark.parametrize("label", GOOD_IN_ORDER)
def test_t_cap_77_focus_holds_after_auto_off(monkeypatch, tmp_path, label):
    """T-CAP-77, 16.3 and 16.8 [D49, GXE9 5]: a measurement, not a gate (changed on 2026-12-09). In the test process, on
    `MediaFoundationSource`: open; read focus (auto on, as found); the sharpness and the mean of 30 frames; set
    `{"focus": ControlSetting(auto=False, value=None)}`; wait 30 frames; the same two numbers of 30 frames; close (the
    restore). Pass: the restore passes. The summary gives the ratio of the sharpness after to the sharpness before,
    and the note "blurs after auto off" when the ratio is below 0.8 or the read-back is not auto off at the value
    written. A camera that reads auto focus off as found gets no set, and the summary says so."""
    from skellycam.core.camera.capture.source import ControlSetting

    with hardware_app(monkeypatch) as app:  # detection only: the source of this test opens the camera
        device = dict(app.devices.get(label, {}), camera_id=app.camera_id(label))
    summary = dict(camera=label)
    try:
        with source_in_process(monkeypatch, label, "T-CAP-77", device, tmp_path / "camera_restore") as session:
            source = session.source
            found = source.set_controls({})["focus"]
            summary.update(focus_present=found.present, focus_auto_found=found.auto, focus_value_found=found.value)
            if found.present and found.auto:
                summary["before"] = frame_numbers(source)
                got = source.set_controls({"focus": ControlSetting(auto=False, value=None)})["focus"]
                summary.update(written=written_value(session.records, "focus"), readback=[got.auto, got.value])
                frame_numbers(source)  # wait 30 frames: the lens settles
                summary["after"] = frame_numbers(source)
        summary.update(restore=session.restore, restore_ok=session.diagnostics["restore_ok"],
                       focus_auto_after_restore=session.diagnostics["focus_auto"])
        if summary.get("focus_present") and not summary.get("focus_auto_found"):
            summary["note"] = "auto focus read off as found: no set"
        elif "after" in summary:
            summary["sharpness_ratio"] = summary["after"]["sharpness"] / max(summary["before"]["sharpness"], 1e-9)
            summary["problems"] = focus_gate(summary["written"], summary["readback"], summary["before"], summary["after"])
            if summary["problems"]:
                summary["note"] = "blurs after auto off"
    finally:
        write_summary(tmp_path, "T-CAP-77", summary)
    assert summary["restore"] in RESTORE_PASSED, f"{label}: the restore: {summary['restore']}"


def live_change(app, camera_id, ring, name, value) -> dict:
    """One live change of `name` to `value` through the product, then the read-back, the state and the states seen.
    Focus: a wait of 3 s; the rate of the ring frames of the 2 s before the change and of the last 2 s. Gain:
    `checking`, then the end of the check (10.2). The camera must not hold `value` already: that is the same config
    (8.3), with no set and no `checking`. The guard compares with the read. For focus it applies only while the status
    reads auto off: then the lens holds still, and the read is the value that the last change set. While the status
    reads auto focus on, the lens moves by itself, and a number is a real change, also the number that the lens reads
    [ADR-01TC]. For diagnosis, `reads` holds the read-backs of the status (reads only, no set) for about 2 s after the
    apply: the time, the value and auto flag of `name`, and the exposure state."""
    control = app.status(camera_id)["controls"][name]
    assert (name == "focus" and control.get("auto") is True) or control["value"] != value, (
        f"the camera holds {name} {control['value']} already, with auto {name} off: the same config (8.3) makes no "
        "change")
    t0 = time.perf_counter_ns()
    before = rate_of([f for f in list(ring.frames) if t0 - 2_000_000_000 <= f[1] < t0])
    watcher = StateWatcher(app, camera_id)
    try:
        response = app.apply([app.config(camera_id, **{name: value})])
        assert response.status_code == 200, response.text
        reads = read_backs(app, camera_id, name)
        if name == "focus":
            time.sleep(1.0)
        else:
            app.wait(lambda: "checking" in watcher.first, f"checking after gain {value}")
            app.wait(lambda: app.state(camera_id) in ("ready", "too_slow", "failed", "dead"), f"the check after gain {value}")
    finally:
        watcher.stop()
    t1 = time.perf_counter_ns() - 2_000_000_000
    status = app.status(camera_id)
    return dict(control=name, value=value, readback=status["controls"][name], state=status["state"],
                states=list(watcher.first), warnings=response.json().get("warnings"), reads=reads, rate_before=before,
                rate_after=rate_of([f for f in list(ring.frames) if f[1] >= t1]))


def read_backs(app, camera_id, name, seconds=2.0, every_s=0.1) -> list:
    """The read-backs of the status (reads only) each `every_s` for `seconds`: the time from the start, the value and
    auto flag of `name`, and the exposure state."""
    t0, reads = time.monotonic(), []
    while time.monotonic() - t0 < seconds:
        controls = app.status(camera_id).get("controls") or {}
        reads.append(dict(t_s=round(time.monotonic() - t0, 3), value=(controls.get(name) or {}).get("value"),
                          auto=(controls.get(name) or {}).get("auto"), exposure=controls.get("exposure")))
        time.sleep(every_s)
    return reads


@pytest.mark.parametrize("label", WITH_GENERIC)
def test_t_cap_78_live_focus_and_gain_changes(monkeypatch, tmp_path, label):
    """T-CAP-78, 16.8 [AP5N 3]: through the product, open with `MANUAL` -7; two live focus changes and two live gain
    changes; read white balance and power line frequency. Each control goes to the range minimum (the minimum plus one
    step when the camera holds the minimum), then back to the value of the open. A camera whose focus reads auto on at
    the open with `auto_supported: true` gets focus to the range minimum, then `focus: "auto"` [ADR-01TC]. The guard
    of `live_change` never sends a held value of a control that holds still. The generic camera: its
    status only (V7). Pass: each control that a camera has reads back the set value (for "auto": `auto: true`); a
    focus change keeps `ready` with no check, and the measured rate does not drop; each gain change ends `ready`;
    absent controls show `present: false`; the read-only values are recorded.

    Readings of the row: a control whose status gives no range (or a range with `min` equal to `max`) gets no change,
    and the summary says so. After a change that leaves the camera not `ready`, no further change comes. The restore at
    the close must pass (`check_restore`). A gain change passes on its first read-back [U Q1407] (`change_problems`)."""
    summary, problems = dict(camera=label), []
    try:
        with hardware_app(monkeypatch) as app:
            camera_id = app.camera_id(label)
            try:
                with kiyo_pro_rule(app, label, "T-CAP-78"):
                    status = open_camera(app, camera_id)
                    controls = status.get("controls") or {}
                    summary.update(state=status["state"], failure=status.get("failure"), controls=controls,
                                   read_only={name: controls.get(name) for name in ("white_balance", "power_line")})
                    if label != "generic":
                        assert status["state"] == "ready", status
                        ring = RingWatcher(app.ring_name(camera_id))
                        try:
                            time.sleep(2.0)
                            summary["changes"] = []  # the changes made before a raise stay in the summary
                            _, found, notes = run_live_changes(
                                controls, lambda name, value: live_change(app, camera_id, ring, name, value),
                                summary["changes"])
                            problems.extend(found)
                            summary.update(notes)
                        finally:
                            ring.stop()
            finally:
                summary["close_diagnostics"], summary["restore"] = close_and_check(app, label, "T-CAP-78", camera_id)
    finally:
        summary["problems"] = problems
        write_summary(tmp_path, "T-CAP-78", summary)
    assert not problems, f"{label}: {problems}"
    assert summary["restore"] in RESTORE_PASSED, f"{label}: the restore: {summary['restore']}"


@pytest.mark.parametrize("label", WITH_GENERIC)
def test_t_cap_287_focus_and_gain_back_after_the_close(monkeypatch, tmp_path, label):
    """T-CAP-287, 16.8 and 11.5.3 items 4 and 7: before the open, the test reads exposure, focus and gain with a
    source in the test process; the product opens the camera with `focus: None`, `gain: None`, `MANUAL` -7; the
    status is read; then one live focus change to the focus value of the status (as a move of the slider, changed on
    2026-12-09 [T34V 9]); the status is read again; the group closes; the test reads the state again. With
    `SKELLYCAM_HARDWARE_UNPLUG=1`, the owner then unplugs and plugs the camera by hand, and the test reads the state
    again. The generic camera: its status only. Pass for a camera with a focus control: the first status gives focus
    with the auto flag of before (no focus write at the open, 11.5.2 item 1); the status after the live change gives
    focus `auto: false`; the read after the close equals the state of before for focus, gain and exposure (so auto
    exposure reads on again when it was on before).

    Reading of the row: when the read after the close differs while the restore of the product said "ok", that is a
    failed restore too (ADR-JHK0 rule 8): one more restore with the restore call of the product, then stop all. With
    auto exposure on before and after, the gain value is recorded, not compared [U Q1403]. After
    a stop, the camera gets no more call: no replug read."""
    summary, folder = dict(camera=label), tmp_path / "camera_restore"
    try:
        with hardware_app(monkeypatch) as app:
            camera_id = app.camera_id(label)
            device = dict(app.devices[label], camera_id=camera_id)
            if label != "generic":
                summary["before"], summary["ranges"] = read_state(monkeypatch, label, "T-CAP-287", device, folder)
            try:
                with kiyo_pro_rule(app, label, "T-CAP-287"):
                    status = open_camera(app, camera_id)
                    summary.update(state=status["state"], failure=status.get("failure"), controls=status.get("controls"))
                    focus = (status.get("controls") or {}).get("focus") or {}
                    if label != "generic" and status["state"] == "ready" and focus.get("present") \
                            and focus.get("value") is not None:
                        response = app.apply([app.config(camera_id, focus=focus["value"])])  # a move of the slider
                        summary["focus_change"] = dict(status_code=response.status_code,
                                                       warnings=response.json().get("warnings"))
                        time.sleep(1.0)
                        summary["controls_after_change"] = app.status(camera_id).get("controls")
            finally:
                summary["close_diagnostics"], summary["restore"] = close_and_check(app, label, "T-CAP-287", camera_id)
            if label != "generic" and not STOPPED:
                summary["after"], _ = read_state(monkeypatch, label, "T-CAP-287", device, folder)
                compare_after_close("T-CAP-287", label, camera_id, summary)
            if UNPLUG and label != "generic" and not STOPPED:
                print(f"\nT-CAP-287: unplug the {label}, then plug it in again", flush=True)
                wait_for_detection(label, present=False)  # the device list only: it activates no camera (L1)
                device = wait_for_detection(label, present=True)
                summary["after_replug"], _ = read_state(monkeypatch, label, "T-CAP-287", device, folder)
    finally:
        write_summary(tmp_path, "T-CAP-287", summary)
    assert summary["restore"] in RESTORE_PASSED, f"{label}: the restore: {summary['restore']}"
    if label == "generic" or not (summary["before"].get("focus") or {}).get("present"):
        return  # the generic camera: its status only; the pass rule is for a camera with a focus control
    first = (summary.get("controls") or {}).get("focus", {})
    assert first.get("auto") is summary["before"]["focus"]["auto"], f"{label}: a focus write at the open: {first}"
    changed = (summary.get("controls_after_change") or {}).get("focus", {})
    assert changed.get("auto") is False, f"{label}: the live focus change: {summary.get('focus_change')}; {changed}"
    assert "after" in summary, f"{label}: no read after the close: {summary['restore']}"
    assert not summary["differs"], f"{label}: not as before the open: {summary['differs']}; {summary}"


@pytest.mark.parametrize("room", ("lights on", "dim"))
@pytest.mark.parametrize("label", GOOD_IN_ORDER)
def test_t_cap_288_gain_search_on_the_cameras(monkeypatch, tmp_path, label, room):
    """T-CAP-288, 16.8 and camera-requests.md 1.3d [AP5N 5, AP5N 11]: through the product, each camera in `AUTO` at
    30 fps, lights on; with `SKELLYCAM_HARDWARE_DARK=1`, in a dim room. Pass: the search ends `done`, or with a
    reason of camera-requests.md 1.5, in its time limits; the chosen gain is not above the cap of 1.3d; the camera
    ends `ready` or `too_slow`. Recorded: the trials, the gain trials, the chosen exposure and gain, `add_light`,
    the search time, and `GAIN_TARGET` and `GAIN_CAP_SHARE`, so that the run can set their starting values.

    Readings of the row: the restore at the close must pass (`check_restore`). The search time is from the first
    `adjusting` to the first `checking` after it, and its limit is `SEARCH_WAIT_LIMIT_S` (camera-requests.md 1.3b:
    20 s, the gain limit of 5 s, two bounded calls and a margin). With `SKELLYCAM_HARDWARE_DARK=1` only the dim part
    runs, so that no lights-on result comes from a dim room."""
    if (room == "dim") != DARK:
        pytest.skip("the dim part needs SKELLYCAM_HARDWARE_DARK=1" if room == "dim" else "a dim-room run")
    search_module = product("skellycam.core.camera.capture.exposure_search")
    limit_s = product("skellycam.core.camera_group.camera_group").SEARCH_WAIT_LIMIT_S
    summary = dict(camera=label, room=room, GAIN_TARGET=search_module.GAIN_TARGET,
                   GAIN_CAP_SHARE=search_module.GAIN_CAP_SHARE, limit_s=limit_s)
    problems = []
    try:
        with hardware_app(monkeypatch) as app:
            camera_id = app.camera_id(label)
            try:
                with kiyo_pro_rule(app, label, "T-CAP-288"):
                    watcher = StateWatcher(app, camera_id)
                    try:
                        response = app.apply([app.config(camera_id, exposure_mode="AUTO", framerate=30.0)])
                        assert response.status_code == 200, response.text
                        app.wait(lambda: app.state(camera_id) in ("failed", "dead") or (
                            "adjusting" in watcher.first and app.state(camera_id) in ("ready", "too_slow")),
                                 "the end of the search and of its check", timeout=OPEN_AND_SEARCH_S)
                    finally:
                        watcher.stop()
                    status = app.status(camera_id)
                    first = watcher.first
                    search_s = ((first["checking"] - first["adjusting"]) / 1e9 if "adjusting" in first
                                and first.get("checking", 0) > first["adjusting"] else None)
                    gain = (status.get("controls") or {}).get("gain") or {}
                    gain_range = (gain.get("min"), gain.get("max"), gain.get("step")) if gain.get("present") else None
                    result = status.get("exposure_search") or {}
                    summary.update(state=status["state"], failure=status.get("failure"), search_s=search_s,
                                   gain_range=gain_range, warnings=status.get("warnings"),
                                   measured_fps=status.get("measured_fps"), search_state=result.get("state"),
                                   **{key: result.get(key) for key in ("reason", "chosen", "gain", "add_light", "trials",
                                                                       "gain_trials", "gain_reason")})
                    problems = search_problems(result, search_s, gain_range, status["state"], limit_s)
            finally:
                summary["close_diagnostics"], summary["restore"] = close_and_check(app, label, "T-CAP-288", camera_id)
    finally:
        summary["problems"] = problems
        write_summary(tmp_path, "T-CAP-288", summary)
    assert not problems, f"{label} ({room}): {problems}"
    assert summary["restore"] in RESTORE_PASSED, f"{label} ({room}): the restore: {summary['restore']}"
