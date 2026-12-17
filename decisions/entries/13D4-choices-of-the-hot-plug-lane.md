# 13D4 — Choices of the hot-plug lane

**Status:** absorbed into [`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves), [`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1386; a test by hand is still owed; commit to dom/decisions-q1382; was proposed, 2026-12-02 (agent of the lane `dom/hotplug`))).

## Decision

The user decided lane C in [ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md) (Q1060 to
Q1062, Q1064). The rules are in `windows-capture.md` 7.6 and `camera-requests.md` 1.8 ("Automatic rescan"). Items 5,
6, 7 and 12 to 16 have the changes of the first review of the lane. These choices wait:

1. **The seam.** `DeviceNotifier(on_change, *, api=None, debounce_s=1.0)` in
   `skellycam/core/device_detection/device_notifications.py`. `api` holds the two `cfgmgr32` functions; None loads
   them with `ctypes`. No new dependency.
2. **The filter.** One registration for the interface class `KSCATEGORY_VIDEO_CAMERA`, the class at the end of the
   Media Foundation links of the test cameras. Not `KSCATEGORY_CAPTURE` or `KSCATEGORY_VIDEO`.
3. **The callback** schedules one call on the event loop of the server and returns 0. It reads no event data, so an
   arrival and a removal are the same signal.
4. **The quiet time** is 1.0 s: each notification starts it again, and one rescan follows a burst.
5. **The signal to the UI is a state.** The live state holds `device_changes` (the notifications counted) and
   `detected_changes` (that count at the start of the last detection that succeeded, null before the first). A UI
   rescans when they differ and its own last detection did not start at this count, also after a connect or a lost
   connection. A fresh server has null, so a UI that keeps its list across a server restart rescans once.
6. **The detection of new cameras only** is `POST /camera/detect?new_only=true`. It reuses the modes of the last
   detection result for each link with `modes_read` true and the same USB link (item 15). A camera whose modes
   were not read is read again.
7. **Start and stop.** The lifespan registers after the start-up and unregisters first at the shutdown, in a
   `finally`, on the event-loop thread (7.6 item 7).
8. **A failed registration** writes one WARNING line (7.6 item 8) and does not try again.
9. **Off Windows** nothing loads and nothing is logged at WARNING.
10. **An open camera that is unplugged.** The server adds nothing: the camera process already finds the removal
    ("device removed", the stall watch) and goes `dead`. The UI rescan closes it as Detect does (Q1079).
11. **A camera that is plugged in again** is the camera of its link (7.2). Its row went at the removal, so it comes
    back as a new row, unticked while cameras are open, with default settings (as at a manual Detect today).
12. **One detection at a time.** The endpoint holds `detect_lock`. A `new_only` request that finds the two counts
    equal runs no detection and answers the last result, so two UIs give one detection. A failed detection puts
    `detected_changes` back.
13. **Hold.** A `new_only` rescan activates no camera of a group (open ones too: a read's effect on a stream is
    [NV]), of `removed_failed`, of `closed_failures` or of item 19. Valid stored modes are kept; else `needs_detect`.
14. **One retry of a failed mode read**, in the same request, 2 s later (`RETRY_AFTER_S`); no timer. After a second
    failure the row says "Click Detect new cameras to read its modes." (English only).
15. **The USB link check.** Stored modes are reused only when `usb_link(path)` equals the `usb_link` recorded at the
    read (7.6 item 6). A firmware update that changes the mode list is not found; Detect reads it.
16. **A rescan during a recording** gets HTTP 409 from the server too, not only a wait in the UI.
17. **The UI waits** while a detection or an apply runs (`loading`), and then runs one rescan. A rescan shows no
    dialog of the recording guard, and its error shows in the error line, as for Detect.
18. **Test IDs.** T-CAP-190 to T-CAP-208 in `test_device_notifications.py`; T-REQ-140 to T-REQ-148 at the end of
    the table of 1.11.
19. **A hung mode read** holds that camera for the life of the server; a Detect may read it and clears the hold.
    Changed by Q1155, Q1156, Q1161 ([ADR-BFP7](BFP7-decisions-of-the-user-on-the-hung-camera.md)).
20. **A rescan that a recording refused runs after the stop:** a live state with a recording, and a stop answer,
    set `deviceChangesSeen` to null; a failed detection does not (T-REQ-148).

## Reason

1. Fakes on each OS. 2. Each other class gives a second notification for one camera.
3. Microsoft: handle the event "as quickly as possible", and never unregister from the callback.
4. One plug gives one or more notifications in a short time; 1 s is short for a person and longer than a burst
   [NV on the test cameras].
5. Two numbers are a state that each UI can read at any time (review D1).
7. `CM_Unregister_Notification` waits for the callbacks that run; the callback never waits for the loop, so there
   is no deadlock.
10. Two paths for one removal would race. 11. Keeping the settings of a gone camera is another lane.
13, 19. A camera that hung is never opened or revived with no act of the user (reviews D2 and 2).
14. Media Foundation can need a short time after an arrival. The review asked for a second pending mark 2 s later;
    a retry in the request gives one retry with no timer and no state.
15. Review R1.
16. Another client, such as FreeMoCap, must not read modes during a take.
20. Third review: see [the evidence](../evidence/13D4-third-review-of-the-hot-plug-lane.md).

## Alternatives rejected

- A poll of the device list each 2 s (Q1059): replaced by Q1064.
- `RegisterDeviceNotification`: it needs a window or a service handle; the server is a console process.
- A rescan in the server that pushes the camera list: a second copy of the UI rules of Detect.
- A count that only a change shows (the first build): a UI not connected at the change never rescans.

## Open work

See [open-work.md](../open-work.md): lane C.

Questions of the third review ([evidence](../evidence/13D4-third-review-of-the-hot-plug-lane.md)): answered by Q1155
and Q1158 (see item 19).
