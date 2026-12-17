# PR43 — The decode stage and the libjpeg limit leave the ring package; one copy of the format tuples

**Status:** absorbed into [`specs/frame-ring.md#phase-2-ring-specification-jpeg-ring-2a-bgr-ring-and-decode-stage-2b`](../../specs/frame-ring.md#phase-2-ring-specification-jpeg-ring-2a-bgr-ring-and-decode-stage-2b), [`specs/frame-ring.md#12-scope`](../../specs/frame-ring.md#12-scope), [`specs/frame-ring.md#811-the-python-names-of-step-2b`](../../specs/frame-ring.md#811-the-python-names-of-step-2b), [`specs/frame-ring.md#13-open-questions-and-unverified-items`](../../specs/frame-ring.md#13-open-questions-and-unverified-items), [`specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list`](../../specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (agent; finding 5 of the code review, which the user approved under CR4)).

## Decision

1. The decode stage and the colour conversion move from `skellycam.core.ipc.frame_ring.decode` to
   `skellycam.core.camera.capture.decode`, as they are: `DecodeInput`, `WaitingPlace`, `decode_jpeg`, `DecodeStage`,
   `raw_to_bgr`, `map_levels`, `TO_LIMITED_Y`, `TO_LIMITED_C` and `TAKE_TIMEOUT_S`.
2. The limit of the libjpeg warnings (ring 8.9) moves into `skellycam.core.camera.capture.warning_pipe`, the module
   that already holds its Windows half (windows-capture 5.6): `limit_libjpeg_warnings`, `_forward_lines` and
   `WARNING_INTERVAL_S`. Its start, its guard, its steps and its end do not change.
3. The ring package `skellycam.core.ipc.frame_ring` no longer exports the five names of item 1 and item 2.
4. This changes one sentence of [ADR-5MYA](5MYA-python-api-of-the-bgr-ring-and-the-decode-stage-as-the-2b-tests-assume-it.md):
   "Items 3 to 7 are in `skellycam.core.ipc.frame_ring`". Items 3 to 6 are now in
   `skellycam.core.camera.capture.decode`, and item 7 is in `skellycam.core.camera.capture.warning_pipe`. Items 1 to 8
   of 5MYA stay in force, in the form of today that
   [`specs/frame-ring.md` 8.11](../../specs/frame-ring.md#811-the-python-names-of-step-2b) states. This entry
   supersedes 5MYA (CR28 of the user).
5. These names stay in the ring package, with no change: `camera_ring_info`, `create_session_rings`,
   `CameraRingInfo`, `CameraMode`, `rotation_to_cw_deg` and `check_jpeg`
   ([ADR-9G2W](9G2W-python-api-of-the-frame-ring-as-the-2a-tests-assume-it.md) items 5, 10 and 12; spec items 31, 46
   and 47). Thus the two imports of `skellycam.core.camera.config` in the ring package stay (`lifecycle.py`,
   `layout.py`). The ring package imports nothing from `skellycam.core.camera.capture`.
6. One copy of the two format tuples, in `skellycam.core.types.type_overloads`: `UNCOMPRESSED_FORMATS` and
   `NEVER_OPENED_FORMATS`. `lifecycle.py` (ring 9) and `modes.py` (windows-capture 7.4) import them.
7. `FrameRingWriter.counters`: a read-only property, a tuple of the counters of table 3.3 in their order. The decode
   stage reads it for its count line at `stop()` (ADR-CE8C), in place of the private `_counters`. The values and the
   text of that line do not change.
8. Three log lines get a new logger name. Their text does not change: the count line at `DecodeStage.stop()` (now
   `skellycam.core.camera.capture.decode`), and each forwarded libjpeg line and the Windows debug line of
   `limit_libjpeg_warnings` (now `skellycam.core.camera.capture.warning_pipe`). The skellylogs format prints the logger
   name, so the user sees the new origin.
9. Three new tests: a second `limit_libjpeg_warnings()` in one process does nothing, `import skellycam` loads no
   OpenCV (`skellycam/tests/capture/test_platform.py`), and the count line of the decode stage at its stop.

## Reason

- Finding 5 of the code review: the ring package held capture code, `encoder.py` imported `raw_to_bgr` from it, and
  `warning_pipe.py` imported its private `_forward_lines`. After items 1 and 2, the ring package is the shared-memory
  protocol and the adapter from a camera config to a ring. The decode stage is the BGR writer, so
  `capture/decode.py` imports `layout` and `writer` of the ring package. Item 7 replaces its one private read.
- Item 5: FreeMoCap calls `camera_ring_info(config, creator)` and `create_session_rings(configs)` with `CameraConfig`
  objects from the ring package, and reads `info.mode.width` and `info.mode.height`. 9G2W fixes the names and the
  signature `rotation_to_cw_deg(rotation: RotationTypes)`. `CameraMode` is the ring record of spec 9.
- Item 6, the place: each process that imports `modes` already has `type_overloads` (0 ms; Alternatives).
- Item 6, the name: `NEVER_OPENED_FORMATS` says what the tuple means. In 7.4, `selectable` is also false below the
  floors, so a name with "selectable" says more than the tuple.
- Item 7: one small public read with no change of behaviour (review L4). The fake writer of the timing tests is a
  subclass of `FrameRingWriter`, so it gets the property.
- Item 8: no spec fixes a logger name. No code in skellycam, skellylogs or FreeMoCap filters on these names, or sets
  their level.

## Consequences

- `ring-arm64.yml` stays as it is: none of its `ring_portable` tests uses the moved files.
- The POSIX branch of the limit runs in the Linux CI on each push. macOS runs it only on a PR to `development`: [NV]
  on macOS until then.

## Evidence

[The import costs and the beartype probe](../evidence/PR43-import-costs-and-beartype-probe.md), from
[`measure_ring_layer_imports.py`](../scripts/measure_ring_layer_imports.py). One Windows 11 machine; [NV] on other
systems.

## Alternatives rejected

- A fully qualified string annotation for `config` in `lifecycle.py`, with no import of `CameraConfig`: beartype keeps
  the check (Evidence), but the dependency stays and only hides from grep and from the import tools. `layout.py` still
  needs `RotationTypes` at import time for its map, and 9G2W item 10 fixes that signature.
- `config` with no annotation: it removes the beartype check of the calls of FreeMoCap.
- `CameraRingInfo.mode` as `modes.NativeMode` (the proposal of the review): it drops two fields of spec 9, and the ring
  package would import `camera.capture`.
- The tuples in the ring package, with `modes.py` importing them: 43 to 46 ms in each Media Foundation detection
  process.
- The tuples in `modes.py`, with `lifecycle.py` importing them: a new edge from the ring package to `camera.capture`.
- The tuples in `camera_config.py`: 17 to 18 ms in the detection process, and 45 to 49 ms after `com`.

## Open work

The macOS item of the list "Not verified" in
[`specs/frame-ring.md` section 13](../../specs/frame-ring.md#13-open-questions-and-unverified-items).
