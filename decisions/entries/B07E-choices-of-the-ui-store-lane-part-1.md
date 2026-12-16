# B07E — Choices of the ui-store lane, part 1: pause tests, one grid module, fewer stored copies, one reset helper

**Status:** proposed, 2026-12-15 (lane `ui-store`, finding 8 of the native-jpeg code review, part 1).

## Decision

1. The requests of the camera list pause while the list is not shown (the Playback page): the tick requests, the
   rescan and the automatic Detect of the list. Each due request goes when the list shows again, one time. The
   automatic Detect of the camera settings overlay of the Playback page is not paused, as today
   ([camera-requests.md 1.8](../../specs/camera-requests.md#18-ui)). T-REQ-205
   to T-REQ-207 pin this order at the present code, before part 2 moves the requests out of the panel.

## Reason

- The move of part 2 changes when the requests run. Tests that pass at the present code show that the move keeps the
  order (CR6 of the code review: the requests still pause on the Playback page).

## Consequences

- Part 2 waits for another session: the request listener, the retry thunk and the removal of `loading`,
  `hasConfigMismatch` and `metrics`.
