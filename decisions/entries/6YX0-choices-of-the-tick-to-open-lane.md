# 6YX0 — Choices of the tick-to-open lane

**Status:** proposed, 2026-12-01 (agent of the lane `dom/tick-to-open`; the user did not decide these points).

## Decision

The user decided lane B in [ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md) (musts 1, 5
and 6, Q1052 to Q1056, Q1061). Lane B is built: `camera-requests.md` 1.8 and 1.9, `windows-capture.md` 5.2, 8.3 and
11.3. The lane made these further choices:

1. **A tick is an event, not a state to reach.** A tick or an untick while cameras are open puts the camera in a
   pending list. `selectionRequest` builds a request only from that list. A stale live state therefore cannot send a
   camera again: an echo request would clear the group warnings and stop the watch of the fall back to 30 fps
   (`camera-requests.md` 2.4a items 5 and 7).
2. **One request at a time.** Nothing goes while an apply request of the UI or a detection runs; the ticks that come
   meanwhile go in one request when it ends. A request that gets HTTP 409 goes back to the pending list and is sent at
   the next live state, not at once (no loop during a fall back). Any other failure is not sent again. During a
   recording the pending list waits.
3. **The last tick wins.** A camera is in the group by the last answer of an apply request for it, until a live state
   agrees; else by the live state. A second click while the first change is sent goes in the next request.
4. **The row texts** "Opening…" and "Closing…", only while the change waits or its request runs, or, for an open,
   while the camera is `starting` or `waiting`. They and the line of item 7 are polite live regions.
5. **An untick and a tick of a `failed` or `dead` camera bring it back in that state**, with its failure and no new
   process. Only `retry_camera_ids` opens it again (`windows-capture.md` 8.3). Before, an unselect and a select
   reopened any camera.
6. **The spare places.** A spare status has the state none. The main process keys it to the new camera ID. A status
   that a camera took stays with that camera after an unselect, so a group takes at most 4 new cameras. A new camera
   gets its restore record and the identity of its restore file before it starts (`unix-capture.md` 4.7.1).
7. **A group with no spare place.** The warning is the line "No spare camera place was left: each camera opened
   again." in the warning colour. The reopen of all cameras leaves out each ticked `failed` or `dead` camera and
   unticks it; the line names it: "Camera 3 · Razer Kiyo Pro had failed: it stays closed and is unticked." The next
   tick, detection or close clears the line. A new group has no memory of the failure, so a later tick of that
   camera is a new open, as Connect after a close.
8. **At Q1053** the request holds each camera of the group with its applied config at 30 fps, as a pick of the rate
   (2.8): an edit that the user did not apply does not go. A `failed` or `dead` camera of the group goes too, at
   30 fps; the server leaves it closed.
9. **After a detection while cameras are open**, the UI sends a camera of the group with a new number or name at
   once (item 18 of [ADR-B4CD](B4CD-choices-of-the-second-ui-review-lane-a.md)), and closes a camera of the group
   that the detection no longer lists.
10. **The checkbox during a recording** has the reason "Stop the recording first" as a hover tooltip of the layer,
    named by `aria-describedby`.
11. **Test IDs.** T-REQ-110 to T-REQ-120 and T-CAP-180 to T-CAP-185. T-REQ-115 mounts a `CameraGridCell` in the page
    `camera-list`. The fake source counts its set calls in a shared value, so a test in camera processes sees them.

## Reason

1. A live state can come after a response and still show the old group.
2. A fall back holds `request_runs` for up to 30 s; a resend at once would send many requests.
3. The live state is sent each second only when it changes, so it can be older than an answer.
5. The Kiyo Pro wedge rule (`windows-capture.md` 8.2): with tick-to-open, two clicks would reopen a wedged camera.
6. Keys of other cameras cannot be moved in a camera process that runs. A spare status that a camera released could
   be in use by its old process.
7. A close of all cameras ends the group and its failures, and a connect has no retry list: else a tick would open
   a wedged camera again.
8. The server counts a `failed` camera with its stored rate: without it the request mixes 30 and 60 fps (HTTP 422).

## Alternatives rejected

1. A level diff of the list and the live group: it sends echoes and needs a guard against a loop after a failure.
6. Spare statuses given back at an unselect: a camera selected again would need a place that can be gone.
7. The failed camera kept ticked with its failure after the reopen: the new group has no status for it, so the UI
   would need its own store of failures outside a group.
