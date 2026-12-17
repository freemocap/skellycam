# 29WR — Times of the 20-frame warm-up

The evidence of [ADR-29WR](../entries/29WR-the-20-frame-warm-up-in-the-certify-capture-and-server-tests.md).

Windows 11, Python 3.13.18, pytest `--durations=0`, one run each, under the exclusive test lock of the machine.
"Before": base 789a7d8e3, the files of the capture, preview and take recorder tests in one run, and the focus tests
from the full run of 789a7d8e3. "After": the change, one run of the capture, preview and take recorder files and
the three focus files. One run each: the spread is not known. Seconds of the `call` phase:

| Test | Before | After |
|---|---|---|
| T-CAP-181 | 9.31 | 4.79 |
| T-CAP-184 | 10.75 | 6.13 |
| T-UNX-70 (PROCESS) | 8.73 | 7.42 |
| F4 | 4.69 | 2.20 |
| T-TIM-07 (PROCESS) | 11.65 | 9.23 |
| T-UNX-101 (kill) | 4.18 | 1.84 |
| PROCESS start after a video decode | 4.73 | 2.32 |
| T-CAP-49 | 14.76 | 12.39 |
| T-PRV-29 | 11.16 | 6.58 |
| `test_second_ctrl_c.py`, 10 cases with the server | 125.58 | 103.11 |
| Signal during a slow take stop (`test_take_end_cancel.py`) | 20.45 | 18.20 |
| T-CERT-279 | 37.24 | 33.10 |
| T-CERT-280 | 24.86 | 22.15 |
| T-CERT-272 `[hang]` (also `hang_s` 1.5) | 21.84 | 15.57 |
| T-CERT-272 `[removal]` | 21.85 | 19.12 |
| T-CERT-273 `[a]`, `[b]` | 20.11, 19.99 | 17.29, 17.20 |
| T-CERT-274 `[hang]` (also `hang_s` 1.5) | 28.76 | 18.74 |
| T-CERT-274 `[stall]` | 21.76 | 19.08 |
| T-CERT-275 b, c | 19.68, 22.00 | 17.10, 19.11 |
| T-CERT-285 `[hang]`, `[stall]`, `[exit]`, `[removal]` | 25.14, 24.58, 24.48, 24.54 | 22.27, 22.50, 22.20, 22.17 |
| T-CERT-276 step 4, step 6, close past its limit `[step-6]` | 22.16, 22.72, 25.38 | 19.70, 20.31, not measured on the final code (22.45 with the held write and 20 frames) |
| T-CERT-277 time-out `[step-1]`, `[step-6]`, caller dies `[step-4]` | 26.58, 31.55, 19.41 | 23.34, 28.37, 16.76 |
| T-CERT-284 a, T-CERT-286, T-CERT-287 | 18.51, 28.18, 18.03 | 16.22, 26.15, 15.70 |
| T-CERT-291 `[cancel]`, `[timed-out]` | 18.73, 17.79 | 15.48, 15.56 |
| F10 (kept, control) | 11.25 | 11.23 |
| T-CERT-293 (kept, control) | 55.13 | 54.59 |

- The first run with 20 frames for each focus case failed 8 cases, each with a `live_set_delays` script:
  T-CERT-275 a and f (`auto-off:af` `pass`, expected `fail` `open-failed`), T-CERT-275 a2 (`control:autofocus`
  `pass`, expected `fail` `open-failed`), T-CERT-276 held write
  `[cancel]`, `[ctrl-c-handler]`, `[timed-out]` ("the cause did not come while the write was held"), T-CERT-276
  `[held-write]` of the close past its limit, and T-CERT-290 (the cause came after the write ended). The write was
  not held: the fake counted a live change only 90 frames after the read-back. T-CERT-276 `[abandon]`, T-CERT-277 `[held-write]` and T-CERT-294 passed, but
  their write was not held either, so they also kept 90 until Q1596
  ([ADR-H6PK](../entries/H6PK-the-fake-counts-a-live-change-from-the-warm-up-that-is-set.md)).
- C2: the fake raises its hung failure after `hang_s` (`FakeSource._hang`). The write and the `"auto"` change of
  the focus step wait for the apply up to `FOCUS_APPLY_LIMIT_S` (35 s, `session.py`). No limit of the step is below
  1.5 s. T-CERT-272 `[hang]` and T-CERT-274 `[hang]` passed with each assert unchanged, also "no call after the
  hang" and the stale `focus_auto` dict.
- The tests of the other certify files of item 1 (`test_certify.py`, `test_certify_cases.py`,
  `test_certify_ctrl_c.py`, `test_certify_report_shape.py`, `test_certify_review.py`, `test_certify_review2.py`)
  did not run on this change yet: the night rule of the machine stopped them. Their numbers are open work of the
  lane report, not of this entry.

## The tests that do not change (item 3)

These tests have a real-clock factory but no warm-up runs before the end of the test, so they do not change: the
refused runs (T-CERT-43, T-CERT-06 with no camera, review 10, review2 N9, the refused-run total test), the
cancel or the kill during the open (review 2 and 5, review 5 and 6, review2 N4, T-CERT-218, T-CERT-253), the
first message of a child (T-CERT-248), stand-in sessions (T-CERT-249), the recheck child with no camera loop
(T-CERT-252, T-CERT-258, T-CERT-305), a stop right after the start (T-CERT-306, T-CERT-310), and the start-method
test whose camera process never starts. The THREAD tests on the virtual clock (kind B) also do not change: their
warm-up costs no real time.
