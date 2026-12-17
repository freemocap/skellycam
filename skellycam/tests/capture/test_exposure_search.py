"""T-REQ-01 to T-REQ-09, the pure part: the exposure search of specs/camera-requests.md 1.3 as a function over
measurements, with no camera (`skellycam/core/camera/capture/exposure_search.py`).

`simulate` plays one camera on a time line in ns: each set returns at once, each frame has the interval of the
rate of the value that the camera has, and its image has the brightness of the value set `lag` frames before.
It wakes the search at `wake_ns` when no frame comes before it, as the loop does with its read limit. The
search with the loop and the fake source is in `test_camera_requests.py`.
"""

import pytest

T0 = 1_000_000_000_000

MODEL = {-12: 10, -11: 20, -10: 40, -9: 70, -8: 110, -7: 150, -6: 190, -5: 230}  # T-REQ-01


def simulate(brightness, rates=None, mode_rate=30.0, lag=0, until_s=60.0, exposure_range=None, late=None, **options):
    """Run one search. Returns (search, the sets in order, the frames of each trial as (sfn, brightness)).
    `late`: {value: (n, seconds)}: the frame n (from 0) after the set of that value arrives late by that time; the
    camera keeps its cadence, so the next frames come at their times (or just after the late frame). `options` go to
    `ExposureSearch` (T-REQ-161)."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    rates, late = rates or {}, late or {}
    search = ExposureSearch(mode_rate, T0, exposure_range, **options)
    now, sfn, value, sets, set_at = T0, 0, -7, [], []  # set_at: (sfn of the first frame after the set, value)
    seen, cadence, last = [], T0, T0  # a wake of the search moves no frame of the camera
    while search.result is None and now < T0 + until_s * 1e9:
        pending = search.take_pending()
        if pending is not None:
            value = pending
            sets.append(value)
            set_at.append((sfn, value))
            search.set_done(value, now)
        n, delay = late.get(value, (None, 0.0))
        nominal = cadence + round(1e9 / rates.get(value, mode_rate))
        due = max(nominal + (round(delay * 1e9) if sfn - set_at[-1][0] == n else 0), last + 1000)
        if search.wake_ns < due:
            now = max(now, search.wake_ns)
            search.no_frame(now)
            continue
        cadence, now = nominal, max(now, due)
        last = now
        shown = next((v for s, v in reversed(set_at) if s <= sfn - lag), -7)
        gray = brightness[shown]
        seen.append((sfn, gray))
        search.frame(sfn, now, lambda gray=gray: gray)
        search.tick(now)
        sfn += 1
    search.ended_ns = now
    return search, sets, seen


def test_t_req_01_the_choice_is_one_step_darker_than_the_nearest():
    """T-REQ-01 (pure part), 1.3 [E6, Q5]: rate 30 at each value; the sets -12 to -5 in order; -8 is nearest to
    127.5, so the result is -9; no `add_light`."""
    search, sets, _ = simulate(MODEL)
    assert sets == list(range(-12, -4))
    assert search.result["state"] == "done" and search.result["chosen"] == -9 and not search.result["add_light"]
    assert [t["value"] for t in search.result["trials"]] == list(range(-12, -4))
    assert all(t["kept_rate"] and abs(t["measured_fps"] - 30.0) < 0.01 for t in search.result["trials"])


def test_t_req_02_a_value_that_loses_the_rate_is_never_kept():
    """T-REQ-02 (pure part), 1.3 item 2.5 [E7]: -6 and -5 at 15 fps: their trials have `kept_rate` false; the
    result is -9."""
    search, _, _ = simulate(MODEL, rates={-6: 15.0, -5: 15.0})
    trials = {t["value"]: t for t in search.result["trials"]}
    assert not trials[-6]["kept_rate"] and not trials[-5]["kept_rate"]
    assert search.result["chosen"] == -9


def test_t_req_03_the_c922_pattern_keeps_the_only_value_that_holds_60():
    """T-REQ-03 (pure part), 1.3 items 3 and 4 [E8, Q5]: mode 60 fps; 60 at -7 only, 29.7 at each other value;
    the brightness is nearest to 127.5 at -6. The result is -7 (-6 and -8 did not keep the rate). A rate is
    measured at each of the 8 values."""
    brightness = {-12: 5, -11: 10, -10: 20, -9: 40, -8: 70, -7: 100, -6: 128, -5: 200}
    rates = {value: 29.7 for value in range(-12, -4) if value != -7}
    search, _, _ = simulate(brightness, rates=rates, mode_rate=60.0)
    assert search.result["chosen"] == -7
    assert [t["value"] for t in search.result["trials"]] == list(range(-12, -4))
    assert all(t["measured_fps"] > 0 for t in search.result["trials"])


def test_t_req_04_too_little_light_holds_the_result_with_add_light():
    """T-REQ-04 (pure part), 1.3 item 5 [Q6]: brightness 50 at -5, darker below; rate 30 at each value. The
    result is -6 (nearest -5, then one darker) with `add_light`; the text of 1.5."""
    from skellycam.core.camera.capture.exposure_search import add_light_text

    brightness = {value: 50 - 5 * (-5 - value) for value in range(-12, -4)}
    search, _, _ = simulate(brightness)
    assert search.result["state"] == "done" and search.result["chosen"] == -6 and search.result["add_light"]
    assert add_light_text("a1b2", 30.0, search.result["trials"]) == (
        "Camera a1b2: add light. At 30 fps the brightest exposure that keeps the rate is -5, and the image is too "
        "dark (mean 50 of 255).")


def test_t_req_05_no_value_keeps_the_rate():
    """T-REQ-05 (pure part), 1.3 item 6 [E6]: the generic camera, 25.76 fps at each value: the search fails with
    `no-value-kept-rate` and the text of 1.5."""
    from skellycam.core.camera.capture.exposure_search import failed_text

    search, _, _ = simulate(MODEL, rates={value: 25.76 for value in range(-12, -4)})
    assert (search.result["state"], search.result["reason"], search.result["chosen"]) == (
        "failed", "no-value-kept-rate", None)
    assert failed_text("a1b2", search.detail, -7) == (
        "Camera a1b2: the exposure search failed: no exposure from -12 to -5 keeps 30 fps. The exposure is -7 again.")


def test_t_req_06_no_offset_out_of_the_range_or_to_a_slow_value():
    """T-REQ-06 (the choice part), 1.3 item 4 [Q5]: the nearest value -12 keeps -12; a darker value that lost
    the rate is not taken."""
    from skellycam.core.camera.capture.exposure_search import choose

    def trial(value, brightness, kept=True):
        return dict(value=value, brightness=brightness, measured_fps=30.0, kept_rate=kept)

    assert choose([trial(-12, 130), trial(-11, 200)]) == (-12, False, None)
    assert choose([trial(-9, 40, kept=False), trial(-8, 128), trial(-7, 200)]) == (-8, False, None)
    assert choose([trial(-8, 20), trial(-7, 30)]) == (-8, True, None)


def test_t_req_07_the_brightness_is_the_10th_frame_after_the_set_returned():
    """T-REQ-07 (pure part), 1.3 item 2.3 [Q4]: the image follows a new exposure only from the 3rd frame after
    the set. The brightness of each trial is the value of the 10th frame that arrived after the set returned, and
    the result is as in T-REQ-01."""
    search, _, seen = simulate(MODEL, lag=2)
    assert search.result["chosen"] == -9
    assert [t["brightness"] for t in search.result["trials"]] == [MODEL[v] for v in range(-12, -4)]


def test_t_req_08_the_early_decision_leaves_a_slow_value():
    """T-REQ-08 (pure part), 1.3 item 2.6 [A1]: one value at 10 fps, the others at 30. The search leaves the slow
    value at t_a + 30 / (0.97 x 30) s, within 25 ms; that trial has `kept_rate` false."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0, T0)
    assert search.take_pending() == -12
    search.set_done(-12, T0)
    period = round(1e9 / 10)
    t, sfn = T0, 0
    while search.result is None and not search.trials:
        if search.wake_ns < t + period:
            decided = search.wake_ns
            search.no_frame(decided)
            break
        t += period
        search.frame(sfn, t, lambda: 100.0)
        sfn += 1
    t_a = T0 + 10 * period  # the 10th frame after the set
    assert abs((decided - t_a) / 1e9 - 30 / (0.97 * 30)) <= 0.025
    assert search.trials[0]["kept_rate"] is False and search.pending == -11


