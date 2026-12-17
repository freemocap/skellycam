# 0YV1 — Decisions of the user on the tick-to-open choices, Q1077 to Q1081

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/windows-capture.md#83-what-each-state-allows`](../../specs/windows-capture.md#83-what-each-state-allows), [`specs/windows-capture.md#113-auto-mode-at-record-start-d37`](../../specs/windows-capture.md#113-auto-mode-at-record-start-d37), 2026-12-07 (commit to dom/housekeeping-5; was accepted, 2026-12-01 (user, Q1077 to Q1081, relayed by the supervisor)).

## Decision

The user wrote: "Agree to Q1077-Q1090". Each question was worded so that "yes" accepts its recommendation. Q1077 to
Q1081 are about the lane `dom/tick-to-open` (the choices of
[ADR-6YX0](6YX0-choices-of-the-tick-to-open-lane.md), lane B of
[ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)):

1. **Q1077.** Each tick and untick is sent as its own change, one request at a time. Quick ticks made while a request
   runs join into the next one. The last state clicked always wins. A 409 is sent again about a second later (at the
   next live state). Any other failure is shown and not retried.
2. **Q1078.** A tick never reopens a `failed` or `dead` (wedged) camera. An untick then a tick brings it back still
   failed. The close and reopen of all cameras when no spare place is left does not reopen it either. Only "Update
   Cameras" (an explicit retry) reopens it.
3. **Q1079.** "Detect while cameras are open: a camera whose number or name changed is updated at once without a
   reopen; a camera Detect no longer finds is closed and shown unticked."
4. **Q1080.** A group takes 4 cameras that were not in it when it opened, with no change to the others. A place is not
   given back at an untick. A fifth new camera closes and reopens all cameras once. "Close All" and a new connect
   reset the count.
5. **Q1081.** The warning line "No spare camera place was left: each camera opened again." in the warning colour. The
   next tick, Detect or close clears it.

`camera-requests.md` 1.8 and 1.9 and `windows-capture.md` 8.3 and 11.3 cite these as [U Qn].

## Reason

The decisions of the user of 2026-12-01.
