# Host API specification: the public Python API for a host application

Status: draft of the first public-API lane (`dom/host-api-1`), 2026-12-02. The user decided its subject
(Q1129 to Q1133, Q1139 to Q1142, Q1151 to Q1153, Q1106 to Q1108,
[ADR-7YBD](../decisions/entries/7YBD-decisions-of-the-user-on-the-first-public-api-lane.md)). The design of
sections 2 to 6 is proposed
([ADR-241P](../decisions/entries/241P-choices-of-the-design-of-the-first-public-api-lane.md)). An independent
review read the first draft; this revision applies its findings and the comments of the host FreeMoCap. Section 7
lists the later lanes (Q1133).

## 0. How to read this spec

- **[U Qn]**: the user decided this (question n, ADR-7YBD).
- **[Pn]**: item n of the design of ADR-241P. The user accepted it on 2026-12-09 (Q1394).
- **[ring x.y]**: section x.y of [`frame-ring.md`](frame-ring.md). **[cap x.y]**: section x.y of
  [`windows-capture.md`](windows-capture.md). **[prv x.y]**: section x.y of [`preview.md`](preview.md).

## 1. Purpose and scope

- A host is an application that runs skellycam in its own process and reads the frame rings there. FreeMoCap is
  the first host. skellycam stays usable alone, and it never imports a host (AGENTS.md section 4).
- skellycam declares a public Python API for a host: a spec section and an export list [U Q1106]. This file is
  that spec.
- This lane writes sections 2 to 6: the names that it declares, how a host finds the rings and learns that a ring
  was made again [U Q1107, Q1131], how it reads a ring [U Q1132], how it pairs the frames of the cameras of a group
  [U Q1130], and the result of the close at exit [U Q1129].
- A name that this file does not declare is not public. A host that uses it can break at any change. The full list
  is a later lane (section 7).

## 2. Declared names of this lane [P14]

| Name | Section |
|---|---|
| `CameraGroup.ring_generation` and `CameraGroupState.ring_generation` | 3 |
| `CameraGroup.ring_snapshot()` | 3 |
| `FrameRingReader.first_group_frame` [U Q1142] | 5 |
| `FrameRingWriter.set_first_group_frame(value)` | 5 |
| `close_camera_groups` (`skellycam.core.camera_group.camera_group_manager`) | 6 |
| `CamerasNotClosed` (`skellycam.core.camera.camera_manager`), the exception of a close that did not close each camera | 6 |
| `CameraGroupManager.wedged_camera_ids()` | 6a |
| `blocks(failure)`, `CUT_CODES`, `WEDGE_CODES` (`skellycam.core.camera.capture.failure_codes`) | 6a |
| `CameraGroupManager.ask_unchecked`, `not_now_models`, `refresh_checked()`, `unchecked_refusal()`, `unchecked_models()`, `camera_ids_for_labels()`, `hold_hung()`; `create_or_update_camera_group(..., unchecked=None, not_now_models=())` | 6b |
| `skellycam.certify(..., wedged_out=None)` | 6b |

`CameraGroup.ring_readers` is not for hosts: skellycam closes those readers on its event loop [P12].

## 3. Find the rings of a group [U Q1107, Q1131]

- `CameraGroup.ring_generation` is an `int` [U Q1131]. It is 0 when the group is made [P8].
- It increases by one at each call of `_open_rings` or `_close_rings` that adds or removes at least one key of
  `ring_infos`, or changes the info under a key. It increases also when that call raises after the change (a
  `finally`) [P8]. Thus it changes at each of these events:

  | Event | `ring_infos` | Generation |
  |---|---|---|
  | The group starts | each camera that opened gets its key | + 1 |
  | The process of a camera ends [cap 8.2] | the watch closes the ring: the key goes | + 1 |
  | "Apply again" of a `failed` or `dead` camera [cap 8.3] | the key goes before the restart, if it is still listed; it comes back when the camera reports its config | + 1 if it was listed, then + 1 |
  | Unselect (untick) | the key goes | + 1 |
  | Select again (tick) | the key comes back when the camera reports its config | + 1 |
  | A camera joins through a spare place [cap 11.3] | a new key | + 1 |
  | A mode change reopens a camera [ring 7.5] | no key is missing: the name changes under the same key, in one hold of the ring lock | + 2 at once |
  | The group closes | each key goes; then the group leaves `camera_groups` | + 1 |
  | A live change, or an apply with no effect | no change | no change |

