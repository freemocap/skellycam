# BN2Q — Faster take recorder tests with the same checks

**Status:** absorbed into [`specs/recorder.md#121-kinds-markers-workflow-and-parity`](../../specs/recorder.md#121-kinds-markers-workflow-and-parity), [`specs/recorder.md#152-open-points`](../../specs/recorder.md#152-open-points), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

This entry applies [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md) and the fake settings of
[ADR-HS5Q](HS5Q-speed-settings-of-the-fake-hang-s-and-warm-up-frames.md) to the take recorder tests. Each change
keeps each check at the same strength or makes it stronger, or is an approved item of ADR-J0T5. Only test files
change.

1. The heartbeat stall (`stalling_heartbeat` in `test_connection.py`). The lost-heartbeat test and the
   stale-request test use one helper. When it is armed, the heartbeat writer moves its own last beat 8 s back, then
   sleeps 4 s, then waits its 1 s as before. The age of the beat goes from 8 s to 13 s, and then the beat comes
   back. The stale part (10 s to 13 s) is the same as that of the real 12 s stall before. Only the first 8 s, in
   which no camera may react, do not pass in real time. Each assert stays. The check `heartbeat_age(app) > 10.0`
   still fails for a timeout below 10 s, because the age starts at 8 s. No test patches
   `HEARTBEAT_TIMEOUT_SECONDS`: it stays 10 s, as the user decided in
   [ADR-J0T5, part Q1282](J0T5-decisions-of-the-user-on-the-test-speed-review.md). The tests only make the last
   beat older.
2. The dead server (`test_the_cameras_end_their_take_10_s_after_the_server_died`). The test stops the writer, joins
   its thread, asserts that the thread ended, and sets the last beat to 8 s ago. `took` is the age of the last
   beat when the cameras have ended. The bound is `9.9 <= took <= 14.0`. Before, `took` counted from the stop, and
   the last beat was 0 s to 1 s before the stop, so the age at the end was 9.0 s to 15.0 s. The new bound is
   stronger on the two sides. The time for the end after the timeout is 4.0 s, as in the worst case before.
3. `warm_up_frames=20` (approved "20-frame warm-up") in the tests of `test_connection.py` that start cameras in
   real time: T-REC-44 and 11 more (the shutdown endpoint only with PROCESS workers). Each script is a plain
   `FakeScript()` or an MJPG mode. None is on the list beside `FakeSourceFactory.warm_up_frames`. The test of a
   camera that loses the heartbeat at its start (0.05 s, it fails at the first read) and the THREAD tests on the
   virtual clock do not change.
4. T-REC-44 uses `FakeScript(hang_s=0.5)` (approved "Shorter fake hangs"). The product path is the same: the
   control thread gets `CaptureFailure(hung=True)`, then `hard_end`. Each assert stays.
5. The two slow-stop tests check one take of each `(fps, delay)` through `one_run`
   ([ADR-B7YV](B7YV-choices-of-fix-lane-6.md)). Each test keeps its ID, its markers and its assert. A CI step
   with `-m "not pace"` or `-m pace` makes its own take.
6. `jpeg_tools.pattern` keeps the gradient of each size as a read-only uint8 array (`_gradient`) and adds the index
   term with uint8 addition, which is `(a + b) % 256`. `synthetic_jpeg` has `functools.lru_cache(maxsize=256)`. The
   bytes do not change. The repeat check of `test_helpers.py` compares the cached bytes with bytes made again
   (`__wrapped__`). A new test, `test_pattern_equals_its_first_formula`, compares `pattern` with its first formula.
7. `_wait_for_rows` in `test_take_end_cancel.py` replaces the fixed wait of 1.5 s after the record start, in
   `test_take_end_cancel.py` and in `_run` of `test_second_ctrl_c.py`. It waits until exactly 2 timing sidecars
   in the take have 10 rows or more each. Before, no check showed that the take recorded before the stop.
8. `test_second_ctrl_c.py` has `pytestmark = pytest.mark.recorder_slow` (approved "recorder_slow markers"). Each of
   its tests makes a full run of the server, longer than 10 s, also a `pace` half that runs alone. Only the quick
   set of [`AGENTS.md`](../../AGENTS.md#when-to-run) leaves out `recorder_slow`. The CI workflows `recorder.yml`
   and `test.yml` and the full run before a push still run these tests.

## Reason

- Rule Q912 allows only changes that keep each check, and the approved items of ADR-J0T5. The set-back of the beat
  keeps the part of the stall that the cameras can see. The 8 s value (not 10 s) keeps the stale-request check able
  to catch a short timeout.
- The fixed wait of 1.5 s proved nothing. A poll proves that the take records, and it ends sooner.
- The 10 tests of `test_second_ctrl_c.py` took 134 s, more than 10 s each, with no `recorder_slow` marker.

## Evidence

- Byte equality of `pattern` (a scratch script, local, numpy and opencv-contrib-python of `uv.lock` at 1b52275b8):
  4896 arrays equal the first formula (8 sizes, from 1x1 to 1920x1080; indices 0 to 299 and 511 to 123457; 1 and 3
  channels), and 120 JPEGs of `synthetic_jpeg` are byte-equal (6 layouts, 4 sizes). Time of one 640x480 frame:
  13.2 ms before, 2.0 ms after.
- Code facts at 1b52275b8: one thread writes the heartbeat (`worker_registry.py`); the CSV opens with
  `buffering=0` (`camera_writer.py`); `child_writer.py` makes its frame pool before its timed loop.

## Alternatives rejected

- A set-back of 10 s: the stale-request check `heartbeat_age(app) > 10.0` could then not catch a timeout below
  10 s (the design review).
- Shorter fixed waits (the slow-stop take, the shutdown sleeps, the T-REC-44 sleeps): no poll keeps their checks.

## Questions for the user

1. Shorter fixed waits (the slow-stop take 1.0 s to 0.5 s, the shutdown sleeps to 0.3 s, the T-REC-44 sleeps):
   about 10 s more. They are not built.
2. `recorder_slow` on `test_take_end_cancel.py::test_a_signal_during_a_slow_take_stop_ends_with_the_take_finished`
   (21 s) and on T-REC-31 (12 s). The approved item names only `test_second_ctrl_c.py`.
3. No test shows that the control thread ends a hung camera process itself. Without its `hard_end` call, T-REC-44
   still passes (before and after this entry): the next pass of the loop ends the process. A fake hang that also
   blocks the reads would cover it.
