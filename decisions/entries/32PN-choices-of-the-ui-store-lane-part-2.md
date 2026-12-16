# 32PN — Choices of the ui-store lane, part 2: one writer of the stored settings, one automatic Detect, the request listener

**Status:** proposed, 2026-12-16 (lane `ui-store`, finding 8 of the native-jpeg code review, part 2; CR16 and CR17 of
the user).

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

## Reason

- CR16 of the user: the stored settings were lost when a live state with a fall back to 30 fps came before the
  first detection (it wrote the empty list), and the `AUTO` of a search was not stored when the held value did not
  change. With 11 writers, each new reducer could forget the write.
- Item 4: a stored copy of a derived value can go stale; `loading` and `loadingIds` were two counts of one thing.
- Item 5: the panel and the tile built the same request in two copies.
- CR17 of the user: two effects sent two full detections one after the other at each connect with an empty list.

## Consequences

- An action that changes nothing stored writes nothing; before, most actions wrote the same text again.

## Evidence

- Mutants of the predicate of the persist listener (a `camera-list` harness run each): no compare of the desired
  config fails T-REQ-211 and T-REQ-212; a write at each action fails T-REQ-210. No compare of the tick survives: each
  change of a tick also makes a new desired config (`use_this_camera`, `keepTicks`, `withChosenRate`), so no reachable
  action changes only the tick. The compare stays, because the tick is a stored field.
