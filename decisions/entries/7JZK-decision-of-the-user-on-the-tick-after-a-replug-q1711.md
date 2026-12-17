# 7JZK — Decision of the user on the tick after a replug: Q1711

**Status:** absorbed into
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
[`specs/camera-requests.md#19-edge-cases`](../../specs/camera-requests.md#19-edge-cases),
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
[`specs/windows-capture.md#83-what-each-state-allows`](../../specs/windows-capture.md#83-what-each-state-allows),
2026-12-16 (commit to dom/camera-live-findings; was accepted, 2026-12-16 (user, Q1711)).

## Decision

1. **Q1711, option A.** A tick opens a `failed` or `dead` camera when its device left and came back since the last
   open attempt of the camera. With no such replug, the wedge rule stays: an untick and a tick keep the camera
   `failed` or `dead`, and only "Update Cameras" or Retry opens it [U Q1078].
2. **The design that the coordinator session reviewed** (2026-12-16), in the server only:
   1. "Left" comes only from a detection that completed and did not list the device (a held camera is listed), or
      from a device notice of its removal. A detection that raised marks nothing. A virtual camera gets no mark.
   2. "Came back" is a later detection that lists the camera.
   3. The order of the failure and the removal does not matter.
   4. Each open attempt of the camera ends both marks: a tick, Connect, a create, a retry, the reopen after an
      unplug, and the tick of item 1 itself.
   5. Only the select of a camera that is not in the running group opens this way. An apply that carries the config of
      a ticked `dead` camera of the group, and a create with no running group, do not.
   6. A replug that nothing saw gives no mark. The row of the camera then shows its failure and "Click Update Cameras
      to retry.".

## Reason

In the retest of 2026-12-16 the user closed the tile of the `dead` C922, plugged it in again and ticked it. The user
expected it to open, and it stayed closed until "Connect Cameras". The server treats `device-removed` as a wedge code,
so the rule of Q1078 kept it closed. A replug is the cure of a wedge, so a camera that left USB and came back is not
the wedged camera that the rule protects. A Kiyo Pro that wedges and stays on USB still needs an act on "Update
Cameras" or Retry.

## Consequences

- A wedged camera that drops off USB by itself and comes back opens on a tick.
- A quick replug that no detection and no notice sees keeps the old rule.
- Not verified with a real camera [NV]: the device notices and the detections of a real replug.
