# YK71 — Decision of the user on the number of the camera row, Q1157

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), 2026-12-03 (commit to dom/ui-small-3; was accepted, 2026-12-03 (user, Q1157 of 2026-12-03, relayed by the supervisor; commit to dom/ui-small-3)).

## Decision

Q1157 asked what the camera row of the sidebar shows when the row is narrow. The answers of the user, in his
words, in their order:

1. "shorten to Cam x when the row is narrow, then yes, drop the name and keep the number."
2. "Actually, for 1157 - just use Cam x instead of Camera x always"

The second answer replaces the width rule of the first answer: the row shows the number as "Cam <n>" at each
width. The rest of the first answer stays: when the row is too narrow, the row drops the name and keeps the number.
The supervisor relayed the second answer as a change of the first. How the row gives way between these two states
is a choice of the lane, in item 5 of [ADR-60YZ](60YZ-choices-of-the-boxes-and-camera-list-lane.md) (proposed).

## Reason

The user decided.
