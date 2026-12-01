# C8DD — Decisions of the user on the test layout moves, Q995 to Q999 and Q1009 to Q1030

**Status:** absorbed into [`AGENTS.md#test-layout`](../../AGENTS.md#test-layout), 2026-12-01 (commit to dom/test-layout-moves; was
accepted, 2026-12-01 (user, Q995 to Q999 and Q1009 to Q1030, relayed by the supervisor; commit to
dom/test-layout-moves)).

## Decision

The user wrote on 2026-11-30: "Agree to Q995-Q1003". He wrote on 2026-12-01: "Agree to Q1009-Q1030". A "yes"
accepts the recommendation of each question. Q1000 to Q1004 are in
[ADR-Y6HZ](Y6HZ-decisions-of-the-user-on-q1000-q1001-q1003.md),
[ADR-QM1F](QM1F-decision-of-the-user-on-the-bound-of-the-trip-during-a-take.md) and
[ADR-G16H](G16H-decision-of-the-user-on-q1004.md). Q1012 to Q1030 are the questions of the move plan of the
supervisor, in the order of the plan. The rule is in [ADR-AT2R](AT2R-decision-of-the-user-on-the-test-layout-q994.md).

1. **Q995.** [ADR-PJH3](PJH3-choices-of-the-test-layout-rule-lane.md) is accepted.
2. **Q996.** In `skellycam-ui/`, `tests/bench/`, `tests/harness/` and `tests/fixtures/` stay. They are support
   folders and hold no test files. One sentence in the rule says so.
3. **Q997.** `skellycam/tests/mocks/` is a support folder. `skellycam/tests/reference_recordings/` is the subject
   folder of its reader spec. The marker `real_data` gives the condition.
4. **Q998.** `skellycam-ui/e2e/example.spec.ts` is upstream sample code. It is deleted.
   `skellycam-ui/tests/graceful-python-shutdown.test.mjs` moves to `electron/main/services/tests/unit/`.
5. **Q999.** The marker `hardware` is removed from `pyproject.toml`. No test uses it. `camera_hardware` is the
   marker in use.
6. **Q1009.** [ADR-JY8E](JY8E-choices-of-the-bound-of-the-trip-during-a-take.md) is accepted.
7. **Q1010.** [ADR-EZT1](EZT1-the-gate-test-counts-rows-not-source-frames.md) is accepted.
8. **Q1011.** [ADR-ER2R](ER2R-choices-of-the-ring-head-store-lane.md) is accepted.
9. **Q1012 to Q1019, Q1021.** The loose test files of `skellycam/tests/` go to these subject folders:

   | Folder | Files |
   |---|---|
   | `capture/` | `test_camera_config.py`, `test_camera_config_extended.py` (Q1012), `test_timestamps_and_framerate.py` (Q1017), and the files that a capture spec owns: `test_camera_control_contract.py`, `test_camera_router.py`, `test_camera_shutdown.py`, `test_camera_startup_failure.py`, `test_usb_connection.py`, `test_utf8_console.py` |
   | `camera_group/` (new) | `test_camera_group_manager.py`, `test_camera_orchestrator.py`, `test_camera_start_failure.py`, `test_camera_startup_responsiveness.py`, `test_hardware_regressions.py`, `test_pubsub.py`, `test_recording_shutdown_safety.py`, `test_worker_isolation.py`, `test_worker_lifecycle.py` (Q1013) |
   | `server/` (new) | `test_health.py`, `test_shutdown.py`, `test_request_logging.py` (Q1014) |
   | `take_recorder/` | `test_second_ctrl_c_handler.py` (Q1015), `test_entry_point.py`, `test_server_exit.py` (Q1019) |
   | `playback/` (new) | `test_playback.py`, `test_sequential_video_reader.py`, `test_recording_metadata.py`, `test_recording_timing_reader.py`, `test_video_associations.py`, `test_video_copy_plan.py`, `test_video_derivation.py`, `test_video_file_metadata.py`, `test_browser_stream.py` (Q1016) |
   | `preview/` | `test_websocket.py`, `test_websocket_compression.py`, `test_websocket_internals.py` (their specs) |
   | `frame_ring/` | `test_frontend_payload_and_recording.py` (Q1021) |
   | `tools/tests/` | `test_references.py` (Q1018): it needs only pytest |

10. **Q1020.** `test_pace_marker.py` stays directly in `skellycam/tests/`. It checks each folder and each workflow.
11. **Q1022.** `skip_guard.py`, `pace.py` and `old_video_writer.py` stay directly in `skellycam/tests/`.
    `server_exit_child.py` moves with `test_server_exit.py`, and `browser_stream_server.py` moves with
    `test_browser_stream.py`.
12. **Q1023.** Each new folder (`camera_group/`, `server/`, `playback/`) gets an empty `__init__.py`.
13. **Q1024.** This sentence goes into the test layout rule of `AGENTS.md`: "Support folders hold helpers, not a
    subject: `tests/bench/`, `tests/harness/` and `tests/fixtures/` in `skellycam-ui/`, and
    `skellycam/tests/mocks/`; the files directly in `skellycam/tests/` (`conftest.py`, `pace.py`,
    `skip_guard.py`, `old_video_writer.py`, `test_pace_marker.py`) serve the whole suite."
14. **Q1025.** The tests of the store slices go to one `tests/unit/` for each slice: `cameras/`, `recording/`, and
    `slices/` for `error-detail.test.ts`.
15. **Q1026.** The host page `src/components/playback/tests/host/` moves to `tests/harness/host/`.
16. **Q1027.** `camera-messages.json` moves to `src/services/server/preview/tests/fixtures/`.
17. **Q1028.** With `e2e/example.spec.ts`, these are deleted too: `e2e/screenshots/example.png`,
    `playwright.config.ts`, the scripts `pree2e` and `e2e`, and `"e2e"` in `tsconfig.tests.json`.
18. **Q1029.** The task `test-camera-lifecycle` of `pyproject.toml` no longer names
    `reference_recordings/test_camera_loop_failures.py`. That file does not exist.
19. **Q1030.** The development page of the docs gets the new test paths, the new test tree and no `npm run e2e`
    line, in the four languages.

The other UI moves of AT2R had no question: `take-route.test.ts` to `tests/unit/`, the two host specs to
`tests/browser/`, and the tests of `electron/main/services/tests/` with `big-output-child.mjs` to `tests/unit/`.

## Reason

The words of the user, above.

## Open work

[open-work.md](../open-work.md)
