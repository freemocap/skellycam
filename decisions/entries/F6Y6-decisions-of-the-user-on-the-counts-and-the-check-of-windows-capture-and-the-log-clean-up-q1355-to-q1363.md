# F6Y6 — Decisions of the user on the counts and the check of windows-capture.md and on the clean-up of the log, Q1355 to Q1363

**Status:** absorbed into [`specs/windows-capture.md#166-counts`](../../specs/windows-capture.md#166-counts), [`specs/windows-capture.md#167-parity-of-the-systems-u22`](../../specs/windows-capture.md#167-parity-of-the-systems-u22), [`tools/check_spec_counts.py`](../../tools/check_spec_counts.py), [`.claude/skills/change-decision-log/SKILL.md#rules`](../../.claude/skills/change-decision-log/SKILL.md#rules), 2026-12-08 (commit to dom/speed-f7-check; was accepted, 2026-12-08 (user, Q1355 to Q1363 of 2026-12-08; commit to dom/speed-f7-check)).

## Decision

On 2026-12-08 the supervisor asked nine questions, Q1355 to Q1363. Each question had a recommended option. The
answer of the user to each question was "agree". Thus each recommended option is decided:

1. **Q1355.** The tests of `specs/windows-capture.md` 21.10 (T-CAP-130 to T-CAP-146) go into 16.6 and 16.7 now.
   T-CAP-132 runs on each system, because its map is plain Python. The other 16 tests run on Windows. On Linux
   and macOS, their cells are "no counterpart until phase 7 (i)". Reason (i) of 16.7: section 21 puts the Linux
   and macOS parts of exclusive access in phase 7 (`unix-capture.md` 4.13). The tests are not built yet. The spec
   already counts tests that are not built.
2. **Q1356.** The unused T-CAP numbers get no note.
3. **Q1357.** A check in `tools/`, with its tests in `tools/tests/`, reads `specs/windows-capture.md`. It fails when
   a test row of a test list of that spec has no row in the parity table 16.7, and when a row of 16.7 has no test
   row. It also fails when a cell of the counts table 16.6, or a number of the "Short form" line of 16.7, is not
   the count from the rows.
4. **Q1358.** The check also fails when a row of 16.5 (decision to tests) names a test that runs on no system: a
   retired, removed or replaced test. Such a test has no cell of 16.7 that starts with "runs".
5. **Q1359.** The check covers only `windows-capture.md`.
6. **Q1360.** A lane corrects two other specs by hand: the counts of `unix-capture.md` 6.8 and the parity table of
   `preview-4b.md` 7.5. The systems of each test come from the platform guards of its test file and from the CI
   jobs that run it, as the existing rows do.
7. **Q1361.** An item of an `open-work.md` can shrink to a pointer when a section of a normative document states
   the same open work in full.
8. **Q1362.** A later lane writes the missing sentences of the entries that the absorb documents nearly state.
   Then it absorbs those entries. This lane does not do it.
9. **Q1363.** Rule 7 of
   [ADR-16ZV](16ZV-decisions-of-the-user-on-the-clean-up-of-the-decision-log-q1225-to-q1231.md) (the Proposed
   table in its own file) waits. It waits until the index fills again, or until the kit session reviewed the kit
   commits 5d041d8 and f143f41.

## Reason

The user decided. The counts of 16.6 and the Short form of 16.7 were written by hand. They did not hold the tests
of 21.10, and two other specs had the same kind of gap. A check finds such a gap at each run of the doc checks.

## Consequences

Item 2 and item 6 give no rule that stays: item 2 is no action, and item 6 is a one-off correction. Item 8 is open work in `decisions/open-work.md`.

## Open work

[open-work.md](../open-work.md)
