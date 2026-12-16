# 29WR — The 20-frame warm-up in the certify, capture and server tests

**Status:** proposed, 2026-12-14 (agent). The scope is the answer of the user to Q1586. The keep and change lists
below are choices of the agent.

## Decision

On 2026-12-14 the supervisor asked Q1586: "Your 12-08 yes covered the shared test fixture. Does it also cover the
certify fakes, the 13 capture process starts that still use 90 frames, and the real-server take child?" The answer
of the user, word for word: "Yes, all three. The tests whose rule depends on the frame rate keep 90 frames."
Rule Q912 still applies to each other wait, window, limit and assert.

This entry applies that answer with the setting of
[ADR-HS5Q](HS5Q-speed-settings-of-the-fake-hang-s-and-warm-up-frames.md): `warm_up_frames=20` of
`FakeSourceFactory` or of `capture_app`. Only test files change. No assert, wait, window or product limit changes.
The exclusions of HS5Q item 8 apply.

1. These tests get the 20-frame warm-up. Each starts real camera processes on the real clock, and its fault comes
   from an event or a call count, not from a frame number or a clock time.
   - Capture: T-CAP-181, T-CAP-184, T-UNX-70 (the process case), F4, T-TIM-07 with PROCESS workers, T-UNX-101
     (the kill case), `test_a_camera_process_starts_after_a_video_decode_in_the_main_process` and T-CAP-49.
   - Preview: T-PRV-29.
   - Take recorder: `server_take_child.py`, the real server of `test_second_ctrl_c.py` and of the signal test of
     `test_take_end_cancel.py`.
   - Certify, session child: `test_session_child_runs_the_product_path`, T-CERT-16 (the cancel at the take),
     T-CERT-01/18/33 (the caller with no streams), T-CERT-15 (three cases), T-CERT-261, T-CERT-93 B1,
     T-CERT-103 `[child]`, T-CERT-133, review 3, review 9, review2 N2 and N3, and the cases of
     `test_certify_focus_stops.py` that item 2 does not name (`fakes()` gives 20 by default).
   - Certify, console script: the cases of `ctrl_c_child.py` that open the two fake cameras (T-CERT-250, 251, 254
     and the other cases with cameras).
   - Certify, PROCESS workers in the test process: review 1, T-CERT-279, T-CERT-280 and the PROCESS cases of
     `test_certify_focus_faults.py` that item 2 does not name (`focus_run` and `full_run` give 20 only for
     `workers="process"`).
2. These tests keep 90 frames:
   - T-CERT-151: its good camera must wait in `waiting` for the camera that hangs 5 s at the open (HS5Q item 3).
   - T-CERT-12 and T-CERT-92: the 1 s hang at the open overlaps the warm-up of the good camera. With 20 frames the
     good camera ends its warm-up before the hang ends, so the order of events changes (HS5Q item 9). The docstring
     of T-CERT-12 states the order of today.
   - Each script with `live_set_delays`: T-CERT-275 a, f and a2, T-CERT-276 (each stop cause of the held write,
     and the close past its limit `[held-write]`), T-CERT-277 `[held-write]`, T-CERT-290 and T-CERT-294. The fake
     counts a set as a live change only 90 frames after the read-back (`FakeSource.set_controls`,
     `self.log.taken[-1] >= start + 90`). With 20 frames the write is not live change 2, so the fake does not hold
     it: a first run with 20 frames failed 8 of these cases. The same rule applies to
     `live_set_delay_s`, `live_set_faults`, `rate_after_change`, `hold_after_change`, `hold_first_change` and
     `slow_period(at_next_set=True)`. HS5Q item 8 does not name them. Q1596 ends it
     ([ADR-H6PK](H6PK-the-fake-counts-a-live-change-from-the-warm-up-that-is-set.md)). The case `[step-6]` of the
     close past its limit gets 20 frames and no held write: its rule (phase G re-checks the camera) needs no held
     write.
   - T-CERT-293: it runs the OpenCV block, and `opencv_rate` copies `WARM_UP_FRAMES` at import (HS5Q item 8).
   - T-CERT-256 (OpenCV case of `ctrl_c_child.py`) and `test_certify_opencv_rate.py`: the rate check of 10.8.
   - review2 N1: `exit_at="frame:110"`. With 20 frames the crash comes about 3 s after `ready`, not 20 frames after
     it. The assert names the checks of the ready and settings steps where the crash can fall.
   - F10 (`exit_at="frame:300"`) and F6 (`stop_after_frame` 200 to 230): the fault frame sets the time. A short
     warm-up saves nothing ([ADR-F4TX](F4TX-lane-l7-shorter-fake-waits-of-the-capture-tests.md) item 4 keeps
     T-CAP-109 `[recording]` for the same reason).
   - The gate test of `test_states.py` (`intervals_ms`, HS5Q item 8).
   - The rate checks and each `rate=` script, for example T-CERT-08: the rule depends on the frame rate.
3. The tests with a real-clock factory and no warm-up before their end do not change. The evidence file lists
   them.
4. Q1585 C2 ("Shorter fake hangs" of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md)):
   T-CERT-272 `[hang]` and T-CERT-274 `[hang]` give `hang_s=1.5` to the fake. The fake raises its hung failure after
   `hang_s`, as the bounded call of the product does after `BOUNDED_CALL_LIMIT_S`. No step of the focus check has a
   limit below 5 s that ends the wait first, so the product sees the same `hung` failure (Evidence).

## Reason

- The arrival times of the fake come from a schedule, so the start-up rate of a constant-rate script is exact over
  14 intervals (HS5Q). The faults of the changed tests come from `arm()`, `arm_hang()`, `on_arm`, `hang_on_control`,
  `exit_on_control`, `set_faults`, progress steps or the open delay. None is a frame number or a
  clock time from the open.
- The time asserts of the changed tests start at an event, or are upper bounds that a shorter warm-up only helps.
- Each camera process calls the factory and sets its own warm-up (HS5Q item 7), also below the session child and
  the server child.

## Evidence

[evidence/29WR-warm-up-times.md](../evidence/29WR-warm-up-times.md): the times before and after, the first run
that failed 8 `live_set_delays` cases, and the check of C2.

## Alternatives rejected

- The THREAD tests on the virtual clock: their warm-up costs no real time.
- A fake that counts live changes from `rate_check.WARM_UP_FRAMES`: it changes a shared helper (Q912 scope).
