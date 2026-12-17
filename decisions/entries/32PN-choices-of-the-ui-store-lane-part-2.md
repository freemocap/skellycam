# 32PN — Choices of the ui-store lane, part 2: one writer of the stored settings, one automatic Detect, the request listener

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#18a-each-setting-applies-at-once`](../../specs/camera-requests.md#18a-each-setting-applies-at-once), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), [`specs/preview-4b.md#56-the-grid-and-the-camera-list`](../../specs/preview-4b.md#56-the-grid-and-the-camera-list), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-16 (lane `ui-store`, finding 8 of the native-jpeg code review, part 2; CR16 and CR17 of the user)).

## Decision

1. The stored camera settings have one writer: a listener of the store (`startPersistingCameraSettings` of
   `camera-listeners.ts`). It writes after each action that adds or removes a row, or changes the tick or the desired
   config of a row. No reducer writes them. The key, the entry format and the load do not change; the prune of the
   detect thunk and the removal of a corrupt key stay (CR16).
2. The store gets one listener middleware (`store/listener.ts`), prepended in `store/store.ts`.
3. The UI sends one automatic Detect, from the overlay of the camera page (`CamerasViewSettingsOverlay.tsx`), when it is
   connected and the list is empty. The camera list has no automatic Detect (CR17). The camera page always mounts the
   overlay, and each route other than /playback is the camera page, so each connect with an empty list still detects;
   the Playback page mounts the overlay when a take is loaded, as before (T-REQ-209).
4. The store keeps no `loading`, `hasConfigMismatch` or `metrics`. `selectIsLoading` (`loadingIds`) replaces
   `loading`. A mismatch is `!areConfigsEqual(actualConfig, desiredConfig)`, computed by the camera-list harness, the
   one reader. No code set `metrics`.
5. `retryCameras(ids?)` of `cameras-thunks.ts` builds and sends the retry request: "Update Cameras" (no `ids`: the
   ticked failed cameras of `pendingCameraChanges`) and the Retry of a tile (`[cameraId]`). It reads the store at the
   click, not the values of the last render. `camera-number.test.ts` now asserts the request text in the thunk, one
   sender of a retry list in the thunks, and no `retry:` in the panel or the tile (before: one in the panel).
6. A store listener sends the tick requests and the rescan (`startCameraRequests` of `camera-listeners.ts`), in place
   of two effects of the panel. The panel starts it at mount and stops it at unmount, so the pause of the hidden list
   stays. It runs at the start and after each action: the tick request on the state of the action, then the rescan on
   a fresh read, only when `deviceChanges`, `detectedChanges`, the loading flag or the recording changed (the inputs of
   the old effect). Each start makes a new effect, because RTK merges a listener with the same effect. The gate of
   unchecked models (ADR-F0RK) does not change this: a refused tick leaves `selectionPending` by `pendingAfterReject`,
   so the other ticks go at the rejected action, as at the render after it before. No text that T-CERT-379 reads moved.

## Reason

- CR16 of the user: the stored settings were lost when a live state with a fall back to 30 fps came before the
  first detection (it wrote the empty list), and the `AUTO` of a search was not stored when the held value did not
  change. With 11 writers, each new reducer could forget the write.
- Item 4: a stored copy of a derived value can go stale; `loading` and `loadingIds` were two counts of one thing.
- Item 5: the panel and the tile built the same request in two copies.
- Item 6: an effect after a render read render values, older than the store; the listener reads the action. With the
  automatic Detect of the list gone, the tick request is the first step, so the state of the action is the fresh
  state (finding B1 of the design review). A close that a detection adds now goes first, at the answer of the
  detection, and the Detect of the overlay goes after the render, while the close runs. Before, the panel's Detect,
  the close and the overlay's Detect went in that order. In both, the close and a Detect run at the same time.
- CR17 of the user: two effects sent two full detections one after the other at each connect with an empty list.

## Consequences

- An action that changes nothing stored writes nothing; before, most actions wrote the same text again.
- "Update Cameras" reads the store at the click (item 5). When no ticked camera is failed any more at that moment, the
  request is empty and the error line shows its error; before, the list of the last render went (one frame).

## Evidence

- Mutants of the predicate of the persist listener (a `camera-list` harness run each): no compare of the desired
  config fails T-REQ-211 and T-REQ-212; a write at each action fails T-REQ-210. No compare of the tick fails T-REQ-212 at
  the tick of a camera that was stored unticked: `use_this_camera` is not stored and loads as `true`, so that tick
  changes only `selected`, and Immer keeps the desired config.
- T-REQ-209 mounts the overlay and the list together, so it shows one Detect, not which of the two sends it. One
  assertion cannot show the sender; a case with only the overlay would need a second harness mode, which this lane
  did not add.
- Mutants of the request listener (the `camera-list` browser tests each): the rescan before the tick request, and the
  rescan on the state of the action, fail T-REQ-206; the rescan with no compare of its inputs fails T-REQ-207; no stop
  at unmount fails T-REQ-205 (A) to (E); no first run at the start fails T-REQ-205 (A) to (E); no `selectionSettled`
  survived the old tests and fails the new T-REQ-213. "The tick request reads fresh" is now the same code as item 6.
