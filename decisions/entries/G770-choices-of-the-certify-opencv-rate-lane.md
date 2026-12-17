# G770 — Choices of the certify OpenCV rate lane

**Status:** absorbed into [`specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076`](../../specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The answers of the user are in
[ADR-V54P](V54P-opencv-block-decisions.md). The lane chose these details of
`specs/certify.md` 10.8:

1. **Names.** `opencv:detect`, `<label>:opencv-rate:auto`, `:opencv-rate:sweep`, `:opencv-rate:chosen` and
   `<label>:opencv-controls`, with the label `cam.opencv.<vid>-<pid>.<n>`. The Kiyo Pro runs last by its USB id, or with no USB ids by
   the words `Kiyo Pro` in its name.
2. **Place.** The block runs after the session child ended, so no other stream is open. A run that stopped does not
   start it. Linux and macOS find the cameras with `detect_available_cameras(modes=False)`; Windows uses the run's
   detection. For Q1084 of [ADR-V54P](V54P-opencv-block-decisions.md): "cannot tell" is no sure `camera_id` match
   with a camera of the same model or with no USB ids. A camera that stalled in the session counts as wedged too.
   With `cameras` (Q627), only a named label of the block or the same `camera_id` as a named native camera is
   taken; a camera that cannot be matched for sure is not opened. No evidence comes from the block.
3. **The probe child.** One spawn child for each camera, with the product `OpenCVSource`. It sends a message at
   each step and at least each 10 frames. Its limits: 30 s with no message, 300 s in all, 60 s for its start. No
   frame for 2 s is a stall. A window ends 8 s after its first frame. A wedge follows the wedge rule. Another error
   names its class in the running row, and the probe still restores the camera, one time; a hung call in that
   restore is a wedge. The probe opens with no retry (a new optional `open_retries` of the product source, default
   5, set to 0 here), and an open with no first frame is a wedge. After the controls row, one frame within 2 s,
   else a wedge.
4. **The values.** Linux: the units of ux A-18. macOS: the value v, with the read-back as the judge. A value that
   is refused, raises or reads back another value is skipped.
5. **The auto brightness.** The mean of frame 90, the first frame of the auto window.
6. **The restore.** Linux also reads `CAP_PROP_AUTO_EXPOSURE` back. Windows also runs the re-check with Media
   Foundation and the session's "before" values after a probe that ended. After a cancel: Q1083 of ADR-V54P. A
   code of a camera that the session also had goes to phase G; `camera-wedged` wins over an earlier code, and a
   re-check that gives `replug` gives `camera-wedged`.
7. **iPhone and iPad.** A camera is one when the Apple word rule of 9.4 gives the class text from its name, also
   with no USB ids (rule 2 before rule 1). Its one row replaces the rate rows. For each other camera the controls
   row (Q1082) comes after `chosen`, before the restore, with the controls only. The list of properties and changes is the table of 10.8. A read of -1, or
   of 0 or less for the frame rate, size and format, means "cannot be put back", so no change is tried.
8. **Report.** The facts go in `details.opencv`. No new reason code. `chosen` repeats the rate of its value from the
   sweep, so that the failed row reads "X fps of Y" (a small exception to C 5.8 rule 6).
9. **Test seams.** `run()` and `plan()` take `opencv` (devices, factory, thread, limit). A test that gives `devices`
   and no `opencv` turns the block off, so that no test enumerates or opens a real camera.
10. **Time.** The plan adds 40 s for each camera of the block.

11. **A change of capture code: `open_retries` (accepted by the user with Q1091 of
    [ADR-V54P](V54P-opencv-block-decisions.md); the text below is the record from before his answer).** `OpenCVSource` has a new class attribute
    `open_retries` (`skellycam/core/camera/capture/opencv_source.py`), default 5, the default `retry_count` of
    `create_cv2_video_capture`. With the default, the source makes the same call as before. Only the probe sets 0.
    This departs from the letter of Q1068 of [ADR-V54P](V54P-opencv-block-decisions.md) ("no capture code
    change"). The reason: with the five retries, one probe open opened a camera that gives no first frame six
    times. The residual risk:
    with one open, a healthy camera whose first frame comes later than the first-read wait of its backend
    (DirectShow about 1 s; a fresh open of the Kiyo Pro gave its first frame after 0.82 to 0.91 s; V4L2 up to 10 s;
    AVFoundation not known) is reported `camera-wedged` falsely. The five retries had a false result of their own:
    `timed-out` at the limit of 30 s with no message.

## Reason

Each choice is the smallest one that builds V54P inside certify with no change to capture code.

## Alternatives rejected

- **A raw `cv2.VideoCapture` in certify.** A second open path; the product source gives the product's conditions.
- **A product method for the manual set.** A capture code change, which the hold of the user forbids.

## Open work

See [open-work.md](../open-work.md).
