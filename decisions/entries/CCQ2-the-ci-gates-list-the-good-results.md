# CCQ2 — The CI gates list the good results: a leg that no runner took fails the gate

**Status:** proposed, 2026-12-16 (lane `tests-gate-fix`, Q1659 of the user).

## Decision

The user decided on 2026-12-16 (Q1659, answer "yes"): "Fix the Tests gate so a failed macOS job fails it: run
49804371552 shows the gate passing after a macOS job failed. The fix needs a lane to find out why the fail condition
didn't match. It then fixes the gate and adds a check that fails when the gate wouldn't fail." The items below are
choices of the lane and of its review round.

1. `Tests gate` (`test.yml`) and `Player gate` (`player.yml`) have two steps. They replace the one step with
   `contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')` of item 6 of
   [ADR-FM2D](FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md). The other parts of item 6 do not
   change.
2. **The leg check (step 1).** It has no condition, so it runs in each gate run. It prints `toJSON(needs)`. It reads
   the conclusion of each job of
   `repos/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID/attempts/$GITHUB_RUN_ATTEMPT/jobs` with `gh api`, except the
   gate by its name, and prints them. It fails when a conclusion is not `success` or `skipped`, and when `gh api`
   fails. The attempt path judges a re-run attempt on its own jobs. The token comes from `GH_TOKEN:
   ${{ github.token }}`. Only the gate job has `permissions: actions: read`.
3. **The `needs` condition (step 2).** It runs `exit 1` unless each needed job has the result `success`, or `skipped`
   for a job with a job condition. Only `player-macos` has one. A job-level `if:` cannot read the `matrix` context
   [@githubActionsContexts], so it skips the whole matrix job, not one leg. Step 1 accepts `skipped` for each job;
   step 2 fails on a skipped job that has no job condition.
4. `check_gate` of `tools/tests/test_workflows.py` checks each gate. Step 1 has no `if:`, has the two env lines and
   runs the leg check text. The gate has `permissions: actions: read`. The check evaluates the condition of step 2
   with GitHub precedence: `!` binds tighter than `==`. For each needed job: all `success` passes; `skipped` passes
   only for a job with a job condition; `failure`, `cancelled` and the undocumented value `abandoned` each fail.
   `test_a_broken_copy_fails_its_check` holds a broken copy for each part, also the old condition and
   `!needs.backend-tests.result == 'success'`.

## Reason

The old condition listed the bad results. Each value outside the list passed the gate. GitHub documents four values
for `needs.<job_id>.result` [@githubActionsContexts]. It does not document how the legs of a matrix job give one
result. The runs below show a result that matched neither `failure` nor `cancelled`. A list of the good results
does not depend on that value. The leg check does not depend on the combined result at all, so it also catches a
not-acquired leg if GitHub combines it into `success` or `skipped`.

## Evidence

From the GitHub API (`gh api repos/domisjustanumber/skellycam/actions/runs/<id>/attempts/<n>/jobs` and the
check-run annotations), read on 2026-12-16:

| Run (attempt) | Legs that are not `success` | Gate | Gate step |
|---|---|---|---|
| 49804371552 (1) | macos-15 `certify` failure; macos-15 `capture`, `certify-focus`, `rest` cancelled, not acquired | success | skipped |
| 49789826253 (1) | macos-15 `certify-focus` failure; three macos-15 legs cancelled, not acquired | success | skipped |
| 49759440642 (1) | windows-2025 `rest` and ubuntu-24.04 `certify` failure; four macos-15 legs not acquired | success | skipped |
| 49759440642 (2) | ubuntu-24.04 `certify` failure; four macos-15 legs not acquired | success | skipped |
| 49619428204 (1) | ubuntu-24.04 failure; macos-15 cancelled, not acquired | success | skipped |
| 49844431638 (1) | windows-2025 `rest` failure; four macos-15 legs not acquired | success | skipped |
| 49836951418, 49697967523, 49681976127, 49645631930, 49588012831 | only failure | failure | failure |
| 49585746727 | ubuntu-24.04 and windows-2025 cancelled by concurrency | failure | failure |

- Each leg marked "not acquired" has the conclusion `cancelled`, no runner, no steps, and the annotation "The job was
  not acquired by Runner of type hosted even after multiple attempts". The legs cancelled by concurrency have a
  runner and the annotation "Canceling since a higher priority waiting request for tests-refs/pull/4/merge exists".
- Thus the gate failed on each run with only `failure` or only cancel by concurrency, and passed on each run with a
  leg that no runner took. The log of the gate job holds no expression result.
- The script of step 1, run locally on 2026-12-16 with the `gh` of the development machine, exits 1 on 49804371552
  (1), 49759440642 (2) and 49836951418 (1), and 0 on the green run 49814874511 (1).
- [NV] The value of `needs.backend-tests.result` in the five runs. Step 1 prints it in each gate run from now on.
- [NV] The leg check on GitHub: the `actions: read` token, `gh` on the runner and the exclusion of the running gate
  by its name. Proof needs the first push.

## Alternatives rejected

- Add `abandoned` to the list of bad results: the value is a guess, and the next unknown value would pass again.
- Only the `needs` condition, with no leg check: it cannot catch a not-acquired leg that GitHub combines into
  `success` or `skipped`.
- Accept `skipped` for each job in step 2: if the combined value of a not-acquired leg is `skipped`, the gate passes.
- Print `toJSON(needs)` only in a failing step: the five runs above then show nothing, because the step did not run.
