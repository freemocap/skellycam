# QEB4 — Two-phase test runs with pytest-xdist (Q1584)

**Status:** proposed, 2026-12-15 (agent). The user answered Q1584 "yes" on 2026-12-15. The items under "Choices of
the lane" are choices of the agent.

## Decision

### The answer of the user

Q1584, word for word: "May a lane add `pytest-xdist` (pinned exactly) and split the full run and the quick set in
two? First the untimed tests on 4 workers, then the timed tests alone. Tests that share one run stay in one worker,
and the unmarked timing tests get their marker first. A trial run then shows the real time and any flaky test before
we rely on it." The answer: "Q1584 yes - use the same version freemocap just set up". Rule Q912 holds: no test is
skipped, loosened or dropped, and no limit, window or bound changes.

### Choices of the lane

1. **Packages.** The dev group of `pyproject.toml` adds `pytest-xdist==3.9.0` and `execnet==2.1.2`, the versions
   of freemocap that the answer names. skellytracker also pins `pytest-xdist==3.9.0`. `uv.lock` adds only these two
   packages.
2. **Phases.** Phase 2 runs the tests with the marker `pace`, `capture_timing`, `capture_local` or `alone` in one
   process, with the exclusive test lock. Phase 1 runs each other test with `-n 4 --dist loadgroup`. The quick set
   and the full run each have two commands, in "When to run" of [`AGENTS.md`](../../AGENTS.md#when-to-run). The
   selection does not change: the union of the two phases is the old set, and no test is in both phases.
   `tools/tests/test_select_tests.py` checks this for each set of the registered markers.
3. **The marker `alone`.** A new marker, so that the quick set keeps its tests (`pace` or `capture_timing` would
   take them out of the quick set, and change the CI steps). It goes to a test that measures real time with a tight
   bound, holds a no-trip window, or shares one run (`one_run`) with a `pace` test. 49 test functions (73 cases)
   get it. Each has the comment `# Q1584: <reason>`.
4. **Shared runs.** Each `one_run` key has a `pace` test. Thus its other tests get `alone`, and each test of a
   shared run is in phase 2, in one process. No `xdist_group` is necessary. `skellycam/tests/test_pace_marker.py`
   checks that the tests of one key are all in phase 2 or all in phase 1.
5. **Worker safety.** No change was necessary. The ring and pipe names hold the process id; the ports come from
   the system; each test uses `tmp_path` for its data, certify lock and work folder; the "no process left" checks
   read the children of the test process; the console interrupts go to a new console or process group; the
   reference data download renames a finished folder into place. `pace._RUNS` and the module globals are per
   process. The skip guard of `conftest.py` works with xdist: the controller gets each skip report.
6. **Lock modes.** Phase 1 of the quick set can share the test lock with two other shared runs. Phase 2 of the
   quick set, and both phases of the full run, take the test lock alone.
7. **CI.** This lane does not change the workflows. CI runs the same sets in one process, as before.

## Reason

The test speed review of 2026-12-14 found that the CPU is idle for most of the full run: the tests wait for process
starts, warm-ups and real limits. Four workers overlap these waits. The timed tests keep their run with no other
test, so their bounds see the same load as before.

## Evidence

The trial runs are in the next section. Pending.

## Alternatives rejected

- `xdist_group` for each shared run: the `pace` test of each pair must be in phase 2, so the pair cannot stay in
  phase 1.
- `pace` or `capture_timing` in place of `alone`: they take the test out of the quick set and change the CI steps.
- Give `alone` to whole certify files: most of their tests have bounds with a margin of 5 s for a loaded machine
  (`cancel_bound`, `crash_bound` of `test_certify_focus_stops.py`). Only the tests with tight bounds get it.
