# AZ3J — Choices of the spec step of step 3 (cameras) of the shared packages

**Status:** proposed, 2026-12-16 (agent of the lane `dom/shared-ui-package`, the spec step of step 3 of
[ADR-8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md); choices under the rule of the user for a choice that
the answers do not cover, FreeMoCap ADR-9KFC, Q28: the option closest to SkellyCam today). Items 13 and 19 are
decisions of the user (2026-12-16, given through the session "Skellycam test coordination").

## Decision

`specs/shared-packages.md` states each choice. Its marks **[S3 n]** are the items of this list.

1. The module: the camera slice, the four camera component folders, `camerasEmptyState.tsx`, `tile-grid.ts`,
   `camera.css`, `previewStateTexts` and `errorDetail` go to `cameras`. The `ui` slice goes; its one state, the open
   settings pop-out, moves into `cameras`.
2. The export list is the names that SkellyCam app code imports at `391655f96`. Step 3 makes it again from both apps
   at its start.
3. `CamerasHost` adds `statusText` to a server answer and `serverPid` to `live`. The preview values and the recording
   guard come from two React hooks of the host, `usePreview()` and `useGuard()`.
4. `createCamerasReducer` takes three action matchers of the host (app_state, server lost, recording stopped), so the
   reducer reacts in the same dispatch as today.
5. The preview cell has one slot, `bottomLeft`, in place of the three slots of the draft.
6. The host keeps the call of `setStreamPaused` from `selectIsPaused`, as today. The draft said that the package
   calls it.
7. The unchecked gate declares its own model types, so that `cameras` imports nothing of `certify`.
8. Each third-party package that the module imports is a peer dependency with an exact pin: `@reduxjs/toolkit`,
   `clsx`, `i18next`, `react`, `react-dom`, `react-grid-layout`, `react-i18next`, `react-redux`, `zod`.
9. SkellyCam runs the package unit tests by their real path, without `--preserve-symlinks`. They load no `.tsx` and no
   React.
10. A text key that app code also uses moves to the namespace `cameras`, and the app reads it there.
11. `camera.css` is an export that the host imports in its cascade, at the place of today. This changes 8.2 of the
    draft for `cameras` only.
12. The generator of `server_contract.py` also writes `packages/cameras/server-contract.ts`. T-PRV-74 and T-PRV-76
    compare each copy.
13. Decision of the user, for the FreeMoCap camera features that SkellyCam does not have (section 10 item 5):
    - The realtime switch of a camera: keep it, with one more slot in the camera row and its state in FreeMoCap.
    - Zoom and pan on the live tile: keep it in the package, and SkellyCam gets it too. The base is FreeMoCap
      `useZoomTransform`.
    - The virtual-camera filter: "keep this, and skellycam gets it too - I want to be able to exclude virtual cameras
      from the list".
    - Clear saved settings: "keep this, and skellycam gets it too".
14. `setTile` also gets the canvas of the tile, for the display size that FreeMoCap sends to the server.
15. When the app_state message has no `device_changes` or `detected_changes` (FreeMoCap today), the reducer takes
    null: no automatic detect and no error. T-PKG-6 checks it.
16. Each package locale keeps the translations of today: 37 of the 40 other languages have 10 of the 99 keys. The
    host adds the `en` bundle of `cameras` first, so a missing key shows its English text. T-PKG-7 checks that `en`
    has each key and that no other locale has a key that `en` lacks. The English texts in code stay for a later
    change (`specs/shared-packages.md` 11.1).
17. The realtime slot is `rowEnd` of `CameraTreeItem`, at the end of the row.
18. The package holds the filter (default on) and stores it under a key of the host: FreeMoCap keeps its key and form
    of today. `detectCameras` reads it, so each detect path uses it. FreeMoCap shows the switch in its settings
    dialog; SkellyCam below the camera list.
19. Decision of the user: "There should be a reset all cameras button that behaves as you suggest, and an indiviual
    reset button per camera, in it's camera settings pop-out". Both are the buttons of today.
20. The zoom hook gives CSS custom properties, not an inline transform. The cell stops the grid drag while zoomed.
21. A change of the filter shows at once: on removes the virtual rows; off sends one automatic-form detect, with the
    locks of Detect.
22. Only the canvas zooms. FreeMoCap turns off the tile label with `showLabel: false` and shows it in its slot.

## Reason

- Facts read by two read-only agents of the supervisor, at SkellyCam `391655f96` with `dom/review-fixes` `ffefeb5f5`,
  and at FreeMoCap `27e14cb8`:
  - The slice reacts to `serverStateReceived`, `serverDisconnected` and `stopRecording.fulfilled` of other slices
    (`cameras-slice.ts:16-17`). The thunks read `statusText` and `serverPid`. The components read
    `connectedCameraIds`, `gridCameraIds` and `isConnected` from `useServer()`, and use `useRecordingGuard()`.
  - The module never calls `setStreamPaused`; `MainTabPanel.tsx:23` does.
  - No module unit test imports React or a `.tsx` file. `cameras-types.ts` imports `zod` at run time.
  - The gate imports `UncheckedModel` and `NotNowModel` from `src/certify-app/` (type only).
  - No component imports CSS. `App.css` imports `camera.css`.
  - FreeMoCap shows its stats and charuco line at the bottom left of the image (`CameraView.tsx`).
  - The supervisor "Skellycam test coordination" checked the spec against both apps. Sections 7 and 10 of the spec
    state what it found.
- 3, 4: the shortest change from the code of today. 9: the real path is outside `node_modules`, so type stripping
  works (`specs/shared-packages.md` 4).
- 11: a component import would move the camera rules to another place of the cascade.
- 18 to 20: the facts are in `specs/shared-packages.md` 7. SkellyCam has no settings screen (`/settings` goes to
  `/cameras`), and it has "Reset all" today.

## Alternatives rejected

- 12: a fifth package for the wire types. The user decided four packages (8YD2 item 1).
- 4: actions of the package that the host dispatches from a listener. The reducer would see the app_state one
  dispatch later than today.
- 5: three slots. FreeMoCap uses one place today.
- 1: a copy of `errorDetail` in the package. Two copies of one rule.