- The generation starts at 0 for each new group. A host keys its readers on the group id and the generation
  [P8].
- `CameraGroup.ring_snapshot()` returns `(generation, infos)`: the generation and a copy of `ring_infos`
  (`dict[camera_id, CameraRingInfo]`), both read under the ring lock of the group [P9]. Thus the two are from one
  moment, on any thread. A host never reads `ring_generation` and `ring_infos` one after the other on a thread
  that is not the event loop of skellycam.
- The live state carries the generation: `CameraGroupState.ring_generation`, thus `to_state()`,
  `CameraGroupManager.to_state_dict()`, the `app_state` websocket message and `GET /camera/group/state` [P10]. The
  websocket server reads the state about once a second. `ring_generation` is a field of `CameraGroupState`, the
  state of each group. It is not a field at the top level of `to_state_dict()` [P10]. The live state does not
  carry ring names [P11]: a name is
  of use only on the same machine, and a host there uses `ring_snapshot()`.
- What the live state shows while a ring changes [P8]:
  - "Apply again": the key is missing from the close of the old ring until the new process reports its config. The
    state stays `failed` or `dead` while skellycam joins the old process and starts the new one. It becomes
    `starting` only when the new process starts.
  - Untick: the key goes, and the camera leaves the cameras of the group state.
  - Mode change: no key is missing. For some seconds while the camera opens again, the old ring stays listed and
    gets no frame: a read gives neither `CLOSED` nor a new frame. Then the name changes, with + 2.
  - Spare place: the camera has no old ring, so no read gives `CLOSED`. Only the generation tells the host
    [U Q1131].
- The host attaches its own reader to each ring by name: `FrameRingReader.attach(info.jpeg_ring_name)`, and
  `info.bgr_ring_name` when it is not `None` [ring 6.1] [P12].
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

This section is the one place of the pairing contract. [cap 5.2] and [cap 5.3] state the gate rules that it comes
from.

- The ring frame number stays as it is: a new ring starts at 0 [U Q1130] [ring 7.5, A17].
- The group frame of a frame is its gate count, the `frame_number` that the recorder gets [cap 5.3] [P2].
- Each ring publishes the group frame of its first frame [U Q1130]: `FrameRingReader.first_group_frame`, a new
  read-only property of the reader [U Q1142], from the ring header field of that name [ring 3.3, 7.9] [P1]. It is -1 until the camera joins the gate [P3].
- The group frame of ring frame `k` is `first_group_frame + k`, when `first_group_frame` is 0 or more [P2].
- Contract: two frames of two rings of one group, both open at the same time, with the same group frame, have the
  same gate count [P4]. The gate pairs by count, not by time. Thus the two frames can be up to about one frame
  period apart in time
  ([ADR-WWR1](../decisions/entries/WWR1-decision-of-the-user-on-frames-with-the-same-number.md), Q719). No live
  JPEG encoder holds a frame: Quick Sync is out of live capture [U Q1140] [cap 13.2]. The later item that brings
  Quick Sync back restates this rule with a test [U Q1153].
- To read the frame of camera B that pairs with frame `k` of camera A, when both values are 0 or more:
  `g = a.first_group_frame + k`, then `b.read(g - b.first_group_frame)`. A negative frame number means that the
  ring of B starts after that group frame: B has no frame for it.
- A ring can start before its partners. When each camera of a group starts again at one time, each joins with its
  own count. The camera with the lower count then takes frames alone up to the higher count [cap 5.2]. Its first
  frames have no partner [P4].
- A camera whose ring was made at the start of the group and that joined the gate in the first round has
  `first_group_frame` 0. Its ring frame numbers are its group frames, as before this lane [P5].
- The ring frame numbers of two cameras are equal only while both rings have the same `first_group_frame`.
  After a retry, an untick and a tick, a mode change, or a join through a spare place, they differ [P4].
