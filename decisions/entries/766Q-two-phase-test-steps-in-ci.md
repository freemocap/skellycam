# 766Q — Two-phase test steps in CI (Q1606)

**Status:** absorbed into [`AGENTS.md#when-to-run`](../../AGENTS.md#when-to-run), [`skellycam/tests/test_pace_marker.py`](../../skellycam/tests/test_pace_marker.py), [`tools/tests/test_workflows.py`](../../tools/tests/test_workflows.py), [`specs/windows-capture.md#232-not-verified`](../../specs/windows-capture.md#232-not-verified), 2026-12-16 (commit to dom/absorb-entries-2; was accepted, 2026-12-15 (user, Q1636; commit to dom/accept-entries; was proposed, 2026-12-15 (agent)). The
user answered Q1606 "yes" on 2026-12-15, and Q1613 "yes" on 2026-12-15 (item 4). The user accepted the "Choices of
the lane" and the rule of the Consequences by Q1636, word for word: "Q1606 and Q1613 are yours. The lane chose items
1, 2, 3, 5 and 6 (CI step form, phase 2 after a phase-1 failure, the steps that stay, exit code 5 for an empty phase
2, the check) and the rule that a test that fails only in phase 1 gets `alone`. Yes: accept these choices and mark
766Q accepted." The user answered "Q1628 to Q1636 yes" on 2026-12-15. The trial CI run of 2026-12-15 is in the Evidence section. The macOS jobs did not run in
it. [ADR-JV30](JV30-ci-shards-and-no-full-local-run-before-a-push.md) splits the steps of `test.yml` into shards and
changes the condition of the pace steps (item 3).)

## Decision

### The answer of the user

Q1606, word for word: "The CI workflow still runs everything one test after another. The change splits each CI test
step into the two phases. It also updates the test that checks the CI file, and it starts with one trial CI run to
confirm how many workers the runners can take. AGENTS.md puts CI changes in their own PR." The answer: "yes".

### Choices of the lane

1. **Form.** A blocking pytest step with the marker filter `F` becomes two steps with the same paths, flags and
   env. Phase 1 runs `F and not X1 and not X2 ...` with `-n 4 --dist loadgroup`. Phase 2 runs `F and (X1 or X2 ...)`
   in one process. `X` are the phase-2 markers of
   [ADR-QEB4](QEB4-two-phase-test-runs-with-pytest-xdist.md) that `F` does not leave out. Thus the union of the two
   phases is the old set, and no test is in both phases.
2. **Phase 2 runs also when phase 1 fails.** Phase 2 has `if: ${{ !cancelled() }}`, the house form of the pace
   steps. In `test.yml` it adds the tier condition of its phase 1. No phase has `continue-on-error`, so the job
   fails when either phase fails.
3. **Steps that stay.** The pace steps (Q619) and the real-time gap steps of the macOS jobs (`capture_timing`)
   select only tests with a phase-2 marker and run in one process. They do not change. The pace step stays the
   non-blocking last part of phase 2.
4. **Workers (Q1613).** Phase 1 has `-n 4` on the Linux and Windows runners, the value of `AGENTS.md`, and
   `-n auto` on the `macos-15` runners. A standard runner of a public repository has 4 CPUs for `ubuntu-24.04`,
   `windows-2025` and `ubuntu-24.04-arm`, and 3 CPUs (M1) for `macos-15` [@githubHostedRunners]. Thus `-n auto`
   gives 3 workers on macOS. The matrix job of `test.yml` picks the value with
   `${{ matrix.os == 'macos-15' && 'auto' || '4' }}`. A private repository gets 2 CPUs on the Linux and Windows
   runners [@githubHostedRunners]. The two-phase steps on macOS are not verified [NV] until a macOS run passes.
   The words of Q1613: "use `-n auto` on the macos-15 runners only (3 workers there), keep `-n 4` on Linux and
   Windows; mark macOS not verified until a macOS run succeeds". The answer: "yes".
5. **An empty phase 2.** No portable ring test has a phase-2 marker today. Thus phase 2 of the ring steps
   (`capture.yml` macOS and `ring-arm64.yml`) selects no test, and pytest ends with exit code 5. The step stays, so
   that a later such test runs, and it passes on exit code 5 (`|| [ $? -eq 5 ]`, with `shell: bash`; both runners
   are Linux or macOS).
6. **Check.** `test_each_workflow_runs_its_blocking_tests_in_two_phases` of `skellycam/tests/test_pace_marker.py`
   checks items 1 to 5 on each workflow, for each set of the markers of `pyproject.toml`. No blocking step may
   have a `||` after pytest, except `|| [ $? -eq 5 ]` on a step in one process. A step with no `-m` counts as each
   test. The check failed on the workflows of the base commit for `capture.yml`, `recorder.yml`, `ring-arm64.yml`
   and `test.yml`. `check_quick_tier` of `tools/tests/test_workflows.py` pins the four steps of `test.yml`: the
   quick phases of `AGENTS.md`, the two full phases, the worker option and the conditions. Thus `doc-checks.yml`
   alone finds a broken full or quick phase.

## Reason

The CI runs each test in one process. The local runs of [ADR-QEB4](QEB4-two-phase-test-runs-with-pytest-xdist.md)
cut the quick set from 12:51 to about 4:10. The same split in CI keeps each timed test alone and overlaps the waits
of the other tests.

## Consequences

A test that fails only in phase 1 of CI gets the marker `alone` (QEB4 item 3), not a looser bound (Q912), unless the
failure is a fault of the product. Then the product gets the fix, and the test stays in phase 1 (T-CAP-100 below).
A macOS run must still show the times and the failures of the macOS jobs with `-n auto`.

## Evidence

The [evidence file](../evidence/766Q-trial-run-and-phase-sets.md) holds the two tables.

- **Trial CI run**, 2026-12-15, head `3b1e114de` (`-n 4` on each runner), run ids 49619428204 (`test.yml`),
  49619434950 (`capture.yml`), 49619445084 (`recorder.yml`) and 49619453872 (`ring-arm64.yml`). Job wall time
  against the last green run at `c48876743`: `test.yml` Windows 3417 to 2147 s, Linux 2929 to 1724 s; the other
  jobs 15 % to 55 % shorter. One failure: T-CAP-100 on Linux, "cannot mmap an empty file" in `sweep_stale_rings`,
  a race in the product that 4 workers expose. Another lane fixes the product; the test does not get `alone`.
  macOS: GitHub gave no runner (cancelled two times), so no macOS job ran [NV].
- **Sets**: `--collect-only -q` on the Windows development machine. For each split step, phase 1 and phase 2
  together are the node IDs of the old filter, with no overlap.

## Alternatives rejected

- `-n auto` on each runner: with psutil it counts the physical cores, so the count on Linux and Windows is not
  sure to be the value of `AGENTS.md` (`xdist/plugin.py` of pytest-xdist 3.9.0, `_auto_num_workers_psutil`).
- One phase-2 step for all phase-2 markers, with the pace tests in it: the pace tests must stay in a
  non-blocking step with `SKELLYCAM_PACE_MARGIN` (Q619).
- No phase 2 for the ring steps: a later portable ring test with a phase-2 marker would then run nowhere.
