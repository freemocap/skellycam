# 86M0 — Choices of the review 6 timeline lane: a one-sleep watch, the steps through `cause`, the timeline as captured output

**Status:** absorbed into [`skellycam/tests/certify/test_certify_review.py`](../../skellycam/tests/certify/test_certify_review.py), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The user decided Q1175 ([ADR-3CRK](3CRK-decision-of-the-user-on-the-intermittent-failure-of-test-review-6-q1175.md)):
`test_review_6_the_detection_is_inside_the_budget` stays strict and gets a failure timeline with the stacks of the
live threads. The lane made these choices:

1. **No change to what passes or fails.** The bound 1.5 s, the 5 s sleep of the fake, the span from `t0` to the
   clock read of the first assertion, and both assertions stay. No marker. No file outside `skellycam/tests/`
   changes. The call of `_detect` gets the `_Stops` object of item 3.
2. **Captured output, not an assertion message.** A `finally` block prints the timeline in each run. pytest shows
   it only on a failure.
3. **The loop steps come from `cause`.** The `_Stops(None, None)` of the test records `time.monotonic()`, then calls
   the real `cause`. The loop calls it one time in each step that passes its first two conditions, and one time
   after the loop. The join steps and clock checks of the product are not visible without a product change.
4. **The fake records its start and its end** around its `time.sleep(5)`.
5. **The watch.** The test takes a start mark, starts a daemon thread `review 6 watch`, then takes `t0`. The watch
   makes one `time.sleep` until the mark + 1.51 s, and takes no GIL before that. It shares no lock with the
   product and uses no timed lock wait. Then it reads the clock, then the end time of the test, and dumps unless
   the test ended before its wake. It extracts the frames of all threads in one pass over `sys._current_frames()`
   (`traceback.StackSummary.extract(traceback.walk_stack(frame), limit=8, lookup_lines=False)`), then formats them
   oldest first, with the thread names and daemon flags. The `finally` block records the end time and joins the
   watch in each path. No thread stays.
6. **The 10 ms.** The mark is before the start of the watch. The 10 ms put the wake after `t0` + 1.5 s while that
   start takes less than 10 ms. The timeline prints the gap between the mark and `t0`.
7. **The threads at the start** (names and daemon flags) show a thread left by an earlier test.

## Reason

1. Q1175 keeps the test strict. A change of the bound, the fake or the span would change what the test measures.
2. A message would change the text of the assertion.
3. `cause` is the one call of the loop that the test owns.
5. The masking path. A first version polled each 0.02 s. Each wake takes the GIL, then releases it and signals the
   GIL condition variable. If a wake-up of the main thread on that condition variable were missed, a signal of the
   watch could free it, and a run that must fail could pass. One sleep to after `t0` + 1.5 s removes that path:
   the watch does nothing in the time that decides a pass. That version also checked `done` first, so under a GIL
   hold it woke after the run and dumped nothing. With the clock first, a late watch dumps, and its time shows the
   hold. One pass of extraction gives the stacks of all threads at one moment.
6. In CPython 3.13, `Thread.join` and `Event.wait` both wait on the parking lot (from the source, not tested). A
   watch on `Event.wait` could be held by the same fault.

## Consequences

- The cause of the one failure is still unknown. The next failure gives the timeline. No item in `open-work.md`.
- Two forms can be told apart. A wait that does not wake: a dump at about +1.51 s, the main thread in `join`. A
  GIL hold: a late dump and a gap in the steps.
- A run that passes takes about 1 s more: the test joins the watch at its wake.
- A watch start of more than 10 ms gives a wake before `t0` + 1.5 s; the printed gap then shows it.
- Linux and macOS [NV]: all runs are on Windows.

## Evidence

Windows 11, Python 3.13.18, pytest of `uv.lock`, 2026-12-04, through the machine lock, with the one-sleep watch.
The scratch test is local, not committed. It calls the test function after a forced fault.

- `Thread.join` that ignores its timeout: fail at 5.001 s, the shape of the real failure. Mark 265 us before `t0`;
  detection +0.000 s to +5.000 s; one loop step at +0.000; watch at +1.510 s. Stacks: `certify detection` in the
  `time.sleep(5)` of the fake; `MainThread` in `run.py` line 998 `thread.join(0.05)`, then `threading.py` line 1095.
- A `gil hog` thread from before the test sleeps 0.3 s, then calls `sum(range(4 * 10**8))`: fail at 2.868 s. Threads
  at the start `MainThread`, `gil hog`; steps each 0.05 s to +0.253, then +2.868; watch late at +2.868 s; the
  `gil hog` stack on the line after the `sum` call.
- No fault, 20 pytest processes of the test alone: 20 of 20 passed; call 1.55 s (17 runs) or 1.56 s (3 runs);
  total 1.59 s or 1.60 s. Before: call 0.55 s. With `-s`: mark 255 us to 312 us before `t0`, test end +0.505 s to
  +0.507 s, no dump. `test_certify_review.py`: 20 passed. `skellycam/tests/certify -m "not pace and not
  capture_local"`: 201 passed, 1 xfailed.

## Alternatives rejected

- A wider bound or the marker `pace`: Q1175 keeps the test strict.
- A watch that polls before the bound: the masking path (Reason 5).
- A watch on `Event.wait` or `threading.Timer`: Reason 6.
- A patch in the product module to log each step: it changes the path under test.
- A mark after the start of the watch: the watch needs it before its one sleep.
