# SV00 — Decision of the user: a docs file in a mixed change adds the docs tests

**Status:** absorbed into [`AGENTS.md#when-to-run`](../../AGENTS.md#when-to-run), 2026-12-08 (commit to
dom/speed-p3-selector; was accepted, 2026-12-08 (user, a question of the supervisor of 2026-12-08, relayed by the
supervisor)).

## Decision

The supervisor asked the user about point B of [ADR-Y1NP](Y1NP-choices-of-the-test-selector-tool.md): in a change
with other files, a docs file matched no row of the "When to run" table, so the row "Each other file" gave it the
quick set. The user picked the option "Docs add docs tests". The text of that option, word for word:

- "A docs, decisions/, specs/ or tools/ file in a mixed change adds only the docs-row command (tools/tests plus the
  4 product tests that read specs). A UI fix with its entry runs the UI suites and those tests, not the quick set.
  One sentence is added to the table; the selector follows it."

The rule:

1. A file of the first row of the table ("Only docs, `decisions/`, `specs/` or `tools/`") in a change with other
   files adds the commands of the first row.
2. Such a file does not match the row "Each other file".
3. `tools/select_tests.py` follows the rule. `tools/tests/test_select_tests.py` checks that the sentence is under
   the table and that the tool follows it.

This adds one sentence to the table of [ADR-SE6K](SE6K-when-to-run-table-in-agents-md.md). The rows of the table
do not change.

## Reason

A UI change or a product change usually adds a decision entry. Before this decision, that entry made the change
run the quick set. The docs-row command runs each test that reads `specs/` or `skellycam-docs/`, so the docs file
needs no more.
