# N5HR — Decisions of the user on the slow flag of the OpenCV source, Q1041 to Q1047

**Status:** absorbed into [`specs/windows-capture.md#101-at-start-up-d22`](../../specs/windows-capture.md#101-at-start-up-d22), [`specs/windows-capture.md#106-a-source-that-does-not-count-delivered-frames-the-opencv-source`](../../specs/windows-capture.md#106-a-source-that-does-not-count-delivered-frames-the-opencv-source), [`specs/windows-capture.md#107-the-line-of-a-window-outside-the-limit`](../../specs/windows-capture.md#107-the-line-of-a-window-outside-the-limit), [`specs/camera-requests.md#13-the-search`](../../specs/camera-requests.md#13-the-search), [`specs/camera-requests.md#13c-the-search-on-a-source-that-does-not-count-delivered-frames`](../../specs/camera-requests.md#13c-the-search-on-a-source-that-does-not-count-delivered-frames), 2026-12-01 (commit to dom/slow-flag-triage; was accepted, 2026-12-01 (user, Q1041 to Q1047, relayed by the supervisor; commit to dom/slow-flag-triage)). The open work of Q1042 is in `open-work.md`.

## Decision

The user reviewed the app by hand on 2026-12-01, on the OpenCV source of Windows (the default of
`SKELLYCAM_WINDOWS_CAPTURE`). He wrote this finding:

- "With the current lighting, the C922 camera is flagged as slow, but the UI seems to be showing 30ish fps"

He then wrote: "Explain Q1044 further" / "Otherwise agree to Q1041-Q1047". After the explanation he wrote:
"Q1044 yes". A "yes" accepts the recommendation of each question.

1. **Q1041.** The dev server runs again with Media Foundation capture (`SKELLYCAM_WINDOWS_CAPTURE=media_foundation`),
   so that the rest of his review is on that path. Done on 2026-12-01 at about 11:38.
2. **Q1042.** Media Foundation becomes the default capture source on Windows now, not after the comparison run of
   `windows-capture.md` 16.4. The condition: only after the user says that his review on Media Foundation (Q1041)
   went well. It is not built. The open work holds it.
3. **Q1043.** While the OpenCV source can be chosen, it gives no rate verdict after the start-up: no `too_slow`
   ("slow"), no `add_light` ("add light"), and no exposure value dropped for its rate. It only logs the measured
   rate.
4. **Q1044.** The OpenCV source stamps `arrival_ns` after `retrieve()` returns, not after `grab()` (his research
   recipe: the stamps around `retrieve()` of `research/usb_cameras/docs/timestamp_accuracy_options.md`).
5. **Q1045.** Each rate check that fails logs one line with the frames taken, the time waited for the group (at the
   gate), the time waited for the camera (in the read) and the longest gap between takes.
6. **Q1046.** The spec states that the rate formula is valid only when the camera pushes its frames, and it names
   the limit on the OpenCV source.
7. **Q1047.** [ADR-A716](A716-choices-of-the-first-ui-review-lane.md) (the choices of the first UI review lane) is
   accepted.

## Reason

- The formula `(s_b - s_a) / (t_b - t_a)` measures the camera only when `s` counts each delivered frame and `t` is
  the time that the frame came. The OpenCV source counts the frames that the loop took and stamps the time that the
  loop asked. Under the lockstep gate, each frame that a camera misses while it waits for the group is lost from its
  count. Thus the check blamed the C922 for the pace of the group, and the search dropped its brighter values.
- On DirectShow, `grab()` returns at once and `retrieve()` waits for the frame. A stamp after `grab()` is the time
  that the loop started to wait. Under the gate it moves by up to one frame period, so a window of 30 intervals can
  read about one frame slow.
- With Media Foundation the formula is valid, and the user wants to review on that path before it becomes the
  default.

## Evidence

- The log of the live server of 2026-12-01: "Determined OpenCV backend: DSHOW" for each camera; the search lines
  "The exposure search measures -10 again: 28.76 fps at 30 fps" and "28.72 fps" for the C922 and the second camera
  at the same moment, at each value from -10 to -5; then "add light ... the brightest exposure that keeps the rate
  is -7, and the image is too dark (mean 25 of 255)". `windows-capture.md` 10.5 gives the C922 30 fps from -7 to -5.
- Code facts at `dom/integration` 001c493a1: `OpenCVSource.read_frame` counts `self._grabs` and stamps
  `arrival_ns` just after `grab()` (`opencv_source.py`); `should_grab_by_id` lets a camera take a frame only when its
  count is not ahead of the group (`camera_orchestrator.py`); the search and the 10.2 check get only the frames
  that the loop took through the gate (`CameraLoop._process`).
- A repro with fake pull sources under the real gate is in
  [ADR-XJB0](XJB0-choices-of-the-slow-flag-lane.md).

## Open work

See [open-work.md](../open-work.md).
