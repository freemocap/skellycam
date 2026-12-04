# 0TSX — Decision of the user on the order of the close dict, Q1176

**Status:** absorbed into [`specs/unix-capture.md#42-shared-changes-step-7s`](../../specs/unix-capture.md#42-shared-changes-step-7s), 2026-12-04 (commit to dom/close-dict-order; was accepted, 2026-12-04 (user, Q1173 to Q1177 of 2026-12-04, relayed by the supervisor; commit to dom/close-dict-order)).

## Decision

Q1176, the question that the user saw, word for word:

> Q1176 - Close report order: the camera loop builds its close report just before the decode stage stops, so the
> last report can miss one decode; a forced-order test proves it. Stop the decode stage first?

The recommendation with it, word for word: "Yes, test-first with a design review. Until then the fixed test can
still fail, rarely."

The answer of the user, his words, 2026-12-04: "Q1173-1177 agree". "Agree" accepts the recommendation.

The rule: at the close, the camera loop stops the decode stage, then builds the close dict. The user did not decide
the place of the stop after the close of the source: that is a choice of the lane
([ADR-X6JW](X6JW-choices-of-the-close-dict-order-lane.md) item 2).
Thus the close dict holds the final `decoded_by_skellycam` of the open. The build was test-first, after a design
review and its independent review, as the recommendation said. That was a one-off step, not a rule that stays.

[`unix-capture.md`](../../specs/unix-capture.md) 4.2 item 2 states the rule, and its rows T-UNX-111 and T-UNX-112
test it. The details that the user did not decide are in
[ADR-X6JW](X6JW-choices-of-the-close-dict-order-lane.md) (proposed). This answers the open question of
[ADR-8QBW](8QBW-choices-of-the-t-unx-71-lane.md).

## Reason

The user decided. Before the change, the close dict could miss one decode: the loop built it while the decode stage
still ran ([ADR-8QBW](8QBW-choices-of-the-t-unx-71-lane.md), Consequences).
