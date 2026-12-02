# B4CD — Choices of lane A of the second UI review

**Status:** absorbed into
[`specs/camera-requests.md#0-how-to-read-this-spec`](../../specs/camera-requests.md#0-how-to-read-this-spec),
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
[`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests),
[`specs/player.md#123-test-list`](../../specs/player.md#123-test-list),
[`specs/player-legacy.md#64-the-frame-to-time-map-agent-16-q711-yes`](../../specs/player-legacy.md#64-the-frame-to-time-map-agent-16-q711-yes),
[`specs/preview-4b.md#ui-component-tests`](../../specs/preview-4b.md#ui-component-tests), 2026-12-02 (commit to dom/absorb-4; was
accepted, 2026-12-01 (user, Q1086); proposed, 2026-12-01 (agent of `dom/ui-review-2`)).

## Decision

The answers of the user are in [ADR-H6MG](H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). Lane A
made these further choices:

1. **The tooltip layer installs itself.** Each component that renders a `.tooltip-container` (`IconButton`,
   `ButtonSm`, `StartStopRecordingButton`, `FramerateStatisticsView`) calls `installTooltipLayer()` when its module
   loads. A later call does nothing. Thus the app and each harness page get the same layer, with no mount in `App`.
2. **The content moves as DOM nodes.** The layer copies the child nodes of the hidden in-place tooltip with
   `cloneNode`. It never sets `innerHTML`. React made those nodes from text, so a camera name or a server text
   cannot become markup. A `MutationObserver` copies a text again when it changes while the tooltip shows.
3. **The in-place tooltips never show** (`display: none !important` in `tooltips.css`). The layer copies the visual
   classes of the source, draws the arrow from `data-side` and `--tooltip-arrow`, and wraps at
   `min(400px, 100vw - 16px)`. Before, a tooltip was one line of any width.
4. **The layer hides** at Escape and when its host leaves the page. At a scroll and a resize it places the tooltip
   again: a keyboard focus that scrolls its button into view keeps its tooltip.
5. **A disabled button cannot take the focus**, so its reason tooltip shows only at a hover, as before.
6. **`PromptTooltip` moves itself** with the CSS property `translate` (`shiftInside` of `tooltip-place.ts`).
7. **The pressed shade** is `--color-border-primary` (#4f4f4f), only on `.camera-settings-toggle.activated`. The
   global `.button.activated` (the loop button and others) does not change.
8. **The UI slice keeps `openCameraSettingsFrom`** (`row` or `tile`). A box that a tile opened belongs to the tile:
   the row of the same camera opens no second box, and its button has no shade.
9. **`fitWidest` of `NameDropdownSelector` is opt-in.** Only the two drop-downs of the camera settings box use it.
   The microphone and connection selectors keep their width, because a long device name would widen their panels.
10. **The key `cameraSettings` is only in `en-english.json`.** The other 40 locale files fall back to English, as
    for the other keys of the camera list (the rule of Q948 in
    [ADR-318R](318R-decisions-of-the-user-on-q942-to-q955.md)).
11. **`IconButton` gets `label` and `ariaExpanded`.** The accessible name is `label`, else the tooltip text.
12. **The icon** `autoexposure_icon.svg` is 16 px with strokes of 1.155 px in #9B9B9B, as the other icons: a sun at
    the top left with 7 rays, and an "A" at the bottom right.
13. **Test places and IDs.** T-REQ-106 is in `src/components/ui-components/tests/unit/`, and `test:cameras` runs it.
    The shared walk of T-REQ-107 is `src/components/ui-components/tests/harness/tooltip-walk.ts`. The root
    `tsconfig.json` excludes that tests folder. The tile test is T-PRV-55, because `preview.md` has T-PRV-54.
    T-PLAY-98 is a component test of the host view with the rate `25033/1000`: 30000/1001 reads 29.97 with 3 and with
    2 decimals, so it cannot fail. T-LEG-81 tests `fpsText`. No test covers the call of `fpsText` in
    `RecordingBrowser.tsx`: the list needs a server. The host view hides the sync info, so the prompt part of
    T-REQ-107 uses a `PromptTooltip` of the page `camera-list` (`prompt()`).
14. **`player.yml` runs on more paths:** `ui-components/**` (in place of `SegmentedControl.tsx`),
    `recording-info-panel/**`, `framerate-viewer/**`, `assets/icons/**` and `specs/player-legacy.md`.
15. **The tile button keeps its English text** "Camera settings" in the code, as before.
16. **Placement details of `camera-requests.md` 1.8 that the user did not set:** each tooltip is at least 8 px from
    the window edges; a tooltip goes to the other side when its named side has no room; it also shows at a focus
    of its host (`focusin`, any focus), which the old tooltips never did; the header button group wraps onto a new
    line; a long tooltip wraps at `min(400px, 100vw - 16px)`.
17. **A behaviour change of the other drop-downs (measured by the reviewer).** With `fitWidest` off, the trigger of
    each other `NameDropdownSelector` (microphone, connection, server executable, `CameraConfigResolution`) also wraps
    its text in an inline-grid span. In a narrow parent the text now ends in an ellipsis, where before the button
    grew past its parent: in a 160 px parent, the button was 417 px before and is 160 px now.
18. **For lane B: a new camera number after Detect is sent at once, with no reopen**, while "Update Cameras" stays only
    to retry failed cameras (Q1052). The user did not see this sentence.
19. **Owed with lane B:** no test covers that a box opened from a tile closes the box of the row, and the reverse. A
    mutation of the reviewer at `CameraTreeItem.tsx:42` was not caught.
