# Z9JN — Decision of the user on Q1007 (a drive root that exists but cannot be read)

**Status:** absorbed into [`specs/player.md#510-recently-opened-folders-agent-41`](../../specs/player.md#510-recently-opened-folders-agent-41),
2026-11-30 (commit to dom/player-recent-drive-message; was accepted, 2026-11-30 (user, Q1007; the supervisor asked
the question and relayed the answer; commit to dom/player-recent-drive-message)).

## Decision

The user wrote on 2026-11-30: "Agree to Q1006-Q1008". Q1007, in the words of the supervisor: "Give a drive root that
exists but cannot be read its own message, such as "The drive of this folder cannot be read now: it may have no
media, be locked, or deny access. It stays in Recently Opened."? Recommend yes. It avoids guessing between an empty
reader and a locked drive." "Yes" accepts the recommendation.

1. A Windows drive root that exists but cannot be read gets its own outcome and its own message: "The drive of this
   folder cannot be read now: it may have no media, be locked, or deny access. It stays in Recently Opened."
2. The entry stays in the list.

This replaces the "cannot open" of [ADR-G16H](G16H-decision-of-the-user-on-q1004.md) item 2 for an error on the
drive root; "drive not connected" for a root that is not there (G16H item 1) stays. [`player.md`](../../specs/player.md)
5.10 states the rule. The details that the user did not decide are in
[ADR-4DP0](4DP0-choices-of-the-recently-opened-errors-lane.md) (proposed).

## Reason

The words of the user, above. Node gives one code (`UNKNOWN`) for an empty reader and for a locked drive, so one
message that names both causes is true for each.

## Open work

[open-work.md](../open-work.md)
