# 6YX0 — Choices of the tick-to-open lane

**Status:** proposed, 2026-12-01 (agent of the lane `dom/tick-to-open`; the user did not decide these points).

## Decision

The user decided lane B in [ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md) (musts 1, 5
and 6, Q1052 to Q1056, Q1061), and the first choices of this lane in
[ADR-0YV1](0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md) (Q1077 to Q1081). Lane B is built:
`camera-requests.md` 1.8 and 1.9, `windows-capture.md` 5.2, 8.3 and 11.3. These further choices wait:

1. **How the last tick wins (Q1077).** A tick while cameras are open puts the camera in a pending list, and
   `selectionRequest` builds a request only from that list. A camera is in the group by the last answer of an apply
   request for it, until a live state agrees; else by the live state. An answer to a request that started before
   the last close of all cameras changes nothing. During a recording the pending list waits. A detection blocks the
   requests as an apply does, and a tick made during it stays.
2. **The row texts** "Opening…" and "Closing…", only while the change waits or its request runs, or, for an open,
   while the camera is `starting` or `waiting`. They and the warning line of Q1081 are polite live regions that
   stay mounted.
3. **The spare places.** A spare status has the state none, and the main process keys it to the new camera ID. A new
   camera gets its restore record and the identity of its restore file before it starts (`unix-capture.md` 4.7.1).
4. **A failed camera at the reopen of all cameras (Q1078).** The UI keeps a list of the cameras that the reopen left
   closed, until the user closes all cameras or the server is lost. Each stays ticked and failed, with its failure
   text, else "failed"; "Update Cameras" retries it, and no other apply sends it. The warning line names it:
   "Camera 3 · Razer Kiyo Pro had failed: it stays closed. Update Cameras opens it again."
5. **At Q1053** the request holds each camera of the group with its applied config at 30 fps, as a pick of the rate
   (2.8): an edit that the user did not apply does not go. A `failed` or `dead` camera of the group goes too, at
   30 fps; the server leaves it closed.
6. **The checkbox during a recording** has the reason "Stop the recording first" as a hover tooltip of the layer,
   named by `aria-describedby`.
7. **Test IDs.** T-REQ-110 to T-REQ-125 and T-CAP-180 to T-CAP-185. T-REQ-115 mounts a `CameraGridCell` in the page
   `camera-list`. The fake source counts its set calls in a shared value, so a test in camera processes sees them.

## Reason

1. A live state can come after a response and still show the old group; an echo request would clear the group
   warnings and stop the watch of the fall back to 30 fps (`camera-requests.md` 2.4a items 5 and 7).
3. Keys of other cameras cannot be moved in a camera process that runs.
4. A close of all cameras ends the group and its failures; the server cannot remember them.
5. The server counts a `failed` camera with its stored rate: without it the request mixes 30 and 60 fps (HTTP 422).

## Alternatives rejected

1. A level diff of the list and the live group: it sends echoes and needs a guard against a loop after a failure.
4. The failed camera unticked after the reopen, with a later tick as a new open: against Q1078.
