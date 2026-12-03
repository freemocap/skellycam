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
5. **The number "Camera <n>" is 72 px wide. It shows in full or not at all.** The number and the name are in one box
   of one line (`flex-wrap: wrap`, `overflow: hidden`, a height of `1lh`). When the number, the name and the button
   do not fit, the number goes to the hidden second line of that box, and the name starts where the number starts.
   When the number shows in every row, the names line up. The name keeps every character until the number is hidden
   (the user: the name is the main information); past the room left of the button it ends with an ellipsis.
   `row-reverse` and `order: -1` on the name put the name first in the line order, so the number wraps, not the
   name. The DOM order stays: the number, then the name. The name has `Camera <n> · <name>` as its `title`
   (`cameraLabel`). The checkbox keeps the label in its accessible name. The button has `margin-left: auto`. The Tab
   order stays. The first form (`flex: 0 1 72px`) left a 5 px stub of the number at 1024 px (review finding R1). The
   lane agent chose the box and the title. Measured on the harness page, sidebar 24 %: at 1280 x 900 each number
   shows and the names start at one x; a name of 28 characters hides the number of its row only. At 1024 x 900 and
   800 x 600 each number is hidden, and the names start at one x. Before the fix, at 1024 x 900 the rows
   "Logitech BRIO", "USB Camera" and row 1 ("Razer Kiyo Pro") showed their whole number; the other rows showed a part.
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
10. **Changes that the user was not told about (facts, not decisions).** Reviewers measured the first four at
    1280 x 900, sidebar 24 %, against the base of the lane:
    - `.camera-config-sidebar-panel` is 302 px wide. A review gave about 372 px for the sidebar at the base (the
      rows of the base forced it wider) and did not record the element.
    - The icon buttons of the header wrap to a second line, so the list starts about 32 px lower.
    - The right edge of the settings button is 4 px inside the row. At the base it was flush with the row.
    - A hover on the name shows the native `title` of the name, not "Camera settings".
    - When the number is hidden, the row reads "· <name>", with a leading dot. Two cameras of one model then read
      the same (at 1024 px the harness rows 0, 4 and 8 all read "· Logitech BRIO"). Only the hover and the checkbox
      label tell them apart.

## Reason

Each choice is the smallest one that makes T-REQ-128 to T-REQ-130 pass, keeps the row of the user at normal widths
and keeps the existing tests (T-REQ-101 to T-REQ-127) unchanged.
