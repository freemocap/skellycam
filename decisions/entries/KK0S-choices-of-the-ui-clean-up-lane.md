# KK0S — Choices of the UI clean-up lane

**Status:** absorbed into [`specs/camera-requests.md#18a-each-setting-applies-at-once`](../../specs/camera-requests.md#18a-each-setting-applies-at-once), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), [`specs/windows-capture.md#222-rules-of-step-3b`](../../specs/windows-capture.md#222-rules-of-step-3b), 2026-12-16 (commit to dom/absorb-entries; was accepted, 2026-12-09 (user, Q1481 of [ADR-6KDS](6KDS-decisions-of-the-user-of-2026-12-09-q1475-to-q1488.md); commit to dom/native-jpeg-next); was proposed, 2026-12-09 (UI lane, Q1452 of [ADR-4E3A](4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md))).

## Decision

1. The lane deletes only the files that the app entry does not reach, in the old panel stack
   (`camera-config-panel/`: `CameraConfigPanel`, `CameraConfigExposure`, `CameraConfigResolution`,
   `CameraConfigRotation`) and in `camera-config-tree-view/` (`CameraConfigModal`, `CameraConfigTreeSection`,
   `CameraConfigTreeView`, `CameraConfigTreeViewHeader`, `CameraGroupTreeItem`).
   `CameraConfigSidebarPanel`, `CameraTreeItem`, `NoCamerasPlaceholder`, `CameraConfigControl` and `TrackingNote` stay.
   They are mounted.
2. Two tests of `tracking-note-controls.test.ts` read the deleted `CameraConfigResolution.tsx` (the custom size and its
   error line). The lane deletes them. The settings box has presets only. The test of the note stays for the box.
3. `sizeAtFloor` in `resolution-floor.ts` has only its test as a user now. The lane leaves it, because T-CAP-165 and the
   spec of the size floor name it.
4. The `loading` counter of the cameras slice becomes a list `loadingIds` of request ids. `loading` is its length.
   `serverDisconnected` clears the list. A request that ends after the lost server is not in the list and changes
   nothing. A counter went to 0 at that end and unlocked the box while the next request ran.
   The handlers of `camerasConnectOrUpdate` and `detectCameras` change `applyingIds`, `error` and `selectionSending`
   only when the request id is in `loadingIds`. The test T-REQ-204 shows this (it failed without the check).
5. The lane adds the test T-REQ-195 (B): a refused resolution pick shows the applied size again, with no retry.

6. The custom resolution size is gone with `CameraConfigResolution`. No live UI had it: the settings box offers
   presets only. This is a visible change for the user to confirm: the UI has no custom resolution size.
   `specs/windows-capture.md` 22.2 and `specs/camera-requests.md` 1.8a name the deletion.
7. The i18n key `smallestSizeIs640x360` stays, with its locale test. It has no user in the UI now.

## Reason

The user decided the deletion (Q1452). A proof by the import graph from the app entry keeps the lane safe. The id list
is the smallest change that ends the edge: it needs no new state beyond the list.

## Evidence

The import graph from `src/main.tsx` and `electron/` shows the nine deleted files as unreached. A search of the names
in `src`, `electron`, the configs and the workflows finds only imports among the deleted files and the one test of
decision 2. The new unit test in `camera-updates.test.ts` shows the late end. The old counter gave 0 for it.
T-REQ-195 (B) passed with no product change.

## Open work

None.
