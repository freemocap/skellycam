# 241P — Choices of the design of the first public-API lane

**Status:** absorbed into [`specs/host-api.md#2-declared-names-of-this-lane-p14`](../../specs/host-api.md#2-declared-names-of-this-lane-p14), [`specs/host-api.md#3-find-the-rings-of-a-group-u-q1107-q1131`](../../specs/host-api.md#3-find-the-rings-of-a-group-u-q1107-q1131), [`specs/host-api.md#5-pair-the-frames-of-the-cameras-of-a-group-u-q1130`](../../specs/host-api.md#5-pair-the-frames-of-the-cameras-of-a-group-u-q1130), [`specs/host-api.md#6-close-at-exit-u-q1129`](../../specs/host-api.md#6-close-at-exit-u-q1129), [`specs/host-api.md#7-later-lanes`](../../specs/host-api.md#7-later-lanes), [`specs/host-api.md#8-tests`](../../specs/host-api.md#8-tests), [`specs/frame-ring.md#33-ring-header-4096-bytes-a8`](../../specs/frame-ring.md#33-ring-header-4096-bytes-a8), [`specs/frame-ring.md#39-layout-version-rule-a13`](../../specs/frame-ring.md#39-layout-version-rule-a13), [`specs/frame-ring.md#79-the-group-frame-of-the-first-frame-u-q1130`](../../specs/frame-ring.md#79-the-group-frame-of-the-first-frame-u-q1130), [`specs/windows-capture.md#52-lockstep-gate-with-a-push-source-d26`](../../specs/windows-capture.md#52-lockstep-gate-with-a-push-source-d26), [`specs/windows-capture.md#53-frame-numbers-d27`](../../specs/windows-capture.md#53-frame-numbers-d27), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1394; commit to dom/decisions-q1382; was proposed, 2026-12-02 (agent of the lane `dom/host-api-1`; revised after the design review))).

## Decision

The user decided Q1129 to Q1133 and Q1106 to Q1108
([ADR-7YBD](7YBD-decisions-of-the-user-on-the-first-public-api-lane.md)). `specs/host-api.md`,
`specs/frame-ring.md` (3.3, 3.9, 7.9, 12) and `specs/windows-capture.md` (5.2, 5.3, 5.9, 16.2) state these
choices with [Pn] or "ADR-241P item n":

1. A ring header field `first_group_frame` (i64 at offset 120, reserved before) and a read-only property
   `FrameRingReader.first_group_frame`. The property amends item 4 of
   [ADR-9G2W](9G2W-python-api-of-the-frame-ring-as-the-2a-tests-assume-it.md); the user decided it (Q1142).
2. The group frame is the gate count, the `frame_number` of the recorder. Ring frame k has the group frame
   `first_group_frame + k`, exactly. It is not the `frame` column of a take (the row index).
3. The creator writes -1 ("not yet known"). A ring at -1 ends with a value or `CLOSED`.
4. Frames of two rings of a group, open at one time, with the same group frame have the same gate count: about
   one frame period apart (no live encoder holds a frame since Q1140). The join relies on the freeze
   of the gate while a camera is `waiting` (5.2 states it; no new rule). A ring can start before its partners.
5. A camera in the group since its start has 0.
6. `close_camera_groups` returns `dict[camera_id, text]`, `{}` when all closed or with no group. Failures: a
   process that runs after the kill (also of an unticked camera, and an old process that a retry left); a ring
   that did not close or unlink, also at a close by the watch, an untick or a restart; an error of a group close
   that names no camera. Not failures: a camera already `failed` or `dead` whose process ended and whose rings
   closed; a late exit. A dead camera's zombie or ring failure is a failure.
7. `_close_rings` keeps each failure in the group and goes on; `CameraManager` keeps old processes that a retry
   could not kill; `CameraManager.close` raises `CamerasNotClosed` (a `RuntimeError` with the ids); the rings
   close in a `finally`; `close_all_camera_groups` closes each group, then raises one `CamerasNotClosed`. Up to
   3 + 3 + 2 s for each camera that does not end.
8. `CameraGroup.ring_generation`: 0 at the make of the group, +1 in each call of `_open_rings` or
   `_close_rings` that changed `ring_infos`, also when the call raised. A host keys on (group id, generation).
9. `CameraGroup.ring_snapshot()`: the generation and a copy of `ring_infos`, under `_ring_lock`.
10. `CameraGroupState.ring_generation`, not at the top level of `to_state_dict()`.
11. No ring names in the state.
12. A host attaches its own readers by name and closes them; `ring_readers` is not for hosts.
13. A host never pairs by ring frame number or by arrival time.
14. This lane declares the names of `host-api.md` 2; the full list is a later lane.
15. The contract holds while the gate exists; no promise after its removal (Q1139).
16. `layout_version` 2 (`frame-ring.md` 3.9).
17. `FrameRingWriter.set_first_group_frame(value)`: one store; the first value of 0 or more wins. The capture
    thread calls it at the join, before the state leaves `waiting`. `DecodeInput` carries the value to the decode
    thread; the BGR ring can stay -1 until its first decoded frame. A host's stand-in ring sets 0.
18. A new spec `specs/host-api.md`; tests T-RING-52 to 57 and T-CAP-210 to 234 (T-CAP-226 removed, Q1153).
19. A failed ring close in an apply or in the watch logs; the key leaves `ring_infos` (the block can stay). The user
    decided the rest (Q1151, ADR-7YBD item 13); the UI shows the warning
    ([ADR-VV21](VV21-choices-of-the-ring-warning-and-bundled-font-lane.md)). Before: the apply answered 500.
20. A group close whose only failure is a ring: the user decided it (Q1152, ADR-7YBD item 14): the report (route
    500, a raise in certify, the host's result), and the group leaves the list. Before: only logged.
21. An error that names no camera, when the group has no camera in its configs: keyed by the unticked and left
    processes, else `group:<group id>`.

## Reason

1. The value belongs to the ring, so a host cannot pair it with the wrong ring during a reopen.
2. The field has two values in its life: one store and one load give no torn value. Only a `struct.pack_into`
   store could show its zeros as the valid value 0 (T-RING-56).
3. The generation covers a spare join and the seconds with a missing key (Q1131).
4. The close never stops partway (Q1129); the callers inside skellycam keep the raise that they rely on.
5. The store at the join lets a host read the join from the state, with no new field.
6. FreeMoCap confirmed that camera ids with error text are enough.

## Consequences

- The build touches the ring package, `camera_loop.py`, `camera_manager.py`, `camera_group.py`,
  `camera_group_manager.py` and the ring tests that assert version 1. The hot-plug lane also changes
  `camera_group_manager.py` and `windows-capture.md`.
- An apply or a watch whose ring close fails now goes on (item 19).
- Q1139 (user): the ring label replaces both parts of Q1108; the zero-copy read and the newest-number read wait
  for after the 2.0.0 release.

## Evidence

Code facts: [evidence file](../evidence/241P-design-evidence.md).

## Alternatives rejected

The value in `CameraRingInfo`, in each slot header or in the camera status; ring frame number = group frame; no
version change; the value as a keyword of each `write`; a generation for each camera or inside `ring_infos`; a
close of all groups that never raises. Reasons: the [evidence file](../evidence/241P-design-evidence.md).

## Not repeated

- `windows-capture.md` 5.3 said that the frame numbers of a group stay equal under the gate, and 5.2 that a
  `waiting` camera does not hold the gate back. The first holds only while no ring is made again; the second only
  for the count rule.