def test_t_req_09_the_search_fails_at_20_s():
    """T-REQ-09 (pure part), 1.3 item 6 [A2]: each value at 5 fps. The search fails at 20 s (within 0.25 s)
    from its first set, with the reason `timed-out` and the text of 1.5."""
    search, _, seen = simulate(MODEL, rates={value: 5.0 for value in range(-12, -4)})
    assert (search.result["state"], search.result["reason"]) == ("failed", "timed-out")
    assert search.detail == "it took more than 20 s"
    assert abs((search.ended_ns - T0) / 1e9 - 20.0) <= 0.25


def test_t_req_77_a_borderline_value_is_measured_again_before_it_is_dropped(caplog):
    """T-REQ-77, 1.3 item 2.7 [Q522, NYT6]: at -8 the frame s_a + 30 comes 50 ms late, and the camera keeps 30 fps.
    The early decision reads 28.1 fps (29 intervals in 30 / (0.97 x 30) s), so -8 is measured again over 60 intervals
    from frame a: 30 fps, kept, and the result is -9 (with -8 dropped it is -7). The trial has `first_fps` 28.1. The
    repeat costs about 1.0 s at 30 fps. A value at 28.1 fps for each frame is dropped after the repeat; a value at
    25 fps (more than 10 % below) is not measured again. Each value is set one time; with no repeat `first_fps` is
    null."""
    import logging

    baseline, _, _ = simulate(MODEL)
    assert all(t["first_fps"] is None for t in baseline.result["trials"])
    with caplog.at_level(logging.INFO):
        search, sets, _ = simulate(MODEL, late={-8: (39, 0.05)})
    assert sets == list(range(-12, -4))
    assert search.result["chosen"] == -9
    trial = {t["value"]: t for t in search.result["trials"]}[-8]
    assert trial["kept_rate"] and abs(trial["measured_fps"] - 30.0) < 0.05 and trial["brightness"] == MODEL[-8]
    assert abs(trial["first_fps"] - 28.13) < 0.05, trial
    assert len([m for m in caplog.messages if "measures -8 again" in m]) == 1
    added_s = (search.ended_ns - baseline.ended_ns) / 1e9
    assert 0.9 <= added_s <= 1.2, added_s

    for rate, windows in ((28.1, 2), (25.0, 1)):
        search, sets, _ = simulate(MODEL, rates={-8: rate})
        assert sets == list(range(-12, -4))
        trial = {t["value"]: t for t in search.result["trials"]}[-8]
        assert not trial["kept_rate"] and search.result["chosen"] == -7
        assert (trial["first_fps"] is not None) == (windows == 2), (rate, trial)
        added_s = (search.ended_ns - baseline.ended_ns) / 1e9
        assert (added_s > 0.9) == (windows == 2), (rate, added_s)


