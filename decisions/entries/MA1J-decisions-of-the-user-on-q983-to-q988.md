# MA1J — Decisions of the user on Q983 to Q988 (the recently opened folders)

**Status:** absorbed into [`specs/player.md#510-recently-opened-folders-agent-41`](../../specs/player.md#510-recently-opened-folders-agent-41),
2026-11-27 (commit to dom/player-recent-ci; was accepted, 2026-11-27 (user, Q983 to Q988; the coordinator asked the
questions of [ADR-FHP6](FHP6-choices-of-the-recently-opened-take-folders-lane.md) and relayed the answers; commit to
dom/player-recent-ci)).

## Decision

The user answered "yes" to Q983 to Q988. Q983 to Q986 accept a choice of ADR-FHP6, which moves here. Q987 and Q988
accept the recommendation of the question, which changes what ADR-FHP6 said.

1. **Q983.** Only the folder dialog of the player adds entries. The other folder dialogs stay as they are.
   (ADR-FHP6 item 1.)
2. **Q984.** A click on an entry moves it to the top, so the dialog next opens at the folder last opened by
   either route: the dialog or a click. (ADR-FHP6 item 2, its first sentence.)
3. **Q985.** A folder replaced by a link counts as a missing folder: the message shows, and the entry leaves the
   list. (ADR-FHP6 item 6, the link.)
4. **Q986.** "Clear list" leaves a folder already opened in this run openable until the app quits. (ADR-FHP6
   item 8.)
5. **Q987.** An entry whose drive is not connected stays in the list, and only a message shows. This suits
   recordings on removable drives. The message is not the message of a missing folder. A folder that is missing
   on a connected drive still leaves the list. (This replaces ADR-FHP6 item 12.)
6. **Q988.** A folder goes into the list only after a take opens from it, not at the pick. A pick that does not
   play is readable for the run, as today, but it is not saved. (This replaces ADR-FHP6 item 3.)

[`player.md`](../../specs/player.md) 5.10 states these rules. The details that the user did not decide (when a take
counts as open, the dialog folder after a pick that does not play, the rule of a drive that is not connected on
Linux and macOS, the texts) are in ADR-FHP6, proposed.

## Reason

The words of the user, above. A removable drive that is not connected comes back; a deleted folder does not.

## Open work

[open-work.md](../open-work.md)
