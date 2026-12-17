# BE76 — A certify cancel waits for the next check and closes the cameras

**Status:** absorbed into [`specs/certify.md#25-checked-camera-models-and-the-local-record-u-a`](../../specs/certify.md#25-checked-camera-models-and-the-local-record-u-a), [`specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p`](../../specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p), [`specs/certify.md#93-cancel-and-time-limits-a`](../../specs/certify.md#93-cancel-and-time-limits-a), [`specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4`](../../specs/certify.md#931-ctrl-c-and-the-child-processes-of-a-run-brh4), [`specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076`](../../specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076), 2026-12-16 (commit to dom/review-fixes; was accepted, 2026-12-16 (user, CR37); was proposed, 2026-12-16 (lane `cancel-grace`; CR23, and the answers CR29 b, CR32, CR33 and CR34 of the user)).

## Decision

1. A cancel or an abandon in the session of certify is held to the next check boundary, outside a window of the
   auto focus step too (`specs/certify.md` 9.3, option D of CR29). `_drive` kills nothing. It answers the next
   `begin` with `False`. The session raises `Stopped`, closes its camera group with the close of the product, which
   restores each camera, and ends clean. Phase G then opens no camera. The check that ended keeps its row.
2. The hold and a window of 5.4.1 share one limit: `FOCUS_RESTORE_LIMIT_S` (23 s) from the cause, or the close limit
   after `closing`. At the limit the stop is a `grace` stop. A passed deadline ends the hold. The reason follows
   `stops.cause()`: a cancel wins over the end of the budget. Only `over-budget` is a kill (9.3.1 rule 10).
3. `refused` keeps the meaning of 5.4.1 item 5: only a refusal in a window sets it.
4. The apply of the take step that removes a camera that is not ready can still run after the cancel: a close of
   the product with the restore, no control write. No change.
5. `GRACE_S` is 14 s [U CR32]: the heartbeat lapse of a camera process (up to 10 s), one stall read (2 s), and the
   restore and the close of the Kiyo Pro (1.0 to 1.3 s, Evidence). The worst case of a cancel is
   52.5 s + 14.5 s for each camera.
6. The rule of 2.5 stays [U CR33]. A cancel in the open step lets the open end, so `opens` can get a result and the
   run writes the row. The model then counts as checked, and the row is no local pass.
7. The OpenCV probe [U CR34]. At a cancel the block sends a halt through a one-way pipe, and reads the events of the
   probe until `end` or `GRACE_S`. The probe sees the halt at each frame and at each new stage (except `restore`),
   so no check with camera writes starts after the cancel. At `Stopped` it restores the exposure and closes the
   source, as on an error. A probe that ended by itself takes the path of a normal end: on Windows, the Media
   Foundation re-check to the "before" values; no hold when that worked. A probe that did not end in the grace is
   killed, and keeps the result of before: `camera-not-restored`, held, never opened again. This changes question 6
   of [ADR-X8XE](X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md) (8.3 item 14) only for a probe that
   ended by itself after it began its open. The rows of the probe that
   did not end stay `not-run` `cancelled`. A Ctrl-C with no handler in the block (9.3.1 rule 9.3) now gets the same
   halt and up to `GRACE_S`, in place of a kill at once; the call still raises with no report.

## Reason

- The kill at a cancel left each camera with a step running changed, with a notice to replug or restore. The user chose to match FreeMoCap: a cancel puts each camera back
  (Q1364, Q1369, CR29 b).
- At the next check boundary the session holds no control call in flight, so its own close is the safe end. The 23 s
  limit and the `grace` stop keep a stuck call from holding the cancel for ever.
- q6 of X8XE was for a camera in an unknown state after a kill; a probe that ran its own restore and close is not.

## Consequences

- A typical cancel returns in a few seconds and the close of each camera (0.26 s to 1.3 s), with no phase G.
- The worst case grows from 38 s + 14.5 s for each camera (the bound before, with the kill) to 52.5 s + 14.5 s. A cancel in the OpenCV block takes at most
  about 21 s: the cause 0.2 s, the drain `GRACE_S`, then the kill (5 s) or the re-check (6.5 s).
- Request to skellyspecs, contract 2.4 and 2.5: a cancel lets the running check end, which keeps its result; a
  documented grace before the kill.
- FreeMoCap follows the new bound: `CAMERA_CANCEL_GRACE_SECONDS = 53 + 14.5 * 8` (FreeMoCap ADR-CK2N, commit
  `fdf95892`), pulled into `skellycam/certify_app/`. At 8 cameras: 168.5 s, 0.5 s under the wait, without the
  collect and a stuck driver call; past it FreeMoCap kills the tree with no restore (9.3.1 rule 10).

## Evidence

- Code facts at `3d8440bfb`: `session_host._drive`, `session.run` (its `finally` calls `close_step`),
  `opencv_block._opencv_camera`, `opencv_rate.measure`.
- The halt pipe: [`probe_halt_pipe_end.py`](../scripts/probe_halt_pipe_end.py), Windows 11, Python 3.13.18, spawn,
  no camera, 3 runs, the same result in each: the poll of the child is false at the start; true after `send(None)`;
  true after the parent closes its end with no send, and `recv()` then raises `EOFError`. The child also treats
  `OSError` and `EOFError` from the poll as a halt (an unkept earlier probe noted `BrokenPipeError`).
- The close times: [`measure_cancelled_start_close.py`](../scripts/measure_cancelled_start_close.py) on real
  cameras, `dom/review-cancel-start` at e75e4f57c, Windows 11, Python 3.13.18, one run on 2026-12-16: 20 cancelled
  starts (the 5 groups of its command, each at 0.1, 0.8, 1.6 and 2.6 s), each then opened and closed again.
  `t_close_ms` of the product, closes and min to max:

  | Camera | After the cancel | After a new open (restored) |
  |---|---|---|
  | C930e | 8, 379 to 389 ms | 8, 350 to 394 ms |
  | C922 | 7, 316 to 348 ms (one close with no time) | 8, 319 to 341 ms |
  | Generic | 4, 264 to 265 ms | 4, 263 to 267 ms |
  | Kiyo Pro | 4, 1002 to 1295 ms | 4, 1092 to 1099 ms |

  After the cancel 13 closes restored; the others had nothing to restore. No wedge. The raw log is not in git.

## Alternatives rejected

- The `grace` stop at once at each cancel (the first design): each camera with a step running still got
  `camera-not-restored` and a hold, and the restore had about 2 s after the heartbeat lapse.
- A drained probe that trusts its own restore (option b of H1): on Windows the restore sets only auto exposure, so a
  manual "before" exposure stays wrong. The re-check makes it true.
