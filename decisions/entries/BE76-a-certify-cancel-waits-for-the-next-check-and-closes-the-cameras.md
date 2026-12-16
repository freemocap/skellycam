# BE76 — A certify cancel waits for the next check and closes the cameras

**Status:** proposed, 2026-12-16 (lane `cancel-grace`; CR23, and the answers CR29 b, CR32, CR33 and CR34 of the user).

## Decision

1. A cancel or an abandon in the session of certify is held to the next check boundary, outside a window of the
   auto focus step too (`specs/certify.md` 9.3, option D of CR29). `_drive` kills nothing. It answers the next
   `begin` with `False`. The session raises `Stopped`, closes its camera group with the close of the product, which
   restores each camera, and ends clean. Phase G then opens no camera. The check that ended keeps its row.
2. The hold and a window of 5.4.1 share one limit: `FOCUS_RESTORE_LIMIT_S` (23 s) from the cause, or the close limit
   after `closing`. At the limit the stop is a `grace` stop. A passed deadline ends the hold. The reason follows
   `stops.cause()`: a cancel wins over the end of the budget. Only `over-budget` is a kill (9.3.1 rule 10).
3. `refused` keeps the meaning of 5.4.1 item 5: only a refusal in a window sets it.
4. The apply of the take step that takes a camera that is not ready out of the group can still run after the cancel.
   It is a close of the product with the restore, and it writes no control. No change.
5. `GRACE_S` is 14 s [U CR32]: the heartbeat lapse of a camera process (up to 10 s), one stall read (2 s), and the
   restore and the close of the Kiyo Pro (1.0 to 1.3 s, measured on 2026-12-16). The worst case of a cancel is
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
   ended by itself. The rows of the probe that did not end stay `not-run` `cancelled`.

## Reason

- The kill at a cancel left each camera with a step running in the changed state, and FreeMoCap and the command gave
  the person a notice to replug or restore. The user chose to match FreeMoCap: a cancel puts each camera back
  (Q1364, Q1369, CR29 b).
- At the next check boundary the session holds no control call in flight, so its own close is the safe end. The 23 s
  limit and the `grace` stop keep a stuck call from holding the cancel for ever.
- The reason of q6 of X8XE was a camera in an unknown state after a kill. A probe that ran its own restore and close
  is not in an unknown state.

## Consequences

- A typical cancel returns in a few seconds and the close of each camera (0.27 s to 1.3 s), with no phase G.
- The worst case grows from 38 s + 14.5 s for each camera (the bound before, with the kill) to 52.5 s + 14.5 s. A cancel in the OpenCV block takes at most
  about 21 s: the cause 0.2 s, the drain `GRACE_S`, then the kill (5 s) or the re-check (6.5 s).
- Request outside this repository: skellyspecs contract 2.4 and 2.5 (a cancel can let the running check end; a check
  that ended keeps its result; a documented grace before the kill).
- FreeMoCap follows the new bound: `CAMERA_CANCEL_GRACE_SECONDS = 53 + 14.5 * 8` (FreeMoCap ADR-CK2N, commit
  `fdf95892`), pulled into `skellycam/certify_app/`.

## Evidence

- Code facts at `3d8440bfb`: `session_host._drive`, `session.run` (its `finally` calls `close_step`),
  `opencv_block._opencv_camera`, `opencv_rate.measure`.
- A scratch probe (Windows 11, Python 3.13.18, spawn, one run, no camera): after `send(None)` the poll of the child is
  true; after the parent closes its end, the poll raises `BrokenPipeError`. Thus the child treats `OSError` and
  `EOFError` as a halt. The script was not kept.

## Alternatives rejected

- The `grace` stop of a time-out at once at each cancel (the first design of the lane): each camera with a step
  running still got `camera-not-restored` and a hold until a replug, and the restore had only about 2 s after the
  heartbeat lapse.
- A drained probe that trusts its own restore (option b of H1): on Windows the restore sets only auto exposure, so a
  manual "before" exposure stays wrong. The re-check makes it true.
