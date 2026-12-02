# Host API specification: the public Python API for a host application

Status: draft of the first public-API lane (`dom/host-api-1`), 2026-12-02. The user decided its subject
(Q1129 to Q1133, Q1106 to Q1108,
[ADR-7YBD](../decisions/entries/7YBD-decisions-of-the-user-on-the-first-public-api-lane.md)). The design of
sections 3 to 6 is proposed
([ADR-241P](../decisions/entries/241P-choices-of-the-design-of-the-first-public-api-lane.md)). No code is built
yet. An independent review reads this design before the build. Sections 2 and 7 are for the later lanes (Q1133).

## 0. How to read this spec

- **[U Qn]**: the user decided this (question n, ADR-7YBD).
- **[Pn]**: item n of the proposed design (ADR-241P). The user has not decided it.
- **[ring x.y]**: section x.y of [`frame-ring.md`](frame-ring.md). **[cap x.y]**: section x.y of
  [`windows-capture.md`](windows-capture.md). **[prv x.y]**: section x.y of [`preview.md`](preview.md).

## 1. Purpose and scope

- A host is an application that runs skellycam in its own process and reads the frame rings there. FreeMoCap is
  the first host. skellycam stays usable alone, and it never imports a host (AGENTS.md section 4).
- skellycam declares a public Python API for a host: a spec section and an export list [U Q1106]. This file is
  that spec.
- This lane writes sections 3 to 6: how a host finds the rings and learns that a ring was made again [U Q1107,
  Q1131], how it reads a ring [U Q1132], how it pairs the frames of the cameras of a group [U Q1130], and the result
  of the close at exit [U Q1129].
- A name that this file does not declare is not public. A host that uses it can break at any change.

## 2. Declared names (later lane)

The lane of the full list of Q1106 writes this section and the export list. Until then, the names of sections 3
to 6 are the declared names [P14].

## 3. Find the rings of a group [U Q1107, Q1131]

- `CameraGroup.ring_generation` is an `int` [U Q1131]. It is 0 when the group is made [P8].
- It increases by one at each call of `_open_rings` or `_close_rings` that changes `ring_infos` [P8]. Thus it
  changes at each of these events:

  | Event | `ring_infos` | Generation |
  |---|---|---|
  | The group starts | each camera that opened gets its key | + 1 |
  | "Apply again" of a `failed` or `dead` camera [cap 8.3] | the key goes at the restart, and comes back when the camera reports its config | + 1, then + 1 |
  | Unselect (untick) | the key goes | + 1 |
  | Select again (tick) | the key comes back when the camera reports its config | + 1 |
  | A camera joins through a spare place [cap 11.3] | a new key | + 1 |
  | A mode change reopens a camera [ring 7.5] | the name changes under the same key, in one hold of the ring lock | + 2 |
  | The process of a camera ends [cap 8.2] | the key goes | + 1 |
  | The group closes | each key goes; then the group leaves `camera_groups` | + 1 |
  | A live change, or an apply with no effect | no change | no change |

- `CameraGroup.ring_snapshot()` returns `(generation, infos)`: the generation and a copy of `ring_infos`
  (`dict[camera_id, CameraRingInfo]`), both read under the ring lock of the group [P9]. Thus the two are from one
  moment, on any thread. A host never reads `ring_generation` and `ring_infos` one after the other on a thread
  that is not the event loop of skellycam.
- The live state carries the generation: `CameraGroupState.ring_generation`, thus `to_state()`,
  `CameraGroupManager.to_state_dict()`, the `app_state` websocket message and `GET /camera/group/state` [P10]. The
  websocket server reads the state about once a second. The live state does not carry ring names [P11]: a name is
  of use only on the same machine, and a host there uses `ring_snapshot()`.
- During a restart, the key of the camera is missing from `ring_infos` for some seconds: from the close of its
  old ring to the open of its new ring. In that time, the generation is the value that the close set, and the
  live state lists the camera as `starting`. A camera that joins through a spare place has no old ring, so no
  read gives `CLOSED`: only the generation tells the host [U Q1131].
- The host attaches its own reader to each ring by name: `FrameRingReader.attach(info.jpeg_ring_name)`, and
  `info.bgr_ring_name` when it is not `None` [ring 6.1]. It does not use `CameraGroup.ring_readers`: skellycam
  closes those readers on its event loop [P12].
- The host closes each reader that it attached when the read gives `CLOSED`, or when a snapshot no longer lists
  that ring name. On Windows, an open handle keeps the block in memory after the unlink [ring 7.7] [P12].

The steps of a host:

1. `generation, infos = group.ring_snapshot()`. Attach a reader for each ring name of `infos`.
2. Read each reader with the probe pattern of section 4. On `CLOSED`, close that reader.
3. When `group.ring_generation` differs from `generation`, go to step 1 for the changed names only: close each
   reader whose name is gone or changed, and attach each new name. Keep the other readers.

## 4. Read a ring: the probe pattern [U Q1132]

`FrameRingReader` has no public `head` and no public `closed` [U Q1132]
([ADR-9G2W](../decisions/entries/9G2W-python-api-of-the-frame-ring-as-the-2a-tests-assume-it.md) item 4,
[prv 5.2] A5). The probe pattern is the intended way for a host to find new frames [U Q1132]:

