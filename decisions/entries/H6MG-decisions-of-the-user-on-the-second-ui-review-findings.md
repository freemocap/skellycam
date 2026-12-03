# H6MG — Decisions of the user on the second UI review findings, Q1048 to Q1064

**Status:** absorbed into
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
[`specs/camera-requests.md#19-edge-cases`](../../specs/camera-requests.md#19-edge-cases),
[`specs/preview-4b.md#56-the-grid-and-the-camera-list`](../../specs/preview-4b.md#56-the-grid-and-the-camera-list),
[`specs/player.md#84-the-label-and-the-overlay-e6-agent-24`](../../specs/player.md#84-the-label-and-the-overlay-e6-agent-24),
[`specs/player-legacy.md#64-the-frame-to-time-map-agent-16-q711-yes`](../../specs/player-legacy.md#64-the-frame-to-time-map-agent-16-q711-yes),
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
[`specs/windows-capture.md#113-auto-mode-at-record-start-d37`](../../specs/windows-capture.md#113-auto-mode-at-record-start-d37), 2026-12-02 (commit to dom/hotplug; was
accepted, 2026-12-01 (user, Q1048 to Q1064, relayed by the supervisor)).

## Decision

The user reviewed the app by hand on 2026-12-01, on Media Foundation capture. He wrote these findings:

- "If any cameras are already open, selecting or deselecting a camera must open or close it immediately, rather
  than needing to click update cameras."
- "Auto set exposure used an icon in the past - re-implement that rather than the long wording. Also fix the
  alignment of those icons to match previous versions (right-justified)."
- "Drop the select checkbox overlay in the camera previews"
- "Is it possible to trigger a rescan of cameras when a new USB device is plugged in, rather than having to click
  Detect new cameras?"
- "Detect new cameras tooltip can get cut off by the left edge of the window - ensure all tooltips are displayed
  within the window area."
- "I had 2 cameras open, plugged a new one in, clicked Detect, then the new camera appeared, but had a "Auto: no
  value found yet" error next to it. This should not happen if I haven't attempted to open the camera yet."
- "When updating cameras and adding a new camera, auto-exposure should only run on the newly added camera, not all
  cameras."
- "In the camera settings pop-out, the drop-down selection boxes must always be long enough to show all values.
  Currently they seem to be only the width of the currently selected value"
- "The camera settings pop-out icon is the two sliders on top of each other. This must change shade to show it is
  selected, then revert when closed. Showing the X icon there while the settings pop-up is open is confusing and
  implies the camera itself will be deleted."
- "Playback / fps value must be rounded to 2 decimals / What is the list of Recordings showing?"

He then wrote: "Q1059 - is there a non-polling way to do this?" and "Otherwise agree to Q1048-Q1063". A "yes"
accepts the recommendation of each question. Later he wrote: "Q1064 yes, Q1042 yes, shut the server down" (Q1042
is of another lane).

The musts of his findings (no question):

1. While cameras are open, a tick opens the camera and an untick closes it at once, with no "Update Cameras".
   When lane B lands, this supersedes ruling 2 of
   [ADR-F2KY](F2KY-rulings-of-the-user-after-the-third-consistency-check.md) for adds and closes. Until then
   ruling 2 stays.
2. The header buttons of the camera list are right-justified, as before.
3. The tiles of the preview have no select checkbox.
4. Each tooltip shows inside the window.
5. A camera that the user has not tried to open shows no "Auto: no value found yet".
6. When a camera is added, the exposure search runs only on that camera.
7. The drop-downs of the camera settings box show each value in full.
8. The settings button keeps its two-slider icon. It changes shade while its box is open and changes back when
   the box closes. It never shows an X.
9. The fps text of playback has at most 2 decimals.

The answers:

1. **Q1048.** A new icon (a sun with a small "A") replaces the text "Auto-set exposure (all cameras)". That text is
   its tooltip and its accessible name.
2. **Q1049.** Each hover tooltip shows in one layer above the page, placed inside the window.
3. **Q1050.** The settings button on a preview tile also keeps its icon, with the shade while open. One camera
   settings box is open at a time, from the list or from a tile.
4. **Q1051.** The tooltip rule goes into `camera-requests.md` 1.8, for the whole app.
5. **Q1052.** While cameras are open, "Update Cameras" stays only to retry failed cameras, and shows only then.
6. **Q1053.** At 60 fps, a tick of a camera with no 60 fps mode switches each camera to 30 fps at once. Each camera
   reopens and searches again, with a note under the frame rate selector.
7. **Q1054.** During a recording, the camera checkboxes are disabled with "Stop the recording first".
8. **Q1055.** The server keeps 4 spare camera places for each group: an added camera opens with no reopen of the
   others. A fifth added camera reopens each camera, as today, with a warning.
9. **Q1056.** A camera that is not opened in this session shows the chip "E: auto" and no exposure warning.
10. **Q1057.** The fps of playback shows at most 2 decimals and no trailing zero ("29.97 fps").
11. **Q1058.** The fps in the list of recordings also shows at most 2 decimals.
12. **Q1059** (a poll each 2 s) is replaced by **Q1064**: on Windows, the server learns of a plugged or unplugged
    camera through `CM_Register_Notification`, with no periodic check. If the registration fails at the start, the
    server logs it, and Detect is the only way to rescan.
13. **Q1060.** An automatic rescan reads the modes only of newly plugged cameras. Detect keeps the full scan.
14. **Q1061.** A camera that a rescan finds while cameras are open is listed unticked; with none open, ticked.
15. **Q1062.** An automatic rescan waits until a recording ends.
16. **Q1063.** Three lanes, in this order: A, the small UI fixes; B, a tick opens and an untick closes, the search
    only on the new camera, and the row text of Q1056, after the lane of the OpenCV rate merges; C, the automatic
    rescan.

Lane A builds musts 2, 3, 4, 7, 8 and 9 and Q1048 to Q1051, Q1057 and Q1058. Its rules are in
[`camera-requests.md`](../../specs/camera-requests.md#18-ui) 1.8,
[`preview-4b.md`](../../specs/preview-4b.md#56-the-grid-and-the-camera-list) 5.6,
[`player.md`](../../specs/player.md#84-the-label-and-the-overlay-e6-agent-24) 8.4 and
[`player-legacy.md`](../../specs/player-legacy.md#64-the-frame-to-time-map-agent-16-q711-yes) 6.4.
Musts 1, 5 and 6 and Q1052 to Q1056 are for lane B. Q1060 to Q1062 and Q1064 are for lane C. They are not
built.

## Reason

A camera never in the running group cannot join it (`windows-capture.md` 11.3): the UI reopens all, and each
searches. The row text comes for each camera in `AUTO` with no held value (B9, proposed).

## Open work

See [open-work.md](../open-work.md): lanes B and C.
