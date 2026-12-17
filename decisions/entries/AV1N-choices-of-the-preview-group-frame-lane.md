# AV1N — Choices of the preview group frame lane

**Status:** absorbed into [`specs/preview.md#32-layout-56-bytes-then-the-jpeg-agent-3`](../../specs/preview.md#32-layout-56-bytes-then-the-jpeg-agent-3), [`specs/preview.md#33-field-rules`](../../specs/preview.md#33-field-rules), [`specs/preview.md#43-the-rule-of-the-sender`](../../specs/preview.md#43-the-rule-of-the-sender), [`specs/preview.md#7-python-api-of-4a-agent-1`](../../specs/preview.md#7-python-api-of-4a-agent-1), [`specs/preview.md#92-test-list`](../../specs/preview.md#92-test-list), [`specs/preview-4b.md#52-the-parser`](../../specs/preview-4b.md#52-the-parser), [`specs/preview-4b.md#54-the-tile-for-each-camera`](../../specs/preview-4b.md#54-the-tile-for-each-camera), [`specs/preview-4b.md#72-helpers-agent-11-agent-27-agent-28`](../../specs/preview-4b.md#72-helpers-agent-11-agent-27-agent-28), [`specs/preview-4b.md#74-test-list`](../../specs/preview-4b.md#74-test-list), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1393; commit to dom/decisions-q1382; was proposed, 2026-12-08 (agent of the lane `dom/preview-group-frame`; the request is the words of the user))).

## Decision

The user tested the preview on 2026-12-08 and asked [U]: "it changes by one or two each time - I want the preview to
show the group frame number".

Today the frame part of the tile label (the green "F" number) is the ring `frame_number` of the camera. Each camera
has its own ring count, so the cameras of a group show different numbers. The group frame of ring frame k is
`first_group_frame + k` ([`frame-ring.md`](../../specs/frame-ring.md) 7.9). The recorder uses it.

The lane chose these:

1. **The server puts the group frame in the camera message.** Version 2 of the camera message adds the i64
   `group_frame` at offset 48. The header has 56 bytes, and the JPEG starts at offset 56
   ([`preview.md`](../../specs/preview.md) 3.2, 3.3). `frame_number` stays, at offset 8, with the same meaning. The
   sender and the tests use it for the flow control (`last_tried`, `last_sent`, "not shown"), so the flow control
   does not change.
2. **The sender computes the value.** `pack_camera_frame(camera_id, read, first_group_frame)` writes
   `first_group_frame + read.frame_number`, or -1 when `first_group_frame` is -1. The sender loads
   `reader.first_group_frame` for each camera message, in the same synchronous part as the reads of the frame
   ([`preview.md`](../../specs/preview.md) 4.3 step 7.1). The value of a ring does not change after its first store, so
   the load gives the value of the ring of the frame. A new ring (a mode change, "apply again", "Update Cameras")
   has its own value. The sender keeps no copy.
3. **-1 shows no frame part.** While `group_frame` is -1, the label of the tile has no frame part, as before the
   first frame [Q1] ([`preview-4b.md`](../../specs/preview-4b.md) 5.4). The tile code does not change: it already takes
   `frame: null`.
4. **An older reader fails loudly.** The version byte changes from 1 to 2. A UI of version 1 refuses each message of
   version 2, writes one `console.error` that names both versions, and draws nothing. A UI of version 2 does the same
   for a server of version 1. No reader shows a wrong number. No reader outside this repository reads the camera
   message: the FreeMoCap checkout (branch `dom/sidecars-pipelines-jpegs`) has its own websocket server and image
   payload.
5. **The fake rings of `ui_server.py` publish a group frame.** The writer process counts its write rounds. Each ring
   stores the count of the round of its first write. Thus the component tests see group frames as a real group
   gives them, also for a camera added or restarted later.
6. **Tests.** T-PRV-70 (Python), T-PRV-71 and T-PRV-72 (UI unit) and T-PRV-73 (component) are new. T-PRV-01,
   T-PRV-02, T-PRV-25, T-PRV-32, T-PRV-33 and T-PRV-48 change for the new layout and the new number.

## Reason

- The number in the message is exact for each frame. It cannot be from an older ring, and it needs no second
  message.
- `frame_number` keeps its meaning, so no rule of the sender and no test of the sender changes.
- The version rule of [`preview.md`](../../specs/preview.md) 3.3 makes a layout change visible: a reader refuses an
  unknown version.

## Consequences

- Each camera message is 8 bytes longer. At 8 cameras and 60 fps this is 3.8 KB/s.
- A UI and a server must have the same version. The Electron app ships both together.
- The docs site page `skellycam-docs/docs/technical/websocket-protocol.mdx` and its three copies still show version
  1. They need a docs change in their own PR ([`AGENTS.md`](../../AGENTS.md#6-git-rules)).
- At a pause, the tiles still differ by the frames between their last draws. Each tile draws its own newest frame
  ([`preview-4b.md`](../../specs/preview-4b.md) 5.3 rule 7).

## Alternatives rejected

- **The `first_group_frame` of each ring in `app_state`, and the UI adds it.** `app_state` comes at most one time
  each second. After a ring recreation the UI would add the old value to the new ring frame numbers for up to 1 s.
  The value is -1 until the join, so `app_state` would also have to send again when it changes.
- **`group_frame` in place of `frame_number` at offset 8.** The size stays 48, but the sender tests use
  `frame_number` to find the slot of each message, and "not shown" uses the gaps of the ring count. More tests would
  change, and the message would lose the ring count.
- **Keep version 1 and use reserved bytes.** Only 3 bytes are reserved. An i64 does not fit.