> `read(k)` returns `CLOSED` or `NOT_YET_WRITTEN` before it copies anything [ring 6.2, R1 and R2]. Keep the
> frame number of the last frame that you read (`last`, -1 at the start). Call `read(last + 2)`. If it gives
> `NOT_YET_WRITTEN`, call `read(last + 1)`: that is the newest frame, or `NOT_YET_WRITTEN` when there is no new
> frame. If `read(last + 2)` gives any other result except `CLOSED`, call `read_newest()`. A ring with no new frame
> thus costs no payload copy.

The preview sender uses this pattern [prv 4.3, steps 4 to 6]. Set `last` from each result except `LAPPED`, as
the sender does. `CLOSED` means: close the reader and take a new snapshot (section 3).

## 5. Pair the frames of the cameras of a group [U Q1130]

This section is the one place of the pairing contract. [cap 5.3] states the gate rule that it comes from.

- The ring frame number stays as it is: a new ring starts at 0 [U Q1130] [ring 7.5, A17].
- The group frame of a frame is its gate count, the `frame_number` that the recorder gets [cap 5.3] [P2].
- Each ring publishes the group frame of its first frame [U Q1130]: `FrameRingReader.first_group_frame`, from the
  ring header field of that name [ring 3.3, 7.9] [P1]. It is -1 until the camera joins the gate [P3].
- The group frame of ring frame `k` is `first_group_frame + k`, when `first_group_frame` is 0 or more [P2].
- Contract: two frames of two rings of one group, both open at the same time, with the same group frame, were
  taken in the same gate round [P4]. The gate pairs by count, so the two frames can be up to about one frame
  period apart in time ([ADR-WWR1](../decisions/entries/WWR1-decision-of-the-user-on-frames-with-the-same-number.md),
  Q719).
- To read the frame of camera B that pairs with frame `k` of camera A, when both values are 0 or more:
  `g = a.first_group_frame + k`, then `b.read(g - b.first_group_frame)`. A negative frame number means that the
  ring of B starts after that round: B has no frame for it.
- A camera whose ring was made at the start of the group and that joined the gate in the first round has
  `first_group_frame` 0. Its ring frame numbers are its group frames, as before this lane [P5].
- The ring frame numbers of two cameras are equal only while both rings have the same `first_group_frame`.
  After a retry, an untick and a tick, a mode change, or a join through a spare place, they differ [P4].
- A host never pairs by ring frame number and never pairs by arrival time to find the round [P13].
- This contract holds while the gate exists. The removal of the gate in phase 8 must state it again
  ([U Q1108] asks for a contract also after that removal) [P15].

## 6. Close at exit [U Q1129]

- `close_camera_groups` and `close_camera_groups_before_exit` are one function (recorder.md 9.4 item 2). It
  returns the cameras that failed to close, each with its error text: a `dict[str, str]` from camera id to text
  [U Q1129] [P6]. It returns `{}` when all cameras closed, and when there is no group [U Q1129].
- It never raises partway, so the remaining cameras are always closed [U Q1129]. Each group closes, also after
  the close of an earlier group raised [P7].
- A camera failed to close in these cases [P6]:

  | Case | Text |
  |---|---|
  | Its process still runs after the kill (a zombie) | `the camera process still runs after a kill` |
  | Its JPEG ring or BGR ring did not close or unlink (the reader close or `close_and_unlink` raised) | `<exception type>: <message>` |
  | The close of its group raised with an error that names no camera | `<exception type>: <message>`, for each camera of that group |

  Two texts of one camera are joined with `; `.
- These are not failures to close [P6]: a camera that was `failed` or `dead` before the close and whose process
  ended (its failure stays in its status); a process that ended only after the terminate or the kill.
- Each failure is logged one time, at the error level, as before this lane [P7].
- `CameraGroup.close` closes and unlinks the rings of each camera also when the close of the camera processes
  raised for a process that cannot be killed. A zombie keeps its own mapping [ring 7.5, A62]. The queues of that
  group stay open, as [cap 5.9] says [P7].
- `CameraGroupManager.close_all_camera_groups` closes each group, then raises one exception that carries the same
  dict when the dict is not empty [P7]. Thus its other callers keep their behaviour: `DELETE /camera/group/close/all`
  answers 500, and the close step of certify sees a raise. A group whose close raised stays in `camera_groups`, so
  that a later close tries it again (sfn26 43e2b968a).
- The lifespan end of the app and the background close of `/shutdown` ignore the result, as before. A second
  Ctrl-C does not call the close (recorder.md 9.1 item 9).

## 7. Later lanes

These lanes come after this one [U Q1133]. Each writes its own section here:

- The full declared API list and the export list [U Q1106].
- The Python reader of the new take [U Q1125].
- `CameraGroup.create_without_cameras` with a public ring writer, and `is_model_checked` [U Q1109].
- A typed result of the stop of a take.

## 8. Tests

The test rows are in the tables of the specs that own the code:

- [ring 12]: T-RING-52 to T-RING-57 (the header field, the old reader, the reader property, the BGR ring, the
  store rule, the probe pattern).
- [cap 16.2]: T-CAP-210 to T-CAP-223 (the pairing for a camera in the group since its start and after each kind
  of restart, checked against the rows of a take; a join in the middle of a round; the value before the join;
  the generation; the snapshot; the live state; a host-style reader; the close result).

## 9. Open points

- Not verified on ARM: the order in which a reader sees the store of `first_group_frame` and the commit of the
  first frame. The design does not depend on it: a reader that sees -1 asks again [ring 7.9].
- The text of each exception in the close result comes from the code that raised it. It is not translated.
