# Y1NP — Choices of the test selector tool

**Status:** accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md); commit to dom/answers-q1462; was proposed, 2026-12-08 (agent: the Phase 3 lane of the test speed review)). It stays accepted: only the code of `tools/select_tests.py` states items A, D, F and H and parts of items 1, C and E.

## Decision

`tools/select_tests.py` prints the test commands of a change. It follows the "When to run" table of
[`AGENTS.md`](../../AGENTS.md#when-to-run) ([ADR-SE6K](SE6K-when-to-run-table-in-agents-md.md)). It is the
classifier of part 3 of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md).

1. The input is the changed paths: the arguments, or by default `git diff --name-only --no-renames <base>...HEAD`,
   the uncommitted changes and the untracked files. With `--no-renames`, a moved module gives its old path too, so
   the tool finds the importers of the old path. `--base` is by default the first ref that exists of
   `dom/native-jpeg-next`, `dom/native-jpeg` and `origin/development`.
2. Each row whose files match adds its commands, with no duplicate. The output has one command on each line, with
   its row. `--json` gives the same list as JSON.
3. The tool holds the rows as data (`ROWS`). `tools/tests/test_select_tests.py` reads the table. It fails when the
   rows, the code spans of the first column, the commands of the second column or the quick set do not agree. It
   also runs a sample file of each row and checks that each command of the row comes out.

The choices of this lane:

- A. "Docs" is each `*.md` file outside `skellycam/` and `skellycam-ui/`, and each file in `skellycam-docs/`.
- B. A docs file in a mixed change adds the docs-row command and does not match "Each other file". This is a
  decision of the user, [ADR-SV00](SV00-decision-of-the-user-on-docs-files-in-a-mixed-change.md), not a choice of
  this lane. A UI change with a decision entry runs the UI commands and the docs-row command, not the quick set.
  In the same way, each changed test file adds `uv run pytest <that file>` with no marker filter, also in a
  mixed change. Thus the timed tests of a changed test file always run. This runs more tests, never fewer. The
  sentence under the table in `AGENTS.md` states the two rules.
- C. A test file is a `test_*.py` file in `skellycam/tests/`. A shared test helper is each other file in
  `skellycam/tests/`, also a data file such as a JSON fixture.
- D. A `conftest.py` in `tools/` is a file of `tools/`. It gives the docs row, not the quick set.
- E. The test files of changed product code are the `test_*.py` files that name the dotted module path, or that
  have `from <package> import <name>`. This is a text search, not an import graph. A test that uses the module
  only through a helper is missed. The quick set runs such a test only when it has no timed marker. A missed test
  with a timed marker runs only in the full run before a push. A change of `skellycam/__init__.py` gives no such
  files, because each test imports `skellycam`.
- F. A command with no marker filter gets the note "needs the exclusive test lock" when one of its files names a
  marker that the quick set leaves out (`pytest.mark.<name>`, with the names of `markers` in `pyproject.toml`).
- G. The tool prints `uv run pytest tools/tests` only when no other command runs it. The quick set and the docs
  command run it.
- H. A deleted test file is not given to pytest.

## Reason

The table is the rule. The tool saves the reading of the table for each change. The drift test keeps the tool
and the table the same, so an edit of one without the other fails.

## Alternatives rejected

- Read the table at run time: the classification of "docs", "test file" and "shared test helper" is in words, so
  code is still necessary. A data copy with a drift test is shorter.
- An import graph: part 3 of [ADR-J0T5](J0T5-decisions-of-the-user-on-the-test-speed-review.md) holds it back until
  an audit shows waste.
