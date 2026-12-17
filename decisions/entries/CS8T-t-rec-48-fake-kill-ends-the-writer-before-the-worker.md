# CS8T — T-REC-48: the fake kill ends the held writer thread before the camera worker thread ends

**Status:** absorbed into [`specs/recorder.md#122-test-list`](../../specs/recorder.md#122-test-list), [`skellycam/tests/take_recorder/test_connection.py`](../../skellycam/tests/take_recorder/test_connection.py), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

1. The failure of case 3 of T-REC-48 is a fault of the test harness, not of the product.
2. `WriterHold` in `skellycam/tests/take_recorder/test_connection.py` makes the THREAD worker of the held
   camera end only after each held writer thread ended. A real process ends with all its threads, so the
   join of the process in `CameraGroup._end_stuck_camera` also covers its writer thread.
3. The fake kill waits `KILL_DELAY_S` (0.2 s) before it closes the files and ends the writer thread. Thus
   the test checks the order each time, and the result does not depend on the order in which the OS runs
   the threads.
4. The assertion of case 3 does not change.

## Reason

- In production, each camera worker is a process (`WorkerMode.PROCESS` in `skellycam/__main__.py` and in
  certify). `_end_stuck_camera` joins that process before `Take.finish` completes the files (5.3 item 6 of
  `specs/recorder.md`). When the join returns, the writer thread is dead.
- With THREAD workers, the join covers only the camera loop thread. The writer thread `take-writer-<id>` is
  a different thread. The fake kill of the harness ended it on its own schedule: it polled the stop flag
  each 1 ms. Nothing made the join wait for it.
- On a slow CI runner the writer thread did not run in time, and the assertion found it alive.

## Evidence

Measured on the Windows development machine with the test at 7a810948f, with temporary timing hooks in
the test (times in ms after the entry to `_end_stuck_camera`):

| Run | Writer sees the flag | `Take.finish` starts | Writer alive at `finish` | Writer alive at the assertion | Result |
|---|---|---|---|---|---|
| no delay | 1.4 | 3.9 | no | no | pass |
| no delay | 0.8 | 3.0 | no | no | pass |
| delay of 0.5 s in the fake kill | 0.4 | 3.0 | yes | yes | fail, the CI message |

- The margin was about 2 ms at `Take.finish` and about 40 ms at the assertion. A writer thread that waits
  longer for the CPU fails the test.
- With `KILL_DELAY_S` and no harness change, the test failed 2 of 2 runs. With the harness change, it
  passes (10 of 10 runs).

## Alternatives rejected

- A change of the product: production has no THREAD camera workers, and the rule of 5.3 holds for a
  process.
- A wait in the test before the assertion: it would hide a product that completes the files before the
  join.
- A wrap of `_end_stuck_camera` that joins the writer thread: it puts the fake process end at a later point
  than the join of the product.
