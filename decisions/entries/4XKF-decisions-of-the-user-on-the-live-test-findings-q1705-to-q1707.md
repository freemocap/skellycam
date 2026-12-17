# 4XKF — Decisions of the user on the findings of the live test of FreeMoCap: Q1705 to Q1707

**Status:** absorbed into
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
[`specs/camera-requests.md#35-what-the-label-shows`](../../specs/camera-requests.md#35-what-the-label-shows),
[`specs/preview-4b.md#56-the-grid-and-the-camera-list`](../../specs/preview-4b.md#56-the-grid-and-the-camera-list),
[`specs/windows-capture.md#66-bounded-calls-and-the-hard-end-of-the-process-d10`](../../specs/windows-capture.md#66-bounded-calls-and-the-hard-end-of-the-process-d10),
2026-12-16 (commit to dom/camera-live-findings; was accepted, 2026-12-16 (user, Q1705 to Q1707, and the findings of the
live test of the same day)).

## Decision

The user tested FreeMoCap with real cameras on 2026-12-16. His four findings, word for word, are in items 1, 3, 4
and 5. His answers to Q1705 to Q1707 of the same day give the rules.

1. **An unplugged camera keeps its tile** (finding: "The app notices and shows a brief error, then closes the preview.
   It should keep the preview open with the error until the user closes it, or reconnects the camera."). Q1705: after
   an unplug, the tile stays in the grid with the error and its reason. If the camera streams again before the user
   closes the tile, the tile shows the stream again. Close takes the camera out: it unticks the box of the camera in
   the camera list. A camera that is plugged in again after a Close does not come back by itself; the user ticks its
   box again to open it. The host (FreeMoCap) also does not take that camera back until the box is ticked.
2. **The host follows the state of the camera.** After an unplug, FreeMoCap keeps processing with the remaining
   cameras and takes the camera back when it streams again. FreeMoCap reads the state of the camera in the server
   messages, so the tile and that state agree: an error while the camera is gone, streaming when it is back.
3. **The start box.** Finding: "Show an overlay saying 'Camera starting...' in the preview while we wait for a camera to
   start." It also shows when the camera opens again after a reconnect. The text goes through the translations of the
   host (the key `cameraStarting` of the cameras package).
4. **The link chip by the name.** Finding: "I liked the previous 'virtual' tag FreeMoCap used to identify virtual
   cameras. Can we use that style tag for all connection types, which then keeps it next to the camera name? It's then
   clear it's informational only, not a setting, like the values under the camera name." Q1706: each of the five
   labels of `linkChip` ("USB 1", "USB 2", "USB 3", "USB ?", "virtual", each with its tooltip) shows as a chip next to
   the camera name, in the style of the old FreeMoCap chip. The values under the name keep only the settings
   (resolution, rotation, format). The chip style goes into `@skellycam/style`, so that FreeMoCap gets the same chip.
5. **Fewer log lines of the control calls.** Finding: "The server log is extremely chatty with constant camera control
   messages." Q1707: a successful control call under 100 ms writes no log line. A call of 100 ms or more still logs its
   time. Errors and hangs log as today. One-off steps (the open, the format set, the close and the like) keep their
   lines. The rate of the control calls (one read each second, `windows-capture.md` 11.4) does not change here: the
   user decides it separately.

The choices of the lane, which the user did not decide:

6. The start box shows for a ticked camera in the group whose state is `starting` or `waiting`, or that has no state
   yet (the answer of an apply, before the first live state). It uses the class and the place of the search box.
7. The chip class is `info-chip` in `styles/components.css` of `@skellycam/style`, with the values of the old
   FreeMoCap rule `.camera-config-chip` (border radius 4 px; the settings chips keep their 2 px). The shared `.chip`
   (a pill of 20 px, weight 600) is not that style. The link chip is in the label of the first line, with the name.
   It gives way to the whole name: when both do not fit, the chip goes to the hidden second line. Thus the name keeps
   the rules of T-REQ-129 (not cut at the default sidebar at 1280 px), and "Cam <n>" and the settings button keep their
   room. The cost: on a narrow row, or with a long name, the chip does not show.
8. Only the control read of each second is quiet: `_ControlThread._run` (`camera_loop.py`) makes that
   `set_controls({})` inside `bounded.quiet_below(100)`, a flag of the caller thread, which logs the call. The control
   sets of the start-up, the live changes of the user and the restore of the close are one-off steps and keep their
   lines (correction of the coordinator, 2026-12-16). The flag needs no change of the sources: Media Foundation makes
   its control calls through `bounded.call` on the caller thread, and the OpenCV source writes no line for a control
   call.

## Reason

The four findings come from a live test with real cameras. The read of the controls each second wrote 2951 of the
6172 log lines in 19 minutes, and each such line said only that the read took about 1 ms.

## Evidence

- The read each second: `_ControlThread._run` in `skellycam/core/camera/capture/camera_loop.py` waits for a request
  with `self.requests.get(timeout=CONTROL_READ_INTERVAL_S)` (1.0 s). With no request, it calls
  `loop.source.set_controls({})`, a read with no set (D30, U16, `windows-capture.md` 4.3 and 11.4). The Media
  Foundation source runs it as `self._call("set controls", "a control call", run)`, and `bounded.call` wrote one DEBUG
  line for each call.
- The unplug, in code: the camera process finds "device removed" and goes `dead` (`windows-capture.md` 6.7, 8.1). The
  device notification makes the UI rescan (7.6 item 10); the rescan no longer finds the camera, so
  `pendingAfterDetect` (`packages/cameras/store/camera-updates.ts`) sends its close, and the row goes
  (`camera-requests.md` 1.8, Q1079). The server keeps a `dead` camera in its group until an unselect.
