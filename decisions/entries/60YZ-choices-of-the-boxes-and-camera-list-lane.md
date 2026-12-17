# 60YZ — Choices of the boxes and camera list lane

**Status:** absorbed into [`specs/camera-requests.md#0-how-to-read-this-spec`](../../specs/camera-requests.md#0-how-to-read-this-spec), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The answers of the user are in [ADR-4SXX](4SXX-decisions-of-the-user-on-the-boxes-and-the-camera-list.md). Q1092
keeps the boxes as they are. The lane made these further choices:

1. **Only `.camera-list-container` scrolls.** The lines under the header (the rate note and reason, the warning
   line, the error line) stay fixed with the header, so a warning stays in view. The browser scrolls a focused row
   into view, with no code.
2. **The panel fills the sidebar height** (`h-full` on `.camera-config-sidebar-panel`). This is what makes the list
   scroll. So the dark background now also fills the sidebar below the last row.
3. **The settings button is on the first line of the row, at its right end**, not an absolute box in the vertical
   middle of the row. It stays inside the sidebar at each window width, and no chip covers it. A margin of -2 px
   above and below keeps the row at its old height.
4. **The USB chip moves from the first line to the line of the other chips.** On the first line it was what pushed
   the button out of the sidebar. No cheap way keeps it there at normal widths.
5. **How the row gives way under Q1157** ([ADR-YK71](YK71-decision-of-the-user-on-the-number-of-the-camera-row-q1157.md)).
   The reading of the supervisor, not of the user: the second answer replaces the width rule of the first, so the
   row shows "Cam <n>" at each width; the rest of the first stays; the number never hides; when the row is narrow the name gives way
   with an ellipsis; when it is narrower the name goes and "Cam <n>" stays; the button stays in the row; no part of
   a label shows. Only the sidebar row changes: `cameraLabel` ("Camera <n> · <name>") stays in the tiles, the player,
   the texts, the `title` of the name and the accessible name of the checkbox. The lane chose the form: the number
   and the name are in one box of one line (`flex-wrap: wrap`, `overflow: hidden`, a height of `1lh`). The number
   comes first, never shrinks and is at least 40 px wide, so the names line up. The name has `flex: 1 1 0`,
   `min-width: 40px` and `max-width: max-content`: it takes the room that is left, up to its full width, with an
   ellipsis. When less than 40 px is left, it goes to the hidden second line, and the row reads "Cam <n>". The
   40 px (about four characters) is the choice of the lane. Measured (twelve rows): "Cam <n>" is 31.6 to 38.7 px; at
   24 % the names start at one x at 1280, 1024 and 800 px, and at 800 px each name shows 46.7 px; at 800 px with the
   sidebar at 20 % no name shows and each "Cam <n>" shows in full. Limit: a name after a number of three digits
   starts further right.
6. **The `paddingRight: 24` of the exposure texts and the failure line goes.** It kept them clear of the old
   absolute button.
7. **Test sizes and limits.** T-REQ-128: 1280 px wide and 900, 700, 600 and 500 px high, and 800 x 600 and
   800 x 500, with twelve cameras, so that the list of the harness page overflows at 600 px high and less. 500 px: the
   page area of the smallest window of `window-manager.ts` (800 x 600) is less than 600 px high. T-REQ-129: 1280, 1024 and 800 px wide, at the default and at the minimum sidebar.
   The settings button is "at the right" within 12 px of the right edge of the row. The name
   is "readable" when at least 40 px of it shows. For the pixel minimum of Q1164
   ([ADR-E6TG](E6TG-decision-of-the-user-on-the-minimum-sidebar-width-q1164.md)) the lane chose 160 px. Measured:
   the row parts other than the label take 96 px, and the padding and border of the panel 10 px; in Inter "Cam nn"
   is 38.7 to 41.5 px and "Cam nnn" 45.8 to 48.5 px. Inter loads from the web; a fallback font is
   about 3 % wider. So the label gets 54 px: 48.5 px and 11 %. One `SidebarPanel` serves the app and
   the harness page. After a forced minimum a grow gives back the share of before
   ([ADR-YNB3](YNB3-decision-of-the-user-on-the-sidebar-after-a-window-grow-q1167.md)). The lane chose: a drag or a collapse sets the share, so a sidebar dragged to its minimum stays there.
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
    - `.camera-config-sidebar-panel` is 302 px wide. A review gave about 372 px at the base (element not
      recorded).
    - The icon buttons of the header wrap to a second line, so the list starts about 32 px lower.
    - The right edge of the settings button is 4 px inside the row. At the base it was flush with the row.
    - A hover on the name shows the native `title` of the name, not "Camera settings".
    - The row shows "Cam <n>", and the hover and the checkbox show "Camera <n> · <name>".

## Reason

Each choice is the smallest one that makes T-REQ-128 to T-REQ-130 pass, keeps the row of the user at normal widths
and keeps the existing tests (T-REQ-101 to T-REQ-127) unchanged.
