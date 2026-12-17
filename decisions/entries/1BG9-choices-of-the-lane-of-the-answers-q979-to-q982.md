# 1BG9 — Choices of the lane of the answers Q979 to Q982

**Status:** done, 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

An agent made these choices when it applied
[ADR-JT9R](JT9R-decisions-of-the-user-on-q979-to-q982.md). The user did not decide them.

1. **The kit commit.** It stays one commit on the parent `5fd2a81`. A new paragraph of its message says that the
   rule applies to each repo that takes the kit, also a repo that skips `doc-checks.yml`, and that a repo whose
   `tools/` imports its product must move those tools and tests into the product package first. After the
   review: the block says the same; the tool rule of the README and of `module/AGENTS.md` names the exception; the
   test docstring says "tool" and lists the gaps of item 9 of ADR-6MMJ and `pytest.importorskip`; the manifest
   item is with the other test files. The hash changes from `ae7f137` to `4ef5440`.
2. **The pin of skellycam.** `kit.toml` stays at the kit commit `5fd2a81`, with the block
   `AGENTS.md#decision-log` in `[kit.pending]`. skellycam does not pull a kit commit that is not pushed. `propose`
   wrote the new pending hash, against a temporary clone of the kit at `5fd2a81`; its block file is the same as at
   `4ef5440`. A trial `pull` at `4ef5440` wrote no text. It changed only `kit.toml`, and the agent restored that
   file. So the local text is the kit text of the proposal. The test file has no hash until the real `pull`.
3. **ADR-6MMJ.** Its body does not change. Only its status changes. Item 10 stays as it is: Q982 answers it.
4. **The IDs.** `--new` ran with no `git fetch` first. The last fetch was about ten days old.
5. **The absorb at 91 % of the read path.** Four agents read each Active entry against the absorb documents.
   Six entries are absorbed: JT9R, HN92, 8EBK, EM6A, VHD3 and X5MZ. Each other entry stays `accepted`: an absorb
   document does not state at least one of its rules. In `open-work.md`, two finished points go: the shutdown
   question of Q907 (`recorder.md` 9.1 items 1 and 5, merges f2a2b47a8 and 494c2f2b7), and the branch
   `dom/shutdown-followups` (merged at 0fb0f0828).

## Reason

1. The PR shows the message. The review asked for the other changes.
2. A pin to a commit that is not on the remote breaks when that commit changes again.
3. A decided entry changes only by the four edits of the skill.
4. No fetch: the lane changes no shared ref.
5. The rule of the skill for a read path at 90 % or more.

## Open work

See [open-work.md](../open-work.md).
