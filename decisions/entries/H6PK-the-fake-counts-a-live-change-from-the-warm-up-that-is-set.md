# H6PK — The fake counts a live change from the warm-up that is set

**Status:** proposed, 2026-12-15 (agent). The scope is the answer of the user to Q1596. The list of the tests and the
removal of the guards are choices of the agent.

## Decision

On 2026-12-15 the supervisor asked Q1596: "Let the fake camera follow the shorter warm-up: About 11 certify tests that
test a slow camera setting still need the 90-frame warm-up. The reason is that the fake camera only counts a setting
change as "live" 90 frames after it reads the setting back. With 20 frames, 8 of them failed, so the lane put them
back to 90. The fake could count from the warm-up that is set instead of a fixed 90. That saves about 2 s per test,
about 20 s in all. It changes a shared test helper that many tests use, so under Q912 it needs your yes. ➡️ Yes, in a
later small lane after the current ones merge. Every assert stays the same, and the full run checks all users of the
fake." The answer of the user, word for word: "yes".

1. `FakeSource.set_controls` counts a set as a live change when the last frame taken is at least
   `rate_check.WARM_UP_FRAMES` frames after the read-back. It reads the value at each set. The factory sets the value in a
   camera process, and `capture_app` sets it for THREAD workers
   ([ADR-HS5Q](HS5Q-speed-settings-of-the-fake-hang-s-and-warm-up-frames.md)). With no setting, the value is 90, as
   before.
2. These 11 tests get the 20-frame warm-up. Before, item 2 of
   [ADR-29WR](29WR-the-20-frame-warm-up-in-the-certify-capture-and-server-tests.md) kept them at 90: T-CERT-275 a, f and
   a2, T-CERT-276 (the four stop causes of the held write, and the close past its limit `[held-write]`), T-CERT-277
   `[held-write]`, T-CERT-290 and T-CERT-294. No assert, wait, window or product limit changes.
3. `fakes()` of `test_certify_focus_stops.py` and `focus_run()` of `test_certify_focus_faults.py` do not refuse a
   warm-up under 90 with a live change field any more. `LIVE_CHANGE_FIELDS` goes, because it has no other user. The
   comment of `FakeSourceFactory.warm_up_frames` does not name the live change fields any more.
4. T-CERT-293 keeps 90 frames. Its reason is the OpenCV block, not the fake (29WR item 2).

## Reason

- The product makes its live changes after the warm-up that is set. A fixed 90 in the fake did not agree with a
  warm-up of 20, so the fake did not hold the write of a `live_set_delays` script.
- The fake now uses the same value as the product in the same process. A test with no warm-up setting sees no change.

## Evidence

Windows 11, Python 3.13.18, pytest `--durations=0`, the 11 tests in one process, under the exclusive test lock of the
machine. One run each: the spread is not known. Seconds of the `call` phase:

| Test | 90 frames, old fake (base f76925e4f) | 20 frames, new fake |
|---|---|---|
| T-CERT-275 a, f | 49.32, 49.60 | 47.10, 46.97 |
| T-CERT-275 a2 | 51.39 | 49.10 |
| T-CERT-276 held write `[cancel]`, `[abandon]`, `[ctrl-c-handler]`, `[timed-out]` | 21.11, 20.79, 20.75, 21.06 | 18.82, 18.48, 18.48, 18.51 |
| T-CERT-276 close past its limit `[held-write]` | 21.35 | 19.35 |
| T-CERT-277 `[held-write]` | 19.50 | 17.07 |
| T-CERT-290 | 40.25 | 37.96 |
| T-CERT-294 | 16.53 | 15.26 |
| Sum | 331.65 | 307.10 |

The change saves 24.55 s, about 2.2 s for each test. With 20 frames and the old fake, 9 of the 11 tests failed: T-CERT-275
a and f (`auto-off:af` `pass`, expected `fail` `open-failed`), T-CERT-275 a2 (`control:autofocus` `pass`, expected
`fail` `open-failed`), the four stop causes of T-CERT-276 ("the
cause did not come while the write was held"), T-CERT-276 `[held-write]` of the close past its limit and T-CERT-290.
T-CERT-277 `[held-write]` and T-CERT-294 passed.

## Alternatives rejected

- Keep the 11 tests at 90 frames: it costs about 25 s of each run.
