# Certify specification: what a certify run of skellycam measures (draft 3)

Status: draft 3 for the user, 2026-11-20; the first code step on 2026-11-21. The code is in
`skellycam/core/certify/`, the tests are in `skellycam/tests/certify/`, and section 19 states the choices of the code
([ADR-VG5F](../decisions/entries/VG5F-choices-of-the-first-certify-code.md) and [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md)). The code builds these checks: `detect`; on Windows `system:quick-sync` (3.6.2, Q879) and `system:camera-links` (3.6.2); in `full` the rows
`system:quick-sync-rate:...` (3.6.2, Q1146); for each camera `<label>:detect`,
`:detect:mjpg-mode`, `:opens`, `:rate`, `:modes:granted:<base>`, `:native-jpeg:format`, `:native-jpeg:not-reencoded`,
`:native-jpeg:valid`, `:native-jpeg:size`, `:native-jpeg:ring-equals-mkv`, `:native-jpeg:source-equals-ring`,
`:settings-stick:readback`, `:settings-stick:holds`, `:settings-stick:image-effect`, `:records:rows-complete`,
`:records:blocks-decode`, `:records:gaps-explained`, and on Linux and macOS in quick and on each system in full
`:clock:base`, `:clock:before-arrival`, `:clock:near-arrival`, `:sequence`, `:time-gaps`, and `:live-at-close`
(3.6.1, Q646 [ADR-056Z](../decisions/entries/056Z-decisions-of-the-user-on-a-late-camera-failure-the-release-build-file-and-the-open-rows.md)); `group:take:finished`,
`:csv-rows`, `:no-missing`, `:frame-count`, `:rate`; `<model>:units`; in full the roll-up checks
`<model>:gate:<step>` and `<model>:gate` and the check `<model>:gate:no-hang`; the cleanup rows `release:<label>`,
`delete-work-folder` and `write-record`; `session:exit`; and in `full`, only when the caller passes `opencv_checks=True`
(2.4) [U Q1224, ADR-V87Y; C 2.2], the block of the OpenCV source of 10.8 (an addition to the check set of `full`; a `full` run without it is
complete, 10.8): `opencv:detect`,
`<label>:opencv-rate:auto`, `:opencv-rate:sweep`, `:opencv-rate:chosen` and `<label>:opencv-controls`. The six camera checks that Q593 moves to full
(`:native-jpeg:not-reencoded`, `:native-jpeg:size`, `:native-jpeg:ring-equals-mkv`, `:native-jpeg:source-equals-ring`,
`:settings-stick:image-effect`, `:records:gaps-explained`) are in `full` only: a quick run leaves them out (3.6.1,
Q902 [ADR-Y2RN](../decisions/entries/Y2RN-decisions-of-the-user-on-the-size-floor-review-and-certify-quick-runs.md)). Steps 1 to 4 of 3.6.7 are built [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md): each other
check of this spec is not in `checks`, and `details.not_built` names it: `group:open` with the retry alone (4.2), `self:hang-100ms:gap` and `:hard-end`, the camera block of
`full` (5, 8.2, 10.2), and the group, system and self checks of `full` (6, 7). The checks of a mode above `<base>`
and the macOS probes (10.7) are not in the report yet. On Linux and macOS the native detection is not built:
`detect` is `not-run` `not-built` (the check has code; the product value is missing). The decisions of the user that it builds on are in
[ADR-GVC0](../decisions/entries/GVC0-certify-decisions-of-the-user.md) and
[ADR-KG00](../decisions/entries/KG00-certify-decisions-of-the-user-on-draft-2.md). The choices of the
agent are in [ADR-KY81](../decisions/entries/KY81-certify-spec-choices-of-the-agent.md) (draft 2) and
[ADR-8CP7](../decisions/entries/8CP7-certify-spec-draft-3-choices-of-the-agent.md) (draft 3). Where items 3, 6
and 7 of ADR-8CP7 differ from later text of this spec (the raw name of `nousb:` in 2.5, no Auto checks at 60 fps
in 3.6.11, a progress message before each check in 9.6), the later text wins (Q940 of
[ADR-6PJ2](../decisions/entries/6PJ2-decisions-of-the-user-on-q929-to-q941.md)). Section
14 holds the questions for the user. Section 18 answers the Linux and macOS capture spec and lists the
differences to it. Section 10.7 holds the macOS approach probes. The camera names of 9.4 are built (Q1197,
[ADR-XM55](../decisions/entries/XM55-decision-of-the-user-build-the-camera-name-filter-next.md)), without `name_usb`
and `details.cameras` (9.4, "The code").

On 2026-11-23 the user decided the report shape of quick and full (Q591 to Q599,
[ADR-H2A0](../decisions/entries/H2A0-decisions-of-the-user-on-the-certify-report-shape.md); Q608 to Q618,
[ADR-BW5M](../decisions/entries/BW5M-decisions-of-the-user-on-the-two-verdicts-and-the-certify-test-set.md)). Section 3.6 states
it, with the choices of the agent ([ADR-MEE1](../decisions/entries/MEE1-choices-of-the-certify-report-shape.md)).
Steps 1 to 4 of its build order (3.6.7) are built, and the code writes the schema 1.12.0 (3.8) [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md). The other steps are
not built. The list of built checks above tells what the code gives today. Where an older section and 3.6
differ, 3.6 is the rule.

Draft 3 puts in the decisions of the user of 2026-11-20 on draft 2: the answers C1 to C9 (questions 1
to 9 of draft 2), the "for now" rule of the OpenCV fallback, the check of a camera model one time on a
system, the cancel and progress rules, the order of the full run, the exposure rule of the product,
and "native capture only". It was written against format 1.4.0 of the contract: one test is one
check, a busy camera is `skipped` with `busy`, there is one summary item for each camera model, the
plan has `risks` and `total`, the report has `notices`, and `cameras-busy`, `interrupted` and
`over-budget` are common codes. The cross-spec review of 2026-11-20 and the rulings of the user of
that day ([ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)) are
put in. The spec integration of 2026-11-20 puts in the later rulings of the user ([ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md)), the choices
of the supervisor and of the agent ([ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md)), and the contract change of commit `9e6d575` of
`skellycertify` (the `gate` of a summary item).

Note of 2026-12-04: the user decided that a source checkout reads its commit and its tree state from git, with one
tree rule for all repositories (3.5.16, built; the two kit units are not in the kit yet).

Note of 2026-11-25: section 20 is accepted by the user, with the choices of ADR-FR2J (Q813, [ADR-5PAR](../decisions/entries/5PAR-decisions-of-the-user-on-the-control-read-the-holder-and-the-exclusive-access-drafts.md)). It puts in the rule that
skellycam needs exclusive control of each camera ([ADR-AA4X](../decisions/entries/AA4X-decisions-of-the-user-on-exclusive-access-of-a-camera.md)):
`shared` fails `<label>:in-use`, a camera in use at the run start is `not-run` `camera-in-use`, and the new checks
`<label>:in-use:other-program`, `<label>:in-use-mid-take` and `probe:<model>:hog-mode`. It also puts in the public
calls and the progress state that freemocap needs, the light data for `DARK_LUMA`, and the host facts and the
privacy rule ([ADR-13BB](../decisions/entries/13BB-decisions-of-the-user-on-the-dark-rule-the-light-data-and-the-phase-7-items.md),
[ADR-CQ2X](../decisions/entries/CQ2X-decisions-of-the-user-on-the-overlaps-with-freemocap.md)). Section 12 holds
the overlaps with freemocap as settled. Where section 20 and an older section differ, section 20 is the rule.

## 0. How to read this spec

- **The contract** is `report-format.md` of the repository `skellycertify` (sibling folder
  `../skellycertify/`), format `skellycertify.report/1.6.0`, commit `ba9a071` of `main` (read on
  2026-11-21; skellycertify ADR-9FHP), with its `review.md`. The user moved this spec and the code to 1.6.0 on
  2026-11-21 [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md). Format 1.6.0 adds the keyword-only option `abandon` of `certify()` [C 2.4] (9.3), the
  optional field `test_media` [C 3.9] (skellycam uses no test media, so its reports have no such field), the
  field `shared_memory_bytes` of a GPU [C 3.3] (skellycam writes no `gpus`), and the summary group `component`
  with the reason `not-installed` (format 1.5.0 and 1.6.0; skellycam gives no `component` item). The text below
  that cites 1.4.0 stays true in 1.6.0. "[C x.y]" cites section x.y of `report-format.md`. This spec does
  not repeat it. Format 1.3.0 (skellycertify ADR-D1PW) gave the summary results `partial` and
  `skipped` with `busy` and the code `cameras-busy`. Format 1.4.0
  ([ADR-V1TR of skellycertify](https://github.com/domisjustanumber/skellycertify/blob/1c9c1917d8524931ff43ffae52051a529a875a3b/decisions/entries/V1TR-format-1-4-0.md))
  gives one check for each test, the roll-up check, `notices`, the plan fields `risks` and `total`,
  the table of the checks that did not pass, and `over-budget`. Each module report of skellycam had
  the schema `skellycertify.report/1.6.0` until step 2 of 3.6.7, then `skellycertify.report/1.7.0` (3.6.1);
  it now has `skellycertify.report/1.12.0` (3.8). Commit `9e6d575` of `main` (skellycertify ADR-T191 and
  ADR-MM1F, still format 1.4.0) adds the optional `gate` of a summary item [C 3.7], the reviewed row of
  a `partial` item whose `gate` check is `pass` [C 7.2], the forms of `host` [C 3.3] and the privacy
  rules 17 to 20 [C 6]. "[C x.y]" cites that commit.
  Section 3.6 was written against format 1.7.0 (commit `e569c29` of `main`, read on 2026-11-23). The user
  decided that the code writes the schema `skellycertify.report/1.7.0` (3.6.1; built in step 2 of 3.6.7 [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md)). Commit `cf9c7a2` of the contract allows a local unit id of a camera [C 6]. skellycam does not use it
  [U Q595].
  The pin is now commit `c6a0518` of `main`, format 1.11.0 (read on 2026-12-09; skellycertify ADR-BDJ3 and
  ADR-J96E). From `2874c9c` to `48b553a` the contract changed only the schema ids to 1.11.0 and the row of
  skellytracker in section 9 [P, [ADR-SPZ0](../decisions/entries/SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md)]. From `48b553a` to `c6a0518` rule 16 of C 6 gives source 5 also to a
  product text that cannot be read or that the filter empties ([skellycertify ADR-W2TK](https://github.com/domisjustanumber/skellycertify/blob/c6a0518305bf5b6478a62fdac69b697edcb24fe2/decisions/entries/W2TK-camera-name-when-the-product-text-is-empty.md)), and section 9 gives the
  new state of the skellycam row and the place of its list. Section 3.7 lists each change from 1.7.0 to 1.11.0 that touches what skellycam writes, and tells
  which change is built [U Q1413]. Where 3.7 and an older text of this spec differ, 3.7 is the rule.
  Section 3.8 moves the pin to commit `bb8f5f7` of `main`, format 1.12.0 (skellycertify ADR-MC3T). It is built
  [U Q1512]. Where 3.8 and an older text of this spec differ, 3.8 is the rule.
  Section 3.9 moves the pin to commit `70ddcf6eb0db375acc5301889cc5d6c7d3140243` of the repository `skellyspecs`,
  which now holds the contract (`certify-reports/report-format.md`), and the schema to
  `skellycertify.report/1.13.0-alpha.1` (skellyspecs ADR-ABF7, accepted on 2026-12-14): the camera model is the USB id
  and the product text. Where 3.9 and an older text of this spec differ, 3.9 is the rule.
- **[cap x.y]** is a section of [`windows-capture.md`](windows-capture.md). **[rec x.y]** is a section
  of [`recorder.md`](recorder.md). **[P §n]** is section n of `research/NATIVE_JPEG_CAPTURE_PLAN.md`.
- **[ux x.y]** is section x.y of [`unix-capture.md`](unix-capture.md). It owns the diagnostics keys
  and the failure codes. Section 18 answers its section 4.6.4.
- **[req x.y]** is section x.y of [`camera-requests.md`](camera-requests.md). It owns the exposure
  search, its states, its names and its limits, the 60 fps fall back and the USB link lookup. This
  spec owns the check names and the local record `camera_checks.json`.
- **[U]** marks a decision of the user
  ([ADR-GVC0](../decisions/entries/GVC0-certify-decisions-of-the-user.md),
  [ADR-KG00](../decisions/entries/KG00-certify-decisions-of-the-user-on-draft-2.md)). **[A]** marks a
  choice of the agent ([ADR-KY81](../decisions/entries/KY81-certify-spec-choices-of-the-agent.md),
  [ADR-8CP7](../decisions/entries/8CP7-certify-spec-draft-3-choices-of-the-agent.md)). Draft 3 changes
  [A] to [U] where the user accepted a choice of draft 2.
- **[J83M n]** is rule n of [ADR-J83M](../decisions/entries/J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md),
  a decision of the user of 2026-12-08. **[FS8V n]** is item n of
  [ADR-FS8V](../decisions/entries/FS8V-choices-of-the-phase-7-spec-update.md), a proposed choice of the agent.
  **[YR30 n]** is rule n of [ADR-YR30](../decisions/entries/YR30-decisions-of-the-user-after-the-design-review-of-the-phase-7-spec-q1293-to-q1304.md), a decision of the user of 2026-12-08 after the
  design review. **[owner question]**: the text waits for an answer of the owner (FS8V).
- **[M file]** is a measurement. The files under `research/` are on branch `dom/research` of this
  repository, not on this branch. **[M run 11-20]** is the real-camera run of 2026-11-20 that the
  supervisor relayed. **[NV]** is not verified.
- A value that is marked "not calibrated" is a starting value. The user can change it.

## 1. Purpose and the start question

A person that we do not know runs certify on a system that we do not know, with cameras that we do
not know. The report must answer one question:

> Does the native capture of skellycam work on this system with these cameras? If not, what is the
> cause: the camera, the USB connection, the system, the light, or another program?

The user stated the aim: "the aim of this is to use certify to test out the native capture features
and see if they work. OpenCV is already fairly proven to work, so no need to test here." [U] Thus
certify tests native capture only. OpenCV needs no test, and certify has no check of the OpenCV
source [U]. The one exception is the block of 10.8: the rate of each camera alone on the OpenCV source, in
`full`, until a native source replaces OpenCV on that OS [U Q1065, Q1066]. It runs only when the caller requests it
with `opencv_checks=True` (2.4), on no system by default [U Q1224, ADR-V87Y].

Each check answers one part of the start question. A check that cannot judge (a camera with no 1080p
mode, a dark room) says so with `not-run` or `record-only` and a reason. It never gives `fail` for a
feature that the camera does not have [A].

Scope:

- skellycam gives the two Python functions `skellycam.certify(level, progress=None, cancel=None, *,
  cameras=None, recording_folder=None, test_media_dir=None, abandon=None, opencv_checks=False, setups=None,
  wedged_out=None)` (`wedged_out`: 2.4 [U Q1604]) and
  `skellycam.certify_plan(level, *, cameras=None, recording_folder=None, test_media_dir=None,
  opencv_checks=False, setups=None)` [C 2.1, C 2.8; `opencv_checks`: U Q1224, ADR-V87Y, 2.4; `setups`: C 2.2,
  C 2.6, 3.7]. The HTTP routes that start a run in the app stay in freemocap [U].
- The levels `quick` and `full` [C 2.7].
- The product path on all three systems: Media Foundation on Windows, and the native V4L2 (Linux) and
  AVFoundation (macOS) sources, which the user decided to build now [U]. On Linux and macOS, certify
  validates the assumptions of those sources (section 10).
- The known systems and cameras, and the flow from a report to the next release: section 11.
- The record of the camera models that are checked on this system, and the check of a new model when
  the person first opens it: section 2.5 [U].

## 2. The run

### 2.1 Processes [A]

| Process | What it does | What it must not do |
|---|---|---|
| Caller process: `certify()` | The plan, the progress, the cancel, the time limits, the report, the privacy scrub. | Import `comtypes`, load a camera driver, open a camera. |
| Detection child | The native detection of the product (`detect_media_foundation_cameras()` on Windows, which has its own child, cap 7.1; the V4L2 and AVFoundation detection of the new sources). | Stay alive after its limit. |
| Session child | One `CameraGroupManager` of the product with the native source (or fake sources for a self-check). Its camera processes are its children [cap 6.6]. | Run HTTP. It never opens a port, and never port 53117. |
| Quick Sync child | The check child of the product ([`windows-capture.md`](windows-capture.md) 22.7), through `check_quick_sync()` (`system:quick-sync`, 3.6.2), and in `full` one rate child for each format and size, through `check_quick_sync_rate()` (`system:quick-sync-rate:...`, 3.6.2) [U Q1146]. | Stay alive after its limit; open a camera; write a file. |
| Probe child | A probe of section 10.4: a fact that the product path cannot see. A camera probe (10.7) opens one camera, with the product session closed for that camera. | Open a camera that hung or is dead; claim, detach or seize a device; write outside the work folder. |

The caller also reads and writes the local record `camera_checks.json` (2.5) in the skellycam base
folder. It opens no camera for this.

- Each child starts with the `spawn` method of `multiprocessing` [C 2.5].
- Certify always uses the native source. The settings `SKELLYCAM_WINDOWS_CAPTURE` (cap 14.2),
  `SKELLYCAM_LINUX_CAPTURE` and `SKELLYCAM_MACOS_CAPTURE` [ux 4.9] do not change it [U: native only]. The
  one exception: the probe children of the block of 10.8 use the OpenCV source. Only the option
  `opencv_checks=True` (2.4) turns that block on, in `full`, on each system. `SKELLYCAM_WINDOWS_CAPTURE=opencv`
  does not turn it on [U Q1224, ADR-V87Y].
- The caller ends a child after its time limit or a cancel in the order of 9.3, and at last kills the
  whole process tree (`psutil`, pinned `==7.2.2`) [C 2.4, C 2.5].
- Each session child gets the detection result of the run (`CameraGroupManager.detected_cameras`).
  Thus an apply request never runs the detection again (cap 7.1), and never activates a camera that
  hung before.
- The session child calls `cancel_join_thread()` on the websocket log queue after `configure_logging`, as
  `entry_point()` does ([`recorder.md`](recorder.md) 9.1 item 1). Nothing reads that queue in the child, so its
  pipe can fill. Thus the exit of the child does not wait for the feeder thread, and a clean child gets no
  `session:exit` row (T-CERT-103) [U Q1200, [ADR-6DNK](../decisions/entries/6DNK-decision-of-the-user-on-the-session-exit-q1200.md)].
- The thread session of the tests (`_ThreadSession` of `session_host.py`) sets the native source with `_native_capture`, as
  the session child does. It puts the old value of `SKELLYCAM_WINDOWS_CAPTURE` back at its stop and at its end
  [A, [ADR-ZRA6](../decisions/entries/ZRA6-choices-of-the-certify-test-lane.md) item 9].
- A test that needs a fault in the session child plants it with a picklable fake factory: the factory changes the
  child when the child unpickles it (`ChildFault` of `test_certify_cases.py`). The product has no test hook for it
  [A, ZRA6 item 12].

#### 2.1.1 The collect of an ended child [U Q1500; P [ADR-X9DC](../decisions/entries/X9DC-choices-of-the-collect-of-the-ended-certify-children.md)]

Status: proposed, built. The tests are T-CERT-305 to T-CERT-310 (section 17).

On Linux and macOS a child that ended stays in the process table (a zombie) until its parent takes its exit code. A
zombie runs no code and has no open file, so it holds no camera. The next start of a `multiprocessing` process in the
caller takes the exit codes of all ended children, and so does the exit of the caller. Windows has no zombie.

1. **The rule.** The caller collects each child of a run that it started, when the sentinel of the child shows its
   end. To collect is to read `exitcode` of the `multiprocessing.Process`. That read asks the system one time, with no
   wait.
2. **The children.** The session child and the phase G child need the new code: `_ChildSession.stop()` and
   `_RecheckChild.close()`. Each other child has its collect already: the OpenCV probe child in
   `_ChildProbe.finish()`, the children of `bounded.in_child` in its `finally`, and `git` in `source_tree.py`. The
   camera processes are children of the session child, so the caller cannot collect them. The `resource_tracker` of
   `multiprocessing` runs until the caller exits.
3. **The limit.** The sentinel can show the end a moment before the exit code is there. Then the caller asks again each
   10 ms, at most `REAP_LIMIT_S` (1 s). After that limit it goes on, and the next process start or the exit of the
   caller collects the child. This collect never calls `join` with a timeout above 0: on POSIX that is a `waitpid` with
   no limit when the sentinel shows the end. The older calls of `join` stay (23.3).
4. **A child that did not end.** The caller does not wait for it here and does not collect it. The kill, the waits and
   the results of 9.3 and 9.3.1 rule 7 do not change.
5. **A child that `psutil` collected.** `kill_tree` waits with `psutil.wait_procs`, and on POSIX that takes the exit
   code. `exitcode` is then `None` for ever. The caller sees that the pid is gone and does not wait.
6. **Ctrl-C.** At a `KeyboardInterrupt`, `stop("grace")` is the only call for the session child: no `finish()` follows
   (9.3.1 rule 9.1). Thus `stop()` collects the child, before its wait of `GRACE_S`. A second Ctrl-C in that wait
   leaves no zombie. Each stop asks the sentinel again, with no mark of an earlier stop. Thus, when a Ctrl-C ended the
   first wait or the collect of a stop, the next stop collects the child if the child has ended by then. The rest
   case: the Ctrl-C ended the first wait while the child still lived. The next stop does not wait again (9.3: one wait
   for each session). When the child still lives at the collect of that stop too, that stop does not collect it. When no
   stop follows, one zombie stays after the end of the child, and it holds no camera. The next process start or the
   exit of the caller collects it. For a phase G child, `close()` runs in the `finally` of `_recheck_loop`. When a
   second Ctrl-C ended the wait for the child, rule 4 applies.
7. **The pid after the end.** On Linux and macOS the system can give the pid of a collected child to another process. Then
   a stop could kill the children of another program. Thus a stop makes the lookup of 9.3 there only while the session
   child still lives. Windows needs no such guard: the caller holds the handle of the child, so no other process gets
   its pid, and each stop makes the lookup. On each system the lookup runs before the collect, and `remember()` does
   nothing when the session child ended.

### 2.2 The product path [A]

A certificate must test the product, not a copy. Each check on Windows uses only these product calls:

| Need | Product call |
|---|---|
| Cameras and modes | `detect_media_foundation_cameras`, `supported_modes`, `capture_modes` (3c) |
| Open, mode, warm-up, rate check, states | `CameraGroupManager.create_or_update_camera_group` with `CameraConfigs` (apply, cap 8.3), the camera status (cap 8.4), `camera_failures` |
| Live exposure, gain, focus | An apply with a changed control: the check of cap 10.2 |
| SkellyCam Auto | An apply with `exposure_mode` `AUTO` (`RECOMMEND` reads as `AUTO` [req 1.5]); the status `exposure_search` |
| A take | `CameraGroup.start_recording`, `stop_recording`, `TakeSummary`; the files of rec 6 |
| File checks | `sidecar.read_strict`, the manifest, `stop_stats.stop_response_fields` |
| Frames | `FrameRingReader` of the JPEG ring; `cv2.imdecode` in memory (`IMREAD_REDUCED_GRAYSCALE_8` for the brightness) |
| Source facts | The full `diagnostics` dict from `CameraGroupManager.diagnostics()`, with the keys of [ux 4.6.2] (section 10.3, [ux 4.2 item 2]) |
| The controls before the run, and their restore | The product: the source keeps the "before" values at its first control read (`c_before`, `c_before_auto`) and sets them back at its own close [U] [ux 4.7] |
| A plain open (phase G of `full`), the cycles | `MediaFoundationSource.open`, `set_controls`, `close` in the session child |
| Disk | `start_take`, `CameraTakeWriter`, `finish` with synthetic JPEG frames; `folder_files.file_system` |

The certify code adds no other capture path. On Linux and macOS the same calls go to the native V4L2
and AVFoundation sources. A test checks this (T-CERT-32). The one exception is the block of 10.8: its probe
children call `OpenCVSource.open`, `read_frame`, `set_controls` and `close`, and on Linux and macOS they set a
manual exposure on the OpenCV capture of that source [U Q1068]. Before the open they set `open_retries` of that
source to 0 ([`windows-capture.md`](windows-capture.md) 14; a change of capture code that the user accepted
[U Q1091]).

### 2.3 Order of a run [U, A]

The user decided: "Do the stuff that's likely to break the cameras at the end of the run. Ensure
anything that gets broken during a run is fixed or flagged to the user" [U]. He also decided the order
inside the full run: camera identity, modes and frame rates first; long sweeps next; checks that can
break a camera last [U]. The product restores the "before" values of each camera at its own close
[U]. Thus a run has these phases, in this order:

| Phase | Level | Content |
|---|---|---|
| A. Start | both | Plan facts; the record of checked models (2.5); detection. No separate open: the first open of each camera gives its "before" values through the diagnostics (`c_before`, `c_before_auto`). Certify keeps these first values for phase G. |
| B. Quick | both | The checks of section 4. |
| C. Identity, modes, rates | full | One camera at a time: `<label>:identity:*`, `<label>:controls`, `<label>:controls:exposure-scale`, and the 30 fps rate checks of 5.2 with their `<label>:modes:granted:<mode>`. |
| D. Long sweeps | full | One camera at a time: the exposure sweep at `<base>`, SkellyCam Auto, the control sets of 5.4, `<label>:auto-off:ae` and `<label>:auto-off:ae-stays` (10.2). |
| E. Group, system, self-checks | full; quick: `self:hang-100ms` only, when the budget allows (4.1) [U] | Section 6: the group take at 30 fps, the contention, the disk check, the disk benchmark, the system facts. Section 7: the self-checks. They use fake cameras and do not touch a real camera. |
| F. Risky checks | full | Section 8, in order of rising risk: the in-use check, the 60 fps modes, the sweeps and the Auto search at 60, the group take at 60 fps, the open and close cycles. Then the auto focus step of 5.4.1 (`<label>:auto-off:af`, `<label>:control:autofocus`): the last step that writes to a camera through a product session. It adds no open. |
| G. Re-check | both | Section 8.3. Quick: the state of each camera comes from the restore of its last close. Full: a plain open of each camera that did not hang. The phase runs also after a crash of an earlier phase. After a cancel the session closes its group with the restore (9.3), so the phase opens no camera and gives only cleanup rows; only after a stop that is not clean (a `grace` stop at the limit of the hold, or a cancel after the deadline) does it re-check the touched cameras with no step running, at most 5 s each (8.3). |
| G2. USB 3 trial | full, macOS and Linux | `<label>:usb3-trial` of 3.6.13: each method, the request to the camera last, then a new listing [U Q629]. |
| P. Alternatives | full, Linux and macOS | The probes of the other routes (10.9): on Linux the buffer methods and the time sources; on macOS the probes of 10.7 (the safe steps 1 to 6, a short take through each frame route that works, then the endpoint-0 and device-open steps 7 to 9 last). One camera at a time; the Kiyo Pro last. Phase P runs after all the gate checks (the cycles of phase F included), after G2 and after the OpenCV block of 10.8, before phases R and H. Thus a wedge in an experimental probe cannot remove a camera from them or leave a control changed for them [C 5.6] [J83M 10] [YR30 5]. A probe that hangs, wedges or crashes a camera gives only a fact of the report (`probe_failed` in `details.native`); the model keeps its result [YR30 5]. Phase R flags the wedged camera. |
| R. Re-check after the probes | full, Linux and macOS | The re-check of 8.3 for each camera that phase G2 or P touched and that did not hang: a plain open of the product source, the controls read again and compared with the first "before" values, a value set back when it differs. A camera that hung, wedged or whose open fails gets `camera-wedged` with its notice; a value that is not back gives `camera-not-restored`. Thus each change of G2 and P is fixed or flagged [U]. |
| H. Cleanup and record | both | Section 9.5; the record of checked models (2.5). Then the report. |

The user accepts a full run of skellycam of 6 to 11 minutes [U]. On Linux and macOS a full run can take 45
minutes, while it tests the alternatives of 10.9 [J83M 11]. Section 16 gives the estimates.

A camera that hung, crashed its camera process or was removed is never opened again in that run
[U: the Kiyo Pro wedge rule, cap 8.2]. Its later checks are `not-run` with `prior-failure`, and phase G
gives it the state `replug` (8.3).

### 2.4 Package options [A]

| Option | Default | Meaning |
|---|---|---|
| `cameras` | `None` (each real camera) | A list of labels of section 3.1. Only these cameras are checked. A run of a part of the cameras is complete for each camera that it checks, so it is not `partial-run`. The run lists the cameras with no activation first and reads the modes only of these cameras, so a camera that the list leaves out is never activated (3.6.6 item 9) [U Q627, MEE1 25]. |
| `test_media_dir` | `None` | The shared test media folder of the app [C 2.8]. Both functions accept it. skellycam needs no test media: the full level makes its synthetic frames. Thus skellycam reads and writes nothing in this folder [A]. The disk checks write in the work folder inside `recording_folder`, because the user decided that the benchmark runs in the recording folder [U]. |
| `long_take` | `False` | `full` only: add the take of 5 minutes of 3.6.11 [U Q618]. |
| `opencv_checks` | `False` | `full` only: add the block of the OpenCV source of 10.8, on Windows, Linux and macOS. The words of the user: "opencv checks must be opt-in, off by default. So opencv_checks=True" [U Q1224, ADR-V87Y]. No environment variable requests the block [U Q1224, ADR-V87Y]. In `quick` the option has no effect, as `long_take` is `full` only: no check of the block runs, none is in the plan, and no error is raised [A, [ADR-5PD7](../decisions/entries/5PD7-choices-of-the-opencv-checks-argument-lane.md)]. The option adds checks to `full`; the check set of `full` does not include them, and a `full` run without them is complete, not `partial-run` (10.8) [U Q1224, ADR-V87Y; C 2.2]. Only the rows of the block and `details.opencv` show the request in the report; there is no report field for the option [U Q1224, ADR-V87Y; C 2.2]. |
| `setups` | `None` | The `id` of each setup that the person accepted [C 2.6, "Setups"]. skellycam has no setup check, so both functions accept the option and change nothing for it, and the plan has `"setups": []` (3.7). |
| `wedged_out` | `None` | `certify()` only. A set of the caller [U Q1604, Q1616] [ADR-6M27](../decisions/entries/6M27-the-gate-of-an-unchecked-model-not-now-and-the-held-cameras-of-a-check.md). certify adds the `camera_id` of each camera that it never opens again: each camera whose mode read hung in the detection of the run (a hang that names no camera came in the device list, which activates no camera). When that detection reads modes and still runs at the end of the run (after a cancel, an abandon, the end of the budget, the 20 s limit or a raise), certify sends `cleaning-up` and then kills the child of the detection at once, with its tree (9.3). It adds only the camera that the child read at the kill (its last `alive` link, mapped as in windows-capture.md 7.6 item 16). When the child read no camera, certify adds nothing [U Q1621]. This replaces the wait and the fallback of Q1619. A detection with no modes (a refused run) is not killed and adds nothing. Further: each camera with a cleanup row `release:<label>` `camera-wedged` (also of the OpenCV block); each camera of the session with a row `fail` `stalled`; each camera whose close did not end; after a stop that is not clean (also a cancel at the limit of its hold, 9.3), each touched camera that was in its open or had a step running at the stop (8.3); and each camera of the OpenCV block whose probe was killed at a cancel because it did not end in `GRACE_S` (10.8). When an exception leaves the run, or the stop is `crashed`, `timed-out`, `bad-output` or `abandoned`, certify also adds each camera of each selected model of its own detection, and each camera of the OpenCV block. certify adds the IDs in a `finally`, before the kill step and again after it, so that an interrupt in that step loses no ID. A camera whose restore failed (`camera-not-restored` only) is not added. An ID is never in the report, the record or a progress message. The host holds each ID (host-api.md 6b). |
| `recording_folder` | `None` (the temporary folder of the system) | The folder where the person records. The app passes its data folder. The quick take, the disk check and the disk benchmark write in a new work folder inside it, and certify deletes it (9.5). No path is in the report. |

The record of checked models (2.5) does not change which cameras `certify()` checks. Without the
option `cameras`, a run checks each detected real camera, also a camera of a model that is already
checked [A].

### 2.5 Checked camera models and the local record [U, A]

The user decided [U]:

- A camera counts as checked one time for each model on this system. The model is the USB vendor id
  and product id, and the product text of 3.9 [P, 3.9]. A second camera of the same model, or a camera that is
  unplugged and plugged in again, is not checked again.
- The app checks an unchecked model when the person first asks the app to open it. freemocap then
  shows a pop-up and runs the check (about 30 s). Plugging in a camera alone starts nothing. The server side of this
  rule is 2.5.1. The SkellyCam app gets the same flow when it runs alone (22.6).
- A camera check that the person cancels does not count as checked, so the pop-up of an unchecked model comes
  again for that model [U Q1702, [ADR-F915](../decisions/entries/F915-decisions-of-the-user-on-a-cancelled-check-the-skellyspecs-pin-and-t-cert-86.md)]. The rule of the record is "When a model counts as checked" below.
- With no camera detected, the camera rows read "not checked", and nothing fails.
- skellycam keeps the record of checked models with its other local certify records.
  `certify_plan("quick")` returns, for the detected cameras, the models that are still unchecked.
  freemocap keeps no record.
- A new platform makes each model unchecked again [U Q1566]
  ([ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)). The platform is the
  OS, its main version and the processor type, as for the start lock of freemocap [U Q1560]: for example Windows 11,
  macOS 15 or Ubuntu 24.04, on `x86_64` or `arm64`. A regular system update, for example Windows 11 25H2 to 26H2, and
  a new Linux kernel keep each model checked [U Q1566]. If such an update breaks a camera, the app does not ask by
  itself; the person can run the check at any time. This changes the first answer of item 4 of
  [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md) ("A new OS version makes
  each model unchecked again").
- Changed on 2026-12-08 [J83M 6]: on Linux and macOS, native capture turns on for a system, not for a camera
  model (11.3). The record of checked models stays: it stops the next pop-up, and it holds the turn-on result of
  each model and of the system (the `pipeline` row) on this machine.

This spec owns the local record. The details [A]:

- **The file.** `camera_checks.json` in the skellycam base folder
  (`get_default_skellycam_base_folder_path()`). It holds the checked models and the local pass of
  11.3. The local certify reports are in the same folder. The contract allows a package to record its
  own results in its own store [C 2.5]. This file is not in the work folder, and certify never
  deletes it.
- **The key of a row.** The USB id `vvvv:pppp`, the product text of 3.9 (`product`), the backend (3.1), the ABI
  (`lp64`, `ilp32`) and the OS key of 11.2, and the level. A row has `product` only when the text is known. A row
  with no `product`, also each row from before 3.9, has the product `null`. So a model with a product text shows as
  not checked one time after the change [P, 3.9]. A camera with no USB ids has `device` `nousb:<raw name>`, with the raw OS
  display name [U Q627, DBF8 15, review]. The local record never leaves the system and is never in a report, so the raw name
  can stand there; the fixed `Camera (no USB id)` would put each such model in one row.
  A newer row for the same key replaces the older one. A `quick` row marks the model as checked. On Linux and macOS
  each row also gives the turn-on result of 11.3 (`turn_on`); the local pass of 11.3 is for the system. A row with
  `turn_on` `not-run` keeps the judged `turn_on` and `turn_on_utc` of the row that it replaces (11.3).
- **The platform of a row** [P] ([ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)).
  - Each new row also has `platform`. This is the OS key of the certify contract (`host.os.key`, report-format 3.10).
    Examples: `windows-11-x86_64`, `macos-15-arm64`, `ubuntu-24.04-x86_64`.
  - The processor type is `platform.machine()`, as in the writer of skellytracker. On Windows, CPython 3.13 reads the
    processor of the system (WMI). So an x64 Python on Windows on Arm gives `arm64` [NV]. On macOS, a Python under
    Rosetta 2 gives `x86_64` [NV].
  - When the contract gives `null` for this system, the row has no `platform`. An example is a 32-bit Arm Linux. The
    rule of a row with no `platform` (below) then applies [P].
  - A model counts as checked when a row of its model, backend and ABI has the `platform` of this system. The
    `os_key` of that row can be different.
  - A row with no `platform` (for example, each row from before this rule) counts in these conditions. On Windows,
    the release of its `os_key` (`11` of `11 26H2`) must be the release of this system. On macOS, its major version
    must be the major version of this system. On Linux (backend `v4l2`), the row always counts, because a new kernel
    does not make a model unchecked [U Q1566].
  - An old row has no processor type. It counts for the processor type of this system.
  - Thus no model becomes unchecked because of this change. The risk: an old Linux row also counts after an upgrade
    of the distribution, so the person does not get the pop-up for that model one time.
  - `platform` is only for "checked". The local pass of 11.3 keeps the OS key of 11.2 [J83M 6] [U Q1595]. The choice of a
    route from `controls` also keeps it [P].
  - A run and a plan use the real platform of this system (`camera_checks.current_platform()`). `plan()` and `run()`
    get no new argument for it. A test replaces `current_platform` [P]
    ([ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)).
  - The report gives the same key in `host.os.key`. So each certify report shows the platform of its system. The key
    on Linux and macOS is [NV] (23.2).
- **The container** [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md). The file is one JSON object `{"format": 1, "rows": [ ... ]}`, with
  one object of the form below for each row. A missing file or a file that cannot be read means "no
  rows". The reader logs that one time; it never raises for the file.
- **A row.**

  ```json
  {"device": "046d:085c", "backend": "v4l2", "os_key": "7.0", "platform": "ubuntu-26.04-x86_64", "abi": "lp64",
   "level": "full",
   "item": "partial", "skellycam": "2.0.0a6", "date": "2026-11-20",
   "written_utc": "2026-11-20T14:03:11Z", "turn_on": "pass", "turn_on_utc": "2026-11-20T14:03:11Z",
   "gate": {"opens": "pass", "mode": "pass", "rate": "pass", "native-jpeg": "pass",
            "timestamps": "pass", "sequence": "pass", "records": "pass", "no-hang": "pass"},
   "controls": {"exposure": {"v4l2": "works"},
                "gain": {"v4l2": "unproven"},
                "focus": {"v4l2": "no"}}}
  ```

  - `item` is the summary item of the model (3.4). It plays no part in the turn-on rule [U].
  - `turn_on` (Linux and macOS, each level) [J83M 7] [FS8V 2]: on a model row, the turn-on of a model of 11.3 (its
    checks and the exposure part); on the `pipeline` row, the result of the system checks of 11.3. The values
    are `pass`, `fail`, or `not-run` (a check of the list did not judge, for example a unit with `blocked_by`, a
    cancel or `over-budget`). A model with `fail` failed the camera check on this machine. It still gets its try at
    an open ([ux 4.9]) [FS8V 1]. `not-run` covers nothing: the model is then as
    a model that no report covers.
  - `written_utc`: the end time of the run, UTC, to the second.
  - `turn_on_utc`: the `written_utc` of the run that judged `turn_on` (`pass` or `fail`); null when no run of the key
    judged it. The newest judged row decides when two rows of one model or of the system have other levels (11.3)
    [FS8V 2].
  - `gate` holds the result of each roll-up check of the gate of 11.3 (`pass`, `fail` or `not-run`),
    for a `full` row only. The step roll-up rows leave the report (3.6.2) [U Q597], but the record keeps the step
    values: certify computes them from the required checks. Until the sign-off checks are built, `gate` also holds
    `"sign-off": "not-built"`, so the row is no local pass (3.6.4) [U Q610].
  - A run also writes one row with `device` `"pipeline"` for the pipeline item (3.6.10) [U Q611].
  - `control_read` (a `full` row only): `ok` or `harms`, the result of `<label>:control-read:gaps` (20.9, Q811). With
    `harms`, the product pauses its one-second control read during a take for that model [cap 21.6].
  - `controls` holds, for each of exposure, gain and focus, the result of each route that the run
    tried, keyed by its `control_path` value of 10.2 (`v4l2`, `iam`, `ks`, `cmio-native`,
    `cmio-absolute`, `cmio-native-data`) [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md):
    - The route that the product used in the run gets the result of its checks: for exposure
      `settings-stick:readback`, `settings-stick:holds` and `settings-stick:image-effect`; for gain
      `control:gain`; for focus `control:focus`.
    - On macOS each other route gets the result of its probe of 10.7 for that control.
    - `works`: the read-back, the hold and the image check passed. `unproven`: the read-back and the
      hold passed, and the image check is `not-run` (for example `too-dark`), or not in the level: quick has no
      image check (Q593), so a quick row gives `unproven` at most [U Q627, MEE1 20]. `no`: a check failed.
      A route whose checks did not run for another reason (`not-applicable`, `prior-failure`) is
      left out.
    - The product chooses the route of the local row first: a route whose result is `works` in the
      local row of the model wins [ux 4.4.6]. Else it chooses among the routes whose result is
      `works` in the shipped file; when several work, the one that works on the most models of the
      shipped file; with no `works` route, an `unproven` route by the
      same rule. An `unproven` control is offered in the UI. Only a control whose routes are all `no`
      is absent [U] [ux 4.4.6, 4.9].
  - Certify never applies the record to itself: in a certify run, each control is tried again,
    whatever the record says [ux 4.4.6] [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).
  - A row holds no serial number, no path and no `camera_id`.
- **A skellycam upgrade.** It does not make a row stale [A, question 2]. Only a new OS key, a new ABI
  or another backend makes a new key. Only a new platform, a new ABI or another backend makes a model unchecked
  again ([ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)). The field `skellycam` records the version for a later rule.
- **When a model counts as checked.** At the end of a run, certify writes one
  row for each model whose summary item ended `pass` or `fail`, and for each model whose item ended
  `partial` with at least one unit whose `<label>:opens` is `pass` or `fail`. An item `skipped`
  (busy), and a `partial` item where no unit judged `opens` (over budget, no access),
  write nothing, so the app checks that model again at its next open. An interrupted run writes
  nothing [A] [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).
- **A cancel and an abandon write no row** [U Q1702, [ADR-F915](../decisions/entries/F915-decisions-of-the-user-on-a-cancelled-check-the-skellyspecs-pin-and-t-cert-86.md)]. A run whose stop is
  `cancelled` (the person cancels) or `abandoned` (the app or the caller closes during the check) writes no row for
  any model, also for a model that it opened and judged. Each model that the run opened stays unchecked, and the
  pop-up comes again. A row that an earlier run wrote stays, so an earlier pass of the same model stays valid. A
  cancel in the open step lets the open end (9.3), and `opens` can get a result; the run still writes no row. This
  replaces the rule of [U CR33] that such a run writes the row
  ([ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)). The
  end of the quick budget (`over-budget`) and each run that ends with no cancel still write their rows by the rule
  above, also `partial`. A full run that ends `timed-out` is an interrupted run and writes nothing, as before.
- **A reviewed model.** A model with a `verified` row in the shipped file for this OS key, backend
  and ABI (11.2) has a reviewed pass. The quick run does not check it: its summary item is `skipped`
  with the reason `reviewed` [C 2.7], and it counts as checked. It gets no pop-up. Exception on Linux and macOS
  [FS8V 3]: while the system is not on in the local record, a quick run checks each model, also a reviewed one,
  because that quick run is the turn-on test of the machine (11.3).
- **A failed model.** The app does not check it again at each open. The person can run certify from
  the certify page of the app at any time.
- **A damaged file.** A file that does not parse, or a row with a missing field, counts as no row.
  Certify then writes a new file. It never raises for the file.
- **The plan.** `certify_plan("quick")` and `certify_plan("full")` give `details.cameras[].checked`
  for each detected camera and `details.unchecked`: one item `{label, name, device}` for each model
  that is not checked and not reviewed, with the label of the first camera of that model (9.1).
- **The pop-up flow of freemocap.** freemocap closes its camera groups [U], then calls
  `certify("quick", cameras=[<labels of details.unchecked>])`, then opens the cameras. A run of a part
  of the cameras is complete for each camera that it checks (2.4), so the report can count as a local
  quick pass [C 7.2]. On Linux and macOS a quick row turns on nothing by itself (11.3): it gives the turn-on
  result of the model on this machine, and a system with a `verified` row in the shipped file and a passed quick
  `pipeline` row is on [J83M 5].
- **No camera.** `detect` passes with `cameras` 0. Each check that needs a camera is `not-run` with
  `no-camera`. No check is `fail`. The summary has no `camera` item, so the camera part of the report
  reads `Cameras: not checked on this system.` [C 3.7, C 4.2 part 6]. Certify writes no row.

### 2.5.1 The gate of an unchecked model [U Q1603, Q1604, Q1615; P]

The rules of this subsection come from [ADR-6M27](../decisions/entries/6M27-the-gate-of-an-unchecked-model-not-now-and-the-held-cameras-of-a-check.md). A detected camera is *marked* when it has a backend and USB ids
(`camera_checks.markable`). Only a marked camera has `checked` and `evidence` (`mark_devices`). A marked camera is
*unchecked* when `checked` is false and `evidence` is not `verified`. This is the rule of `details.unchecked` (9.1)
for a marked camera; `details.unchecked` also lists a model with no USB id, and the gate does not. Today only the
detection of Windows marks a camera.

1. **The switch.** `CameraGroupManager.ask_unchecked` is `False` by default. With `False`, the gate does nothing.
   The manager of the certify session child keeps `False`. A host sets `True` only when its screen shows the
   pop-up. The SkellyCam app sets `True` when it makes its check manager (`certify_checks.start`) and `False` when it
   drops it (`certify_checks.stop`), so the gate is on only while the app can show and answer the pop-up [U Q1628;
   P, [ADR-F0RK](../decisions/entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md)]. While
   certify is off (no relay address, 22.7 item 9), the app keeps `False`: it sets the value of `reporting_enabled()`
   when it makes its check manager [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md). FreeMoCap sets its own switch.
2. **The place.** An apply request (`create_or_update_camera_group`) runs the gate after its detection, after the
   check of `closes`, after it removes the hung cameras (windows-capture.md 7.6 item 19) and after the whole-request
   check (windows-capture.md 8.3). The gate runs before the request opens a camera or changes the settings of a
   camera. `create_and_start_camera_group` runs the same gate before it makes the group.
3. **The rule.** The gate first calls `refresh_checked()` (item 7). Then it examines each camera that the request
   selects and that is not in the group: a camera with `use_this_camera` true that is not in the configs of the
   group and is not an unselected camera of the group. It refuses a camera when the camera is marked and unchecked,
   and its model is not in the "Not now" set. In an apply request, a camera of `hung_camera_ids` is not examined,
   because the request does not open it; `create_and_start_camera_group` examines it too. A selected camera that the request keeps closed (a carried camera of 11.3 of
   windows-capture.md, a camera that the memory blocks) is examined too, so the refusal can name a camera that
   would not open.
4. **The refusal.** HTTP 409 with the detail `{"code": "camera-unchecked", "models": [{"device", "product", "name",
   "camera_ids"}], "message"}`. There is one item for each refused model, in the order of the detection. `camera_ids`
   holds the refused cameras of that model in this request. `name` is the name of the model in the shipped list of
   9.4 (rule 1), else the product text, else the name of the detection. The refusal opens no camera and changes no
   group. Only item 5 changes the set, also in a request that gets the refusal.
5. **"Not now"** [U Q1603]. The request field `unchecked` takes only the value `"not-now"`. Another value gets HTTP
   422. With `"not-now"`, the request field `not_now_models` (`[{"device", "product"}]`) names the models. The gate
   adds each named model that it refuses in this request to the "Not now" set. It does not refuse a model of the
   set. It refuses each other unchecked model with a new 409.
6. **The "Not now" set.** A field of the manager, `not_now_models`. The key is the model of 2.5: the USB id and the
   product text. The set only grows. A restart of the server empties it.
7. **The server decides what is checked** [U Q1603]. `refresh_checked()` marks each stored detected camera again
   from the record of 2.5 and the evidence file of 11.2. It uses the product text that the detection kept. It reads
   no camera and no device. The gate calls it. A host calls it after each run of certify.
8. **The read-only check.** `unchecked_refusal(configs, unchecked=None, not_now_models=())` gives the detail of
   item 4, or `None`, by items 1 to 5. It uses the open group, if there is one. It calls `refresh_checked()`. It
   changes no set, and it opens no camera.
9. **Linux and macOS.** The detection does not mark a camera there, so the gate refuses no camera and
   `unchecked_models()` is empty. When the native detection of Linux and macOS marks cameras, the gate works there
   with no other change [NV] (23.2).

## 3. Names, results, numbers

### 3.1 Check names [A]

The backend strings are `media-foundation`, `v4l2` and `avfoundation` [U: names, A: strings]. The
label of a camera is
`cam.<backend>.<vid>-<pid>[-<h>].<n>`:

- `<vid>-<pid>`: the USB vendor and product IDs, four lower-case hex digits each. A camera with no
  USB IDs gets `nousb-nousb`.
- `-<h>` [P, 3.9]: present only when the product text of the model (3.9) is not `null`. `<h>` is the first 6
  lower-case hex digits of the SHA-256 of the UTF-8 of the product text. Two models with one USB id and two product
  texts thus have two labels. The hyphen splits the hex digits from the IDs, so the label holds no run of 8 or more
  letters and digits (9.4 step 6). The longest check name grows from 75 to 80 characters.
- `<n>`: 0, 1, 2 ... for each camera with the same backend, IDs and product text (3.9), in the detection order.
  It never holds a serial number, a path or the `camera_id`.

Example: `cam.media-foundation.046d-085c.0`. The evidence key of the contract is the model, the
backend and the OS [C 7.4]. The label holds the first two; `host.os` holds the third.

| Name form | Meaning |
|---|---|
| `<model>:units` | `<model>` is `cam.<backend>.<vid>-<pid>[-<h>]`: the count of units of the model (3.4). Removed by 3.6.2 [U Q591 to Q599]: `details.cameras` holds the units. The removal is not built: the code still writes the check (3.6.7 step 5), and the list of check names has it. `<model>` stays the prefix of the gate checks. |
| `<label>:not-reached` | One `not-run` row in place of the rows of a camera that could not go on (3.6.1) [U Q592]. |
| `<label>:<group>:<condition>` | One condition of a group of checks of the camera (3.3, 3.4), for example `<label>:native-jpeg:valid`. |
| `<label>:<check>[:<mode>]` | Another check of the camera. `<mode>` is `<w>x<h>@<rate>`, with the rate rounded as cap 7.3 rounds it: `1280x720@30`, `1920x1080@30`, `1280x720@60`, `640x480@29.97`. |
| `detect` | The detection. |
| `player-legacy-decode` | The decode check of the v1 player (3.6.2; [`player-legacy.md`](player-legacy.md) 10.5) [U Q735, Q766, Q803]. |
| `group:<check>`, `system:<check>` | A check of the cameras together; a fact or a check of the system. |
| `self:<check>` | A self-check with fake cameras (section 7). It never counts toward a camera item [U]. |
| `probe:<check>`, `probe:<model>:<approach>[:<control>]` | A probe of 10.4: code of certify, outside the product path. |
| `opencv:detect`, `cam.opencv.<vid>-<pid>[-<h>].<n>:opencv-rate:<step>`, `cam.opencv.<vid>-<pid>[-<h>].<n>:opencv-controls` | The block of the OpenCV source of 10.8, with the backend word `opencv` in the label [U Q1071]. |
| `session:exit` | The `exit` check of the contract for the session child [C 2.5]. |
| cleanup `release:<label>` | Phase G: a camera that is not healthy after the run (8.3). |

**The list of check names** [C 5.7; skellycertify ADR-J96E; P]. The one list of the check names of skellycam is
[`certify-checks.yaml`](certify-checks.yaml) in this folder. `certify_spec` of `kit.toml` names it. Each entry has
`name` (the template form of this section), `level` (`quick`, `full` or both) and `built` (`true` when the code
writes the row, else `false`). Thus `built: false` is for each check that the code does not write, also for a check
that `details.not_built` does not name, for example the 300-frame take and the probes [U Q1506,
[ADR-M778](../decisions/entries/M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md)]. An entry of an experimental check (10.9 item 8) also has `device_classes`:
`usb-camera-v4l2` (a USB camera on uvcvideo) or `usb-camera-avfoundation` (a USB camera on AVFoundation, not an
iPhone or an iPad). The names in the text of this spec tell what each check does. They are not the list: a new
check goes into the list before its code or in the same commit. The list does not hold these names: a check that Q624
dropped (3.6.12) and that no later decision brought back, for example `system:backend`; a group name with no
condition, for example `group:take-30`; and a filled-in example. T-CERT-262 checks the list against the code. It has
its own small reader of the fixed form, and it reuses no older test. It has a strict pattern for each of these
placeholders: `<label>`, `<model>`, `<base>`, `<mode>`, `<largest>`, `<w>`, `<h>` and `<format>`.

Each name matches `^[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}$` [C 3.4]. The longest forms,
`cam.media-foundation.nousb-nousb.9:auto-exposure:holds-rate:1920x1080@29.97` (75 characters) and
`probe:cam.avfoundation.nousb-nousb:a3-cmio-native-data:white-balance` (68 characters), are within
the limit. The report has no
sections: the table `Checks that did not pass:` then names each check, with its `module` [C 4.2 part
7].

`module` [C 3.4] [A]: each camera check has the `name` of the summary item of its model. Each probe
check `probe:<model>:...` of 10.7 has the `module` `macOS probes`, so that the rows of the probes
that did not pass stand apart from the checks of a camera model [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md). The checks `system:disk` and
`system:disk-benchmark` have `Disk`. The other checks have no `module`. The two verdicts of 3.6.10 [U Q611]
change this: each system check, and each pipeline check that the rule of 3.6.10 does not give to a model, has
`module` = the name of the pipeline item; `Disk` goes, because the contract needs a `module` equal to the `name`
of a summary item [C 3.4].

### 3.2 Numbers [A]

`numbers` is flat [C 3.4]: a number, a boolean, `null`, a reason code, a list of reason codes, or a
string from a fixed vocabulary of `skellycam/REASON_CODES.md`. A list of numbers is not allowed. Thus
a sweep gives one key for each step, for example `fps_at_m7` for exposure -7 (`m` for minus).

### 3.3 One test, one row [U]

The user decided: "each test must have it's own row, so a test either passes or fails so it's clear
what exactly failed." [U] ([ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md))
Thus:

- Each check is one test with one pass rule. A check whose pass rule has two or more conditions is
  split: one check for each condition, named `<group>:<condition>`.
- A check is `pass` or `fail` when it judged. A test that could not run is `not-run` with a reason,
  for example `too-dark`, `no-mode` or `prior-check-failed`. It is never `record-only` [U].
- `record-only` is only for a check that records facts and has no pass rule (for example
  `<label>:timings` and the sweeps; `<label>:detect` and `<model>:units` go in 3.6.2).
- No check carries an outcome in `numbers`. The row check `<label>` and the reason code `partial` of
  draft 3 are gone.
- The contract states the same rule: one test, one check; a check has one result and is never
  `partial`; `partial` is a result of a summary item only [C 3.4, C 3.7].
- A roll-up check runs no test of its own. It is `pass` only when each check that it requires is
  `pass` [C 3.4]. This spec names the checks that each roll-up check requires (11.3). A roll-up check
  that is not `pass` is `fail` with `gate-check-failed` when a required check is `fail`, else
  `not-run` with `gate-check-not-run` [C 3.4: a reason for each `fail` and `not-run`] [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).
  `details.gates` names the first required check that did not pass (3.6.3) [U Q597].

### 3.4 The check groups of a camera, and the summary item [U, C 3.7]

The user asked: "Quick test must include applying settings and if they stick or not, can you jpegs
... This might necessitate a "partial" result in the summary table." [U] He accepted the result
`partial`, and the meaning of "can you jpegs": the camera's own JPEG frames, passed through unchanged
in the capture path of the product (MJPG passthrough, no decode and no re-encode) [U]. In the session
of the contract he said: "in-use shouldn't be it's own status here just for cameras. skipped (busy)
will do for both" [U, as the contract reports it].

**The five groups.** Each real camera has these checks [A]. The column "Level" is the decision of the user of
2026-11-23 [U Q593]: quick is a smoke test, and six checks of each camera move to full (3.6.2).

| Group | Checks | Level | Section |
|---|---|---|---|
| Open | `<label>:opens` | both | 4.2 |
| Rate | `<label>:rate`, `<label>:modes:granted:<base>` | both | 4.2 |
| Settings stick | `<label>:settings-stick:readback`, `<label>:settings-stick:holds` | both | 4.3 |
| | `<label>:settings-stick:image-effect` | full | 4.3 |
| Native JPEG | `<label>:native-jpeg:format`, `:native-jpeg:valid` | both | 4.4 |
| | `:native-jpeg:not-reencoded`, `:native-jpeg:size`, `:native-jpeg:ring-equals-mkv`, `:native-jpeg:source-equals-ring` | full | 4.4 |
| Records | `<label>:records:rows-complete`, `:records:blocks-decode` | both | 4.5 |
| | `:records:gaps-explained` | full | 4.5 |

On Linux and macOS, quick also has `<label>:clock:base`, `<label>:clock:before-arrival`,
`<label>:clock:near-arrival` and `<label>:sequence` (10.6). Where the source gives no sequence number,
`<label>:time-gaps` takes the place of `<label>:sequence` in the groups of the item, and
`<label>:sequence` stays in the report as `not-run` with `no-sequence` (10.2).

`<base>` is `1280x720@30`. A camera with no 1280x720 MJPG mode at the floor uses the largest MJPG
size below 1280x720 in area that has a rate at the floor, for example `640x480@30` [A]. A size below
the size floor (640 wide and 360 high) is never a base ([`windows-capture.md`](windows-capture.md) 22.2, Q887 to Q889).

**The summary item of a model** [C 3.7]. The summary has one `camera` item for each camera model on
the system (the USB vendor id and product id), not for each unit. `name` is the cleaned name (9.4,
1 to 80 characters), `device` is `vvvv:pppp` (`null` with no USB ids). Certify computes the item from
the checks of the groups above that the level has, of all units of the model. No check holds the item. The user decided
the rule [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md). The first rule that applies gives the item:

1. `skipped`, reason `busy`: each unit is held by another program (`<label>:opens` of each unit is
   `not-run` with `camera-in-use`).
2. `fail`: an open, rate or recording check (the groups Open, Rate or Records) of a unit that is not
   busy is `fail`.
3. `pass`: each check of the groups (on Linux and macOS also `clock` and `sequence` or `time-gaps`) of
   each unit is `pass`, and no unit is busy.
4. `partial`: each other case. Examples: a settings or JPEG check failed; a check could not run
   (`too-dark`, `no-manual-exposure`, `over-budget`, `cancelled`); one unit is busy and one passed.
   This is the `partial` of [C 3.7]: "some checks of the item passed. Other checks could not run, or
   failed in a way that is not fatal."

The table `Checks that did not pass:` of the report lists each `fail` check, and each `not-run` check
whose `module` equals the `name` of a `partial` or `fail` item [C 4.2 part 7]. Thus a `partial` item
shows each check that kept it from `pass`.

With the two verdicts of 3.6.10 [U Q611], the four rules apply to the checks whose `module` is the name of the
model; a pipeline check that 3.6.10 gives to the pipeline does not change a model item.

A check of a `full` camera block (a declared mode at 1080p or 60 that does not deliver, a control
check, a probe) never changes the item: it is its own row [U]. The item also does not decide native
capture: 11.3 names the checks that do [U].

The check `<model>:units` is removed (3.6.2) [U Q591 to Q599]: `details.cameras` has one item for each unit,
with its verdict (3.6.3). The removal is not built: the code still writes `<model>:units` (3.6.7 step 5). Each check
of a camera has `module` = the `name` of its summary item [C 3.4], so that the table of the failed
checks names the camera [C 4.2 part 7].

- A `camera` item of a `full` report has the field `gate`: the name of the roll-up check
  `<model>:gate` of 11.3 [C 3.7]. A `quick` report has no gate, so its items leave the field out (not
  `null`). The `gate` does not change the result of the item: a `partial` item stays `partial`.
- A `skipped` item never gives a reviewed row. A `partial` item gives a reviewed row only when its
  `gate` check is `pass` [C 7.2] (11.5).
- With no camera detected, the summary has no `camera` item [C 3.7]. The Markdown then shows
  `Cameras: not checked on this system.` [C 4.2 part 6]. This is the "not checked" of the user [U].

A virtual camera gets no check and no summary item [A]. `detect` records the count (`virtual`, Q624b).
The app shows it but cannot select it [U].

### 3.5 Report fields that say why a check failed [U]

A person that we do not know runs certify, and a developer with no access to that system reads the
report. The report must tell the developer why a check failed, not only which check failed. On
2026-11-23 the user decided [U] ([ADR-F6C3](../decisions/entries/F6C3-decisions-of-the-user-on-the-certify-report-fields.md)):

- Q557: the report gets eight additions: (1) the commit and the tree state; (2) the failure facts of
  the product on each failed or hung camera row; (3) a start time and a duration for each check; (4) a
  camera inventory; (5) frame timing on each row that measures a rate, on each operating system; (6)
  the warning codes of the take, the position of the first gap and the exit codes; (7) the CPU load
  during the open and the take; (8) the exposure and gain context on the settings rows.
- Q558: a salted local hash is a stable id of a camera unit (3.5.10). The `camera_id` stays forbidden
  in a report.
- Q559: certify keeps the camera logs of the last run on the system of the person (3.5.11). Certify
  never sends them.

The names, the places, the vocabularies and the bounds of this section are choices of the agent
([ADR-NQ77](../decisions/entries/NQ77-choices-of-the-certify-report-fields.md)). The user accepted them
as a set on 2026-11-23 [U Q572]
([ADR-10HT](../decisions/entries/10HT-acceptance-of-the-certify-report-field-choices-and-the-build-order.md)).
"[U Q572]" marks them in this section. Of this section,
only 3.5.2 and the failure facts of a B1 row of 3.6.1 are built [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md). Each field fits format 1.6.0 and format 1.7.0 of the contract as they are:
flat values in `numbers` [C 3.4], structured values in the module `details` [C 3.1]. No field needs a
`details` object on a check, a list of numbers in `numbers`, or an attached file.

**The slim form [U Q594, Q595].** On 2026-11-23, before the build, the user changed this section
([ADR-H2A0](../decisions/entries/H2A0-decisions-of-the-user-on-the-certify-report-shape.md)):

- The time and the CPU stand one time for each step in `details.steps[]`, not on each row (3.6.3).
- A key of a failure fact is in the row only when it has a value (3.5.3).
- These keys are dropped as noise: `failed_calls`, `window_frames`, `interval_p95_ms` and `exposure` of the rate
  row, `grid_16ms_share`, `grain_ms`, `has_serial`.
- There is no unit id: `unit_id`, `unit_ids_new` and the key file `certify_unit_key` are removed (3.5.10).
- Each number stands on one row only. A limit stands one time in `details.limits`. The exposure range and the
  "before" values stand in `details.cameras` [U Q627, MEE1 14] ([ADR-MEE1](../decisions/entries/MEE1-choices-of-the-certify-report-shape.md)).

The tables below give the slim form. A text in a table that names a removed key or another place is replaced by
the bullets above and by 3.6.

#### 3.5.1 Common rules [U Q572, Q573]

- **Source marks.** The column "Source" of each table says where the value comes from: **run time**
  (the product or certify has the value today), **small code** (a small change of certify or of the
  product; 3.5.15 gives the order) or **new** (a new measurement).
- **One name for one fact.** A key of this section has the same name in each place. A number that
  comes straight from a diagnostics key has the name of that key (10.2). The exceptions are the keys
  of the rate window (3.5.6), which have one report name for each window, and the reads at -7 and -8
  (`_at_m7`, `_at_m8`, as `luma_at_m7`).
- **No free text.** Each string value is from the closed vocabulary of its row, or matches the pattern
  of its row. The failure text of the product is never copied (9.4).
- **`null` and absent.** `null` means that the value is not known. "Absent" means that the key is not
  in the object.
- **A row from a step.** A row from a step is a check whose result a step of the run gave: `pass`,
  `fail`, `record-only`, or `not-run` with a reason that the session gave from a measurement (for
  example `too-dark`, `camera-in-use`, `no-manual-exposure`, `ring-lapped`). A **filled row** is a
  `not-run` row that the caller writes because no step reached the check (`not-built`, `same-model`,
  `prior-failure`, `prior-check-failed`, `cancelled`, `over-budget`, `cameras-busy`, `interrupted`). A
  filled row has no key of this section. In the slim form, a check with no code and a `same-model` check give no
  row, and the filled rows of one camera become one row `<label>:not-reached` (3.6.1) [U Q591, Q592].
- **The run clock.** `t0` is `time.perf_counter_ns()` of the caller at the start of the `certify()`
  call. The session child gets `t0`. Each key that ends in `_at_s`, and `t_start_s` of `details.steps`, counts seconds
  from `t0`. `perf_counter_ns` is one clock for all the processes of a system: the product already
  compares the `arrival_ns` of different camera processes (the spread of 4.5).
- **A counter in a window.** On a row that measures a window, a D-3 counter (`long_intervals`,
  `long_intervals_with_seq_gap`, `discontinuity_flags`, `sequence_gaps`, `sequence_lost`,
  `drops_reported`, `zero_bytes`, `error_flag_frames`, `format_changes`, `frames`) is the change of
  that counter in the window, not the count since the open. The window of the `records`, `clock`,
  `sequence` and `time-gaps` rows is the take window: from the read before the record start to the
  read after the stop, as for `replaced` (4.5). The pass rules of 10.2 do not change: `time-gaps`
  passes when `long_intervals` is 0, and `sequence` passes when `long_intervals` equals
  `long_intervals_with_seq_gap`.
- **One number, one row [U Q594, A].** Today the three `settings-stick` rows, the three `records` rows and the
  five `group:take` rows each share one `numbers` object. In the slim form no `numbers` object repeats another:
  each key stands on the one row whose rule reads it, and 3.6.2 names that row. A `pass` row has `numbers` only
  when it measured something; it does not repeat the request.
- **`seconds`.** A row has no `seconds` in the slim form: the time of each step is in `details.steps` (3.5.4)
  [U Q594]. Another time that a table of this spec calls `seconds` keeps its own name: the length of the take is
  `take_seconds` (4.5), and the write time of the disk benchmark is `write_seconds` (6.2).

The names that the analysis of 2026-11-21 proposed and that this section changes:

| Proposed name | Name here | Reason |
|---|---|---|
| `first_code` | `first_fail_code` | It is a new diagnostics key (D-5), and the D-5 keys of a failure start with `fail_`; the report uses the key name (10.2). |
| `fail_stage` | `stage` | `opens` has had `stage` since the first code. The diagnostics `fail_stage` says `close` for a hang in the close after a failed open, so it would differ from the stage of the failure object. |
| `cpu_total_p95`, `cpu_tree_p95` | `cpu_share_p95`, `cpu_cores_used` | 6.1 already lists these names for the group take. |
| `t_open_ms` and the other `t_*_ms` on `opens` | not copied | They belong to `<label>:timings` (5.5); a failed open has `stage`, `call` and the times of 3.5.4. |
| `details.cameras.<label>` (an object keyed by label) | `details.cameras` (a list of objects with `label`) | The plan (9.1) has `details.cameras` as a list of objects with `label`. The same name keeps the same form. |
| `driver_provider` | `driver_kind` | The provider is free text. `driver_kind` is a closed vocabulary. |

#### 3.5.2 Addition 1: the commit and the tree state [U Q557]

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `package.commit` | `package` [C 3.2] | 40 lower-case hex digits, or `null` | always; `null` when an installed or frozen package has no valid build file, or when git gives no answer in a source checkout (3.5.16) | `"0123456789abcdef0123456789abcdef01234567"` | small code: each build writes `skellycam/build_info.json` (the bullets below), `{"commit": "<40 hex>", "tree_modified": <bool>, "tree_rule": "<version>"}`, from git at build time; an installed or frozen package reads it and runs no git; a source checkout reads git (3.5.16) [U Q1178] | a commit of the public repository `domisjustanumber/skellycam` [U Q1180, Q1181; each pushed branch: the reading of the lane; C 9 names it the public repository of skellycam, skellycertify [ADR-E6PB](https://github.com/domisjustanumber/skellycertify/blob/661a25a95c82983dadf3f00e34847c0f12047161/decisions/entries/E6PB-public-repository-of-skellycam-and-the-move-at-release.md)], or of `freemocap/skellycam` [U Q1196]; no rule applies |
| `package.tree_modified` | `package` [C 3.2] | `true`, `false`, `null` | always; `null` in the same cases as `commit` | `false` | small code: the same file; at build time and in a source checkout, the tree rule of 3.5.16 gives it [U Q1183 to Q1188] | none |
| `package.tree_check` | `package` [C 3.2, format 1.11.0] | `git`, `build-file`, `none` | always; `git` when git gave `tree_modified`, `build-file` when the build file gave it, `none` when it is `null` (3.7) [P] | `"git"` | small code: the source of `tree_modified` | none |
| `package.tree_rule` | `package` [C 3.2, format 1.11.0] | the sha256 of the committed rule file, 64 lower-case hex digits, or `null` | only when `details.tree_read` is `git` or `no-rule`; `null` when the commit holds no valid rule file (3.7) [P] | `"3f…"` (64 digits) | small code: the bytes of call 1b of 3.5.16 | none |
| `details.tree_rule` | `details` [C 5.5] | `"<shared>.<repo>"` (two integers), or `null` | always; `null` when no valid rule file judged the tree (3.5.16) | `"1.1"` | small code: the rule file of 3.5.16, and the build file [U Q1193; A, QW2Z] | none |
| `details.tree_read` | `details` [C 3.1] | `build-file`, `git`, `no-git`, `git-failed`, `git-timed-out`, `not-top`, `skipped`, `no-rule` | always | `"git"` | small code: the reason code of Q1195: how certify got the values above (3.5.16) [U Q1195; the words A, QW2Z; `no-rule` P, 3.7] | none |

- A build file that does not parse, or that has another form, counts as no file. The file of an older build has
  no `tree_rule`: it is valid, and `tree_rule` is then `null` [A, QW2Z].
- Each build carries the file [U Q647] [ADR-056Z](../decisions/entries/056Z-decisions-of-the-user-on-a-late-camera-failure-the-release-build-file-and-the-open-rows.md). A wheel from a checkout writes it from git. The sdist carries it,
  and a wheel built from the sdist copies it. The installer build of CI writes it from git before a step changes
  the tree, and `skellycam.spec` puts it into `datas`. Only a source root that is the top of its git work tree
  gives a commit; a source tree inside another repository gives none [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md). An error of git gives no commit and
  never fails the build. The build applies the tree rule of 3.5.16 [U Q1183].
- A run from a source checkout (a `.git` folder or file beside the package folder, as in an editable install)
  ignores the build file, because it can be stale. It reads the commit and the tree state from git (3.5.16)
  [U Q1178]. This replaces item 17 of [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) (`null` and `null` in a checkout).
- With a valid commit, `evidence.reasons` has no `no-commit`. With `tree_modified` `false`, it has no
  `modified-tree` [C 7.1]. The code must stop to add the two codes in all cases (today `run.py` adds them to each
  report). It adds `no-commit` only when `commit` is `null` or not 40 hex digits, and `modified-tree` only when
  `tree_modified` is not `false`. These are the common codes of [C 5.3], with their meaning there.
- Build order: this addition is step 1 of 3.6.7, with the fix of B1 (3.6.1). The order of 3.6.7 differs from
  Q575; the user agreed to it (Q626).
- Size: about 80 bytes more than today.

#### 3.5.3 Addition 2: the failure facts [U Q557]

A **failure row** is a camera row (`<label>:...`) from a step whose reason is a failure code of the
product [ux 4.6.3] (also `rate-low`, `rate-high`, `not-ready`, `first-frame-timeout`, `hung`), or
`crashed` that comes from `process-ended` (10.5), or `not-run` with `camera-in-use`. The B1 row of 3.6.1 is a
failure row too. A failure row has each key of this table that has a value [U Q594]. No other row has these keys,
with one exception: each row with the reason `crashed` has `exit_code` when the exit code is known [C 2.5]
[U Q627, MEE1 11]. The run collects these keys in `numbers`; `facts.with_facts` then moves them into `facts`, and it
leaves out a key with no value, because a fact of format 1.13.0 has the type of its fact and is never `null`
(report-format 3.4 and 5.9; item 7 of 3.10). The values come from the newest diagnostics dict of the camera (`CameraGroupManager.diagnostics()`, live or
closed), read after the failure, and from the failure object of the camera status (cap 12).

| Key | Place | Type and values | Present (else absent) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `native_code` | `numbers` | integer: the HRESULT (unsigned 32 bit), the errno, the NSError code, the OSStatus or the IOReturn | a failure row whose failure had a native code | `2147942405` (0x80070005, `E_ACCESSDENIED`) | run time: D-5 `native_code`; small code: the source keeps the native code of the first failure that had one (3.5.15 P2) | a code of the OS |
| `native_domain` | `numbers` | `hresult`, `errno`, `nserror`, `osstatus`, `ioreturn` | only beside `native_code` | `"hresult"` | run time: D-5 | closed name |
| `call` | `numbers` | a call name of [ux 4.6.3], with `reader-release`, `control-release` and `set-controls` (3.5.15 P1) | a failure row where a bounded call failed or hung | `"reader-release"` | run time: D-5 `call`; small code for the three new names | closed name |
| `stage` | `numbers` | a stage of cap 12 with `-` for each space: `detection`, `open`, `set-mode`, `start-stream`, `first-frame`, `set-controls`, `warm-up`, `rate-check`, `streaming`, `close`, `recording` | a failure row whose failure object has a stage; never on a `pass` row | `"first-frame"` | run time: `stage` of the failure object of the status | closed name |
| `first_fail_code` | `numbers` | a failure code of [ux 4.6.3] | a failure row whose first failure code differs from its reason | `"first-frame-timeout"` | small code: new D-5 key (3.5.15 P2) | closed name |
| `exit_code` | `numbers` | integer: the exit code of the camera process, of the session child or of the detection child (on Windows unsigned 32 bit, for example `3221225477` for 0xC0000005); never `null`: an unknown code is left out | each row with the reason `crashed` whose exit code is known [C 2.5]; a failure row with the reason `hung` when the hard end gave a code | `1` | small code: the main process puts the exit code of a camera process that ended into the kept diagnostics (D-5 `exit_code`, 3.5.15 P4); the session child and the detection child: the exit code of `multiprocessing` (run time) | number |

- `failed_calls` is dropped [U Q594].
- A failure row of a `rate` check has the failure keys only when they have a value. Usually it has none: its
  reason `rate-low` and the rate numbers of 3.5.6 say what failed.
- Size: about 30 to 150 bytes on each failure row. Other rows: none.

#### 3.5.4 Addition 3: the time of each step [U Q557, Q594]

The user decided [U Q594]: the time and the CPU stand one time for each step, in `details.steps[]` (3.6.3), not
on each row. A row has no `t_start_s` and no `seconds`.

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `step` | item of `details.steps` | a step name of 3.6.3 | always | `"open"` | small code | closed name |
| `t_start_s` | item of `details.steps` | seconds from `t0`, 2 decimals, 0 or more: the progress message of the first check of the step (9.6) | always | `1.02` | small code: the caller reads the run clock when it sends that message | number |
| `seconds` | item of `details.steps` | seconds, 2 decimals, 0 or more: from `t_start_s` to the result of the last check of the step | always; `null` when the step did not end | `12.31` | small code | number |

- A developer can order the failures of different cameras in time by the step of each failed check and by the
  `_at_s` keys of 3.5.6.
- Size: about 60 bytes for each step, about 0.5 kB for a run.

#### 3.5.5 Addition 4: the camera inventory [U Q557]

`details.cameras` is a list with one object for each unit of the run (each unit that the run checks,
also a busy unit), in the detection order. 3.6.3 adds the verdict keys (`result`, `failed`, `reason`), the name
keys of 9.4 and the exposure facts of 3.5.9. The module `details` also gets `cpu_logical` (3.5.8). It gets no
`logs_kept`: the format has no such field [U Q1704] (3.5.11).

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `label` | item | the label of 3.1 | always | `"cam.media-foundation.1532-0e05.0"` | run time | model and detection order only |
| `usb_link` | item | `USB 1`, `USB 2`, `USB 3`, `unknown` [req 3.2] | always | `"USB 3"` | run time in the product: `usb_connection.usb_link(path)`; small code: certify calls it after the detection, with a limit of 2 s for each camera (`unknown` at the limit) | closed name |
| `bcd_usb` | item | 4 lower-case hex digits: `bcdUSB` of the device descriptor (the USB version that the camera declares); or `null` | each system where the lookup is built (Windows first); `null` when not known | `"0320"` | small code: offset 6 of the `USB_NODE_CONNECTION_INFORMATION_EX` buffer that `_windows_usb_link` already reads; Linux: sysfs `version`; macOS: IORegistry `bcdUSB` [NV] | a model fact |
| `bcd_device` | item | 4 lower-case hex digits: `bcdDevice` (the firmware revision); or `null` | as `bcd_usb` | `"0105"` | small code: offset 16 of the same buffer; Linux: sysfs `bcdDevice`; macOS: IORegistry `bcdDevice` [NV] | a model and firmware fact |
| `controller` | item | integer, 0 or more: the index of the USB host controller in this report, in the order in which the units of the run first name it; or `null` | as `bcd_usb` | `0` | small code: the `CM_Get_Parent` walk of `_windows_usb_link`, on from the hub to the host controller; Linux: the PCI parent of the USB bus in sysfs; macOS: the parent chain of the IOUSBHostDevice [NV] | anonymous index; never an instance id or a location path |
| `controller_id` | item | `vvvv:dddd`, lower-case hex: the PCI vendor id and device id of the host controller; or `null` (not PCI, or not known) | as `bcd_usb` | `"8086:7ae0"` | small code: `VEN_` and `DEV_` of the hardware id; certify keeps only these two values | PCI ids are allowed facts [C 6]; never a bus address (rule 3) |
| `hub_depth` | item | integer, 0 or more: the hubs between the root port and the camera (0 is a root port); or `null` | as `bcd_usb` | `1` | small code: the count of hubs that the same walk passes, without the root hub | count; no port number, no hub chain |
| `driver_kind` | item | `uvc-inbox` (Windows `usbvideo.inf`; Linux `uvcvideo`), `inbox-other` (another INF that Windows ships), `third-party` (an `oem<n>.inf`), `unknown`; or `null` | Windows; Linux when its detection is built; `null` on macOS | `"uvc-inbox"` | small code: cfgmgr32 `DEVPKEY_Device_DriverInfPath` of the camera device; Linux: the diagnostics key `driver` | closed name; no provider name |
| `driver_version` | item | 1 to 4 integers with dots, at most 40 characters; or `null` | Windows; `null` elsewhere | `"10.0.26100.1150"` | small code: `DEVPKEY_Device_DriverVersion` | a version |
| `modes` | item | a list of at most 32 strings, each at most 48 characters, of the pattern `^(MJPG\|YUY2\|NV12) [1-9][0-9]{1,4}x[1-9][0-9]{1,4}@[0-9.]+(,[0-9.]+)*$`; the rates as 3.1 rounds them; ordered by area, then by format; `[]` when the modes were not read | always | `["MJPG 1280x720@30,60", "MJPG 1920x1080@30,60"]` | run time: `supported_modes` of the detection (MJPG at the floor; after 3c `capture_modes` with each format) | model facts |
| `modes_cut` | item | integer, 1 or more: the count of modes that the bound of 3.6.5 cut | only when the bound cut a mode | `3` | small code | count |
| `sample_time_kept` | item | `true`, `false`, `null` | each unit that opened | `true` | run time: D-2 | boolean |

- `unit_id`, `unit_ids_new` and `has_serial` are removed [U Q594, Q595].
- `modes` replaces the numbers of `<label>:detect` (3.6.2).
- Privacy: the report never holds an instance id (`USB\VID_...`, `PCI\VEN_...`), a location path
  (`PCIROOT(...)#USBROOT(...)`), a symbolic link (`\\?\usb#...`), a device path (`/dev/video<n>`), a
  serial, a port number or a hub chain (9.4). The controller is an anonymous index and PCI ids. No key has a
  name of rule 2 of [C 6], also not deep in `details`.
- The USB id of a unit is in its label, and its name is in its summary item (9.4), so the item does not repeat
  them. The name key of 9.4 (`name_usb`) is the one exception: it is only for a new USB id.
- Size: about 300 bytes for each unit, plus 25 bytes for each mode, at most about 1.5 kB for the mode list.

#### 3.5.6 Addition 5: frame timing [U Q557, Q594]

The timing comes from the product rate check and from the timing sidecar of the take. Both exist on
each system, so Windows quick has timing also without the `clock`, `sequence` and `time-gaps` rows.

**The rate rows.** A rate row is `<label>:rate`, and, when they are built, `<label>:rate:<mode>`,
`<label>:rate:<w>x<h>@60`, `<label>:auto-exposure:holds-rate:<mode>` and `<label>:group-open`.

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `interval_max_ms` | `numbers` of a rate row | ms, 1 decimal: the longest arrival interval of the window | each rate row from a step; `null` when the window did not end | `7004.2` | small code: `rate_interval_max_ms` | number |
| `interval_max_at_s` | `numbers` of a rate row | seconds from `t0`, 2 decimals: the end of the longest interval | as `interval_max_ms` | `13.95` | small code: `rate_interval_max_end_ns` (`perf_counter_ns`); certify subtracts `t0` | number |
| `long_intervals` | `numbers` of a rate row | integer: the intervals of the window over 1.5 periods | as `interval_max_ms` | `1` | small code: `rate_long_intervals` | count |
| `luma_mean` | `numbers` of a rate row (4.2) | as 4.2 | also on a rate row `fail`: from `rate_luma_mean` when the ring has no frame (19.1 item 7) | `141.3` | small code: the D-3 key `rate_luma_mean`, the mean grey value of the last frame of the window at 1/8 size (3.5.15 P5) | number |

- `window_frames` and `interval_p95_ms` of the rate row are dropped [U Q594]: the window is fixed (frames 6 to
  90), and the p95 sits on the 16 ms grid.
- `measured_fps` has 2 decimals [U Q627, MEE1 10]. The 16 ms arrival grid makes it good to about 0.5 % over the window of
  about 2.8 s [M review pass 2 of 2026-11-23: the C922 gave 29.84 and 30.00 fps in two runs 34 s apart]. The
  limit of 3 % is six times that error.

**The `records` rows**, from the timing sidecar that certify already reads. Each key stands on
`<label>:records:rows-complete` only [U Q627, MEE1 21]:

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `take_fps` | `numbers` of `rows-complete` | fps, 2 decimals: (n - 1) divided by the time from the first to the last arrival, over the n rows of the camera that are not `missing` | each such row from a step; `null` with fewer than 2 such rows | `29.97` | small code: sidecar `arrival_ns` | number |
| `interval_p95_ms`, `interval_max_ms`, `interval_max_at_s` | `numbers` of `rows-complete` | as on a rate row, over the arrival intervals of consecutive rows that are not `missing` | as `take_fps` | `48.0`, `64.1`, `17.87` | small code: sidecar `arrival_ns` and `t0` | numbers |
| `long_intervals` | `numbers` of `rows-complete` | the change of D-3 `long_intervals` in the take window (3.5.1) | each such row from a step; `null` when the source gives no value | `0` | run time: the diagnostics reads before and after the take | count |
| `discontinuity_flags` | `numbers` of `rows-complete` | the change of D-3 `discontinuity_flags` in the take window | as `long_intervals` | `0` | run time | count |

- `grid_16ms_share` is dropped [U Q594].
- `sample_time_kept` is a fact of the source: it stands one time in `details.cameras` [U Q627, MEE1 14].
- `sample_minus_arrival_p50_ms` and `sample_minus_arrival_p95_ms` leave the `records` rows. The clock rows hold
  the sample-minus-arrival numbers, one time (10.2) [U Q627, MEE1 21] [review pass 2, finding 2].
- A counter on a take row is always the change in the take window [U Q573]. The real full run of 2026-11-23 wrote
  counts since the open (`discontinuity_flags` 1 on two passing cameras, `frames` 396 for a take of 90 rows)
  [M review pass 2, finding 4]. This is a fault of the code (3.6.6).

**The `clock:near-arrival` row** (10.2). `jitter_p95_ms` comes from the 64 rows of `frame_log` that certify reads
after the stop. d is an arrival interval in ms, and P is the period of the mode.

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `jitter_p95_ms` | `numbers` of `<label>:clock:near-arrival` | ms, 2 decimals: the 95th percentile of the absolute value of d - P, over each d of 1.5 P or less | each such row from a step; `null` with fewer than 10 intervals | `14.67` | small code: `frame_log` | number |

- `grain_ms` is dropped [U Q594].
- Size: about 80 bytes on a rate row and about 120 bytes on `rows-complete`: about 0.8 kB for four cameras.

#### 3.5.7 Addition 6: the warnings of the take, the first gap, the exit codes [U Q557]

The exit codes are in 3.5.3 (`exit_code`). The take keys stand on `group:take:finished` only, and the gap keys on
`<label>:records:rows-complete` only [U Q627, MEE1 21].

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `take_warnings` | `numbers` of `group:take:finished` | a list of the codes of the manifest warnings (rec 6.6), each one time, sorted: `camera_dead`, `camera_file_short`, `camera_gap`, `take_error`; `[]` with no warning | each such row from a step; `null` when the manifest cannot be read | `["camera_gap"]` | run time: `warnings[].code` of the manifest that certify already reads | codes; `skellycam/REASON_CODES.md` must list each one, because `numbers` allows a list of reason codes only [C 3.4] |
| `take_error_kind` | `numbers` of `group:take:finished` | `disk-stall`, `write-error`, `files-not-completed`, `rows-differ`, `process-running`, `other` | only with a `take_error` | `"disk-stall"` | small code: from the fixed start of the `detail` of the first `take_error` (`take.py`): "disk stall" gives `disk-stall`, "write" gives `write-error`, "the files could not be completed" gives `files-not-completed`, "rows, expected" gives `rows-differ`, "its process still runs" gives `process-running`, else `other`. The detail is never copied: it holds the `camera_id` | closed name |
| `take_error_camera` (not written, review finding 7) | not in the report: a label is no value of a fixed vocabulary [C 3.4]; certify uses it for the rule of Q621 (3.6.10), and the `module` of the take row names the model | the label (3.1) of the camera of the first `take_error`, from its `camera_key` | only with a `take_error` that names a camera | `"cam.media-foundation.046d-085c.0"` | small code | a label |
| `free_gb` | `numbers` of `system:recording-space` (3.6.11) [U Q613] | GB (10^9 bytes), an integer: the free space of the volume of the recording folder | each such row from a step | `412` | new: `shutil.disk_usage` | number |
| `take_seconds` | `numbers` of `group:take:finished` | the length of the take (the old `seconds` of 4.5) | as today | `3.14` | run time | number |
| `first_gap_row`, `first_gap_from`, `first_gap_to` | `numbers` of `rows-complete` | integers from the `camera_gap` warning of this camera, `row=<k> from=<a> to=<b>` (the first gap, decision F of the user) | only with a `camera_gap` for this camera | `47`, `1188`, `1190` | run time: the fixed form of `take.py` | numbers |
| `dead_last_frame` | `numbers` of `rows-complete` | integer: `last_frame=<n>` of the `camera_dead` warning of this camera; `null` for `last_frame=none` | the row of a camera with `camera_dead`, also when it is the `fail` row of a wedge; absent otherwise | `212` | run time | number |

- Size: about 80 bytes on `group:take:finished` and about 40 bytes on a `rows-complete` row with a gap.

#### 3.5.8 Addition 7: the CPU during the open and the take [U Q557, Q594]

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `cpu_cores_used` | the items `open` and `take` of `details.steps` (3.6.3) | cores, 2 decimals: the CPU seconds of the session child and of each of its child processes in the window, divided by the length of the window | each such item; `null` when `psutil` fails | `1.42` | new: a sampler thread in the session child reads `psutil` `cpu_times` of the process tree at the start and at the end of the window (a process that starts in the window counts from its start) | number |
| `cpu_share_p95` | the same items | percent of all logical CPUs, 1 decimal, 0 to 100: the 95th percentile of the CPU use of the system, sampled each 0.25 s in the window | as `cpu_cores_used` | `37.5` | new: `psutil.cpu_percent(interval=None)` | number |
| `cpu_logical` | `details` | integer: the logical CPUs | always | `28` | run time: `psutil.cpu_count(logical=True)` | number |

- The open window is from the apply request to the end of the wait for the states (4.2). The take
  window is from `start_recording` to the return of `stop_recording` (4.5). The open window is one window for all
  cameras, so the values stand one time [U Q594].
- `cpu_share_p95` shows a load of other programs; `cpu_cores_used` shows the load of skellycam.
- 6.1 uses the same keys with the same meaning, in its own step item, and `cpu_logical` is in `details` only.
- Size: about 50 bytes on each of the two items.

#### 3.5.9 Addition 8: the exposure and gain context [U Q557, Q572, Q594]

| Key | Place | Type and values | Present (else) | Example | Source | Privacy |
|---|---|---|---|---|---|---|
| `exposure_before`, `exposure_before_auto` | item of `details.cameras` [U Q627, MEE1 14] | integer in the unit of `exposure_unit` / boolean; or `null` | each unit that opened; `null` when the source read no "before" value | `-6`, `true` | run time: D-4 `exposure_before`, `exposure_before_auto` (the first read of the open, before any set, ux 4.7) | numbers |
| `exposure_min`, `exposure_max`, `exposure_step`, `exposure_default` | item of `details.cameras` [U Q594] | integers in the unit of `exposure_unit`; or `null` (the KS route has no range) | each unit that opened | `-11`, `-2`, `1`, `-6` | run time: D-4 | numbers |
| `gain_value_at_m7`, `gain_auto_at_m7` | `numbers` of `<label>:settings-stick:image-effect` only (full) | native gain value (integer) / boolean; or `null` (no gain control) | each such row from a step | `32`, `true` | run time: D-4 `gain_value`, `gain_auto` of the dict that certify reads with `luma_at_m7` | numbers |
| `gain_value_at_m8`, `gain_auto_at_m8` | the same row | as above, from the dict that certify reads with `luma_at_m8` | each such row from a step | `61`, `true` | run time | numbers |

- `exposure` of the rate row is dropped [U Q594]. The exposure of the open is `exposure_open` of
  `details.limits` (3.6.3).
- On a route with no time unit, certify sets the steps 5 and 4 in place of -7 and -8 (4.3). The
  suffixes stay `_at_m7` and `_at_m8`, as for `luma_at_m7`.
- The "before" values explain `camera-not-restored`: a camera that fails its rate check is not restored
  (19.2 item 4), and the values tell what the camera had before the run.
- Size: about 150 bytes in each item of `details.cameras` and about 80 bytes on the `image-effect` row.

#### 3.5.10 The unit id: removed [U Q595]

The user removed the unit id on 2026-11-23 [U Q595]
([ADR-H2A0](../decisions/entries/H2A0-decisions-of-the-user-on-the-certify-report-shape.md)): a report only needs
to say if a camera model works. A unit gets a plain label (3.1). The label can differ between two runs. The
report has no `unit_id` and no `unit_ids_new`, and certify writes no key file `certify_unit_key`. The contract
allows a local unit id [C 6, commit `cf9c7a2`]; skellycam does not use that permission. This replaces Q558 of
[ADR-F6C3](../decisions/entries/F6C3-decisions-of-the-user-on-the-certify-report-fields.md) and item 9 of
[ADR-NQ77](../decisions/entries/NQ77-choices-of-the-certify-report-fields.md).

#### 3.5.11 The logs of the last run [U Q559, Q572]

- **The log windows.** The log windows of 3.10 item 9 replace the folder `certify_logs/` of this section. Each
  check that does not pass writes `<data folder>/certify/logs/<report id>/skellycam/<check>.log`, and the run keeps
  the windows of the 5 newest reports. The folder `certify_logs/`, its size bound of 64 files and
  `details.logs_kept` were not built (9.5). The windows replace them [U Q8, Q9].
- **The log files of the session.** The session child gives its camera processes the log folder `logs` in the
  work folder (`SKELLYLOGS_LOG_DIR`), unless the caller set that folder. The cleanup of 9.5 deletes it with the
  work folder. A window holds the log of the run and of the session child, not the log of the camera processes
  (3.10 item 9).
- **Never in the report.** Certify never copies a log line into the report, and never puts the path of a log or of
  a window in the report. A window has the private values replaced (3.10 item 9). The windows stay on the system.
  The person or the app can send them by another way; certify does not.
- **What the person sees [U Q627, MEE1 26].** The text of the app that offers the logs tells what they hold: "These files can
  hold the names of folders on this computer, which can hold your user name, and the ids of your cameras. Read
  them before you send them." A product log line prints the full path of the evidence file with the text of a
  `FileNotFoundError` [M review pass 2 of 2026-11-23]. That line is a product fault (3.6.14).
- The windows are the own store of skellycam [C 2.5], as `camera_checks.json` is. They are no item of
  `system_changes` (9.1). The key file of the unit id is removed (3.5.10).

#### 3.5.12 Size of the report [U Q572; changed by Q594 and 3.6.5]

- The relay refuses a file over 262,144 bytes (256 KiB), with each module report and the Markdown in
  it (`relay/README.md` of the contract). skellytracker shares the file: its full module was about 90 kB on
  2026-11-20 [M review of 2026-11-23].
- The bound of 128 KiB and 48 KiB of Q572 is replaced by the bound of 3.6.5 [U Q627, MEE1 19].

#### 3.5.13 Worked example [U Q572; slim form of Q594]

The values are examples, made up but near the real runs. They hold no real serial, path, host name or
user name. Each example shows only the rows that the case needs, in the slim form (3.6). The names come from
the list of known cameras (9.4).

**Case 1: a Kiyo Pro wedges at the open.** The Kiyo Pro gives no frame in 5 s. The close after the
failed open then hangs in the release of the source reader. The C922 and the C930e give no frame for
7 s.

```json
{"checks": [
 {"name": "cam.media-foundation.1532-0e05.0:opens", "result": "fail", "reason": "hung", "module": "Razer Kiyo Pro",
  "numbers": {"stage": "first-frame", "call": "reader-release", "first_fail_code": "first-frame-timeout", "exit_code": 1}},
 {"name": "cam.media-foundation.1532-0e05.0:not-reached", "result": "not-run", "reason": "prior-failure",
  "module": "Razer Kiyo Pro", "numbers": {"checks": 8}},
 {"name": "cam.media-foundation.046d-085c.0:rate", "result": "fail", "reason": "rate-low", "module": "Logitech C922",
  "numbers": {"measured_fps": 8.61, "luma_mean": 118.2, "interval_max_ms": 7004.2, "interval_max_at_s": 13.95,
   "long_intervals": 1}},
 {"name": "cam.media-foundation.046d-0843.0:rate", "result": "pass", "reason": null, "module": "Logitech C930e",
  "numbers": {"measured_fps": 30.0, "luma_mean": 106.4, "jpeg_kb_mean": 129.6, "interval_max_ms": 48.1,
   "interval_max_at_s": 6.71}}],
 "cleanup": [
 {"name": "release:cam.media-foundation.1532-0e05.0", "result": "fail", "reason": "camera-wedged", "module": "Razer Kiyo Pro"}],
 "details": {"steps": [{"step": "open", "t_start_s": 1.02, "seconds": 12.31, "cpu_cores_used": 0.61, "cpu_share_p95": 9.8}],
  "cameras": [
  {"label": "cam.media-foundation.046d-0843.0", "result": "pass", "failed": null, "reason": null, "usb_link": "USB 2",
   "bcd_usb": "0200", "bcd_device": "0013", "controller": 0, "controller_id": "8086:7ae0", "hub_depth": 1,
   "driver_kind": "uvc-inbox", "driver_version": "10.0.26100.1150", "modes": ["MJPG 1280x720@30", "MJPG 1920x1080@30"]},
  {"label": "cam.media-foundation.046d-085c.0", "result": "partial", "failed": "rate", "reason": "rate-low",
   "blocked_by": "cam.media-foundation.1532-0e05.0", "usb_link": "USB 2",
   "bcd_usb": "0200", "bcd_device": "0016", "controller": 0, "controller_id": "8086:7ae0", "hub_depth": 1,
   "driver_kind": "uvc-inbox", "driver_version": "10.0.26100.1150", "exposure_before": -5, "exposure_before_auto": true,
   "modes": ["MJPG 1280x720@30,60", "MJPG 1920x1080@30"]},
  {"label": "cam.media-foundation.1532-0e05.0", "result": "fail", "failed": "opens", "reason": "hung", "usb_link": "USB 3",
   "bcd_usb": "0320", "bcd_device": "0105", "controller": 0, "controller_id": "8086:7ae0", "hub_depth": 0,
   "driver_kind": "uvc-inbox", "driver_version": "10.0.26100.1150", "modes": ["MJPG 1280x720@30,60", "MJPG 1920x1080@30,60"]}]}}
```

What a developer can now conclude: the Kiyo Pro failed first with `first-frame-timeout`, and the hang
came after, in the reader release of the close (`call`), so the process ended hard (`exit_code` 1).
The 7 s stall of the C922 ends at 13.95 s, near the end of the open step (1.02 s to 13.33 s), and
its light and its other intervals are normal: the C922 failure is a result of the Kiyo Pro, not of the
C922. The wedge rule of 3.6.10 tells it: the C922 item is `partial` with `blocked_by`, not `fail`. All three
cameras are on one controller, so that controller or its driver stack is the first suspect. How often this wedge comes needs `<label>:cycles` (3.5.14).

**Case 2: a generic camera gives 25.7 fps in a 30 fps mode.** It stays in manual exposure after the
run. Its USB id `4c4a:4a55` is not in the list of known cameras, so its name comes from the device (9.4).

```json
{"checks": [
 {"name": "cam.media-foundation.4c4a-4a55.0:opens", "result": "pass", "reason": null, "module": "USB Camera",
  "numbers": {"seconds_to_first_frame": 0.088}},
 {"name": "cam.media-foundation.4c4a-4a55.0:rate", "result": "fail", "reason": "rate-low", "module": "USB Camera",
  "numbers": {"measured_fps": 25.74, "luma_mean": 141.3, "interval_max_ms": 48.2, "interval_max_at_s": 6.12,
   "long_intervals": 0}}],
 "cleanup": [
 {"name": "release:cam.media-foundation.4c4a-4a55.0", "result": "fail", "reason": "camera-not-restored", "module": "USB Camera"}],
 "details": {"limits": {"rate_tolerance": 0.03, "exposure_open": -7},
  "cameras": [
  {"label": "cam.media-foundation.4c4a-4a55.0", "result": "fail", "failed": "rate", "reason": "rate-low",
   "name_usb": "USB Camera", "usb_link": "USB 2", "bcd_usb": "0200", "bcd_device": "0100",
   "controller": 0, "controller_id": "8086:7ae0", "hub_depth": 0, "driver_kind": "uvc-inbox",
   "driver_version": "10.0.26100.1150", "exposure_before": -6, "exposure_before_auto": true,
   "exposure_min": -11, "exposure_max": -2, "exposure_step": 1, "exposure_default": -6,
   "modes": ["MJPG 640x480@30", "MJPG 1280x720@30", "MJPG 1920x1080@30"]}]}}
```

What a developer can now conclude: no interval is longer than 1.5 periods, so the camera loses no frame
and does not stall: it gives a steady rate below its declared rate. At -7 (7.8 ms) the exposure cannot
limit 30 fps, and the image is bright (141.3), so more light does not help: the camera is slower than
its mode (the limit `rate-below-declared` of 11.2). It was in auto exposure before the run
(`exposure_before_auto` `true`). The product does not restore a camera whose loop failed (19.2 item 4),
so the camera stays in manual. The reopen of phase G (8.3, decided, not built) is the fix.

**Case 3: a Kiyo Pro whose change from -7 to -8 barely changes the image (full).**

```json
{"checks": [
 {"name": "cam.media-foundation.1532-0e05.0:settings-stick:readback", "result": "pass", "reason": null,
  "module": "Razer Kiyo Pro",
  "numbers": {"exposure_readback_open": -7, "exposure_readback": -8, "exposure_unit": "log2-s",
   "control_path": "iam"}},
 {"name": "cam.media-foundation.1532-0e05.0:settings-stick:holds", "result": "pass", "reason": null,
  "module": "Razer Kiyo Pro", "numbers": {"exposure_later": -8}},
 {"name": "cam.media-foundation.1532-0e05.0:settings-stick:image-effect", "result": "fail", "reason": "no-image-effect",
  "module": "Razer Kiyo Pro",
  "numbers": {"luma_at_m8": 130.8, "luma_ratio": 0.962, "gain_value_at_m7": 32,
   "gain_auto_at_m7": true, "gain_value_at_m8": 61, "gain_auto_at_m8": true}}],
 "details": {"limits": {"luma_ratio_time_unit": 0.85},
  "cameras": [{"label": "cam.media-foundation.1532-0e05.0", "result": "partial", "failed": "settings-stick:image-effect",
   "reason": "no-image-effect", "exposure_min": -11, "exposure_max": -2, "exposure_step": 1, "exposure_default": -6}]}}
```

What a developer can now conclude: the camera took -8 and kept it (the read-back and the later read),
and -8 is inside its range, so the set works. Its gain was on auto and rose from 32 to 61 when the
exposure halved: the camera's own auto gain made up most of the change. The check then measures the
auto gain, not the exposure. After 3c the same apply sets gain to manual (4.3 step 2). With an equal
gain at -7 and -8, the reading would be different: the firmware would ignore the step.

**Case 4: one lost frame in a take (`camera_gap`, full).**

```json
{"checks": [
 {"name": "group:take:finished", "result": "pass", "reason": null,
  "numbers": {"cameras": 3, "take_seconds": 3.14, "file_system": "ntfs", "take_warnings": ["camera_gap"]}},
 {"name": "cam.media-foundation.046d-0843.0:records:rows-complete", "result": "pass", "reason": null,
  "module": "Logitech C930e",
  "numbers": {"rows": 90, "take_fps": 29.97, "interval_p95_ms": 48.0, "interval_max_ms": 64.1,
   "interval_max_at_s": 17.87, "first_gap_row": 47,
   "first_gap_from": 1188, "first_gap_to": 1190}},
 {"name": "cam.media-foundation.046d-0843.0:records:gaps-explained", "result": "pass", "reason": null,
  "module": "Logitech C930e", "numbers": {"gaps": 1, "replaced": 1}}],
 "details": {"steps": [{"step": "take", "t_start_s": 16.20, "seconds": 4.71, "cpu_cores_used": 1.31, "cpu_share_p95": 18.4}]}}
```

What a developer can now conclude: the camera skipped source frame 1189 at row 47, at 17.87 s, in the
middle of the take and not at its end. The source counted no long interval and no discontinuity, so
the camera gave each frame on time. The waiting place replaced one frame (`replaced` 1), so the loop of
skellycam was late one time. The system was not busy (`cpu_share_p95` 18.4 %), so the next place to
look is the loop at 17.87 s in the kept logs (3.5.11).

#### 3.5.14 What these fields still cannot answer [U Q572]

- How often a wedge comes (one open in 10 to 30): `<label>:cycles` (8.2, not built).
- An exposure that a camera loses at a reopen: `<label>:settings-stick:each-open` (5.2, not built).
- An exposure cliff (28.1 fps at -6, 22.3 fps at -5) and noisy windows: the sweep
  `<label>:exposure:<base>` with two windows for each step (5.2, not built).
- A 60 fps mode that gives 30: the 60 fps checks of phase F (8.2, not built).
- Why each camera slows down in one long exposure: `group:contention` and `group:open` with the retry
  alone (4.2, 6.1, not built). `controller` only shows which cameras share a controller.
- Which program holds a camera: `system:camera-apps` (6.2, not built). `native_code` only tells "in
  use" from "access denied".
- Which control a camera did not get back at the end: the cleanup facts are not decided.
- Where a session crash came from, and which device hung the detection: not decided.
- Where a driver call blocks inside Media Foundation or the kernel: a trace on request (WPR, usbmon).
  The kept logs show only the order of the calls.
- The physical port, the cable and the hub model: only the person knows them.

#### 3.5.15 Build order [U Q572, Q575]

The product changes come first, because without them the failure facts of a wedge stay `null`. Each
change has its tests.

| # | Change | Kind | Needed for |
|---|---|---|---|
| P1 | `CALLS` of `media_foundation/source.py` gets `the reader release` (`reader-release`) and `the control interface release` (`control-release`). A hung `a control call` records `set-controls`; a control call that returns an error still records nothing (U14). [ux 4.6.3] lists the three names. | product | `call` of case 1 |
| P2 | The source keeps `first_fail_code`: the code of the first failure of the open, also when a later hang (for example in the close after a failed open) gives the code `hung`. It keeps the native code of the first failure that had one in `native_code`. | product | `first_fail_code` of case 1 |
| P3 | The dict of a hung camera reaches the main process: before `os._exit(1)`, `hard_end` publishes the dict with the failure and waits for the pipe at most 1 s, as `_flush_diagnostics` does. Check first that the failure state is set before the hard end, so that `_mark_ended` does not replace a `hung` failure with `process-ended`; `_mark_ended` keeps a code that is already set. | product | each failure fact of a hang |
| P4 | `exit_code` (D-5): the main process puts the exit code of a camera process that ended into the kept diagnostics (the form of `_note_failure`). | product | `exit_code` |
| P5 | The rate window keys (D-3) of the start-up rate check: `rate_interval_max_ms`, `rate_interval_max_end_ns`, `rate_long_intervals`, `rate_luma_mean` (`rate_window_frames` and `rate_interval_p95_ms` are dropped, Q594). | product | the rate rows of 3.5.6 |
| P6 | `usb_connection.py`: `usb_facts(path)` gives `usb_link`, `bcd_usb`, `bcd_device`, `controller_id`, `hub_depth`, `driver_kind` and `driver_version` from the walk of `_windows_usb_link` (Windows first). | product | 3.5.5 |
| P7 | Each build writes or carries `skellycam/build_info.json`: the wheel, the sdist, a wheel from the sdist and the installer (3.5.2) [U Q647]. | build | 3.5.2 |
| C1 | The run clock and `details.steps` (3.5.4, 3.6.3); `take_seconds`. | certify | each `_at_s` key |
| C2 | The failure facts of 3.5.3. It can land before P1 to P4, with `null` values. | certify | 3.5.3 |
| C3 | `details.cameras` with the verdict and the names of 3.6.3 and 9.4 (needs P6 for the USB keys). No unit id (Q595). | certify | 3.5.5, 3.6.3 |
| C4 | The take timing, the warnings and the first gap of 3.5.6 and 3.5.7. | certify | cases 4 and 5 of the lab |
| C5 | The exposure and gain context of 3.5.9. | certify | case 3 |
| C6 | The CPU sampler of 3.5.8, into the `open` and `take` steps. | certify | 3.5.8 |
| C7 | The log folder of 3.5.11. | certify | 3.5.11 |
| C8 | The rate rows of 3.5.6 (needs P5). | certify | cases 1 and 2 |
| C9 | The validator `skellycam/tests/certify/report_rules.py` and the tests T-CERT-77 to T-CERT-90 and T-CERT-91 to T-CERT-111 (17); `skellycam/REASON_CODES.md` lists the warning codes of `take_warnings` and the vocabularies of this section. | certify | each field |

Order [U Q575]: P3, P1, P2 and P4; then C1, C2, P6 with C3, C4, C5, C6, C7, then P5 with C8. C9
comes with each step. P7 can come at any time. 3.6.7 puts the fix of B1, P7 and the steps of the report shape
(steps 1 to 9) before P3, P1, P2 and P4 (step 10). This replaces the order of Q575 [U Q626] (3.6.7). The build starts only after the branch of the third
fix lane (`dom/fix-lane-3`) is merged into `dom/integration` [U Q575].

#### 3.5.16 Git in a source checkout, and the tree rule [U]

The user decided this on 2026-12-04: Q1178, Q1180, Q1181, Q1195 and Q1196
([ADR-9KCP](../decisions/entries/9KCP-decisions-of-the-user-on-the-commit-and-the-tree-state-from-git.md)),
Q1183 to Q1188, Q1190 and Q1193
([ADR-Y80S](../decisions/entries/Y80S-decisions-of-the-user-on-the-tree-rule.md)), and Q1194, Q1198 and Q1199
([ADR-3WYP](../decisions/entries/3WYP-decisions-of-the-user-on-the-review-of-the-tree-rule.md)), and Q1201
([ADR-G8ZC](../decisions/entries/G8ZC-decision-of-the-user-personal-ignore-files-do-not-count-q1201.md)), and on
2026-12-07 Q1212 ([ADR-1W8K](../decisions/entries/1W8K-decision-of-the-user-an-untracked-gitignore-is-a-change-q1212.md)). [P] marks a
choice of a lane
([ADR-QW2Z](../decisions/entries/QW2Z-choices-of-the-certify-git-identity-and-tree-rule-spec.md) and, for rule 9,
[ADR-F1AB](../decisions/entries/F1AB-choices-of-the-untracked-gitignore-lane.md)). The user accepted these choices as
a group on 2026-12-08 (Q1320).
Built on 2026-12-04 (`skellycam/core/certify/source_tree.py`, `run.py`, `tools/build_info.py`); the kit does not hold the two kit units yet (T-CERT-206 waits). [O] is a fact read in the code at commit `f72c031bd` or run on the Windows system of the lane (git
2.43.0.windows.1, Python 3.13.18), [I] is inferred, and [NV] is not verified.

**Which source gives the values.**

1. A frozen build (`sys.frozen` is true) reads only the build file of 3.5.2. It runs no git.
2. An installed package reads only the build file. It runs no git. A package is installed when there is no `.git`
   folder and no `.git` file beside its package folder (the test of `build_values` in `run.py` today [O]).
3. A source checkout has a `.git` folder or a `.git` file beside the package folder. It ignores the build file.
   It reads git in the source root, the folder above the package folder [U Q1178].

The contract allows rule 3 (format 1.10.0, section 2.5, at `661a25a` of skellycertify; skellycertify
[ADR-9HHK](https://github.com/domisjustanumber/skellycertify/blob/661a25a95c82983dadf3f00e34847c0f12047161/decisions/entries/9HHK-git-at-run-time-only-for-a-source-checkout.md)):
"A package that runs from a source checkout can read git to get its commit and the state of its tree [...]. A frozen
or installed build must not need git" [C 2.5]. This is the contract sentence of Q1181. Rule 3 does not need git:
with no git, the values are `null`.

**What the rule stops** [U Q1199]. The rule stops accidents: a stray file, a rewritten lockfile, a debug edit, a
file that a person hid from git. It is not a guard against a person who cheats on purpose: a writer can put
`false` in its own report. These things stay outside the rule: the virtual environment and its `.pth` files,
`PYTHONPATH`, editable installs of sibling repositories, a working folder outside the clone (Python puts the working
folder on `sys.path`), a `.pyc` file planted in a `__pycache__` folder, and a root folder with no `__init__.py`
(a namespace package).

**The four git calls of a source checkout.** Each call starts with
`git --no-optional-locks --no-replace-objects -c core.fsmonitor=false`. The working folder is the source root.
The calls write nothing in the repository: T-CERT-195 checks `.git/index`.

1. Identity: `rev-parse --show-prefix HEAD`. The first line must be empty: then the source root is the top of its
   own work tree. The second line must be 40 lower-case hex digits. At the top of a work tree this call prints an
   empty line and then the commit [O].
   - 1a. The rule file in the commit [C 3.2; P, 3.7]: `ls-tree -z --full-tree HEAD -- certify-tree-rule.toml`.
     It gives one record `<mode> blob <id>\t<path>` when the commit holds the file, and no output when it does
     not. A folder or a submodule at that path gives a `tree` or a `commit` record: that is no rule file [P].
   - 1b. The committed rule file [C 3.2; P, 3.7]: `cat-file blob <id>`, with the id of call 1a. Its bytes give
     `package.tree_rule` (rule 7). Call 1b runs only after a `blob` record of call 1a.
2. Listing: `ls-files -v -z --cached --others --exclude-per-directory=.gitignore`. Each record is a tag, a space
   and a path, from the work-tree top. The tag `?` is an untracked file that no `.gitignore` file ignores. The tag `M` is an unmerged entry.
   A lower-case tag is a file marked `assume-unchanged` (`h` [O]). The tag `S` is a file marked `skip-worktree`
   [O]; `s` is a file with both marks [I]. `git status` does not show an edit of a marked file [O]. This one call
   gives the untracked files, the unmerged entries and the marked files [P: it replaces `status`].
3. Changes: `-c core.fileMode=false -c diff.autoRefreshIndex=false diff HEAD --raw --numstat -z --no-renames
   --no-abbrev --ignore-submodules=none`. It compares each tracked file with the commit, after the line-end
   conversion of `.gitattributes`. A `--raw` record (`:<old mode> <new mode> <old id> <new id> <status>`, then the
   path) comes for each candidate path, also for a file whose time changed but not its content. A `--numstat` record
   (`<added>\t<deleted>\t<path>`) comes for a path whose content differs after the conversion, for a mode change,
   and for a submodule with a change (`0\t0`) [O]. A file that differs from the commit only in its line ends gets a
   `--raw` record and no `--numstat` record, with each value of `core.autocrlf` [O]. `diff.autoRefreshIndex=false`
   is necessary: with the default, `git diff` writes `.git/index`, also with `--no-optional-locks` [O].
   `--ignore-submodules=none` is necessary: with `diff.ignoreSubmodules=all` a changed submodule gives no record
   [O]. `--no-replace-objects` is necessary: a replace reference can hide a change [O]. `--no-ext-diff` and
   `--no-textconv` are not in the call: `diff.external` and a textconv change neither `--raw` nor `--numstat` [O].
4. Ignored files in code: `ls-files -z --others --ignored --exclude-per-directory=.gitignore -- <each code root>
   ":(top,glob)*.py" ":(top,glob)*.pyc" ":(top,glob)*.pyd" ":(top,glob)*.so" ":(top,glob)*/__init__.py"
   ":(top,glob,icase)**/.gitignore"`. It
   gives each ignored file in the code roots of `[repo]`, each ignored untracked `.gitignore` file at each depth
   (rule 9) [U Q1212], and each ignored file in the source root that
   `python -m skellycam` can import, because Python puts the source root on `sys.path` [I]. A `.pth` file in the
   source root does nothing: Python reads `.pth` files only in a site folder [I]. A `.gitignore` line decides what
   git shows, not what Python imports: `lib/`, `var/`, `*.so` and `*.py[cod]` (`*.pyd`) of `.gitignore` can hide
   a new module in `skellycam/` [O lines 29, 33, 18, 14]. Call 4 lists `skellycam/lib/new.py` and
   `skellycam/x.pyd` in a temporary repository with these lines [O]. The root patterns make git walk into the
   ignored folders: on the worktree of the lane call 4 took 45 ms with the code roots only and 127 to 176 ms with
   the root patterns, warm [O]; the reviewer measured about 300 ms on the main checkout (3826 folders). No
   cheaper git form was found; the cost stays inside the deadline. The pathspec of rule 9 adds no measurable time:
   277 to 309 ms without it and 278 to 289 ms with it on the main checkout, warm, three runs each [O, 2026-12-07].

The ignore files of the person (`core.excludesFile`, `.git/info/exclude`) do not apply in calls 2 and 4: they use
`--exclude-per-directory=.gitignore`, not `--exclude-standard` [U Q1201,
[ADR-G8ZC](../decisions/entries/G8ZC-decision-of-the-user-personal-ignore-files-do-not-count-q1201.md)]. Thus a
personal ignore line cannot hide an unknown file outside the code roots (for example `notes.txt` or `uv.toml`), as
Q1183 needs [O]. The tracked `.gitignore` files apply. An untracked `.gitignore` file also applies in calls 2 and
4, but the file itself is a change: it is class A unless its path matches `allowed` (rule 9) [U Q1212,
[ADR-1W8K](../decisions/entries/1W8K-decision-of-the-user-an-untracked-gitignore-is-a-change-q1212.md)]. Thus `.venv/.gitignore` with `*` keeps `.venv/` class B,
and an untracked `tools/.gitignore` with `*` makes the tree modified, although it hides itself and `tools/new.py`
from call 2 [O]. On Windows git also obeys `tools/.GITIGNORE` [O], so the pathspec of call 4 has `icase`. A file
that only a personal ignore line hides, for example `*.swp` or
`.env`, gives `modified-tree` unless `allowed` names it [U Q1201]. A harmless pattern of that kind goes into
`allowed` of `[shared]` through the kit when it comes up.

Rules of the calls (the build tool follows them too, with the changes under "The build"):

- **Start** [P]. Certify starts git with `subprocess.Popen` as a list (`GIT`, a module list, default
  `["git"]`), with no shell, with `stdin` from `subprocess.DEVNULL`, with `stdout` and `stderr` in temporary
  files (not pipes), and with `CREATE_NO_WINDOW` on Windows. A call that ends in time with exit code 0 is read
  from its files.
- **Time limit** [P]. The calls share one deadline of 10 s. Each call waits at most for the time that is left.
  At the deadline, certify kills the process tree of the call (`psutil`, children first), then waits at most 1 s
  for the killed processes (`psutil.wait_procs` and `Popen.wait`). It reads no output after a kill. The output
  files are `tempfile.TemporaryFile` objects, and an error of their cleanup is ignored. With this wait no process
  of the tree was alive and the cleanup gave no error on the system of the lane [O]. `subprocess.run(timeout=...)` is not enough: it kills git, then waits for its pipes, which a child
  of git keeps open. On the system of the lane, a git alias that sleeps 8 s with `timeout=2` returned after
  8.0 s [O]. A child of git can come from a clean filter, a textconv or a hook of the configuration [I].
- **No answer** [U Q1195]. Git is not found (`OSError`), a call ends with an exit code that is not 0, the
  deadline passes, or call 1 gives no commit at the top of the work tree. Then `commit`, `tree_modified` and
  `tree_rule` are `null`, and `details.tree_read` gives the reason. Certify never fails because of git.
- **No `safe.directory` override** [U Q1195]. Git that refuses a folder of another owner ("dubious ownership")
  gives no answer. Thus the configuration of a repository of another user (for example `core.fsmonitor`) never
  runs [I].
- **The environment of git** [P]. Certify removes each variable whose name starts with `GIT_`, except
  `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_NOSYSTEM` (they name the configuration files of the
  person, as `HOME` does). Then it sets `GIT_TERMINAL_PROMPT=0`. Thus a run from a git hook or from
  `git rebase --exec` reads the source root, and the variables of a caller (`GIT_DIR`, `GIT_INDEX_FILE`,
  `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT`, `GIT_ATTR_SOURCE`, `GIT_REPLACE_REF_BASE` and the others) change
  nothing.
- **Decode.** Certify decodes the output as UTF-8 with `errors="replace"`. A name that does not decode never
  fails the read.
- **When** [P]. Certify reads git one time for each report, in `_report`, after the run. There is no cache: the
  session child imports the files that are on the disk at the run. The read is outside the budget of the levels:
  it can give no `over-budget`. It adds at most 11 s to the bound of the call (9.3). When a cancel or an
  abandon is set at the end of the run, certify does not read git in a source checkout: the three values are
  `null` and `details.tree_read` is `skipped`. A frozen or installed build still reads its build file [P].
- **Privacy.** Only a commit that matches `COMMIT` of `run.py`, one boolean, the rule version, the sha256 of the
  committed rule file and one word of `details.tree_read` leave the read. No path, file name, branch, remote URL, user name or text of git goes into
  the report or the log [C 6].

`details.tree_read` is the reason code of Q1195 [U Q1195; the words P]: `build-file` (rules 1 and 2), `git` (all
calls answered), `no-git` (git not found), `git-failed` (an exit code that is not 0), `git-timed-out`, `not-top`
(call 1 gave a prefix or no commit, for example a source tree inside another repository), `skipped` (a cancel or
an abandon), `no-rule` (call 1a: the commit holds no rule file; rule 7) [P, 3.7].

**The tree rule** [U Q1183, Q1184, Q1186]. There are two classes. Class B is a path that matches a pattern of
`allowed`. A path of class B does not count, and the report does not give it. Class A is each other path. One path
of class A makes `tree_modified` true. There are no counts of a class in the report [U Q1186].

**Why class B is safe** [P; asked by the contract owner]. Class B is a condition, not only a list: no file of
class B is imported or run by the product at run time. A repository whose product reads or runs a file under an
allowed folder must list that file as code in its `[repo]` table (`code`, rule 8). For skellycam the condition
holds:

- The product imports nothing from `.github/`, `.githooks/`, `tools/`, `docs/`, `decisions/` or `specs/`, and
  opens no path there [O at this commit; T-CERT-215 checks the imports and the path names]. (`tools/` is not in
  `allowed`: it is class A.)
- A git hook runs only for a git command that has a hook, for example `commit`, `checkout` or `merge`. The four
  calls (`rev-parse`, `ls-files` and `diff`) start no hook [I], and `-c core.fsmonitor=false` stops the monitor
  hook.
- A workflow of `.github/` acts only in CI, on a committed tree.
- The Electron UI is in `skellycam-ui/`, which is class A.

1. Call 2: a record with the tag `?` gives a path. The path is class B when it matches a pattern of `allowed` of
   `[shared]` or of `[repo]`; else it is class A. A record with the tag `M` (unmerged) is class A. A record with a
   lower-case tag, or with `S`, is class A, also when the file has no edit [U Q1199]. A record with another tag
   (`H`) does not count; call 3 decides.
2. Call 3: each path with a `--numstat` record is a change, unless it is mode-only. It is class B when it matches
   `allowed`; else it is class A. A path with a `--raw` record and no `--numstat` record does not count: its
   content is the content of the commit, also when its line ends differ [U Q1194]. A change is mode-only when its
   `--raw` status is `M`, its two modes differ and each is `100644` or `100755`, and its `--numstat` record is
   `0\t0` or its two object ids are equal and not all zeros [U Q1198]. A mode-only change does not count. Thus a
   binary file whose mode changed (`-\t-`, equal ids) does not count [O], and a submodule with a change
   (`160000`, `0\t0`) counts [O]. A `0\t0` record with the status `A` or `D` (an empty file added or deleted)
   counts. A binary file whose content changed gives `-\t-` and counts. The status `T` (a type change, for example
   a file that became a symbolic link) counts.
3. Call 4: a path is class B when it matches a pattern of `ignored_in_code` of `[shared]` or of `[repo]`; else it
   is class A [U Q1184]. A `.gitignore` file of call 4 follows rule 9.
4. The rule file `certify-tree-rule.toml` is always class A, also when the file allows itself [P].
5. `tree_modified` is true when one path is class A. It is false when no path is class A.
6. A pattern matches by `PurePosixPath(path).full_match(pattern, case_sensitive=False)` (Python 3.13). A final `/`
   of a path is removed first. A pattern with no `/` matches a name in the source root only: `*.md` does not match
   `a/b.md` [O]. `**/` matches each depth, also none: `**/Thumbs.db` matches `Thumbs.db` [O]. Call 2 gives files,
   except a nested repository, which it gives as one folder path (`nested/`). A folder path is class A unless a
   pattern matches it: `docs/**` matches `docs/nested` but not `docs` [O].
7. A commit with no rule file (call 1a gives no `blob` record) gives `tree_modified` `null`, `tree_rule` `null` and
   `details.tree_read` `no-rule`. The read stops after call 1a [C 3.2; skellycertify ADR-BDJ3]. When the commit
   holds the rule file and the tree has no rule file, or a rule file that does not parse or has another form,
   `tree_modified` is true and `details.tree_rule` is `null` [P; C 3.2]. A committed rule file that does not
   parse or has another form gives `package.tree_rule` `null` (3.7). The rule file is tracked, so it is
   missing or broken only after a change, or at a commit with a broken file (T-CERT-205 stops that). Call 4 then
   has no code roots, so the read stops after call 1b (T-CERT-194 counts the calls).
8. A path that matches a pattern of `code` of `[repo]` is class A in calls 2, 3 and 4, also when it matches
   `allowed` or `ignored_in_code` [P]. `code` is optional; with no key it is empty. Call 4 lists only the code
   roots and the root patterns, so a file of `code` that a `.gitignore` line can hide needs its folder in
   `code_roots` too.
9. An untracked `.gitignore` file is class A, unless its path matches a pattern of `allowed` [U Q1212]. The name
   matches with no case (`.GITIGNORE`). The file can be in call 2 (tag `?`) or, when a `.gitignore` line ignores
   it, in call 4. In call 4 it is judged with `allowed`, not with `ignored_in_code`. The files that it hides need no
   rule: the file itself already makes the tree modified. Under an allowed folder it can hide only files of that
   folder, which are class B, or a file of `code`, which rule 8 covers [P]. The rule applies also to the root
   `.gitignore` when it is untracked. `uv build` (uv 0.13.7) writes `dist/.gitignore` with `*` into its output
   folder [O]. Thus `allowed` of `[shared]` version 2 names the one file `dist/.gitignore`, not `dist/**`: a new
   file in `dist/` that no committed `.gitignore` ignores stays class A [P]. The product imports and runs nothing
   from `dist/`. The UI build (`tsc`, `vite build`, `electron-builder --dir`) wrote no `.gitignore` [O]; the
   PyInstaller step and the NSIS installer step were not run (no `.gitignore` in the source of PyInstaller 6.22.3
   and of `app-builder-lib` [I]).

What follows from the rule:

- An unknown untracked file, for example a scratch script or `notes.txt`, gives `modified-tree` [U Q1183].
- `uv.lock` and `skellycam-ui/package-lock.json` are class A: a changed lockfile gives `modified-tree`
  [U Q1185]. `skellycam-docs/package-lock.json` is class B (`*-docs/**`).
- A tracked file that differs from the commit only in its line ends is not a change [U Q1194]. A file with a real
  change of content counts, also when its line ends changed too [O]. This needs the kit line-ends block of
  `.gitattributes` (`* text=auto eol=lf`): with no attribute and `core.autocrlf=false`, git sees a CRLF copy as
  new content, and it counts [O]. T-CERT-205 checks that the block is there. The limits: a file that the commit
  holds with CRLF or mixed line ends, saved again with LF, counts [I] (the line-ends check of AGENTS.md keeps the
  committed files LF); a small `core.bigFileThreshold` (for example `1`) makes a CRLF copy count (`-\t-`) [O]; a
  `-text` attribute in `core.attributesFile` makes a CRLF copy count [O], and `.git/info/attributes` can do the
  same [I].
- A change of a mode bit never counts [U Q1198]: `-c core.fileMode=false` covers the work tree, and rule 2 covers a
  mode change in the index.
- A file marked `assume-unchanged` or `skip-worktree` gives `modified-tree` [U Q1199]. A sparse checkout marks
  each file outside its cone `skip-worktree`, so it always gives `modified-tree` [O, the review]. `core.ignoreStat=true` marks
  each added file `assume-unchanged` [I], with the same result.
- The tests folder `skellycam/tests/` is in a code root, so a change in it is class A.

**Steps for a tester in a source checkout** [U Q1185, Q1195]. Run `uv sync --locked`, and run `uv run --locked` for
each `uv run`. Run `npm ci` in `skellycam-ui/`, not `npm install`. Keep no extra file in the clone. Use a full
clone, not a partial clone [P]: in a partial clone a git call can fetch over the network [I, NV]. To make the tree
clean, move each extra file out, restore each changed file with `git restore`, and remove each mark with
`git update-index --no-assume-unchanged <file>` or `--no-skip-worktree <file>`. Do not use a sparse checkout. To
leave one, run `git sparse-checkout disable`, then `git restore .` (`--no-skip-worktree` alone leaves the file
deleted in the work tree, which is a change). When git refuses the clone
("dubious ownership"), run `git config --global --add safe.directory <the folder of the clone>` one time. The docs
of a later docs lane give these steps to the tester.

**The rule file** [U Q1187]. The rule is in the file `certify-tree-rule.toml` in the source root. A kit block
holds the shared part. The repository owns the table `[repo]` after the block. `tomllib` (standard library) reads
it. The kit text of the block, version 2, is this (the comments name the old groups; there are two classes only,
[U Q1186]):

```toml
# kit:certify-tree-rule
# The shared part of the tree rule of certify. A change of a path that matches no pattern of `allowed`
# makes the tree modified. A change goes through the kit, with a decision entry, and adds 1 to `version`.
[shared]
version = 2
allowed = [
  # noise of tools and systems
  "**/__pycache__/**", "**/.DS_Store", "**/._*", "**/Thumbs.db", "**/desktop.ini", ".venv*/**",
  "**/node_modules/**", ".pytest_cache/**", ".ruff_cache/**", ".mypy_cache/**", "*.egg-info/**", "*.log",
  "plans/**", ".private-terms", "certify-report-*.md", ".certify-work/**", "dist/.gitignore",
  # editors
  ".vscode/**", ".idea/**", ".cursor/**", ".claude/**",
  # docs
  "*.md", "LICENSE", "CITATION.cff", "references.bib", "CODEOWNERS", "docs/**", "*-docs/**",
  # decisions, specs, research
  "decisions/**", "specs/**", "research/**",
  # CI and hooks
  ".github/**", ".githooks/**", ".pre-commit-config.yaml", ".gitleaks.toml",
]
ignored_in_code = ["**/__pycache__/**", "**/*.log"]
# /kit
```

The table `[repo]` of skellycam [P]:

```toml
[repo]
version = 1
code_roots = ["skellycam/", "shared/"]
allowed = []
ignored_in_code = ["skellycam/build_info.json"]
code = []
```

- `code_roots` are the folders of call 4. `shared/` holds files that the product reads (`default_paths.py`
  lines 23 to 26 [O]).
- `ignored_in_code` of `[repo]` holds the build file of the repository. `skellycam/build_info.json` is ignored
  (`.gitignore` line 3 [O]).
- `code` holds the paths under an allowed pattern that the product reads or runs (rule 8). skellycam has none
  (T-CERT-215).
- A path goes into `[repo]` only with a decision entry of this log, and `version` of `[repo]` then grows by 1
  [P]. A change of `[shared]` goes through `tools/kit_sync.py propose`.
- skellytracker puts its in-tree `.onnx` files into its own `[repo]` (Q1192 of that repository). The shared part
  does not name them.

A second kit file, `certify-tree-rule-cases.toml` in the source root [P], holds the shared cases of T-CERT-186.
Each case has a name, the records of call 2 (`<tag> <path>`), the changes of call 3, the paths of call 4, the
`[repo]` values of the case and the expected `tree_modified`. A change is an inline table with `status`, `path`,
`numstat` (`"<added>\t<deleted>"`; no key for no `--numstat` record), `modes` (default `["100644", "100644"]`) and
`same_id` (default `false`: the old id is 40 digits `1` and the new id 40 zeros; `true`: both ids are 40 digits
`1`). The test writes the `--raw` records, then the `--numstat` records, and joins them with `\0`. In the table, a
change is written `<status> <added> <deleted> <path>`, with its modes and ids when they are not the defaults. Unless a case
says otherwise, `[shared]` is the block above and `[repo]` is `code_roots = ["pkg/"]`, `allowed = []`,
`ignored_in_code = ["pkg/build_info.json"]`. The product tests and the tools tests both run each case. A case
with `rule = false` has a rule file in the commit and no valid rule file in the tree. A case with
`rule = "not-in-commit"` has no rule file in the commit, and its expected value `"no-rule"` is `tree_modified`
`null` with the word `no-rule`. The tests give such a case to the read with a fake git whose call 1a gives no
record, not to `judge` (rule 7). The cases, version 3 (version 1 had no case `untracked-gitignore` and no case
`build-output-marker`; version 2 gave `true` for each case with no rule, and had no case
`generated-version-file`) [skellycertify ADR-BDJ3]:

| Case | Call 2 | Call 3 | Call 4 | `tree_modified` |
|---|---|---|---|---|
| `clean` | `H` records only | none | none | `false` |
| `untracked-doc-in-root` | `? NOTES.md` | none | none | `false` |
| `untracked-py-in-code` | `? pkg/new.py` | none | none | `true` |
| `untracked-py-in-root` | `? shadow.py` | none | none | `true` |
| `unknown-untracked-file` | `? data.bin` | none | none | `true` |
| `thumbs-db-anywhere` | `? pkg/sub/Thumbs.db`, then `? Thumbs.db` | none | none | `false` each |
| `pycache-anywhere` | `? pkg/__pycache__/a.pyc` | none | none | `false` |
| `nested-repository` | `? docs/nested/`, then `? nested/` | none | none | `false`, then `true` |
| `tracked-doc-change` | none | `M 1 1 docs/guide.md` | none | `false` |
| `tracked-doc-deletion` | none | `D 0 2 docs/guide.md` | none | `false` |
| `code-change` | none | `M 1 0 pkg/a.py` | none | `true` |
| `line-ends-only` | none | `M` with no numstat, `pkg/a.py` | none | `false` |
| `mode-only` | none | `M 0 0 pkg/run.sh`, modes `100644` and `100755` | none | `false` |
| `binary-mode-only` | none | `M - - pkg/x.bin`, modes `100644` and `100755`, same ids | none | `false` |
| `submodule-change` | none | `M 0 0 lib/sub`, modes `160000` and `160000`, same ids | none | `true` |
| `type-change` | none | `T 1 1 pkg/a.py`, modes `100644` and `120000` | none | `true` |
| `empty-file-deleted` | none | `D 0 0 pkg/e.py` | none | `true` |
| `empty-file-added` | none | `A 0 0 pkg/__init__.py` | none | `true` |
| `binary-change` | none | `M - - pkg/x.bin` | none | `true` |
| `uv-lock-change` | none | `M 3 3 uv.lock` | none | `true` |
| `ui-lock-change` | none | `M 3 3 app-ui/package-lock.json` | none | `true` |
| `docs-site-lock-change` | none | `M 3 3 app-docs/package-lock.json` | none | `false` |
| `gitignore-change` | none | `M 1 0 .gitignore` | none | `true` |
| `rule-file-allows-itself` | none | `M 1 0 certify-tree-rule.toml`, with `[repo] allowed = ["certify-tree-rule.toml"]` | none | `true` |
| `unmerged` | `M docs/a.md` three times (stages 1, 2, 3) | none | none | `true` |
| `marked-files` | `h docs/a.md`; then `S pkg/a.py`; then `s pkg/b.py` | none | none | `true` each |
| `rename-into-code` | none | `D 0 1 docs/a.md`, `A 1 0 pkg/a.py` | none | `true` |
| `rename-in-docs` | none | `D 0 1 docs/a.md`, `A 1 0 docs/b.md` | none | `false` |
| `case-of-allowed-names` | `? README.MD`, `? .VSCode/settings.json` | none | none | `false` |
| `no-slash-is-root-only` | `? pkg/notes.md` | none | none | `true` |
| `editor-docs-decisions-ci` | `? research/r.md` | `M 1 0 .vscode/settings.json`, `M 1 0 decisions/x.md`, `M 1 0 specs/a.md`, `M 1 0 .github/workflows/x.yml`, `M 1 0 .githooks/pre-commit` | none | `false` |
| `tests-in-code` | none | `M 1 0 pkg/tests/test_a.py` | none | `true` |
| `name-that-did-not-decode` | `? pkg/�.py` (U+FFFD) | none | none | `true` |
| `ignored-binary-in-code` | none | none | `pkg/x.pyd` | `true` |
| `ignored-noise-and-build-file` | none | none | `pkg/__pycache__/a.pyc`, `pkg/run.log`, `pkg/build_info.json` | `false` |
| `ignored-importable-in-root` | none | none | each of `shadow.py`, `a.pyc`, `a.pyd`, `a.so`, `foo/__init__.py` alone | `true` each |
| `untracked-gitignore` | `? tools/.gitignore`; then none; then none; then none; then `? docs/.gitignore` | none | none; then `tools/.gitignore`; then `tools/.GITIGNORE`; then `pkg/.gitignore`; then `.venv/.gitignore`, `docs/x/.gitignore`, `pkg/__pycache__/.gitignore`; then `? .gitignore` (the root); then `.gitignore` | `true` four times, then `false`, then `true` two times |
| `build-output-marker` | none; then none; then `? dist/new.py` | none | `dist/.gitignore`; then `pkg/dist/.gitignore`; then none | `false`, then `true`, then `true` |
| `repo-additions` | `? models/m.onnx` | none | `pkg/zoo/a/m.onnx` | `false`, with `[repo] allowed = ["models/**"]` and `[repo] ignored_in_code = ["pkg/zoo/**/*.onnx"]` |
| `code-under-allowed` | `? docs/model.json`; then none | none; then `M 1 0 docs/data.json` | none; then `docs/cache.json` | `true` each, with `[repo] code = ["docs/*.json"]` and `[repo] ignored_in_code = ["docs/*.json"]` |
| `generated-version-file` | none | none | `pkg/_version.py`, with `[repo] ignored_in_code = ["pkg/_version.py"]`; then `pkg/_version.py` | `false`, then `true` |
| `rule-file-gone-from-tree` | none | `M 1 0 docs/guide.md`, with `rule = false`; then nothing, with `rule = false` | none | `true` each |
| `no-rule` | none | none, with `rule = "not-in-commit"` | none | `null` (`no-rule`) |

**The rule version** [U Q1193]. Each report records the version of the rule that judged its tree, as one field:
`tree_rule` is `"<version of [shared]>.<version of [repo]>"`, for example `"1.1"` [P: the form]. It is `null`
when no valid rule file judged the tree. The code writes it as `details.tree_rule` [C 5.5] [P]. The contract cites
the version of the shared rule [U Q1187]. Format 1.11.0 defines `package.tree_rule` in another form: the sha256
of the committed rule file. Thus `details.tree_rule` keeps the version, and `package.tree_rule` holds the sha256
(3.7) [P].

**The build** [U Q1183]. `tools/build_info.py` uses the four calls and the tree rule on its own source root. It
writes `tree_rule` into the build file. The rules of the calls apply, with these changes [P]: each call has its own
limit of 60 s; at a time-out the tool kills git only (`Popen.kill`), because `psutil` is not in the build
environment, and a child of git can stay alive; with no answer the tool keeps its rule of today (it copies a valid
build file of the source tree, else it writes none); a commit with no rule file (call 1a gives no `blob` record) gives no value
too, and then the tool copies no build file, because that file can be of another commit [P, 3.7]; the tool runs no call 1b and writes no sha256; a cancel does not exist at build time.
It has its own copy of
the rule code, because no file in `tools/` imports the product (AGENTS.md section 4). The kit cases file keeps the
two copies equal. This replaces the plain `git status --porcelain` of the tool today, where the setting
`status.showUntrackedFiles` of the person decides [O `tools/build_info.py`, `build_info`]. The product code is in
a new module `skellycam/core/certify/source_tree.py` with the pure function
`judge(listing: str, changes: str, ignored: str, rule: dict | None) -> bool`; the tool has a function `judge` with
the same form [P]. The installer build of CI runs `uv sync --locked` before the build file step [O], so `uv.lock`
stays clean [I]. Whether a CI step writes another file into the clone before that step [NV]: the log line of
`build_info.py` in the first CI build gives the result.

**The tests** [P]. No test of the product or of the tools reads git in the real work tree. An autouse fixture in
`skellycam/tests/certify/conftest.py` points `run.BUILD_INFO` to a file in a temporary folder with no `.git` beside
it, so each test that does not ask for git gets an installed package with no build file: `null` values and
`build-file`. Today `BUILD_INFO` points into the real checkout, and only three tests patch it [O]. With the
fixture, `test_certify.py` line 383 (`"no-commit" in report["evidence"]["reasons"]`) stays true; without it, the
line fails on a clean checkout. A test outside `skellycam/tests/certify/` that builds a report asks for the
fixture by name.

**Other repositories** [U Q1188, Q1190]. Each repository that takes the rule takes the kit line-ends block of
`.gitattributes` (LF line ends everywhere, Q1188). The tree state of skellyforge, skellysync, skellylogs and the
Blender add-on waits (Q1190, open work).

**Not verified on other systems** [NV]. A fresh clone of a pushed commit gives `tree_modified` false; git is on
`PATH`; the git versions of the testers accept `ls-files -v`, `diff --raw --numstat -z`, `diff.autoRefreshIndex`
and `:(top,glob)` and `:(top,glob,icase)`; a line-ends-only copy gives no `--numstat` record; `full_match(...,
case_sensitive=False)` on each OS [I: pure Python]; whether git on macOS (`core.ignorecase=true`) obeys a
`.GITIGNORE` file (rule 9 judges it in each case); macOS names in NFD form (`core.precomposeUnicode`) can show as untracked; the kill of the
process tree on Linux and macOS; the time of the calls on a cold or large tree; how often git refuses a folder
("dubious ownership"). No new check gives these facts. `package` and `details.tree_read` of each quick report from
a clean source checkout of a pushed commit give them, on each system [P]. A check row would only repeat these
fields.

### 3.6 The report shape of quick and full [U Q591 to Q599, Q608 to Q624]

The user asked for an independent review of the report, with four aims: quick is a smoke test ("do things even
work at all"); full gives the performance, the gaps in the logic and the captured errors, and either a sign-off
for production or the facts that let a developer fix the issue; no user data leaks; the report is short, with no
noise and no duplicates. The review of 2026-11-23 and its second pass on the real quick and full reports of that
day measured the reports, and a gap review read the test set. On 2026-11-23 the user decided Q591 to Q599
([ADR-H2A0](../decisions/entries/H2A0-decisions-of-the-user-on-the-certify-report-shape.md)) and Q608 to Q618
([ADR-BW5M](../decisions/entries/BW5M-decisions-of-the-user-on-the-two-verdicts-and-the-certify-test-set.md)). The choices of the
agent were marked [A] ([ADR-MEE1](../decisions/entries/MEE1-choices-of-the-certify-report-shape.md)); the user accepted
them as a set (Q627), so they are marked [U Q627, MEE1 n] or [U Q627, DBF8 n] with the item number of the entry,
except the choices that Q628 changes (the camera names and the USB link notice), which stay [A]. The contract
owner confirmed on 2026-11-23 that format 1.7.0 carries the two verdicts of Q611 and the "gate not complete" of
Q610 with no change of the format [C 3.4, 3.7, 4.2, 5.3, 7.2]. Steps 1 to 4 of 3.6.7 are built [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md); of step 5
only the six checks of full (Q902, 3.6.1) are built; the other steps are not built.

#### 3.6.1 Rules of the rows

- **Schema.** Each module report has the schema `skellycertify.report/1.12.0` (3.8) [U Q1512; 1.11.0 before (3.7):
  U Q1413; 1.7.0 before that: U, earlier decision restated in ADR-H2A0].
- **Not built [U Q591].** A check that has no code in this version is not in `checks`. Its name stands one time in
  `details.not_built` (3.6.3). The plan does not count it.
  - Only a check with no code leaves `checks`. A check that has code, but whose product value is missing at run
    time (for example a diagnostics key that is `null`), keeps its row `not-run` with `not-built` [U Q627, MEE1 3]. The plan
    counts it.
  - A check of the camera block of `full` for a second unit of a model (5.1) is not planned and gives no row,
    in place of `not-run` with `same-model` [U Q627, MEE1 4]. The label of the unit (`.1`, `.2`) tells the reader that the
    first unit of the model had the block.
- **The six checks of `full` only in a quick run [U Q593, Q902; the form: A,
  [ADR-KXQ9](../decisions/entries/KXQ9-choices-of-the-quick-run-without-the-six-full-checks.md)].** A quick run
  leaves out the six checks of each camera that Q593 moves to full (3.4, 3.6.2): `native-jpeg:not-reencoded`,
  `native-jpeg:size`, `native-jpeg:ring-equals-mkv`, `native-jpeg:source-equals-ring`, `settings-stick:image-effect`
  and `records:gaps-explained`. They have code, so the rule of a check that a level does not have applies (as for the
  clock checks of quick on Media Foundation, and the camera block of a second unit above). In a quick run each of
  the six:
  - is not planned: it is not in `details.checks` of the plan, and `total` does not count it (9.1);
  - has no row in `checks`, also no `not-run` row, and it is not in `details.not_built`;
  - is named by no progress message, and `numbers.checks` of a `<label>:not-reached` row does not count it;
  - is never the B1 row of a camera that leaves the run (the first check with no result, in the order of the plan).

  The quick session still waits for the hash set of the first `ready` (4.4) and computes the six, with no progress
  message and no row, so the steps are the same code in both levels. A later lane removes that wait in quick, after
  it measures it (Q941 of [ADR-6PJ2](../decisions/entries/6PJ2-decisions-of-the-user-on-q929-to-q941.md)). When the
  session fails in that
  code (an error of the session, 19.2 items 8 and 13; a quick step begins a left-out check only right before its
  code), the next check of that camera that quick has, in the order
  of the plan, is the running check: it is `not-run` with the class name of the error, and the camera counts as
  running at the stop for phase G (8.3), so it gets `camera-not-restored`, as a camera whose own check ran [A,
  [ADR-KXQ9](../decisions/entries/KXQ9-choices-of-the-quick-run-without-the-six-full-checks.md) item 6].

  The summary item of 3.4 reads only the checks of the level, so the six change no quick item: a camera that would
  fail `image-effect` in full can give `pass` in quick. The local record follows 2.5: with no image check, a quick
  row gives `unproven` at most for the exposure route. The quick estimate of 4.7 does not change, because the six
  use frames that the run already has (4.4). A full run keeps the six, each with its row and its rule.
- **One row for a camera that could not go on [U Q592].** When a camera cannot go on, the checks of that camera
  that no progress message named yet give one row `<label>:not-reached` in place of their filled `not-run` rows.
  - `result` is `not-run`. `reason` is the reason of the first check that it stands for: `prior-check-failed`,
    `prior-failure`, `camera-in-use`, `no-mjpg-mode`, `cancelled`, `over-budget` or `interrupted` [U Q627, MEE1 6].
  - `module` is the `name` of the summary item of the camera [C 3.4, 4.2 part 8].
  - `numbers` holds `checks`: the count of the checks that the row stands for [U Q627, MEE1 6].
  - A check that a progress message named keeps its own row, with its own result.
  - `prior-failure` and `prior-check-failed` are codes of skellycam. `skellycam/REASON_CODES.md` lists both
    [C 5.4].
  - The row stands for each filled row of the camera (the caller wrote it, and no step gave it) with one of these
    reasons, wherever it stands. It stands at the place of the last of them, thus after the `fail` row that caused
    them. A row that the session gave keeps its own row, for example `no-manual-exposure`, or `holds` after a failed
    `readback`. A camera with no MJPG mode gets no `opens` row from the session: its checks are filled with
    `no-mjpg-mode` [A, [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 11].
  - A check counts as named when the run announced it, also with no progress callable or after the callable raised
    [A, 0Z6Q item 13].
  - A `not-reached` row makes the item of the camera `partial` when no `fail` rule applies, and a gate step whose
    required check it holds is `not-run`. The local record reads a settings check in it as `not-run` with the reason
    of the row [A, 0Z6Q item 12].
- **B1: a camera that leaves the run between two steps [fault fix].** Today a camera that stalls, whose process
  ends, or that has a stream error between two steps gets no `fail` row: the scan of the session runs with no
  running check, and the take step gives only `prior-check-failed`. The cause is nowhere in the report, and
  `gate:no-hang` passes [M review of 2026-11-23, fake cameras]. The fix:
  - Such a camera gets one `fail` row with the product failure code (`stalled`, `stream-error`,
    `device-removed`, `hung`; `process-ended` gives `crashed`, 10.5) and the failure facts of 3.5.3 that have a
    value.
  - B1 applies only to a live camera: a camera whose open passed. A product code that is not a wedge code (2.3)
    gives a B1 row only when the camera has the state `failed` or `dead`. The checks of the open are never a B1 row:
    the open judged them [A, [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) items 1, 2].
  - After a B1 row, the later checks of the camera are `prior-failure` for a wedge code (2.3), else
    `prior-check-failed` [A, 0Z6Q item 4].
  - A B1 row of a code that is not a wedge code also marks the camera as failed for the restore of 8.3. Thus a
    `stalled` camera whose controls the product did not restore gets the notice `camera-not-restored`, also after a
    stall in the take: the product does not restore after a code of `WEDGE_CODES` of `failure_codes.py`, which also holds
    `stalled` [A, 0Z6Q item 14].
  - The row is the first check of that camera that has no result yet, in the order of the plan [U Q627, MEE1 1]. In the take
    and after it, the row is `<label>:records:rows-complete` [U Q627, DBF8 14, review finding 5], while it has no
    result. Certify looks once more after the take rows and after the close [U Q646]. A camera that leaves there
    gets its row on `<label>:live-at-close` (3.6.2), the last check of the camera [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md). For
    example, a camera that stalls after `ready` and before the settings change gives
    `<label>:settings-stick:readback` `fail` `stalled`. Its other checks give one `<label>:not-reached` row.
  - The row has `module` = the name of the model, also when its check is a pipeline check, and the model item is
    `fail`, whatever the group of the check (3.4): a product failure code of a camera tells a fault of that
    camera [U Q627, DBF8 12]. Rule (c) of 3.6.10 applies when each model gives such a row.
  - `<model>:gate:no-hang` reads each `fail` row of the model. It fails with the reason `hung`, `crashed` or
    `stalled` [U Q627, MEE1 2]. A `device-removed` row does not fail it: the person removed the camera.
  - `details.cameras[]` of that unit names the row in `failed` (3.6.3).
- **A camera that does not close [U Q1154].** The close of the group can raise `CamerasNotClosed` (host-api.md
  6): a camera process still runs after the kill, or a ring did not close. When the error names a camera whose
  `live-at-close` the close judges, the close step still writes its remaining rows, and then raises the same
  error [A, [ADR-VV36](../decisions/entries/VV36-choices-of-the-rows-of-a-close-that-did-not-close.md)]:
  - A camera of the error with no product failure code gets `<label>:live-at-close` `fail` with the reason
    `CamerasNotClosed` (the class name, 15). A product failure code wins (the rule above). Each other camera gets
    its row as with no error.
  - Each touched camera of the error that is not wedged gets the fact `camera-not-restored`. Phase G does not open
    it again: its ring or its process can still be held. It keeps the cleanup row and the notice
    `camera-not-restored` (8.3).
  - The raise is a crash of the session: no record row (2.5). Phase G gives each other touched camera the plain
    open of a crash (8.3), because its `live-at-close` row has a result.

  When the error names no such camera (only a key `group:<id>`, or only cameras that left or are wedged), or when
  the close raises another error, the close step raises at once, as before Q1154: each `live-at-close` row that
  has no result is `not-run` with the class name of the error, and phase G gives `camera-not-restored` to each
  camera with such a row. Thus a failed close never reads as a close of each camera.
- **A camera that fails at the open [U Q648].** The open names `opens`, `rate` and `modes:granted:<base>` in its
  progress messages before the one apply, so each of the three keeps its own row. The camera has these three rows
  and one `<label>:not-reached` row.
- **No zero counts on a `pass` row [U Q627, DBF8 16, review].** On a `pass` row, a count whose value is 0 is absent (for example
  `frames_damaged`, `decode_failures`, `missing`, `gaps`, `end_gaps`, `long_intervals`, `discontinuity_flags`,
  `frames_differ`, `frames_wrong_size`, `later_than_arrival`, `problems`). A reader reads an absent count of a
  `pass` row as 0. A `fail` row writes each count of its rule.
- **One number, one row [U Q594, A].** No `numbers` object repeats another. Each key stands on the one row whose
  rule reads it (3.6.2). A `pass` row has `numbers` only when it measured something, and it does not echo the
  request [U Q627, MEE1 9]. A key of a failure fact is in a row only when it has a value (3.5.3) [U Q594].
- **Rounding [U Q627, MEE1 10].** `measured_fps`, `take_fps` and the take `rate`: 2 decimals. `free_gb`: an integer. A time in
  ms: 1 decimal, and 2 decimals for the clock keys.
- **The plan total [U Q627, MEE1 7; U Q1429, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)].** `total` of the plan [C 2.6] is the exact count of the rows of
  `checks` of a run in which nothing goes wrong and each planned check gives its own row. A row that the run writes
  only after an event does not count [C 2.6, format 1.10.0]: `session:exit` (only after a fault of the exit of the
  session child), `<label>:not-reached` (only when a camera cannot go on; it replaces rows that count) and the
  cleanup rows `release:<label>`, `delete-work-folder` and `write-record` (in `cleanup`, not in `checks`). In the
  progress messages, `done` counts a `<label>:not-reached` row as the count of the checks that it stands for, and
  does not count a `session:exit` row. Thus `done` equals `total` at `state` `done`, and `done` is never above
  `total`. Before Q1429 the plan counted `session:exit` [review pass 2, finding 5; A, 0Z6Q item 10]. A quick run
  with no camera to check checks nothing [C 2.7; U Q1458, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]: its plan has `total` 0 and no check, and the
  run writes no row in `checks`, so `done` stays 0. A detection that fails or stops (`fail`, `cancelled`,
  `over-budget`) is an event: the run then writes `detect` and the other rows of its level, and the `total` of its
  progress messages is the count of those rows, so `done` ends at `total` also there [P, [ADR-SPZ0](../decisions/entries/SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md)]. A `detect` row
  `not-run` `not-built` (Linux and macOS) is no event.
- **Checks that never judge on a backend [U Q627, MEE1 8].** On Media Foundation, `clock:base` is not planned: the source can
  never tell its clock (`clock-unknown`, ADR-Z7F3). The gate then requires the two measured clock checks [U Q585].
  Of the pair `sequence` and `time-gaps`, the run writes only the check that judges, and the plan counts one
  check for the pair.

#### 3.6.2 The check catalogue for each level

`<label>` is the label of one camera (3.1), `<model>` its `cam.<backend>.<vid>-<pid>[-<h>]`. "Numbers" names the keys
of the row. A key with "fail" is on a `fail` row only. The failure facts of 3.5.3 are on each failure row and are
not repeated here. 3.6.10 gives the kind of each check (camera, pipeline or system) and its `module`.

**Quick, each camera [U Q593, Q624i, Q646; the row [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15]: twelve checks.**

| Check | Numbers | Fail and not-run reasons |
|---|---|---|
| `<label>:detect:mjpg-mode` | none | `no-mjpg-mode` |
| `<label>:opens` | `seconds_to_first_frame` | the product failure codes (section 15); `not-run` `camera-in-use` |
| `<label>:rate` | `measured_fps`, `luma_mean`, `jpeg_kb_mean`, `interval_max_ms`, `interval_max_at_s`, `long_intervals` | `rate-low`, `rate-high`; `not-run` `too-dark` |
| `<label>:modes:granted:<base>` | fail: `requested_fourcc`, `granted_fourcc`, `granted_w`, `granted_h`, `granted_fps_num`, `granted_fps_den` | `mode-not-granted` |
| `<label>:settings-stick:readback` | `exposure_readback_open`, `exposure_readback`, `exposure_unit`, `control_path` (the set value is `exposure_changed` of `details.limits`) | `readback-differs`; `not-run` `no-manual-exposure` |
| `<label>:settings-stick:holds` | `exposure_later` | `setting-reverted`; `not-run` `no-manual-exposure`, `prior-check-failed` |
| `<label>:native-jpeg:format` | `dht_inserted`, `dqt_distinct`, `dqt_sha256`; fail: `format`, `delivered` | `no-native-jpeg` |
| `<label>:native-jpeg:valid` | `frames_checked`, `frames_damaged` | `jpeg-damaged` |
| `<label>:records:rows-complete` | `rows`, `missing`, `take_fps`, `interval_p95_ms`, `interval_max_ms`, `interval_max_at_s`, `long_intervals`, `discontinuity_flags`, the gap keys of 3.5.7 | `rows-differ`, `missing-rows` |
| `<label>:records:blocks-decode` | `decode_failures` | `frame-not-decodable` |
| `<label>:records:mkv-opens` [U Q624i] | fail: `mkv_frames`, `frame_count` | `mkv-not-readable`, `mkv-frames-differ` |
| `<label>:live-at-close` [U Q646: a fail row; the check: [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15] | fail: the failure facts of 3.5.3 | `pass` when the camera gives no product failure code from the end of its take checks to the end of the close; else `fail` with the product code (B1, 3.6.1); it is in the group Open of 3.4, so a `fail` makes the item `fail` ([ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15) |

On Linux and macOS, quick also has `clock:base`, `clock:before-arrival`, `clock:near-arrival` and one of
`sequence` and `time-gaps` (10.6). They stay in quick [U Q620] ([ADR-G0AC](../decisions/entries/G0AC-decisions-of-the-user-on-the-certify-verdict-questions.md)).

**Quick, the run: eight checks, `system:quick-sync` and `system:camera-links` on Windows, and `session:exit` only after a fault of the exit.**

| Check | Numbers | Fail reasons |
|---|---|---|
| `detect` | `cameras`, `virtual`, `modes_read` | `timed-out`, `crashed`, `backend-missing` |
| `system:quick-sync` [U Q879] (Windows) | `works`, `check_ms`, `encode_ms`, `failure`, `exit_code` | none: `record-only`; `not-run` `cancelled`, `over-budget`, `cameras-busy` |
| `system:camera-links` [31CX 3] (Windows) | `interfaces`, `devices`, `matched` | none: `record-only`; `not-run` `crashed` |
| `system:recording-space` [U Q613] | `volume_kind`, `free_gb`, `minutes_free` | `disk-full` (3.6.11) |
| `system:memory` [U Q624l] | `memory_free_mib`, `rings_need_mib`, `shm_size_mib` | `memory-low`, `shm-too-small` (3.6.12) |
| `system:camera-access` [U Q624m] | `access` | none: `record-only`; with `denied` each camera is `not-run` `no-access` (3.6.12) |
| `group:take:finished` | `cameras`, `take_seconds`, `file_system`, `take_warnings`, `take_error_kind` | `take-not-finished`, `take-error`, `fat-disk`, `disk-stall`, `write-error` |
| `group:take:rate` | `frame_count`, `rate` | `too-few-frames`, `group-rate-off` |
| `group:in-step` [U Q616] | `spread_p50_ms`, `spread_p95_ms`, `spread_source` | none: `record-only` (3.6.11) |
| `report:rules` [U Q624m] | `problems` | `report-rules` (3.6.12) |
| `session:exit` | none | `record-only` `hung-at-exit`, `crashed`, `timed-out` [C 2.5] |

**Full, each camera: the twelve of quick ([ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15) and these six [U Q593], with the clock checks.**

| Check | Numbers | Fail reasons |
|---|---|---|
| `<label>:native-jpeg:not-reencoded` | fail: `encoded_by_skellycam` | `no-native-jpeg` |
| `<label>:native-jpeg:size` | `frames_wrong_size` | `jpeg-size-differs` |
| `<label>:native-jpeg:source-equals-ring` | `frames_compared`, `frames_differ` | `jpeg-damaged`; `not-run` `ring-lapped` |
| `<label>:native-jpeg:ring-equals-mkv` | the count of blocks compared and the count that differ | `jpeg-damaged`; `not-run` `ring-lapped` |
| `<label>:settings-stick:image-effect` | `luma_at_m8`, `luma_ratio`, the gain keys of 3.5.9 (the value at -7 is `luma_mean` of the `rate` row) | `no-image-effect`; `not-run` `too-dark`, `too-bright`, `no-frame`, `no-manual-exposure`, `prior-check-failed` |
| `<label>:records:gaps-explained` | `gaps`, `replaced`, `end_gaps` | `gaps-unexplained` |
| `<label>:clock:base` (not on Media Foundation) | `clock`, `tstamp_src`, `ts_conversion` | `clock-base-differs`; `not-run` `clock-unknown` |
| `<label>:clock:before-arrival` | `later_than_arrival` | `sample-after-arrival` |
| `<label>:clock:near-arrival` | `sample_minus_arrival_p5_ms`, `sample_minus_arrival_p50_ms`, `jitter_p95_ms` | `sample-too-early` |
| `<label>:sequence` or `<label>:time-gaps` | the counters of 10.2, each the change in the take window; `time-gaps` writes no `frames` (`rows-complete` has `rows`) [U Q627, DBF8 18] | `sequence-unreliable` or `frame-gaps` |
| `<label>:bursts` [U Q624j] | `burst_share`, `intervals` | none: `record-only` (3.6.12) |

The six checks that move are the six that the review names in its sections 3.3 and 6. The list of the user and
the list of the review are the same.

**Full, each model: two checks [U Q597].** `<model>:gate:no-hang` (an ordinary check, 3.6.1) and `<model>:gate`
(a roll-up check, 11.3). The seven roll-up checks `<model>:gate:<step>` are removed. The two verdicts of Q611
(3.6.10) split the old gate in two. Each gate requires only rows whose `module` is the `name` of its own item
[U Q627, DBF8 13, review finding 3]. Thus a row that the rule of 3.6.10 gives to a model (for example a take row by Q621)
blocks the gate of that model, not `pipeline:gate`. `<model>:gate` requires, for each unit of the model whose
`opens` judged, each row of this list whose `module` is the name of the model:

- the camera checks `opens`, `modes:granted:<base>`, `rate`, `native-jpeg:format`, `native-jpeg:valid`,
  `native-jpeg:size` and `live-at-close` ([ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15: the check and its place in the gate);
- each pipeline and system check of 3.6.10 that the rule gives to the model, by its name: the pipeline checks of
  the list of `pipeline:gate` below, `group:take:finished`, `group:take:rate` and `group:cycles`;
- `<model>:gate:no-hang`;
- `<label>:cycles` of the first unit of the model, because the cycles run for that unit only (3.6.11)
  [U Q599, Q610, Q614]. It is not built, so today `<model>:gate` is `not-run` with `not-built` (3.6.4).

**Full, the pipeline: one roll-up check [U Q611].** `pipeline:gate` requires each row of this list whose
`module` is the pipeline name:

- the run checks `detect`, `group:take:finished` and `group:take:rate`;
- each pipeline check whose `module` is the name of the pipeline item (3.6.10): `native-jpeg:not-reencoded`,
  `native-jpeg:source-equals-ring`, `native-jpeg:ring-equals-mkv`, `records:rows-complete`,
  `records:blocks-decode`, `records:gaps-explained`, `clock:before-arrival`, `clock:near-arrival`, `clock:base`
  where the backend plans it and it is not `not-run` with `clock-unknown` [U Q585], and `sequence` where the
  source gives a sequence number, else `time-gaps`;
- `group:take-30:finished`, `group:take-30:rate`, `group:contention` and `group:open` [U Q599, Q610]. They are
  not built, so today `pipeline:gate` is `not-run` with `not-built` (3.6.4);
- `group:restore-after-kill` [U Q615] and `group:cycles` [U Q627, MEE1 30] (3.6.11), when they are built;
- `system:recording-space` and, when they are built, `system:disk` [U Q612] and the self-checks of section 7 that
  have a pass rule.

With one model only, `pipeline:gate` cannot pass when a pipeline check failed (3.6.10 rule e).

**The result of a roll-up check [U Q627, MEE1 17].** `fail` with `gate-check-failed` when a required check is `fail`; else
`not-run` with `not-built` when a required check is not built [U Q610, C 5.3]; else `not-run` with
`gate-check-not-run` when a required check is `not-run`; else `pass` (3.3). A check with no code is not in
`checks` (Q591), but the gate row itself stays in `checks`: it is `not-run` with `not-built` while a check that it
requires is not built. `details.gates` names the first required check that did not pass, or the first one that is
not built (3.6.3), never `numbers` and never a key `reason` [C 3.4, C 6 rule 9].

**Full, the run.** The run checks of quick, the twelve rows `system:quick-sync-rate:...` (above, [U Q1146]),
`group:take-again`, `system:power` and `system:timer` (3.6.12), and `session:exit`. The group, system and self checks of
sections 6 and 7 are not built: their names are in `details.not_built`.

**Full, each camera: the checks of section 20 (accepted on 2026-11-25, not built).**

| Check | Numbers | Fail and not-run reasons |
|---|---|---|
| `<label>:in-use` | `outcome`, `stage`, `seconds` | `not-refused`, `hung`, `wrong-reason` (20.2) |
| `<label>:in-use:other-program` | `outcome`, `fail_code`, `holder_seen`, `first_report_ms` | `not-refused`, `hung`, `wrong-reason`; `not-run` `holder-failed` (20.3, Q812) |
| `<label>:in-use-mid-take` | `warned_s`, `marked`, `control_marked`, `control_blocked`, `frames_lost` | `not-warned`, `not-marked`; `not-run` `no-shared-mode` (20.3) |
| `probe:<model>:hog-mode` (macOS) | `hog_set`, `second_refused`, `hog_released` | `hog-not-settable`, `hog-not-exclusive` (20.4) |
| `<label>:control-read:gaps` (phase D, the first unit of each model) | `reads`, `read_ms_p50`, `read_ms_max`, `gap_at_read_max_ms`, `gap_no_read_max_ms`, `reads_over_limit` | `read-gap`, `hung` (20.9) |

**Full, the OpenCV block (10.8) [U Q1065 to Q1076].** Only with the option `opencv_checks=True` (2.4), on each
system [U Q1224, ADR-V87Y]: `opencv:detect`, and for each camera of the block `<label>:opencv-rate:auto`,
`:opencv-rate:sweep`, `:opencv-rate:chosen` and `<label>:opencv-controls`, or only `<label>:opencv-controls` for an
iPhone or an iPad. 10.8 gives
their rules and numbers. They are "no verdict" checks (3.6.10) with no `module`.

**Full, Linux and macOS: the alternatives of 10.9 [J83M 10].** In phase P (2.3): on Linux
`probe:<model>:v4l2-io-modes`, `probe:<model>:v4l2-mmap-count`, `probe:<model>:v4l2-userptr` and
`probe:<model>:v4l2-time-sources`; on macOS the probes of 10.7 and `probe:<model>:<approach>:take` for each frame
route that works. 10.9 gives their rules and numbers. They are "no verdict" checks (3.6.10) with no `module`.

**Full, the v1 player decoder: one check [U Q735, Q766, Q803] [ADR-2Z2D](../decisions/entries/2Z2D-answers-of-the-owner-q800-to-q803-and-acceptance-of-the-v1-playback-spec.md).** `player-legacy-decode`
decodes the generated `mp4v` and H.264 sets of [`player-legacy.md`](player-legacy.md) section 10.5 in the page of the app, with the
routes of the product, and reports for each tile the values that 10.5 lists (the route and its reason,
`decoderInfo`, the seek, step and play times, `lateShare` at 12 s and 22 s, and the switch with
`switchAt`). The row is `record-only`: no target until the owner sets one. Its values are in
`details.player_legacy_decode`, not in `numbers`. Its `module` is the name of the pipeline item
(3.6.10). It needs the page of the app: a run with no app page gives `not-run` `no-ui`. Until the code
of the v1 player exists, its name is in `details.not_built` [U Q847].

**Both levels, Windows: the camera links [31CX 3] ([ADR-31CX](../decisions/entries/31CX-choices-of-the-first-build-review-of-the-hung-camera.md)).**
`system:camera-links` gives the fact of [`windows-capture.md`](windows-capture.md) 7.6 item 18: is the link of a
device notification (an interface link of `KSCATEGORY_VIDEO_CAMERA`) the Media Foundation link of the camera?
It lists the present interface links of that class with `CM_Get_Device_Interface_List` (`interface_links()` of
the product) and compares them, case aside, with the links of the `detect` step. It activates no camera, reads
no mode and starts no child. The row comes right after `system:quick-sync`, also with no camera, with the exception of `system:quick-sync` (a quick run with no camera to check, 3.6.1). It is
`record-only`: no pass rule, no gate, no summary item (3.6.10). Its numbers are counts only, because a link can
hold a serial number: `interfaces` (the interface links), `devices` (the links of the detection) and `matched`
(the links of the detection that are interface links). A list that raises gives `not-run` `crashed`.

**Both levels, Windows: the Quick Sync check [U Q879] [ADR-VTW3](../decisions/entries/VTW3-choices-of-the-quick-sync-check-in-a-child-process.md).**
`system:quick-sync` reports whether the JPEG encode of Quick Sync works on this system, and how long the check
takes. It is the product check of [`windows-capture.md`](windows-capture.md) 13.2 and 22.7: it calls
`check_quick_sync()` (2.2), which encodes one NV12 test frame of 1280x720 in a child process with the limit of the
product (5 s). The rules [VTW3 9 to 14]:

- The row is `record-only`: it has no pass rule, it is in no gate and it changes no summary item (3.6.10 "no
  verdict") [U Q879]. Its `module` follows 3.6.10; the code of today gives it no `module`, as each run check.
- It is in both levels, right after `detect`: it needs no camera, so it also runs with no camera, and after a
  `detect` that failed. The one exception: a quick run with no camera to check and a `detect` with no failure
  writes no row (3.6.1) [U Q1458, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]. It takes about 1 s (1.03 to 1.08 s on the development machine, windows-capture.md 22.7 item
  3), at most the limit and the join.
- The values are in `numbers`, because they are flat (3.2): `works` (boolean), `check_ms` and `encode_ms` (numbers
  with one decimal; `encode_ms` is `null` when the child gave no answer), `failure` (`null` when `works` is true,
  else `timed-out`, `crashed`, `no-jpeg` or the class name of the error, never its text, section 15) and
  `exit_code` (the exit code of a child that crashed, else `null`).
- A system with no Intel GPU, no driver or an FFmpeg with no QSV gives `works` false with the class name of the
  error. This is the answer of the check, not a check that could not run (3.3), so it is not `not-run`. A time-out
  and a crash of the child are answers too (windows-capture.md 22.7 item 4).
- `not-run` only when the check could not start: `cancelled` and `over-budget` when the run stopped before it, and
  `cameras-busy` when the run is refused (9.7), as each row of such a run. A cancel during the check gives `not-run`
  `cancelled` at once (9.3 reads the cancel two times each second); the child then ends at its own limit at the
  latest. The wait for the row watches the cancel and the abandon, not the deadline of the run: the row always runs
  to its own end, at worst about 10 s (the limit of 5 s and the join of 5 s, windows-capture.md 22.7 item 5), so a
  quick run can pass its budget by that much [VTW3 14].
- Linux and macOS: no row. Until 2026-12-02 the product ran the check only for a camera of the Media Foundation
  source, and never on macOS. The rows `system:quick-sync-rate:...` of `full` run on each system (below).
- The product no longer runs the check: Quick Sync is out of live code, and its re-introduction belongs to phase 8
  [U Q1140] (windows-capture.md 13.2). The row stays, "as we still want to know if it works on other machines"
  [U Q1140] ([ADR-QT8V](../decisions/entries/QT8V-decisions-of-the-user-on-quick-sync-out-of-live-capture.md)).
- On each system other than the development machine the check and the encoder are [NV] until a report gives this
  row (windows-capture.md 13.2).

**Full, each system: the Quick Sync throughput [U Q1146] ([ADR-QT8V](../decisions/entries/QT8V-decisions-of-the-user-on-quick-sync-out-of-live-capture.md); the design is
[ADR-E30T](../decisions/entries/E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md)).** The user: "Full certify must run a throughput check" [U Q1146]. The rows tell
whether Quick Sync keeps up with a camera rate on this system, for the re-introduction of phase 8
(windows-capture.md 13.2). The check opens no camera, reads no file and writes no media.

- **What it encodes.** Synthetic frames that the rate child makes in its memory: two frames of each case, used
  in turn; each byte is a horizontal ramp of 16 to 235 with a fixed noise (standard deviation 8). Four cases, in this order: YUY2 at 1280x720, NV12 at
  1280x720, YUY2 at 1920x1080, NV12 at 1920x1080. The encoder is the encoder of the product,
  `open_quick_sync_encoder` (`mjpeg_qsv` of PyAV, quality 90, depth 2: one frame held).
- **Three rows for each case.** `system:quick-sync-rate:<format>:<w>x<h>@30` (60 frames, one each 1/30 s, 2 s),
  `...@60` (60 frames, one each 1/60 s, 1 s) and `...:max` (120 frames with no pause). Each row opens a new
  encoder and flushes it right after its last frame. Twelve rows.
- **Late frame.** Frame k is due at `t0 + k / rate`. With the one-frame hold its JPEG must come out before frame
  k + 2 is due: before `t0 + (k + 2) / rate`. A frame whose JPEG comes out later, or never, is late. So a frame
  is on time only when the encoder holds at most one frame and each call ends within one period.
- **Numbers.** Each row: `frames_in`, `frames_out` (with the flush), `held_max` (the most frames inside the
  encoder after a call), `encode_ms_p50`, `encode_ms_p99`, `encode_ms_max` (each call of `encode`),
  `cpu_ms_per_frame` (the CPU time of the rate child, all its threads, over the row, for each frame in) and
  `open_ms` (the open of the encoder of the row). The rows `@30` and `@60` also have `late_frames`; the row `:max`
  has `fps` (`frames_in` over the time of the row). An error gives `failure`, the class name. PyAV gives no text
  of the driver or the adapter; the name of the codec is the name of the row, and the version of PyAV is the pin
  of the package.
- **Results.** `@30` and `@60`: `pass` when `late_frames` is at most 1 (`details.limits`
  `quick_sync_late_max`, a choice of an agent, not calibrated), else `fail` with `frames-late`. `:max` is
  `record-only`. An `encode` that raises gives `fail` with its class name (`:max`: `not-run` with it). An open
  that raises (no Intel GPU, no driver, an FFmpeg with no QSV, macOS) gives `not-run` `no-quick-sync` on the
  three rows of the case, with `failure`. These rows are "no verdict" checks (3.6.10) with no `module`, also when
  they are `fail`: the product does not use Quick Sync now [U Q1140].
- **The bounded child.** Each case runs in its own rate child through the bounded call of the product
  (windows-capture.md 22.7 items 1 and 10), with a hard limit of 15 s (`RATE_LIMIT_S`) for the whole child,
  because Quick Sync can hang (Q938). A child with no answer in time is killed: the rows `@30` and `@60` of the
  case are `fail` `timed-out` and `:max` is `not-run` `timed-out`. A child that ends with no answer gives
  `crashed` the same way, with `exit_code`. No rate child is left after a row (a process listing in the tests).
  Thus a Quick Sync that works but is slow can give `timed-out`, not `frames-late` (a known limit, no change now;
  [ADR-E30T](../decisions/entries/E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md) item 13).
- **The place and the time.** Level `full` only, on each system, right after `system:camera-links` (on Windows) or
  `detect`. They need no camera, so they also run with no camera and after a `detect` that failed. About 5 s for
  each case on the development machine (the start of the child, three opens, 2 s + 1 s + the unpaced row): about
  20 s in all, at most 60 s. The plan adds 25 s (`QUICK_SYNC_RATE_SECONDS`). The wait watches the cancel and the abandon, as
  `system:quick-sync` does: a cancel gives `not-run` `cancelled` to each row with no result at once; a rate child
  then ends at its own limit. A refused run gives `not-run` `cameras-busy`.
- On each system the rows are [NV] until a report gives them.

**The take: five rows become two [U Q598].** The contract keeps one check for each test that can fail [C 3.4].
Each test of the five old rows keeps a check that carries its failure:

| Old row | Its test | The check that carries its failure now |
|---|---|---|
| `group:take:finished` | The manifest has `state` `"finished"` and no `take_error`. | `group:take:finished`, no change |
| `group:take:csv-rows` | Each CSV reads with `sidecar.read_strict` and has the frame count of the take as its row count. | `<label>:records:rows-complete` of that camera, `fail` `rows-differ` [U Q627, MEE1 16] |
| `group:take:no-missing` | No live camera has a `missing` row; no `camera_dead`, no `camera_file_short`. | `<label>:records:rows-complete` of that camera, `fail` `missing-rows` (a dead camera and a short file give `missing` rows) |
| `group:take:frame-count` | The frame count is at least 80 % of 3 s times the mode rate. | `group:take:rate`, `fail` `too-few-frames`: the rate needs enough frames to judge [U Q627, MEE1 16] |
| `group:take:rate` | The take rate is within the limit of the mode rate. | `group:take:rate`, `fail` `group-rate-off` |

`<label>:records:rows-complete` is one test: each frame of the take has a present row in the CSV of that camera.
The same two rows replace the five rows of `group:take-30` and `group:take-60` (6.1, 8.2) [U Q627, MEE1 16].

**Rows that go [U Q591 to Q599].** `<label>:detect` (its facts are in `details.cameras[].modes`; it is
`record-only`, so it carries no test, and `<label>:detect:mjpg-mode` carries the one detect test of a named
camera); `<model>:units` (`details.cameras` gives the units); the seven `<model>:gate:<step>`; the three take rows
above; each `not-built` row of a check with no code; each `same-model` row; the filled `not-run` rows that
`<label>:not-reached` replaces. Not built yet: the code still writes `<model>:units` and the gate steps
`<model>:gate:<step>` (3.6.7 step 5); the list of check names (3.1) has them.

#### 3.6.3 The `details` objects

| Key | Form | Content |
|---|---|---|
| `details.cameras` | list, one item for each unit of the run, in the detection order | The verdict, the names, the inventory of 3.5.5 and the exposure facts of 3.5.9. |
| `details.steps` | list, one item for each step that started | The time line and the CPU (3.5.4, 3.5.8). |
| `details.limits` | object | Each limit of a pass rule of the level, one time. |
| `details.not_built` | object `{"camera": [...], "run": [...]}` | The names of the checks with no code [U Q591]. |
| `details.gates` | list, one item for each `<model>:gate` and `pipeline:gate` that is not `pass` (full only) | The first required check that did not pass [U Q597]. |
| `details.pipeline` | object `{"failed", "reason"}` | The cause of the pipeline verdict (3.6.10) [U Q627, MEE1 27]. The result is in the summary item only. |
| `details.backend`, `os_key`, `abi`, `cpu_logical` | as today, 3.5.8 | |

**`details.cameras[]`, the verdict of a unit.** The contract owner requires each `reason` to be a reason code
or `null` [C 6 rule 9]. A result in `details` gives no evidence [C 7].

| Key | Values | Rule |
|---|---|---|
| `result` | `pass`, `fail`, `partial`, `skipped` | The four rules of the summary item (3.4), applied to the checks of this unit only [U Q627, MEE1 14]. |
| `failed` | a check name without `<label>:`, or `null` | The first check of the unit, in the order of `checks`, whose result is not `pass` and not `record-only` [U Q627, MEE1 14]. `null` when the result is `pass`. |
| `reason` | a reason code, or `null` | The reason of the check that `failed` names. |
| `name_usb` | a string of the name rule of 9.4, or `null` | Only for a unit whose USB id is not in the list of known cameras and whose firmware text has no Apple word (9.4) [U Q596]. The display name of the OS is not copied [U Q628]. |
| `usb3_capable` | see 3.6.13 | 3.6.13. |

The other keys are in 3.5.5 and 3.5.9. A unit that the run did not check (a `reviewed` model) has no item.

**`details.steps[]`.** Each item has `step`, `t_start_s` and `seconds` (3.5.4). The items `open` and `take` also
have `cpu_cores_used` and `cpu_share_p95` (3.5.8). The step names [U Q627, MEE1 12]: `detect`, `open`, `retry`, `ready`,
`settings`, `take`, `checks` (the checks that only compute), `close`, `recheck` (phase G); in `full` also one item
for each later phase that started (`full-c`, `full-d`, `full-e`, `full-f`). The sum of `seconds` shows the time of
the run against its budget of 30 s (4.1).

**`details.limits` [U Q627, MEE1 13].** The keys and the values of today:

| Level | Keys and values |
|---|---|
| both | `rate_tolerance` 0.03 (4.2); `exposure_open` -7 and `exposure_changed` -8 (4.3), and on a route with no time unit `exposure_open_steps` 5 and `exposure_changed_steps` 4; `take_frames_min` 0.8 (4.5); `take_rate_tolerance` 0.02 for a take under 10 s, else 0.01 (3.6.6); `dark_luma` 24, `bright_luma` 230 (4.6); `long_interval_periods` 1.5 (3.5.6); `minutes_free_min` 5 [U Q613]; `in_step_ms` one frame period of `<base>`, 33.3 at 30 fps, not calibrated [U Q616] |
| full | `luma_ratio_time_unit` 0.85, `luma_ratio_unitless` 0.97 (4.3); `near_arrival_p5_ms` -50 (10.2, not calibrated); `quick_sync_late_max` 1 (3.6.2, not calibrated); when a row of the auto focus step is planned: `sharpness_floor` 100 and `sharpness_ratio_min` 0.8 (5.4.1, not calibrated) |

A row holds its value, and `details.limits` holds its limit. A limit that is "not calibrated" in this spec stays
"not calibrated" here.

**`details.not_built` [U Q591; Q627, MEE1 5].** `camera` holds the camera checks with no code, each without `<label>:` and
with the word `base` in place of the mode of `<base>` (for example `exposure:base`), each name one time. `run`
holds the group, system and self checks with no code. Both lists are sorted. A list with no name is `[]`.
The checks of quick with no code (for example `group:open` and `self:hang-100ms:gap`) are in the lists only when
the run has a camera to check. `camera` is the union of the checks of the units [A, [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 9].

**`details.gates[]` [U Q597; Q627, MEE1 15].** One item for each gate that is `fail`, or `not-run` for a reason other than
`not-built` (a gate that only waits for a check with no code has no item: `details.not_built` tells it). Each
item: `gate` (the name `<model>:gate` or `pipeline:gate`), `failed` (the
full name of the first required check, in the order of `checks`, that is `fail`; else the first one that is not
built, as in `details.not_built`; else the first one that is `not-run`) and `reason` (its reason code, `not-built`
for a check with no code).

#### 3.6.4 The full report is not a production sign-off yet [U Q599, Q610]

The user decided: the full gate is not a production sign-off until three checks are built and in the gates: the
open and close cycles (`<label>:cycles`), a take of 30 s (`group:take-30`), and all cameras together under USB
contention (`group:contention` and `group:open`) [U Q599]. The full pass of a model needs the cycles; the full
pass of the pipeline needs the take of 30 s and the check of all cameras together [U Q610]. Until then:

- **Gate not complete [U Q610; the form is A, from the contract owner].** `<model>:gate` and `pipeline:gate` are
  `not-run` with the common code `not-built` [C 5.3] while a check that they require is not built (3.6.2). In
  `full`, an item whose checks all passed is `partial`, never `pass`: certify never writes `pass` on an item of a
  full report while its sign-off checks are missing. An item with a failed check stays `fail`. A `partial` item
  whose `gate` is not `pass` gives no reviewed row [C 7.2]. No new code and no new field is needed.
- **The local record [U Q610, A].** The row of a model and the row of the pipeline (3.6.10) of a full run get
  the `item` of the report (`partial`) and the `gate` object of 2.5, with one more key `"sign-off": "not-built"`.
  The local pass of 11.3 needs each value of `gate` `pass`, so such a row is no local pass. When the three checks
  are built, the key holds the result of the gate.
- **The plan [U Q610].** The plan of full states what the run does today: `seconds_estimate` from the built
  checks (about 30 s: the quick estimate and 5 s), and `risks` holds no sentence of a check that is not built.
  Today no built check of full opens a camera more than one time, so `risks` is empty [U Q627, MEE1 17]. The sentences of 8.4
  come back with the checks of phase F. The review saw a plan of 565 s with the text "opens each camera many
  times" for a run of 28 s with one open [M review pass 2, finding 1].
- **Quick does not change [U Q610].** A quick pass stays a smoke-test pass: a valid quick report makes an item
  usable on that system [C 7.2].
- When the three checks are built and in the gates, a gate can be `pass`, and the full item can be `pass`.
- The three checks are built and tested on Windows first, before the first visit to a Linux or macOS machine of
  the owner [J83M 9] (10.9). Until then no full run can turn a Linux or macOS system on (11.3).

#### 3.6.5 The size bound [U Q627, MEE1 19]

- The contract owner asks for a hard bound of the `modes` list, in code, with a test. The bound: at most 32
  strings, each at most 48 characters (3.5.5). With more modes, the code keeps the 32 of the largest area and
  writes `modes_cut`. A mode string over 48 characters is left out and counted in `modes_cut`.
- The review proposed 64 KiB for the module. Its arithmetic: its estimate for a full report of eight cameras is
  63.4 kB, which is 97 % of 65,536 bytes. That estimate uses fake cameras with one mode each and no failure facts.
  With the gate cut, the second pass gives about 52 kB [M + J]. Thus 64 KiB holds a typical report, but not a
  report with each field at its longest form: 32 modes of 48 characters add about 1.6 kB for each camera, so
  about 13 kB for eight cameras.
- The bound: a module report written with `json.dumps(report, indent=1)`, with eight cameras and each field at
  its longest form (32 modes of 48 characters, each failure key, each warning, each camera failed), is at most
  96 KiB (98,304 bytes) for full and at most 64 KiB (65,536 bytes) for quick [U Q627, MEE1 19, not calibrated]. With the
  skellytracker full module of about 90 kB, the file stays under the relay limit of 256 KiB.
- The bound of 3.5.12 (128 KiB and 48 KiB for four cameras) is replaced.

#### 3.6.6 Fixes of the code that the reviews found

Each fix has its test in section 17. They are faults of the built code, so they need no decision of the user,
except where a mark says so.

1. **B1** (3.6.1): the `fail` row of a camera that leaves the run between two steps, and `gate:no-hang` that
   reads it.
2. **The commit and the tree state** (3.5.2): write `package.commit` and `package.tree_modified`, and add
   `no-commit` and `modified-tree` only when they apply. Today the code adds both to each report.
3. **The schema id**: `skellycertify.report/1.7.0` (3.6.1).
4. **Counters since the open on take rows** [U Q573]: each counter of the `records`, `clock`, `sequence` and
   `time-gaps` rows is the change in the take window, also `frames` and `discontinuity_flags` (3.5.1).
5. **`clock:near-arrival` cannot fail** [U Q627, MEE1 22]: the sample time is always before the arrival, so each value is
   negative, and the check reads `abs(p95) <= 200 ms`, which is the value nearest to zero [M review pass 2: p5
   about -16.5 ms, p95 about -0.25 ms on two cameras]. The new rule judges the far side:
   `sample_minus_arrival_p5_ms >= near_arrival_p5_ms` (-50 ms, 1.5 frame periods at 30 fps, not calibrated);
   else `fail` `sample-too-early`. `clock:before-arrival` keeps `later_than_arrival` 0. Q585 does not change.
6. **The take rate limit** [U Q627, MEE1 23]: the take rate is the frame count divided by the elapsed time [U Q609]. The
   arrival grid of 16 ms gives an error of up to one step at each end: about 1.1 % at most, about 0.5 % in
   practice, over a take of 3 s [M review pass 2: 29.92 and 29.99 fps for the same cameras]. The limit of 1 % is
   the size of that error, so a false `group-rate-off` is possible. The limit becomes 2 % for a take under
   10 s and stays 1 % for a take of 10 s or more (`group:take-30` has an error of about 0.1 %). A longer quick
   take would cost the budget of 30 s, so the limit changes, not the window.
7. **The spread** [U Q616]: `spread_p50_ms` and `spread_p95_ms` jump by whole grid steps between runs (44.5, 15.05
   and 7.96 ms for the same cameras) [M review pass 2], and no limit judges them. They move from
   `group:take:finished` to the `record-only` check `group:in-step` of 3.6.11, with their limit shown in
   `details.limits`.
8. **The plan total and `session:exit`** (3.6.1): the plan counts `session:exit`; the progress said 64 of 63.
9. **Leave a camera out before the detection touches it** [U Q627, MEE1 25]: today the detection of the run reads the modes of
   each attached camera, and that read activates each camera, also a camera that is known dead. The option
   `cameras` (2.4) filters only after the detection (`run.py` `_detect` with `modes=True`). The fix: the run
   first lists the cameras with no activation, as the plan does (`detect_media_foundation_cameras(modes=False)`,
   9.1). It then applies `cameras`, and it reads the modes only of the selected cameras. The labels of the plan
   and of the run come from the same list, so a caller leaves a camera out by its label from
   `certify_plan(...)`. The product detection needs a way to read the modes of a part of the devices [NV].
10. **The product log line with a path** (3.5.11): a fault of the product (3.6.14).

The product decisions of the user of 2026-11-23 that certify reads: the restore record of the camera settings is
kept on disk, so a restore survives a kill of the server [U Q608] (a later fix round; the rule of
`camera-not-restored` in 8.3 does not change here); the headline frame rate of a take is the frame count divided
by the elapsed time, and the median is only for the figures of each frame interval [U Q609] (4.5).

#### 3.6.7 Build order [U Q627, DBF8 17]

The steps are small. Each step passes its own tests: a test of the list below runs in its new form from its
step on, and a part of a test that needs a later step joins at that step (the column "Parts that join later")
[U Q627, DBF8 17, review finding 4].

| Step | Change | Tests | Parts that join later |
|---|---|---|---|
| 1 | B1 (3.6.6 item 1): the `fail` row, its reason and `module`, and `gate:no-hang` with `stalled`; P7 and the commit, the tree state and the two evidence codes (3.5.2) | T-CERT-93, T-CERT-77, T-CERT-27 | T-CERT-93: the `not-reached` row of the other checks at step 4; `details.cameras[].failed` at step 8; the model item `fail` of a B1 row at step 6; `exit_code` 3 from the failure of the status now, from D-5 after P4 (step 10) [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) |
| 2 | The schema id 1.7.0, also in the validator | T-CERT-03 (schema), the validator tests | T-CERT-03 pipeline item: step 6 |
| 3 | `details.not_built` and the plan with no not-built check; no `same-model` rows; the plan total with `session:exit` | T-CERT-91, T-CERT-01, T-CERT-103 | |
| 4 | `<label>:not-reached` and the `done` count | T-CERT-92, T-CERT-17 | |
| 5 | Quick with eleven checks for each camera (with `live-at-close`, Q646, [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15), full with the six (this part is built first, alone: Q902, 3.6.1, T-CERT-153); `group:take` with two rows; `system:recording-space` and `group:in-step`; no `<label>:detect`, no `<model>:units` | T-CERT-07, T-CERT-99, T-CERT-26, T-CERT-110, T-CERT-111 | T-CERT-07: the pipeline item at step 6; T-CERT-26: `details.cameras` at step 8; T-CERT-99: the cases of a rate 1.5 % off at step 11; T-CERT-111: `details.limits.in_step_ms` at step 9 [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) |
| 6 | The two verdicts of 3.6.10: the pipeline item, the kind and the `module` of each check, the count of the models, the B1 and wedge rules, no `module` with no item, `details.pipeline`, the pipeline row of the record | T-CERT-105 to T-CERT-109, T-CERT-123, T-CERT-125, T-CERT-126, T-CERT-44 | |
| 7 | The gates: two rows for each model and `pipeline:gate`, each wired by `module`; `details.gates`; "gate not complete" with `not-built`, `partial` items and `"sign-off": "not-built"` in the record; the plan of full | T-CERT-65, T-CERT-98, T-CERT-47, T-CERT-124 | |
| 8 | `details.cameras` with the verdict and the names of 9.4; the list of known cameras; the record key with no USB id | T-CERT-94, T-CERT-95, T-CERT-100, T-CERT-127 | Built first (Q1197): the names of 9.4, the list and the record key, with T-CERT-94 (not `name_usb`), T-CERT-100, T-CERT-127 and T-CERT-216. Not built: `details.cameras` (T-CERT-95) and `name_usb` |
| 9 | One number, one row; no zero counts on a `pass` row; `details.limits`; the rounding; no `clock:base` on Media Foundation; one row of the sequence pair; `report:rules` with the validator in the package | T-CERT-96, T-CERT-87, T-CERT-128, T-CERT-117 | |
| 10 | The product changes P3, P1, P2, P4 of 3.5.15, then the rest of 3.5.15 in its order, in the slim form | the tests of 3.5.15 | |
| 11 | The fixes 3.6.6 items 4 to 7 and 9 | T-CERT-82, T-CERT-101 to T-CERT-104 | |
| 12 | The size bound and the bound of `modes` | T-CERT-89, T-CERT-97 | |
| 13 | The quick additions of Q624: `records:mkv-opens`, `system:memory`, `system:camera-access`, the notice of the USB link; `bursts`; the drops (a) to (g) | T-CERT-112 to T-CERT-115, T-CERT-118, T-CERT-121 | |
| 14 | The full additions of Q624: `group:take-again`, `system:power`, `system:timer` | T-CERT-116, T-CERT-119, T-CERT-120 | |

**The validator.** `skellycam/tests/certify/report_rules.py` changes with the steps: `SCHEMA` becomes
`skellycertify.report/1.7.0` (step 2); `ROLL_UP_REASONS` gets `not-built` (step 7), and a roll-up row `not-run`
`not-built` is valid only when a check that it requires is in `details.not_built`; the rules of 3.6 join at step
9 (T-CERT-87), when the validator moves into the package (3.6.12).

**The order replaces Q575 [U Q626].** The user decided on 2026-11-23 (Q575 of
[ADR-10HT](../decisions/entries/10HT-acceptance-of-the-certify-report-field-choices-and-the-build-order.md)):
"build order: product changes first (P3, P1, P2, P4), then C1 and later". This order puts the product changes at
step 10. The recommendation: keep this order. Reason: steps 1 to 9 make every report valid as evidence (the
commit), stop the hidden fault B1, and change the shape that the product changes then fill; with P3 to P4
first, each later step of the shape changes the new fields again. The user agreed (Q626, [ADR-63D9](../decisions/entries/63D9-decisions-of-the-user-on-the-processors-the-build-order-and-the-certify-choices.md)):
this order replaces the order of Q575.

**The tests of today that change.** The test files `skellycam/tests/certify/` hold 52 test functions. A scan of
their names and assertions [NV] shows that about 25 of them test a row or a key that 3.6 changes, so they change
at the step of that row: `test_t_cert_01_the_plan`, `test_t_cert_03_07_17_26_a_quick_run_with_good_fakes`,
`test_t_cert_05_and_70_camera_names`, `test_t_cert_08_and_17_a_slow_camera_and_a_progress_that_raises`,
`test_t_cert_10_a_camera_in_use`, `test_t_cert_12_a_camera_that_hangs_at_the_open`, `test_t_cert_13_settings_stick`,
`test_t_cert_14_native_jpeg`, `test_t_cert_16_a_cancel_during_the_take`, `test_t_cert_24_over_budget`,
`test_t_cert_44_the_summary_item_rule`, `test_t_cert_47_a_full_run_and_the_local_pass`,
`test_t_cert_65_and_68_the_gate_roll_ups`, `test_the_timestamps_gate_of_a_source_that_cannot_tell_its_clock`,
`test_clock_base_of_a_source_that_cannot_tell_its_clock`, `test_review_1_a_hang_after_the_open_gives_camera_wedged`,
`test_review_2_and_5_a_cancel_during_the_open_in_a_session_child`,
`test_review_5_and_6_the_end_of_the_budget_during_the_open`, `test_review_7_a_cancel_keeps_the_checks_that_had_ended`,
`test_review_13_only_the_base_mode_counts_for_the_item_and_the_gate`, `test_format_1_6_0_abandon`,
`test_the_validator_rules_of_the_review_and_of_1_6_0`,
`test_review2_n1_the_live_change_never_reopens_a_wedged_camera`,
`test_review2_n2_a_camera_with_a_running_step_at_a_cancel_is_not_reopened`,
`test_review2_n5_an_abandon_that_comes_late_stores_no_row`.

#### 3.6.8 Rows and bytes, today and after

Media Foundation, one model for each camera. "Today" is the code at `54d915c59`. "After" is this section.

| Rows | Quick today | Quick after | Full today | Full after |
|---|---|---|---|---|
| Each camera | 17 | 12 | 45 (23 of them `not-built`) | 22 |
| Each model | 1 (`units`) | 0 | 10 (`units`, 9 gate rows) | 2 |
| The run | 9 | 8 | 41 (35 of them `not-built`) | 12 (with `pipeline:gate`) |
| `session:exit` | 1 after a hang at exit | the same | the same | the same |
| 3 cameras | 63 (64 measured, with `session:exit`) | 44 | 206 (207 measured, with `session:exit`) | 84 |
| 4 cameras | 81 | 56 | 261 | 108 |
| 8 cameras | 153 | 104 | 481 | 204 |
| Rows of a camera that failed at the open in the Markdown table [C 4.2 part 8] | 13 | 4 | 47 | about 6 |

| Bytes (`indent=1`) | Quick today | Quick after | Full today | Full after |
|---|---|---|---|---|
| 1 camera | 8 kB | 7 kB | 17 kB | 12 kB |
| 3 cameras, measured | 18,496 | 14.4 kB | 40,059 | 22.7 kB |
| 4 cameras | 24 kB | 18 kB | 52 kB | 30 kB |
| 8 cameras | 46 kB | 33 kB | 98 kB | 56 kB |

- The row counts are computed from the plan, with no `session:exit`: quick 18 N + 9 today and 12 N + 8 after; full
  55 N + 41 today and 24 N + 12 after, for N cameras of N models. The real reports of 2026-11-23 (3 cameras) had 64
  and 207 rows with `session:exit`, which agrees [M review pass 2]. "After" has the row `<label>:live-at-close`
  ([U Q646]; the row: [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15). A camera that fails at the open has four rows in the table: `opens`, `rate`, `modes:granted:<base>` and
  `not-reached` (3.6.1) [U Q648]; in full also `<model>:gate:no-hang` and `<model>:gate`.
- The bytes "today" for 3 cameras are measured; the others are the first-pass measurements on fake cameras,
  scaled by the real-to-fake ratio (0.90 quick, 0.94 full) [M review pass 2]. The bytes "after" are estimates of
  the review (`slim.py` on the real reports, plus an estimate of the slim fields of 3.5, without the gate step
  rows) [estimate, NV]. They do not count the names of 9.4 (about 60 bytes for each new USB id) and the pipeline
  item and its longer `module` on the pipeline rows (about 0.1 kB for each camera and 0.2 kB for the run).
- "After" counts the checks of 3.6.12 as built, and the checks of sections 5 to 8 as not built. They add about
  0.15 kB for each camera in quick and 0.3 kB in full, and about 0.6 kB (quick) and 1.2 kB (full) for the run
  [estimate].
- The examples of 3.6.9 show the shape before Q624 and Q646: they do not show the rows of 3.6.12. Each camera also
  has the row `<label>:live-at-close` ([ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15), and each `not-reached` count of a camera is one higher.
- With the fields of 3.5 as first specified, the review estimated 38.6 kB for quick and 74.8 kB for full with four
  cameras [estimate].

#### 3.6.9 Examples

Made-up values near the real runs; no real serial, path, host name or user name. `"...": "..."` marks a part
that is left out. `P` stands for the pipeline name `Windows, Media Foundation, native JPEG` (3.6.10); a real report
writes the name in full.

**Quick, four cameras, the generic camera fails its rate check.**

```json
{"schema": "skellycertify.report/1.7.0", "kind": "quick", "created_utc": "2026-11-23T18:13:51Z",
 "package": {"name": "skellycam", "version": "2.0.0-alpha.6", "commit": "0123456789abcdef0123456789abcdef01234567", "tree_modified": false},
 "host": {"...": "..."},
 "summary": [{"group": "component", "name": "P", "device": null, "result": "pass"},
             {"group": "camera", "name": "Logitech C930e", "device": "046d:0843", "result": "pass"},
             {"group": "camera", "name": "Logitech C922", "device": "046d:085c", "result": "pass"},
             {"group": "camera", "name": "Razer Kiyo Pro", "device": "1532:0e05", "result": "pass"},
             {"group": "camera", "name": "USB Camera", "device": "4c4a:4a55", "result": "fail"}],
 "checks": [
  {"name": "detect", "result": "pass", "reason": null, "module": "P", "numbers": {"cameras": 4, "virtual": 4, "modes_read": true}},
  {"name": "cam.media-foundation.046d-0843.0:detect:mjpg-mode", "result": "pass", "reason": null, "module": "Logitech C930e"},
  {"name": "cam.media-foundation.046d-0843.0:opens", "result": "pass", "reason": null, "module": "Logitech C930e",
   "numbers": {"seconds_to_first_frame": 0.447}},
  {"name": "cam.media-foundation.046d-0843.0:rate", "result": "pass", "reason": null, "module": "Logitech C930e",
   "numbers": {"measured_fps": 30.0, "luma_mean": 106.4, "jpeg_kb_mean": 129.6, "interval_max_ms": 48.1,
    "interval_max_at_s": 6.71}},
  {"name": "cam.media-foundation.046d-0843.0:modes:granted:1280x720@30", "result": "pass", "reason": null, "module": "Logitech C930e"},
  {"name": "cam.media-foundation.046d-0843.0:settings-stick:readback", "result": "pass", "reason": null, "module": "Logitech C930e",
   "numbers": {"exposure_readback_open": -7, "exposure_readback": -8, "exposure_unit": "log2-s", "control_path": "iam"}},
  {"name": "cam.media-foundation.046d-0843.0:settings-stick:holds", "result": "pass", "reason": null, "module": "Logitech C930e",
   "numbers": {"exposure_later": -8}},
  {"name": "cam.media-foundation.046d-0843.0:native-jpeg:format", "result": "pass", "reason": null, "module": "Logitech C930e",
   "numbers": {"dht_inserted": 0, "dqt_distinct": 1, "dqt_sha256": "<64 hex>"}},
  {"name": "cam.media-foundation.046d-0843.0:native-jpeg:valid", "result": "pass", "reason": null, "module": "Logitech C930e",
   "numbers": {"frames_checked": 120}},
  {"name": "cam.media-foundation.046d-0843.0:records:rows-complete", "result": "pass", "reason": null, "module": "P",
   "numbers": {"rows": 90, "take_fps": 29.97, "interval_p95_ms": 48.0, "interval_max_ms": 64.1,
    "interval_max_at_s": 17.87}},
  {"name": "cam.media-foundation.046d-0843.0:records:blocks-decode", "result": "pass", "reason": null, "module": "P"},
  {"...": "the ten rows of the C922 and of the Kiyo Pro"},
  {"name": "cam.media-foundation.4c4a-4a55.0:detect:mjpg-mode", "result": "pass", "reason": null, "module": "USB Camera"},
  {"name": "cam.media-foundation.4c4a-4a55.0:opens", "result": "pass", "reason": null, "module": "USB Camera",
   "numbers": {"seconds_to_first_frame": 0.088}},
  {"name": "cam.media-foundation.4c4a-4a55.0:rate", "result": "fail", "reason": "rate-low", "module": "USB Camera",
   "numbers": {"measured_fps": 25.74, "luma_mean": 141.3, "interval_max_ms": 48.2, "interval_max_at_s": 6.12, "long_intervals": 0}},
  {"name": "cam.media-foundation.4c4a-4a55.0:modes:granted:1280x720@30", "result": "pass", "reason": null, "module": "USB Camera"},
  {"name": "cam.media-foundation.4c4a-4a55.0:not-reached", "result": "not-run", "reason": "prior-check-failed",
   "module": "USB Camera", "numbers": {"checks": 6}},
  {"name": "system:recording-space", "result": "pass", "reason": null, "module": "P",
   "numbers": {"volume_kind": "fixed", "free_gb": 412, "minutes_free": 6870}},
  {"name": "group:take:finished", "result": "pass", "reason": null, "module": "P",
   "numbers": {"cameras": 3, "take_seconds": 3.14, "file_system": "ntfs", "take_warnings": []}},
  {"name": "group:take:rate", "result": "pass", "reason": null, "module": "P", "numbers": {"frame_count": 90, "rate": 29.96}},
  {"name": "group:in-step", "result": "record-only", "reason": null, "module": "P",
   "numbers": {"spread_p50_ms": 8.0, "spread_p95_ms": 8.1, "spread_source": "arrival"}}],
 "cleanup": [{"name": "release:cam.media-foundation.4c4a-4a55.0", "result": "fail", "reason": "camera-not-restored", "module": "USB Camera"}],
 "notices": [{"code": "camera-not-restored", "values": {"camera": "USB Camera"}}],
 "details": {"backend": "media-foundation", "os_key": "11 26H2", "abi": "lp64", "cpu_logical": 28,
  "pipeline": {"failed": null, "reason": null},
  "limits": {"rate_tolerance": 0.03, "exposure_open": -7, "exposure_changed": -8, "exposure_open_steps": 5,
   "exposure_changed_steps": 4, "take_frames_min": 0.8, "take_rate_tolerance": 0.02, "dark_luma": 24,
   "bright_luma": 230, "long_interval_periods": 1.5, "minutes_free_min": 5, "in_step_ms": 33.3},
  "steps": [{"step": "detect", "t_start_s": 0.0, "seconds": 0.9},
            {"step": "open", "t_start_s": 1.0, "seconds": 6.59, "cpu_cores_used": 0.84, "cpu_share_p95": 11.2},
            {"step": "ready", "t_start_s": 7.6, "seconds": 1.2},
            {"step": "settings", "t_start_s": 8.8, "seconds": 3.62},
            {"step": "take", "t_start_s": 12.5, "seconds": 4.71, "cpu_cores_used": 1.31, "cpu_share_p95": 18.4},
            {"step": "checks", "t_start_s": 17.2, "seconds": 1.4},
            {"step": "close", "t_start_s": 18.6, "seconds": 1.2}],
  "cameras": [
   {"label": "cam.media-foundation.046d-0843.0", "result": "pass", "failed": null, "reason": null, "usb_link": "USB 2", "...": "..."},
   {"...": "the C922 and the Kiyo Pro"},
   {"label": "cam.media-foundation.4c4a-4a55.0", "result": "fail", "failed": "rate", "reason": "rate-low",
    "name_usb": "USB Camera", "usb_link": "USB 2", "bcd_usb": "0200", "bcd_device": "0100",
    "controller": 0, "controller_id": "8086:7ae0", "hub_depth": 0, "driver_kind": "uvc-inbox",
    "driver_version": "10.0.26100.1150", "exposure_before": -6, "exposure_before_auto": true,
    "exposure_min": -11, "exposure_max": -2, "exposure_step": 1, "exposure_default": -6, "sample_time_kept": true,
    "modes": ["MJPG 640x480@30", "MJPG 1280x720@30", "MJPG 1920x1080@30"]}],
  "not_built": {"camera": [], "run": ["group:open", "self:hang-100ms:gap", "self:hang-100ms:hard-end"]}},
 "evidence": {"valid": true, "reasons": []}}
```

Notes:

- The summary has two verdicts (3.6.10): the pipeline item `pass` (three models recorded), and one item for each
  model. The generic model fails on its own camera check (`rate`); the pipeline is not blamed.
- A passing camera has ten rows. The failed camera has its rows up to the cause, the `modes:granted` row of the
  same apply, and one `not-reached` row for its six other checks.
- The Markdown table "Checks that did not pass" holds two rows: the `rate` row and the `not-reached` row
  [C 4.2 part 8]. The summary and its tables show only the item results; the cause of a failed model shows only
  through the reason code of its failed check in that table [C 4.2].
- The generic camera has no entry in the list of known cameras (9.4), so its name comes from the device, and
  `details.cameras` holds both strings.

**Full, the same four cameras.** The report holds the rows of quick and these rows for each camera, two rows for
each model and `pipeline:gate`. Only the new parts are shown.

```json
{"kind": "full",
 "summary": [{"group": "component", "name": "P", "device": null, "result": "partial", "gate": "pipeline:gate"},
             {"group": "camera", "name": "Logitech C930e", "device": "046d:0843", "result": "partial",
              "gate": "cam.media-foundation.046d-0843:gate"},
             {"...": "..."},
             {"group": "camera", "name": "USB Camera", "device": "4c4a:4a55", "result": "fail",
              "gate": "cam.media-foundation.4c4a-4a55:gate"}],
 "checks": [
  {"...": "the rows of quick"},
  {"name": "cam.media-foundation.046d-0843.0:native-jpeg:not-reencoded", "result": "pass", "reason": null, "module": "P"},
  {"name": "cam.media-foundation.046d-0843.0:native-jpeg:size", "result": "pass", "reason": null, "module": "Logitech C930e"},
  {"name": "cam.media-foundation.046d-0843.0:native-jpeg:source-equals-ring", "result": "pass", "reason": null,
   "module": "P", "numbers": {"frames_compared": 30}},
  {"name": "cam.media-foundation.046d-0843.0:settings-stick:image-effect", "result": "pass", "reason": null,
   "module": "Logitech C930e", "numbers": {"luma_at_m8": 69.2, "luma_ratio": 0.65,
    "gain_value_at_m7": 32, "gain_auto_at_m7": false, "gain_value_at_m8": 32, "gain_auto_at_m8": false}},
  {"name": "cam.media-foundation.046d-0843.0:records:gaps-explained", "result": "pass", "reason": null,
   "module": "P", "numbers": {"replaced": 2}},
  {"name": "cam.media-foundation.046d-0843.0:clock:before-arrival", "result": "pass", "reason": null,
   "module": "P"},
  {"name": "cam.media-foundation.046d-0843.0:clock:near-arrival", "result": "pass", "reason": null,
   "module": "P", "numbers": {"sample_minus_arrival_p5_ms": -16.47, "sample_minus_arrival_p50_ms": -0.35, "jitter_p95_ms": 14.67}},
  {"name": "cam.media-foundation.046d-0843.0:time-gaps", "result": "pass", "reason": null, "module": "P"},
  {"name": "cam.media-foundation.046d-0843:gate:no-hang", "result": "pass", "reason": null, "module": "Logitech C930e"},
  {"name": "cam.media-foundation.046d-0843:gate", "result": "not-run", "reason": "not-built", "module": "Logitech C930e"},
  {"...": "the same for the C922 and the Kiyo Pro"},
  {"name": "cam.media-foundation.4c4a-4a55.0:not-reached", "result": "not-run", "reason": "prior-check-failed",
   "module": "USB Camera", "numbers": {"checks": 15}},
  {"name": "cam.media-foundation.4c4a-4a55:gate:no-hang", "result": "pass", "reason": null, "module": "USB Camera"},
  {"name": "cam.media-foundation.4c4a-4a55:gate", "result": "fail", "reason": "gate-check-failed", "module": "USB Camera"},
  {"name": "pipeline:gate", "result": "not-run", "reason": "not-built", "module": "P"}],
 "details": {"pipeline": {"failed": "group:take-30:finished", "reason": "not-built"},
  "limits": {"...": "the limits of quick", "luma_ratio_time_unit": 0.85, "luma_ratio_unitless": 0.97,
   "near_arrival_p5_ms": -50},
  "gates": [{"gate": "cam.media-foundation.4c4a-4a55:gate", "failed": "cam.media-foundation.4c4a-4a55.0:rate", "reason": "rate-low"}],
  "not_built": {"camera": ["auto-exposure:holds-rate:base", "auto-exposure:searched:base", "auto-off:ae", "...": "...",
                           "cycles", "exposure:base", "in-use", "settings-stick:each-open", "timestamps"],
                "run": ["group:contention", "group:open", "group:take-30:finished", "group:take-30:rate", "...": "...",
                        "system:usb"]}},
 "evidence": {"valid": true, "reasons": []}}
```

Notes:

- Each passing camera has 19 rows: the ten of quick, the six of 3.6.2, two clock rows (no `clock:base` on Media
  Foundation) and `time-gaps` (the source gives no sequence number). Each model has two gate rows; the run has
  `pipeline:gate`.
- Each item that passed its checks is `partial`, and each gate is `not-run` with `not-built`, until the sign-off
  checks of 3.6.4 are built [U Q610]. The report is valid as evidence, but no item gives a reviewed row
  [C 7.2].
- The `not-reached` row of the generic camera stands for its six quick checks, its six full checks, its two clock
  checks and `time-gaps` after the rate (15). Its gate is `fail`, and `details.gates` names the cause.
- The `"...": "..."` items in the lists of `not_built` are only for this example: a real list holds strings only.

#### 3.6.10 Two verdicts: the pipeline and each camera model [U Q611]

The user decided: "there are two things that can pass - the pipeline itself, and specific camera models ... if a
pipeline works for say 3 models of camera connected, but 1 camera model fails ... I would deem that as the
pipeline works and is good for use with 3 cameras, and the 4th camera may need special attention, or just isn't up
to the task" [U Q611].

**The pipeline item.** The pipeline is the capture path of skellycam on this system: the OS, the capture backend,
the native JPEG path, the ring and the recorder. The summary gets one item for it, before the camera items. The
contract owner confirmed its form [C 3.7]:

- `{"group": "component", "name": "<pipeline name>", "device": null, "result": ...}`. `device` is present and
  `null`. A group `pipeline` is not allowed: the relay refuses it. The allowed groups are `ep`, `gpu-jpeg`,
  `camera`, `benchmark` and `component`.
- The name [U Q627, MEE1 27]: `<OS>, <backend>, native JPEG`, with `<OS>` from `host.os.name` (`Windows`, `Linux`, `macOS`) and
  `<backend>` one of `Media Foundation`, `V4L2`, `AVFoundation`. Example: `Windows, Media Foundation, native
  JPEG` (38 characters; the limit is 80).
- In `full` the item has `"gate": "pipeline:gate"` [C 3.7]. [C 7.2] applies as for a camera item.
- The Markdown prints the item in the component table `| Module | Result |`, before the camera table
  [C 4.2 part 6].
- The item has no `reason` (the contract allows a reason only for `skipped`). `details.pipeline` gives the cause:
  `result`, `failed` (the full name of the first check that the rule below gives to the pipeline and that did not
  pass) and `reason` (its reason code, or `not-decided-one-model` for rule e) [U Q627, MEE1 27].
- A run with no camera to check, and a refused run, have no pipeline item [U Q627, MEE1 27].

**The kind of each check.** Each check has one kind. The kind decides who the check counts against.

| Kind | Checks |
|---|---|
| camera | `detect:mjpg-mode`, `opens`, `rate`, `modes:granted:<mode>`, `native-jpeg:format`, `native-jpeg:valid`, `native-jpeg:size`, `settings-stick:readback`, `:holds`, `:image-effect`, `:each-open`, `live-at-close` ([ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15); in full when built: `rate:<mode>`, `rate:<w>x<h>@60`, `exposure:<base>:readback`, `control:gain`, `control:focus`, `auto-off:*`, `group-open`, `cycles`; `<model>:gate:no-hang`; `<label>:not-reached`; the cleanup rows `release:<label>` |
| pipeline | `native-jpeg:not-reencoded`, `native-jpeg:source-equals-ring`, `native-jpeg:ring-equals-mkv`, `records:rows-complete`, `records:blocks-decode`, `records:gaps-explained`, `records:mkv-opens`, `clock:base`, `clock:before-arrival`, `clock:near-arrival`, `sequence`, `time-gaps`; the run checks `group:take-again` and `group:preview-during-take`, which count against the pipeline as a system check does, unless the rule below gives them to a model; in full when built: `identity:*`, `controls`, `controls:exposure-scale`, `auto-exposure:*`, `in-use` |
| system | `detect`, `system:recording-space`, `system:memory`, `group:take:finished`, `group:take:rate`, `session:exit`; in full when built: `group:cycles`, `group:restore-after-kill`, `group:take-30:*`, `group:take-60:*`, `group:open`, `group:contention`, `system:*`, `self:*`; the cleanup rows `delete-work-folder` and `write-record` |
| no verdict | the `record-only` checks (`group:in-step` [U Q616], `<label>:bursts` with the `module` of its model, `system:camera-access`, `system:quick-sync` [U Q879], `system:power`, `system:timer`, `timestamps`, the sweeps); `report:rules` (its failure goes into `evidence.reasons`) and the macOS probes of 10.7, which keep the `module` `macOS probes` and count toward no item (10.4); the rows of the OpenCV block of 10.8, with no `module`, also when they are `fail` [U Q1071]; the probes of the alternatives of 10.9, with no `module` [FS8V 4]; the rows `system:quick-sync-rate:...` (3.6.2), with no `module`, also when they are `fail` |

**The rule [U Q611].** A check has one `module` [C 3.4]. The rule gives it. For one pipeline check (one name
without the label), the models that count are the models with at least one unit where that check judged
(`pass` or `fail`); a unit where the check is `not-run` or in a `not-reached` row does not count [U Q627, DBF8 11, review
finding 2]. A model "fails" the check when the check is `fail` on one of its units, and "passes" it when the
check is `pass` on each of its units that judged.

- (a) A camera check counts against the model of its camera: `module` = the name of the model item.
- (b) A pipeline check that fails on some models and passes on at least one other model counts against each
  failing model: the pipeline has shown that it works [U Q611, A: "each"]. Its `module` is the name of that
  model.
- (c) A pipeline check that fails on each model that counts, with two or more such models, counts against the
  pipeline: its `module` is the pipeline name, and it does not change the model items [U Q622].
- (d) A system check counts against the pipeline: its `module` is the pipeline name. A hang of the app, a fault of
  the disk, `session:exit` and each `self:*` and `system:*` check are system checks.
- (e) With one model that counts (one or more units of it), a pipeline check that fails cannot be given to
  either part. This is also the case of two models when the other model stopped early and did not judge the
  check. The model item fails (the row has `module` = the name of the model), the pipeline item is `partial`,
  and `details.pipeline.reason` is `not-decided-one-model` [U Q627, MEE1 27]. `pipeline:gate` cannot pass.
- A pipeline check that passes, or that is `not-run` for a reason of the pipeline, has `module` = the pipeline
  name [U Q627, MEE1 27]. A `not-run` pipeline check of a camera that could not go on is in its `<label>:not-reached` row.
- A B1 row (3.6.1: a product failure code of a camera, also on a pipeline check) counts against the model of
  its camera, and the model item is `fail` [U Q627, DBF8 12, review finding 5]. Rule (c) applies to B1 rows too: when each
  model that counts gives a B1 row in the same step, the rows have the pipeline name as `module`, and the
  pipeline item fails.
- A wedge of one camera does not fail another model [U Q627, DBF8 12, review finding 6]. When a camera wedges (`hung`,
  `crashed`, `stalled`, `device-removed`) in a step, a check of a camera of another model that fails in the same
  step keeps the `module` of its model, but it does not make that model `fail`: the model item is `partial`,
  and its item of `details.cameras` gets `"blocked_by": "<label of the wedged camera>"`. Example: case 1 of
  3.5.13, where the C922 fails `rate` during the wedge of the Kiyo Pro.
  - "The same step" is one item of `details.steps`: the checks that one progress message of a step started, from
    its `t_start_s` to the result of its last check. For the open, this is the one apply of all cameras, from the
    apply request to the end of the wait for the states (about 12 s with a wedge) [U Q627, DBF8 18].
  - A unit with `blocked_by` writes no row into the local record (2.5), so the app checks that model again at
    its next open. When each unit of a model is blocked, the model writes no row.
  - A failed row of a blocked unit counts neither for `<model>:gate` nor for the known-bad rule of 11.5: the gate
    reads it as `not-run`, so the gate is `not-run` with `gate-check-not-run`, never `fail`, and
    `details.gates` names no blocked row. Two systems with a wedge of a Kiyo Pro thus never make a C922
    known-bad.
- A row has `module` only when a summary item of that `name` exists in the report [C 3.4] [U Q627, DBF8 13, review finding
  7]. With no camera to check, and in a refused run, there is no pipeline item, so the run rows have no
  `module`.
- A check given to a model keeps its group of 3.4 for the model item: a failed `records` check makes the model
  `fail`.

**The pipeline item result [U Q627, MEE1 27].** The first rule that applies:

1. `fail`: a check whose `module` is the pipeline name is `fail`.
2. `partial`: rule (e) applied; or a check whose `module` is the pipeline name is `not-run` (except
   `self:hang-100ms:*` with `over-budget` in quick, 4.1); or in `full` the sign-off checks are not built (3.6.4).
3. `pass`: each other case.

**The model item.** The four rules of 3.4 apply to the checks whose `module` is the name of the model. A check
given to the pipeline does not change a model item [U Q622]. In `full`, 3.6.4 applies.

**The take when one camera stalls.** The stalled camera gets its B1 row or `<label>:records:rows-complete` `fail`
(`missing-rows` or `stalled`): rule (b) or the product code gives it to its model. `group:take:finished` and
`group:take:rate` are system checks. When one of them fails in the same take, it counts against that model, with
the `module` of that model, when the take error names the camera (`take_error_camera`) or when exactly one camera
of the take failed its `rows-complete`, and another model passed its `rows-complete` [U Q621]. Else it counts against
the pipeline.

**Example: three models pass, one model fails.** Four cameras of four models. The Kiyo Pro gives JPEG frames
whose MKV blocks differ from the ring (`native-jpeg:ring-equals-mkv` `fail` `jpeg-damaged`); the C922, the C930e
and the generic camera pass that check.

- Rule (b): the row has `module` `Razer Kiyo Pro`. The Kiyo Pro item is `partial` (a native JPEG check, not an
  open, rate or records check, 3.4). `<model>:gate` of the Kiyo Pro is `fail`.
- The pipeline item is `pass` in quick (the check is in full only, so quick does not see it) and `partial` in full
  today (3.6.4). The person reads: the pipeline works with three models, and the Kiyo Pro needs attention.
- If the same check failed on all four, rule (c) gives it to the pipeline: the pipeline item is `fail`, and the
  four model items keep the results of their own checks.

**Example: one model.** One C922. Its `records:rows-complete` fails with `missing-rows`.

- Rule (e): the row has `module` `Logitech C922`, the C922 item is `fail`, the pipeline item is `partial`, and
  `details.pipeline` is `{"result": "partial", "failed": "cam.media-foundation.046d-085c.0:records:rows-complete",
  "reason": "not-decided-one-model"}`. A second model in a later run can tell the two apart.

**The local record [U Q611, A].** A run writes one row for the pipeline beside the rows of the models (2.5):
`device` `"pipeline"`, with the backend, the OS key, the ABI, the level, `item` (the pipeline item) and, for
`full`, `gate`. It turns nothing on by itself (11.3). The local pass of a system on Linux and macOS needs this
pipeline row with each `gate` value `pass` [U Q623] and `turn_on` `pass`, and one model row of the same run (the
same `turn_on_utc`) with `turn_on` `pass` (11.3) [J83M 7].

#### 3.6.11 Changes to the test set [U Q612 to Q618]

The gap review of 2026-11-23 read the test set, not the report fields. The user decided seven of its proposals
on 2026-11-23 [U Q612 to Q618]. Each check below is not built, except where it says so.

- **One disk check [U Q612].** `system:disk-benchmark` merges into `system:disk` (6.2, 6.3). The check runs the
  real recorder with synthetic JPEG frames: 20 s at the real load, then 10 s at twice the load. It judges the
  write and hand-over delays (the rule of 6.2). There is no separate file of 1 GiB: this replaces the decision of
  the user of 2026-11-20 that the disk benchmark writes 1 GiB (6.3). The counts of cameras come from the measured
  JPEG size of each camera (`jpeg_kb_mean` and `measured_fps` of its `rate` row), not from fixed numbers.
- **The recording space, in quick [U Q613].** `system:recording-space` reads the kind of the volume of the
  recording folder and its free space, after the open and before the take.
  - `volume_kind`: `fixed`, `removable`, `network` or `unknown` (Windows `GetDriveType`; Linux and macOS from the
    mount table [NV]). The report holds the kind only: never a path, a share name or a volume label.
  - `minutes_free`: the free bytes divided by the sum of the bytes per second of the cameras that passed `rate`
    (`jpeg_kb_mean` x 1000 x `measured_fps`), in whole minutes. `free_gb` moves to this row.
  - `fail` with `disk-full` when `minutes_free` is less than `minutes_free_min` (5) of `details.limits`.
  - A `removable` or `network` volume does not fail the check. It gives the notice `recording-volume-not-fixed`
    with `{"kind": "<volume_kind>"}` [U Q627, MEE1 29]. Its text: "The recording folder is on a removable or network drive. A
    recording can lose frames there. Choose a folder on an internal drive."
- **Cycles [U Q614].** `<label>:cycles` runs 30 opens and closes of the product source for the first unit of
  each model, alone. `group:cycles` runs 10 opens and closes of the whole group [U Q627, MEE1 30: the name]. Together about
  one minute for each model. Known cost: on some runs this wedges a camera that is prone to wedges. The run then
  gives the notice `camera-wedged` ("please replug"), and the camera is not touched again in the run (2.3).
  `<model>:gate` requires `<label>:cycles`. `group:cycles` is a system check in `pipeline:gate`; when a camera
  wedges in it, it counts against the model of that camera, as for the take (3.6.10) [U Q627, MEE1 30].
- **The restore after a kill of the server [U Q615].** `group:restore-after-kill`: a kill of the main process
  during a stream, a new start, and a read of the controls of each camera: each control has its "before" value
  again. It is a pipeline check in `pipeline:gate`. It needs the "before" values on disk (Q608, product work of a
  later fix round). Until then it is in `details.not_built`.
- **Cameras in step [U Q616].** `group:in-step` reports the spread of the frames of one row across the cameras of
  the take (`spread_p50_ms`, `spread_p95_ms`, 1 decimal), from the sample times where `sample_time_kept` is true,
  else from the arrival times (`spread_source` `sample` or `arrival`). It is `record-only` for now: it fails
  nothing and is in no gate. Its limit stands in `details.limits` (`in_step_ms`, one frame period, not
  calibrated). It is in quick and in full, from the take, at no cost [U Q627, MEE1 24]. More runs on the test system calibrate
  the limit (3.6.14).
- **60 fps [U Q617].** `<label>:exposure:<w>x<h>@60`, `<label>:auto-exposure:searched:<w>x<h>@60` and
  `<label>:auto-exposure:holds-rate:<w>x<h>@60` are removed (5.3, 8.2). `<label>:rate:<w>x<h>@60` stays.
- **The long take [U Q618].** A take of 5 minutes is an option of full, not part of the default run: the package
  option `long_take=False` of `certify()` and `certify_plan()` [C 2.2] [U Q627, MEE1 30: the name]. With `long_take=True`, the
  run adds `group:take-300:finished` and `group:take-300:rate` (the two rows of Q598) and the facts of 5.5 over
  5 minutes. The default full keeps the take of 30 s. The option changes which checks run, so the plan counts
  them; a run without the option is complete for its level [C 2.2].

The other proposals of the gap review are not decided. Section 14 holds them as questions.

#### 3.6.12 Drops and additions of Q624 [U Q624a to Q624m]

The user decided the proposals of the gap review on 2026-11-23 (Q624a to Q624m,
[ADR-493E](../decisions/entries/493E-decisions-of-the-user-on-the-certify-check-drops-and-additions.md)). His
words: "Q624f - use 3 as the lower value, and 12 as the upper value. otherwise yes to all of Q624". None of these
checks is built. Each one stands in `details.not_built` until its step of 3.6.7 lands (Q591). The choices of
the agent are in [ADR-DBF8](../decisions/entries/DBF8-choices-of-the-certify-names-verdicts-and-checks.md).

**Drops and merges.**

- (a) `system:backend` is dropped: `details.backend` holds the backend one time.
- (b) `system:virtual-cameras` is dropped: `detect` holds the count (`virtual`).
- (c) `control:white-balance` and `control:power-line` are not checks. Their values are facts of
  `details.cameras[]`: `white_balance`, `white_balance_auto` and `power_line` (the native values, or `null`)
  [U Q627, DBF8 1: the key names].
- (d) `control:focus:sharpness` and `control:autofocus` are dropped until a pass rule exists. Focus matters for
  calibration boards, so they come back with a pass rule (3.6.14). On 2026-12-09 the user gave the pass rule of
  `control:autofocus` [U Q1422]: it comes back in 5.4.1, built. `control:focus:sharpness` stays dropped.
- (e) `<label>:timings` merges into `<label>:cycles` and `details.steps`: `cycles` gets `open_ms_p50`,
  `open_ms_max`, `first_frame_ms_max` and `close_ms_max` over its opens.
- (f) The scale self-check runs at two points, 3 and 12 cameras: `self:scale-3` and `self:scale-12` replace
  `self:scale-4` and `self:scale-8` (7). The proposal of one check at 8 is refused.
- (g) Replaced by a later answer of the user [U, [ADR-63D9](../decisions/entries/63D9-decisions-of-the-user-on-the-processors-the-build-order-and-the-certify-choices.md)]: `self:idle-cpu`, `self:ring:torn` and
  `self:ring:lapped` run on every processor, not on ARM only. The first answer (ARM only) does not apply.
- (h) [U Q624h: read the rule, and drop them if they only served the unit id.] The outcome is a choice of the
  agent [U Q627, DBF8 8] (ADR-DBF8 item 8): `identity:stable` and `identity:unique` stay. Their rule (10.2) is about the
  `camera_id` of the product,
  not about the unit id of the report: the product keys the settings of a camera, its restore record and the
  selection of the UI by `camera_id`, so an id that changes between two detections, or two units of one model
  with one id, breaks the product. Q595 does not touch them.

**Additions.** "Kind" is the verdict side of 3.6.10.

| Check | Level | Kind | Pass rule | Numbers | Test | Build step |
|---|---|---|---|---|---|---|
| `<label>:records:mkv-opens` (i) | both | pipeline | The MKV of the camera opens through the reader of the product, with its index, and its frame count equals the frame count of the take (not the rows of the CSV: a short CSV then fails only `rows-complete`) [U Q627, DBF8 18, review]; `fail` `mkv-not-readable` or `mkv-frames-differ`. Today certify reads each block at its byte offset from the sidecar, so a broken index passes. | fail: `mkv_frames`, `frame_count`; none on a `pass` | T-CERT-112 | 13 |
| `<label>:bursts` (j) | full | no verdict | `record-only` for now, as `group:in-step`, with the `module` of its model: the share of the arrival intervals of the take that are shorter than half a frame period. | `burst_share` (3 decimals), `intervals` | T-CERT-113 | 13 |
| the notice `camera-usb3-on-usb2-link` (k) | quick | system | No check row [A]. It fires only on a fact of the system, never on `bcd_usb` alone: `usb3_capable` `true` and `usb_link` `USB 2`. 3.6.13 gives the fact on each system. Its values: `{"camera": "<name>"}`. Its text: "Camera <name> is a USB 3 camera on a USB 2 port. Plug it into a USB 3 port (often blue) if the computer has one." The summed need of the cameras on one controller waits for `group:contention`. | `usb3_capable` and `usb_link` of `details.cameras` | T-CERT-114 | 13 |
| `system:memory` (l) | quick | system | Before the open: the free memory is at least the need of the rings of the cameras to open; on Linux also the size of the shared-memory mount (`/dev/shm`) is at least that need; `fail` `memory-low` or `shm-too-small`. The need of a camera is the sum of `ring_total_size(slot_count(history_s, fps), slot_capacity)` of `skellycam/core/ipc/frame_ring/layout.py` for each ring that the product makes for it (about 26.5 MiB for the JPEG ring at 720p30 [M log]). The open still runs after a `fail`. | `memory_free_mib`, `rings_need_mib`, `shm_size_mib` (Linux; else `null`) | T-CERT-115 | 13 |
| `group:take-again` (m) | full | pipeline | A second take of 2 s right after the first finishes, and each camera has its rows; `fail` with the reasons of `group:take:finished` and `missing-rows`. One test: "a second take works". | `cameras`, `take_seconds`, `frame_count` | T-CERT-116 | 14 |
| `group:preview-during-take` (m) | full | pipeline | A reader decodes the preview frames of each camera during `group:take-30`; the take loses no frame because of it. Planned only: it is built when the preview UI of step 4b exists, and it stays in `details.not_built` until then. | `preview_fps`, `preview_skipped_share` | T-CERT-122 | later |
| `report:rules` (m) | both | no verdict | Before `certify()` returns, the report meets the privacy and form rules of the validator (today `skellycam/tests/certify/report_rules.py`; it moves into the package, `skellycam/core/certify/report_rules.py` [U Q627, DBF8 5]). It checks the report without its own row. A failure is a fault of the writer of skellycam, not of the pipeline of the person: `fail` `report-rules` with the count, and the code `report-rules` goes into `evidence.reasons` [C 7.1 statement 7: the package adds its own codes] [U Q627, DBF8 5, review]. The row gives no verdict to the pipeline item and is not in `pipeline:gate`. The problems are never copied as text. | `problems` | T-CERT-117 | 9 |
| `system:camera-access` on Windows (m) | quick | system | `record-only` with the fact `access` [U Q627, DBF8 6, review]: the check reads a setting and judges nothing of its own. Before the opens: the privacy setting of Windows lets desktop programs use the camera, or not. With `denied`, each camera is `not-run` `no-access`, not `fail` (10.2). Windows reads the consent store of `webcam` for desktop programs [NV]. | `access` (`allowed`, `denied`, `unknown`) | T-CERT-118 | 13 |
| `system:power` (m) | full | system | `record-only`. | `on_battery`, `power_plan` (`balanced`, `high-performance`, `power-saver`, `other`; never the name of a plan of the person), `usb_selective_suspend`, `usb3_link_power_saving` (booleans or `null`) | T-CERT-119 | 14 |
| `system:timer` (m) | full | system | `record-only`, about 1 s: the real length of a sleep of 1 ms, and the step of the clock. | `sleep_1ms_p50_ms`, `sleep_1ms_p99_ms`, `clock_step_us` | T-CERT-120 | 14 |

- The new reason codes: `mkv-not-readable`, `memory-low`, `shm-too-small`, `report-rules`; the new notice code
  `camera-usb3-on-usb2-link` (section 15).
- `pipeline:gate` also requires `<label>:records:mkv-opens` of the units whose row has the pipeline `module`, and
  `group:take-again` and `system:memory`. `report:rules` is in no gate. `<model>:gate` also requires a row of
  this list that the rule of 3.6.10 gives to the model.
- The catalogue of 3.6.2 gets these rows at their levels. 3.6.8 counts them.

#### 3.6.13 The USB 3 capability on each system [U Q624k, 63D9, Q628, Q629]

The user asked for the notice of a USB 3 camera on a USB 2 link on macOS and Linux too [U, ADR-63D9]. The notice
needs two facts: the operating speed of the link (`usb_link`, read today by
`skellycam/core/device_detection/usb_connection.py` on the three systems) and the USB 3 capability of the
device. `bcd_usb` alone is not a fact: a USB 3 device on a USB 2 link presents `bcdUSB` 0x0210 there, and many
pure USB 2 cameras also declare 0x0210. `details.cameras[]` gets one key [U Q628]:

| Key | Type and values | Present (else) | Privacy |
|---|---|---|---|
| `usb3_capable` | `yes`, `no`, `possible`, `null` [U Q629; was `true`, `false`, `null` in Q628] | always; `null` when no source below tells | a model fact |
| `usb3_capable_source` | `os`, `list`, `bcd`, or `null` with `usb3_capable` `null` [U Q629] | always | a closed name |

**The order of the sources [U Q629].** The first source that gives an answer sets the fact:

1. `os`: the fact of the system (the table below): `yes` or `no`.
2. `list`: the field `usb3_capable` of the model in the list of known cameras (9.4): `yes` or `no`. Thus the
   fact is exact for a known model on each system.
3. `bcd`: `bcdUSB` of the device descriptor with the running link. On a SuperSpeed link the answer is `yes`. On a
   USB 2 link, `bcdUSB` 0x0200 or 0x0201 gives `no`: a USB 3 device that runs at high speed presents 0x0210 or
   higher, and the host asks a BOS only from a device above 0x0200 [NV: the USB 3.x specification is not read
   here; Microsoft, "USB 2.1, 2.0, 1.1 device enumeration changes in Windows 8", describes the BOS request above
   0x0200]. 0x0210 or higher gives only `possible`, because many pure USB 2 cameras declare 0x0210 with LPM. The
   lab cameras of 2026-11-23 [M, relayed]: the C922, the C930e and the generic camera present 2.00 (`no`); the
   Kiyo Pro presents 3.20 on its USB 3 link (`yes`). This source also serves Linux with no `bos_descriptors`.

**The notice rule (each system) [U Q628, Q629].** `camera-usb3-on-usb2-link` fires when
`usb3_capable` is `yes` and `usb_link` is `USB 2`. With `possible` on a USB 2 link, the milder notice
`camera-maybe-faster-usb-port` fires, with the text "Camera <name> may support a faster USB port. If the
computer has a USB 3 port (often blue), try it there." [U Q629]. With `no` or `null`, no notice. A
guess never gives the text of a fact.

| System | Operating speed (today) | USB 3 capability | Uncertain |
|---|---|---|---|
| Windows | the connection information of the hub, `IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX_V2`, bit 0 of its flags (`DeviceIsOperatingAtSuperSpeedOrHigher`) | bit 1 of the same flags (`DeviceIsSuperSpeedCapableOrHigher`); `usb_connection.py` already reads the flags word at offset 12 | [NV]: a check on hardware is open (a Kiyo Pro on a USB 2 port) |
| Linux | sysfs `speed` of the USB device (Mbit/s: 480 is USB 2, 5000 or more is USB 3) | sysfs `bos_descriptors` of the USB device: the cached BOS of the device, a binary file, read-only for each user (`BIN_ATTR_RO`, mode 0444), present only when the device has a BOS. `usb3_capable` is `true` when it holds a SuperSpeed USB Device Capability (`bDevCapabilityType` 0x03) or a SuperSpeedPlus capability (0x0A), `false` when the file exists with neither, `null` when the file does not exist | The attribute came in 2024 (the ABI file says "March 2024"; probably kernel 6.9) [NV: the first release]. On an older kernel the BOS is not in sysfs: the `descriptors` file holds only the device and configuration descriptors, and a BOS request through usbfs (`/dev/bus/usb/BBB/DDD`) needs a control request and so write access to the node, which a normal user usually does not have [NV]. Then `usb3_capable` is `null`. The kernel reads the BOS only from a device with `bcdUSB` 0x0201 or higher, which each USB 3 device on a USB 2 link has. |
| macOS | IORegistry property `USBSpeed` of the `IOUSBHostDevice` (`ioreg -a -r -c IOUSBHostDevice`); 3 is high speed, 4 or more is SuperSpeed | At detection none: the known list, then `bcd` (no request to the camera). The trial of the end of a full run tries the BOS request (method 2 below) [U Q629] | [NV] on each point, until the reports of the trial show it |

**The methods on macOS, ranked [U Q629].** The user asked: "try a little harder to build a test we can include into
certify to find out this information" [U, ADR-BG8P]. He refused a stand-alone probe: "the certify process is the
only way any tests are ever run on machines other than this one" [U Q629]. Each method must not disturb the
camera: no stream, no claim of an interface, no exclusive open. Everything below is [NV] until the reports of
the trial show it.

| Rank | Method | What it tells | Rights and risk |
|---|---|---|---|
| 1 | The known list (`usb3_capable` of the model, 9.4) | exact for a listed model, on each system | none |
| 2 | GET_DESCRIPTOR(BOS) on the default pipe through `IOUSBDeviceInterface::DeviceRequest`, with no `USBDeviceOpen` and no `USBDeviceOpenSeize`: a read of 5 bytes, then of the total length; it changes no state | exact (a SuperSpeed or SuperSpeedPlus device capability in the BOS) | No root. No entitlement for a program outside the App Sandbox; a sandboxed app needs `com.apple.security.device.usb` [NV]. Apple's documentation says that the device must be open for a device request, but libusb notes that Apple's USB Prober sends a descriptor request with no open; the request can fail with `kIOReturnNotOpen` [NV]. libusb itself calls `USBDeviceOpenSeize` before its descriptor request; certify must not, because a seize asks the driver of the camera to let go. The IOUSBLib interface is old but still works on Apple Silicon and Intel through libusb [NV]. |
| 3 | `bcdUSB` with the running link (`ioreg`) | `no` (0x0200, 0x0201) or `possible` (0x0210 and higher) on a USB 2 link; `yes` on a SuperSpeed link | none (a registry read) |
| 4 | The IORegistry keys of the `IOUSBHostDevice` (`ioreg -a -l -r -c IOUSBHostDevice`): `USBSpeed`, `UsbLinkSpeed`, `bcdUSB`, and any key with "BOS", "SuperSpeed" or "Capab" in its name | today only the running speed; no documented key gives the capability; the trial records if such a key exists | none |
| 5 | `system_profiler -json SPUSBDataType` | its "speed" ("Up to 480 Mb/s") follows the running link, not the capability (an iPhone shows 10 Gb/s with a USB 3 cable and 480 Mb/s with a USB 2 cable); new macOS versions may lack `SPUSBDataType` | none; about 1 s to 10 s |

At detection, macOS uses the known list, then `bcd` (no request to the camera). Linux uses `bos_descriptors`, then
the list, then `bcd`. The trial below tries each method.

**The trial: `<label>:usb3-trial` [U Q629].** The user agreed: "The method trial runs inside certify: The
three-state fact (yes, no, possible) and the milder notice for "possible" as before. On macOS and Linux, a
record-only check at the end of a full run tries every method and reports each answer. The request to the camera
runs last, followed by a check that the camera is still listed." [U Q629]

- **Level and system.** `full` only, never `quick`. macOS and Linux only; Windows has the exact hub flag and no
  trial. One row for the first unit of each model, as the camera block of 5.1 [A].
- **Its place.** The very end of a full run: after phase G (each other check of the cameras has ended, and each
  camera is released and restored), before phase H (2.3) [U Q629]. A camera that hung or wedged earlier in the run
  gets no trial (2.3); its row is in `<label>:not-reached`.
- **Its order inside.** First each method that sends nothing to the camera (macOS: the known list, `bcd`, the
  IORegistry keys, `system_profiler`; Linux: `bos_descriptors`, the known list, `bcd` from sysfs `version`). Then,
  as the last action of the trial, the request to the camera: on macOS method 2; on Linux one GET_DESCRIPTOR(BOS)
  through usbfs (`USBDEVFS_CONTROL` on the node of the device, which needs write access; a normal user often has
  none, and then the row has `PermissionError`) [U Q629; A: the Linux request].
- **The guard.** Before the request, the code reads the vendor id, the product id and the release number of the
  device through the same interface (macOS: the function table of `IOUSBDeviceInterface`; Linux: the cached device
  descriptor that a read of the usbfs node gives with no request) and compares them with the registry (macOS) or
  sysfs (Linux). On any difference it sends nothing and writes `FunctionTableNotVerified` [U Q629].
- **The listing after.** After the request, one new device listing (macOS `ioreg`; Linux sysfs) records if the
  camera is still listed with the same USB id at the same place [U Q629]. When it is not, the row has
  `still_listed` `false`, and the notice `camera-gone-after-usb-trial` tells the person: "Camera <name> stopped
  answering after the last check of the run. Unplug it and plug it in again." [A: the text].
- **It fails nothing [U Q629].** The row is `record-only`, with the `module` of its model, in no gate, and it
  feeds no verdict: `usb3_capable` and the notices of detection do not change in the run.
- **Its numbers [A].** `os_fact` (`yes`, `no` or `null`; Linux `bos_descriptors`), `list` (`yes`, `no`,
  `null`), `bcd` (`yes`, `no`, `possible`, `null`), `ioreg_capability_key` (macOS; `true` when a key name of
  method 4 exists, else `false`), `system_profiler_mbps` (macOS; 480, 5000, 10000, 20000 or `null`),
  `bos_request` (`yes`, `no`, `null`), `still_listed` (`true`, `false`), and for each method that failed
  `<method>_error` with the class name of the error from a fixed list (`PermissionError`, `TimeoutError`,
  `OSError`, `NotOpen`, `FunctionTableNotVerified`, `NoBosDescriptor`, `PlugInNotCreated`, `InterfaceNotFound`,
  `NotSupported`). No free text, no serial number, no location id, no path, no product text.
- **Its future.** When the reports of the trial show that the request is safe (each camera still listed, no
  fault) or not, the user decides in a later decision whether the request moves to the detection, or whether the
  trial goes [U Q629].
- **No stand-alone probe [U Q629].** The script `decisions/scripts/probe_usb3_capability_macos.py` of the
  previous commit and its tests are removed [A]: the rules of `AGENTS.md` put code that a test runs in `tools/`,
  and the certify code will own these parsers. The synthetic samples of its tests are the samples of T-CERT-114.
- **Time.** About 2 s for each model on Linux and up to 15 s on macOS (with `system_profiler`) [NV].

Sources for macOS (read on 2026-11-23, as data): the libusb darwin backend
(`https://github.com/libusb/libusb/blob/master/libusb/os/darwin_usb.c`: "According to Apple's documentation the
device must be open for DeviceRequest but we may not be able to open some devices and Apple's USB Prober doesn't
bother to open the device before issuing a descriptor request", and the call of `USBDeviceOpenSeize` before it);
Apple IOUSBLib documentation in the IOUSBFamily sources (`https://opensource.apple.com/source/IOUSBFamily/`);
a Japanese blog that compares the `system_profiler` speed of one iPhone with two cables
(`https://dev.classmethod.jp/articles/20250110-check-the-data-transfer-speed-of-usbc-cable-with-system_profiler/`).

Sources for Linux and Windows (read on 2026-11-23, as data): the Linux USB sysfs ABI file
(`https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-bus-usb`, entries `bos_descriptors` and `speed`); the
patch "usb: Export BOS descriptor to sysfs" (`https://lkml.iu.edu/hypermail/linux/kernel/2403.0/03549.html`:
`BIN_ATTR_RO(bos_descriptors, 65535)`, visible only when `udev->bos` is set); Apple `IOUSBHostObject`
(`https://developer.apple.com/documentation/iousbhost/iousbhostobject`: "Creates a USB host object and sets up a
communication channel to the kernel", property `capabilityDescriptors`); Apple `IOUSBHostDevicePropertyKey`
(`https://developer.apple.com/documentation/iousbhost/iousbhostdevicepropertykey`: no speed or capability key);
an Apple Community thread on the missing `SPUSBDataType` (`https://discussions.apple.com/thread/256180514`).

**Tests (T-CERT-114) with sample data.** No recording on hardware exists yet, so the samples are made from the
layouts of the specifications and are marked as such [NV until a recording replaces them]:

- Windows: a flags word `0x2` (capable, not operating) with `usb_link` `USB 2`: notice; `0x3`: no notice; `0x0`
  with `bcd_usb` `0210`: no notice.
- Linux: a fake sysfs tree with `speed` `480` and a `bos_descriptors` file of the bytes `05 0F 16 00 02`, then a
  USB 2.0 Extension capability `07 10 02 06 00 00 00`, then a SuperSpeed capability `0A 10 03 00 0E 00 01 0A FF
  07`: `usb3_capable` `true` and the notice; the same with only the USB 2.0 Extension (the header set to its length): `false`, no notice; no
  `bos_descriptors` file: `null`, no notice.
- macOS, synthetic: an `ioreg -a -l` plist with a Kiyo Pro (`idVendor` 0x1532, `idProduct` 0x0E05, `bcdUSB`
  0x0210, `USBSpeed` 3, `UsbLinkSpeed` 480000000, a child of `bInterfaceClass` 14, a serial and a `locationID`),
  a C922 (`bcdUSB` 0x0200, `USBSpeed` 3) and a keyboard (class 3): two video devices; the Kiyo Pro gives
  `possible` and the milder notice at detection; the C922 gives `no`; no serial and no location is in the report.
  A `system_profiler -json` sample with `"speed": "Up to 480 Mb/s"` gives `system_profiler_mbps` 480. The BOS
  bytes of the Linux bullet give `bos_request` `yes`; the bytes `05 0F 08 00 01 03 10 0A` (SuperSpeedPlus only,
  shortened) give `yes`; a device descriptor in place of a BOS gives `null` with `NoBosDescriptor`.
- Each system: a known model with `usb3_capable` `true` in the list and no system fact: `yes` (`list`).

**A wider USB speed test? [U Q628, M7JC 11].** The recommendation: no streaming throughput test. The inventory already holds
the negotiated link of each camera (`usb_link`), its capability (`usb3_capable`), its host controller and its hub
depth (`controller`, `controller_id`, `hub_depth`, 3.5.5), so a developer sees how many cameras share one
controller. The effect that matters, cameras that lose frames or fail to open when they share a controller, is
measured by `group:contention` and `group:open` with the real modes (Q599). A separate throughput test would
stream each camera at each mode, cost minutes, and add opens, which is the main cause of a wedge. A summed
bandwidth figure for each controller can come later from the same inventory facts, beside `group:contention`.

#### 3.6.14 Open points of the report shape [U Q596, Q599, Q608, Q610, Q615, Q616, Q624, Q629]

Decided on 2026-11-23, not built. The open work of the root log points here
([ADR-H2A0](../decisions/entries/H2A0-decisions-of-the-user-on-the-certify-report-shape.md),
[ADR-BW5M](../decisions/entries/BW5M-decisions-of-the-user-on-the-two-verdicts-and-the-certify-test-set.md)).
A point that another section of this spec already states has a pointer here, and no second statement.

- **The name rule of Q596 and the contract.** Rule 16 of the contract now has the name of the list of known
  cameras, the fixed class texts and a name in any script (skellycertify ADR-PS04). The user decided to build the
  rule of 9.4 (Q1197, [ADR-XM55](../decisions/entries/XM55-decision-of-the-user-build-the-camera-name-filter-next.md)).
  The order and the filter of 9.4 now follow rule 16 (9.4, "This rule and rule 16 of the contract") [U Q1428, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)].
- **Not verified [NV].** The Windows hub flag on hardware (a Kiyo Pro on a USB 2 port), the Linux kernel release of
  `bos_descriptors`, and each macOS method of 3.6.13. The trial `<label>:usb3-trial` at the end of a full run on
  macOS and Linux reports each method (Q629, 3.6.13). When the reports show that the camera request is safe or not safe, the user
  decides whether it moves to the detection or goes (3.6.13, "Its future").
- **Later, not specified.** An optional question to the person, "What make and model is this?" (9.4).
- **The sign-off checks.** The checks `<label>:cycles`, `group:take-30`, `group:contention` and
  `group:open` are not built (Q599, Q610, 3.6.4). The check `group:restore-after-kill` is not built. It needs the
  product to keep the "before" values on disk (Q608, Q615, 3.6.11, 8.3). It can use the restore file with a folder of its own run
  ([ADR-HQE5](../decisions/entries/HQE5-choices-of-fix-lane-4.md)).
- **Q616.** More certify runs on the test system calibrate the limit of `group:in-step`. Today the limit is one
  frame period (3.6.3, 3.6.11).
- **The limits of 3.6.6 are not calibrated.** `near_arrival_p5_ms` is -50 ms. The take rate limits are in 3.6.6 item 6. They
  rest on two cameras and three runs.
- **Q1405.** Certify hardware runs on real cameras calibrate `long_interval_periods` (1.5) of `<label>:time-gaps`
  (10.2). On Windows it is the check that judges today
  ([ADR-4E3A](../decisions/entries/4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md)).
- **A fault of the product.** A log line of the product prints the full path of the evidence file when a
  `FileNotFoundError` occurs. The path can hold the user name. The kept logs are never sent (3.5.11).
- **Gap review, Q624a to Q624m**
  ([ADR-493E](../decisions/entries/493E-decisions-of-the-user-on-the-certify-check-drops-and-additions.md)). Focus
  matters for calibration boards, so `control:focus:sharpness` and `control:autofocus` come back when they have a
  pass rule (Q624d, 3.6.12). `control:autofocus` has its rule since Q1422 (5.4.1). `group:preview-during-take` waits for the preview UI of step 4b (3.6.12).
- **Named only, not specified.** Codec checks from the H.264 study: which encoders exist and work; per GPU model,
  the stream limits of each hardware encoder with the sustained number and the CPU crossover; what the Electron UI
  can decode. The user wants them in certify if the study finds answers.

### 3.7 Format 1.11.0 [U Q1413; P]

The owner agreed on 2026-12-09 that skellycam does the work that format 1.11.0 gives it, in one lane, spec and
tests first (Q1413). The contract is `report-format.md` at commit `c6a0518` of `main` of skellycertify (section 0).
[P] marks a choice of the lane. The user accepted these choices (Q1464). [ADR-M778](../decisions/entries/M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md)
supersedes their entry, [ADR-TGD0](../decisions/entries/TGD0-choices-of-the-format-1-11-0-lane.md).

**What the code writes.**

- `schema` was `skellycertify.report/1.11.0` at this build [C 3.1]. Now it is `skellycertify.report/1.12.0` (3.8).
- `package.tree_check` [C 3.2] [P]: `git` when the read of 3.5.16 gave a `true` or a `false` from git;
  `build-file` when the build file gave the value (3.5.16 rules 1 and 2); `none` when `tree_modified` is `null`.
  skellycam has no `record` and no `manifest` check.
- `package.tree_rule` [C 3.2] [P]: in a source checkout, the sha256 of the bytes of call 1b, 64 lower-case hex
  digits, when those bytes are a valid rule file (the form of `load_rule`); `null` when the commit holds no
  valid rule file. Certify writes the field only when git read the commit (`details.tree_read` `git` or
  `no-rule`): with `skipped`, `no-git`, `git-failed`, `git-timed-out` or `not-top`, git did not read it, and
  `null` would be a false fact. A frozen or installed build writes no `tree_rule`: the build file has no sha256,
  and the field is optional. `details.tree_rule` keeps the rule version (3.5.16).
- `evidence.reasons` gets `tree-not-checked` when `tree_modified` is `false` and `tree_check` is not `git`,
  `record` or `manifest` [C 5.3, C 7.1 statement 3]. Thus the `false` of a build file makes the report a record
  only. The code still adds `modified-tree` when `tree_modified` is not `false`.
- `host.memory_bytes` is rounded down to a whole MiB (a multiple of 1048576) [C 3.3, format 1.10.0].
- `certify()` and `certify_plan()` accept the keyword-only option `setups=None` (2.4), and the plan has
  `"setups": []` [C 2.2, C 2.6, format 1.8.0]. skellycam has no setup check, so a setup never changes a run.
- skellycam has no generated version file: the version is in the tracked `skellycam/__init__.py`. The one
  generated file in a code root is the build file `skellycam/build_info.json`, which `[repo] ignored_in_code`
  of `certify-tree-rule.toml` already names. Thus the case `generated-version-file` adds no path to `[repo]`.

**Each change from 1.7.0 to 1.11.0 that touches what skellycam writes.**

| Format | Change | skellycam |
|---|---|---|
| 1.8.0 | The option `setups` and the plan list `setups` [C 2.2, C 2.6]. | Built (above). |
| 1.8.0 | The level rules and the order rule [C 2.7, C 5.6]. | Not changed. The levels of the list (3.1) follow 3.6.2. An audit of each check against C 5.6 is open work. |
| 1.9.0 | The `skipped` reason `declined` [C 3.7]. | Not used: no setup check. |
| 1.9.0, 1.11.0 | One list of check names, as one YAML file with a fixed form [C 5.7]. | Built: `certify-checks.yaml` (3.1), T-CERT-262. |
| 1.10.0 | The optional field `seconds` of a module report [C 3.1]. | Not built. The field is optional. Later [U Q1430]. |
| 1.10.0 | Memory in whole MiB [C 3.3]. | Built (above). |
| 1.10.0 | The exact count of `total` [C 2.6]: a row that the run writes only after an event does not count. | Built: the plan counts no `session:exit`, and a quick run with no camera to check writes no row (3.6.1, 9.1; T-CERT-103, T-CERT-264) [U Q1429, Q1458, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]. |
| 1.10.0 | What a check writes [C 5.8]. | Not checked. An audit of each check is open work. |
| 1.10.0 | `device` `null` for a camera item with no USB id [C 3.7]. | Already true: `device_key` gives `None`. |
| 1.10.0 | Each check on one line of the data block of a report file [C 4.2]. | Not used: skellycam writes no report file of C 4 (21.3 item 6). |
| 1.7.0 (patch) | The sources of a camera name, in the order of rule 16 of C 6 (skellycertify ADR-PS04). | Built: 9.4 has the order and the filter of rule 16, with its stricter rules (T-CERT-94, T-CERT-216) [U Q1428, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]. |
| 1.11.0 | `tree_check`, `tree_rule`, `tree-not-checked`; `null` for a commit with no rule file [C 3.2, C 5.3, C 7.1]. | Built (above; 3.5.16 rule 7). |
| 1.11.0 | `package.dependencies` and `dependency-modified` [C 3.2, C 5.3]. | Not built. The run loads the siblings `skellylogs` and `skellypings`. The field is optional, and a value with no `git`, `record` or `manifest` check of a sibling gives `dependency-modified`. Later [U Q1430]. |
| 1.11.0 | The pair check `<label>:pair` [C 3.6]. | Not used: it is a check of skellytracker. |

### 3.8 Format 1.12.0 and the reason texts [U Q1512]

Status: built. The user accepted the choices of the lane and the build in Q1512 on 2026-12-10
([ADR-22X5](../decisions/entries/22X5-choices-of-the-reason-texts-lane.md)). [P] in this section marks such a choice. The contract is
`report-format.md` at commit `bb8f5f7` of `main` of skellycertify (format 1.12.0, skellycertify ADR-MC3T). A session
of FreeMoCap relayed on 2026-12-10 that the user decided there (its Q8) that the camera texts of FreeMoCap move into
the list of skellycam, and that FreeMoCap then reads them from skellycam. This is a relay. It is not a decision of
the user to skellycam.

**1. The pin and the schema.**

- The pin of section 0 moves to commit `bb8f5f7` of `main`, format 1.12.0.
- `SCHEMA` of `run.py` becomes `skellycertify.report/1.12.0` [C 3.1]. The fields of a module report do not change.
- The schema moves only when each reason code of skellycam has a text or the mark (T-CERT-296) and each text obeys
  C 5.4 (T-CERT-295) [C 5.4].
- The module reports and the report file of one run have the same schema id [C 8]. So FreeMoCap keeps 1.12.0 on its
  fork branch, and both packages release together with this build [U Q1512, [ADR-M778](../decisions/entries/M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md)].

**Each change from 1.11.0 to 1.12.0 that touches skellycam.**

| Format | Change | skellycam |
|---|---|---|
| 1.12.0 | The schema id [C 3.1]. | Built (item 1). |
| 1.12.0 | The list gives each reason code its text for the person, or marks it as a note for the team. A text has at most 200 characters, uses only the characters of rule 18 and obeys rule 17 [C 5.4]. | Built. The data is in `skellycam/REASON_CODES.md` (item 2). The text of `below-floor` has an ASCII `x` in `640 x 360`, because rule 18 does not allow `×` (U+00D7) [U Q1512]. T-CERT-295 checks each text. |
| 1.12.0 | The texts of the common codes. A code of `evidence.reasons` has no text [C 5.3]. | The list gives no text for a common code: C 5.3 gives them. |
| 1.12.0 | Part 8 of C 4.2 is the table `\| Package \| Module \| Reason \|` with the texts. | Not used: skellycam writes no report file of C 4 (21.3 item 6). FreeMoCap writes the file, and it reads the list file (item 3). The Markdown writer of 21.8 [U Q1352] reads it by the same rules when it is built. |
| no format change | Section 9 of the contract still gives `section 15 of specs/certify.md` as the place of the list of skellycam, and schema 1.11.0. | A request to the contract owner after the build [C 5.5]: the place is `skellycam/REASON_CODES.md`. |

**2. The list file.**

- `skellycam/REASON_CODES.md` is the one source of the texts. No code and no other file holds a copy of a text.
- The table "Codes of skellycam" has the columns `Code`, `Meaning` and `Text for the person`. It is the first table
  of the file whose header has the cells `Code` and `Text for the person`, and it must stay the first one: a reader
  takes the first such table (item 3). The table "Common codes" has no such column. The table "Notice codes" comes
  after it. There `Text for the person` is the text of a notice.
- A cell of `Text for the person` in the table "Codes of skellycam" holds a text, or exactly
  `A note for the team: no row.`, the spelling of C 5.3. A reader takes a cell that starts with `A note for the team`
  as a note for the team.
- The row `<ExceptionClass>` has the text `did not pass a check` [C 4.2 part 8]. It is not a code.
- The texts are the texts of item 15 of the FreeMoCap plan at commit `e18cc832` (freemocap ADR-3BJ7), word for word.
  The 7 codes of the table that the relay names as notes have the mark. `not-built`, the eighth note, is a common
  code: C 5.3 already marks it.
- The list gives no text for a common code: C 5.3 owns those texts [C 4.2 part 8]. So the texts of item 15 for the
  11 common codes that it has are not used [owner question].
- `camera-wedged` and `camera-not-restored` are notice codes and the reasons of the cleanup rows `release:<label>`.
  Part 8 shows no cleanup row. C 5.4 still asks for a text for each reason code. So the build adds their two rows to
  the table "Codes of skellycam", with the texts of item 15: `stopped responding; unplug it and plug it in again` and
  `a setting was not put back after the check`. In the same commit it changes T-CERT-30 and T-CERT-67 to read the text
  of a notice from the table "Notice codes" (built). `camera-focus-off` is only a notice code. It gets no text.
- `known_codes()` of `report_rules.py` reads the first cell of each row. The new column does not change it.
- The package ships the file. `"skellycam" = ["REASON_CODES.md"]` is in `[tool.setuptools.package-data]` of
  `pyproject.toml`, and a `datas` line of `skellycam.spec` puts the file in `skellycam` (built). Before the build,
  `uv build` of commit `8f5818ce8` gave only `known_cameras.json` and `build_info.json` as data files. After it, the
  sdist and the wheel also hold `skellycam/REASON_CODES.md` (2026-12-10).

**3. The read path for a host [P].**

- The read path is the file `REASON_CODES.md` in the folder of the package `skellycam`. There is no Python function
  for it. A host finds the folder with `importlib.util.find_spec("skellycam")` (`submodule_search_locations`), with
  no import: `import skellycam` attaches the warning pipe and starts beartype (`skellycam/__init__.py`).
- The host reads the first table whose header has the cells `Code` and `Text for the person`. A code cell is in
  backticks.
- The host uses the text `did not pass a check` [C 4.2 part 8] for a code with no row, for a missing file, for a file
  with no such table, and for a text that has more than 200 characters, a character that rule 18 does not allow, or
  `://` or `www.`.
- A frozen host must put the file at `skellycam/REASON_CODES.md` in its frozen tree. With PyInstaller, the spec of the
  host adds `collect_data_files("skellycam", includes=["REASON_CODES.md"])` to its `datas`. This is the recommended
  way, because it finds the file of the installed package. That `find_spec` gives the folder of the frozen tree in a
  PyInstaller build is [NV].

**4. The raw mode at 1280x720 (`has_raw_720p30`).** The relay says that the user wants `no-mjpg-mode` to be a
problem only when the camera also has no raw mode at 1280x720 and 30 fps or more. The reader of the report applies
the rule. Certify gives the fact:

- The rows `<label>:detect` and `<label>:detect:mjpg-mode` get the number `has_raw_720p30`.
- When `unit.device.modes_read` is true, it is
  `any(m.format in RAW_FORMATS and (m.width, m.height) == (1280, 720) and at_floor(m.framerate) for m in unit.device.capture_modes)`.
  Else it is `null`. `RAW_FORMATS` is `YUY2` and `NV12`, the raw formats that skellycam opens (cap 13.1). `RAW` and
  `H264` are never opened (cap 7.4), so they do not count. `at_floor` counts 29.97 as 30 (U11).
- Media Foundation fills `capture_modes` (cap 7.4, 22.2). The OpenCV detection gives `[]` and `modes_read` false,
  so the value is `null` on Linux and macOS today. When the native detection of [ux] fills `capture_modes`, the same
  rule applies [NV].
- The number is on both rows: 3.6.2 removes `<label>:detect` later, and `<label>:detect:mjpg-mode` gives the code.
- The result and the reason of `<label>:detect:mjpg-mode` do not change, and the camera gets no base from a raw
  mode. Part 8 of C 4.2 finds the text by the code only. So it still shows the text of `no-mjpg-mode` for such a
  camera [owner question].

**5. Focus that the source cannot set.** The relay says that the user wants `focus-not-settable` to be a note when
the camera has no auto focus, and a problem when it has auto focus. Facts of the code: `settable` is false only for
a source with `takes_focus_gain` false, today the OpenCV source (cap 11.5.1). `auto_supported`, `min` and `max`
come from `control_ranges()` of the source, also when `settable` is false.

- The table "Which camera gets a write" of 5.4.1 gets a new row directly before the row of `focus-not-settable`:
  "`auto_supported` is false, or the range has `min` equal to `max`": no write, both checks `not-run`
  `no-auto-focus`. The other rows and their order do not change.
- Then `focus-not-settable` means a camera with auto focus, or a camera whose auto focus is not known.
  `no-auto-focus` means a camera with no auto focus. It is a note for the team.
- A source that sets focus gets the same result as before: the old row of `no-auto-focus` already took these cases.
- Each row of the table applies before the write, and the reads make no camera call. The step writes nothing in
  either case. The rules of 5.4.1 do not change.
- Limit: the OpenCV source gives no range (its `control_ranges()` gives `{}`). There `auto_supported`, `min` and
  `max` are `null`, so the
  report still cannot tell the two cases apart, and the row stays `focus-not-settable`. The `auto` read of that
  source is true only when auto focus is on. It cannot show a camera with no auto focus, so the step does not use
  it [owner question].

**6. The tests.** T-CERT-295 to T-CERT-299 (section 17). The build also changes T-CERT-03 (the schema id
`skellycertify.report/1.12.0`) and the schema id `1.11.0` in `report_rules.py`, `test_certify.py`,
`test_certify_cases.py`, `test_certify_command.py`, `test_certify_review.py` and `test_source_tree.py`. T-CERT-269
does not change: its fake with `takes_focus_gain` false has `auto_supported` true and the range 0 to 255.

### 3.9 Format 1.13.0: the camera model is the USB id and the product text [P]

Status: built on a branch (pull request 3 of the fork). The user asked on 2026-12-14 that skellycertify and the
camera calibrations identify a camera the same way, and that the naming of the calibration plan comes to skellycam
and skellycertify.
The format change is [skellyspecs ADR-ABF7](https://github.com/domisjustanumber/skellyspecs/blob/f3a853a858fd2827e4d89c429db67f113a2ce3dd/certify-reports/decisions/entries/ABF7-format-1-13-0-camera-model-by-usb-id-and-product-text.md),
accepted by the user on 2026-12-14. The choices of this section are
[ADR-PAV7](../decisions/entries/PAV7-choices-of-the-camera-model-by-usb-id-and-product-text.md) (proposed). [P]
marks them. [U Q1552] and [U Q1553] mark the two answers of the user of 2026-12-14 in that entry.

**The pin.** The contract is `certify-reports/report-format.md` at commit
`70ddcf6eb0db375acc5301889cc5d6c7d3140243` of `main` of `skellyspecs`, format 1.13.0-alpha.1. It moved there from
`skellycertify`. Format 1.13.0-alpha.2 adds the failure facts in `facts`
([skellyspecs ADR-P5TB](https://github.com/domisjustanumber/skellyspecs/blob/f3a853a858fd2827e4d89c429db67f113a2ce3dd/certify-reports/decisions/entries/P5TB-format-1-13-0-failure-facts.md)).
A writer of alpha.2 writes them in `facts` and not in `numbers` (its section 5.8 rule 9). skellycam writes them in
`numbers` (3.5.3). Thus skellycam writes 1.13.0-alpha.1. It moves to 1.13.0-alpha.2 when it also writes the failure
facts in `facts` [U Q1553].

1. **The product text of a model.** `identity.model_product(device, private_terms)`: the firmware product text of
   9.4 rule 3 after the filter of 9.4, or `null`. It is `null` for a camera with no USB id, for a text with a
   personal-device word (9.4 rule 2), for a text that cannot be read and for a text that the filter refuses. The
   display name of the OS is never used. The private terms are the terms of the run (9.4 step 10); the detection
   of the server uses the user name and the host name of the machine (`identity.machine_terms()`), as a run does by
   default.
2. **The model.** The USB id and the product text together. The label has the mark `-<h>` of 3.1. Each part of
   certify that takes the model from the label takes the mark with it: the units of a model (3.4), the gate
   (11.3), the first unit of a model in the OpenCV block (10.8) and the order of the focus step (5.4.1).
3. **The list of known cameras.** A key is `vvvv:pppp` or `vvvv:pppp|<product text>`. A filtered text never holds
   `|`. The entry of the USB id and the text comes first, then the entry of the USB id alone (9.4 rule 1).
4. **The local record and the evidence file.** The key of a row of 2.5 and of a `cameras` row of 11.2 adds
   `product`. A row with no `product` has the product `null`. One exception: a `known-bad` row and the limit
   `wedge-risk` of a `cameras` row with no `product` apply to each camera of the USB id (11.2) [U Q1552]. The local
   record has no such exception. `camera_checks.mark_devices` takes the function `product(device)` from its caller;
   the module still does only file I/O.
5. **The report.** `SCHEMA` of `run.py` is `skellycertify.report/1.13.0-alpha.1` (the pre-release form of
   [skellyspecs ADR-YA05](https://github.com/domisjustanumber/skellyspecs/blob/f3a853a858fd2827e4d89c429db67f113a2ce3dd/decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). A `camera` item of the summary has `product`: the text, or `null` [C 3.7]. There is one
   item for each USB id and product text. The plan gives `product` in each item of `details.cameras` and
   `details.unchecked`, and the OpenCV block in each item of `details.opencv.cameras`.
6. **The skip of the OpenCV block** (`opencv_skip`, 2.3) still compares the USB id alone. A wedged camera thus also
   skips an OpenCV camera of the same USB id and another product text. This is the safe side.
7. **The tests.** The autouse fixture of `conftest.py` gives each certify test the product text `null`, so the
   labels and the models of the older tests do not change. T-CERT-300 to T-CERT-304 and T-CERT-320 to T-CERT-322
   give product texts.

### 3.10 The new certification checks, format 1.13.0-alpha.3 [U new checks Q2 to Q10, P]

Status: built on `dom/shared-ui-package` by the merge of fork PR 4. The user answered the questions of the task
"Add the new certification checks to SkellyCam" on 2026-12-14 ("Q2-Q10 yes", "Yes to both"). The format is
[skellyspecs ADR-26W6](https://github.com/domisjustanumber/skellyspecs/blob/1e971bf9a5eb1920d55557f20016cc67285690be/certify-reports/decisions/entries/26W6-format-1-13-0-apple-silicon-usb-controller-recording-disk-and-crash-exit-code.md) and
[skellyspecs ADR-9BCA](https://github.com/domisjustanumber/skellyspecs/blob/1e971bf9a5eb1920d55557f20016cc67285690be/certify-reports/decisions/entries/9BCA-fixed-reason-codes-the-common-code-raised-and-record-only-templates.md), at commit `1e971bf9a5eb1920d55557f20016cc67285690be` on `main` of skellyspecs
[U Q1703, [ADR-F915](../decisions/entries/F915-decisions-of-the-user-on-a-cancelled-check-the-skellyspecs-pin-and-t-cert-86.md)]. [U] marks an answer of the user,
[P] marks a choice of this branch that waits for the review of the user
([ADR-7HHJ](../decisions/entries/7HHJ-choices-of-the-new-certification-checks.md), proposed).

1. **The format.** The report has the schema `skellycertify.report/1.13.0-alpha.3` and the field `id`, a version 4
   UUID. The log windows (item 9) use this `id`. This replaces 1.13.0-alpha.1 of 3.9: skellycam now writes the
   failure facts in `facts` (item 7). The pin of 3.9 moves when skellyspecs publishes ADR-9BCA.
2. **The OS key** [U Q3, U new checks OS key]. `host.os.key` and the platform key of 2.5 are
   `camera_checks.current_platform()` (ADR-99EA), for example `ubuntu-24.04-x86_64`. The kernel version stays in
   `host.os.release`. The architecture of the key and of `host.os.arch` is the architecture of the CPU, not of the
   Python process: Python under Rosetta and Python for x64 on Windows on Arm give `arm64`, as in skellytracker
   (`camera_checks.native_machine`). [P] The helper is marked to drop when the copy script of FreeMoCap brings the
   same code (item 12).
3. **The place of a camera on USB** [U Q5]. `usb_connection.usb_place(path)` gives the USB controller and the hub
   depth of a camera. Linux reads sysfs. Windows reads the device tree of the configuration manager. macOS reads the
   IOKit registry: a built-in port of Apple silicon has the IOKit class name of its controller, for example
   `AppleT8103USBXHCI` [U]. A check of a camera that fails gets the facts `controller` and `hub_depth`.
4. **The USB controller items** [U Q5]. The summary has one item of the group `usb-controller` for each controller
   with a camera of the run. The item records the load of the group take of the run. It is `pass` when each camera
   on that controller held its rate together (the take rate is at least 0.99 of the mode rate), `fail` when the
   cameras held their rate alone and not together, and `partial` in each other case, for example when a camera
   cannot hold its rate alone. `capacity` has one entry for each mode, at most 8. [P] The format text of the item
   ("pass when each planned load held") is not the rule of the user; this branch obeys the rule of the user.
5. **The JPEG encode rate** [U Q6]. The rows `system:jpeg-encode-rate:<format>:<w>x<h>@30`, `@60` and `:max` measure
   the CPU JPEG encoder (libjpeg-turbo) in a child process, with the cases of the Quick Sync rate rows. Quick runs
   only the two 1080p `@30` rows (about 3 s). Full runs all rows. The summary has one `codec` item `JPEG encode`
   with the implementation `libjpeg-turbo` and no device, judged from the `@30` and `@60` rows. [P] The item of
   Quick Sync is not written: its device must be a GPU of `host.gpus`, and skellycam writes no `host.gpus`.
6. **The recording disk** [U Q2]. `system:recording-space` (quick and full, `record-only`) records the kind of the
   disk of the recording folder: `nvme`, `ssd`, `hdd`, `usb`, `network` or `unknown`. `system:disk` (full) runs the
   real recorder on test frames, 20 s at the load of the cameras of the run, then 10 s at twice that load, and
   writes `host.recording_disk` with `kind` and `write_mib_s`. Its reasons are `fat-disk`, `disk-stall`,
   `disk-slow` and `write-error` (`fail`), and `no-camera`, `cancelled` and `disk-full` (`not-run`). [P] `disk-full`
   is a new code.
7. **Reason codes and facts** [U Q7, ADR-9BCA]. A reason code is lower case only. An error with no code of skellycam
   has the common code `raised`. The class name goes in the fact `error`, and the error number in `errno` or
   `hresult`. Each check names its facts in `failure_facts` of `specs/certify-checks.yaml`. A check with the
   result `fail`, or with a reason, writes its facts in `facts`, not in `numbers` (`facts.with_facts`).
8. **The reason code of a controller item.** The item has no reason. A failure issue of the item uses the code
   `usb-controller-limit` [P].
9. **The log windows** [U Q8, Q9]. Each check that does not pass writes
   `<data folder>/certify/logs/<report id>/skellycam/<check>.log` with skellylogs: warnings and above, the last 200
   lines, with the private values replaced. The run keeps the windows of the 5 newest reports. This replaces the
   folder `certify_logs/`. [P] The windows hold the log of the run and of the session child, not the log of the
   camera processes. The windows need skellylogs with `LogWindow`; until the pin of `pyproject.toml` moves, the run
   writes no window.
10. **The templates** [U Q10]. `certify-templates.toml` is at format `skellycertify.templates/1.0.0-alpha.2` and has
    an entry for each code of skellycam. The CI job "Certify templates" checks out skellyspecs at a pinned commit
    and runs its checker. [P] The job is marked to drop when the copy script brings the same job.
11. **The time of quick** [P]. The two JPEG encode rows need about 4 s, so the budget of quick is 34 s, not 30 s.
12. **The copy script** [U, 2026-12-14]. SkellyCam copies the shared certify code from FreeMoCap with a copy script.
    This branch builds only the checks of skellycam (items 3 to 6). Items 2 and 10 are marked to drop when the copy
    runs.

## 4. Level `quick`

### 4.1 The rules [U]

The user decided: "Quick must be: No more than 2 minutes total. Not require downloading any files
not included with the installer ... Be enough to verify a recording, a realtime pipeline session,
and a post-hoc session can at least start and run (whichever is relevant to that module)." For
skellycam: each real camera is detected with its modes, opens and passes the rate check at 30 fps at
720p; then all cameras that passed record one take of 3 seconds with the new recorder; certify checks
the files and deletes them; the target is under 30 seconds for four cameras. Draft 2 adds the
settings check and the JPEG check [U]. The pop-up check of a new model (2.5) is this quick run for the
cameras of that model.

The 2 minutes are for all packages together [C 2.7 rule 1]. The user decided the shares: skellycam
30 s, skellytracker 75 s, freemocap 15 s (format 1.6.0 gives the quick run of skellytracker a limit of 65 s
[C 3.6], and the contract does not split the 2 minutes between the packages; reported by the freemocap session and
confirmed by the user,
[ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md)). Thus the quick part of skellycam stops at 30 s:

- A check that cannot start before the end of the 30 s is `not-run` with the common code
  `over-budget` [C 5.3].
- A check that runs at the end of the 30 s is stopped: its child process is killed with its process
  tree, as for a cancel. It is `not-run` with `over-budget`. `over-budget` is never a failure.
- The order puts the most useful checks first [C 2.7]: the run must show that a recording starts,
  that a setting sticks and that the camera's own JPEG frames arrive [U]. The order is: (1) `detect`;
  (2) the one apply of 4.2 (`opens`, `rate`, `modes:granted`); (3) the retries alone of 4.2; (4) the
  settings change of 4.3; (5) the take of 4.5 and its checks; the JPEG checks of 4.4 use the frames of
  steps 2 to 5; (6) the close and phase G; (7) `self:hang-100ms`.
- What is cut first when the time runs out [A] [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md): `self:hang-100ms` starts only when at least 10 s
  of the budget remain. Then the retries: a retry starts only when at least 14 s remain (6 s for the
  retry and 8 s for the settings change, the take, its checks and the close); else it is `not-run`
  with `over-budget`, and the group result of that camera stands. Steps 1, 2, 4, 5 and 6 take about
  `20 + N/4` s (4.7), so they fit for up to 8 cameras.
- On the estimates of 4.7, `self:hang-100ms` does not fit when a camera is checked, so in quick it is
  usually `not-run` with `over-budget`. It always runs in `full` (phase E).

### 4.2 The open and the rate

| Check | Measured, and how | Numbers | Result rule |
|---|---|---|---|
| `detect` | The detection child. Limit 20 s. | `seconds`, `cameras`, `virtual`, `modes_read` | `pass`; `fail` with `timed-out`, `crashed`, `backend-missing` |
| `<label>:detect` (removed by 3.6.2: `details.cameras[].modes` holds the modes) | The modes (cap 7.3). Record only. | `mjpg_sizes`, `has_720p30`, `has_1080p30`, `has_60`, `max_fps`, `largest_w`, `largest_h`, `modes_read` | `record-only` |
| `<label>:detect:mjpg-mode` | A MJPG mode exists at the floor of 30 fps and of 640 wide and 360 high (before 3b). | `mjpg_sizes` | `pass`; `fail` with `no-mjpg-mode` |
| `<label>:opens` | One apply opens each real camera at `<base>`, in `MANUAL` at -7 (certify sets it; the product default is `AUTO` [req 1.5]), MJPG, rate 30. A camera in `MANUAL` has the start-up rate check of cap 10.1 [req 1.3b]. | `seconds_to_first_frame`; the failure facts of 3.5.3 (3.6.2: `seconds_to_ready` and the CPU go to `details.steps`) | `pass` at `ready`; `not-run` with `camera-in-use`; `fail` with the reason of the product failure (section 15) |
| `<label>:rate` | The start-up rate check of the product (cap 10.1): frames 6 to 90, ±3 %. Then the brightness of 3 ring frames. | `measured_fps`, `luma_mean`, `jpeg_kb_mean`; the rate window of 3.5.6 (3.6.2) | `pass`; `fail` with `rate-low` or `rate-high`; `not-run` with `too-dark` (4.6) |
| `<label>:modes:granted:<base>` | The granted format, size and rate equal the request (D-1). | `requested_fourcc`, `granted_fourcc`, `granted_w`, `granted_h`, `granted_fps_num`, `granted_fps_den` | `pass`; `fail` with `mode-not-granted` |
| `group:open` | Did each camera that passes alone also pass in the group? | `cameras`, `passed`, `refused_bandwidth`, `failed_in_group_only` | `pass`; `fail` with `usb-bandwidth` or `rate-under-contention`; `not-run` with `one-camera` |

One apply, then a retry alone [U: question 3 of draft 1, "yes"]:

1. One apply opens all real cameras at `<base>`. The product opens them in parallel: 5.8 s for three
   cameras [M `research/usb_cameras/docs/hardware_run_3a_20261120.md`].
2. A camera that failed in the group with `usb-bandwidth` or `rate-low` gets one retry alone. The
   retry decides its checks. `group:open` records the difference.
3. No retry for `hung`, `camera-in-use`, `device-removed` or `not-found`.

Reason: a bandwidth refusal is a fact of the USB topology. The C922 and the generic camera on one USB
2 root port were refused at 81 % of a microframe on every API; each alone worked
[M `research/usb_cameras/docs/windows_results_20261112.md` §6].

### 4.3 Settings stick [U]

The user accepted this check [U]. The product sets the controls after the first frame and reads them
back (cap 9.1). The steps:

1. At the open of 4.2, the requested exposure is manual -7. The read-back of the product (the config
   stores it, cap 9.1 step 6) gives `exposure_readback_open`. On a route with no time unit
   ([req 1.1]: `exposure` is a step index), certify sets the step 5 in place of -7 and the step 4 in
   place of -8.
2. One live apply changes all cameras together to manual -8 (one step darker; each test camera holds
   30 fps there [M cap 10.5]). The product runs the check of cap 10.2 (about 2.5 s). After 3c, the same
   apply sets gain and focus to manual at the values that the camera reported, so that the image does
   not change.
3. The status read of the control thread 1 s later gives `exposure_later` (cap 11.4).
4. The brightness at -8 against -7 gives `luma_ratio`.

| Check | Pass rule | Result |
|---|---|---|
| `<label>:settings-stick:readback` | The read-back at the open equals -7, and the read-back after the change equals -8. | `pass`; `fail` with `readback-differs`; `not-run` with `no-manual-exposure` for a camera with no manual exposure: it opens with the warning `no_manual_exposure`, and the product ignores the value [ux 4.5 item 3]; never `fail` for a feature that the camera does not have (section 1) |
| `<label>:settings-stick:holds` | The read 1 s later equals -8. | `pass`; `fail` with `setting-reverted`; `not-run` with `no-manual-exposure`; `not-run` with `prior-check-failed` when `readback` did not pass |
| `<label>:settings-stick:image-effect` (full only, Q593) | The image gets darker. With a time-unit exposure route (`exposure_unit` `log2-s`, `100us` or `seconds`), one step halves the exposure time, so `luma_ratio < 0.85` [A, not calibrated]. With a unitless route (`ev`, `native`, `native-data`, 10.2), only the direction counts: `luma_ratio < 0.97` [A, not calibrated] [U: macOS route ruling]. | `pass`; `fail` with `no-image-effect`; `not-run` with `too-dark` or `too-bright` in place of a `fail` when `luma_at_m7` is below 24 or above 230 (4.6) [U Q773, Q819]; `not-run` with `no-frame` when it has no frame at -7 or at -8 [U Q818]; `not-run` with `no-manual-exposure`; `not-run` with `prior-check-failed` |

Numbers of the three checks: `exposure_set`, `exposure_readback_open`, `exposure_readback`,
`exposure_later`, `luma_at_m7`, `luma_at_m8`, `luma_ratio`, `exposure_unit`, `control_path`, and the
exposure and gain context of 3.5.9. 3.6.2 gives the one row of each key. After 3c, gain and focus have their own checks (5.4).

Measured: the C930e read manual exposure -5 at the stream start when -7 was set last, and its gain
fell over three opens; the product sets the controls after the first frame, so the configured values
held [M `research/usb_cameras/docs/hardware_run_3a_20261120.md`]. This check finds such a camera.

The take of 4.5 runs at -8. The product puts back the "before" values at the close of the group [U].

### 4.4 Native JPEG [U, A]

The checks use frames that the run already has. They need no extra time.

| Check | Pass rule | Result |
|---|---|---|
| `<label>:native-jpeg:format` | The mode format is MJPG, and the source gives JPEG frames (`delivered` `jpeg`). | `pass`; `fail` with `no-native-jpeg` |
| `<label>:native-jpeg:not-reencoded` (full only, Q593) | skellycam decoded and encoded no frame in the capture path (`encoded_by_skellycam` 0, D-10). | `pass`; `fail` with `no-native-jpeg` |
| `<label>:native-jpeg:valid` | Each checked frame has SOI and EOI and decodes strictly. | `pass`; `fail` with `jpeg-damaged` |
| `<label>:native-jpeg:size` (full only, Q593) | Each checked frame has the SOF size of the mode. | `pass`; `fail` with `jpeg-size-differs` |
| `<label>:native-jpeg:ring-equals-mkv` (full only, Q593) | Each MKV block of the take equals its ring slot byte for byte. | `pass`; `fail` with `jpeg-damaged`; `not-run` with `prior-check-failed` when the take did not run |
| `<label>:native-jpeg:source-equals-ring` (full only, Q593) | Each hash of D-11 equals the hash of the ring slot of the same `source_frame_number`. | `pass`; `fail` with `jpeg-damaged`; `not-run` with `ring-lapped` when the ring no longer holds the frame |

Numbers: `format` (`MJPG`, `YUY2`, `NV12`), `delivered`, `frames_checked`, `encoded_by_skellycam`,
`decoded_by_skellycam`, `dht_inserted` (count), `dqt_distinct` (count), `dqt_sha256`. 3.6.2 gives the one row of
each key; `decoded_by_skellycam` is read by no check and is not written [U Q627, MEE1 9].

- The frames: 30 frames of the JPEG ring after the rate check, and each block of the take of 4.5.
- A JPEG with no DHT gets the standard table from the capture check (`DHT_INSERTED`, rec 4.1). That is
  still native. `dht_inserted` records it.
- The shared loop hashes the bytes that it gives to the ring and the recorder, after a DHT insertion,
  for the first 30 frames after the first move to `ready` of each open and after each record start
  (`sha256_00` to `sha256_29`, `sha256_frame_00` to `sha256_frame_29`, `sha256_trigger`, [ux 4.6.2]
  D-11). A live change does not re-arm the set [ux 4.6.2]. Thus `source-equals-ring` uses the set of
  the first `ready`: certify reads the set and the 30 ring slots of the same frame numbers right after
  that `ready`, before the live change to -8 of 4.3 and before the ring laps them. The set of the
  record start is compared with the MKV blocks of the same frame numbers, beside `ring-equals-mkv`
  [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).
- After the wait of the open step and before the judge of the open, certify attaches a ring watch to each camera
  whose ring exists and that has none. A camera that is `ready` goes on to the next steps also with no ring watch;
  then `native-jpeg:source-equals-ring` is `not-run` with `ring-lapped` (Q882, T-CERT-151)
  [ADR-2HW5](../decisions/entries/2HW5-choices-of-the-ci-triage-of-the-first-test-run-on-dom-integration.md),
  [ADR-N2VE](../decisions/entries/N2VE-decisions-of-the-user-on-the-ci-triage-and-the-stall-watch-code.md).
- Measured on Windows: MJPG passthrough is byte-equal on the three good test cameras
  [M `research/usb_cameras/docs/hardware_run_3a_20261120.md`, T-CAP-52].

### 4.5 The take and its files

- The take starts through `CameraGroup.start_recording` in the work folder (9.5), runs 3 s and stops
  through `stop_recording`. Limit: 30 s from the start request.

| Check | Pass rule | Fail reason |
|---|---|---|
| `group:take:finished` | The manifest has `state` `"finished"` and no `take_error` (rec 6.6). | `take-not-finished`, `take-error`, `fat-disk`, `disk-stall`, `write-error` |
| `group:take:csv-rows` (merged into `records:rows-complete` by Q598, 3.6.2) | Each CSV reads with `sidecar.read_strict`, and each has the frame count of the take as its row count (rec 7.6). | `rows-differ` |
| `group:take:no-missing` (merged into `records:rows-complete` by Q598) | No live camera has a `missing` row, and the warnings hold no `camera_dead` and no `camera_file_short`. | `missing-rows` |
| `group:take:frame-count` (merged into `group:take:rate` by Q598) | The frame count is at least 80 % of 3 s times the mode rate [A, not calibrated]. | `too-few-frames` |
| `group:take:rate` | The frame rate of the take summary is within 1 % of the mode rate (2 % for a take under 10 s, 3.6.6 item 6). This rate is the frames divided by the elapsed time [U, Q609]; with fewer frames than 80 % of 3 s times the mode rate it fails with `too-few-frames` (Q598). The mean of 1/interval is not used: the 16 ms arrival grid biases it high [M `research/usb_cameras/docs/hardware_run_3a_20261120.md`, T-CAP-60]. | `group-rate-off` |
| `<label>:records:rows-complete` | Each frame of the take has a present row in the CSV of this camera: the CSV reads with `sidecar.read_strict`, it has the frame count of the take as its row count, and no row is `missing` (Q598). | `rows-differ`, `missing-rows` |
| `<label>:records:blocks-decode` | Each block of its MKV decodes (at 1/8 size, in memory). | `frame-not-decodable` |
| `<label>:records:gaps-explained` (full only, Q593) | The sum of its gaps of `source_frame_number` is not more than the change of its `replaced_count` (cap 5.2) from before the record start to after the stop: each gap needs a replaced frame. The window holds each row of the take and some frames more [A] [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md). | `gaps-unexplained` |

- A normal take of three cameras had equal rows, and each frame decoded [M run 11-20].
- A gap in the last three rows is recorded in `end_gaps` and does not fail `gaps-explained` [A]. In 6
  of 7 takes of the run of 2026-11-20, one source frame was skipped two rows before the end, and the
  cause is under study [M run 11-20]. When the cause is fixed, this exception goes.
- Numbers of the `records` checks: `rows`, `missing`, `gaps`, `replaced`, `end_gaps`,
  `decode_failures`, `sample_minus_arrival_p50_ms`, `sample_minus_arrival_p95_ms`,
  `sample_time_kept`, `grid_16ms_share`, `long_intervals`, and the timing and the first gap of 3.5.6
  and 3.5.7. The timestamp numbers are facts: no check judges them here.
- Numbers of the `group:take` checks: `cameras`, `frame_count`, `take_seconds` (the length of the
  take; `seconds` is the time of the check, 3.5.1), `rate`, `file_system`, `spread_p50_ms`,
  `spread_p95_ms`, and the warnings and the CPU of 3.5.7 and 3.5.8. The spread is not judged [U]: the lockstep gate of today gives a
  median of about 36 ms [M `research/usb_cameras/docs/hardware_run_3a_20261120.md`] to 40 to 50 ms
  [M run 11-20].
- When the take does not start, each take check is `not-run` with `prior-check-failed`.
- After the checks, certify deletes the take folder (9.5). No file of the take is in the report.

### 4.6 Light: "too dark to judge" [A]

At manual exposure the frame rate depends on the exposure time, not on the light: at -7 (7.8 ms)
each good test camera gave 29.9 to 30.1 fps [M cap 10.5]. Thus each rate check of certify runs at a
manual exposure. Light still matters in four cases: a camera whose firmware lengthens the exposure in
low light also in manual mode [NV], SkellyCam Auto (5.3), the settings check (4.3) and the focus check
(5.4).

- `luma_mean` is the mean grey value (0 to 255) of 3 frames of the JPEG ring, decoded at 1/8 size in
  memory. No frame is kept.
- `DARK_LUMA = 24` [A, not calibrated]. A light-dependent check that fails while the mean is below it
  is `not-run` with `too-dark` [U: one test, one row]. The same check with a brighter frame is
  `fail`. A check that passes in the dark stays `pass` [U Q773].
- `BRIGHT_LUMA = 230` [A, not calibrated] follows the same rule: a check that fails while the mean is above it is
  `not-run` with `too-bright`, and a check that passes stays `pass` [U Q819].
- A check with no frame, or no ratio, to judge is `not-run` with `no-frame`, never `too-dark` [U Q818, 20.7].
  `no-frame` is only for a missing frame or ratio: a frame with the mean 0 at -7 that does not change is `too-dark`
  [A, [ADR-ZRA6](../decisions/entries/ZRA6-choices-of-the-certify-test-lane.md) item 3].
- A check that judges no image and fails with no measured brightness keeps its `fail` (for example `rate-low`):
  `too-dark` needs a mean below `DARK_LUMA` [A, ZRA6 item 2].
- The dark rule is two pure functions of `skellycam/core/certify/catalog.py`: `in_the_dark` and `image_effect`.
  `image_effect` judges `luma_ratio` rounded to 3 places, the value that the report shows [A, ZRA6 item 5].
- A covered lens gives the same result as a dark room. The report does not need to tell them apart.
- The plan asks after the run: "Was the room lit as it is when you record?" (9.1).
- Each report records `luma_mean` for each camera, and `DARK_LUMA` is marked as not calibrated in the report
  (20.7, Q774).

### 4.7 Time of `quick` [A]

Windows, Media Foundation, from the 3a hardware run:

| Step | Seconds |
|---|---|
| Session child start and imports | 2 [NV] |
| Detection (0.83 s for 8 devices [M]) | 1 |
| One apply of all cameras (5.8 s for 3 [M]) | 6 + 0.25 per camera [NV] |
| Settings check (one live change, cap 10.2) | 3 |
| Take: start, 3 s, stop, `finish` | 5 |
| File checks, JPEG checks, deletion | 1.5 |
| Close of the group (0.27 to 1.18 s per camera, in parallel [M]) | 1.5 |
| Phase G: the state of each camera from its last close | 0 |
| `self:hang-100ms` [U] | 10 |
| Each retry alone (4.2) | 6 |

The product reads the "before" values at the first open and restores them at each close [U]. Thus
phase A needs no separate open, and phase G of quick needs no open. Sum with no retry and with no hang
self-check: `20 + N/4` s, so about 21 s for one camera and 22 s for eight cameras. The hang
self-check adds 10 s, and runs only when the budget of 30 s allows it (4.1). `certify_plan("quick")`
gives `seconds_estimate` = min(30, ⌈20 + N/4⌉ + 10) when the run checks at least one camera model,
else 0 [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md). Each retry alone adds 6 s, within the budget; the plan cannot know the retries, so it
does not count them. The pop-up check of one new model (2.5) takes at most 30 s.

## 5. Level `full`: safe checks of each camera (phases C and D)

### 5.1 Selection rule [A]

A full run cannot test each mode of each camera. The C930e declares 17 MJPG sizes
[M `research/usb_cameras/docs/hardware_run_3a_20261120.md`]. For each camera whose `opens` and `rate`
passed, the run selects:

1. `<base>` (from quick; no new open).
2. Phase C: `identity`, `modes`, `controls`; `1920x1080@30`, when the camera declares it; the largest
   MJPG size at the floor, when it is larger than 1920x1080, once, at 30. After step 3b: one
   uncompressed mode (YUY2, else NV12) at 30 at the largest size that has it. Before 3b: `not-run`
   with `not-built`.
3. Phase D: the exposure sweep at `<base>`; SkellyCam Auto; the control sets; `readback-each-open`;
   the timestamps come later from `group:take-30` of phase E.
4. Phase F: the in-use check; each size that declares 60, at most two (1280x720 first, then the
   largest other size), with the sweep and the Auto search at the first one; five open and close
   cycles.

One camera of each model [A, question 4]: the camera blocks of phases C, D and F run for the first
camera of each model (USB id and backend) only. Each other camera of that model has its quick checks,
takes part in the group checks, and gets `not-run` with `same-model` for the camera block checks. In the report
shape of 3.6 the block is not planned for such a camera, and it gives no row [U Q627, MEE1 4]. This
follows the rule that a model is checked one time on a system [U] (2.5), and it keeps a full run with
two cameras of one model near the time of one camera.

29.97 fps counts as 30 [U]: "for the purposes of '30fps and above are the only modes I want to know
about' - yes 29.97 counts". Nothing below that class is listed or tested. A mode that the camera
does not declare gives `not-run` with `no-mode`, never `fail` [A]. Rates above
60 are recorded in `<label>:detect` (`max_fps`) and not opened: skellycam offers 30 and 60.

### 5.2 Rate checks of other 30 fps modes, and the exposure sweep

| Check | How | Numbers | Result |
|---|---|---|---|
| `<label>:rate:1920x1080@30` | An apply of this camera alone at the mode, manual -7. The product start-up check. | `mode_fps`, `measured_fps`, `luma_mean`, `jpeg_kb_mean`, `seconds_to_ready` | `pass`; `fail` with `rate-low`, `rate-high`, `usb-bandwidth`, `not-ready`; `not-run` with `too-dark` or `no-mode` |
| `<label>:modes:granted:1920x1080@30` | The granted mode equals the request (D-1). | as 4.2 | `pass`; `fail` with `mode-not-granted`; `not-run` with `no-mode` |
| `<label>:rate:<largest>`, `<label>:modes:granted:<largest>` | The same at the largest size. | the same | the same |
| `<label>:exposure:<base>` | Live changes through apply, manual, from -11 to -5. Each step is the check of cap 10.2. Stop after two steps in a row that end `too_slow`. | `fps_at_m11` ... `fps_at_m5`, `state_at_m11` ..., `luma_at_m11` ..., `cliff` (the longest exposure up to -5 that ends `ready`) | `record-only` |
| `<label>:exposure:<base>:readback` | Each set value of the sweep reads back. | `readback_failures` | `pass`; `fail` with `exposure-not-applied`; `not-run` with `no-manual-exposure` |
| `<label>:settings-stick:each-open` | At each open of the run, the configured exposure reads back (`full` only). | `opens`, `readback_failures` | `pass`; `fail` with `setting-lost-on-reopen` |

- The sweep answers "where is the 30 fps cliff?" Logitech: 30 fps to -5, 16 fps at -4; Kiyo Pro:
  28.7 fps at -6, 23.1 at -5 [M cap 10.5].
- The sweep ends at -5 because of the `MANUAL` clamp of the product: a `MANUAL` value above -5
  becomes -5 on a route with a time unit [req 1.1]. Thus -4 and -3 would test -5 again, and the sweep
  cannot see a cliff above -5 [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
- The sweep needs `measured_fps` after `too_slow`. The 3a run found that it keeps the old passing
  value [M `research/usb_cameras/docs/hardware_run_3a_20261120.md`]. That fault must be fixed first
  (section 13).

### 5.3 SkellyCam Auto [U, A 1.3]

The exposure rule of the product, which the certify checks must match [U]:

- The exposure modes are Manual and Auto.
- "Auto" always means that SkellyCam finds a manual value by a one-shot search.
- A camera in Auto searches at every open, and when the person changes the frame rate.
- The camera's own auto exposure is never a mode. No certify check turns it on as a mode.
- The text for a slow camera is "Camera is slow. Try adding more light".
- Nothing below 30 fps is offered, and no size below the size floor of 640 wide and 360 high (Q887 to Q889).

The camera requests spec owns the search [req 1.3, 1.3a, 1.3b]: the names `exposure` and
`exposure_found_at_fps` in the config, the status object `exposure_search` with `state`
(`running`, `done`, `failed`), `chosen`, `add_light` and the integer `count`, the limit of 20 s, and
the 60 fps fall back with the warning `rate_fallback` [req 2.4]. Certify starts a search through the
product with no HTTP: an apply of `CameraGroupManager` that opens the camera in `AUTO`, or
`await CameraGroupManager.search_exposure(camera_ids=[...])` for a camera that streams [req 1.5].

Rule 10 of [ADR-YR30](../decisions/entries/YR30-decisions-of-the-user-after-the-design-review-of-the-phase-7-spec-q1293-to-q1304.md)
replaces the fall back: a camera that cannot hold 60 fps fails, and the other cameras run at 60 fps. Its own lane
([ADR-JHK0](../decisions/entries/JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 7, which replaces the place of the lane in YR30 rule 11) changes [req 2.4], this section, the 60 fps checks and T-CERT-58
together. No turn-on rule of 11.3
depends on the fall back: the gate is at `<base>` only.

`exposure_search.count` is the number of searches of the camera since the group started; the main
process keeps it for each camera ID, also across a reopen for a size or rate change (inside the same
camera process) and across "apply again" (a new camera process) [req 1.5]. Certify never calls the pause
route (it is removed [U]).

Certify waits until the state of the camera is neither `adjusting` nor `checking`, at most 25 s from
the apply response at 30 fps and at 60 fps, and 45 s more after a fall back starts (30 s and 50 s for a camera
with a gain control, [req 1.3d], step 3c) (when the live
state first holds the `rate_fallback` item) [req 1.3b, 2.4]. It reads `exposure` from the config and
`exposure_search.state`, `chosen`, `add_light` and `count` from the status.

| Check | Phase | Pass rule | Result |
|---|---|---|---|
| `<label>:auto-exposure:searched:<base>` | D | An apply that opens the camera at `<base>` in `AUTO`: `exposure_search.count` is 1 more than before the open (1 for the first open of the camera in the group), and `exposure_search.state` is `done`. | `pass`; `fail` with `auto-not-searched` (the count did not rise) or `auto-search-failed` (`state` `failed`); `fail` with `timed-out` when the state did not leave `adjusting` or `checking` in 25 s from the apply response (30 s for a camera with a gain control: the gain walk of [req 1.3d] adds up to 5 s; step 3c, [ADR-8KWZ](../decisions/entries/8KWZ-choices-of-the-step-3c-focus-and-gain-spec.md), proposed); `not-run` with `no-manual-exposure` |
| `<label>:auto-exposure:holds-rate:<base>` | D | After the search, the camera is `ready` (the check of cap 10.2 at the chosen value). | `pass`; `fail` with `rate-low` (`too_slow`); `not-run` with `too-dark` when `too_slow` and `add_light` is true; `not-run` with `prior-check-failed` |
| `<label>:auto-exposure:searched:<w>x<h>@60` (removed by Q617, 3.6.11) | F | After `<label>:rate:<w>x<h>@60` passed: an apply in `AUTO` at `<base>`, then an apply that changes only the frame rate to 60 at the first 60 mode. The rate change started one new search (`count` rose by one). | as the base check; `not-run` with `prior-check-failed` when the group fell back from 60 (8.2); `not-run` with `no-mode` |
| `<label>:auto-exposure:holds-rate:<w>x<h>@60` (removed by Q617, 3.6.11) | F | The camera is `ready` at 60 fps after the search. | `pass`; `fail` with `rate-low`; `not-run` with `too-dark`; `not-run` with `prior-check-failed` when the group fell back from 60 |

When the group fell back from 60 fps, for any cause (the start-up check of a camera in `MANUAL`, or a
search at 60 that kept no value [req 2.4]), both Auto checks at 60 are `not-run` with
`prior-check-failed`, and `numbers.fell_back` is true [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).

Numbers: `exposure` (the chosen value), `exposure_found_at_fps`, `add_light`, `count_before`,
`count_after`, `search_state`, `seconds_to_ready`, `luma_mean`, `measured_fps`, `fell_back`.

No product source sets the camera's own auto exposure [ux 4.5 item 1], except the restore at the
close [ux 4.7]. A camera with no manual exposure (on macOS, no working route) has no Manual and no
Auto in native capture; it opens with the warning `no_manual_exposure` [ux 4.5 item 3], and its Auto
checks are `not-run` with `no-manual-exposure`, never `fail`. Only the probe A9 of 10.7 runs the camera's own auto, as a probe and never
as a mode.

### 5.4 Controls

| Check | How | Numbers | Result |
|---|---|---|---|
| `<label>:controls` | Phase C. The diagnostics D-4 and the status (cap 8.4, 11.4): which controls exist, their ranges, the route and the scale. Record only. | as 10.2 | `record-only` |
| `<label>:controls:exposure-scale` | Phase C. The rule is in 10.2. | as 10.2 | as 10.2 |
| `<label>:control:gain` | After 3c: set the minimum and the default, manual; read back. | `set_ok`, `readback`, `rate_ok` | `pass`; `fail` with `readback-differs` or `control-failed`; `not-run` with `control-absent` or `not-built` |
| `<label>:control:focus` | After 3c: manual focus at two values; read back. | `set_ok`, `readback` | `pass`; `fail` with `readback-differs`; `not-run` with `control-absent` or `not-built` |
| `<label>:control:focus:sharpness` (dropped by Q624d, 3.6.12) | After 3c: the sharpness (variance of a Laplacian of the 1/8 frame) at the two values. | `sharpness_a`, `sharpness_b`, `luma_mean` | `record-only` |
| `<label>:control:autofocus` (back by Q1422, built) | Phase F, last: 5.4.1. | 5.4.1 | 5.4.1 |
| `<label>:control:white-balance`, `<label>:control:power-line` (facts of `details.cameras` by Q624c) | After 3c: read only (cap 11.5). | `value`, `auto` | `record-only`; `not-run` with `control-absent` |

The native control tests are written after the release 2.0.0 pre, not before. The level `full` gets them [U Q1220, [ADR-Y49B](../decisions/entries/Y49B-decisions-of-the-user-unseen-camera-processes-on-linux-and-macos-q1220.md) rule 4].
The auto focus step of 5.4.1 is the one exception: it comes before the push for the end-to-end test of the user
[U Q1421, [ADR-4E3A](../decisions/entries/4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md) rule 4].

#### 5.4.1 The auto focus step [U Q1419, Q1421 to Q1423, Q1468 to Q1471; P]

Status: built. The step ran one time on real cameras, on Windows, on 2026-12-10. The C922 and the Kiyo Pro got the
write. The C930e got no write: `sharpness_auto` was 70, below the floor of 100. It gets another run [U Q1504,
[ADR-M778](../decisions/entries/M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md)]. The user decided the purpose and the result rule
([ADR-GXE9](../decisions/entries/GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md)
rule 7; [ADR-4E3A](../decisions/entries/4E3A-decisions-of-the-user-of-2026-12-09-q1404-to-q1461.md) rules 4 and
5). On 2026-12-09 the user also decided the place, the restore at once, the stop rule, the notice, the stop of the
run in the step and the gate (Q1468 to Q1471,
[ADR-YTK3](../decisions/entries/YTK3-decisions-of-the-user-on-the-certify-auto-focus-check-q1468-to-q1471.md)).
The time-out in a window, the limit of 23 s and the result of an open that failed or timed out are also decided (Q1477
to Q1479). The user accepted each other rule of this section on 2026-12-10 (Q1503, ADR-M778): the mark [C8GP n] is
item n of [ADR-C8GP](../decisions/entries/C8GP-choices-of-the-certify-auto-focus-check-spec.md). The tests are T-CERT-265 to T-CERT-294 and T-CERT-397 to T-CERT-402 (section 17).
The code of the step is in `skellycam/core/certify/focus.py`: `focus_step` and the functions that it calls, and
`focus_close` (the notice rule that `close_step` of `session.py` calls). Each takes the `Session` as its first
argument ([ADR-B2R0](../decisions/entries/B2R0-choices-of-the-move-of-the-certify-auto-focus-step-and-no-one-stop-mechanism.md)).
`session.py` imports `focus` inside the function, because `focus.py` imports from `session.py`: as the first
statement of `Session.run`, so that a broken `focus.py` fails before a camera opens, and in `close_step` before the
call of `focus_close` ([ADR-B2R0](../decisions/entries/B2R0-choices-of-the-move-of-the-certify-auto-focus-step-and-no-one-stop-mechanism.md)
item 3).

**The question [U Q1419].** Does the image of a camera model blur when auto focus goes off at the focus value that
the camera reports? When it blurs, the value that the camera reads with auto focus on is not the lens position. A
later calibration process then cannot use that read as a focus value. The step flags such a model. Measured on
Windows (M-CAP-7, [`windows-capture.md`](windows-capture.md) 11.5.7): the C930e and the C922 keep their
sharpness; the Kiyo Pro does not (sharpness 1612 before, 524 after, with the read value 65 written back).

**Two checks, one procedure [C8GP 1].** The procedure writes auto focus off one time. Two tests use that write
(3.3: one test, one row):

| Check | Test | Result |
|---|---|---|
| `<label>:auto-off:af` | The product turns auto focus off at the value that the camera read. | `pass` when the status after the write gives focus `auto: false` at `focus_value`. `fail` with `auto-not-off` when it gives `auto: true`, with `readback-differs` when it gives `auto: false` at another value. A product failure code of the camera under test in steps 1 and 2 gives `fail` with that code (B1, 3.6.1). `not-run` with the reasons of the table "Which camera gets a write", and after step 1 with `no-frame`, `too-dark`, `too-bright`, `too-little-detail` or `no-focus-value`. A stop of the run before the write gives the row of that stop (below). |
| `<label>:control:autofocus` | The sharpness with auto focus on, and with auto focus off at the value that the camera read. | `pass` when the step measured `sharpness_auto` and `sharpness_off` [U Q1422]. A blur is a fact of the model in `focus_read_true`. It is never a `fail`, and it does not make the `full` run fail [U Q1422]. A product failure code of the camera under test in steps 3 to 6 gives `fail` with that code (B1). `not-run` with `prior-check-failed` when `auto-off:af` is not `pass`, with `no-frame` when step 4 got no 30 frames, and with the reasons of `auto-off:af`. A stop of the run in the step gives the row of that stop (below). |

Neither check is in a group of 3.4 or in a gate of 11.3. Thus neither changes the summary item or the gate of a
model with its own result (3.4: a check of a `full` camera block is its own row) [C8GP 2].

**A hang in the step [U Q1470; C8GP 20].** A blur never blocks a model [U Q1470]. A hang at a focus write fails
`<model>:gate:no-hang` [U Q1470]. These rules come from other decisions:

- A failed check of the step (`auto-not-off`, `readback-differs`) does not block: 11.3 keeps "a failed gain or
  focus does not block" [U]. This rule covers these two checks [C8GP 20].
- A product failure code of the camera under test follows B1 (3.6.1). A crash or a stall fails
  `<model>:gate:no-hang` by B1 and `HANG_REASONS` (`catalog.py`) [U Q627, MEE1 2], not by Q1470. A removal
  (`device-removed`) does not fail it [U Q627, MEE1 2].
- The give-up of the product (`open-failed`, 30 s) and the `timed-out` of certify (35 s) are not in
  `HANG_REASONS`. Each one is only a failed focus check, with a notice (the end table below gives the case with no
  notice). It does not fail `<model>:gate:no-hang` [U Q1479; C8GP 20]. The camera stays usable, and the row tells what occurred.

**Level, phase and place [U Q1471; C8GP 3].**

- Level `full` only. One camera of each model (5.1): a second unit of a model gets no row.
- The step is the last step of the last product session that holds the camera. Thus it comes after each other
  check of phase F that writes to that camera through a product session. It adds no open: it uses the cameras that
  the session has open, after the take of 4.5 and its checks, and before the close step. Each open is a stream
  start, and stream starts are the known cause of a Kiyo Pro wedge (8.1). In the run of today the session child
  holds the one product session of the run, so the step runs there, after the rows of the take and of the clock.
- `live-at-close` keeps its window: from the end of the take checks of the camera to the end of the close (3.6.2).
  The step runs inside that window. A camera that leaves during the step of another camera gets its B1 row on its
  own `live-at-close`, as after the take rows (Q646), never on one of its focus checks; its focus checks are then
  `not-run` with `prior-failure` or `prior-check-failed`; the stop rule does not count it. The progress message
  of `live-at-close` comes after the step. A camera that leaves in its own step gets its B1 row on its focus check,
  and its `live-at-close` is `not-run` `prior-failure` (wedged) or `prior-check-failed`, with no progress message
  [6NQA 3].
- One camera at a time. The other cameras of the group keep their stream and get no call. The order is the order
  of the run, with each Kiyo Pro last: the USB id `1532:0e05`, or with no USB ids the words `Kiyo Pro` in its name
  (as 10.8).
- The exposure stays as the take had it (manual -8, 4.3; the own auto exposure of a camera with no manual
  exposure). A live focus change starts no rate check (cap 11.5.4), so the state stays `ready` or `too_slow`.
- **The plan** (C 5.8 rule 1). On a backend whose capture source takes no focus write, the plan has neither check,
  and the run writes no row of them: today Linux and macOS, where the session uses the OpenCV source
  (`takes_focus_gain` false, cap 11.5.1; `_native_capture` of `session_host.py`). Windows always uses Media Foundation in a
  run (2.1). The checks come on Linux and macOS with a native source that takes the focus write [C8GP 4].

**Which camera gets a write [U Q1423; C8GP 5].** Before step 1, the step reads the status of the camera (cap 8.4)
and the first "before" values of the run (8.3, `focus_before_auto`). The reads make no camera call. The first row
that applies gives the result of both checks:

| The camera | Write | Both checks |
|---|---|---|
| Wedged earlier in the run (2.3) | none | `not-run` `prior-failure` |
| Left the run (B1), or its state is not `ready` or `too_slow` | none | `not-run` `prior-check-failed` |
| The step stopped at an earlier camera (the stop rule below) | none | `not-run` `focus-step-stopped` |
| `controls.focus.present` is false | none | `not-run` `control-absent` |
| `auto_supported` is false, or the range has `min` equal to `max`, also on a source that does not set focus. A range with `min` and `max` `null` is not known, so it does not match this row (3.8 item 5 [P]) | none | `not-run` `no-auto-focus` |
| `controls.focus.settable` is false: a source with `takes_focus_gain` false that the plan did not know (a source factory) | none | `not-run` `focus-not-settable` |
| `auto_supported` is not true (false, or `null` with no range), or the range has `min` equal to `max`. The request `focus: "auto"` of the product makes no call then (cap 11.5.4), so step 5 could not restore | none | `not-run` `no-auto-focus` |
| Focus reads `auto: false` now, or `focus_before_auto` of the run is false | none | `not-run` `auto-off-as-found` [U Q1423] |
| `focus_before_auto` of the run is `null`: the run has no known "before" state of focus, and the close restore skips a control with no "before" state (`restore` in `capture/source.py`) | none | `not-run` `focus-before-unknown` [C8GP 5] |
| Focus reads `auto: true`, and `focus_before_auto` is true | after step 1 | the steps below |

A `too_slow` camera gets the step: it still gives frames, and the product takes a live focus change in that state
(cap 11.5.4). In the run of today no camera is `too_slow` at the step: `take_step` takes a camera that is not `ready`
out of the group, and the step starts no rate check. A camera that is not in the group has no status, and it gets
`not-run` `prior-check-failed` (the second row of the table) [6NQA 4]. For the first two rows the step writes no
row, and it writes no more rows after a camera leaves in its own step: the checks with no result stand in the
`not-reached` row of the camera (3.6.1) [6NQA 6]. The step never switches auto focus on for a camera that it found with auto focus off [U Q1423]. A
failed check of another kind on the camera (for example a settings check or a take check) does not stop the step:
it does not touch focus [C8GP 6].

**The steps [C8GP 7].** "The next frames" are the frames that the ring of the camera gets after the start of the
wait (4.4). Each wait has its own limit.

1. **Measure A, auto focus on.** The next 30 frames that decode, from at most 90 frames, in at most 5 s.
   `sharpness_auto` is the mean, over the 30 frames, of the variance of a Laplacian of the gray frame at 1/8 size
   (`cv2.IMREAD_REDUCED_GRAYSCALE_8`, then `cv2.Laplacian` with `cv2.CV_64F`): the measure of T-CAP-77. `luma_mean`
   is the mean grey value of the same frames (4.6). With fewer than 30 frames, both checks are `not-run`
   `no-frame`. Then the scene rules below apply. After a `not-run` of this step, the step makes no write.
2. **The write.** Certify waits 2.2 s after the end of step 1, then reads the status: the control thread reads the
   controls each second (cap 11.4), and auto focus can move the lens
   ([ADR-01TC](../decisions/entries/01TC-t-cap-78-goes-back-to-auto-focus-for-a-camera-opened-with-auto-focus-on.md)).
   The status has no time of its read, so this read can still be older when the control thread is busy [NV]. `v`
   is `controls.focus.value` of that read. When `v` is `null`, both checks are `not-run` `no-focus-value`, with no
   write. Else `focus_value` is `v` on the step grid of the range (the nearest value, `grid_value` of the product):
   the product sets that value and gives `control_value_clamped` when it differs from `v` (cap 11.5.4).
   Steps 1 and 2 up to here make no camera call, and they run before any `begin` of the step. Each `not-run` row
   before the write (the table "Which camera gets a write", the scene, `no-frame`, `no-focus-value`) goes to the
   caller as a `done` row with no `begin`, as `settings_step` of `session.py` does for `no-manual-exposure`. A B1
   code that the scan finds after step 1 goes on `auto-off:af`, the first check of the camera with no result
   (`scan` of `session.py`).
   Then the session calls `begin("<label>:auto-off:af")` [C8GP 19]. A refused `begin` raises `Stopped`: no write.
   The answer `True` opens the window of the camera at the caller (below). Directly after that answer, the session
   makes the write: one live change through the product, as a move of the focus slider of the UI:
   `create_or_update_camera_group` with `focus: v` for this camera. The product makes one bounded call (cap 6.6,
   5 s) with `ControlSetting(auto=False, value=focus_value)`, then updates the status. Certify then runs the scan of
   2.3 and B1 for the camera, and reads the status. `auto-off:af` takes its result from that read, or the B1 row
   from the scan. When the apply did not end in 35 s, or the scan finds the camera wedged or in `left`, certify makes
   no further call to this camera: no step 5, and `control:autofocus` is `not-run` `prior-failure` or
   `prior-check-failed`. When `auto-off:af` is `fail` for another reason (`auto-not-off`, `readback-differs`),
   `control:autofocus` is `not-run` `prior-check-failed`, and the step goes to step 5. When it is `pass`, the
   session calls `begin("<label>:control:autofocus")` at once. When the caller refuses it, the step catches
   `Stopped` and goes to step 5.
3. **Settle.** The next 30 frames (about 1 s at 30 fps), in at most 5 s. The lens moves to `focus_value`.
4. **Measure B, auto focus off.** As step 1: `sharpness_off`. With fewer than 30 frames, `control:autofocus` is
   `not-run` `no-frame`. The step goes on to step 5 in each case. Steps 3 and 4 ask the caller nothing: a stop
   cause in them waits for the end of step 4 (at most 10 s).
5. **The restore at once.** Step 5 runs after each write whose apply ended in 35 s and whose camera the scans since
   the write found neither wedged nor in `left`, also when the status after the write gives `auto: true`: that status
   can be older than the write. An unexpected error in step 3 or 4 also gets step 5; the error goes on after it
   [6NQA 7]. Before that step 5, one more scan must find the camera live; when that scan raises, no step 5 comes, and
   the close restore and the notice apply. An error in that step 5 is raised with the first error in its chain, and
   the label stays in `windows` [6NQA 9]. When the kill flag of the manager is set (`manager.global_kill_flag`: the caller
   died, `_watch_caller` of `session_host.py`), the session makes no step 5, because `_watch_caller` closes the group, and
   the close restores. Else one live change with `focus: "auto"`: the button "Auto" of the UI, which makes the call
   of the restore in one bounded call (cap 11.5.4;
   [ADR-GXE9](../decisions/entries/GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md)
   rule 8). The product makes no call when its own read gives `auto: true`. Certify then waits 1.1 s for one
   periodic control read, as `settings_step` does (`session.py`), runs the scan for the camera and reads the status.
   The wait is needed: a set that raised a failure that is not a hang after the camera took the value publishes
   nothing, so the status can keep the value from before. The session sends the fact `("focus", (label, "on"))` only when the scan finds the
   camera neither wedged nor in `left` and the status gives focus `auto: true`. The reason: after a give-up of the
   product (`_give_up` of `camera_group.py`) the status keeps the last published `controls`, from before the write,
   and the product makes no call for a `failed` camera. When the session sent `"on"` after a refused `begin`, it
   raises `Stopped` again, and the `finally` of `run_session` runs the close of the group (`close_step`). When it
   sent `"on"` with no refused `begin`, the step goes to step 6. When it sent no `"on"`, certify makes no other focus
   call to this camera, only the rule of `close_step` can send `"on"` (the notice, below), and the stop rule
   applies.
6. **Measure C, auto focus on again.** The next 60 frames are skipped (about 2 s: the camera finds its focus
   again), in at most 5 s. Then as step 1: `sharpness_auto_again`. It shows whether the camera focuses again after
   the restore ([NV] in [`windows-capture.md`](windows-capture.md) 11.5.7), and whether the scene changed.

After each step, the scan of 2.3 and B1 runs for each camera of the group, with the running check of the camera
under test (`auto-off:af` in steps 1 and 2, `control:autofocus` in steps 3 to 6) and `live-at-close` for each
other camera.

**The waits [C8GP 8].** The control thread of a camera makes its calls one at a time: a control read can take up
to 5 s before the set, and the set up to 5 s (cap 6.6, 11.4). The product waits at most 30 s for the answer of the
camera process to an apply (`PARENT_WAIT_LIMIT_S`). Then it gives up: the camera is `failed` with `open-failed`
and closes, and its close restores when no control call is stuck (cap 11.5.4). Thus:

- Certify waits for the apply call itself, at most 35 s, with `asyncio.wait` on the task of the apply (not
  `asyncio.wait_for`, which cancels it). It does not cancel the apply: after 35 s the task can still run, and the
  close of the group can run while it runs. [NV] how the product orders its close and an apply that still runs;
  T-CERT-275 (b) covers it with the fake. A give-up of the product is a product failure code of the camera under
  test: B1, no further call, and the stop rule.
- When the apply call does not end in 35 s (a fault of the product), the running check is `fail` `timed-out`,
  certify makes no further call to this camera, the close of the session restores it when no control call is
  stuck, and the stop rule applies.
- No limit of the step cuts step 5. The step has five frame waits of at most 5 s (step 1, step 3, step 4, the skip
  of step 6 and the measure of step 6), the waits of 2.2 s and 1.1 s and two applies of at most 35 s. The sum is
  98.3 s for one camera. The status reads make no camera call. With a margin of 21.7 s, the time limit of the session child
  grows by 120 s for each camera that gets a write (9.3, "The caller" item 7) [A, not calibrated; 6NQA 1]. A stop of the run in the step follows
  Q1469 (below).

**The flag [U Q1422; C8GP 9].** `focus_read_true` is true when `sharpness_off` is at least `sharpness_ratio_min`
times `sharpness_auto`, else false. It is `null` when `sharpness_auto_again` is `null` or below
`sharpness_ratio_min` times `sharpness_auto`: auto focus did not find the lens position again, or the scene moved,
so the step cannot tell a blur from a change. `sharpness_ratio_min` is 0.8: the note rule of T-CAP-77 [A, not
calibrated]. The flag is only on a `pass` row of `control:autofocus`.

**The scene [C8GP 10].** The step asks the person for no setup (C 5.6 item 4). It uses the scene and the light of
the rest of the run. Step 1 judges the scene before the write:

| After step 1 | Both checks |
|---|---|
| `luma_mean` below `dark_luma` (24, 4.6) | `not-run` `too-dark` |
| `luma_mean` above `bright_luma` (230, 4.6) | `not-run` `too-bright` |
| `sharpness_auto` below `sharpness_floor` (100) [U Q1504; not calibrated] | `not-run` `too-little-detail` |

When only `sharpness_off` is low, that is the blur: the row is `pass` with `focus_read_true` false. One run gives a
fact of one camera, one system and one scene.

**Numbers [C8GP 11].**

| Check | Numbers |
|---|---|
| `<label>:auto-off:af` | `focus_value`; fail: `readback_auto`, `readback_value` |
| `<label>:control:autofocus` | `focus_read_true`, `sharpness_auto`, `sharpness_off`, `sharpness_auto_again` (`null` when step 6 did not run), `luma_mean`; a `not-run` of step 1: only the numbers that step 1 measured |

Each sharpness has 4 significant digits (C 5.8 rule 6). `details.limits` of `full` holds `sharpness_floor` and
`sharpness_ratio_min` (3.6.3). `focus_read_true` is a value that the other numbers give. C 5.8 rule 6 says that
such a value is not in `numbers` beside its inputs. The user asked for the flag and both numbers in the report [U
Q1422], so the row keeps them.

**Safety [C8GP 12].**

- The write is one control write of the value that the camera reported, on the grid of its range (cap 11.5.4).
  The focus slider of the UI and the restore of the product make the same call. No case is known where such a
  write damaged a camera. On the Windows machine of the owner, T-CAP-77 made this write 4 times on the Kiyo Pro,
  and on the C930e and the C922, with no wedge and with each restore `ok` (M-CAP-7). Each other camera and system:
  [NV].
- The step adds no open, so it adds no stream start.
- Each call of the product is bounded (cap 6.6, 5 s). When a focus call does not return, the product gives `hung`,
  ends the camera process hard and makes no further call. Certify gives the running check `fail` `hung` with the
  failure facts (3.5.3). The camera is wedged (2.3): certify makes no further call to it in the run (no step 5),
  its later checks are `prior-failure`, and phase G gives `camera-wedged` with its notice. The same holds for a
  camera that the scan finds in `left` (B1): no further call.
- **No restore record in a certify run.** The session child makes `CameraGroupManager` with no `restore_store`
  (`session_host.py`, `session_in_child`; the default `None` in `camera_group_manager.py`). Only the app server gives a folder.
  Thus a certify run keeps the restore record of a camera in memory only, and a later open of SkellyCam does not
  repair a focus that a certify run left off ([`windows-capture.md`](windows-capture.md) 11.5.3 item 9). The notice
  below is enough for now [U Q1468]. A restore record on disk for a certify run is later work, with the record of
  Q608 (8.3): not built.
- **The focus notice [U Q1468; C8GP 13].** The caller gives the notice `camera-focus-off` (a notice code of
  skellycam, C 5.4; section 15) for each label that is in `windows` at the end (below). Nothing else decides it.
  The text: "Camera <name>: auto focus is still off after the run. Open it in SkellyCam and press Auto in the Focus
  row, or unplug it and plug it in again." It comes in addition to the notice of the cleanup row. Two things send
  `"on"`: step 5 (its rule above), and `close_step`. `close_step` sends `"on"` only when the close dict of the
  camera has `t_close_ms` not `null` and `restore_ok` not `null` (a restore ran in that close: `restore_ok` stays
  `None` when no restore ran, `capture/source.py`) and `focus_auto` true. It never sends `"on"` for a wedged camera.
  The reason: Media Foundation fills `focus_auto` from its last read (`diagnostics` and `set_controls` of
  `media_foundation/source.py`). The periodic read of the control thread is `set_controls({})` each second
  (`camera_loop.py`), so the read is fresh while the control thread runs. After a hang at the write, the control
  thread is stuck in that set, no read comes, and the last dict is from before the write: it says auto focus on.
  After such a hang the close returns at once (`close` of `media_foundation/source.py`), so `t_close_ms` and
  `restore_ok` stay `null`. The close dict of Media Foundation already has `focus_auto`: no product change. The
  fake source needs it too (the test support, below). The remaining false case: the close dict can come after the
  close returns (`close_step`), and after a `grace` stop or a kill certify gets no close dict. Then the notice can
  come for a camera whose focus the close restored. A window opened by the answer `True` with no write after it (the
  session child died between the answer and the write) also gives the notice. These errors are on the safe side.
  [NV] that a replug turns auto focus on again (T-CAP-287).
- **The stop rule [U Q1471; C8GP 14].** After any `fail` of `auto-off:af` (also `auto-not-off` and
  `readback-differs`), a product failure code of the camera under test, a `timed-out`, or a step 5 that sent no
  `"on"`, the step makes no write to a later camera. The two checks of each later camera are `not-run`
  `focus-step-stopped`. Q1471 says "after a fault ... on one camera it writes focus to no later camera"; a failed
  write is taken as a fault (the safer form). The rule of the owner for the hardware tests is the model for it, as an
  analogy only ([ADR-JHK0](../decisions/entries/JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md)
  rule 8). The later phases make no focus write, so they do not skip such a camera. The Kiyo Pro is last, so its
  wedge stops no other camera.

**A stop of the run in the step [U Q1469; C8GP 19, 21 to 23].** The window of a camera opens at the caller when
it answers `True` to `begin("<label>:auto-off:af")`, and it closes at the fact `("focus", (label, "on"))`. Auto
focus can be off in the window. A stop cause in a window first lets step 5 switch auto focus on again, and the run
stops only after that. A stop cause is a cancel, an abandon, a Ctrl-C that a handler of the caller makes a cancel
(the handler of `skellycam certify`, `command.py`), or the end of the time limit of the session child. In `full`
the end of the time and the time-out are one trigger: one deadline, with the stop `timed-out` (`certify()` in
`run.py`); `over-budget` is a stop of quick only. Q1469 named a cancel and Ctrl-C. A time-out in a window also waits:
certify first switches auto focus on again, then stops [U Q1477; C8GP 21].

**The fact [C8GP 19].** `FACTS` of `session_host.py` gets the fact `focus`, with the item `(label, "on")`. A fact gets no
answer. `_well_formed` checks the item as for each other fact; another value is `bad-output`, as an unknown fact is
today. The session sends `"on"` from step 5 or from `close_step` (the notice, above). No message opens a window.

**The caller [C8GP 19].** `_drive` keeps `windows`: a set of labels.

1. In `handle`, the `begin` case: when the check name ends in `:auto-off:af`, the caller adds its label to
   `windows` after the cause check of the progress call and before `session.ack(True)`. The window is open when the
   answer leaves, so no later message decides it, and a cause that the caller sees in its next pass finds the
   window open. The fact `"on"` takes the label out of `windows`.
2. While `windows` is not empty, the caller treats a stop cause as it treats a cause after `closing` (N3, 9.3): it
   keeps `out.stop` `None`, it holds the cause as `deferred` with the time at which it saw it, it answers each
   `begin` `False` at once with no kill, and it keeps each `done` row. A refused `begin` does not change `current`
   or `pending`: today `handle` sets `out.current` before the cause check (`session_host.py`), so the caller checks for a
   held stop before it sets `current`, and when a cause comes during the progress call in a window it puts
   `current` back to its value before that `begin`. Else a time-out makes `_blame` fall back to `current`, and
   `control:autofocus` gets `fail` `timed-out` in place of `not-run` `prior-check-failed`. `_drive` records that it
   refused a `begin` in a window (`refused` of `_Driven`).
3. The branch of `handle` that sets `out.stop` when a cause comes during the progress call of a `begin`, and leaves
   that `begin` with no answer (`session_host.py`, `handle`, the `begin` case), does not run while `windows` is not empty.
   In a window, that cause is held as in item 2, and the `begin` gets `False`. Out of a window, a cancel or an abandon
   before the deadline is also held, and the `begin` gets `False` (9.3 [U CR29], [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)). For a time-out or the
   end of the budget the branch stays: the stop applies, and a camera whose `begin("<label>:auto-off:af")` got no
   answer gets no write.
4. The held stop applies at the first of these: (a) `windows` is empty and the caller refused no `begin` in the
   window: at once, for a time-out only (a cancel or an abandon stays held to the next `begin` or `closing`, 9.3
   [U CR29], [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)); (b) the fact `closing` comes: from then on the rule of the close (N3) holds the stop, from the
   time of `closing`; (c) `FOCUS_RESTORE_LIMIT_S` from the cause. Rule (b) comes before (a) after a refused
   `begin`, because the session then goes to the close: a stop between `"on"` and `closing` would cut the close.
5. Phase G (N2, [U ADR-X8XE question 6]; 8.3). `running` of `_run` holds the labels of `pending`, each label that is
   still in `windows` at the end, and, only when `driven.refused` is true and `driven.clean` is false, each touched
   label. Each of these is `running` unless the end was clean. Thus phase G never opens a camera that can still be
   in a control call of the step or in its restore at the close. In the runs of today the `begin` of
   `live-at-close` puts each camera of the close in `pending` (`session.py`). A refused `begin` in a window is the
   only path that reaches the close with nothing in `pending`, so the third part applies only there. Each other
   run keeps the rule of today: `clean` is also false when the close ran to its end and the session then raised
   (`CamerasNotClosed`), and phase G then re-checks the cameras that closed (T-CERT-179, ADR-VV36).
6. At the end of the session, the stop of the run is the held stop, as `deferred` is today. A stop in a window stays
   a stop for the report. An `end` with the class name of an error gives `crashed`, also with a held stop (`_drive`,
   T-CERT-395). The caller fills the rows that did not end by the rule of that stop (9.3). A cancel or an
   abandon gives `not-run` `cancelled` (`STOPS`, `_fill`). A time-out with a refused
   `begin("<label>:control:autofocus")` leaves nothing in `pending`, so `_blame` does not touch it, and `_fill`
   gives `not-run` `prior-check-failed` (the reason of a check with no result and no stop of `STOPS`). A time-out
   with `control:autofocus` in `pending` (step 6, or a cause in step 3 or 4 that applies after `"on"`) gives that row
   `fail` `timed-out` (`_blame`: the running check of one camera). `auto-off:af` keeps its result.
7. `_drive` adds 120 s (`FOCUS_STEP_S`) to its deadline the first time it answers `True` to
   `begin("<label>:auto-off:af")` for a label, and only for a name in the rows, in the same step as item 1 (9.3)
   [6NQA 1]. A run that stops before the step keeps the limit of today. A deadline that passed before the `begin`
   refuses it: no window opens, the time-out applies at once [6NQA 8], and `current` goes back to the check before,
   so `_blame` does not blame `auto-off:af` with no write. Another check that a stop refuses there stays `current`,
   as before (`test_review_9`) [6NQA 9].
8. Output that is not a result (`bad-output`) in a window ends `_drive` with a `grace` stop at once, as today
   (`_drive`). The label stays in `windows`, so the notice comes, and phase G does not open the camera.
9. The OpenCV block of 10.8 runs after the session and before phase G. `_run` gives `opencv_skip` the labels still
   in `windows`, and `opencv_skip` skips them as it skips a wedged camera.

**The session [C8GP 19, 23].**

1. The session waits for the answer of each `begin` as today. The session child polls the answer each `ACK_POLL_S`
   (1 s) and raises `Stopped` when the caller died. The thread session (`_ThreadSession`) waits on its queue, and
   its `stop` puts `False` there.
2. A refused `begin("<label>:auto-off:af")`: no write and no window; `Stopped` leaves `run_session`, and its
   `finally` runs `close_step`, as each `Stopped` does today.
3. A refused `begin("<label>:control:autofocus")`: the step catches `Stopped`, runs step 5 (with its scan rule),
   and then raises `Stopped` again. `close_step` sends `closing`, and the close of the product restores each control
   of each camera (cap 11.5.3); N3 bounds it at 5 s + 8 s for each camera (9.3). When the close ends, `clean` is true
   (`_drive`: the close ran to its end), and phase G opens no camera (8.3, `_phase_g`): the close facts decide.
4. A cause in step 3 or 4 is held to the end of step 4, step 5 sends `"on"`, and the stop applies (item 4 (a) of
   the caller). `control:autofocus` is then in `pending`, so phase G does not open the camera, and it gets
   `camera-not-restored` and its notice, with no `camera-focus-off` (as a stop in step 6).
5. After `open-failed` or a `timed-out` of certify at the write or at step 5, `close_step` sends
   `("release", (label, "camera-not-restored"))` for the label when it sends no `"on"` for it [C8GP 24].
6. The thread session cannot be killed. At the limit, its `stop` sets the flag and puts `False` on the queue. The
   thread ends its call, goes to `close_step` at its next `begin` or at the end of the step, and ends clean. Thus in
   the thread session a stop in a window gives no cleanup row from the step.

**The limit [U Q1478; C8GP 22].** `FOCUS_RESTORE_LIMIT_S` is 23 s. It is a hard limit [not calibrated]. The two
worst paths: (1) a cause at the start of the write apply: the apply (a control read and a set of 5 s each, cap 6.6
and 11.4), then the refused `begin` of `control:autofocus` at once, then step 5 (the same 10 s and the wait of
1.1 s): 21.1 s; (2) a cause just after the answer `True` to that `begin`: steps 3 and 4 (5 s each), then step 5
(11.1 s): 21.1 s. Each path adds about 1 s, rounded up to 23 s. The `begin` of `control:autofocus` comes before step 3; after step 3 the limit would be 26 s. The limit starts
when the caller sees the cause; the caller reads the causes at least two times each second (9.3). After `"on"`, a
stop at the limit cannot leave auto focus off. Before `"on"`, a stop at the limit (a `grace` stop, 9.3.1 rule 10)
can leave auto focus off when a control call is stuck; the product gives up on an apply only after 30 s. The limit of 23 s replaces the "about 10 s" of Q1469 [U Q1478]. A normal
cancel takes about 3 s.

A time-out in step 1, or in step 2 before the answer `True` to `begin("<label>:auto-off:af")`, stops at once, as
today, with no write: no window is open. A time-out in step 6 also stops at once: step 5 sent `"on"`. A cancel or an
abandon in these steps waits for the next `begin` (9.3 [U CR29]): in step 1 or 2 that `begin` gets `False`, so no
write comes; in step 6 the step ends, and the `begin` of `live-at-close` gets `False`.

A Ctrl-C with no handler of the caller cannot wait [C8GP 21]. It raises `KeyboardInterrupt` in the caller: `_drive`
ends, and the `finally` of `_run` stops the session with `grace` (9.3.1 rule 9.1). The session child ignores the
Ctrl-C (9.3.1 rule 1). The camera processes see the dead server after 10 s, and their close restores each control
when no control call is stuck (cap 11.5.4). Certify gives no report.

The caller dies in a window: `_watch_caller` sets the kill flag at once, closes the group (at most
`CALLER_GONE_CLOSE_S`, 15 s) and ends the child with `os._exit(3)`. The session sees the dead caller in its next
wait for an answer, at most 1 s later. Step 5 reads the kill flag first (above). A race remains: the caller can die
just after that read. Then step 5 and the close run at the same time. This is harmless: both write auto focus on
(the close restores the "before" state, auto focus on, because the step writes only to such a camera), and
`os._exit(3)` ends the child.

The window is in tension with C 2.4, "the caller stops the running check at once". The stop waits at most 23 s and
then the close of the group, for the reason of the close of a group (9.3): a stop in that window leaves a control of
the camera changed. Since [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md) a cancel waits in the same way outside a window too (9.3).

**The state of the camera after each end [C8GP 15, 24].** "Before" is the state at the first open of the run: auto
focus on (the step writes only to such a camera). "Off at `focus_value`" means: manual focus at `focus_value`
until the person presses "Auto" in the Focus row of SkellyCam, or replugs the camera ([NV] that a replug resets
focus, T-CAP-287). A later open of SkellyCam does not repair it (no restore record, above). `camera-focus-off`
comes for each label in `windows` at the end, and for no other (the notice, above).

| End | Focus of the camera after the run | The report |
|---|---|---|
| A `not-run` before the write | As found: the step wrote nothing. | no cleanup row |
| Steps 2 to 6 with no fault | Auto focus on after step 5 (`"on"`). The close of the product restores the state found one more time (cap 11.5.3). | no cleanup row |
| Step 5 sends no `"on"` (its call failed), and `close_step` sends `"on"` | Auto focus on after the close. | no cleanup row, no `camera-focus-off` |
| Step 5 sends no `"on"`, and the close restore fails | Off at `focus_value`, or on when another control failed and the close dict gives `focus_auto` true (then `"on"`). | `release:<label>` `camera-not-restored`, its notice, and `camera-focus-off` when no `"on"` came |
| A hang, a crash or a removal at the write or in steps 3 to 5 | Off at `focus_value`. No step 5 after a wedge at the write. No `"on"` for a wedged camera. | `release:<label>` `camera-wedged`, its notice, and `camera-focus-off` |
| A stall at the write or in steps 3 to 5 | The camera is in `left`: no step 5 after a stall at the write, and no `"on"` from step 5. The product does not restore after a stall (B1), so `close_step` sends no `"on"`. Off at `focus_value`. | `release:<label>` `camera-not-restored`, its notice, and `camera-focus-off` |
| A hang, a crash or a removal in step 6 | Auto focus on: step 5 sent `"on"`. The other controls stay as the run set them. | `release:<label>` `camera-wedged` and its notice; no `camera-focus-off` |
| A stall in step 6 | Auto focus on (step 5). The product does not restore the other controls after a stall. | `release:<label>` `camera-not-restored` and its notice; no `camera-focus-off` |
| The product gives up on the apply of step 2 or step 5 after 30 s (`open-failed`, B1) | The camera is in `left`: no further call, and no `"on"` from step 5, also when the status still gives the `controls` from before the write. The camera closes, and its close restores when no control call is stuck (cap 11.5.4). `late_codes` skips a camera in `left` (`session.py`), and today the close step gives a release row only for `restore_ok` false. | `release:<label>` `camera-not-restored` and its notice, unless `close_step` sent `"on"` [C8GP 24]: `close_step` sends the fact `("release", (label, "camera-not-restored"))` for such a label (today it gives none for `open-failed`, which is not in `WEDGE_CODES`), so `opencv_skip` and phase G both see it; `camera-focus-off` when no `"on"` came |
| The apply of step 2 or step 5 does not end in 35 s (`timed-out` of certify) | Certify makes no further call. The close of the group restores when no control call is stuck. | as the row above [C8GP 24] |
| Between the answer `True` and the write, the session child dies or the session child tree is killed | As found: no write. The window is open, so phase G does not open the camera. | `release:<label>` `camera-not-restored`, its notice, and `camera-focus-off` (a false notice, on the safe side) |
| A stop in a window, and the close runs to its end | Auto focus on after step 5, when step 5 sent `"on"`. The close of the product restores each control. `clean`: phase G opens no camera. | the close facts; `camera-focus-off` when no `"on"` came |
| A stop in a window, and the limit comes before `"on"` and before `closing` | The caller stops the session child with `grace` (9.3.1 rule 10). The label is in `windows`, so phase G does not open the camera (8.3). Off at `focus_value`, or as step 5 left it. | `release:<label>` `camera-not-restored`, its notice, and `camera-focus-off` |
| A stop in a window after a refused `begin`, and the close passes its limit (N3) | The caller stops the session child in the close. `driven.refused` and not `clean`: each touched camera counts as running, so phase G opens none of them. A cut close with no refused `begin` keeps the rule of today (phase G re-checks). | `release:<label>` `camera-not-restored` and its notice for each touched camera that the close facts do not cover; `camera-focus-off` when no `"on"` came |
| A cancel or an abandon in steps 1 to 6 (9.3 [U CR29]) | The step ends (steps 1 and 2: no write), the next `begin` gets `False`, and the close of the product restores each control. `clean`: phase G opens no camera. | the close facts; the check that ended keeps its row |
| A time-out in step 3 or 4, applied after `"on"` of step 5 | Auto focus on. `control:autofocus` is in `pending`, so phase G does not open the camera; the other controls stay as the run set them. | `release:<label>` `camera-not-restored` and its notice; no `camera-focus-off`; `control:autofocus` `fail` `timed-out` (`_blame`) |
| A time-out in step 1, or in step 2 before the answer `True` to the `begin` of `auto-off:af` | As found. No check of the camera is running, so phase G gives it the plain open (8.3). | as phase G finds it; no `camera-focus-off` |
| A time-out in step 6 | Auto focus on. `control:autofocus` is running, so phase G does not open the camera. | `release:<label>` `camera-not-restored` and its notice; no `camera-focus-off`; `control:autofocus` `fail` `timed-out` (`_blame`) |
| A time-out in step 1, or in step 2 before that answer | As found. The camera process sees the dead server after 10 s and restores at its close (9.3). No check of the camera is running, so phase G opens it (8.3). | as phase G finds it; no `camera-focus-off` |
| A Ctrl-C with no handler of the caller, in steps 1 to 6 | `grace` (above): the camera process restores after 10 s, when no control call is stuck. | no report |
| The caller dies | The session child closes its group in 15 s, and the close restores (9.3). | no report |
| The session child tree is killed from outside in a window, and the caller lives | No restore. Off at `focus_value`. The caller gets `crashed` (`_silent_end`), and phase G does not open the camera (the label is in `windows`). | `release:<label>` `camera-not-restored`, its notice, and `camera-focus-off` |
| A kill of the whole process tree, the caller included | No restore. Off at `focus_value`. | no report |

**Time [C8GP 16].** About 12 s for each camera that gets a write: step 1 1 s, the wait for a fresh read 2.2 s, the
write and its status 1.5 s, step 3 1 s, step 4 1 s, step 5 2.6 s (with the wait of 1.1 s), step 6 3 s. At most
98.3 s. A camera with no
write adds less than 1 s (16).

**The test support [C8GP 25].** The tests use only fakes. The fake source (`skellycam/tests/capture/fake_source.py`)
counts live changes for each open, and the exposure change of `settings_step` is the first live change. So the
tests do not use `hold_first_change` or `live_set_faults` for a focus change. The default fake focus is auto off
with no range (`controls`, `control_ranges`): each test that reaches the write sets focus `auto: true` in
`controls` and a `control_ranges` item `("focus", min, max, step, default, True)` (`auto_supported` true). The
tests use these knobs:

- Existing: `set_faults` with the values `(("focus", v),)` and a count: count 1 is the write, count 2 is step 5
  (the fake resolves the value `None` of `"auto"` to the current value `v`), and count 3 is the close restore when
  the value at the open is `v`. The faults are `"error"`, `"readback:focus=<n>"` and `"rate:<fps>"`.
- Existing: `refuse_auto_on` and `reports_auto` with `"focus"`; `live_set_delay_s` (a slow set).
- Existing: `live_set_delays` `((n, seconds),)`: the n-th live change waits that long in the control thread
  before it sets, and frames go on. In the runs of these tests the exposure change of `settings_step` is the only
  earlier live change, so n = 2 is the write and n = 3 is step 5. The tests use this knob to hold a focus change.
  A wait of more than 30 s gives the give-up of the product (`open-failed`) while frames go on, and the set then
  still ends, as on a real camera. The tests do not use the `hold_*` knobs for a focus change: the hold blocks
  `read_frame` on a `threading.Event`, `release()` cannot reach a camera process, and the stall watch of the
  product marks the camera `stalled` after 2.5 s.
- Existing: `hang_on_control` `"focus"` with `hang_armed` (a hang at the write) or with `FakeLog.arm_hang()` after
  the write (a hang at step 5); `hang_at` `"set_controls"` with `FakeLog.arm_hang()` (a hang at the next periodic
  read); `exit_on_control` `"focus"` (the process ends at the write).
- Existing: `on_arm` `"stall"`, `"exit"` or `"remove"` with `FakeLog.arm()` (at the next frame after the arm).
- New: `focus_auto` (and each `<name>_auto`) in each diagnostics dict, from the controls of the fake, as Media
  Foundation gives it. The close dict keeps `t_close_ms`, `restore_ok` and that value.
- New: `control_at_frame`, a tuple of `(name, auto, value, frame)`: from that frame the control reads that state (a
  lens that moves with auto focus on; a person who changes a control during the run). The existing
  `moves_before_write` does not do this job: it moves the value only at the first write of the control, so the
  status read of step 2 cannot see the move, and it cannot change `auto`.
- New: `skip_before`, a tuple of control names whose "before" state the restore record does not get
  (`focus_before_auto` `null`).
- New: `detail_by_focus`, a tuple of blur sizes in pixels, one for each count of focus sets so far (index 0 for
  measure A, 1 for B, 2 for C): the fake sends a detailed pattern (today its pattern is a smooth ramp with almost
  no Laplacian), blurred by that size, so measures A, B and C differ as the test sets them.
- New: `set_log`, a file: one JSON line for each set with changes that passed the hang. It shows the sets of a fake
  in a camera process or in the session child, where the lists of `FakeLog` are not visible [6NQA 5].
- The tests that read the close dict (`close_step`) use PROCESS workers, as a real run does: with THREAD workers the
  last dict of a camera can miss its close dict [NV, 6NQA 5]. The probable cause, read in the code and not
  reproduced [NV]: `camera_loop.py` calls `cancel_join_thread()` on the diagnostics queue, and `CameraGroup.close`
  drains the queue one last time right after the joins. The feeder thread can write the close dict after that drain:
  often with THREAD workers, less often with PROCESS workers. The effect is a false `camera-focus-off` (the safe
  side). T-CERT-273a and T-CERT-275b can fail at random for this reason.

**Risks of the plan [C8GP 17].** When the plan has a row of the step, `risks` of the plan of `full` gets this sentence (8.4,
3.6.4): "The full run turns off the auto focus of each camera for a few seconds and turns it on again. If a camera
stops answering at that moment, its auto focus can stay off until you press Auto in SkellyCam or replug the
camera."

**Linux and macOS [NV].** Today neither check is in the plan there (the OpenCV source). With a native source
([`unix-capture.md`](unix-capture.md) 4.3.5, 4.4.6), these facts are [NV]: the focus write and its read-back, the
call `focus: "auto"` and the restore, and whether the value that a camera reads with auto focus on is its lens
position. A report of this step settles each one. This Windows machine cannot verify them (AGENTS.md, "Other
systems only through certify").

**Built.** The build added both rows in one commit: `<label>:auto-off:af` left `details.not_built`, both checks
have `built: true` in the list of check names (3.1), and T-CERT-121 no longer names `control:autofocus` as dropped.
The record of checked models (2.5) does not read either check [C8GP 18].
[ADR-6NQA](../decisions/entries/6NQA-choices-of-the-build-of-the-certify-auto-focus-step.md) records the choices of
the build where this section could not be built as written: the mark [6NQA n] is its item n.

### 5.5 Start-up times and timestamps

| Check | How | Numbers | Result |
|---|---|---|---|
| `<label>:timings` (merged into `cycles` by Q624e) | The times of each open of the run, from the diagnostics D-6. One check on the three systems (10.2). | `open_ms_p50`, `open_ms_max`, `first_frame_ms_max`, `ready_s_p50`, `close_ms_max` | `record-only` |
| `<label>:timestamps` | The CSV of this camera in `group:take-30` (6.1), 30 s. | as the `records` checks, and `period_ms`, `drift_ppm_against_first` | `record-only` |

## 6. Level `full`: cameras together and the system (phase E)

### 6.1 Group checks

| Check | How | Numbers | Result |
|---|---|---|---|
| `group:take-30:finished`, `:csv-rows`, `:no-missing`, `:frame-count`, `:rate` | Each camera that passed `rate:1920x1080@30` alone (else `<base>`), one apply, a take of 30 s. The CPU of the process tree during the take (`psutil`). | as the `group:take` checks, and `mode`, `cpu_cores_used`, `cpu_share_p95` (3.5.8; `cpu_logical` is in `details`) | one check for each rule of 4.5 |
| `<label>:group-open` | Did this camera open in that group? | `measured_fps`, `alone_fps`, `stage` | `pass`; `fail` with `usb-bandwidth` (the camera that loses) or `rate-under-contention` |
| `group:contention` | The start-up rate of each camera in the group against alone. | `c<i>_group_fps`, `c<i>_alone_fps` (`<i>` is the detection index) | `record-only` |

### 6.2 System checks

| Check | How | Numbers | Result |
|---|---|---|---|
| `system:backend` (dropped by Q624a) | The source of each camera. | `backend` | `record-only` |
| `system:usb` | After the USB label is ported (section 13): the link of each camera, from `CameraDeviceInfo.usb_link` [req 3.2, 3.4] and the diagnostics D-9 (`usb_alt`) [ux 4.2 item 8, 4.6.2]. | counts `usb3`, `usb2`, `usb1`, `unknown` (key names); in `<label>:detect` the product value of `usb_link` (`"USB 1"`, `"USB 2"`, `"USB 3"`, `"unknown"` [req 3.2]) and `usb_alt` | `record-only`; `not-run` with `not-built` before the port |
| `system:kernel` | Linux: the kernel facts from the diagnostics (`kernel`, `driver`, `nodrop_param`, `clock_param`) [ux 4.6.2], and which `uvcvideo` quirks are expected: the Kiyo Pro `NO_LPM` quirk (7.0, and the stable 6.12.81, 6.18.34, 6.19.12), the C922 SOF quirk (6.11), `nodrop` (6.14). | `nodrop_param`, `clock_param`, `quirk_kiyo_pro_no_lpm`, `quirk_c922_sof` (`kernel_major` and `kernel_minor` are dropped: the host block of freemocap has the release, 20.8, Q793) | `record-only` (facts only); not in the report on Windows and macOS |
| `system:disk` | The product recorder with synthetic JPEG frames (rec 11) in the work folder: N camera writers, N = the count of cameras that passed, each at the size and the mean JPEG size of its camera at its largest passed 30 fps mode, 20 s; then 10 s at twice that load [U Q612]. | `file_system`, `cameras`, `need_mb_per_s`, `write_mb_per_s` (reached), `fsync_ms_max`, `give_waits`, `give_wait_ms_max`, `queue_high_water_s`, `cameras_supported` (from the measured JPEG size of the cameras) [U Q612]; the limit 500 ms in `details.limits` | `pass` when no `give` waits longer than 500 ms [A, not calibrated] and no stall; `fail` with `disk-slow`, `disk-stall`, `fat-disk` |
| `system:disk-benchmark` (merged into `system:disk` by Q612, 3.6.11) | Section 6.3. | `write_mb_per_s`, `block_ms_p99`, `fsync_ms_max`, `bytes`, `write_seconds` (3.5.1), `cameras_1080p30_typical`, `cameras_1080p30_worst` | `record-only` |
| `system:camera-apps` | Windows: a fixed allow-list of process names of programs that hold or change cameras, for example LogiTune and Razer Synapse [M `research/usb_cameras/docs/windows_results_20261113.md` §0]. | one boolean for each item of the list | `record-only` |
| `system:virtual-cameras` (dropped by Q624b) | The count from detection. | `count` | `record-only` |

### 6.3 The disk benchmark [U]

Replaced on 2026-11-23 [U Q612]: one disk check, `system:disk`, with 20 s at the real load and 10 s at twice
the load, and no file of 1 GiB (3.6.11). The text below is the earlier decision of 2026-11-20. It does not apply.

The user asked: "ensure a disk performance benchmark is run to get a MB/s figure as well as the "disk
is fast enough" test when running the full suite." [U] He accepted this benchmark in full: 1 GiB, 4 MiB
blocks, fsync each second, at most 30 s, in the recording folder, deleted after, MB/s reported [U].

- The folder: a new file in the work folder inside `recording_folder` (2.4). No path is in the report.
- Before the write: when the free space is less than 3 times the file size, the benchmark is `not-run`
  with `disk-full`.
- The write: one file of 1 GiB [U, not calibrated], in blocks of 4 MiB, through an unbuffered file
  object, with `os.fsync` once a second (the rhythm of the recorder, rec 5.6) and once at the end.
  The benchmark stops at 1 GiB or after 30 s, whichever comes first.
- The figure: `write_mb_per_s` = the bytes written divided by the time from the first write to the
  return of the last `fsync` (MB = 10^6 bytes). `block_ms_p99` and `fsync_ms_max` show the stalls.
- What N cameras need: one camera at 1920x1080@30 MJPG writes about 6 MB/s with frames of 200 kB
  (rec 11), and 18 MB/s in the worst case of rec 5.1 (600 kB). Thus `cameras_1080p30_typical` =
  ⌊`write_mb_per_s` / 6⌋ and `cameras_1080p30_worst` = ⌊`write_mb_per_s` / 18⌋.
- Then certify deletes the file. A cache of the OS can make a short write look fast: the fsync of each
  second and the size of 1 GiB limit that, but do not remove it [NV].
- `system:disk` (the pass/fail check) and the benchmark measure two different things: the recorder at
  the real load, and the raw speed of the disk.

## 7. Self-checks with fake cameras (phase E) [U, A]

A check on a fake camera proves nothing about a camera model. It is a self-check with its own name,
never a camera check [U]. The self-checks run the product: the session child, `CameraGroupManager` with
`source_factory` (ADR-HP7D item 10), real camera processes, the shared loop and the recorder. Only the
source is fake. The fake source must move from the tests into the package for this (section 13).

| Check | Level | What it does | Pass rule | What it proves | What it does not prove |
|---|---|---|---|---|---|
| `self:hang-100ms:gap`, `self:hang-100ms:hard-end` | quick [U], full | Three fakes at 720p30 are `ready`; the control read of one hangs past the bounded-call limit, on its control thread (T-CAP-82). | `gap`: the two others have no gap of taken frames above 100 ms [U]. `hard-end`: the hung process ends within the limit plus 2 s. | The rule of the software holds at the speed of this CPU, scheduler and OS [U: "so we can catch if rules are still valid on older/slower systems"]. | That a real driver hang does not block the USB stack of the other cameras. |
| `self:crash-take:finishes`, `:equal-rows`, `:others-record` | full | Three fakes record; the process of one ends with `os._exit(3)` at frame 100 (T-CAP-109 case 2). | `finishes`: the take finishes with `camera_dead` or `camera_file_short` as rec 7.3 and 7.4. `equal-rows`: the rows are equal. `others-record`: the others record to the stop. `others_gap_ms_max` is a number and decides nothing [A]: the 100 ms rule is for a hung camera, and a killed camera process cost the others 1 and 3 frames (a hole of 128 ms on one camera) [M run 11-20]. | The take survives a camera crash on this system. | A real driver crash. |
| `self:server-gone:ends`, `:files-finished`, `:source-closed` | full | Two fakes record; the main process of the session child ends with `os._exit`. | `ends`: each camera process ends within 10 s plus 5 s [A, not calibrated] [U: a dead server is noticed after 10 s, not 300]. `files-finished`: its files are finished. `source-closed`: its source is closed. | A crash of the app or of certify releases the cameras on this system. | A real camera. |
| `self:stall:take-error`, `:others-finished`, `:stalled-failed`, `:no-healthy-dead` | full | Two fakes record; the MKV file object of one blocks past the stall limit (10 s, rec 5.3). | `take-error`: `take_error` "disk stall on camera <id>". `others-finished`: the other camera's files are finished. `stalled-failed`: the stalled camera is `failed`. `no-healthy-dead`: no healthy camera is `dead`. | The stall rule holds on this system. | A real disk. |
| `self:idle-cpu` (every processor, ADR-63D9) | full | One paused fake camera process, 10 s (T-CAP-49). | Under 2 % of one core. | No thread spins on this OS. | — |
| `self:ring:torn`, `self:ring:lapped` (every processor, ADR-63D9) | full | The torn-read and lapped-read checks of the JPEG ring with two processes (T-RING-05 to 14, 28, 30, as product calls). | `torn`: each torn read is refused. `lapped`: each lapped read is refused. | The ring is safe on this CPU and its memory model, for example Apple Silicon (T-RING-34). | — |
| `self:scale-3`, `self:scale-12` (Q624f; were `self:scale-4`, `self:scale-8`) | full | 3 and 12 fakes at 1920x1080@30 with JPEGs of 200 kB, recording, 15 s each. | `record-only` (facts only, no pass rule) | The CPU that the software needs for N cameras: the headroom for more cameras than are attached. | USB bandwidth, a real driver. |

## 8. Risky checks last, restore, and the message to the person

### 8.1 Why the order [U, M]

The user decided: "Do the stuff that's likely to break the cameras at the end of the run." [U] The
notes show which steps wedged a camera:

- The Kiyo Pro died at its first sample at 1280x720@60 [M `research/usb_cameras/docs/windows_results_20261113.md` §0].
- It wedged at a stream start (one time at the first start after a replug) and in a round that opened
  four cameras at once [M `research/usb_cameras/docs/windows_results_20261110.md` §9].
- Each open is a stream start. The cycles have the most of them.

### 8.2 Phase F, in this order

| Check | How | Numbers | Result |
|---|---|---|---|
| `<label>:in-use` | A second session child holds the camera through the product source. Then an apply of the camera in the first session child. | `outcome` (`refused`, `shared`, `hung`), `stage`, `seconds` | `pass` only when the outcome is `refused` with the product code `camera-in-use` (cap 6.7, cap 21); `fail` with `not-refused` when the outcome is `shared`, and with `hung` or `wrong-reason` (20.2, Q788) |
| `<label>:rate:<w>x<h>@60` | An apply of this camera alone at the 60 mode, in `MANUAL` at -7 (7.8 ms is shorter than one period of 16.7 ms). A failed start-up rate check at 60 starts the fall back of the group [req 2.4]: the product answers with the configs at 30 and a warning `rate_fallback`, before the apply response, so no wait is needed. | `mode_fps`, `measured_fps`, `luma_mean`, `fell_back` | `pass` at -7; `fail` with `rate-low` and `fell_back` true after a fall back; `not-run` with `no-mode` |
| `<label>:modes:granted:<w>x<h>@60` | The granted mode equals the request (D-1). | as 4.2 | `pass`; `fail` with `mode-not-granted`; `not-run` with `no-mode` |
| `<label>:exposure:<w>x<h>@60` (removed by Q617, 3.6.11) | Only when `<label>:rate:<w>x<h>@60` passed: the sweep from -10 to -5 at the first 60 mode, live changes. | `fps_at_m10` ... `fps_at_m5`, `ok_exposures`, `shortest_ok`, `longest_ok` | `record-only`; `not-run` with `prior-check-failed` after a fall back |
| `<label>:auto-exposure:searched:<w>x<h>@60`, `<label>:auto-exposure:holds-rate:<w>x<h>@60` (removed by Q617, 3.6.11) | The Auto search after a change of the frame rate (5.3), at the first 60 mode. | as 5.3 | as 5.3; `not-run` with `prior-check-failed` after a fall back |
| `group:take-60:finished`, `:csv-rows`, `:no-missing`, `:frame-count`, `:rate` | Each camera whose 60 mode passed, at 60, with the exposure that held 60 for it, a take of 15 s. Needs two cameras. | as the `group:take` checks | one check for each rule of 4.5; `not-run` with `one-camera` or `no-mode` |
| `<label>:cycles` (30 cycles, and `group:cycles` with 10 opens of the group, by Q614, 3.6.11) | Five cycles of the product source `open` (on Windows `MediaFoundationSource.open`) at `<base>` (to the first frame) and `close`. | `cycles`, `ok`, `open_ms_max`, `first_frame_ms_max`, `close_ms_max`, `stage` | `pass`; `fail` with `hung` or `first-frame-timeout` at the first fault, and no more opens of that camera |
| `<label>:auto-off:af`, `<label>:control:autofocus` (last; built) | The auto focus step of 5.4.1, on the cameras that the last product session has open, one camera at a time, the Kiyo Pro last. No open. | 5.4.1 | 5.4.1 |

A declared 60 mode that never delivers 60 fails its own check, and the summary item stays at its base result [U]. Measured: the Kiyo Pro
declares 60 at each of its 4 sizes and delivered 29.7 to 30.4 fps at each exposure from -7 to -10; the
C922 delivered 60 at 1280x720 only at -7, 29.7 fps at -8 to -10, and 56.5 fps at -6
[M `research/usb_cameras/docs/free_run_log_20261120.md` §9]. The product offers 60 only when each
ticked camera passed a real 60 fps check [U]. Certify reports at which exposures 60 held. For the
Kiyo Pro, no exposure holds 60, so the fall back always comes, and the sweep and the Auto checks at 60
are `not-run` [cross-spec review C8].

The C922 at 60 with the Kiyo Pro open gave 46.5 fps over frames 6 to 90, then 58.7 fps over 10 s
[M same file]. Thus `group:take-60` can find `rate-under-contention` where each camera alone passes.

### 8.3 Phase G: re-check [U, A]

The user decided: "Ensure anything that gets broken during a run is fixed or flagged to the user "e.g.
camera <camera name> wedged, please replug"" [U]. He also decided that the product restores the
"before" values of each camera at its own close [U]. Thus:

1. The product keeps the "before" values of each control at the first control read of each open, and
   sets them back at each close, with a read-back [ux 4.7]. The diagnostics carry the values
   (`c_before`, `c_before_auto`) and the result of the restore (`restore_ok`,
   `restore_failed`, D-4). This holds on the three systems.
2. Certify keeps the "before" values of the first open of each camera in the run. A later open that
   reports other "before" values shows that an earlier restore did not hold.
3. Quick: phase G opens no camera. The state of each camera comes from the restore of the last close
   of the group and from the "before" values of its opens.
4. Full: phase G opens each camera that did not hang (a plain open of the product source, to the first
   frame). The open is bounded (cap 6.6). It reads the controls; when a value differs from the first
   "before" value, it sets that value, reads it back, and closes. A camera that hung earlier is not
   opened again [U].
5. Each camera gets one after-run state:

| State | Meaning | Where the report holds it |
|---|---|---|
| `healthy` | Each close worked, and each control has its first "before" value. | No cleanup row. |
| `restored` | A control differed from its first "before" value, and phase G of `full` set it back with a good read-back. | No cleanup row. |
| `not-restored` | A control does not have its first "before" value at the end of the run. | Cleanup row `release:<label>`, `fail`, reason `camera-not-restored`. |
| `replug` | The camera hung during the run, its camera process ended, or the plain open of phase G failed. | Cleanup row `release:<label>`, `fail`, reason `camera-wedged`. |

After a stop of the caller, the end of the budget, a time-out or a crash, the rules of phase G are [U] [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md):

- A camera that hung, whose process ended or that was removed (after any step) is `replug`. It is never opened
  again.
- A camera whose `opens` has no result was in the middle of its open. It is never opened again. Its settings are
  not known, so it is `not-restored`, never `healthy`. A camera that had a step running at the stop is the same,
  because the product needs 5 s to declare a hang [U, question 6 of ADR-X8XE]. A cancel or an abandon is held to
  the next check boundary, and the session closes each camera with its restore (9.3, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)); thus this rule applies
  after a cancel only when the hold reached its limit. A camera in an open window of the auto focus step counts as a camera with a step
  running, and each touched camera counts so when the caller refused a `begin` in such a window and the end was not
  clean (5.4.1, "The caller", item 5). Each other cut close keeps the rule above.
- When the session closed its camera group itself (the close ran to its end), the close restored each camera:
  phase G takes the result of that close, as in quick with no stop, and opens no camera.
- A camera that another program holds, or whose first "before" values are not known (no control was set), gets no
  open and no row.
- Each other touched camera gets the plain open below. The session sends the "before" values of a camera as soon as
  its diagnostics hold them.

In quick with no stop, a camera whose loop failed with a wedge code that certify does not already count as a wedge
(`stalled`) after its controls were set is `not-restored`: the product does not restore it [ux 4.7]. A camera whose
loop failed for another reason (for example `rate-low`) gets the restore of the product at its close; its close dict
decides (`restore_ok` false is `not-restored`) [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md). This also holds after a
stream error of the source with a code that is no wedge: the source restores then [ux 4.7]. Certify keeps the
failure code of the status of the camera when it sees the failure (the main process writes it), so a later close dict
with another `fail_code` does not change the judgement.

Decided, not built [U, question 4 of [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md), 2026-11-21]: in quick, phase G opens a camera whose loop
failed and that is not wedged, and sets its "before" values back, in place of only the notice. When it is built,
this rule replaces the rule above in quick.

Decided, product work of a later fix round [U Q608]: the product keeps the restore record of the camera settings
on disk, so a restore survives a kill of the server. This spec does not change the rule of `camera-not-restored`
for it. The check `group:restore-after-kill` of 3.6.11 [U Q615] tests it when it is built.

The phase also runs after a crash of an earlier phase, with its own limit of 20 s for each camera
[A]. After a cancel, the session closes its camera group with the restore of the product (9.3 [U CR29], [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)):
the end is clean, so phase G opens no camera, and the close facts give the cleanup rows. Only after a stop that is not
clean (a `grace` stop at the limit of the hold, or a cancel after the deadline, 9.3) does the rule of the user apply [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md): phase G re-checks only the cameras that the run touched
(opened) and that had no step running, with a plain open of at most 5 s for each camera, and it sets a control back when it differs
from its first "before" value. No new check starts after a cancel [C 2.4]: the re-check gives only
cleanup rows `release:<label>` and their notices.

**How the message reaches the person** [U, C 3.8]. A cleanup check records the fact; a notice tells
the person what to do [C 3.8]. Thus:

- skellycam writes the cleanup row `release:<label>` with a fixed reason code and `module` = the name
  of the summary item of the model [C 3.4].
- skellycam also writes one notice in `notices` [C 3.8] for each such camera:
  `{"code": "camera-wedged", "values": {"camera": "<cleaned name>"}}` or
  `{"code": "camera-not-restored", "values": {"camera": "<cleaned name>"}}`.
- `skellycam/REASON_CODES.md` gives each notice code with its meaning and its text for the person
  [C 5.4]: `camera-wedged`: "Camera <name>: wedged, please replug" [U]. `camera-not-restored`:
  "Camera <name>: a setting is not as it was before the run. Open the camera in SkellyCam and set it
  again."
- The app shows each notice at the end of the run, also when the person does not send the report.
- During the run, the progress message shows only the running check [C 2.3]. It cannot carry the
  message.

### 8.4 One consent before a full run [U]

The user decided: "yes, single accept before full run" [U]. `certify_plan("full")` gives the fixed
sentences of the risks in `risks` [C 2.6]. The app shows them at the one consent before `certify()`:

> The full run opens each camera many times and at each of its modes. A camera can stop answering
> until it is unplugged and plugged in again. The run puts back the settings of each camera at the end.

On macOS, `risks` also holds: "The last part of the full run sends direct USB requests to each camera
model and can make a camera stop until it is replugged." (the probes A5 to A8 of 10.7). When the plan has a row
of the auto focus step of 5.4.1, `risks` of `full` also holds its sentence, and the consent shows it: "The full run turns off the
auto focus of each camera for a few seconds and turns it on again. If a camera stops answering at that moment, its
auto focus can stay off until you press Auto in SkellyCam or replug the camera." The plan of a
quick run has an empty `risks` list [C 2.6].

## 9. The plan, cancel, privacy, cleanup

### 9.1 `certify_plan(level)` [A]

The function is `certify_plan(level, *, cameras=None, recording_folder=None, test_media_dir=None,
opencv_checks=False, setups=None)` (`setups`: 2.4, 3.7). The plan lists the checks of the block of 10.8 exactly when `certify()` with the same `level`,
`cameras` and `opencv_checks` runs the block [U Q1224, ADR-V87Y]; [A, [ADR-5PD7](../decisions/entries/5PD7-choices-of-the-opencv-checks-argument-lane.md)].
The keyword options are an extension of `certify_plan(level)` of [C 2.6], as [C 2.8] shows for
`test_media_dir`: an app that calls `certify_plan(level)` gets the defaults, and the options have the
meaning of 2.4.

It opens no camera and does not activate a device. It uses only the enumeration of cap 6.2 step 1
(`MFEnumDeviceSources` and two attributes), which the research found safe also with a wedged Kiyo Pro
[M `research/usb_cameras/docs/windows_results_20261110.md` §13]. It loads `comtypes` only in a child.
On Linux and macOS it uses the native detection, which opens no stream [ux 4.3.1, 4.4.1]. It reads
the record of checked models (2.5) and the evidence file (11.2).

```json
{
 "package": "skellycam",
 "kind": "full",
 "seconds_estimate": 600,
 "total": 140,
 "risks": ["The full run opens each camera many times and at each of its modes. A camera can stop answering until it is unplugged and plugged in again. The run puts back the settings of each camera at the end."],
 "downloads": [],
 "system_changes": [],
 "questions": [
  {"section": null, "id": "lit-as-usual", "text": "Was the room lit as it is when you record?"},
  {"section": null, "id": "all-cameras", "text": "Were all the cameras that you record with attached?"},
  {"section": null, "id": "camera-ok-after", "text": "Do all the cameras still work in other programs after the run?"}
 ],
 "setups": [],
 "details": {
  "cameras": [{"label": "cam.media-foundation.046d-085c.0", "name": "Logitech C922", "device": "046d:085c", "evidence": "verified", "checked": false}],
  "unchecked": [{"label": "cam.media-foundation.046d-085c.0", "name": "Logitech C922", "device": "046d:085c"}],
  "system_evidence": "unknown",
  "virtual": 4,
  "checks": ["detect", "cam.media-foundation.046d-085c.0:opens", "..."]
 }
}
```

- `downloads` is empty in both levels: the full level makes its synthetic frames. A later download
  must have `name`, `bytes`, `source` and `sha256`, and certify must check the hash [C 2.6].
- `system_changes` is empty in both levels: the product restores each camera at its close (8.3), and
  certify changes nothing else outside the work folder.
- `risks` is empty for `quick` and holds the sentences of 8.4 for `full` [C 2.6]. Changed by Q610 (3.6.4):
  `risks` of `full` holds only the sentences of checks that are built, so it is empty today, and
  `seconds_estimate` of `full` comes from the built checks (about 30 s).
- `total` is the count of checks that the run will do [C 2.6]. In the shape of 3.6.1 it counts no check with no
  code, and no row that the run writes only after an event, for example `session:exit` [U Q1429, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)];
  `details.checks` lists the same checks. A quick run with no camera model to
  check (for example, each model is reviewed, 2.5) has `total` 0: it checks nothing, and the app does
  not ask the person [C 2.7]. A model that the record holds as checked does not give `total` 0: a
  quick run with no option `cameras` checks it again (2.4). The app gives the option `cameras` from
  `details.unchecked`, so the pop-up run checks only the unchecked models (2.5) [U, question 1 of
  [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md)].
  With no camera to check, the run writes no row in `checks`: not `detect`, `system:quick-sync` or
  `system:camera-links` [U Q1458, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]. This replaces the difference of one that the user accepted before
  (question 2 of ADR-X8XE) and "also with no camera" of Q879 for this run (3.6.2). A failed detection still writes
  its rows (3.6.1). The quick self-check `self:hang-100ms`
  runs only when the run checks at least one camera model [A, question 8].
- `questions` holds `camera-ok-after` only for `full`.
- `details.cameras[].evidence` and `details.system_evidence` come from the known-systems file
  (section 11): `verified`, `known-bad` or `unknown`.
- `details.cameras[].checked` and `details.unchecked` come from the record of checked models (2.5)
  [U]. The Certification dialog uses `details.unchecked` of `certify_plan("quick")`. The pop-up check of a host uses
  the labels of `unchecked_models()` (2.5.1, host-api.md 6b), which give the same label for the same device list.

### 9.2 Seconds estimate

Quick: section 4.7. Full: section 16.

### 9.3 Cancel and time limits [A]

- The caller reads `cancel.is_set()` and `abandon.is_set()` at least two times each second [C 2.4].
- `abandon` [C 1.6.0 2.4]: the run stops as for a cancel, and the checks that did not end are `not-run` with
  `cancelled`. Certify then writes no row to `camera_checks.json` and no report file, and it returns the module
  report. When `cancel` and `abandon` are both set, the rules of `abandon` apply.
- A cancel or an abandon in the session [U CR29, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)]. The caller lets the running check end, and it
  starts no new check [C 2.4]. It holds the stop as in a window of the auto focus step (5.4.1, "The caller"): it
  answers the next `begin` with `False` and kills nothing. The session then raises `Stopped`, closes its camera group
  with the close of the product, which restores each camera, sends the close facts and ends. The end is clean, so
  phase G opens no camera and the close facts give the cleanup rows (8.3). The check that ended keeps its row; each
  other check that did not end is `not-run` `cancelled`. The hold shares the limit of a window: the stop applies at
  `closing` (then the close rule below) or at `FOCUS_RESTORE_LIMIT_S` (23 s) from the cause, whichever comes first.
  One limit serves a window and this hold together, so it never starts again. At the limit the fallback is the
  `grace` stop of a time-out (9.3.1 rule 10); then the stop is not clean, and phase G and N2 apply as before.
  - The time to the next `begin`: none in the rows of the detection and the ready checks; about 1 to 3 s in the open
    (at most the start, `SETTLE_LIMIT_S` 20 s and `HASH_WAIT_S` 6 s, so a camera that does not get ready can reach
    the fallback); about 2 s in the settings step (at most about 21 s); 4 to 6 s in the take (at most
    `TAKE_START_LIMIT_S` 10 s, the take of 3 s and the stop); as 5.4.1 in the auto focus step. The close of the
    product then takes, measured on 2026-12-16 with the restore and no take: C930e 0.35 to 0.39 s, C922 0.32 to
    0.35 s, a generic camera 0.26 to 0.27 s, the Kiyo Pro 1.0 to 1.3 s, one camera after the other ([ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)).
  - The deadline ends the hold: a cancel holds only while the deadline has not passed. The reason of a stop is the
    cancel when one is set (`stops.cause()` comes first). Thus a budget end with no cancel is `over-budget` and a
    kill; a cancel at the same moment or later is `cancelled` with no hold and a `grace` stop; a cancel during a
    held budget stop in the close is `cancelled` and a `grace` stop at the close limit; a hold that the deadline
    passes applies at once with `grace`. Quick can thus pass its bound below by `GRACE_S`, only when a cancel came.
  - One product call can still run between the cancel and the close: the apply of the take step that takes a camera
    that is not `ready` out of the group (`take_step` of `session.py`), before the `begin` of the take. It is a close
    of the product of those cameras only, with their restore; the close of the group would close them anyway. It
    writes no control.
  - A typical cancel returns in a few seconds and the close, with no phase G: often faster than the kill of before
    (1 s plus 5 s for each touched camera). A cancel during the mode reads of the detection, with `wedged_out`, adds
    the kill of 2.4: normally less than 0.1 s, at most 6 s.
  - The worst case: the cause read 0.5 s, the hold 23 s, the close limit 5 s + 8 s for each camera, the grace stop
    (`EXIT_LIMIT_S` 5 s, `GRACE_S` 14 s, the kill wait 5 s) and phase G (6.5 s for each camera): 52.5 s + 14.5 s for
    each camera, 96 s for three cameras.
- On a time-out of a session child, the caller first ends the main process of the child only. Its
  camera processes notice the dead server after 10 s [U], finish their files and release the
  cameras. The caller waits for them at most `GRACE_S` (14 s), then kills the rest of the tree. Then phase G runs
  for the cameras that did not hang (8.3), and phase H [U: question 12 of draft 1, "yes"]. A time-out in the window
  of the auto focus step (5.4.1) waits as a cancel does: it adds at most 23 s and the close limit below (5 s + 8 s
  for each camera) before this stop.
- `certify()` returns the finished checks with their results. Each check that did not end is
  `not-run` with `cancelled` [U] [C 2.4].
- Time limits: detection 20 s; the quick part 30 s (4.1); a camera block of `full` 240 s; a group
  take its length plus 30 s; a self-check 40 s; `system:disk` 60 s; the benchmark 45 s; phase G 20 s
  for each camera; a probe child of 10.7: the listing 15 s, a JPEG probe 60 s, a control probe 60 s,
  an endpoint-0 probe 90 s, the device-open probes 20 s each; a probe child of 10.8 30 s with no message, 300 s in
  all and 60 s for its start; the auto focus step of 5.4.1 adds 120 s for each camera of the step to the limit of
  the session child [A, not calibrated]: `_drive` adds 120 s to its deadline one time for each label, at its first
  answer `True` to `begin("<label>:auto-off:af")` [6NQA 1, 8]. A child over its
  limit gives `fail` with `timed-out` [C 2.5].
- The caller compares the deadline at each `begin` of each check, also with no open window of the auto focus step. A
  deadline that passed refuses the `begin`: the check does not start. With no open window, the time-out applies at
  once. In a window, the caller holds it (5.4.1, "The caller") [6NQA 8].
- A check that cannot start because the time limit of the level was used up is `not-run` with the
  common code `over-budget` [C 5.3].
- The bound of the call [U] [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md). The budget of quick starts at the call, so it holds the detection: the
  detection ends at its limit of 20 s or at the end of the budget, whichever comes first. After the budget, the
  call can still take phase G (at most 5 s and about 1.5 s to start and end the child, for each touched camera
  that is opened again), the wait for the end of the session child (`EXIT_LIMIT_S`, 5 s) and, with `wedged_out`, the
  kill of a detection that still reads modes (2.4): at most 5 s for the kill and `DRAIN_S` (1 s), normally less than
  0.1 s. Thus `certify("quick")` returns within 30 s + N x 6.5 s + 11 s, which is about 61 s for three cameras. After a crash or a time-out the
  wait of 14 s of the camera processes and 20 s for each camera in phase G apply: about 114 s for three cameras.
  These sums do not include the collect of an ended child (2.1.1 rule 3): at most 1 s more for each stop and for each
  phase G child, only when the exit code does not come.
- The git read of a source checkout (3.5.16) comes after the run, in `_report`, outside the budget. It adds at most
  11 s to each bound above: a deadline of 10 s and about 1 s to kill the process tree of git. After a cancel or an
  abandon, certify does not read git [A, QW2Z].
- The auto focus step of 5.4.1 is never cut in its window, from the answer `True` to
  `begin("<label>:auto-off:af")`, just before the write of step 2, to the fact `("focus", (label, "on"))` [U Q1469,
  Q1477, Q1478; ADR-C8GP]. A cancel, an abandon, a Ctrl-C
  through a handler of the caller, or the time-out of `full` in a window does not set the stop at once. The caller
  holds it as after `closing`, answers each `begin` with `False` with no kill, and keeps the `done` rows. The
  session runs step 5 and then the close of its group. A time-out applies when the window ends with no refused
  `begin` (a cancel or an abandon stays held after it, as the bullet of a cancel above says), at `closing` (then
  the close rule below), or at `FOCUS_RESTORE_LIMIT_S` (23 s) from the cause (5.4.1,
  "A stop of the run in the step"). A Ctrl-C with no handler cannot wait (9.3.1 rule 9).
- The close of the group is never cut [A]. When the session starts the close of its camera group, it tells the
  caller. From then on the caller applies no budget stop and no cancel kill until the close ended or the close limit
  passed: 5 s + 8 s for each camera, from the bounds of the product close (a join of 3 s, a terminate and 3 s, a
  kill and 2 s, one camera process after the other). A stop that came in the close stays a stop for the report.
- The bound above assumes that each process ends when it is killed. A process in a driver call that does not
  return can add about 29 s (the waits of the kill, the grace and the exit). The worst case for three cameras is
  then about 79 s.
- The grace stop (`GRACE_S`, 14 s [U CR32, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)]) at a time-out, at the fallback of a cancel and at the other
  `grace` stops. A camera process sees the dead server up to 10 s after the kill (the heartbeat limit), then needs at
  most one more pass in a stall read (2 s), then its close with the restore: for the Kiyo Pro 1.0 to 1.3 s, measured
  on 2026-12-16. That is up to 13.3 s, so 14 s leaves about 0.7 s. A sample read in flight (up to 5 s) or a stuck
  control call (no restore) is not covered. The wait ends as soon as the camera processes end. Phase G then judges
  that camera again.
- The camera processes that the caller did not see [U Q1218,
  [ADR-8V1N](../decisions/entries/8V1N-decisions-of-the-user-certify-ends-unseen-camera-processes-q1218-q1219.md);
  P [ADR-5PZ6](../decisions/entries/5PZ6-choices-of-the-design-of-the-unseen-camera-processes.md)]. The caller
  reads the tree of the session child (`remember()`) at most one time each second. A camera process that starts
  in that interval is not in the tree when the session child ends. Thus on Windows each stop (each mode, also after
  a crash) does a lookup after the end of the main process of the session child. The first stop of a session waits for
  that end on the sentinel of the child, at most 5 s (`EXIT_LIMIT_S`). The wait runs one time for each session,
  not in each of the up to three `stop()` calls. It adds time only when the main process does not end at its kill.
  After the wait, the lookup runs on each system when the main process still lives: the caller did not collect it, so
  the identity rules below stay valid. The lookup adds each found process and its descendants to the tree. Then
  the wait and the kill of that stop apply to them, as to the processes that the caller saw. A camera process that
  ends at its heartbeat limit restores its controls; a killed one does not. The report does not change: each rule
  of 8.3 and 19.2 for a camera after a stop stays. The lookup is not in `remember()` (T-CERT-218 replaces it).
  The lookup catches each of its errors, as `remember()` does: for example an `OSError` of the snapshot, or
  `AccessDenied` or `NoSuchProcess` of `psutil.Process(pid)`. The stop then goes on with the processes that the
  caller saw and those that the lookup found before the error. `stop()` runs in a `finally`: an error of the
  lookup never stops the grace wait, the kill, phase G or the report.
  - Windows: a process keeps the pid of its dead parent as its parent pid [M ADR-5PZ6]. The lookup reads the
    parent pids from one snapshot of the process table (`psutil._ppid_map()`, which `Process.children()` also
    uses). A process is a process of the session child only when each of these is true: (1) its parent pid is the
    pid of the session child; (2) its create time is not before the create time of the session child, which the
    caller reads just after the start; (3) the caller still holds the handle of the session child (its
    `multiprocessing.Process` is not closed). Rule 3 keeps the pid of the session child from reuse. It is a check
    in the code: with a closed `multiprocessing.Process`, the lookup finds nothing. Thus a process that passes
    rules 1 and 2 is a child of this session child, and an older process whose parent had the same pid fails
    rule 2. With no create time from the start, the lookup finds nothing. The caller keeps each found process as a
    `psutil.Process`: its `kill()` and `is_running()` compare the create time again, so the caller does not kill a
    process that got a found pid after the lookup. A known gap: when the system clock steps back between the start
    of the session child and the start of a camera process, rule 2 refuses that process and the lookup misses it.
    This fails safe: a miss, never a wrong kill.
  - Linux and macOS: an orphan goes to pid 1 or to a subreaper when its parent ends [NV]. A lookup by the parent pid
    after the death then finds nothing, so option (b) of Q1218 as worded does not end these processes there.
    Certify does not change on Linux and macOS for such a process [U Q1220, [ADR-Y49B](../decisions/entries/Y49B-decisions-of-the-user-unseen-camera-processes-on-linux-and-macos-q1220.md)]. When the main
    process ended, a stop makes no lookup there: the pid can belong to another process (2.1.1 rule 7). The camera
    process ends at its heartbeat limit, about 10 s after the crash, and holds the camera until then. On Linux and macOS an open file does not stop the delete of the work folder [NV].
- Ctrl+C in a console reaches each process of the console. 9.3.1 gives the rules (rule 9: a caller with no handler).
- The session child ends when its caller dies: it sets the kill flag, closes its camera group (the close restores
  each camera) within 15 s, and ends. Each wait of the child for its caller has a time limit. The caller stops the
  session child also when the progress callable or the cancel object raises an exception that is not an
  `Exception`.

#### 9.3.1 Ctrl-C and the child processes of a run [BRH4]

Status: proposed, built. A camera-safety lane: a design review reads this text before the build, and the review
runs the mutations of rule 16. The owner decided on 2026-12-08 (Q1351, [ADR-BRH4](../decisions/entries/BRH4-ctrl-c-and-the-child-processes-of-a-certify-run.md)): this fix is its own camera-safety lane with
a design review and mutation runs, and it merges before the command `skellycam certify`. Each rule below is a
proposed choice of the agent (ADR-BRH4), except a rule marked [U Qn]: an answer of the owner of 2026-12-08. The tests are T-CERT-248 to T-CERT-261 (section 17).

**The fault today.** A console Ctrl-C (Windows: `CTRL_C_EVENT`; Ctrl-Break: `CTRL_BREAK_EVENT`) reaches each process
that is attached to the console. On Linux and macOS the terminal sends `SIGINT` to each process of the foreground
process group, and a `spawn` child of `multiprocessing` stays in the group of its parent [NV]. The camera processes
ignore `SIGINT` and `SIGBREAK` (`_process_entry_point` of `skellycam/core/ipc/process_management/managed_worker.py`;
the measurement of recorder.md 9.1 item 3 shows that the ignore works on Windows). The other children of a run do not
ignore them. The table gives each process that a run starts, and what a Ctrl-C does to it today:

| Process | Start (file, function) | Camera | A Ctrl-C today |
|---|---|---|---|
| Caller | the process of `certify()` | none | `KeyboardInterrupt`, unless the caller set a handler; the `finally` of `_run` stops the session with `grace`; no report. |
| Detection child | `bounded.in_child` (`skellycam/core/camera/capture/bounded.py`), target `_detect_in_child` (`media_foundation/detect.py`); daemon | activates each camera to read its mode list (`modes=True` in a run) | It ends in the middle of a mode read. The caller gets `process-ended`, and `_detect` gives `detect` `fail` `crashed` when the error comes before it reads the cancel. |
| Quick Sync check child | `bounded.in_child`, target `_check_in_child` (`encoder.py`); daemon | none | It ends; `check_quick_sync` gives `failure` `crashed`; the row `system:quick-sync` can show `crashed` in a cancelled run. |
| Quick Sync rate children | `bounded.in_child`, target `_rate_in_child` (`encoder.py`); daemon | none | The same: `failure` `crashed` on the rate rows (3.6.2). |
| Session child | `_ChildSession` (`session_host.py`), target `_session_child` | holds the camera group | It catches the `KeyboardInterrupt` as a fault, calls `registry.shutdown_all()`, and sends `end` with `KeyboardInterrupt`. When `_drive` reads that `end` before the cancel, the stop is `crashed`: `_blame` gives the running check `not-run` `crashed`, and phase G uses 20 s. |
| Camera processes | `ManagedProcess` in the session child | each opens one camera | ignored (no change) |
| Phase G child | `_recheck` (`phase_g.py`), target `_recheck_child`; also the re-check of the OpenCV block (`opencv_block.py`) | opens one camera and sets its controls | It ends in its open or its set of the controls; `except BaseException` sends `replug`. The camera gets a false `camera-wedged`, and its controls can stay changed. |
| OpenCV probe child | `_ChildProbe` (`opencv_block.py`), target `_opencv_child` | opens one camera and sets a manual exposure (10.8) | It ends; `_opencv_camera` gives `crashed` when it sees the dead child before the cancel: a false `camera-wedged` (2.3), and the close that sets the controls back does not run. |
| `resource_tracker` | `multiprocessing`, on Linux and macOS, for shared memory | none | ignored: it ignores `SIGINT` and `SIGTERM` itself (`_IGNORED_SIGNALS` of `multiprocessing/resource_tracker.py`) |
| `git` | `subprocess.Popen` in `_call` (`source_tree.py`), after the run | none | Windows: `CREATE_NO_WINDOW` gives `git` no console, so it gets no console event [NV]. Linux and macOS: it ends, and `tree_read` is `git-failed`. After a cancel certify does not read git (9.3). |
| `wevtutil` | `usb_disconnects_since` (`camera_group/camera_start_failure.py`), in the session child after a failed start; Windows only | none | It ends; the count is `None`. |
| `ioreg` | `_macos_usb_device` (`device_detection/usb_connection.py`); macOS only | none | It ends; `check=True` raises `CalledProcessError` [NV: the effect on the caller of the USB read]. |

**The rules.**

1. **The children that hold a camera.** The session child (`_session_child`), the phase G child (`_recheck_child`) and
   the OpenCV probe child (`_opencv_child`) ignore `SIGINT` and, on Windows, `SIGBREAK`. The ignore is the first
   statement of the target function: before each import of a capture library, before `_native_capture`, before
   `configure_logging` and before each call of a source or of the source factory.
2. **The bounded children of a certify run [U Q1372].** The children of `bounded.in_child` that a certify run
   starts (the device list of the plan, the detection, the Quick Sync check, the Quick Sync rate) ignore the same
   signals. `in_child` has the flag `ignore_ctrl_c` (default `False`). The module-level function `_child_entry` of
   `bounded.py` is the target of each child of `in_child`: with the flag it sets the ignore, and then it calls the
   target. `detect_media_foundation_cameras`, `check_quick_sync` and `check_quick_sync_rate` pass on the flag of their
   caller (default `False`), and only `run.py` gives `True`. The rule stops only the end
   of a child by the Ctrl-C itself. It does not stop each end in the middle of a mode read: after a cancel, `_detect`
   stops its wait at once (`run.py`) and the daemon detection child goes on. The parent can always stop that child:
   `in_child` kills it when no message comes within `limit_s`, and its `finally` joins it and kills it when it still
   lives (`bounded.py`). When a certify caller ends by a normal exit, `multiprocessing` terminates each daemon child
   at that exit (the command `skellycam certify`).
   **The server [U Q1372].** The detection child of the server does not ignore the signals: a console Ctrl-C ends
   it, as before this lane. The owner decided on 2026-12-09 (Q1372, option a) that only the children of a certify
   run ignore them. The reason: the server ends with the forced `os._exit` (recorder.md 9.1 item 9,
   `skellycam/__main__.py`), so `multiprocessing` does not terminate its children. A detection child that ignored the
   Ctrl-C would be an orphan that can still activate cameras, and a quick restart could activate one camera from two
   processes. This answer replaces Q1365 for the server.
3. **No change** for the camera processes, the `resource_tracker`, `git`, `wevtutil` and `ioreg`. They hold no camera
   or ignore the signal already, and each external call keeps its time limit and its failure value. No new test can
   fail for this rule: it writes no new behaviour. The ignore of the camera processes has its real-interrupt tests in
   `test_second_ctrl_c.py` (recorder.md 9.1), and `git-failed` has its tests in `test_source_tree.py` (3.5.16).
4. **The window.** From the start of a child to the first statement of its target, the default handler applies: the
   interpreter starts, the `spawn` bootstrap imports the main module of the parent again, and the arguments are
   unpickled, which imports the module of the target and the modules of the arguments. In this window the child holds
   no camera and has changed no control. The rules cannot close the window from inside the child. Only the parent
   could close it: on Linux and macOS with an ignored `SIGINT` in the parent while it starts the child, which the
   child keeps [NV]; on Windows with `CREATE_NEW_PROCESS_GROUP`, which `multiprocessing` does not let a caller set,
   and which closes only Ctrl-C: a process of a new group still gets Ctrl-Break. Rule 8 forbids the first. Thus the
   window stays, and rules 5 and 7 make it short and safe [U Q1366]. With held keys through the whole limit,
   a camera is `camera-not-restored`, never `camera-wedged` (rule 7.4).
5. **A child with no message.** When a child of rule 1 or rule 2 ends with no message and the cancel is set, its
   result is `cancelled`: not `crashed`, not `process-ended` and not `camera-wedged`. Each such child sends its first
   message before its first camera call: the session child `begin`, the OpenCV probe child `stage` `open`, the
   detection child `alive` after `com.startup()`, the phase G child `ready` (rule 7); the Quick Sync children touch no
   camera. A child that ended after its first message keeps the result of today, because it can have touched a camera
   that really hung. The Quick Sync check and rate children send one message, their answer, so their `failure`
   `crashed` is an end with no message. The cancel is the cancel at the end of the child: `_quick_sync_rate` stores
   it with the result of each case, so a crash of a case before the cancel keeps its `crashed` rows.
6. **The cancel reaches the children only through the caller.** The caller reads `cancel` and `abandon` (C 2.4, 9.3)
   and stops a child as today: `kill_tree` of the session child or of the probe child, a refused `begin`, the end of a
   wait of `bounded.in_child`. The caller sends no signal to a child, and no child reads a signal for a stop. `SIGTERM`
   keeps its rules: the camera processes set their shutdown flag (`managed_worker.py`), and each other child ends.
7. **Phase G.** These rules apply to `_recheck`, in phase G and in the re-check of the OpenCV block:
   1. The child targets of rule 1 are in a light module, `skellycam/core/certify/children.py`. At its top level it
      imports only the standard library. The arguments of each child are plain data (`dict`, `tuple`, `str`, `int`,
      `float`, `bool`, `None`) and the source factory (`None` in the product). The child builds `CameraConfig` and
      `CaptureRequest` after the ignore. Thus the window holds only the start of the interpreter and the import of the
      package `skellycam` and of the main module of the parent. One measurement on the system of the author (Windows,
      Python 3.13.18, one run): `import skellycam` took 0.28 s; with `skellycam.core.certify.run` (and `cv2`) it took
      0.77 s. The test T-CERT-260 checks the imported modules, not a time.
   2. The phase G child sends `ready` after the ignore and before its first call of the source factory.
   3. The caller starts a new child for the camera only when the sentinel of the old child shows its end and no
      `ready` came from it. It never starts a child again after a time-out of a wait.
   4. The limit of the camera (5 s after a cancel, 20 s after a crash or a time-out, 8.3) holds for all its children
      together. At the limit the caller kills a child that still lives. When no child sent `ready`, the result is
      `not-restored` (`camera-not-restored` with its notice), never `replug`. When a child sent `ready` and gave no
      answer, the result is `replug`, as today: it touched the camera, and the camera can be wedged. After an
      answer the caller waits 1 s (`ANSWER_END_S`) for the end of the child, and then kills it when it still lives:
      the child is not a daemon, so the exit of the caller would wait for it with no limit.
   5. What holds: after a cancel, each camera that phase G may open (8.3) gets a restore within its limit, and a
      Ctrl-C cannot end a phase G child after its `ready`. A person who presses Ctrl-C again and again can keep each
      new child in the window until the limit ends. That camera then gets `camera-not-restored` and its notice, never
      a false `camera-wedged`.
8. **The caller process.** `certify()` and `certify_plan()` never change the signal handling of the process that
   calls them: no `signal.signal` call in the code that runs in that process. They can run in a thread that is not
   the main thread, where `signal.signal` raises `ValueError`. A caller that wants Ctrl-C as a cancel sets its own
   handler and gives the event as `cancel`, for example the command `skellycam certify`. A library caller such as
   FreeMoCap keeps its own handling: it runs certify in its own child (`quick_check.py` of freemocap).
9. **A caller with no handler.** The Ctrl-C raises `KeyboardInterrupt` in the caller only. Phase G does not run, and
   certify gives no report. For each part of the run:
   1. The session: with rule 1 the session child does not end by itself. The `finally` of `_run` stops it with
      `grace`: it kills the main process of the session child, and the camera processes see the dead server after
      10 s, restore their cameras and end; the caller waits for them at most `GRACE_S` (14 s). A second Ctrl-C ends
      that wait; each camera process still ends at its heartbeat limit and restores its camera, because it ignores
      the signal.
   2. Phase G and the re-check of the OpenCV block: on a `BaseException` in its wait, `_recheck` waits for the child
      up to the rest of the limit of the camera, and only then kills it. Today its `finally` waits 1 s (`join(1.0)`)
      and then calls `kill_tree`, so a child that ignores the signal can die in its set or its read-back of the
      controls. A second Ctrl-C ends that wait. The child is then not killed: it is not a daemon and ignores the
      signal, so it ends by itself, and `multiprocessing` joins it at the exit of the caller.
   3. The OpenCV block: `_opencv_camera` has a `try`/`finally`. With rule 1 the probe child (not a daemon) would
      sweep on, and the exit of the caller would wait for it with no limit, because `multiprocessing` joins each
      non-daemon child at the exit. At an exception the `finally` sends the halt of 10.8 and waits up to `GRACE_S`
      for the end of the child, then kills it [[ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)]. Before this change the `finally` killed the probe at
      once; now a Ctrl-C with no handler gets the halt and up to `GRACE_S`, as a cancel does, so the probe restores
      and closes its camera. The call still raises with no report. A Windows wait that a Ctrl-C with a handler ends gives
      nothing, and the wait goes on to its deadline. A second Ctrl-C with no handler ends that wait with no kill;
      the child has its halt, restores, closes and ends, and `multiprocessing` joins it at the exit of the caller.

   This rule replaces the item "Ctrl+C in a console" of 9.3.
10. **A cancel during a step [U Q1364, Q1369, CR29, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)].** A cancel or an abandon does not kill the session
    tree. `_drive` holds it to the next check boundary, and the session closes its group with the restore of each
    camera (9.3). Only the end of the budget kills the tree (`session.stop("kill")`, contract 2.4). Each other stop of
    `_drive` is a `grace` stop: a time-out, and a held cancel at the limit of 9.3. After a `grace` stop or a kill,
    `_phase_g` never opens a camera that had a step running at the stop (`judged - running` in `_run`; 8.3), so that
    camera can keep its changed controls and gets `camera-not-restored` with its notice. The OpenCV probe gets a halt
    at a cancel and `GRACE_S` to end by itself; only then is it killed (10.8). The command and FreeMoCap behave the
    same. The wait of the caller after a cancel follows the bound of 9.3: `CAMERA_CANCEL_GRACE_SECONDS = 53 + 14.5 * 8`
    (169 s, sized for 8 cameras) in `skellycam/certify_app/quick_check.py`, the copy of FreeMoCap `fdf95892` (FreeMoCap
    ADR-CK2N). At 8 cameras the bound of 9.3 is 52.5 s + 8 x 14.5 s = 168.5 s: the margin is 0.5 s. The sum leaves
    out the collect of an ended child (at most 1 s for each stop and each phase G child, about 9 s at 8 cameras) and
    a process that is stuck in a driver call (9.3). When the wait passes, FreeMoCap does not wait more: `CheckJob.end`
    kills each process under its check child with `psutil` and then ends the check child (`SIGTERM`, then `SIGKILL`),
    and `_end_orphan`, after a death of the backend, kills each child process and exits. Then certify returns no
    report, and a camera process that the kill ends gets no restore: its controls can stay changed until the next
    open by the product. A change of a limit of 9.3 must keep this sum under the wait of FreeMoCap. Request: the skellyspecs contract 2.4 ("It must kill the child process of that check with its process
    tree", and "the running check ... `not-run` `cancelled`") must allow this wait.
11. **Linux and macOS.** Rules 1 to 10 apply with `SIGINT` only; the platform has no `SIGBREAK`. `SIGQUIT` (Ctrl-\)
    keeps its default action in each process [NV]. Each fact of the process group on Linux and macOS is [NV] until the
    POSIX cases of T-CERT-250, T-CERT-251 and T-CERT-254 pass in the CI jobs of these systems. These cases are the
    tests of this rule.
12. **The report.** With the rules, a Ctrl-C with a cancel gives `cancelled` (9.3), not `crashed` and not a false
    `camera-wedged`.
13. **Not covered [NV].** Closing the console window (`CTRL_CLOSE_EVENT`), a logoff and, on Linux and macOS, `SIGHUP`
    and `SIGTERM` to the process group are not covered: each process gets its default exit, with no restore and no
    notice. The server has the same gap. The fix path is the restore record of the camera settings on disk [U Q608]
    (3.6.6). This lane does not cover these cases [U Q1367].
14. **The server, not in scope.** `skellycam/__main__.py` takes Ctrl-C in its main process (recorder.md 9.1), and its
    camera processes ignore it. Its one child of `bounded.in_child` is the detection; the server never calls the
    Quick Sync check or the Quick Sync rate. A Ctrl-C during a detection of the server ends that child, as before
    this lane: the server calls the detection with no flag (rule 2) [U Q1372]. No other rule of this section is for
    the server. T-CERT-248 and T-CERT-257 check that the detection of the server asks for no ignore.
15. **Test safety.** No test opens or activates a real camera.
    1. The console tests (T-CERT-250, T-CERT-251, T-CERT-254, T-CERT-255, T-CERT-256) run a child script. The script
       gives `devices` (fakes), `checks_path`, `evidence_path` and `recording_folder` in a temporary folder of the
       test. Without them a run takes the real `certify.lock` and writes the real `camera_checks.json` (9.5, 2.5).
    2. T-CERT-255 needs `devices=None`, so the script patches `detect.detect_media_foundation_cameras` to a function
       that runs a fake target through `bounded.in_child` and gives fake devices, and `encoder.check_quick_sync` to a
       fake target through `in_child`. The real detection activates each real camera to read its modes.
    3. The systems. The rows `detect` (with a detection) and `system:quick-sync` exist only with the backend
       `media-foundation`: `_detect` gives `not-run` `not-built` on another backend (`run.py`), and
       `system:quick-sync` is in the catalogue of Windows only (3.6.2). Thus T-CERT-255 runs on Windows, and its
       `in_child` case and its unit case run on the three systems. Its Ctrl-Break case runs on Windows only. Each other test runs on the three systems: a Windows case uses
       `CREATE_NEW_CONSOLE` and `GenerateConsoleCtrlEvent`, or `CTRL_BREAK_EVENT` to a new process group, as
       `test_second_ctrl_c.py` does; a Linux or macOS case uses `start_new_session=True` and `os.killpg` with `SIGINT`
       [NV on the system of the author].
    4. The marker. The console tests get a new marker `certify_slow` ("certify tests that send a real console
       interrupt or run longer than 10 s"). No marker of `pyproject.toml` fits: `ring_slow` and `recorder_slow` name
       other subjects, `pace` is a step that does not block on CI, and `capture_local` is left out of CI. The build
       lane adds the line to `markers` of `pyproject.toml`, adds `and not certify_slow` to the quick set of AGENTS.md
       section 3 and to `tools/select_tests.py`, and checks that a CI job runs the marker [NV].
16. **Mutation targets of the review.** Each mutation must make at least one named test fail.

    | Mutation | Test |
    |---|---|
    | M1 to M3: remove the ignore of rule 1 in `_session_child`, `_recheck_child`, `_opencv_child`, one at a time | T-CERT-248, T-CERT-251 (M2), T-CERT-256 (M3) |
    | M4: remove the ignore of rule 2 in `bounded.py` | T-CERT-248, T-CERT-255 |
    | M5: move an ignore after the first call of the source factory, or after `_native_capture` | T-CERT-257 |
    | M6: remove the `SIGBREAK` part (Windows) | T-CERT-248 |
    | M7: remove the new start of rule 7.3 | T-CERT-252 |
    | M8: start again with no limit | T-CERT-252 |
    | M9: send `ready` after the first call of the source factory | T-CERT-252 |
    | M10: add a `signal.signal` call to the caller part (`run.py`, `session_host.py`, `phase_g.py`, `opencv_block.py`, `processes.py`) | T-CERT-253 |
    | M11: give `_recheck` back the `join(1.0)` and the kill on a `BaseException` | T-CERT-258 |
    | M12: remove the `finally` of `_opencv_camera` | T-CERT-259 |
    | M13: remove the cancel test of rule 5 | T-CERT-249 |
    | M14: apply rule 5 also to a child that sent its first message | T-CERT-249 |
    | M15: start again after a time-out of the `ready` wait, not after the sentinel | T-CERT-252 |
    | M16: give `replug` at a limit with no `ready` | T-CERT-252 |
    | M17: import a capture module at the top of `children.py`, or give `CameraConfig` as an argument | T-CERT-260 |
    | M18: send `SIGINT` to a child at a cancel | T-CERT-261 |
    | M19: remove rule 5 from the rate rows (`_quick_sync_rate`) | T-CERT-249 |
    | M20: wait 3600 s, not the rest of the limit, on a `BaseException` in `_recheck` | T-CERT-258 |
    | M21: give the wait of `_poll` the full limit again after an `InterruptedError` | T-CERT-255 |
    | M22: start the child of a stage `quick sync*` without the wrapper of rule 2 | T-CERT-257 |
    | M23: no wait and no kill after the answer of a phase G child | T-CERT-252 |
    | M24 (Q1372, the server): the child of `in_child` ignores with no flag, the detection has the default `True`, or the detection of the server gives the flag | T-CERT-248, T-CERT-257 |
    | M25 (Q1372, certify): a call of `run.py` gives no flag, `encoder.py` does not pass on the flag, or `in_child` does not give the flag to `_child_entry` | T-CERT-248, T-CERT-257 |

**Build plan.** One camera-safety lane on `dom/certify-ctrlc`, after the design review. Its files: `run.py`
(`_recheck`, `_opencv_camera`, the stop rules of rule 5 and the start of the children), the new
`skellycam/core/certify/children.py` (the three targets of rule 1), `bounded.py` (the flag and `_child_entry` of rule
2, the `silent` mark of rule 5 and `_poll`), the flag in `media_foundation/detect.py` and `encoder.py` (rule 2),
the new test file `skellycam/tests/certify/test_certify_ctrl_c.py` and a child script beside it, the marker of rule
15.4 in `pyproject.toml`, AGENTS.md and `tools/select_tests.py`, and the status of this section. The "When to run"
rows of `skellycam/core/**`, of Python product code and of `pyproject.toml` apply. On Windows a console Ctrl-C
ends a wait of the main thread (`multiprocessing.connection.wait`, `Connection.poll`, `Queue.get`) with
`InterruptedError` when the caller has a Python handler, so `_drive`, `_sentinels` (and with it `_RecheckChild`) and
`_poll` of `bounded.py` go on waiting for the rest of their limit; `skellycam.certify_plan()` can call the detection
in that thread.

### 9.4 Privacy and camera names [U, A]

The contract rules 1 to 16 apply [C 6]. In addition:

- Never in the report: a serial number, a device path or symbolic link, a device instance id, a
  location path, a port number or a hub chain, the `camera_id` (a hash of the link, so of the unit), a
  unit id (3.5.10) [U Q595], a host name, a user name, a file name or a folder of a take or of the disk checks, a
  frame, a log line.
- The failure text of the product (cap 12) is mapped to a reason code and never copied.
- `host` [C 3.3]: a field whose value skellycam does not know is left out or `null`. The module report
  has no key two times in one object [C 6 rule 19].
- Each text of the report says "system", never "machine" [U, [ADR-GVC0](../decisions/entries/GVC0-certify-decisions-of-the-user.md) item 3].

**Camera names [U Q596; point 5 withdrawn; the any-language rule U Q628].** The user decided the rule on
2026-11-23. His reason: "we need to know the names of the cameras, so if we find one that does or does not work,
we can tell end-users". He refused a rule for Latin letters only (Q625): "this needs to work for any language,
latin letters only is not sufficient" [U, ADR-63D9]. The rule below works for any script. The parts that he did
not say were choices of the agent ([ADR-M7JC](../decisions/entries/M7JC-choices-of-the-any-language-camera-name-and-the-usb-capability.md));
the user agreed to the rule as written (Q628, [ADR-BG8P](../decisions/entries/BG8P-decision-of-the-user-on-the-any-language-camera-name.md)), so they are marked [U Q628]. The rule uses no language model and no name recognition. It replaces the name cleaning of draft 3
(the steps 1 to 5 of `clean_name`). Each name of a summary item, a `module`, a notice and the plan comes from it.
The first rule that applies gives the name. The rules have the order of the sources of rule 16 of the contract
[C 6] [U Q1428, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]:

1. **A USB id in the list of known cameras**: the name of the list. The entry of the USB id and the product text
   of the model comes before the entry of the USB id alone (3.9 item 3) [P].
2. **A personal-device word** in the firmware product text, after NFKC and case folding: `iPhone`, `iPad`,
   `MacBook`, `iMac`, `Mac`, `FaceTime`, `Continuity`, as a whole word. A word is a run of letters or a run of
   digits, so `Annas-iPhone`, `iPhone15` and a fullwidth `ｉＰｈｏｎｅ` hold the word, and `Primacam` does not hold
   `iMac` [U Q628]. The text is never copied. The name is a fixed class [U Q596; the map U Q628]: `iPad` gives
   `iPad used as camera`; `iPhone` or `Continuity` gives `iPhone used as camera`; `MacBook`, `iMac`, `Mac` or
   `FaceTime` gives `Mac built-in camera`. The words are tested in this order. The word `Mac` is an example word of
   rule 16 of the contract [P, [ADR-SPZ0](../decisions/entries/SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md)].
   This list and these class texts are the documentation of the personal-device words that rule 16 asks for. The
   OpenCV block (10.8) also tests the name of its detection for these words. The native path never reads the
   display name of the OS.
3. **A real USB camera with a USB id that is not in the list**: the product text of the firmware (the iProduct
   string of the device), through the filter below [U Q596, Q628]. The display name of the
   OS is not copied, because a person or the OS can set or translate it [U Q628]. When the firmware text cannot be
   read, or the filter refuses it: `Camera vvvv:pppp`. `details.cameras[].name_usb` holds the filtered text, or
   `null` (3.6.3).
   - Windows: the device property "bus reported device description"
     (`DEVPKEY_Device_BusReportedDeviceDesc`), read with no open of the camera. A check of 2026-11-23 on the four
     lab cameras [M, relayed by the supervisor]: it was readable for all four; it equals the display name for the
     two Logitech cameras; it gives `Razer Kiyo Pro` where the display name is only `USB Video Device`; it gives
     `USB Camera` for the generic camera.
     The property is read on the USB device: for an interface of a composite device (`&MI_` in its instance id),
     on its USB parent [A, [ADR-51AH](../decisions/entries/51AH-choices-of-the-camera-name-filter-lane.md)].
   - Linux: the sysfs file `product` of the USB device: the first folder above the video interface that has
     `idProduct` [NV] [A, 51AH].
   - macOS: the IORegistry property `USB Product Name` of the `IOUSBHostDevice` [NV].
4. **No USB id**: `Camera (no USB id)` [U Q596]. The text of such a camera is never copied. This protects a
   phone or a computer that a person named in any script, for example a Continuity camera. A camera with no USB id
   has no USB product text, so rule 3 never applies to it.

The relay publishes a report before a person of the project reads it [C 4.1, `relay/README.md` of the contract].
The protection is the filter below, and the person who sends the report sees the exact file and gives a clear
"send" [C 4.1]. The contract owner confirmed on 2026-11-23 that the relay keeps a name in any script and that the
format needs no change.

**The filter [U Q596, Q628].** It works on one string, in this order:

1. Normalise with Unicode NFKC.
2. Replace the direction control characters U+200E, U+200F, U+202A to U+202E and U+2066 to U+2069 with a space,
   so that a name cannot reorder the text around it in the Markdown part. Rule 16 of the contract replaces them
   with a space, so `Web<U+202E>cam HD` gives `Web cam HD` [C 6 rule 16; U Q1428,
   [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)].
   The refusals of this step and the tests of steps 8 and 10 read the raw text with these characters removed, not
   replaced, so `some<U+202E>one` still gives the user name `someone` to step 10. The steps 3 to 6 run on two
   forms of the text: the form of rule 16 (each control a space) and the form with each control removed. When the
   two results differ in more than spaces, the result is `Camera vvvv:pppp` [U Q1463, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]. The compare is
   before the cut of step 7, so the cut cannot hide a difference [P, [ADR-SPZ0](../decisions/entries/SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md)]. Else
   the steps 7 to 11 run on both forms, a refusal of either form gives `Camera vvvv:pppp`, and the result is the
   form of rule 16. Rule 2 also tests both forms [P, [ADR-SPZ0](../decisions/entries/SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md)]. Thus
   `Web<U+202E>cam HD` gives `Web cam HD`, but `Anna'<U+202E>s Webcam` and `Cam SN12<U+202E>345678` give
   `Camera vvvv:pppp`, because step 5 or step 6 removes text from one form only. `Logi<U+202E>тех Cam` is refused
   by step 9, and `Annas i<U+202E>Phone` gives `iPhone used as camera` by rule 2. A direction control is almost
   never in a real USB product text, so this refusal costs almost no names. When another character of the
   categories Cf, Cc, Co, Cs or Cn is in that text, the result is `Camera vvvv:pppp`. When a code point with the Unicode property
   `Default_Ignorable_Code_Point` is left, the result is also `Camera vvvv:pppp`, so that an invisible character
   cannot make a name display as the user name and pass step 10 [U Q1203,
   [ADR-4P4M](../decisions/entries/4P4M-decisions-of-the-user-on-the-camera-name-filter-q1202-to-q1205.md)]. The
   standard library has no such property, so the code holds the ranges of `DerivedCoreProperties.txt` of Unicode
   15.1 (the version of `unicodedata` of Python 3.13). Most are Cf or Cn; the rule adds the variation selectors
   U+FE00 to U+FE0F and U+E0100 to U+E01EF, U+034F (CGJ), U+180B to U+180D and U+180F (Mongolian), U+17B4 and
   U+17B5 (Khmer) and the Hangul fillers U+115F, U+1160, U+3164 and U+FFA0 (T-CERT-216).
3. Keep exactly the set that the relay keeps in an issue [C 6 rule 18, the answer of the contract owner]: each
   letter (category L) and each mark (category M, with Mn and Mc, so that Devanagari, Thai and decomposed accents
   keep their characters) and each number (category N) of any script, the space, and `.` `,` `:` `;` `_` `+` `=`
   `(` `)` `'` `%` `/` `?` `·` `-`. Each other character becomes a space. The earlier stricter set (with no `:`
   `/` `;` `=` `%` `?`) is not needed: step 8 refuses each path, URL and email form [U Q628].
4. Join each run of spaces into one space, and remove the spaces at the ends.
5. Remove a possessive head: the text up to and with `'s ` (`Bob's Webcam` gives `Webcam`) [an earlier text of
   C 6 rule 16; rule 16 of 1.11.0 has no such step, and this step stays as a stricter rule (below)]. Before
   step 3, U+2019 (`’`) becomes `'`, so `Anna’s Webcam` also gives `Webcam` [U Q1202,
   [ADR-4P4M](../decisions/entries/4P4M-decisions-of-the-user-on-the-camera-name-filter-q1202-to-q1205.md)]; so does
   U+02BC [A, [ADR-51AH](../decisions/entries/51AH-choices-of-the-camera-name-filter-lane.md)].
6. Remove a group of 8 or more letters and digits that has at least 4 digits (a serial number), and brackets that
   become empty.
7. Cut to at most 60 code points (as Python `len`; the limit of a summary `name` is 80 [C 3.7]). The cut never
   falls between a base character and its marks: it moves back to the start of that base character. Thus a name
   has at most 240 bytes in UTF-8, and at most 720 bytes in the JSON of `json.dumps` with its `\u` escapes [U Q628].
8. Test the result with the ASCII patterns of the contract rules 1, 3, 4, 5, 7, 17 and 20 [C 6]: a path, a PCI
   bus address, a MAC address (also with `-`), an email address, a final extension of a media file, `<`, `](`,
   `]:`, `://`, `www.` (any case), an IPv4 address. On any hit, the result is `Camera vvvv:pppp`. Nothing is
   removed to pass a test. The test also reads the text after step 2, because step 3 turns `<`, `\`, `@` and `~`
   into spaces (T-CERT-94: `Cam <x>` is refused). It also refuses a device path (`/dev/`, `/mnt/`, `/media/`,
   `/Volumes/` and other system folders, any case), a Windows device instance id (`USB\`, `PCI\`, `HID\`, ...,
   `VID_vvvv`) and a location path (`PCIROOT(`, `USBROOT(`, `ACPI(`), which the patterns of the contract do not
   catch (T-CERT-216) [U Q1204,
   [ADR-4P4M](../decisions/entries/4P4M-decisions-of-the-user-on-the-camera-name-filter-q1202-to-q1205.md); the
   list of forms: A, [ADR-51AH](../decisions/entries/51AH-choices-of-the-camera-name-filter-lane.md)].
   After steps 5, 6 and 7 the spaces are joined again and removed at the ends [A,
   [ADR-51AH](../decisions/entries/51AH-choices-of-the-camera-name-filter-lane.md)].
9. A word that mixes letters of two scripts (a spoof, for example a Latin word with one Cyrillic letter) gives
   `Camera vvvv:pppp`. The script of a letter is the first word of its Unicode name in `unicodedata` (`LATIN`,
   `CYRILLIC`, `CJK`, `ARABIC`, ...), so no extra library is needed; digits, marks and signs belong to no script
   [U Q628].
10. The user name and the host name of the run, in any script: both sides get NFKC and case folding. A user name
    or host name of 3 code points or more is refused when it stands anywhere in the raw string or in the result.
    One of 1 or 2 code points is refused only when it is a whole word of the result, so that a short user name
    does not blank real names; in a script with no spaces (for example CJK) a whole word is the whole result [U Q628].
    A refusal gives `Camera vvvv:pppp`.
11. An empty result gives `Camera vvvv:pppp`.

When the filter gives `Camera vvvv:pppp`, `name_usb` is `null`. A name of a person in any script, for example
`Kamera von Jürgen`, can pass the filter. Only the person who sends the report sees it there, in the exact file
[C 4.1]. The firmware text of a USB camera rarely holds such a name, and a camera with no USB id never has its
text copied.

Known limits, not fixed [P, [ADR-SPZ0](../decisions/entries/SPZ0-choices-of-the-camera-name-order-and-plan-total-lane.md)
items 5 and 7b]:

- A text with the word `MAC` for another meaning also gets the class of rule 2: `MAC Address Cam` gives
  `Mac built-in camera`. That is a wrong name, not a leak.
- U+00B4, U+2018, U+2032 and the grave accent used as an apostrophe: step 5 does not remove the possessive.
- A Unicode space that splits a possessive or a serial: step 5 or step 6 does not find it.
- A quick report on Linux or macOS is empty with no reason when the native detection is not built (3.6.1).

**This rule and rule 16 of the contract [U Q1428, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)].**
The rules 1 to 4 have the order of the sources 1 to 4 of rule 16 (skellycertify ADR-PS04). The filter does the
steps of rule 16: NFKC (step 1), a space for each character that is not a letter, a mark, a number, the space or a
character of rule 18 (steps 2 and 3), one space for each run of spaces (step 4) and at most 60 characters (step 7).
These rules of this section are stricter than rule 16. They stay, because none contradicts rule 16 and each one
gives the same text or less text than rule 16 alone: a step removes characters or refuses, and it never adds a
character. When a direction control changes what the steps 3 to 6 remove, the name is `Camera vvvv:pppp`
(step 2). So the name with a control is the name of the text without the control apart from spaces, or the
refusal: it never holds more letters, marks or numbers than either form. The one output with more characters than before Q1428 is a space where a direction
control was, for example `Web cam HD` for `Web<U+202E>cam HD`; rule 16 asks for it. The stricter rules: the possessive head (step 5) and the serial (step 6), because rule 16 says that a camera name
holds no name of a person and the allowed facts of C 6 hold no serial number; the refusals of steps 2, 8, 9 and 10,
which give the name `Camera vvvv:pppp` of source 5 of rule 16; the word list of rule 2, which is longer than the
examples of rule 16. A firmware text that cannot be read or that the filter makes empty gives `Camera vvvv:pppp`
by source 5 of rule 16 ([skellycertify ADR-W2TK](https://github.com/domisjustanumber/skellycertify/blob/c6a0518305bf5b6478a62fdac69b697edcb24fe2/decisions/entries/W2TK-camera-name-when-the-product-text-is-empty.md)).

**The code.** The user decided to build the rule (Q1197,
[ADR-XM55](../decisions/entries/XM55-decision-of-the-user-build-the-camera-name-filter-next.md)). The rest of this
paragraph is [A, [ADR-51AH](../decisions/entries/51AH-choices-of-the-camera-name-filter-lane.md)].
`identity.camera_name` (`skellycam/core/camera/identity.py`) gives each name of a run and a plan, at one place: the
native path and the OpenCV block call it. `identity.firmware_text` reads the firmware text through
`usb_connection.usb_product_text` (Windows, Linux, macOS) with no open of the camera; on Linux and macOS the native
detection is not built, so only the OpenCV block reads it there [NV]. The list of known cameras loads one time in a
process. A missing or damaged list gives no
list names and one log line with no path. The record key of 2.5 is the raw display name, one row for each such name. Not built: `name_usb` and
`details.cameras` (3.6.3, 3.6.7 step 8, T-CERT-95).

**The check of the firmware read (specified, not built) [A,
[ADR-51AH](../decisions/entries/51AH-choices-of-the-camera-name-filter-lane.md)].** The read of rule 3 is not
verified on a camera on any system [NV]: the node of the Windows read (the USB device above an `&MI_` interface),
the sysfs folder on Linux and the `IOUSBHostDevice` on macOS. A `record-only` row `<label>:firmware-text`, one for
each camera with a USB id, both levels, before `<label>:opens`, gives the fact in each report. Its numbers:
`read` (`true` or `false`), `source` (`bus-reported`, `sysfs` or `ioreg`) and, for a USB id of the list of known
cameras, `matches_list` (`true` when the filtered text equals the list name, else `false`; `null` for a USB id not
in the list). The row never holds the text. It opens no camera. It is not in the catalogue of 3.6.2 until it is
built.

**The list of known cameras [U Q596; the path and the form are A; the seed list is U Q627, DBF8 10].** One small data file in the
package:
`skellycam/core/camera/known_cameras.json`.

```json
{"format": 1,
 "cameras": {"046d:085c": {"name": "Logitech C922", "usb3_capable": false},
             "046d:0843": {"name": "Logitech C930e", "usb3_capable": false},
             "1532:0e05": {"name": "Razer Kiyo Pro", "usb3_capable": true}}}
```

- A key is a USB id `vvvv:pppp` in lower-case hex, or `vvvv:pppp|<product text>` (3.9 item 3) [P]. The product text
  of a key must equal its own filtered form and hold no personal-device word, because another text never matches a
  camera. A name passes the filter and has at most 60 characters. The
  optional field `usb3_capable` (`true` or `false`) gives the USB 3 capability of the model for 3.6.13 [U
  Q629]: the seed is the Kiyo Pro `true`, the C922 and the C930e `false` [M, lab data of 2026-11-23,
  relayed]. A test checks the file (T-CERT-100).
- The generic id `4c4a:4a55` has no entry for the USB id alone, because many different cameras share it. A camera
  with such a shared generic id gets the name of rule 3. A pass of one camera with a shared generic id never proves that another
  camera with the same id works.
- A maintainer adds an entry in a pull request, for example from a reviewed report.
- Later work, not in this spec: an optional question to the person, "What make and model is this?" (3.6.14).
- The local record (2.5) keys a camera with no USB id by its raw OS display name, not by `Camera (no USB id)`.
  The record never leaves the system.

### 9.5 Cleanup [A]

- The work folder is `skellycam-certify-<uuid4>/` in `recording_folder`, or in the temporary folder of
  the system. The take, the disk check and the benchmark write only there.
- Certify deletes the work folder at the end, also after a cancel, a crash or a time-out [C 2.5]. A
  folder that does not go gives the cleanup row `delete-work-folder` with `not-deleted`. The stop of the session
  child comes before the delete, and it also ends the camera processes that the caller did not see (9.3). Certify
  does not retry the delete [U Q1218].
- At the start, certify deletes earlier `skellycam-certify-*` folders that hold the marker file
  `.skellycam-certify`. It deletes nothing else.
- One run at a time [U] [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md). A run holds the OS file lock of `certify.lock` beside `camera_checks.json` in the
  skellycam base folder for its whole time. A second run is refused as in 9.7, with `cameras-busy`, and makes no
  work folder. The OS frees the lock when the process ends. Another error of the lock file refuses the run with
  the class name of the error.
- The work folder can outlive a caller that died. It then holds the take, which is a recording of real frames.
  The next run in the same recording folder deletes it (it has the marker file).
- The log files: today the session child gives its camera processes the log folder `logs` in the work folder
  (`SKELLYLOGS_LOG_DIR`), unless the caller set that folder, and the session child itself writes no log file.
  The folder `certify_logs/` of [U Q559] was not built: the log windows of 3.10 item 9 replace it (3.5.11). There
  is no key file of a unit id (3.5.10) [U Q595].
- A record write that fails gives the cleanup row `write-record` with the class name of the error; the report
  still returns [C 2.5].
- The report holds no media and no file name of a take [C 6 rule 7].

### 9.6 Progress before each step [U, A]

The user decided: the progress callback is called with the name of a check before that check starts
[U]. freemocap writes that name to a file for crash reports. Thus:

- Before each check starts, certify calls `progress` with a message whose `step` names that check
  and whose `result` for it is `null` [C 2.3]. This holds for each check, also a computed check and a
  roll-up check of 11.3 [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md). Certify starts the check only after `progress` returns.
- The report of skellycam has no sections, so `step` is `{"section": null, "name": "<check>"}` and
  each item of `checks` has `section` `null` [C 2.3, C 3.4].
- The contract allows at most 10 messages each second [C 2.3]. When a step would start less than
  100 ms after the last message, certify waits until 100 ms have passed [A]. It never drops a
  message before a step.
- If `progress` raises, certify stops calling it and continues the run [C 2.3].
- Each message holds the complete state of the run: each ended check with its full row (20.6 item 2, Q790).
- Decided, not built [U, question 3 of [ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md), 2026-11-21]: the checks that only compute
  from data that the run already has (the JPEG, record and clock checks) share one progress message.
  A quick run then sends about 20 progress messages. Before, a quick run of three cameras sent 63
  messages, and the gap of 100 ms cost about 6 s of the 30 s. When it is built, this rule replaces the
  rule of one message before each computed check.

### 9.7 Cameras busy [U, A, C 2.5]

The app must close its own camera groups before a certify run [U]. When certify finds a camera group
of skellycam open in the calling process (the app state of the skellycam server), it cannot get the
cameras, so it refuses the run [C 2.5 "Cameras in use"]. It opens no camera. It returns the report
with each camera check `not-run` with the common code `cameras-busy`, and `evidence.reasons` holds
`cameras-busy` [C 5.3]. The other checks also do not run: they are `not-run` with `cameras-busy` [A].

One camera that another program holds, while the other cameras work, is not a refused run [C 2.5].
Its checks are `not-run` with `camera-in-use`, and its summary item is `skipped` with `busy` when
each unit of its model is held (3.3). A camera that a skellycam server in another process holds is
such a camera [U Q796]: only the processes of the same camera group are own processes, and the failed open
or, on Windows, the activity monitor finds the holder (20.5).

Replaced on 2026-11-25 (Q796, 20.5): the item "not built: a check for a camera group that another process holds
(review finding 11)" and its `certify.lock` idea. A group of `CameraGroup.create_without_cameras` (20.6 item 3)
does not count as an open group.

### 9.8 Interrupted run [C 2.5, A]

The app or the process of certify can end before the run ends. The report is then written later from
the checks that finished [C 2.5 "Interrupted run"]: the check that ran when the process ended is
`fail` with `crashed`, each other check that did not end is `not-run` with `interrupted`, and
`evidence.reasons` holds `interrupted`.

- freemocap writes each progress message to a file for crash reports [U] (9.6). Thus skellycam puts
  into each item of `checks` of a progress message, after the check ended, also its `reason`, its
  `module` and its `numbers` [A, question 5]. The message then holds each fact that the report needs
  for that check.
- freemocap writes the interrupted module report from the last message: the `step` of that message is
  the check that ran. skellycam gives no other function for this [A].
- The record of checked models gets no row from an interrupted run [A].

## 10. Linux and macOS: certify validates the assumptions of the new native sources

### 10.1 The decision and the state

The user decided: "certify runs to validate assumptions about linux and mac code. Ideally as much real
code is implemented as possible now so a single test run provides as much information as possible and
can be used there and then if the tests pass." [U]

Thus:

- The real native sources for Linux (V4L2 through `ctypes`) and macOS (AVFoundation through PyObjC,
  controls through CoreMediaIO feature controls) are built in the product now. Phase 7 moves up. The
  spec of the sources is [ux] [U]. UVC requests on endpoint 0 run only as a certify check, last in phase P
  (the probes of 10.7) [YR30 5] [ux 4.4.10] [U].
- They are written from what we know and assume: the research suites of
  `research/usb_cameras/suite/linux/` and `suite/macos/` with their runbooks, and the cross-platform
  plan (`research/usb_cameras/docs/xplat_capture_plan.md` §2.5, §2.6). Neither suite has run on
  hardware [P §7].
- Certify tests the product path on all three systems. On Linux and macOS, each assumption of a source
  is a named check whose numbers show **how** it failed, not only that it failed. One run must tell
  which assumption broke [U].
- When a system passes a full run, native capture can be used there at once [U] (11.3).
- The Windows hardware tests T-CAP-92 to T-CAP-98 were planned for Linux and macOS through the OpenCV
  source. With "no OpenCV checks" [U], the checks of this section replace them. Hot-unplug (T-CAP-95)
  is not tested [U]. The one OpenCV block is the rate of each camera alone of 10.8 [U Q1065, Q1066].
- Decided on 2026-11-25 (Q777, [ADR-13BB](../decisions/entries/13BB-decisions-of-the-user-on-the-dark-rule-the-light-data-and-the-phase-7-items.md)):
  the Linux and macOS checks and tests that need the native V4L2 and AVFoundation sources wait for phase 7. They
  are T-CERT-37, 40, 46, 52 to 57, 60, 62 and 63, and the fake layers. Until then they stay `not-built` in the
  report. On Linux and macOS the certify child would today fall back to the OpenCV source; phase 7 fixes this when
  it sets the capture choice of each OS. The checks of section 20 for Linux and macOS land with phase 7 too.

### 10.2 The assumptions as checks

Each check is a camera check `<label>:<name>` or a group or system check, one test each (3.3). Each
check runs when the camera opens, also when another assumption check of that camera failed: a failed
`native-jpeg` check does not stop `clock`, `sequence` or `controls` [A]. Only a failed `opens` stops
the others. "D-n" is a requirement of 10.3. "W" means that the same check also runs on Windows. Each
number that comes straight from the diagnostics has the name of its diagnostics key in [ux 4.6.2]
[A]; a number that certify computes has its own name. [ux] owns the keys and their values.

| Check | Assumption of the source | Pass rule | Numbers (how it failed) | Notes and sources | D |
|---|---|---|---|---|---|
| `<label>:native-jpeg:*` (W) | Linux: the camera gives its own MJPG bytes through `VIDIOC_DQBUF` on mmap buffers, with no re-encode. macOS: AVFoundation hands over the camera's JPEG in a block buffer (`'dmb1'`), not only decoded pixels. | the six checks of 4.4 | `requested_fourcc`, `granted_fourcc`, `granted_w`, `granted_h`, `delivered` (`jpeg`, `decoded`, `none`), `video_settings` (macOS: `nil`, `empty`, `dmb1`, `null`), `bytesused_equals_payload`, `error_flag_frames`, `zero_bytes`, `dqt_sha256`, the numbers of 4.4 | xplat §2.5 item 1, §2.6 G-MJPEG; L-MJPEG, M-MJPEG. One third-party run on macOS saw MJPEG only as decoded `420v`. On macOS the probes of 10.7 try each other way. | D-1, D-3, D-10, D-11 |
| `<label>:clock:base` (W; not planned on Media Foundation, 3.6.1) | The driver time of a frame is on the clock of `arrival_ns` (Linux `CLOCK_MONOTONIC`, the clock of `perf_counter_ns`; macOS host time). | `clock` is the arrival clock; `not-run` with `clock-unknown` when `clock` is `unknown` (the source cannot tell; Media Foundation), with `not-built` when it is null [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md) | `clock` (`monotonic`, `realtime`, `host`, `device`, `unknown`), `tstamp_src` (`soe`, `eof`, `unknown`), `ts_conversion`, `sample_time_kept` | Apple documents only the `synchronizationClock`. | D-2 |
| `<label>:clock:before-arrival` (W) | Each sample time is before its arrival. | `later_than_arrival` is 0 | `later_than_arrival` (`sample_minus_arrival_p5_ms` moves to `near-arrival`, 3.6.2) | — | D-2 |
| `<label>:clock:near-arrival` (W) | Each sample time is near its arrival. | `sample_minus_arrival_p5_ms` is `near_arrival_p5_ms` (-50 ms) or more, not calibrated; `fail` with `sample-too-early` (3.6.6 item 5) [U Q627, MEE1 22]. Before: p95 within 200 ms (cap 4.2), which cannot fail because each value is negative | `sample_minus_arrival_p5_ms`, `sample_minus_arrival_p50_ms`, `jitter_p95_ms` (certify computes it from `frame_log`); `grain_ms` and `sample_minus_arrival_p95_ms` are dropped (Q594, 3.6.2) | Linux: the buffer time is taken at the first payload, in steps of URB completions (up to about 4 ms). Windows: arrival minus sample 0.33 ms (Logitech) and 32 ms (Kiyo Pro) [M hardware_run_3a]. | D-2 |
| `<label>:time-gaps` (Linux, macOS, and W in `full`, only where `sequence_available` is false) | With no sequence number, a lost frame shows as a long interval between arrivals. | `long_intervals` (D-3, intervals over 1.5 periods of the mode rate) does not rise from the start to the stop of the take of 4.5; `fail` with `frame-gaps` [U Q1405, not calibrated] [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md) | `long_intervals`, `drops_reported`, `frames` | The user decided that the sequence check does not block the gate where the source gives no sequence number; the gaps are then judged from the timestamps [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md). | D-3 |
| `<label>:sequence` (W where the driver gives a count) | The driver sequence number counts each frame that the camera sent, so that a drop shows as a gap. | each long interval has a sequence gap; `fail` with `sequence-unreliable`; `not-run` with `no-sequence` | `sequence_available`, `sequence_gaps`, `sequence_lost`, `long_intervals`, `long_intervals_with_seq_gap` (D-3), `discontinuity_flags`, `drops_reported` | Linux `v4l2_buffer.sequence`; macOS `CMIOSampleBufferGetSequenceNumber`. Windows: a dropped C930e frame showed only as a 64 ms gap and the discontinuity flag [M free_run_log §2]. | D-3 |
| `<label>:controls` (W, phase C) | The source lists each control with its range, its route and its scale. | record only | for each control `c` of exposure, gain, focus, white balance, power line: `c_present`, `c_min`, `c_max`, `c_step`, `c_default`, `c_auto_supported`; `exposure_unit`, `control_path` | macOS: the widest supported route wins over the unit [U, ADR-BVK7] [ux 4.4.6, 4.4.10]. | D-4 |
| `<label>:controls:exposure-scale` (W, phase C) | The source maps the skellycam exposure scale to the route. | Time-unit route (`exposure_unit` `log2-s`, `100us`, `seconds`): -7 maps to the expected native value within one step (Linux 100 µs: 78); `fail` with `unit-mapping`. Unitless route (`native`, `ev`, `native-data`): the route gives an ordered range of at least 8 distinct steps; `fail` with `scale-too-short`. `not-run` with `no-manual-exposure` | `exposure_unit` (`log2-s`, `100us`, `seconds`, `native`, `ev`, `native-data`, `none`), `exposure_native_at_m7`, `steps`, `control_path` (`v4l2`, `cmio-native`, `cmio-absolute`, `cmio-native-data`, `avf-lock`, `ep0`, `iam`, `ks`, `none`) | [ux] D-4 owns these values. The image direction is judged by `settings-stick:image-effect` (4.3). | D-4 |
| `<label>:auto-off:ae` (phase D) | Auto exposure can be turned off. | `ae_off_ok`; `fail` with `auto-not-off`; `not-run` with `control-absent` | `ae_off_ok` | xplat §2.6 G-CTRL | D-4 |
| `<label>:auto-off:af` (W, phase F last, 5.4.1) | Auto focus can be turned off at the value that the camera read. | the rule of 5.4.1: `fail` with `auto-not-off` or `readback-differs`; the `not-run` reasons of 5.4.1 | `focus_value`; fail: `readback_auto`, `readback_value` | White balance is read only [cap D43]. Changed on 2026-12-09: the open writes no focus with no focus value in the config ([ADR-GXE9](../decisions/entries/GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md) rule 1), so `af_off_ok` of the open is mostly `null`. The check takes its result from the live write of 5.4.1, not from `af_off_ok` [C8GP 1]. | D-4 |
| `<label>:auto-off:ae-stays` (phase D) | Auto exposure stays off. | `ae_back_on_after_s` is `null`; `fail` with `auto-came-back`; `not-run` with `prior-check-failed` | `ae_back_on_after_s` | The source never sets an absolute value in auto (A-17). | D-4 |
| `<label>:settings-stick:*` (W) | A set value reads back, stays, and changes the image; at each later open the product sets the config value again. | the checks of 4.3 and 5.2 | the numbers of 4.3 | With the restore at each close [U], a value is not expected to stay after a close. Linux 6.16 and later: an idle camera can autosuspend and lose its controls; the product sets them at each open. The read-back can be cached, so the image decides. | D-4 |
| `<label>:modes:granted:<mode>` (W, phases B, C, F) | The listed modes are the modes that the camera delivers. | the granted format, size and rate equal the request; `fail` with `mode-not-granted` | `requested_*`, `granted_*`, `format_changes`, `modes_listed`, `mjpg_sizes` | `S_FMT` changes a size with no error; the Kiyo Pro declares 60 and gives 30. | D-1 |
| `<label>:identity:stable` (W, phase C) | The `camera_id` of the source is the same over two detections. | `fail` with `id-unstable` | `id_stable`, `id_source` (`serial`, `id-path`, `unique-id`, `mf-link`), `has_serial` | macOS: `uniqueID` holds the port. | D-7 |
| `<label>:identity:unique` (W, phase C) | Two cameras of one model have two `camera_id` values. | `fail` with `id-collision`; `not-run` with `one-camera` | `id_unique`, `id_source`, `has_serial` | Linux: by-id names collide for identical cameras with no serial. | D-7 |
| `<label>:timings` (W) | Open, first frame and close times. | record only | 5.5, computed from `t_open_ms`, `t_first_frame_ms`, `t_close_ms` and the other `t_*_ms` keys | L-CYC, M-CYC | D-6 |
| `<label>:in-use` (W, phase F) | A camera that another program holds gives a clear in-use failure at a known call. | 8.2 | `outcome` (`refused`, `shared`, `hung`), `fail_code`, `call` and `busy_call` (the call names of [ux 4.6.3]: `open`, `s-fmt`, `reqbufs`, `streamon`, `session-start`, `first-frame`, `querycap`, `s-parm`, `qbuf`, `dqbuf`, `poll`, `streamoff`, `close`, `s-ext-ctrls`, `g-ext-ctrls`, `add-input`, `lock-config`, `stop-running`, `cmio-set`, `cmio-get`, `activate`, `set-mode`, `read-sample`, `flush`, `shutdown`), `native_code` (a number), `native_domain` (`errno`, `hresult`, `nserror`, `osstatus`, `ioreturn`) | Linux: `EBUSY`, but `S_FMT` sends a PROBE to the camera before it. macOS: two programs can share a camera [NV]; under the rule of 20.2, `shared` fails. | D-5 |
| `group:open` (W) | A USB bandwidth refusal gives a known error. | 4.2 | `refusal_signal` (`error`, `zero-frames`, `low-rate`, `none`), `native_code`, `native_domain`, `call`, the camera that loses | Linux: `ENOSPC` at `STREAMON`, also `EIO`, `ENOMEM`, `EFBIG` (the map of [ux] A-15). macOS: no documented error. | D-5, D-9 |
| `system:camera-access` | The process can open cameras: Linux through the seat ACL or the `video` group; macOS with the camera permission of the app. | `pass`; with no access, each camera is `not-run` with `no-access` or `no-permission`, not `fail` | `access` (`seat-acl`, `video-group`, `root`, `none`), `tcc` (`granted`, `denied`, `restricted`, `not-determined`) | macOS: a process with no permission gets zero frames and no error. The app asks the camera permission before a run; certify shows no dialog [U]. | D-8 |
| `system:video-effects` (macOS) | Which system effects are on. | record only | `center_stage`, `portrait`, `studio_light`, `reactions`, `edge_light` (booleans, `null` when the source cannot read one) | M-FX | D-8 |
| the `group:take` checks, the `records` checks, the rate checks, the exposure sweep (W) | The rest of the product works on the native source. | as in sections 4 to 8 | sections 4 to 8 | T-CAP-92 to 94, 96 to 98 | — |

The endpoint-0 check of draft 2 (`<label>:control-ep0`) is now the probes A5 to A8 of 10.7, owned and
coded by certify [ux 4.4.10, 4.6.4] [U].

### 10.3 Diagnostics that certify reads [A]

The product path can show only what the source reports. Each source gives `diagnostics() -> dict`.
The camera process sends the full dict to the main process, and certify reads it with
`CameraGroupManager.diagnostics()`; the camera status carries only the counter subset [ux 4.2 item 2]. The keys are the keys of [ux 4.6.2], with the IDs
D-1 to D-11 of that table, and the rules of [ux 4.6.1]: fixed keys, `null` when a source cannot fill a
key, no path, no serial, no camera name and no free text. Media Foundation gives the same keys where it
can (parity column of [ux 4.6.2]).

Certify reads these keys. It copies a value into `numbers` only when the value is a number, a boolean,
`null` or a string of the fixed vocabulary of [ux 4.6.2]. It never copies `frame_log` itself: it
computes counts and percentiles from it.

| ID | What certify uses it for |
|---|---|
| D-1 | `native-jpeg`, `modes` |
| D-2 | `clock`, and the timestamp numbers of `records` and `timestamps` |
| D-3 | `sequence`, `native-jpeg` (`error_flag_frames`, `zero_bytes`) |
| D-4 | `controls`, `auto-off`, `settings-stick`, the "before" values and the re-check of phase G (`c_before`, `c_before_auto`) |
| D-5 | The reason of a failed check (`fail_code`), and the call and native code of the failure |
| D-6 | `timings`, `cycles` |
| D-7 | `identity` |
| D-8 | `system:camera-access`, `system:video-effects` |
| D-9 | `system:usb`, `group:open` |
| D-10 | `native-jpeg` (`encoded_by_skellycam`, `decoded_by_skellycam`) |
| D-11 | `native-jpeg` (the hashes after each trigger, compared with the ring slot and the MKV block of the same `source_frame_number`; `dqt_sha256` for the macOS JPEG proof of 10.7) |
| Linux, macOS rows | `system:kernel`; `native-jpeg` (`subtypes`), `clock` (`sync_clock_is_host`) |

Certify also reads `restore_ok` and `restore_failed` (D-4, the result of the restore at the last
close) and `long_intervals` and `long_intervals_with_seq_gap` (D-3). The search count is `exposure_search.count` of the status
[req 1.5].

### 10.4 Probes [U, A]

A probe is allowed only where the product path cannot see the fact [U]. It is named `probe:...` and
is code of certify, not of the product [ux 4.4.10]. GVC0 says that a probe is record-only. With the
rule "one test, one row" [U], each approach probe of 10.7 for one control is its own pass or fail
check; a probe that only lists facts stays `record-only`. No probe counts toward the summary item of
the camera. The user ruled this change of GVC0 [U]
([ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)). Two kinds
exist:

- A **system probe** runs in its own probe child and never opens a camera.
- A **camera probe** (the macOS approach probes of 10.7 and the probes of the alternatives of 10.9) opens one
  camera at a time in its own
  probe child, with the session child of the product closed for that camera. It runs in phase P (2.3), the last
  phase before phase H; a probe that can change or block the camera runs last in phase P (10.7, 10.9) [YR30 5]. It never runs on a camera
  that hung or was marked dead, and the product never uses its result in the same run.

| Probe | Kind | What the product cannot see |
|---|---|---|
| `probe:camera-holders` (Linux) | system | The processes that hold the video nodes before any open (`/proc/*/fd`), as a fixed list `pipewire`, `wireplumber`, `other`. Certify then does not open a held camera, because `S_FMT` sends a PROBE to the camera before it returns `EBUSY`. |
| `probe:<model>:<approach>[:<control>]` (macOS) | camera | The approaches for camera control and for the camera's own JPEG that the product does not use, or that the product may choose for a control (10.7). |
| `probe:<model>:v4l2-*` (Linux), `probe:<model>:<approach>:take` (macOS) | camera | The other buffer methods and time sources of V4L2, and a take through each macOS frame route that works (10.9). |

The kernel facts and the USB alternate setting are diagnostics keys (`kernel`, `usb_alt`
[ux 4.6.2]). Thus draft 3 has `system:kernel` (6.2) and `usb_alt` in `system:usb` in place of the
probes `probe:kernel` and `probe:usb-alt` of draft 2 [A].

### 10.5 A failing native source must not break the run or the system [U, A]

The code of the new sources is unproven. Thus:

- Each camera runs in its own camera process [P §3], and the session child runs the group. A crash in
  `ctypes` or PyObjC ends only that camera process. The product reports "camera process ended (exit
  code n)" (cap 6.6) with the failure code `process-ended` [ux 4.6.3]; certify gives the running
  assumption check `fail` with the common code `crashed` [C 5.3] and `numbers.exit_code`, and goes on
  with the other checks and the other cameras.
- Each call of the source is bounded, as on Windows (cap 6.6). A hang gives `fail` with `hung` and the
  `call` of D-5.
- A Linux process in an uninterruptible kernel wait (`D` state) cannot be killed. Certify then stops
  the wait at its limit, reports `hung` with `numbers.unkillable` true, gives the camera the after-run
  state `replug` (8.3) and returns its report. The process ends when the kernel call returns.
- The detection child is bounded (20 s). A crash there gives `detect` `fail` with `crashed`; the
  self-checks and the system checks still run.
- A camera whose source failed is never opened again in that run (2.3).

### 10.6 Quick on Linux and macOS

Quick on Linux and macOS is the quick of section 4 through the native source (the five groups of
3.4), and also the three `clock` checks and `sequence`, which come from the same frames at no extra
time [A]. Thus quick meets the contract rule that a recording can start [C 2.7 rule 3]. `controls`,
`auto-off`, the other modes, `identity`, the probes of 10.7 and 10.9, the in-use check, the 60 fps checks and the
cycles are in `full`: each can block a device or needs more than the 30 s of 4.1 [C 5.6].

The quick turn-on [J83M 5] [FS8V 3]. On another machine of a system with a `verified` row in the shipped file, a
quick run is the turn-on test of that machine. It adds no check to quick: the named quick turn-on list of 11.3 uses
only checks that quick already has, so quick stays within its 30 s and its `risks` stay empty [C 5.6]. No native
source runs without its exposure control [YR30 6], so the quick list holds `settings-stick:readback` (11.3).

### 10.7 macOS: the approach probes for exposure and for the camera's JPEG [U, A]

The user ruled: on macOS, a certify run tries every approach that might work for exposure control and
for the delivery of the camera's own JPEG, for now. The test is trimmed when a working approach is
found [U] ([ADR-C5BR](../decisions/entries/C5BR-macos-approach-probes-in-certify.md)). The product
uses only the approaches that [ux 4.4.10] allows: for the JPEG `videoSettings = {}`, then
`kCVPixelBufferPixelFormatTypeKey = 'dmb1'`; for exposure, gain and focus a CoreMediaIO feature
control route (A1 `fcnv`, A2 `fcav` or A3 `fcnd`). The user decided: "I want to use the widest/best
supported route for camera control and prefer that over the measurement units for exposure. So if the
method that uses EV is better than the one that uses seconds, I'd take that." [U]
([ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)) Thus the unit
of a route does not decide; the count of models on which it works decides. [ux] owns the choice of
the route in the product. Certify tries each approach as a camera probe (10.4), and the probes of A1
to A3 are the evidence for that choice.

The list of the approaches, their steps, their sources and the approaches rejected without a trial
come from a desk research of 2026-11-20 that the supervisor gave to the agent [NV until a run]. This
section gives the checks. Each control probe is one check for each approach and each control:
`probe:<model>:<approach>:<control>`, with `<control>` one of `exposure`, `gain`, `focus`,
`white-balance`, `power-line`. Each JPEG probe is one check: `probe:<model>:<approach>`. A probe is
`pass` when the approach `works` by the proof rules below, `fail` when it only `appears` to work or
does not work (reason `no-image-effect`, `readback-differs`, `not-camera-jpeg`, `ep0-refused`,
`frame-gap`), and `not-run` when it could not run (`not-applicable`, `no-reference`, `too-dark`,
`too-bright`, `prior-check-failed`, `prior-failure`). `numbers.works` keeps the fact `works`,
`appears` or `no`. The listing `s0-listing` is `record-only`. Each probe check has the `module`
`macOS probes` (3.1) [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md). The user accepts the many rows of the probes that do not pass on a healthy
camera: that module keeps them apart from the checks of the camera model.

**Rules for each probe** [A]:

1. **Once per model.** The probes run for the first camera of each model (USB id and backend) only,
   as the camera blocks of 5.1 [U: one check per model]. The other units get no probe row.
2. **Order.** One camera at a time inside each step. The Kiyo Pro runs last in each step (8.1).
3. **No claim.** A probe never claims a USB interface, never detaches a driver, never seizes a device
   (`USBDeviceOpenSeize`, IOUSBHost `.deviceCapture`), and never changes a system setting.
4. **Restore by the same path.** Before a probe changes a control, it reads the value and the auto
   state ("before"). At its end it writes the "before" value back through the same path that changed
   it, then sets the CoreMediaIO `fcam` and the AVFoundation modes back. Phase R reads the values
   again (2.3, 8.3).
5. **Wedge.** A wedge is no frame for 2 s, a call that does not return in its limit, or a camera that
   is gone. On a wedge, the probe records the diagnostics, marks the camera dead for the rest of the
   run (`prior-failure` for each later check, `camera-wedged` in phase R), and never tries to revive
   it [U: the Kiyo Pro wedge rule].
6. **Records.** For each call: the `OSStatus`, `IOReturn` or `NSError` code as a number with its
   domain (`native_code`, `native_domain`), the call name and the time in ms. The codes
   `kIOReturnNotOpen` (0xe00002cd), `kIOReturnExclusiveAccess` (0xe00002c5),
   `kIOUSBTransactionTimeout` (0xe0004051) and `kIOUSBPipeStalled` (0xe000404f) also get a count of
   their own.
7. **No media in the report.** A probe keeps no frame. The movie file of B5 is a camera recording: it
   is written only in the work folder and deleted at the end of the probe (9.5).

**The proof rule for a control** [A]. A control `works` only when the image changes in the expected
direction: the mean luma of the centre 50 % of the decoded frame rises from the low to the high value
of exposure or gain, when the luma is 10 to 240. The size of the change does not count, because a
route can have a unitless scale [U: the route ruling]; the luma must change more than its noise (the
ratio of the high to the low value at least 1.1 [A, not calibrated]). For a route with a time unit,
the frame rate that falls at 62.5 ms (log2 s = -4) at 30 fps with `CT_AE_PRIORITY` = 1 also proves
it. Focus and white balance are judged by their read-back through the other path and by the
sharpness or the colour ratio moving in the expected direction. A read-back that equals the set value with
no image or frame-rate change is `appears`: CoreMediaIO can return a cached value. Where two paths
exist, the probe also reads the value through the other path (`cmio_after_ep0`: `updated`, `stale`,
`absent`). A luma outside 10 to 240 gives `too-dark` or `too-bright` and no judgement.

**The proof rule for a JPEG** [A]. A JPEG `works` (it is the camera's own) only when the probe has
block buffers that pass proof 1 or proof 2, and, for B1 and B2, also proof 3. A block buffer that
starts with `FF D8` is only `appears`, because Apple's encoder (B4) gives that too.

1. `dqt_sha256` of the first frame, and the set of distinct DQT hashes over 30 frames, equal the
   reference of the same model from a Windows or Linux passthrough run in the evidence file (11.2).
2. No DHT, for a model whose reference frames have no DHT. When a DHT is present but the DQT matches,
   `dht_added_by_os` is true.
3. The DQT differs from both B4 references, and the B4 DQT changes with `AVVideoQualityKey`.
4. Record only: the APP markers and the SOF sampling against the reference; the `VS_COMMIT`
   `GET_CUR` format index (phase F only: it proves the wire format, not the passthrough); the frame
   sizes (`bytes_min`, `bytes_p50`, `bytes_p99`, `bytes_max`).

A model with no reference in the evidence file gets `not-run` with `no-reference` for its JPEG
probes; the fact `appears` stays in `numbers.works`.

**The probes, in run order** [A]:

| Step | Phase | Probe `probe:<model>:...` | What it does | Runs when | Time per model |
|---|---|---|---|---|---|
| 1 | P | `s0-listing` | No stream. The AVFoundation formats and the UVC descriptors from the IORegistry (no open); the codec types of a data output and a movie file output; the CoreMediaIO objects of the device and its streams, with their classes and the `HasProperty` and `IsPropertySettable` flags of each feature property; the supported AVFoundation modes; `respondsToSelector:` for the selectors of A10. | always | 5 s |
| 2 | P | `b3-nil`, `b1-empty`, `b2-dmb1`, `b2-jpeg4cc`, `b2-dmb1-sized`, `b2-chromium`, `b4-apple-jpeg` | The `videoSettings` variants of the data output at 720p30 and at 1080p30, each variant at each size [J83M 10, 11] (B3 is the decoded control; B1 empty; B2 four variants; B4 the Apple JPEG encoder at quality 0.5 and 0.9, the re-encode reference). | the listing found a `'dmb1'` format, else `not-applicable` | 75 s |
| 3 | P | `b5-movie-file` | A movie file output with empty output settings and its file-output delegate, 5 s at 720p30; the delegate samples and the `.mov` samples (`stsd`, `stsz`, `stco`). | as step 2 | 15 s |
| 4 | P | `a9-avf-lock:exposure`, `a10-avf-custom:exposure` | A9: the camera's own auto for at most 2 s, then locked; luma drift over 60 frames; the mode after a restart. A10: only when the listing found an iOS-only selector: one guarded call. A9 is never a product mode [U: exposure rule]. | always; A10 only with a selector | 10 s |
| 5 | P | `a1-cmio-native:<control>`, `a2-cmio-absolute:<control>`, `a3-cmio-native-data:<control>`, `a4-cmio-tune:exposure` | CoreMediaIO feature controls: A1 `fcnv`, A2 `fcna`/`fcav` with the unit `fcun` and `fa2n` at -7, A3 `fcnd` on the `uc**` classes, A4 the one-shot Tune `fctn`. Exposure, gain, focus (sharpness record only), white balance, power line (read only). | each when the listing found its object; A4 only when A1 or A3 gave a manual path | 70 s |
| 6 | P (end) | `b6-cmio-stream` | A CoreMediaIO stream with no AVFoundation session: the MJPEG format description, `CMIOStreamCopyBufferQueue`, `CMIODeviceStartStream`, 3 s, then the stop in a `finally`, then one AVFoundation open and close as a check. | the stream lists an MJPEG format | 10 s |
| 7 | P (after steps 1 to 6 and the takes of 10.9) | `a6-ep0-device:<control>`, `a5-ep0-interface:<control>` | Endpoint-0 UVC class requests with no open: A6 `DeviceRequestTO` on the device plug-in, A5 `ControlRequestTO` on the interface plug-in. First read only (`GET_INFO`, `GET_MIN`, `GET_MAX`, `GET_RES`, `GET_DEF`, `GET_CUR`, 1000 ms timeout, at least 4 ms between requests) and the `VS_COMMIT` `GET_CUR`; then writes of exposure, gain, focus, white balance, power line; then the survival of a value over an AVFoundation mode toggle and a session restart. | always (a write only after its read passed) | 45 s |
| 8 | P (end) | `a7-device-open:exposure` | `USBDeviceOpen` with no seize, one `GET_CUR` and one `SET_CUR` of the same value, `USBDeviceClose`; hold time at most 100 ms. | only when A5 and A6 both failed | 10 s |
| 9 | P (last) | `a8-iousbhost:exposure` | `IOUSBHostDevice` with `options: []`, one `GET_CUR`, destroyed at once. | only when A5 and A6 both failed (as A7) | 10 s |

`b3-nil` (the decoded control) and `b4-apple-jpeg` (the re-encode reference) run no test of their
own: they are `record-only`. Steps 1 to 6 are the safe part. Steps 7 to 9 can change or block the camera, so they run last in
phase P, after the safe probes and after all the gate checks [U] [YR30 5]. Each probe of each step runs:
a prune comes only after the reports of a few machines [J83M 10, 11].

A7 and A8 run only when A5 and A6 both failed, because they are exclusive opens. A8 has no other
condition: it also runs when A7 worked. The user accepted this as the one exception to "every
approach is tried" (item 7 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)).

Numbers for each probe [A]: `works`; the counts and codes of rule 6; for a control probe `set_ok`,
`readback_ok`, `luma_ratio_hi_lo`, `fps_effect`, `survives_restart`, `restore_ok`, `cmio_after_ep0`,
and `max_interval_ms` against the baseline (a probe with a frame gap over 2 times the baseline is
`fail` with `frame-gap`); for a JPEG probe `delivered`, `has_block_buffer`, `has_image_buffer`, `frames`, `fps`,
`soi_eoi_ok`, `strict_decode_ok`, `sof_matches_mode`, `dqt_sha256`, `dqt_distinct`, `dht_present`,
`dht_added_by_os`, `dqt_equals_reference` (or `no-reference`), `dqt_differs_from_apple_q50`,
`dqt_differs_from_apple_q90`, `apple_dqt_changes_with_quality`, the frame sizes, `cpu_pct`. Each
numeric code is a number; each name is a string of a fixed list. No raw bytes and no path.

**Drop rules** [U, A]. "Trimmed once a working one is found" [U]. A drop applies only through a row
that a maintainer accepted into `camera_evidence.json` (11.2): the row of the OS key and the model
gets a field `approaches` with the result of each probe for each control (for example
`"a1-cmio-native:exposure": "pass"`). A local run never drops a probe by itself. Until such a row
exists, each probe of the table runs. The control rows are per control [U: the route ruling]: keep
each route that works on any model; the product prefers the route that works on the most models of
the file; a route is dropped only for a model whose chosen route for that control is proven. With a
row:

| Result in the row | Keep | Drop |
|---|---|---|
| B1 `works` on each tested model | B1 | the B2 variants except `b2-dmb1`, B4, B5, B6 |
| B1 not, `b2-dmb1` `works` | `b2-dmb1` | the other B2 variants unless a model needs one; B5, B6 |
| No data-output variant works, B5 or B6 `works` | the one that works; a spec change of [ux] is then needed | B1, B2 |
| Nothing `works`, and `VS_COMMIT` says MJPEG | the product fallback (decode and re-encode) | B1 to B6 for that OS key; `b2-dmb1` again once for each new macOS major version |
| The MJPEG modes are listed only as `'420v'` | the fallback | B1, B2, B5; B6 only when the stream lists MJPEG |
| A control of a model has a proven route (A1, A2 or A3 `pass`) | each route of that control that passed on any model in the file | for that model and control: the routes that did not pass, and A5 to A8; A6 read only for one more run |
| A control of a model has no proven CoreMediaIO route, and A5 or A6 passes with no frame gap | A6 when both work, else A5 (a probe only; the product does not use endpoint 0 [ux 4.4.10]) | A7, A8 for that model |
| A5 and A6 refused, A7 `works` | A7 waits for a decision of the user (an exclusive open) | A8 |
| No route changes exposure | no Manual and no Auto on macOS for that model [ux 4.5 item 3] | A4, A10 |
| A4 or A10 does nothing | — | A4, A10 |

**Rejected without a trial** [A]: libusb, libuvc, pyuvc and other isochronous streaming (they must
claim the interface or seize the device); `USBInterfaceOpen` before a request; `USBDeviceOpenSeize`;
IOUSBHost `.deviceCapture`; a DriverKit or CoreMediaIO camera extension of our own; a legacy DAL
plug-in; SIP off, a kernel extension or a root daemon; USB packet capture; FFmpeg, OpenCV, GStreamer
and the other libraries that give decoded pixels; OBS `mac-avcapture`; a compiled helper as a
subprocess (the same mechanism as A5); vendor extension units; steering the camera's own auto
(`eroi`, `etgt`, `eint`, `emax`, exposure point of interest; the listing records them only); the
iOS-only `exposureTargetBias` and `activeMaxExposureDuration`; a Mac Catalyst build.

**Time** [A, NV until a run]. Steps 1 to 7 take about 230 s for each model (about 4 min); steps 8 and
9 add about 20 s for each model only when they run. The probes replace the 60 s of the endpoint-0
check of draft 2. Thus a full run on macOS of draft 2 takes about (section 16). These figures leave out the sign-off
checks, the takes and the other blocks of 10.9; from 2026-12-08, 10.9 gives the estimate of a full run (about 47
minutes with four models):

| Models | Full run on macOS |
|---|---|
| 1 | about 10 min (265 s + 340 s for the model) |
| 2 | about 16 min (265 s + 680 s) |
| 4 | about 27 min (265 s + 1360 s) |

This is above the 6 to 11 minutes that the user accepted for a full run [U] for two models or more.
The user accepted the longer macOS full run for now [U] ([ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)).

### 10.8 The rate of each camera alone on the OpenCV source [U Q1065 to Q1076]

The user accepted that the exposure search of the OpenCV source gives no rate verdict and can choose a value at
which the camera is slow ([`camera-requests.md`](camera-requests.md) 1.3c), "but add a certify test for this on
mac and linux" (Q1065). This block of checks is that test
([ADR-V54P](../decisions/entries/V54P-opencv-block-decisions.md); the choices
that the user did not decide are in
[ADR-G770](../decisions/entries/G770-choices-of-the-certify-opencv-rate-lane.md)). It is the one exception to the
rule that certify has no check of the OpenCV source (section 1, 2.1) [U Q1066]. On each OS the block ends when a
native source replaces the OpenCV source there.

What is true today (code at `dom/integration` a677a33bd):

- On Linux and macOS the exposure search does not run. `OpenCVSource.searches` is true only on Windows, and each
  open and each control set of the OpenCV source turns on the auto exposure of the camera (camera-requests.md
  1.7). Thus no search value is chosen there today. The rate risk there is the auto exposure of the camera: the
  start-up check judges it at each open (frames 6 to 90, [`windows-capture.md`](windows-capture.md) 10.1), and
  nothing judges it after the start-up (10.6).
- On Windows with `SKELLYCAM_WINDOWS_CAPTURE=opencv`, the search runs with no rate verdict (1.3c) and can choose a
  slow value: the Kiyo Pro keeps 28.7 fps at -6 [M cap 10.5].

The block answers: alone, does the camera keep its mode rate at its own auto exposure? At each search value, which
rate does it keep? Does the value that the search of 1.3c would choose keep the rate? [U Q1067]

**When it runs [U Q1066, Q1073; changed by U Q1224].** Level `full` only, and only when the caller passes
`opencv_checks=True` (2.4), on Windows, Linux and macOS. By default the block runs on no system, and no check of the
block is in the plan [U Q1224, ADR-V87Y]. No environment variable requests the block, and `SKELLYCAM_WINDOWS_CAPTURE=opencv` alone
does not request it [U Q1224, ADR-V87Y]. On Windows the block runs on the request also with the product on Media Foundation: it
takes the cameras of the detection of the run, and the session uses the native source (2.1) [A, [ADR-5PD7](../decisions/entries/5PD7-choices-of-the-opencv-checks-argument-lane.md)]. In `quick`
the option has no effect (2.4) [A, [ADR-5PD7](../decisions/entries/5PD7-choices-of-the-opencv-checks-argument-lane.md)].

**The check set of `full` [U Q1224, ADR-V87Y; C 2.2].** The rules for the partial-run rule of the contract (C 2.2):

- The check set of level `full` does not include the rows of the block.
- `opencv_checks=True` adds the rows `opencv:detect`, `<label>:opencv-rate:auto`, `<label>:opencv-rate:sweep`,
  `<label>:opencv-rate:chosen` and `<label>:opencv-controls`, and the field `details.opencv`.
- A `full` run without these rows is complete: it is not a partial run, and it has no reason `partial-run`. A `full`
  run with them has no reason `partial-run` either.
- No report field records the option. The rows of the block show whether the block ran.

**Its place in the run [A, G770].** The block runs after the session child ended, so that no other stream of the
run is open. A run that stopped (a cancel, a crash, the end of the time) does not start the block: its rows are
`not-run` with `cancelled` or `over-budget`, else with `prior-check-failed`.

**Cameras that the block does not open [U Q627, Q1084; A, G770].**

- A camera that hung, crashed or was removed in the session is never opened again in the run (2.3). The block
  gives its rows `not-run` `prior-failure`. When the block cannot tell whether an OpenCV camera is the wedged one,
  it does not open it either [U Q1084]. The test of "cannot tell" is [A, G770]: the same `camera_id` decides; with no
  such match, the same USB id as the wedged camera, with each product text (3.9 item 6), or no USB ids counts as
  "cannot tell".
- A camera that stalled in the session (`stalled`: no frame for 2 s) counts as wedged here too, with the same
  matching [A, G770]: a wedge of a Kiyo Pro often shows as a stall, and the block treats its own stall as a wedge.
- With the option `cameras` (2.4), the block takes only a camera that the list names by its label of the block, or
  the same device (`camera_id`) as a native camera that the list names. It never activates a camera that the list
  leaves out [U Q627]. That it also opens no camera that it cannot match for sure is [A, G770].

**The cameras [U Q1074; A].** Linux and macOS: `detect_available_cameras(modes=False)` of the product, in a thread
with the limit of 20 s of the detection (9.3). Windows: the detection of the run. The row `opencv:detect` records
the counts. The label is `cam.opencv.<vid>-<pid>[-<h>].<n>` (3.1 with the backend word `opencv`), so no row of the block
mixes with a row of a native source or with the local record. The block takes the first unit of each model with
USB ids, and each unit with no USB ids, because its model is not known. It leaves out each virtual camera. A camera
of the Kiyo Pro runs last (8.1): the USB id `1532:0e05`, or with no USB ids the words `Kiyo Pro` in its name. The name of a camera follows 9.4. Rule 2 also tests the name of the
detection, so a camera with a personal-device word in that name gets its class text also when it has no USB ids
(rule 2 comes before rule 4), because on macOS the OpenCV detection often gives no USB ids. A USB id of the list
of known cameras still gives the list name first (rule 1) [U Q1428, [ADR-ZP56](../decisions/entries/ZP56-decisions-of-the-user-on-the-camera-name-order-and-the-exact-plan-total-q1428-to-q1430.md)]. Each other camera with no USB ids is
`Camera (no USB id)`. The text itself is never copied.

**Alone, through the product source [U Q1068; A].** One camera at a time, in its own spawn probe child (10.4). The
child uses the product `OpenCVSource` (`open`, `read_frame`, `set_controls`, `close`), the product
`rate_check.measured_rate` and `within_limit`, and `exposure_search.VALUES` and `choose`. The request is
`<base>` of 3.4 at the default `1280x720@30` MJPG, because the OpenCV detection reads no mode list. The reference
rate is the rate that the opened mode reports, else the requested rate (cap 10.1).

**Counts and times [U Q1072; NV].** `s` is `source_frame_number` (the reads of the probe), and `t` is `arrival_ns`
(taken after `retrieve()`, Q1044). The rate is `(s_b - s_a) / (t_b - t_a)`. The probe does no other work between
two reads, so `s` counts each frame that the camera delivers, as at the start-up (cap 10.1). This is [NV] on Linux
(V4L2 with one buffer and the MJPG decode in `retrieve()`) and on macOS (AVFoundation keeps only the newest frame)
until a report gives it. `retrieve_ms_p95` and `interval_max_ms` show a probe that reads too slowly.

- **Auto.** After the open, 90 warm-up frames, then a window of 90 intervals (frames 90 to 180). `startup_fps` is
  the rate of frames 6 to 90, the rule of the start-up check. The brightness is the mean of all values of frame 90.
- **Each search value.** The probe reads the clock and sets the value as a manual exposure. Then it skips 15
  frames that came after that time, takes the brightness of the 10th of them (the measure of camera-requests.md 1.3
  item 2.3), and measures a window of 90 intervals from the 15th. A window ends 8 s after its first frame at the
  latest; the rate then counts the frames that came.
- **No frame for 2 s** is a stall (rule "Wedge" below).

**The set of a manual value [U Q1068; NV].** Windows: the product call `set_controls` with `auto` false and the
value. Linux and macOS: the product source turns the auto exposure on at each set, so the probe sets the manual
value itself on the OpenCV capture of the product source, under the lock of the source:
`CAP_PROP_AUTO_EXPOSURE` 1, then `CAP_PROP_EXPOSURE`. The value of the set:

| OS | `opencv_exposure_unit` | The value for the search value v |
|---|---|---|
| Windows | `log2-s` | v |
| Linux | `100us` | `floor(2^v x 10000 + 0.5)`: 2, 5, 10, 20, 39, 78, 156, 313 for -12 to -5 (camera-requests.md 1.7, ux A-18) |
| macOS | `unknown` | v; the OpenCV backend probably sets no exposure [NV] |

The probe reads the value back. A value whose set returns false, raises, or reads back another value is skipped,
as the search skips it with no range (1.3 item 6). It has no rate and takes no part in the choice.

**The pass rule [U Q1069, Q1070].** `auto` and `chosen` use the limit of the start-up check: `pass` within 3 % of
the reference rate, else `fail` with `rate-low` or `rate-high`. A slow rate in a dim room stays `fail` `rate-low`,
with the brightness in the row: the rule of 4.6 (`too-dark`) does not apply, because "slow in this light" is the
answer of the check [U Q1070]. The sweep is `record-only`. Its question: at which exposures is this camera slow
when it runs alone on this system. Its answer is the evidence for the search on this OS. The block goes when a
native source replaces OpenCV on that OS.

**The controls of each camera [U Q1076, Q1082; A].** Each camera of the block gets the `record-only` row
`<label>:opencv-controls` [U Q1082]. For a camera of the rate rows it comes after `chosen` and before the restore, and
it holds only the controls (the auto numbers are in the `auto` row). A camera whose name gives the class text
`iPhone used as camera` or `iPad used as camera` (9.4 rule 2; on macOS the AVFoundation name through OpenCV is the
only fact that tells it apart [NV]) gets only this row, which then also holds the auto measurement above [U Q1076].
The open of such a camera wakes the phone or the tablet: this is a visible side effect of the run. For each control
of this list the row holds the value that the OpenCV capture reads, whether a change is accepted, and whether the old
value is back:

| Control | Property | The change |
|---|---|---|
| `exposure` | `CAP_PROP_EXPOSURE` | the read value minus 1 |
| `auto_exposure` | `CAP_PROP_AUTO_EXPOSURE` | 1 (manual), or 3 when the read value is 1 |
| `gain` | `CAP_PROP_GAIN` | the read value plus 1 |
| `brightness` | `CAP_PROP_BRIGHTNESS` | the read value plus 1 |
| `fps` | `CAP_PROP_FPS` | 15, or 30 when the read value is 15 |
| `frame_size` | `CAP_PROP_FRAME_WIDTH`, `CAP_PROP_FRAME_HEIGHT` | 640x480, or 1280x720 when the read size is 640x480 |
| `format` | `CAP_PROP_FOURCC` | `MJPG`, or `YUY2` when the read format is `MJPG` |

- The probe changes one control, reads it back, sets the read value again and reads it back, before the next
  control. A change is accepted when the set returns true and the read-back gives the new value.
- A control whose value cannot be read (a read of -1, or of 0 or less for `fps`, `frame_size` and `format`) cannot
  be put back, so the probe does not try it: its `_accepted` and `_restored` are `null`.
- Each change is put back. A value that is not back gives the cleanup row `release:<label>` `camera-not-restored`.
- No rate rule: the row is `record-only`.

**Restore.** At the end, the probe puts the camera on its own auto exposure [U Q1075]. The rest of this paragraph
is [A, G770]. The probe uses the product call `set_controls` with `auto` true: this is the state that the product
leaves on Linux and macOS (camera-requests.md 1.7). On Linux the probe also reads `CAP_PROP_AUTO_EXPOSURE` back
(3). On Windows, after a probe that ended, the caller also runs the re-check of phase G with Media Foundation and
the first "before" values of the session (8.3). A restore that fails gives `camera-not-restored` and its notice.
After a cancel, the caller sends a halt to the probe and waits up to `GRACE_S` for its `end` [U CR34, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)]. The
probe sees the halt at each frame and at each new step except the restore, so no check with camera writes starts
after the cancel. It then restores its own auto exposure, closes the camera and sends `end`. A probe that ended in
this way takes the path of a probe that ended (a probe halted before its first step never opened the camera, so it
gets no re-check): on Windows the re-check with Media Foundation to the first "before"
values, and its codes and the codes of the re-check count as after a normal end, so a camera that is back gets no
row, no notice and no hold. This changes question 6 of X8XE (19.2 item 14) only for such a probe: it ran its own
restore and close, so its state is known. A probe that does not end in the grace (a call that hangs, a crash) is
killed: the camera is not opened again, and the report gives `camera-not-restored` with its notice and holds the
camera (2.4 `wedged_out`); it can stay at a manual exposure until a replug or the next open by the app [U Q1083].

**Wedge, time, error, cancel [A, G770].**

- The probe child sends a message at each step and at least each 10 frames. Its limits: 30 s with no message, 300
  s in all, and 60 s for its start (its imports). A slow camera that keeps sending frames is thus not killed.
- The probe opens the camera one time, with no retry: it sets `open_retries` of the product `OpenCVSource` to 0
  (the default of the product stays 5 retries). A camera that opens but gives no first frame gives `fail`
  `first-frame-timeout`: a wedge.
- No frame for 2 s gives `fail` `stalled`; a call that the source reports as hung gives `fail` `hung`, also in the
  restore after another error; a child over a limit is killed with its process tree and gives `fail` `timed-out`.
  After the controls row, the probe reads one frame within 2 s: no frame is a stall of the controls row, because
  a change of the frame size or the format can break the stream with no hang. Each is a wedge (2.3, 10.7 rule 5): the
  running row gets the failure with `stage` and the search value in `numbers`, the later rows of the camera are
  `not-run` `prior-failure`, the camera gets `camera-wedged` with its notice, it is never opened again, and no
  restore is tried.
- Another error in the probe (for example a `cv2.error`) gives the running row `fail` with the class name of the
  error and `stage` in `numbers`, and the later rows `not-run` `prior-check-failed`. The camera is not wedged, so the
  probe still restores its own auto exposure and closes it, one time: when the close of the normal path raises, the
  restore does not run again, and `camera-not-restored` comes at most one time.
- An open that fails for another cause gives `auto` (or `opencv-controls`) `not-run` `open-failed`, and the other
  rows `not-run` `prior-check-failed`.
- A cancel halts the child, and a child that does not end in `GRACE_S` is killed (Restore above). The running row
  with no result and the rows after it are `not-run` `cancelled`. The worst case of a cancel in the block: the cause
  seen in 0.2 s, `GRACE_S` (14 s), then the kill (its wait 5 s) or the re-check (at most 6.5 s): about 21 s, less
  than the bound 52.5 s + 14.5 s for each camera of 9.3.
- The cleanup row of a camera is `release:<label>` with the label of the block. When the session also had that
  device, the code goes to phase G instead (8.3), which gives one row and one notice with the label of the session
  and never opens the camera again. `camera-wedged` wins over an earlier `camera-not-restored` of that camera, and
  a re-check of 8.3 that gives `replug` gives `camera-wedged`, as in phase G.

**The rows.** Each row has no `module`. Its kind is "no verdict" (3.6.10): it changes no summary item and no gate,
and it writes no row to `camera_checks.json` [U Q1071]; it gives no evidence [C 7.4] [A]. A `fail` row still stands in
the table of the checks that did not pass [C 4.2 part 7].

| Check | Result rule | Numbers |
|---|---|---|
| `opencv:detect` | `record-only`; `fail` `timed-out` or `crashed`; `not-run` `cancelled` | `cameras`, `virtual` |
| `<label>:opencv-rate:auto` | the pass rule above; `not-run` `open-failed`, `prior-failure`, `cancelled` | `measured_fps`, `startup_fps`, `brightness`, `mode_fps`, `granted_w`, `granted_h`, `interval_max_ms`, `retrieve_ms_p95` |
| `<label>:opencv-rate:sweep` | `record-only`; `fail` `stalled`, `hung`, `timed-out` | for each search value v (`m12` for -12): `fps_at_m12`, `brightness_at_m12` (only for a value that was set), `readback_at_m12`; `values_set` |
| `<label>:opencv-rate:chosen` | the pass rule above at the value of `choose()`, with each set value counted as keeping the rate (1.3c); `not-run` `no-manual-exposure` when no value was set, `prior-check-failed`, `prior-failure` | `chosen`, `measured_fps` |
| `<label>:opencv-controls` (each camera) | `record-only`; the failures of a step (Wedge above); `not-run` `prior-check-failed`, `prior-failure`, `cancelled` | for each control `<c>_read`, `<c>_accepted`, `<c>_restored` (`frame_size` has `frame_w_read` and `frame_h_read`); for an iPhone or an iPad also the numbers of `auto` |

`details.opencv` holds `cameras` (`label`, `name`, `device` of each camera of the block), `exposure_unit` and
`limits` (`rate_tolerance` 0.03, `skip_frames` 15, `window_frames` 90, `warm_up_frames` 90, `stall_s` 2,
`window_limit_s` 8, `child_silence_s` 30, `child_total_s` 300).

`<label>:opencv-rate:chosen` measures no new window. Its `measured_fps` is the rate of the chosen value in the
sweep, so that a failed row reads "X fps of Y" (a small exception to C 5.8 rule 6) [A, [ADR-G770](../decisions/entries/G770-choices-of-the-certify-opencv-rate-lane.md) item 8].

**Privacy.** The rows hold numbers and fixed words only. The probe keeps no frame; it reads only the brightness.

**Time [A, NV].** About 40 s for each camera of the rate rows (open 1 to 2 s, auto 6 s, the values 28 to 35 s, the
controls about 1 s, restore and close 1 s), and about 10 s for an iPhone or an iPad. The plan adds 40 s for each camera of the block.

### 10.9 The full run on the machines of the owner: the alternatives [J83M 9 to 11]

The words of the user: "Ensure the full certify test covers everything you need to verify your plan works, tests
alternatives, and provide you with enough information to fix or implement changes." [J83M] The test machines are
the PC of the user in the latest Ubuntu with the four test cameras, and his Apple Silicon Mac. Each machine gets
about two visits. All code, the frames and the controls, exists before the first visit; the second visit tests
the fixes that the first visit asks for [J83M 11] [YR30 6]. Thus one run must return each fact that the developer needs, and a
failed block must not spoil the blocks after it [C 5.6 item 5]. Each fact that no report gives is [NV].

**Before the first visit [J83M 9].** The three sign-off checks of 3.6.4 (`<label>:cycles` and `group:cycles`,
`group:take-30`, and `group:contention` with `group:open`) are built and tested on Windows first. Then
`<model>:gate` and `pipeline:gate` can pass on Linux and macOS, and a full run can prove a system (11.3). The Kiyo
Pro takes part as each other camera, and it runs last in each step [J83M 9]. Its wedge rule stays: on a wedge, the
run records the diagnostics, marks the camera dead and never tries it again (10.7 rule 5).

**The call.** The owner runs `skellycam.certify("full", opencv_checks=True)`. Each other person runs `full` with
the default `opencv_checks=False`: the OpenCV baseline (10.8) stays off for other persons [J83M 10]. The
alternatives of this section run in each `full` run on Linux and macOS, until a spec change removes them [J83M
11]. Each probe runs in each full run of each person, for now: "This may be relaxed later" [YR30 5]. No new option and no new report field is needed [FS8V 4].

**The order.** The phases of 2.3: A, B, C, D, E (with the sign-off checks), F (the risky checks, the cycles
included), G, G2, the OpenCV block of 10.8 after the session child, P (the alternatives below, and on macOS the
endpoint-0 probes of 10.7 last), R (the re-check of each camera that G2 or P touched), H. Phase P runs last, because a probe of an experimental method can wedge a camera
or leave a control changed [C 5.6, "The level of a check" item 5] [YR30 5]. The Kiyo Pro runs last in each step. A
probe that hangs, crashes or wedges a camera after its model passed the gate gives only a fact of the report
[YR30 5]: the item of the model in `details.native` gets `probe_failed` (the probe name and its reason). The model
keeps its pass and its `turn_on`, and it counts for a shipped `verified` row (11.5). Phase R flags the wedged camera
(2.3). The probe row itself stays "no verdict" (rule 2). A model whose gate check hung (`cycles`, `no-hang`) fails its
gate as before (11.3).

**Rules of each alternative probe** [FS8V 4]. These add to the rules of 10.7, which apply here too (once per
model, one camera at a time, no claim, restore by the same path, the wedge, the records, no media):

1. Each probe runs in its own probe child (10.4), with the session of the product closed for that camera. The child
   sends a message at each step, with the stage and the call name. Its limits: 30 s with no message, 120 s in all.
   A child over a limit is killed with its process tree: the probe is `fail` `timed-out`, the camera counts as
   wedged, and the row holds the stage and the call of the last message. A child that ends with no result gives
   `fail` `crashed` with `exit_code`. A child that does not end after the kill (for example a call that waits in
   the kernel) gets `kill_failed` true. Certify does not wait for it: the camera counts as wedged, no other probe
   runs on it, and the run goes on. The model of a probe that is `timed-out` or `crashed`, or whose camera wedged by
   10.7 rule 5, keeps its `turn_on`; the fact goes to `probe_failed` (above) [YR30 5]. The next probe of the next camera starts in a new child.
2. The probe rows have no `module` and change no summary item and no gate ("no verdict", 3.6.10), as the rows of
   10.8. They write no row into the local record (2.5). `numbers.works` keeps `works`, `appears` or `no` (10.7).
3. **The failure facts (b).** A probe or a product check on Linux or macOS that fails writes, when it has a value:
   `stage`, `call` (the call names of [ux 4.6.3]), `native_code`, `native_domain`, `call_ms` (the time of the call
   that failed), and on Linux `ioctl_request` (the request number that the source sent) and `ioctl_size` (the size
   of its struct), on macOS `native_selector` (the CoreMediaIO property code as a number) [ux 4.6.2 D-5]. The
   computed ioctl numbers and struct sizes of [ux A-23] are thus in the report when a call fails.
4. **The facts of each model (b).** In `full` on Linux and macOS, `details.native` holds one item for each model
   that opened: the D-1 granted values, the D-4 values of each control before the open (`c_before`,
   `c_before_auto`) and at the end (`c_value`, `c_auto`), the range of each control, `exposure_unit`,
   `control_path`, the D-6 times of each open (`t_*_ms`, as `p50` and `max`), and the Linux or macOS rows of
   [ux 4.6.2] (`driver`, `driver_version`, the module parameters, `buffers_granted`, `interval_types`; or `macos`,
   `subtypes`, `sync_clock_is_host`). The modes list is `details.cameras[].modes` (3.6.5). The kernel release and
   the OS build are in `host` of the report [C 3.3]. A package fact in `details` needs no change of the contract
   [C 5.5]. `details.native` also holds one item for each model whose open failed, with each field that can be
   read with no stream: on Linux `driver`, `driver_version`, `mjpg_sizes` and `interval_types`; on macOS `macos`,
   `tcc` and `mjpg_sizes`; and the failure code and stage (`fail_code`, `fail_stage`). No value holds a path, a
   serial number or a name (9.4).
5. **The best route (a).** Each probe of a frame route gives the same rate numbers as the product checks:
   `measured_fps`, `interval_p95_ms`, `interval_max_ms`, `long_intervals`, `cpu_pct`, `t_first_frame_ms`, and
   `dqt_equals_product` (the DQT hash of the route equals the hash of the product route of the same model in the
   same run). Thus the developer compares the routes of one model in one report.
6. **The prune (c).** After reports from a few machines, a spec change with a decision entry removes each route
   that is `no` on each model, or that the owner does not want [J83M 11]. A local run never drops a probe.
7. **The code path of the product** [C 5.6 item 3]. Each probe runs the code of the product, not a second
   implementation. The Linux probes use `V4L2Source` and `V4L2System` of [ux 4.3], with the parameters `memory`
   and `buffer_count` of lane L2 [ux 4.15]. The macOS takes give their JPEG to the product recorder. The product
   has no read of the uvcvideo metadata node, so `v4l2-time-sources` conflicts with this item; 11.6 lists it as a
   contract question.
8. **The device classes** [C 5.7, C 5.8 rule 8]. Each probe of this section is an experimental check. Each Linux
   probe of this section runs only on the device class "USB camera on uvcvideo (`v4l2`)".
   `probe:<model>:<approach>:take` runs only on the device class "USB camera on AVFoundation (`avfoundation`)", not
   on an iPhone or an iPad. A camera of another class gets no row of these probes [C 5.8 rule 1].

**Linux: the alternatives [J83M 10].** The memory-mapped route is the product route (A-11 of [ux]): the product
checks of quick and full test it. The probes add the counts of buffers, a second buffer method and each time
source of the driver. All are `full` only, phase P, at `<base>` (720p at 30, MJPG, manual -7).

| Check | What it does | Result | Numbers | Seconds for each model |
|---|---|---|---|---|
| `probe:<model>:v4l2-io-modes` | No stream. `device_caps` of `VIDIOC_QUERYCAP` (`V4L2_CAP_STREAMING`, `V4L2_CAP_READWRITE`), and the `capabilities` field of `VIDIOC_REQBUFS` with `count = 0` for `V4L2_MEMORY_MMAP`, `V4L2_MEMORY_USERPTR` and `V4L2_MEMORY_DMABUF` [NV: the field exists from kernel 4.20]. | `record-only`. Its question: which buffer methods does this driver offer. It goes when the reports of two systems give the same answer for each test model. | `streaming`, `readwrite`, `mmap`, `userptr`, `dmabuf` (booleans or `null`), `reqbufs_caps` (the field as a number) | 2 |
| `probe:<model>:v4l2-mmap-count` | The product route with 2 and with 8 buffers, 10 s each, through `V4L2Source` with `buffer_count` (rule 7) (the product asks for 4, [ux A-11]). | `record-only`. Its question: does the count of buffers change the rate, the gaps or the CPU. It goes when the owner fixes the count. | for each count `n` of 2 and 8: `buffers_granted_b<n>`, `measured_fps_b<n>`, `long_intervals_b<n>`, `replaced_b<n>`, `interval_max_ms_b<n>`, `cpu_pct_b<n>` | 25 |
| `probe:<model>:v4l2-userptr` | The second buffer method: 4 `V4L2_MEMORY_USERPTR` buffers of anonymous `mmap` memory of `sizeimage` bytes, page aligned, 10 s, through `V4L2Source` with `memory` `userptr` (rule 7) [NV: whether uvcvideo accepts USERPTR buffers on these cameras]. | `pass` when it `works`: each frame has SOI and EOI and decodes, `dqt_equals_product` is true, and the rate is within 3 % of the mode rate; `fail` with `not-camera-jpeg`, `rate-low`, `rate-high` or the class name of the error; `not-run` `not-applicable` when `v4l2-io-modes` gives `userptr` false | the numbers of rule 5, `works`, `t_stream_on_ms`, and the failure facts of rule 3 | 15 |
| `probe:<model>:v4l2-time-sources` | 10 s on the product route. For each frame: the buffer time ([ux A-9]), the arrival time, and, when the camera has the uvcvideo metadata node ([ux A-1]), the `ns` and `sof` of its `V4L2_META_FMT_UVC` block and the PTS and SCR of the UVC payload header, read raw. The probe reads the module parameters `clock` and `hwtimestamps`. It never sets them: a change of a module parameter is a non-goal ([ux 1.3]). | `record-only`. Its question: which time source of the driver is nearest to the frame period and to the arrival. It turns into a judged check, or goes, when the owner chooses the time source of the product. | `clock_param`, `hwtimestamps_param`, `meta_node`, `pts_present`, `scr_present`; for each source `s` of `buffer`, `meta_ns`, `pts`: `<s>_minus_arrival_p50_ms`, `<s>_jitter_p95_ms`, `<s>_period_error_ppm` | 15 |

The metadata node and its PTS and SCR are a certify probe only. The probe only reads: it changes no driver and no
setting. The product stays at tier 0 ([ux 1.3]) [YR30 9]. Whether the metadata node streams while the video node
streams is [NV].

**macOS: the alternatives [J83M 10].** Each probe of 10.7 (the A routes and the B routes), all in phase P: steps 1
to 6, then a short take through each frame route that works (below), then steps 7 to 9 last [YR30 5].

| Check | What it does | Result | Numbers | Seconds for each route |
|---|---|---|---|---|
| `probe:<model>:<approach>:take` | For each JPEG probe of 10.7 whose `works` is `works` or `appears` (`b1-empty`, each `b2-*` variant, `b5-movie-file`, `b6-cmio-stream`): a take of 5 s at `<base>`. The probe gives the JPEG of that route to the product recorder (`start_take`, `CameraTakeWriter`, `finish`, 2.2) in the work folder, then checks the files and deletes them (9.5). B3 and B4 have no take: they are the decoded control and the re-encode reference. | `pass` when each frame of the take has a row, each block decodes, and the take rate is within 2 % of the mode rate; `fail` with `missing-rows`, `frame-not-decodable` or `group-rate-off`; `not-run` `prior-check-failed` when its JPEG probe gave `no` | `frames`, `rate`, `decode_failures`, `long_intervals`, `interval_max_ms`, `jpeg_kb_mean` | 10 |

**Both systems: the baseline.** The OpenCV block of 10.8 with `opencv_checks=True` gives the rate of each camera
alone on the OpenCV source on the same machine [J83M 10]. It runs after the session child, as 10.8 says.

**The time budget [J83M 11] [FS8V 8].** J83M 11 allows a full run of 45 minutes on each system. The table is an
estimate for the four test cameras (four models). Each figure is [NV] until the first run:

| Block | Linux (s) | macOS (s) |
|---|---|---|
| The run part of quick and full (quick, detect, the Quick Sync rate rows, the system rows) | 60 | 60 |
| The camera blocks C, D, F and G (section 16: 100 s for each model) | 400 | 400 |
| `<label>:control-read:gaps` (20.9: 60 s for each model) | 240 | 240 |
| The sign-off checks: 30 cycles of each model (about 60 s each), `group:cycles`, `group:take-30`, `group:take-60`, `group:contention`, `group:open` | 400 | 400 |
| `system:disk` and the self-checks of section 7 | 145 | 145 |
| Phase P: Linux 57 s for each model; macOS for each model, steps 1 to 6 of 10.7 (185 s, step 2 at 720p30 and at 1080p30), a take of 10 s for each of up to 7 routes that qualify (70 s), and steps 7 to 9 last (45 s, and 20 s only when A5 and A6 fail) | 230 | 1280 |
| G2, the USB 3 trial of 3.6.13 (about 20 s for each model) | 80 | 80 |
| The OpenCV block of 10.8 (40 s for each camera) | 160 | 160 |
| Phase R: the re-check of each probed camera (2.3; about 10 s for each model, at most 20 s) | 40 | 40 |
| Sum | 1755 s, about 29 min | 2805 s, about 47 min |

The macOS estimate [NV] is over the 45 minutes of J83M 11 by about 2 minutes. This spec does not cut a probe: J83M
10 and 11 ask each probe to run, and the prune follows the first reports (rule 6).

A run with more models takes longer. The contract gives a time limit only for `quick` [C 2.7], so the run does
not stop at 45 minutes: a stop would lose the facts of the blocks after it. The plan gives the estimate in `seconds_estimate`
[C 2.6].

**What one run cannot give.** A fact that needs a setup (a dark room, a plug moved) needs a second opt-in of the
person [C 5.6 item 4], and the run does not ask for it. A fact of a camera that wedged early is missing for the
blocks after the wedge; the Kiyo Pro runs last in each step to keep the other cameras whole.

## 11. Known systems and cameras, and the flow from a report to a release

The user stated the goal: "The goal is for certify reports to feed into that repo. When we have
sufficient evidence to say "yup, native capture works on this OS, or with these cameras" then that
gets bundled into the code build for the next release. Certify should prompt for new OS versions and
cameras it hasn't encountered before." [U]

### 11.1 What the contract has today

- The app sends a report to the relay only after the person chose "send" [C 4.1]. The relay commits it
  to the branch `inbox` of the repository `skellycertify` and opens an issue there. Test mode is on
  now: label `relay-test`, never evidence.
- A reviewer checks the form, the privacy, and the validity [C 7.1]: a SemVer version, a commit of 40
  hex digits in the **public repository of the package** [C 9], a clean tree, a complete run, the kind.
  Then the reviewer commits the file to `reports/` of `skellycertify` and writes the evidence row
  (`review.md`).
- A valid quick module makes the item usable on that system only. Only a valid full module can give a
  reviewed row [C 7.2].
- Accepted evidence lives in the package, as a data file that it ships: "The app reads evidence rows
  only from the packages that it ships with. Each package gives the format of its rows." The model is
  `skellytracker/core/eps/ep_evidence.yaml` of skellytracker: one row for each EP, OS and GPU model,
  `source: maintainer` or `field`, checked by a tool of that repository.
- The key of camera evidence is the camera model (USB VID:PID), the capture backend and the OS [C 7.4].
- skellycam has no row format, no file, no checker and no public repository yet [C 9].

So "that repo" in the words of the user is the public repository of skellycam: the place of the
commits that a report can name, and of the evidence file that a release ships.

### 11.2 The data file [U]

`skellycam/core/camera/camera_evidence.json`, shipped in the package [U]. JSON, because skellycam has
no YAML library and must not add one for this [A]. The app never downloads it.

```json
{
 "schema": 1,
 "systems": [
  {"os": "Windows", "os_key": "11 26H2", "backend": "media-foundation", "state": "verified",
   "source": "maintainer", "reports": ["<report id>"]},
  {"os": "Linux", "os_key": "7.0", "abi": "lp64", "backend": "v4l2", "state": "verified",
   "source": "maintainer", "report_utc": "2026-12-20T18:40:02Z",
   "failing_models": [{"device": "1532:0e05", "check": "rate", "reason": "rate-low"}],
   "reports": ["<report id>"]}
 ],
 "cameras": [
  {"device": "046d:085c", "product": "C922 Pro Stream Webcam", "model": "Logitech C922", "backend": "media-foundation", "os": "Windows",
   "os_key": "11 26H2", "abi": "lp64", "state": "verified", "source": "maintainer", "limits": ["rate-60-at-m7-only"],
   "jpeg_reference": {"dqt_sha256": "<hex>", "dqt_distinct": 1, "dht_present": false},
   "reports": ["<report id>"]},
  {"device": "046d:085c", "product": "C922 Pro Stream Webcam", "model": "Logitech C922", "backend": "avfoundation", "os": "macOS",
   "os_key": "26", "abi": "lp64", "state": "verified", "source": "maintainer",
   "controls": {"exposure": {"cmio-native": "works", "cmio-absolute": "no"},
                "gain": {"cmio-native": "works"},
                "focus": {"cmio-native": "no"}},
   "not_passed": [{"check": "control:focus", "result": "fail", "reason": "readback-differs"}],
   "approaches": {"b1-empty": "pass", "a1-cmio-native:exposure": "pass", "a2-cmio-absolute:exposure": "fail",
                  "a1-cmio-native:gain": "pass", "a6-ep0-device:exposure": "pass"},
   "reports": ["<report id>"]},
  {"device": "1532:0e05", "product": "Razer Kiyo Pro", "model": "Razer Kiyo Pro", "backend": "media-foundation", "os": "Windows",
   "os_key": "11 26H2", "abi": "lp64", "state": "verified", "source": "maintainer", "limits": ["rate-60-not-delivered", "wedge-risk", "name-generic"],
   "reports": ["<report id>"]},
  {"device": "4c4a:4a55", "product": "USB Composite Device", "model": "USB Camera", "backend": "media-foundation", "os": "Windows",
   "os_key": "11 26H2", "abi": "lp64", "state": "known-bad", "source": "maintainer", "limits": ["rate-below-declared"], "reports": ["<report id>"]}
 ]
}
```

- `state`: `verified`, `known-bad`; for a `systems` row of Linux or macOS also `no-model-passed` (11.3, 11.5). A key with no row is `unknown`.
- A `systems` row of Linux or macOS [J83M 5, 6] [FS8V 2]: its key is (`os_key`, `abi`, `backend`). `verified`: a full
  run of the owner proved the system (11.5). `report_utc`: the end time of that report, UTC; a `known-bad` camera row
  of Linux or macOS has it too. `failing_models`: one item for each model that failed the turn-on of 11.3 in that
  report, with the first required check that did not pass (`details.gates`, without the label) and its reason [J83M 7] [YR30 5]. A listed model still gets its try at an open on each machine; the UI shows that it
  failed the camera check ([ux 4.9]) [FS8V 1]. The list never makes a system `off`. A `camera` row
  of Linux or macOS no longer turns a model on: it keeps the routes of each control, the JPEG reference, the probe
  results and the limits of the model.
- `abi`: `lp64` or `ilp32`, beside the OS key [ux 4.6.4, A-23]. Each key of this file and of the
  local record (2.5) holds it.
- `product`: optional on a `cameras` row: the product text of the model (3.9). A row with no `product` has the
  product `null`. The product texts of the example are real
  ([ADR-PAV7](../decisions/entries/PAV7-choices-of-the-camera-model-by-usb-id-and-product-text.md) gives the
  measurement) [M].
  - A `verified` row applies only to the exact model: a row with no `product` applies only to a model with no
    product text [U Q1552].
  - A `known-bad` row with no `product` applies to each camera of the USB id [U Q1552]. It applies also when another
    row has the exact text and the state `verified`, because the answer names every camera of the id and a false
    warning is the safe side [P]. To limit a `known-bad` row to one model, give the row a `product`.
  - The limit `wedge-risk` of a row with no `product` applies to each camera of the USB id in the same way, whatever
    the state of the row [U Q1552]. A row with a `product` does not cover a unit whose text cannot be read. No code
    reads `limits` today: the code that shows them must obey this rule.
- `jpeg_reference`: the DQT hash, the count of distinct DQT hashes and the DHT flag of the model (USB
  VID:PID) from a Windows or Linux passthrough run. The macOS JPEG proof of 10.7 compares with it.
  [ux] keys the reference by VID:PID with no `bcdDevice` [ux 4.6.4 item 10] [cross-spec review C14].
- `controls`: for each of exposure, gain and focus, the result of each route that was tried, keyed by
  its `control_path` value of 10.2 (`works`, `unproven`, `no`), as in the local row (2.5); a control
  whose routes are all `no` is absent in the UI [U].
- `not_passed`: for a row that comes from a `partial` item [C 7.2], each check of the item that did
  not pass, as `check` (the check name without the label of the unit), `result` and `reason`. The
  form is the rule of skellycam that [C 7.2] asks for (skellycertify ADR-T191).
- `approaches`: for a macOS row, the result of each probe of 10.7 for each control (`pass`, `fail`,
  `not-run`). Only this field trims the probes (the drop rules of 10.7).
- `os_key`: Windows: the release of `platform.release()` (`os.release` of the report: `11` on a client,
  `2025Server` on Windows Server 2025), a space and the feature version `DisplayVersion` of the registry
  (`unknown` when it cannot be read): `11 26H2`, `2025Server 24H2`. A server key thus differs from the client key
  of the same feature version ([ADR-DC43](../decisions/entries/DC43-choices-of-fix-lane-5.md) item 4); macOS: the major
  version (`26`); Linux: the kernel major and minor version (`7.0`), because `uvcvideo` changes by
  kernel.
- `limits`: fixed codes, each with one sentence in `skellycam/REASON_CODES.md`, for example
  `rate-60-not-delivered`, `rate-60-at-m7-only`, `rate-below-declared`, `cliff-m6`, `wedge-risk`,
  `name-generic`, `no-native-jpeg`, `settings-revert`.
- `reports`: the report ids [C 3.1] in `reports/` of `skellycertify`.
- A tool `tools/check_camera_evidence.py` refuses a row with a missing or wrong field, as the checker
  of skellytracker does.

### 11.3 How the product uses it [U]

- Detection gives each camera a field `evidence`: `verified`, `known-bad` or `unknown`, and the status
  gives `system_evidence` for the OS key and the backend. On Linux and macOS the camera field is null while the
  source of the machine is OpenCV, because the detection is then the OpenCV detection of today [ux 4.2 item 7].
- Windows: native capture is the only path after phase 3 (no fallback, cap 14.2). An `unknown` camera
  works as any camera; the UI shows "Not verified yet: run the camera check and send the report". A
  `known-bad` camera shows its limits as fixed texts (for example "This camera declares 60 fps and
  delivers 30").
- Linux and macOS: "when a system passes, native capture can be used there at once" [U]. Changed on
  2026-12-08 [J83M 4 to 8]: native capture turns on for a system, never for one camera model [J83M 6]. This
  replaces rule 1 of [ADR-F2KY](../decisions/entries/F2KY-rulings-of-the-user-after-the-third-consistency-check.md)
  (the turn-on for each camera model). A system is the OS key of 11.2 (the kernel major and minor version on Linux,
  the major version on macOS) with the ABI and the backend. A new OS version is a new key, and the system is
  unchecked again [J83M 6]. No system is on in advance: each system uses the OpenCV source until a certify report of
  that system passes [J83M 4]. [ux 4.9] gives the state of a system, the source of the cameras and what a camera
  failure does.
  - **One step [YR30 6].** A row that turns a system on proves the frames and the controls together. No native
    source runs without its exposure control.
  - **The system checks [YR30 1].** This one list gives the `turn_on` of the `pipeline` row (2.5). Quick and full:
    `detect`, `system:recording-space`, `group:take:finished`, `group:take:rate`. Full only:
    `group:take-30:finished`, `group:take-30:rate`, `group:contention`, `group:open`, `group:cycles`,
    `group:restore-after-kill`, `system:disk`. A check of the list counts only when the rule of 3.6.10 gives its row
    the `module` of the system or of the pipeline. When that rule gives the row to a model (a camera caused it), the
    row counts against that model, not against the system. A check of the list with no code (3.6.1) is left out
    until it is built. `pipeline:gate` is not a system check. In quick, which has no `pipeline:gate`, the `turn_on`
    of the `pipeline` row is also `fail` when a check of the quick list fails and the rule of 3.6.10 gives its row
    the `module` of the pipeline (a records, clock or native-jpeg failure on each model). The turn-on of a model, in
    quick and in full, reads only the rows whose `module` is that model.
  - **The exposure part [YR30 6].** In full, `<label>:exposure:<base>:readback`; in quick,
    `<label>:settings-stick:readback`. `pass` gives `pass`. A model with no manual exposure route (the check is
    `not-run` with `no-manual-exposure`, or each exposure route in `controls` is `no`) gives `fail`, because no
    native source runs without its exposure control. Each other `not-run` gives `not-run`. 2.5 and [ux 4.9] use
    this definition.
  - **The turn-on of a model.** In full: `<model>:gate` and the exposure part. In quick: the camera checks of the
    quick list and the exposure part. `pass` when each is `pass`; `fail` when one is `fail`; else `not-run`. A probe of
    phase P never changes it (10.9) [YR30 5].
  - **The full turn-on [J83M 5, 7] [YR30 1].** A `full` run passes for its system when the `pipeline` row has
    `turn_on` `pass`, `pipeline:gate` is `pass`, and at least one model has `turn_on` `pass`. A model with `fail`
    failed the camera check on this machine; it still gets its try at an open ([ux 4.9]). A model
    with `not-run` (for example a unit with `blocked_by`, a cancel) has no result. A full run whose system checks
    pass but whose `pipeline:gate` is `fail` turns the system `off` (`failed-locally`) until a full run passes
    [YR30 8]. On a machine of the owner, the report gives the shipped row (11.5). On each machine the run writes the local rows (2.5).
  - **No model passed [YR30 1].** A run whose system checks pass, but in which no model passes, turns the system
    `off` with the reason `no-model-passed` (after a full run, `pipeline:gate` is `pass`): native capture does not work there at all, so the product uses its OpenCV capture of today
    ([ux 4.9]). After a quick run, a passing model of an earlier run of this machine keeps the system on. After a
    full run, a later full run that passes turns the system on again [YR30 8]; so does a quick pass of a model that
    the full run did not include, on a system with a `verified` row [YR30 1]. The app says that no tested
    camera passed and asks for the report.
  - **The quick turn-on [J83M 5] [FS8V 3].** On a machine whose system has a `verified` row in the shipped file, a
    `quick` run turns the system on when the `pipeline` row has `turn_on` `pass` and the machine has a passing
    model ([ux 4.9]). A system with no `verified` row needs a full run first: there a quick pass turns nothing on
    [J83M 5]. A quick run never overrules a full run [YR30 8]: a model that failed the turn-on of a full run, and a
    system that a full run turned off, return only by a later full run that passes. The one exception is the quick
    pass of a model that a failed full run did not include, on a system with a `verified` row [YR30 1].
  - **The quick list.** The system checks of quick (above). The camera checks `opens`, `rate`,
    `modes:granted:<base>`, `native-jpeg:format`, `native-jpeg:valid`, `records:rows-complete`,
    `records:blocks-decode`, `records:mkv-opens`, `live-at-close`, `clock:before-arrival`, `clock:near-arrival`,
    `clock:base` (except `not-run` `clock-unknown`), and `sequence` or `time-gaps` (the one that judges, 3.6.1). A
    check of the list with no code (3.6.1) is left out of the list until it is built. The gain and focus checks are
    not in the list: a failed gain or focus does not block [U]. A check of the list that is `not-run` gives
    `turn_on` `not-run`, never `fail`.
  - **A judged result stays [FS8V 2].** A row with `turn_on` `not-run` never replaces a judged `turn_on` (`pass` or
    `fail`) of the same key. Certify then writes the new row with the older `turn_on` and its `turn_on_utc`. The
    selection reads only judged rows, and it compares `turn_on_utc` across the levels. Thus a cancelled or blocked
    run, a quick run that is too dark, and a quick run whose models are `skipped` `reviewed` change no turn-on
    result.
  - **A model that no report covers** uses the native source at once on a system that is on [J83M 8].
  - **A later failure [J83M 4] [YR30 1, 2].** Only a failed system check, a run with no passing model, and a
    `known-bad` row of a release turn the system off. A camera that fails in the app never changes the source of
    another camera ([ux 4.9]). The product shows the message of [ux 4.9].
- **The gate** [U] ([ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)).
  The gate of a model on Linux and macOS is a fixed list of named checks of a `full` run at the base mode only
  (`<base>`, 720p at 30) [U]. Since 2026-12-08 it decides whether a model passes or fails in a full run, and one
  model that passes turns the system on (above) [J83M 7]. The summary item plays no part.
  Failed gain and focus checks do not block: the control is then absent in the UI [U]. The auto focus step (5.4.1)
  has these exceptions. A hang at a focus write gives the row `fail` `hung`, and it fails `<model>:gate:no-hang` [U
  Q1470,
  [ADR-YTK3](../decisions/entries/YTK3-decisions-of-the-user-on-the-certify-auto-focus-check-q1468-to-q1471.md)].
  A crash or a stall in the step also fails `<model>:gate:no-hang`, by B1 and `HANG_REASONS` (3.6.1) [U Q627, MEE1
  2]. A removal does not fail it [U Q627, MEE1 2]. A give-up of the product (`open-failed`) and a `timed-out` of
  certify in the step do not fail it, as in each other check [U Q1479; ADR-C8GP]. Since 2026-12-08 the
  exposure read-back is part of the turn-on of a model (above) [YR30 6]. Each
  gate step is a roll-up check of the model [C 3.4], `<model>:gate:<step>`, with `module` = the model
  name. It runs no test of its own. It is `pass` only when each check that it requires is `pass` for
  each unit of the model that ran:

  | Roll-up check | Requires (at `<base>`) |
  |---|---|
  | `<model>:gate:opens` | `<label>:opens` |
  | `<model>:gate:mode` | `<label>:modes:granted:<base>` |
  | `<model>:gate:rate` | `<label>:rate` |
  | `<model>:gate:native-jpeg` | each `<label>:native-jpeg:*` check |
  | `<model>:gate:timestamps` | `<label>:clock:base`, `<label>:clock:before-arrival`, `<label>:clock:near-arrival`; when `clock:base` is `not-run` with `clock-unknown`, only the two others (Q585 of the user, 2026-11-23) [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md) |
  | `<model>:gate:sequence` | `<label>:sequence` for each unit whose source gives a sequence number; else `<label>:time-gaps` |
  | `<model>:gate:records` | each `<label>:records:*` check (a short recording through the native source) |
  | `<model>:gate` | each of the seven roll-up checks above and the check `<model>:gate:no-hang` |

  `<model>:gate:no-hang` is an ordinary check, not a roll-up check [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md): it scans each check of the
  model (also `cycles` and `in-use`) and is `pass` when no check has the reason `hung`, `crashed` or `stalled`
  (3.6.1),
  else `fail` with `hung`, `crashed` or `stalled`. A roll-up check that is not `pass` has the reason
  `gate-check-failed` or `gate-check-not-run` (3.3).

  The other modes and the 60 fps checks are not in the gate: the product rate check judges each mode
  at each open, and a camera that cannot hold 60 fps fails at the open (YR30 rule 10; its own lane changes
  [req 2.4]). `timestamps` stays required [U].
  The sequence check is required where the source gives a sequence number. Where it gives none (for
  example macOS, if AVFoundation gives no sequence number [ux M-10]), `<label>:sequence` is `not-run`
  with `no-sequence` and does not block the gate; `<label>:time-gaps` judges the gaps from the
  timestamps [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md).

  **Replaced in the report [U Q597, Q611].** The seven roll-up checks `<model>:gate:<step>` leave the report.
  `<model>:gate` requires the checks of 3.6.2 directly, and `pipeline:gate` requires the pipeline and system
  checks of 3.6.2. The table above stays the meaning of the step values of the local record (2.5), which certify
  computes from the same checks. Until the sign-off checks are built, both gates are `not-run` with `not-built`
  (3.6.4) [U Q610].
- The `camera` summary item of a `full` report has `gate` = `<model>:gate` [C 3.7] (3.4). The pipeline item has
  `gate` = `pipeline:gate` (3.6.10).
- **The local pass** is for the system [J83M 6]: a `pipeline` row (3.6.10) of the local record (2.5) with the backend,
  the ABI and the current OS key, the level `full`, each value of `gate` `pass` [U Q623] and `turn_on` `pass`, and a
  model row of the same run (the same `turn_on_utc`) with `turn_on` `pass`. A row with `"sign-off": "not-built"` is no local pass (3.6.4)
  [U Q610]. A `quick` row is a local pass only with a `verified` system row in the shipped file (above). The source
  selection of [ux 4.9] reads these rows, and it reads `controls` for the route of each control (2.5). Inside
  certify, the source reads no row (2.5).
- On Linux and macOS the OpenCV source leaves the exposure to the camera. The user accepted this for
  now as a known limit of the temporary OpenCV path; the UI says "Exposure is set by the camera on
  this system" [U]. Certify does not test OpenCV.
- On a macOS control route with no time unit, Manual shows eight plain steps from darkest to
  brightest, with no time label, for now (item 10 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)). `exposure` then holds the step index 0 to
  7 [req 1.1]. Thus `<label>:controls:exposure-scale` needs at least 8 distinct steps on such a route
  (10.2).
- The OpenCV fallback on Linux and macOS is "for now" [U]. The direction, not a requirement of this
  step: when enough runs of native capture pass, OpenCV goes, and each new OS version waits behind the
  certify test [U].
- The limits never replace the checks of the product: the real 60 fps check still runs [U].

### 11.4 The prompt for a new platform or camera [A]

- The contract has no prompt. The nearest mechanism: skellytracker's plan skips at level `quick` an
  item that has a reviewed row, and a package can say in the plan `details` which items have no row.
- skellycam: `certify_plan` gives `details.cameras[].evidence` and `details.system_evidence` (9.1).
  The product status gives the same fields (11.3).
- The app owns the prompt [U]: for a camera whose evidence is `unknown`, or at the first detection of a new
  platform (2.5) ([ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)), the
  app offers "SkellyCam has not seen this camera (or this OS version) yet. Run the camera check and send the
  report?" The prompt comes after the pop-up check of a new model (2.5), or at the first detection of a new
  platform, and one more time at most after 7 days [A]. Plugging in a camera alone shows no prompt [U].
- Linux and macOS [J83M 5, 8] [YR30 1, 3] [FS8V 9]. The product status gives `native_capture` (the state of the
  system and the source of the cameras, [ux 4.9]). The app
  asks for a full run when the state is `off` with the reason `unchecked`, for a quick run when the reason is
  `quick-needed`, and for the report or a run with another camera when the reason is `no-model-passed`. A wedge
  gives the replug message of Windows ([ux 4.9]). The table of app texts
  of [ux 4.9] gives the words [owner question].

### 11.5 From a report to a release [U, A]

1. The person runs certify and chooses "send". The relay files the report in `skellycertify`.
2. A reviewer checks it by `review.md`, with the rules that the certify session adds for skellycam rows.
3. A tool of skellycam, `tools/camera_evidence.py propose`, reads the reviewed reports of `reports/`
   and proposes rows by this rule:
   - **Camera verified** for (device, product, backend, OS key, ABI): 3 valid `full` reports from 2 different
     systems in which `<model>:gate` is `pass`; or 1 valid `full` report of a maintainer
     (`source: maintainer`) in which `<model>:gate` is `pass` [U: the same gate as 11.3], and `pipeline:gate` is
     `pass` in the same report (3.6.10) [U Q623]. The row
     also holds the result of each route of each control (`controls`). A `partial` item whose `gate`
     check is `pass` gives the row, with `not_passed` (11.2) [C 7.2]; a `skipped` item never does.
   - **Camera known-bad**: 2 valid reports from 2 systems whose `details.gates[]` item of the model names the
     same `failed` check (without the label) with the same `reason`; or 1 maintainer report [U Q627, DBF8 15, review finding
     8]. The reason of the gate row is always `gate-check-failed`, so the cause comes from `details.gates`. A
     row of a unit with `blocked_by` (3.6.10) never counts.
   - **OS key verified** for (OS key, backend): 3 valid `full` reports from 2 different systems, each
     with at least one camera `pass` and each self-check `pass`.
   - **System verified on Linux and macOS** for (OS key, ABI, backend) [J83M 5, 7] [FS8V 2]: 1 valid `full` report
     from a machine of the owner (`source: maintainer`) [J83M 5] in which the system passes by 11.3
     (the full turn-on of 11.3, with the same turn-on of a model as the local pass; a probe that hung after a
     passed gate does not change it, 10.9). The row gets `report_utc` of the report and `failing_models`
     (11.2). The rule of 3 reports from 2 systems stays a proposal for a system that no machine of the owner ran
     [FS8V 2].
   - **System with no model that passed** [YR30 1]: a valid full report from a machine of the owner whose system
     checks pass, but in which no model passes, gives a `systems` row with the state `no-model-passed`,
     `report_utc` and `failing_models`. It is not `verified` and not `known-bad`. A later such report of a key that
     is `verified` adds its models to `failing_models`, and the row stays `verified`.
   - **System known-bad** [J83M 4] [YR30 1]: a later valid full report from a machine of the owner, of the same key,
     in which a system check of 11.3 fails makes the row `known-bad` in the next release. A report in which only
     models fail never does.
   - "Different systems": a different value of (`cpu.name`, `os.build`, `memory_bytes`) [C 3.3]. Two
     systems of one model look the same; the rule then counts them as one, which is safe.
   - A `quick` report counts as "seen" only [C 7.2].
4. A maintainer accepts the proposed rows in a pull request to the public repository of skellycam.
5. The next release ships the file.

### 11.6 What the contract lacks for this

- The record type of camera evidence (7.4 says "comes later") and the row table of `review.md` for
  skellycam.
- The public repository of skellycam in section 9: the user decided `https://github.com/domisjustanumber/skellycam` [U].
- The fixed backend strings (`media-foundation`, `v4l2`, `avfoundation`).
- The probe `v4l2-time-sources` (10.9) reads the uvcvideo metadata node, which the product does not read [YR30 9].
  Item 3 of [C 5.6] asks a check to run the code path of the product. The contract must say if a read-only probe
  of a node that the product does not use can exist [FS8V 10].
- A record type for a capture system on Linux and macOS (key: OS key, ABI, backend; with no camera model) [J83M 6].
  7.4 gives only camera evidence, keyed by the camera model, and section 9 lists skellycam as evidence for cameras
  only. The `systems` rows of 11.2 and the rule of 11.5 need this type and a row table of `review.md` [FS8V 10].
- A rule for "different systems".
- Done in commit `9e6d575` of the contract (skellycertify ADR-T191): a `partial` item whose `gate`
  check is `pass` gives a reviewed row, and the row keeps each check that did not pass (11.2,
  11.5).

Format 1.3.0 and 1.4.0 settled the summary results `partial` and `skipped`, one `camera` item for
each model, one check for each test, the roll-up check, `notices`, `risks`, `total` and the common
codes `cameras-busy`, `interrupted` and `over-budget`. The requests of 8.3 and 8.4 were sent [U] and
are in 1.4.0 (`notices`, `risks`). The `benchmark` group is for a GPU stage (`device` is a GPU id,
with `ms_per_frame` and `fps`): the disk figure does not fit it, so `write_mb_per_s` stays in
`numbers` of `system:disk` (Q612; `system:disk-benchmark` is merged into it) [A].
- Labels of the relay for camera reports.

## 12. What skellycam tests and what it leaves to others

This section is for the freemocap session, which coordinates the checks of the modules.

**skellycam tests:**

- The cameras: detection, the modes, the open, the frame rate at each selected mode, the settings that
  stick, the native JPEG, the exposure sweep, SkellyCam Auto, the controls, the timestamps, the in-use
  case, the open and close cycles, and the restore of each camera at the end.
- The cameras together: the USB bandwidth at the open, the rate under contention, the spread between
  cameras (record-only).
- The recording of camera frames: a take through the skellycam recorder, its files (MKV, CSV,
  manifest), the take rate, the decode of each frame.
- The disk for takes: the recorder at the real load (`system:disk`) and the raw write speed in MB/s
  (`system:disk-benchmark`), both in the folder where the person records. freemocap gives that folder
  as `recording_folder`.
- The CPU of the capture and recording processes only, with fake cameras up to 8 at 1080p30.
- The USB link of each camera, and the programs that hold cameras (Windows allow-list, Linux holders).
- The rules of the skellycam software on this system: the hung camera (100 ms), the camera crash in a
  take, the dead server (10 s), the disk stall, no spin, the JPEG ring on this CPU.
- On Linux and macOS: the assumptions of the native sources (section 10).
- The record of the camera models that are checked on this system (2.5), and the plan field
  `details.unchecked` that tells the app which models to check.

**skellycam leaves to others:**

- The GPU, the execution providers, the pose pipeline, the model timing and the JPEG decode on the GPU:
  skellytracker.
- The realtime pipeline session that reads the skellycam rings, and the post-hoc session: freemocap
  and skellytracker. skellycam checks only that its rings take frames.
- The app: the build identity, the start of a child process, the imports of the bundle, the data
  folder and its write access, Blender, the install facts: freemocap.
- The audio recording (step 5b is not built): nothing today.
- The OS, the CPU, the memory and the GPU list: each module writes `host` [C 3.3]; the report file
  prints it one time [C 4.2]. skellycam adds no other system benchmark.

**The overlaps with freemocap, as settled on 2026-11-25** (Q778, Q779, Q789 to Q796,
[ADR-CQ2X](../decisions/entries/CQ2X-decisions-of-the-user-on-the-overlaps-with-freemocap.md)). freemocap-e7
agreed to overlaps 1, 2, 3 and 5, and countered on overlap 4; the user decided each one:

1. **Disk.** freemocap keeps its `data-folder` check: it writes, reads back and deletes a probe file, and records the
   free space. skellycam owns the disk speed and the take load (`system:disk`), and it records no free space.
2. **CPU.** No whole-system CPU benchmark in any module (freemocap ADR-4TK3). skellycam measures only its own
   processes.
3. **Recording.** freemocap makes no recording of its own. Its `full` check named `recording` downloads and cuts the
   sample recording; it is not a camera take. The two specs note this clash of names. The post-processing checks of
   freemocap use known-good media only, never a skellycam take, because a take holds private frames.
4. **Open camera groups** (the counter of freemocap, Q796). freemocap closes its own camera groups before a run, and
   its gate on camera starts during a check is built. freemocap runs the certify of each package in its own spawn
   child, so the groups of the app are in another process for certify. A camera that another process holds, also a
   skellycam group of freemocap, is `not-run` `camera-in-use` (20.5). `cameras-busy` stays only for an open group in
   the calling process (9.7).
5. **The new-model pop-up.** freemocap owns the pop-up, the crash progress file (built) and the notice
   "Camera <name>: wedged, please replug" (8.3). skellycam owns the checks and the record (2.5).

What freemocap needs from skellycam (Q790, Q792): the public call `is_model_checked`, the complete state in each
progress message (20.6), and the public constructor `CameraGroup.create_without_cameras` for its `realtime-session`
check. Host facts: skellycam writes no third copy (20.8, Q793). The privacy list of a merged report moves into the
contract (20.8, Q794). The macOS permission: freemocap asks when certify runs inside it (20.8, Q791).

Not settled here (Q795): freemocap's certify child still uses `fork` on Linux, and skellycam refuses `fork`
(`start-method-fork`, [ux 4.12]). The candidate fix, sent to freemocap-e7, is that `ManagedProcess` of skellycam
takes a multiprocessing context, so that freemocap can pass `spawn` without a global setting. It stays in the wider
review of freemocap on Linux ([ADR-T34M](../decisions/entries/T34M-decision-of-the-user-on-the-start-method-of-camera-processes.md)).

## 13. What the product is missing

The "Today" column states the code of 2026-11-25 (Q772). Rows 2, 3, 12, 15 and 16 hold for
Media Foundation only: the OpenCV source gives `null` for each diagnostics key except `backend`.

| Need | Today | Step that delivers it |
|---|---|---|
| A fixed failure code (`camera-in-use`, `usb-bandwidth`, `hung`, ...) in the failure object of cap 12 | Built: `CaptureFailure.code` with the codes of `failure_codes.py`. Media Foundation maps its HRESULTs (`errors.py` `hresult_code`). | Step 7s: `CaptureFailure.code` with the codes of [ux 4.6.3], also for Media Foundation [ux 4.2 item 1]. The user decided the code [U]. |
| The controls before the first set, in the diagnostics (`c_before`, `c_before_auto`) | Built for Media Foundation: `ControlRestore.fill` writes `<control>_before` and `<control>_before_auto`. | Step 7s [ux 4.6.2, 4.7]; the Media Foundation source in the same step |
| A restore of the "before" values at each close, on by default, on the three systems, with its result in the diagnostics (`restore_ok`, `restore_failed`) | Built on Windows (Media Foundation, `ControlRestore.restore`), with the record on disk (`restore_store.py`). No restore on Linux and macOS: the OpenCV source has none. | Step 7s for Windows (done). Linux and macOS: the native sources of phase 7. The user decided that the product restores at its own close [U]; [ux 4.7] has it on by default, with the keys `restore_ok` and `restore_failed`. |
| The state `adjusting`, `exposure_search` in the status, and a new search when the frame rate changes | Built: `camera_loop.py` `_start_search`; a reopen for a rate change searches again. The OpenCV source searches on Windows only (`searches`). | Step 7s and the Media Foundation change of [ux 4.5]; the rule is a decision of the user [U] (5.3) |
| A count of frames that skellycam encoded and decoded (`encoded_by_skellycam`, `decoded_by_skellycam`) | Built: the loop counts `encoded_by_skellycam` (`_process`), and the decode stage counts `decoded_by_skellycam` (`skellycam/core/camera/capture/decode.py`). | Step 7s, the shared loop [ux 4.2 item 3]; 3b for the encoder |
| The diagnostics dict of [ux 4.6.2], sent to the main process (`CameraGroupManager.diagnostics()`) | Built: `CameraGroupManager.diagnostics()`; a closed group keeps its last dicts (`closed_diagnostics`). The dict of a hung camera can still be lost (last row, P3). | Step 7s [ux 4.2 item 2] |
| The local record `camera_checks.json` in the skellycam base folder, with the gate and the routes of each model (2.5, 11.3) | Built: the reader and the writer `write_record`, both in `camera_checks.py`. | The certify step |
| A public enumeration with no activation, bounded, for the plan | Built on Windows: `detect_media_foundation_cameras(modes=False)` in the detection child. Linux and macOS: no list for the plan (`run.py` `_enumerate`). | The certify step (done for Windows); Linux and macOS: the native detection of phase 7 |
| The full mode list with formats (`capture_modes`) | MJPG only | 3c |
| Uncompressed modes | Partly: the ring and the decode take YUY2 and NV12. No source captures them, and the mode list is MJPG only. | 3b |
| Gain and focus through the config; white balance and power line read | The config sets exposure only. Media Foundation reads gain and focus. White balance and power line are not read. | 3c |
| Control ranges (min, max, step, default: `GetRange`) | Media Foundation reads the ranges of exposure, gain and focus into the diagnostics. Detection does not carry them. | Not in the 3c spec. Add to 3c: the ranges in detection, and also the ranges of white balance and power line (a proposal, [ADR-ZRA6](../decisions/entries/ZRA6-choices-of-the-certify-test-lane.md) item 15). |
| USB link per camera | Built: `usb_connection.py` is ported from upstream `sfn26`, and `_add_usb_links` of `detect_cameras_devices.py` fills `usb_link` after detection. The UI label is built. The lookup runs in the main process with no time limit. | Step 5: the bounded lookup in the detection child [req 3.4, 3.5] |
| The model name (USB product string) | Friendly name only | 5d (`device.model`, rec 6.7) |
| Stage times (open, first frame, ready, close) in the status | Media Foundation: the open, first-frame and close times are in the diagnostics dict (D-6), not in the status. No ready time. | The certify step |
| A discontinuity count in the status or `CameraTakeResult` | In the status: `diagnostics.discontinuity_flags`. Not in `CameraTakeResult`. | The certify step |
| `measured_fps` after `too_slow` | Fixed: `_too_slow` sets `measured_fps`. | Done |
| The fake source and a synthetic frame source in the package | In `skellycam/tests/` | The certify step |
| A SemVer version and the build commit with no git (C 2.5) | Built: `2.0.0-alpha.6` (`_version`), and the commit from `build_info.json` (`tools/build_info.py`, `read_build_info`). An editable install has no commit. Built: a source checkout reads git, with the tree rule (3.5.16) [U Q1178]. | The certify step (done); 3.5.16 (built; the kit units are not in the kit yet) |
| The evidence file, its checker, the `evidence` field of detection | The `evidence` field and its reader are built (`camera_checks.py`). No evidence file and no checker. | The file and its checker: the certify step (section 11). The `evidence` field of `CameraDeviceInfo`: step 7s (done) |
| The native V4L2 and AVFoundation sources, with the diagnostics D-1 to D-11 of 10.3 | Research code only | Phase 7, moved up [U]; spec [ux] |
| The facts of 3.5: the call names of the close, `first_fail_code`, `exit_code`, the rate window keys, the dict of a hung camera in the main process, `usb_facts`, the build file | P7 (the build file) is built. P1 to P6 are not: `CALLS` lacks the release names, the first code is lost, the dict of a hung camera is not sent at the hard end, and there is no `exit_code`, no rate window keys and no `usb_facts`. | 3.5.15, P1 to P7 |

## 14. Questions for the user

The user answered each question of draft 1 and of draft 2, and the questions 2, 7 to 10, 12 and 13 of the
earlier forms of draft 3, on 2026-11-20
([ADR-GVC0](../decisions/entries/GVC0-certify-decisions-of-the-user.md),
[ADR-KG00](../decisions/entries/KG00-certify-decisions-of-the-user-on-draft-2.md),
[ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)). These
questions are the open ones. Each is worded so that "yes" accepts the recommendation. The most
important is first.

1. Decided by the user on 2026-11-20 ([ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md)): `skipped` (busy) when each unit is held by another
   program; `fail` when an open, rate or recording check fails; `pass` when each check passes;
   otherwise `partial` (3.4).
2. A skellycam upgrade does not make a row of `camera_checks.json` stale; only a new OS key, ABI or
   backend does (2.5). Yes?
3. A model counts as checked only when its summary item ended `pass` or `fail`, or `partial` with at
   least one unit whose `<label>:opens` is `pass` or `fail` (2.5); an item `skipped` (busy), a
   `partial` item where no unit judged `opens`, and an interrupted run write nothing, so the app checks
   that model again at its next open. Yes?
4. A full run checks the camera block (phases C, D and F) of one camera for each model; each other
   camera of that model gets its quick checks, the group checks, and `not-run` with `same-model` for
   the block. A run with more than four different models then goes above 11 minutes (about 18
   minutes for eight models on Windows). Yes to both?
5. For an interrupted run (9.8), each check item of a progress message also carries its `reason`,
   `module` and `numbers` after it ends, so that freemocap can write the interrupted module report from
   its progress file. Yes?
6. Decided: commit `9e6d575` of the contract gives the `gate` of a summary item; a `partial` item
   whose `gate` check is `pass` gives a reviewed row (11.5, 11.6).
7. Decided by the user on 2026-11-20 ([ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md)): after a cancelled run, only the cameras that the run
    touched are re-checked, 5 s each (8.3).
8. The quick self-check `self:hang-100ms` runs only when the quick run checks at least one camera
    model, so that a system whose models are each checked or reviewed has `total` 0 and gets no
    prompt (9.1) [C 2.7]. Yes?
9. Decided by the user on 2026-11-20 ([ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md)): the progress callback names each check before it
    starts, also a computed check and a roll-up check (9.6).
10. `cameras-busy` (9.7): certify refuses the run only when it finds an open camera group of
    skellycam in the calling process, and then also the checks that do not touch a camera are
    `not-run` with `cameras-busy`. Decided by the user on 2026-11-25 (Q796, 20.5): yes; a camera that
    another process holds, also another skellycam group, is `not-run` `camera-in-use`.
11. A full run checks the Auto rule "search again when the frame rate changes" at 60 fps (5.3), and
    the 60 fps fall back makes those checks `not-run` (8.2). Yes?
12. With the quick budget of 30 s (4.1), `self:hang-100ms` starts only when 10 s of the budget remain,
    so a quick run that checks a camera usually gives it `not-run` with `over-budget`; it always runs
    in `full`. Yes?
13. Decided by the user on 2026-11-23 ([ADR-G0AC](../decisions/entries/G0AC-decisions-of-the-user-on-the-certify-verdict-questions.md)): Linux and macOS quick keeps its clock rows (Q620); a
    failed group take counts against one model when one camera caused it (Q621); a pipeline check that fails on
    each model leaves the model items unchanged (Q622); the local pass and the verified row of a model also need
    `pipeline:gate` `pass` (Q623).
14. Decided: Q621 (item 13).
15. Decided: Q622 (item 13).
16. Decided: Q623 (item 13).
17. Decided by the user on 2026-11-23 as Q624a to Q624m (3.6.12,
    [ADR-493E](../decisions/entries/493E-decisions-of-the-user-on-the-certify-check-drops-and-additions.md)), with
    the scale points 3 and 12 in place of item 5. The proposals were:
    1. Drop `system:backend` (`details.backend` holds it) and `system:virtual-cameras` (`detect` holds the count).
    2. Move `control:white-balance` and `control:power-line` to the inventory of `details.cameras` (read only, no
       rule).
    3. Drop `control:focus:sharpness` and `control:autofocus` until a pass rule exists.
    4. Merge `<label>:timings` into `cycles` and `details.steps` (the same open and close times).
    5. One `self:scale-8` in place of `self:scale-4` and `self:scale-8`.
    6. Run `self:idle-cpu`, `self:ring:torn` and `self:ring:lapped` on arm64 only (the test suite covers x86).
    7. Look again at `identity:stable` and `identity:unique`; with no unit id their use may be gone.
    8. Add a check that the recorded MKV opens through the reader of the product (pipeline, quick, under 1 s).
    9. Add a burst check: the share of arrival intervals under half a period (model, full, from the take).
    10. Judge the USB link: a camera that declares USB 3 on a USB 2 link, and the sum of the need on one
        controller (system, quick, no cost).
    11. Read the free memory and, on Linux, the size of the shared-memory mount against the need of the rings
        before the open (system, quick).
18. Refused by the user (Q625, ADR-63D9): a name rule for Latin letters only is not sufficient.
19. Decided (Q626, [ADR-63D9](../decisions/entries/63D9-decisions-of-the-user-on-the-processors-the-build-order-and-the-certify-choices.md)): the build order of 3.6.7 replaces the order of Q575.
20. Decided (Q628, [ADR-BG8P](../decisions/entries/BG8P-decision-of-the-user-on-the-any-language-camera-name.md)), except the macOS part, which Q629 replaces: the any-language name rule of 9.4 (the firmware text only, the filter of the relay set with the direction
    marks removed, the cut at 60 code points, the spoof and short-name rules) and the USB 3 capability of 3.6.13
    (the hub flags on Windows, `bos_descriptors` on Linux).
21. Decided (Q629, revised): the three-state fact, the source order, the known-list field, the milder notice,
    and the trial `<label>:usb3-trial` at the end of a full run on macOS and Linux (3.6.13). The user refused a
    stand-alone probe.

## 15. Reason codes (proposed `skellycam/REASON_CODES.md`) [A]

Common codes that skellycam uses [C 5.3]: `timed-out`, `crashed`, `bad-output`, `hung-at-exit`,
`cancelled`, `not-built`, `not-selected`, `no-version`, `no-commit`, `modified-tree`, and the asked
codes `cameras-busy` (9.7) and `interrupted` (9.8). The summary reason `busy` is a value of the
contract [C 3.7], not a code of this list.

The failure codes of the product [ux 4.6.3] are reason codes of this list. A check that fails because
of a product failure gives the product code as its reason, with one exception: the product code
`process-ended` gives the common code `crashed` [C 5.3] and `numbers.exit_code` (10.5) [A].

| Code | Where | Meaning |
|---|---|---|
| `backend-missing` | `detect` | The capture backend is not on this system (for example no Media Foundation). |
| `no-camera` | `evidence.reasons`, camera and group checks | The run found no real camera. The camera part of the report reads "not checked" (3.3). |
| `same-model` | camera block checks of `full` | Another camera of the same model had these checks in this run (5.1). Not given in the shape of 3.6: such a check gives no row. |
| `scale-too-short`, `auto-search-failed`, `not-camera-jpeg`, `frame-gap`, `ring-lapped` | 10.2, 5.3, 10.7, 4.4 | The unitless exposure route has fewer than 8 steps; the search ended `failed`; the JPEG is not the camera's own by the proof rules; a probe made a frame gap over 2 times the baseline; the ring no longer holds the hashed frame. |
| `auto-not-searched` | `auto-exposure` checks | SkellyCam Auto did not search at the open, or after a change of the frame rate (5.3). |
| `one-camera` | group checks | The check needs two cameras. |
| `no-jpeg` | `numbers.failure` of `system:quick-sync` | The Quick Sync check gave no JPEG (3.6.2, cap 22.7). The other values of `failure` are `timed-out`, `crashed` and an `<ExceptionClass>`. |
| `no-quick-sync` | `system:quick-sync-rate:...` | The Quick Sync encoder does not open on this system (3.6.2): no Intel GPU, no driver, or an FFmpeg with no QSV. `numbers.failure` holds the class name. |
| `frames-late` | `system:quick-sync-rate:...@30`, `@60` | More frames than `quick_sync_late_max` came out of Quick Sync later than two frame periods after they were due, or never (3.6.2). |
| `no-ui` | `player-legacy-decode` | The run has no page of the app, so the decode check of the v1 player cannot run (3.6.2) [U Q847]. |
| `no-mode` | mode checks | The camera does not declare this mode. |
| `no-mjpg-mode` | `<label>:detect` | No MJPG mode at 30 fps or more and 640 wide and 360 high or more (before 3b). |
| `below-floor` | `opens` | The nearest mode is below 30 fps (cap 7.5), or the size is below 640 wide or 360 high (cap 22.2). |
| `camera-in-use` | `opens` and each check of that camera | Another program holds the camera. Its summary item is `skipped` with `busy` [C 3.7]. |
| `usb-bandwidth` | `opens`, `group:open`, `<label>:group-open` | The USB controller refused the stream for bandwidth. |
| `not-found` | `opens` | The camera was gone at the open. |
| `open-failed` | `opens` | Another open failure; `numbers.native_code` and `numbers.native_domain` hold the code. |
| `first-frame-timeout` | `opens`, `cycles` | No first frame in 5 s (cap 6.4). |
| `hung` | any camera check | A bounded call hung; the camera process ended hard (cap 6.6). |
| `not-ready` | `opens` | Not ready in 15 s (cap 9.3). |
| `rate-low`, `rate-high` | rate checks | More than 3 % below or above the mode rate. The sentence of `rate-low` is the product text: "Camera is slow. Try adding more light" [U]. |
| `rate-under-contention` | group | The camera passes alone and fails in the group. |
| `too-dark`, `too-bright` | light-dependent checks | The frame is too dark or too bright to judge (4.6). |
| `no-frame` | light-dependent checks | The check got no frame, or no ratio, to judge its brightness (4.6, 20.7) [U Q818]. |
| `readback-differs`, `setting-reverted`, `no-image-effect`, `control-failed`, `exposure-not-applied` | settings and control checks | A set value reads back different; it changed back later; the image did not change; the set call failed; a set exposure did not apply. |
| `control-absent` | control checks | The camera has no such control. |
| `no-auto-focus`, `auto-off-as-found`, `focus-not-settable`, `no-focus-value`, `too-little-detail`, `focus-step-stopped`, `focus-before-unknown` | `<label>:auto-off:af`, `<label>:control:autofocus` (5.4.1) | The camera has no auto focus that SkellyCam can turn on again (`auto_supported` not true, or a fixed focus); the camera had auto focus off now or at the first open of the run, so the step wrote nothing [U Q1423]; the source of the camera does not set focus; the status gives no focus value to write; the image with auto focus on has too little detail to show a blur; the step stopped at an earlier camera after a fault there; the run has no known "before" state of focus, so the close of the product cannot restore focus. Each is `not-run`. |
| `camera-focus-off` | notice [C 3.8], 5.4.1 | The auto focus step opened the window of the camera for its write, and no fact `on` closed it: no step 5 with `auto: true` on a live camera, and no close restore with `focus_auto` true (5.4.1). Text: "Camera <name>: auto focus is still off after the run. Open it in SkellyCam and press Auto in the Focus row, or unplug it and plug it in again." |
| `no-native-jpeg`, `jpeg-damaged`, `jpeg-size-differs` | `native-jpeg` | skellycam encoded the frames; a frame is damaged; its size is not the size of the mode. |
| `wrong-reason` | `<label>:in-use` | The product gave a failure that is not "in use". |
| `not-refused` | `<label>:in-use`, `<label>:in-use:other-program` | The product opened a camera that another process holds (`shared`). The product did not stop the sharing (20.2). |
| `holder-failed` | `<label>:in-use:other-program` | The holder child got no frame, so the check cannot judge (20.3). |
| `not-warned`, `not-marked` | `<label>:in-use-mid-take` | No warning within 2 s of the join; no take mark of the interval (20.3). |
| `no-shared-mode` | `<label>:in-use-mid-take` | Windows before build 26100: certify cannot start a shared reader (20.3). |
| `hog-not-settable`, `hog-not-exclusive` | `probe:<model>:hog-mode` | Hog mode does not read back; a second session still starts (20.4). |
| `read-gap` | `<label>:control-read:gaps` | The one-second control read made a frame gap above 100 ms that the stream with no read does not have (20.9). |
| `device-removed`, `stalled` | any camera check | Removed; no frame for 2 s (cap 6.7). |
| `previous-process-alive`, `stream-error`, `format-changed`, `process-ended` | any camera check | Product failure codes of [ux 4.6.3]: an earlier camera process still holds the camera; the stream gave an error; the format changed during the stream; the camera process ended (certify reports `crashed`). |
| `take-not-finished`, `take-error`, `rows-differ`, `missing-rows`, `gaps-unexplained`, `group-rate-off`, `too-few-frames`, `frame-not-decodable` | take checks | Section 4.5. |
| `fat-disk`, `disk-stall`, `write-error`, `disk-slow`, `disk-full` | take checks, `system:disk`, `system:recording-space` | rec 4.2, 5.3, 5.4; section 6. `disk-full`: less than `minutes_free_min` minutes of recording are free (3.6.11). |
| `gap-over-limit` | `self:` checks | A healthy fake camera had a gap above 100 ms. |
| `clock-base-differs`, `clock-unknown`, `sample-after-arrival`, `sample-too-early` | `clock` | 10.2. `sample-too-early`: `sample_minus_arrival_p5_ms` is below `near_arrival_p5_ms` (3.6.6 item 5). `clock-unknown`: the source cannot tell the clock of its frame times. |
| `sequence-unreliable`, `no-sequence` | `sequence` | 10.2. |
| `frame-gaps` | `time-gaps` | A long interval between arrivals on a source with no sequence number (10.2). |
| `gate-check-failed`, `gate-check-not-run` | roll-up checks of 11.3 | A required check is `fail`; else a required check is `not-run` (3.3). |
| `unit-mapping`, `auto-not-off`, `auto-came-back`, `setting-lost-on-reopen`, `mode-not-granted`, `id-unstable`, `id-collision` | assumption checks | 10.2. `setting-lost-on-reopen`: the config value did not read back at a later open. |
| `ep0-refused` | probes A5 to A8 (10.7) | The camera or the system refused an endpoint-0 request. |
| `no-access`, `no-permission` | camera checks | Linux: no access to the video node; macOS: no camera permission for the app. |
| `no-manual-exposure` | `controls`, `settings-stick`, `auto-exposure`, `exposure` | A camera with no manual exposure: it opens with a warning, and SkellyCam cannot set its exposure [ux 4.5 item 3]. Always `not-run`, never `fail`. It is not a failure code of the product [ux 4.6.3]. |
| `not-applicable`, `no-reference` | macOS probes (10.7) | The listing found no object or format for this approach; the evidence file has no JPEG reference for the model. |
| `prior-failure`, `prior-check-failed` | any, `<label>:not-reached` | The camera hung or failed earlier; a check that this check needs did not pass. Both are in `skellycam/REASON_CODES.md` (3.6.1). |
| `mkv-not-readable`, `mkv-frames-differ`, `memory-low`, `shm-too-small`, `report-rules` | checks of 3.6.12; `report-rules` also in `evidence.reasons` | The MKV does not open through the reader of the product; its frame count is not the frame count of the take; the free memory, or the shared-memory mount on Linux, is below the need of the rings; the report breaks a privacy or form rule. |
| `camera-gone-after-usb-trial` | notice [C 3.8] | 3.6.13: the camera is not listed after the request of the trial. Text: "Camera <name> stopped answering after the last check of the run. Unplug it and plug it in again." |
| `PermissionError`, `TimeoutError`, `OSError`, `NotOpen`, `FunctionTableNotVerified`, `NoBosDescriptor`, `PlugInNotCreated`, `InterfaceNotFound`, `NotSupported` | `numbers` of `<label>:usb3-trial` (`<method>_error`) | The class of the error of one method of the trial (3.6.13). |
| `camera-maybe-faster-usb-port` | notice [C 3.8] | 3.6.13, `usb3_capable` `possible` on a USB 2 link. Text: "Camera <name> may support a faster USB port. If the computer has a USB 3 port (often blue), try it there." |
| `camera-usb3-on-usb2-link` | notice [C 3.8] | Text: "Camera <name> is a USB 3 camera on a USB 2 port. Plug it into a USB 3 port (often blue) if the computer has one." |
| `not-decided-one-model` | `details.pipeline.reason` | A pipeline check failed, and with one model only the run cannot tell the pipeline from the camera (3.6.10). |
| `recording-volume-not-fixed` | notice [C 3.8] | The recording folder is on a removable or network drive (3.6.11). Text: "The recording folder is on a removable or network drive. A recording can lose frames there. Choose a folder on an internal drive." |
| `camera-wedged`, `camera-not-restored` | cleanup `release:<label>`; notice codes [C 3.8] | 8.3. Notice texts: "Camera <name>: wedged, please replug"; "Camera <name>: a setting is not as it was before the run. Open the camera in SkellyCam and set it again." |
| `not-deleted` | cleanup | The work folder did not go. |
| `<ExceptionClass>` | any, cleanup | A step raised this class. Never the message. |

Fixed values in `numbers`: `backend` (3.1), `stage` (cap 12, `-` for a space), `state` (cap 8.1),
`outcome` (8.2), `format`, `file_system` (`ntfs`, `refs`, `exfat`, `fat32`, `apfs`, `hfs`, `ext4`,
`btrfs`, `xfs`, `other`), `usb_link` (the product values `USB 1`, `USB 2`, `USB 3`, `unknown`
[req 3.2]), the values of 10.2, the
`limits` codes of 11.2, and the vocabularies of 3.5: `native_domain`, `call` and `stage` (3.5.3),
`take_error_kind` (3.5.7), `volume_kind` and `spread_source` (3.6.11), `access` and `power_plan` (3.6.12),
`failure` of `system:quick-sync` and of `system:quick-sync-rate:...` (3.6.2). The
codes of `take_warnings` (`camera_dead`, `camera_file_short`,
`camera_gap`, `take_error`) are in a list, so `skellycam/REASON_CODES.md` lists them as codes [C 3.4].

## 16. Time estimates [A]

The camera block of `full` on Windows (each apply of one camera about 6 s at 30 fps; each live step
of cap 10.2 about 2.5 s at 30 and 1.3 s at 60):

| Phase | Step | Seconds |
|---|---|---|
| C | Identity, modes, the controls list (from the same opens) | 1 |
| C | `rate:1920x1080@30`; the largest size (often the same: 0) | 6 to 12 |
| D | Exposure sweep at `<base>` (at most 9 steps) | 23 |
| D | Auto, control sets | 9 |
| F | In-use | 8 |
| F | Two 60 fps modes and the sweep at 60 | 18 |
| F | The Auto search after the change to 60 | 8 [NV] |
| F | Five cycles | 10 |
| F | The auto focus step of 5.4.1, for a camera with auto focus on (no open) | 12 [NV] |
| G | Plain open | 2 |
| | Start and end of the camera block children | 6 |
| | Sum | about 105 (103 to 109) |

The sum leaves out `<label>:control-read:gaps` (20.9): phase D, 60 s (30 s with the read on, 30 s with it off)
for the first unit of each model [U Q844]. The run times below leave it out too.

The rest of `full`: quick 31 s, the Quick Sync rate rows 25 s (3.6.2) [U Q1146], `group:take-30` 45 s,
`group:take-60` 25 s, `system:disk` 35 s, the benchmark 5 to 35 s, self-checks 110 s. About 290 s.

| Cameras (models) | Quick | Full |
|---|---|---|
| 1 (1) | 30 s at most (4.1) | about 6.5 min (290 + 105 s) |
| 4 (4) | 30 s at most | about 12 min (290 + 420 s) |
| 4 (2) | 30 s at most | about 8.5 min (290 + 210 s), with one camera block for each model (5.1) |
| 8 (8) | 30 s at most | about 19 min (290 + 840 s) |

The user accepts a full run of 6 to 11 minutes [U]. A run with more than four models goes above 11
minutes (question 4). With the auto focus step of 5.4.1 (about 12 s for each model with a write, Windows only), a
run with four models is also above 11 minutes [NV]. The quick figures are the budget of 4.1, with the restore in the product
[U]. The camera blocks run one camera at a time: two
cameras at once would share a USB domain and change each other's results. On Linux and macOS the
assumption checks of 10.2 come mostly from the same opens; they add about 10 s for each camera, from
the 12 to 15 and 20 to 30 minutes of the research runbooks for four cameras [M `research/usb_cameras/suite/linux/RUNBOOK_PLAN.md`,
`suite/macos/RUNBOOK_PLAN.md`]. On macOS the approach probes of 10.7 add about 230 s for each model
(10.7 gives the full times on macOS). The OpenCV block of 10.8, when `opencv_checks=True`
requests it, adds about 40 s for each of its cameras on each system [U Q1224, ADR-V87Y]. All figures are [NV] until the first run.

Linux and macOS from 2026-12-08: the full run also has the sign-off checks (3.6.4) and the alternatives of 10.9.
10.9 gives the estimate of each block with four models [NV]: about 29 minutes on Linux, within the 45 minutes that
J83M 11 allows for each system, and about 47 minutes on macOS, over it by about 2 minutes. The prune follows the
first reports (10.9).

## 17. Test list of the certify code

Each test uses fake sources or fake backends, unless it says "hardware". No test opens port 53117.
Draft 3 changes T-CERT-01, 03, 06 to 10, 12 to 14, 16, 17, 19, 20, 22 to 26, 30, 31, 32, 34 and 37, and
adds T-CERT-41 to 67. The spec integration of 2026-11-20 changes T-CERT-01, 11, 13, 16, 17, 24, 38,
41, 44, 45, 47, 48, 52 and 65, and adds T-CERT-68 to 71. The report fields of 3.5 add T-CERT-77 to
T-CERT-90 (not built). Git in a source checkout and the tree rule of 3.5.16 add T-CERT-186 to T-CERT-215
(built; T-CERT-206 waits for the kit units) and T-CERT-217 (Q1212, built). The camera processes that the caller
did not see (9.3) add T-CERT-218 and T-CERT-219 (Q1218, Q1220, built). The command of section 21 adds T-CERT-236 to
T-CERT-247 (built). They patch `certify()` and `certify_plan()` or use the fakes and seams of `run.py`, `session_host.py`, `phase_g.py` and `opencv_block.py`, and open no real
camera. The Ctrl-C rules of 9.3.1 add T-CERT-248 to T-CERT-261 (built); they use fakes only and open no real camera. In
their rows, "rule n" is rule n of 9.3.1. The report shape of 3.6 adds T-CERT-91 to T-CERT-111 and changes the tests in the list
after the table (not built). Format 1.12.0 and the reason texts of 3.8 add T-CERT-295 to T-CERT-299 (built). The camera
model of 3.9 adds T-CERT-300 to T-CERT-304 and T-CERT-320 to T-CERT-322 (built). The collect of an ended child (2.1.1)
adds T-CERT-305 to T-CERT-310 (built). The certify screens of the SkellyCam app (section 22) add T-CERT-333,
T-CERT-334 (a pointer) and T-CERT-338 to T-CERT-354 (built); T-CERT-330 to T-CERT-332 and T-CERT-335 to T-CERT-337 went with the copy tool (22.1). The values module and the reporting switch (22.2, 22.7) add
T-CERT-411 to T-CERT-416 (built). The tests of `skellycam/certify_app/` that came from FreeMoCap
(22.1 item 4) are T-CERT-417 to T-CERT-541 (built). Each
of these says where it runs: "3 OS" means with fakes on Windows, Linux and macOS, in the three CI
jobs.

One owner for each rule [cross-spec review section 6]: this test list owns the local record
(T-CERT-41, T-CERT-47) and the check names; the tests of [ux] (T-UNX-61, T-UNX-62) cite them. The
exposure search and "no source sets the camera's own auto" belong to [req] (T-REQ-15 and the T-REQ
search tests); T-CERT-45 cites them. The 100 ms rule of the product belongs to T-CAP-82; T-CERT-25
tests only the self-check.

The fake source has `FakeScript.on_arm` and `FakeLog.arm()` (`skellycam/tests/capture/fake_source.py`): the event
of `on_arm` comes at the next frame after `arm()`. A test arms it at a progress message, not at a frame number,
because the real clock of a session child moves the frame numbers [A, [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 7].

**One home for each name.** A name that moved out of `run.py`, `session.py` or `catalog.py` has one home:
`processes`, `check_rows`, `phase_g`, `opencv_block`, `session_host`, `focus`, `skellycam.core.camera.identity` or
`camera_checks`. The old module does not import it by name and does not re-export it, so a stale test patch or read on
the old module raises `AttributeError` and does not pass with no effect. A test patches the name on its home. The one
exception is `catalog.device_key` and `catalog.system_backend` for FreeMoCap ([`host-api.md`](host-api.md) 7.1). A
test that patches `time` of a run calls `patch_clock` (`test_certify_review.py`), which patches each caller module that
imports `time` ([ADR-G7A8](../decisions/entries/G7A8-choices-of-the-split-of-the-certify-run-module.md) item 2,
[ADR-B2R0](../decisions/entries/B2R0-choices-of-the-move-of-the-certify-auto-focus-step-and-no-one-stop-mechanism.md)
items 4 and 5, [ADR-CM2T](../decisions/entries/CM2T-camera-identity-and-the-record-writer-leave-certify.md) item 4).

**Speed settings of the certify tests [A, [ADR-59M0](../decisions/entries/59M0-choices-of-the-certify-test-speed-lane.md)].** No product file changes for them. Each keeps each check at the
same strength or makes it stronger, or is an answer of the owner in
[ADR-J0T5](../decisions/entries/J0T5-decisions-of-the-user-on-the-test-speed-review.md):

- The autouse fixture `no_progress_gap` (`skellycam/tests/certify/conftest.py`) sets `run.PROGRESS_GAP_S` to 0.
  T-CERT-17 sets the real value back and keeps its gap check.
- `_std_caller` (T-CERT-01, 18, 33) is a spawn child, so it puts the fakes of conftest.py in place itself: no
  certify test starts a real Quick Sync check. T-CAP-171 and T-CAP-244 run the real checks.
- `GRACE_S` is 0.5 in review2 N4 and in T-CERT-218; `test_review_9` keeps the real `GRACE_S`. T-CERT-15 keeps the real
  heartbeat limit of 10 s in its camera processes (the owner refused a shorter limit, Q1282).
- T-CERT-12 and T-CERT-92 use `hang_s=1.0`. T-CERT-164 uses a stand-in session, as T-CERT-172 does.
- T-CERT-272 `[hang]` and T-CERT-274 `[hang]` use `hang_s=1.5`. The certify tests that start real camera processes
  use the 20-frame warm-up (`warm_up_frames=20`). T-CERT-151, T-CERT-12, T-CERT-92, T-CERT-293, review2 N1 and each
  script with a field of the live changes keep 90 frames
  [[ADR-29WR](../decisions/entries/29WR-the-20-frame-warm-up-in-the-certify-capture-and-server-tests.md), proposed].
- Events start the stops in place of fixed timers: review2 N2 cancels when the fake hang starts
  (`hang_started_ns`); review2 N3 cancels 0.2 s after the fake close starts (`closes`); in `test_review_9` the
  clock of the caller modules (`JumpingClock`, `patch_clock`) jumps past the session limit at the first step after the result of
  `<label>:opens`. review2 N6 is a part of N3.
- `test_session_child_runs_the_product_path` has only the `full` case.
- A certify test that runs longer than 10 s on the Windows development machine has the marker `certify_slow`, so that
  the quick set leaves it out and the full run runs it (Q1587, [ADR-EZA2](../decisions/entries/EZA2-decisions-of-the-user-on-the-quick-set-markers-and-four-test-fixes.md)). These got it on 2026-12-14: T-CERT-01/18/33,
  T-CERT-15 (each case), T-CERT-93 B1, T-CERT-103 `[child]`, T-CERT-133, T-CERT-165 `[limits0]`, the
  `test_t_cert_209_the_killed_tree_is_gone` half of T-CERT-209, T-CERT-261, T-CERT-278,
  `test_t_cert_283_each_wait_just_under_its_limit`, T-CERT-305 `[limit]`, review 3, review 9, review2 N3,
  `test_session_child_runs_the_product_path` and `test_session_child_a_cancel_closes_the_session_group` (its
  name before ADR-BE76: `test_session_child_a_cancel_kills_the_session_tree`).
- The two session-child tests that stop the run during the open (a kill in review2 N4, a cancel in
  `test_review_2_and_5`) stop it when the fake open has begun: the helper `AtOpen` of `test_certify_review.py` polls
  `FakeLog.opens`, not a timer. When the open does not begin before the run returns, no stop comes, and the test
  fails. `AtOpen.check()` asserts that the stop came before the open ended: `FakeLog.first_read_sample_ns` was still
  0 just after the stop. The run gets the budget `AtOpen.BUDGET_S` (120 s)
  [A, [ADR-V9YH](../decisions/entries/V9YH-choices-of-the-n4-kill-trigger-lane.md)].
- The owner kept these waits (rule Q912; Q1283 to Q1285 of part 5 of
  [ADR-J0T5](../decisions/entries/J0T5-decisions-of-the-user-on-the-test-speed-review.md)): (1)
  `asyncio.to_thread(time.sleep, 1.1)` of the settings step of `session.py` stays: a shorter wait on the virtual
  clock loses the check of the `later` value of `settings-stick:holds` in the thread tests; (2) `EXIT_LIMIT_S`
  stays 5.0 in the `no-exit` case of T-CERT-15; (3) `close_delay_s` stays 2.0 in review2 N3.

| ID | What it does | Pass criterion |
|---|---|---|
| T-CERT-01 | 3 OS. `certify_plan("quick")` and `("full")` with a fake enumeration of 0, 1, 4 and 8 cameras and 4 virtual cameras, a fake evidence file with one `verified` model, and a fake `camera_checks.json` that holds one other model. | The fields of C 2.6; empty `downloads` and `system_changes`; `risks` empty for `quick` and the sentences of 8.4 for `full`; `total` equal to the count of checks that the run then reports, with no `session:exit` [U Q1429] (with no camera to check, the run also reports `detect`, 9.1); `seconds_estimate` = min(30, ⌈20 + N/4⌉ + 10) for quick (0 with no model to check) and by 16 for full; `evidence` and `checked` of each camera; `details.unchecked` holds neither the checked nor the reviewed model; the checked model counts in `total` (2.4); with each model reviewed, quick has `total` 0; no activate call; `comtypes` not imported in the caller. |
| T-CERT-02 | `certify("slow")`, `certify_plan("")`. | `ValueError` [C 2.2]. |
| T-CERT-03 | 3 OS. Quick with 4 fake cameras of 3 models. Validate the report. | Each required field of C 3.1; the schema id `skellycertify.report/1.6.0`; `kind` = level; each name matches C 3.4 and is unique; each check has one result, never `partial`; each `fail` and `not-run` has a reason of C 5.2; each `numbers` value has an allowed type; each summary item has a `group` of C 3.7, a `name` of 1 to 80 characters, a `device` of at most 40 characters or `null`, a `reason` only for `skipped`; the `module` of each camera check equals the `name` of its summary item [C 3.4]. |
| T-CERT-04 | Fakes with planted values: a host name and a user name in a camera name, a path, a MAC-like string, a serial, `take.mkv`, a long string. | C 6 rules 1 to 11 hold; the planted values are gone. |
| T-CERT-05 (replaced by T-CERT-94) | Camera names: `Alex's iPhone Camera`, `Kamera’s Webcam`, a name with the host name, `HD Webcam (SN 12AB34CD56)`, `USB Video Device`. | `iPhone Camera`, `Webcam`, `Camera vvvv:pppp`, `HD Webcam`, `USB Video Device`. |
| T-CERT-06 | 3 OS. No camera attached. | Quick: no row in `checks` [U Q1458]. Full: `detect` `pass` with `cameras` 0; each check that needs a camera `not-run` `no-camera`; no `fail` in the report; the self-checks run; no `camera` summary item; `no-camera` in `evidence.reasons`; no row written to the record of checked models. |
| T-CERT-07 | 3 OS. Quick with 4 good fakes of 4 models. | Each check of the five groups (3.4) `pass`; 4 summary items `pass` in detection order; no row in `Checks that did not pass:`; the work folder is gone; each camera is `healthy` or `restored` with no cleanup row and no notice. |
| T-CERT-08 | 3 OS. The generic-camera pattern (T-CAP-17), bright frames. | `rate` `fail` `rate-low`; summary item `fail`. |
| T-CERT-09 | 3 OS. The same with dark frames (mean 10). | `rate` `not-run` `too-dark`; summary item `partial`. |
| T-CERT-10 | 3 OS. A fake in use at the open, beside two good fakes of other models. | `opens` `not-run` `camera-in-use`; its checks `not-run`; its summary item `skipped` with `reason` `busy`; the run is not refused (no `cameras-busy`); no retry (open count 1); no row of that model written to the record of checked models. |
| T-CERT-11 | A fake refused for bandwidth in the group that opens alone. | `<label>:opens` and `<label>:rate` `pass` (the retry decides them); `group:open` `fail` `usb-bandwidth`. |
| T-CERT-12 | 3 OS. A fake that hangs at the open. | `opens` `fail` `hung`; later checks `not-run` `prior-failure`; never opened again (phase G included); cleanup `release:<label>` `camera-wedged`; one notice `camera-wedged` with the cleaned name [C 3.8]; `<model>:gate:no-hang` `fail` in `full`; the others complete. |
| T-CERT-13 | 3 OS. Settings: a fake whose exposure reads back -5 for a set -7; one that reverts after 0.5 s; one whose image does not change; one with a mean of 240; one macOS fake with no manual exposure. | `settings-stick:readback` `fail` `readback-differs`; `:holds` `fail` `setting-reverted`; `:image-effect` `fail` `no-image-effect`; `:image-effect` `not-run` `too-bright`; `:readback` `not-run` `no-manual-exposure` with the warning `no_manual_exposure`, `:holds` and `:image-effect` `not-run` `no-manual-exposure`, no `fail`; each summary item `partial`. |
| T-CERT-14 | 3 OS. Native JPEG: a fake that gives YUY2 encoded by skellycam (after 3b); a fake with a cut JPEG; a fake with a SOF of another size; a fake with no DHT. | `native-jpeg:format` or `:not-reencoded` `fail` `no-native-jpeg`; `:valid` `fail` `jpeg-damaged`; `:size` `fail` `jpeg-size-differs`; each check of the last fake `pass` with `dht_inserted` > 0; each other check of each fake keeps its own result. |
| T-CERT-15 | The session child ends with `os._exit(5)`; sleeps past its limit with a grandchild; gives its result and does not end; gives bytes that are not a result. | the running check `not-run` `crashed` with `exit_code` 5 (a crash blames no check, 19.2 items 8 and 13) [U Q817]; `fail` `timed-out` and no process left; `<name>:exit` `record-only` `hung-at-exit`; `fail` `bad-output`. |
| T-CERT-16 | 3 OS. Cancel during the quick apply, during the quick take and during phase F of a full run with three fakes, one not yet opened. | The checks that ended keep their results; the running and later checks `not-run` `cancelled`; no kill: the running check ends, no new check starts, and the session closes its group with the restore (9.3 [U CR29]); phase G opens no camera and gives no cleanup row for a healthy fake; the fake that was not opened gets no open; no process left; the work folder is gone; `cancelled` in `evidence.reasons`; the record of checked models gets rows only by the rule of 2.5. |
| T-CERT-17 | 3 OS. A progress spy that logs each message and each fake source call in one ordered list; checks that last 10 ms; a progress callable that raises. | `starting` first, `done` last; before each check, also each computed check and each roll-up check, a message whose `step` is `{"section": null, "name": <that check>}` comes before the first source call of that check; each item of `checks` has `section` `null`; at most 10 messages each second, and no step message dropped; each is JSON; after the raise, no more calls and the run completes [C 2.3]. |
| T-CERT-18 | `sys.stdout` and `sys.stderr` `None`, `sys.frozen` true, in a spawn child. | The report is complete; no read of stdin [C 2.5]. |
| T-CERT-19 | 3 OS. The selection rule with the mode lists of the C930e, the C922, the Kiyo Pro, a 4K camera, a 640x480-only camera, a YUY2-only camera, and two C922 fakes. | The exact checks for each, in the phase order of 2.3: identity, modes and rates (C) before the sweeps (D), the group and self-checks (E) before the risky checks (F); the 60 fps checks, the Auto search at 60 and the cycles in phase F; on Linux and macOS the probes of phase P (10.9) after G2 and after the OpenCV block of 10.8, then phase R, then H, the Kiyo Pro last [YR30 5]; `<base>` `640x480@30` for the 640x480 camera; `no-mjpg-mode` for the YUY2 camera; the second C922 gets its quick claims and `not-run` `same-model` for the camera block (if question 4 is yes). |
| T-CERT-20 | 3 OS. A fake with no 1080p, no 60 and no focus control. | `rate:1920x1080@30` and `rate:1280x720@60` `not-run` `no-mode`; `control:focus` `not-run` `control-absent`; no `fail`; `controls.focus` of the row is absent. |
| T-CERT-21 | A fake with the rates of table cap 10.5. | `cliff` -5 for the Logitech table and -7 for the Kiyo Pro table; the sweep stops after two `too_slow` steps. |
| T-CERT-22 | 3 OS. A fake that declares 60 and delivers 30 at each exposure; one that delivers 60 only at -7. | First: the product falls back [req 2.4]; `rate:<w>x<h>@60` `fail` `rate-low` with `fell_back` true; the sweep and the Auto checks at 60 `not-run` `prior-check-failed`; the summary item stays at its base result. Second: `pass`. |
| T-CERT-23 | 3 OS. SkellyCam Auto in a dark scene: the search holds its result with `add_light`, and the check ends `too_slow`. | `auto-exposure:searched:<base>` `pass`; `auto-exposure:holds-rate:<base>` `not-run` `too-dark`. |
| T-CERT-24 | 3 OS. Quick with 4 fakes and with 1 fake on the virtual clock of the product (ADR-HP7D); then a 50 s delay planted in the apply; then two retries alone with 20 s used. | The quick part ends within 30 s plus phase G; with 4 fakes the checks of 4.2 to 4.5 complete, in the order of 4.1, and `self:hang-100ms` is `not-run` `over-budget` when less than 10 s remain; with the delay, the apply is stopped at 30 s, its child killed with its tree, and its checks and each later check are `not-run` `over-budget` [C 5.3], never `fail`; with 20 s used, the retries are `not-run` `over-budget` and the take runs. The wall-clock form has the marker `certify_timing` and runs only on a local system. |
| T-CERT-25 | 3 OS. Each self-check with fakes, and each with a planted fault of one of its checks (a 150 ms gap; a hung process that does not end; a take that does not finish; unequal rows; a camera process that does not end in 15 s; a source not closed; a healthy camera marked `dead`; a torn read that passes; a lapped read that passes). The spin case of `self:idle-cpu` has the marker `certify_timing`. | Each check `pass`; with a planted fault only the check of that fault `fail`. |
| T-CERT-26 | 3 OS. Two fakes of one model. | Labels `.0` and `.1`; one summary item for the model [C 3.7]; `<model>:units` with `units` 2; a cleanup row of `.1` has the `module` of that item. |
| T-CERT-27 | Versions `2.0.0a6` and `2.0.0-a6`; `tree_modified` true; the option `cameras` with one of four labels. | `no-version` only for the first; `modified-tree`; no `partial-run` for the part. |
| T-CERT-28 | Cleanup after a pass, a crash, a time-out and a cancel; a locked file in the work folder; an old work folder with and without the marker; a file of the person in `recording_folder`. | The work folder is gone, or `not-deleted`; the marked old folder is gone; the rest stays. |
| T-CERT-29 | Search the report, and the files that the run wrote outside the work folder. | No media file, no string that ends with a media extension, no frame bytes, no path. |
| T-CERT-30 | 3 OS. Each reason code, each notice code and each `limits` code that the code can emit, against `skellycam/REASON_CODES.md`. | Each is in the file with one sentence; each notice code also has its text for the person [C 5.4]. |
| T-CERT-31 | 3 OS. Each check name that the code can emit, with the longest backend, `nousb-nousb`, index 9, rate 29.97, the longest group and condition, and the longest probe and control; also the names of section 20 (`<label>:in-use:other-program`, `<label>:in-use-mid-take`, `probe:<model>:hog-mode`, `<label>:control-read:gaps`). | Each matches the pattern; the longest has 75 characters. |
| T-CERT-32 | 3 OS. Patch the rate limit of `rate_check.py` and the stall limit of the take; spy on `CameraGroupManager`, `start_take` and the source factory; set `SKELLYCAM_WINDOWS_CAPTURE`, `SKELLYCAM_LINUX_CAPTURE` and `SKELLYCAM_MACOS_CAPTURE` to `opencv`. | The result follows the patched product limits; each open goes through the calls of 2.2; the native source is used; the session never creates the OpenCV source. In `full` with `SKELLYCAM_WINDOWS_CAPTURE=opencv` and the option `opencv_checks=True` [U Q1224], only the block of 10.8 creates a source of its own, and the session opens stay native [U Q1066]; after the block, the re-check of 8.3 runs for each camera with "before" values, and its result is in the report. |
| T-CERT-33 | Quick and full with fakes; list the sockets of the process tree. | No listening socket. |
| T-CERT-34 | 3 OS. Phase G with fake sources that keep the "before" values and restore them at each close: a fake whose controls were manual -6 and auto focus before the run; a fake whose restore at the close reports `restore_ok` false; a fake whose second open reports other "before" values than the first; a fake that fails the plain open of `full`; each case at `quick` and at `full`. | Quick: `healthy`, `camera-not-restored`, `camera-not-restored`, and no extra open in phase G. Full: `healthy`; `camera-not-restored`, or `restored` when the plain open sets the value back with a good read-back; `restored`; `camera-wedged`. |
| T-CERT-35 | The disk benchmark with a fake file object at 50 MB/s, one that stalls 2 s, and a folder with too little space. | `write_mb_per_s` 50 ±5 %, `cameras_1080p30_typical` 8, `worst` 2; `fsync_ms_max` ≥ 2000; `not-run` `disk-full`; the file is gone. |
| T-CERT-36 | The evidence file: rows with a missing field, a wrong state, an unknown limit code; the proposal tool with reviewed fake reports (3 from 2 systems; 3 from 1 system; 1 maintainer). | The checker refuses the bad rows; the tool proposes `verified` for the first and third, not for the second. |
| T-CERT-37 | 3 OS: the native sources with the fake layers of [ux 6.2] (`FakeV4L2System`, `FakeAVLayer`) that break one assumption each (decoded buffers only; a clock that is not the arrival clock; samples after arrival; no sequence; a wrong exposure unit; auto that comes back; a config value that does not read back at a later open; a granted size that differs; an id that changes; `EBUSY` at `S_FMT`; `ENOSPC` at `STREAMON`; no permission; a segfault in the camera process; a call that never returns). | Each breaks only its own checks, with the reason and the numbers of 10.2; the other checks of that camera still run; the crash gives `crashed` with `exit_code` (product code `process-ended`); the hang gives `hung` with the `call`; no permission gives `not-run` `no-permission`; the run ends in its limits. |
| T-CERT-38 | Hardware, Windows: quick on the four test cameras (C922, C930e, Kiyo Pro, generic). | Three summary items `pass` (or `partial` with the reason), the generic `fail` with `<label>:rate` `fail` `rate-low`, each `group:take` check `pass`; the quick part within 30 s; each camera `healthy` or `restored`. |
| T-CERT-39 | Hardware, Windows: full on the four test cameras. | The facts agree with the measurements of sections 5 and 8 (the Kiyo Pro 60 mode `fail` `rate-low`, the C922 60 mode `pass` with `ok_at_m7`); the risky checks run last; each camera ends `healthy`, `restored` or with `camera-wedged`. |
| T-CERT-40 | Hardware, Linux and macOS: full on the test cameras through the native sources. | Each check of 10.2 has a result and its numbers; the report agrees with the `--plan` runs of the research suites on the same system. |
| T-CERT-41 | 3 OS. `camera_checks.json`: quick runs with fakes whose items end `pass`, `partial` (too dark), `fail`, `skipped` (busy) and `partial` with no unit that judged `opens` (cancelled; no access); two fakes of one model; a fake with no USB ids; then a change of the OS key in one platform (Windows 11 26H2 to 27H2); then a change of the platform (2.5, [ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)); then a new skellycam version; an old row with no `platform`; a file that does not parse; a row with a missing field. | One row for each model by the rule of 2.5 (`pass`, `fail`, and `partial` with a judged `opens`), with the fields of 2.5 and `controls` keyed by `control_path`; `device` `nousb:<raw name>` (2.5, T-CERT-127); after the OS key change, no model in `details.unchecked`; after the platform change, each model in it; after the new version, no model in it; an old Windows or macOS row counts by the text of its `os_key` before the first space, and an old Linux row counts on each kernel; the bad file and the bad row count as no row, certify writes a new file and does not raise; no row holds a serial, a path or a `camera_id`; the file is not in the work folder and stays after the cleanup. |
| T-CERT-42 | 3 OS. The pop-up flow: a fake enumeration with three cameras, two of one model; the record holds the third model; `certify_plan("quick")`, then `certify("quick", cameras=details.unchecked labels)`. | `details.unchecked` has one item (the first camera of the unchecked model); the run checks only that camera; no `partial-run` in `evidence.reasons`; after the run, `certify_plan("quick")` gives an empty `details.unchecked`. |
| T-CERT-43 | 3 OS. Cameras busy: an open camera group in the app state of skellycam in the calling process; then a fake camera that a second process holds. | First case: each check `not-run` `cameras-busy`, `cameras-busy` in `evidence.reasons`, no source created. Second case: only that camera is busy (its checks `not-run` `camera-in-use`); the run continues and is not refused. |
| T-CERT-44 | 3 OS. The summary item rule of 3.4, as a table test over the results and reasons of the checks of the five groups for one and two units of a model; a model with no sequence number; a failed check of the full camera block; a failed probe; a `full` and a `quick` report. | Each case gives the item of the first of the four rules that applies (`skipped`, `fail`, `pass`, `partial`); no item is `record-only`; `time-gaps` takes the place of `sequence` for the model with no sequence number; a failed full block check or probe never changes the item; no check holds the item; the `full` items have `gate` `<model>:gate`, and the `quick` items have no `gate` field. |
| T-CERT-45 | 3 OS. SkellyCam Auto with a fake status that has `exposure_search` and `count` [req 1.5]: a fake that searches at the open and after the change to 60; one whose `count` does not rise after the change; one that does not search at the open; one whose search ends `failed`; one that stays `adjusting` for 30 s; one that reopens at the rate change inside the same camera process; one whose camera process is replaced by "apply again"; `search_exposure()` called in process. | `pass`; `fail` `auto-not-searched` for the two; `fail` `auto-search-failed`; `fail` `timed-out` 25 s after the apply response; the reopened camera and the replaced process `pass` (each `count` rose by one); certify reads `exposure`, `exposure_found_at_fps` and `exposure_search`, and never calls HTTP or the pause route. The rule that no source sets the camera's own auto is tested by its owner (T-REQ-15); this test cites it. |
| T-CERT-46 | 3 OS. The diagnostics reader: the fake Media Foundation, V4L2 and AVFoundation sources give `diagnostics()` with the keys of [ux 4.6.2], one with a missing key and one with a value outside the vocabulary; `frame_log` with 64 rows. | Each number of 10.2 that has a diagnostics key comes from that key; a missing key gives `null`, never a crash; a value outside the vocabulary is not copied: the number is `null`; `frame_log` is never copied into `numbers`. |
| T-CERT-47 | 3 OS. The local pass: `full` runs with fakes where each gate check passes; where `native-jpeg:valid` fails; where `exposure:<base>:readback` is `not-run` `no-manual-exposure` (each exposure route `no`); where `settings-stick:image-effect` is `not-run` `too-dark` only; where a `cycles` check hangs; a `quick` run where each check passes. | The `full` model row of the first run has each `gate` value `pass` and `turn_on` `pass`, and with its `pipeline` row of the same `turn_on_utc` it is a local pass of the system (OS key, backend and ABI, 11.3); the second and fifth rows have a `gate` value `fail` and `turn_on` `fail`, and give no local pass; the third row has `controls.exposure` `{"v4l2": "no"}` and `turn_on` `fail` (the exposure part of 11.3, YR30 6), and gives no local pass; the fourth gives a local pass with `{"v4l2": "unproven"}`; the quick row gives no local pass with no `verified` system row in the shipped file (T-CERT-224). |
| T-CERT-48 | 3 OS. Native JPEG hash compare: a fake source whose frames have no DHT, so the shared loop inserts one; a fake whose ring slot differs in one byte from the hashed bytes of the same `source_frame_number`; hashes after the first `ready`, then a live change to -8, then a record start. | The first passes with `dht_inserted` > 0 and `hash_equal_source_ring` true; the second fails with `jpeg-damaged`; `source-equals-ring` uses the set of the first `ready`, read before the live change; the live change does not re-arm the set; the set of the record start is compared with the MKV blocks; each hash is compared with the slot of its own frame number. |
| T-CERT-49 | 3 OS. `certify("quick", test_media_dir=<a temporary folder>)` and `certify_plan("full", test_media_dir=...)`. | Both accept the option; the run writes and deletes nothing in that folder; its path is in no report and no progress message. |
| T-CERT-50 | 3 OS. Interrupted run: a progress spy; the session child is killed during `group:take`. | Each item of `checks` of each message carries `reason`, `module` and `numbers` after its check ended; a module report built from the last message by C 2.5 has `group:take` `fail` `crashed`, the checks that did not end `not-run` `interrupted`, and `interrupted` in `evidence.reasons`; it validates as T-CERT-03. |
| T-CERT-51 | 3 OS. Report file layout with the freemocap writer fake: a run with a `partial` model that has a `not-run` check, a `skipped` (busy) model, a failed camera check and a wedged camera. | The camera table shows `partial` and `skipped (busy)`; `Checks that did not pass:` lists the `fail` check and the `not-run` check of the `partial` model with its camera name in `Module`, and no `not-run` check of a `pass` item [C 4.2 part 7]; `notices` holds `camera-wedged`; the disk figure is in `numbers` of `system:disk-benchmark`, not in a `benchmark` item (11.6). |
| T-CERT-52 | 3 OS. macOS probe sequence with `FakeAVLayer`, a fake CoreMediaIO and a fake IOKit layer: two C922 units, one Kiyo Pro, one C930e; each approach available. | The probes run for one unit of each model only; the steps in the order of 10.7, all in phase P after phase F, steps 1 to 6 first and steps 7 to 9 last [YR30 5]; the Kiyo Pro last in each step; one camera at a time; the product session of a camera is closed while its probe runs; A4 runs only after A1 or A3 gave a manual path; A7 and A8 only when A5 and A6 failed, and A8 also when A7 worked; each probe check has the `module` `macOS probes`; no call of `USBDeviceOpenSeize`, `USBInterfaceOpen` or `.deviceCapture`. |
| T-CERT-53 | 3 OS. The proof rule for a control with the fake layers: a read-back equal to the set value with no luma change; the luma rising with the value (ratio 1.5) on an `ev` route; the luma falling as the value rises; a frame rate that falls to 15 fps at 62.5 ms on a time-unit route; a luma of 5; a frame gap of 3 times the baseline during an endpoint-0 write. | `fail` (`appears`, `no-image-effect`); `pass`; `fail` `no-image-effect`; `pass`; `not-run` `too-dark`; `fail` `frame-gap`. Each check is `probe:<model>:<approach>:<control>`. |
| T-CERT-54 | 3 OS. The proof rule for a JPEG: block buffers whose DQT equals the reference of the model (VID:PID); whose DQT equals the B4 reference at quality 0.9; a model with no reference; no DHT for a model whose reference has none; a DHT with a matching DQT; only decoded image buffers. | `pass`; `fail` `not-camera-jpeg`; `not-run` `no-reference`; `pass`; `pass` with `dht_added_by_os` true; `fail` `not-camera-jpeg`. `b3-nil` and `b4-apple-jpeg` are `record-only`. |
| T-CERT-55 | 3 OS. Drop rules: no evidence row; a maintainer-accepted row with `b1-empty` `pass`, `a1-cmio-native:exposure` `pass` on two models and `a2-cmio-absolute:exposure` `pass` on one; a local `full` row with the same results; a row of another OS key. | Each probe runs; B2 except `b2-dmb1`, B4, B5, B6 do not run; for exposure both A1 and A2 stay (each works on a model), and A5 to A8 for exposure do not run for the models with a proven route; each probe runs with the local row; each probe runs with the other OS key. |
| T-CERT-56 | 3 OS. Wedge and restore: the fake Kiyo Pro gives no frame for 2 s during A5; a fake C922 whose exposure is changed by A1 and by A6; the B5 movie file. | The Kiyo Pro is marked dead: no later probe, no later check (`prior-failure`), no open in phase G, cleanup `camera-wedged`; the C922 values go back through CoreMediaIO after A1 and through endpoint 0 after A6, and phase G reads the "before" values; the `.mov` is gone after B5 and no file name of it is in the report. |
| T-CERT-57 | 3 OS. The plan and the estimate on a fake macOS with one, two and four models. | `seconds_estimate` follows 10.7 and 16 (about 10, 16 and 27 min); no probe row on Windows and Linux. |
| T-CERT-58 | 3 OS. The 60 fps fall back [req 2.4] on a group of two fakes: one holds 60 at -7, one does not. | The product answers with configs at 30 and `rate_fallback`; the failing camera's `rate:<w>x<h>@60` `fail` `rate-low` with `fell_back` true; `group:take-60` checks `not-run` `prior-check-failed` or `one-camera`; no `camera_failures` entry. |
| T-CERT-59 | 3 OS. Each time limit of 9.3 beyond quick with a planted sleep: a camera block, a group take, a self-check, `system:disk`, the benchmark, phase G, and each kind of probe child. | Each gives `fail` `timed-out` at its limit; no process is left; the next check starts. |
| T-CERT-60 | Linux. A fake camera process that stays in an uninterruptible wait (a stand-in that ignores the kill). | `hung` with `numbers.unkillable` true; the camera state `replug`; the report returns within the limit. |
| T-CERT-61 | Windows (fakes). `system:camera-apps` with a fake process list that holds two names of the allow-list and one other name. | Two booleans true, the others false; no process name outside the list is in the report. |
| T-CERT-62 | 3 OS. `system:kernel` with fake diagnostics of the kernels 6.10, 6.12.81, 6.14 and 7.0. | The quirk numbers of 6.2 for each; on Windows and macOS no `system:kernel` row. |
| T-CERT-63 | 3 OS. `probe:camera-holders` with a fake `/proc` where `pipewire` holds one node and another process holds a second. | `pipewire` and `other` true; certify does not open the held cameras; their checks `not-run` `camera-in-use`. |
| T-CERT-64 | 3 OS. `self:scale-3` and `self:scale-12` (Q624f) with fakes on the virtual clock. | `record-only` with the CPU numbers; no pass rule. |
| T-CERT-65 | 3 OS. The check catalog of the certify code: each check that the code can emit, with its pass rule. | Each check has one pass rule or none (`record-only`); no check name is reused for two tests; each roll-up check `<model>:gate:<step>` and `<model>:gate` requires exactly the checks of 11.3, is `pass` only when each of them is `pass`, else `fail` `gate-check-failed` or `not-run` `gate-check-not-run`; `<model>:gate:no-hang` is an ordinary check with its own pass rule. |
| T-CERT-66 | 3 OS. A model with a `verified` row for this OS key, backend and ABI, beside an unchecked model. | Quick runs no check of the verified model; its summary item is `skipped` with `reviewed` [C 2.7]; it counts as checked; with only the verified model, quick has `total` 0 and runs nothing, also no `self:hang-100ms`. |
| T-CERT-67 | 3 OS. `notices` [C 3.8]: two wedged cameras and one camera not restored. | Three notices with the codes and `values.camera` the cleaned names; at most 8 keys each; no free text; each code is in `skellycam/REASON_CODES.md` with its text. |
| T-CERT-68 | 3 OS. The gate on a fake source with no sequence number (`sequence_available` false): a run with no long interval; a run with one interval of 3 periods; a fake with sequence numbers and a gap with no sequence gap. | First: `<label>:sequence` `not-run` `no-sequence`, `<label>:time-gaps` `pass`, `<model>:gate:sequence` and `<model>:gate` `pass`; second: `time-gaps` `fail` `frame-gaps`, the gate `fail` `gate-check-failed`; third: `sequence` `fail` `sequence-unreliable`, the gate does not pass. |
| T-CERT-69 | 3 OS. Certify and the record: a fake model with a local `full` row whose exposure is `{"v4l2": "no"}` and a shipped row that says the same; a full run. | Certify tries exposure again: the settings checks run and judge; no check is `not-run` because of the row; the new row holds the new results. |
| T-CERT-70 (replaced by T-CERT-94) | 3 OS. Report privacy for the Markdown part: camera names `Cam <x>`, `See https://x`, `www.cam.example`, `Cam 192.0.2.7` (a documentation address); a `host` with unknown fields. | The cleaned names hold no `<`, `>`, `](`, `]:`, `://`, `www.` or IPv4 address; the unknown `host` fields are left out or `null`; no object has a key two times [C 6 rules 17, 19, 20, C 3.3]. |
| T-CERT-71 | 3 OS. A `full` run with a fake model whose `settings-stick:image-effect` fails and whose gate passes; the proposal tool of 11.5 with that report from a maintainer. | The summary item is `partial` with `gate` `<model>:gate`; the tool proposes `verified` with `not_passed` holding `settings-stick:image-effect`, `fail`, `no-image-effect`; a `skipped` item gives no row [C 7.2]. |
| T-CERT-72 | 3 OS. Two models with one cleaned name, one `fail` and one `pass`. | Each model gets the row of its own summary item (2.5). |
| T-CERT-73 | 3 OS. A fake that hangs at the live change (8.3), in a full run. | The running check `fail` `hung`; the later checks of that camera `not-run` `prior-failure`; `<model>:gate:no-hang` `fail`; `release:<label>` `camera-wedged` and its notice; no second open. |
| T-CERT-74 | 3 OS, session child. A cancel, and the end of the budget, while a camera is in the middle of its open. | `cancelled` or `over-budget`; the camera is never opened again; `camera-not-restored` with its notice; the call returns within the bound of 9.3; no process is left. |
| T-CERT-75 | 3 OS, session child. The caller dies during a run; a time-out of a full run. | The session child closes its cameras (each source is closed) and ends with its camera processes; at the time-out each camera process closes its source before the rest of the tree is killed; no record row after a time-out. |
| T-CERT-76 | 3 OS. A second run while the lock of 9.5 is held; a record file that cannot be written; `abandon` with `cancel` [C 1.6.0 2.4]. | `cameras-busy` and no work folder; the cleanup row `write-record` and a returned report; after `abandon`, `cancelled` rows and no record row. |
| T-CERT-77 | 3 OS. The build file of 3.5.2: a valid file (40 hex, `false`); no file; a commit of 39 hex digits; a `tree_modified` that is a string. | The first gives the commit, `false`, and no `no-commit` or `modified-tree`; each other case gives `null`, `null` and both reasons; no run of an installed or frozen package runs git (3.5.16 [U Q1178]; T-CERT-199). |
| T-CERT-78 | 3 OS, session child. The failure facts of 3.5.3 with fake sources: an `IN_USE` HRESULT at the open; `E_ACCESSDENIED` at `ActivateObject`; a first-frame time-out, then a hang in the reader release; a hang in a live control change; a camera process that ends with 0xC0000005; a rate of 25.7 fps in a 30 fps mode. | Each failure row has each key of 3.5.3 with the values of the fake (for the third: `stage` `first-frame`, `call` `reader-release`, `first_fail_code` `first-frame-timeout`, `exit_code` 1, so the dict reached the main process before the hard end; for the fourth: `call` `set-controls`; for the fifth: `crashed` with `exit_code` 3221225477); a pass row and a filled row have none of the keys; each `opens` row has `stage`. |
| T-CERT-79 | 3 OS, virtual clock. The times of 3.5.4: a quick run of three fakes and a full run; a cancel. | Each row from a step in `checks` and `cleanup` has `t_start_s` and `seconds` (0 or more, 2 decimals); `t_start_s` does not fall in the order of the progress messages; the checks of one message share `t_start_s`; a filled row has neither key; `group:take` rows have `take_seconds` and their `seconds` is the check time. |
| T-CERT-80 | 3 OS. The inventory of 3.5.5 with a fake detection and a fake `usb_facts`: two units on one controller, one on a second controller, one behind a hub, one non-PCI controller; a `usb_facts` that sleeps 10 s; a camera with 17 modes. | `details.cameras` has one item for each unit in the detection order, with each key, its type and its vocabulary; `controller` 0, 0, 1 in the order of first use; `hub_depth` 1 behind the hub; `controller_id` `null` for the non-PCI controller; the slow lookup gives `unknown` and `null` after 2 s and the run goes on; each mode matches the pattern; at most 64 modes. |
| T-CERT-81 (removed by Q595: no unit id) | 3 OS. The unit id of 3.5.10: a fixed key file and a fixed identity string (a test vector); two runs with one key; a deleted key; a key of 63 hex digits; a key file that cannot be written; two fake systems with two keys and one identity string. | The id equals the test vector; two runs give equal ids and `unit_ids_new` `false`; a deleted or bad key gives a new key file, other ids and `unit_ids_new` `true`; a file that cannot be written gives `null` ids and a complete run; the two systems give two ids; the key is in no report, no progress message and no record row; no id equals a `camera_id` of the run. |
| T-CERT-82 | 3 OS. The timing of 3.5.6: fake sidecar rows with a 7 s gap at a known time, arrivals on a 32 and 48 ms grid, a `missing` row; fake rate window keys; a rate check that fails with no ring frame; fake D-3 counters before and after the take; a `frame_log` of 64 rows. | `take_fps`, `interval_p95_ms`, `interval_max_ms`, `interval_max_at_s` (from `t0`), `grid_16ms_share` and the window changes of the D-3 counters have the expected values; the rate row has the window keys and `luma_mean` from `rate_luma_mean`; `grain_ms` 16 and `jitter_p95_ms` as computed; `time-gaps` and `sequence` judge the changes. |
| T-CERT-83 | 3 OS. The take facts of 3.5.7: manifests with each warning code twice; each `take_error` detail form of `take.py`; a `camera_dead` with `last_frame=none` and with a number; a manifest that cannot be read. | `take_warnings` is sorted, each code one time; `take_error_kind` and `take_error_camera` as the table; `first_gap_row`, `first_gap_from`, `first_gap_to` from the `camera_gap` detail; `dead_last_frame` only on the `rows-complete` row of the dead camera; `null` values with no manifest; no detail text is in the report. |
| T-CERT-84 | 3 OS. The CPU of 3.5.8 with a fake `psutil`: a known CPU time of the tree, known system samples, a process that starts in the window; a `psutil` that raises. | `cpu_cores_used` and `cpu_share_p95` on each `opens` row and each `group:take` row have the expected values; the late process counts from its start; the raise gives `null` and a complete run; `details.cpu_logical` is the fake count. |
| T-CERT-85 | 3 OS. The exposure and gain context of 3.5.9: fake diagnostics with "before" values, a range, an auto gain that rises from -7 to -8; a KS route with no range; a camera with no gain; a rate failure. | The keys of 3.5.9 have the values of the fake on the `settings-stick` rows and on the `rate` row; the KS route gives a `null` range; no gain gives `null` gain keys; the failed `rate` row has `exposure_before` and `exposure_before_auto`. |
| T-CERT-86 | 3 OS, fakes [U Q1704, [ADR-F915](../decisions/entries/F915-decisions-of-the-user-on-a-cancelled-check-the-skellyspecs-pin-and-t-cert-86.md); 3.5.11, 3.10 item 9]. A run with a check that fails, a check that is `not-run` `crashed`, and a check that passes, with the camera names and the device paths in the log lines; then six such runs, one after the other. | Each check that did not pass has its window file `<data folder>/certify/logs/<report id>/skellycam/<check>.log`; the check that passed has none; the camera names and the device paths are replaced in each window; only the windows of the 5 newest reports stay; no log line and no window path is in the report. While the pinned skellylogs has no `LogWindow`, the run writes no window, and the test skips with that reason. |
| T-CERT-87 | The validator `report_rules.py` gets one rule for each key of 3.5: its place, its type, its vocabulary or pattern, and its presence (the failure set exactly on the failure rows; `t_start_s` and `seconds` exactly on the rows from a step; one item of `details.cameras` for each unit). Reports with one planted fault each. | A report of T-CERT-07 and of T-CERT-78 has no problem; each planted fault gives exactly one problem. |
| T-CERT-88 | 3 OS. Privacy of 3.5: fakes with planted symbolic links (`\\?\usb#vid_...`), instance ids (`USB\VID_...`, `PCI\VEN_...&DEV_...`), location paths (`PCIROOT(0)#PCI(1400)#USBROOT(0)`), `/dev/video0`, a serial, the `camera_id` of each unit, and a failure text that holds a link. | None of the planted values, and no key `camera_id`, is in the report, the progress messages or the record; the validator gets patterns for `\\?\`, `usb#`, `USB\VID_`, `PCI\VEN_`, `PCIROOT(` and `/dev/video`, and a rule that no value equals a `camera_id` of the run. |
| T-CERT-89 | 3 OS. Size of 3.5.12: a full run of four fake cameras with each field at its longest form (64 modes of 80 characters, each failure key, each warning, each camera failed); a quick run of four fakes in the same form. | `json.dumps(report, indent=1)` has at most 131,072 bytes for the full run and at most 49,152 bytes for the quick run. |
| T-CERT-90 | Hardware, Windows: quick on the four test cameras, then a second quick run. | Each field of 3.5 that is built has a value of its vocabulary; `controller_id` and `usb_link` agree with the device manager; the two runs give the same `unit_id` for each camera that did not move; the report passes T-CERT-87 and T-CERT-88. |
| T-CERT-91 | 3 OS. Quick and full plans and runs with 4 fakes of 3 models, two of one model. | No row has the reason `not-built` for a check with no code, and no row has `same-model`; `details.not_built.camera` and `.run` hold each such name one time, sorted, with `base` for the mode of `<base>`; the plan `total` and `details.checks` count no such check; a check with code whose diagnostics key is `null` keeps `not-run` `not-built` and counts in `total` (3.6.1). |
| T-CERT-92 | 3 OS. Fakes that stop at each step: no MJPG mode; in use; a hang at the open; a rate failure; a cancel during the take; the end of the budget before the take. | Each such camera has one `<label>:not-reached` row with `not-run`, the reason of the first check that it stands for, `module` = the name of its summary item and `numbers.checks` equal to the count of the checks it stands for; each check that a progress message named keeps its own row; the last progress message has `done` equal to `total`, and no message has `done` above `total` (3.6.1). |
| T-CERT-93 | 3 OS, session child. B1: a fake that stalls after `ready` and before the settings change; one whose camera process ends there with `os._exit(3)`; one with a stream error in the take; one removed in the take [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md). | Each gets one `fail` row on the first check that has no result (`settings-stick:readback` `fail` `stalled`; `crashed` with `exit_code` 3; `stream-error`; `device-removed`), with the failure facts that have a value and `module` = its model; its other checks are one `not-reached` row; `<model>:gate:no-hang` is `fail` for the stall and the crash, `pass` for the removal; `details.cameras[].failed` names the row (3.6.1). |
| T-CERT-94 | 3 OS. Camera names of 9.4 with made-up firmware texts: `Caméra HD Pro`; `Kamera von Jürgen`; `Bob's Webcam`; `HD Webcam SN12AB34CD56`; `Logitech® C920`; `Primacam`; CJK `网络摄像头 HD`; Cyrillic `Веб-камера Logi`; Arabic, right to left, `كاميرا ويب`; Devanagari `वेबकैम`; decomposed `Came\u0301ra`; a name with U+202E inside; a name with U+200B (Cf, not a direction mark); a mixed-script spoof `Logitеch` (Cyrillic `е`); `Cam <x>`; `See https://x`; `www.cam.example`; `Cam 192.0.2.7`; `Cam 00-1A-2B-3C-4D-5E`; `Webcam.jpg`; a string of 70 letters with a mark at code point 60; the user name `李明` inside the text; a one-letter user name `a` with the text `HD Camera A1` and with `Camera a`; the host name inside a word; the Apple texts `Annas-iPhone`, `iPhone15`, a fullwidth `ｉＰｈｏｎｅ`, `iPad von Jürgen`, `FaceTime HD Camera`, `iMac Kamera`, `Continuity Camera`; a camera with no USB id and the text `李明的 iPhone`; the ids `046d:085c` and `4c4a:4a55` with the text `USB Camera`; a camera whose firmware text cannot be read; the texts `Anna's Mac` and `Mac Camera`; the id `046d:085c` with the text `Annas-iPhone`. | `Caméra HD Pro`, `Kamera von Jürgen`, `Webcam`, `HD Webcam`, `Logitech C920`, `Primacam`, `网络摄像头 HD`, `Веб-камера Logi`, the Arabic and the Devanagari texts unchanged (each mark kept), `Caméra` (NFKC composes it); the U+202E name with a space for U+202E (`Webcam HD` becomes `Web cam HD`) [U Q1428]; `Camera vvvv:pppp` for U+200B, the spoof, `Cam <x>`, the URL, `www.`, the IPv4 and MAC forms, the media extension, `李明` and the host name; the 70-letter string cut before the base of the mark; `HD Camera A1` kept and `Camera a` refused for the user name `a`; the Apple texts give their fixed classes; no USB id gives `Camera (no USB id)`; `046d:085c` gives `Logitech C922`; `4c4a:4a55` gives `USB Camera` with `name_usb`; the unreadable text gives `Camera vvvv:pppp`; `Anna's Mac` and `Mac Camera` give `Mac built-in camera`; `046d:085c` with `Annas-iPhone` gives `Logitech C922` (rule 1 before rule 2) [U Q1428]; no report holds a display name of the OS. |
| T-CERT-95 | 3 OS. `details.cameras[]` with fakes: a pass; a rate failure; a `too-dark` image check (full); a busy unit; two units of one model with different results. | Each unit has `result`, `failed` and `reason` by the rules of 3.6.3 (`pass`/`null`/`null`; `fail`/`rate`/`rate-low`; `partial`/`settings-stick:image-effect`/`too-dark`; `skipped`/`opens`/`camera-in-use`); `reason` is a reason code or `null`; the summary item of the model with two units follows 3.4. |
| T-CERT-96 | 3 OS. One number, one row: a quick and a full report of 4 fakes. | No two rows hold an equal `numbers` object; each key stands only on the row that 3.6.2 names; a `pass` row of `modes:granted` and of `detect:mjpg-mode` has no `numbers`; no row has `t_start_s`, `seconds` (except `detect` with no key), `failed_calls`, `window_frames`, `grid_16ms_share`, `grain_ms`, `exposure` on a rate row, `has_serial`, `unit_id`; `details.limits` holds each limit of 3.6.3; `measured_fps`, `take_fps` and `rate` have at most 2 decimals; no `clock:base` row on Media Foundation; one row of the pair `sequence` and `time-gaps`. |
| T-CERT-97 | 3 OS. A fake with 40 modes, one mode string of 50 characters. | `modes` has 32 strings of the largest area, each at most 48 characters; `modes_cut` is 8 (the long string and the 7 modes of the smallest area) (3.6.5); a camera with 32 modes or fewer has no `modes_cut`. |
| T-CERT-98 | 3 OS. Full with 4 good fakes of 4 models; with one model whose rate fails; with the sign-off checks faked as built and passing. | Today: each item `partial` (never `pass`), each `<model>:gate` and `pipeline:gate` `not-run` `not-built`, `details.gates` names `cycles` and `group:take-30:finished` with `not-built`; each record row has `"sign-off": "not-built"` and is no local pass; the plan has `risks` empty and `seconds_estimate` near 30; the failed model has `<model>:gate` `fail` and `details.gates` names its `rate`. With the checks faked as built: items `pass` and gates `pass` (3.6.4). |
| T-CERT-99 | 3 OS. The take with fakes: a CSV that does not read; a CSV with one row less; a `missing` row; a dead camera; a take of 2 s; a rate 1.5 % off in a take of 3 s and in a take of 30 s. | `rows-complete` `fail` `rows-differ` (two cases), `missing-rows` (two cases); `group:take:rate` `fail` `too-few-frames`; the 1.5 % case `pass` for 3 s and `fail` `group-rate-off` for 30 s; the report has no row `group:take:csv-rows`, `:no-missing` or `:frame-count` (3.6.2). |
| T-CERT-100 | 3 OS. The file `known_cameras.json`: the shipped file; a file with a key `46d:85c`, a name of 61 characters, a name with `<`, an entry with `usb3_capable` `"yes"`; keys with a product text: good ones, an empty text, a text with a serial number, two spaces, `<`, a second bar or a personal-device word. | The shipped file has the three entries of 9.4 with their `usb3_capable` (Kiyo Pro `true`, C922 and C930e `false`) and no `4c4a:4a55`; the checker takes each good key with a product text and refuses each bad entry. |
| T-CERT-101 | 3 OS. `clock:near-arrival` with fake `frame_log` rows: each sample 0 to 16.5 ms before its arrival; one with p5 at -60 ms. | The first `pass`, the second `fail` `sample-too-early`; the limit is read from `details.limits`; with `clock:base` `not-run` `clock-unknown` the gate needs only `before-arrival` and `near-arrival` (Q585). |
| T-CERT-102 | 3 OS. Counters in the take window: fake D-3 counters with `discontinuity_flags` 1 and `frames` 300 before the take, and 1 and 390 after. | The take rows hold `discontinuity_flags` 0 and `frames` 90 (3.6.6 item 4). |
| T-CERT-103 | 3 OS. The plan total with a clean exit and with a hang at exit. The clean exit runs in a thread session and also in a real session child (no `manager`, one fake camera). | The plan counts no `session:exit` [C 2.6; U Q1429]; with a clean exit no `session:exit` row and the last `done` equals `total`; with a hang, the row `record-only` `hung-at-exit`, which `done` does not count, and `done` equals `total`. The real session child ends by itself within `EXIT_LIMIT_S` after its result: no `session:exit` row. |
| T-CERT-104 | Windows, fake detection. Four fake cameras, one marked as dead; `certify_plan("quick")`, then `certify("quick", cameras=<the three other labels>)`. | The run lists the cameras with no activation; it reads the modes and activates only the three; the dead one gets no activate call, no row and no item; the labels of the plan and of the run agree (3.6.6 item 9). |
| T-CERT-105 | 3 OS. The two verdicts, rule (a) and (b): 4 fakes of 4 models; one fails `rate`; then one fails `ring-equals-mkv` while the others pass. | First: the model `fail`, the pipeline `pass`, the `rate` row `module` = the model. Second: the row `module` = that model, the model `partial`, the pipeline `pass` (quick) or `partial` (full today); each passing pipeline row has `module` = the pipeline name (3.6.10). |
| T-CERT-106 | 3 OS. Rule (c): 3 fakes of 3 models whose `records:blocks-decode` all fail. | Each row `module` = the pipeline name; the pipeline item `fail`; `details.pipeline.failed` names the first such row; the model items keep the results of their own checks. |
| T-CERT-107 | 3 OS. Rule (d): a `group:take:finished` that fails with `disk-stall` and no camera; `session:exit` `hung-at-exit`; a self-check that fails. | Each has `module` = the pipeline name and makes the pipeline item `fail` (the `record-only` exit row makes no `fail`); no model item changes. |
| T-CERT-108 | 3 OS. Rule (e): one model with two units; its `rows-complete` fails on one unit. | The row `module` = the model; the model `fail`; the pipeline `partial` with `details.pipeline.reason` `not-decided-one-model`; `pipeline:gate` not `pass`. |
| T-CERT-109 | 3 OS. The take with one stalled camera of four models: the take error names the camera; then no take error and one failed `rows-complete`; then two cameras fail. | The first two: the failed take row has `module` = the model of that camera, and the pipeline item does not fail; the third: the take row has `module` = the pipeline name; the summary has the pipeline item first, `group` `component`, `device` `null`, the name `<OS>, <backend>, native JPEG`; the record has a row with `device` `pipeline`. |
| T-CERT-110 | 3 OS. `system:recording-space` with fake volume facts: fixed with 412 GB; removable; network; 2 minutes free; a path, a share name and a volume label planted in the fake. | `volume_kind` and `minutes_free` as computed from `jpeg_kb_mean` and `measured_fps`; `pass`, `pass` with the notice `recording-volume-not-fixed`, the same, `fail` `disk-full`; none of the planted strings is in the report (3.6.11). |
| T-CERT-111 | 3 OS. `group:in-step` with fake sample times and arrival times. | `record-only`, never `fail`; `spread_source` `sample` when `sample_time_kept` is true, else `arrival`; `details.limits.in_step_ms` is one frame period; no gate requires it (3.6.11). |
| T-CERT-112 | 3 OS. `records:mkv-opens` with fake takes: a good MKV; an MKV with a broken index whose blocks still read at their sidecar offsets; an MKV with one frame less than the take; a good MKV with a CSV one row short. | `pass` with no `numbers`; `fail` `mkv-not-readable` (the byte-offset read alone would pass); `fail` `mkv-frames-differ`; `pass` (only `rows-complete` fails, `rows-differ`) (3.6.12). |
| T-CERT-113 | 3 OS. `bursts` with fake arrival times: even intervals; one camera that gives frames in pairs. | `record-only`; `burst_share` 0 and about 0.5; no gate requires it. |
| T-CERT-114 | 3 OS. The USB 3 capability and the notices with the sample data of 3.6.13 for Windows, Linux and macOS, the known list and `bcdUSB`. | `usb3_capable` and `usb3_capable_source` follow the order `os`, `list`, `bcd`; the notice only with `yes` on a `USB 2` link; the milder notice only with `possible`; no notice with `no` or `null`; no check row. |
| T-CERT-115 | 3 OS. `system:memory` with fake memory facts: enough; less free memory than the need; on Linux a `/dev/shm` of 64 MiB for four cameras. | `pass`; `fail` `memory-low`; `fail` `shm-too-small`; the need equals the sum of `ring_total_size` of the rings of the product; the open still runs. |
| T-CERT-116 | 3 OS. `group:take-again` with fakes: a good second take; a second take whose writer is not released. | `pass`; `fail` with the reason of the take; the first take keeps its own rows. |
| T-CERT-117 | 3 OS. `report:rules` with a good report and with planted faults (a path in a value, a bad reason code). | `pass` with no `numbers`; `fail` `report-rules` with `problems`, `report-rules` in `evidence.reasons`, the pipeline item unchanged; no text of a problem is in the report; the validator is in the package. |
| T-CERT-118 | Windows, fakes. `system:camera-access` with the fake setting allowed, denied and unreadable. | Each case `record-only` with `access` `allowed`, `denied` or `unknown`; `denied` makes each camera `not-run` `no-access` and no `fail`; with `unknown` the opens run. |
| T-CERT-119 | 3 OS. `system:power` with fake facts, and a power plan with a name of the person. | `record-only`; `power_plan` from the closed list, `other` for the named plan, and the name is not in the report. |
| T-CERT-120 | 3 OS. `system:timer` on the virtual clock and with a fake sleep of 15.6 ms. | `record-only`; `sleep_1ms_p50_ms` 15.6; the check ends within 2 s. |
| T-CERT-121 | 3 OS. The catalogue after Q624 on an x86-64 and an ARM fake system. | No `system:backend`, `system:virtual-cameras`, `control:focus:sharpness`, `control:white-balance`, `control:power-line` or `timings` in the plan or in `details.not_built`; `<label>:control:autofocus` and `<label>:auto-off:af` are in the plan of `full` on `media-foundation` only, and not in `details.not_built` (5.4.1); `details.cameras` has `white_balance`, `white_balance_auto` and `power_line`; `self:scale-3` and `self:scale-12`; `self:idle-cpu` and the two ring self-checks on both systems; `identity:stable` and `identity:unique` stay. |
| T-CERT-122 | 3 OS. A full plan before the preview UI of step 4b exists. | `group:preview-during-take` is in `details.not_built.run` and not in `total`. |
| T-CERT-123 | 3 OS. Rule (b) and the count of the models: 3 models where one pipeline check fails on two and passes on one; 2 models where one stops before the take and the other fails `rows-complete`. | First: each of the two failing rows has the `module` of its model, the pipeline item does not fail. Second: rule (e): the failing model `fail`, the pipeline `partial` with `not-decided-one-model` (3.6.10). |
| T-CERT-124 | 3 OS. The gates by `module`: a take whose error names one camera of 4 models (Q621), with the sign-off checks faked as built. | `<model>:gate` of that model `fail`; `pipeline:gate` `pass`; each gate requires only rows with its own `module`. |
| T-CERT-125 | 3 OS. B1 and wedges: each camera of 3 models stalls after `ready`; one Kiyo Pro fake hangs in the open while a C922 fake fails `rate` in the same open. | First: each B1 row has the pipeline `module` (rule c), the pipeline item `fail`, the model items unchanged. Second: the Kiyo Pro item `fail`; the C922 `rate` row keeps its `module`, the C922 item `partial`, its `details.cameras` item has `blocked_by` = the label of the Kiyo Pro. |
| T-CERT-126 | 3 OS. No camera; a refused run (`cameras-busy`). | No pipeline item, and no row has a `module` (3.6.10). |
| T-CERT-127 | 3 OS. The record key of two cameras with no USB id and two OS display names, one of them in CJK. | Two rows `nousb:<raw name>`; no row is keyed by `Camera (no USB id)`; neither raw name is in the report (2.5). |
| T-CERT-128 | 3 OS. A quick and a full report of 4 good fakes. | No `pass` row holds a count of 0; no `exposure_set`; no `luma_at_m7`; `details.pipeline` has no `result`; `details.gates` has no item for a gate that is `not-run` only with `not-built`. |
| T-CERT-129 | macOS and Linux fakes. A full run with two models and a spy on each call of the source and system layer. | `<label>:usb3-trial` runs after phase G and before phase H; the BOS request is the last call of the trial and of the camera checks; the trial is not in quick and not on Windows; one row for the first unit of each model. |
| T-CERT-130 | macOS and Linux fakes. The guard: a fake interface whose vendor id, product id or release number differs from the registry or sysfs. | No request is sent; `bos_request` `null` and `bos_request_error` `FunctionTableNotVerified`. |
| T-CERT-131 | macOS and Linux fakes. The listing after: a camera that stays listed; one that is gone after the request. | `still_listed` `true` and no notice; `still_listed` `false` and the notice `camera-gone-after-usb-trial` with the camera name; the row stays `record-only`; no gate and no item changes. |
| T-CERT-132 | macOS and Linux fakes. The rows of the trial with each method answering, and with each method failing (no write access to usbfs, `kIOReturnNotOpen`, a missing `system_profiler`). | Each row is `record-only` with the `module` of its model and the keys of 3.6.13; each failure gives its class name in `<method>_error`; no row holds free text, a serial, a location id, a path or the product text; `usb3_capable` of `details.cameras` is the value of detection. |
| T-CERT-133 | 3 OS, session child [U Q646; the row: [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15]. Fakes that leave after their take checks: a process exit and a stall; a hang at the close; a process exit at the close. | Each gets `<label>:live-at-close` `fail` with the product code (`crashed` with `exit_code` 3, `stalled`, `hung`, `crashed`) and the failure facts that have a value; no written result changes; the model item, `<model>:gate:no-hang` and `<model>:gate` are not `pass`; a good camera has `live-at-close` `pass`. |
| T-CERT-134 | The build file of 3.5.2 [U Q647]: a wheel from a checkout; the sdist and a wheel from the sdist; a source tree inside another git repository; a git that fails or gives text that does not decode; the `datas` of `skellycam.spec`; the CI step of the installer. | The commit and the tree state in the wheel, in the sdist and in the wheel from the sdist; no commit for the tree inside another repository; no commit and no failed build for a git error; `skellycam.spec` takes the file into `datas`; the CI step writes the file before a step changes the tree. Built: the tree state comes from the tree rule of 3.5.16, and the file holds `tree_rule` (T-CERT-202 to T-CERT-204) [U Q1183, Q1193]. |
| T-CERT-135 | 3 OS; the Linux and macOS cases land with phase 7. `<label>:in-use` (20.2) with a fake holder in a second session child: the product refuses with `camera-in-use`; the product opens the camera (shared); the apply hangs. | `pass`; `fail` `not-refused` with `outcome` `shared`; `fail` `hung`. |
| T-CERT-136 | 3 OS; the Linux and macOS cases land with phase 7; the holder is an OpenCV holder child (Q812). `<label>:in-use:other-program` (20.3) with a fake holder child of the backend of the OS: a refusal; a shared open; a holder that gets no frame. On Windows, a fake activity report with and without the holder. | `pass`; `fail` `not-refused`; `not-run` `holder-failed`; `holder_seen` true and false on Windows, `null` on Linux and macOS. |
| T-CERT-137 | 3 OS; the macOS and Linux cases land with phase 7. `<label>:in-use-mid-take` (20.3) with fakes: Windows build 26100 where the product warns 1 s after the join and marks the rows; the same with no mark; build 22000; macOS with the in-use flag; Linux where the holder gets `EBUSY` at `VIDIOC_S_CTRL`. | `pass` with `warned_s` 1 and `marked` true; `fail` `not-marked`; `not-run` `no-shared-mode`; `pass`; `pass` with `control_blocked` true; `frames_lost` 0 in each case. |
| T-CERT-138 | 3 OS; the Linux and macOS cases land with phase 7, and the attached case is Windows only (the activity monitor). The run start (20.1): one fake camera with a streaming other process, one with an attached other process named `LogiTuneAgent.exe`, one free. | The first: `opens` `not-run` `camera-in-use` and each later check `not-run` `camera-in-use`; the second runs, with `others_attached` 1; no row, `details` or log line of the report holds `LogiTuneAgent`; `details.before_run` of the plan holds the line of 20.1. |
| T-CERT-139 | 3 OS. `probe:<model>:hog-mode` (20.4) with the fake AVFoundation layer: hog mode settable and the second session refused; not settable; settable and not exclusive; the set back to -1 fails. | `pass`; `fail` `hog-not-settable`; `fail` `hog-not-exclusive`; the camera state `replug`. On Windows and Linux no such row. |
| T-CERT-140 | 3 OS; the Linux and macOS cases of the held camera land with phase 7. Own processes (20.5): a camera that a skellycam group of another process holds; an open group in the calling process; a group of `CameraGroup.create_without_cameras` in the calling process. | The first: `not-run` `camera-in-use` for that camera, the run is not refused; the second: `cameras-busy`; the third: the run is not refused. |
| T-CERT-141 | 3 OS. `is_model_checked` (20.6 item 1): a record with a row of the model; a row of another platform; a reviewed pass in the known-systems file; a damaged record; no file. A spy on the capture libraries and on process starts. | True, false, true, false, false; no exception; no camera, child or capture library is touched. |
| T-CERT-142 | 3 OS. The complete state (20.6 item 2): a quick run of 2 fakes whose process ends during `group:take:finished`; a rebuild of the report from the last progress message by the rule of 9.8. | Each message holds each ended check with its full row; its `step` is the running check; the rebuilt report equals the report of a run that ends at that step, with `group:take:finished` `fail` `crashed` and the other planned checks `not-run` `interrupted`. |
| T-CERT-143 | 3 OS. `CameraGroup.create_without_cameras` (20.6 item 3) with two configs. | A group with no `CameraManager`; no process starts; no device is enumerated or activated; the attributes that freemocap names exist. |
| T-CERT-144 | 3 OS. The light data (20.7): a rate check that fails in the dark; a row `not-run` `too-dark`; a camera with no frame; quick and full plans. | `luma_mean` on each `rate` row from the ring or from `rate_luma_mean`; `null` with no frame; each plan has `lit-as-usual`; `details.limits.dark_luma` is 24 and `details.limits_uncalibrated` holds `dark_luma`. |
| T-CERT-145 | 3 OS. Host facts (20.8): a full report on a fake Linux system. | No row and no `details` key repeats a field of the host block of freemocap; `system:kernel` has no `kernel_major` and no `kernel_minor`, and it keeps `nodrop_param`, `clock_param` and the quirk numbers. |
| T-CERT-146 | 3 OS. The privacy list of the contract (20.8): the camera rows of a report with a planted key of each kind that the list of the contract forbids. Written after the contract has the list. | Each planted key or value is refused by the check that reads the list of the contract; the test holds no copy of the list. |
| T-CERT-147 | macOS fake, 3 OS. The permission (20.8): a quick run with the status `not-determined`. | Certify makes no request for the permission; `system:camera-access` gives the status, and each camera is `not-run` `no-permission`. |
| T-CERT-148 | 3 OS. The reason codes of section 20 (`not-refused`, `holder-failed`, `not-marked`, `not-warned`, `no-shared-mode`, `hog-not-settable`, `hog-not-exclusive`, `no-frame`, `read-gap`). | Each is in the list of section 15, and each reason that the checks of section 20 give is in it (the rule of T-CERT-30). |
| T-CERT-149 | 3 OS; the Linux and macOS cases land with phase 7. `<label>:control-read:gaps` (20.9) with fakes: (1) each read takes 3 ms and delays no frame; (2) each read holds the frames for 150 ms; (3) the fake has gaps of 150 ms also with the read off; (4) a read hangs. Then the local record and a product open of each model. | (1) `pass`, `reads_over_limit` 0, the row `control_read` `ok`; (2) `fail` `read-gap`, the row `control_read` `harms`, and a later take of that model has no read during the take (T-CAP-146); (3) `pass`: the gaps come from the camera; (4) `fail` `hung`, the camera state `replug`, `control_read` `harms`. `details.limits.control_read_gap_ms` is 100. |
| T-CERT-150 | 3 OS, fakes of the app page [U Q735, Q766, Q803, Q847]. A full run with a fake page result for the check `player-legacy-decode`: an `mp4v` tile, a WebCodecs tile, a tile switched by F6 and a tile that the core rule stopped; then a run with no app page; then a run before the v1 player code exists. | The row `player-legacy-decode` is `record-only` with the `module` of the pipeline item and blocks no gate; `details.player_legacy_decode` holds for each tile the fields of `player-legacy.md` 10.5 (T-LEG-79 checks their shape); with no app page: `not-run` `no-ui`; before the code: the name is in `details.not_built`. |
| T-CERT-151 | 3 OS, fakes (4.4) [ADR-2HW5]. (1) Quick and full, PROCESS workers: one camera hangs at the open (5 s), one good camera waits for it in `waiting`; no ring look of the session comes between the open of the rings and the judge of the open. (2) Quick and full: one good camera whose ring watch cannot attach. | (1) The good camera has its rows of the ready step, the settings step and the take (`native-jpeg:format`, `settings-stick:readback`, `records:rows-complete` `pass`; in full also `native-jpeg:source-equals-ring` `pass`) and no `not-reached` row. (2) The camera goes on to the settings step and the take; in full `native-jpeg:source-equals-ring` is `not-run` `ring-lapped`, and quick has no such row (3.6.1, Q902); no `not-reached` row. |
| T-CERT-152 | 3 OS, a fake `check_quick_sync` and a patched backend [U Q879] [ADR-VTW3]. A quick and a full run with no camera, with each answer of cap 22.7 item 4: works; `no-jpeg`; `RuntimeError`; `timed-out`; `crashed` with exit code 3. A quick run with one fake camera, with works and with `crashed`. A cancel during the check and a refused run (`cameras-busy`), both in full; the runs and the plan with the backends of Linux and macOS; the plan on Windows. | In quick with no camera no row and no call [U Q1458]; in full each answer gives one row `system:quick-sync`, right after `detect`, `record-only` with no `reason` and no `module`, and the five `numbers` of 3.6.2 with the values of the fake; with works and with `crashed` the item of the camera, which passes each check, stays `pass`; the cancel gives `not-run` `cancelled` while the fake check still runs, and the run returns within 2 s; the refused run gives `not-run` `cameras-busy` and calls no check; Linux and macOS have no such row, call no check and do not plan it; the plan on Windows lists it right after `detect`. |
| T-CERT-153 | 3 OS, fakes [U Q902] [ADR-KXQ9]. The plans of quick and full on each backend; a quick and a full run with two good fakes of two models, one whose image does not get darker at -8; a quick run with a camera that fails `rate` beside a good one; the first check with no result of a quick session (the B1 row) at each point of the ready, settings and take steps; a quick run where the code of `gaps-explained` or of `image-effect` raises; two cameras where the image rule raises for camera 0 only; a settings apply that raises. | Quick: the camera checks of the quick plan are the camera checks of the full plan less the six of 3.6.1, less the clock checks that quick does not have (10.6), and on `media-foundation` less `auto-off:af` and `control:autofocus` (5.4.1, full only [U Q1422, Q1423]; the test changed with [U Q1480]); no name of the six is in the plan, in `checks` (also not `not-run`), in `details.not_built` or in a progress message; `total` and `done` agree; the `not-reached` row counts none of the six; the B1 row is never one of the six; when the code of `gaps-explained` (take step) or of `image-effect` (settings step) raises, the next quick check of that camera is the first row of the camera that does not pass, `not-run` with the class name of the error, and the camera gets `release:<label>` `camera-not-restored` with its notice; with two cameras the error is on camera 0 only, camera 1 has the rows of full less the six, and both get `camera-not-restored` as in full; a failed settings apply gives each camera the rows of full less the six, with no extra row; the two items are `pass`, and the quick record gives `controls.exposure` `unproven`. Full: each of the six has its row; the camera whose image does not change has `image-effect` `fail` `no-image-effect` and its item `partial`. `seconds_estimate` of quick is that of 4.7. |
| T-CERT-154 | 3 OS, fakes, the backend patched [U Q1066, Q1071, Q1073, Q1074]. The plans of quick and full on Linux, macOS and Windows with a fake OpenCV enumeration: two units of one model, a camera with no USB ids, a virtual camera, a Kiyo Pro listed first, an iPhone; Windows with and without `SKELLYCAM_WINDOWS_CAPTURE=opencv`; each with the option `opencv_checks=True` [U Q1224]. | Full on Linux, macOS and Windows, with or without the setting: `opencv:detect`, then the three rows of each first unit of a model and of the camera with no USB ids, the Kiyo Pro last, one `opencv-controls` row for the iPhone, no row for the virtual camera and the second unit; `total` counts them; `seconds_estimate` adds 40 s for each camera of the block. Quick: no such name. The plan creates no source. |
| T-CERT-155 | 3 OS, pull fakes on the virtual clock (10.8). The measure of one camera alone: 30.00 fps; -6 at 28.7 fps and -5 at 23.1 fps; a camera whose rate changes at the set; the value table of each OS. | Each rate is within 0.1 fps of the fake; the frames from before the set do not count; the brightness is that of the 10th frame after the set; the Linux values are 2, 5, 10, 20, 39, 78, 156, 313, and Windows and macOS give v. |
| T-CERT-156 | 3 OS, fakes. Full runs on Linux with a fake shaped like the Kiyo Pro (the brightness makes -6 the choice) and one shaped like the C922. | Kiyo Pro: `auto` `pass`; `sweep` `record-only` with `fps_at_m12` to `fps_at_m5`, `brightness_at_*`, `readback_at_*` and `values_set` 8; `chosen` `fail` `rate-low` with `chosen` -6 and `measured_fps` about 28.7. C922: `chosen` `pass`. No row has a `module`; no summary item, no gate row and no record row come from the block; `details.opencv` has the cameras, the unit and the limits; the report obeys the rules of the contract. |
| T-CERT-157 | 3 OS, fakes. A camera that refuses each manual set (as macOS); a camera whose read-back of one value differs. | `values_set` 0, no `fps_at_*`, `chosen` `not-run` `no-manual-exposure`, `auto` still judged; the differing value has no `fps_at_*` and takes no part in the choice. |
| T-CERT-158 | 3 OS, fakes [U Q1070]. `auto` at 25.74 fps, at 31.5 fps, and at 15 fps with a brightness of 10. | `fail` `rate-low`; `fail` `rate-high`; `fail` `rate-low` with `brightness` 10, never `not-run` `too-dark`; `startup_fps`, `interval_max_ms` and `retrieve_ms_p95` are in the row. |
| T-CERT-159 | 3 OS, fakes. An open that fails; a stall at -8; an open that hangs in a probe child with a short limit (a picklable fake). | The failed open: `auto` `not-run` `open-failed`, the two other rows `not-run` `prior-check-failed`. The stall: `sweep` `fail` `stalled` with `stage` and `value` -8, `chosen` `not-run` `prior-failure`, `release:<label>` `camera-wedged` with its notice, one open only, no restore set. The hang: `auto` `fail` `timed-out`, the child tree killed, `camera-wedged`, no process left. |
| T-CERT-160 | 3 OS, fakes [U Q1075]. The restore on Linux; a restore whose read-back stays manual; Windows with the "before" values of the session. | The last set of the fake is `auto` true; a failed restore gives `release:<label>` `camera-not-restored` with its notice; on Windows the re-check of 8.3 runs with the first "before" values. |
| T-CERT-161 | 3 OS, fakes [10.8, U CR34, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)]. A cancel during the sweep; an abandon; a cancel during a stall of 3 s that is not yet declared, with `GRACE_S` patched to 1 s; Windows with "before" values, with a probe that ends by itself after the halt, with a probe that stalls past `GRACE_S`, and with a halt before the probe begins its open. | The running row and the later rows are `not-run` `cancelled`; the camera is not opened again by the block. A probe that ends by itself: its restore, then one close; no cleanup row and no notice; on Windows the re-check of 8.3 runs, and the camera is not held. A probe that stalls past the grace: `release:<label>` `camera-not-restored`; no re-check; the camera is held. A halt before the open: no open, no re-check, no cleanup row, not held. The run returns within 2 s of the cancel (plus a margin for CI); the abandon writes no record row. |
| T-CERT-163 | 3 OS, fakes [U Q627]. Plans and runs with the option `cameras`: one label of the block; one native label whose device the block also has; a label of another model. | Only the named cameras have rows of the block, and only their sources are created; a camera that the list leaves out is never created. |
| T-CERT-164 | 3 OS, fakes (2.3). A camera that wedged in the session; a camera of the same model with no `camera_id` match; a camera that the block itself wedges on Windows with "before" values; a run that stopped in the session. | The wedged camera and the unsure camera get `not-run` `prior-failure` and are never created; the block's own wedge gets no re-check and its code goes to phase G with the session label (one row, one notice); a stopped run starts no probe. |
| T-CERT-165 | 3 OS, fakes, the real clock. A camera that sends frames for longer than the silence limit but never stays silent; a total cap shorter than the run. | No `timed-out` with the silence limit; `timed-out` and `camera-wedged` with the total cap. |
| T-CERT-166 | 3 OS, fakes. A plain error during the sweep. | `sweep` `fail` with the class name of the error and `stage`; `chosen` `not-run` `prior-check-failed`; the last set is the camera's own auto exposure; no cleanup row. |
| T-CERT-167 | 3 OS. A Kiyo Pro with no USB ids, named `Razer Kiyo Pro`, listed first. | It runs last. |
| T-CERT-169 | 3 OS, fakes. A session camera with `camera-not-restored` that the block then stalls; a re-check that gives `replug`. | Phase G gets `camera-wedged` for the first; the block gives `camera-wedged` for the second. |
| T-CERT-170 | 3 OS, a stand-in of `cv2.VideoCapture` that opens and gives no frame, behind the product `OpenCVSource`. | The block opens it one time; `auto` `fail` `first-frame-timeout` with `stage` `open`; no re-check; `camera-wedged` with its notice. The product source alone keeps its 6 opens (5 retries). |
| T-CERT-171 | 3 OS, fakes. A plain error, then a restore that reports a hung call. | `camera-wedged`, no re-check. |
| T-CERT-172 | 3 OS, fakes. A camera that stalled in the session (a stand-in session that gives the `fail` `stalled` row); the matching of `opencv_skip`. | The block does not create that camera, and its rows are `not-run` `prior-failure`. |
| T-CERT-173 | 3 OS, fakes. A change of the frame size that stops the stream. | The controls row is `fail` `stalled` with `stage` `controls`; `camera-wedged`; no restore set. |
| T-CERT-174 | 3 OS, fakes. The order of the controls and the restore; a control of a camera of the rate rows that does not come back; a control whose set returns true and does not change; a close that raises. | Each control change comes before the restore; `camera-not-restored` for the control that is not back; `_accepted` false for the set with no change; one restore and at most one `camera-not-restored` when the close raises. |
| T-CERT-175 | 3 OS, a fake `check_quick_sync_rate` and a patched backend [U Q1146] ([ADR-E30T](../decisions/entries/E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md)). The plan of quick and of full on each backend. | Full lists the twelve rows `system:quick-sync-rate:...` in the order of 3.6.2, right after `system:camera-links` on Windows and right after `detect` on Linux and macOS; quick lists none; `total` counts them; `seconds_estimate` of full is 25 s more than before. |
| T-CERT-179 | 3 OS, fakes [U Q1154]. A quick run of two good fakes; at the close of the group, the first does not close: its ring (`close_and_unlink` raises `OSError`); its process (alive after the kill). | Each case: the first has `<label>:live-at-close` `fail` `CamerasNotClosed`, the second `pass`; the items `fail` and `pass`; one cleanup row `release:<first>` `camera-not-restored` and its notice, nothing for the second; the session raised `CamerasNotClosed` (the log line of a failed session); no record row; the report is valid. Catches: rows cut short by the raise; an error swallowed after the rows; a camera that did not close opened again by phase G. |
| T-CERT-180 | 3 OS, fakes [A, VV36]. As T-CERT-179, but each camera closes and the close then raises `CamerasNotClosed` with only a key `group:<id>`. | As before Q1154: both `live-at-close` rows `not-run` `CamerasNotClosed`; both items `partial`; `camera-not-restored` cleanup rows and notices for both; no record row. Catches: a failed close that reads as a close of each camera. |
| T-CERT-181 | 3 OS, fakes [A, VV36]. As T-CERT-180, but the close raises `RuntimeError`. | As T-CERT-180, with the reason `RuntimeError`. Catches: a catch of each error in the close step. |
| T-CERT-176 | 3 OS, a full run with no camera and a fake `check_quick_sync_rate` that gives each answer: on time with one frame held; two late frames at 60 fps; an `encode` that raises at 30 fps; an open that raises; `timed-out`; `crashed` with exit code 3. | On time: `@30` and `@60` `pass` with the numbers of the fake, `:max` `record-only` with `fps`; late: `@60` `fail` `frames-late`; the raise: `@30` `fail` with the class name; the open: three rows `not-run` `no-quick-sync` with `failure`; `timed-out` and `crashed`: `@30` and `@60` `fail`, `:max` `not-run`, with `exit_code` 3 for the crash; each row has no `module`; the report is valid. |
| T-CERT-177 | 3 OS. A full run of one fake camera that passes each check, with the rate answer `timed-out` (each rate row `fail` or `not-run`). | The item of the camera stays `pass`: each rate row is a "no verdict" check (3.6.10). |
| T-CERT-178 | 3 OS. A cancel while the fake rate call of the second case still runs; a refused run. | The rows of the first case keep their results; each other rate row is `not-run` `cancelled`; the run returns within 2 s of the cancel. The refused run gives `not-run` `cameras-busy` on each rate row and calls no check. |
| T-CERT-185 | 3 OS, a fake `interface_links` and the backend patched to `media-foundation`. Quick and full with two links of the detection (virtual devices), one of them an interface link in another case; a list that raises, in full; the backends `v4l2` and `avfoundation`; `interface_links` with a fake API of the two list functions. | Quick with only virtual devices: no row [U Q1458]. Full: the row follows `system:quick-sync`, `record-only` with no reason and no `module`, numbers `interfaces` 2, `devices` 2, `matched` 1, and no link in the row; a list that raises gives `not-run` `crashed`; no row on Linux and macOS; the list call asks for the present interfaces of the class (flag 0) and gives the lower-case links (3.6.2) [31CX 3]. |
| T-CERT-216 | 3 OS, fakes [U Q1202 to Q1204, P 51AH; the audit and the review of 2026-12-04]. Firmware texts that hold a user folder of Windows, Linux or macOS, or `~/`; a `\\?\usb#` link; an email address; a media extension; `PCIROOT(0)#...`; a PCI address; a MAC address; a Windows device instance id; `/dev/video0`; `/Volumes/...`; `/mnt/c/users/...`; an IPv4 address; the user name or the host name inside a word, with separators, in another case or in an NFKC form; direction controls; each kind of `Default_Ignorable_Code_Point` of step 2; mixed scripts; a possessive with `'`, `’` and U+02BC; a bracketed serial; 59 letters, a space and 20 letters; a text that becomes empty; a listed USB id with `FaceTime HD Camera`; an OpenCV unit with no USB id and an Apple word only in its detection name; an OpenCV unit with an Apple word only in its firmware text; a short serial; a serial with a separator; the name of a person; a missing, damaged or wrongly formed list of known cameras; a direction control inside a possessive, a serial, a mixed-script word, a user name and an Apple word (`Anna'<U+202E>s Webcam`, `Bob’<U+2067>s<U+2069> Webcam`, `Bob'<U+200E>s Webcam`, `Cam SN12<U+202E>345678`, `Cam (SN<U+202E>AB12CD34)`, `а<U+202E>nna Cam` with the term `anna`, `Logi<U+202E>тех Cam`, `Annas i<U+202E>Phone`); a direction control that changes the cut of step 7 or that changes two steps (`Anna'<U+202E>s` and `Anna’<U+202E>s` before a product text of more than 60 characters, `Anna'<U+202E>s ` before 40 times `a<U+202E>`, `Bartholomew's<U+202E>Cam SN12<U+202E>345678`, `Anna's<U+202E>Webcam 1234<U+202E>5678`) [U Q1463]. Then a quick run and its plan with four fakes whose display names and firmware texts hold the user name or the host name (one raw name in CJK), and the OpenCV block names and plan of the same fakes. Each test gives `private_terms` with made-up names; the autouse fixture gives no terms of the machine. | Each path, address, device id, ignorable code point and form of the user name or the host name gives `Camera vvvv:pppp`; each direction control becomes a space; each possessive goes; the empty brackets go; the cut leaves no space at the end; the empty text gives `Camera vvvv:pppp`; the listed id gives its list name (rule 1 before rule 2) [U Q1428]; each OpenCV unit with an Apple word is `phone`; the short serial, the serial with a separator and the name of a person pass (the limits of 9.4); a bad list gives no list and one log line with no path; the first seven direction-control texts and the five texts of the cut and of two steps give `Camera vvvv:pppp`, `Annas i<U+202E>Phone` gives `iPhone used as camera`, and `Web<U+202E>cam HD` gives `Web cam HD` (9.4 step 2); no summary name, `module`, cleanup row, notice, plan item, progress message or OpenCV block name holds a display name or a private text; the record has one row `nousb:<raw name>` for each camera with no USB id. |
| T-CERT-168 | 3 OS, fakes [U Q1082]. A camera of the rate rows whose capture reads and accepts controls; a camera whose capture gives none; the plan. | Each has the four rows `auto`, `sweep`, `chosen`, `opencv-controls` in this order; the controls row is `record-only` with the control numbers and no auto numbers; each change is back; the last set is the camera's own auto exposure; an iPhone still has only its one row. |
| T-CERT-162 | 3 OS, fakes [U Q1076]. A macOS run with a fake iPhone: one control that changes and comes back, one that refuses the change, one that cannot be read, one whose old value does not come back. | One `opencv-controls` row, `record-only`, with `measured_fps` and `brightness`; for each control `<c>_read`, `<c>_accepted`, `<c>_restored` as the fake gives them; `null` for the control that cannot be read and no set of it; each changed control was set back; the control that did not come back gives `release:<label>` `camera-not-restored`; the camera ends on its own auto exposure. |
| T-CERT-186 | 3 OS, no git [U Q1183 to Q1187, Q1194, Q1198, Q1199] (3.5.16; `skellycam/tests/certify/test_source_tree.py`). Each case of `certify-tree-rule-cases.toml` through `source_tree.judge(listing, changes, ignored, rule)`, with the shared block of the rule file and the `[repo]` values of the case; a case with `rule = "not-in-commit"` through `source_tree.read` with a fake git whose call 1a gives no record (3.7). | Each case gives its expected `tree_modified`; `"no-rule"` is `null` with the word `no-rule`. The test reads the cases file and holds no copy of a case. |
| T-CERT-187 | 3 OS, real git [U Q1178, Q1193]. "Real git" in T-CERT-187 to 196, 201, 203 and 211 to 214: a temporary repository with a package folder `skellycam/`, a folder `shared/`, the kit line-ends block in `.gitattributes`, a rule file with `[shared]` version 2 and `[repo]` version 3, and one commit; git runs with `HOME` and `XDG_CONFIG_HOME` set to temporary folders, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL` set to an empty temporary file and each other `GIT_` variable removed; the author name and email are `t`. Case: the clean checkout, with a stale build file beside (another commit, `tree_modified` true). | `commit` is the commit of HEAD, `tree_modified` `false`, `tree_rule` `"2.3"` (a swapped order gives `"3.2"` and fails), `details.tree_read` `git`; the stale build file changes nothing; no `no-commit` and no `modified-tree`. |
| T-CERT-188 | 3 OS, real git [U Q1183, Q1185]. One change at a time from the clean checkout: a changed tracked `.py` in `skellycam/`; a changed tracked `README.md`; a deleted tracked `docs/a.md`; an untracked `notes.txt`; an untracked `NOTES.md` in the root; an untracked `skellycam/new.py`; a changed `uv.lock`; a changed `skellycam-ui/package-lock.json`; a changed `skellycam-docs/package-lock.json`; a changed `.gitignore`; a staged move of a tracked doc into `skellycam/`. | `true`; `false`; `false`; `true`; `false`; `true`; `true`; `true`; `false`; `true`; `true`. |
| T-CERT-189 | 3 OS, real git [U Q1184]. Ignored files; the `.gitignore` of the temporary repository has `lib/`, `*.py[cod]`, `*.so`, `__pycache__/`, `*.log`, `/skellycam/build_info.json`, `/shadow.py`, `/foo/`, `/x.pth` and `docs/*.py`: `skellycam/x.pyd`; `skellycam/lib/new.py`; `shared/x.so`; `skellycam/__pycache__/a.pyc`; `skellycam/run.log`; `skellycam/build_info.json`; in the source root `shadow.py`, `a.pyc`, `a.pyd`, `a.so` and `foo/__init__.py`; `x.pth` in the source root; `docs/x.py`. | `true`; `true`; `true`; `false`; `false`; `false`; `true` for each of the five root files; `false`; `false`. |
| T-CERT-190 | 3 OS, real git [U Q1183, Q1201; A, QW2Z]. Settings in the config of the temporary repository, each one with an untracked `skellycam/new.py` and then with a clean tree: `status.showUntrackedFiles=no`; `core.excludesFile` and `.git/info/exclude` with the line `*.py`; `diff.ignoreSubmodules=all`; `diff.autoRefreshIndex=true`; `core.quotepath=false`; `core.fsmonitor` and `diff.external` set to a script that writes a marker file. Then files outside the code roots: `notes.txt` and `uv.toml` hidden by `core.excludesFile` and by `.git/info/exclude`; an untracked `.venv/` that holds a `.gitignore` with `*` and a `.py` file. | Each setting gives `true` with the file and `false` with the clean tree; the marker file does not exist after the read. `notes.txt` and `uv.toml` give `true` each; `.venv/` gives `false`. |
| T-CERT-191 | 3 OS, real git [U Q1194, Q1198]. Line ends: a tracked file saved again with CRLF line ends, with `core.autocrlf` `false`, `true` and `input`; the same with one changed line; the CRLF copy staged with `git add`; the file restored; a repository with no `.gitattributes` and `core.autocrlf=false` with a CRLF copy. Mode bits: on Linux and macOS only, `chmod +x` of a tracked file with `core.fileMode=true` (Windows has no exec bit); on each OS, a mode change staged with `git update-index --chmod=+x`; the same for a tracked binary file; the text file with one changed line and the staged mode change; the binary file with a changed byte and the staged mode change; an empty file staged as new. | Line ends: `false` for each value of `core.autocrlf`; `true` with the changed line; `false` staged; `false` restored; `true` with no attribute (the reason for the check of T-CERT-205). Mode bits: `false`; `false`; `false` for the binary file; `true`; `true`; `true`. The results are [O] for git 2.43.0.windows.1 only; the Linux and macOS CI jobs give them for their git. |
| T-CERT-192 | 3 OS, real git. Other checkouts: a worktree (`.git` is a file); a shallow clone with `--depth 1` from a `file://` URL; a detached HEAD. | Each gives the commit of its own HEAD, and `false` when it is clean. |
| T-CERT-193 | 3 OS, real git [U Q1195]. A source root that is not the top of its work tree: an empty `.git` folder beside the package folder, inside another repository that has a commit. A repository with no commit. | The first: `null`, `null`, `null` and `not-top`; never the commit of the other repository. The second: `null`, `null`, `null` and `git-failed`. |
| T-CERT-194 | 3 OS, real git [A, QW2Z]. The rule file: none; a file that does not parse; a file whose `version` is a string; each of these with and with no untracked `NOTES.md`; a changed rule file that allows `certify-tree-rule.toml` in `[repo]`; a commit with no rule file; a commit whose rule file does not parse; with a fake git, a `tree` and a `commit` record of call 1a (3.7). A spy counts the git calls. | No valid file: `tree_rule` `null` and `tree_modified` `true`, also with no `NOTES.md`, and only calls 1, 1a and 1b run. The changed rule file gives `true`. The commit with no rule file, and each record that is not a `blob`, give `null`, `null` and `no-rule`, and only calls 1 and 1a run. The committed file that does not parse gives `true` and no sha256. |
| T-CERT-195 | 3 OS, real git. A tracked file whose time changed but not its bytes (stat-dirty), and a CRLF copy of another tracked file; then the read with its four calls. | The bytes and the time of `.git/index` do not change (`--no-optional-locks`, `diff.autoRefreshIndex=false`); `tree_modified` is `false`. |
| T-CERT-196 | real git on Linux; a fake on each OS. A name that does not decode as UTF-8: on Linux, a file name with the byte `0xff` in `skellycam/`; on each OS, a fake whose call 2 gives the bytes `b"? skellycam/\xff.py\0"`; a name that is not ASCII with `core.quotepath=false`. | No exception; `tree_modified` `true` in each case. |
| T-CERT-197 | 3 OS, a fake `Popen` [U Q1195]. Git not found (`FileNotFoundError`); exit code 128 with a "dubious ownership" text on stderr; a call past the deadline; call 1 gives 39 hex digits, a junk line, or the prefix `sub/` with a commit; call 1 gives a good commit and call 4 ends with exit code 1; call 1b ends with exit code 1. | `null`, `null`, `null`, with `no-git`; `git-failed`; `git-timed-out`; `not-top` for each answer of call 1; `null`, `null`, `null` with `git-failed` (no commit stays) for each of the last two. No text of git is in the report or in a log record of the run. |
| T-CERT-198 | 3 OS, a fake `Popen` and a fake clock [A, QW2Z]. The form of the calls, with `GIT_DIR`, `GIT_INDEX_FILE`, `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_0`, `GIT_CONFIG_VALUE_0`, `GIT_ATTR_SOURCE`, `GIT_REPLACE_REF_BASE`, `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_NOSYSTEM` set before the read. (a) The fake clock moves 1.5 s at each call; (b) it moves 4 s at each call. | The six argument lists of 3.5.16 in order (calls 1, 1a, 1b, 2, 3 and 4), each with the common start; no `shell`; `stdin` is `subprocess.DEVNULL`; `stdout` and `stderr` are files, not pipes; `cwd` is the source root; `creationflags` is `CREATE_NO_WINDOW` on Windows; each `GIT_` variable is gone except `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_NOSYSTEM`, which keep their values, and `GIT_TERMINAL_PROMPT` is `0`; the other variables stay. (a) The waits are 10, 8.5, 7, 5.5, 4 and 2.5 s. (b) The waits are 10, 6 and 2 s, there is no fourth call, and the result is `git-timed-out`. |
| T-CERT-199 | 3 OS, a spy on `subprocess.run` and `subprocess.Popen` that fails the test on a `git` call [U Q1178]. A frozen run (`sys.frozen` true) with a `.git` folder beside the package folder and a valid build file; an installed package (no `.git`) with a valid build file; an installed package with no build file. | The frozen and the installed run give the values of the build file and `build-file`; no build file gives `null` and both reasons; no git call in each case. This replaces "no run reads git" of T-CERT-77. The test `test_a_build_file_in_a_source_checkout_is_ignored` changes: with a `.git` beside the package folder, it gets the values of a fake git, not `null`. `test_certify.py` line 383 does not change: the fixture of 3.5.16 "The tests" keeps it true. |
| T-CERT-200 | 3 OS, fakes [U Q1186, Q1193]. A quick run of one fake camera with a fake git and a rule with `[shared]` version 2 and `[repo]` version 3: a clean checkout, then a changed one. | `package` has `name`, `version`, `commit`, `tree_modified`, `tree_check` `git` and `tree_rule` (the sha256 of the committed rule file) and no other key (3.7); `details.tree_rule` is `"2.3"` and `details.tree_read` is `git`; no path, file name or count of a class is in the report; `evidence.reasons` follows 3.5.2 (`modified-tree` only with `true`). |
| T-CERT-201 | 3 OS, real git [A, QW2Z]. Two reports in one process: a clean tree for the first; an untracked `skellycam/new.py` before the second. | The first gives `false`, the second `true`: there is no cached value. |
| T-CERT-202 | tools test, no git [U Q1187] (`tools/tests/test_build_info.py`). Each case of T-CERT-186 through `build_info.judge`; a case with `rule = "not-in-commit"` through `build_info.build_info` with a fake git whose call 1a gives no record (3.7). | Each case gives the same expected value as in T-CERT-186; `"no-rule"` gives no value (`False`). With no `blob` record of call 1a and a build file in the source tree, `write` copies no file (3.7). |
| T-CERT-203 | tools test, real git [U Q1183, Q1193, Q1194, Q1199]. `build_info.build_info` and `write` on a temporary source root with a rule file (`[shared]` version 2, `[repo]` version 3): clean; an untracked `NOTES.md`; an untracked `notes.txt`; an ignored `skellycam/x.pyd`; `status.showUntrackedFiles=no` with an untracked `skellycam/new.py`; a CRLF copy of a tracked file; an edit of a file marked `assume-unchanged`; no rule file, with `NOTES.md`. | `{"commit": "<HEAD>", "tree_modified": false, "tree_rule": "2.3"}`; `false`; `true`; `true`; `true`; `false`; `true`; `tree_modified` `true` and `tree_rule` `null`. |
| T-CERT-204 | tools test and product test [A, QW2Z]. The forms of the build file: two keys (an older build); three keys; a fourth key; a `tree_rule` that does not have the form `<integer>.<integer>`. | `read` of the tool and `read_build_info` of the product accept the first two forms (`tree_rule` `null` for the first) and refuse the other two. |
| T-CERT-205 | tools test [U Q1187, Q1194; A, QW2Z]. The rule file and `.gitattributes` of this repository. | The rule file parses with `tomllib`; `[shared]` and `[repo]` each have an integer `version` of 1 or more and lists of strings; each code root is a folder of the repository; `ignored_in_code` of `[repo]` holds `skellycam/build_info.json`; no pattern of `allowed` matches `skellycam/a.py`, `skellycam/a/b/c.py`, `shared/a.py`, `pyproject.toml`, `uv.lock`, `skellycam-ui/package-lock.json`, `tools/a.py` or the root probes `a.py`, `a.pyc`, `a.pyd`, `a.so`, `foo/__init__.py`; no pattern of `ignored_in_code` matches a root probe; `.gitattributes` holds the line `* text=auto eol=lf` in its kit block. |
| T-CERT-206 | tools test, exists (`tools/tests/test_kit_sync.py`, `kit_sync.py check`) [U Q1187]. After the kit has the two units: the block `certify-tree-rule.toml#certify-tree-rule` and the file `certify-tree-rule-cases.toml`. | Each local text has the hash of `[kit.hashes]` or of `[kit.pending]`. |
| T-CERT-207 | tools test, exists (`tools/tests/test_tools_import_no_product.py`, `test_no_file_in_tools_imports_the_product`). The rule code in `tools/build_info.py`. | No file in `tools/` imports `skellycam`. |
| T-CERT-208 | tools test, a fake `Popen` [A, QW2Z]. The call form of `tools/build_info.py`, with the same variables set as in T-CERT-198; then a call that passes its limit. | The argument lists of calls 1, 1a, 2, 3 and 4 of 3.5.16 in order (the tool runs no call 1b); the environment rule and `GIT_TERMINAL_PROMPT=0` as in T-CERT-198; a limit of 60 s for each call; `stdout` and `stderr` are files; at the time-out the fake gets `kill`, and `build_info` gives `None`. |
| T-CERT-209 | 3 OS, a real process [A, QW2Z]. `source_tree.GIT` is `[sys.executable, <fake git script>]`; the fake starts a child, the child starts a grandchild, both keep the output file open and sleep 30 s, each of the three processes writes its process id to a file, and the fake sleeps 30 s itself. | The read gives `git-timed-out` and returns within 10 s plus 2 s; within 1 s after the read (the test polls) no process with one of the three ids is alive. A build that kills only the direct children of git fails this test. The two time bounds are a `pace` test (Q619); a blocking half of one run checks `git-timed-out` and that each of the three processes ends within 10 s. |
| T-CERT-210 | 3 OS, fakes [A, QW2Z]. A quick run with one fake camera whose budget is used up before `_report`, with a fake git that answers, and the same run with no git; a run with a cancel; a run with an abandon. The budget runs have a camera, because a quick run with no camera writes no rows [U Q1458]. | The first: the values of the fake, and no row or reason `over-budget` from the read: the run with git has the same `over-budget` rows as the run with no git, and they are not empty. The cancel and the abandon: no git call, `null`, `null`, `null` and `skipped`, and no `package.tree_rule` (3.7). |
| T-CERT-211 | 3 OS, real git [U Q1199]. A tracked file marked `assume-unchanged`, then edited; a tracked file marked `skip-worktree` with no edit; the marks removed with the file restored; a sparse checkout (`git sparse-checkout set docs`); then `git sparse-checkout disable` and `git restore .`. | `true`; `true`; `false`; `true`; `false`. |
| T-CERT-212 | 3 OS, real git [U Q1198; A, QW2Z]. A submodule (cloned from a `file://` URL with `protocol.file.allow=always`): clean; with an untracked or changed file inside it; the same with `diff.ignoreSubmodules=all` in the config of the repository. skellycam has no submodule, but the rule is shared kit text. | `false`; `true`; `true` (the call keeps `--ignore-submodules=none`; the `160000` record is not mode-only). |
| T-CERT-213 | 3 OS, real git [A, QW2Z]. A changed tracked file whose committed object a `git replace` reference maps to the new content. | `true`: the call keeps `--no-replace-objects`. |
| T-CERT-214 | 3 OS, real git [U Q1183]. A merge that stops with a conflict in `docs/a.md`. | `true` (tag `M` of call 2, although `docs/` is class B). |
| T-CERT-215 | tools test, no git [A, QW2Z; asked by the contract owner] (`tools/tests/test_product_reads_no_allowed_path.py`, in the style of `test_product_imports_no_other_app.py`). Each `.py` file of `skellycam/` outside `skellycam/tests/` (the tests are not the product at run time): its imports and its string constants that are not docstrings. A self-test with `import docs`, `open("specs/a.md")`, `root / ".github"` and `import_module("decisions.x")`. | No import and no string names a first path name (or first module name) that is the first name of a pattern of `allowed` of the rule file, unless a pattern of `code` matches the path. The self-test finds each of the four. The gaps, which the review covers: a path that the code builds at run time from data, and a pattern with a wildcard in its first name (`*.md`, `*.log`, `**/...`, `.venv*/**`, `*-docs/**`, `*.egg-info/**`, `certify-report-*.md`): a bare file name does not tell its folder. |
| T-CERT-217 | 3 OS, real git [U Q1212; A, F1AB] (`skellycam/tests/certify/test_source_tree.py`; the tool part in T-CERT-203). Each case from the clean checkout, then a restore: an untracked `tools/.gitignore` with `*` and `tools/new.py`; the same with the line `new.py`; `tools/.GITIGNORE` with `*`; `skellycam-ui/src/.gitignore` with `*`; `skellycam/.gitignore` with `*`; `lib/sub/.gitignore` (in a folder that the committed `.gitignore` ignores); `docs/x/.gitignore` with `*`; `.venv/.gitignore` with `*`; `dist/.gitignore` with `*` and a wheel file; `dist/new.py`; `skellycam/dist/.gitignore` with `*`. Then the root `.gitignore` is removed from the index and committed (untracked, with its lines), then it holds `*`. The tool: `tools/.gitignore`, `docs/.gitignore` and `dist/.gitignore`, each with `*`. | `true` for each case outside `allowed`, `false` for `docs/`, `.venv/` and `dist/.gitignore`; `false` after each restore; `true` and `true` for the untracked root `.gitignore`. The argument lists of T-CERT-198 and T-CERT-208 hold the pathspec `:(top,glob,icase)**/.gitignore` of call 4. |
| T-CERT-218 | 3 OS, fakes, no skip and no expected-failure mark [U Q1220, [ADR-Y49B](../decisions/entries/Y49B-decisions-of-the-user-unseen-camera-processes-on-linux-and-macos-q1220.md) rule 2] [U Q1218; U Q1220, [ADR-Y49B](../decisions/entries/Y49B-decisions-of-the-user-unseen-camera-processes-on-linux-and-macos-q1220.md); P 5PZ6] (`skellycam/tests/certify/test_certify_review2.py`). The crash of the N4 test (`AtOpen`, the kill of the main process of the session child during the open of one fake), with `_ChildSession.remember` replaced by a no-op: the caller sees no camera process, with no timing and no sleep. Before the kill, the action of `AtOpen` keeps each process below the session child (`children(recursive=True)`). A spawn child of the test process that the action of `AtOpen` starts after the session child and before the kill, so that rule 1 (the parent pid) protects it and not rule 2; it runs for the whole test. A `finally` of the test kills each kept process, so no fake camera process lives after the test, also on today's code. | Windows: when `run()` returns, no kept process runs. Linux and macOS (rule 1 of ADR-Y49B): a kept process can still run when `run()` returns; each kept process ends within 30 s of the crash (the open delay of 4 s, the heartbeat limit of 10 s and the close, with margin), by a poll; a zombie counts as ended [NV]. Each system: when `run()` returns, the cleanup is `["camera-not-restored"]`, with no `not-deleted`, and the work folder is gone [NV on Linux and macOS]; the spawn child of the test still runs. The code before the lookup failed on Windows: the camera process runs for about 10 s, and the cleanup has `not-deleted` (the diagnosis of ADR-8V1N). |
| T-CERT-219 | 3 OS, no session child [P 5PZ6] (`skellycam/tests/certify/test_certify_review2.py`). The lookup of 9.3 with a fake process table (`psutil._ppid_map` and `psutil.Process` replaced): a session child of pid D created at time T; a process with parent D created before T (an old orphan of a reused pid); a process with parent D created at T + 0.1 s that has one child; a process with another parent created after T; a process with parent D that ends before the lookup reads its create time (in the table before the process created at T + 0.1 s); a lookup with no create time of D from the start; a lookup after the `multiprocessing.Process` of D is closed; a stop whose `_ppid_map` raises `OSError`, with one seen process in the tree; three stops of one session with `multiprocessing.connection.wait` replaced by a recorder. The stops with the process table and with the `OSError` run two times: D ended, and D still lives after its kill. Then `psutil._ppid_map` of the pinned psutil. | Only the process created after T and its child are added; the old orphan and the process of the other parent are not added and get no `kill()`; the ended process, the lookup with no create time and the lookup with a closed handle give no error and add nothing; the stop with the `OSError` completes, and the seen process is still waited for or killed; the three stops make one wait on the sentinel, with the limit `EXIT_LIMIT_S`. Linux and macOS, D ended: no snapshot, and nothing is added (2.1.1 rule 7) [U Q1572]. `psutil._ppid_map()` is callable and gives a dict of pid to parent pid. |
| T-CERT-220 | 3 OS, fakes, the backend patched [U Q1224, ADR-V87Y]. The plan and the run of `full` with no option `opencv_checks`, through the seam of the block (its devices and factory); on Windows with no `SKELLYCAM_WINDOWS_CAPTURE`, with `media_foundation` and with `opencv`. | No name of the block in `details.checks`, in `total` or in the rows of the run; no `details.opencv`; no reason `partial-run`; the block creates no source. |
| T-CERT-221 | 3 OS, fakes, the backend patched [U Q1224, ADR-V87Y]; [A, [ADR-5PD7](../decisions/entries/5PD7-choices-of-the-opencv-checks-argument-lane.md)]. The plan and the run of `full` with `opencv_checks=True` and one camera; on Windows with no `SKELLYCAM_WINDOWS_CAPTURE`, with `media_foundation` and with `opencv`. | The run has `opencv:detect` and the four rows of the camera, each with a result, and `details.opencv`; no reason `partial-run`; the block creates the source of the camera; the names of the block in the plan are the names of the block in the run, in the same order. |
| T-CERT-222 | 3 OS, fakes [A, [ADR-5PD7](../decisions/entries/5PD7-choices-of-the-opencv-checks-argument-lane.md)]. The plan and the run of `quick` with `opencv_checks=True`. | No error; no name of the block in the plan or in the run; no `details.opencv`; the block creates no source. |
| T-CERT-223 | No camera [U Q1224, ADR-V87Y]. `skellycam.certify`, `skellycam.certify_plan` and the two functions of `run.py` that they call; `run` and `plan` replaced by spies. | Each of the four has the keyword-only option `opencv_checks` with the default `False`; a call with no option gives `opencv_checks=False` to `run` or `plan`, and a call with `opencv_checks=True` gives `True`. |
| T-CERT-224 | Linux and macOS, fakes [J83M 5 to 7] [YR30 1, 6] [FS8V 2]. A full run with two models: (1) the system checks pass, `pipeline:gate` pass, one `<model>:gate` pass, one `fail`; (2) the system checks pass, `pipeline:gate` fail; (3) each `<model>:gate` `not-run` (blocked); (4) both gates pass, one model with `exposure:<base>:readback` `fail`; (5) `system:recording-space` fails; (6) one model, and `group:take:rate` fails with a row that the rule of 3.6.10 gives to that model; (7) the system checks and `pipeline:gate` pass, both `<model>:gate` `fail`. Quick runs: each list check pass on one model and a `rate` `fail` on the other; one camera whose `rate` fails, with and without an earlier passing model; after case (2), a quick run whose model passes; after case (7), with a shipped `verified` row, a quick pass of a model that (7) did not include, and a quick pass of a model of (7); after case (7) with no `verified` row, a quick pass of a new model; a quick run where `records:blocks-decode` fails on each model (the rule of 3.6.10 gives the rows to the pipeline). Rows kept: a quick `fail`, then a quick run with `rate` `not-run` `too-dark`; a full `pass`, then a blocked quick run (a cancelled run writes no row: T-CERT-410). | The local rows (2.5): (1) the `pipeline` row `turn_on` `pass`, the models `pass` and `fail`, a local pass; (2) `pipeline` `turn_on` `pass`, `gate` with `pipeline:gate` `fail`, no local pass, and the state `failed-locally` until a full pass, also after a quick pass; (3) the models `not-run`; (4) the models `pass` and `fail`; (5) `pipeline` `fail`; (6) `pipeline` `pass`, the model `fail`; (7) `pipeline` `pass`, both models `fail`, the state `no-model-passed`; the quick runs: `pipeline` `pass`, the failing models `fail`; the one failing camera gives `no-model-passed` with no earlier passing model and leaves the system on with one; after case (2) the quick pass leaves `failed-locally`, because a quick run never overrules a full run (YR30 8); after case (7) the quick pass of the new model with the `verified` row gives `verified-and-quick` (YR30 1), and the quick pass of a model of (7), or of a new model with no `verified` row, leaves `no-model-passed`; the quick records failure gives the `pipeline` row `turn_on` `fail` (`failed-locally`), and each model row is judged only by the rows of its own `module`. Rows kept: each later row keeps the judged `turn_on` and `turn_on_utc` of the older row of its key, and the state of the system does not change. Each row has `written_utc` and `turn_on_utc`, and no `native_step`. |
| T-CERT-225 | Linux, fakes [J83M 10] [FS8V 4]. A full run with a fake V4L2 layer: one model whose USERPTR works, one whose `REQBUFS` capabilities lack USERPTR, and a Kiyo Pro whose USERPTR probe hangs; a second run where the probe child cannot be killed. | Phase P comes after G2 and after the OpenCV block of 10.8, then phase R re-checks the two other cameras (controls read again, each value back) before H [YR30 5]; the Kiyo Pro probes run last in each step; the Kiyo Pro model keeps its `turn_on` `pass`, and its item of `details.native` gets `probe_failed` (YR30 5); the first model `v4l2-userptr` `pass` with `works` `works`; the second `not-run` `not-applicable`; the Kiyo Pro `fail` `timed-out` with the stage and the call of its last message, its later rows `not-run` `prior-failure`, its cleanup row `camera-wedged`; the probe rows have no `module` and write no record row; the `fail` row has `call`, `native_code`, `ioctl_request` and `ioctl_size`; the second run: `kill_failed` true, no wait, no other probe on that camera, the run ends. |
| T-CERT-226 | macOS, fakes [J83M 10] [FS8V 4, 6]. A full run where `b1-empty` gives `appears`, `b2-dmb1` `works`, `b3-nil` and `b4-apple-jpeg` decoded. | `probe:<model>:b1-empty:take` and `probe:<model>:b2-dmb1:take` run, each with a take of 5 s through the product recorder, then the folder is gone; no take for B3 and B4; step 2 runs each variant at 720p30 and at 1080p30. |
| T-CERT-227 | Linux and macOS, fakes [FS8V 4]. A full run where an open fails with `EINVAL` at `S_FMT` (Linux) and with an `OSStatus` at `cmio-set` (macOS). | `details.native` has one item for each model that opened, with the D-1, D-4 before and end values, the ranges and the D-6 `p50` and `max`, and one item for the model whose open failed, with `driver_version`, `mjpg_sizes` and `interval_types` (Linux) or `tcc` and `mjpg_sizes` (macOS), `fail_code` and `fail_stage`; no value matches a path, a serial or a name of the fake; the failure row has `call_ms`, and on macOS `native_selector`. |
| T-CERT-228 | Linux and macOS, fakes [FS8V 3]. The quick plan and run with a reviewed model (a `verified` camera row in the shipped file): while the system is not on in the local record; while it is on through a quick pass (`verified-and-quick`). Windows with the same model. | System not on: the quick run checks the reviewed model and writes its row with `turn_on`; system on, and Windows: the summary item is `skipped` `reviewed`, no camera check runs for it, its model row keeps its judged `turn_on`, and the system stays `on`, never `quick-needed`. |
| T-CERT-229 | No camera, fake reports [J83M 4, 5, 7] [YR30 1, 5] [FS8V 2]. `tools/camera_evidence.py propose` (11.5) for one Linux key: a valid `full` report from a machine of the owner where the system passes and one model fails its gate; one where the system checks pass and each model fails; one where the only passing model has a probe that hung after its gate passed; a passing `full` report of another person; then a later report of a machine of the owner, of the same key, where a system check fails; and one where each model fails. | The first proposes a `verified` `systems` row with `report_utc` and `failing_models` (the first required check that did not pass, without the label, and its reason); the second proposes a `no-model-passed` row, never `known-bad`; the third proposes a `verified` row, because the probe hang is only a fact (YR30 5); the report of the other person proposes no `systems` row; the later report with the failed system check makes the row `known-bad`; the later report where each model fails adds them to `failing_models`, and the row stays `verified`. |
| T-CERT-230 | Linux, fakes [J83M 10]. `probe:<model>:v4l2-mmap-count` with a fake V4L2 layer that grants 2 and 8 buffers, and one that grants 3 when 2 are asked. | The numbers of 10.9 for each count, with `buffers_granted_b2` 3 in the second case; the probe runs `V4L2Source` with `buffer_count` (rule 7); `record-only`; no `module`. |
| T-CERT-231 | Linux, fakes [J83M 10]. `probe:<model>:v4l2-time-sources` with a fake layer: a camera with a metadata node and PTS and SCR; one with no metadata node. | The numbers of 10.9 for each source; for the camera with no node, `meta_node` false and null for `meta_ns` and `pts`; the module parameters are read and never written; `record-only`. |
| T-CERT-232 | Linux and macOS, fakes [J83M 10]. A frame-route probe whose DQT hash equals the hash of the product route of the model in the same run, and one whose hash differs. | `dqt_equals_product` true and false; a `v4l2-userptr` probe with the different hash is not `pass`. |
| T-CERT-233 | Linux, fakes [FS8V 4]. An alternative probe whose child ends with exit code 3 and no result. | `fail` `crashed` with `exit_code` 3; the next probe starts in a new child. |
| T-CERT-234 | macOS, fakes [J83M 10] [YR30 5]. A full run with two models and a Kiyo Pro. | Steps 1 to 6 of 10.7, then the takes, then steps 7 to 9 run in phase P, after G2 and the OpenCV block of 10.8; phase R then re-checks each probed camera that did not hang, before H [YR30 5]; the Kiyo Pro runs last in each step. |
| T-CERT-235 | macOS, fakes [YR30 5]. A full run with two models whose gates pass; the `b2-dmb1` probe of one model hangs; in a second run its `a6-ep0-device` probe wedges the camera (10.7 rule 5); in a third run its child ends with no result. | In each run both models keep `turn_on` `pass`; the report gives `probe_failed` (the probe name and its reason) in the item of that model in `details.native`; phase R gives the wedged camera `camera-wedged` with its notice; `tools/camera_evidence.py propose` counts the model as passing. |
| T-CERT-236 | 3 OS, unit (21.1 item 3). `entry_point()` with `sys.argv` `["skellycam"]` and `["skellycam", "--other"]`; `asyncio.run`, `configure_logging` and `os._exit` patched; `certify` and `certify_plan` patched to raise. | The patched `asyncio.run` gets the coroutine of `main()` one time, as today; `os._exit(0)` follows; neither certify function is called; the start method is `spawn`. |
| T-CERT-237 | 3 OS, unit (21.1 item 7). `skellycam certify quick --plan` and `skellycam certify full --plan --camera <label>`: (a) `certify_plan` patched to give a fixed plan; (b) the real `certify_plan` with `run._enumerate` patched to give two fake devices. In both, `certify`, `session_host._ChildSession`, `phase_g._recheck` and `MediaFoundationSource.open` are patched to raise. | `certify_plan` is called one time with the level, `cameras` and `opencv_checks`; `certify` is never called; no session child, no re-check child, no open and no activate call (as T-CERT-01); the plan lines of 21.2 item 1; no file in the output folder; exit 0. |
| T-CERT-238 | 3 OS, unit (21.1 items 4 and 5). `full --camera A --camera B --opencv-checks --output-folder <tmp>`, and `quick` with no option; both functions patched; the plan lists A and B; `get_default_skellycam_recordings_path` patched to a temporary folder. | `certify` is called one time with the level, a callable `progress`, a `cancel` with `is_set()`, `cameras` `["A", "B"]` (`None` with no option), `opencv_checks` `True` (`False` with no option), `recording_folder` equal to the patched recordings folder, and no `test_media_dir` and no `abandon`; `certify_plan` gets the same `cameras` and `opencv_checks`. |
| T-CERT-239 | 3 OS, unit (21.1 items 6 and 8). `certify`, `certify slow`, `certify quick --bad`, and `certify quick --camera X` with a plan that has no `X`; both functions patched. | Exit 2; the `argparse` message, or the labels of the plan for `X`; `certify` is not called; `certify_plan` is not called in the first three cases; no file. |
| T-CERT-240 | 3 OS, unit (21.2 items 1, 4 and 5). A patched `certify` that sends a fixed progress sequence (`starting`; two checks with a step and a result, one with a reason; `cleaning-up`; `done`) and returns a fixed report with `summary`, one notice and `evidence.reasons`. | The lines of 21.2 in this order: the plan; the step lines and the result lines with `[done/total]` and the reason; the clean-up line; the summary lines; the evidence line; the count of `fail` rows; the notice; the path of the report file last. |
| T-CERT-241 | 3 OS, unit (21.3). A fixed report with `created_utc` `2026-12-08T10:11:12Z`; the default folder with the base folder patched to a temporary folder that has no `certify_reports/`; `--output-folder`; a second run with the same `created_utc`. | The file `certify-report-20261208T101112Z.json` in `certify_reports/` of the base folder, and in the given folder; the command made the folder; `json.loads` of the file equals the report; UTF-8 bytes with no `\r` and one `\n` at the end; the second run writes `certify-report-20261208T101112Z-1.json`, and the first file does not change. |
| T-CERT-242 | 3 OS, unit (21.4). Reports with: each row `pass`; one `fail` in `checks`; one `fail` in `cleanup`; `cameras-busy` in `evidence.reasons` and each row `not-run`; `modified-tree` alone. Then an output folder that is a file; a `certify` that raises `RuntimeError`; a `certify_plan` that raises `RuntimeError`. | The exit codes 0, 1, 1, 1 and 0; then 3 with the class name of the error and the report JSON on stdout; 3 with `RuntimeError` and no file; 3 with no `certify` call. |
| T-CERT-243 | 3 OS, unit (21.2 item 3). `full` with stdin `yes`, `no`, an empty line and a closed stdin; `quick` with a closed stdin. | Only `yes` calls `certify`; each other case exits 4 with no `certify` call and no file; the question comes after the plan and the risks; `quick` reads no stdin and runs. |
| T-CERT-244 | 3 OS, unit (21.5 items 1 and 3). A patched `certify` that calls the installed `SIGINT` handler two times (on Windows also the `SIGBREAK` handler) and then returns a report with `cancelled` when `cancel.is_set()`. A patched `certify_plan` that raises `KeyboardInterrupt`. | After the first call `cancel.is_set()` is true and the cancel line is written one time; the second call raises nothing and does not end the process; the file is written; exit 130; after the run the old handlers are set again. The `KeyboardInterrupt` in the plan gives exit 130, no `certify` call and no file. |
| T-CERT-245 | 3 OS, fakes (21.5 item 2). `certify` patched to call `run.run(...)` with the thread seam (`manager` with fake sources, `devices` with fakes) and the `cancel` of the command; the fake source calls the `SIGINT` handler during the quick take after a control changed. | The report has the rows of T-CERT-16: the running and the later checks `not-run` `cancelled`, `cancelled` in `evidence.reasons`; a thread session closes its group, and the close restores each camera, so `cleanup` is empty and the report has no `notices`; each fake opens one time; the file is written; exit 130; no thread or process is left. |
| T-CERT-246 | 3 OS, unit (21.2 item 2). `certify_plan` patched to give `total` 0 at `quick`. | "Nothing to check at level quick."; exit 0; `certify` is not called; no file. |
| T-CERT-247 | 3 OS, unit (21.7 item 1). `skellycam certify quick` with both functions patched; `uvicorn.Server`, `skellycam.app.create_fastapi_app` and `WorkerRegistry` patched to raise. | None of them is called; exit 0. |
| T-CERT-248 | 3 OS, spawn children (9.3.1 rules 1 and 2). Each target (`_session_child`, `_recheck_child`, `_opencv_child` of `children.py`, and `_child_entry` of `bounded.py` through `in_child` with `ignore_ctrl_c=True`) runs in a `spawn` child with a picklable fake source factory or a fake target that sends `signal.getsignal(SIGINT)` (and `SIGBREAK` on Windows) at its first call. Then `in_child` with no flag. A second case (Q1372): `bounded.in_child` patched to record its flag; the detection of the server (`detect_media_foundation_cameras` with no flag, and `detect_available_cameras` on Windows), then `_enumerate`, `_detect`, `_quick_sync` and `_quick_sync_rate` of a certify run (the Quick Sync calls patched to record the flag). | Each child reports `SIG_IGN` for each signal; the fake target of `in_child` still gets its arguments and its `sender`, and its answer comes back as before. With no flag the child keeps `default_int_handler` for `SIGINT` and `SIG_DFL` for `SIGBREAK`. The second case: the detection of the server gives `False`; each call of the certify run gives `True`. Mutations M1 to M4, M6, M24 and M25 fail this test. |
| T-CERT-249 | 3 OS, unit (rule 5). Fake children that end with no message: a session child before its first `begin`, an OpenCV probe child before `stage` `open`, an `in_child` target before `alive`, the Quick Sync check child (its one message is its answer); each with the cancel set and with no cancel. The Quick Sync rate: case 1 crashes with no cancel, case 2 crashes as the cancel comes. Then each with one first message before its end, with the cancel set. | With no message and the cancel set: `cancelled` rows, no `crashed`, no `process-ended` reason and no `camera-wedged`. With no message and no cancel: the results of today. After a first message: the results of today, also with the cancel set. The rate: the rows of case 1 `crashed`; no rows of case 2. Mutations M13, M14 and M19 fail this test. |
| T-CERT-250 | Console interrupt, fakes, `certify_slow` (rules 1, 6, 10 and 12; rule 15). A child script runs `run.run(...)` with fake `devices`, the picklable fake source factory of the certify tests, two fake cameras, and `checks_path`, `evidence_path` and `recording_folder` in a temporary folder. It sets its own handler that sets the `cancel` event, and writes the report as JSON. The interrupt comes during the quick take. Windows: the script runs in its own hidden console (`CREATE_NEW_CONSOLE`), and a helper attaches to that console and calls `GenerateConsoleCtrlEvent(CTRL_C_EVENT, 0)`, as `test_second_ctrl_c.py` does; a second case sends `CTRL_BREAK_EVENT` to a script started with `CREATE_NEW_PROCESS_GROUP`. Linux and macOS: the script starts with `start_new_session=True`, and the test calls `os.killpg(pgid, SIGINT)` [NV here]. | `cancelled` in `evidence.reasons`; no row with `crashed`; the take ends and keeps its rows, and the later checks are `not-run` `cancelled`; the session closes its group (rule 10, 9.3 [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)): each fake camera records a close with the restore after the interrupt, and no cleanup row and no notice come; no process of the tree is left after the bound of 9.3. Mutation M1 fails this test (the Ctrl-Break case). |
| T-CERT-251 | Console interrupt, fakes, `certify_slow` (rule 7). The script of T-CERT-250. The progress callable sets the cancel at the `begin` of the first check after `<label>:opens` of one camera, so that the check does not start and the camera is touched and judged, not running (8.3). The script first moves the clock of `session_host` past the deadline, so the cancel is not held and the stop is `grace` (9.3); a held cancel would close the group, and phase G would open no camera. The fake source of the phase G child of that camera blocks in its open until the test sees its file flag; the test then sends a second interrupt. | The phase G result of that camera is `restored`; no `camera-wedged` and no `camera-not-restored` for it; its control is back to its "before" value. Mutation M2 fails this test. |
| T-CERT-252 | 3 OS, unit (rule 7), a fake clock. `_recheck` with fake child objects: (a) two children end with no `ready`, the third answers `healthy`; (b) each child ends with no `ready` until the limit; (c) a child sends `ready`, then ends with no answer; (d) a child sends `ready` and answers `restored`; (e) a child whose `ready` wait times out while its sentinel shows it alive; (g) a child that answers, then lives on, and one that ends within 1 s of its answer. Then (f) the child target in the test process, with a sender and a fake factory that record the order of their calls; and a real `spawn` child with a fake factory that blocks until the test sets a flag file. | (a) `healthy` after three starts; (b) `not-restored` at the limit (5 s after a cancel, 20 s after a crash), and no start after it; (c) `replug` after one start; (d) `restored` after one start; (e) no second start until the sentinel shows the end; (f) the order is `ready`, the factory call, the answer; the `ready` message of the real child comes while the factory call blocks; (g) the caller waits 1 s for the end, then kills the child that lives on, and not the other. Mutations M7, M8, M9, M15, M16 and M23 fail this test. |
| T-CERT-253 | 3 OS, unit (rule 8). `certify()` and `certify_plan()` with the thread seam and with the child seam, in the main thread and in another thread, with `signal.signal` patched to record. A cancel during the run. | No `signal.signal` call in the test process; `signal.getsignal(SIGINT)` (and `SIGBREAK`) is the same before and after; no `ValueError` in the other thread. Mutation M10 fails this test. |
| T-CERT-254 | Console interrupt, fakes, `certify_slow` (rule 9.1). The script of T-CERT-250 with no handler. One interrupt during the take; in a second case a second interrupt 2 s later. Ctrl-C only: Ctrl-Break with no handler ends a Python process with no `KeyboardInterrupt`. | `certify()` raises `KeyboardInterrupt` in the script and writes no report; each fake camera process records the restore of its controls. One interrupt: each restore comes before the raise, because the grace stop kills each camera process that is left at `GRACE_S`; no process of the tree is left 10 s after the end of the script. Two interrupts: each camera process restores and ends by itself at its heartbeat limit; no process of the tree is left 60 s after the end of the script. The bounds follow the states of the script, not the time of the interrupt. |
| T-CERT-255 | Console interrupt, fakes, `certify_slow` (rule 2; rule 15.2). Windows: the script of T-CERT-250 with `devices=None`, `detect.detect_media_foundation_cameras` patched to run a fake target through `bounded.in_child` that waits 2 s and gives fake devices, and `encoder.check_quick_sync` patched to a fake target through `in_child` that waits 2 s; the interrupt comes during each wait; the script has its handler. 3 OS: `bounded.in_child` alone with that fake target, under the interrupt of T-CERT-250. Windows: the same with no handler and Ctrl-Break. 3 OS, unit: `_poll` of `bounded.py` with a fake pipe end whose first `poll` raises `InterruptedError` after 0.4 s of a limit of 1 s. | Windows: the fake children answer and end; `detect` and `system:quick-sync` are `not-run` `cancelled`, not `crashed`. 3 OS: `in_child` returns the answer of the fake target. Ctrl-Break with no handler: the script ends at once with no report; the fake child ends its wait after that, and then ends. The unit case: the second `poll` gets the rest of the limit (at most 0.65 s), not a new limit. Mutations M4 and M21 fail this test. |
| T-CERT-256 | Console interrupt, fakes, `certify_slow` (rules 1 and 10). The script of T-CERT-250 with `devices=[]` and `opencv_checks=True` at `full` and the fake factory of the block; the interrupt comes during the probe after the fake set its manual exposure. | The running row and the later rows of the block `not-run` `cancelled`; no `camera-wedged`; the probe child gets the halt, closes its camera (the fake records the close in the probe child) and ends: no cleanup row and no notice (10.8, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)); no process is left. Mutation M3 fails this test. |
| T-CERT-257 | 3 OS, source test (rules 1, 2 and 7.1). An AST walk of `skellycam/core/certify/` and `skellycam/core/camera/capture/bounded.py` finds each `Process(target=...)`. A walk of `encoder.py` and `media_foundation/detect.py` finds each call of `in_child` and each other start of a child. | Each target is in `children.py` and in the list of rule 1, or is the wrapper of rule 2; the first statement of each such target is the ignore (a docstring is not a statement). The entry `_child_entry` starts with `if ignore_ctrl_c: _ignore_ctrl_c()`. `encoder.py` and `detect.py` start no other child, and they call `capture_bounded.in_child` for exactly the stages `detection`, `quick sync` and `quick sync rate`, with no keyword other than `limit_s`, `name`, `times` and `ignore_ctrl_c`; each passes on the flag of its function, whose default is `False`. Each call of the detection and of Quick Sync in `run.py` gives `ignore_ctrl_c=True`; the call in `detect_cameras_devices.py` (the server) gives no flag (Q1372). A new child with no ignore fails this test. Mutations M5, M22, M24 and M25 fail this test. |
| T-CERT-258 | 3 OS, unit (rule 9.2). `_recheck` with a real `spawn` child and a fake factory whose set of the controls takes 1 s; the receive of the caller patched to raise `KeyboardInterrupt` during that set. A second case: a fake factory that blocks far past a limit of 8 s, and `KeyboardInterrupt` at the `ready` message. | `_recheck` raises `KeyboardInterrupt` after the child ended by itself; the fake records the set and the read-back as complete; `kill_tree` is not called while the limit has time left. The second case: `_recheck` raises `KeyboardInterrupt` within the limit and 5 s, and calls `kill_tree` exactly one time. Mutations M11 and M20 fail this test. |
| T-CERT-259 | 3 OS, unit (rule 9.3). `_opencv_camera` with a fake probe whose `get` raises `KeyboardInterrupt`. | `probe.halt()` one time, then `probe.finish(GRACE_S)` one time, and no `probe.stop()`; the `KeyboardInterrupt` goes to the caller. Mutation M12 fails this test. |
| T-CERT-260 | 3 OS, a fresh interpreter (rule 7.1). After `import skellycam`, the test records `sys.modules`, unpickles the argument tuple of each child of rule 1 as the product gives it, with each object of `multiprocessing` left out (a queue or a pipe end pickles only while a child starts), and imports `skellycam.core.certify.children`. | The arguments are plain data, the objects of `multiprocessing` and the source factory; each new module is in `sys.stdlib_module_names`, or is the package `skellycam.core.certify` (a docstring only) or `skellycam.core.certify.children`; `cv2`, `numpy`, `pydantic` and each module of `skellycam.core.camera` are not new. Mutation M17 fails this test. |
| T-CERT-261 | 3 OS, unit (rule 6). A cancelled run with the child seam and fakes; `os.kill`, `psutil.Process.send_signal` and `multiprocessing.Process.terminate` patched to record. | No `SIGINT`, `SIGBREAK` or `SIGTERM` goes to a child, and no child gets `terminate`; each child of the run ends by its own end or by `kill_tree` (`SIGKILL`, or `TerminateProcess` on Windows). On Linux and macOS signal 0 is allowed: it sends nothing, and `psutil` asks with it whether a process exists [U Q1502]. On Windows 0 is `CTRL_C_EVENT`, so it stays forbidden there. Mutation M18 fails this test. |
| T-CERT-262 | 3 OS, no camera [C 5.7; P, 3.1, 3.7] (`skellycam/tests/certify/test_certify_check_list.py`). The list `specs/certify-checks.yaml`, a fake run at each level, and each name that the code can write at each level on each backend: `planned_checks`, the names of `not_built`, the cleanup rows, `<label>:not-reached`, `session:exit` and the names of the OpenCV block, with a camera of each kind (a mode of `<base>`, no `<base>`, a phone). | The file has the top-level key `checks` and the form of 3.1; each name is unique and is not one placeholder alone; each name that the code writes as a row matches an entry with `built: true` whose `level` holds that level; each entry with `built: true` matches a name that the code writes at each level of its `level`, and no other level; each name of `not_built` matches an entry with `built: false` whose `level` holds that level; each entry with `device_classes` is `built: false` and names only classes of 3.1. A run of two good fakes at each level on the backend of the system: each name of `checks` and `cleanup` matches an entry with `built: true` of that level. |
| T-CERT-263 | 3 OS, fakes [C 2.2, 2.6, 3.2, 3.3, 5.3, 7.1; P, 3.7]. A quick run with no camera for each source of the values: git with a clean tree, git with a change, git with a commit with no rule file, a build file with `false`, no build file; the plan; `certify()` and `certify_plan()` with `setups=["x"]`; `memory_bytes` of `_host` with a fake total. | `schema` `skellycertify.report/1.12.0` (3.8); `tree_check` `git`, `git`, `none`, `build-file`, `none`; `tree_rule` the sha256 of the committed rule file, the same, `null`, absent, absent; with `no-git`, `git-failed`, `git-timed-out` and `not-top`, `tree_check` `none` and no `tree_rule`; `tree-not-checked` only for the build file with `false`; the plan has `setups` `[]`; the option changes no check; `memory_bytes` is a multiple of 1048576 and at most the fake total. |
| T-CERT-264 | 3 OS, fakes, a thread session [C 2.6, C 2.7; U Q1429, Q1458, 3.6.1, 9.1]. A clean quick run and a clean full run with 0, 1 and 4 fake cameras, and the plan of each before the run. A quick and a full run with no camera whose detection fails (`crashed`). | `details.checks` of the plan names the rows of `checks` of the run in the same order; no `session:exit` row; `total` and the last `done` equal the count of those rows in each case; with 0 cameras quick has `total` 0, no row and `no-camera`. The failed detection gives `detect` `fail` `crashed` and the other rows of the level; the last `done` equals the `total` of the run, the count of those rows; no `done` is above `total`. |
| T-CERT-265 | 3 OS, no camera [5.4.1 place and plan; C8GP 3, 4, 17]. The plans of quick and full on each backend with a C922, a second C922, a Kiyo Pro (`1532:0e05`) listed first and a C930e. | Full on `media-foundation`: `<label>:auto-off:af`, then `<label>:control:autofocus`, for the first unit of each model only, after the take and clock rows and before `live-at-close` of each camera; the Kiyo Pro pair last; `total` counts them; `details.limits` has `sharpness_floor` 100 and `sharpness_ratio_min` 0.8; `risks` holds the focus sentence of 5.4.1. Full on `v4l2` and `avfoundation` (the OpenCV source): no such name and no focus sentence. Quick: no such name, no such limit, no focus sentence. |
| T-CERT-266 | 3 OS, fakes [5.4.1 steps 1 to 6]. A full run; a fake with focus `auto: true`, `auto_supported` true, value 30, `focus_before_auto` true, and a detailed pattern at each focus state (`detail_by_focus`). | `auto-off:af` `pass` with `focus_value` 30 and no other number; `control:autofocus` `pass` with `focus_read_true` true and `sharpness_auto`, `sharpness_off`, `sharpness_auto_again`, `luma_mean`, each with at most 4 significant digits, and no ratio key; the fake log has exactly two focus sets in the step, `auto=False, value=30` and then `auto=True`, and no exposure or gain set in the step; the state stays `ready` through the step; the status gives `auto: true` at the end of the step; no cleanup row and no notice; the model item and `<model>:gate` are the same as in a run with the step left out. |
| T-CERT-267 | 3 OS, fakes [U Q1422; C8GP 9]. As T-CERT-266, with a fake whose three sharpness levels the test sets with `detail_by_focus`: (a) A high, B below 0.8 of A, C equal to A; (b) B at 0.8 of A exactly, C equal to A; (c) B below 0.8 of A, C below 0.8 of A; (d) the `"auto"` change fails (`set_faults` `((("focus", 30),), 2, "error")`), so C is not measured. | `control:autofocus` `pass` in each case; `focus_read_true` false, true, `null`, `null`; `sharpness_auto_again` `null` in (d); no `fail` row; the model item and the gate do not change. |
| T-CERT-268 | 3 OS, fakes [U Q1423; C8GP 5, 25]. Fakes with focus `auto: false` and `auto_supported` true; `auto: false` and `auto_supported` false; a range with `min` equal to `max`; `auto: true` with `auto_supported` false; `auto: true` with no range (`auto_supported` `null`); `auto: false` at the open and `auto: true` from a frame after the take (`control_at_frame`), so `focus_before_auto` is false. | `not-run` with `auto-off-as-found`, `no-auto-focus`, `no-auto-focus`, `no-auto-focus`, `no-auto-focus`, `auto-off-as-found` on both checks; the fake log has no focus set in the whole run; no numbers on the rows. |
| T-CERT-269 | 3 OS, fakes [5.4.1; C8GP 25]. A fake with no focus control (`present: false`); a fake with `takes_focus_gain` false through a source factory; a fake whose status gives focus `auto: true` with value `null`; a fake with focus `auto: true` and `skip_before` `("focus",)` (`focus_before_auto` `null`). | `not-run` `control-absent`; `not-run` `focus-not-settable`; `not-run` `no-focus-value` after step 1; `not-run` `focus-before-unknown`; no focus set in each case; no `begin` of a focus check in each case. |
| T-CERT-270 | 3 OS, fakes [5.4.1, the scene]. Fakes with focus auto on: a flat grey image (sharpness below 100); a dark image (luma below 24); a bright image (luma above 230); payloads that do not decode. | Both checks `not-run` with `too-little-detail`, `too-dark`, `too-bright`, `no-frame`; `control:autofocus` holds `luma_mean` and `sharpness_auto` where step 1 measured them; no focus set in each case. |
| T-CERT-271 | 3 OS, fakes [5.4.1 steps 2 and 5, the stop rule; C8GP 7, 14, 25]. Two models; the first with `set_faults` `((("focus", 30),), 1, "error")` (the write fails, the read stays `auto: true`); the same with `((("focus", 30),), 1, "readback:focus=31")`. | Case 1: `auto-off:af` `fail` `auto-not-off` with `readback_auto` true; `control:autofocus` `not-run` `prior-check-failed`; the `"auto"` change is still sent (step 5), and the product makes no call for it; `"on"`; no cleanup row. Case 2: `fail` `readback-differs` with `readback_value` 31; `prior-check-failed`; one `"auto"` change with a call; the status ends `auto: true`; `"on"`; no cleanup row. Both cases: the second model `not-run` `focus-step-stopped` on both checks, with no focus set. |
| T-CERT-272 | 3 OS, fakes [5.4.1 safety, the stop rule, the notice]. Two models, the first with `hang_on_control` `focus` armed; the same with `exit_on_control` `focus`; the same with a removal (`device-removed`) after the write. In each case the last periodic dict before the fault gives `focus_auto` true. | Hang: `auto-off:af` `fail` `hung` with its failure facts; `control:autofocus` `not-run` `prior-failure`; no call to that camera after the hang; no `("focus", (label, "on"))` fact; `release:<label>` `camera-wedged`, its notice and `camera-focus-off`, also with the stale `focus_auto` true; the second model `not-run` `focus-step-stopped` on both checks with no focus set; the report is valid. Exit: the same with `crashed` and `exit_code` 3. Removal: `control:autofocus` `fail` `device-removed`, `camera-wedged`, `camera-focus-off`, the second model stopped. `<model>:gate:no-hang`: `fail` for the hang and the exit (U Q1470; B1, `HANG_REASONS`), `pass` for the removal (U Q627, MEE1 2). |
| T-CERT-273 | 3 OS, fakes [5.4.1 step 5, the stop rule; C8GP 25]. Two models; the first fails the `"auto"` change of step 5: (a) `set_faults` `((("focus", 30),), 2, "error")`, so its close restore (count 3) works; (b) `refuse_auto_on` `("focus",)`, so its close restore also reads back `auto: false` (`restore_ok` false). | Both: `control:autofocus` `pass` with `sharpness_auto_again` `null` and `focus_read_true` `null`; step 5 sends no `"on"`; no third focus call from certify; the close of the product makes the restore set `auto=True`; the second model `not-run` `focus-step-stopped`. (a): `close_step` sends `"on"`; no cleanup row, no notice. (b): no `"on"`; `release:<label>` `camera-not-restored`, its notice and `camera-focus-off`. |
| T-CERT-274 | 3 OS, fakes [5.4.1 safety; C8GP 25]. `hang_on_control` `"focus"`, armed with `FakeLog.arm_hang()` after the write, so the `"auto"` change of step 5 hangs; `on_arm` `"stall"`, armed with `FakeLog.arm()` after the write, so the camera stalls in step 3 or 4. | Hang: `control:autofocus` `fail` `hung`; no `"on"` (the scan after step 5 finds the camera wedged); `release:<label>` `camera-wedged`, its notice and `camera-focus-off`. Stall: `fail` `stalled`; the camera is in `left`, so step 5 sends no `"auto"` change and no `"on"`; `release:<label>` `camera-not-restored`, its notice and `camera-focus-off`. Both: no later call to that camera; the next model `focus-step-stopped`. |
| T-CERT-275 | 3 OS, fakes [5.4.1 the waits, step 5, the end table; C8GP 8, 24, 25]. (a) `live_set_delays` `((2, 60),)`: the product gives up on the write at 30 s, and the set still waits at the close; (a2) `live_set_delays` `((3, 60),)`: the product gives up on step 5; (b) the apply of the write patched to await the real apply and then wait for ever; (c) the same for the `"auto"` change; (d) a ring with no new frame in step 3 while the camera stays `ready`; (e) `live_set_delay_s` 4.5 (a slow set); (f) as (a), with a patched close dict that gives `t_close_ms`, `restore_ok` true and `focus_auto` true. | (a) `auto-off:af` `fail` `open-failed` after about 30 s, with no `timed-out`; the scan finds the camera in `left`, so there is no step 5 (no `"auto"` change in the fake log before the close) and no `"on"` from step 5, although the status still gives `auto: true`; the camera closes; `release:<label>` `camera-not-restored`, its notice and `camera-focus-off`; `<model>:gate:no-hang` `pass`; the next model `focus-step-stopped`. (a2) `control:autofocus` `fail` `open-failed`; the status still gives the `controls` of the periodic read, but no `"on"`; the cleanup row and the notice as in (a). (b) `fail` `timed-out` after 35 s plus 1 s; the apply task is not cancelled (`asyncio.wait`); no step 5 and no further focus call from certify; the close runs while the task runs and restores focus (`auto=True` in the fake log); `close_step` sends `"on"`, so no cleanup row and no `camera-focus-off`; the next model stopped. (c) `control:autofocus` `fail` `timed-out`; the close restores; `camera-focus-off` when `close_step` sends no `"on"`. (d) `not-run` `no-frame` within 5 s plus 1 s, then step 5 runs. (e) both checks judge with no `timed-out`. (f) `close_step` sends `"on"`; no cleanup row and no `camera-focus-off`. |
| T-CERT-276 | 3 OS, fakes, the child seam [5.4.1, 8.3, 9.3, 9.3.1; U Q1469; C8GP 19, 21 to 23, 25]. A cancel in step 1; a cancel while the write is held (`live_set_delays` `((2, 2),)`); in that held write also an abandon, the Ctrl-C handler of `skellycam certify` (`command.py`, it sets the cancel) and the end of the time limit of the session child (`timed-out`); a cancel in step 4; a cancel in step 6; a cancel in the held write with the close of the group patched to pass the N3 limit; a cancel in step 6 (no refused `begin`) with the same patched close; a second camera that the step did not reach. | Held write: no kill; `out.stop` stays `None` until `closing`; the `begin` of `control:autofocus` gets `False` at once and is not in `pending`; no step 3, 4 or 6; one `"auto"` set in the fake log; the fact `"on"`; the session sends `closing`, and the close of the product runs to its end (`clean`); phase G opens no camera; no cleanup row and no `camera-focus-off`; the run stop is `cancelled` (`control:autofocus` `not-run` `cancelled`), or `timed-out` (`control:autofocus` `not-run` `prior-check-failed`); no row and no reason holds `over-budget`. A cancel in step 1, 4 or 6 (9.3 [U CR29], [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)): no kill before the end; step 1: the `begin` of the write gets `False`, no focus set; steps 4 and 6: the steps run to the end of `control:autofocus`, which keeps its row, and the next `begin` gets `False`; `closing`, `clean`, `refused` false; phase G opens no camera; no cleanup row and no notice; the run returns within the bound of 9.3. Close past its limit: the stop in the close is `grace`; after a refused `begin` in a window, `refused` and not `clean`, so each touched camera counts as running and phase G makes no `_recheck` call, and `camera-not-restored` and its notice come for each touched camera that the close facts do not cover; after the cancel in step 6 (held to the next `begin` outside a window, `refused` false), phase G re-checks each touched camera that has no step running (a `_recheck` call for each). T-CERT-179 stays green and unchanged. No check starts after the stop; the second camera gets no focus set; the run returns within the bound of 9.3 with the window. |
| T-CERT-277 | 3 OS, fakes [5.4.1, 8.3 N2, 9.3; C8GP 25]. The caller dies in step 4; the caller dies while the write is held (`live_set_delays` `((2, 2),)`); a time-out of the session child in step 1, in step 4 (in the window, 1.5 s after the answer `True` to the `begin` of `control:autofocus`) and in step 6; each time-out case `alone`. | Caller dies in step 4: the session child closes its group within 15 s, and the fake log has the restore set `auto=True`. Caller dies in the held write: the fake log has the write after the death (the hold); the kill flag is set, the session makes no step 5, the close of `_watch_caller` restores (`auto=True` in the fake log), and the child ends with exit code 3. Time-out in step 1: no focus set, phase G gives the plain open, no cleanup row from the step. Time-out in step 4: steps 4 and 5 run, the `grace` stop applies within 1 s after `"on"` and before `closing`, `control:autofocus` is in `pending`, `fail` `timed-out`; phase G does not open the camera; `release:<label>` `camera-not-restored` and its notice. Time-out in step 6: the fake log has the `"auto"` set of step 5; `control:autofocus` `fail` `timed-out` (`_blame`); phase G does not open the camera; `release:<label>` `camera-not-restored` and its notice. Each time-out: a `grace` stop, and no `camera-focus-off`; in steps 1 and 6 with no window. |
| T-CERT-278 | 3 OS, fakes [5.4.1 place, U Q1423]. Three models with focus auto on, the Kiyo Pro listed first; per-call times in the fake logs. | The focus sets of the Kiyo Pro come after the last set of each other camera; at each time at most one camera has focus `auto: false`; a camera gets no set while the step of another camera runs; no focus set before the take rows end. |
| T-CERT-279 | 3 OS, fakes [5.4.1, which camera gets a write]. A camera that hung in the take; a camera that stalled in the take; a camera that failed `settings-stick:readback`; a `too_slow` camera (its status gives `too_slow` from the start of the step, a patch of the test: no product path makes such a camera today, 6NQA 4). | Both checks `not-run` `prior-failure`; both `not-run` `prior-check-failed`; the step runs, and both checks `pass`; the step runs, and both checks `pass`. No focus set on the first two cameras. |
| T-CERT-280 | 3 OS, fakes [5.4.1 place; C8GP 3]. Two models; the second stalls during step 4 of the first. | The stall of the second gives its B1 row on its own `live-at-close`, not on its `auto-off:af`; its focus checks are `not-run` `prior-check-failed` with no focus set; the stop rule does not fire, and the first camera gets its two rows and its restore. |
| T-CERT-281 | 3 OS, fakes [5.4.1 step 2; ADR-01TC; C8GP 25]. A fake whose focus value moves from 30 to 34 in step 1 (`control_at_frame` `(("focus", True, 34, <a frame of step 1>),)`); a fake whose status gives `v` 31 on a range with step 2 (`min` 0). | Case 1: the write uses 34, the value of the status read 2.2 s after step 1, not 30. Case 2: `focus_value` 32 (`grid_value` rounds half up); the response has `control_value_clamped`; `auto-off:af` `pass` with a read-back of 32. |
| T-CERT-282 | 3 OS, fakes [5.4.1 step 5; C8GP 7, 25]. `reports_auto` `("focus",)`: the read-back gives focus `auto: true` after the write; a spy on `create_or_update_camera_group` of the session. | `auto-off:af` `fail` `auto-not-off`; the spy sees one request with `focus: "auto"` for the camera after the write and before the close of the group (the close restore also sets `auto=True`, so the fake log alone cannot show step 5); `"on"`; no `camera-focus-off`; the next model `focus-step-stopped`. An unexpected error in measure B: step 5 still sends `focus: "auto"` before the close, and `"on"` comes [6NQA 7]. The scan after the write and the scan before step 5 raise: no `focus: "auto"` from step 5 before the close, and `camera-focus-off` comes only when the close did not confirm auto focus on [6NQA 9]. |
| T-CERT-283 | 3 OS, fakes [5.4.1 the waits; 6NQA 1]. The time of the step for one camera with each wait just under its limit (patched, with the limits scaled by 1/10 to keep the test short: frame waits just under 0.5 s, applies just under 3.5 s; the waits of 2.2 s and 1.1 s stay); `_drive` with a scripted session whose deadline passes in the window. | The step of that camera ends within the sum of the limits plus 2 s; no `timed-out`; step 5 runs; the answer `True` to `begin("<label>:auto-off:af")` moves the deadline of `_drive` 120 s later, so the run does not stop after `"on"`. A deadline that passes in the progress call of that `begin`: no answer `True`, no window, the time-out applies at once, and `_blame` does not blame `auto-off:af` (it is `not-run` `prior-check-failed`) [6NQA 8, 9]. A second `begin` of the same `auto-off:af` adds no time [6NQA 8]. |
| T-CERT-284 | 3 OS, fakes, the child seam [5.4.1 the caller, items 1 and 3; C8GP 19]. A cancel that the test sets (a) in the progress call of `begin("<label>:auto-off:af")`; (b) inside `session.ack(True)` of that `begin`, by a wrapper that sets the cancel before it passes the answer on. | (a) out of a window, held (9.3, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)): the `begin` gets `False`, the label is not in `windows`, `refused` stays false, and no kill comes; the fake log has no focus set; `closing`, `clean`; phase G opens no camera; no cleanup row and no `camera-focus-off`. (b) the wrapper asserts that the label is in `windows` when `ack(True)` is called (a label added after the ack fails this assert; T-CERT-288 also checks the order); no kill before `closing`; the write and step 5 run; the end is clean; no `camera-focus-off`. A thread session in case (a): no write, `close_step` runs, the end is clean, no cleanup row. |
| T-CERT-285 | 3 OS, fakes [5.4.1 the end table, step 6; C8GP 25]. Each armed after step 5: `hang_at` `"set_controls"` with `FakeLog.arm_hang()` (the next periodic read hangs); `on_arm` `"stall"`; `on_arm` `"exit"` (the process ends at the next frame); `on_arm` `"remove"`. | Hang: `control:autofocus` `fail` `hung`, `release:<label>` `camera-wedged` and its notice. Stall: `fail` `stalled`, `camera-not-restored` and its notice. Exit: `fail` `crashed`, `camera-wedged`. Removal: `fail` `device-removed`, `camera-wedged`. Each: step 5 sent `"on"`, so no `camera-focus-off`; the next model `focus-step-stopped`. |
| T-CERT-286 | 3 OS, fakes, the child seam [5.4.1; 9.3.1 rule 9]. A `KeyboardInterrupt` raised in the caller (no handler) in step 4. | `certify()` raises `KeyboardInterrupt`; the session child gets a `grace` stop with no wait for the window; the fake camera process ends at its heartbeat limit, and its log has the restore set `auto=True`; no process is left. |
| T-CERT-287 | 3 OS, fakes, the child seam [5.4.1 the end table]. The test kills the session child and its camera processes from outside in step 4; the caller lives. | The stop is `crashed` (`_silent_end`); `control:autofocus` `not-run` `crashed` with `exit_code`; phase G does not open the camera; `release:<label>` `camera-not-restored`, its notice and `camera-focus-off`; the run returns within the bound of 9.3. |
| T-CERT-288 | 3 OS, no camera, the time-out case of a cause in a window `alone` [5.4.1 the fact, the caller; C8GP 19]. `_well_formed` with `("fact", ("focus", ("cam0", "on")))`, `"written"`, `"other"` and a bare string; `_drive` with a scripted session that sends `begin`, `focus` facts, `done` rows and `closing`, and a cancel in a window. | `"on"` is well formed; `"written"`, `"other"` and the bare string are `bad-output`; the answer `True` to a `begin` that ends in `:auto-off:af` puts its label in `windows` before the answer; `"on"` takes it out; a `focus` fact never changes `pending` or `current`; in a window `out.stop` stays `None`, each `begin` gets `False` at once, a refused `begin` is not in `pending`, and a `done` row is kept; with no refused `begin` a time-out applies at `"on"`, when `windows` is empty, with `grace`, and a cancel stays held after `"on"` with no stop of the session (9.3); after a refused `begin` it waits for `closing`; at the limit it applies with `grace`; `running` holds a label still in `windows`; it holds each touched label only when `refused` is true and the end is not clean; with `closing`, no clean end and no refused `begin` it holds only `pending` and `windows`; it holds none after a clean end; a refused `begin` leaves `current` as it was. |
| T-CERT-289 | 3 OS, fakes [5.4.1 the notice; C8GP 13, 25]. Step 5 fails (`set_faults` `((("focus", 30),), 2, "error")`), and the close dict (patched where the fake cannot give it) has (a) `t_close_ms`, `restore_ok` false (the exposure restore failed) and `focus_auto` true; (b) `t_close_ms`, `restore_ok` true, no `focus_auto`; (c) no close dict; (d) `restore_ok` `null` (no restore ran) and `focus_auto` true. | (a) `close_step` sends `"on"`; `camera-not-restored` and its notice, no `camera-focus-off`. (b), (c) and (d): no `"on"`; `camera-focus-off`. |
| T-CERT-290 | 3 OS, fakes, the child seam [5.4.1 the caller, item 5; N2; C8GP 25]. A cancel while the write is held, and step 5 that does not answer within the limit (`live_set_delays` `((2, 2), (3, 60))`). | The stop applies at 23 s plus 1 s after the cause (a `grace` stop, 9.3.1 rule 10); the label is still in `windows`, so it is in `running`; phase G makes no `_recheck` call for that camera (a spy on `_recheck`); `release:<label>` `camera-not-restored` with its notice, and `camera-focus-off`, both for that camera. A stop at 23 s with the label not in `running` gives a `_recheck` call and fails this test. |
| T-CERT-291 | 3 OS, fakes, the child seam [5.4.1 the caller, item 3]. A cancel that the test sets in the progress call of `begin("<label>:control:autofocus")`, in the window; the same with the end of the time limit (`timed-out`) in that progress call. | The `begin` gets `False`; `out.stop` stays `None`; `current` is back to `<label>:auto-off:af`; no kill before `closing`; step 5 runs; the end is clean; no `camera-focus-off`. The time-out: `control:autofocus` `not-run` `prior-check-failed`, not `fail` `timed-out`. |
| T-CERT-292 | 3 OS, fakes [5.4.1 step 5; C8GP 7, 25]. A fake patched so that the `"auto"` set of step 5 takes `auto=True` and then raises a `CaptureFailure` that is not a hang (the camera took the value, and the product publishes nothing). | Step 5 waits 1.1 s after the call before its status read; the status read gives `auto: true` from the periodic read; `"on"`; no `camera-focus-off`. Without the wait the read would give `auto: false` from before. |
| T-CERT-293 | 3 OS, fakes, the child seam [5.4.1 the caller, item 9; 10.8; 6NQA 2]. `opencv_checks=True`; step 5 that gets no answer (`live_set_delays` `((3, 60),)`: the product gives up at 30 s, and no `"on"` comes), with no cancel: a stopped run never starts the OpenCV block; a second camera of the step that is not in `windows`. | The OpenCV block skips the camera still in `windows` (no probe child opens it) and probes the second camera; the first camera gets `camera-not-restored`, its notice and `camera-focus-off`. |
| T-CERT-294 | 3 OS, fakes, the child seam [5.4.1 the end table]. The session child is killed from outside between the answer `True` to `begin("<label>:auto-off:af")` and the write (a wrapper on `ack` that kills the child tree after it sends `True` and the fake counts the write call). | The write call started before the kill and the fake log has no focus set (the hold); the label is in `windows`; the stop is `crashed`; phase G makes no `_recheck` call for the camera; `release:<label>` `camera-not-restored`, its notice and `camera-focus-off` (a false notice, on the safe side). |
| T-CERT-295 | 3 OS, no camera [C 5.4, C 6 rules 17, 18 and 20; P, 3.8 item 2]. Each cell `Text for the person` of the table "Codes of skellycam" of `skellycam/REASON_CODES.md` that is not the mark. | Each text has 1 to 200 characters; it holds only letters, marks and digits (Unicode L, M and N), the space and the characters of rule 18 (`.` `,` `:` `;` `_` `+` `=` `(` `)` `'` `%` `/` `?` `·` `-`); `markdown_problems` of `report_rules.py` gives no problem (rules 17 and 20); no `://` and no `www.` in any case. |
| T-CERT-296 | 3 OS, no camera [C 5.3, C 5.4; P, 3.8 item 2]. `catalog.REASON_CODES`, `catalog.NOTICE_CODES` and the tables of the list. | The first table whose header has the cells `Code` and `Text for the person` is "Codes of skellycam"; the table "Common codes" has no such column; each row of a table has the cell count of its header; each code of `REASON_CODES` that is not a common code of C 5.3 has a row in "Codes of skellycam" with a text or exactly `A note for the team: no row.`, also `camera-wedged` and `camera-not-restored`; the row `<ExceptionClass>` has `did not pass a check`; each notice code has a row in "Notice codes" whose last cell starts with `Camera <name>`. |
| T-CERT-297 | 3 OS, no camera [P, 3.8 items 2 and 3]. A fresh interpreter that runs the read of a host: `importlib.util.find_spec("skellycam")`, the file `REASON_CODES.md` of the package folder, the first table with `Code` and `Text for the person`. `pyproject.toml` and `skellycam.spec`. | The read gives a text or the mark for each code of `REASON_CODES` that is not a common code, equal to the cells of the file; `skellycam` is not in `sys.modules` of that interpreter at its end; `[tool.setuptools.package-data]` names `REASON_CODES.md` for `skellycam`; `skellycam.spec` has a `datas` line for the file. |
| T-CERT-298 | 3 OS, fakes [P, 3.8 item 4]. Units whose `capture_modes` hold: YUY2 1280x720 at 30; NV12 1280x720 at 29.97; YUY2 1280x720 at 15; MJPG only; `RAW` 1280x720 at 30; YUY2 1920x1080 at 30 only; and a unit with `modes_read` false. | `has_raw_720p30` on `<label>:detect` and on `<label>:detect:mjpg-mode` is true, true, false, false, false, false and `null`; the result and the reason of `<label>:detect:mjpg-mode` are as before; no camera opens for the read. |
| T-CERT-299 | 3 OS, fakes [5.4.1; P, 3.8 item 5]. Fakes with `takes_focus_gain` false and: `auto_supported` false; a range with `min` equal to `max`; `auto_supported` true with the range 0 to 255; no range (`auto_supported` `null`). The same four with `takes_focus_gain` true. | With `takes_focus_gain` false: `not-run` `no-auto-focus`, `no-auto-focus`, `focus-not-settable`, `focus-not-settable`. With it true: `no-auto-focus`, `no-auto-focus`, the steps of T-CERT-266, `no-auto-focus`. In each case with `takes_focus_gain` false, and in each `no-auto-focus` case, no focus set and no `begin` of a focus check. |
| T-CERT-300 | 3 OS, no camera [P, 3.9 item 1]. `model_product` with made-up firmware texts: `HD Webcam`; `HD Webcam SN12AB34CD56`; `Logitech® C920`; a text that cannot be read; an empty text; a camera with no USB id; `iPhone Camera`; `Cam <x>`; a text with a private term. | `HD Webcam`, `HD Webcam`, `Logitech C920`, then `null` for each other case. |
| T-CERT-301 | 3 OS, no camera [P, 3.1, 3.9 item 2, 10.8]. Five fakes of one USB id: two with one text, one with another text, one with no text, one with no USB id. The OpenCV block of three of them. | The labels have the mark of each text, `.0` and `.1` for the two units of one text, no mark with no text and with no USB id; the block keeps one unit for each text; the longest check name has 80 characters and matches the pattern of C 3.4. |
| T-CERT-302 | 3 OS, no camera [P, 9.4 rule 1, 3.9 item 3]. A list with an entry of a USB id and a text and an entry of the same USB id alone; the shipped list. | The entry of the id and the text names a camera with that text; a camera with another text gets the entry of the id; another id gets its filtered text; each shipped key has one of the two forms. |
| T-CERT-303 | 3 OS, no camera [P, 2.5, 11.2, 3.9 item 4]. A record with a row from before 3.9; rows written for two texts; an evidence file with a row with `product` and a row with none; `mark_devices` with a `product` function. | The old row marks only the model with no text; the writer replaces only the row of the same text; `evidence_state` and `mark_devices` match the text, and a `verified` row with no `product` matches only a model with no text. |
| T-CERT-304 | 3 OS, fakes [P, 3.4, 3.9 items 2, 4 and 5]. A quick run with three fakes of one USB id, two with one firmware text and one with another, and its plan. | The report obeys the rules of format 1.13.0 (`report_rules.py`); two `camera` items with `device` and `product`; two `<model>:units` rows with the marks; two record rows with `product`; the plan gives `product` in `details.cameras`, each camera checked, and no unchecked model. |
| T-CERT-305 | 3 OS, spawn children, fakes [2.1.1 rules 1 to 6]. `_recheck` with a real phase G child: an answer; `ready` and then an end with no answer; a `KeyboardInterrupt` at `ready` and the end of the child by itself; a factory that blocks, so the child is killed at the limit. | At the return no ended child is left. Linux and macOS: its pid is not in the process table as a child of the caller. Windows: the caller asked for its exit code. The test calls no `exitcode`, `is_alive()`, `join()` or `active_children()` and starts no process before its assert: each of these collects the child and hides the fault. |
| T-CERT-306 | 3 OS, spawn child, fakes [2.1.1 rules 6 and 7]. A real session child and one `stop()` with no `finish()`: `grace`; `kill`; `grace` with a `KeyboardInterrupt` in the wait of `GRACE_S`. | At the return no ended session child is left, as in T-CERT-305. Windows: one lookup of 9.3, and the child is not collected yet at that time. Linux and macOS: no lookup, because the child ended. |
| T-CERT-307 | 3 OS, unit, a fake process [2.1.1 rules 3 to 5]. `close()` of a phase G child: the exit code comes at the third question; it never comes; the pid is gone and `exitcode` stays `None`; the child did not end. | The caller asks until it has the exit code. It gives up at `REAP_LIMIT_S`. With the pid gone, or with a child that did not end, it does not wait. No `join` has a timeout other than 0. |
| T-CERT-308 | 3 OS, unit, the fake process table of T-CERT-219 [2.1.1 rule 7]. A first stop that collects the child. Windows: then a camera process with the pid of the child as its parent comes into the table; then a second stop. Linux and macOS: then the table gives the pid of the child to another process with a child of its own; then `remember()` and a second stop. | The first stop asks for the exit code. Windows: the first stop kills the two camera processes of the table, and the second stop kills the late one. Linux and macOS: no stop makes a lookup; the tree is empty and nothing is killed. |
| T-CERT-309 | 3 OS, unit, the fake process table of T-CERT-219 [2.1.1 rule 7; 9.3]. The snapshot of the first stop raises `OSError`; then a second stop. | The first stop asks for the exit code and kills nothing. Windows: the second stop makes its lookup and kills the two camera processes. Linux and macOS: no stop makes a lookup, and nothing is killed. |
| T-CERT-310 | 3 OS, spawn child, fakes [2.1.1 rule 6]. A real session child and a `stop("grace")` with a `KeyboardInterrupt` at the end of its wait for the child; in a second case at the question for the exit code. Then a second `stop("grace")` with no `finish()`. | The interrupt goes to the caller and the child is not collected yet. After the second stop no ended session child is left, as in T-CERT-305. |
| T-CERT-320 | 3 OS, no camera [P, 3.9 items 1 and 4]. `detect_available_cameras` on Windows with a stand-in for the Media Foundation list: two cameras of one USB id with two texts, and a camera whose text holds a private term; a record with a row for one text and a row with no `product`. | Only the camera with the text of the row, and the camera with the refused text, are `checked`. |
| T-CERT-321 | 3 OS, no camera [U Q1084; P, 3.9 item 6]. `opencv_skip` after a wedge: a healthy session camera of the same USB id with another text; unmatched cameras of the same USB id with another text and with no text; another USB id. | The wedged camera and the two unmatched cameras of its USB id are skipped; the healthy camera and the other USB id are not. |
| T-CERT-322 | 3 OS, no camera [U Q1552; 11.2]. Evidence rows of one USB id with and with no `product`, `verified` and `known-bad`, in both orders; a local record row with no `product`. | A `known-bad` row with no `product` gives `known-bad` for each camera of the USB id, also with an exact `verified` row; a `verified` row with no `product` applies only to a model with no text; the local row marks no model with a text. |
| T-CERT-333 | 3 OS, tool [P, 22.1 item 2] (`tools/tests/test_certify_app_boundary.py`). Each Python file of `skellycam/certify_app/`; then sources with `import skellytracker`, `from freemocap.x import y`, an `import requests` in a function, and a source with a relative import, `import json`, `import fastapi` and `from skellycam.core.types.type_overloads import SharedValue`. | No file of the folder imports outside the boundary. Each of the first three sources is refused; the last passes. |
| T-CERT-334 | Replaced by T-PKG-1 of [`shared-packages.md`](shared-packages.md) (the certify part). | – |
| T-CERT-338 | 3 OS, no camera [P, 22.2]. `certify_app()`, and `current()` of `skellycam.certify_app`. | `current()` returns the app of `skellycam.certify_values`. `name` `skellycam`, the data folder of the test, `platform_key` equal to `skellycam.platform_key()`, `lock_on_new_platform` `True`, the default `gated_kinds`, `lock_condition` the camera condition of 22.2; `unchecked_cameras` and `cameras_checked` are the functions of 22.2 [U Q1628]; `INTERFACE_VERSION` is 4. |
| T-CERT-339 | 3 OS, no camera [U Q1628, 22.2]. A stand-in camera group manager: a hung camera; `wedged_camera_ids()` with a `stalled` camera and a `camera-close-cut` camera with no name; a `closed_failures` entry that `wedged_camera_ids()` does not give; one unchecked model. | `hung_cameras` gives the hung camera. `wedged_cameras` gives the two cameras of `wedged_camera_ids()` with their name and code, and not the entry of `closed_failures`. `unchecked_cameras()` gives the model. |
| T-CERT-340 | 3 OS, no camera [P, 22.3 item 4]. `holds()` with an open group, a group that records, a Detect that holds the lock, and claims. | `cameras` for the open group, `recording` for the other, `detect`, and each claim one time. |
| T-CERT-341 | 3 OS, no camera [U Q1629, 22.2 `jobs`, `plans`]. The quick job with a stand-in of `skellycam.certify` that returns a report: with no `cameras`; with `cameras` and `only_cameras` false; with `cameras` `[]`; with `cameras` and `only_cameras` true, and no record; the plan with and with no `cameras`. | The stand-in gets `recording_folder` `<data folder>/certify` and a `wedged_out` set each time. The report is in the hand-in list. The start check record has the platform of this system. The stand-in gets `cameras` `None`, the labels, `None` for `[]` [U Q1642], then the labels; only the last run writes no record. The plan calls `certify_plan` with the `cameras` of the call (`None` when there are none or for `[]`). |
| T-CERT-342 | 3 OS, no camera [P, 22.3 items 1 and 3, 22.5 item 1]. The two routers on a bare app with a stand-in check manager and reporting on (22.7): plan, start, cancel, hand-in list; then a start with an open group. | The routes answer. The start with an open group gets 409 `pipelines-running`, and the message ends with ": the live view (press Close all cameras to turn it off). Stop it first." The hold texts of `hold_text` are "the live view (press Close all cameras to turn it off)" and "a recording (press Stop Recording first)". |
| T-CERT-343 | 3 OS, no camera [P, 22.3 item 2]. The SkellyCam app while a check runs, after a good status read: an apply, a record start and a Detect. | Each gets 409 `quick-check-running`. `camera_router.dependencies` is empty. |
| T-CERT-344 | 3 OS, no camera [P, 22.3 item 6]. `app_state` before the first refresh, after a start, and with no check manager. | `certification` is `null`, then the state with the run, then `null`. |
| T-CERT-345 | 3 OS, no camera [P, 22.3 item 7]. `/shutdown` and the lifespan end with a check that runs; an apply while `end_check()` waits. | `end_check()` comes before the camera close and before the kill flag. The apply gets 409 `quick-check-running`. |
| T-CERT-346 | 3 OS, no camera [P, 22.3 item 5]. The lifespan with the kill flag type of `skellycam/__main__.py` and a real worker registry, under beartype. | The check manager is made, the refresh loop runs one pass, and the lifespan ends. No check starts. |
| T-CERT-347 | 3 OS, no camera [P, 22.5 item 3]. An apply before the first status read, after a status read that raised, and after a good status read. | The first two get 409 `start-check-required` with "still starting". The third is admitted. |
| T-CERT-348 | 3 OS, no camera [P, 22.2 `own_identity`]. `own_identity` and `run._report(...)["package"]` with the same stand-in build values. | The package blocks are equal. The report of a fresh `run._RunState()` has no `details.limits`. |
| T-CERT-349 | 3 OS, no camera [P, 22.3 item 5]. The refresh loop with a `refresh()` that raises one time. | The loop logs the error and runs the next pass. The kill flag stays false. |
| T-CERT-350 | 3 OS, no camera [P, 22.2 `log_queue`]. No websocket log queue. | `log_queue()` is `None`. |
| T-CERT-352 | 3 OS, no camera [U Q1597, P, 22.5 item 2]. A relay address (22.7 item 9). An apply with the real `start_check_needed` and no record: before a Detect; with a detected camera; after a Detect that found no camera; after a start check that ended with a pass; with a record of this platform. | The first two get 409 `start-check-required` ("must finish its system checks before cameras can start"), a Detect is admitted, and `start_required` is true. The other three are admitted, and `start_required` is false. |
| T-CERT-353 | 3 OS, no camera [P, 22.3 item 7]. `end_check()` and `/shutdown` while `shutdown()` of the check manager raises. | `end_check()` does not raise. `/shutdown` closes the cameras and sets the kill flag. |
| T-CERT-354 | 3 OS, no camera [P, 22.3 item 6]. `certification_state()` while `shared_state()` raises. | It gives `null`. |
| T-CERT-351 | UI unit, Node [P, 22.4 item 2]. `certificationAfter` of `skellycam-ui/src/store/slices/connection/certification.ts`, which the connection slice uses: a snapshot with `certification`, a second snapshot, a snapshot with no field, a disconnect. | The state holds the field, then the new value, then `null`, then `null`. |
| T-CERT-360 | 3 OS, fakes [U Q1615; 2.5.1 item 1]. A marked fake of an unchecked model; the switch at its default, then `True`. | `ask_unchecked` is `False` by default; with the default, the apply opens the camera; with `True`, the same apply of a second unchecked fake gets 409. |
| T-CERT-361 | 3 OS, fakes [U Q1603; 2.5.1 items 3 to 6]. Marked fakes of a checked model A and an unchecked model B; the switch on. An apply of A and B; the same with `unchecked` `"not-now"` and `not_now_models` [B]; a close of all groups and the apply with no field. | The first apply gets 409 with exactly the detail of item 4, one model B with `camera_ids` [B]; no group, no camera process, `opening_camera_ids` empty, `creating` false. The second apply opens A and B. The third apply opens them with no 409 (the set stays). |
| T-CERT-362 | 3 OS, fakes [U Q1603; 2.5.1 items 5, 6]. Models A (checked), B and C; two fakes of one USB id with other product texts (D1, D2). | "Not now" for B in a request of B and C gives 409 that names only C, and the set holds only B; a named model that is not in the request is not added; "Not now" for D1 does not admit D2; `unchecked` `"checked"` gets 422. |
| T-CERT-363 | 3 OS, fakes [2.5.1 item 3]. Fakes with no backend, with no USB id, of a `verified` model, a hung fake, an open camera whose record row then goes, and an unselected camera of the group; each with a marked unchecked control fake in the same request. | Each 409 names only the control fake: the unmarked, `verified`, hung, open and unselected cameras are not examined; the hung fake gets `camera_hung`. |
| T-CERT-364 | 3 OS, fakes [U Q1603; 2.5.1 item 7]. A 409 for B; then the record holds B, with no detection between; then a record that does not parse. | The next apply opens B; after `refresh_checked()`, `unchecked_models()` has no B; with the bad record each marked model is refused. |
| T-CERT-365 | 3 OS, fakes [2.5.1 item 8]. The configs of T-CERT-361. | `unchecked_refusal` gives the detail of the 409; with `"not-now"` for B it gives `None` and the set stays empty; with the switch off it gives `None`; it starts no detection and no camera process. |
| T-CERT-366 | 3 OS, fakes [host-api.md 6b]. Devices marked with their product text, then a firmware read that raises. | The items and keys of 6b; each `label` equals the label of `details.unchecked` of the plan for the same devices; a virtual camera is left out; `not_now` after a "Not now"; no firmware read. |
| T-CERT-367 | 3 OS, fakes [U Q1604; host-api.md 6b]. A stored detection with one camera of model M and two of model N, a fresh device list with a second camera of M, a label of a model in neither list, a `nousb` label and a virtual camera. | A label of M gives both cameras of M; a label of N both of N; the absent model each camera of its USB id; `nousb` each camera with no USB id; `None` each camera that is not virtual. |
| T-CERT-368 | 3 OS, no camera [U Q1604, Q1616; 2.4]. `run()` with a stand-in session: a `camera-wedged` unit, a `stalled` unit, a unit whose close did not end, a unit whose restore failed, a healthy unit; a cancel with one unit in its open and one with a step running; a stop `timed-out`; a raise during the session; an OpenCV probe that a cancel stops: killed, and ended by itself after its halt (10.8). | `wedged_out` holds exactly the cameras that 2.4 names: not the healthy unit and not the unit whose restore failed; after the time-out and after the raise, each camera of each selected model; the killed probe: its camera, with `camera-not-restored`; the probe that ended by itself: no camera and no cleanup row; the raise goes on to the caller; no `camera_id` in the report, the record or a progress message. |
| T-CERT-369 | 3 OS, fakes [2.5.1 item 2]. `create_and_start_camera_group` with a marked unchecked fake and the switch on. | It raises the 409 of item 4 and makes no group. |
| T-CERT-370 | 3 OS, no camera [U Q1621; 2.4, 9.3]. `run()` with a stand-in detection child that reads the modes of one camera, or reads none, at a cancel, an abandon or the end of the budget; a child that the kill ends and one that it does not end; the same with `wedged_out` None; a refused run whose device list still runs; a `KeyboardInterrupt` in the kill step after a hang that names a camera; a child still in its start at the cancel; an `alive` link that comes only after the kill; an answer with devices at the kill. | The child is killed once, after `cleaning-up`; `wedged_out` holds only the camera of the read (none with no read), also when the kill does not end the child; the run returns within 5 s; no ID in the report. With `wedged_out` None and in the refused run, no kill and no ID. After the interrupt, `wedged_out` holds the named camera. The child in its start dies there and reads no camera; the late `alive` link is held; the answer at the kill holds nothing. |
| T-CERT-371 | 3 OS, no camera [U Q1628; 2.5.1 item 1, 22.6]. A relay address (22.7 item 9). The lifespan of the app with a worker registry; then with no registry. | In the lifespan with a registry, `ask_unchecked` of the manager of the server is `True`; after its end it is `False`. With no registry it stays `False`. |
| T-CERT-372 | 3 OS, fakes [U Q1628; 2.5.1 items 3 to 5, 22.6]. The SkellyCam app with the real camera group manager, its check manager made by `certify_checks.start`, a marked fake of an unchecked model, and a stand-in for the open. An apply; then the apply with `unchecked` `"not-now"` and the model. | The first apply gets 409 `camera-unchecked` with the camera, and nothing opens. The second passes the gate, and the set holds the model. After `stop`, the switch is `False`. |
| T-CERT-373 | 3 OS, no camera [U Q1628; 2.4, 22.2 `jobs`]. The quick job and the full job with a stand-in certify that adds a camera to `wedged_out`, and returns or raises. | `camera_end["wedged_ids"]` holds the camera in each case; after the raise, `stopped_badly` is true. Certify and the `PackageRun` get the same set; two jobs get two sets. |
| T-CERT-374 | 3 OS, no camera [P; 22.6 item 6]. `cameras_checked` with a stand-in manager: IDs of certify; wedged labels; a stop that is not clean with labels, with `None`, and with `[]` with no run, in a start check and in "Check now"; nothing wedged; a `refresh_checked` that raises. | The IDs alone; rule (a) for the labels; the selected models added after a bad stop, each camera for `None` and for `[]` [U Q1642], none for `[]` of "Check now"; no hold for nothing. The hold comes before `refresh_checked`, also when it raises. |
| T-CERT-375 | 3 OS, fakes [P; 22.6 item 6]. `refresh()` of the check manager with the real camera group manager and an ended stand-in job: a clean end with a wedged ID; a crash with the label of model M; a crash with no selection; a crash with `[]` of "Run quick checks"; a crash with `[]` of "Check now". | `hung_camera_ids` holds the ID; each camera of M; each camera; each camera [U Q1642]; none. `run` is still set while the hook runs, and `None` after `refresh()`. |
| T-CERT-376 | UI unit, Node [P; 22.4 item 6]. `uncheckedRefusal` and `withNotNow` of `skellycam-ui/src/store/slices/cameras/unchecked-gate.ts`. | The models of a 409 `camera-unchecked`; `null` for another 409, a 422, no body and no model. The "Not now" fields only with models. |
| T-CERT-377 | UI unit, Node [P; 22.6 item 5, camera-requests.md 1.8]. `pendingAfterReject` with the code `camera-unchecked`, and `errorDetail` of the refusal. | Each sent camera but the refused ones goes again, and a refused tick does not; another 409 goes again as before. The error line is the `message`. |
| T-CERT-378 | UI unit, Node [P; 22.4 item 6]. `promptAfterEvent`, `promptClosed`, `turnOnRequest`, `uncheckedEventDetail`; the source of `AppContent.tsx`. | A new key for each refusal; the close keeps the key with no model; the turn-on is a Connect with the "Not now" models; an obsolete request gives no pop-up. The prompt is inside the provider of the copy and outside the `inert` part. |
| T-CERT-379 | UI unit, Node, source asserts [P; 22.4 item 6]. The source of `cameras-thunks.ts`, `cameras-slice.ts` and `UncheckedCameraPrompt.tsx`. | Both `applyConfigs` calls send the "Not now" models with `withNotNow`; a refusal of the gate has the code `camera-unchecked` and its models (`serializeRefusal`), and a current request announces it; the slice passes the models to `pendingAfterReject`; the prompt listens for the event, mounts with the key and turns on with `turnOnRequest`. |
| T-CERT-390 | 3 OS, no camera [2.4, 9.3]. `run()` with a stand-in detection child that hangs in a mode read, a cancel, and a progress callable that raises `KeyboardInterrupt` at the message "cleaning-up". | The interrupt goes to the caller. The kill step still runs: it kills the detection child, and `wedged_out` holds the camera of the hung read. |
| T-CERT-391 | 3 OS, no camera [9.6, C 2.3]. `run()` whose `_Context` raises before the run plans its checks. | The error goes to the caller. The messages are "starting", "running" and "cleaning-up". The last one has the one check `detect` with no result, `done` 0 and `total` null. No message "done" comes. |
| T-CERT-392 | 3 OS, no camera [9.3, C 2.4]. `session_host._drive` with a stand-in session and a passed deadline, with `timed-out`, with `over-budget`, and with `over-budget` and a cancel or an abandon set. `_ChildSession.stop("grace")` over the fake process table of T-CERT-219, with one camera process that ends in the grace wait. | `timed-out` stops the session with `grace`, `over-budget` with `kill`; with a cancel or an abandon the stop is `cancelled` or `abandoned` (no hold after the deadline) and the mode `grace`. The grace stop kills the main process first, then waits up to `GRACE_S` for the camera processes, then kills only the camera process that did not end. |
| T-CERT-393 | 3 OS, no camera [C 2.4, 9.3]. A child process of the test with a child of its own. `processes.kill_tree` of the child. On Windows the child is the venv launcher and the interpreter is its child. | Each process of the tree ends: the grandchild and each process from it up to the child. The test kills no process that it did not start. |
| T-CERT-394 | 3 OS, no camera [9.3 the close of the group; X8XE 13]. `session_host._drive` with the scripted session of T-CERT-288: the fact `closing`, then the end of the quick budget (`over-budget`) after `closing`, a close limit of 1.5 s, and the end of the session 4 s later. | No kill before `closing` + the close limit; at the limit one stop with `kill`, before the end of the session; the stop is `over-budget`. |
| T-CERT-395 | 3 OS, no camera [9.3, 5.4.1 the caller item 6]. `session_host._drive` with the scripted session of T-CERT-288 and a cancel that the caller holds: (a) in a window (after the answer `True` to `begin("c:auto-off:af")`); (b) after `closing`. Then the session ends with the error class name `RuntimeError`. | The stop is `crashed` and the error is `RuntimeError`, not the held `cancelled`; the caller sent no stop to the session. |
| T-CERT-396 | 3 OS, no camera [5.4.1 the caller items 5 and 8; C 2.5]. `session_host._drive` with the scripted session of T-CERT-288: the answer `True` to `begin("c:auto-off:af")`, then the fact `("focus", ("c", "written"))` in the window, and the end of the session 3 s later. | The stop is `bad-output` with one stop `grace`, and `_drive` returns before the end of the session; `c` stays in `windows` (the notice `camera-focus-off`); `running` holds `c` (phase G does not open it). |
| T-CERT-397 | 3 OS, no camera [5.4.1 the notice, the end table; C8GP 13, 24]. `focus_camera` on a `Session` with a fake manager and a scripted scan (`test_certify_focus_step.py`): (a) a normal step, then `focus_close` with a close dict that shows auto focus on; (b) the apply of the write does not end in `FOCUS_APPLY_LIMIT_S` (patched to 0.05 s); (c) the apply of step 5 does not end. In (b) and (c), then `focus_close` with a close dict that shows no restore. | (a) one `("focus", ("c", "on"))`, the label leaves the window, and the close sends no second `"on"`. (b) `auto-off:af` and (c) `control:autofocus` `fail` `timed-out`; the label stays in the window; no `"on"`; the close sends `("release", ("c", "camera-not-restored"))`. |
| T-CERT-398 | 3 OS, no camera [5.4.1 step 5, safety property (b); 6NQA 7, 9]. As T-CERT-397: (a) measure B raises; (b) measure B raises and the scan before step 5 finds that the camera left; (c) the camera leaves after measure B with no error; (d) the kill flag of the manager is set. | (a) step 5 asks `"auto"` and sends `"on"`, then the error leaves `focus_camera`. (b) no step 5, and the error leaves it. (c) no step 5 and no `"on"`. (d) no step 5, no `"on"`, the label stays in the window, and the stop rule is set. |
| T-CERT-399 | 3 OS, no camera [5.4.1 the stop rule; U Q1471]. As T-CERT-397, with a second camera: the first camera leaves the run in step 1, in the wait of step 2, in step 4 or in step 6. Then the step of the second camera. | The second camera gets no focus request, and its two checks are `not-run` `focus-step-stopped`. |
| T-CERT-400 | 3 OS, no camera [5.4.1 the session, item 2]. As T-CERT-397; the caller refuses `begin("c:auto-off:af")`. | `Stopped` leaves `focus_camera`; no focus request; the label is not in the window. |
| T-CERT-401 | 3 OS, no camera [5.4.1, the scan after each step]. As T-CERT-397, a normal step of `c` with a second live camera `d`; a log of each scan. | Eight scans of `c` with its running check (after measure A, the wait of step 2, the write, step 3, measure B, step 5, the frames of step 6 and measure C), and each one is followed by a scan of `d` with no running check. |
| T-CERT-402 | 3 OS, no camera [5.4.1 the notice; 8.3]. As T-CERT-397: the apply of the write does not end; then `close_step` with the camera in `touched` and a close dict with `fail_code` `hung` and no restore. | The only release fact of the camera is `camera-wedged`: the close marks the camera wedged before the notice rule, which then sends nothing for it. |
| T-CERT-403 | 3 OS, no camera [10.8, 9.3 [U CR34]]. `opencv_rate.measure` with one fake and a halt: (a) in the sweep; (b) after the row of the sweep (review M1). | (a) No row after the halt; the restore of the probe, then one close with auto exposure on, then `end`; no cleanup code. (b) No stage `chosen` and no stage `controls`; the only control set after the halt is the restore (auto exposure); then `end`. |
| T-CERT-404 | 3 OS, no camera, the case of a probe that ends `alone` [10.8, 9.3]. `opencv_in_child` with a stand-in `measure` and a real halt pipe; `_opencv_camera` with a scripted probe and a cancel, with `GRACE_S` patched to 0.5 s: the probe sends `end` after the halt, or nothing. | The halt of the child is false at the start, true after the caller sends on the pipe, and true after the caller closes its end. One `halt()`; a probe that ends: outcome `halted`, no `stop()`, in less than 0.5 s; a silent probe: one `stop()` at `GRACE_S`, outcome `cancelled`; the rows of the camera are `not-run` `cancelled`. |
| T-CERT-405 | 3 OS, a spawn child, no camera [9.3.1 rule 9.3]. `_ChildProbe.finish(20)` over a child that sleeps 1.5 s, and a wait of the sentinels whose first call gives nothing at once (a Windows Ctrl-C with a handler). | The wait goes on until the child ends: no kill, exit code 0. T-CERT-159 tests the kill of a probe at its time limit. |
| T-CERT-406 | 3 OS, no camera, (c) and (d) `alone` [9.3 [U CR29], 5.4.1 item 5]. `session_host._drive` with a scripted session: (a) a cancel or an abandon between two checks, outside a window; (b) a cancel in the progress call of the next `begin`; (c) a cancel with a passed deadline, with `timed-out` and with `over-budget`; (d) a cancel outside a window and no `begin` and no `closing` for longer than `FOCUS_RESTORE_LIMIT_S` (patched to 0.5 s). | (a), (b): no stop of the session; the next `begin` gets `False` and is not in `pending`; `current` stays; `refused` is false; the run stop is the cause at the clean end. (c): no hold; the stop is `cancelled` at once, with `grace`; no `begin` gets `True`. (d): the stop at the limit with `grace`; `refused` is false. |
| T-CERT-407 | 3 OS, fakes, the child seam, `alone` [9.3 [U CR29]]. A full run with one fake, and a cancel 0.3 s after the `begin` of `<label>:settings-stick:readback`, outside a window. | No check starts after the cause; no kill before the end; `closing`, `clean`, `refused` false; the close of the group sets the first "before" exposure back after the cause (the set log of the fake); phase G opens no camera; no cleanup row and no notice; the run returns within the bound of 9.3. |
| T-CERT-408 | 3 OS, fakes, the child seam, `alone` [9.3, 9.3.1 rule 10]. A full run with two fakes, `FOCUS_RESTORE_LIMIT_S` patched to 1 s, and a cancel 0.5 s after the `begin` of the take (at least 3 s with no `begin`). | The hold reaches its limit: the stop is `grace`, 1 s to 2 s after the cause; `cancelled`, not `clean`, `refused` false; the take is in `pending`, so each camera counts as running and phase G opens no camera; `release:<label>` `camera-not-restored` and its notice for each camera; the run returns within the bound of 9.3 with `GRACE_S`. The test makes no assert on a restore or on the end of a camera process inside the grace (review M3). |
| T-CERT-409 | 3 OS, fakes, the child seam [2.5 [U CR33, Q1702], 8.3, 9.3]. A full run with one fake whose open takes 1 s, and a cancel in the middle of the open (`AtOpen`). | The open ends, and `<label>:opens` is `pass`; `cancelled` in `evidence.reasons`; the session closes the camera: one open, no cleanup row and no notice; the record gets no row [U Q1702] (2.5). |
| T-CERT-410 | 3 OS, no camera [U Q1702; 2.5]. `run()` with the stand-in session of T-CERT-368, each unit with `opens` `pass`: a stop `cancelled`; a stop `abandoned`; a stop `over-budget`; an end with no stop; a record with an earlier row, then a cancelled run. | The cancel and the abandon write no record row; the `over-budget` run and the run with no stop write a row for each model, `partial` included; after the cancelled run the record file is the same as before, so the earlier row stays valid. |
| T-CERT-411 | 3 OS, no camera, a spawn child [P H3MQ item 3; 22.2]. `current()` with no `SKELLYCAM_CERTIFY_VALUES`, with an empty value, and with the module of the fake second app (`skellycam/tests/certify/camapp_values.py`); then a spawn child that calls `current()`. | `skellycam`, `skellycam`, then `camapp`; the second call gives the same object; the child gets `camapp`; `INTERFACE_VERSION` is 4. |
| T-CERT-412 | 3 OS, no camera [P H3MQ item 3; 22.2]. `SKELLYCAM_CERTIFY_VALUES` names a module that does not exist, and a module in a package that is not a package. Two calls of `current()`. | Each call raises `ImportError`; no values are kept. |
| T-CERT-413 | 3 OS, no camera [U H30H; 22.2, 22.7 item 1]. `RELAY_URL_FILE` replaced by a temporary file: no file; an address with white space; the variable empty; the variable set; an empty file. | `RELAY_URL_FILE` is `skellycam/certify_relay_url.txt`. No file: `""` and reporting off. The file: its address, and reporting on. The empty variable: off. The set variable wins over the file. The empty file: off. |
| T-CERT-414 | 3 OS, source asserts [U H30H; 22.3 item 8, 22.7 item 2]. `git check-ignore` of `skellycam/certify_relay_url.txt`; the text of `skellycam.spec` and of `build-installers-pyinstaller.yml`. | Git ignores the file. The spec has the hidden import `skellycam.certify_values` and collects the file only when it exists. The installer workflow writes the file from `vars.CERTIFY_RELAY_URL` before the PyInstaller build. |
| T-CERT-415 | 3 OS, no camera [U H30H; 22.7 items 3 to 5]. The SkellyCam app with a stand-in check manager and reporting off: the hand-in list, a send, the full benchmark plan and its start; the start check plan; the state after a status read. | The first four answer 409 `reporting-off`. The start check plan answers 200. `reporting_enabled` of the state is `false`. |
| T-CERT-416 | 3 OS, no camera [U H30H; 22.7 items 3 and 5]. As T-CERT-415 with `SKELLYCAM_CERTIFY_RELAY_URL` `http://127.0.0.1:9`: the hand-in list and the full benchmark plan; the state. | Both answer 200; the plan names `skellycam`. `reporting_enabled` is `true`. |
| T-CERT-417 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_second_app.py`). The test installs CamApp and runs `camapp_job` in the test process. | The job gives `("start", (("camapp", "pass", None),))`. `start-check.json` in the CamApp data folder holds the CamApp platform key, results and versions. The start check is then not needed, also at `full=True`. The CamApp report is in `report_store` and is the only row of `hand_in_reports()`. |
| T-CERT-418 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_second_app.py`). The test changes the CamApp lock condition, `lock_on_new_platform` and `reviewed_rows`. | With no detected camera, the start check is not needed, but the full gate stays. With `lock_on_new_platform=False`, the same is true. A reviewed full row of the platform removes the need. |
| T-CERT-419 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_second_app.py`). The test reads the relay values with CamApp, then sets `CAMAPP_CERTIFY_RELAY_URL`. | With no address, reporting is off. The CamApp variable gives the address without the last `/` and turns reporting on. Only an issue of `example/camapp-reports` is accepted. |
| T-CERT-420 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_second_app.py`). The test makes a `CheckManager` with a kill flag with no lock and asks it to refuse starts before and after the first status read. | The refusals name "CamApp" and the words of the claim kind. A kind that is not in `gated_kinds` is not refused. `shared_state` gives a `CertifyState` with `start_required` and the holds. |
| T-CERT-421 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_second_app.py`). The test reads the type hint `global_kill_flag` of `_backend_beats`, `CheckJob.create`, `CheckJob._run` and `CheckManager`. | `beartype` accepts a `Value("b", False, lock=False)` for each hint. |
| T-CERT-422 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_second_app.py`). The test calls the routes of `quick_check_router` with CamApp, then gives hung cameras and then wedged cameras. | The plan route gives the CamApp checks. The start route answers 202 with the CamApp estimate and starts the CamApp manager with no pair. A hung camera gives 409 with a text that ends "start CamApp again.". A wedged camera gives 409 `camera-wedged`. |
| T-CERT-423 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_second_app.py`). The test runs a camera-only start check of CamApp with a wedged camera, reads the state and calls `_cameras_checked`. | No `start-check.json` is written. The result gives the wedged ids and labels. The state lists the CamApp unchecked models. The CamApp hook `cameras_checked` gets the camera end with the selected labels. |
| T-CERT-424 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test views a file of two reports of the other store, then sends it to a fake relay that answers 200. | The outcome is `covered` with the issue. The relay gets the viewed bytes as `text/markdown`. The store marks both reports `covered`. The outbox is empty, and the certify folder keeps the sent file. |
| T-CERT-425 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test builds the file of two reports in two orders. | Both orders give the same name, bytes and left-out list. |
| T-CERT-426 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The fake relay answers 200 with `duplicate: true`. | The outcome is `covered` with `duplicate` true, and the store marks the report `covered`. |
| T-CERT-427 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). For each of 16 relay errors, the fake relay answers with the status, code, `retry` flag and detail. | The outcome is `kept` when `retry` is true, else `refused` with the issue form. The one outbox entry has 1 failed attempt and the error. No report is marked. |
| T-CERT-428 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The fake relay gives 6 bad answers: a 502, a body that is not JSON, and issue addresses that are not of the CamApp repository or do not match the number. | Each outcome is `kept` with `bad-response` and no issue. No report is marked, and the outbox entry waits for a retry. |
| T-CERT-429 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The fake relay answers after the read timeout. Then the retry goes to a closed local port. | The outcome is `kept` with `network` `ReadTimeout` and offers the issue form. The entry keeps its retry. After the retry it has 2 failed attempts with `network`. No report is marked. |
| T-CERT-430 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The fake relay answers `busy` to the send and to 3 retries. Then the test retries again. | The entry has 4 failed attempts, no retry and the issue form. The fifth retry sends nothing: the relay got 4 requests. |
| T-CERT-431 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). `send_entry` raises after the outbox write. Then the real `send_entry` retries with a 200 answer. | After the raise, nothing is sent or marked, and the outbox holds the entry with 0 failed attempts. The retry sends the viewed bytes, marks the report `covered` and empties the outbox. |
| T-CERT-432 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test sends with a changed note, with a size limit of 100 bytes, and with an empty relay variable. Then it builds the file of an unknown id. | The changed note raises `file-changed`. The large file is `refused` `too-large` with the issue form. The empty variable raises `relay-off`. Nothing goes to the relay, and the outbox is empty. The unknown id raises `unknown-report`. |
| T-CERT-433 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The fake health check says `enabled: false`. Then the POST answers `relay-off`. | Both sends raise `relay-off` (the first with `RELAY_OFF_DETAIL`). No outbox entry and no mark stay. Only the second send reaches the relay. |
| T-CERT-434 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). A send gets `busy`. Then one retry meets a switched-off health check, and one retry gets `relay-off` at the POST. | The relay got 2 POSTs. The entry still has 1 failed attempt with `busy` and waits for a retry. |
| T-CERT-435 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The fake health check says `enabled: false`, and the test calls `/certify/hand_in/send`. | The route answers 409 with `{"code": "relay-off", "detail": RELAY_OFF_DETAIL}`. |
| T-CERT-436 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). Two sends of different files get `busy`. Then the test marks the second file opened. | The outbox holds only the second file. After `mark_opened` the outbox is empty, and both reports are marked `opened`. |
| T-CERT-437 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test removes the relay variable and gives CamApp an empty address and then an address of white space. It calls each of the 5 hand-in routes. | The relay address is empty and reporting is off. Each route answers 409 `reporting-off`. Nothing goes to the relay. |
| T-CERT-438 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test removes the relay variable and gives CamApp a public address with spaces and a last `/`. Then it sends. | `relay_url()` gives the trimmed address. The guard of the test refuses the health check GET. Nothing goes to the relay. |
| T-CERT-439 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test gives CamApp a public address and keeps the variable with the fake address. Then it sets the variable to empty. | The variable gives the address over the CamApp address. An empty variable gives an empty address. |
| T-CERT-440 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test gives an issue address of the CamApp repository and 7 bad values. | The issue address comes back unchanged. Each bad value gives `None`. |
| T-CERT-441 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test calls the file, send, list and opened routes. The note holds a MAC address once, and the fake relay refuses the send with privacy rule 3. | The file route gives the file name, `fits_relay` and the SHA-256 of the content. The MAC address gives 422 privacy rule 4. A changed note gives 409 `file-changed`. The send is `refused` with the issue form. The list drops an untrusted reference and shows the outbox error. `opened` empties the outbox and marks the report. |
| T-CERT-442 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The other store holds a report with `host.hostname`. The test views, sends, retries and opens a file of three reports. | The view leaves the report out with privacy rule 2 and its sentence. The file is the file of the other two reports. The outbox entry and the marks hold only the other two. The file of the refused report alone gives 422. |
| T-CERT-443 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test views and then sends a file that leaves a report out. It reads `read_shared_status` and the hand-in list. | After the view only, the state still lists the report. After the send, the state and the hand-in list do not hold it. The full hand-in list and the store still hold it. |
| T-CERT-444 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test marks a covered report and a kept report "not sent". Then it retries. | Each report is marked `pending`. The outbox folder is empty. The retry sends nothing: the relay got 2 POSTs. |
| T-CERT-445 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test calls `/certify/hand_in/not_sent` with an unknown id and a kept report, and then with the kept report only. | The unknown id gives 422 `unknown-report`, and the outbox entry stays. The second call empties the outbox and marks the report `pending`. |
| T-CERT-446 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test writes a failed CamApp report into `report_store` between two reports of the other store. | The hand-in list holds the three reports in time order, each with its package. The file holds both modules unchanged. Its table row of CamApp has the CamApp `exception_text`. |
| T-CERT-447 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). A file of a CamApp report and a report of the other store gets `busy`, then a 200 at the retry. Then the test marks "not sent", "opened" and an unknown id. | Each mark goes to the store that holds the report: `covered`, then `pending`, then `opened`. An unknown id raises `unknown-report` and changes nothing. |
| T-CERT-448 | 3 OS, no camera, a local HTTP server of the test [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). The test calls `/certify/hand_in` with a CamApp report and two reports of the other store. | The route lists the three reports in time order, each with its package. |
| T-CERT-449 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_relay.py`). With the values of SkellyCam, the test puts an entry in the outbox and runs `retry_outbox` and `start_outbox_retry`. | The relay address is empty in the test session. No POST is made. |
| T-CERT-450 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_crash_record.py`). A `CheckManager` subclass of the test runs a check of one pair in a check child. The test cancels it at the first progress message. | While the check runs, the crash record holds the running step, the pair and the level. After the end, the record is gone. No interrupted report is added, and `on_crash` gets nothing. |
| T-CERT-451 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_crash_record.py`). The check child of one pair sends progress and exits with code 3. | The pair ends `crashed` with `exit-code-3`. The record is gone. A new interrupted report has the running check `fail` `crashed` with the fact `exit_code` 3. `on_crash` gets the crashed check. |
| T-CERT-452 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_crash_record.py`). The test writes a crash record of a pair, then makes a new manager. | The record is gone. The pair ends `fail` `crashed`, and nothing runs. `on_crash` gets the crashed check. The new report has each row with its result and reason, is of the other package, is not valid and has no `test_media`. The report file shows it as an incomplete run with the text of `crashed`. |
| T-CERT-453 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_crash_record.py`). The test writes a crash record of a CamApp start check, then makes a new manager and refreshes it. | The start check ends `camapp` `fail` `crashed`, and the gated starts are released. `on_crash` gets the crashed check. The report has the CamApp media. `start-check.json` records the crash for the platform, and a new version does not ask again. |
| T-CERT-454 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_crash_record.py`). `unlink` fails 2 times, then each time. Then a real open handle holds the file. | After 2 fails the file is gone after sleeps of 0.1 s and 0.2 s. After 5 fails in at most 1 s, the file holds `{"ended": true}`, and `read()` gives `None`. The next manager records no crash. A new record replaces the ended one. With an open handle, `read()` gives `None`. |
| T-CERT-455 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_crash_record.py`). For a message of another package, of `skellycam`, and no message, the test writes a crash record of a start check and makes a new manager. | `start-check.json` records the package of the message (or `null`) as `fail` `crashed`. The start check is not needed, and the gated starts are released. For `skellycam` the report has `detect` `fail` `crashed`. |
| T-CERT-456 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from one module with one pass check. | The file name is `certify-report-20261120T002551Z.md`. The head is the header line, the system list, the GPU table and "Cameras: not checked on this system.". The `schema` of the data block is `report_file.SCHEMA`. |
| T-CERT-457 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from a module that is not valid and has a failed check, with a note that holds markup. | The header says "not valid as evidence: modified-tree". The table "Checks that did not pass" has one row with `did not pass a check`. The note is cleaned and quoted. A module with no failed check gives no such table. |
| T-CERT-458 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a skellycam module with a `partial` camera, a `skipped` camera, `not-run` checks and two failed sections. | The camera table shows `partial` and `skipped (busy)`. Part 8 has a row for the failed check and the `not-run` check of the partial camera, and a row for the crashed section, each with its common text. The `not-run` checks of the skipped camera and of no module have no row. |
| T-CERT-459 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). CamApp gives a text for `session-failed` and an exception text. The test builds a skellycam module and a CamApp module with failed checks. | Part 8 shows `did not pass a check` for a code with no text, the common text of `cancelled`, the text of CamApp for `session-failed` and the exception text for `PermissionError`. `not-built` gives no row. Identical rows are one row. A module with only `not-built` gives no part 8. |
| T-CERT-460 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test writes a `REASON_CODES.md` with good texts, bad texts and a team note, reads it with `code_texts` and builds part 8 with these texts. | `code_texts` gives only the good texts and the team note as `None`. An absent file gives `{}`. `reason-lost` has the text of the app also in the report of another package. In part 8 a bad text shows `did not pass a check`. |
| T-CERT-461 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test reads the table of texts of 5.3 of `report-format.md` in the skellyspecs checkout beside this repository. It skips when the checkout is absent. | `COMMON_TEXTS` is equal to the table, with `None` for each team note. |
| T-CERT-462 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a cancelled module with a `skipped` and a `partial` item, and a file with a valid module and an interrupted module. | The header says "incomplete · not valid as evidence: cancelled". The GPU table shows "skipped (already reviewed)" and `partial`. The module list marks the interrupted module "incomplete" with both reasons. |
| T-CERT-463 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a module with two `benchmark` items. | The benchmark table comes directly after the GPU table, with one decimal for each number. A module with no `benchmark` item has no such table. |
| T-CERT-464 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a module whose host values hold `<private>` and `<path>`. | The Markdown shows `private` and `path` with no `<`. The data block keeps each value unchanged. |
| T-CERT-465 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a module with dotted numbers in the host and GPU names and link markup in a camera name. When node and the skellycertify checkout are present, the validator of the relay reads the file. | The Markdown shows the dots of each dotted number as spaces and breaks the link markup. The data block keeps each value unchanged. The relay gives rule 0. |
| T-CERT-466 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from two modules of two packages with the app block of CamApp and a note with three backticks. | The header names the app and the oldest time and has one line for each module. The system list is there one time. The data fence is longer than each run of backticks. The note is cleaned. A CamApp module with no summary gives the short head. |
| T-CERT-467 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from two modules of one package, the newer first. | The file name and the header have the oldest `created_utc`. |
| T-CERT-468 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test gives GPU, CPU and OS names to the display name functions and builds a file. | Each display name is the short name. The data block keeps the name of the driver. |
| T-CERT-469 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds files from modules with no summary, with one EP item, and with no GPU. | Each GPU that no EP item names has one `not checked` row. A host with no GPU gives no GPU table. |
| T-CERT-470 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from a module whose host has only a CPU and a module with a full host. | The system list takes the CPU of the first module and the OS and RAM of the second. |
| T-CERT-471 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds files with a `recording_disk` of `nvme`, of `usb` and of `null`. | The system list has "Recording disk: NVMe, 1450 MiB/s" and "Recording disk: USB disk". A `null` disk gives no line. |
| T-CERT-472 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a module with `platform`, `codec`, `usb-controller` and `component` items. | The component table has a row for each item. A codec on a GPU adds "on" and the GPU. A USB controller adds its PCI id. |
| T-CERT-473 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file with a note of about 2000 characters on one line. | No line of the Markdown is longer than 2000 characters. |
| T-CERT-474 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from the data block of the sample `valid.md` of the relay. | The built file is the sample byte for byte, with the changes of `_as_built_now`. |
| T-CERT-475 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds modules with `component` items, with and without `benchmark` items. | The component table comes after the benchmark table, or directly after the GPU table. It shows the skipped reasons in words. A module with no `component` item has no such table. |
| T-CERT-476 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from the sample `valid-component.md`, with module reports of format 1.10.0 and 1.4.0. When node and the skellycertify checkout are present, the validator of the relay reads the file. | The built file is the sample with the changes of `_as_built_now`. The `test_media` list is unchanged. The relay gives rule 0, and it refuses a `test_media` name with a folder. |
| T-CERT-477 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds files with a note that is too long and with a note that holds a MAC address, and gives the sample `refused-privacy.md` and other data to `privacy_rule`. | A long note raises `bad-note`. A MAC address raises `privacy-rule` 4 with its sentence. `privacy_rule` gives rule 1, 8 and 2. |
| T-CERT-478 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test gives a fake user name and host name and scrubs a note that holds them and a path. | The note holds `<private>` for each name, `<path>` for the path, and keeps a word that only holds a name. An empty note gives `None`. |
| T-CERT-479 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test cleans each note of the cases of the `cleanNote` test of the UI. | `clean_note` gives the clean text of each case. |
| T-CERT-480 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds files from `valid.md` with a note that holds an email address, a note that is short only after the clean, and a note that is too long. | The file holds the cleaned note. A note that the clean makes short enough is accepted. A note that is too long after the clean raises `bad-note`. |
| T-CERT-481 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from `valid.md` with all the notes of the clean cases. It skips when node or the skellycertify checkout is absent. | The validator of the relay gives rule 0. |
| T-CERT-482 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from two modules of `valid.md` with the app block of CamApp. It skips when node or the skellycertify checkout is absent. | The validator of the relay gives rule 0. A file with a user folder path gives rule 1. |
| T-CERT-483 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from the sample `valid-quick.md`, two quick reports with ids. When node and the skellycertify checkout are present, the validator of the relay reads the file. | The built file is the sample with the changes of `_as_built_now`. The modules are unchanged and the file declares `report_file.SCHEMA`. The relay gives rule 0, and it refuses an id that is not a UUID. |
| T-CERT-484 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from a module with two checks, and writes data with an empty `checks` list. | Each check is one line of the data block, and the data reads back unchanged. Each other part has the layout of `json.dumps(indent=1)`. |
| T-CERT-485 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a file from a module with a `test_media` item named `sample.mp4`, and gives other places of a media name to `privacy_rule`. When node and the skellycertify checkout are present, the validator of the relay reads the file. | The `test_media` name is accepted. A media name in another place gives rule 7. The relay gives rule 0. |
| T-CERT-486 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test builds a module with an `ep`, a `camera` and a `component` item that are `skipped` with `declined`. When node and the skellycertify checkout are present, the validator of the relay reads the file. | Each of the three items shows "skipped (declined)". The relay gives rule 0. |
| T-CERT-487 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test keeps a skellycam quick report with no `id` and the first module of `valid-component.md` with `report_store.keep_report`, and builds the file of the hand-in list with `relay.report_file_for`. When node and the skellycertify checkout are present, the validator of the relay reads the file. | The hand-in list names `freemocap` and `skellycam`, and the skellycam row has a failure. The file holds the skellycam report unchanged, its camera table, its part 8 row and its pipeline item in the component table. The relay gives rule 0. |
| T-CERT-488 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test gives a fake user name and host name, puts each private value of `PRIVATE_PLACES` into a skellycam report and builds the file with the app block of CamApp. When node and the skellycertify checkout are present, the validator of the relay reads each file that passes. | A value of a privacy rule raises `privacy-rule` with its sentence. A value of the second guard raises `private-data` with a sentence that does not hold the value. Each other value goes into the file unchanged, and the relay gives rule 0. |
| T-CERT-489 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test gives short, dotted and generic user names and host names, and gives camera names and package names to `private_value`. | A short name is found only as a whole word, the first label of a dotted host name is found, and a generic name is not found. The sentence names the place and "CamApp does not share it". |
| T-CERT-490 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test gives a fake user name and builds files with a path below a key that holds an email address or the user name. | The sentence names "a key of details.extra" and does not hold the key. |
| T-CERT-491 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_report_file.py`). The test gives a fake user name and builds a shareable file from a good report and two reports that a rule and the second guard refuse. It also builds files with only refused reports, with a bad note and with a bad module. | The file is the file of the good report, and each left-out report has its sentence with no value. With only refused reports, the error holds each sentence. A bad note refuses the whole file. A module that is not a report raises `bad-module`. |
| T-CERT-492 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts the check of one item with a stand-in `certify` that sends 40 progress messages and passes, and refreshes the manager until the check ends. | The run starts as `starting` with the estimate. The run keeps only the newest progress. The last result is `pass`. The run is cleared, and the manager reads the status again at the end. |
| T-CERT-493 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts the check of one item with a stand-in `certify` that fails. | The last result is `fail` with the reason `probe-l3-failed`. |
| T-CERT-494 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts the check of one item with a stand-in `certify` that runs until a cancel, and cancels it after its first progress. | `cancel` gives the run of the item. The check ends in 10 s with `not-run` and `cancelled`. |
| T-CERT-495 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test sets a heartbeat of 0.3 s, starts a check that sends one progress and waits, refreshes for about 0.8 s, then cancels it. | The heartbeat counts up by 2 or more with no new progress. Two quick refreshes add one beat at most. After the end the run and the job are cleared. |
| T-CERT-496 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts a check whose child ends with exit code 3, then starts a second check. | The last result is `crashed` with `exit-code-3`. The second check starts and ends. |
| T-CERT-497 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts a check whose stand-in `certify` raises an error with a path in its text. | The last result is `error` with only `RuntimeError`. |
| T-CERT-498 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts a check that runs until a cancel, then starts a second check. | The second start raises `StartRefused` with `quick-check-running`. |
| T-CERT-499 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts a check that runs until a cancel and calls `shutdown`. | The child process is not alive, no check runs and the run is cleared. |
| T-CERT-500 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts a check, replaces `job.end` with a function that looks at the run and asks for a camera start, and calls `shutdown`. | While `job.end` runs, the run is set and a camera start raises `StartRefused`. After `shutdown` the run is cleared. |
| T-CERT-501 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts a check while a hold of kind `posthoc` is listed. | The start raises `StartRefused` 409 with `pipelines-running` and the hold in `gpu_held_by`. No check runs. |
| T-CERT-502 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test starts a check inside `admit("sync")`, then starts it again after the admit returned. | Inside the admit the start is refused with the claim `sync` `starting` in `gpu_held_by`. After it no claim stays, and the check starts and ends. |
| T-CERT-503 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_quick_check.py`). The test stops a check start in its `holds` read on one thread, and asks for a `sync` claim on a second thread meanwhile. | The check is admitted, the claim is refused with `quick-check-running`, and no claim stays. |
| T-CERT-504 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test keeps a failed report of CamApp with `keep_report`. It moves the report through `covered`, `opened` and `pending` with `mark_reports`. It sends bad marks and a bad id. It keeps a `cancelled` report. | The row of `pending_reports` has the values of the report and the package `camapp`. Each mark gives its state and reference. "Not sent" makes the report `pending` again. Each bad mark raises `ValueError` and changes nothing. `read_report("../start-check")` raises `ValueError`. The store does not keep the `cancelled` report. |
| T-CERT-505 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test writes seven reports in the store of CamApp: older passes, a smaller pass, a handed-in pass, a failure, a full report, a different pass and the newest pass. It marks one report `opened` and runs `_prune_reports`. | The store keeps the handed-in pass, the failure, the full report, the different pass and the newest pass. It deletes the older pass and the smaller pass. |
| T-CERT-506 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test records a finished start check with a failed row of `camapp`. Then it changes the versions, and then the platform. | Before the record the check is needed. After the record it is not needed. The record has format 2, the platform `host.os.key` of the app, the rows and the versions. New versions do not lock. Another platform locks. |
| T-CERT-507 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test records start checks with a failed row of `camapp`, with a passed row of `camapp`, and with a crash only. It changes the versions, adds a reviewed full row, and makes `_has_checks` false. | Each finished check releases the app. The gate of the full benchmark opens only for a passed row of `camapp`, of any version, for a reviewed full row, or when no package has a check. |
| T-CERT-508 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test writes three records of format 2 with bad `results`: a list of bad rows, a dict and `null`. | `stored_record()` gives `("x", False)` for each record and raises no error. |
| T-CERT-509 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test gives the app reviewed rows: a quick row of this platform, a full row of another platform, a full row of this platform, and a full row of a `null` platform with a `null` key. | Only the full row of this platform stops the start check. A `null` platform matches no reviewed row. |
| T-CERT-510 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The platform key is `None`. The test records a finished start check, then changes the key to a known platform. | The record has the platform `null`. After the record the check is not needed. A known platform needs the check again. |
| T-CERT-511 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test writes a record of FreeMoCap from before format 2, with 10 OS values and a `report` or a `crashed` entry. It sets the platform key to the expected key, then to another platform. | `stored_record()` gives the expected key, or `None` for an OS that has no key. The same platform needs no start check. Only a `report` entry opens the gate of the full benchmark. Another platform needs the check. |
| T-CERT-512 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The check manager runs the stand-in job of three packages (`skellycam`, `camapp`, `skellytracker`) to its end in a spawn child. | The rows are a `fail` of `skellycam`, a `pass` of `camapp` and a `fail` of `skellytracker`. The lock opens. One record holds the three rows. The hand-in list holds the report of `skellycam`, unchanged. |
| T-CERT-513 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The part of `camapp` passes or fails. The part of `skellytracker` runs until the test writes `release` in the data folder. | While `skellytracker` runs, no record exists, `start_required` is true, and the manager refuses `cameras`, `realtime` and `posthoc` with `start-check-required`. After the end the record exists and the lock opens. |
| T-CERT-514 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The part of `camapp` passes. The test cancels the run while `skellytracker` runs. | The rows are a `pass` of `camapp` and a `not-run` with `cancelled` of `skellytracker`. No record exists. The lock stays. |
| T-CERT-515 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The part of `camapp` fails with `data-folder`. The run goes to its end. | The row of `camapp` is a `fail` with `data-folder`. The lock opens. The record holds the row. The start check is not needed, but the gate of the full benchmark stays closed. |
| T-CERT-516 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test calls the stand-in job in this process. The part of `camapp` raises `PermissionError`, or it gives no check. | The row of `camapp` is `error` with `PermissionError`, or `not-run` with `no-check`. The record holds the three rows. The start check is not needed, but the gate of the full benchmark stays closed. |
| T-CERT-517 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test sets the cancel, then calls the stand-in job in this process. | `skellycam` passes. `camapp` and `skellytracker` are `not-run` with `cancelled`. No record exists, and the start check is still needed. |
| T-CERT-518 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test cancels the run while it runs. In one case `camapp` waits for the cancel. In the other case `skellycam` waits for the cancel. | The first row is the result of `skellycam`. `camapp` and `skellytracker` are `not-run` with `cancelled`. The lock stays, and no record exists. |
| T-CERT-519 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The part of `skellycam` raises `OSError`. The test calls the stand-in job in this process. | The row of `skellycam` is `error` with `OSError`. `camapp` and `skellytracker` pass. The record holds the `error` row. |
| T-CERT-520 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test gives `camera_presentation` 11 reports of `skellycam`, with failed, partial, busy, reviewed and passed cameras, codes for the team, and a failed check of no camera. | Each report gives the expected outcome (`warning`, `fail` or `pass`) and the expected cameras, or `()` when the row shows its result as before. |
| T-CERT-521 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test reads `CAMERA_INFO_CODES` from `report-markdown.ts` in `skellycam-ui/packages/certify/` or, before the move of the UI half, in `skellycam-ui/src/certify-app/`. | The codes of the UI are equal to `start_check.INFO_CODES`. |
| T-CERT-522 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The part of `skellycam` gives one failed camera and one passed camera. The test calls the stand-in job in this process, then runs it in the check manager. | The row of `skellycam` is `fail` with the outcome `warning` and the failed camera. The manager keeps the outcome and the result `fail`. The lock opens. |
| T-CERT-523 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test keeps a report of `skellycam` with no `id`, a `cancelled` copy of it, and a report of `camapp` with an `id`. | The store has one file for the two first reports. Its name is a safe id, and its content is the report, unchanged. The report of `camapp` is read back by its `id`. |
| T-CERT-524 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test starts the check while a camera group is open. Then it starts the check with no work and claims a `recording` start. | The start with an open group gets `pipelines-running`. The claim gets `quick-check-running`. The message starts with "The start check is running", and the run has no `execution_provider`. |
| T-CERT-525 | 3 OS, no camera, a spawn child [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test claims starts before the first status read. Then it reads the status. Then it starts the check on a new manager before its first read. | Before the first read the manager refuses `cameras`, `realtime` and `posthoc` with "CamApp is still starting; try again in a moment.", and admits `recording`. After the read it admits `cameras`. The check starts before the first read. |
| T-CERT-526 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test uses a manager that needs no check, and a manager whose start check ended. | `start_required` is false. Each manager admits `cameras`, `realtime` and `posthoc`. |
| T-CERT-527 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test gates stand-in camera routes with `camera_starts_admitted`. It sends an apply and a Detect while the start check is required, then after the check ended. | The apply gets 409 with "CamApp must finish its system checks before cameras can start.". The Detect runs. After the end the apply runs. No claim stays. |
| T-CERT-528 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The test sends a Detect through `camera_starts_admitted` during the start check, the full benchmark, the check of one pair, and no check. | The start check and the full benchmark refuse the Detect with `quick-check-running`. The check of one pair and no check let it run. No claim stays. |
| T-CERT-529 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_start_check.py`). The values of CamApp give three plans, the holds, the hung cameras and the wedged cameras. The test reads the plan and sends starts with running work, a hung camera, wedged cameras with and without a name, and a camera that could not be closed. | The plan gives the checks and the `total` of each package. Each start gets its 409 code, camera ids and message, with the name `CamApp`. The routes do not change the values. With no fault the start gets 202, the sum of the estimates, `ui_remote` true and the Blender path. |
| T-CERT-530 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The value `unchecked_cameras` of CamApp gives one model. The check manager reads its status. | `unchecked_cameras` of the state holds the model as an `UncheckedCamera`. `to_plain` gives the model unchanged and no `camera_results`. |
| T-CERT-531 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). CamApp has the default `unchecked_cameras` of `CertifyApp`. | The state has no unchecked model. |
| T-CERT-532 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The test sends `POST /certify/start_check` with no body field, no cameras, one camera, and one camera with `only_cameras`. | The plan and the start get the same `cameras`. The start gets `only_cameras`. A camera-only run takes the estimate of the camera plan. The plan route lists the unchecked camera with its label and name. |
| T-CERT-533 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). A start check record exists. The test runs `run_start_check` with three packages and `only_cameras`. | Only the camera part runs, and the result has only its row. The record does not change. |
| T-CERT-534 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The camera part adds a wedged camera id, then returns, raises, cancels or stops with `timed-out`. The test runs the stand-in job with one camera and `only_cameras`. | The camera part gets the camera. The result gives the wedged id, the wedged label after a return or a stop, and `stopped_badly` after a raise or a stop. No record exists, and no file holds the id. |
| T-CERT-535 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The report of a passed camera has a `release` row of `camera-wedged` and a `release` row of `camera-not-restored`. | `camera_presentation` gives `warning` with the camera, `camera-wedged` and the label of the wedged row only. |
| T-CERT-536 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The check manager reaps an ended camera-only run of a fake job while the start check is needed. | The result goes to `camera_results`. `start_results` stays empty, the lock stays, and `run` clears. |
| T-CERT-537 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The check manager reaps four ended fake jobs: a camera-only run, a full run that stopped badly, a crash and an error. It refreshes two times. | The hook `cameras_checked` runs one time with the wedged ids, the wedged labels, the selected cameras and `stopped_badly`. The job ends one time. |
| T-CERT-538 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The check manager reaps an ended fake job of one pair. | The hook does not run, and `run` clears. |
| T-CERT-539 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The `end()` of a fake job blocks in a reaper thread. Meanwhile the test claims a camera start and refreshes again. | While `end()` blocks, `run` is set, the hook has not run, and the claim gets `quick-check-running`. Then the hook runs one time while `run` is set, and then `run` clears. The job ends one time. |
| T-CERT-540 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The `end()` of a fake job raises, or the hook raises. | A raise of `end()` comes out of `refresh()`. A raise of the hook does not. In each case `run` and `job` clear. |
| T-CERT-541 | 3 OS, no camera [22.1 item 4] (`skellycam/tests/certify/test_certify_app_unchecked.py`). The value `unchecked_cameras` of CamApp is `unchecked_models` of a real `CameraGroupManager` with one stand-in camera, an empty record and no device list. Then the test adds the row of the model and calls `refresh_checked`. | `quick_check.unchecked_cameras()` gives the model with its device, product, camera id, a `cam.` label, a name and `not_now` false. After the row is added, the list is empty. |
| T-CERT-542 | 3 OS, no camera [22.5 item 2, 22.7 item 9; [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md)] (`skellycam/tests/certify/test_certify_app_screens.py`). The values of the app with no relay address. | `start_check_needed()` is `False`. |

**The changes of 3.6 to the tests above [U Q591 to Q599, Q610 to Q618, A].** Where a row above and this list
differ, this list is the rule. T-CERT-91 to T-CERT-132 are new. Q624 also changes T-CERT-61 to T-CERT-64:
`self:scale-3` and `self:scale-12`; no `system:backend` and no `system:virtual-cameras`.

- T-CERT-01: `total` counts no check with no code and counts `session:exit`; full: `risks` empty and the estimate
  from the built checks (Q610).
- T-CERT-03: the schema id `skellycertify.report/1.12.0` (3.8; 1.11.0 and 1.7.0 before); the pipeline item of `group` `component` (3.6.10).
- T-CERT-05 and T-CERT-70: replaced by T-CERT-94 (the name rule of 9.4).
- T-CERT-07: each camera has the eleven quick checks of 3.6.2 (with `live-at-close`, [ADR-0Z6Q](../decisions/entries/0Z6Q-choices-of-the-certify-report-shape-build.md) item 15); the run has five checks; the pipeline item `pass`.
- T-CERT-12 and T-CERT-73: the later checks are one `not-reached` row; a camera that fails at the open keeps
  `opens`, `rate` and `modes:granted:<base>` and has one `not-reached` row [U Q648].
- T-CERT-13: `image-effect` cases run at `full`. A dark case (Q773, 20.7): a pass in the dark stays `pass`; a fail
  in the dark is `not-run` `too-dark`; no frame or no ratio is `not-run` `no-frame`.
- T-CERT-14: `not-reencoded` and `size` cases run at `full`.
- T-CERT-151 (Q902, 3.6.1): case (1) runs at both levels, and in full `source-equals-ring` `pass` shows that the
  watch attached before the judge; case (2) runs at both levels: quick has no `source-equals-ring` row, full has it `not-run`
  `ring-lapped`.
- T-CERT-17: `done` counts a `not-reached` row as its checks (T-CERT-92).
- T-CERT-19: the second C922 gets no row for the camera block, not `same-model`.
- T-CERT-22, T-CERT-45 and T-CERT-58: the checks `exposure:<w>x<h>@60` and the two Auto checks at 60 are removed
  (Q617); `rate:<w>x<h>@60` stays.
- T-CERT-26: no `<model>:units`; `details.cameras` has two items.
- T-CERT-35: the disk benchmark is part of `system:disk` (Q612): 20 s at the real load and 10 s at twice the
  load; `cameras_supported` from the measured JPEG size; no file of 1 GiB.
- T-CERT-44: the items come from the checks whose `module` is the model (3.6.10); full items are `partial` at most
  today (Q610).
- T-CERT-47: no full row is a local pass today (`"sign-off": "not-built"`); with the sign-off checks faked as
  built, the cases of the row apply, and the pipeline row is needed too.
- T-CERT-65 and T-CERT-68: no `<model>:gate:<step>` rows; `<model>:gate` and `pipeline:gate` require the checks of
  3.6.2.
- T-CERT-78: a failure key only with a value; no `failed_calls`; `exit_code` on each `crashed` row.
- T-CERT-79: the times are in `details.steps`, not on the rows.
- T-CERT-80: no `unit_id` and no `has_serial`; at most 32 modes (T-CERT-97).
- T-CERT-81: removed (no unit id, Q595).
- T-CERT-82: no `window_frames`, `interval_p95_ms` on the rate row, `grid_16ms_share` or `grain_ms`.
- T-CERT-84: the CPU keys are in the `open` and `take` items of `details.steps`.
- T-CERT-85: the range and the "before" values are in `details.cameras`; the gain keys on `image-effect` only.
- T-CERT-87: the validator checks the rules of 3.6 (one number one row, `not-reached`, `details.*`, `module` by
  3.6.10).
- T-CERT-89: the bound of 3.6.5: eight cameras at the longest form, at most 98,304 bytes for full and 65,536 for
  quick.
- T-CERT-90: no unit id: the second run compares the labels and the inventory only.

## 18. The other specs: answers and differences [A]

The agent compared this spec with [ux] and [req] and applied the cross-spec review of 2026-11-20 for
each item that names this spec. The three specs are now in one repository state; the second
cross-spec review and its fixes are in [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md). [ux] owns the diagnostics keys
and the failure codes; [req] owns the exposure search and the fall back; this spec owns the check
names and `camera_checks.json`.

### 18.1 Answers to "What certify must still add or change" [ux 4.6.4]

| # | Item of [ux 4.6.4] | Answer in this spec |
|---|---|---|
| 1 | macOS control routes: `exposure_unit` adds `ev`, `native`, `native-data`; `control_path` splits `cmio`; the -7 rule only for a time unit; no seconds sentence | Applied: 10.2 `<label>:controls:exposure-scale`, 10.1, 10.7. |
| 2 | Drop rules and `approaches` per control | Applied: 10.7, 11.2. |
| 3 | The `full` row holds each turn-on check and, for exposure, gain and focus, the route and its result | Applied: 2.5 (`gate`, `controls` with `route` and `result`). |
| 4 | Named turn-on checks | Applied: 11.3, roll-up checks `<model>:gate:<step>`. |
| 5 | `exposure`, `exposure_found_at_fps`, `exposure_search`; wait through `adjusting` and `checking` | Applied: 5.3, with `exposure_search.count`, `search_exposure()` and 25 s (30 s with a gain control) [req 1.3b, 1.3d, 1.5]. |
| 6 | Restore keys | Applied: 8.3, 10.3 read `restore_ok`, `restore_failed`. |
| 7 | Long-interval counters | Applied: 10.2 `<label>:sequence` reads `long_intervals`, `long_intervals_with_seq_gap`. |
| 8 | Warning kind `no_manual_exposure` | Applied: 4.3, 5.3 read the snake_case kind; the reason code stays `no-manual-exposure`. |
| 9 | Product `usb_link` value | Applied: 6.2. |
| 10 | JPEG reference keyed by VID:PID | Applied: 11.2, 10.7 proof 1; no `bcd_device`. |
| 11 | Citation | Applied: section 0 cites sections of the specs of this repository, not commit ids. |

### 18.2 The items of the cross-spec review for this spec

| Item | What the review asked | Done |
|---|---|---|
| C2 | Read `exposure` and `exposure_search` (`state`, `chosen`, `add_light`); `at_range_end` becomes `add_light` | Applied (5.3). |
| C3 | Wait until neither `adjusting` nor `checking`, 25 s (30 s with a gain control); the search count | Applied (5.3) with `exposure_search.count` [req 1.5]. |
| C4 | One file name and key; say whether an upgrade makes a row stale | Applied (2.5, 13, T-CERT-41, T-CERT-47); an upgrade does not, question 2. |
| C8 | The 60 fps fall back | Applied (8.2, 5.3, T-CERT-58). |
| C9 | A camera with no manual exposure gets the value ignored and the warning | Applied (4.3, 5.3). |
| C11 | Product `usb_link` values; the cite of [ux 4.2 item 8] | Applied (6.2). |
| C13 | Stale names | Applied: `dqt_distinct` (4.4), `error_flag_frames` (10.3), `call` (T-CERT-37), `native_code`/`native_domain` (15), `ep0-refused` emitted by A5 to A8 (15), the errnos of A-15 (10.2), `AUTO` (2.2), the default `AUTO` (4.2). |
| C14 | JPEG reference key | Applied as [ux] decided: VID:PID only. |
| 2a | The macOS route ruling | Applied (4.3 direction rule, 10.2, 10.7, 11.2). |
| 2b | One test, one row; the gate in named checks | Applied (3.3, 3.4, 4 to 8, 10.2, 10.7, 11.3, 11.5). |
| 6 | Missing tests; probe child limits; flaky tests | Applied (9.3 limits; T-CERT-59 to 65; T-CERT-24 and T-CERT-25 on a virtual clock or with the marker `certify_timing`). |
| 7 | Search start with no HTTP; the hash set that re-arms; the probe child limit; the stale row; the local row content; `rate_fallback` | Applied (5.3, 4.4, 9.3, 2.5, 8.2). |

The second cross-spec review of 2026-11-20 found more differences. The fixes are applied in this
spec, [ux] and [req] ([ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md)); the rulings of the user that they need are in [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md).

## 19. Choices of the first certify code [U]

The first code step (Windows first) and the fixes of its two independent reviews made these choices
where this spec was silent or unclear. The user accepted them on 2026-11-21
([ADR-VG5F](../decisions/entries/VG5F-choices-of-the-first-certify-code.md),
[ADR-X8XE](../decisions/entries/X8XE-choices-of-the-certify-review-fixes-and-format-1-6-0.md)). The
sections above state some of them. This section states each one.

### 19.1 The first code [U]

1. Not built: `group:open` with the retry alone (4.2), `self:hang-100ms:*`, the camera block of
   `full`, and the group, system and self checks of `full`. Each such check is `not-run` with
   `not-built`. The `full` list has no check of a mode above `<base>`.
2. The plan reads no modes, so its check names use `<base>` `1280x720@30`. `total` is the count of the
   planned checks. A quick plan with no camera model to check has `total` 0.
3. A run with no option `cameras` checks each camera that is not reviewed, also a camera of a model
   that is in the record (2.4, [C 2.7]). The user kept this rule (9.1).
4. `<label>:time-gaps` is in each list that has `<label>:sequence`. With a sequence number, it is
   `not-run` with `has-sequence`, a new reason code.
5. A `clock`, `sequence` or `time-gaps` check whose diagnostics key is null or `unknown` is `not-run`
   with `not-built`. The Media Foundation source gives `clock` `unknown` and no `long_intervals`, so
   the gate cannot pass on Windows yet.
6. `<label>:clock:near-arrival` passes when the absolute p95 of sample minus arrival is 200 ms or
   less.
7. A failure of the product rate check at the open gives `opens` `pass` and `rate` `fail` with the
   product code. A camera that fails its rate check gives no ring frame, so `too-dark` for `rate` reads the
   D-3 key `rate_luma_mean` (3.5.15 P5). P5 is not built, so today `rate` stays `fail` [U Q773, Q821].
8. In the summary item, `sequence` `not-run` with `no-sequence` counts as passed when `time-gaps`
   passed, and the reverse.
9. A camera that is not `ready` before the take leaves the group, because a record start needs each
   camera `ready`.
10. The session child clears its parent mark (`multiprocessing.process._parent_process`), because the
    pubsub of the product refuses a camera group in a process with a parent. It keeps its parent
    handle before it clears the mark (19.2 item 5). It sets up logging as a camera process does.
    Decided, not built [U, question 5 of ADR-X8XE]: `managed_worker` sets an explicit role flag in
    each camera process, and the `parent_process()` guards read it. Certify then drops this
    workaround
    ([ADR-TFD7](../decisions/entries/TFD7-search-limit-stop-rate-median-role-flag-and-restore-after-a-failed-loop.md)
    item 3).
11. A ring watch keeps the SHA-256 of each ring frame by source frame number. A frame that the
    capture check flagged counts as damaged in `native-jpeg:valid`. `ring-equals-mkv` compares each
    MKV block that is not `missing` with the ring hash and with the hash set of the record start.
    With no compared frame, it is `not-run` with `ring-lapped`.
12. `gaps-explained`: 19.2 item 11.
13. A refused run (`cameras-busy`) has no summary item, so its checks have no `module`.
14. Phase G after a stop, a time-out or a crash: 8.3 and 19.2. The plain open closes with
    `restore=False`.
15. After a time-out or a crash: 9.3 and 19.2. `full` has one session limit of 240 s in this step.
16. The report has no `id`, and `commit` and `tree_modified` are null, so it is not yet valid as
    evidence. The schema is in 19.2 item 12. The exit check of the session child is `session:exit`,
    with no `module`.
17. The record holds `controls.exposure` for the route of the settings checks only.
18. `details.system_evidence` comes from the `systems` rows of the evidence file.

The report shape of 3.6 (decided 2026-11-23, not built) changes these items: item 1 (a check with no code leaves
`checks` and stands in `details.not_built`); item 4 (only the check of the pair that judges is written, so
`has-sequence` is not given); item 6 (`near-arrival` judges p5, 3.6.6 item 5); item 13 (a refused run still has no
summary item); item 16 (the commit, the tree state and the schema 1.7.0 are written; `session:exit` has
`module` = the pipeline name, 3.6.10).

### 19.2 The review fixes and format 1.6.0 [U]

1. The record row of a model comes from the summary item of that model, never from its name
   (T-CERT-72).
2. A wedge code (`hung`, `process-ended`, `device-removed`) after any step makes the running check
   `fail` (`hung`, `crashed` or `device-removed`), each later check of that camera `not-run` with
   `prior-failure`, and the camera `camera-wedged`. `<model>:gate:no-hang` counts only `fail` rows.
3. The session sends the "before" values as soon as the diagnostics hold them. Phase G never opens a
   wedged camera or a camera with no `opens` result; the second one is `camera-not-restored`. A camera
   with no known "before" values gets no open (8.3).
4. A camera whose loop failed after its controls were set is `camera-not-restored`, because the
   product does not restore it (`camera_loop.py`, `close(restore=not self.failed ...)`). In quick,
   question 4 of ADR-X8XE replaces this rule when it is built (8.3).
5. The session child keeps its parent handle before it clears the mark. A thread waits on the
   caller. At the death of the caller, it sets the kill flag, closes the group within 15 s and ends.
   The wait for an answer has a limit of 1 s in a loop. The caller stops the child in a `finally`,
   also after a `BaseException` from the progress callable (9.3).
6. A time-out ends the main process of the child, waits up to `GRACE_S`, then kills the rest. The end of the
   budget kills the tree. Since [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md) a cancel and an abandon wait for the next check, and the session closes its
   cameras (9.3). After a crash, the caller waits up to `GRACE_S` for the
   camera processes that it saw (9.3). Each stop also finds the camera processes that the caller did not see,
   and treats them in the same way (9.3) [U Q1218].
7. At a stop, the events already in the queue keep their results.
8. After a time-out or a `bad-output`, a running check is `fail` only when the checks that ran belong
   to one camera or to the group and are not the open; else each is `not-run` with the cause, and
   none is blamed. After a crash each running check is `not-run` `crashed` with `exit_code`: a crash
   blames no check (item 13). A refused apply gives `opens` `not-run` with the class name. A crash, a
   time-out, a `bad-output` or an abandon writes no record row.
9. `certify.lock` beside the record holds one run at a time. A second run is refused with
   `cameras-busy` and makes no work folder. A failed record write gives the cleanup row
   `write-record` (9.5).
10. The budget of quick starts at the call and holds the detection. The bound is in 9.3.
11. `gaps-explained` passes when the gaps are not more than the replaced frames of a window from
    before the record start to after the stop (4.5). Only the mode check of `<base>` counts for the
    summary item and for `gate:mode`.
12. Format 1.6.0: the schema id `skellycertify.report/1.6.0`; `abandon` stops as a cancel
    (`cancelled`) and writes no record row; no `test_media` and no `gpus`; `session:exit` has no
    `module`. The local contract clone is at 1.7.0, which changes only the `name` of a `test_media`
    item; skellycam writes 1.6.0, as the user decided (section 0).
13. Second review: the live change skips a wedged or not-ready camera. After the session starts its
    close, the caller kills nothing before 5 s + 8 s for each camera (9.3). A clean close means no
    reopen in phase G (8.3). A crash never blames a camera. A late abandon stops the record write.
    Camera logs go to `logs` of the work folder (9.5).
14. A camera with a step running at a stop is not opened again and gets `camera-not-restored`,
    because the product needs 5 s to declare a hang (8.3). Cost: no restore after a cancel during the
    take. The coordinator chose it, and the user accepted it (question 6 of ADR-X8XE). Since [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md) a cancel
    is held, so this cost applies only at the limit of the hold (9.3), and an OpenCV probe that ended by
    itself after its halt takes the path of a probe that ended (10.8) [U CR34].
15. An event from the session child that is not a valid result (`bad-output`: not a pair of a known kind and a
    value of its form, or an event that does not unpickle) is handled by the time-out rule of item 8 [U Q820,
    [ADR-CR85](../decisions/entries/CR85-decisions-of-the-user-on-the-certify-test-lane.md)].

The user answered "yes" to the six questions of ADR-X8XE on 2026-11-21: (1) keep 2.4 (9.1); (2) the
difference of one between `total` and the reported checks with no camera to check (9.1); (3) one
progress message for the computed checks (9.6, decided, not built); (4) the restore of a camera whose
loop failed, in phase G of quick (8.3, decided, not built); (5) the role flag (19.1 item 10, decided,
not built); (6) item 14. Not built: the check for a camera group that another process holds (9.7).

## 20. Exclusive access, the public calls for freemocap, and the light data

Status: accepted by the user on 2026-11-25 (Q813, [ADR-5PAR](../decisions/entries/5PAR-decisions-of-the-user-on-the-control-read-the-holder-and-the-exclusive-access-drafts.md)). The rules come from the decisions
of the user of 2026-11-25: exclusive access
([ADR-AA4X](../decisions/entries/AA4X-decisions-of-the-user-on-exclusive-access-of-a-camera.md)), the certify
fixes ([ADR-13BB](../decisions/entries/13BB-decisions-of-the-user-on-the-dark-rule-the-light-data-and-the-phase-7-items.md))
and the overlaps with freemocap
([ADR-CQ2X](../decisions/entries/CQ2X-decisions-of-the-user-on-the-overlaps-with-freemocap.md)). The details that
the user did not decide are choices of the agent
([ADR-FR2J](../decisions/entries/FR2J-choices-of-the-exclusive-access-and-overlap-specs.md)). Marks:
**[Qn]** is decision Qn of those entries; **[X n]** is item n of ADR-FR2J. The failing tests come before the code
(Q799). The Windows checks can be built; the Linux and macOS checks land with phase 7 (Q777). The tests are
T-CERT-135 to T-CERT-149 (section 17).

The product rule is [cap 21] and [ux 4.13]: skellycam needs exclusive control of each camera (Q771). Certify
follows it: "if we don't get exclusive use, it's an in-use result and we don't run the test" (the user, Q769).

### 20.1 Before a run, and a camera in use at the run start [Q768, Q788]

- The app shows one line before a run (Q768): "Close other camera apps (for example LogiTune, Razer Synapse, Teams,
  browser tabs)". `certify_plan` gives it in `details.before_run`, a list of texts [X 17]. The contract has no field
  for it.
- At the run start, before phase A opens a camera, the session child asks the product rule of [cap 21.4] (on
  Linux and macOS [ux 4.13]) for each camera: a camera with a streaming other process, or a refused open, is
  `<label>:opens` `not-run` `camera-in-use`, and each later check of that camera is `not-run` `camera-in-use`
  (Q788). Its summary item is `skipped` with `busy` when each unit of its model is held (9.7).
- An attached other process (Q782) is not "in use". `<label>:opens` gets the number `others_attached` (a count)
  [X 18]. The report never holds the name of a program, except the booleans of the fixed allow-list of
  `system:camera-apps` (6.2) [X 18].

### 20.2 `<label>:in-use` under the rule [Q769, Q788]

The check of 8.2 stays: a second session child holds the camera through the product source, then the first
session child applies the camera. The result changes (Q788):

- `pass` only when the product refuses the apply with the code `camera-in-use`.
- `fail` with `not-refused` when the outcome is `shared`: the product did not stop the sharing.
- `fail` with `hung` or `wrong-reason`, as before.

### 20.3 The other holders, and a loss during a take [Q785, Q788]

| Check | How | Numbers | Result |
|---|---|---|---|
| `<label>:in-use:other-program` (phase F) | A holder child that does not use the product source holds the camera (Q785): an OpenCV holder child (`CAP_DSHOW` on Windows, `CAP_V4L2` on Linux, `CAP_AVFOUNDATION` on macOS; Q812 below). Then the first session child applies the camera. | `outcome` (`refused`, `shared`, `hung`), `fail_code`, `holder_seen` (Windows: the activity monitor showed the holder; else `null`), `first_report_ms` (Windows: the time to the first report of the monitor, [cap 21.4]) | `pass` when the product refuses with `camera-in-use`; `fail` with `not-refused`, `hung` or `wrong-reason`; `not-run` with `holder-failed` when the holder child gets no frame |
| `<label>:in-use-mid-take` (phase F) | A take of 10 s in the first session child. At 3 s a holder child joins [X 20]. Windows: a Media Foundation source with the share-mode attribute of [S1] (build 26100 or later) streams, and at 5 s it sets exposure through `IAMCameraControl`; it leaves at 7 s. macOS: a second capture session starts on the camera, and it leaves at 7 s. Linux: the holder opens the node and at 5 s calls `VIDIOC_S_CTRL` for exposure. | `warned_s` (the seconds from the join to the warning), `marked` (the manifest has the mark of [cap 21.7]), `control_marked`, `control_blocked` (Linux: the holder got `EBUSY`), `frames_lost` | `pass` when the product warns within 2 s and marks the interval [X 20]; on Windows 11 22621 or later also the control mark [X 34]; on Linux, where no second stream can start, when the holder got `EBUSY` at `VIDIOC_S_CTRL` or the change is marked [X 35]; `fail` with `not-marked` or `not-warned`; `not-run` with `no-shared-mode` on Windows before build 26100 |

These two checks verify the facts that the research did not verify: that the activity monitor sees a reader that
joins later, that a shared reader can change exposure, that a DirectShow client goes through Frame Server, and the
RECORD priority on a real Linux kernel ([cap 21.9]). They run after `<label>:in-use` and before the 60 fps checks
[X 36].

**QX-2, decided by the user on 2026-11-25 (Q812, answer (a)): the holder of `<label>:in-use:other-program`.** The
holder child opens the camera with OpenCV; certify never judges OpenCV. The question was: the user ruled "no OpenCV
checks" (10.1; ADR-KG00 item 8: "Certify tests native capture only. OpenCV needs no test"). The holder must be a
program that is not the product source. The options:

- **(a)** The holder child opens the camera with OpenCV (`CAP_DSHOW` on Windows, `CAP_V4L2` on Linux,
  `CAP_AVFOUNDATION` on macOS). OpenCV is a dependency already. The check judges only the product, never OpenCV,
  and on Windows the DirectShow path also shows whether the activity monitor sees a DirectShow client [cap 21.9].
- **(b)** The holder child uses a small stand-alone open of the OS (Windows: a Media Foundation source of its own
  with no product code; Linux: `open` and `REQBUFS` through the `ctypes` layer of certify; macOS: a plain
  `AVCaptureSession`). No OpenCV, but more certify code, and on Windows it does not test the DirectShow path.
- **(c)** No such check: only the skellycam holder of `<label>:in-use`.

The recommendation is (a): the rule is about what certify judges, and here OpenCV is only the other program, not a
thing under test. The user chose (a) (Q812). The check is specified; it is `not-built` only until its code exists, as
each check of this section.

### 20.4 macOS: hog mode [Q787]

| Check | How | Numbers | Result |
|---|---|---|---|
| `probe:<model>:hog-mode` (camera probe, phase F) | In a probe child (10.4): set `kCMIODevicePropertyHogMode` of the device to the own process id, read it back, then start a second capture session in another probe child; at the end set it back to -1 [X 21]. | `hog_set` (the read-back is the own process id), `second_refused`, `hog_released` | `pass` when `hog_set`, `second_refused` and `hog_released` are true; `fail` with `hog-not-settable` or `hog-not-exclusive`; a camera with `hog_released` false gets the state `replug` (8.3) |

If the probe passes on the models of the shipped file (11.2), phase 7 sets hog mode at the open [ux 4.13.2 item 5].

### 20.5 Own processes, `cameras-busy` and the counter of freemocap on overlap 4 [Q796]

freemocap runs the certify of each package in its own spawn child. Thus "an open group in the calling process"
never sees the groups of the app, which are in the server process (the counter of freemocap). The rule (Q796):

- **Each camera.** A camera that any other process holds, also another skellycam group such as the one of
  freemocap, is `not-run` `camera-in-use` (20.1). The failed open finds it, or on Windows the activity monitor that
  shows another streaming process. The certify session child is another group, so the groups of the server of
  freemocap are other processes for it.
- **The whole run.** `cameras-busy` stays only for an open camera group in the calling process (9.7).
- **freemocap.** It still closes its own groups before a run. Its gate on camera starts during a check is built.

This replaces the "not built" item of 9.7 (the check for a group that another process holds) and question 10 of
section 14.

### 20.6 Public calls for freemocap [Q790, Q792]

1. **`is_model_checked(device, *, os_key=None) -> bool`** [X 22] (Q790). `device` is `vvvv:pppp`. True when the
   record of checked models (2.5) holds a row of this model for this system (platform, backend, ABI; 2.5), or when the
   known-systems file has a reviewed pass for it (2.5 "reviewed"). It reads the two files only. It opens no camera,
   activates no device, starts no child and loads no capture library. A damaged file counts as no row. It never
   raises for a file.
2. **The complete state in each progress message** (Q790). Each `progress` message holds in `checks` each check of
   the run that has ended, with its full row (`result`, `reason`, `module`, `numbers`), not only the last one, and
   `details` as far as the run has it [X 23]. Its `step` names the check that runs now (9.6). freemocap's crash
   record then rebuilds the module report of skellycam from the last message with no new code (9.8): the check of
   `step` is `fail` `crashed`, and each planned check with no row is `not-run` `interrupted`.
3. **A camera group with no camera** (Q792). freemocap's check `realtime-session` builds a group with no device.
   Today it subclasses `CameraGroup` and sets its internals. skellycam gives a public constructor
   `CameraGroup.create_without_cameras(camera_configs, *, rings=None)` [X 24]: a group with no `CameraManager`, no
   camera process and no device. The busy check of 9.7 ignores such a group: a group counts as open only when it
   has a `CameraManager`. [NV] which attributes freemocap's check reads; freemocap names them before the code
   (open work). The close path of `CameraGroup` belongs to another lane today; the code waits for it.
4. **The reason texts** (built). A host reads the text for the person of each reason code from the file
   `REASON_CODES.md` of the package folder, with no import of skellycam (3.8 item 3) [P].
5. **`platform_key() -> str | None`** (built,
   [ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)). The platform key of
   2.5 (`host.os.key`, report-format 3.10) of this system, or `None`. The record of checked models and `host.os.key`
   of the report use it, so freemocap can key its start check with the same value. On Linux it reads
   `/etc/os-release`, or `/usr/lib/os-release` when that file is missing (`platform.freedesktop_os_release()`). It
   reads no other file, and it opens no camera. It never raises: a part that cannot be read gives `None`.

### 20.7 The light data for `DARK_LUMA` [Q773, Q774]

- Each report records `luma_mean` for each camera on its `<label>:rate` row, also when the rate check fails and
  when the row is `not-run` `too-dark` (Q774): from the ring frames, else from the rate window key `rate_luma_mean`.
  It is `null` only when the camera gave no frame.
- Each plan of each level has the question `lit-as-usual` (9.1). The app puts the answer in `answers` [C 3]. The
  report with its answer is the data of the calibration.
- `DARK_LUMA` stays 24 until a later decision sets it from the pooled reports (Q774). Each report marks it as not
  calibrated: `details.limits_uncalibrated` lists `dark_luma` [X 25], beside its value in `details.limits`.
- The rule of 4.6 (Q773): a check that passes stays `pass`, also in the dark; `too-dark` replaces only a `fail`; a
  check with no frame or no ratio to judge is `not-run` with `no-frame` [X 26].

### 20.8 Host facts, the privacy rule and the macOS permission [Q791, Q793, Q794]

- **No third copy of host facts** (Q793). freemocap writes the host block, and skellytracker owns the hardware
  facts. The report of skellycam keeps only camera, USB and backend facts. A field that those two already have is
  dropped. The first such field is the kernel release on Linux: freemocap's host block has `os.release`
  [NV: that it is `platform.release()`]. Thus `system:kernel` drops `kernel_major` and `kernel_minor` and keeps the
  driver facts (`nodrop_param`, `clock_param`, the expected quirks) [X 27]. skellycam still uses the release inside
  the run, for the quirks and for the key of `camera_checks.json`.
- **The privacy rule** (Q794). The list of forbidden content of a merged report (paths, media file names, keys such
  as `serial`, `hostname` or `user`) moves from freemocap's `report_file.py` into the certify contract
  (`report-format.md` of skellycertify). The owner of the contract decides the wording. The tests of skellycam then
  check the camera rows against the list of the contract (T-CERT-146), not against a copy.
- **The macOS camera permission** (Q791). When certify runs inside freemocap, freemocap asks for the permission,
  and the certify of skellycam never asks again. The stand-alone skellycam app asks for itself, as decided on
  2026-11-20. Certify itself never shows the dialog (10.3, `system:camera-access`).

### 20.9 The control read during a take [Q811, Q843, Q844]

The user decided (Q811) that the read of [cap 11.4], one time each second, stays during a take and finds a change of
exposure, gain or focus by another program on a build with no control monitor [cap 21.6]. The reason: the four Kiyo
Pro wedges all began at a stream start or stop, "never mid-stream and never during control polling alone"
[M `research/usb_cameras/docs/kiyo_pro_wedge_research.md` §1]. Q811 supersedes the words "no poll during a take" of
Q784 for this read. Certify checks for each camera model that the read does no harm. The details of the check are
choices of the agent, marked **[R n]**: item n of [ADR-J1HD](../decisions/entries/J1HD-choices-of-the-control-read-check.md). The user accepted
them on 2026-11-26: item 4 by Q843, the other items by Q844 ([ADR-88HQ](../decisions/entries/88HQ-decisions-of-the-user-on-q842-to-q856.md)).


| Check | How | Numbers | Result |
|---|---|---|---|
| `<label>:control-read:gaps` (full, phase D, the first unit of each model) | The camera streams alone at `<base>` in `MANUAL` at -7 for 30 s with the product read of 11.4 on, then 30 s with it off (the setting `SKELLYCAM_CONTROL_READ=0` of the session child [R 1]). Certify takes the time of each read from the diagnostics of the control thread (start and end of each `set_controls({})`) and the arrival time of each frame. A read "overlaps" a frame interval when the interval holds a part of the read, or ends less than one frame period after the read ends. | `reads`, `read_ms_p50`, `read_ms_max`, `gap_at_read_max_ms` (the largest interval that overlaps a read), `gap_no_read_max_ms` (the largest interval of the 30 s with the read off), `reads_over_limit` (the reads with an overlapping interval above `control_read_gap_ms`) | `pass` when `reads_over_limit` is 0, or when `gap_no_read_max_ms` is also above the limit (the gaps then come from the camera, not from the read) [R 2]; `fail` with `read-gap` otherwise; `fail` with `hung` when a read hangs (the camera then gets the state `replug`, 8.3) |

- The limit `control_read_gap_ms` is 100 ms, the gap rule of U16 [cap 6.6, T-CAP-82]. It stands in `details.limits`.
- The result goes to the local row of the model as `control_read` (2.5): `ok` after a `pass`, `harms` after a `fail`
  [R 3].
  A reviewed report can add the limit code `control-read-harms` to the shipped row of the model (11.2).
- The rule that follows (Q811): for a model whose local row has `control_read` `harms`, or whose shipped row has
  `control-read-harms`, the product pauses the read during a take on each build [cap 21.6] [R 4]. T-CAP-146 tests the rule,
  and T-CERT-149 tests the check.
- The check runs in phase D because the read is normal product behaviour [R 5]. It adds about 60 s for each model to a full
  run (section 16).

## 21. The command `skellycam certify` [9H8G]

Status: built. The Ctrl-C fix of 9.3.1 merged first (21.5 item 4).
The owner said on 2026-12-08: "yes, standalone skellycam certify command as a lane". The
proposal that he agreed to was: "`skellycam certify quick|full` calls the function, prints the progress and writes the
report JSON to a folder." The owner answered Q1351 to Q1354 on 2026-12-08: "Q1351-1354 agree". A rule with
[U Qn] states such an answer. Each other rule of this section is a proposed choice of the agent
([ADR-9H8G](../decisions/entries/9H8G-choices-of-the-standalone-certify-command.md)). The tests are T-CERT-236 to
T-CERT-247 (section 17).

The command runs certify on a system with no FreeMoCap. It calls `certify_plan()` and `certify()` of section 1 in its
own process. It adds no HTTP route and no UI page: the routes that start a run in the app stay in freemocap (1) [U].

### 21.1 The command line

1. The form is `skellycam certify <level> [options]`. `<level>` is `quick` or `full`. The console script `skellycam`
   (`[project.scripts]` of `pyproject.toml`: `skellycam.__main__:entry_point`) takes it.
2. `entry_point()` reads `sys.argv[1:]`. It runs the command only when the first argument is `certify`. It runs the
   command after the steps that it does today before each start: `configure_logging(...)`, `cancel_join_thread()` of
   the websocket log queue and `multiprocessing.freeze_support()`. The set of the start method `spawn` stays the first
   action of `skellycam/__main__.py` [ux 4.12].
3. With no argument, or with a first argument that is not `certify`, `entry_point()` does exactly what it does today:
   it starts the server. Today it reads no argument, so `skellycam --other` also starts the server. This does not
   change.
4. The options. Each one maps to an argument that the function already takes, or to the output of the command:

   | Option | Argument of `certify()` and `certify_plan()` | Default |
   |---|---|---|
   | `--camera <label>` (one or more times) | `cameras=[<label>, ...]` | `cameras=None`: each real camera (2.4) |
   | `--opencv-checks` | `opencv_checks=True` | `opencv_checks=False`. No effect in `quick` (2.4). |
   | `--output-folder <folder>` | none: the folder of the report file (21.3) | `certify_reports/` in the skellycam base folder |
   | `--plan` | none: only `certify_plan()` runs (item 7) | not set |

5. The command gives `recording_folder` the skellycam recordings folder (`get_default_skellycam_recordings_path()` of
   `skellycam/system/default_paths.py`). This is the folder where standalone skellycam records (2.4). The command
   gives no `test_media_dir` and no `abandon`.
6. Each label of `--camera` must be a label of `details.cameras` of the plan. For a label that the plan does not
   have, the command writes the labels of the plan and exits with code 2. It starts no run. The reason: today
   `certify()` drops an unknown label with no error, so a run with only unknown labels checks no camera.
7. `--plan`: the command calls `certify_plan(level, cameras=..., opencv_checks=...)` one time, writes the plan (21.2
   item 1) and exits with code 0. It never calls `certify()`. It opens no camera, because `certify_plan()` opens none
   (9.1). It writes no file.
8. A usage error (no level, an unknown level, an unknown option) gives the message of `argparse` and exit code 2.
   The command then calls neither function.

### 21.2 What the command writes on the console

1. Before the run, the plan of `certify_plan()` with the same options: the level, `seconds_estimate` in minutes and
   seconds, `total`, one line for each item of `details.cameras` (`label`, `name`, `checked`, `evidence`) and each
   sentence of `risks`. The command writes `downloads` and `system_changes` only when they are not empty (9.1).
2. When `total` is 0, the command writes "Nothing to check at level <level>." and exits with code 0. It starts no run
   and writes no file. This is the rule of the app [C 2.6, C 2.7]. A person can select a checked model with
   `--camera` (2.4).
3. The consent before `full` (8.4 [U]): after the plan, the command asks one question: "Start the full run? Type yes
   to start:". Only the answer `yes` starts the run. Each other answer, and the end of the input, gives exit code 4
   and no run. `quick` asks no question, because its `risks` is empty [C 2.6]. No option skips the question. The command writes the
   question on stderr, so that a person sees it when stdout goes to a file. A closed stdin is the end of the input.
4. During the run, from each progress message (9.6): one line when a new `step` starts (`... <check>`), and one line
   when a check gets its result (`[<done>/<total>] <check>: <result>`, then ` (<reason>)` when `reason` is not
   `null`). At the state `cleaning-up` the command writes "Cleaning up: the run puts the cameras back."
5. After the run: one line for each item of `summary` (`name`: `result`, and the reason of a `skipped` item); the
   line `valid as evidence`, or `not valid as evidence: <reasons>` from `evidence.reasons`; the count of the `fail`
   rows in `checks` and `cleanup`; one line for each item of `notices` (`code` and the camera of `values`); last, the
   path of the report file (21.3).
6. The command asks none of the questions of `questions` [C 2.6]. The report has no `answers`.
7. The log lines go to the console and to the log file, as for the server (21.1 item 2).

### 21.3 The report file

1. After `certify()` returns, the command writes the module report that it returned, with no change, as JSON
   (`json.dumps(report, indent=1, ensure_ascii=False)`), in UTF-8, with `\n` line ends and one `\n` at the end.
2. The folder is `--output-folder`, else `certify_reports/` in the skellycam base folder
   (`get_default_skellycam_base_folder_path()`), beside `camera_checks.json` and `certify.lock` (9.5). The command
   makes the folder when it does not exist.
3. The name is `certify-report-<yyyymmddThhmmssZ>.json`, from `created_utc` of the report: the UTC start time of the
   run, as in the name of the report file of [C 4.2]. The command never replaces a file. When the name exists, it
   adds `-1`, `-2`, ... before `.json`.
4. The command also writes the file after a cancel (21.5) and for a refused run (21.6). Such a report is not valid as
   evidence (`cancelled`, `cameras-busy`).
5. When the write fails, the command writes the class name of the error, then the report JSON on stdout, so that the
   result of the run is not lost. It exits with code 3. The file appears whole: the command writes a temporary file
   and renames it, and it removes the temporary file after a failure. The command writes the file before it prints
   the lines of 21.2 item 5, and a failed print (for example a closed pipe) changes neither the file nor the exit code.
6. The file is the module report. It is not the report file of [C 4] (Markdown, `certify-report-<time>.md`,
   `"app": null`). skellycam has no writer of that file today (21.8).
7. The report holds only what `certify()` gives, so the rules of 9.4 apply. The path of the file is on the console
   only, never in the report.

### 21.4 Exit codes

| Code | Meaning |
|---|---|
| 0 | The run ended and the file is written. No row of `checks` or `cleanup` is `fail`, and `evidence.reasons` holds no `cameras-busy`. Also `--plan`, and a plan with `total` 0. |
| 1 | The run ended and the file is written. A row of `checks` or `cleanup` is `fail`, or the run was refused (`cameras-busy`). |
| 2 | A usage error, or an unknown label of `--camera` (21.1). No run. |
| 3 | No report file: the write failed (21.3 item 5), or `certify()` or `certify_plan()` raised. The command writes the class name of the exception. |
| 4 | The person did not accept the full run (21.2 item 3). No run. |
| 130 | Ctrl-C: the cancel event is set (21.5), and the file is written. Also a Ctrl-C before the run (during the plan or the question): no run and no file. |

Code 3 comes before 130, and 130 comes before 1. A report that is not valid as evidence for another reason, for
example `modified-tree` in a source checkout, does not change the code.

### 21.5 Ctrl-C

1. Before it calls `certify()`, the command sets a handler for `SIGINT` and, on Windows, for `SIGBREAK`. The handler
   sets a `threading.Event`. The command gives that event to `certify()` as `cancel`. After `certify()` returns, the
   command sets the old handlers back.
2. At the first Ctrl-C the command writes "Cancel: the run stops and puts the cameras back. Wait." The run then does
   what a cancel does today (9.3, T-CERT-16). These are the facts of `skellycam/core/certify/` (`run.py`, `session_host.py`, `phase_g.py`, `processes.py`):
   - `_drive` reads the cancel at least one time each 0.2 s. It kills nothing: it lets the running check end and
     answers the next `begin` with `False` [U CR29, [ADR-BE76](../decisions/entries/BE76-a-certify-cancel-waits-for-the-next-check-and-closes-the-cameras.md)]. No new check starts. The check that ended keeps its
     row; each check that did not end is `not-run` `cancelled`.
   - The session then closes its camera group with the close of the product, which restores each camera. The end is
     clean, so phase G (`_phase_g`, 8.3) opens no camera, and the close facts give the cleanup rows. When the hold
     reaches its limit (23 s, 9.3) or the deadline has passed, the stop is `grace`; then phase G makes a plain open of each touched camera with
     no step running, at most 5 s each, in a new spawn child (`_recheck`), and sets back each control that differs
     from its first "before" value. It does not open again a camera that was in its open or in a step at the stop
     (`camera-not-restored`), or a wedged camera (`camera-wedged`). Each such camera gets the cleanup row
     `release:<label>` and a notice.
   - Certify deletes the work folder (9.5), does not read git (9.3) and puts `cancelled` in `evidence.reasons`. The
     record of checked models gets a row only by the rule of 2.5.
   - The call returns in a few seconds and the close of each camera; the worst case is 52.5 s + 14.5 s for each
     camera (9.3).
3. Each later Ctrl-C only sets the same event again. The command has no forced exit, because a forced exit skips
   phase G and can leave controls changed.
4. The Ctrl-C of a console also goes to each process of that console (9.3) [NV on Linux and macOS: the terminal sends
   `SIGINT` to each process of the foreground process group]. These are the facts of the code today:
   - Each camera process ignores `SIGINT` and `SIGBREAK` (`skellycam/core/ipc/process_management/managed_worker.py`).
   - The session child (`_session_child`), the phase G child (`_recheck_child`) and the OpenCV probe child
     (`_opencv_child`) ignore them as the first statement of the target (`skellycam/core/certify/children.py`). The
     bounded children of the run ignore them too. Thus a Ctrl-C stops the run only through the `cancel` of the
     command (9.3.1 rules 1 and 2, [ADR-BRH4](../decisions/entries/BRH4-ctrl-c-and-the-child-processes-of-a-certify-run.md)).

   The fix was its own camera-safety lane (`dom/certify-ctrlc`), with a design review and mutation runs. It merged
   before the command [U Q1351].
5. Another signal, for example `SIGTERM`, keeps its default action. The session child then sees that its caller
   ended. It closes its camera group within 15 s, and the close restores each camera (2.1, `_watch_caller`).

### 21.6 A server on the same system has the cameras open

The command adds no lock against a running server and no check of its own [U Q1354]. A camera that a server holds
gets `not-run` `camera-in-use`, and the run goes on. Only a second certify run is refused. These are the facts of the
code today:

1. `cameras-busy` for the whole run comes only from an open camera group in the calling process (`_group_open`, 9.7)
   or from the lock `certify.lock` of another certify run (`_run_lock`, 9.5). The process of the command has no camera
   group. Thus a skellycam or FreeMoCap server in another process never gives `cameras-busy`. A certify run of
   FreeMoCap at the same time uses the same lock file in the skellycam base folder, so the second run gets
   `cameras-busy` and opens no camera.
2. A camera that a server holds is a camera of another process (20.5). On Windows the product source gives the
   failure `camera-in-use` at the open by the rules of [cap 21.4]. The session then gives `<label>:opens` `not-run`
   `camera-in-use`, and each later check of that camera is `not-run` `camera-in-use` (`judge_open` of
   `skellycam/core/certify/session.py`). The other cameras run.
3. On Linux and macOS the rule of [ux 4.13] applies. The native detection is not built there (status line), so a run
   there checks no camera today.
4. A server that starts a camera during the run is the case of 20.3 (`<label>:in-use-mid-take`, not built). The
   command does not stop a server and does not warn about one.

### 21.7 Other rules

1. The command starts no server: no `uvicorn`, no FastAPI app, no port. It starts only the child processes of
   `certify()` and `certify_plan()` (2.1).
2. The command must work on Windows, Linux and macOS. Not verified on the system of the author: [NV] the Ctrl-C on
   Linux and macOS (21.5 item 4); [NV] a frozen build; [NV] each camera check on Linux and macOS, which waits for the
   native detection.
3. The command sends nothing on the network [C 2.5 "Network"].
4. The code is in `skellycam/core/certify/command.py`. `entry_point()` calls it.

### 21.8 The hand-over of the report

These are the facts of today:

- A report gets to skellycertify in two ways [C 4.1]. (1) The relay (`relay/README.md` of skellycertify): `POST
  /reports` with the report file as `text/markdown`, after the "send" of the person. The freemocap app does this
  (`freemocap/system/certify/relay.py`). (2) The issue form `.github/ISSUE_TEMPLATE/certify-report.yml` of
  skellycertify: the person attaches the file `certify-report-<time>.md`. Its list "Source of the report" already
  has the item "skellycam (run alone from its clone)".
- [C 4.1]: "A package that runs alone, from its own clone, writes the same file with one module and
  `"app": null`." That file is Markdown with the layout of [C 4.2].
- freemocap writes that file (`build_report_file` of `freemocap/system/certify/report_file.py`), and it keeps each
  module report as JSON (`keep_report` of `freemocap/certification.py`). skellycam must not import freemocap
  (AGENTS.md section 4).
- skellycam has no writer of the Markdown report file and no relay client.

The owner decided on 2026-12-08 ([ADR-9H8G](../decisions/entries/9H8G-choices-of-the-standalone-certify-command.md)):

- The command writes only the JSON file of 21.3 now. A writer of the Markdown report file for the issue form is the
  next small lane [U Q1352].
- The command sends nothing. skellycam gets no relay client. A person hands the file in through the issue form
  [U Q1353].

### 21.9 Build plan

One build lane, after the owner accepts this section. Its files: the new `skellycam/core/certify/command.py`; the
branch in `entry_point()` of `skellycam/__main__.py`; the new test file
`skellycam/tests/certify/test_certify_command.py` with T-CERT-236 to T-CERT-247; and the status lines of section 17
and of this section in `specs/certify.md`. The tests of the "When to run" rows of `skellycam/core/**` and of Python
product code apply (AGENTS.md section 3). It is not a camera-safety lane. The reasons: the lane changes no file under
`skellycam/core/camera/`, and no line of `run.py` or `session.py`. It does not change a process that opens a camera,
the order of the checks, the stop path or the restore. Its one effect on a camera is Ctrl-C, and the command maps
Ctrl-C to the `cancel` that T-CERT-16 already tests. The fix of 21.5 item 4 changes the stop path of the session child
and of the phase G child. It is a separate camera-safety lane, and this lane merges only after it [U Q1351].

## 22. The certify screens of the SkellyCam app [U Q1569, P]

Status: proposed. Build 1 (22.1 to 22.5), Build 2 (22.6) and the server half of the reporting switch (22.7) are built. The original of
the shared code (22.1) is a decision of the user
([ADR-8YD2](../decisions/entries/8YD2-decisions-of-the-user-on-the-shared-packages.md) item 8), and so is the
reporting switch (22.7, [ADR-H30H](../decisions/entries/H30H-decisions-of-the-user-on-the-certify-reporting-switch.md)).
The other rules of this section are choices of the agent
([ADR-728X](../decisions/entries/728X-choices-of-the-certify-ui-lane.md), [ADR-F0RK](../decisions/entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md) for 22.6, and
[ADR-H3MQ](../decisions/entries/H3MQ-choices-of-the-spec-step-of-step-4-certify.md) for the values module and the
tests of the folder). The tests are T-CERT-333, T-CERT-338 to T-CERT-354, T-CERT-371 to T-CERT-379 and T-CERT-411 to
T-CERT-541 (section 17).

The user decided: "We need a UI flow for Certifying SkellyCam when running standalone via the UI. Do not import
fremocap, use a copy script to copy the process in." The SkellyCam app (the server and `skellycam-ui`) gets the
certify button and the certify dialog of freemocap. The texts are in English only [U Q1559]. Later the user decided
that SkellyCam holds the original of the shared code, and that FreeMoCap imports it (8YD2 item 8). The copy and its
tool are gone.

### 22.1 The original of the shared certify code [U 8YD2 item 8]

1. SkellyCam holds the original of the certify server code `skellycam/certify_app/` and of the package
   `@skellycam/certify` ([`shared-packages.md`](shared-packages.md) 5.4 and 5.5). FreeMoCap imports them at its
   switch. No tool copies them: `tools/certify_copy.py` and `certify-copy.toml` are gone.
2. A file of `skellycam/certify_app/` imports only a relative module, the standard library, `fastapi`, `pydantic`,
   `httpx`, `psutil` or `skellycam`. `tools/tests/test_certify_app_boundary.py` checks this with `ast` (T-CERT-333).
3. The folder gets the values of its host from `current()` (22.2).
4. The tests of the folder are in `skellycam/tests/certify/`. Where a test of FreeMoCap used the values of FreeMoCap,
   the moved test uses the values of a fake second app (shared-packages.md 5.5).
5. The shared code and SkellyCam need no new Python package and no new npm package.

### 22.2 The values of SkellyCam (`skellycam/certify_values.py`) [P]

`certify_app()` returns the `CertifyApp` of the shared code (`INTERFACE_VERSION` 4). The module imports its heavy
parts only inside its functions, because each process imports it, also the spawn child of a check.

`current()` of `skellycam/certify_app/app.py` finds the values module of the host
([ADR-H3MQ](../decisions/entries/H3MQ-choices-of-the-spec-step-of-step-4-certify.md) item 3):

1. When the environment variable `SKELLYCAM_CERTIFY_VALUES` holds a module name, `current()` imports that module and
   calls its `certify_app()`. FreeMoCap sets it to `freemocap.certify_values`. A spawn child of a check gets the
   environment of its parent, so it gets the same values.
2. Else (no variable, or an empty value) `current()` imports `<root>.certify_values`, with the root package of its own
   module name: in SkellyCam, `skellycam.certify_values`.
3. When the module does not import, `current()` raises. It does not fall back to `<root>.certify_values`, and the next
   call tries the import again.
4. `current()` reads the variable only at its first use in a process. `configure()` replaces the values, for a test.

| Field | Value |
|---|---|
| `name`, `display_name` | `"skellycam"`, `"SkellyCam"` |
| `data_folder` | `get_default_skellycam_base_folder_path()`, through the module function `_data_folder`. The shared code writes in `<base>/certify/`. `camera_checks.json` stays in `<base>` (2.5). |
| `app_block` | `{"name": "skellycam", "version": ..., "commit": ...}` from `run._version()` and `build_values(BUILD_INFO)` |
| `host_block` | `run._host()`, read one time for the process |
| `versions` | `{"skellycam": run._version()}` |
| `own_identity` | The package block of the report of `run.py`, made from `build_values`, `evidence_reasons` and `_version`. It is equal to `_report(...)["package"]` (T-CERT-348). `run.py` does not change. |
| `interrupted_media` | No media. A run of SkellyCam writes nothing in `test_media_dir`. |
| `own_reason_texts` | The texts of `skellycam/REASON_CODES.md` |
| `exception_text` | `"The check stopped with an error."` |
| `stores` | No other store |
| `relay_url`, `relay_url_env_var`, `relay_repository` | `relay_url`: the text of the git-ignored file `skellycam/certify_relay_url.txt` (`RELAY_URL_FILE`) with no white space around it, read by `_relay_url_from_file`, or `""` when the file is missing (22.7); the repository of freemocap; the variable `SKELLYCAM_CERTIFY_RELAY_URL` |
| `has_checks` | Always true. A plan enumerates the cameras in a child, and the shared code reads `has_checks` each 5 s. |
| `jobs` | `quick`: `run_start_check` with one package run of `skellycam.certify` (`recording_folder` `<base>/certify`, `keep_report` true, `cameras` true). It gives `only_cameras` to `run_start_check`, and `cameras` of the start route to `skellycam.certify` [U Q1629] (22.4 item 5); with `only_cameras` false, `[]` becomes `None` [U Q1642]. Each job makes one new `wedged_out` set and gives it to `skellycam.certify` and to the `PackageRun` [U Q1628], so `cameras_checked` gets the wedged cameras (22.6 item 6). `full`: the same with `run_full_check`, with no `cameras`. |
| `plans` | `(skellycam.certify_plan(level, cameras=cameras or None),)`: the estimate is for the cameras of the start; `[]` gives each camera [U Q1629, Q1642] |
| `manager`, `holds` | From `skellycam/api/certify_checks.py` (22.3) |
| `hung_cameras` | `hung_camera_ids` of the camera group manager |
| `wedged_cameras` | `{camera_id: (name, code)}` of `wedged_camera_ids()` (host-api.md 6a) [U Q1628]. The name is the one of that function. |
| `log_queue` | The websocket log queue, or `None` when it does not exist |
| `reviewed_rows` | None |
| `lock_on_new_platform` | `True`, the default [U Q1597] (22.5 item 2) |
| `lock_condition` | False only when a Detect of this server found no camera: true before the first Detect, while a Detect runs, and while `detected_cameras` is not empty [P] (22.5 item 2) |
| `gated_kinds` | The default: `cameras`, `realtime` and `posthoc` (22.5 item 3) |
| `platform_key` | `skellycam.platform_key()`, read one time for the process |
| `on_crash` | `None` |
| `unchecked_cameras` | `unchecked_models()` of the camera group manager (host-api.md 6b) (22.6) |
| `cameras_checked` | The hook of 22.6 item 6 |

### 22.3 The server [P]

1. `SKELLYCAM_ROUTERS` gets the two routers of the shared code. The routes are under `/skellycam/certify/`.
2. The SkellyCam app mounts `camera_router` with the dependency `camera_starts_admitted` of the shared code. So an apply, a
   record start and a Detect get 409 `quick-check-running` while a check runs. The dependency is on the mount of the
   SkellyCam app only. `camera_router` itself has no dependency, so the mount of freemocap does not change.
3. `skellycam/api/certify_checks.py` holds the check manager of the server, a subclass of the `CheckManager` of the
   shared code. It changes only the hold texts [U Q1607]: an open group is "the live view (press Close all cameras to turn
   it off)", a group that records is "a recording (press Stop Recording first)". They name the labels of the
   SkellyCam UI, so the person knows how to clear the hold.
4. `holds()` gives one hold for each open group (`cameras`, or `recording` during a take), the hold `detect` while
   a Detect runs, and each claim of the check manager that is not listed yet.
5. The lifespan makes the check manager only when the app has a worker registry. It starts the outbox retry of the
   relay and a refresh loop. The loop calls `refresh()` each 0.5 s. When `refresh()` raises, the loop logs the error
   and goes on. It does not set the kill flag: a fault of the certify status must not stop the camera app.
6. The `app_state` message of the websocket holds `certification`: the shared state of the check manager, or `null`
   before the first status read and when the server has no check manager. Each change sends a new snapshot. When the
   read of the state raises, `certification` is `null` and the error is logged one time. The camera state of the same
   message still goes out.
7. `end_check()` cancels a check that runs. Then it calls `refresh()` until the job ends or until
   `CAMERA_CANCEL_GRACE_SECONDS` has passed. Then it calls `shutdown()`. So the admission refuses a camera start until
   certify has put back the camera controls. The lifespan end and `/shutdown` call `end_check()` before they close
   the camera groups and before they set the kill flag. `end_check()` never raises: it logs an error of each step, so
   the camera close always runs.
8. The PyInstaller spec gets the hidden import `skellycam.certify_values`, because `current()` imports it by name.
   It collects `skellycam/certify_relay_url.txt` as data only when the file exists (22.7).

### 22.4 The UI [P]

1. `skellycam-ui/src/components/certification/certify-app-values.tsx` gives the values of the provider of the shared code:
   the app name `SkellyCam`, the package `skellycam`, the HTTP base `/skellycam` of the server, the server key, the
   connection, and `certification` from the store.
2. The connection slice stores `certification` from each `app_state` snapshot. A new snapshot replaces it. A snapshot
   with no field gives `null`. A disconnect clears it (the workspace rule: the UI state comes only from the current
   server observations).
3. `AppContent.tsx` mounts the provider and the `CertificationDialog` of the shared code. While the app is locked, the rest
   of the app is `inert`.
4. `MainTabPanel.tsx` shows the `CertificationButton` of the shared code after the "Cameras / Video playback" control.
   While certify is off, the button renders nothing (22.7 item 9) [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md).
5. **"Run quick checks" checks only the unchecked models** [U Q1629]. `StartCheckSection.tsx` of the shared code sends
   `cameras`: the labels of `plan.unchecked` (one camera of each model), read one time for each connection; none while
   the plan is not read, which checks each camera. With no unchecked model it sends `[]`; the quick job and the plan
   then check each camera, as before the gate, so the start check record has a row of the cameras and the full
   benchmark is not refused [U Q1642]. The gate (2.5.1) catches a model that the plan did not list, for example a
   camera plugged in after the plan. "Check all cameras again" sends no labels and checks each camera.
6. **The pop-up of an unchecked model** [P, [ADR-F0RK](../decisions/entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md)]. `skellycam-ui/src/components/certification/UncheckedCameraPrompt.tsx`
   mounts the `UncheckedCameraDialog` of the shared code for each 409 `camera-unchecked` of a camera turn-on, with a new key
   for each refusal. `AppContent.tsx` mounts it inside the provider of the shared code and outside the part that the lock
   makes `inert`. The apply thunk keeps the models of the refusal in its error (code `camera-unchecked`). It announces
   the refusal only when the request is still current: no close and no lost server came since it was sent. The
   answer "Not now" or the end of "Check now" sends a new Connect of each selected camera with the current settings
   and the "Not now" models (`unchecked`, `not_now_models`), never a saved body, as FreeMoCap does [U Q1638]. A group
   with no spare place then closes and opens each camera, and the line "No spare camera place" shows. The error line
   shows the `message` of a refusal with an object detail, also for the other refusals of the certify screens
   [U Q1640].

### 22.5 Build 1: the live view, the lock and the records [P]

1. **Run while the live view is on** [U Q1598, Q1602]. The app does not close and open the cameras around a check.
   The shared start refuses a check while a hold exists: 409 `pipelines-running`, with the words "the live view
   (press Close all cameras to turn it off). Stop it first." The dialog shows the refusal. Run keeps its label and
   stays enabled. During a recording the hold is "a recording (press Stop Recording first)". This refusal also
   protects the cameras: certify sees only a camera group of its own process, and the check runs in a spawn child.
   The refusal stays: the person stops the live view and then runs the check (Q1602).
2. **The lock** [U Q1597]. The user decided: "no, lock on an unseen platform as well". `lock_on_new_platform` is
   `True`. The lock applies only while certify is on (22.7 item 9) [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md). On a platform with no record and no
   reviewed row, the dialog is required and the rest of the app is
   `inert`. A Connect gets 409 `start-check-required`. A Detect is admitted. A start check that ends other than by a
   cancel opens the app; its record keeps it open at the next start. The lock condition [P]: the app does not lock
   when a Detect of this server found no camera. The shared code reads the condition only at a status read (each 5 s), so
   the condition is true before the first Detect and while a Detect runs. A condition that waited for a found camera
   would admit a Connect in the seconds after the first Detect.
3. **The gate before the first status read** [P]. `gated_kinds` is the default. Until the first good status read, a
   Connect gets 409 `start-check-required` with "SkellyCam is still starting; try again in a moment." The refresh
   loop makes the first read about 0.5 s after the start. While the read raises, the refusal stays (23.3).
4. **The records** [U Q1575 to Q1583]. One record at the end of each run, only when no row is `cancelled`. A crash of the check
   child counts as finished and is recorded, and its report goes into the hand-in list. The shared code does this.
5. **An unknown platform key** [U Q1575 to Q1583]. The shared code stores the key `null` and compares `null` with `null`. So the app
   does not lock at each start.

### 22.6 Build 2: the pop-up, the gate and "Not now" [U Q1579, Q1580, Q1628, Q1629, Q1637 to Q1642; P]

SkellyCam builds no pop-up of its own. The user decided (Q1599): "no, wait for freemocap to build the pop-up". The
shared pop-up is in the shared code since FreeMoCap `4b566483` (`UncheckedCameraDialog.tsx`, `INTERFACE_VERSION` 3). The rules
of the gate are in 2.5.1. The user decided to turn on the gate in the SkellyCam app (Q1628): the switch (2.5.1 item
1), `wedged_out` of each job (22.2 `jobs`), `wedged_camera_ids()` (22.2 `wedged_cameras`), the two hooks (22.2) and
the pop-up (22.4 item 6). The choices of the lane are in [ADR-F0RK](../decisions/entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md). These rules apply:

1. The screen asks the server by the turn-on itself: the 409 `camera-unchecked` names the models, and the screen then
   shows the pop-up [U Q1641].
2. The server refuses to turn on an unchecked camera, unless the request says "not now" (2.5.1 item 5) [U Q1641].
3. "Not now" lasts until the server restarts. The server keeps it, not the screen.
4. The gate acts only in the SkellyCam app. freemocap mounts the same `camera_router`, so the gate is off unless the
   app turns it on.
5. A tick request that gets the 409 `camera-unchecked` does not go again by itself: the refused cameras stay ticked
   and closed, and the pop-up asks [U Q1637]. The other cameras of the request go again (camera-requests.md 1.8) [P].
6. **The hook `cameras_checked`** [P]. It holds first, then calls `refresh_checked()`: a fault of the mark does not
   lose the hold. It holds the IDs that certify gave (`wedged_ids`); with none, each camera of the wedged labels by
   rule (a) (`camera_ids_for_labels`); after a stop that is not clean also each camera of the selected models (`None`:
   each camera, also after a crash of "Check all cameras again" or of the full benchmark [U Q1639]). `[]` is each
   camera too, because "Run quick checks" with no unchecked model checks each camera (22.4 item 5) [U Q1642]. Only a
   run of `cameras_only` ("Check now") with `[]` opened no camera and holds none extra; with no `run`, the hook takes
   `[]` as each camera. The shared code runs it in the thread of the refresh, while `run` is still set, so the admission
   refuses each apply and Detect until the hold is in place.

### 22.7 The reporting switch [U H30H]

The user decided one switch for the reports of both apps. It is off by default
([ADR-H30H](../decisions/entries/H30H-decisions-of-the-user-on-the-certify-reporting-switch.md), FreeMoCap ADR-3H7Y).
Items 1 to 5 and 7 to 9 are built. Item 6 is the work of the UI half of step 4 of
[`shared-packages.md`](shared-packages.md).

1. **The rule.** Reporting is on when `relay.relay_url()` is not empty (`relay.reporting_enabled()`). `relay_url()`
   takes the environment variable `SKELLYCAM_CERTIFY_RELAY_URL` when it is set; an empty value is off. Else it takes
   `relay_url` of the values (22.2): the address in the git-ignored file `skellycam/certify_relay_url.txt`, or `""`
   when the file is missing or empty. The file holds only the address.
2. **The file.** `.gitignore` ignores it. No tracked file holds the address. A developer writes the file on a machine
   where reporting must be on. The installer build of CI writes it from the repository variable `CERTIFY_RELAY_URL`
   when that variable is set; with no variable, the build has no file and reporting is off. The address is not a
   secret: each installer holds it.
3. **The server.** While reporting is off, each route under `/certify/hand_in` (the list, the file, send, opened and
   not sent), both routes of the full benchmark (`GET /certify/full_benchmark/plan`, `POST /certify/full_benchmark`)
   and the start of the start check (`POST /certify/start_check`, item 9) answer 409 with the detail `{"code": "reporting-off", "message": ..., "detail": ...}`
   (`certify_router.reporting_required`). The outbox retry at the start sends nothing, because it has no address.
4. **What stays.** The plan of the start check (`GET /certify/start_check/plan`), the cancel and the quick check of a
   GPU option of FreeMoCap do not change. The start of the start check and "Check now" of a new camera model change
   (item 9).
5. **The state.** `CertifyState.reporting_enabled` in the `certification` object of `app_state` (22.3 item 6) is
   `reporting_enabled()` at each snapshot. Its default is `false`.
6. **The UI** shows no full benchmark, no Submit, no "save and issue form" and no offer of the pending reports while
   `reporting_enabled` is false ([`shared-packages.md`](shared-packages.md) 5.4). The SkellyCam app gives no section
   before the start check (the app value `beforeStartCheck` of the dialog); FreeMoCap gives "Model files" there
   (FreeMoCap ADR-F46B).
7. **Not covered.** The command `skellycam certify` (21) and `skellycam.certify("full")` do not read the switch. A
   report has no field for it.
8. **The tests.** `skellycam/tests/conftest.py` sets `SKELLYCAM_CERTIFY_RELAY_URL` to empty for each test, so that no
   test reaches the relay. A test that needs reporting on sets the variable to `http://127.0.0.1:9`, where no server
   answers. A test that needs the lock or the gate of 2.5.1 also sets a relay address (item 9).
9. **No relay address means certify is off** [ADR-P1MS](../decisions/entries/P1MS-no-relay-address-means-certify-off.md). With no relay address (item 1), certify is off. This is
   one switch: `reporting_enabled()`.
   - `start_check_needed()` without `full` returns `False` while certify is off. Thus `start_required` is false, and
     the start check never locks the cameras, the real-time processing or the post-hoc processing. With an address,
     the rules of 22.5 item 2 do not change. `start_check_needed(full=True)`, the gate of the full benchmark, does not
     read the switch.
   - The SkellyCam app keeps `ask_unchecked` `False` while certify is off (2.5.1 item 1). FreeMoCap sets its own.
   - `POST /certify/start_check` answers 409 `reporting-off` while certify is off, as the routes of the full benchmark
     do (`certify_router.reporting_required`). "Check now" (`only_cameras`) uses the same route, so it is refused too.
     The command line (21) and the Python `certify()` do not change (item 7).
   - `CertificationButton` of `@skellycam/certify` renders nothing while `reportingOn(certification)` is false, also
     before the first state arrives ([`shared-packages.md`](shared-packages.md) 5.4).

### 22.8 Build plan

The lane `dom/certify-ui`. The commits:

1. This section, the renumbered section 23, AGENTS.md and the two entries.
2. The failing tests of the copy tool, then `tools/certify_copy.py`.
3. The failing tests of 22.2 to 22.4.
4. The pull of the FreeMoCap commit that loosens the type of the kill flag of the copy, by itself, and the `exclude`
   of `kit.toml`.
5. `skellycam/certify_values.py`, `skellycam/api/certify_checks.py` and the server changes of 22.3.
6. The UI changes of 22.4.

A check of the lane needs no camera. No test calls the real `skellycam.certify` or opens a camera, and no test sends a
request to the relay.

## 23. Not built, not verified, weak points

This section holds open work that moved from [`decisions/open-work.md`](../decisions/open-work.md) by rule 3 of
[ADR-YJB5](../decisions/entries/YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md).
Each item is word for word. An item that names another source came from that source.

### 23.1 Not built

- Q941 ([ADR-6PJ2](../decisions/entries/6PJ2-decisions-of-the-user-on-q929-to-q941.md) item 13), low priority:
  measure the wait of quick for the hash set (3.6.1), then remove it.
- Q776 ([ADR-N6X6](../decisions/entries/N6X6-decisions-of-the-user-on-the-build-lanes-of-2026-11-25.md) item 4):
  move the fake source into the package, build `self:server-gone`, `self:crash-take` and `self:hang-100ms`, write
  T-CERT-25, 64.
- Not built: steps 5 to 14 of the build order 3.6.7, the report fields
  ([ADR-F6C3](../decisions/entries/F6C3-decisions-of-the-user-on-the-certify-report-fields.md)) and the report shape
  ([ADR-H2A0](../decisions/entries/H2A0-decisions-of-the-user-on-the-certify-report-shape.md),
  [ADR-BW5M](../decisions/entries/BW5M-decisions-of-the-user-on-the-two-verdicts-and-the-certify-test-set.md)). Steps
  5 and 8 are built in part (3.6.7). Open points: 3.6.14 (Q1177).
- `long_take` (spec 2.4, 3.6.11; U Q618, Q627): `certify()` and `certify_plan()` do not take it, and no code makes
  `group:take-300:*`. The code is behind the spec; 2.4 does not mark it not built (2026-12-08). This list marks it.
- After 2.0.0 pre: the native control tests of `full` (5.4).
- The marks of the detection on Linux and macOS (`mark_devices` runs only on Windows), so the gate of 2.5.1 refuses
  no camera there.
- One stop mechanism for certify (CR8 of the user: a later lane of its own). Until then the hold of the close (9.3,
  N3) and the hold of a window (5.4.1, the caller) stay two cases of `_drive`. One mechanism must keep each of these
  ([ADR-B2R0](../decisions/entries/B2R0-choices-of-the-move-of-the-certify-auto-focus-step-and-no-one-stop-mechanism.md)
  item 7): the caller opens a window when it answers `True` to `begin("<label>:auto-off:af")`, before the answer
  leaves (5.4.1 the caller, item 1); the limit of a window starts at the cause, and the limit of the close starts at
  `closing` (9.3); a held stop of a window becomes a hold of the close at `closing`, with a new start time (item 4 (b)).
- The certify test lane ([ADR-ZRA6](../decisions/entries/ZRA6-choices-of-the-certify-test-lane.md)). Q821, for the
  self-check lane (Q48), test first: the product key `rate_luma_mean` (3.5.15 P5), and why certify gets no
  diagnostics dict of a camera that fails its start-up rate check; then T-CERT-09 (a strict `xfail`) passes. The run
  parts of T-CERT-23 (Auto checks of `full`) and T-CERT-121 (`details.cameras`) wait for that code. T-CERT-32 runs on
  Windows only until phase 7 (Q777). The frozen case of T-CERT-18 waits for T-CERT-90 on a real build (ZRA6 item 14).
- Camera names of 9.4
  ([ADR-4P4M](../decisions/entries/4P4M-decisions-of-the-user-on-the-camera-name-filter-q1202-to-q1205.md),
  [ADR-51AH](../decisions/entries/51AH-choices-of-the-camera-name-filter-lane.md)): the record-only check
  `<label>:firmware-text` (the [NV] firmware read on each system); `name_usb` and `details.cameras` (T-CERT-95);
  T-CERT-146 needs the contract file in the tests.
- 3.10 item 5: the `codec` item of Quick Sync (it needs `host.gpus`).

### 23.2 Not verified

- T-CERT-256 [sigint] on macOS. On the macOS runner the pull fake of the `opencv` case gave `opencv-rate:auto`
  `rate-low` at 12.83 fps: a timed wait there wakes late, and the change of the fake reader (Q1657) does not help a
  read that waits for the late thread. The fake cannot run at 10 fps (Q1657): a 10 fps mode is below the floor of
  30 fps (U11). It waits for an answer of the user and a macOS CI run
  ([ADR-KK62](../decisions/entries/KK62-choices-of-the-macos-fake-delivery-lane.md)).
- T-CERT-218 on macOS is not verified (the macOS jobs run only on a PR (`test.yml`) or by hand).
- The collect of an ended child (2.1.1) on Linux and macOS, until a CI run of T-CERT-305 to T-CERT-310. The place of
  the lookup there rests on the [NV] sentence of 9.3 about the new parent of an orphan.
- **Linux CI** ([ADR-X9DC](../decisions/entries/X9DC-choices-of-the-collect-of-the-ended-certify-children.md)). Not
  verified until a CI run [NV]: the collect of `specs/certify.md` 2.1.1 (23.2 there), one browser worker, the test
  fixes of 58a1ecea7.
- The platform key of 2.5 (`camera_checks.current_platform`) on Linux and macOS: the `ID` and `VERSION_ID` of
  `/etc/os-release`, the major version of `platform.mac_ver()`, and `platform.machine()` of a Python under Rosetta 2
  or under the x64 emulation of Windows on Arm, until `host.os.key` of a certify report of that system gives it
  ([ADR-99EA](../decisions/entries/99EA-a-model-is-unchecked-again-only-on-a-new-platform.md)).
- The certify screens of the SkellyCam app (22): the hidden import `skellycam.certify_values` in a built installer;
  the answer of the relay to a report of the app `skellycam`.
- The relay address file in a built installer (22.7 item 2): no installer build with the repository variable
  `CERTIFY_RELAY_URL` has run.
- The gate of 2.5.1 on Linux and macOS when their native detection marks cameras; the order of the devices of the
  server detection and of the certify child, which gives the labels of `unchecked_models()` (host-api.md 6b)
  ([ADR-6M27](../decisions/entries/6M27-the-gate-of-an-unchecked-model-not-now-and-the-held-cameras-of-a-check.md)).
- 3.10 items 2 and 3 on Windows and macOS: the architecture of the CPU (`native_machine`), the device tree of Windows and the IOKit
  registry of macOS have tests with fakes only. No run on a real Windows or Mac computer checked them.
- **Fix lane 5 follow-ups** ([ADR-DC43](../decisions/entries/DC43-choices-of-fix-lane-5.md)): Windows Server
  `os.label` `Windows 2025Server 24H2` [NV].

### 23.3 Weak points

- **Request to FreeMoCap: a crashed "Check now" writes a start check record.** `recover()` of the copied
  `crash_record.py` calls `record_finished` for each crashed quick run with no pair, also a run with `only_cameras`.
  A finished "Check now" writes no record (`run_start_check`). SkellyCam does not edit the copy.
- **The certify screens of the SkellyCam app (22).** The holds see only the groups of this server: a camera
  that another app or another server has open is not a hold, and the check opens it too. A cancelled Detect whose
  thread still runs after the lock is free is not a hold. On Linux and macOS the quick check of the server has no
  camera row that passes, so the full benchmark stays refused there (the shared rule of the copy). While the status
  read of the copy raises, a Connect gets 409 "still starting" with no lock dialog, because `certification` is `null`
  (the shared rule of the copy). On a platform with no record, the app locks at each start until the first Detect,
  also on a system with no camera; there the lock ends at the first status read after that Detect (at most 5 s).
- **The gate of 2.5.1 and the held cameras** ([ADR-6M27](../decisions/entries/6M27-the-gate-of-an-unchecked-model-not-now-and-the-held-cameras-of-a-check.md)). A replug during a check, before `hold_hung`, is lost: a healthy
  camera that was replugged then stays held until a second replug. A host that does not feed `device_changed`
  ends a hold only at a Detect while the camera is unplugged, or at a restart (host-api.md 6b). Each apply with the
  switch on reads the record and the evidence file (two small JSON files) on the event loop (`refresh_checked`).
  A detection child that the kill of 2.4 [U Q1621] cannot end goes on after the run, as a process of the caller;
  certify holds its camera and returns within 6 s (the kill and `DRAIN_S`). A healthy camera that the child read at the kill
  stays held until a replug or a restart.
- **The gate in the SkellyCam app (22.6)** [[ADR-F0RK](../decisions/entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md)]. After a check child crashed, the hook runs the device
  list of `camera_ids_for_labels` (a child with a limit of 20 s on Windows) before the run ends; at an exit,
  `end_check()` waits for it. The hook calls `hold_hung` in the thread of the refresh, while a device notification
  can call `_release` on the event loop: both change `hung_camera_ids` in place, and a removal that comes during the
  hold can be lost, so that camera stays held until the next replug.
- **A refused tick goes again with the next tick** (22.6 item 5) [U Q1637]. A camera C of an unchecked model stays
  ticked after the 409. When the person then ticks a camera D and the group has no spare place, the thunk sends a
  Connect of each ticked camera, C too (`cameras-thunks.ts`). The gate refuses the whole request, so each camera stays
  closed until the person answers the pop-up. This is safe and does not loop.

- **T-CERT-218.** Low review points: on Linux and macOS, assert the close count and that the kept process still runs
  at the return; `_kill` in `processes.py` catches only `NoSuchProcess`.
- Fixed waits, not checked under load (n4 lane): `test_certify.py` near lines 909 and 935,
  `test_certify_opencv_rate.py` near line 505 (`skellycam/tests/certify/`).
- **The older waits with `join`.** `_ChildSession.finish()` and `_ChildProbe.finish()` call `join(EXIT_LIMIT_S)`, and
  `bounded.in_child` calls `join(DEFAULT_LIMIT_S)`. On POSIX such a call has no limit when the sentinel shows the end and
  the exit of the child then hangs in a driver
  (2.1.1 rule 3, [ADR-X9DC](../decisions/entries/X9DC-choices-of-the-collect-of-the-ended-certify-children.md)). The exit
  of the caller has the same weak point on each system: `multiprocessing` then joins each child that is left, with no
  limit. The session child and the phase G child are not daemons, so they get no `terminate` before that join.
- **Camera names of 9.4.** Low review findings: lines 213 and 220 of
  `skellycam/tests/certify/test_certify_names.py` still say "awaiting the owner" (ADR-4P4M decided it);
  `known_cameras()` caches `{}` after a read error until the process ends.
- **Git in a source checkout and the tree rule** (spec 3.5.16). Code: `git` as a resolved path on Windows (L1); `_call`
  can leak its first temporary file (L5); four flags have only the exact-argument test (T-CERT-198, 208).
- **The auto focus step (5.4.1) against the contract.** Source: the points for the audit of Q1460 in
  [ADR-C8GP](../decisions/entries/C8GP-choices-of-the-certify-auto-focus-check-spec.md). The audit of Q1460 did not
  examine them.
  - A camera with no auto focus gets two `not-run` rows. C 5.8 rule 1 asks for no row. But the plan cannot know the
    focus before the open, and `total` must be exact (ADR-ZP56).
  - `control:autofocus` is `pass` when it measured [U Q1422]. C 5.1 has `record-only` for such a result.
  - C 5.6 item 5 says that the check puts back each thing that it changed. A kill of the process tree, a hang or a
    failed restore can leave auto focus off. The notice `camera-focus-off` tells the person, when there is a report.
- **The kill of a hung detection waits behind the system rows of the new checks (3.10).** When the detection hit
  its limit with no stop, the run goes on to `_jpeg_encode_rate` (about 4 s in quick, 16 s in full) and the row
  `system:recording-space`, and kills the hung detection only at the end of the run. 2.4 allows this ("at the end of
  the run"). The wait loop of `run._jpeg_encode_rate` has no deadline check of its own.
- **The `log` fact of the session child (3.5.11, 3.10 item 9).** `session_host.FACTS` accepts a `log` fact only
  with a list of `str`. The pinned skellylogs has no `LogWindow`, so no test checks the type that
  `LogWindow.lines()` gives. Check it when the skellylogs pin moves: another type makes the fact `bad-output`.