- A host never pairs by ring frame number and never pairs by arrival time to find the round [P13].
- When -1 changes [P3]:
  - The capture thread stores the value at the gate join, before the camera leaves `waiting`
    [ring 7.9]. Thus, when the camera state has gone from `waiting` to a state of the gate (`adjusting`,
    `checking`, `too_slow`, `ready`), its JPEG ring has the value [NV on ARM: the order in which another process
    sees the two stores]. A host can show "waiting for the other cameras" while the state is `waiting`.
  - A ring at -1 always ends with a value or with `CLOSED`. A camera in `waiting` still has the stall rule of 2 s
    [cap 9.5]: a stall makes it `dead`, and the watch closes its ring. It joins when no camera of the group is
    `starting`. Each start has the limit of 15 s [cap 9.3] and the limit of the main process (30 s,
    `PARENT_WAIT_LIMIT_S`). No limit holds while other cameras keep starting, for example while a user starts one
    camera after another.
  - A BGR ring has the value of its JPEG ring. It can stay -1 until the first decoded frame [ring 7.9]. A host can
    use the value of the JPEG ring for the BGR ring.
- The group frame is not the `frame` column of a take: that column is the row index of the timing sidecar. Row k
  of each camera of a take has the group frame `first_recording_frame_number + k`. The first number is the largest
  gate count plus 3 at the start of the take. It is the same for each camera of a take, because a restart is
  refused during a take (D36). skellycam does not publish it yet: the later lane that gives the stop of a take
  a typed result publishes it [U Q1141].
- This contract holds while the gate exists. No promise is made about frame matching after the gate is removed
  [U Q1139]. The label on each ring replaces both parts of Q1108 [U Q1139].
- A host that makes its own rings for a test or a stand-in camera (`create_session_rings`, `FrameRingWriter`) sets
  the value with `FrameRingWriter.set_first_group_frame(0)` before its first write [ring 7.9] [P17].

## 6. Close at exit [U Q1129]

- `close_camera_groups` and `close_camera_groups_before_exit` are one function (recorder.md 9.4 item 2). It
  returns the cameras that failed to close, each with its error text: a `dict[str, str]` from camera id to text
  [U Q1129] [P6]. It returns `{}` when all cameras closed, and when there is no group [U Q1129].
- It never raises partway, so the remaining cameras are always closed [U Q1129]. Each group closes, also after
  the close of an earlier group raised [P7].
- A camera failed to close in these cases [P6]:

  | Case | Text |
  |---|---|
  | Its process still runs after the kill (a zombie): a process of the group, an unticked camera's process (under the id of that camera), or an old process that a retry could not kill and left behind | `the camera process still runs after a kill` |
  | Its JPEG ring or BGR ring did not close or unlink (the reader close or `close_and_unlink` raised), at the group close or earlier: at the close by the watch after its process ended, at an untick, at a restart | `<exception type>: <message>` |
  | The close of its group raised with an error that names no camera | `<exception type>: <message>`, for each camera of that group |

  Two texts of one camera are joined with `; `.
- The keys [P7]: each key is a camera id, except in one case. When an error names no camera (an error of the close
  of the cameras, or another error of the close of the group) and the group has no camera in its configs (each camera
  was unticked), the text goes under the id of each unticked camera's process and of each old process that a retry
  left. When there is none of those either, the key is `group:<group id>`. Thus the
  result is never empty when a close failed.
- These are not failures to close [P6]: a camera that was `failed` or `dead` before the close and whose process
  ended, with each of its rings closed (its failure stays in its status); a process that ended only after the
  terminate or the kill. A `failed` or `dead` camera whose process still runs, or whose ring did not close, is a
  failure to close.
- `_close_rings` keeps each ring failure, from any caller, in the group. It goes on with the next camera, and the
  apply or the watch that called it goes on: the key of the camera leaves `ring_infos`, and the camera can open again
  under a new ring name, while the old block stays (on Windows while a handle is open; on Linux until the app exits).
  `CameraGroup.close` merges these failures into its result [U Q1151] [P19: before this lane the exception came out
  of the apply, the request answered 500 and the rest of the apply did not run]. An apply whose ring close failed
  answers with one warning item of the kind `ring_not_closed` (the form of [cap 11.3]: `kind`, `camera_ids`, `text`)
  that names each camera whose ring close failed in that apply, so that a caller of the apply learns it at once
  [U Q1151]. A failure of the watch is not in the warning of an apply. The skellycam UI shows this warning in the
  warning line of the camera list ([`camera-requests.md`](camera-requests.md) 1.8) [U Q1170]
  [[ADR-VV21](../decisions/entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md), proposed].
