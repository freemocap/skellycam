# G46F — Choices of the tile style lane

**Status:** absorbed into [`specs/preview-4b.md#53-flow-control-previewtiles-p2-a6-agent-5`](../../specs/preview-4b.md#53-flow-control-previewtiles-p2-a6-agent-5), [`specs/preview-4b.md#54-the-tile-for-each-camera`](../../specs/preview-4b.md#54-the-tile-for-each-camera), [`specs/preview-4b.md#56-the-grid-and-the-camera-list`](../../specs/preview-4b.md#56-the-grid-and-the-camera-list), [`specs/player.md#83-the-tile-interface-l6-agent-25-agent-26`](../../specs/player.md#83-the-tile-interface-l6-agent-25-agent-26), [`specs/player.md#84-the-label-and-the-overlay-e6-agent-24`](../../specs/player.md#84-the-label-and-the-overlay-e6-agent-24), [`specs/windows-capture.md#12-failure-reporting-d40`](../../specs/windows-capture.md#12-failure-reporting-d40), [`specs/camera-requests.md#15a-the-texts-of-a-slow-camera`](../../specs/camera-requests.md#15a-the-texts-of-a-slow-camera), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1390; commit to dom/decisions-q1382; was proposed, 2026-12-08 (agent of the lane `dom/ui-tile-style`; the requests and Q1239 are the words of the user))).

## Decision

The user looked at the tile controls of [ADR-D2P6](D2P6-choices-of-the-tile-controls-lane.md) in the running app on
2026-12-08 and asked [U]:

1. "Make the X for closing the window bigger so it matches the size of the status text at the top of the window."
2. "Take your text styling from freemocap for consistency. We want a nice clean CSS based on upstream."
3. "The X close button must be thinner and re-use the same style as the Camera settings button."
4. "Otherwise your UI elements use a blocky monospace font that does not match the sleeker, thinner font freemocap
   currently uses in it's ui"
5. "Error box is better, but update the wording and line spacing: Failed rate check: declared 30.00 fps, measured
   25.86 fps. Adding more light may help."
6. "Ok, one more pass on the failed message: Failed rate check / Declared: 30.00 fps / Measured: 25.86 fps / Adding
   more light may help, else this camera may not support 30 fps." (a blank line before the last line)
7. "Failed box doesn't have my latest changed wording and line spacing."
8. "The X button needs to behave exactly the same way as the setting button - currently X is always visible, but the
   settings icon only appears when the preview window is moused over."
9. "All of the other text must float at least the same distance from the edge of the preview windows as the
   buttons. They must not go behind any buttons."
10. "ready/failed etc messages must be capitalized (Ready, Failed). Ready doesn't need to show on open cameras, only
    show a label if there's a problem."
11. "Also when pausing do not dim the whole image - show the pause icon and put the word Paused in the top-left where
    Ready/Loading/etc go now."
12. "this layout is better - the fps figure can still go in the bottom right, it doesn't need to sit in for a button
    that doesn't exist"
13. Q1239, "Starting, Waiting, Checking and Recording keep their label; only Ready is hidden": "yes". Option A for
    requests 5 to 7: the server gives the two rates as data.

Later requests replace earlier ones (3 replaces 1, 6 replaces 5, 8 replaces the X that always shows, 12 replaces the
place for the resize handle). `preview-4b.md` 5.3, 5.4 and 5.6, `player.md` 8.3 and 8.4 and `windows-capture.md` 12
state the result. These choices of the lane wait:

1. **The X** is the `IconButton` of the settings button with the icon `close-icon` (28 px, a 20 px icon), at the left
   of the hover header. Both buttons show on a hover or a keyboard focus (`:has(:focus-visible)`), with one
   transition, and always on a screen with no hover. The Close button of the error box always shows.
2. **The places.** The buttons are 4 CSS px from the edges and 28 CSS px. The top line is 8 CSS px from the top; the
   state text starts at 36 CSS px and the frame text ends 36 CSS px from the right edge, also when the buttons hide.
   The bottom texts are 4 CSS px from their edges: the resize handle is not a button. The player uses the same
   places. The DOM boxes keep 4 CSS px or more from each side.
3. **The face** is `--font-sans` (`'Inter Variable', sans-serif`) of `freemocap-ui` at 12 px, weight 500, on the
   canvas too, with tabular digits (`font-variant-numeric` on the canvas) and a draw after `document.fonts.load`.
   JetBrains Mono goes.
4. **The error box** is white text on `--color-danger` (5.1:1), 18 px lines, a blank line above the buttons. It shows
   "Failed <stage>", then the reason with the camera label and a full stop. A `rate-low` failure shows the title, the
   two rates with 2 decimals, a blank line and the hint; the hint rate has no needless decimals (29.97, 30). A
   failure with no object shows "Failed" or "Dead". A short tile scrolls the box.
5. **The rates as data.** A `rate-low` failure gets `declared_fps` and `measured_fps`, rounded to 2 decimals, through
   `CaptureFailure.facts` and `_fail` of the loop, so each path of the failure dict has them. The reason does not
   change. The store keeps the failure object.
6. **The row** shows one line: "Failed <stage>: <reason>", or "Failed rate check: declared 30.00 fps, measured 25.86
   fps. Adding more light may help, else this camera may not support 30 fps."
7. **Capital texts.** The default state and mark texts of the tile start with a capital letter ("Too slow" for
   `too_slow`). The canvas title is not a tile text. The preview gives its tile the empty text for `ready` (no box).
8. **The pause.** No dimming layer and no `PAUSED` box. The house `pause-icon` stays in the middle. "Paused" replaces
   the text of `ready`, `starting`, `waiting` and `checking`. A problem (`failed`, `too_slow`, `dead`) and
   `recording` keep their text. `CameraView` gives the texts with `setOptions`, so they draw while `tick` waits.
9. **No exported type, prop or signature of `src/player/` changes.**

## Reason

- The settings button is the house icon button of the tile, and the face and classes are those of `freemocap-ui`.
- Tabular digits keep the boxes at the edges still.
- Rates as data need no parse of the reason text.
- The `texts` option and `setOptions` of the tile exist, so FreeMoCap, which copies `src/player/`, gets no new name.
- A recording goes on while the display pauses, so "Paused" must not hide "Recording".

## Alternatives rejected

- `:focus-within`: a mouse click would keep the header visible.
- A state `paused` in the tile: a change of an exported type of `src/player/`.
- The rates from the status and the mode rate: the apply answer has no status, and the reference rate can differ.
- To keep JetBrains Mono for later use: an unused dependency.
