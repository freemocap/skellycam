# 73MF — Decision of the user on the certify close step after a ring that does not close, Q1154

**Status:** absorbed into
[`specs/certify.md#361-rules-of-the-rows`](../../specs/certify.md#361-rules-of-the-rows),
[`specs/host-api.md#6-close-at-exit-u-q1129`](../../specs/host-api.md#6-close-at-exit-u-q1129),
2026-12-03 (commit to dom/certify-close; was accepted, 2026-12-03 (user, Q1154; relayed by the supervisor)).

## Decision

On 2026-12-03 the user wrote "agree" to the recommendation of Q1154. The question and the recommendation, as he
saw them:

1. **Q1154.** "Certify after a ring that does not close: with the host-API lane, a ring-close failure makes
   certify's close step raise, and the report rows after it are skipped. Before, that failure was only logged.
   Should the close step keep its remaining rows and then raise?" Recommendation: "Yes. A report with the rows is
   more use than one cut short. It is a small follow-up with its own test, built after the lane merges." Agreed.

## Reason

The host-API lane made a ring failure at the close of a group raise `CamerasNotClosed` (Q1152,
[ADR-7YBD](7YBD-decisions-of-the-user-on-the-first-public-api-lane.md) item 14). The close step of certify then
stopped before its rows. The proposed design is
[ADR-VV36](VV36-choices-of-the-rows-of-a-close-that-did-not-close.md).
