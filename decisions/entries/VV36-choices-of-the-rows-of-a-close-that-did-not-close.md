# VV36 — Choices of the rows of a close that did not close

**Status:** absorbed into [`specs/certify.md#361-rules-of-the-rows`](../../specs/certify.md#361-rules-of-the-rows), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), 2026-12-08 (commit to dom/speed-f6-absorb; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The user decided Q1154 ([ADR-73MF](73MF-decision-of-the-user-on-the-certify-close-step-after-a-ring-that-does-not-close.md)).
`specs/certify.md` 3.6.1 and T-CERT-179 to T-CERT-181 state these choices:

1. The close step catches only `CamerasNotClosed`. Another error of the close raises at once, as before
   (T-CERT-181). `close_all_camera_groups` turns each error of a group close into `CamerasNotClosed`, so another
   error comes only from outside the loop of the groups.
2. The failed close goes on the existing row `<label>:live-at-close` of each camera of the error. No new row and no
   new reason code: the reason is the class name `CamerasNotClosed` (15 allows a class name). A product failure
   code of the camera wins.
3. The step raises the same error object after its rows. The run ends as a crash of the session: no record row.
   Each touched camera of the error that is not wedged gets the fact `camera-not-restored`, so phase G does not
   open it again and it keeps its cleanup row and notice, as before. Phase G gives each other touched camera the
   plain open of a crash, because its row now has a result. Before, phase G gave it `camera-not-restored` with no
   open.
4. When the error names no camera whose `live-at-close` the close judges (only a key `group:<id>`, or only
   cameras that left or are wedged), the step raises at once, as before (T-CERT-180): each such row stays `not-run`
   `CamerasNotClosed`. Thus a failed close never reads as a close of each camera.
5. A camera that closed now gets `live-at-close` `pass` (before: `not-run`), and its item can be `pass` (before:
   `partial`). The item of the camera of the error is `fail` (before: `partial`), which is stronger.

## Reason

1. The narrow catch changes only the case that the user decided.
2. The row already means "the camera closed with no failure". A class name keeps the cause in the report, as the
   `not-run` row did before.
3. The raise keeps the crash. A camera that did not close can still hold its ring or its process: opening it
   again is a change of camera safety that nobody decided.
4. With no camera to name, the rows would all read `pass`: the report would look more passing than before.

## Evidence

Code facts: `Session.close_step` in `skellycam/core/certify/session.py`; `close_all_camera_groups` in
`skellycam/core/camera_group/camera_group_manager.py`; `_phase_g` in `skellycam/core/certify/run.py` (a camera
with a `release` fact is not opened). The run before the change (two good fakes, the first ring fails): both
`live-at-close` `not-run` `CamerasNotClosed`, both items `partial`, `camera-not-restored` for both, no record row.

## Alternatives rejected

- A new reason code `not-closed`: one more code in `REASON_CODES.md` for no gain.
- No raise after the rows: the run would record the models and skip the re-check of phase G.
