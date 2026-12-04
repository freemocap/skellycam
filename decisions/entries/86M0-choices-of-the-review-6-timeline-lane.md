# 86M0 — Choices of the review 6 timeline lane: a sleep-polling watch, the steps through `cause`, the timeline as captured output

**Status:** proposed, 2026-12-04 (agent of the lane `dom/review6-timeline`; the user did not decide these choices).

## Decision

The user decided Q1175 ([ADR-3CRK](3CRK-decision-of-the-user-on-the-intermittent-failure-of-test-review-6-q1175.md)):
`test_review_6_the_detection_is_inside_the_budget` stays strict and gets a failure timeline with the stacks of the
live threads. The lane made these choices:

1. **No change to what passes or fails.** The bound 1.5 s, the 5 s sleep of the fake, the span from `t0` to the
   clock read of the first assertion, and both assertions stay as they were. No marker. No file outside
   `skellycam/tests/` changes. The one change in the call of `_detect` is the `_Stops` object of item 3.
2. **The timeline is captured output, not an assertion message.** A `finally` block prints it in each run. pytest
   shows the captured output only on a failure. The assertions keep their text.
3. **The steps of the wait loop come from `cause`.** The test passes a `_Stops(None, None)` whose `cause` records
   `time.monotonic()` and then calls the real `cause`. The loop calls `cause` one time in each step that passes
   its first two conditions, and `_detect` calls it one time after the loop. The join steps and the clock checks
   of the product are not visible without a change to the product.
4. **The fake records its start and its end** with `time.monotonic()` around its `time.sleep(5)`.
5. **The watch.** A daemon thread `review 6 watch` starts before `t0`. It counts from a start mark that the test
   takes just before `t0` (a few microseconds before). It polls each 0.02 s with `time.sleep`. It shares no lock
   with the product, and it does not use a timed lock wait, as `Thread.join` does. It reads the clock before it
   reads `done`. At 1.5 s it takes `sys._current_frames()` and the name and daemon flag of each thread (the newest
   8 frames of each), also when it is late. The `finally` block stops it and joins it in each path. It leaves no
   thread.
6. **The threads at the start**: the names and daemon flags from `threading.enumerate()` before the watch starts.
   A thread left by an earlier test shows here.

## Reason

1. Q1175 asks for a timeline and keeps the test strict. A change of the bound, the fake or the span would change
   what the test measures.
2. A message on the assertion would change the text of the assertion. Captured output costs some prints in a run
   that passes.
3. `cause` is the one call of the loop that the test owns. A patch of `threading.Thread` in the product module
   would change the thread that the product starts.
5. In CPython 3.13, `Thread.join` and `Event.wait` both wait with a timeout on the parking lot. This is from a
   reading of the CPython source. It is not tested. If that wait is the fault (candidate (b) of the diagnosis), a
   watch on `Event.wait` could be held too. A thread that holds the GIL still holds this watch. The first forced run
   had the check of `done` first: the watch woke after the run and dumped nothing. With the clock read first, the
   watch dumps late, and its time shows the hold.

## Consequences

- The cause of the one failure is still unknown. The next failure gives the timeline. This entry adds no item to
  `open-work.md`.
- Two forms of a failure can now be told apart. A wait that does not wake: the watch dumps at +1.5 s and the main
  thread is in `join`. A GIL hold: the watch dumps late, at the end of the hold, and the steps have a gap.
- Each wait loop step adds one clock read and one list append, about 1 µs for the 11 steps.
- The watch takes the GIL each 0.02 s for a short time during the 0.5 s run.

## Evidence

Windows 11, Python 3.13.18, pytest of `uv.lock`, 2026-12-04, through the machine lock. The scratch test is local.
It is not committed. It calls the test function after a forced fault.

- `Thread.join` patched to ignore its timeout: the test failed with `assert (350271.9123506 - 350266.9114518) <
  1.5`, 5.001 s, the shape of the one real failure. Timeline: detection start +0.000 s, detection end +5.001 s,
  one step of the loop at +0.000, the watch at +1.511 s. Its stacks: `certify detection` in the `time.sleep(5)` of
  the fake, and `MainThread` in `run.py` line 998 `thread.join(0.05)`, then in `threading.py` line 1095
  `self._handle.join(timeout)`.
- A thread `gil hog` started before the test. It sleeps 0.3 s, then calls `sum(range(4 * 10**8))`: the test failed
  at 2.859 s. Timeline: threads at the start `MainThread`, `gil hog`; steps +0.000 to +0.252 each 0.05 s, then
  +2.859; the watch at +2.859 s, late; the stack of `gil hog` on the line after the `sum` call.
- With the timeline and no forced fault, 20 runs of the test alone, one pytest process each: 20 of 20 passed, call
  time 0.55 s in 19 runs and 0.56 s in 1 run. The diagnosis measured 0.54 s to 0.55 s before the change. The whole
  `test_certify_review.py`: 20 passed. `skellycam/tests/certify -m "not pace and not capture_local"`: 201 passed,
  1 xfailed.

## Alternatives rejected

- A wider bound or the marker `pace`: Q1175 keeps the test strict.
- A watch on `threading.Event.wait` or `threading.Timer`: they use the timed wait of item 5.
- A patch of `Thread.join` or of `time.monotonic` in the product module to log each step: it changes the product
  path under test.
- The check of `done` before the clock in the watch: a GIL hold then gives no dump (Reason 5).