- `CameraManager.close` raises `CamerasNotClosed` (a `RuntimeError`) with the camera ids of the processes that
  still run after the kill. It keeps the old processes that a retry could not kill, and checks them at the close
  [P7].
- `CameraGroup.close` closes and unlinks the rings of each camera also when the close of the camera processes
  raised. A zombie keeps its own mapping [ring 7.5, A62]. The queues of that group then stay open, as [cap 5.9]
  says. When only a ring failed, the processes ended and the queues close; `CameraGroup.close` then returns the
  ring failures, and the group leaves `camera_groups`, as a group that closed [U Q1152].
- `CameraGroupManager.close_all_camera_groups` closes each group, then raises one `CamerasNotClosed` that carries the
  dict of all groups when a camera failed to close [P7]. Thus `DELETE /camera/group/close/all` answers 500, and the
  close step of certify sees a raise. When the error names a camera that the step judges, that step writes its
  remaining rows first, then raises (certify.md 3.6.1) [U Q1154]. Before this lane, a close whose only failure was a ring was only logged: the
  route answered 200 [U Q1152]. A group whose close raised (a process that still runs, an error of the close
  of its cameras) stays in `camera_groups`, so that a later close tries it again (sfn26 43e2b968a). A group whose
  processes ended leaves the list: a later close gives `{}`, and a new apply makes a new group [U Q1152].
  With no group, `close_all_camera_groups` closes nothing: it adds 1 to `closes`, logs a warning and keeps
  `closing` at 0 (false) [[ADR-6T78](../decisions/entries/6T78-choices-of-the-sfn26-integration.md) item 13].
- Each failure is logged at the error level [P7].
- Time: the joins of `CameraManager.close` run one camera after the other. A camera that does not end takes up to
  3 s (its own end), 3 s (after the terminate) and 2 s (after the kill), after the wait for a save of a take
  [P7].
- skellycam's own lifespan end and the background close of `/shutdown` log the failures and go on to the kill flag.
  A host decides what it does with the result. A second Ctrl-C does not call the close (recorder.md 9.1 item 9).

The reason texts of certify are not a Python name. A host reads them from the file `REASON_CODES.md` of the
package folder ([`certify.md`](certify.md) 3.8 item 3,
[ADR-22X5](../decisions/entries/22X5-choices-of-the-reason-texts-lane.md)).

## 6a. The failed cameras after a close

A host can ask which cameras must not open again by themselves, also the cameras that a close ended by force
([ADR-GN2W](../decisions/entries/GN2W-choices-of-the-memory-of-failed-cameras.md), proposed). Call each
one on the event loop of the server. None of them opens a camera.

- **The close ended.** The close ended when `close_all_camera_groups()` returned or raised and `camera_groups` is
  empty. Then each camera process and camera thread of this manager ended: the processes of the group, of each
  unselected camera and each old process that a retry left. "Ended" is not "closed cleanly": the memory holds each
  camera whose process the close ended by force (`camera-close-cut`) or could not end (`not-killed`), and
  `wedged_camera_ids()` lists it (windows-capture.md 11.3). This contract does not cover a detection thread of the
  main process that hung in a mode read (windows-capture.md 7.6 item 16): `hung_camera_ids` names its camera.
- **`wedged_camera_ids() -> dict[str, dict]`.** `{camera_id: {"code": str, "name": str}}` of each camera with a failure
  that blocks (`blocks(failure)`: a code of `CUT_CODES` or `WEDGE_CODES`): in the memory, as a `failed` or `dead`
  camera of an open group (a carried camera too), or as an unselected camera. It lists an entry also after a close.
  A Detect and a replug do not clear it; a Connect does, and a retry that opens the camera does. `name` is the `camera_name` of the config when it is not the
  default `Camera-<camera_id>`, else the name of the detection, else `""`. It never gives the id as the name.
- **What the memory blocks.** A blocking entry keeps the camera closed on the automatic paths: the carry of a reopen
  (`carry_failures`), a tick and the auto-apply. A server exit forgets the memory.

