# TG83 — Decision of the user on the writer p99 of T-RING-36 (Q960)

**Status:** absorbed into
[`specs/windows-capture.md#161-kinds`](../../specs/windows-capture.md#161-kinds),
[`skellycam/tests/test_pace_marker.py`](../../skellycam/tests/test_pace_marker.py),
2026-12-02 (commit to dom/flaky-tests; was accepted, 2026-11-27 (user, Q960; relayed by the supervisor)).

## Decision

The words of the user: "Otherwise agree Q956-963". This accepts the recommendation of Q960: the writer p99 check
(10 %) of T-RING-36 moves to `pace`, and the failure rate is measured first.

1. The reader-kill case of T-RING-36 splits as T-RING-12 did (Q619,
   [ADR-F4N7](F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md)).
2. The blocking test `test_t_ring_36_reader_killed` keeps the checks of the other reader: no wrong frame, no error,
   frames after the kill.
3. The `pace` test `test_t_ring_36_the_writer_timing_is_unchanged_after_a_reader_kill` keeps the bound: the writer
   p99 after the kill is at most 1 + 0.10 × `margin()` times the p99 before.

## Reason

1. The 10 % bound compares two p99 values of real time. It failed on a loaded machine and once on the Windows CI
   runner (commit 85a2c3a08), with no change of the ring code
   ([ADR-ER2R](ER2R-choices-of-the-ring-head-store-lane.md), Evidence).
2. "A red workflow should mean a real fault" (Q619).

## Evidence

The failure rate before the split is in [ADR-2S74](2S74-choices-of-the-flaky-tests-lane.md), Evidence.
