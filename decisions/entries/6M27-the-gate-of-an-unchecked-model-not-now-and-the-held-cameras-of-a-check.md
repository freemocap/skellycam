# 6M27 — The gate of an unchecked model, "Not now", the held cameras of a check and the Detect hold

**Status:** proposed, 2026-12-15 (agent; items 1 to 4 and 6 are decisions of the user, Q1603, Q1604, Q1614, Q1615 to
Q1617 and Q1621). FreeMoCap builds the pop-up in the shared certify folders; SkellyCam gives the server side. A design review
read the design before the build.

## Decision

1. **Q1603 (user, "yes").** "only 'not now' can skip the refusal, and the server decides what is checked." The
   request field `unchecked` takes only `"not-now"`. The server marks the cameras again after each check
   (`refresh_checked`).
2. **Q1604 (user, "yes" to (b) with (a) as fallback).** "(b) Pass the exact camera: the check passes the exact ID of
   each hung camera to FreeMoCap inside the program. The ID is never written to the report ... (a) stays as the
   fallback when no IDs arrive, for example after the whole check crashed. This adds one option to certify(), which
   needs a decision entry." Rule (a): "when a model has more than one camera, or a device changed during the check,
   every camera of that model stays off until it is replugged." Also: "after a crash, every camera of the checked
   models stays off until it is replugged." The option is `certify(..., wedged_out=None)`.
3. **Q1614 (user, "yes").** "A Detect skips each camera that still has a live process: an open camera, an unselected
   camera whose process outlived its join, a dead camera whose process still runs, and a camera with a lost
   process."
4. **Q1615 to Q1617 (user, "Q1615 to Q1617 yes").** Q1615: the gate has its switch off
   (`ask_unchecked=False`); the lane that takes FreeMoCap's pop-up into the SkellyCam app turns it on. Q1616: the
   cameras that were in their open or had a step running at a stop that is not clean, also a cancel, go in
   `wedged_out`, so each stays off until a replug. Q1617: the `camera_hung` text is "Camera <id> stopped
   responding: it stays closed. Unplug it and plug it in again, or restart the app."
5. **Choices of the agent.**
   - The rules are in `specs/certify.md` 2.5.1 (22.6 of `dom/certify-ui` then points there) and the host functions
     in `specs/host-api.md` 6b.
   - The gate runs in `_create_or_update` after the whole-request check, and in `create_and_start_camera_group`.
     It examines each selected camera that is not in the group, also one that the request keeps closed.
   - The request names its models (`not_now_models`). The gate adds only the named models that it refuses in this
     request.
   - A camera is marked only with a backend and USB ids (`markable`). The detection keeps the product text on the
     device (`exclude=True`), so `name`, `label` and the model key need no firmware read.
   - `unchecked_refusal` honours the switch and calls `refresh_checked`. `hold_hung` does not close an open camera.
   - `wedged_out` also holds the `stalled` cameras and the cameras whose close did not end (this follows Q1616).
     A camera whose mode read hung in the detection of the run is held by its `hung_camera_id`; a hang that names
     no camera holds nothing, because it came in the device list, which activates no camera. A camera whose
     restore failed is not held. After a raise, or a stop `crashed`, `timed-out`, `bad-output` or
     `abandoned`, it also holds each camera of each selected model.
   - Rule (a) is `camera_ids_for_labels(labels)`: each camera of the model in the stored detection and in a new
     device list with no activation, each time. A label of no known form holds each camera of both lists. The host
     must feed `device_changed` (host-api.md 6b); without it, a hold ends only at a Detect while the camera is
     unplugged, or at a restart.
   - `CameraGroup.update_camera_settings` refuses a camera that is not in the group: its apply opens a new camera
     with no gate.
   - The SkellyCam hook after a run and the screen for the 409 come in a later lane.
6. **Q1621 (user, "yes", option (A)).** "Kill the child and hold one camera. certify kills the detection's child at
   once, as 9.3 already says for a cancel. It keeps closed only the camera the detection was reading at that moment.
   If it was reading none, nothing is held. A Cancel is fast again (no 7 s wait), and the fallback to every camera
   goes away. Cost: if that camera was healthy, it still stays closed until you unplug it or restart the app." This
   replaces the wait and the fallback of Q1619. Agent choices: the kill runs only when the caller gives `wedged_out`
   and only for a detection that reads modes; `progress` of the detection carries the child and a `kill` flag for a
   child that is still in its start; after the kill, certify waits `DRAIN_S` (1 s) for the last `alive` link, then
   holds that camera, also when the kill does not end the child.

## Reason

- A camera of an unchecked model must not open before the person chose "Check now" or "Not now".
- The labels of certify follow the device order of the system, which is not stable, so a label can name the twin of
  a hung camera. The IDs of the run name the camera itself.
- A check of the count of device changes needs a host that feeds `device_changed`, and FreeMoCap fed none at the
  time of the review; a new device list finds a twin that came after the stored detection with no such feed. The
  host must still feed `device_changed` (host-api.md 6b), or a hold ends only at a Detect while the camera is
  unplugged, or at a restart.
- A raise during the session loses the facts of the session, so the run cannot name the camera; it holds the model.
- A live camera process can still hold the device; a mode read of that device can disturb or hang it.

## Alternatives rejected

- A public gate method that each route calls: a new route could forget it.
- A request value "checked": the client cannot know what the server has checked (Q1603).
- A map of labels alone: the order of the devices is not stable.
- The server fills the "Not now" set from its own refusal: a model that came after the 409 would be added unseen.
- The `since` check of rule (a): with no device notifications it never changes.
