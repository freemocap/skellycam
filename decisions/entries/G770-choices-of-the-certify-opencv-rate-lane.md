# G770 — Choices of the certify OpenCV rate lane

**Status:** proposed, 2026-12-01 (agent of the lane `dom/certify-slow-exposure`; the user did not decide these points).

## Decision

The answers of the user are in
[ADR-V54P](V54P-opencv-block-decisions.md). The lane chose these details of
`specs/certify.md` 10.8:

1. **Names.** `opencv:detect`, `<label>:opencv-rate:auto`, `:opencv-rate:sweep`, `:opencv-rate:chosen` and
   `<label>:opencv-controls`, with the label `cam.opencv.<vid>-<pid>.<n>`. The Kiyo Pro runs last by its USB id, or with no USB ids by
   the words `Kiyo Pro` in its name.
2. **Place.** The block runs after the session child ended, so no other stream is open. A run that stopped does not
   start it. Linux and macOS find the cameras with `detect_available_cameras(modes=False)`; Windows uses the run's
   detection. A camera that wedged in the session is not opened; with no sure `camera_id` match, a camera of the
   same model or with no USB ids is not opened either. With `cameras`, only a named label of the block or the same
   `camera_id` as a named native camera is taken. No evidence comes from the block.
3. **The probe child.** One spawn child for each camera, with the product `OpenCVSource`. It sends a message at
   each step and at least each 10 frames. Its limits: 30 s with no message, 300 s in all, 60 s for its start. No
   frame for 2 s is a stall. A window ends 8 s after its first frame. A wedge follows the wedge rule. Another error
   names its class in the running row, and the probe still restores the camera.
4. **The values.** Linux: the units of ux A-18. macOS: the value v, with the read-back as the judge. A value that
   is refused, raises or reads back another value is skipped.
5. **The auto brightness.** The mean of frame 90, the first frame of the auto window.
6. **The restore.** Linux also reads `CAP_PROP_AUTO_EXPOSURE` back. Windows also runs the re-check with Media
   Foundation and the session's "before" values after a probe that ended. After a cancel the camera is not opened
   again (8.3 item 14) and gets `camera-not-restored`. A code of a camera that the session also had goes to phase G.
7. **iPhone and iPad.** A camera is one when the Apple word rule of 9.4 gives the class text from its name, also
   with no USB ids (rule 2 before rule 1). Its one row replaces the rate rows. For each other camera the controls
   row (Q1082) comes after `chosen`, before the restore, with the controls only. The list of properties and changes is the table of 10.8. A read of -1, or
   of 0 or less for the frame rate, size and format, means "cannot be put back", so no change is tried.
8. **Report.** The facts go in `details.opencv`. No new reason code. `chosen` repeats the rate of its value from the
   sweep, so that the failed row reads "X fps of Y" (a small exception to C 5.8 rule 6).
9. **Test seams.** `run()` and `plan()` take `opencv` (devices, factory, thread, limit). A test that gives `devices`
   and no `opencv` turns the block off, so that no test enumerates or opens a real camera.
10. **Time.** The plan adds 40 s for each camera of the block.

## Reason

Each choice is the smallest one that builds V54P inside certify with no change to capture code.

## Alternatives rejected

- **A raw `cv2.VideoCapture` in certify.** A second open path; the product source gives the product's conditions.
- **A product method for the manual set.** A capture code change, which the hold of the user forbids.

## Open work

See [open-work.md](../open-work.md).
