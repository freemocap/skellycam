# 7GC1 — Choices of fix lane 6: the gate on the test clock and the end check of T-CAP-05

**Status:** absorbed into [`specs/windows-capture.md#161-kinds`](../../specs/windows-capture.md#161-kinds), [`skellycam/tests/capture/fake_source.py`](../../skellycam/tests/capture/fake_source.py), [`skellycam/tests/capture/capture_session.py`](../../skellycam/tests/capture/capture_session.py), [`skellycam/tests/capture/test_helpers.py`](../../skellycam/tests/capture/test_helpers.py), [`skellycam/tests/capture/test_stall_watch.py`](../../skellycam/tests/capture/test_stall_watch.py), [`skellycam/tests/capture/test_shared_loop.py`](../../skellycam/tests/capture/test_shared_loop.py), [`skellycam/tests/capture/test_states.py`](../../skellycam/tests/capture/test_states.py), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

1. **The gate on the test clock** (Q692). `VirtualClock.gate(blocked, shut)` of
   `skellycam/tests/capture/fake_source.py`: `shut` is a callable that is true while the gate of the loop stays
   shut. A participant in "gate" holds the time as in "run" while `shut()` is false, until its next probe. A `shut`
   that raises counts as an open gate. A gate with no `shut` counts as shut, as before. Each probe with a shut gate
   keeps its `shut` and tries to move the time, not only the first probe.
   `capture_session.install_gate_probe` gives `shut` as the product probe `should_grab_by_id` again, with no clock
   call. `shut` runs under the lock of the clock, so it must not block, take a lock or call the clock. That probe
   only reads the shared status values of the group, and they have no lock (`lock=False`). The forced steps (`fallback_s` 50 ms, step
   10 ms) do not change, so a loop that does not come back does not stop the clock. Two self-tests in
   `test_helpers.py`. The 15 s ready limit of the product and the checks of T-CAP-86 do not change, and T-CAP-86
   stays blocking.
2. **The end check of T-CAP-05** (Q696). The last frame of a ring is the JPEG ring write of that camera with the
   largest `arrival_ns` (the spy of `FrameRingWriter.write` in `Spies`). The check: the largest ring frame count
   minus the smallest is 1 or less, and the largest last-frame `arrival_ns` minus the smallest is less than
   1,000,000 ns. The check of the last frames that the fakes deliver (`FakeLog.frames`) stays before it, as a check
   of the script. The check of at least 600 ring frames, the replaced-count check and the check of 200 or more
   replaced frames of the fast camera do not change.
3. **The stall test with PROCESS workers** (Q721 of
   [ADR-2AQT](2AQT-decision-of-the-user-on-the-gap-of-the-stall-test-with-process-workers.md)). The `pace` test
   `test_the_loop_passes_have_no_pause_above_1_s_under_load` takes the parameter `workers` ("thread", "process"). It
   uses the same run as the blocking test (`one_run`) and the same bound for each kind: `bound(1 / 30, 1.0)`. The
   blocking test keeps the same three checks for each kind. The test names do not change.
4. **The slow period of T-REQ-17.** `FakeSource.slow_period(rate, seconds, at_next_set=False)`: with
   `at_next_set=True`, the period is armed, and the next live set of `set_controls` starts it (from the next
   frame). T-REQ-17 arms its slow period of 5 fps for 60 s so, for the search that must time out. A self-test of
   the fake in `test_helpers.py`. T-CAP-113 has a similar race, but its slow camera gets no live set: no change
   there (evidence item 8).
5. **The slow period of T-CAP-113** (Q729 of the user: fix T-CAP-113). The test wraps `set_controls` of the fake
   of the first camera (`monkeypatch` of the instance). At the first set with `exposure`, the wrapper starts the
   slow period of the second camera, 1.6 fps for 12 s. The test waits for the end (`ready` or `too_slow`) of the
   first check that starts after that set, not for the first `checking` of the run. It then asserts that the
   slow period did not end before the end of the check. No change of the fake.

## Reason

1. Item 1: a shut gate is a real wait for another loop, but an open gate is not. The clock of the failed runs
   moved more than 99 % of the virtual time of the collection while a loop in "gate" could pass (evidence item 6).
2. Item 2: Q696 asks for the last frames of all cameras. The rings hold the frames that the product took, so their
   last frames show that the gate ended on one round. The last frames of the fakes show only the script.
3. Item 4: only the camera loop is on the virtual clock, so the time runs on while a request goes through HTTP.
   A slow period that starts before the request can end before the search, and then the search ends `done`. The
   spec row of T-REQ-17 says that each value of the search is slow.
4. Item 5: `at_next_set` of item 4 does not fit, because the live set goes to the other camera. The wait for the
   first `checking` of the run took the check of the start-up, so the test could read the `ready` state from
   before the new check (evidence item 9).

## Evidence

Items 6 and later of [evidence/B7YV-fix-lane-6-evidence.md](../evidence/B7YV-fix-lane-6-evidence.md).

## Alternatives rejected

1. Item 1: each loop in "gate" holds the time. Two loops at a shut gate then wait for each other, and only the
   forced steps move the time.
2. Item 1: a patch of the 1 ms sleep of the loop, or a hook on the frame count of the status: each changes a
   product module or object. The gate opens by a frame count of another loop, not by a time.
3. Item 1: a longer ready limit, or fewer relay messages in T-CAP-86: Q692 keeps the limit and the checks.
4. Item 2: the last frames of the fakes in place of the last ring frames: they do not change when the gate takes
   a wrong last frame.
