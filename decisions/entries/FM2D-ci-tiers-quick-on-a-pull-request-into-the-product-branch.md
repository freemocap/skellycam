# FM2D — CI tiers: the quick tier on a pull request into the product branch

**Status:** proposed, 2026-12-14 (agent). The user accepted the tier table below on 2026-12-14. The items below are
choices of the agent that build it.
[ADR-JV30](JV30-ci-shards-and-no-full-local-run-before-a-push.md) changes the row "Before a push", the
pace step of item 2 (it has a condition, not a shell guard) and item 4.
[ADR-CCQ2](CCQ2-the-ci-gates-list-the-good-results.md) changes the fail condition of the gates of item 6.

## Decision

The user asked on 2026-12-14: "When to run quick vs full CI tests? On PRs? To which branch(es)?" The supervisor
proposed a tier table. The words of the user: "yes, set up the CI tiers as a lane".

| When | What runs | Blocks the merge |
|---|---|---|
| Each push to each branch, also `agents/**` | `doc-checks.yml`, `secrets.yml` (no change) | yes |
| A pull request into `dom/native-jpeg` | the quick tier | yes |
| A push to `dom/native-jpeg` | the full tier (no change) | no, it only warns |
| A pull request into `development` | the full tier | yes |
| Before a push of `dom/native-jpeg` | the full local run with no marker filter (not CI) | — |
| Real cameras, other systems | only certify reports, never CI | — |

1. **No new workflow file.** `test.yml`, `player.yml` and `frontend-typecheck.yml` get `dom/native-jpeg` in their
   `pull_request` branches (`[main, development, dom/native-jpeg]`). The switch of a job or a step is
   `github.base_ref == 'dom/native-jpeg'`. `github.base_ref` is empty on a push and on a run by hand, so these
   runs keep the full tier.
2. **The quick tier.** On a pull request into `dom/native-jpeg`: the doc checks, the secret scan, ruff, the quick
   set of [`AGENTS.md` section 3](../../AGENTS.md#3-install-and-test), the type checks, the UI style check and the
   four UI suites, with no macOS job. A shell guard ends the pace step of `test.yml` with no test (the test of the
   pace marker requires `if: ${{ !cancelled() }}` on it).
3. **`test:recording-shutdown` in CI.** It ran in no workflow. Each job of `player.yml` gets a step for it.
4. **No path filter on a pull request.** These three workflows run on each such pull request, so each required
   check always reports. A push keeps its path filters. `capture.yml`, `recorder.yml` and `ring-arm64.yml` do not
   change: they run on the push to `dom/native-jpeg` that comes before the pull request into `development`.
5. **The full tier on a pull request into `development`** is what runs there now: `test.yml`, `player.yml` and
   `frontend-typecheck.yml` on their full selections and systems, the doc checks and the secret scan.
6. **One gate for each workflow with more than one job.** `test.yml` ends with the job `Tests gate` and
   `player.yml` with the job `Player gate`. A gate has `if: ${{ always() }}`, needs each other job of its workflow,
   and fails when one of them has the result `failure` or `cancelled`. When a newer push cancels a run, the gate of
   the old commit is red: expected, and it does not block the new head. Not `!cancelled()`: a run cancelled by hand
   would skip the gate, and a skipped required check passes (decision of the supervisor).
7. **The checks for a branch rule on `dom/native-jpeg`** (a setting of the fork, for the user to set): `Tests gate`,
   `Player gate`, `Frontend Typecheck`, `Decision log, links and private data` and `gitleaks`.
8. **One run for each pull request.** On a pull request, `github.ref` of the concurrency groups is
   `refs/pull/<number>/merge` [@githubActionsEvents], so each pull request has its own group.
9. **Pull requests from `agents/**`.** These branches are on the fork, so a pull request into `dom/native-jpeg` is
   a pull request in one repository: the `pull_request` event runs in the fork with the workflow files of the
   merge commit. The default `pull_request` types do not include `edited` [@githubActionsEvents]. When the base of an
   open pull request changes to `dom/native-jpeg`, the gates report only at the next push or a reopen.
10. **No nightly run.** A scheduled workflow runs only on the default branch [@githubActionsEvents], here the fork
    `development`. It can check out `ref: dom/native-jpeg`, but it is then a fork-only commit on `development`: that
    branch differs from upstream, or the commit goes into the upstream pull request. The user decides this.

## Reason

1. A skipped path-filtered workflow leaves its checks in `Pending`, and a pull request that requires them is
   blocked [@githubActionsWorkflowSyntax]. Item 4 removes the filter where a check is required.
2. A job skipped by a failed `needs` reports `Success` and does not stop a merge, also as a required
   check [@githubActionsJobConditions]. Thus a gate must run always and fail by itself (item 6).
3. The names of the matrix jobs hold the Python, Node and runner versions. A version change would make a branch
   rule wait for a check that no longer exists. A gate name stays.
4. Each push to `dom/native-jpeg` runs the full tier. A nightly run adds only a check of a changed runner image,
   less than the cost of item 10.

## Consequences

- A docs-only pull request into `dom/native-jpeg` runs the quick tier in full: five test jobs, two gates, the doc
  checks and the secret scan. The repositories are public, so the hosted runners have no cost.
- The Linux browser suite keeps one worker (Q1501, `skellycam-ui/playwright.player.config.ts`).
- A direct push of a local merge to `dom/native-jpeg` needs a bypass of the branch rule for the user.
- When these workflows reach upstream, each pull request into `main` or `development` runs the full player suite on
  Windows, Linux and macOS with no path filter. This includes docs-only pull requests and the pull requests of
  other contributors.

## Alternatives rejected

- A new workflow `quick.yml` that calls the others with `workflow_call`: more text, and the concurrency groups of
  the caller and the called workflows can cancel each other.
- A step that finds the changed paths and skips the jobs: it keeps the path saving, but it adds a diff step to
  each job and a full fetch.
