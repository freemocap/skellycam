# ZBR3 — Decision of the user: after a ring fails to close, the reopen and Close All work, and the ring warning stays (Q1174)

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), 2026-12-04 (commit to dom/ring-close-ui; was accepted, 2026-12-04 (user, Q1174 of 2026-12-04, relayed by the supervisor)).

## Decision

The answer of the owner, his words, 2026-12-04: "Q1173-1177 agree".

The question that he saw, word for word:

> Q1174 - After a ring fails to close: Close All answers with an error (your Q1152), so "reopen all cameras" fails
> with a generic error and no reopen, and the Close All button stays disabled. Both were found by reading the code,
> not seen in the app. Fix both in a lane, with the ring warning staying until a restart or lost server?

The recommendation that he saw, word for word: "Yes."

Thus:

1. A lane fixes the reopen of all cameras (no spare place, Q1055) after its own close answers with an error.
2. A lane fixes the Close All button, so that it does not stay disabled after a close that answers with an error.
3. The warning `ring_not_closed` of the camera list stays until a restart of SkellyCam or a lost server. A later
   apply answer does not clear it. This answers the question of item 3 of
   [ADR-VV21](VV21-choices-of-the-ring-warning-and-bundled-font-lane.md).

Q1152 and Q1151 do not change: `DELETE /camera/group/close/all` still answers 500 after a ring failure
(`host-api.md` 6). The lane changes only the UI. The rules of the lane are in
[ADR-W5TP](W5TP-choices-of-the-ring-close-ui-lane.md).

## Reason

The user decided.
