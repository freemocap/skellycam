# B07E — Choices of the ui-store lane, part 1: pause tests, one grid module, fewer stored copies, one reset helper

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), [`specs/player.md#10-host-integration-in-skellycam-ui-l1-l4-l5-agent-31`](../../specs/player.md#10-host-integration-in-skellycam-ui-l1-l4-l5-agent-31), [`specs/player.md#123-test-list`](../../specs/player.md#123-test-list), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (lane `ui-store`, finding 8 of the native-jpeg code review, part 1)).

## Decision

1. The requests of the camera list pause while the list is not shown (the Playback page): the tick requests, the
   rescan and the automatic Detect of the list. Each due request goes when the list shows again, one time. The
   automatic Detect of the camera settings overlay of the Playback page is not paused, as today
   ([camera-requests.md 1.8](../../specs/camera-requests.md#18-ui)). T-REQ-205
   to T-REQ-207 pin this order at the present code, before part 2 moves the requests out of the panel. Part 2 removes
   the automatic Detect of the list (CR17, [ADR-32PN](32PN-choices-of-the-ui-store-lane-part-2.md)).
2. The tile layout math of the three grids (live view, canvas player, video player) is one pure module,
   `skellycam-ui/src/components/playback/tile-grid.ts`, with the unit test T-PLAY-109. It is not a `<TileGrid>`
   component: each host keeps its own size measure, its own layout state and its own draw path. The canvas player
   keeps its `onDrawn` path as it is (no `Tile` subclass).
3. The cameras slice does not store `isLoading`: `selectIsLoading` gives `loadingIds.length > 0`. The selectors that no
   file reads are deleted (the four mismatch selectors, `getConfigDifferences`, `selectActualCameraConfigs`,
   `selectCameraCount` and `selectHasConnectedCameras`). The fields `loading`, the per-camera `hasConfigMismatch` and
   `metrics` stay until part 2 changes `cameras-thunks.ts`, which reads or writes them.
4. One helper `resetLive(state)` of the cameras slice clears the live part of each row and the selection. A close of
   all cameras and a lost server use it. The lost server also clears its other fields, as before.
5. The record button of the collapsed sidebar is disabled while a camera is `adjusting`, with the tooltip "Setting
   exposure…", as the record button of the recording panel. It stays enabled while a recording runs, so that a stop is
   always possible (T-REQ-208; finding L1 of the review of the contract lane). `CollapsedToolbar` is exported only for
   this test.

## Reason

- The move of part 2 changes when the requests run. Tests that pass at the present code show that the move keeps the
  order (CR6 of the code review: the requests still pause on the Playback page).
- The three grids had three copies of the same tiling, drop and row height math. Pure functions are easy to test,
  and each host keeps the parts that differ.
- A stored copy of a value that a selector can give drifts when one writer forgets it.

## Consequences

- Part 2 waits for another session: the request listener, the retry thunk and the removal of `loading`,
  `hasConfigMismatch` and `metrics`.

## Alternatives rejected

- A `<TileGrid>` component: the hosts differ in their measure, their state and their draw path, so a component needs
  many options.
- A `Tile` subclass for the canvas player: no gain in size.
