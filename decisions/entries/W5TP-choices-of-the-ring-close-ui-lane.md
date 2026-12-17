# W5TP — Choices of the ring close UI lane

**Status:** absorbed into [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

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
   only after the server removed a group whose processes ended. A lost server is not such a state only when
   `serverDisconnected` sets `serverPid` to null, and that occurs only at `DISCONNECTED` or `FAILED`. An unexpected
   drop of the connection goes to `RECONNECTING`, which keeps the old `serverPid` and the old `cameraGroups` array.
   Thus a new server process that answers within the 3 s with no group passes the check. This limit needs a crash of
   the server and a manual relaunch within 3 s: no automatic restart of the server exists.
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

## Evidence

- T-REQ-158 (C) guards the item 1 rule "a live state that came after the close request": the array of the live state
  from before the close is empty and no live state comes after it. With the comparison `cameraGroups !== before`
  removed from the check, the test fails ("no reopen: the live state from before the close does not count",
  expected 1, received 2). With the comparison, it passes.

## Not verified

- No run used a real server or a real camera. Each test uses the fake server of the harness page `camera-list`.
- The 3 s limit has no test at its edge.
- A restart of the server only, that reconnects through `RECONNECTING`, does not clear the ring warning [NV].
- A reload of the app clears the warning, also when the server still holds the memory [NV].
- Other clients that call the API at the same time were not examined.
- Linux and macOS [NV].

## Alternatives rejected

- Read "rings did not close" in the `detail` text: the text is not a contract, and the text of one close can hold
  both kinds of failure.
- Wait only for a live state that comes after the answer: the server can send the state with no group before the
  answer arrives, and then no later state comes (it sends only a change).
