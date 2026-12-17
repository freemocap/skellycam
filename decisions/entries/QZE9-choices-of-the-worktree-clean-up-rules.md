# QZE9 — Choices of the worktree clean-up rules

**Status:** absorbed into [`.claude/skills/lanes-and-worktrees/SKILL.md#remove-a-worktree`](../../.claude/skills/lanes-and-worktrees/SKILL.md#remove-a-worktree), [`AGENTS.md#way-of-work`](../../AGENTS.md#way-of-work), 2026-12-09 (commit to dom/user-answers-1209; was accepted, 2026-12-09 (user, Q1461, [ADR-4E3A](4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md)); was proposed, 2026-12-09 (supervisor; the details of [ADR-C0MH](C0MH-decisions-of-the-user-on-the-clean-up-of-worktrees-q1439-q1440.md))).

## Decision

These are choices of the supervisor. The user accepted them (Q1461).

1. A worktree is safe to remove when all of these hold:
   - Each commit of its head is in the integration branch. The head is an ancestor of it, or `git cherry` marks
     each commit with `-`.
   - `git status --porcelain` prints nothing.
   - No agent works in it.
   - `git status --porcelain --ignored` shows only folders that a tool builds again, for example `.venv`,
     `node_modules`, caches and build output.
2. A worktree with an ignored file that a tool cannot build again is not removed. The supervisor moves the file
   out, or asks the user.
3. This rule never removes the main folder (the product folder that another app imports), the integration
   worktree, the research worktree, a worktree with unmerged commits, or a worktree whose lane can still get a fix
   round (for example before a hardware test of its change).
4. A lane agent never removes a worktree. A lane agent leaves its worktree clean when it reports.
5. No hook removes a worktree.

## Reason

Each check stops a delete that loses work. The supervisor makes the delete, because only the supervisor knows
that a review is finished.
