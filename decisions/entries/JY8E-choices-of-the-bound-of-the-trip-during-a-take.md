# JY8E — Choices of the bound of the trip during a take

**Status:** absorbed into
[`specs/unix-capture.md#65-shared-and-windows-tests-step-7s`](../../specs/unix-capture.md#65-shared-and-windows-tests-step-7s),
[`specs/recorder.md#43-camera-level-camera-process`](../../specs/recorder.md#43-camera-level-camera-process),
[`specs/recorder.md#81-order-of-the-steps`](../../specs/recorder.md#81-order-of-the-steps), 2026-12-01 (commit to dom/absorb-3; was
accepted, 2026-12-01 (user, Q1009 of [ADR-C8DD](C8DD-decisions-of-the-user-on-the-test-layout-moves.md); commit to dom/test-layout-moves; was
proposed, 2026-11-30 (agent of the F1 bound lane, for Q1002 of
[ADR-QM1F](QM1F-decision-of-the-user-on-the-bound-of-the-trip-during-a-take.md)))).

## Decision

1. **Three bounds, not one.** `test_f1_a_trip_during_a_take` (T-UNX-110 of
   [`unix-capture.md`](../../specs/unix-capture.md#65-shared-and-windows-tests-step-7s)) checks three parts, each less
   than 1 s plus the margin: the stop start to the return of the dead join; the stop start to the result of the live
   camera, minus its `end_ms` (Q1002 removes only the drain of the writer, so a wait before the drain still fails);
   the later of that result and the dead join to the return of the stop (`Take.finish`). The 1 s is
   `GIVE_UP_AFTER_EXIT_S`, written in the test as a number: a change of the constant fails the test only when the
   grace becomes longer than the bound (a grace of 2.0 s passes).
2. **The margin is 1.5 s**, so each bound is 2.5 s.
3. **A read-only value `end_ms`** in `CameraTakeResult` and in the log line of `end`: the time of `end`, the put of
   the frame count and the drain of the queue ([`recorder.md`](../../specs/recorder.md) 4.3). It changes no
   behaviour. The failure message of the test gives it with the queue high-water of the live writer.
4. **A second case of the same test, "slow writer".** An `on_read` hook in each camera process makes the writer
   thread wait 0.1 s before each item of its queue. The drain of the live writer then takes seconds, and the three
   bounds still hold. The case asserts that the result of the live camera came more than 2 s after the stop start,
   so that it proves a slow drain.
5. **Recorder.md 8.1 step 4 states the grace** of a dead camera (about 1 s, from the first check that finds the
   process ended; 1.0 s to 1.1 s with the check each 0.1 s) and that it runs while the stop waits for a live camera,
   not after it. This is the code as it is.
6. **The new test ID T-UNX-110** in section 6.5 of `unix-capture.md`: no spec row named this test before. The row
   states the three bounds and the two cases.

## Reason

1. One bound from the stop start would include the drain of the live writer again. The first bound has no disk
   work in it. The second keeps under test every wait before the result of the live camera that is not its drain,
   and puts `end_ms` under test. The third counts from the later of the result and the dead join, so it does not
   count the grace a second time when the result comes early: it covers `Take.finish`, which completes the files
   of the dead camera (7.4).
2. Local runs of the triage (64 runs, 2026-11-27): the stop start to the dead join, 1.009 s to 1.275 s (the largest
   under 2 cores and 2 busy processes); the live result to the stop return, 0.878 s to 1.044 s. On the windows-2025
   runner of CI run 46036443247 the stop returned about 1.5 s after the live writer's `end` log line (from the log
   times; it holds `Take.finish` on that disk). 1.5 s keeps about 1 s over that and over the local largest. A
   smaller margin would fail on a slow runner disk again; a larger one catches no more faults: each mutation
   below costs 9 s or more.
3. The user asked for the drain time in the failure message. The main process cannot see the time of `end` without
   it; the arrival time of the result holds also the last frames and the message.
4. The user's question names the drain time. The slow case shows that the new bounds do not depend on it, and it
   catches a grace that starts only after the live camera, which the normal case cannot see.

## Evidence

Mutations of the stop path (camera_group.py, camera_writer.py), each with both cases of the test, on the Windows
development machine (2026-11-30), after the review fixes and the merge of `dom/integration` 4d2a741d5. Each
mutation was undone after its run. The three parts are: the dead join after the stop start; the live result after
the stop start (with `end_ms`); the return after the later of the two.

| Mutation | Normal writer | Slow writer |
|---|---|---|
| 1.5 s more before `Take.finish` | passes: return 1.55 s after the later | passes: 1.57 s |
| a wait of 10 s at the start of `end`, adding to `alive_count` each 0.5 s | fails: result 10.14 s, `end_ms` 18 | fails: result 10.07 s, `end_ms` 9 |
| a wait of 10 s at the start of `end` with no count | fails: the watch ends the live camera too, no result | fails: the same |
| `end_ms` not set (0) | passes: result 0.08 s | fails: result 3.91 s, `end_ms` 0 |
| `GIVE_UP_AFTER_EXIT_S` 12 s | fails: dead join 12.06 s | fails: dead join 12.08 s |
| the dead join waits its full `BOUNDED_JOIN_S` (10 s) | fails: return 10.03 s after the later | fails: 7.24 s |
| the ended process waited for as a live writer (no exit-code case) | fails: dead join 15.02 s, `disk stall` | fails: 15.02 s |
| the grace starts only when no other camera waits | passes: dead join 1.11 s (the live result at 0.10 s) | fails: dead join 4.83 s |

With no mutation: both cases pass (normal writer, `end` 7 ms to 11 ms, high-water 1; slow writer, `end` 3.67 s to
3.91 s, high-water 36 to 39), and the whole file `test_stall_watch.py` passed 10 of 10 runs after the fixes and 20 of
20 before them (23 tests each, `pace` and `capture_local` left out). The first spy of the result read `finished`
after `_take_finished` and lost the result once in 6 runs (the wait of the stop took it out first); the test now
records each append to `finished`.

## Consequences

- Known limit: the premise check of the slow case (the result more than 2 s after the stop start) holds only while
  the fake camera gives about 25 frames a second or more, so that the writer gets a backlog. The slow case adds
  about 14 s to each CI job that runs `capture_timing` tests.

## Alternatives rejected

- Mark the test `pace` or raise the 10 s bound: Q912 forbids it, and Q1002 asks for a bound of the dead camera.
- Measure `end` in the test from log lines: the main process gets them late through the log queue.
