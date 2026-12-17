# D2P6 — Choices of the tile controls lane

**Status:** absorbed into [`specs/preview-4b.md#56-the-grid-and-the-camera-list`](../../specs/preview-4b.md#56-the-grid-and-the-camera-list), [`specs/preview-4b.md#ui-unit-tests`](../../specs/preview-4b.md#ui-unit-tests), [`specs/preview-4b.md#ui-component-tests`](../../specs/preview-4b.md#ui-component-tests), [`specs/player.md#83-the-tile-interface-l6-agent-25-agent-26`](../../specs/player.md#83-the-tile-interface-l6-agent-25-agent-26), [`specs/player.md#84-the-label-and-the-overlay-e6-agent-24`](../../specs/player.md#84-the-label-and-the-overlay-e6-agent-24), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1389; items 4, 5 and 7 as items 1, 2 and 4 of [ADR-G46F](G46F-choices-of-the-tile-style-lane.md) change them; commit to dom/decisions-q1382; was proposed, 2026-12-08 (agent of the lane `dom/ui-preview-overlays`; the four requests are the words of the user))).

## Decision

The user tested the standalone app on 2026-12-08 and asked for four changes of the preview tiles [U]:

1. [U] "Show a "Auto setting exposure..." overlay on each camera preview, do not dim the image while it happens, just
   add a text box and overlay"
2. [U] "A camera that fails to open should have a more prominent red error in the middle of preview window area with
   Retry and Close buttons."
3. [U] "All camera previews must have an X at the top left to close them."
4. [U] "FPS figure must be on the bottom-right of the preview windows"

The lane built them as `preview-4b.md` 5.4 and 5.6, `player.md` 8.4 and `camera-requests.md` 1.8 state. These
choices of the lane wait:

1. **The search box shows only in `adjusting`.** The text is the text of the user, with three dots, in the new key
   `autoSettingExposure`. It is a DOM box of `CameraGridCell`, in the middle of the tile, as the `PAUSED` box is a
   DOM box of `CameraView`. The tile does not get a ninth state. Today the UI shows nothing on the tile in
   `adjusting` (the tile knows eight states), and no code dims the image. A dark image during a search comes from the
   exposure values that the search tries.
2. **Retry is "Update Cameras" for one camera.** It calls `camerasConnectOrUpdate` with `kind` `update-cameras`,
   the configs of `updateRequestConfigs` with only this camera in `retry`, and `retry: [id]`. No new server request.
   It is enabled when the row shows the retry hint: the camera is ticked and no recording runs.
3. **Close and the X are an untick.** They dispatch `cameraSelectionToggled`, as the tick box of the row does, and
   the panel sends the close at once. They are disabled when the tick box is disabled (a recording, a hung camera)
   and when the camera is not ticked. Closing the last camera follows the untick rules. A tile of a camera with no
   row has no X, because no untick exists for it.
4. **The X is always visible.** It is 20 x 20 CSS px at the corner, one overlay line high, so that it stays above
   the image rows that the overlay lines keep clear. It is not in the hover header of the settings button.
5. **The state text moves right by 28 CSS px** in the tile, so that the X does not cover it. Only the preview gives
   a state; the player gives none.
6. **The rate text is at the bottom right of the tile, one line above the time part when that shows.** The camera
   part stays on the bottom line at the left. The player gives no rate text today.
7. **The error box** uses `--color-danger`, the reason text of the row (`cameraFailed`), `role="alert"`, and the
   accessible names `Retry <camera list label>` and `Close <camera list label>`.
8. **The fake server of the tests** (`ui_server.py`, a test helper) takes the state `adjusting` and a `failure` in
   `set_state`.

## Reason

- Each choice uses an action that exists, so no rule of a server request or of a recording changes.
- A DOM box keeps the i18n of the app; the tile texts have no i18n.
- An untick is the one way that the UI has to remove one camera from a running group.

## Alternatives rejected

- A ninth tile state `adjusting` with its text drawn in the canvas: no i18n in the tile, and each "eight states"
  sentence of three specs changes.
- The X in the hover header: the user asked that each preview has an X; a hover-only X is not always there.
- A new route to retry one camera: the narrowest form of the "Update Cameras" request does the same.

## Open work

None.
