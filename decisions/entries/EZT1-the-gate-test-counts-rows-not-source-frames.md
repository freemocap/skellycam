# EZT1 — The gate test counts rows after the gap, not source frames

**Status:** absorbed into
[`specs/windows-capture.md#161-kinds`](../../specs/windows-capture.md#161-kinds), 2026-12-01 (commit to dom/absorb-3; was
accepted, 2026-12-01 (user, Q1010 of [ADR-C8DD](C8DD-decisions-of-the-user-on-the-test-layout-moves.md); commit to dom/test-layout-moves; was
proposed, 2026-11-30 (agent, gate-test lane on `dom/gate-test-wait`; corrects the reason of item 5 of
[ADR-B7YV](B7YV-choices-of-fix-lane-6.md); waits for the user))).

## Decision

1. The gate test (`test_a_camera_selected_again_shares_the_gate_with_a_restarted_camera`) waits until the ring of
   camera A holds 30 frames after its first frame with source frame 300 or later. It does not wait for source
   frame 330. The time limit stays 100 s.
2. Each assertion of the test stays as it is: the row counts, the gap of A, at least 5 rows after the gap, and the
   median under half the gap.
3. The reason of item 5 of ADR-B7YV, "30 more give rows after it", is wrong, and its wait for source frame 330 of
   A is replaced by item 1. The text of item 5 stays as it is in that entry (it is pushed). This entry gives the
   correct wait and reason.
4. A stall of the take writer is not a permanent test. The throwaway repro of this lane showed the cause (see
   Evidence).

## Reason

- A source frame number does not count rows. When the loop of A waits (at the gate or in `give` on a full recorder
  queue), the source replaces frames. The next row gets a source frame number that jumps by the replaced frames
  ([`recorder.md`](../../specs/recorder.md) 5.2, items 1 to 3). Thus source frame 330 can come one row after the
  gap. The stop then follows at once, and the take has fewer than 5 rows after the gap.
- In a take, each frame of the loop goes to the recorder, then to the ring
  (`skellycam/core/camera/capture/camera_loop.py`, `_process`). Thus a ring frame of A is one row of A. The stop
  sets the last frame after the gate count (recorder.md 8.1, item 1), so each ring frame that the test sees is in the take.
- The new wait loosens no check. It gives the median check about 30 rows after the gap in place of 1 to 30.

## Evidence

- CI run 46478043402 (fork, commit b18da661a, windows-2025): "3 rows after the gap of A". The row arrivals after the
  gap differ by 12, 21 and 21 ms: the gate held. The two take writers logged "queue high-water 90 of 90", camera A
  4 give waits (the longest 1792 ms) and camera B 2 (the longest 502 ms). The stop lines logged 424 and 452 replaced
  frames. A passing run on the development machine logs a high-water of 1, no give wait, and 2 and 16 replaced
  frames.
- The development machine (Windows 11, Python 3.13.18), 2026-11-30. The test unchanged: 27 of 27 passed unloaded,
  8 of 8 passed on 2 cores with 4 busy processes. A throwaway test stalled the take writer of A for 6 s at source
  frame 200. With the wait for source frame 330: 10 of 10 failed, with 1 or 2 rows after the gap (source frame 291,
  then 366). With the new wait: 19 of 19 passed, with 31 or 32 rows after the gap. The changed test with no stall:
  20 of 20 passed unloaded.
- A broken gate fails the test with each wait. In a throwaway change, `CameraManager._create_worker` did not give
  the removed statuses to a camera process, so the fault that commit 009bce8c1 fixed came back. With the old wait,
  4 of 4 failed (median 471 to 500 ms). With the new wait, 4 of 4 failed (median 486 to 494 ms). The limit is
  250 ms.

## Alternatives rejected

- A permanent stall test. It patches the take writer in the camera process, so it needs a hook in a fake script that
  runs at unpickle. It adds about 25 s to each CI job. The changed gate test already holds the rule, and the stall
  only makes the cause visible.
- A wait for more source frames, for example 400. A longer stall still gives too few rows.

## Not repeated

- CPU load alone does not make this failure. A stall of the take writer makes it at each run.
