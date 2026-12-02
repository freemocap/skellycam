# Evidence and rejected alternatives of ADR-241P (design of the first public-API lane)

Code facts read at commit 580920d40, 2026-12-02. No code ran. The entry is
[ADR-241P](../entries/241P-choices-of-the-design-of-the-first-public-api-lane.md).

## Code facts

1. `skellycam/core/camera/capture/camera_loop.py` `_wait_pass`: `count = max(own frame_count,
   orchestrator.largest_gate_count())`, `gate_count = count`, `ring_count = 0`. Each path that makes a ring again
   (retry, untick and tick, spare join, `_reopen` of a mode change) goes through `_start_up` to `waiting` and this
   join.
2. `_process`: `gate_count += 1`; the recorder gets `frame_number = gate_count`; the ring gets
   `frame_number = ring_count`, then `ring_count += 1`, before the write. So ring frame k has gate count
   `count + 1 + k` for each k from 0. A ring write that raises keeps the numbering. An exception between the two
   increments ends the loop (`run` fails the camera), so no later frame has a wrong number.
3. `camera_orchestrator.py` `should_grab_by_id`: a camera grabs only when its count is not above any count in the
   gate, and no camera grabs while one is `waiting` and none is `starting`. A camera that joins with the largest
   count L waits until each camera reaches L, so its frame L + 1 is in the round of their L + 1. A camera that
   raises its count after the joiner read the largest only makes the joiner one lower; the counts still name the
   rounds.
4. `frame-ring.md` 8.6 and `DecodeInput` (`decode.py`): a BGR frame has the number of its JPEG frame, so the BGR
   ring has the same mapping.
5. The gate count reaches no host today: `CameraStatus.frame_count` is a moving shared value of the main process,
   not in `serialize()`; a take has it only as the row index of its timing rows. The recorder value and the
   published value come from one `gate_count` in one `_process` call, and a restart during a take gets 409 (D36),
   so they cannot disagree.
6. `camera_group.py`: each change of `ring_infos` is in `_open_rings` or `_close_rings`, and each caller holds
   `_ring_lock` on the event loop. `CameraManager.close` raises after all its phases for a process that cannot be
   killed, so `CameraGroup.close` skips `_close_rings` today. `_close_rings` stops at the first ring that raises.
   `close_all_camera_groups` stops at the first group that raises.
7. The ring header has the reserved bytes 116 to 127 (`layout.py`); offset 120 is aligned for an i64. The slot
   header has only the reserved bytes 56 to 59.
8. No code in `../skellyspecs` or `../freemocap` parses the ring header (a search for `SKR2` and
   `layout_version`). The version assertions are in `skellycam/tests/frame_ring/test_layout.py` and `ring_spec.py`.
9. The callers of the close: `app.py` (lifespan end) and `api/http/app/shutdown.py` call
   `close_camera_groups_before_exit` and ignore its result; `DELETE /camera/group/close/all`, the certify close step
   (`certify/session.py` `close_step`) and `certify/run.py` call `close_all_camera_groups` and rely on its raise.
   The second Ctrl-C (`__main__.py` `abort_on_a_second_ctrl_c`) calls no close.

## Alternatives rejected

- The value in `CameraRingInfo`: the info is frozen and published when the ring is made, before the join. A
  second publish from the camera process would change `ring_infos` again and open a window in which the info and
  the ring disagree.
- The value in each slot header: only 4 reserved bytes are free. An i64 needs a 128-byte slot header (each slot
  offset changes); a u32 needs a sentinel and wraps. `FrameRead` would get a field. A lookup by group frame still
  needs the offset of the other camera.
- Ring frame number = group frame: the user chose the revised Q1130.
- The value in the camera status: it belongs to the camera, not to the ring. During a reopen a host can read the
  value of the old ring with the name of the new ring.
- No version change: a version-1 reader would ignore the field, but `frame-ring.md` 3.9 says that each change of
  meaning increases the version, and no reader outside this package exists (fact 8).
- A writer method that the capture thread calls for both rings: a store into the BGR block from the capture thread
  breaks one writer thread per ring (`frame-ring.md` 10).
- A generation for each camera: the user chose one for each group (Q1131), and a host compares names anyway.
- The generation inside `ring_infos`: the dict is by camera, so a removed camera takes its value with it.
- `close_all_camera_groups` returns the dict and never raises: the route would answer 200 for a zombie, and the
  certify close step would not see it.
- A dead camera in the close result: its failure is in the live state already, and the close of its ended
  process did not fail.
- The public API text in an existing spec: the text concerns the ring, the capture loop, the group and the close
  of the server. A host should read one file.
