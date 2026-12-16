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
| [9G2W](entries/9G2W-python-api-of-the-frame-ring-as-the-2a-tests-assume-it.md) | Python API of the frame ring, as the 2a tests assume it; clarifications, corrections and decisions on the 2a code (items 52 to 67) | accepted |
| [5MYA](entries/5MYA-python-api-of-the-bgr-ring-and-the-decode-stage-as-the-2b-tests-assume-it.md) | Python API of the BGR ring and the decode stage, as the 2b tests assume it | accepted |
| [E817](entries/E817-choices-of-the-2b-code.md) | Choices of the 2b code: `bgr` on the JPEG creator, `set_skipped_count`, `None` payload for a flagged BGR frame, no libjpeg limit on Windows until phase 3 | accepted |
| [HP7D](entries/HP7D-python-api-of-capture-as-the-3a-tests-assume-it.md) | Python API of capture, as the 3a tests assume it: names, seams for fake sources and a virtual clock, log line forms | accepted |
| [2GS1](entries/2GS1-step-3a-choices-of-the-capture-code-and-its-fixes.md) | Supersedes S6HT, MA22, 6EKB, 037V, BM73, R60B, FTC3: step 3a choices; virtual by link; macOS timing step; loop, source, review and CI fixes | accepted |
| [68JT](entries/68JT-step-4a-choices-of-the-preview-sender.md) | Supersedes 162X, 24FZ, MZ02: step 4a choices of the preview sender; spec section 13 items, Python API of the 4a tests, code choices | accepted |
| [70WD](entries/70WD-failing-tests-of-step-4b-and-the-names-they-assume.md) | The failing tests of step 4b (T-PRV-25 to 53, T-PLAY-37, T-PLAY-44): the TypeScript names they assume, the split of T-PRV-26, the helpers | accepted |
| [P98T](entries/P98T-step-5a-choices-of-the-recorder-and-its-connection.md) | Supersedes Q03C, QEQ8, T24F, YNM2, P5VE: step 5a recorder and connection choices; F-1 to F-10 as one request; 15 s writer limit | accepted |
| [4D94](entries/4D94-step-6a-choices-of-the-canvas-player.md) | Supersedes 4K7V, 4MJ4, 1ACK, 5FBS: step 6a player choices; picked folders only for the app run, no list file; test names; review fixes | accepted |
| [JHK0](entries/JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) | Q1243, Q1252, Q1261: the test changes of J0T5 stand; the main folder gets the callback; a paused player shows row k of each camera | accepted |
| [J0T5](entries/J0T5-decisions-of-the-user-on-the-test-speed-review.md) | Test speed review: Q912 answers for the Phase 2 test lanes (three trade-offs in, three out; five ticked options); the Phase 3 test classifier | accepted |
| [NXJ2](entries/NXJ2-decisions-of-the-user-of-2026-12-09-q1370-to-q1381.md) | Q1370 to Q1381: Kiyo Pro in each hardware run, last, replug at a wedge; `SEARCH_WAIT_LIMIT_S` 40 s; order of work; player, put-back and Ctrl-C choices | accepted |
| [Z7F3](entries/Z7F3-choices-of-fix-lane-3.md) | Choices of fix lane 3: restore record within one step, retry list, restore after a failure, one group creation, Media Foundation clock, median rate | accepted |
| [VV21](entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md) | Choices of the UI follow-up lane: `ring_not_closed` in the warning line and its words; Inter bundled from `@fontsource-variable/inter` 5.3.0, OFL file, 694 KiB | accepted |
| [9GHT](entries/9GHT-choices-of-the-answers-lane-of-q929-to-q955.md) | Choices of the answers lane of Q929 to Q955: the Q931 split, the Q932 tolerance, the split of WP77, log facts | accepted |
| [2BWG](entries/2BWG-decisions-of-the-user-of-2026-12-09-q1382-to-q1403.md) | Q1382 to Q1403: the open-work limit is a hard limit; no focus or gain on Linux and macOS before phase 7; gain compare only with auto exposure off | accepted |
| [3SRX](entries/3SRX-choices-of-the-kit-sync-pilot.md) | Choices of the kit sync pilot: open-work clean-up, markers, `--replace`, Q655 value, other-systems values, uv pins in round 3, LF line ends | accepted |
| [4E3A](entries/4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md) | Q1404 to Q1461: no `research/` module log; the certify auto focus check passes when it measures; certify inside FreeMoCap is FreeMoCap's | accepted |
| [T34V](entries/T34V-choices-of-the-auto-focus-stays-on-spec.md) | Auto focus stays on: config holds only a user value, `focus: "auto"` back to auto, the "Auto" row, old stored focus dropped, no D37 item | accepted |
| [HS5Q](entries/HS5Q-speed-settings-of-the-fake-hang-s-and-warm-up-frames.md) | Speed settings of the fake: `hang_s` per script (1.5 s floor at a 1 s gap bound, seven tests keep 5 s), `warm_up_frames` set only in a child or by `capture_app` | accepted |
| [XCX0](entries/XCX0-choices-of-the-format-sync-to-skellyspecs.md) | Format sync choices: checkout paths, NV12 row, `FORMAT_FIELD`; converter deleted; the old-name choices are void (H606) | accepted |
| [Y1NP](entries/Y1NP-choices-of-the-test-selector-tool.md) | Test selector `tools/select_tests.py`: "When to run" rows as data, a drift test; docs and test files in a mix add their row; direct-import search | accepted |
| [SPZ0](entries/SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md) | Q1428, Q1429, Q1458 lane: pin c6a0518, no `session:exit`, rows of a failed detection, both forms of step 2, the word `Mac` | accepted |
| [8HHG](entries/8HHG-no-request-outside-the-browser-test-harness.md) | A browser test sends no request outside its harness: the main process blocks, the close fails the test, the page fetch refuses; T-REQ-108 fixed | accepted |
| [KK0S](entries/KK0S-choices-of-the-ui-clean-up-lane.md) | UI clean-up: nine dead panel and tree view files deleted, `loading` counter becomes a list of request ids, refused resolution pick test | accepted |
| [M778](entries/M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md) | Supersedes TGD0, 6KDS: Q1499 to Q1512: C8GP, 6NQA accepted; `built: false` for each check that the code does not write; the fixed size list stays | accepted |
| [VE43](entries/VE43-the-two-certify-folders-are-a-pulled-copy-of-freemocap.md) | The two certify folders are a pulled copy of FreeMoCap: `tools/certify_copy.py`, the pin `certify-copy.toml`, no edit here; Q1569 | accepted |
| [99EA](entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md) | A camera model is unchecked again only on a new platform (OS, main version, processor type; contract `host.os.key`); Q1566, Q1560, Q1595 | accepted |
| [QEB4](entries/QEB4-two-phase-test-runs-with-pytest-xdist.md) | Q1584: `pytest-xdist==3.9.0`; quick set and full run in two phases (4 workers, then the timed tests alone); marker `alone` | accepted |
| [766Q](entries/766Q-two-phase-test-steps-in-ci.md) | Q1606: each blocking CI pytest step in two phases (`-n 4`, macOS `-n auto`; then phase-2 markers alone, also after a failure); empty ring phase 2 passes | accepted |
| [4H48](entries/4H48-pace-the-mock-camera-by-an-absolute-deadline.md) | Q1632, Q1646: `MockVideoCapture` paces by an absolute deadline (27.02 fps at 30 under load today, 30.00 so); no limit change; the `alone` markers stay | accepted |
| [8YD2](entries/8YD2-decisions-of-the-user-on-the-shared-packages.md) | SkellyCam owns four UI packages (style, player, cameras, certify) that FreeMoCap imports by path, and the certify server code; Q1648 to Q1651 | accepted |

