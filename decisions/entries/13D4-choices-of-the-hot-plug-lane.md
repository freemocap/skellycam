# 13D4 — Choices of the hot-plug lane

**Status:** proposed, 2026-12-02 (agent of the lane `dom/hotplug`; the user did not decide these points).

## Decision

The user decided lane C in [ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md): a rescan
through `CM_Register_Notification` with no poll, and Detect as the only way when the registration fails (Q1064);
the modes of new cameras only (Q1060); a new camera unticked while cameras are open (Q1061); no rescan during a
recording (Q1062). The rules are in `windows-capture.md` 7.6 and `camera-requests.md` 1.8 ("Automatic rescan").
Items 5, 6, 7 and 12 to 16 have the changes of the first independent review of the lane. These choices wait:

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
   rescans when they differ and its own last detection did not start at this count. Thus a UI that connects after
   a plug, or after a lost connection, rescans. A fresh server has `detected_changes` null, so a UI that keeps its
   list across a server restart rescans once.
6. **The detection of new cameras only** is `POST /camera/detect?new_only=true`. It reuses the modes of the last
   detection result for each link with `modes_read` true and the same USB link (item 15). A camera whose modes
   were not read is read again.
7. **Start and stop.** The lifespan registers after the start-up and unregisters first at the shutdown, in a
   `finally`, on the event-loop thread. `stop` cancels a quiet time and holds the `ctypes` callback until the
   unregister returns; a second `stop` finds no handle.
8. **A failed registration** (a load error or a code other than 0) writes one WARNING line, "Device notifications are
   off (<reason>): use Detect to find a camera that is plugged in or out.", and does not try again.
9. **Off Windows** nothing loads and nothing is logged at WARNING.
10. **An open camera that is unplugged.** The server adds nothing: the camera process already finds the removal
    ("device removed", the stall watch) and goes `dead`. The UI rescan closes it as Detect does (Q1079).
11. **A camera that is plugged in again** is the camera of its link (`camera_id`, `windows-capture.md` 7.2). Its row
    went at the removal, so it comes back as a new row: unticked while cameras are open (Q1061), with the default
    settings, because the stored settings go with the row (as at a manual Detect today).
12. **One detection at a time.** The endpoint holds `detect_lock`. A `new_only` request that finds the two counts
    equal runs no detection and answers the last result, so two UIs give one detection. A failed detection puts
    `detected_changes` back.
13. **Hold of failed cameras.** A `new_only` rescan does not activate a camera that the session holds as `failed`,
    `dead`, in `removed_failed` or in `closed_failures`. It is listed with `modes_read` false and `needs_detect`
    true. Only Detect or "Update Cameras" reads it.
14. **One retry of a failed mode read.** The same `new_only` request reads a new camera whose read failed one more
    time after 2 s (`RETRY_AFTER_S`). No timer and no second retry. After a second failure the row says "Click
    Detect new cameras to read its modes." (English only).
15. **The USB link check.** Stored modes are reused only when `usb_link(path)` equals the `usb_link` recorded at the
    read; a camera with a serial number has one link on each port, so a move to a USB 2 port is read again. A
    firmware update that changes the mode list is not found; Detect reads it.
16. **A rescan during a recording** gets HTTP 409 from the server too, not only a wait in the UI.
17. **The UI waits** while a detection or an apply runs (`loading`), and then runs one rescan. A rescan shows no
    dialog of the recording guard, and its error shows in the error line, as for Detect.
18. **Test IDs.** T-CAP-190 to T-CAP-204 in `skellycam/tests/capture/test_device_notifications.py`; T-REQ-140 to
    T-REQ-146, at the end of the table of 1.11, so that the rows of another lane after T-REQ-127 do not conflict.

## Reason

1. Each rule above the OS call runs with a fake on each OS.
2. Each other class gives a second notification for one camera and adds nothing that Media Foundation lists.
3. Microsoft: handle the event "as quickly as possible", and never unregister from the callback.
4. One plug gives one or more notifications in a short time; 1 s is short for a person and longer than a burst
   [NV on the test cameras].
5. A count that the UI must see change is lost when no UI is connected; two numbers are a state that each UI can
   read at any time (review D1).
7. `CM_Unregister_Notification` waits for the callbacks that run; the callback never waits for the loop, so there
   is no deadlock.
10. Two paths for one removal would race.
11. Keeping the settings of a gone camera needs a change of the stored settings, which is not in this lane.
12. Two UIs see the same live state at about the same time.
13. A wedged Kiyo Pro that drops off USB and comes back would else be activated with no action of the user, which
    only a manual Detect did before (review D2).
14. Media Foundation can need a short time after the arrival; a retry in the request needs no timer and no state
    (review D4 asked for a second pending mark about 2 s later; this gives the same one retry with less code).
15. Review R1.
16. Another client, such as FreeMoCap, or a UI with a late state, must not read modes during a take.

## Alternatives rejected

- A poll of the device list each 2 s (Q1059): replaced by Q1064.
- `RegisterDeviceNotification`: it needs a window or a service handle; the server is a console process.
- A rescan in the server that pushes the camera list: it would need a second copy of the UI rules of Detect.
- A new websocket message type, and a count that only a change of the count shows (the first build): a UI that is
  not connected at the change never rescans.

## Open work

See [open-work.md](../open-work.md): lane C.
