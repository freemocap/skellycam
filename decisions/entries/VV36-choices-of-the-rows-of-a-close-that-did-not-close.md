# VV36 — Choices of the rows of a close that did not close

**Status:** proposed, 2026-12-03 (agent of the lane `dom/certify-close`).

## Decision

The user decided Q1154 ([ADR-73MF](73MF-decision-of-the-user-on-the-certify-close-step-after-a-ring-that-does-not-close.md)).
`specs/certify.md` 3.6.1 and T-CERT-179 state these choices:

1. The close step catches only `CamerasNotClosed`. Another error of the close raises at once, as before.
   `close_all_camera_groups` turns each error of a group close into `CamerasNotClosed`, so another error comes only
   from outside the loop of the groups.
2. The failed close goes on the existing row `<label>:live-at-close` of each camera of the error. No new row and no
   new reason code: the reason is the class name `CamerasNotClosed` (15 allows a class name). A product failure
   code of the camera wins.
3. The step raises the same error object after its rows. The run then ends as a crash of the session, as before:
   no record row, and phase G re-checks the touched cameras.
4. A camera of the error with no `live-at-close` row in the close (not in the cameras that the close judges), and a
   key `group:<id>`, get no row. The raise still shows the failure.
5. A camera that closed now gets `live-at-close` `pass`, and its item can be `pass`. Before, both cameras were
   `partial`. The camera of the error is `fail`, which is stronger than `partial`.

## Reason

1. The narrow catch changes only the case that the user decided.
2. The row already means "the camera closed with no failure". A class name keeps the cause in the report, as the
   `not-run` row did before.
3. The raise keeps each consequence of a crash, so no verdict is weaker for the camera of the error.

## Evidence

Code facts: `Session.close_step` in `skellycam/core/certify/session.py`; `close_all_camera_groups` in
`skellycam/core/camera_group/camera_group_manager.py`. The run before the change (two good fakes, the first ring
fails): both `live-at-close` `not-run` `CamerasNotClosed`, both items `partial`, `camera-not-restored` for both,
no record row.

## Alternatives rejected

- A new reason code `not-closed`: one more code in `REASON_CODES.md` for no gain.
- No raise after the rows: the run would record the models and skip the re-check of phase G.
