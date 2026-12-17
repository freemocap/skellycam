# 3M79 — Decisions of the user on the merge of upstream development, Q1098 to Q1104

**Status:** absorbed into [`AGENTS.md#4-project-rules`](../../AGENTS.md#4-project-rules), [`AGENTS.md#6-git-rules`](../../AGENTS.md#6-git-rules), [`specs/recorder.md#94-the-import-of-the-server-and-the-close-name-of-freemocap`](../../specs/recorder.md#94-the-import-of-the-server-and-the-close-name-of-freemocap), [`specs/windows-capture.md#13-non-goals`](../../specs/windows-capture.md#13-non-goals), [`tools/tests/test_product_imports_no_other_app.py`](../../tools/tests/test_product_imports_no_other_app.py), 2026-12-07 (commit to dom/housekeeping-5; was accepted, 2026-12-02 (user, Q1098, Q1099, Q1100, Q1102 and Q1104, relayed by the supervisor)).

## Decision

The user wrote: "Q1100 - agree, it's already agreed to remove Rust, as this implementation is better / [...] /
Otherwise agree to Q1094-Q1104". Each question was worded so that "yes" accepts its recommendation. Upstream
`development` holds `sfn26` as a squash. These five answers are about that merge:

1. **Q1098.** Merge upstream `development` into our branch now, resolved to our side, as its own reviewed lane. The
   review checks that the tree changes by nothing except what we chose to port.
2. **Q1099.** Port the PortAudio-on-demand change, with its test rewritten for our code.
3. **Q1100.** Keep Rust out of our branch and the PR. The user: "agree, it's already agreed to remove Rust, as this
   implementation is better". The user raises it with the upstream maintainers himself. The supervisor does not
   contact upstream.
4. **Q1102.** No compatibility shims for the old imports of FreeMoCap, except a one-line alias for
   `close_camera_groups`.
5. **Q1104.** Add the rule of upstream "skellycam never imports freemocap, skellytracker or skellyforge" to
   `AGENTS.md`.

`specs/recorder.md` 9.4 cites Q1099 and Q1102 as [U Qn]. Section 4 of `AGENTS.md` states Q1104.

## Reason

The decisions of the user of 2026-12-02.
