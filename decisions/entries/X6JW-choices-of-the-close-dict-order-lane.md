# X6JW — Choices of the close dict order lane: the helper `_stop_decode`, its place, no bound, the order tests

**Status:** absorbed into [`specs/unix-capture.md#42-shared-changes-step-7s`](../../specs/unix-capture.md#42-shared-changes-step-7s), [`skellycam/tests/capture/test_diagnostics.py`](../../skellycam/tests/capture/test_diagnostics.py), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

1. **The helper.** `CameraLoop._stop_decode()` of
   [`camera_loop.py`](../../skellycam/core/camera/capture/camera_loop.py) holds the four decode lines of
   `_close_rings`: `stop()`, `decoded_closed +=`, `decode_stage = None`, `_retire("decode")`. They stay together.
   `decode_stage = None` stops a second call from a second stop and a second count. `_close_rings` calls the helper
   first; it does nothing when the stage is already stopped.
2. **Its place.** `_end` calls it in the branch `if not hung`, after `source.close` and `_retire("source")`, before
   the close `_publish_diagnostics`. Thus the device release, the restore, the hung gate and `hard_end` do not move.
   A hung close does not call it; `_close_rings` stops the stage there, as before.
3. **No bound.** `DecodeStage.stop` keeps its join with no timeout. `_reopen` does not change. A decode that never
   returns now holds the close dict too (before, it held only `closed` and the exit). The device is already closed
   then.
4. **The tests** ([`test_diagnostics.py`](../../skellycam/tests/capture/test_diagnostics.py),
   [`unix-capture.md`](../../specs/unix-capture.md) T-UNX-111, T-UNX-112):
   - T-UNX-111 is the forced-order test of the review of [ADR-8QBW](8QBW-choices-of-the-t-unx-71-lane.md): a decode
     held through the failure dict and the close of the source, released only at the start of `DecodeStage.stop`.
   - T-UNX-112 spies on the publish of `RECORDING_FINISHED`, the return of `source.close`, the start of
     `DecodeStage.stop` and the publish of the close dict. "The frame count of the take equals a run with no hold"
     is read so: two cameras record, and the sidecar of the camera that stalled and of the other camera each have
     the frame count of the take; the case with no hold makes the same checks. The frame count of two runs is not
     compared: the stop of the take comes through HTTP in real time, so the count changes from run to run.
   - A hand-built loop with a hung close fixes the order of the hung path: the close, the failure, the end state,
     the stop of the decode stage, `hard_end`, and no close dict.

## Reason

1. The design (option a) and its review chose one helper and one call. A stop before `source.close` (option c)
   would let a stuck decode delay the device release and the restore.
2. The review removed the 1 s bound of the design: a bound changes `DecodeStage.stop` and the BGR writer close, and
   it was not part of the question to the user.
3. A test that only counts can pass when the stop moves before `source.close`. The order spy catches that move.
4. The mutation m4b (the call outside `if not hung`, after `_retire("source")`) changes nothing in a close that did
   not hang, and no other test catches it. The hand-built loop catches it. Its effect is small: in the hung path
   `_close_rings` stops the stage before `hard_end` in each case; m4b only moves the stop before the end state.

## Evidence

Windows 11, Python 3.13.18, pytest of `uv.lock`, 2026-12-04. The mutations ran on a scratch copy of the change; they
are not committed.

- The current product (a7a4b9a90) with the new tests: T-UNX-111 failed; T-UNX-112 failed in both cases with the
  order `take_end`, `close_returned`, `close_dict`, `stop_started`.
- The change: T-UNX-111 and both T-UNX-112 cases passed; the hung-close test passed.
- m1, the call removed (the old order): T-UNX-111 failed (close dict 8, spy 9); T-UNX-112 failed in both cases.
- m2, the stop before `source.close`: T-UNX-112 failed in both cases (`stop_started` before `close_returned`);
  T-UNX-111 passed, as expected.
- m3, `decode_stage = None` removed: no raise. The second stop in `_close_rings` counts the stage again: the two
  T-UNX-71 tests and T-UNX-111 failed (for example 12 against 6); T-UNX-112 failed (a second `stop_started`).
  `test_diagnostics.py`, `frame_ring/test_decode_stage.py`, `capture_timings/test_threads.py`: 5 failed, 25 passed.
- m4, the call after the whole `if not hung` block: the stop then comes after the close dict, so T-UNX-111 and
  T-UNX-112 failed. m4b, the call after `_retire("source")`, outside `if not hung`: only the hung-close test failed
  (`stop` before `state failed`); `test_diagnostics.py`, `test_hangs.py` and `certify/test_certify_report_shape.py`
  (not `pace`, not `capture_local`): 1 failed, 45 passed.

Not verified:

- Linux and macOS [NV]: the code path is the same by reading; no run exists.
- No committed test has a PROCESS worker with a BGR ring. The review ran one in a scratch copy (3 runs, close in
  0.17 to 0.21 s); it is not in the suite.
- The time of a normal `DecodeStage.stop` comes from reading the code, not from a measurement.
- A real camera and a real exception or hang inside `DecodeStage.stop` were not run.

## Alternatives rejected

- The 1 s bound of the design, its stuck-decode test and its text for `frame-ring.md` 8.3: removed by the review.
- The close dict after `_close_rings` (option b): it moves `set_state(end_state)` before the dict and needs a new flag.
- The stop before `source.close` (option c): see Reason 1.
