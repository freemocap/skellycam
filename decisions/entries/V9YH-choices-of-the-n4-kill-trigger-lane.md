# V9YH — Choices of the N4 kill-trigger lane: a stop during the open waits for the open of the fake, not for a timer

**Status:** absorbed into [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

1. **The trigger.** Two session-child tests stop the run while the fake camera opens:
   `test_review2_n4_a_crash_of_the_session_child_during_the_open` (`test_certify_review2.py`, a kill of the
   session child) and `test_review_2_and_5_a_cancel_during_the_open_in_a_session_child`
   (`test_certify_review.py`, a cancel). Each stop now comes when the fake source has begun its open, not 1.5 s
   (kill) or 2.0 s (cancel) after `<label>:modes:granted`. The helper `AtOpen` of `test_certify_review.py` starts
   a thread at that progress message. The thread polls the shared count `FakeLog.opens` every 10 ms. When the
   count is 1 or more, it runs the stop.
2. **The bound.** The wait stops when the run returns. The budget of the run (item 4) bounds the run, so it also
   bounds the wait. When the open does not begin before the run returns, no stop comes, and the test fails with
   "the open of the camera did not begin before the run ended: no stop came".
3. **The stop is during the open.** `AtOpen.check()` also asserts that `FakeLog.first_read_sample_ns` is still 0
   just after the stop. The fake sets that value only after its `open_delay_s` wait. Thus the stop came after the
   open began and before it ended.
4. **The budget.** The run of each of the two tests gets `budget_s=AtOpen.BUDGET_S` (120 s) in place of the
   quick budget of 30 s (`QUICK_BUDGET_S`). The tests assert nothing about the budget.
5. **No other change.** Each assertion of the two tests stays. No product file changes. The other tests with a
   fixed wait do not change (see Evidence).

## Reason

1. The camera process is a spawn child of the session child. On a loaded machine it starts more than 1.5 s
   after `modes:granted` (1.13 s and 1.16 s on an idle machine). The fixed timer then stopped the run before the
   camera process called `open`, so `opens` was 0 and each test failed at `assert ... opens.value == 1`. This is
   a fault of the tests, not of the product: the tests did not make the case that they name.
2. The shared count already exists in the fake, and the main process can read it. No hook in the fake and no
   product seam is necessary.
3. The quick budget starts at the call. On a loaded machine the session child can take 24 s or more to reach the
   camera. The budget then ends the run before the open begins (`opens` `not-run` `over-budget`), and the case of
   the test does not occur. A longer budget removes this second race. It does not change an assertion.

## Evidence

Windows 11, Python 3.13.18, pytest of `uv.lock`, 2026-12-04. The CPU-load script (busy processes, 1 or 2 for each
of 28 logical cores), the probes and the run scripts are local; they are not committed.

- Probe, idle: the fake open began 1.16 s and 1.13 s after `modes:granted`. Load factor 2: the session child
  reached the camera only 24 s after the call, or not in 30 s; the run ended `over-budget` with `opens` 0.
- Old tests, load factor 1: N4 failed 6 of 6 and review 2/5 failed 5 of 5, each with `assert 0 == 1` on
  `opens`. N4 at load factor 2: 6 of 6 failed the same way.
- New tests, load factor 1: N4 passed 20 of 20, review 2/5 passed 20 of 20. Idle: 10 of 10 each.
- Load factor 2 is beyond what the tests can do: the camera process started more than 60 s after
  `modes:granted` in 3 of 12 runs, and a run took up to 319 s. The tests fail there with the message of item 2.
- Mutations of `skellycam/core/certify/run.py` in a scratch copy, idle: `_phase_g` with no "not judged" branch
  (a camera in the middle of its open is opened again or gets no cleanup row): both tests fail. `_blame` makes a
  crashed row `fail`: N4 fails. Two mutations survive, and they also survive the old test: `judged` read after
  `_blame` (the N2 rule `judged - running` covers the same camera), and a crash that does not stop the record
  write (`writes_row` writes no row when no `opens` was judged).
- Other tests with a fixed wait, old text, load factor 1: N2 5 of 5, N3 5 of 5, T-CERT-93 B1 3 of 3 and
  T-CERT-133 3 of 3 passed. They do not change.

## Alternatives rejected

- A longer timer. A longer delay only moves the limit, and the open of the fake puts an upper limit on the delay.
- A longer `open_delay_s`. It makes each run of the test longer and keeps the race.
- A hook in `FakeSource.open` that sets a `multiprocessing.Event`. It does the same as the poll of the existing
  count, with more code in the fake.
