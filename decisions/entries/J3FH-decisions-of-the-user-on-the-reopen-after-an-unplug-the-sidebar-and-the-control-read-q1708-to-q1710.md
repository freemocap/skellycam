# J3FH — Decisions of the user on the reopen after an unplug, the sidebar and the control read: Q1708 to Q1710

**Status:** absorbed into
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
[`specs/windows-capture.md#114-read-back-and-current-values-d20-d30`](../../specs/windows-capture.md#114-read-back-and-current-values-d20-d30),
2026-12-16 (commit to dom/camera-live-findings; was accepted, 2026-12-16 (user, Q1708 to Q1710)).

## Decision

1. **The reopen after an unplug (Q1708, option A).** This builds items 1 and 2 of
   [ADR-4XKF](4XKF-decisions-of-the-user-on-the-live-test-findings-q1705-to-q1707.md), with these limits:
   1. After an unplug, a rescan does not close a ticked `dead` camera of the group that it no longer finds. The row
      stays ticked, and the tile and `app_state` show `dead` with the reason.
   2. When a later rescan finds the same device again, and its box is still ticked, the UI sends the existing request
      "Update Cameras" for it one time, with the camera in `retry_camera_ids`. The camera then goes `starting`, then
      streams.
   3. The same device: when both sides have a `camera_key` or a serial, they must match. With no serial, the
      `camera_id` is enough. The spec says so.
   4. The reopen waits about 1 s after the arrival.
   5. During a recording, the reopen waits (it is not dropped). After the take ends, it runs one time if the camera
      is still ticked and still detected.
   6. After an automatic reopen that fails, or when the camera is lost again within 60 s of a reopen, no automatic
      reopen runs for that camera until the user acts (Retry, or an untick and a tick).
   7. A Close (an untick) on a `dead` tile ends a reopen that waits.
   8. Two clients (the app and a browser tab) both rescan and send the retry. The second retry does nothing when the
      camera is already `starting` or streaming: never a close and an open. A test checks it at the apply of the
      server.
   9. An apply for another camera (a settings change, a tick) carries the config of the `dead` camera too. Without its
      id in `retry_camera_ids`, the apply neither opens nor closes that camera, and it does not fail. The same applies
      to the real-time start of FreeMoCap, which sends each ticked config. One test checks it, with the `dead` camera
      absent from the last detection.
   10. One reopen gives one change of the camera set that the host sees, not more (FreeMoCap starts its real-time
       pipeline again at each change). A test checks the sequence of the camera sets of `app_state` in the fake host.
   11. Linux and macOS have no rescan, so the tile stays `dead` until Retry. The spec marks it [NV].
   12. This is an exception to Q1078 ("a rescan never opens a camera"). The spec states the exception where it states
       the rule of Q1078.
2. **The default sidebar (Q1709).** The default sidebar of the app is 28 % of the window, "so that the chip shows for
   all three cameras and names stay whole" (Logitech Webcam C930e, c922 Pro Stream Webcam, Razer Kiyo Pro).
3. **The control read (Q1710).** The control read of each second stays (`windows-capture.md` 11.4). No switch is
   built, and the code does not change.

The choices of the lane, which the user did not decide:

4. The sidebar is `defaultSize={28}` in `src/layout/SidebarPanel.tsx`, and the main panel is `defaultSize={72}` in
   `src/layout/BasePanelLayout.tsx`, so that the two sum to 100 and the share is 28 % exactly. Before, the sizes were
   24 and 60. `react-resizable-panels` scales sizes that do not sum to 100, so the old share was 24 / 84, about 28.6 %
   (the "about 29 %" of `camera-requests.md` 1.8).
5. A detection keeps each ticked camera of the group that it no longer lists, not only a `dead` one. The device
   notification can come before the camera process finds the removal, so the camera can still be `ready` at the
   detection; it goes `dead` at its next read. Before, such a camera was closed (Q1079).
6. Each detection that lists the camera again starts the reopen: the rescan, and also a Detect of the user. Thus on
   Linux and macOS, which have no rescan, a Detect also reopens it.
7. The same device: the detection sends no serial number and no `camera_key`, so the check is the same `camera_id`
   and the same `vendor_id` and `product_id` where both rows have them.
8. The server needs no change. T-REQ-216 and T-REQ-217 pass on the code of before: a retry of a camera that starts
   or streams does nothing, and an apply that carries a `dead` camera with no retry leaves it alone (8.3 [Z7F3]).

## Reason

Q1709 came from a measurement of the lane at a sidebar of 24 %. That measurement did not use the real default: the
harness set the share to 24 % exactly, but the app gave 28.6 %. At 28.6 % the three chips already showed. The user
asked for 28 %. At 28 % the three names are whole and the three chips show (T-REQ-215).

## Evidence

- `react-resizable-panels` scales the default sizes when they do not sum to 100: the sizes 24 and 60 of the app gave a
  sidebar of 24 / 84 of the group.
- The lane measured, at a 1280 x 900 window, the smallest sidebar that shows the chip with the whole name: 344.6 px
  for "Logitech Webcam C930e" and 349.7 px for "c922 Pro Stream Webcam". At 24 % exactly the sidebar was 311.9 px.
