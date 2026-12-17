# K9S3 — Choices of the hung-camera design lane

**Status:** absorbed into [`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves), [`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1387; commit to dom/decisions-q1382; was proposed, 2026-12-03 (agent of the lane `dom/hung-camera`))).

## Decision

The user decided Q1150, Q1155, Q1156 and Q1158 to Q1163 in
[ADR-BFP7](BFP7-decisions-of-the-user-on-the-hung-camera.md). The rules are in `windows-capture.md` 7.6 items 3 to
5, 12, 13 and 15 to 19, and in `camera-requests.md` 1.8 ("Automatic rescan"). These choices of the lane wait:

1. **The field `hung`.** `CameraDeviceInfo` gets `hung` (default false), true while the camera is in
   `hung_camera_ids`. `needs_detect` of that row is true in a rescan answer (Q1155) and in the stored result of an
   apply detection, false in a Detect answer. The UI key is `cameraHung` (English only); `deviceRowNote` gives the
   line. The lane reads Q1159 so: its text applies while the camera is in `hung_camera_ids`; after the camera
   leaves and comes back (Q1161), its row is the ordinary "needs Detect" row.
2. **The bounds of one request.** One more pass for a hang and one retry of a failed read (7.6 item 14), never more.
   A second hang in the same request holds that camera too and answers HTTP 500.
3. **How a replug is found** (Q1161 decides what it does). The callback reads the action and, for a removal, the
   symbolic link, bounded by `EventDataSize` (this changes item 3 of
   [ADR-13D4](13D4-choices-of-the-hot-plug-lane.md): before, it read no event data). A removal of the link of a hung
   camera, or a detection that succeeds and whose device list does not hold it, moves it to a second set,
   `released_camera_ids`, which `held_camera_ids()` holds. A failed detection, a `modes=False` list and a removal
   before the camera is hung release nothing. In one request the hung camera is added first, then the list release
   applies. The camera leaves the set when a Detect reads it or an apply attempts to open it.
4. **The detection of an apply request** passes the stored result as `known`, `held_camera_ids()` as the hold, and
   follows the hang rule of 7.6 item 16. It does not change `detected_changes`.
5. **The warning of Q1160** has the kind `camera_hung` and the text of 7.6 item 19. It also covers a camera that
   hung in the detection of the same request. A request with no group that selects only hung cameras gets 422.
6. **The order of an apply (the mechanism of Q1162).** For an existing group, the 409 checks of the take and of
   `request_runs` run, and `request_runs` is set, before the wait for `detect_lock`; a record start then refuses.
   These checks move out of `_check_request`, which would else refuse the flag of its own request. The group goes
   into `flagged` in the same step as the flag, with no `await` between, so the `finally` clears it on each exit.
   The request records `closes` before the wait, for each path, and answers 409 after its detection if a close came.
7. **The scope of the lock.** A path holds `detect_lock` only for its detection passes and the writes of the stored
   result and of the two sets. It never holds it while a camera opens or closes, while a take starts or stops, or
   while it waits for a flag. A record start, a stop, a close and an exposure search never take it. A `new_only`
   request checks for a recording again after it gets the lock. The `modes=False` list and certify take no lock.
8. **No default tick for a row with `needs_detect`.** With no group, such a row is unticked unless the list holds a
   tick of the user; a hung row is unticked in each case. This also changes the default of the other rows with
   `needs_detect` (7.6 items 13 and 14): before, a stored tick or the default ticked them.
9. **Test IDs.** T-CAP-245 to T-CAP-260 in `test_device_notifications.py`; T-REQ-149 to T-REQ-151 at the end of the
   table of 1.11. T-CAP-196, T-CAP-207 and T-CAP-208 change. `dom/host-api-1` uses T-CAP-210 to T-CAP-234.

## Reason

1. One flag tells the UI which line to show; `needs_detect` keeps the meaning that Q1155 gave it in a rescan.
2. Each pass after a hang costs one hang limit (5 to 7 s). Two hangs in one request are rare; a bound keeps the
   request short.
3. One replug within the quiet time of 1 s gives one rescan, and in that rescan the camera is present: a device list
   alone never sees the removal. The removal event does. A second set keeps the camera held from the rescans, so
   item 13 of ADR-13D4 ("a wedged Kiyo Pro that drops off USB and comes back ... is not activated") and its reason
   ("never opened or revived with no act of the user") stay true for a hung camera (independent design review,
   finding 1). The bounded read keeps the callback inside the data that Windows gives.
4. The same hold and the same hang rule as the rescan, so that only an act of the user reads a held camera.
5. A warning item is the form of each other refusal of one camera in an apply answer (for example
   `camera_not_retried`).
6. Today the recording check runs after the detection, so a take can start while the apply waits for the lock
   (review finding 2), and a close during that wait is found only for a new group (finding 4).
7. A lock that is held while a camera opens would make a rescan wait for each open; a lock taken by a record start
   could make a take wait for a hung detection child.
8. The stored settings of a camera go while it is absent, so a released camera comes back with the default tick,
   and one Connect would open it with no read (second design review). A tick of the user in the list is an act of
   the user.

## Alternatives rejected

- A release that frees the camera fully, so the next rescan reads it: the first draft of this entry. Each
  drop-off, hub reset or vendor-tool restart would give one more hang read with no act of the user (review
  finding 1).
- A release after a time: it revives a camera with no act of the user. A release by the device list only: reason 3.
- A refusal of the whole apply request (HTTP 422) for a hung camera: the other ticked cameras would not open.

## Open work

See [open-work.md](../open-work.md): lane C.