def keep_share(rate, runs, borderline, seed=7):
    """The share of `runs` searches of one value at `rate` fps (mode 30) that keep it. The arrival jitter of the review
    experiment `jitter.py`: gaussian with sd 2 ms, and 3 % of the frames 10 to 30 ms late; the cadence stays. Run i
    uses the seed `seed + i`, so the runs with and with no repeat see the same frame times."""
    import random

    from skellycam.core.camera.capture import exposure_search as es

    kept, saved = 0, es.BORDERLINE
    es.BORDERLINE = borderline
    try:
        for i in range(runs):
            rng = random.Random(seed + i)
            search = es.ExposureSearch(30.0, 0, (-8, -8, 1))
            search.set_done(search.take_pending(0), 0)
            period, sfn, previous = 1e9 / rate, 0, 0
            while search.result is None and sfn < 400:
                extra = rng.uniform(10e6, 30e6) if rng.random() < 0.03 else 0
                t = max(previous + 1, round((sfn + 1) * period + rng.gauss(0, 2e6) + extra))
                while search.result is None and search.wake_ns is not None and search.wake_ns < t:
                    search.no_frame(search.wake_ns)
                if search.result is None:
                    search.frame(sfn, t, lambda: 100.0)
                previous, sfn = t, sfn + 1
            kept += search.result["trials"][0]["kept_rate"]
    finally:
        es.BORDERLINE = saved
    return kept / runs


def test_t_req_80_the_repeat_keeps_a_slow_value_no_more_often():
    """T-REQ-80, 1.3 item 2.7 [NYT6]: 600 seeded runs with the arrival jitter of the review. A repeat only adds a
    chance, so a value at 29.0 fps (3.3 % slow) is kept at most 1 point more often with the repeat than with no repeat
    (measured: 11.8 % against 11.3 %; a second window that decides alone gave 23.8 %); a value at 30.0 fps is kept in
    each run with the repeat."""
    import logging

    logging.disable(logging.INFO)
    try:
        without, with_repeat = keep_share(29.0, 600, -1.0), keep_share(29.0, 600, 0.10)
        assert with_repeat <= without + 0.01, (without, with_repeat)
        assert keep_share(30.0, 600, 0.10) == 1.0
    finally:
        logging.disable(logging.NOTSET)


@pytest.mark.parametrize(("error", "readback", "reason", "detail"), [
    ("the camera refused the value", None, "set-failed", "the camera refused exposure -12 (the camera refused the value)"),
    (None, -11, "readback-differs", "exposure -12 read back as -11")])
def test_t_req_17_a_failed_set_ends_the_search(error, readback, reason, detail):
    """T-REQ-17 (pure part), 1.3 item 6, 1.5: a set that returns an error, and a read-back that differs, on a camera
    that gives its range (with no range the value is skipped [GEH0])."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0, T0, (-13, 0, 1))
    search.set_done(search.take_pending(), T0, error=error, readback=readback)
    assert (search.result["state"], search.result["reason"], search.detail) == ("failed", reason, detail)
    assert search.pending is None


MODEL_WIDE = {**MODEL, -4: 250, -3: 252, -2: 254}


@pytest.mark.parametrize(("exposure_range", "tried", "chosen"), [((-11, -2, 1), list(range(-11, -4)), -9),
                                                                 ((-7, 3, 1), [-7, -6, -5], -7)])
def test_the_search_tries_only_the_values_in_the_range_of_the_camera(exposure_range, tried, chosen):
    """camera-requests.md 1.3 item 1 [GEH0]: the lab cameras have -11 to -2, the generic camera -7 to 3. The search
    tries the values of -12 to -5 in that range, in the same order, and finds a value (-7 to 3: -7 is nearest to
    127.5; its darker step -8 was not tried, so -7 stays)."""
    search, sets, _ = simulate(MODEL_WIDE, exposure_range=exposure_range)
    assert sets == tried
    assert (search.result["state"], search.result["chosen"]) == ("done", chosen)


def test_a_range_with_no_value_of_the_search_fails_at_once():
    """camera-requests.md 1.3 item 6, 1.5 [GEH0]: no value of -12 to -5 in the range: the reason `no-value-in-range`,
    no set, and the text of 1.5."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch, failed_text

    search = ExposureSearch(30.0, None, (-4, 3, 1))
    assert (search.result["state"], search.result["reason"], search.take_pending()) == ("failed", "no-value-in-range",
                                                                                       None)
    assert failed_text("a1b2", search.detail, -4) == (
        "Camera a1b2: the exposure search failed: no exposure from -12 to -5 is in the range of the camera (-4 to 3). "
        "The exposure is -4 again.")


