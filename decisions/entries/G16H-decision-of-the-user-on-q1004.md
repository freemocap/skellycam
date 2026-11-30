# G16H — Decision of the user on Q1004 (a Windows drive root that cannot be read)

**Status:** absorbed into [`specs/player.md#510-recently-opened-folders-agent-41`](../../specs/player.md#510-recently-opened-folders-agent-41),
2026-11-30 (commit to dom/player-recent-root; was accepted, 2026-11-30 (user, Q1004; the supervisor asked the
question and relayed the answer; commit to dom/player-recent-root)).

## Decision

The user wrote on 2026-11-30: "Q1004 yes". The question, in the words of the supervisor: "when a Windows drive root
cannot be read for a reason other than "not there" (a BitLocker-locked drive, no permission on the root), show
"cannot open" instead of "drive not connected"? Recommend yes." The earlier wording added: "The entry is kept either
way; only the message differs."

1. On Windows, a Recently Opened entry is "drive not connected" only when its drive root is not there.
2. Each other error on the drive root, for example a drive that BitLocker locked or no permission on the root, is
   "cannot open".
3. The entry stays in the list in both cases; only the message differs.

This replaces the Windows root sentence of item 3 of
[ADR-4DP0](4DP0-choices-of-the-recently-opened-errors-lane.md), which said that an error of any kind on the root is
"drive not connected". [`player.md`](../../specs/player.md) 5.10 states the rule. Which codes are "not there", and the
codes that were not measured, are in ADR-4DP0 (proposed).

## Reason

The words of the user, above. A locked drive or a root with no permission is connected; "connect it" would be the
wrong advice.

## Open work

[open-work.md](../open-work.md)
