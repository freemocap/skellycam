# Open work

This file holds the open work of the [decision log](README.md). Read the items that apply to your
task. Delete an item when its work is done. The PR that closes an item records the result.

- **Images in the camera media check**
  ([ADR-XT31](entries/XT31-kit-adoption-choices-camera-media-check-and-fills.md)): `tools/check_camera_media.py`
  must refuse a PNG, GIF, WebP or SVG file and allow a chart, diagram or UI screenshot by its path; today it only
  prints a reminder. Its docstring and the `commit-files` skill change with it.
- **The index limit** is 24,000 characters (ADR-XT31). It goes down again after the clean-up. In the clean-up, the
  user decides each `proposed` entry. Then the small choice entries of the agents merge into one entry for each step
  on the merged branch. If the index fills again, give the user the bigger restructurings of decision 4 of
  [ADR-N2NH](entries/N2NH-index-limit-24000-no-shortened-rows-and-binding-specs.md): one index for each module, or a
  move of the Rules text out of the index.
- **The clean-up of the log** ([ADR-16ZV](entries/16ZV-decisions-of-the-user-on-the-clean-up-of-the-decision-log-q1225-to-q1231.md), [ADR-4E1M](entries/4E1M-decisions-of-the-user-on-the-push-rule-and-on-kit-changes-q1232-q1233.md), [ADR-F6Y6](entries/F6Y6-decisions-of-the-user-on-the-counts-and-the-check-of-windows-capture-and-the-log-clean-up-q1355-to-q1363.md)). Not built: the consolidation entries for the
  API lists (rule 6); the move of the Proposed table to its own file (rule 7 ends decision 4 of ADR-N2NH for that
  table), through `tools/kit_sync.py propose`, after a `pull` of the newer kit; the kit text for rule 2. The kit
  session did not review the kit commits 5d041d8 and f143f41. Rule 7 waits for that review or a full index (Q1363).
  - Q1362: a later lane writes the missing sentences of the entries that the absorb documents nearly state, then
    absorbs them.
- **Q848** ([ADR-88HQ](entries/88HQ-decisions-of-the-user-on-q842-to-q856.md) item 7): `recording-files/conformance.md` of skellyspecs names a converter of
  skellycam in stage 1a. The skellyspecs session makes it name only skellysync. It has the exact change of the sentence
  (Q1511). This item is open until the change lands.
- **Phase 2 of the frame ring** ([ADR-50G8](entries/50G8-phase-2-frame-ring-spec.md), `specs/frame-ring.md`).
  - The BGR read at 1080p misses its target (p99 3.13 to 4.05 ms, target 3 ms). The user decided on 2026-11-19
    that the reader does not change in phase 2. A read into a reader buffer waits for the first BGR consumer.
  - Fact, 2026-11-18: the four-camera timing of step 2a ([evidence](evidence/four-camera-timing-of-step-2a-20261118.md)).
  - M4 and M8 of 11.3 come before a performance number is fixed. Open questions: section 13.
- **Phase 3 (Windows native capture)** ([ADR-2GS1](entries/2GS1-step-3a-choices-of-the-capture-code-and-its-fixes.md),
  `specs/windows-capture.md`).
  - Section 15 must name the macOS timing step (BM73 7); item 90 of section 18 is stale.
  - `skellycam/tests/reference_recordings/README.md` still names the deleted phase 2 loop tests (W8); it changes
    after the redaction decision of that file.
  - Step 3b (22): no test of the raw Media Foundation path; 22.5 not run. Quick Sync is [NV] elsewhere until a
    certify report (22.7). Q809: the 3c tests of `dom/3bc-tests` come later.