def test_the_limit_of_20_s_starts_at_the_first_set():
    """camera-requests.md 1.3 item 6 [A2]: the limit counts from the first set, not from the start of the search."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0)
    assert search.wake_ns is None
    search.tick(T0 + 100 * 10**9)
    assert search.result is None
    assert search.take_pending(T0) == -12
    search.tick(T0 + 19_900_000_000)
    assert search.result is None
    search.tick(T0 + 20_000_000_000)
    assert search.result["reason"] == "timed-out"


def test_a_measuring_frame_that_does_not_decode_passes_to_the_next_frame():
    """camera-requests.md 1.3 item 2.3 [GEH0]: the 10th frame after the set has error flags (the brightness call gives
    None): the 11th frame measures, and the rate window starts there. No brightness 0."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0, T0)
    search.set_done(search.take_pending(), T0)
    period = round(1e9 / 30)
    for sfn in range(60):
        search.frame(sfn, T0 + (sfn + 1) * period, lambda sfn=sfn: None if sfn == 9 else 100.0 + sfn)
        if search.trials:
            break
    assert search.trials[0]["brightness"] == 110.0 and search.trials[0]["kept_rate"]
    assert sfn == 10 + 30, "the window starts at the 11th frame"



@pytest.mark.parametrize("fault", ["refuse", "clamp"])
def test_with_no_range_a_value_that_cannot_be_set_is_skipped(fault):
    """camera-requests.md 1.3 item 6 [GEH0, supervisor]: a source with no range (OpenCV); the camera refuses -12 (an
    error) or clamps it to -11 (a different read-back). The search skips -12 as not supported, lists it, tries -11
    to -5 and finds a value."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0, T0)
    value = search.take_pending()
    assert value == -12
    search.set_done(-12, T0, error="refused" if fault == "refuse" else None, readback=-11 if fault == "clamp" else None)
    assert search.result is None and search.pending == -11 and search.skipped == [-12]
    period, now, sfn = round(1e9 / 30), T0, 0
    while search.result is None:
        pending = search.take_pending()
        if pending is not None:
            search.set_done(pending, now)
        now += period
        gray = dict(MODEL)[search._value] if search._value is not None else 0
        search.frame(sfn, now, lambda gray=gray: gray)
        sfn += 1
    assert (search.result["state"], search.result["chosen"], search.result["skipped"]) == ("done", -9, [-12])
    assert [t["value"] for t in search.result["trials"]] == list(range(-11, -4))


def test_with_no_range_and_no_value_that_can_be_set_the_search_fails():
    """[GEH0, supervisor]: no value could be set: the reason `no-value-in-range`."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0, T0)
    while search.result is None:
        search.set_done(search.take_pending(), T0, error="refused")
    assert (search.result["reason"], search.result["skipped"]) == ("no-value-in-range", list(range(-12, -4)))
    assert search.detail == "no exposure from -12 to -5 could be set on the camera"


