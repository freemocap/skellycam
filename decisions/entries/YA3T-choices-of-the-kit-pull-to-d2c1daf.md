# YA3T — Choices of the kit pull to d2c1daf

**Status:** absorbed into
[`AGENTS.md#way-of-work`](../../AGENTS.md#way-of-work),
[`AGENTS.md#2-skills`](../../AGENTS.md#2-skills),
[`.claude/skills/lanes-and-worktrees/SKILL.md#permanent-worktrees`](../../.claude/skills/lanes-and-worktrees/SKILL.md#permanent-worktrees),
[`.claude/skills/lanes-and-worktrees/SKILL.md#remove-a-worktree`](../../.claude/skills/lanes-and-worktrees/SKILL.md#remove-a-worktree),
[`.claude/skills/change-decision-log/SKILL.md#rules`](../../.claude/skills/change-decision-log/SKILL.md#rules),
2026-12-09 (commit to dom/answers-q1462; was accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)); was proposed, 2026-12-09 (agent; waits for the user)).

## Decision

An agent took the kit at commit d2c1daf with `tools/kit_sync.py pull`: 120d476 (a link of the skill
`kit-or-local`), c21f92d (the hard limit of an `open-work.md`), 6cc22a1 (the skill `lanes-and-worktrees`), 3849f96
(the block `sources` allows a repository with no `research/` module, rule 3 of
[ADR-4E3A](4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md)) and d2c1daf (`CITATIONS.md`: with no
`research/` module, the source of a refused option stays in `references.bib`). No unit needed `--replace`, and no
value of `[values]` changed. The agent made these choices. Each one waits for the user.

1. **The way of work.** `AGENTS.md` section 2 has the heading "Way of work". It states that this repository works
   in lanes, and it names the permanent worktrees: the main folder `skellycam`, the integration worktree
   `../skellycam-int` and the research worktree `../skellycam-research`. A third sentence says which work can
   damage hardware or data, as the kit skill `lanes-and-worktrees` asks: the camera-safety work of
   [ADR-S1RR](S1RR-decisions-of-the-user-on-the-speed-rules-q1213-to-q1216.md) rule 2.
2. **The skills table.** The skill `lanes-and-worktrees` gets the row of the kit `AGENTS.md`, after `kit-or-local`.
3. **The local section "Worktrees".** The kit skill states each rule of
   [ADR-C0MH](C0MH-decisions-of-the-user-on-the-clean-up-of-worktrees-q1439-q1440.md) and
   [ADR-QZE9](QZE9-choices-of-the-worktree-clean-up-rules.md), so the section goes out of the skill
   `supervise-lanes`. The status links of the two entries go to the kit skill copy. "The integration branch" of
   QZE9 is "the branch that it merges into" of the kit. The research worktree is "another permanent worktree" of
   the kit, and `AGENTS.md` names it. No local text stays, so there is no kit request.
4. **[ADR-2BWG](2BWG-decisions-of-the-user-of-2026-12-09-q1382-to-q1403.md).** The kit skill
   `change-decision-log` now states the three rules of its item 3. The entry stays `accepted`, because its items
   1, 2, 4, 5 and 6 are not kit text.

## Reason

The kit skill asks `AGENTS.md` for the way of work, the permanent worktrees and the work with a risk to hardware or
data. Each value states the present practice of this repository.
