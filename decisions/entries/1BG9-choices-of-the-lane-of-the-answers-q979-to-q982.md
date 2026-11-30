# 1BG9 — Choices of the lane of the answers Q979 to Q982

**Status:** proposed, 2026-11-30 (agent; waits for the user).

## Decision

An agent made these choices when it applied
[ADR-JT9R](JT9R-decisions-of-the-user-on-q979-to-q982.md). The user did not decide them.

1. **The kit commit.** Its files and its tree do not change. Only its message changes: a new paragraph says that
   the rule applies to each repo that takes the kit, also a repo that skips `doc-checks.yml`, and that a repo
   whose `tools/` imports its product must move those tools and tests into the product package first. The hash
   changes from `ae7f137` to `71f189d`, on the same parent `5fd2a81`. The kit README does not change.
2. **The pin of skellycam.** `kit.toml` stays at the kit commit `5fd2a81`, with the block
   `AGENTS.md#decision-log` in `[kit.pending]`. skellycam does not pull a kit commit that is not pushed. A trial
   `pull` at `71f189d` (and before at `ae7f137`) wrote no text: it changed only `kit.toml`, and the agent restored
   that file. So the local
   text is the kit text of the proposal.
3. **ADR-6MMJ.** Its body does not change. Only its status changes. Item 10 stays as it is: Q982 answers it.
4. **The IDs.** `--new` ran with no `git fetch` first. The last fetch was about ten days old.

## Reason

1. A change of the message keeps the tested tree. The PR shows the message.
2. A pin to a commit that is not on the remote breaks when that commit changes again.
3. A decided entry changes only by the four edits of the skill.
4. No fetch: the lane changes no shared ref.

## Open work

See [open-work.md](../open-work.md).
