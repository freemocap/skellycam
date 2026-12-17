# QEB4 — Two-phase test runs with pytest-xdist (Q1584)

**Status:** absorbed into [`AGENTS.md#when-to-run`](../../AGENTS.md#when-to-run), [`.claude/skills/supervise-lanes/SKILL.md#test-runs`](../../.claude/skills/supervise-lanes/SKILL.md#test-runs), [`tools/tests/test_select_tests.py`](../../tools/tests/test_select_tests.py), [`skellycam/tests/test_pace_marker.py`](../../skellycam/tests/test_pace_marker.py), 2026-12-16 (commit to dom/absorb-entries-2; was accepted, 2026-12-15 (user, Q1635; commit to dom/accept-entries; was proposed, 2026-12-15 (agent)). The
user answered Q1584 "yes" on 2026-12-15. The user accepted the "Choices of the lane" by Q1635, word for word: "Q1584
is yours. The lane chose items 1–7 (xdist pins from skellytracker since no FreeMoCap pin was found; phase-2 marker
set; marker `alone`, its tests and the `# Q1584:` comments; `one_run` handling; worker-safety finding; lock modes;
CI step left to 766Q). Yes: accept items 1–7 and mark QEB4 accepted." The user answered "Q1628 to Q1636 yes" on 2026-12-15.)

## Decision

### The answer of the user

Q1584, word for word: "May a lane add `pytest-xdist` (pinned exactly) and split the full run and the quick set in
two? First the untimed tests on 4 workers, then the timed tests alone. Tests that share one run stay in one worker,
and the unmarked timing tests get their marker first. A trial run then shows the real time and any flaky test before
we rely on it." The answer: "Q1584 yes - use the same version freemocap just set up". Rule Q912 holds: no test is
skipped, loosened or dropped, and no limit, window or bound changes.

### Choices of the lane

1. **Packages.** The dev group of `pyproject.toml` adds `pytest-xdist==3.9.0` and `execnet==2.1.2`. No pin of
   freemocap was found; the pins of skellytracker are these versions (`pytest-xdist==3.9.0` in its `pyproject.toml`,
   `execnet` 2.1.2 in its `uv.lock`). `uv.lock` adds only these two packages.
2. **Phases.** Phase 2 runs the tests with the marker `pace`, `capture_timing`, `capture_local`,
   `camera_hardware`, `recorder_bench` or `alone` in one process, with the exclusive test lock. Thus a run with
   `SKELLYCAM_HARDWARE=1` opens the cameras from one process: the Kiyo Pro last order and the wedge stop of
   `skellycam/tests/capture/conftest.py` hold only in one process, and one process appends to the results file of
   `capture_hardware.py`. A run with `SKELLYCAM_BENCH=1` measures with no other test. Phase 1 runs each other test with `-n 4 --dist loadgroup`. The quick set
   and the full run each have two commands, in "When to run" of [`AGENTS.md`](../../AGENTS.md#when-to-run). The
   selection does not change: the union of the two phases is the old set, and no test is in both phases.
   `tools/tests/test_select_tests.py` checks this for each set of the registered markers. It also checks that no
   phase 1 can select a `camera_hardware` or `recorder_bench` test, and that only phase 1 has `-n`.
3. **The marker `alone`.** A new marker, so that the quick set keeps its tests (`pace` or `capture_timing` would
   take them out of the quick set, and change the CI steps). It goes to a test that measures real time with a tight
   bound, holds a no-trip window, or shares one run (`one_run`) with a `pace` test. 67 test functions (92 cases)
   get it. Each has the comment `# Q1584: <reason>`. The review of the lane added T-PRV-06, 07, 08, 11, 12, 20, 21
   and the shutdown endpoint test. A scan for waits with a timeout under 1 s added five no-trip windows: the pubsub
   order test, T-CAP-200, T-CAP-215, T-CAP-232 and the fake disk self-test. The second review added D1, the scaled
   stall test, T-REC-KILL (a benchmark with `SKELLYCAM_BENCH=1`), and from a scan of the slow markers T-CERT-276
   (close past its limit) and T-CERT-93 B1.
4. **Shared runs.** Each `one_run` key has a `pace` test. Thus its other tests get `alone`, and each test of a
   shared run is in phase 2, in one process. No `xdist_group` is necessary. `skellycam/tests/test_pace_marker.py`
   checks that the tests of one key are all in phase 2 or all in phase 1. Its docstring gives the forms that it does
   not read.
5. **Worker safety.** No change was necessary: names of rings and pipes hold the process id, ports come from the
   system, data and locks are in `tmp_path`, "no process left" checks read the children of the test process, console
   interrupts go to a new console or process group, and the skip guard gets each skip report from the controller.
6. **Lock modes.** Each phase of the quick set and of the full run takes the test lock alone. Phase 1 of the quick
   set takes about 3 min, so a lane loses little. No trial ran phase 1 beside other runs; after such a trial, phase 1
   of the quick set can share the lock again.
7. **CI.** This lane does not change the workflows. The CI steps get the two phases in
   [ADR-766Q](766Q-two-phase-test-steps-in-ci.md) (Q1606).

## Reason

Most tests wait for process starts, warm-ups and real limits, with an idle CPU. Four workers overlap these waits.
The timed tests keep their run with no other test, so their bounds see the same load as before.

## Evidence

Trials on 2026-12-15, Windows development machine (28 logical CPUs), pytest 9.2.0, pytest-xdist 3.9.0. The commands
are those of "When to run" with `-q -rfE --durations=30`; no script. Each phase held the exclusive test lock, and no
other test process ran. CPU: the mean of `\Processor(_Total)\% Processor Time` each 5 s (`typeperf`).

| Run (head) | Phase 1 | Phase 2 | Total | One process |
|---|---|---|---|---|
| Quick set 1 (f9779b338) | 3:14, 3203 passed, CPU 19 % (max 35 %) | 0:55, 32 passed, CPU 10 % | 4:09 | 12:51 |
| Quick set 2 (f9779b338) | 3:08, 3203 passed, CPU 18 % (max 36 %) | 0:54, 32 passed, CPU 8 % | 4:02 | 12:51 |
| Full run (f9779b338) | 7:33, 3310 passed, CPU 16 % (max 46 %) | 19:14, 197 passed, CPU 11 % | 26:47 | 47:43 |
| Quick set 3 (55f65512b) | 3:05, 3182 passed, CPU 16 % (max 32 %) | 1:19, 53 passed, 65 skipped, CPU 7 % | 4:24 | 12:51 |

- No test failed or flaked. The quick-set totals spread over 22 s. The full run is one run, before the review rounds.
- `--collect-only -q`: quick set 3305 (phase 1 3187, phase 2 118), all tests 3578 (phase 1 3288, phase 2 290).
  Before: 3301 and 3574 (four new tests of this lane). The node IDs of the two phases are the set, with no overlap.
- In phase 2 of the full run, the `alone` tests of the certify focus files take about 7 of the 19 min.

## Alternatives rejected

- `xdist_group` for each shared run: its `pace` test must be in phase 2.
- `pace` or `capture_timing` in place of `alone`: they take the test out of the quick set and change the CI steps.
- Give `alone` to whole certify files: most of their tests have bounds with a margin of 5 s for a loaded machine
  (`cancel_bound`, `crash_bound` of `test_certify_focus_stops.py`). Only the tests with tight bounds get it.
