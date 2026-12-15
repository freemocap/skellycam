# 766Q — Two-phase test steps in CI (Q1606)

**Status:** proposed, 2026-12-15 (agent). The user answered Q1606 "yes" on 2026-12-15. The items under "Choices of
the lane" are choices of the agent. A trial CI run confirms the worker count before this entry is accepted.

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
4. **Workers.** `-n 4` on each runner, the value of `AGENTS.md`. A standard runner of a public repository has 4
   CPUs for `ubuntu-24.04`, `windows-2025` and `ubuntu-24.04-arm`, and 3 CPUs (M1) for `macos-15`
   [@githubHostedRunners]. Most phase-1 tests wait for process starts and real limits, so 4 workers on 3 CPUs are
   expected to hold. A private repository gets 2 CPUs on the Linux and Windows runners [@githubHostedRunners]. The
   trial run gives the fact; `-n auto` is the fallback for a runner where `-n 4` fails or does not gain.
5. **An empty phase 2.** No portable ring test has a phase-2 marker today. Thus phase 2 of the ring steps
   (`capture.yml` macOS and `ring-arm64.yml`) selects no test, and pytest ends with exit code 5. The step stays, so
   that a later such test runs, and it passes on exit code 5 (`|| [ $? -eq 5 ]`, with `shell: bash`; both runners
   are Linux or macOS).
6. **Check.** `test_each_workflow_runs_its_blocking_tests_in_two_phases` of `skellycam/tests/test_pace_marker.py`
   checks items 1, 2 and 3 on each workflow, for each set of the markers of `pyproject.toml`. It failed on the
   workflows of the base commit for `capture.yml`, `recorder.yml`, `ring-arm64.yml` and `test.yml`.

## Reason

The CI runs each test in one process. The local runs of [ADR-QEB4](QEB4-two-phase-test-runs-with-pytest-xdist.md)
cut the quick set from 12:51 to about 4:10. The same split in CI keeps each timed test alone and overlaps the waits
of the other tests.

## Consequences

The trial run must show, for each runner: the time of each phase against the old step, each failure or flaky test of
phase 1, and the 4 workers in the log of phase 1 (`4 workers [N items]`). A test that fails only in phase 1 of CI gets
the marker `alone` (QEB4 item 3), not a looser bound (Q912).

## Evidence

`--collect-only -q` on the Windows development machine, 2026-12-15, pytest 9.2.0, pytest-xdist 3.9.0, at the head
of this change. For each step: the node IDs of phase 1 and phase 2 together are the node IDs of the old filter, with
no overlap. The ring steps ran with `SKELLYCAM_RING_FULL=1`. A runner of another OS can collect other tests (for
example the Windows-only tests): the counts are a fact of this machine only.

| Step | Old filter | Phase 1 | Phase 2 |
|---|---|---|---|
| `capture.yml` Windows and Linux, fake-source and preview tests | 1062 | 951 | 111 |
| `capture.yml` macOS, fake-source and preview tests | 991 | 951 | 40 |
| `capture.yml` macOS and `ring-arm64.yml`, portable ring tests | 49 | 49 | 0 |
| `recorder.yml` Windows and Linux | 347 | 318 | 29 |
| `recorder.yml` macOS | 339 | 318 | 21 |
| `test.yml` full run | 2561 | 2319 | 242 |
| `test.yml` quick tier | 2339 | 2221 | 118 |

The real-time gap steps of the macOS jobs do not change (71 tests in `capture.yml`, 8 in `recorder.yml`).

## Alternatives rejected

- `-n auto` now: on a runner with psutil it counts the physical cores, so the count differs between runners and is
  not the value of `AGENTS.md`. It stays the fallback of item 4.
- One phase-2 step for all phase-2 markers, with the pace tests in it: the pace tests must stay in a
  non-blocking step with `SKELLYCAM_PACE_MARGIN` (Q619).
- No phase 2 for the ring steps: a later portable ring test with a phase-2 marker would then run nowhere.
