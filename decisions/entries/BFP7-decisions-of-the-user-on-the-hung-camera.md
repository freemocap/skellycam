# BFP7 — Decisions of the user on the hung camera (Q1150, Q1155, Q1156, Q1158 to Q1163)

**Status:** absorbed into
[`specs/windows-capture.md#71-detection-on-windows-d11`](../../specs/windows-capture.md#71-detection-on-windows-d11),
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
[`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list),
[`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui),
2026-12-03 (commit to dom/hung-camera; was accepted, 2026-12-03 (user, Q1150, Q1155, Q1156, Q1158 to Q1163; relayed by
the supervisor)).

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

On the same day the user answered "Q1159-1163 agree". The questions and the recommendations that he saw:

5. **Q1159.** "What a hung camera's row says: Q1155 marks the row "needs Detect", but under Q1156 Detect skips it,
   so that advice would do nothing. Should the row say "Unplug it and plug it in again, or restart SkellyCam."
   instead?" Recommendation: "Yes."
6. **Q1160.** "Apply never opens a hung camera: should an apply leave a hung camera closed, with a warning and a
   disabled checkbox, even when "Update Cameras" names it? Opening it reads its modes, which is what hung."
   Recommendation: "Yes." He was also told: "In Q1078 you decided "Update Cameras" reopens a wedged camera. This
   would refuse that for a camera whose mode read hung. The reviewer's reading is that these are different cases
   (a failed camera in a group versus one that never got read), so it is not a strict contradiction, but it is
   your call."
7. **Q1161.** "After a hung camera leaves and comes back: Windows cannot tell a real replug from a camera
   resetting itself. Should either one only make the camera eligible, so it shows "needs Detect" and is read when
   you click Detect or tick it, never automatically? The cost is one extra click after a real replug."
   Recommendation: "Yes. It keeps "never revive" intact."
8. **Q1162.** "Apply during a take: should an apply that would need a detection be refused with 409 before the
   detection runs, so no camera modes are read while recording?" Recommendation: "Yes. This closes the ordering
   fault found above."
9. **Q1163.** "First hang during a manual Detect: should it be handled the same as in a rescan (hold the camera,
   one more pass, answer normally)?" Recommendation: "Yes. One rule for both paths."

Q1159 applies while the camera is held as hung. After it leaves and comes back (Q1161), its row is the ordinary
"needs Detect" row. The mechanism of Q1162 (the checks and `request_runs` before the wait for the lock) is a
choice of the lane ([ADR-K9S3](K9S3-choices-of-the-hung-camera-design-lane.md) item 6).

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
- In `_create_or_update`, `request_runs` of an existing group is set after that detection, and the `closes` check
  covers only a new group. `CameraGroup._start_recording` refuses while `request_runs` is set.

## Open work

See [open-work.md](../open-work.md): lane C.
