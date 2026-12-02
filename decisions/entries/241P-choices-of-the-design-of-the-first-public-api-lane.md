# 241P — Choices of the design of the first public-API lane

**Status:** proposed, 2026-12-02 (agent of the lane `dom/host-api-1`, design stage; no code yet).

## Decision

The user decided Q1129 to Q1133 and Q1106 to Q1108
([ADR-7YBD](7YBD-decisions-of-the-user-on-the-first-public-api-lane.md)). Q1130 (revised) replaces the first part
of Q1108, and Q1132 (revised) its second part. `specs/host-api.md`, `specs/frame-ring.md` (3.3, 3.9, 7.9, 12) and
`specs/windows-capture.md` (5.3, 5.9, 16.2) state these choices with the mark [Pn] or "ADR-241P item n":

1. A ring header field `first_group_frame` (i64 at offset 120, reserved before) and a read-only property
   `FrameRingReader.first_group_frame` that loads it at each call, as `oversize_count`. This adds one property to
   item 4 of [ADR-9G2W](9G2W-python-api-of-the-frame-ring-as-the-2a-tests-assume-it.md).
2. The group frame of a frame is its gate count, the `frame_number` of the recorder. Ring frame k has the group
   frame `first_group_frame + k`, exactly.
3. The creator writes -1 ("not yet known"); a valid value is 0 or more. It is known at the gate join.
4. Contract: two frames of two rings of a group, open at the same time, with the same group frame, were taken in
   the same gate round. Ring frame numbers of two cameras are equal only while the two rings have the same value.
5. A camera in the group since its start has 0: no change for it.
6. `close_camera_groups` returns `dict[camera_id, text]`, `{}` when all closed or with no group. Failures: a process
   that runs after the kill; a ring that did not close or unlink; an error of a group close that names no camera
   (each camera of the group). Not failures: a camera already `failed` or `dead`; a late exit after the terminate.
7. Each group closes after an earlier group raised; the rings close in a `finally`; `_close_rings` goes on after a
   failure; `close_all_camera_groups` then raises one `RuntimeError` subclass that carries the dict, so the route
   (500) and certify keep their behaviour; a group whose close raised stays listed; each failure is logged once.
8. `CameraGroup.ring_generation`: 0 at the make of the group, +1 in each call of `_open_rings` or `_close_rings`
   that changes `ring_infos` (a mode change gives +2).
9. `CameraGroup.ring_snapshot()`: the generation and a copy of `ring_infos`, read under `_ring_lock`.
10. `CameraGroupState.ring_generation` (in `app_state` and `GET /camera/group/state`), not at the top level of
    `to_state_dict()`, where the hot-plug lane adds fields.
11. No ring names in the state.
12. A host attaches its own readers by name, never uses `ring_readers`, and closes each reader on `CLOSED` or when
    the snapshot no longer names its ring.
13. A host never pairs by ring frame number or by arrival time to find the round.
14. Until the lane of the full list (Q1106), the names of `host-api.md` 3 to 6 are the declared names.
15. The removal of the gate in phase 8 states the contract again.
16. `layout_version` 2 (`frame-ring.md` 3.9: a change of meaning increases it).
17. The writer of each ring stores the value one time with one 8-byte store through `field_view`, before its first
    commit: `FrameRingWriter.write` takes `first_group_frame` (default -1); `DecodeInput` carries it to the decode
    thread for the BGR ring, so each ring keeps one writer thread.
18. A new spec `specs/host-api.md` with only this lane written; tests T-RING-52 to 57 and T-CAP-210 to 223 in the
    tables of the specs that own the code.

## Reason

1. The value belongs to the ring, so a host can never pair it with the wrong ring, also during a reopen.
2. The field is written one time and has two values in its life, so one store and one load give no torn value.
   Only a `struct.pack_into` store could show its zeros as the valid value 0; T-RING-56 catches it.
3. The generation covers a spare join (no old ring reads `CLOSED`) and the seconds with a missing key (Q1131). The
   state is polled about once a second, so an in-process host needs one call for the generation and the names.
4. The close never stops partway (Q1129), and the callers inside skellycam keep what they rely on.
5. The host FreeMoCap confirmed that camera ids with error text are enough for it.

## Consequences

- The build touches the ring package (`layout.py`, `lifecycle.py`, `writer.py`, `reader.py`, `decode.py`),
  `camera_loop.py`, `camera_group.py`, `camera_group_manager.py`, the camera router and the ring tests that assert
  version 1. The hot-plug lane also changes `camera_group_manager.py` and `windows-capture.md`.
  `specs/recorder.md` and `specs/preview.md` do not change.
- FreeMoCap can remove its guard that stops realtime when ring names change, and its arrival-time spread check as a
  test of the pairing. It must treat -1 as "not yet known" and close its readers.

## Evidence

Code facts and the rejected alternatives: [evidence file](../evidence/241P-design-evidence.md).

## Alternatives rejected

The value in `CameraRingInfo`, in each slot header or in the camera status; ring frame number = group frame; no
version change; a generation for each camera or inside `ring_infos`; a close of all groups that never raises; a
dead camera in the close result. The reasons are in the [evidence file](../evidence/241P-design-evidence.md).

## Not repeated

- `windows-capture.md` 5.3 said that the frame numbers of a group stay equal under the gate. That is true only
  while no ring is made again, and no test checked it after a restart.
