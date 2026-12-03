# V54P — Decisions of the user on the certify block of the OpenCV rate, Q1065 to Q1076, Q1082 to Q1084, Q1091

**Status:** absorbed into [`specs/certify.md#1-purpose-and-the-start-question`](../../specs/certify.md#1-purpose-and-the-start-question), [`specs/certify.md#21-processes-a`](../../specs/certify.md#21-processes-a), [`specs/certify.md#22-the-product-path-a`](../../specs/certify.md#22-the-product-path-a), [`specs/certify.md#3610-two-verdicts-the-pipeline-and-each-camera-model-u-q611`](../../specs/certify.md#3610-two-verdicts-the-pipeline-and-each-camera-model-u-q611), [`specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076`](../../specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076), [`specs/windows-capture.md#14-the-opencv-source`](../../specs/windows-capture.md#14-the-opencv-source), 2026-12-01 (commit to dom/certify-slow-exposure; was accepted, 2026-12-01 (user, Q1065 to Q1076, relayed by the supervisor)).

## Decision

The words of the user, 2026-12-01:

- "Q1065 yes, but add a certify test for this on mac and linux". Q1065 asked him to accept that on OpenCV the search
  may settle on a slightly slow exposure with no hint to the user, with the other choices of
  [ADR-XJB0](XJB0-choices-of-the-slow-flag-lane.md). Thus XJB0 is accepted, and this block is the test.
- "Explain Q1070 further, I'm not clear on the distinction" / "Q1074 - it would be good to know what controls we have
  over iPad/iPhone cameras when acting as virtual cameras on Mac" / "Otherwise agree to Q1066-Q1075".
- "Q1070 yes, Q1076 yes".
- "Agree to Q1077-Q1090" (of these, Q1082 to Q1084 are for this block).
- "Agree to Q1091 and Q1092." (Q1091 is for this block.)

A "yes" accepts the recommendation of the question:

1. **Q1066.** One exception to "certify has no check of the OpenCV source": the block of `specs/certify.md` 10.8,
   `full` only, on Linux and macOS. It ends on each OS when a native source replaces OpenCV there.
2. **Q1067.** The block measures the rate alone at the camera's own auto exposure, sweeps the search values, and
   judges the value that the search of 1.3c would choose.
3. **Q1068.** On Linux and macOS, certify code sets the manual exposure on the OpenCV capture of the product source.
   No capture code changes.
4. **Q1069.** `auto` and `chosen` pass or fail by the 3 % limit of the start-up check. The sweep is `record-only`.
5. **Q1070.** A slow camera in a dim room is `fail` `rate-low`, with the brightness in the same row.
6. **Q1071.** The rows count toward no summary item, no gate and no local record. The labels have the backend word
   `opencv`.
7. **Q1072.** Auto: 90 intervals after 90 warm-up frames. Each value: 15 frames skipped, the brightness of the 10th,
   90 intervals. About 40 s for each model.
8. **Q1073.** On Windows the block runs in `full` when `SKELLYCAM_WINDOWS_CAPTURE=opencv` is set (validation).
9. **Q1074.** The first unit of each model and each camera with no USB ids; the Kiyo Pro last.
10. **Q1075.** On Linux and macOS the restore puts the camera on its own auto exposure.
11. **Q1076.** On macOS each iPhone or iPad used as a camera gets one `record-only` row: the frame rate at its own
    auto exposure, and for each control (exposure, auto exposure mode, gain, brightness, frame rate, frame size,
    format) the value read and whether a change is accepted. Each change is put back. A change that cannot be undone
    is not tried. The open wakes the phone: a stated side effect.
12. **Q1082.** Every OpenCV camera, not only an iPhone or an iPad, gets the `record-only` controls row (about 1 s for
    each camera).
13. **Q1083.** After a cancel during a measurement, the camera is not opened again to restore its auto exposure. The
    report says "camera not restored". The camera can stay at manual exposure until a replug or the next open by the
    app.
14. **Q1084.** A camera that hung in the main certify session gets "not run" rows in the OpenCV block and is not
    opened. If certify cannot tell whether an OpenCV camera is the wedged one, it skips that camera too.
15. **Q1091.** Accept the `open_retries` setting in the product's OpenCV source (`OpenCVSource.open_retries`,
    default = today's five retries; only the certify probe uses zero, so it opens each camera once). It departs from
    the letter of Q1068 ("no capture code change"). Stated risk: with a single open, a healthy camera whose first
    frame arrives slower than the backend's first-read wait (about 1 s on Windows; Kiyo Pro measured 0.82-0.91 s)
    would be reported "wedged, please replug" falsely.

## Reason

On Linux and macOS the search does not run, so the test measures what runs there today and what the search would
choose. The user wants to know which controls an iPhone or an iPad gives as a camera on a Mac.

## Open work

See [open-work.md](../open-work.md).
