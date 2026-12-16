# W9YE — Choices of the helpers review lane: two helpers, five repeated-code items stay as they are

**Status:** absorbed into [`specs/preview-4b.md#41-the-connection-of-previewrelay-to-the-endpoint`](../../specs/preview-4b.md#41-the-connection-of-previewrelay-to-the-endpoint), [`skellycam/tests/preview/test_endpoint.py`](../../skellycam/tests/preview/test_endpoint.py), [`specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list`](../../specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (agent; the rest of finding 7 of the code review, which the user approved under CR4; Q1 and Q2 of the lane design answered by the coordinator)).

## Decision

1. `WebsocketServer._until_end(work, name)` holds the end of the preview relay, the log relay and the state sender
   (preview-4b.md 4.1 item 2). A cancel, a disconnect, an `AssertionError` or a `RuntimeError` that names a close
   ends the task with one log line. Another `RuntimeError` goes on to the caller. Another error logs, sets the global
   kill flag and goes on. Each end calls `_signal_shutdown`. The state sender logs "Ending state sender task..." after
   it, as before. The loops are in `_send_logs` and `_send_states`; the three task names stay.
   `get_websocket_log_queue()` stays before the guarded part.
2. Three log texts change. No spec or test fixes them:
   "Websocket closed during preview send" becomes "... during preview relay send";
   "Websocket closed during state send" becomes "... during state sender send";
   "Error in websocket log relay" becomes "Error in log relay". Each other text stays.
3. `_http_errors` in `camera_router.py` wraps the endpoint function of five routes: detect, apply, record start,
   record stop and close all. A `RequestRefused` gives its status and its detail (also a dict). Another error gives
   one ERROR line "Error in <url>: <type> - <text>" with its traceback and 500 with the text. Dependencies, request
   validation and response validation stay outside it. Each answer and the OpenAPI stay byte for byte. The
   microphone route (sync) and the exposure search (no 500 branch) keep their own clauses.

## Reason

- A handler on the app does not reach FreeMoCap: FreeMoCap mounts `camera_router` on its own app, which has no
  handler for `RequestRefused`. Its refusals would become 500. A decorator travels with the router.
- A route class also travels with the router, but it wraps each route. It would change the fault answer of the
  exposure search, the state and the timings routes (JSON text in place of "Internal Server Error"). Without its 500
  branch it saves no line. The coordinator chose the decorator (Q2).
- The three websocket clauses were the same but for their texts. One method with one name keeps them the same.
  The coordinator accepted the three text changes (Q1).

## Evidence

- Product code: 27 lines fewer (`websocket_server.py` 275 to 255, `camera_router.py` 287 to 280). The OpenAPI of the SkellyCam app and of an app with the FreeMoCap mount (a
  prefix and a dependency) is byte for byte the same before and after.
- Tests: `test_each_task_of_the_connection_ends_by_the_kind_of_its_error` (`preview/test_endpoint.py`, 18 cases) and
  the three tests of the mount in `capture/test_camera_router.py`. They pass before and after the change.

## Alternatives rejected

- `CameraRings`, one record for each camera: the three ring dicts are written together in two methods only, on the
  event loop. FreeMoCap reads `ring_readers` and `ring_infos` as dicts, so a record needs two more properties.
  `ring_snapshot()` gives no readers, so the preview relay cannot use it.
- One atomic JSON writer: the copies differ on purpose (fsync and the retry of the take files, the reserved name of
  the certify report, the platform newline of `camera_checks.json`, the private mode and the process temp name of the
  restore files). One writer changes file bytes or a fault path, or needs an option for each copy.
- One `_ignore_ctrl_c` for the three copies: it saves at most 3 lines, and it breaks rule 7.1 of certify.md 9.3.1
  (`children.py` imports only the standard library) and the per-module check of T-CERT-257. `run._sentinels` does
  not repeat `bounded._poll`: it waits on several handles.
- `StepSet.bracket`: a context manager costs 241 ns against 39 ns when the timings are off, and the frame brackets
  share one clock read (capture-timings.md 5.3). Only four event brackets could use it: more lines than it saves.
  `StepSet.add` makes a step for a new id on purpose (5.1).
- `bounded.call(cancelled=)` for the certify waits: `bounded.call` also counts the abandoned calls, raises `hung`
  and gives no partial result, so the waits would change. `run.py` belongs to the certify split.

## Not repeated

- A statement that moves into a guarded part changes its fault answer: `get_websocket_log_queue()` stays outside
  `_until_end`, and each wrapped route had no statement before its `try`.
- A `StopIteration` that a statement raises directly in `_send_logs` or `_send_states` leaves the coroutine as a
  `RuntimeError` (PEP 479). It then ends the task with no kill flag; before, it set the flag. Nothing in those two
  loops raises it today: the state read that can raise it has its own `try`.
- `close/all` now gives a `RequestRefused` its own status and detail, not 500. Nothing can raise it there:
  `close_all_camera_groups` catches each error of a group.
