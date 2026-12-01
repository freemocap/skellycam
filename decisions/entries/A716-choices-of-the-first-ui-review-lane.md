# A716 — Choices of the first UI review lane

**Status:** proposed, 2026-12-01 (agent of the lane `dom/ui-review-1`; the user did not decide these points).

## Decision

The answers of the user are in [ADR-66VD](66VD-decisions-of-the-user-on-the-first-ui-review-findings.md). The lane
made these further choices:

1. **The harness page `camera-list` copies the sidebar of the app.** It mounts the real `CameraConfigSidebarPanel`
   in the panel group of `BasePanelLayout.tsx` (panel sizes 24 and 60, the same classes) and the wrappers of
   `LeftSidePanelContent.tsx`. It does not mount the whole app: the welcome box and the "Connecting..." box would
   cover the header, and `ServerConnectionStatus` would try to connect. A change of the panel sizes or the wrappers
   in the app must also change the page.
2. **The window sizes come from `setViewportSize`**, not from a window resize, so that the test does not depend on
   the size of the screen of the runner.
3. **A disabled option counts as reachable when the hit is the selector itself.** The class `.disabled`
   (`components.css`) sets `pointer-events: none`, so `elementFromPoint` gives the container of a disabled option.
   The row of T-REQ-101 says so.
4. **`player.yml` runs on more paths:** `skellycam-ui/src/components/camera-config-tree-view/**`,
   `skellycam-ui/src/components/ui-components/SegmentedControl.tsx`, `skellycam-ui/src/styles/**` and
   `specs/camera-requests.md`. Without them, a change to the camera list, the selector or the styles does not run
   T-REQ-101 and T-REQ-102. Section 0 of `camera-requests.md` already named `specs/camera-requests.md` as a trigger,
   but `player.yml` did not have it.
5. **The root `tsconfig.json` excludes `src/components/camera-config-tree-view/tests`**, as it excludes the other
   test folders. `tsconfig.tests.json` checks it.
6. **The `z-index: 2` of `main-segmented-control` goes from the callers that also had `segmented-control-sm`.** Their
   `position: static` already removed `left` and `top`; on a flex item the `z-index` still made a stacking context.
   No caller puts an item over them, so nothing changes on the screen.

## Reason

Each choice is the smallest one that makes the two tests of ADR-66VD run and fail for the right reason.
