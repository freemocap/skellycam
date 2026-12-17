# 9K4F — A reopen ends the rate check after a live change

**Status:** proposed, 2026-12-14 (agent). The user approved the fix of the fault on 2026-12-14 (Q1570). The items
below are choices of the agent.

## Decision

1. Each open of a camera clears the check of [`specs/windows-capture.md` 10.2](../../specs/windows-capture.md#102-after-a-live-control-change-d32)
   of the open before it. The clear is in `CameraLoop._start_up`, so that each path that opens a camera again gets it.
2. Each open also drops the result of a live change that the loop did not read yet (`CameraLoop.signals`). The reopen
   takes its config from the request of the reopen. The one exception is a focus or a gain of `None` in that request,
   and each gain of a camera in `AUTO`: `_kept_focus_gain` takes them from the config of the loop, which does not hold
   the dropped result ([open-work.md](../open-work.md)). Only the camera loop reads this queue. The apply waits for the
   message `EXTRACTED_CONFIG`, which the control thread sends on its own topic, and the restore record is in the
   camera status. Thus no waiter loses an answer.
3. In a start-up that does not fail, a camera goes from `starting` to `waiting` with no other state between them
   ([8.2](../../specs/windows-capture.md#82-transitions)).

## Reason

- The reads of the warm-up obeyed the deadline of the old check. After the deadline, the loop set `too_slow` in the
  middle of the warm-up, with a negative `measured_fps`, because the source frame numbers start again at each open.
- `too_slow` is a watched state, a state of the gate and a settled state. The warm-up is one loop pass of about 3 s,
  so the main-process watch ended a healthy camera after 2.5 s. The apply returned too early, and the other cameras
  waited at the gate.
- A result that the loop reads after the reopen starts a check in `waiting` and puts the config of the old open back,
  with the old resolution. This is the same fault: a check of the old open that continues in the new open.
- That check also sets `checking` while the camera is `waiting`. `_pass` then does not call `_wait_pass`, which
  attaches the rings of the new open. The loop takes frames into `_process` with no ring writer, and each ring write
  fails ("Frame ring write failed ... 'NoneType' object has no attribute 'write'", 434 lines in one test run with no
  fix). The new open has no rings and no preview.

## Evidence

The tests T-CAP-310 to T-CAP-312 in `skellycam/tests/capture/test_states.py` use fake cameras on a virtual clock. They
fail without the fix. T-CAP-312 also has a change of the gain only, the second way to start a check after a live change
(`_ControlThread._live_change`).

One run on a real C922 on Windows on 2026-12-14, without the fix: an exposure change, then a change from 1280x720 to
640x480 after 801 ms. The times count from the exposure request. The run had no repeat, so it has no spread.

| Time | State |
|---|---|
| 39 ms | `checking` |
| 881 ms | `starting` |
| 2693 ms | `too_slow`, with a `measured_fps` of -505.53 |
| 4504 ms | `waiting` |
| 4624 ms | `ready` |

The watch did not trip in this run, because `too_slow` lasted less than 2.5 s. An earlier run of the same day with a gap
of 1.45 s ended the camera process with "no loop pass for 2.5 s". No run on a real camera with the fix exists yet.

## Alternatives rejected

- Clear the check only in `_reopen`. A later path that calls `_start_up` would have the fault again.
- Make the start-up reads ignore the deadline. The old check would then count frames of the new open.
