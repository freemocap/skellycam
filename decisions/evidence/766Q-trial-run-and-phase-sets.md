# 766Q — The trial CI run and the sets of the two phases

The evidence of [ADR-766Q](../entries/766Q-two-phase-test-steps-in-ci.md).

## The trial CI run

Trial of 2026-12-15 on the fork of the owner, head `3b1e114de` (`-n 4` on each runner), against the last green run of
the old steps at `c48876743`. The times are job wall times from GitHub Actions. One run of each; no spread.

| Workflow (run id) | Job | Old (s) | Trial (s) |
|---|---|---|---|
| `test.yml` (49619428204) | Windows | 3417 | 2147 |
| `test.yml` (49619428204) | Linux | 2929 | 1724 |
| `capture.yml` (49619434950) | Linux | 633 | 538 |
| `capture.yml` (49619434950) | Windows | 750 | 601 |
| `recorder.yml` (49619445084) | Linux | 432 | 315 |
| `recorder.yml` (49619445084) | Windows | 584 | 493 |
| `ring-arm64.yml` (49619453872) | arm64 | 509 | 228 |

- One failure: T-CAP-100 in phase 1 of `test.yml` on Linux, "cannot mmap an empty file" in `sweep_stale_rings`.
  The cause is a race in the product that 4 workers expose. Another lane fixes the product. The test does not get
  `alone`.
- macOS: GitHub gave no runner. The run was cancelled two times, so no macOS job ran [NV].

## The sets of the two phases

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
