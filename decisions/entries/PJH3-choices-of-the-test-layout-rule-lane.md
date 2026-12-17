# PJH3 — Choices of the test layout rule lane

**Status:** absorbed into [`AGENTS.md#test-layout`](../../AGENTS.md#test-layout), 2026-12-01 (commit to dom/test-layout-moves; was
accepted, 2026-12-01 (user, Q995 of [ADR-C8DD](C8DD-decisions-of-the-user-on-the-test-layout-moves.md); commit to dom/test-layout-moves; was
proposed, 2026-11-27 (agent of the test layout rule lane, for Q994)).

## Decision

The user decided the test layout in [ADR-AT2R](AT2R-decision-of-the-user-on-the-test-layout-q994.md). The lane
that wrote the rule into the instructions made these choices. The user did not decide them.

1. **Place.** The rule is a new heading `### Test layout` at the end of section 3 of `AGENTS.md`. Section 3 is
   the local text on tests, and no kit block holds the new text. The repository had no other text on the test
   layout.
2. **One subject, more than one spec.** The rule says that one subject can have more than one spec. Today
   `skellycam/tests/capture/` holds the tests of `windows-capture.md`, `unix-capture.md` and
   `camera-requests.md`, and `skellycam/tests/frame_ring/` holds tests that three specs name.
3. **Words of the rows.** `skellycam-ui/` needs Node and the npm packages of `skellycam-ui/package.json`.
   `tools/tests/` needs only pytest, from the dev group. `doc-checks.yml` installs the dev group
   (`uv sync --only-group dev`). Of that group, the doc checks need only pytest.
4. **The markers.** The rule names six markers as examples and points to the list `markers` of `pyproject.toml`
   for all of them. It does not name `hardware`: `pyproject.toml` lists it, but no test uses it.
5. **The open-work line.** It also names the UI files outside the three folders that the question named:
   `skellycam-ui/e2e/example.spec.ts` and `skellycam-ui/tests/graceful-python-shutdown.test.mjs`. They are not
   in `tests/unit/` or `tests/browser/`.
6. **Left to the moves lane.** The rule says nothing on these cases. The moves lane puts them to the user:
   - the UI folders `tests/bench/`, `tests/harness/` and `tests/fixtures/` (no test files, but they are below
     `tests/`);
   - the folder `skellycam/tests/mocks/`, which no spec names;
   - the folder `skellycam/tests/reference_recordings/`, which only the 2a table of `specs/frame-ring.md`
     names, for tests rewritten against the new writer;
   - the five loose helper modules of `skellycam/tests/`;
   - the subject folder of each loose test that no spec names by its file name: 26 of the 39 loose tests.

## Reason

The rule must state the user's words and agree with the tree today. Each item above corrects or limits the
words, and changes no file of the tree.
