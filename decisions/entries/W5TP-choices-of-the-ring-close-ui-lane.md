# W5TP — Choices of the ring close UI lane

**Status:** proposed, 2026-12-04 (agent of the lane `dom/ring-close-ui`; the user did not decide these points).

## Decision

The user decided Q1174 on 2026-12-04 ([ADR-ZBR3](ZBR3-decision-of-the-user-after-a-ring-fails-to-close.md)). The
lane made these choices. Each is in `camera-requests.md` 1.8.

1. **The reopen reads the live state.** The answer of Close All does not tell "only a ring failed" from "a camera
   did not close": both are HTTP 500 with a text in `detail`. The live state tells it: a group whose processes ended
   leaves `camera_groups`, and a group with a camera that did not close stays (`host-api.md` 6, Q1152). Thus, when
   the close of the reopen answers with an error, the reopen goes on only when a live state that came after the
   close request shows no camera group. The UI waits up to 3 s for it (the server sends the state when it changes,
   at most about once a second). Else the apply fails with the error of the close, and nothing opens.
2. **Why this never opens a camera that did not close.** The close answers 500 only when a group was there at its
   start. A live state from before the close shows that group. A live state with no group, after a 500, can come
   only after the server removed a group whose processes ended. A lost server (`serverPid` null) is not such a state.
3. **The error text.** A close that answers with an error shows "Failed to close cameras: <detail>" in the error
   line (`role="alert"`), with the `detail` text of the server, not the HTTP status text. After a reopen that went
   on, the line keeps this text: it is the only report of a ring that failed at that close.
4. **The Close All button** is usable again when its close answers with an error. After a close that answers 200,
   it waits for the live state with no group, as before.
5. **The ring warning** adds the cameras of each later `ring_not_closed` item, each one time, after the cameras
   that it shows. Only `serverDisconnected` clears it. This replaces item 3 of
   [ADR-VV21](VV21-choices-of-the-ring-warning-and-bundled-font-lane.md) ("each apply answer replaces it").

## Reason

1. A new field in the close answer would change the server; the lane is a UI lane, and the live state already
   holds the fact.
2. 3 s covers three state sends; a camera that did not close keeps its group, so a longer wait opens nothing more.

## Alternatives rejected

- Read "rings did not close" in the `detail` text: the text is not a contract, and the text of one close can hold
  both kinds of failure.
- Wait only for a live state that comes after the answer: the server can send the state with no group before the
  answer arrives, and then no later state comes (it sends only a change).
