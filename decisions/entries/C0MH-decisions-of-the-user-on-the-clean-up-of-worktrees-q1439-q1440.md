# C0MH — Decisions of the user on the clean-up of worktrees, Q1439 and Q1440

**Status:** absorbed into [`.claude/skills/lanes-and-worktrees/SKILL.md#remove-a-worktree`](../../.claude/skills/lanes-and-worktrees/SKILL.md#remove-a-worktree), 2026-12-09 (commit to dom/worktree-rules; was accepted, 2026-12-09 (user, Q1439 and Q1440 of 2026-12-09)).

## Decision

The user asked the supervisor to review the rules for the making and the clean-up of worktrees, so that he does
not need to ask again. No rule said when a worktree goes away. 54 worktrees had piled up. 42 of them were merged
and clean. The user agreed to remove the 42 worktrees (Q1439). That work is done.

Q1440, the question that the user saw: "Make the four rules binding: they go into the supervise-lanes skill and the
lane rules, with a decision entry, in a small docs lane". The answer of the user, 2026-12-09: "agree".

The four rules, in the words of the supervisor:

1. Remove at the merge. When a lane is merged and the merged head is green, the supervisor removes the worktree in
   that step, with plain `git worktree remove`. Never with force. If git refuses, the supervisor reports the files.
2. Branches stay until the push. Then they go with `git branch -d`, which refuses an unmerged branch.
3. Run logs go to the scratchpad, not into the worktree.
4. The status report lists the worktrees that exist and why each one stays.

The supervisor did not recommend a hook. A hook cannot know that a review is finished, and a wrong automatic delete
costs more than the rule saves. The user agreed.

The details of these rules are choices of the supervisor, not words of the user. They are in a `proposed` entry
([ADR-QZE9](QZE9-choices-of-the-worktree-clean-up-rules.md)).

## Reason

Without a rule, worktrees piled up. Each one holds a copy of the files and a branch.
