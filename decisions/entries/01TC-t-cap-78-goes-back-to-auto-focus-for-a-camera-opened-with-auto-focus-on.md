# 01TC — T-CAP-78 goes back to auto focus for a camera opened with auto focus on

**Status:** absorbed into
[`specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain`](../../specs/windows-capture.md#168-tests-of-step-3c-items-1-and-2-focus-and-gain),
[`specs/windows-capture.md#173-known-weak-points-from-the-decisions`](../../specs/windows-capture.md#173-known-weak-points-from-the-decisions),
2026-12-09 (commit to dom/answers-q1462; was accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)); was proposed, 2026-12-09 (agent; test-fix lane of T-CAP-78 after the hardware run of 2026-12-09)).

## Decision

This entry applies [ADR-GXE9](GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md) rule 1
and [ADR-T34V](T34V-choices-of-the-auto-focus-stays-on-spec.md) item 4 to the hardware test T-CAP-78
(`specs/windows-capture.md` 16.8).

1. The open of T-CAP-78 writes no focus (11.5.2 item 1). Thus each camera opens with config `focus: None`, also a
   camera that reads auto focus off. A focus number is then a changed config (8.3; `_focus_gain_changes` compares
   the request with `current.focus`).
2. A camera whose status at the open gives focus `auto: true` and `auto_supported: true` gets two focus changes: the
   range minimum, then `focus: "auto"`. The second change gives back the state of the open.
3. Before each change the test compares the target with the read, and sends no change when they are equal. For
   focus it compares only while the status reads auto focus off: then the lens holds still, and the read is the
   value that the last change set. While the status reads auto focus on, the lens moves by itself, and the read can
   equal the target, so the test sends the change.
4. A change to `"auto"` passes when the read-back gives `auto: true`, the camera stays `ready` with no check, and
   the measured rate does not drop. The test does not compare the value.
5. A camera that reads auto focus off at the open, or whose focus gives `auto_supported` false, keeps the number
   rule: another value, then the value of the open. The rule is safe for a camera with auto focus off because its
   lens does not move by itself. A camera with auto focus on and `auto_supported` false cannot go to `"auto"`; rule 3
   keeps its first change. Gain keeps its rule.
6. The count of writes does not change: two focus changes and two gain changes at most, with no retry.

## Reason

In the hardware run of 2026-12-09 the C930e opened with focus auto on at 65. The test chose 0, then 65. Before the
first change, auto focus moved the lens to 0. The guard of the test compared with that read and stopped the test,
but the product would have made a real change. A way back to the number 65 with auto off would also leave the
camera in a state that the open did not give.

## Consequences

- After `focus: "auto"` the close restore still writes `Set(Focus, before, Auto)` (11.5.3,
  [ADR-T34V](T34V-choices-of-the-auto-focus-stays-on-spec.md) item 15), although the camera reads auto on already. This
  is a product point for later work.

## Evidence

T-CAP-78, 2026-12-09, Windows, C930e: the status of the open gave focus
`{"auto": true, "value": 65, "min": 0, "max": 255, "step": 5, "default": 0}`. About 2 s later the status read 0, and
the guard `held != value` failed. No change was sent. The restore passed. Code fact:
`skellycam/core/camera/capture/camera_loop.py`, `CameraLoop._focus_gain_changes`. Linux and macOS: not verified.

## Alternatives rejected

- Choose a first value away from the read. Auto focus can move the lens to that value too, so the guard stays
  wrong.
- Back to the number of the open with auto off. The camera then ends in manual focus, which is not the state of
  the open.
