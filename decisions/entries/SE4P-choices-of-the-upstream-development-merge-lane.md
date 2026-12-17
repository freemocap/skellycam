# SE4P — Choices of the lane of the merge of upstream development

**Status:** absorbed into [`specs/recorder.md#94-the-import-of-the-server-and-the-close-name-of-freemocap`](../../specs/recorder.md#94-the-import-of-the-server-and-the-close-name-of-freemocap), [`specs/host-api.md#6-close-at-exit-u-q1129`](../../specs/host-api.md#6-close-at-exit-u-q1129), [`specs/windows-capture.md#12-failure-reporting-d40`](../../specs/windows-capture.md#12-failure-reporting-d40), [`tools/tests/test_product_imports_no_other_app.py`](../../tools/tests/test_product_imports_no_other_app.py), 2026-12-09 (commit to dom/absorb-pass; was accepted, 2026-12-09 (user, Q1396; commit to dom/decisions-q1382; was proposed, 2026-12-02 (agent))).

## Decision

The lane carries out [ADR-3M79](3M79-decisions-of-the-user-on-the-upstream-development-merge.md). The user did
not decide these choices:

1. **The merge.** `git merge -s ours --no-ff upstream/development` (`b8a2355e5`). The tree of the merge is the tree
   of its first parent. A plain merge gives 72 conflicts and adds 121 files again (the Rust parts and their tests).
2. **The real delta.** Our branch holds all of `sfn26` (`29eca818c`). So the new content of upstream is
   `git diff 29eca818c b8a2355e5`: 23 files. Nothing of it is taken, except the two ports of items 3 and 4:
   - `.github/workflows/test.yml`: Python 3.11 and 3.12, Node 22, a PortAudio step and `--no-sync`. Our workflow pins
     Python `3.13.18` and installs PortAudio already (section 4 of `AGENTS.md`).
   - `AGENTS.md`: a shorter text of upstream. Only the import rule is taken (Q1104). The rest names Rust,
     `RUST-BACKEND-DEVELOPMENT.md`, `docs/camera-group-tasks.md` and `frame_rates_equal`, which our branch does not
     have, or a workspace file that this repository does not hold. It was in `sfn26` already (item 6 of
     [ADR-6T78](6T78-choices-of-the-sfn26-integration.md)).
   - `references.bib`: the key `turbojpegErrorSeverity`. Only the Rust `jpeg.rs` cites it.
   - `skellycam-rust/Cargo.lock`, `Cargo.toml`, `README.md`, `build.rs`, `src/camera_group/jpeg.rs`: Rust (Q1100).
   - `websocket_server.py`, `opencv_camera_loop.py`, `opencv_camera_worker_method.py`, `recording_finalizer.py`:
     `# noqa: TC001` comments only. Our websocket server does not import those names. The other three files are
     gone on our branch.
   - `sequential_video_reader.py`, `video_filename.py`: the same `noqa` comments. Our files have them already.
   - `camera_group_ipc.py`: `failure_message` decodes with `errors="ignore"`. Our IPC has no byte array for the
     message (item 6).
   - `detect_microphone_devices.py`: the import of `sounddevice` on demand. Ported (item 3).
   - `audio_recorder.py`: the same import on demand. The file is gone on our branch (no audio before step 5b).
   - `test_camera_router.py`: the test of upstream imports `audio_recorder`. Our test replaces it (item 3).
   - `test_camera_startup_failures.py`: it tests the byte array of the message. Our file is gone (item 8 of
     ADR-6T78). `capture/test_camera_startup_failure.py` checks our UTF-8 bound.
   - `test_camera_startup_responsiveness.py`: a retry after a failed configuration, on the manager of upstream.
     `test_failed_group_cleanup_preserves_failure_and_allows_retry` holds the case for ours.
   - `test_native_camera_polling.py`: `_skellycam_rust` only.
   - `test_opencv_exposure_contract.py`: the DirectShow test was dropped by item 1 of ADR-6T78. Its new Linux case
     is item 5.
   - `test_references.py`: it lists Rust sources. Ours is `tools/tests/test_references.py`.
3. **PortAudio on demand (Q1099).** `get_available_microphones` imports `sounddevice` in its body. The test runs a
   child process with `sounddevice` made unimportable. The child imports `skellycam.__main__` and `skellycam.app`,
   makes the app and gets `/health` (no lifespan). A second test puts a fake `sounddevice` in `sys.modules` and
   detects its microphones. The tests are in `skellycam/tests/take_recorder/test_server_import.py`.
4. **The alias (Q1102).** `close_camera_groups = close_camera_groups_before_exit`, after the function. FreeMoCap
   calls `await close_camera_groups()` with no argument. Our function does not raise: it returns
   `{camera_id: error text}` ([ADR-241P](241P-choices-of-the-design-of-the-first-public-api-lane.md) item 6), and it
   stops a take through the take level. The function of upstream raised.
5. **The order of the OpenCV exposure on Linux.** Upstream sets auto exposure after the format. Our
   `apply_camera_configuration` sets it before the size and the FourCC. But the camera loop then calls
   `set_controls` with the exposure (`_set_start_controls`), and the OpenCV source sets auto exposure there on Linux
   and macOS. So the last call of an open is auto exposure. No test checks that order. No change is made.
6. **UTF-8.** A `CameraSetupFailure` goes whole through a `SimpleQueue` (pickle). Only the reason is cut, in UTF-8
   bytes, and it is decoded with `errors="ignore"`. The status JSON is ASCII (`json.dumps`). So no character is cut.
   A reason with a lone surrogate makes `encode("utf-8")` raise in `report_setup_failure` [NV that one occurs].
7. **The import rule (Q1104).** `tools/tests/test_product_imports_no_other_app.py` uses `imported()` of
   `test_tools_import_no_product.py`. `tools/check_other_systems.py` is about other OS and hardware, and it is kit
   text.
8. **Not changed.** The PortAudio steps of five workflows, their comment "The tests' conftest imports sounddevice",
   and `windows-capture.md` 15. After the port, no test imports `sounddevice` at collection. A change is a CI
   change, for its own PR.

## Reason

Each choice is the smallest change that obeys ADR-3M79 and keeps the tests green.