## 6b. The gate of an unchecked model and the held cameras of a check

The rules come from [`certify.md`](certify.md) 2.4 and 2.5.1, and from [ADR-6M27](../decisions/entries/6M27-the-gate-of-an-unchecked-model-not-now-and-the-held-cameras-of-a-check.md) [U Q1603, Q1604, Q1615 to Q1617]. Call
each function on the event loop of the server, except `camera_ids_for_labels`. A host can also call `refresh_checked`
and `hold_hung` in another thread while it refuses each apply and each Detect: the `cameras_checked` hook of
certify.md 22.6 item 6 does so ([ADR-F0RK](../decisions/entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md)). None of them opens a camera.

- **The switch.** `ask_unchecked` is `False` by default. A host sets `True` only when its screen shows the pop-up
  for the 409 of certify.md 2.5.1 item 4. The SkellyCam app sets it while it has its check manager (certify.md 2.5.1
  item 1). With the switch on, an HTTP client of the server that opens a camera of an unchecked model gets the 409.
  It sends `unchecked: "not-now"` with the models to go on [U Q1647].
- **The turn-on.** The host passes `unchecked` and `not_now_models` to `create_or_update_camera_group` on each path
  that opens a camera, and the same values to `unchecked_refusal` when it checks before it starts a pipeline. The
  gate inside the create is the guard; `unchecked_refusal` only lets the host refuse early.
- **`unchecked_models() -> list[dict]`.** One item `{"device", "product", "name", "label", "camera_ids",
  "not_now"}` for each unchecked model of the stored detection (certify.md 2.5.1), in the order of the detection,
  with no virtual camera. `label` is the certify label of the first camera of the model (certify.md 3.1): the label
  that `details.unchecked` of `certify_plan("quick")` gives for the same device list. `camera_ids` holds each
  detected camera of the model. `not_now` is true when the model is in the "Not now" set. `name` and `label` come
  from the stored product text and the shipped list. The function reads no device and no record: it uses the marks
  of the last detection or of the last `refresh_checked()`. The order of the devices can change between two
  detections [NV], so a label can name the other camera of a model; the record is for the model.
- **`refresh_checked()`.** certify.md 2.5.1 item 7. Call it after each run of certify, before the next turn-on.
- **`skellycam.certify(..., wedged_out=set())`.** certify.md 2.4. The host passes an empty set and holds each ID
  that certify adds, also after a raise or a cancel of the run.
- **`camera_ids_for_labels(labels) -> set`.** The fallback when the host gets no IDs from certify, for example after
  a crash of the process that ran certify [U Q1604]. For each certify label: each camera of the model of the label
  in the stored detection and in a new device list with no activation (`detect_available_cameras(modes=False)`).
  For a model that neither list holds: each camera of the USB id of the label in both lists (each camera with no
  USB id for a label of a camera with no USB id). `labels=None`, or a label of no known form: each camera of both
  lists that is not virtual. The
  device list runs a child with a time limit of 20 s on Windows: call the function off the event loop.
- **`hold_hung(camera_ids)`.** Each ID goes into `hung_camera_ids` and out of `released_camera_ids`, in place
  ([`windows-capture.md`](windows-capture.md) 7.6 items 16, 18, 19). A held camera stays closed in each apply, with
  the warning `camera_hung`, and no detection reads it. Call it before the next turn-on, when no camera group is
  open: it does not close a camera that is open.
- **The end of a hold.** A hold ends when the camera is unplugged (windows-capture.md 7.6 item 18): a device
  notification of its removal, or a detection that succeeds and does not list it. The host must feed
  `device_changed`: it starts the `DeviceNotifier` of skellycam, or it calls `device_changed(removed)` itself.
  With no such call, a hold ends only at a Detect while the camera is unplugged, or at a restart of the server. A
  replug during the check, before `hold_hung`, is lost: the camera then stays held until a second replug. A
  removal (`_release`) that comes while a `hold_hung` of another thread runs can also be lost, with the same result
  (certify.md 23.3).

## 7. Later lanes

These lanes come after this one [U Q1133]. Each writes its own section here:

