# G770 — Choices of the certify OpenCV rate lane

**Status:** proposed, 2026-12-01 (agent of the lane `dom/certify-slow-exposure`; the user did not decide these points).

## Decision

The answers of the user are in
[ADR-V54P](V54P-user-decisions-on-the-opencv-rate-block.md). The lane chose these details of
`specs/certify.md` 10.8:

1. **Names.** `opencv:detect`, `<label>:opencv-rate:auto`, `:opencv-rate:sweep`, `:opencv-rate:chosen` and
   `<label>:opencv-controls`, with the label `cam.opencv.<vid>-<pid>.<n>`.
2. **Place.** The block runs after the session child ended, so no other stream is open. A run that stopped does not
   start it. Linux and macOS find the cameras with `detect_available_cameras(modes=False)`; Windows uses the run's
   detection.
3. **The probe child.** One spawn child for each camera, with the product `OpenCVSource`. Its limit is 90 s from
   its first message and 60 s for its start (the import is not counted). No frame for 2 s is a stall. A window
   ends 8 s after its first frame. Each failure follows the wedge rule.
4. **The values.** Linux: the units of ux A-18. macOS: the value v, with the read-back as the judge. A value that
   is refused, raises or reads back another value is skipped.
5. **The auto brightness.** The mean of frame 90, the first frame of the auto window.
6. **The restore.** Linux also reads `CAP_PROP_AUTO_EXPOSURE` back. After a cancel the re-check of 8.3 runs with the
   OpenCV source. Windows also runs the re-check with Media Foundation and the session's "before" values.
7. **iPhone and iPad.** A camera is one when the Apple word rule of 9.4 gives the class text from its name, also
   with no USB ids (rule 2 before rule 1). Its one row replaces the three rate rows. The list of properties and changes is the table of 10.8. A read of -1, or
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
