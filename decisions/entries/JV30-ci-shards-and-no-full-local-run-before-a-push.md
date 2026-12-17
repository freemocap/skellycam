# JV30 — CI shards, and no full local run before a push

**Status:** proposed, 2026-12-15 (agent). The user accepted the three changes below on 2026-12-15. The items under
"Choices of the lane" are choices of the agent.
[ADR-P26C](P26C-the-tests-before-a-push-and-the-watch-of-the-push-ci.md) changes the row "Before a push" (no run on
the merged head) and the words "Nobody waits for it" of the row "After a push".

## Decision

### The answer of the user

The agent proposed three changes: (1) replace the rule "full local run before each push" with a table of what runs
where; (2) split the CI workflow Tests by folder, and drop the duplicate Capture and Recorder jobs, but keep the
conformance test and the no-skip check of Recorder; (3) take the speed tests out of push runs. The answer, word for
word: "yes, make all three changes on a new local branch".

| When | Where | What |
|---|---|---|
| Before a push | Local | The commands of `tools/select_tests.py` for the merged head |
| After a push | CI | The full set, in shards. Nobody waits for it. A red run is fixed before the next push |
| Before a pull request into upstream or a release | Local | The local set: `pace` (strict), `capture_local`, `sample_data`, and the camera tests |
| Before a pull request into upstream or a release | CI | `test.yml` by hand: adds macOS and the `pace` tests |

This changes rule 2 of ADR-J83M and rules 1 and 2 of ADR-5Q8B, which the skill `supervise-lanes` states. It also
changes two parts of [ADR-FM2D](FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md): the row "Before a
push", and item 4 for `capture.yml` and `recorder.yml`. No test is dropped, and no bound changes (Q912).

### Choices of the lane

1. **Shards.** `certify-focus` (the two files of the focus step), `certify`, `capture` (with `preview`) and `rest`.
   `rest` is `skellycam/tests/` with an `--ignore` for each folder of the others, so a new folder always runs.
   `check_shards` of `tools/tests/test_workflows.py` fails when a test file is in no shard or in two.
2. **The quick tier** has no shards: one job for each system, as before.
3. **`capture.yml` and `recorder.yml`** keep only their macOS job and run only by hand. The shard `rest` of
   `test.yml` gets the skellyspecs checkout of T-REC-37 and the temp folder on the D: drive. `test.yml` sets
   `SKELLYCAM_NO_SKIP`. `test_t_rec_37_workflow_pin` checks the pin of both workflows.
4. **The pace steps** run on no push. `test.yml` runs its pace step on a pull request into `main` or `development`
   and by hand. `ring-arm64.yml` runs its pace step by hand only.
5. **The base of the selector** before a push is `origin/dom/native-jpeg`. The default base is the integration
   branch, and a merged head has no difference from it.

## Reason

The local full run and the CI run followed each other, and each stage of the work waited for both. An `alone` test
needs a machine with no other test. One development machine can run only one at a time, but each CI job has its own
machine.

## Consequences

- A fault that only a slow or timed test finds can be on `dom/native-jpeg`, which FreeMoCap imports, until CI ends.
- A push that changes only `specs/` ran Capture or Recorder before. Now it runs only the doc checks. The docs row of
  "When to run" runs the product tests that read `specs/`.
- A pull request into `development` starts four macOS jobs, not one. Few of these runners exist (ADR-N14T).
- The skill `lanes-and-worktrees` is kit text and still says "run the full test set once" before a push. `AGENTS.md`
  states what that set is here. A request to the kit can follow.

## Evidence

Run 49664427044 of `test.yml` at `fda8bf4c4`, a push, 34 min in total. Per-test times are the differences of the log
time stamps.

| Job | Phase 1 | Phase 2 | Pace step | Phase 2 in `certify` / `capture` / `take_recorder` / `preview` |
|---|---|---|---|---|
| Windows | 512 s | 1212 s | 310 s | 617 / 344 / 180 / 43 s |
| Linux | 449 s | 1090 s | 239 s | 597 / 293 / 128 / 43 s |

- The two files of `certify-focus` take 468 s (Windows) and 464 s (Linux) of phase 2.
- `--collect-only` with the filter of the full tier at `f638766d7` on Windows: 2645 tests, and 49 + 657 + 1139 + 800
  in the four shards. The union is the same set, with no test in two shards.
- In 24 finished runs of `test.yml`, the log gives the name of the pace step for 8 Windows and 8 Linux steps. All 8
  Windows steps failed, with margin 3. All 8 Linux steps passed.
- The first sharded run took 667 s in total, against 34 min before ([ADR-9NRJ](9NRJ-time-limits-of-the-quick-tests-and-the-ci-jobs.md)).

## Alternatives rejected

- A selection by an import graph or by coverage: many tests start camera processes and servers, and such a tool does
  not see what a child process imports. The quick set takes about 4 min.
- Delete the `alone` tests from CI: they check hangs, time-outs and cancels. On Linux they showed a real fault of
  certify (ADR-X9DC).
