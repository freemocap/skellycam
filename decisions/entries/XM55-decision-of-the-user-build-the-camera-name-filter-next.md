# XM55 — Decision of the user: build the camera-name filter next (Q1197)

**Status:** done, 2026-12-04 (commit to dom/name-filter; was accepted, 2026-12-04 (user, Q1197; relayed by the
supervisor)).

## Decision

The question that the owner saw for Q1197, word for word: "Build the name filter next: Do I start a lane now that
builds the spec 9.4 camera-name filter, test-first, ahead of the other queued follow-ups? Until it lands, no
skellycam report should go to a public issue without a person looking at the camera names." The recommendation
that he saw, word for word: "Yes. It is the only known path for private data into a public report." His word on
2026-12-04: "yes".

Thus a lane builds the camera-name rule and filter of [`specs/certify.md`](../../specs/certify.md) 9.4 (Q628),
test first, before the other queued follow-ups. Until the lane merges, a person looks at the camera names of each
skellycam report before it goes to a public issue.

## Reason

A read-only audit of 2026-12-04 found that the code still had the old name cleaning of draft 3 (steps 1 to 5). The
camera name was the only path for private data (a path, an email, a user name or a host name inside a word, a
device id) into a public report.

## Consequences

The lane `dom/name-filter` builds the rule. Its choices are in
[ADR-51AH](51AH-choices-of-the-camera-name-filter-lane.md) (proposed). The action is complete in the commits of
that lane, so the status is `done`. The interim check of the camera names stays in
[open-work.md](../open-work.md) until the merge.
