"""T-UNX-76 and T-UNX-78: `MediaFoundationSource` with the stand-in interfaces of `mf_standins.py` (specs/unix-capture.md
4.2 item 2, 4.6.2, 4.7; windows-capture.md 6.9). Windows only (U18). Each case runs in a fresh process (see
`mf_standins.py`)."""

import json
import subprocess
import sys

import pytest

from skellycam.tests.capture.capture_session import product
from skellycam.tests.pace import margin

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the media_foundation package is Windows only (U18)")


EARLY_S = 0.002  # a timed wait can end up to this much before its limit (see test_bounded_call.py)


def run_case(case):
    process = subprocess.run([sys.executable, "-m", "skellycam.tests.capture.mf_standins", case],
                             capture_output=True, text=True, timeout=120)
    assert process.returncode == 0, process.stderr[-3000:]
    return json.loads(process.stdout.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def diagnostics_case():
    """One run of the stand-in case "diagnostics" for the blocking test and the `pace` test of T-UNX-76."""
    return run_case("diagnostics")


def test_t_unx_76_media_foundation_diagnostics(diagnostics_case):
    """T-UNX-76: every key of 4.6.2; `id_source` `mf-link`; `native_domain` `hresult`; `clock` `unknown`;
    the `t_*_ms` keys of the steps that Media Foundation has are filled (it has no buffer step). The values that
    depend on the pace of the stand-in threads are in `test_t_unx_76_the_timing_values_of_the_stand_in` (16.1)."""
    source = product("skellycam.core.camera.capture.source")
    result = diagnostics_case
    data = result["diagnostics"]
    assert result["frames"] == 10
    assert set(data) == set(source.SOURCE_KEYS)
    assert (data["backend"], data["id_source"], data["native_domain"], data["clock"]) == (
        "media-foundation", "mf-link", "hresult", "unknown")
    times = {key: data[key] for key in source.SOURCE_KEYS if key.startswith("t_")}
    assert times.pop("t_buffers_ms") is None
    assert all(isinstance(value, float) and value >= 0 for value in times.values()), times
    assert (data["requested_w"], data["granted_w"], data["granted_fps_num"], data["delivered"]) == (640, 640, 30, "jpeg")
    assert data["frames"] >= 10 and len(data["frame_log"]) == min(64, data["frames"])
    # The stand-in stamps the sample time (arrival - 4 ms) before the callback stamps the arrival: a delay of the
    # thread between the two stamps (a loaded machine) only makes the value more negative, never above -4 ms.
    assert data["sample_minus_arrival_p50_ms"] <= -4.0, data["sample_minus_arrival_p50_ms"]
    assert data["later_than_arrival"] == 0 and data["sample_time_kept"] is True
    # the last read-back is that of the restore at the close (4.7): the value of before the open
    assert (data["exposure_present"], data["exposure_value"], data["control_path"]) == (True, -6, "iam")
    assert data["focus_present"] is False and data["fail_code"] is None
    # F10: the range of IAMCameraControl::GetRange; the keys that Media Foundation cannot fill are null (4.6.2)
    assert [data[f"exposure_{k}"] for k in ("min", "max", "step", "default", "auto_supported")] == [-13, -1, 1, -6, True]
    assert data["format_changes"] == 0
    assert all(data[k] is None for k in ("error_flag_frames", "drops_reported", "long_intervals_with_seq_gap"))


@pytest.mark.pace  # Q619: these values depend on the pace of the stand-in threads
def test_t_unx_76_the_timing_values_of_the_stand_in(diagnostics_case):
    """T-UNX-76, the timing values: the sample-minus-arrival median is at most 5 ms (times the margin) below the 4 ms
    of the stand-in, and no interval is long (a slow thread makes one)."""
    data = diagnostics_case["diagnostics"]
    assert data["sample_minus_arrival_p50_ms"] >= -4.0 - 5.0 * margin(), data["sample_minus_arrival_p50_ms"]
    assert data["long_intervals"] == 0, data["long_intervals"]


def test_t_unx_76_long_intervals_count_with_the_period_of_the_granted_mode():
    """T-UNX-76, unix-capture.md 4.6.2 D-2, D-3 [Z7F3]: the Media Foundation source gives `FrameLog` the period of the
    granted mode (30 fps), so an interval of 150 ms counts in `long_intervals`; `clock` stays `unknown`. A slower
    machine only makes the gap longer: no `pace` marker."""
    data = run_case("gap")["diagnostics"]
    assert data["long_intervals"] >= 1 and data["clock"] == "unknown"


def restore_sets(result):
    """The `Set` calls of the close (after the `close` mark), and the index of the flush among the calls."""
    calls = result["calls"]
    start = calls.index(["close"])
    flush = calls.index(["flush"])
    return [call[1:] for call in calls[start:] if call[0] == "set"], flush - start, calls[start:]


def test_t_unx_78_the_restore_at_the_close_is_on_by_default():
    """T-UNX-78, T-REQ-15: exposure was in auto (-6) and gain manual (10) before the open; the source set
    exposure -7 and gain 20. At the close each changed control is set back to its value and flags of before
    (exposure with the auto flag), before the flush, and read back: `restore_ok` true, `restore_failed` 0."""
    result = run_case("restore")
    sets, flush_at, calls = restore_sets(result)
    assert sets == [["procamp", 9, 10, 2], ["camera", 4, -6, 1]], calls  # 11.5.3 item 4: gain, then exposure
    assert all(calls.index(["set", *item]) < flush_at for item in sets), calls
    data = result["diagnostics"]
    assert (data["restore_ok"], data["restore_failed"]) == (True, 0)
    assert (data["exposure_before"], data["exposure_before_auto"], data["gain_before"]) == (-6, True, 10)


def test_t_unx_78_no_restore_with_the_setting_0():
    """T-UNX-78, unix-capture.md 4.7: with `SKELLYCAM_RESTORE_CONTROLS=0` the close sets no control."""
    sets, _, calls = restore_sets(run_case("restore-off"))
    assert sets == [], calls


def test_t_unx_78_a_failed_restore_is_recorded_and_the_close_goes_on():
    """T-UNX-78: the restore `Set` of gain fails: `restore_ok` false, `restore_failed` 1; the close goes on
    (the flush and both shutdowns come)."""
    result = run_case("restore-fails")
    sets, _, calls = restore_sets(result)
    assert sets == [["procamp", 9, 10, 2], ["camera", 4, -6, 1]], calls  # 11.5.3 item 4: gain, then exposure
    assert ["flush"] in calls and ["shutdown"] in calls and ["shutdown-object"] in calls
    data = result["diagnostics"]
    assert (data["restore_ok"], data["restore_failed"]) == (False, 1)


def test_t_unx_92_the_media_foundation_source_gives_the_step_of_get_range_to_the_restore_record():
    """T-UNX-92 (d) on Media Foundation, unix-capture.md 4.7 [Z7F3]: an earlier open set manual -7 and got no restore
    (the record holds auto -5 as "before"); the camera rounds and reads manual -6 now, one step of GetRange (step 1)
    from -7. The record applies: the close restores auto -5."""
    sets, flush_at, calls = restore_sets(run_case("record-rounds"))
    assert ["camera", 4, -5, 1] in sets, calls  # flags 1: auto


def test_the_restore_runs_after_a_stream_error_that_is_no_wedge():
    """unix-capture.md 4.7 [Z7F3] (review finding 2; a decision of the user of 2026-11-21): after its own stream error
    with a code that is no wedge (`E_FAIL` in `OnReadSample`: `stream-error`), the source restores at its close."""
    sets, flush_at, calls = restore_sets(run_case("after-stream-error"))
    assert ["camera", 4, -6, 1] in sets, calls  # exposure back to auto -6


def test_f7_no_restore_after_a_stream_error():
    """F7 (reviewer list): a removal HRESULT in `OnReadSample` before the close: the close sets no control."""
    sets, _, calls = restore_sets(run_case("after-error"))
    assert sets == [], calls


@pytest.mark.alone  # Q1584: a close within 0.5 s of real time
def test_f7_no_restore_after_a_hang():
    """F7 (reviewer list): a control `Set` that does not return makes the source hung; the close then touches
    no interface: no restore set, and it returns at once."""
    result = run_case("after-hang")
    assert result["set_failure"] == ["set controls", "hung"]
    calls = result["calls"][result["calls"].index(["close"]):]
    assert not [call for call in calls if call[0] == "set"], calls
    assert result["close_s"] < 0.5


def test_f7_no_restore_when_the_loop_failed():
    """F7: the shared loop closes a camera whose loop failed (for example the in-process stall rule, which sets
    no error of the source) with `restore=False`: no set and no read-back at the close."""
    sets, _, calls = restore_sets(run_case("loop-failed"))
    assert sets == [], calls


@pytest.fixture(scope="module")
def hanging_restore_case():
    """One run of the stand-in case "restore-hangs" for the blocking test and the `pace` test of F7."""
    return run_case("restore-hangs")


@pytest.mark.capture_timing  # real time: the bound of 5 s
def test_f7_a_hanging_restore_ends_the_close_as_hung_within_its_bound(hanging_restore_case):
    """F7 (reviewer list): the restore `Set` of gain does not return. The close stops there as hung (stage
    `close`, code `hung`), not before the bound of one call (5 s), and goes to no later step (W 6.6, 6.9). The bound
    above is loose here (10 times); `test_f7_the_hung_close_ends_within_its_tolerance` holds the strict one."""
    result = hanging_restore_case
    assert result["close_failure"] == ["close", "hung", True]
    assert 5.0 - EARLY_S <= result["close_s"] <= 50.0, result["close_s"]
    assert ["flush"] not in result["calls"]


@pytest.mark.pace  # Q619: only the bound of time; the tolerance of 1 s grows by the margin on a hosted runner
@pytest.mark.capture_timing
def test_f7_the_hung_close_ends_within_its_tolerance(hanging_restore_case):
    """F7, the bound of time: the hung close ends within 1 s (times the margin) after the 5 s of one call."""
    assert hanging_restore_case["close_s"] <= 5.0 + 1.0 * margin(), hanging_restore_case["close_s"]


def test_t_req_15_no_auto_set_outside_the_close_and_the_exposure_range():
    """T-REQ-15 (Media Foundation), camera-requests.md 1.1 and 1.3 item 1 [K4, GEH0]: no `Set` with the auto flag
    comes before the close (only the restore of the close sets it); `exposure_range()` gives min, max and step
    of `IAMCameraControl::GetRange`."""
    result = run_case("restore")
    calls = result["calls"]
    close = calls.index(["close"])
    auto = [i for i, call in enumerate(calls) if call[0] == "set" and call[4] & 1]  # flags: 1 auto, 2 manual
    assert auto and all(i > close for i in auto), calls
    assert result["exposure_range"] == [-13, -1, 1]



@pytest.mark.parametrize("case", ["focus-gain", "focus-fails"])
def test_t_cap_286_focus_and_gain_auto_off_at_the_open_and_their_restore(case):
    """T-CAP-286, windows-capture.md 11.5.2, 11.5.3 items 4 and 5, 11.5.5: focus reads auto 30 and gain reads auto 12.
    The open sets `Set(CameraControl_Focus, 30, Flags_Manual)` and `Set(VideoProcAmp_Gain, 12, Flags_Manual)` after the
    exposure `Set`, each after a `Get` of the same control. The record holds the ask of focus with the value of that
    `Get`, and no other `Get` of focus comes between the record and the `Set` (one read). The close sets focus, gain,
    then exposure back to auto, before the flush. With `E_FAIL` at the focus `Set`, the open goes on, and the close
    sets the state found of focus (auto, 30). `control_ranges()` gives the range of each control."""
    result = run_case(case)
    calls = result["calls"]
    close = calls.index(["close"])
    steps = [call for call in calls[:close] if call[0] != "record"]
    opened = [call[1:] for call in steps if call[0] == "set"]
    assert opened == [["camera", 4, -7, 2], ["camera", 6, 30, 2], ["procamp", 9, 12, 2]], calls
    for item in opened[1:]:
        at = steps.index(["set", *item])
        assert steps[at - 1] == ["get", *item[:2]], steps
    focus_set = calls.index(["set", "camera", 6, 30, 2])
    record_at = max(i for i, call in enumerate(calls[:focus_set]) if call[0] == "record")
    assert calls[record_at][1]["ask"]["focus"] == [False, 30], calls[record_at]
    assert ["get", "camera", 6] not in calls[record_at:focus_set], calls
    sets, flush_at, after = restore_sets(result)
    assert sets == [["camera", 6, 30, 1], ["procamp", 9, 12, 1], ["camera", 4, -6, 1]], after
    assert all(after.index(["set", *item]) < flush_at for item in sets), after
    assert result["diagnostics"]["restore_ok"] is True
    assert ("focus_failure" in result) == (case == "focus-fails")
    assert result["ranges"] == {"exposure": [-13, -1, 1, -6, True], "focus": [0, 250, 5, 30, True],
                                "gain": [0, 255, 1, 128, True]}


def test_t_cap_286_the_ask_holds_the_value_that_the_write_of_a_moving_lens_used():
    """T-CAP-286 and T-CAP-300 on Media Foundation, windows-capture.md 11.5.3 item 5: the focus value grows at each `Get`
    while auto focus is on (a lens that hunts). The open writes focus with auto off and no value. The ask in the record
    is the value of the `Set`, from the one read just before `changed()`; it is not the value of an earlier read. The
    close sets the state found (auto, 30)."""
    result = run_case("focus-moves")
    calls = result["calls"]
    close = calls.index(["close"])
    focus_sets = [call for call in calls[:close] if call[:3] == ["set", "camera", 6]]
    assert len(focus_sets) == 1 and focus_sets[0][3] != 30 and focus_sets[0][4] == 2, calls
    at = calls.index(focus_sets[0])
    record_at = max(i for i, call in enumerate(calls[:at]) if call[0] == "record")
    assert calls[record_at][1]["ask"]["focus"] == [False, focus_sets[0][3]], (calls[record_at], focus_sets)
    sets, _, after = restore_sets(result)
    assert sets[0] == ["camera", 6, 30, 1], after


@pytest.mark.parametrize(("held", "opened"), [(-9, -9), (-15, -12), (0, -5)])
def test_an_auto_open_on_media_foundation_sets_the_held_value_inside_the_range(held, opened):
    """camera-requests.md 1.3a [GEH0, fix lane E] (the fault of the real-camera run of 2026-11-21): the open steps of
    the shared loop in AUTO on `MediaFoundationSource` over the stand-ins (GetRange -13 to -1, step 1): no error; a
    held value that is a search value opens at that value; another value at the nearest search value in the range
    (-12 to -5): below them at -12, above them at -5; the config stores the read-back."""
    result = run_case(f"auto-open:{held}")
    assert result["error"] is None, result
    assert result["exposure_range"] == [-13, -1, 1]
    assert result["sets"][0] == ["camera", 4, opened, 2], result["sets"]  # flags 2: manual
    assert result["exposure"] == opened