def test_with_a_range_a_refused_value_inside_it_still_fails_and_the_step_grid_is_kept():
    """[GEH0]: with a range, a refused set inside it fails the search as before. A value off the step grid of
    GetRange is left out: the range -11 to -2 with the step 2 gives -11, -9, -7, -5."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0, T0, (-11, -2, 1))
    search.set_done(search.take_pending(), T0, error="refused")
    assert search.result["reason"] == "set-failed"
    assert ExposureSearch(30.0, T0, (-11, -2, 2)).values == (-11, -9, -7, -5)


# ----- Step 3c: gain in the search (camera-requests.md 1.3d) -----

C922 = {-12: 5, -11: 10, -10: 20, -9: 40, -8: 70, -7: 100, -6: 128, -5: 200}  # T-REQ-03
EVERY = range(-12, -4)
FIXTURES = {  # the calls of `simulate` in the tests above
    "t01": dict(brightness=MODEL),
    "t02": dict(brightness=MODEL, rates={-6: 15.0, -5: 15.0}),
    "t03": dict(brightness=C922, rates={v: 29.7 for v in EVERY if v != -7}, mode_rate=60.0),
    "t04": dict(brightness={v: 50 - 5 * (-5 - v) for v in EVERY}),
    "t05": dict(brightness=MODEL, rates={v: 25.76 for v in EVERY}),
    "t07": dict(brightness=MODEL, lag=2),
    "t09": dict(brightness=MODEL, rates={v: 5.0 for v in EVERY}),
    "t77": dict(brightness=MODEL, late={-8: (39, 0.05)}),
    "t77b": dict(brightness=MODEL, rates={-8: 28.1}),
    "t77c": dict(brightness=MODEL, rates={-8: 25.0}),
    "r11": dict(brightness=MODEL_WIDE, exposure_range=(-11, -2, 1)),
    "r7": dict(brightness=MODEL_WIDE, exposure_range=(-7, 3, 1)),
}
K30 = (True, 30.0, None)
# The results of the code before step 3c (commit 0ddd0140a): (sets, state, chosen, add_light, reason, end time in ns
# from T0, the trials as (kept_rate, measured_fps to 3 decimals, first_fps to 3 decimals)).
BEFORE_3C = {
    "t01": (list(EVERY), "done", -9, False, None, 10666666560, [K30] * 8),
    "t02": (list(EVERY), "done", -9, False, None, 11364261100, [K30] * 6 + [(False, 14.55, None)] * 2),
    "t03": (list(EVERY), "done", -7, False, None, 6569336038,
            [(False, 29.1, None)] * 5 + [(True, 60.0, None)] + [(False, 29.1, None)] * 2),
    "t04": (list(EVERY), "done", -6, True, None, 10666666560, [K30] * 8),
    "t05": (list(EVERY), "failed", None, False, "no-value-kept-rate", 11201735347, [(False, 25.22, None)] * 8),
    "t07": (list(EVERY), "done", -9, False, None, 10666666560, [K30] * 8),
    "t09": (list(range(-12, -5)), "failed", None, False, "timed-out", 20000000000, [(False, 4.85, None)] * 6),
    "t77": (list(EVERY), "done", -9, False, None, 11666666550, [K30] * 4 + [(True, 30.0, 28.13)] + [K30] * 3),
    "t77b": (list(EVERY), "done", -7, False, None, 11751008236, [K30] * 4 + [(False, 27.645, 27.16)] + [K30] * 3),
    "t77c": (list(EVERY), "done", -7, False, None, 10733333240, [K30] * 4 + [(False, 24.25, None)] + [K30] * 3),
    "r11": (list(range(-11, -4)), "done", -9, False, None, 9333333240, [K30] * 7),
    "r7": ([-7, -6, -5], "done", -7, False, None, 3999999960, [K30] * 3),
}


@pytest.mark.parametrize("options", [{}, dict(gain_range=None), dict(gain_range=None, gain_before=20)],
                         ids=["the-call-of-today", "gain-absent", "no-gain-range"])
@pytest.mark.parametrize("name", list(FIXTURES))
def test_t_req_161_a_camera_with_no_gain_control_keeps_the_search_of_today(name, options):
    """T-REQ-161, 1.3d [8KWZ 18]: each fixture of the tests above, with no gain range: the sets, the trials, the
    choice, `add_light`, the reason and the end time are those of the code before step 3c; `gain` null, `gain_trials`
    `[]`, `gain_reason` null, no gain set, and the last set is the exposure alone."""
    search, sets, _ = simulate(**FIXTURES[name], **options)
    result = search.result
    trials = [(t["kept_rate"], round(t["measured_fps"], 3), t["first_fps"] and round(t["first_fps"], 3))
              for t in result["trials"]]
    assert (sets, result["state"], result["chosen"], result["add_light"], result["reason"], search.ended_ns - T0,
            trials) == BEFORE_3C[name]
    assert all(isinstance(value, int) for value in sets)
    assert (result["gain"], result["gain_trials"], result["gain_reason"]) == (None, [], None)
    assert search.final_set(-7) == (result["chosen"] if result["state"] == "done" else -7)


DARK = {-12: 2, -11: 5, -10: 10, -9: 30, -8: 60, -7: 120, -6: 200, -5: 250}  # -7 to -5 are slow (SLOW)
NORMAL = {**DARK, -9: 45, -8: 90}
SLOW = {-7: 15.0, -6: 15.0, -5: 15.0}


def simulate_gain(base, slope=1.0, gain_range=(0, 255, 1), gain_before=20, fault=None, until_s=60.0, lag=0,
                  start_ns=None, rate_verdict=True):
    """Run one search of a camera with a gain control (1.3d), with a virtual clock. The image of the frame has the
    brightness `base[exposure] + slope x gain`, with the gain of the set `lag` frames before; each value of SLOW
    gives 15 fps, the others 30 fps; each set returns at once. `fault`: (kind, n) at the n-th gain set (0: the gain
    floor; 1 and more: the sets of phase 2): "error" (the set returns an error and changes nothing), "readback" (the
    camera takes the gain 4 lower, or 3 for the floor, and reads it back) or "stall" (no frame comes after that set).
    Returns (search, the sets in order, the time of the first set of phase 2); `search.camera_gain` is the gain that
    the camera has at the end."""
    from skellycam.core.camera.capture.exposure_search import ExposureSearch

    search = ExposureSearch(30.0, start_ns, (-11, -2, 1), rate_verdict=rate_verdict, gain_range=gain_range,
                            gain_before=gain_before)
    now, sfn, exposure, sets, walk, walk_start, stalled = T0, 0, -7, [], -1, None, False
    gains = [(-1_000_000, gain_before)]  # (sfn of the first frame after the set, gain)
    while search.result is None and now < T0 + until_s * 1e9:
        pending = search.take_pending(now)
        if pending is not None:
            sets.append(pending)
            error = readback = None
            if isinstance(pending, dict):
                walk += 1
                if "exposure" in pending:
                    walk_start = walk_start or now
                if fault and fault[1] == walk:
                    error = "refused" if fault[0] == "error" else None
                    if fault[0] == "readback":
                        readback = {**pending, "gain": pending["gain"] + (3 if walk == 0 else -4)}
                    stalled = fault[0] == "stall"
            if error is None:
                done = readback or pending
                exposure = done.get("exposure", exposure) if isinstance(done, dict) else done
                if isinstance(done, dict):
                    gains.append((sfn, done["gain"]))
            search.set_done(pending, now, error, readback)
            continue
        due = now + round(1e9 / SLOW.get(exposure, 30.0))
        if stalled or (search.wake_ns is not None and search.wake_ns < due):
            now = max(now, search.wake_ns)
            search.no_frame(now)
            continue
        now = due
        shown = next(g for s, g in reversed(gains) if s <= sfn - lag)
        search.frame(sfn, now, lambda gray=base[exposure] + slope * shown: gray)
        search.tick(now)
        sfn += 1
    search.ended_ns, search.camera_gain = now, gains[-1][1]
    return search, sets, walk_start


def test_t_req_162_the_gain_walk_stops_at_the_target_and_takes_the_nearer_value():
    """T-REQ-162, 1.3d items 1 to 5: gain 0 to 255, step 1; phase 1 chooses -9 with `b_e` 30, and the longest kept
    value (-8) gives 60, so `walk_gain` is true. The cap is 127; the walk sets 16, 32, 48, 64, 79, 95, 111
    (brightness 46 to 141), stops at 111 (141 is 127.5 or more) and chooses 95 (125 is 2.5 from the target, 141 is
    13.5). The last set holds -9 and gain 95."""
    search, sets, _ = simulate_gain(DARK)
    result = search.result
    assert sets[0] == {"gain": 0}, "the gain floor comes before the first exposure value"
    assert sets[1:8] == list(range(-11, -4))
    assert [s["gain"] for s in sets[8:]] == [16, 32, 48, 64, 79, 95, 111]
    assert all(s["exposure"] == -9 for s in sets[8:]), "the walk measures at the chosen exposure"
    assert (result["state"], result["chosen"], result["gain"], result["gain_reason"]) == ("done", -9, 95, None)
    assert result["gain_trials"] == [dict(gain=g, brightness=30.0 + g) for g in (16, 32, 48, 64, 79, 95, 111)]
    assert not result["add_light"]
    assert search.final_set(-8) == {"exposure": -9, "gain": 95}


def test_t_req_163_in_normal_light_the_gain_stays_at_its_floor():
    """T-REQ-163, 1.3d items 3, 4 and 6 [AP5N 11]: phase 1 chooses -9 with `b_e` 45, and the longest kept value (-8)
    gives 90, so `walk_gain` is false: no set of phase 2, the chosen gain is 0, and `add_light` is false (the rule of
    today, from the longest kept value, not from `b_e`)."""
    search, sets, _ = simulate_gain(NORMAL)
    result = search.result
    assert sets == [{"gain": 0}] + list(range(-11, -4))
    assert (result["state"], result["chosen"], result["gain"], result["gain_trials"], result["add_light"]) == (
        "done", -9, 0, [], False)
    assert search.final_set(-8) == {"exposure": -9, "gain": 0}


@pytest.mark.parametrize(("at_cap", "add_light"), [(60, True), (100, False)])
def test_t_req_164_no_value_reaches_the_target_the_gain_is_the_cap(at_cap, add_light):
    """T-REQ-164, 1.3d items 3 and 6: `walk_gain` true; the brightness at the cap (127) is 60, then 100. The chosen
    gain is the cap; `add_light` is true at 60 and false at 100 (the brightness at the chosen exposure and gain). No
    value is above the cap."""
    search, sets, _ = simulate_gain(DARK, slope=(at_cap - DARK[-9]) / 127)
    result = search.result
    assert (result["state"], result["chosen"], result["gain"], result["add_light"]) == ("done", -9, 127, add_light)
    assert len(result["gain_trials"]) == 8 and abs(result["gain_trials"][-1]["brightness"] - at_cap) < 1e-9
    assert max(s["gain"] for s in sets if isinstance(s, dict)) == 127


@pytest.mark.parametrize(("fault", "reason", "detail"), [
    (("error", 3), "set-failed", "the camera refused the set of exposure -9 and gain 48 (refused)"),
    (("readback", 3), "readback-differs", "gain 48 read back as 44"),
    (("stall", 1), "timed-out", "it took more than 5 s")])
def test_t_req_165_a_failed_gain_walk_keeps_the_exposure_and_the_gain_floor(fault, reason, detail):
    """T-REQ-165, 1.3d item 8: phase 2 with a set error at the third gain value, a read-back that differs, and no
    10th frame within 5 s of the first gain set (a virtual clock). The state is `done` with the exposure of phase 1;
    the last set holds that exposure and gain 0; `gain_reason` names the failure; the warning `gain_search_failed`
    has the text of 1.5; `add_light` is that of phase 1 (1.3d item 6 [8KWZ])."""
    from skellycam.core.camera.capture.exposure_search import gain_failed_text

    search, sets, walk_start = simulate_gain(DARK, fault=fault)
    result = search.result
    assert (result["state"], result["chosen"], result["gain"], result["gain_reason"]) == ("done", -9, 0, reason)
    assert result["add_light"] is True, "phase 1 of DARK gives add_light"
    assert search.final_set(-8) == {"exposure": -9, "gain": 0}
    assert gain_failed_text("a1b2", search.gain_detail, 0) == (
        f"Camera a1b2: the gain search failed: {detail}. The gain is 0.")
    assert len([s for s in sets if isinstance(s, dict) and "exposure" in s]) == fault[1], "no set after the failure"
    if reason == "timed-out":
        assert search.ended_ns - walk_start == 5_000_000_000


def test_t_req_180_the_last_set_reads_back_another_gain():
    """T-REQ-180, 1.3d item 5 [8KWZ 32]: the last set reads back the chosen exposure (-9) and a gain 4 away from the
    chosen gain (95). The state stays `done` with -9; `gain_reason` is `readback-differs`; the warning
    `gain_search_failed`; the config holds the gain of the read-back."""
    from skellycam.core.camera.capture.exposure_search import gain_failed_text

    search, _, _ = simulate_gain(DARK)
    search.final_gain_readback(99)
    result = search.result
    assert (result["state"], result["chosen"], result["gain"], result["gain_reason"]) == (
        "done", -9, 99, "readback-differs")
    assert gain_failed_text("a1b2", search.gain_detail, result["gain"]) == (
        "Camera a1b2: the gain search failed: gain 95 read back as 99. The gain is 99.")


@pytest.mark.parametrize("fault", ["error", "readback"])
def test_a_failed_gain_floor_leaves_the_search_of_a_camera_with_no_gain(fault):
    """camera-requests.md 1.3d item 8, 1.5 [8KWZ 21, 8KWZ]: the set of the gain floor fails (an error, or the camera
    rounds 0 to 3). The exposure search goes on with no gain walk, also in the light of DARK; the done result has
    `gain` null and `gain_reason` names the failure. The last set holds the result and `gain_before` (20), so the
    camera is not left at the gain of the failed set."""
    search, sets, _ = simulate_gain(DARK, fault=(fault, 0))
    result = search.result
    assert sets == [{"gain": 0}] + list(range(-11, -4)), "no other gain set"
    assert (result["state"], result["chosen"], result["gain"], result["gain_trials"]) == ("done", -9, None, [])
    assert result["gain_reason"] == ("set-failed" if fault == "error" else "readback-differs")
    assert search.gain_detail == ("the camera refused the set of gain 0 (refused)" if fault == "error" else
                                  "gain 0 read back as 3")
    assert search.final_set(-8) == {"exposure": -9, "gain": 20}


@pytest.mark.parametrize("fault", ["error", "readback"])
def test_a_failed_gain_floor_then_a_failed_phase_1_gives_back_gain_before(fault):
    """camera-requests.md 1.3d item 8 [8KWZ] (M1 of the review): the floor fails, then phase 1 fails (the limit of
    20 s): the last set holds the held exposure and `gain_before`."""
    from skellycam.core.camera.capture import exposure_search as es

    search = es.ExposureSearch(30.0, T0, (-11, -2, 1), gain_range=(0, 255, 1), gain_before=20)
    floor = search.take_pending(T0)
    search.set_done(floor, T0, "refused" if fault == "error" else None, {"gain": 3} if fault == "readback" else None)
    assert search.result is None and search.pending == -11
    search.tick(T0 + es.LIMIT_NS)
    assert (search.result["state"], search.result["reason"], search.result["gain"]) == ("failed", "timed-out", None)
    assert search.final_set(-8) == {"exposure": -8, "gain": 20}


def test_a_failed_phase_1_gives_back_the_held_exposure_and_gain_before():
    """camera-requests.md 1.3d item 8 [8KWZ 26] (the pure part of T-REQ-178): the floor was set and phase 1 fails
    (each value slow): no phase 2, and the last set holds the held exposure and `gain_before`, not the floor."""
    from skellycam.core.camera.capture import exposure_search as es

    search = es.ExposureSearch(30.0, T0, (-11, -2, 1), gain_range=(0, 255, 1), gain_before=20)
    search.set_done(search.take_pending(), T0)
    search.tick(T0 + es.LIMIT_NS)
    assert (search.result["state"], search.result["reason"], search.result["gain"]) == ("failed", "timed-out", None)
    assert search.final_set(-8) == {"exposure": -8, "gain": 20}


@pytest.mark.parametrize(("gain_range", "walk"), [((0, 255, 1), (16, 32, 48, 64, 79, 95, 111, 127)),
                                                  ((0, 250, 5), (15, 30, 45, 65, 80, 95, 110, 125)),
                                                  ((10, 12, 1), (10, 11))])
def test_the_values_of_the_gain_walk(gain_range, walk):
    """camera-requests.md 1.3d item 3 [AP5N 5]: the cap is half of the range, down to the step grid; the values are
    the 8 steps up to it, each at the nearest value of the grid, with no repeat, in rising order."""
    from skellycam.core.camera.capture.exposure_search import gain_walk

    assert gain_walk(gain_range) == walk


def test_the_walk_takes_the_10th_frame_after_each_gain_set():
    """camera-requests.md 1.3d item 3 (M2 of the review): the image follows a new gain only from the 3rd frame after
    the set. Each gain trial takes the 10th frame after its set, so the walk is that of T-REQ-162."""
    search, _, _ = simulate_gain(DARK, lag=2)
    assert search.result["gain"] == 95
    assert search.result["gain_trials"] == [dict(gain=g, brightness=30.0 + g) for g in (16, 32, 48, 64, 79, 95, 111)]


@pytest.mark.parametrize(("longest", "walks"), [(64, False), (63.5, True)])
def test_the_walk_runs_only_below_64(longest, walks):
    """camera-requests.md 1.3d item 3 [AP5N 11]: `walk_gain` is a brightness of the longest kept value below 64; at
    64 the gain stays at its floor and `add_light` is false."""
    search, sets, _ = simulate_gain({**DARK, -8: longest})
    assert (len(search.result["gain_trials"]) > 0, search.result["add_light"]) == (walks, False)
    assert search.result["gain"] == (95 if walks else 0)


def test_the_brightness_64_at_the_chosen_gain_gives_no_add_light():
    """camera-requests.md 1.3d item 6: `add_light` after the walk is a brightness below 64 at the chosen gain. Gain 0
    to 256: the cap is 128, where the brightness is exactly 64 (32 + 0.25 x 128): no `add_light`."""
    search, _, _ = simulate_gain({**DARK, -9: 32}, slope=0.25, gain_range=(0, 256, 1))
    assert (search.result["gain"], search.result["gain_trials"][-1]["brightness"], search.result["add_light"]) == (
        128, 64.0, False)


def test_on_a_tie_the_lower_gain_wins():
    """camera-requests.md 1.3d item 3: `b_e` 24.5: gain 95 gives 119.5 and gain 111 gives 135.5, each 8 from the
    target: the walk chooses 95."""
    search, _, _ = simulate_gain({**DARK, -9: 24.5})
    assert [t["brightness"] for t in search.result["gain_trials"]][-2:] == [119.5, 135.5]
    assert search.result["gain"] == 95


def test_the_first_gain_value_is_compared_with_the_floor_and_b_e():
    """camera-requests.md 1.3d item 3: the first value (16) gives 238, 110.5 from the target; `b_e` 30 at the floor is
    97.5 from it: the chosen gain is the floor, and `add_light` comes from `b_e`."""
    search, _, _ = simulate_gain(DARK, slope=13.0)
    result = search.result
    assert (result["gain"], [t["gain"] for t in result["gain_trials"]], result["add_light"]) == (0, [16], True)
    assert search.final_set(-8) == {"exposure": -9, "gain": 0}


def test_the_limit_of_20_s_does_not_apply_to_phase_2():
    """camera-requests.md 1.3d item 7: phase 2 has its own limit of 5 s. A limit of 20 s that ends 0.5 s after the
    start of phase 2 does not end the search."""
    first, _, walk_start = simulate_gain(DARK)
    assert first.ended_ns - walk_start > 1_000_000_000
    search, _, _ = simulate_gain(DARK, start_ns=walk_start + 500_000_000 - 20_000_000_000)
    assert (search.result["state"], search.result["gain"], search.result["gain_reason"]) == ("done", 95, None)


def test_a_source_with_no_rate_verdict_gets_no_gain():
    """camera-requests.md 1.3c and 1.3d item 12 [8KWZ]: a source that does not count delivered frames gets no gain
    floor and no gain walk, also with a gain range: the search of 1.3c."""
    search, sets, _ = simulate_gain(DARK, rate_verdict=False)
    assert all(isinstance(value, int) for value in sets)
    assert (search.result["state"], search.result["gain"], search.result["gain_trials"]) == ("done", None, [])
    assert search.final_set(-8) == search.result["chosen"]


@pytest.mark.parametrize("gain_range", [(10, 5, 1), (0, 255, 0), (0, 255, -1)])
def test_a_gain_range_that_is_not_valid_gives_no_gain_control(gain_range):
    """camera-requests.md 1.3d [8KWZ]: a driver that gives a maximum below the minimum, or a step of 0 or less: the
    camera has no gain control, with no error."""
    search, sets, _ = simulate_gain(DARK, gain_range=gain_range)
    assert all(isinstance(value, int) for value in sets)
    assert (search.result["state"], search.result["gain"]) == ("done", None)
    assert search.final_set(-8) == -9
