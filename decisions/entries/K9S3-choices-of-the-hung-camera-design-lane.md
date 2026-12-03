# K9S3 — Choices of the hung-camera design lane

**Status:** proposed, 2026-12-03 (agent of the lane `dom/hung-camera`; the user did not decide these points).

## Decision

The user decided Q1150, Q1155, Q1156 and Q1158 in
[ADR-BFP7](BFP7-decisions-of-the-user-on-the-hung-camera.md). The rules are in `windows-capture.md` 7.6 items 3, 4,
12 and 15 to 19, and in `camera-requests.md` 1.8 ("Automatic rescan"). These choices of the lane wait:

1. **The field `hung`.** `CameraDeviceInfo` gets `hung` (default false). The row of a camera that hung in a rescan
   has `needs_detect` true, as Q1155 says, and also `hung` true. The UI shows the text of a hung camera, "This
   camera stopped responding. Unplug it and plug it in again, or restart SkellyCam." (`cameraHung`, English
   only), in place of the `needs_detect` line, because a Detect does not read it (Q1156). `deviceRowNote` gives the
   line.
2. **The bounds of one request.** One more pass for a hang and one retry of a failed read (7.6 item 14), never more.
   A second hang in the same request holds that camera too and answers HTTP 500.
3. **A first hang in a Detect** follows Q1155: the camera is held, one more pass runs, and the Detect answers 200.
4. **A replug.** The callback of the device notifications reads the action and, for a removal, the symbolic link of
   the event data (this changes item 3 of [ADR-13D4](13D4-choices-of-the-hot-plug-lane.md): before, it read no
   event data). A removal of the link of a hung camera releases it. A detection whose device list does not hold the
   camera releases it too. A camera that drops off USB by itself counts as a replug.
5. **After a release** the camera is a camera with no stored modes: the next rescan reads it one time. If it hangs
   again, it is held again.
6. **The detection of an apply request** passes the stored result as `known` (so it reads only the cameras that the
   result does not hold), `held_camera_ids()` as the hold, and follows the hang rule of 7.6 item 16. It does not
   change `detected_changes`.
7. **An apply never opens a hung camera**, also with `retry_camera_ids`: the camera stays closed, and the answer has
   the warning `camera_hung`. The UI disables and unticks the checkbox of a hung row.
8. **An apply that needs a detection during a take** gets HTTP 409 before the detection.
9. **The scope of the lock.** A path holds `detect_lock` only for its detection passes and the write of the stored
   result. It never holds it while a camera opens or closes, while a take starts or stops, or while it waits for a
   flag. A record start, a stop, a close and an exposure search never take it. A `new_only` request checks for a
   recording again after it gets the lock. The device list after a failed start (`modes=False`) and certify take
   no lock.
10. **Test IDs.** T-CAP-245 to T-CAP-254 in `test_device_notifications.py`; T-REQ-149 to T-REQ-151 at the end of the
    table of 1.11. T-CAP-196, T-CAP-207 and T-CAP-208 change. T-CAP-209 and T-CAP-235 to T-CAP-239 are not used,
    because the branch `dom/host-api-1` uses T-CAP-210 to T-CAP-234.

## Reason

1. Q1155 asks for `needs_detect`; Q1156 makes a Detect skip the camera. A row that asks for a Detect that cannot
   help sends the user in a loop.
2. Each pass after a hang costs one hang limit (5 to 7 s). Two hangs in one request are rare; a bound keeps the
   request short.
3. One rule for each path (Q1158). Before, a first hang in a Detect lost the result of each other camera.
4. One replug within the quiet time of 1 s gives one rescan, and in that rescan the camera is present: a device list
   alone never sees the removal. The removal event does. The OS cannot tell a drop-off by itself from a replug.
6. The same hold and the same hang rule as the rescan, so that only an act of the user reads a held camera.
7. An open activates the source and reads its native types (6.3): that is a mode read. Q1156 says that only a
   replug or a restart lets it be read again.
8. The rule of Q1062: no client reads modes during a take. Before, the apply ran its detection before its recording
   check.
9. A lock that is held while a camera opens would make a rescan wait for each open; a lock taken by a record start
   could make a take wait for a hung detection child.

## Alternatives rejected

- A release of the hold after a time: it revives a camera with no act of the user.
- A release by the device list only: see reason 4.
- A Detect that reads a hung camera on a second press: Q1156 rules it out.
- A refusal of the whole apply request (HTTP 422) for a hung camera: the other ticked cameras would not open.

## Not repeated

- `detect_media_foundation_cameras` applies `hold` only when `known` is not None. A Detect with a hold and no
  `known` needs that condition changed.

## Open work

See [open-work.md](../open-work.md): lane C.