### Proposed

These entries wait for a decision of the user. Section is the section or area of the change, or
`none`.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [AT04](entries/AT04-choices-of-the-linux-and-macos-capture-spec.md) | Spec `specs/unix-capture.md`, tests T-UNX: stdlib V4L2, PyObjC 13.0, identity, exposure map, controls, JPEG fallback, failure codes, diagnostics | `skellycam.core.camera.capture` | proposed |
| [0XH1](entries/0XH1-the-ui-offers-no-60-fps-for-now.md) | The UI offers no 60 fps for now: one switch `OFFER_60`, 30 fps in each request, no reason text; the server keeps 60 fps | `skellycam_ui` | proposed |
| [FS8V](entries/FS8V-choices-of-the-phase-7-spec-update.md) | Phase 7 spec: system turn-on, failures, quick list, full-run alternatives (phase P), build order | `skellycam.core.camera.capture` | proposed |
| [EK6H](entries/EK6H-choices-of-the-second-ui-clean-up-lane.md) | Second UI clean-up: ten unreached files and six i18n keys deleted; `ResizableCameraView`, icons, types and configs stay | `skellycam_ui` | proposed |
| [FMD7](entries/FMD7-choices-of-the-kit-pull-to-29cd542.md) | Kit pull to 29cd542: block `tests` in `AGENTS.md`, the lists of the open-work move-out named, rule 6 of 16ZV in the skill, 16ZV and YJB5 absorbed | none | proposed |
| [PAV7](entries/PAV7-choices-of-the-camera-model-by-usb-id-and-product-text.md) | Certify camera model: USB id and product text, the label mark `-<h>`, the known list key, the record and evidence `product`, schema 1.13.0-alpha.1; Q1552, Q1553 | `certify` | proposed |
| [X9DC](entries/X9DC-choices-of-the-collect-of-the-ended-certify-children.md) | Certify collects each ended child: limit, no blocking `join`, place in `stop()`, the pid after it; Linux CI: one browser worker, signal 0 on POSIX only | `certify` | proposed |
| [9K4F](entries/9K4F-a-reopen-ends-the-rate-check.md) | A reopen ends the rate check after a live change: each open clears the old check and drops an unread live change result | `skellycam.core.camera.capture` | proposed |
| [FM2D](entries/FM2D-ci-tiers-quick-on-a-pull-request-into-the-product-branch.md) | CI tiers: the quick tier on a PR into `dom/native-jpeg`, no PR path filter, gates `Tests gate` and `Player gate`, no nightly run | `ci` | proposed |
| [G42F](entries/G42F-the-server-transcode-stays-for-freemocap.md) | `browser_stream.py` stays, because FreeMoCap's route uses it (Q1574); T-LEG-82 (B-frame start) and T-LEG-83 (MSE play in Electron) | `skellycam.core.recorders` | proposed |
| [728X](entries/728X-choices-of-the-certify-ui-lane.md) | Certify UI lane: lock on an unseen platform [U Q1597], camera condition, refuse Run in the live view [U Q1598, Q1602], no own pop-up [U Q1599], `end_check` | `certify` | proposed |
| [29WR](entries/29WR-the-20-frame-warm-up-in-the-certify-capture-and-server-tests.md) | Q1586: 20-frame warm-up in real-clock certify, capture, server tests; 90 for T-CERT-151, 12, 92, 293, N1, F10; `hang_s` 1.5 in T-CERT-272/274 | none | proposed |
| [H6PK](entries/H6PK-the-fake-counts-a-live-change-from-the-warm-up-that-is-set.md) | Q1596: the fake counts a live change from the warm-up that is set (`rate_check.WARM_UP_FRAMES`), not from 90; 11 `live_set_delays` tests get 20 frames | none | proposed |
| [GN2W](entries/GN2W-choices-of-the-memory-of-failed-cameras.md) | The memory of failed cameras: the close copies at its end, cut entries, `blocks`, the clear after the carry, `wedged_camera_ids` (Q1601) | `skellycam.core.camera_group` | proposed |
| [2RTC](entries/2RTC-the-ring-sweep-skips-a-ring-that-is-being-created.md) | Q1612: the ring sweep skips a ring being created, a torn header, a ring of another user or one unlinked first; T-RING-58 to 60; T-RING-28 `alone` | `skellycam.core.ipc.frame_ring` | proposed |
| [6M27](entries/6M27-the-gate-of-an-unchecked-model-not-now-and-the-held-cameras-of-a-check.md) | The gate of an unchecked model, "Not now", `wedged_out` of certify, `hold_hung` and the Detect hold (Q1603, Q1604, Q1614 to Q1617) | `certify` | proposed |
| [PR43](entries/PR43-the-decode-stage-and-the-libjpeg-limit-leave-the-ring-package.md) | Decode stage to `camera.capture.decode`, libjpeg limit to `warning_pipe` (5MYA location sentence); one copy of the format tuples; `FrameRingWriter.counters` | `skellycam.core.ipc.frame_ring` | proposed |
| [JV30](entries/JV30-ci-shards-and-no-full-local-run-before-a-push.md) | `test.yml` in four shards; `capture.yml`, `recorder.yml` macOS by hand only; no pace step on a push; before a push the selected tests, not the full run | `ci` | proposed |
| [CM2T](entries/CM2T-camera-identity-and-the-record-writer-leave-certify.md) | Camera identity moves to `core/camera/identity.py`, the record writer to `camera_checks.py`; no product module outside certify imports it | `certify` | proposed |
| [D33H](entries/D33H-choices-of-the-recorder-review-lane.md) | Recorder review lane: two sidecar reads in `finish`, one record per camera, one stop marker, `ERROR_FLAGS`, two JPEG walkers stay | `skellycam.core.take_recorder` | proposed |
| [48PY](entries/48PY-choices-of-the-server-contract-lane.md) | Server contract: export-only types, a generated `server-contract.ts`, a byte fixture of each message; `adjusting` count; its tile text removed by QT64 | `skellycam_ui` | proposed |
| [B07E](entries/B07E-choices-of-the-ui-store-lane-part-1.md) | UI store lane, part 1: tests of the pause of the list requests, one tile grid module, fewer stored copies, `resetLive` | `skellycam_ui` | proposed |
| [32PN](entries/32PN-choices-of-the-ui-store-lane-part-2.md) | UI store lane, part 2: one writer of the stored camera settings, one automatic Detect, the requests of the list in a listener | `skellycam_ui` | proposed |
| [W9YE](entries/W9YE-choices-of-the-helpers-review-lane.md) | Helpers lane: `_until_end` for three websocket tasks (three log texts change), `_http_errors` on five camera routes, no app handler; five repeat items stay | `skellycam.api` | proposed |
| [0M3Y](entries/0M3Y-choices-of-the-group-take-lane.md) | Take of a group in `GroupTake`, three async delegates; refusals in `refusals.py`; request flags cleared by an `ExitStack` after the 409 check; named steps | `skellycam.core.camera_group` | proposed |
| [8ZPD](entries/8ZPD-choices-of-the-camera-loop-review-lane.md) | Camera-loop review lane: each source states each member, a check at the open, MF `name` (CR15), `TakeSink`, `controls.py`, `LoopTimings`, one decode branch | `skellycam.core.camera.capture` | proposed |
| [9NRJ](entries/9NRJ-time-limits-of-the-quick-tests-and-the-ci-jobs.md) | Time limits: 25 min for each test job of `test.yml`; 30 s in CI for a test with no slow marker; kit request on the tests before a push | `ci` | proposed |
| [G7A8](entries/G7A8-choices-of-the-split-of-the-certify-run-module.md) | `run.py` of certify splits into `processes`, `check_rows`, `phase_g`, `opencv_block` and `session_host`; `_RunState` replaces the state dict | `certify` | proposed |
| [F0RK](entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md) | The gate on in the SkellyCam app (Q1628), "Run quick checks" only the unchecked models (Q1629), the pop-up glue, the hook; Q1637 to Q1642 | `certify` | proposed |
| [7K7K](entries/7K7K-choices-of-the-design-of-the-shared-packages.md) | Design of the shared packages: `skellycam-ui/packages/<name>`, `file:` links, exact peer pins, `preserveSymlinks`, the cameras host object and texts | `skellycam_ui` | proposed |
| [GHX0](entries/GHX0-choices-of-step-2-of-the-shared-packages.md) | Step 2 of the shared packages: Node tests load the player without `--preserve-symlinks`; T-PKG-1 and T-PKG-4 take the checks of T-PLAY-35 | `skellycam_ui` | proposed |
| [H3MQ](entries/H3MQ-choices-of-the-spec-step-of-step-4-certify.md) | Spec of step 4 of the shared packages: the exports of `@skellycam/certify`, its tests from FreeMoCap, and `SKELLYCAM_CERTIFY_VALUES` for the values of the host | `skellycam_ui` | proposed |
| [AZ3J](entries/AZ3J-choices-of-the-spec-step-of-step-3-cameras.md) | Spec of step 3 of the shared packages: the cameras host object with action matchers and hooks, one cell slot, exact peer pins | `skellycam_ui` | proposed |
| [B2R0](entries/B2R0-choices-of-the-move-of-the-certify-auto-focus-step-and-no-one-stop-mechanism.md) | The certify auto focus step and `focus_close` move to `focus.py` as free functions; no one stop mechanism (D1, D3, D6); T-CERT-394 to T-CERT-402 | `certify` | proposed |
| [QT64](entries/QT64-choices-of-the-stop-answer-lane.md) | Null statistics of a stop: contract-only nullable types, a blank in the dialog (CR21); no state text for `adjusting` (CR20) | `skellycam_ui` | proposed |
| [5XBK](entries/5XBK-choices-of-the-cancel-start-lane.md) | A cancelled start closes its group in a shielded teardown task (CR22); a second close of one group reads no closed queue | `skellycam.core.camera_group` | proposed |
| [CCQ2](entries/CCQ2-the-ci-gates-list-the-good-results.md) | Q1659: `Tests gate` and `Player gate` read each leg from the API and list the good results; a leg that no runner took passed the old gate | `ci` | proposed |
| [KK62](entries/KK62-choices-of-the-macos-fake-delivery-lane.md) | The real-clock fake reader delivers due frames (Q1657); one browser worker on macOS CI (Q1658); a timer step (Q1660); T-CERT-256 at 10 fps blocked | `ci` | proposed |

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
