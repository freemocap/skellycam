# YNB3 — Decisions of the user on the sidebar after a window grow, Q1167 and Q1169

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), 2026-12-03 (commit to dom/ui-small-3; was accepted, 2026-12-03 (user, Q1167 and Q1169 of 2026-12-03, relayed by the supervisor; commit to dom/ui-small-3)).

## Decision

The question that the user saw, as the supervisor relayed it (the supervisor left out a part, at "..."):

> Sidebar after the window shrinks and grows: if a small window forces the sidebar down to its 160 px minimum, it
> stays at 160 px when the window grows back; the width you had before is lost. ... Keep this?

The recommendation with it: yes. The user then asked how wide the sidebar starts. The answer that he got: about
29 % of the window, 369 px at 1280 px, because the defaults 24 and 60 are scaled.

The answer of the user, word for word, 2026-12-03: "ok, so when the window is sized back up, once the sidebar can
be over 160px, it shoud revert to being ~29% above that size".

So the user did not keep the stay-at-minimum rule of
[ADR-60YZ](60YZ-choices-of-the-boxes-and-camera-list-lane.md) item 7.

Q1169, the question that the user saw, word for word:

> Sidebar after the window grows back: I read your answer as "it returns to the share it had before it was forced
> to 160 px", which is about 29 % by default, or the width you had dragged it to. Is that right? The other reading
> is that it always returns to 29 %, even if you had dragged it elsewhere.

The recommendation with it, word for word: "Yes, the share it had before."

The answer of the user, his word, 2026-12-03: "agree".

## Reason

The user decided.
