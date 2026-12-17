# 6YX0 — Choices of the tick-to-open lane

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#28-ui`](../../specs/camera-requests.md#28-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), [`specs/windows-capture.md#52-lockstep-gate-with-a-push-source-d26`](../../specs/windows-capture.md#52-lockstep-gate-with-a-push-source-d26), [`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves), [`specs/windows-capture.md#113-auto-mode-at-record-start-d37`](../../specs/windows-capture.md#113-auto-mode-at-record-start-d37), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The user decided lane B in [ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md) (musts 1, 5
and 6, Q1052 to Q1056, Q1061), and the first choices of this lane in
[ADR-0YV1](0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md) (Q1077 to Q1081). Lane B is built:
`camera-requests.md` 1.8 and 1.9, `windows-capture.md` 5.2, 8.3 and 11.3. Not built: the "shown unticked" part of
Q1079; the list drops the row of a camera that Detect no longer finds (open-work.md). These further choices wait:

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
4. **A failed camera at the reopen of all cameras (Q1078).** The server holds the memory: the close of all groups
   keeps the state and failure of each `failed` or `dead` camera, and the connect of the reopen sends the flag
   `carry_failures`, so that the server puts those cameras into the new group in that state, with no process, each
   in a spare status (`windows-capture.md` 11.3). One flag and the server memory, not one combined request: the
   close and the connect of the UI stay. The camera manager writes the memory at its close, also for a camera that
   was unselected while failed, which the new group keeps in the unselect state; the group makes one spare status
   more for each carried camera. Close All then Connect stays a new start, as before this lane. The warning line
   names each such camera: "Camera 3 · Razer Kiyo Pro had
   failed: it stays closed. Update Cameras opens it again."
5. **At Q1053** the request holds each camera of the group with its applied config at 30 fps, as a pick of the rate
   (2.8): an edit that the user did not apply does not go. A `failed` or `dead` camera of the group goes too, at
   30 fps; the server leaves it closed.
6. **The checkbox during a recording** has the reason "Stop the recording first" as a hover tooltip of the layer,
   named by `aria-describedby`.
7. **Test IDs.** T-REQ-110 to T-REQ-127 and T-CAP-180 to T-CAP-186. T-REQ-115 mounts a `CameraGridCell` in the page
   `camera-list`. The fake source counts its set calls in a shared value, so a test in camera processes sees them.

## Reason

1. A live state can come after a response and still show the old group; an echo request would clear the group
   warnings and stop the watch of the fall back to 30 fps (`camera-requests.md` 2.4a items 5 and 7).
3. Keys of other cameras cannot be moved in a camera process that runs.
4. A memory in the UI was lost at a late live state, a reload and a lost server (two reviews); the server keeps
   the rest of the failure state. The flag lets Close All then Connect stay a new start (Q1080).
5. The server counts a `failed` camera with its stored rate: without it the request mixes 30 and 60 fps (HTTP 422).

## Alternatives rejected

1. A level diff of the list and the live group: it sends echoes and needs a guard against a loop after a failure.
4. The failed camera unticked after the reopen, with a later tick as a new open: against Q1078. A list in the UI:
   it leaked (see the reason). One server request for the close and the connect: larger, and the reopen logic of
   the UI would move to the server.
