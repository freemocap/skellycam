# 66VD — Decisions of the user on the first UI review findings, Q1034 to Q1040

**Status:** absorbed into [`specs/camera-requests.md#0-how-to-read-this-spec`](../../specs/camera-requests.md#0-how-to-read-this-spec), [`specs/camera-requests.md#28-ui`](../../specs/camera-requests.md#28-ui), [`specs/camera-requests.md#210-tests`](../../specs/camera-requests.md#210-tests), [`specs/camera-requests.md#36-api-and-ui-changes`](../../specs/camera-requests.md#36-api-and-ui-changes), [`specs/camera-requests.md#39-tests`](../../specs/camera-requests.md#39-tests), 2026-12-01 (commit to dom/ui-review-1; was accepted, 2026-12-01 (user, Q1034 to
Q1040, relayed by the supervisor; commit to dom/ui-review-1)). The open work of Q1040 is in `open-work.md`.

## Decision

The user reviewed the app by hand on 2026-12-01. He wrote these findings:

- "Not sure how I opened it, but the 30/60 fps box is stuck over everything else and never goes away"
- "Camera name is the most prominent piece of information, but is currently the least prominent. USB 2/3 labl is
  a nice to know, not a necessary. Can it and the other labels with the same format (MJPG, etc) be made a little
  less prominent/bright?"
- "The 30/60 selector was overlapping the top of the camera list with a smaller window size"

He then wrote: "Agree to Q1034-Q1040". A "yes" accepts the recommendation of each question.

1. **Q1034.** The cause is fixed in the shared `SegmentedControl`. The class `main-segmented-control` (position
   absolute) is no longer a default. Only the Cameras/Playback tab switch of `MainTabPanel.tsx` gets it.
2. **Q1035.** The 30/60 fps selector uses the small size `segmented-control-sm` (about 112 px wide).
3. **Q1036.** The camera name of a camera list row is `text md text-white` (12 px, the bright text colour), normal
   weight, not bold.
4. **Q1037.** The number "Camera <n>" of the row is `text sm text-gray` (11 px, the muted grey).
5. **Q1038.** Each chip of the row that is not a warning chip (USB, size, rotation, MJPG, exposure) is
   `text sm text-gray`. The warning chips do not change. The grey has a contrast of 6.2:1 on the row and 4.6:1 on
   hover.
6. **Q1039.** A browser test page for the camera list: the new test kind ui-browser and the harness page
   `camera-list`, with two tests written first. T-REQ-101: the selector overlaps nothing, stays inside the sidebar
   and can be clicked at four widths. T-REQ-102: the name is larger and brighter than the chips, and the chips stay
   readable.
7. **Q1040.** The close buttons of the "Connecting..." and "Connect Cameras" boxes do nothing
   (`BasePanelLayout.tsx:70`, `:84`). They stay out of this lane and go to the open work. What the button must do
   is a separate question for the user.

## Reason

- The selector got the class `main-segmented-control` from the default of `SegmentedControl`, so it was drawn at
  6,6 of the header, out of the flow, over the count and the buttons. Below a width of about 800 px it was wider
  than the sidebar, and the sidebar cut off the 60 fps option. A fix in the shared component stops the next caller
  from getting the same fault.
- The chips were 12 px in the bright colour, and the name was 11 px in grey. The name is the item that the user
  looks for.

## Evidence

Code facts at `dom/integration` ec76d97b0: `SegmentedControl.tsx:72` adds `main-segmented-control` to each
instance; `components.css:209-214` sets `position: absolute; left: 6px; top: 6px; z-index: 2`; the selector passes
no class (`CameraConfigSidebarPanel.tsx:152`). Computed styles in Chromium: name 11 px #9b9b9b, chips 12 px
#e4e4e4, row #1b1b1b, hover #323232.

## Open work

See [open-work.md](../open-work.md).
