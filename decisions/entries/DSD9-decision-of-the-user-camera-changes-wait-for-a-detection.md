# DSD9 — Decision of the user: camera changes wait for a running detection (Q1166)

**Status:** absorbed into
[`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves),
2026-12-03 (commit to dom/hung-camera; was accepted, 2026-12-03 (user, Q1166; relayed by the supervisor)).

## Decision

The word of the user was "yes". The question that he saw:

"Changes wait for a running detection: should every camera change (tick, untick, exposure, mode) wait until a
running Detect or rescan has finished, so no camera is ever opened while a detection is reading devices? The
alternative is that changes go ahead at once, and a camera being opened might be read by a detection that started
just before."

The recommendation that he saw: "Yes. Detections are occasional (a click or a plug event), and the alternative
reopens the race the lane's test caught. ..." He was also told that the worst case is about 15 to 20 s when the
detection meets a hung camera, that the request does complete, and that a follow-up would make the UI show that it
waits.

Thus each apply request takes `detect_lock` also when it needs no detection, so no camera opens while a detection
runs. This was choice 6 of [ADR-31CX](31CX-choices-of-the-first-build-review-of-the-hung-camera.md); the user now
decided it. These parts stay choices of ADR-31CX item 6: `opening_camera_ids`, and an apply that waited uses the
result of the detection that it waited for.

## Reason

1. T-CAP-264 found a camera that opened while a detection held the lock and could read it.

## Open work

See [open-work.md](../open-work.md): lane C. A follow-up makes the UI show that a change waits.
