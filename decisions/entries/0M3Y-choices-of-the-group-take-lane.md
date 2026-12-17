# 0M3Y — Choices of the group take lane: the take in `GroupTake`, the request flags in an `ExitStack`, named steps

**Status:** absorbed into [`specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves`](../../specs/windows-capture.md#76-device-notifications-a-rescan-when-a-camera-arrives-or-leaves), [`specs/recorder.md#91-the-end-of-the-server-process`](../../specs/recorder.md#91-the-end-of-the-server-process), [`specs/camera-requests.md#15-api`](../../specs/camera-requests.md#15-api), [`specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list`](../../specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (lane `group-take`, finding 4 of the native-jpeg code review)).

## Decision

1. `RequestRefused`, `CLOSING` and `REQUEST_RUNS` move to `skellycam/core/camera_group/refusals.py`, a module that
   imports none of the group, the take or the manager. `camera_group.py` re-exports the three names, because
   FreeMoCap and the manager import them from there.
2. The take of a camera group moves byte for byte to the class `GroupTake` in `group_take.py`: its constants, its
   eight fields, the start, the stop, the error end, the wait for the results and the end of a stuck camera.
   `CameraGroup.__post_init__` makes one `GroupTake(self)` in the field `group_take`. The moved code reads
   `cameras`, `ipc`, `configs`, `id`, `request_runs`, `fall_back_armed`, `_loop` and `_note_failure` through
   `self.group`, at the same places as before. `_take_finished` is now `take_finished`, because the watch of the
   group calls it. The wait for the results sleeps `RESULT_POLL_S` (0.1 s, the value of `WATCH_INTERVAL_S`), because
   `group_take.py` cannot import `camera_group.py`.
3. `CameraGroup` keeps `start_recording`, `stop_recording` and `await_take_end` as `async def` delegates, so that
   `Mock(spec=CameraGroup)` gives coroutine functions. It keeps no other moved name, and no delegate for a private
   one. `take_busy` stays a property of `CameraGroup`: it is true while a take runs or while a start, a stop or an
   error end holds the lock of the take. Its four callers drop their own copy of the take check.
4. The flags of a camera request (`creating`, `request_runs` of the group and of a new group, `opening_camera_ids`)
   are cleared by one `ExitStack` in `create_or_update_camera_group`. The rule: the refusal check, then the flag,
   then its callback, with no `await` and no call that can raise between the flag and its callback. The callback of
   a new group is registered right after `_create_and_start` returns, before the carry. This replaces the
   `flagged.append` of [ADR-GN2W](GN2W-choices-of-the-memory-of-failed-cameras.md) item 7 with the same order, and
   item 8 stays: a group whose failed start also failed to close keeps `request_runs`.
5. `_create_or_update` gets four named steps: the module functions `_clamp`, `_hung` and `_fall_back_at_60`, and
   the method `_create_with_carry`. The order of the steps, the locks, the waits, the limits, the log texts and the
   answers do not change. `started`, `before`, `counts`, `kept`, `rates_known`, the start-failure text and the mixed
   rate stay inline.

## Reason

The review found two files over 800 lines with the take, the watch and the request flags mixed. The take has its own
lock, state and spec (recorder.md 8 to 10), so it gets its own class. A byte-for-byte move lets a reviewer compare it
with `git diff --color-moved`. A request flag whose clear is a list entry in a `finally` is easy to misplace; an
`ExitStack` callback next to the flag keeps the set and the clear in one place. The named steps make the request
order readable with no change of order.

## Consequences

- The logger of the moved code is `skellycam.core.camera_group.group_take`, not `...camera_group`. A log filter on
  the old name no longer sees the take records. No test and no logging config of skellycam filters on it.
- An instance made with `__new__` (it skips `__post_init__`) has no `group_take`, so its `close()`, `to_state()`
  and `take_busy` raise `AttributeError`. Before, the take fields were class defaults. The test helper `bare_group`
  sets `group_take`. FreeMoCap's `StandInCameraGroup` and `MockCameraGroup` override `close` and read no take field.
- `ExitStack` clears in the reverse order of registration (new group, `opening`, then `creating` or the old group);
  before, `opening` went first. All clears run in one synchronous step, and no other thread reads these flags.
- Not changed: a cancel during the start of a new group can leave the group listed with `request_runs` set. That
  behaviour is the same as before this lane.

## Evidence

New checks: a third create after a refused second one (T-REQ-96), the assert of `request_runs` in T-CAP-334, and a
test of `_clamp` and `_hung`. A grep shows that the product reads each name that a carried test patch sets at the
patched object. The lane ran 19 mutants of the moved and changed code, each against named tests. 18 fail an
assertion of their tests. `started` after the create survives: no test gives a USB disconnect between its old and its
new place, and `started` did not move.

## Alternatives rejected

- A mixin class for the take: it keeps one object and one namespace, so the take state and the group state stay
  mixed, and the patches of the tests would not show the new owner.
- A `FallBackPolicy` object: one function with six inputs does the job with fewer names.
- One step for the clamp and the hung filter: the clamp runs before the 409 checks, the hung filter after the
  detection, which can add a hung camera.
