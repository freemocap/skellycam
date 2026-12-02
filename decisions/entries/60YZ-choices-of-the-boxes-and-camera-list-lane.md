# 60YZ — Choices of the boxes and camera list lane

**Status:** proposed, 2026-12-02 (agent of the lane `dom/ui-small-3`; the user did not decide these points).

## Decision

The answers of the user are in [ADR-4SXX](4SXX-decisions-of-the-user-on-the-boxes-and-the-camera-list.md). The
lane made these further choices:

1. **`PromptTooltip` shows its close button only when its caller gives `onClose`.** No new prop. The two boxes of
   `BasePanelLayout.tsx` give no `onClose`. The sync info of the player and the prompt of the harness page give
   one, so they keep the button. The box "Connecting..." is also the box "Service Unavailable" (one component, two
   titles), so that state has no close button too.
2. **The two boxes move to `ConnectionPrompts` in `skellycam-ui/src/layout/ConnectionPrompts.tsx`**, with three
   booleans from `BasePanelLayout.tsx`. The harness page `camera-list` mounts it (`boxes(state)`, a dynamic import)
   for T-REQ-130. The page cannot mount the whole layout: it has no server, so it can never show "Connect Cameras".
3. **Only `.camera-list-container` scrolls.** The lines under the header (the rate note and reason, the warning
   line, the error line) stay fixed with the header, so a warning stays in view. A focus scrolls the focused row
   into view: the browser does this for a focus in a scroll box, with no code.
4. **The settings button is a flex item at the right end of the first line of the row**, not an absolute box in
   the middle of the row. The USB chip moves from the first line to the line of the other chips. The name takes the
   room that is left and ends with an ellipsis. The number "Camera <n>" loses its minimum width of 72 px and does
   not shrink, so at 800 px the name shows about 69 px, not 46 px. The Tab order stays: the checkbox, then the
   settings button.
5. **Test sizes and limits.** T-REQ-128: 1280 px wide and 900, 700, 600 and 500 px high, and 800 x 600 and
   800 x 500, with twelve cameras, so that the list of the harness page overflows at 600 px high and less. The smallest window of `window-manager.ts` is 800 x 600; its page area is less
   than 600 px high, so 500 px is in the list. T-REQ-129: 1280, 1024 and 800 px wide. The settings button is "at the
   right" when its right edge is within 12 px of the right edge of the row. The name is "readable" when at least
   48 px of it shows (about six characters at 12 px).
6. **`player.yml` also runs on `skellycam-ui/src/layout/**`**, so a change of the boxes runs T-REQ-130.

## Reason

Each choice is the smallest one that makes the three tests of ADR-4SXX pass and keeps the existing tests
(T-REQ-101 to T-REQ-127) unchanged.
