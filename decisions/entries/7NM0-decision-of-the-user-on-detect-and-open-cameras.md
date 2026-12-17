# 7NM0 — Decision of the user on Detect and open cameras (Q1165)

**Status:** absorbed into
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
[`specs/windows-capture.md#162-test-list`](../../specs/windows-capture.md#162-test-list),
2026-12-03 (commit to dom/hung-camera; was accepted, 2026-12-03 (user, Q1165; relayed by the supervisor)).

## Decision

The word of the user was "agree". The question that he saw:

"Detect and cameras that are already open: should a Detect skip any camera that is open in a group and keep the
modes already stored for it? An open camera's modes were read when it opened, and reading them again risks a hang
on a camera that is working."

The recommendation that he saw: "Yes. It removes the inconsistent state at its source instead of patching each path
that could trip over it. The cost: a Detect no longer refreshes the mode list of an open camera; you would close it
first."

Thus each detection (the Detect of the user, the automatic Detect, the rescan and the detection of an apply request)
holds each camera that is open in a group and keeps its stored modes. The choices of the lane that apply this rule
are item 6 of [ADR-31CX](31CX-choices-of-the-first-build-review-of-the-hung-camera.md).

## Reason

1. Before, a Detect of the user read each camera that was not hung, also an open camera. A hang there put a camera
   in `hung_camera_ids` and in the configs of its group at the same time (finding 2 of the first review of the
   build of the hung camera).
2. The rescan, the automatic Detect and the detection of an apply request already held each camera of a group.

## Open work

See [open-work.md](../open-work.md): lane C.
