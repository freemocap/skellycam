# 13D4 — Choices of the hot-plug lane

**Status:** proposed, 2026-12-02 (agent of the lane `dom/hotplug`; the user did not decide these points).

## Decision

The user decided lane C in [ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md): a rescan
through `CM_Register_Notification` with no poll, and Detect as the only way when the registration fails (Q1064);
the modes of new cameras only (Q1060); a new camera unticked while cameras are open (Q1061); no rescan during a
recording (Q1062). The rules are in `windows-capture.md` 7.6 and `camera-requests.md` 1.8 ("Automatic rescan").
These choices wait:

1. **The seam.** `DeviceNotifier(on_change, *, api=None, debounce_s=1.0)` in
   `skellycam/core/device_detection/device_notifications.py`. `api` holds the two `cfgmgr32` functions; None loads
   them with `ctypes`. No new dependency.
2. **The filter.** One registration for the interface class `KSCATEGORY_VIDEO_CAMERA`, the class at the end of the
   Media Foundation links of the test cameras. Not `KSCATEGORY_CAPTURE` or `KSCATEGORY_VIDEO`.
3. **The callback** schedules one call on the event loop of the server and returns 0. It reads no event data, so an
   arrival and a removal are the same signal.
4. **The quiet time** is 1.0 s: each notification starts it again, and one rescan follows a burst.
5. **The signal to the UI** is a count, `device_changes`, in the live state (`to_state_dict`), not a new websocket
   message type. The UI keeps `deviceChanges` and `deviceChangesSeen`. A new count runs the existing Detect path.
   The first live state of a connection only sets the count, and a lost server clears it. Thus a notification while
   no UI is connected gives no rescan at the next connect.
6. **The detection of new cameras only** is `POST /camera/detect?new_only=true`. It reuses the modes of the last
   detection result for each link with `modes_read` true. A camera whose modes were not read is read again.
7. **Start and stop.** The lifespan registers after the start-up and unregisters first at the shutdown, on the
   event-loop thread. `stop` runs once, cancels a quiet time, and holds the `ctypes` callback until the unregister
   returns.
8. **A failed registration** (a load error or a code other than 0) writes one WARNING line, "Device notifications are
   off (<reason>): use Detect to find a camera that is plugged in or out.", and does not try again.
9. **Off Windows** nothing loads and nothing is logged at WARNING.
10. **An open camera that is unplugged.** The server adds nothing: the camera process already finds the removal
    ("device removed", the stall watch) and goes `dead`. The UI rescan closes it as Detect does (Q1079).
11. **A camera that is plugged in again** is the camera of its link (`camera_id`, `windows-capture.md` 7.2). Its row
    went at the removal, so it comes back as a new row: unticked while cameras are open (Q1061), with the default
    settings, because the stored settings go with the row (as at a manual Detect today).
12. **The UI waits** while a detection or an apply runs (`loading`), and then runs one rescan. A rescan shows no
    dialog of the recording guard, and its error shows in the error line, as for Detect.
13. **Test IDs.** T-CAP-190 to T-CAP-198 in `skellycam/tests/capture/test_device_notifications.py`; T-REQ-140 to
    T-REQ-144, at the end of the table of 1.11, so that the rows of another lane after T-REQ-127 do not conflict.

## Reason

1. Each rule above the OS call runs with a fake on each OS.
2. Each other class gives a second notification for one camera and adds nothing that Media Foundation lists.
3. Microsoft: handle the event "as quickly as possible", and never unregister from the callback.
4. One plug gives one or more notifications in a short time; 1 s is short for a person and longer than a burst
   [NV on the test cameras].
5. The state sender already sends a state that changed, so no new message, sender or type is needed, and a client
   that connects later sees the same count.
6. Q1060. A camera whose modes could not be read gets one more chance.
7. `CM_Unregister_Notification` waits for the callbacks that run; the callback never waits for the loop, so there
   is no deadlock.
10. Two paths for one removal would race.
11. Keeping the settings of a gone camera needs a change of the stored settings, which is not in this lane.

## Alternatives rejected

- A poll of the device list each 2 s (Q1059): replaced by Q1064.
- `RegisterDeviceNotification`: it needs a window or a service handle; the server is a console process.
- A rescan in the server that pushes the camera list: it would need a second copy of the UI rules of Detect.
- A new websocket message type: larger (a type, a sender and a handler) than one field of the live state.

## Open work

See [open-work.md](../open-work.md): lane C.