- **Review of 2026-12-08** ([ADR-7HA2](entries/7HA2-decisions-of-the-user-on-the-review-of-the-standalone-app-q1238-to-q1242.md),
  [ADR-AV1N](entries/AV1N-choices-of-the-preview-group-frame-lane.md)): the pause on one group frame (Q1242) and row k in a paused
  player (Q1261, ADR-JHK0; spec first) are deferred until the lockstep gate is removed (ADR-JHK0 rule 3); a spec and two built lanes wait on the local
  branches `dom/pause-*`. `websocket-protocol.mdx` of the docs site and its 3 copies still give
  camera message version 1. `decisions/scripts/measure_preview_m_prv.py` does not run with version 2.
  - Q938 ([ADR-6PJ2](entries/6PJ2-decisions-of-the-user-on-q929-to-q941.md) item 10), test first: build 22.7 item 5
    (`works` false, one WARNING); T-CAP-175 changes.
  - Phase 8 puts Quick Sync back in live capture
    ([ADR-QT8V](entries/QT8V-decisions-of-the-user-on-quick-sync-out-of-live-capture.md)) and restates the pairing
    rule of `host-api.md` 5 with a test (Q1153).
  - Q949 ([ADR-318R](entries/318R-decisions-of-the-user-on-q942-to-q955.md) item 8), a small lane, test first: a
    camera loop keeps a failure that the stall watch already wrote.
  - Q948: a native speaker reviews the note and the size error line in es, zh-CN and ar before a release (22.2).
- **Support virtual cameras.** Detection shows a virtual camera with `virtual=True`; a request that names it gets
  HTTP 422 ([ADR-PDD3](entries/PDD3-decisions-of-the-user-on-items-65-to-78-and-the-3a-review.md) W5). A later task
  makes it selectable.
- **Phase 5 step 5a (the new recorder)** ([ADR-P98T](entries/P98T-step-5a-choices-of-the-recorder-and-its-connection.md),
  `specs/recorder.md`): T-REC-STALL on a slow disk (USB, spinning) on the user's hardware; the D3 detection on
  Linux and macOS. Next: the take in the new player and in Blender.
- **Phase 6a (the canvas player)** ([ADR-4D94](entries/4D94-step-6a-choices-of-the-canvas-player.md),
  `specs/player.md`).
  - The recorder spec needs one sentence for a `camera_dead` detail that does not parse (item 4 of ADR-1ACK).
  - Owed to `player.md` 4.1 (Q851): a `.gitignore` exception for `skellycam-ui/src/player/` that wins over the
    later `index.ts` lines.
  - `player.md` lacks about 30 rules of ADR-4D94 (4MJ4 names, 1ACK 7, 9 to 18, 5FBS 12); then absorb it.
- **Order of work** ([ADR-J83M](entries/J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md) rule 1): step 3c items 1 and 2; the same frame at a pause; phase 7; phase 6 (the v1
  reader; audio waits); step 5c; step 5d. The 60 fps lane (`camera-requests.md` 2.4) runs beside them (ADR-JHK0 rule 7).
