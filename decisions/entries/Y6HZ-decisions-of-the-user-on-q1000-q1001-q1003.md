# Y6HZ — Decisions of the user on Q1000, Q1001 and Q1003 (the recently opened folders)

**Status:** absorbed into [`specs/player.md#510-recently-opened-folders-agent-41`](../../specs/player.md#510-recently-opened-folders-agent-41),
2026-11-30 (commit to dom/player-recent-errors; was accepted, 2026-11-30 (user, Q1000, Q1001, Q1003; the supervisor
asked the questions and relayed the answer; commit to dom/player-recent-errors)).

## Decision

The user wrote on 2026-11-30: "Agree to Q995-Q1003". "Yes" accepts the recommendation of each question. The
questions, in the words of the supervisor:

1. **Q1000.** "on Linux and macOS a Recently Opened entry is "drive not connected" (kept, message) when the first
   missing folder is directly below `/Volumes`, `/mnt`, `/media`, `/media/<name>` or `/run/media/<name>`. Untested
   on those systems. Stated limit: a permanent mount point whose empty folder remains when unmounted (fstab
   `/mnt/usb`) is seen as "missing", not "not connected". YES." This was item 12 of
   [ADR-FHP6](FHP6-choices-of-the-recently-opened-take-folders-lane.md), which moves here.
2. **Q1001.** "CHANGE: only a truly missing folder is removed from the list; any other error (no permission,
   busy) keeps the entry with a "cannot open" message. YES." This replaces the sentence of ADR-FHP6 item 6 that each
   error of `realpath` or `stat` is "gone".
3. **Q1003.** "leave two rare cases as built: Clear list while a picked take is loading = that folder is not added;
   the same folder picked twice while its first open runs and the first fails = the second open is not added.
   YES."

[`player.md`](../../specs/player.md) 5.10 states these rules. The details that the user did not decide (which error
codes are "missing", the walk, the message) are in
[ADR-4DP0](4DP0-choices-of-the-recently-opened-errors-lane.md) (proposed). Q1000 is still not verified on Linux and
macOS.

## Reason

The words of the user, above. A folder with no access or in use comes back; a deleted folder does not.

## Open work

[open-work.md](../open-work.md)
