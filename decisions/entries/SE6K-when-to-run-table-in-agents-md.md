# SE6K — A "When to run" table in AGENTS.md

**Status:** absorbed into [`AGENTS.md#when-to-run`](../../AGENTS.md#when-to-run), [`.claude/skills/supervise-lanes/SKILL.md#lanes-and-questions`](../../.claude/skills/supervise-lanes/SKILL.md#lanes-and-questions), [`specs/windows-capture.md#15-ci-d47`](../../specs/windows-capture.md#15-ci-d47), [`specs/player.md#126-ci-agent-35`](../../specs/player.md#126-ci-agent-35), [`specs/preview-4b.md#78-counts-and-ci-agent-12`](../../specs/preview-4b.md#78-counts-and-ci-agent-12), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

Section 3 of [`AGENTS.md`](../../AGENTS.md#when-to-run) gets the heading "When to run". It replaces the rule
"Run `uv run pytest`. These tests must pass."

1. A change runs the tests of each row that its files match. Each change also runs `uv run pytest tools/tests`.
2. Before a push, these run one time: the full `uv run pytest` with no marker filter, the four UI suites and the
   two type checks. The tests of each row and the tests before a push must pass. A run with no marker filter takes
   the test lock of the machine alone, as the skill `supervise-lanes` says.
3. The rows:
   - Only docs, `decisions/`, `specs/` or `tools/`: `uv run pytest tools/tests`, and the four product tests that
     read `specs/` or `skellycam-docs/`: `skellycam/tests/preview/test_interface_note.py`,
     `skellycam/tests/certify/test_source_tree.py`, `skellycam/tests/preview/test_old_format_deleted.py` and
     `skellycam/tests/frame_ring/test_camera_process.py::test_t_ring_32_old_code_gone`.
   - `skellycam-ui/**`: the four npm scripts `test:cameras`, `test:player:unit`, `test:recording-shutdown` and
     `test:player:browser`, which can run at the same time; `npx tsc --noEmit` and
     `npx tsc -p tsconfig.tests.json --noEmit` (the two steps of the CI job `frontend-typecheck`); and the two Python
     tests that read `skellycam-ui/` files, `skellycam/tests/preview/test_camera_message_fixture.py` and
     `skellycam/tests/preview/test_old_format_deleted.py`.
   - The paths that the UI suites use: also `test:player:unit` and `test:player:browser`. The paths are the product
     paths of `.github/workflows/player.yml` (`skellycam/__init__.py`, `skellycam/api/**`, `skellycam/core/**`,
     `skellycam/utilities/**`, `pyproject.toml`, `uv.lock`), and `skellycam/tests/preview/**`,
     `skellycam/tests/capture/fake_source.py` and `skellycam/tests/capture_timings/summary_fixture.json`.
   - Only test files: those files with no marker filter, so that their timed tests also run.
   - A `conftest.py`, `skellycam/tests/mocks/**`, a shared test helper, `pyproject.toml` or `uv.lock`: the quick
     set. `pyproject.toml` and `uv.lock` also run the two UI suites of the row above.
   - Python product code: the quick set, and the test files of the changed code with no marker filter.
   - Each other file, for example `.github/workflows/**`, `certify-tree-rule*.toml`, `kit.toml` or another root
     file: the quick set.
4. The quick set is the marker filter
   `not pace and not capture_timing and not capture_local and not ring_slow and not recorder_slow and not sample_data and not real_data`.

The choices of this lane:

- A. `tools/` is in the first row. The tests of a tool are in `tools/tests/`, and no file in `tools/` imports the
  product.
- B. `uv run pytest tools/tests` is in one sentence, not in each row. The quick set includes it (`testpaths`).
- C. `skellycam/tests/capture_timings/summary_fixture.json` is the fixture of `capture_timings.py` in the list of
  UI paths. `timings.test.ts` of `test:player:unit` reads it.
- D. A row for a test-only change runs the changed files with no marker filter. This runs their timed tests. The
  text does not use the term "timed test".
- E. The CI lane of the test speed review moves the job `frontend-typecheck` from `.github/workflows/test.yml` to
  its own workflow `.github/workflows/frontend-typecheck.yml`. `test.yml` then ignores a push that changes only
  `skellycam-ui/`, and its main pytest step leaves out `sample_data` (item 1 of part 1 of
  [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md)). This lane changes the text of
  [`windows-capture.md` 15](../../specs/windows-capture.md#15-ci-d47) to agree with that CI change. The CI lane
  also adds `skellycam/__init__.py`, `skellycam/api/**`, `skellycam/core/**`, `skellycam/utilities/**`,
  `pyproject.toml` and `uv.lock` to the push and pull request triggers of `.github/workflows/player.yml`. This lane
  adds those paths to the trigger text of `player.yml` in [`player.md`](../../specs/player.md) and in
  [`preview-4b.md` 7.8](../../specs/preview-4b.md#78-counts-and-ci-agent-12).
- F. The UI row holds all the product paths of `player.yml`, not a short list. The browser suite starts
  `uv run python -m skellycam.tests.preview.ui_server`. It imports `skellycam`, `skellycam.utilities`,
  `skellycam.api`, much of `skellycam.core` (`CameraGroupManager`) and `skellycam.tests.capture.fake_source`. uv
  starts it, so `pyproject.toml` and `uv.lock` are inputs.
- G. `test_camera_process.py` is in the docs row by one test only, `test_t_ring_32_old_code_gone`. That test
  reads `skellycam-docs/docs/technical/architecture.mdx`. The other tests of the file start camera processes.

### Reading of the answers of ADR-J0T5 as lane rules

This is the reading of the supervisor, not the words of the user.

1. A Phase 2 test lane makes only these changes to a test:
   - a change that keeps each check at the same strength or stronger;
   - the items "In" of part 1 of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md);
   - the ticked options of part 2 of ADR-J0T5.
2. Each other shorter limit, window or bound stays out. A lane that wants one asks the user first (Q912).
3. Phase 3 follows part 3 of ADR-J0T5.

## Reason

The old rule made each change run the full suite, also a change of only UI files. The UI suites were
not named. The rows come from the imports and file reads of each suite (choices C, F and G). The full run
before a push stays the safety net. Phase 3 of
[ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md) adds a tool that gives the rows for a change.

## Alternatives rejected

- `pytest-testmon`: it traces only the pytest process. It does not see the spawned camera and session children.
- A row for each UI suite: the four suites run at the same time in a short time. A finer row saves little.
