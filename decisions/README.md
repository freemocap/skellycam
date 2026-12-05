# Decision log

This log records the technical decisions of SkellyCam, with their reasons and evidence. Read this
file and [open-work.md](open-work.md) before you change the code, the CI or the agent instructions. The
[Rules](#rules) tell you which entries to read
([ADR-0001](entries/0001-decision-log-agents-md-and-private-data.md)).

Each entry gives the decision, its reason, the evidence (when there is evidence), the alternatives
rejected and a "Not repeated" section for pitfalls already found. When a decision changes, add a new
entry that supersedes the old entry in full. The body of a decided entry changes only by the edits
that the skill [`change-decision-log`](../.claude/skills/change-decision-log/SKILL.md) allows. To write an entry,
load that skill and use [template.md](template.md).

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [0001](entries/0001-decision-log-agents-md-and-private-data.md) | Decision log and its rules; `AGENTS.md` files hold the instructions; `plans/` is local; no private data | accepted |
| [2S1P](entries/2S1P-bootstrap-answers-with-binding-specs.md) | Answers to the bootstrap questions of the kit adoption; supersedes S222: the specs in `specs/` are normative (item 4) | accepted |
| [N2NH](entries/N2NH-index-limit-24000-no-shortened-rows-and-binding-specs.md) | Index limit 24,000 characters until the clean-up; no agent shortens the row of an entry it did not write; specs are binding | accepted |
| [9G2W](entries/9G2W-python-api-of-the-frame-ring-as-the-2a-tests-assume-it.md) | Python API of the frame ring, as the 2a tests assume it; clarifications, corrections and decisions on the 2a code (items 52 to 67) | accepted |
| [5MYA](entries/5MYA-python-api-of-the-bgr-ring-and-the-decode-stage-as-the-2b-tests-assume-it.md) | Python API of the BGR ring and the decode stage, as the 2b tests assume it | accepted |
| [467Z](entries/467Z-step-2b-self-check-stop-opencv-threads-and-yuv-conversion.md) | Step 2b: no BGR self-check log, `stop()` drops and counts a waiting frame, `cv2.setNumThreads(1)` in each camera process, default YUY2 and NV12 conversion | accepted |
| [E817](entries/E817-choices-of-the-2b-code.md) | Choices of the 2b code: `bgr` on the JPEG creator, `set_skipped_count`, `None` payload for a flagged BGR frame, no libjpeg limit on Windows until phase 3 | accepted |
| [CE8C](entries/CE8C-count-line-of-the-bgr-ring-at-the-stop-of-the-decode-stage.md) | `DecodeStage.stop()` logs one count line for its BGR ring: frames committed, skipped, decode errors | accepted |
| [HP7D](entries/HP7D-python-api-of-capture-as-the-3a-tests-assume-it.md) | Python API of capture, as the 3a tests assume it: names, seams for fake sources and a virtual clock, log line forms | accepted |
| [C6DE](entries/C6DE-stall-as-no-progress-limits-and-no-fat-disk.md) | Recorder decisions D1 to D3: a stall is no writer progress for the limit; 3 s and 10 s stay as starting values; no take on a FAT disk | accepted |
| [JMS0](entries/JMS0-review-decisions.md) | Connection review: frame count, error end, start wait, failed start, stall watch, gap detail, hang rule, exposure, allow-lists, dead server, summary rate | accepted |
| [EQY4](entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md) | Base the work on upstream `sfn26`: keep our camera layer and recorder, remove each Rust part, four ports, PRs to upstream `development` | accepted |
| [GVC0](entries/GVC0-certify-decisions-of-the-user.md) | Certify run of skellycam: levels, quick camera checks and 3 s take, camera summary list, rules that hold everywhere, fake cameras, functions, draft 1 answers | accepted |
| [2GS1](entries/2GS1-step-3a-choices-of-the-capture-code-and-its-fixes.md) | Supersedes S6HT, MA22, 6EKB, 037V, BM73, R60B, FTC3: step 3a choices; virtual by link; macOS timing step; loop, source, review and CI fixes | accepted |
| [68JT](entries/68JT-step-4a-choices-of-the-preview-sender.md) | Supersedes 162X, 24FZ, MZ02: step 4a choices of the preview sender; spec section 13 items, Python API of the 4a tests, code choices | accepted |
| [70WD](entries/70WD-failing-tests-of-step-4b-and-the-names-they-assume.md) | The failing tests of step 4b (T-PRV-25 to 53, T-PLAY-37, T-PLAY-44): the TypeScript names they assume, the split of T-PRV-26, the helpers | accepted |
| [P98T](entries/P98T-step-5a-choices-of-the-recorder-and-its-connection.md) | Supersedes Q03C, QEQ8, T24F, YNM2, P5VE: step 5a recorder and connection choices; F-1 to F-10 as one request; 15 s writer limit | accepted |
| [4D94](entries/4D94-step-6a-choices-of-the-canvas-player.md) | Supersedes 4K7V, 4MJ4, 1ACK, 5FBS: step 6a player choices; picked folders only for the app run, no list file; test names; review fixes | accepted |
| [XT31](entries/XT31-kit-adoption-choices-camera-media-check-and-fills.md) | Supersedes NMM1, 4A7H: kit adoption choices; the media check refuses PNG, GIF, WebP, SVG with an allow by path; index limit 24,000 | accepted |
| [6T78](entries/6T78-choices-of-the-sfn26-integration.md) | Choices of the `sfn26` integration: OpenCV helpers stay ours, kept and dropped items, forms of the four ports, Rust removal | accepted |
| [X1T8](entries/X1T8-two-way-kit-sync-adoption.md) | Two-way kit sync: skellycam is the pilot; values in `kit.toml`; Python 3.13; the winners of 19 differences; CI runs only `check`; kit uv | accepted |
| [0AMX](entries/0AMX-propose-from-skellycam-and-review-in-the-kit.md) | Q657: a skellycam agent runs `propose`; the kit session reviews and commits the result in its own repository | accepted |
| [4CAF](entries/4CAF-choices-of-the-close-of-the-queues-of-a-group.md) | Choices of fix lane 8: a closed group closes its queues and leaves the pubsub registry (windows-capture.md 5.9, T-CAP-114) | accepted |
| [JC4X](entries/JC4X-choices-of-the-gate-probe-of-a-second-app-on-the-test-clock.md) | Choices of fix lane 8: a second app of one test wraps the product gate probe, so `shut` never calls the test clock (T-UNX-98 stuck thread) | accepted |
| [GZS7](entries/GZS7-decisions-of-the-user-on-the-capture-timings-build-and-the-merge-order.md) | Q837 to Q841, Q814 to Q816: capture timings choices (first summary, read budget, rounding, send lock); merge order; clean-up lane; test branches | accepted |
| [ZEX9](entries/ZEX9-decisions-of-the-user-on-the-housekeeping-of-2026-11-25.md) | Q729 to Q732, Q751: untrack 65 media files of `dom/research`, trim plan section 15, push two branches, delete the H.264 temp files | accepted |
| [N6X6](entries/N6X6-decisions-of-the-user-on-the-build-lanes-of-2026-11-25.md) | Q750, Q772, Q775, Q776, Q780: three build lanes, two certify lanes, quick tests only around fix lane 7; ask before performance tests | accepted |
| [6YGH](entries/6YGH-acceptance-of-the-as-built-choices-of-fix-lanes-4-and-5-and-of-certify.md) | Q752 to Q757, Q759 to Q762, Q770: HQE5 Q-A to Q-C, DC43 1 to 4, KY81 rest, items of 8CP7 and FC1C accepted as built | accepted |
| [ZRA6](entries/ZRA6-choices-of-the-certify-test-lane.md) | Certify test lane (Q772, Q773, Q775): `no-frame`, the dark rule as pure functions, `bad-output`, `exit_code` of a crash, the native choice, Q624 names | accepted |
| [A56K](entries/A56K-choices-of-the-v1-playback-spec.md) | Draft `specs/player-legacy.md` rev. 5, T-LEG-01 to 72: WebCodecs route and WASM fallback, frame table and seek rules, locked play, decoder build, Dependabot | accepted |
| [PA3A](entries/PA3A-decision-of-the-user-on-the-test-workflow-on-dom-integration.md) | "Yes": `test.yml` runs on each push to `dom/integration`: ruff, the test suite and the UI typecheck | accepted |
| [QF7V](entries/QF7V-choices-of-the-test-workflow-on-dom-integration.md) | Choices of the push run of `test.yml`: no run for log-only pushes, no macOS job on a push, pinned labels, PortAudio, no `capture_local`, no fail-fast, 60 min | accepted |
| [88HQ](entries/88HQ-decisions-of-the-user-on-q842-to-q856.md) | Q842 to Q856: J1HD and TYH0 accepted, the stall watch at 2 s, the player label and picked folders, absorb sentences, N72V, push rule | accepted |
| [8MTY](entries/8MTY-answers-v1-to-v7-of-the-user-to-the-3b-and-3c-tests.md) | Answers V1 to V7: `capture_modes` in 3b, auto rate of a raw format, `jpeg_encoder`, OpenCV parity, range tests | accepted |
| [9V4Y](entries/9V4Y-decisions-of-the-user-on-the-shutdown-lane-q924-to-q928.md) | Q924 to Q928: the shutdown lane's choices; no Electron bound; skellylogs fix; "port in use" in the UI; shield first, then the limit | accepted |
| [C47T](entries/C47T-choices-of-the-ci-lane.md) | Choices of the CI lane: uv from `doc-checks.yml`, `test_workflows.py`, `tsconfig.tests.json`, one type fix, uv steps in `player.yml`, D: drive try | accepted |
| [6PJ2](entries/6PJ2-decisions-of-the-user-on-q929-to-q941.md) | Q929 to Q941: merge and push rule; Q931 pace split; Q934 a second Ctrl-C; Q938 Quick Sync hang; VTW3, KXQ9, 4W3H accepted; 8CP7 absorbed | accepted |
| [318R](entries/318R-decisions-of-the-user-on-q942-to-q955.md) | Q942 to Q955: SKZ8, W3VD, FP47, CM9S, C47T and WP77 (in part) accepted; three locales; Q950 marks; later lanes; Q946 open | accepted |
| [0YV1](entries/0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md) | Q1077 to Q1081: ticks as events and the last tick wins, a failed camera never reopened by a tick, Detect while open, 4 places, the warning line | accepted |
| [XJB0](entries/XJB0-choices-of-the-slow-flag-lane.md) | Choices of the slow flag lane: the attribute `counts_delivered_frames`, each OS, the search with no verdict, the line of 10.7, no UI change, the pull fake | accepted |
| [3M79](entries/3M79-decisions-of-the-user-on-the-upstream-development-merge.md) | Q1098 to Q1104: merge upstream `development` to our side; port PortAudio on demand; no Rust; only the `close_camera_groups` alias; the import rule | accepted |
| [7YBD](entries/7YBD-decisions-of-the-user-on-the-first-public-api-lane.md) | Q1129 to Q1133, Q1139 to Q1142, Q1151 to Q1153, Q1106 to Q1108: close result, first group frame, ring generation, probe pattern, ring failures, no T-CAP-226 | accepted |
| [V7TV](entries/V7TV-decisions-of-the-user-on-the-name-of-the-product-branch.md) | Q1094 to Q1097, Q1134: the product branch is `dom/native-jpeg` in the main folder; `dom/integration` retired; old entries keep their mentions | accepted |

### Proposed

These entries wait for a decision of the user. Section is the section or area of the change, or
`none`.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [Y6F6](entries/Y6F6-camera-request-choices.md) | Choices A1 to A23 of `specs/camera-requests.md`: search limits, held value, endpoint and texts, slow-camera texts, 60 fps check, fall back, `usb_link` | none | proposed |
| [4Z7T](entries/4Z7T-choices-after-the-search-at-each-open.md) | Choices B1 to B21 after the search at each open: order and limits of an open, held value, state route, search count, manager call | none | proposed |
| [AT04](entries/AT04-choices-of-the-linux-and-macos-capture-spec.md) | Spec `specs/unix-capture.md`, tests T-UNX: stdlib V4L2, PyObjC 13.0, identity, exposure map, controls, JPEG fallback, failure codes, diagnostics | `skellycam.core.camera.capture` | proposed |
| [FC1C](entries/FC1C-choices-of-the-spec-integration.md) | Spec integration choices: hash set, route results, no record in certify, model turn-on, waits, steps, quick order, take error state | none | proposed |
| [F8C0](entries/F8C0-third-review-choices.md) | Choices of the third review fixes: start and stop with no lost take, no stop pause, exit through the take level, Ctrl-C, dead-server end, summary rate | `recorder` | proposed |
| [AC5B](entries/AC5B-choices-of-the-third-consistency-check.md) | Choices of the third spec check: loop-pass stall counter, diagnostics message, code table, warning owners, apply wait, search reason, `ended_take_summary` | none | proposed |
| [Q2NY](entries/Q2NY-choices-of-code-step-2.md) | Choices of code step 2: stall watch at 3 s (Q850: 2 s) and off in the pause, diagnostics topic and close dict, no OpenCV restore, no restore after a failure | none | proposed |
| [GEH0](entries/GEH0-choices-of-code-step-3.md) | Choices of code step 3: `not_streaming`, held value through the status, search flag, exposure range (`no-value-in-range`), 409 and 422 rules | none | proposed |
| [QJH6](entries/QJH6-choices-of-the-fix-lane.md) | Choices of the fix lane: held value at the nearest search value, `cameras_left_out`, status locks, failed start keeps the summary, OpenCV mode FOURCC | none | proposed |
| [Z7F3](entries/Z7F3-choices-of-fix-lane-3.md) | Choices of fix lane 3: restore record within one step, retry list, restore after a failure, one group creation, Media Foundation clock, median rate | none | proposed |
| [3SRX](entries/3SRX-choices-of-the-kit-sync-pilot.md) | Choices of the kit sync pilot: open-work clean-up, markers, `--replace`, Q655 value, other-systems values, uv pins in round 3, LF line ends | none | proposed |
| [0Z6Q](entries/0Z6Q-choices-of-the-certify-report-shape-build.md) | Certify build choices: B1 rows, failure facts, `total`, `not-reached`, named checks, `live-at-close` and its reasons, the build file in each build | `certify` | proposed |
| [HQE5](entries/HQE5-choices-of-fix-lane-4.md) | Choices of fix lane 4: spawn on Linux, skip guard, slow-stop gap, pace steps, restore file by hashed key, take rate sum over sum | none | proposed |
| [6RVC](entries/6RVC-choices-of-the-first-propose.md) | Choices of the first propose (other-systems rule): no entry citation in the units, hook place, a test moves, `--fill` and `--literal` | none | proposed |
| [0R76](entries/0R76-choices-of-the-exact-skip-after-a-live-change.md) | Choices of the exact skip after a live change and a search: anchors, the time-out anchor, replay of 1024 taken frames, limits | `skellycam.core.camera.capture` | proposed |
| [B7YV](entries/B7YV-choices-of-fix-lane-6.md) | Choices of fix lane 6: one run for the two halves, nominal values and loose checks, T-PRV-54, loop threads on the test clock, T-CAP-86 diagnostics | none | proposed |
| [7GC1](entries/7GC1-choices-of-the-gate-on-the-test-clock-and-the-end-of-t-cap-05.md) | Choices of fix lane 6: a loop at an open gate holds the test clock until its next probe, forced steps still move it; T-CAP-05 checks the last ring frames | none | proposed |
| [JFG4](entries/JFG4-choices-of-the-capture-timings-build.md) | Choices of the capture timings build that the user did not decide: source sets, sets, main process, message loop, route, test seams, faults | none | proposed |
| [4PPS](entries/4PPS-choices-of-the-answers-lane-of-q842-to-q856.md) | Choices of the answers lane that wait: the Q852 sentences (item 5) and the time of the control-read check (item 7) | none | proposed |
| [9GHT](entries/9GHT-choices-of-the-answers-lane-of-q929-to-q955.md) | Choices of the answers lane of Q929 to Q955: the Q931 split, the Q932 tolerance, the split of WP77, log facts | none | proposed |
| [590X](entries/590X-choices-of-the-ui-messages-lane.md) | Choices of the UI messages lane (Q925, Q927): native boxes, 10 s from the quit, the bind-error rule, no retry, `isRunning` after the exit, texts via the menu | `recorder` | proposed |
| [FHP6](entries/FHP6-choices-of-the-recently-opened-take-folders-lane.md) | Choices of the recently opened folders lane: the empty-list dialog folder, when a take opens, the file rules, the check, the four calls | none | proposed |
| [4DP0](entries/4DP0-choices-of-the-recently-opened-errors-lane.md) | Choices of the Q1001 lane: the error codes of "missing" and "cannot open", the walk with a parent that cannot be read, the message, the seams | none | proposed |
| [1BG9](entries/1BG9-choices-of-the-lane-of-the-answers-q979-to-q982.md) | Choices of the Q979 to Q982 lane: the kit commit changes only its message, skellycam keeps the pin and the pending block, no fetch | none | proposed |
| [G770](entries/G770-choices-of-the-certify-opencv-rate-lane.md) | Certify OpenCV block choices | `certify` | proposed |
| [6YX0](entries/6YX0-choices-of-the-tick-to-open-lane.md) | Choices of the tick-to-open lane that wait: the answered membership, the row texts, the spare status, carried failures at a reopen, Q1053 configs | `skellycam_ui` | proposed |
| [60YZ](entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md) | Choices of the camera list lane: the list box scrolls, `h-full`, gear on the first line, USB chip moved, the row form of Q1157, test sizes, `ConnectionPrompts` | `skellycam_ui` | proposed |
| [13D4](entries/13D4-choices-of-the-hot-plug-lane.md) | Choices of the hot-plug lane: `cfgmgr32` seam, camera class, 1 s quiet time, two counts in the state, `new_only` detection, hold of failed cameras, one retry | `skellycam.core.device_detection` | proposed |
| [SE4P](entries/SE4P-choices-of-the-upstream-development-merge-lane.md) | Choices of the upstream merge lane: `-s ours`, the 23 files of the real delta, the forms of the two ports, the OpenCV exposure order, UTF-8 | none | proposed |
| [241P](entries/241P-choices-of-the-design-of-the-first-public-api-lane.md) | Design of the first public-API lane: `first_group_frame` in the ring header (layout 2), ring generation, probe pattern, close result | `host_api` | proposed |
| [Q36X](entries/Q36X-choices-of-the-rename-to-dom-native-jpeg.md) | Choices of the rename lane: no `dom/player` or `dom/recorder` trigger, the `player-macos` condition, CI sentences of the specs, the merge tree | none | proposed |
| [XCX0](entries/XCX0-choices-of-the-format-sync-to-skellyspecs.md) | Choices of the format sync to skellyspecs: checkout paths, the NV12 row, `FORMAT_FIELD`, the 409 text, the converter | `recorder` | proposed |
| [E30T](entries/E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md) | Choices of the Quick Sync lane: `FrameEncoder` with no Quick Sync, the twelve rate rows of full certify, the late frame, `no-quick-sync`, one child per case | none | proposed |
| [K9S3](entries/K9S3-choices-of-the-hung-camera-design-lane.md) | Choices of the hung-camera lane: field `hung`, two extra passes at most, replug by removal link or list, `released_camera_ids`, apply order, lock scope | `skellycam.core.device_detection` | proposed |
| [31CX](entries/31CX-choices-of-the-first-build-review-of-the-hung-camera.md) | Hung camera, build review: `user_act` on Detect (default holds), a cancelled rescan keeps its hang, certify `system:camera-links`, apply order | `skellycam.core.device_detection` | proposed |
| [2S74](entries/2S74-choices-of-the-flaky-tests-lane.md) | Flaky tests: T-RING-15 and T-RING-42 trace in a child process; T-PLAY-41 waits for a drawn tile; T-RING-36 split; T-RING-12 not changed | none | proposed |
| [VV36](entries/VV36-choices-of-the-rows-of-a-close-that-did-not-close.md) | Certify close after `CamerasNotClosed`: the row `live-at-close` `fail` with the class name, only that error caught, the raise kept | `skellycam.core.certify` | proposed |
| [VV21](entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md) | Choices of the UI follow-up lane: `ring_not_closed` in the warning line and its words; Inter bundled from `@fontsource-variable/inter` 5.3.0, OFL file, 694 KiB | `skellycam_ui` | proposed |
| [8QBW](entries/8QBW-choices-of-the-t-unx-71-lane.md) | T-UNX-71: the harness reads the close dict; the OpenCV source keeps the failure dict; a forced-order test; Q1176 answered in 0TSX | none | proposed |
| [W5TP](entries/W5TP-choices-of-the-ring-close-ui-lane.md) | Ring close UI: after a close error the reopen needs a live state with no group (3 s); close `detail` in the error line; button usable; ring note only adds | `skellycam_ui` | proposed |
| [86M0](entries/86M0-choices-of-the-review-6-timeline-lane.md) | `test_review_6` timeline: printed in `finally`, loop steps through `cause`, a watch with one sleep that dumps all stacks after 1.5 s | none | proposed |
| [X6JW](entries/X6JW-choices-of-the-close-dict-order-lane.md) | Choices of the Q1176 lane: `_stop_decode` after `source.close`, inside `if not hung`; no bound on `DecodeStage.stop`; the order tests T-UNX-111, T-UNX-112 | none | proposed |
| [PAV9](entries/PAV9-choices-of-the-session-exit-lane.md) | Choices of the Q1200 lane: a real session child case in T-CERT-103; the fix line after `configure_logging`; the 2.1 bullet | `certify` | proposed |
| [QW2Z](entries/QW2Z-choices-of-the-certify-git-identity-and-tree-rule-spec.md) | Git identity and tree rule spec: four calls, one 10 s limit, `details.tree_read`, `"S.R"` rule version | `certify` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work is in [open-work.md](open-work.md).

## Rules

<!-- kit:reading-rules -->
- Read the Active entries that apply to your task. Then you do not repeat a settled question. Before
  you make a measurement, scan the rows of `evidence.md` of each log, and read the entries that
  apply. Then you do not repeat a completed measurement. `evidence.md` and its entries are not in
  the read path. Read a Proposed entry only for work in its section, or when a skill
  tells you to. Read an entry of [historical.md](historical.md) only to find the reason for a
  decision.
- A decision that a document or code refers to must be in an entry. "This log" in an older entry or
  in the Rules means all logs.
- Delete an open-work item when the work is done. Put a dated fact in `open-work.md` or in an
  entry, not in `AGENTS.md`.
- Before you add or change an entry, a status or a row of a table, load the skill
  [`change-decision-log`](../.claude/skills/change-decision-log/SKILL.md). It gives the rules for
  each change to a log.
<!-- /kit -->
