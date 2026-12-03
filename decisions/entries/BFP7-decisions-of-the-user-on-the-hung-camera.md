# BFP7 — Decisions of the user on the hung camera (Q1150, Q1155, Q1156, Q1158)

**Status:** absorbed into
[`specs/windows-capture.md#71-detection-on-windows-d11`](../../specs/windows-capture.md#71-detection-on-windows-d11),
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
[`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list),
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
2026-12-03 (commit to dom/hung-camera; was accepted, 2026-12-03 (user, Q1150, Q1155, Q1156, Q1158; relayed by the
supervisor)).

## Decision

The word of the user for each question was "agree". This accepts the recommendation of each question:

1. **Q1155.** A camera that hangs during an automatic rescan is held. The rescan does one more pass and answers
   normally (HTTP 200). The row of that camera is marked "needs Detect" (`needs_detect`). This changes a recorded
   choice of [ADR-13D4](13D4-choices-of-the-hot-plug-lane.md) (item 19): before, the rescan answered with an error.
2. **Q1156.** A manual Detect skips a camera that hung earlier in this server run. It reports that camera as hung
   and lists the other cameras. The hung camera then needs a replug or an app restart to be read again. Its row
   says so.
3. **Q1158.** The detection of the apply request takes the same detection lock as the rescans and skips the held
   cameras. One rule for each path that reads the modes of a camera.
4. **Q1150.** The hardware test T-CAP-68 (not built) changes its pass condition from "Quick Sync is used on the
   development machine" to "the software encoder is used and no frame is held". This is a change of the spec row
   only.

## Reason

1. Q1155: with the error, the other cameras plugged in at the same moment stay out of the list until the next plug.
2. Q1156: before, each Detect waited 5 to 7 s on the hung camera and failed.
3. Q1158: the apply path took no lock and passed no hold, so it could read a held or hung camera at the same time
   as a rescan (third review of lane C, [evidence](../evidence/13D4-third-review-of-the-hot-plug-lane.md),
   question 2).
4. Q1150: Quick Sync is out of live capture
   ([ADR-QT8V](QT8V-decisions-of-the-user-on-quick-sync-out-of-live-capture.md)); item 14 of
   [ADR-E30T](E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md) asked what the test asserts in its
   place.

## Evidence

Code facts on `dom/hung-camera` at 0b9f4feab:

- `CameraGroupManager._create_or_update` (`camera_group_manager.py`) calls `detect_available_cameras()` with no
  `known`, no `hold` and no `detect_lock` when a selected camera is not in `detected_cameras`. It replaces
  `detected_cameras`. A hang in it raises to HTTP 500 and does not add the camera to `hung_camera_ids`. The recording
  check of `_check_request` runs after this detection.
- `cameras_detect_endpoint` (`camera_router.py`) runs a Detect with no `hold`; it clears the hold of each camera
  that it reads. A hang answers HTTP 500.
- `detect_media_foundation_cameras` (`detect.py`) applies `hold` only when `known` is not None.

## Open work

See [open-work.md](../open-work.md): lane C.
