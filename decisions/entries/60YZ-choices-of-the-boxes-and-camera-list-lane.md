# 60YZ — Choices of the boxes and camera list lane

**Status:** proposed, 2026-12-02 (agent of the lane `dom/ui-small-3`; the user did not decide these points).

## Decision

The answers of the user are in [ADR-4SXX](4SXX-decisions-of-the-user-on-the-boxes-and-the-camera-list.md). Q1092
keeps the boxes as they are. The lane made these further choices:

1. **Only `.camera-list-container` scrolls.** The lines under the header (the rate note and reason, the warning
   line, the error line) stay fixed with the header, so a warning stays in view. A focus scrolls the focused row
   into view: the browser does this for a focus in a scroll box, with no code.
2. **The panel fills the sidebar height** (`h-full` on `.camera-config-sidebar-panel`). This is what makes the list
   scroll. As a result, the dark background of the panel now fills the whole sidebar height, also below the last
   row.
3. **The settings button is on the first line of the row, at its right end**, not an absolute box in the vertical
   middle of the row. It stays inside the sidebar at each window width, and no chip covers it. A margin of -2 px
   above and below keeps the first line, and so the row, at its old height.
4. **The USB chip moves from the first line to the line of the other chips.** On the first line it was what pushed
   the button out of the sidebar. No cheap way keeps it there at normal widths.
5. **The number "Camera <n>" has a basis of 72 px, and only it shrinks** (`flex: 0 1 72px`, `min-width: 0`, an
   ellipsis). At normal widths the names line up in a column, as before. The name does not shrink (`flex: 0 0 auto`)
   up to the room left of the button (`max-width: calc(100% - 28px)`: the button of 20 px and two gaps of 4 px); past
   it, it ends with an ellipsis. So in a tight row the number gives way first, down to nothing, and the name keeps
   every character until then (the user: the name is the main information). A shrink weight on the number alone
   (`0 1000 72px`) was not enough: the name still lost a fraction of a pixel, and the ellipsis took two characters.
   The name has its full text as its `title`, so a hover shows it; the checkbox keeps it in its accessible name. The
   empty spacer between the name and the button goes (the button has `margin-left: auto`), which gives the name 4 px
   more. The Tab order stays: the checkbox, then the settings button.
6. **The `paddingRight: 24` of the exposure texts and the failure line goes.** It kept them clear of the old
   absolute button.
7. **Test sizes and limits.** T-REQ-128: 1280 px wide and 900, 700, 600 and 500 px high, and 800 x 600 and
   800 x 500, with twelve cameras, so that the list of the harness page overflows at 600 px high and less. The
   smallest window of `window-manager.ts` is 800 x 600; its page area is less than 600 px high, so 500 px is in the
   list. T-REQ-129: 1280, 1024 and 800 px wide, and the sidebar at its minimum (10 %). The settings button is "at the
   right" when its right edge is within 12 px of the right edge of the row. The name is "readable" when at least
   48 px of it shows (about six characters at 12 px); at the minimum sidebar the test checks only the button and
   the checkbox, at 1280 px. Limit: at 1280 px with the sidebar at 10 % (126 px) the button and the checkbox fit,
   but only about 12 px of the name shows. At 800 px with the sidebar at 10 % (78 px) the row is 54 px wide: the
   checkbox fits, the button does not (it is outside the sidebar). The button needs a sidebar of about 104 px.
8. **The two boxes move, unchanged, from `BasePanelLayout.tsx` to `ConnectionPrompts` in
   `skellycam-ui/src/layout/ConnectionPrompts.tsx`**, with three booleans from the layout, and `player.yml` also runs
   on `skellycam-ui/src/layout/**`. The harness page mounts the component (`boxes(state)`) for T-REQ-130. The page
   cannot mount the whole layout: it has no server, so it can never show "Connect Cameras".
9. **Question for the user (Q1092).** His words: the X "hides the box until the connection state next changes".
   The code does not do this in one case: a dismissed "Connecting..." box stays hidden when the state changes to
   "Service Unavailable", because one box shows in both states. So the warning and its "Learn how to set up" link
   do not show. Must the box show again at that change? Recommendation: yes; a small change in a later lane resets
   the dismissal when the title changes. This lane does not change the code.

## Reason

Each choice is the smallest one that makes T-REQ-128 to T-REQ-130 pass, keeps the row of the user at normal widths
and keeps the existing tests (T-REQ-101 to T-REQ-127) unchanged.
