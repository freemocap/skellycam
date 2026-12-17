# 5PD7 — Choices of the `opencv_checks` argument lane

**Status:** absorbed into [`specs/certify.md#24-package-options-a`](../../specs/certify.md#24-package-options-a), [`specs/certify.md#91-certify_planlevel-a`](../../specs/certify.md#91-certify_planlevel-a), [`specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076`](../../specs/certify.md#108-the-rate-of-each-camera-alone-on-the-opencv-source-u-q1065-to-q1076), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), [`skellycam/tests/certify/test_certify_opencv_rate.py`](../../skellycam/tests/certify/test_certify_opencv_rate.py), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

[ADR-V87Y](V87Y-decisions-of-the-user-the-opencv-block-of-certify-runs-only-on-request-q1221-to-q1224.md) says
that an argument of `skellycam.certify` requests the OpenCV block of `specs/certify.md` 10.8. The lane built it
with these details:

1. **The name and the default [U].** The words of the user, 2026-12-07: "opencv checks must be opt-in, off by
   default. So opencv_checks=True". Thus `skellycam.certify` and `skellycam.certify_plan` have the keyword-only
   option `opencv_checks: bool = False`. The functions `certify` and `certify_plan` of
   `skellycam/core/certify/run.py` have it too. The test seam `opencv=` of `run()` and `plan()` keeps its name
   and its job (devices, factory, thread, limits). The seam does not request the block. A test that wants the
   block passes `opencv_checks=True`.
2. **The level.** The block is `full` only. In `quick` the option has no effect: no check of the block runs, none
   is in the plan, and no error is raised. The precedent is `long_take` of 2.4, an option of `full` only.
3. **The plan.** `certify_plan` takes the same option. The plan lists the checks of the block exactly when
   `certify` with the same `level`, `cameras` and `opencv_checks` runs the block.
4. **Windows.** With the option, the block runs on Windows also when `SKELLYCAM_WINDOWS_CAPTURE` is not set or is
   `media_foundation`. The block needs the variable for no other cause: it takes the cameras of the detection of
   the run, its probe uses `OpenCVSource` directly, and no code of the block or of `OpenCVSource` reads the
   variable. T-CERT-221 runs the block with fakes on the patched Windows backend with each value of the variable.
5. **The report.** No new report field. The rows of the block (`opencv:detect` and the others) and
   `details.opencv` show that the block ran. The plan shows it by the names of the block in `details.checks`.
   The owner of the certify contract (skellycertify, `report-format.md` 2.2) agreed, relayed by the supervisor on
   2026-12-07: no format change and no version step, and no report field for the option. For the partial-run rule
   of contract 2.2, `specs/certify.md` 10.8 states that the check set of `full` does not include the rows of the
   block, that the option adds them, and that a `full` run without them is complete.

## Reason

Each choice is the smallest one that builds V87Y. A new report field would change the shared contract, which
needs the user.

## Consequences

On Windows the block opens a camera with OpenCV at the DirectShow device whose link matches the Media Foundation
`camera_id` (`directshow_index`, T-CAP-88), as it did before with the variable. Whether this match is correct on
each machine is not verified [NV].

## Alternatives rejected

- **An error for `opencv_checks=True` with `quick`.** No option of 2.4 raises for a level today.
- **A new report field for the request.** A change of the shared contract with no need.

## Open work

See [open-work.md](../open-work.md).