- The full declared API list and the export list [U Q1106]. The host FreeMoCap listed the names that it uses
  (`CameraRingInfo.mode` and `.camera_index`, the fields of `FrameRead`, `ReadResult`, `FrameRingReader.close`,
  names of `CameraGroup` and `CameraGroupManager`, `SharedValue`, the stop result).
- The Python reader of the new take [U Q1125].
- `CameraGroup.create_without_cameras` with a public ring writer, and `is_model_checked` [U Q1109]. A host object
  that gives `ring_snapshot()` without a subclass of `CameraGroup` belongs there.
- A typed result of the stop of a take, with the first group frame of the take (section 5) [U Q1141].
- The camera states, or the set of cameras that open again, in `ring_snapshot()` (not in this lane).

For after the 2.0.0 release [U Q1139]:

- A read that gives a view of the payload with no copy, with a rule that makes it safe against a lap.
- The newest frame number of a ring, from the ring header only (no "newest frame number" call is built now).

### 7.1 Names that stay for FreeMoCap until the full list

FreeMoCap uses these names today. Section 2 does not declare them. Until the full list declares them, a change keeps
each of them at its path and in its form:

| Name | The rule | Entry |
|---|---|---|
| `catalog.device_key` and `catalog.system_backend` (`skellycam.core.certify.catalog`) | They are the functions of `skellycam.core.camera.identity`, not copies (`test_certify_gate.py`). A test patches them only on `identity`: a patch on `catalog` reaches no code. | [ADR-CM2T](../decisions/entries/CM2T-camera-identity-and-the-record-writer-leave-certify.md) item 4 |
| `RequestRefused` (`skellycam.core.camera_group.camera_group`) | A re-export of `refusals.py`. | [ADR-0M3Y](../decisions/entries/0M3Y-choices-of-the-group-take-lane.md) item 1 |
| `camera_ring_info`, `create_session_rings`, `CameraRingInfo`, `CameraMode`, `rotation_to_cw_deg` and `check_jpeg` (`skellycam.core.ipc.frame_ring`) | They stay in the ring package. | [ADR-PR43](../decisions/entries/PR43-the-decode-stage-and-the-libjpeg-limit-leave-the-ring-package.md) item 5 |
| `Take(None, ...)` (`skellycam.core.take_recorder`) | `Take` accepts `folder=None` and camera objects that have only `camera_id`. Thus `TakeCameraFiles.camera` has no type annotation: beartype would check it. | [ADR-D33H](../decisions/entries/D33H-choices-of-the-recorder-review-lane.md) item 2 |
| `camera_router` (`skellycam.api.http.cameras.camera_router`) | FreeMoCap mounts it on its own app. Thus a route gives a `RequestRefused` its status and its detail itself: `_http_errors` on detect, apply, record start, record stop and close all, and its own clause on the exposure search. A handler on the app does not reach the app of a host. | [ADR-W9YE](../decisions/entries/W9YE-choices-of-the-helpers-review-lane.md) item 3 |

## 8. Tests

The test rows are in the tables of the specs that own the code:

- [ring 12]: T-RING-52 to T-RING-57 (the header field, the old reader, the writer method, the BGR ring, the store
  rule, the probe pattern).
- [cap 16.2]: T-CAP-313 to T-CAP-335, with no T-CAP-319, T-CAP-322 and T-CAP-323 (section 6a: the memory, the cut).
- [cap 16.2]: T-CAP-336 to T-CAP-340; [`certify.md`](certify.md) 17: T-CERT-360 to T-CERT-370 (section 6b).
- [cap 16.2]: T-CAP-210 to T-CAP-234, with no T-CAP-226 [U Q1153] (the pairing for a camera in the group since its start and after each kind of
  restart, checked against the rows of a take; the join against a stub orchestrator; the store at the join; the
  generation; the snapshot; the live state; a host-style reader; the close result; the freeze of the gate; each
  camera restarted at one time; a ring at -1 that ends `CLOSED`; the mode change; the warning of an
  apply; the keys of an error that names no camera).

## 9. Open points

- Not verified on ARM: the order in which a reader sees the store of `first_group_frame` and the commit of the
  first frame, or the state of the camera. The design does not depend on it: a reader that sees -1 asks again
  [ring 7.9].
- The text of each exception in the close result comes from the code that raised it. It is not translated.
