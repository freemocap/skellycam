# CCQ2 — The CI gates list the good results: a leg that no runner took fails the gate

**Status:** proposed, 2026-12-16 (lane `tests-gate-fix`, Q1659 of the user).

## Decision

The user decided on 2026-12-16 (Q1659, answer "yes"): "Fix the Tests gate so a failed macOS job fails it: run
49804371552 shows the gate passing after a macOS job failed. The fix needs a lane to find out why the fail condition
didn't match. It then fixes the gate and adds a check that fails when the gate wouldn't fail." The items below are
choices of the lane.

1. The step of `Tests gate` (`test.yml`) and of `Player gate` (`player.yml`) fails unless each job that the gate
   needs has the result `success` or `skipped`. The condition names each job:
   `needs.<job>.result != 'success' && needs.<job>.result != 'skipped'`, joined with `||`. It replaces
   `contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')` of item 6 of
   [ADR-FM2D](FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md). Thus a result that the gate does not
   know fails it. The other parts of item 6 do not change.
2. The step prints `toJSON(needs)` before `exit 1`, so the log of a red gate shows each result.
3. `skipped` stays a good result for each job, as before. Only `player-macos` has a job condition, so only it can be
   skipped. A job-level `if:` cannot read the `matrix` context [@githubActionsContexts], so it skips the whole matrix
   job, not one leg. A skipped `backend-tests` or a skipped Windows or Linux player job is thus not possible now. This
   lane does not change the rule.
4. `check_gate` of `tools/tests/test_workflows.py` evaluates the condition of the gate step. For each needed job it
   requires: all `success` passes, `skipped` passes, and `failure`, `cancelled` and the undocumented value `abandoned`
   each fail. `test_a_broken_copy_fails_its_check` has the old condition as a broken copy. The check failed on the
   old `test.yml` and `player.yml` (`('backend-tests', 'abandoned')`, `('player-windows', 'abandoned')`) and passes
   on the new ones.

## Reason

The old condition listed the bad results. Each value outside the list passed the gate. GitHub documents four values
for `needs.<job_id>.result` [@githubActionsContexts]. It does not document how the legs of a matrix job give one
result. The runs below show a result that matched neither `failure` nor `cancelled`. A list of the good results
does not depend on that undocumented value.

## Evidence

From the GitHub API (`gh api repos/domisjustanumber/skellycam/actions/runs/<id>/jobs` and the check-run
annotations), read on 2026-12-16:

| Run | Legs that are not `success` | Gate | Gate step |
|---|---|---|---|
| 49804371552 | macos-15 `certify` failure; macos-15 `capture`, `certify-focus`, `rest` cancelled, not acquired | success | skipped |
| 49789826253 | macos-15 `certify-focus` failure; three macos-15 legs cancelled, not acquired | success | skipped |
| 49759440642 | ubuntu-24.04 `certify` failure; four macos-15 legs cancelled, not acquired | success | skipped |
| 49619428204 | ubuntu-24.04 failure; macos-15 cancelled, not acquired | success | skipped |
| 49836951418, 49697967523, 49681976127, 49645631930, 49588012831 | only failure | failure | failure |
| 49585746727 | ubuntu-24.04 and windows-2025 cancelled by concurrency | failure | failure |

- Each leg marked "not acquired" has no runner, no steps, and the annotation "The job was not acquired by Runner of
  type hosted even after multiple attempts". The legs cancelled by concurrency have a runner and the annotation
  "Canceling since a higher priority waiting request for tests-refs/pull/4/merge exists".
- Thus the gate failed on each run with only `failure` or only cancel by concurrency, and passed on each run with a
  leg that no runner took. The log of the gate job holds no expression result.
- The value of `needs.backend-tests.result` in the four runs is not verified [NV]. The step of item 2 prints it at
  the next such run.

## Alternatives rejected

- Add `abandoned` to the list of bad results: the value is a guess, and the next unknown value would pass again.
- Read the conclusion of each leg from the API in the gate step: it needs the permission `actions: read`, the
  network and more code. The condition of item 1 is enough when the matrix result is `success` only when each leg
  succeeded [NV].
- Make `skipped` fail for a job with no job condition: not the same fault, and such a job is not skipped now.
