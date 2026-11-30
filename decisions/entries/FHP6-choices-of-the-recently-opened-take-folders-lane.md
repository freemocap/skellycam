# FHP6 — Choices of the recently opened take folders lane

**Status:** proposed, 2026-11-27 (agent, the lane of
[ADR-8J08](8J08-decisions-of-the-user-on-the-recently-opened-take-folders.md), with the fixes of its review; commit
to dom/player-recent; waits for the user).

## Decision

The user decided the feature (ADR-8J08). [`player.md`](../../specs/player.md) 5.3 and 5.10 state these details.

1. Accepted by Q983 and moved to [ADR-MA1J](MA1J-decisions-of-the-user-on-q983-to-q988.md) item 1.
2. **The dialog folder.** Its first sentence (a click moves its entry to the top) is accepted by Q984 and moved to
   ADR-MA1J item 2. With an empty list: the recordings folder when it is a folder, else the home folder. Never no
   `defaultPath`: Windows would open at its own remembered folder of the program. One list, so "Clear list" also
   clears the dialog folder.
3. **When a take opens** (Q988 replaced the old item, ADR-MA1J item 6). At the success point of the open of the
   recording browser: on the canvas route a token and `isTakeFolder` true, on the video route the list of videos
   from the backend. Only for an open of a dialog pick, the page calls `played(folder)`, or `played(folder, false)`
   when the open failed, which ends the pending pick; "Clear list" also ends the pending picks. The main process
   saves only a pending pick of the player dialog of this run whose dialog path or real path is the same. After a
   pick that does not play, the dialog folder does not change: it stays the top entry.
4. **The file.** `{"version": 1, "folders": [...]}`, a 2-space indent, a final LF, at most 1 MiB, a regular file
   (a FIFO would block). A wrong file gives an empty list. An item that is not a string, is empty, is longer than
   32,767 UTF-16 code units, holds a NUL, is not absolute or starts with two slashes or backslashes is left out,
   then repeats, then all after the fifth. The two-slash rule is the only device rule; each other wrong path fails
   at the click. The read resolves and writes nothing; another `version` is replaced at the next change. A pick
   that fails the item rules (UNC) adds no entry.
5. **The write.** A `.tmp` file, then a rename; one write after the other; a failed write keeps the list in memory
   and logs one line with no path, with no message.
6. **The check.** The link part is accepted by Q985 (ADR-MA1J item 3). Each error of `realpath` or `stat` (missing,
   no access, busy) fails the check. A clear during the check wins: the click fails with "folder not allowed".
7. **What a page can reach.** The calls `recent()`, `played(folder)`, `openRecent(folder)` and `clearRecent()`.
   The page asks by the path of an entry; the main process opens only the stored entry. It cannot tell a click
   from a script, so a page can reach the dialog picks of this run plus the at most 5 entries, each after its
   check, and can save only a pending pick of this run. A path key, not an index: a list that changes between the
   show and the click cannot open another folder.
8. Accepted by Q986 and moved to ADR-MA1J item 4.
9. **The UI.** As `player.md` 5.10 says: the path in the tooltip and the accessible name, a labelled group, a live
   region, the focus moves, bidi isolation, roots kept, no message for a stale list; texts in `en`, `es`, `zh-CN`
   and `ar` (Q948), not checked by a native speaker.
10. **The module.** `main/recent-folders.ts` holds the rules and the store (Node only); `take-scheme.ts` the
    channels. `TakeHandler` gets `recent()`, `dialogFolder()` and `recordPick(folder, {recent: true})`.
11. **Tests.** T-PLAY-87, 88 and 90 to 94 (unit), T-PLAY-89 and T-PLAY-62 (electron). The native dialog, the wiring
    of `electron/main/api.ts`, the UI section and a drive that is not connected on Linux and macOS are to be
    checked by hand by the user (open work).
12. **A drive that is not connected** (Q987 replaced the old item, ADR-MA1J item 5). The first folder of the path,
    from the root down, that `stat` cannot read is the drive root on Windows, or on Linux and macOS a folder
    directly below `/Volumes`, `/mnt`, `/media`, `/media/<name>` or `/run/media/<name>` [NV]. A permanent mount point
    whose folder stays when unmounted (`fstab` `/mnt/usb`, an NTFS folder mount point) is seen as "folder gone".
13. **Earlier entries.** ADR-8J08 decides the question of
    [ADR-K907](K907-the-open-part-of-adr-wp77-picks-across-runs.md) (now rejected). The picks of the run stay as
    [ADR-WP77](WP77-choices-of-the-player-label-and-picked-folders-lane.md) says: not saved, ended by a restart.
    It answers the step 6c sentence of [ADR-4D94](4D94-step-6a-choices-of-the-canvas-player.md); its rule that the
    picks of the run are not saved stays, so no entry supersedes it.

## Reason

2. Q967 asks that a clear also forgets the dialog folder; with no `defaultPath` it would not, on Windows.
3. These are the points where the browser already knows that the take loaded. Only the main process saves.
4. The file is untrusted input. An absolute, non-UNC path is safe as a `defaultPath` and as a key; the check
   refuses each other wrong item. 1 MiB holds 5 items of the largest length.
5. A rename keeps the old file whole if the app ends during a write.
6. Each error means that the folder cannot be opened now. A clear is the later act.
7. Q965: the page asks by entry and cannot add a path.
9. to 13. Q967 asks for a short message; a name alone does not tell two folders apart; the unit tests run with no
   Electron; the harness cannot drive the native dialog; these folders are where macOS and Linux desktops mount
   removable drives, and they need no stored volume ID; a full supersede of ADR-4D94 would restate a rule that does
   not change.

## Alternatives rejected

- A check of each entry at the start: the message of Q967 would never show, and the start would touch each folder.
- Only ENOENT and ENOTDIR as "gone": an entry with no access would stay and fail at each click with no message.
- A volume ID stored with each entry on Linux and macOS: a change of the file format for a case a path rule covers.

## Open work

[open-work.md](../open-work.md)
