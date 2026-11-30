# QM1F — Decision of the user on the bound of the trip during a take, Q1002

**Status:** absorbed into
[`specs/unix-capture.md#65-shared-and-windows-tests-step-7s`](../../specs/unix-capture.md#65-shared-and-windows-tests-step-7s),
2026-11-30 (commit to dom/f1-bound; was accepted, 2026-11-30 (user, Q1002)).

## Decision

The user answered "Agree to Q995-Q1003". Q1002 as put to him: "Change `test_f1_a_trip_during_a_take` so its 10 s
bound measures only what the test is for (a dead camera does not hold up the stop), not the healthy writer's drain
time, and put the writer's backlog and drain time in the failure message."

This is the answer of Q912 for this one test only. No other test and no other bound changes.

## Reason

The words of the user, above. CI run 46036443247 (windows-2025, commit dd3c640df) failed this test with a stop of
10.09 s. The time went to the drain of the healthy camera's writer (queue high-water 76 of 90 items, about 8.6 s),
not to the dead camera. The product waits for a writer that makes progress (recorder.md 5.3 item 4, D1 of
[ADR-C6DE](C6DE-stall-as-no-progress-limits-and-no-fat-disk.md)), so the old bound depended on the disk of the runner.

## Evidence

The triage of 2026-11-27: 64 local runs (32 unloaded, 32 on 2 cores with 2 busy processes) all stopped in 1.045 s
to 1.236 s; the healthy writer's queue high-water was at most 4. The choices of the build are in
[ADR-JY8E](JY8E-choices-of-the-bound-of-the-trip-during-a-take.md).
