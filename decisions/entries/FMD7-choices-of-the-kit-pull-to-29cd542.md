# FMD7 — Choices of the kit pull to 29cd542

**Status:** proposed, 2026-12-10 (agent; waits for the user).

## Decision

An agent took the kit at commit 29cd542 with `uv run python tools/kit_sync.py pull 29cd542`. The range from
d2c1daf has five commits: c2a90aa (a complete one-off action, or a rule with an end date that has passed, needs no
absorb text; rule 2 of [ADR-16ZV](16ZV-decisions-of-the-user-on-the-clean-up-of-the-decision-log-q1225-to-q1231.md)),
7a2eca2 (the docstring of `tools/check_line_ends.py` tells why the tool keeps the `GIT_*` variables; rule 1 of
[ADR-2BWG](2BWG-decisions-of-the-user-of-2026-12-09-q1382-to-q1403.md)), 3f1f0eb (only the open work of the kit),
46d1bb9 (the move-out rule of an `open-work.md` at 90 % of its limit, after the hard-limit rule; rule 3 of
[ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md) and rule 12 of
[ADR-6KDS](6KDS-decisions-of-the-user-of-2026-12-09-q1475-to-q1488.md)) and 29cd542 (the new block `tests` of
`AGENTS.md`; rule 13 of ADR-6KDS and [ADR-8HHG](8HHG-no-request-outside-the-browser-test-harness.md)). The pull
changed three units: `tools/check_line_ends.py`, `AGENTS.md#tests` and
`.claude/skills/change-decision-log/SKILL.md#log-change-rules`. No unit needed `--replace`, and no value of
`[values]` changed. The agent made these choices. Each one waits for the user.

1. **The markers.** Before the pull, the agent added the empty block `AGENTS.md#tests` at the end of section 3,
   after "Test layout", as the kit session told. The pull wrote the heading "Tests" and its four sentences.
2. **The lists of the move-out.** The kit rule says that `AGENTS.md` names the lists. A new local section "Lists of
   the open-work move-out" in section 5 of `AGENTS.md`, after the block `sources`, names them in three sentences.
   A list is a section of the spec whose heading names its kind: not built, not verified (or unverified) or weak
   points. The examples are the lists that the move-out of ADR-YJB5 used (`specs/certify.md` 22.1 to 22.3,
   `specs/frame-ring.md` 13 and `specs/preview.md` 12.3), and the weak points of `specs/preview.md` (12.2). A spec with no such list gets it
   as a subsection of a last section "Not built, not verified, weak points", as in `specs/certify.md` 22. The text
   is local, because its paths are true only here.
3. **Rule 6 of ADR-16ZV.** The local part of the skill `change-decision-log` now states it: a consolidation entry
   for the long lists of API choices keeps each true rule, drops only a changed or stale item, and stays
   `proposed` until the user accepts it. No absorb document stated this rule before.
4. **Absorb at landing.**
   - ADR-16ZV is absorbed. Rule 1: the title section of the skill `supervise-lanes`. Rule 2: the kit text of
     c2a90aa. Rule 3 gives no rule. Rule 4 is complete: [ADR-ZEX9](ZEX9-decisions-of-the-user-on-the-housekeeping-of-2026-11-25.md)
     is `done`. Rule 5: "Test runs" of the skill `supervise-lanes`. Rules 6 and 7: the local part of the Rules of
     the skill `change-decision-log`, and `open-work.md` states their open work.
   - ADR-YJB5 is absorbed. Rule 3: the kit text of 46d1bb9, and `AGENTS.md` names the lists. Its status paragraph
     already gave the other rules as complete actions or as one-off or time-bound permissions.
   - ADR-6KDS stays `accepted`. Rules 12 and 13 are now kit text. Rules 3, 4 and 5: `specs/certify.md` 5.4.1
     states each behaviour, but it still calls each one a proposed choice or a question for the user (C8GP 20 to
     22), and it does not cite Q1477 to Q1479. Rule 6: T-CERT-153 states it (U Q1480). Rule 9:
     `specs/windows-capture.md` states "no custom size", but its presets are a fixed list (640x480, 1280x720,
     1920x1080), not "the sizes that the camera lists". The agent did not change its status paragraph.
   - ADR-8HHG stays `accepted`. The block `tests` states the general rule. The limit of item 2 and item 4 still
     have no absorb document.
   - [ADR-C0MH](C0MH-decisions-of-the-user-on-the-clean-up-of-worktrees-q1439-q1440.md) and
     [ADR-QZE9](QZE9-choices-of-the-worktree-clean-up-rules.md) were absorbed at the pull of
     [ADR-YA3T](YA3T-choices-of-the-kit-pull-to-d2c1daf.md). This pull changes no worktree rule.
   - ADR-2BWG stays `accepted`. The docstring of `tools/check_line_ends.py` now states its rule 1. The agent did
     not check its other rules.
5. **Open work.** No item is removed. The item "The clean-up of the log" names "the kit text for rule 2" as not
   built, and this pull built it. Its rules 6 and 7 are still open, so the item is not complete, and the agent does
   not reword an item.

## Reason

Each choice keeps the rules of this repository and takes the kit text with no change. The kit rule asks
`AGENTS.md` for the lists. The skill `change-decision-log` asks for absorb at landing.

## Consequences

- The kit session gave c2a90aa and 7a2eca2 as the worktree requests. Their text is the absorb rule and the
  docstring. The kit skill `lanes-and-worktrees` came with 6cc22a1 in the pull of ADR-YA3T.
- No local copy of the move-out rule or of the worktree rules was in `AGENTS.md` or in the skill
  `supervise-lanes`. The local paragraph of the skill `change-decision-log` on a pointer item
  ([ADR-F6Y6](F6Y6-decisions-of-the-user-on-the-counts-and-the-check-of-windows-capture-and-the-log-clean-up-q1355-to-q1363.md))
  stays: it applies to each item, not only to work of a later phase.
