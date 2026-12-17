# F4TX — Lane L7: shorter fake waits of the capture tests

**Status:** absorbed into [`specs/windows-capture.md#161-kinds`](../../specs/windows-capture.md#161-kinds), [`specs/windows-capture.md#172-open-points`](../../specs/windows-capture.md#172-open-points), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

This entry applies the answers of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md) to
`skellycam/tests/capture/test_hangs.py`, `skellycam/tests/capture/test_stall_watch.py` and
`skellycam/tests/reference_recordings/test_capture_reads.py`. It uses the fake settings of
[ADR-HS5Q](HS5Q-speed-settings-of-the-fake-hang-s-and-warm-up-frames.md). No product code changes.

1. "Shorter fake hangs". `test_hangs.py` has one constant `HANG_S = 1.5`. T-CAP-40, T-CAP-82, T-CAP-110,
   `test_record_stop_after_a_hang_then_close` and `test_apply_and_a_new_take_after_a_hard_end_during_a_take[hang]`
   give it to `FakeScript.hang_s`. The bounds of T-CAP-40 use `HANG_S` in place of the product limit: the
   blocking exit bound is `10 * HANG_S` (15 s, was 50 s), and the `pace` exit bound is `HANG_S + 2` s times the
   margin (3.5 s, was 7 s). The 2 s for the product reaction does not change. The 1 s gap bounds stay. A camera
   that the hang holds stops for 1.5 s, so they still catch it.
2. T-CAP-80 (item 4 of part 1 of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md)). The fake waits a first-frame limit of 0.5 s. The test gives it
   through `FakeSourceFactory(types=...)`: a copy of `product_types()` with `FIRST_FRAME_TIMEOUT_S = 0.5`. The test
   has one camera. The bound is 0.5 to 0.75 s. The test asserts that the product `FIRST_FRAME_TIMEOUT_S` is 5.0.
3. T-CAP-110 (item 4 of part 1 of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md)). The take is 2 s, not 10 s. The end of the take does not depend on
   the take length (Evidence).
4. "20-frame warm-up" (`warm_up_frames=20`). These tests get it: T-CAP-40, T-CAP-82, T-CAP-110,
   T-CAP-109 `[starting]`, `test_record_stop_after_a_hang_then_close`,
   `test_apply_and_a_new_take_after_a_hard_end_during_a_take[hang]`, T-UNX-75 with the suspended process,
   T-UNX-75 with the waiting, the pause and the slow reopen, F1 `[normal writer]` and `[slow writer]`, and
   `test_the_watch_ends_no_healthy_camera_under_load[thread]` and `[process]`.
   These tests keep 90:
   - T-CAP-109 `[recording]` and `[crash]` of the apply test: `exit_at="frame:300"` comes 10 s after the open. A
     short warm-up only makes the take before the end longer.
   - T-CAP-80: it fails before the warm-up.
   - F6: its stop frames are fixed. A change of them is out ([ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md)).
   - The tests with `OpenCVFakeFactory`: they run on the virtual clock and have no `warm_up_frames`.
5. F9 runs on one clock. The camera loop and the watch of the group run on the virtual clock
   (`watch_on_the_clock`). The 4 s close and the 5 s wait are clock time. A new check: the watch makes at least 30
   reads in the first 4 s of the close. Thus a watch that does not run cannot pass.
6. `test_capture_reads.py`: `np.array_equal` first, and `np.testing.assert_array_equal` only on a fault. Shape and
   dtype are asserted before, so the compare is the same.
7. The spec rows of T-CAP-40, T-CAP-80, T-CAP-82 and T-CAP-110 and the part "Limits produced by the fake source"
   of [`windows-capture.md` 16](../../specs/windows-capture.md#16-tests) state items 1 to 3.

For the owner:

- The 5 s hang was longer than the 2.5 s of the stall watch. Thus T-CAP-40 (`stage == "open"`) also showed that
  the watch does not end a camera in the open of its reopen. A 1.5 s hang ends first. T-UNX-75 with the
  waiting, the pause and the slow reopen covers that case (`open_delay_s=4.0` in `starting`), and so do
  `test_f3_a_reopen_closes_the_source_in_starting` and `WATCHED_STATES` (no `starting`).
- `test_t_unx_75_the_opencv_fake_streams_10_s` does not change. A move of its watch to the virtual clock would
  find a loop that stops in clock time, not in real time. That is a question for the owner.
- No test checks the rule that the MKV is cut after each block (`cluster_size_limit=1` and `flush_packets=1` in
  `mkv.py`). T-CAP-110 does not fail without either option, with the 2 s take and with the old 10 s take and 5 s
  hang. The gap predates this lane. A follow-up test lane owns it (Q1289, part 5 of
  [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md)).

## Reason

- The fake produces the two limits itself (`windows-capture.md` 16.1). The product reacts to the failure, not to
  the length of the wait: a hung failure calls `hard_end()` at once (`camera_loop.py`, `_end` and the control
  thread). No product timer between 1.5 s and 5 s is on these paths.
- `types=` needs no change in `fake_source.py`. The other lane owns that file now. With one camera, the reason of
  [ADR-HS5Q](HS5Q-speed-settings-of-the-fake-hang-s-and-warm-up-frames.md) against `types=` for the hang (one value for each camera of the factory) does not apply.
- In F9 the close and the watch had the same clock (real time) before. They have the same clock (virtual time)
  now. The windows and the assert are the same. The new rounds check is stronger.

## Evidence

The code facts for item 3 (the end of the take does not depend on its length) and the mutation runs are in
[the evidence file](../evidence/F4TX-lane-l7-mutation-runs.md). The mutation runs used the test files of 9c612df5c
(82c71b883 before the rebase).

## Alternatives rejected

- A field of `FakeScript` for the first-frame limit: it needs a change of `fake_source.py`.
- A hang of 1.0 s for the tests with no gap bound: about 1 s less, and a second constant.
