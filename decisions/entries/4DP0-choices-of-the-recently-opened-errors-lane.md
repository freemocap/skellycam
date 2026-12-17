# 4DP0 — Choices of the recently opened errors lane (Q1001)

**Status:** absorbed into [`specs/player.md#510-recently-opened-folders-agent-41`](../../specs/player.md#510-recently-opened-folders-agent-41), [`specs/player.md#16-choices-of-the-agent`](../../specs/player.md#16-choices-of-the-agent), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The user decided that only a truly missing folder leaves the list (Q1001). [`player.md`](../../specs/player.md)
5.10 states these details, marked [agent 42].

1. **Missing.** `fs.realpath` fails with `ENOENT` or `ENOTDIR`; or its result is not the stored path (a link put
   in its place); or its result is not a directory. Then the drive rule decides between "drive not connected" and
   "folder gone".
2. **Cannot open.** Each other error of `fs.realpath` or `stat`, also an unknown code: the entry stays, nothing is
   written, and the call fails with "folder cannot be opened".
3. **The walk.** After a failed `fs.realpath`, `stat` reads each folder of the path from the root down. The Windows
   drive root: replaced by Q1004 ([ADR-G16H](G16H-decision-of-the-user-on-q1004.md)); "not there" is `ENOENT` or
   `ENOTDIR`, the codes measured for a free drive letter and a `subst` drive whose target is gone; the codes of a
   card reader with no media, a locked drive and a root with no permission are not measured [NV]; each other root
   code is "drive cannot be read" (Q1007, [ADR-Z9JN](Z9JN-decision-of-the-user-on-q1007.md)), with the key
   `recentDriveUnreadable` and the English text of the user. `ENOENT` or `ENOTDIR` on a mount folder (Linux,
   macOS) is "drive not connected", on another folder "missing"; each other error on a mount folder stays "cannot
   open" [NV]: Q1007 names a Windows drive root, and on Linux and macOS a drive that is not there leaves its mount
   folder missing. Each other error on a folder of the walk, for example `EACCES` on a parent folder, is "cannot
   open". When each folder reads, the folder itself included, the
   folder exists: "cannot open", whatever the `fs.realpath` code. An NTFS folder mount point whose folder stays is
   "folder gone", as the `fstab` case of Q1000.
4. **The message.** "This folder cannot be opened now: there is no access to it, or it is in use. It stays in
   Recently Opened." in `en`, `es`, `zh-CN` and `ar` (Q948), not checked by a native speaker; the key
   `recentFolderCannotOpen`. The focus stays on the entry.
5. **Seams.** `checkRecent` and `recentStore` take an optional double of `realpath` and `stat`, for the tests of
   injected errors. The pure function `recentOpenMessage(error)` of `take-route.ts` maps each error to its message
   key, its English text and whether the entry stays.
6. **Tests.** T-PLAY-95 (injected errors), T-PLAY-96 (a real `icacls` deny on Windows, removed in a `finally`
   whose own error does not hide the error of the test), T-PLAY-97 (the messages).
7. **A known case, as built.** A looping link in place of the folder (`ELOOP`) is kept as "cannot open", not
   removed: `ELOOP` is not a code of a missing path.

## Reason

1. These are the codes of a path that does not exist. A link swap or a file in its place is no longer the folder
   that the user picked.
2. Q1001: "any other error ... keeps the entry". An unknown code is not proof that the folder is gone.
3. A parent with no access hides whether the folder exists. On Windows a drive letter that is missing, or a reader
   with no card, fails on the root with different codes, and both are a drive that is not connected.
4. Q1001 asks for a "cannot open" message; it names the two causes of Q1001.
5. The error codes of a real file system cannot all be made on one machine. The message mapping had no test.
6. On Windows 11 a deny of full access on the folder makes the native `realpath` fail with `EPERM`; a deny on the
   parent changes nothing, because Windows bypasses the check of each folder on the way.

## Open work

[open-work.md](../open-work.md)
