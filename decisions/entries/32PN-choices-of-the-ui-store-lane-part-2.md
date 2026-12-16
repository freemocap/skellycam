# 32PN — Choices of the ui-store lane, part 2: one writer of the stored settings, one automatic Detect, the request listener

**Status:** proposed, 2026-12-16 (lane `ui-store`, finding 8 of the native-jpeg code review, part 2; CR16 and CR17 of
the user).

## Decision

1. The stored camera settings have one writer: a listener of the store (`startPersistingCameraSettings` of
   `camera-listeners.ts`). It writes after each action that adds or removes a row, or changes the tick or the desired
   config of a row. No reducer writes them. The key, the entry format and the load do not change; the prune of the
   detect thunk and the removal of a corrupt key stay (CR16).
2. The store gets one listener middleware (`store/listener.ts`), prepended in `store/store.ts`.

## Reason

- CR16 of the user: the stored settings were lost when a live state with a fall back to 30 fps came before the
  first detection (it wrote the empty list), and the `AUTO` of a search was not stored when the held value did not
  change. With 11 writers, each new reducer could forget the write.

## Consequences

- An action that changes nothing stored writes nothing; before, most actions wrote the same text again.

## Evidence

- Mutants of the predicate of the persist listener (a `camera-list` harness run each): no compare of the desired
  config fails T-REQ-211 and T-REQ-212; a write at each action fails T-REQ-210. No compare of the tick survives: each
  change of a tick also makes a new desired config (`use_this_camera`, `keepTicks`, `withChosenRate`), so no reachable
  action changes only the tick. The compare stays, because the tick is a stored field.
