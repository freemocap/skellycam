# EK5S — Choices of the Media Foundation default lane

**Status:** absorbed into
[`specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8`](../../specs/windows-capture.md#142-windows-the-temporary-setting-and-the-deletion-d8),
[`specs/windows-capture.md#161-kinds`](../../specs/windows-capture.md#161-kinds), 2026-12-02 (commit to dom/absorb-4; was
accepted, 2026-12-01 (user, Q1085); proposed, 2026-12-01 (agent of `dom/mf-default`)).

## Decision

The decision of the user is in
[ADR-8KZZ](8KZZ-decision-of-the-user-media-foundation-is-the-default-on-windows.md). The lane made these further
choices:

1. **No fallback, no new hint.** A camera that the Media Foundation source cannot open fails with its stage and
   reason, as section 12 of `windows-capture.md` gives. The server does not try the OpenCV source. This is the
   choice that the spec already makes ("One process per camera; no fallback" [P §3], D8). The failure text does not
   name `SKELLYCAM_WINDOWS_CAPTURE=opencv`: 14.2 names it.
2. **An empty value counts as no setting.** The code did this before; 14.2 now says it.
3. **T-CAP-179 replaces T-CAP-43.** It runs on each system: it sets the platform that `camera_worker` reads, so the
   case "off Windows the setting changes nothing" runs on Windows too. T-CAP-43 keeps its row for the record.
4. **The OpenCV sessions of the tests ask for OpenCV.** `patch_fakes` of `skellycam/tests/frame_ring/ring_session.py`
   runs the OpenCV source with no source factory. It now sets `SKELLYCAM_WINDOWS_CAPTURE=opencv` (a setup change, not
   a loosening). With the new default, these sessions would make a `MediaFoundationSource` on Windows.
   Two manager tests with no source factory (`TestExposureClamp` of `test_camera_group_manager.py` and
   `test_the_manager_adds_one_start_failure_warning`) relied on the OpenCV default to skip the raw-mode look-up of
   `_opens_raw`. Their detection stubs now say `capture_modes=None` (no mode list), so they run on the new default
   and still start no Quick Sync check. They do not test a source, so they do not ask for OpenCV.
5. **No change to the packaged build.** The Media Foundation code is pure Python: `ctypes`, `comtypes==1.5.0` and the
   system DLLs `mfplat.dll`, `mf.dll`, `mfreadwrite.dll` and `ole32.dll`. Detection on Windows already imports it in
   the packaged app (7.1). `skellycam.spec` gets no new entry. Nobody ran the packaged app with the new default.
6. **Certify does not change.** `_native_capture` of `skellycam/core/certify/run.py` still sets the native source,
   because the user can set `opencv`.
7. **The docs pages do not change.** `skellycam-docs/docs/core/generic-usb-cameras.mdx` says that SkellyCam uses
   OpenCV's `VideoCapture`, and the technical pages describe the OpenCV loop. A docs lane changes them with the
   translations.

## Reason

- Items 1 and 6 keep the rules that the specs already give. A failure that names a setting is new text for the
  user, and the user did not ask for it. Where Media Foundation itself does not start, detection fails too (it
  uses Media Foundation on each choice, 7.1), so the setting would not help there.
- Item 4 keeps each test on the source that it tests.

## Evidence

- Code facts at `dom/integration` e924a1c8b: `select_capture_source` (`camera_worker.py`) is the only place that
  reads the setting; `create_capture_source`, `media_foundation_process` and `CameraGroupManager._opens_raw` call it;
  `detect_available_cameras` uses Media Foundation on Windows whatever the setting; the Electron UI starts the
  server with `env: { ...process.env }` (`server-process.ts`).