- **Step 6c part 1 (v1 playback)** (`specs/player-legacy.md`;
  [ADR-2Z2D](entries/2Z2D-answers-of-the-owner-q800-to-q803-and-acceptance-of-the-v1-playback-spec.md)). Open:
  skellycam moves its skellyspecs pin `fd41818e4` (2.1) to `2594a67b8` of the skellyspecs main, which holds the rules, and changes its citations by
  [skellyspecs ADR-Z89M](https://github.com/domisjustanumber/skellyspecs/blob/2594a67b8b790b9c4ff13087f71b742570b1124a/decisions/entries/Z89M-new-ids-for-the-v1-camera-file-rules.md):
  SFF-896 to SFF-903 become SFF-899 to SFF-906, and SFT-774 to SFT-778 become SFT-775 to SFT-779;
  outside the player, the Origin and Host checks for `/connect` and the other routes (Q748); later, the Dependabot entries, the upstream watch and its fork settings (10, Q767); the owner decides the
  patent position (Q733); the full reader result and the conformance run of the JavaScript reader (L2 of
  [ADR-4HNY](entries/4HNY-missing-frames-m1-to-m10-and-player-decisions-l1-to-l8.md)).
- **Option B for the take files of the player** (Y2 of [ADR-J2BQ](entries/J2BQ-phase-6-player-decisions-y1-to-y7.md)):
  `specs/player.md` 14.4 states the work and the measured gap.
- **The `sfn26` integration** ([ADR-6T78](entries/6T78-choices-of-the-sfn26-integration.md)): the DirectShow open
  order (item 1) waits for a camera check; the UI does not show the `start_failure` warning item. Not verified: real
  cameras, Linux, macOS, the installer build.
- **The certify run of skellycam** (`specs/certify.md`). Open: the `not-run` `not-built` checks (status line); [NV]
  of 10.8.
  - Format 1.11.0 (spec 3.7, [ADR-TGD0](entries/TGD0-choices-of-the-format-1-11-0-lane.md)): not built:
    `package.dependencies`. Not checked: C 5.6 and C 5.8
    for each check. The owner decides.
  - The schema 1.13.0-alpha.2 waits for the failure facts in `facts` (Q1553, spec 3.9,
    [ADR-PAV7](entries/PAV7-choices-of-the-camera-model-by-usb-id-and-product-text.md)).
  - The skellycertify contract must learn `opencv_checks`. Its owner has the request, and the request is open (Q1511).
    FreeMoCap gives the argument now (freemocap ADR-Z7EQ)
    ([ADR-V87Y](entries/V87Y-decisions-of-the-user-the-opencv-block-of-certify-runs-only-on-request-q1221-to-q1224.md)).
- **Linux CI** ([ADR-X9DC](entries/X9DC-choices-of-the-collect-of-the-ended-certify-children.md)). Not verified until a CI run [NV]: the
  collect of `specs/certify.md` 2.1.1 (22.2 there), one browser worker, the test fixes of 58a1ecea7.
- **Camera names of 9.4** ([ADR-4P4M](entries/4P4M-decisions-of-the-user-on-the-camera-name-filter-q1202-to-q1205.md),
  [ADR-51AH](entries/51AH-choices-of-the-camera-name-filter-lane.md)). Open: the record-only check
  `<label>:firmware-text` (the [NV] firmware read on each system); `name_usb` and `details.cameras` (T-CERT-95);
  T-CERT-146 needs the contract file in the tests.
- **Git in a source checkout and the tree rule** (spec 3.5.16; [ADR-Y80S](entries/Y80S-decisions-of-the-user-on-the-tree-rule.md),
  [ADR-QW2Z](entries/QW2Z-choices-of-the-certify-git-identity-and-tree-rule-spec.md) and
  [ADR-F1AB](entries/F1AB-choices-of-the-untracked-gitignore-lane.md)).
  Owed outside: `freemocap/skellycam` (Q1196), `package.tree_rule` (Q1193); freemocap takes the kit units;
  freemocap, skellyforge, skellysync, skellylogs take the line-ends block (Q1188); the other sibling repos wait
  (Q1190). Here: tester steps in the docs (Q1185). [NV]: 3.5.16.
- **Certify test lane** ([ADR-ZRA6](entries/ZRA6-choices-of-the-certify-test-lane.md)). Q821, for the self-check
  lane (Q48), test first: the product key `rate_luma_mean` (3.5.15 P5), and why certify gets no diagnostics dict of
  a camera that fails its start-up rate check; then T-CERT-09 (a strict `xfail`) passes. The run parts of T-CERT-23
  (Auto checks of `full`) and T-CERT-121 (`details.cameras`) wait for that code. T-CERT-32 runs on Windows only
  until phase 7 (Q777). The frozen case of T-CERT-18 waits for T-CERT-90 on a real build (ZRA6 item 14).
- **Certify for freemocap** ([ADR-CQ2X](entries/CQ2X-decisions-of-the-user-on-the-overlaps-with-freemocap.md),
  [ADR-13BB](entries/13BB-decisions-of-the-user-on-the-dark-rule-the-light-data-and-the-phase-7-items.md)). The Q772
  lane takes `is_model_checked`, the progress state, `CameraGroup.create_without_cameras` (freemocap names the
  attributes; it waits for the close path of `CameraGroup`), the dark rule (T-CERT-09, 13, 23) and the light data.
  The privacy list moves into the contract (its owner). The `fork` of freemocap's certify child: Linux review of
  ADR-T34M.
- **Decided 2026-11-21, not built**
  ([ADR-TFD7](entries/TFD7-search-limit-stop-rate-median-role-flag-and-restore-after-a-failed-loop.md)): a role
  flag in place of the `parent_process()` guards.
- **Capture timings** ([`specs/capture-timings.md`](../specs/capture-timings.md) steps 1 to 6 and 8 built;
  [ADR-JFG4](entries/JFG4-choices-of-the-capture-timings-build.md)). Open: the timed test
  `test_process_workers.py` (an OK of the user first); M-TIM-1 on the user's hardware (step 7).
- **Later work.** The FreeMoCap display comes after FreeMoCap moves to the frame-ring API
  ([ADR-MX8V](entries/MX8V-decisions-of-the-user-on-capture-timings.md)). Q955
  ([ADR-318R](entries/318R-decisions-of-the-user-on-q942-to-q955.md) item 14): the "not to start" list of Q916 (also
  the tile resize of Q904) stays closed until the user has looked at Q942 to Q955 and tried the app by hand; he
  says which item opens first.
- **Deferred by the user (2026-11-23).** At 60 fps the exposure search never tries a value longer than the frame
  period. The product switches low light compensation off after each open.
- **Fix lane 4 follow-ups** ([ADR-HQE5](entries/HQE5-choices-of-fix-lane-4.md)).
  - FreeMoCap reads `framerate_stats.median` of the old `*_stats.json`, not the stop response; a reader of new takes
    must use `mean_framerate` (Q609).
  - macOS: `spawn`, the skip guard and the pace steps run only by hand, not in its CI jobs
    ([ADR-N14T](entries/N14T-decisions-of-the-user-on-the-ci-review-of-2026-11-25.md)).
  - FreeMoCap on Linux ([ADR-T34M](entries/T34M-decision-of-the-user-on-the-start-method-of-camera-processes.md)):
    FreeMoCap on Linux must set `spawn` (Q1400,
    [ADR-2BWG](entries/2BWG-decisions-of-the-user-of-2026-12-09-q1382-to-q1403.md)); the freemocap session makes the
    change. Until then FreeMoCap on Linux opens no camera: skellycam refuses its method `fork` (`start-method-fork`, `unix-capture.md` 4.12). A candidate, not verified on Linux:
    `multiprocessing.set_start_method("spawn")` at the top of `freemocap/__main__.py`, before
    `create_websocket_log_queue()`.
- **Fix lane 5 follow-ups** ([ADR-DC43](entries/DC43-choices-of-fix-lane-5.md)): Windows Server `os.label`
  `Windows 2025Server 24H2` [NV]; `stop_after_frame=200` tests that wait for `ready` have the risk of T-UNX-95.
- **Fix lane 7 follow-ups** ([ADR-R394](entries/R394-choices-of-fix-lane-7.md)): macOS [NV]: the runner's open-file
  limit, and that its errors came from this leak; a run of the macOS jobs by hand tells.
- **The CI lane** ([ADR-C47T](entries/C47T-choices-of-the-ci-lane.md)). Q953
  ([ADR-318R](entries/318R-decisions-of-the-user-on-q942-to-q955.md) item 12), one CI lane: fix the type error of
  `vite.config.ts` and type-check it; the player's own type check; a 1920 x 1080 virtual screen for the Linux player
  job. Also: no tsconfig type-checks `electron/main/services/tests/`; no CI path has a space.
- **Exclusive access** ([ADR-5PAR](entries/5PAR-decisions-of-the-user-on-the-control-read-the-holder-and-the-exclusive-access-drafts.md)):
  the Windows lane writes the failing tests of `windows-capture.md` 21, then the code; Linux and macOS come with
  phase 7. Owed: `camera_shared` and `camera_control_changed` in `recorder.md` 6.6 and the skellyspecs format; three
  warnings in `camera-requests.md` 1.5; the line before a take in `preview-4b.md`; a contract field
  `details.before_run`.
- **Shutdown and UI messages** ([ADR-9V4Y](entries/9V4Y-decisions-of-the-user-on-the-shutdown-lane-q924-to-q928.md)):
  the user tries the two boxes of `recorder.md` 9.2 by hand. Q926, another lane: in skellylogs,
  `_cleanup_log_queue` cancels the join of the log queue in place of the join (a branch there; no push without a
  yes). The request is not sent to skellylogs yet (Q1511). The start with no output limit (`recorder.md` 9.3,
  ADR-YR3G, ADR-D6YZ): the user tries the packaged Windows app (Q975). Q990 (ADR-XJA8), test first: a second close of one camera group does nothing (today `ValueError`).
- **Docs** (Q951, [ADR-318R](entries/318R-decisions-of-the-user-on-q942-to-q955.md) item 10): `preview-4b.md` 5.9
  states the work of Q951.
  `docs/core/generic-usb-cameras.mdx` and the technical pages of skellycam-docs still describe OpenCV; Media
  Foundation is the Windows default, with the translations (ADR-EK5S item 7).
- **Recently opened folders**
  ([ADR-8J08](entries/8J08-decisions-of-the-user-on-the-recently-opened-take-folders.md)): `player.md` 5.10
  ("Tests") states the checks by hand that are open.
- **The user decides** these UI gaps: Q1092 ([ADR-60YZ](entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)
  item 9): a dismissed "Connecting..." box stays hidden when the state turns to "Service Unavailable". Q1079
  ([ADR-0YV1](entries/0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md)): the list drops the row of a camera
  that Detect no longer finds while cameras are open; does the row stay, "shown unticked"?
- **Lane C** ([ADR-13D4](entries/13D4-choices-of-the-hot-plug-lane.md)): the user plugs a camera in
  and out. Hung camera design: [ADR-K9S3](entries/K9S3-choices-of-the-hung-camera-design-lane.md). [NV]: the
  removal link is the Media Foundation link (`windows-capture.md` 7.6 item 18); `system:camera-links` tells. Q1173
  ([ADR-15CJ](entries/15CJ-decision-of-the-user-the-fall-back-watch-restarts-no-camera.md)): the fall-back watch
  restarts no camera; a safe restart must take `detect_lock`, after a design review.
- **Leaked heartbeat threads** ([ADR-2S74](entries/2S74-choices-of-the-flaky-tests-lane.md)): four `TestWorkerRegistry`
  tests leave a `WorkerRegistry` running. The user decides on a fix.
- **The tile draw callback** ([ADR-ASB7](entries/ASB7-choices-of-the-tile-draw-callback-lane.md)): T-PLAY-106 ran one time on
  2026-12-08 (callback p95 0.2 ms, 8 tiles at 1080p; not a quiet machine); its numbers are in no tracked file.
  Open: item 6 (`capture-timings.md` 7) and `rotationCwDeg` (`player.md` 8.3).
- **The shared packages** ([ADR-8YD2](entries/8YD2-decisions-of-the-user-on-the-shared-packages.md)):
  `shared-packages.md` 9 and 10. Q1443 and Q1450
  ([ADR-KMJ3](entries/KMJ3-player-module-for-freemocap-q1443-to-q1450.md)): `player.md` 4.5.
- **Answers of 2026-12-10** ([ADR-M778](entries/M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md)).
  - Q1504: the focus step of certify `full` made no write on the C930e (sharpness 70, floor 100). When the user is at
    the machine, run it again for the C930e, with a page of text or a textured object in front of the camera.
  - Q1505: a study that only reads looks for the causes of the other fails of the real-camera run. Delete this item when
    the user has its result and each fix that the user wants has its own item.
  - Q1508: two of the four unused images, `close_icon_icon.svg` and `reset_icon.svg`, are still here. They are shared
    files of FreeMoCap (`skellycam-ui/style-copy.toml`), so FreeMoCap must delete them first.
  - After the end-to-end test of the user, minor (Q1485): a host setting for the folder of the camera restore store.
- **A cancelled full run** ([ADR-6NQA](entries/6NQA-choices-of-the-build-of-the-certify-auto-focus-step.md)): its
  summary has a `gate` whose row is `not-run` `cancelled`, so the validator refuses the report (since before 2c11faeb0).
  Own lane; then the skip in `test_certify_focus_stops.py` goes.
- **A reopen and a live change result that the loop did not read** ([ADR-9K4F](entries/9K4F-a-reopen-ends-the-rate-check.md)):
  `_check_updates` reads the settings request before `signals`, and each open drops `signals`. A request with `focus:
  None` or `gain: None` then keeps the focus or gain from before the dropped result, and a later live change result can
  put back the rotation of an earlier request. Read `signals` first; a test must fail first.
