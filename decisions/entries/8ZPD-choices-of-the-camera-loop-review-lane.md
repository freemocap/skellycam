# 8ZPD — Choices of the camera-loop review lane: the full source contract, `TakeSink`, the control helpers and `LoopTimings`

**Status:** absorbed into [`specs/windows-capture.md#0-how-to-read-this-spec`](../../specs/windows-capture.md#0-how-to-read-this-spec), [`specs/windows-capture.md#3-module-layout-and-dependencies`](../../specs/windows-capture.md#3-module-layout-and-dependencies), [`specs/windows-capture.md#41-calls`](../../specs/windows-capture.md#41-calls), [`specs/windows-capture.md#106-a-source-that-does-not-count-delivered-frames-the-opencv-source`](../../specs/windows-capture.md#106-a-source-that-does-not-count-delivered-frames-the-opencv-source), [`specs/windows-capture.md#1151-the-controls`](../../specs/windows-capture.md#1151-the-controls), [`specs/recorder.md#67-the-capture-info-json`](../../specs/recorder.md#67-the-capture-info-json), [`specs/capture-timings.md#51-threads-buffers-and-the-clock-u-q587-7`](../../specs/capture-timings.md#51-threads-buffers-and-the-clock-u-q587-7), [`specs/unix-capture.md#414-features-of-the-product-after-draft-2-j83m-13-fs8v-13`](../../specs/unix-capture.md#414-features-of-the-product-after-draft-2-j83m-13-fs8v-13), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (agent; finding 1 of the code review, which the user approved under CR4; item 4 is the decision CR15 of the user)).

## Decision

1. The source contract is full. `CaptureSource` (`source.py`) declares each member that the camera loop reads:
   `name`, `searches`, `takes_focus_gain`, `counts_delivered_frames`, `timing_steps`, `retrieve_ns`,
   `exposure_range()` and `control_ranges()`, with the calls of windows-capture.md 4.1, `replaced_count` and
   `diagnostics()`. Each source states each member, and the loop reads each with no default. This replaces the words
   "optional", "read with `getattr`" and "a source with no such attribute counts as `True`" of windows-capture.md 10.6
   and 11.5.1 and the row "optional source calls" of unix-capture.md. This entry does not change the text or the
   status of [ADR-8KWZ](8KWZ-choices-of-the-step-3c-focus-and-gain-spec.md) items 1 and 24 or of
   [ADR-XJB0](XJB0-choices-of-the-slow-flag-lane.md): the user decides that at the acceptance of this entry.
2. `missing_members(source)` gives the members of `CaptureSource` that a source lacks. It uses
   `typing.get_protocol_members` and `inspect.getattr_static`, so it does not call a property.
   `CameraLoop._new_source` calls it after the factory and before each driver call. A source that lacks a member
   fails at the stage `open`, with no open, no control set and no close.
3. No product function has a `CaptureSource` annotation, and the Protocol stays not runtime-checkable.
4. `MediaFoundationSource.name` is `"media_foundation"` [U CR15]. New recordings write
   `device.backend: "media_foundation"` (recorder.md 6.7). Old recordings do not change.
5. The loop writes `timing_set` on a source with `timing_steps` (capture-timings.md 5.1). A comment on the Protocol
   says this. It is not a checked member: MF and OpenCV have the class default `OFF_SET` for a use with no loop.
6. Three new modules in `skellycam/core/camera/capture/`:
   - `take_sink.py`: `TakeSink`, the camera writer of a take: `writer`, `writer_failed`, `start`, `give`, `end`,
     `finish`, and the function `start_take_writer`. `start` returns true only when the writer started; then the loop
     arms the hashes and sets `recording_in_progress`. `give` returns true when it called the writer; then the loop
     moves `last_wait_end`. The loop keeps `_start_take` and `_finish_take` as short methods.
   - `controls.py`: the pure rules of focus and gain (windows-capture.md 11.5): `grid_value`, `far`, `clamped`, the
     three log texts, `kept_focus_gain`, `FOCUS_GAIN`, `CONTROL_ITEMS` and `RANGE_FIELDS`. The name
     `camera_loop.grid_value` stays importable.
   - `loop_timings.py`: `LoopTimings`, the timing sets of the other writer instances by role, the window reader and
     the window state (capture-timings.md 5.1). The loop keeps `timing` and `loop_steps`.
   `controls_text` and `brightness` move to `exposure_search.py`.
7. `_process` chooses the decode input in the branch of the frame format. Each `DecodeInput` keeps its field values.
8. No step, wait, limit, thread or order of the frame path changes. No driver call moves.
9. The specs cite symbols of `camera_loop.py`, not line numbers.

## Reason

- Finding 1: a source that lacked a member got a default with no error. MF had no `name`, so its status `source` was
  `"fake"`, and a take of an MF camera wrote `device.backend: "fake"`, against recorder.md 6.7. A check at the open
  finds such a fault in each test that opens a source.
- Items 1 and 2: plain members, not a `SourceTraits` object, because `OpenCVSource.searches` depends on the system,
  `FakeSource.takes_focus_gain` depends on its script, and a test patches `searches` as a property.
- Item 3: beartype refuses a hint of a Protocol that is not runtime-checkable at import. With `@runtime_checkable`,
  beartype calls `isinstance` at each call, which calls each property.
- Item 6: these three groups have narrow borders. None needs `config`, the search, the check or a ring.
- Item 7: the merge removes a second branch on the format. No object per frame: a frozen dataclass costs about
  470 ns more than locals with the beartype wrap (Evidence).

## Consequences

- A new source, also a test fake, must state each member, or its open fails.
- The frame path gets one more attribute read on each frame (`self.take.writer` in `_feed_block`) and one on each
  recorded frame (`self.take.give`), each about 1 ns. A bench of one pass shows no change above its resolution
  (Evidence).
- The log lines of the take writer and the clamp line of 11.5.4 get the logger name of their new module. Their text
  does not change.

## Evidence

[The cost of the forms and of one loop pass](../evidence/8ZPD-camera-loop-costs.md), from
[`measure_camera_loop_forms.py`](../scripts/measure_camera_loop_forms.py) and
[`measure_camera_loop_pass.py`](../scripts/measure_camera_loop_pass.py).

## Alternatives rejected

- `@runtime_checkable` and `isinstance` as the check: see item 3.
- A per-format frame adapter, or a `JpegFrame` object: the raw encoder keeps its list form (windows-capture.md 22.6
  item 7), an adapter moves the BGR encode before the frame decision (capture-timings.md 5.3), and the object costs
  about 470 ns for each frame.
- A `StepSet.bracket` context manager for the brackets of the frame path: about 200 ns more for each bracket with the
  switch off, and adjacent brackets cannot share a clock read (capture-timings.md 5.3, T-TIM-23).
- A `Literal` type on `DecodeInput.source`: beartype checks it on each frame.
- An exposure search driver, a live-change check object, a ring publisher and a diagnostics publisher: each needs most
  of the state of the loop, or adds a call on each frame for a few lines.

## Open work
