# Camera requests of 2026-11-20: exposure, one frame rate, USB link label

Status: proposed by an agent on 2026-11-20, then revised on the same day with the answers of the
user to its 14 questions (section 5). Revised again on the same day with the decisions G1 to G9 of
the user (section 5a): Auto now searches at each open. The decisions of the user are in
[ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md), which
supersedes [ADR-C4FZ](../decisions/entries/C4FZ-camera-requests.md) and keeps each item of C4FZ that
G1 to G9 do not change. The choices of the agent are in
[ADR-Y6F6](../decisions/entries/Y6F6-camera-request-choices.md) and
[ADR-4Z7T](../decisions/entries/4Z7T-choices-after-the-search-at-each-open.md). The user accepted them as a group on
2026-12-08 (Q1320). The answers of the user
on some choices of 4Z7T are in
[ADR-379P](../decisions/entries/379P-answers-on-the-choices-after-the-search-at-each-open.md)
(section 5b). [ADR-6QFG](../decisions/entries/6QFG-pause-in-the-ui-search-on-native-sources-and-restore-at-close.md)
supersedes 379P: it keeps H1 to H7 and adds K1 to K4 (section 5c).
This spec is the one definition of the exposure search (its algorithm, its states, its names and its
time limits), of the fall back to 30 fps (2.4) and of the USB link lookup (part 3).
`unix-capture.md` and `certify.md` point to it. This file holds the spec
text and the test list only. The user accepts them before any code is written. The changes of this
spec to [`windows-capture.md`](windows-capture.md) and [`recorder.md`](recorder.md) are applied in
those specs (1.10, 2.9, 3.7, 8.2) [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).

Note of 2026-12-08 (gain in the search and the focus and gain controls of the UI, step 3c,
[ADR-4RBJ](../decisions/entries/4RBJ-decisions-of-the-user-on-step-3c-focus-gain-and-the-opencv-stage.md),
[ADR-8KWZ](../decisions/entries/8KWZ-choices-of-the-step-3c-focus-and-gain-spec.md), proposed): section 1.3d is
new (gain in the search). Sections 1.3b, 1.5 and 1.8 are changed. The tests T-REQ-161 to T-REQ-187 are new (1.11).
The camera side of focus and gain is in [`windows-capture.md`](windows-capture.md) 11.5. A mark [8KWZ n] is item n
of ADR-8KWZ. A mark [AP5N n] is rule n of [ADR-AP5N](../decisions/entries/AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md), the answers of the user.

Note of 2026-12-09 (auto focus stays on at the open, [ADR-GXE9](../decisions/entries/GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md),
[ADR-T34V](../decisions/entries/T34V-choices-of-the-auto-focus-stays-on-spec.md), proposed): the row "Focus" of 1.8
shows "Auto" until the user moves the slider, and a button "Auto" gives the camera its own auto focus again. A mark
[T34V n] is item n of ADR-T34V. The changed parts are the focus items of 1.8 and the rows T-REQ-170, T-REQ-171,
T-REQ-173 and T-REQ-174 of 1.11; T-REQ-188 is new.

Note of 2026-12-09 (each setting applies at once, [ADR-1P9T](../decisions/entries/1P9T-decisions-of-the-user-each-camera-setting-applies-at-once-q1433-to-q1438.md),
[ADR-SW0V](../decisions/entries/SW0V-choices-of-the-apply-at-once-lane.md), proposed): sections 1.8a and 1.8b are new.
The focus items of 1.8 change. "Clear" becomes "Reset". A mark [U Q14nn] is a decision of the user in ADR-1P9T. A mark
[SW0V n] is item n of ADR-SW0V. The rows T-REQ-174 and T-REQ-121 of 1.11 change; T-REQ-189 to T-REQ-204 are new.
The marks [U Q1451], [U Q1453], [U Q1454] and [U Q1457] are decisions of the user in
[ADR-Z35A](../decisions/entries/Z35A-decisions-of-the-user-on-the-choices-of-the-apply-at-once-lane-q1451-to-q1457.md).

## 0. How to read this spec

Marks:

- **[En]**, **[Fn]**, **[Ln]**: decision n of the user on 2026-11-20 on exposure (E), the frame rate
  (F) and the USB link label (L) ([ADR-C4FZ](../decisions/entries/C4FZ-camera-requests.md)).
- **[Qn]**: the answer of the user to question n of the first draft, 2026-11-20 (section 5,
  [ADR-C4FZ](../decisions/entries/C4FZ-camera-requests.md)). It is a decision.
- [ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md) keeps
  each [En], [Fn], [Ln] and [Qn] with its ID, except these: E3 (the search runs only when the user
  asks), E5, the text of E7, Q3 and Q8. [Gn] changes them.
- **[Gn]**: decision n of the user of 2026-11-20, second set (section 5a,
  [ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md)).
- **[An]**: choice n of the agent (section 4). The user decides it.
- **[Bn]**: choice n of the agent after the decisions [Gn] (section 4,
  [ADR-4Z7T](../decisions/entries/4Z7T-choices-after-the-search-at-each-open.md)). The user decides
  it.
- **[Hn]**: answer n of the user on the choices [Bn], 2026-11-20 (section 5b,
  [ADR-379P](../decisions/entries/379P-answers-on-the-choices-after-the-search-at-each-open.md)).
  [ADR-6QFG](../decisions/entries/6QFG-pause-in-the-ui-search-on-native-sources-and-restore-at-close.md)
  keeps H1 to H7. K1 replaces H8.
- **[Kn]**: decision n of the user of 2026-11-20, third set (section 5c,
  [ADR-6QFG](../decisions/entries/6QFG-pause-in-the-ui-search-on-native-sources-and-restore-at-close.md)).
- **[ux x.y]**: section x.y of [`unix-capture.md`](unix-capture.md). **[cert x.y]**: section x.y of
  [`certify.md`](certify.md).
- **[UI 11-20]**: a decision of the user of 2026-11-20 on the UI, relayed by the supervisor, that
  this spec must agree with. [ADR-F2KY](../decisions/entries/F2KY-rulings-of-the-user-after-the-third-consistency-check.md) holds it, or cites the entry that holds it (section 6).
- **[U Qn]**: decision Qn of the user of 2026-12-01 on the tick-to-open choices ([ADR-0YV1](../decisions/entries/0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md)),
  and Q1088, Q1089 and Q1092 of 2026-12-01 and 2026-12-02 on the camera list and the boxes ([ADR-4SXX](../decisions/entries/4SXX-decisions-of-the-user-on-the-boxes-and-the-camera-list.md)).
- **[cap x.y]**: section x.y of [`windows-capture.md`](windows-capture.md). **[Dn]**, **[Un]**,
  **[Wn]**: the marks of that spec.
- **[M file]**: measured; the file holds the result. Each such file is on branch `dom/research` at
  commit 56d2b907d. It is not on this branch.
- **[sfn26 file]**: the file on the branch `sfn26` of the upstream repository, read on 2026-11-20.
- **[NV]**: not verified on a camera.

The tests have the IDs T-REQ-nn. The kinds are those of [cap 16.1], plus **ui-unit**: a test of a
pure TypeScript function that runs with `node --experimental-strip-types --test`, as the script
`test:recording-shutdown` of `skellycam-ui/package.json`. Step 1 adds the script `test:cameras`:
`node --experimental-strip-types --test "src/store/slices/**/*.test.ts"`. It runs each ui-unit test of
this spec and the existing `camera-labels.test.ts`, which runs nowhere today. The script also runs
`"src/components/ui-components/tests/unit/**/*.test.ts"` (T-REQ-106) [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). Step 1 also adds a CI
step `npm run test:cameras` to each job of `.github/workflows/player.yml` that runs
`npm run test:player:unit`, and adds `skellycam-ui/src/store/slices/**` and
`specs/camera-requests.md` to the paths of its `push` and `pull_request` triggers [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md). Its paths
also hold `skellycam-ui/src/components/camera-config-tree-view/**`, `ui-components/**`, `recording-info-panel/**`,
`framerate-viewer/**` (each under `skellycam-ui/src/components/`), `skellycam-ui/packages/style/**`,
`skellycam-ui/src/styles/**`, `skellycam-ui/src/layout/**` [ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md) item 8 and
`specs/player-legacy.md`, so that a change to a component of the ui-browser and
ui-unit tests runs them ([ADR-A716](../decisions/entries/A716-choices-of-the-first-ui-review-lane.md) item 4,
[ADR-B4CD](../decisions/entries/B4CD-choices-of-the-second-ui-review-lane-a.md) item 14). The root
`tsconfig.json` excludes the test folders `src/components/camera-config-tree-view/tests` and
`src/components/ui-components/tests`, as the other test folders; `tsconfig.tests.json` checks them [ADR-A716 item 5,
ADR-B4CD item 13]. **ui-manual** is a check that a person makes
in the running app. **ui-browser** is a Playwright test of a component in a page of the player harness
(`playwright.player.config.ts`, `npm run test:player:browser`). Its file is in `tests/browser/` of the
folder of the component. It uses fake cameras in the store and no server
[ADR-66VD](../decisions/entries/66VD-decisions-of-the-user-on-the-first-ui-review-findings.md). It sends no request
outside its harness: the page `camera-list` answers each server request with a fake answer, and the rule of
`specs/player.md` 12.1 fails a test that sends one more [ADR-8HHG](../decisions/entries/8HHG-no-request-outside-the-browser-test-harness.md). The harness page
`camera-list` copies the sidebar of the app: it mounts the real `CameraConfigSidebarPanel` in the panel group of
`BasePanelLayout.tsx` (panel sizes 24 and 60, the same classes) and the wrappers of `LeftSidePanelContent.tsx`, not
the whole app. A change of the panel sizes or of the wrappers in the app must also be made in the page. A test sets the
window size with `setViewportSize`, not with a window resize [ADR-A716 items 1, 2].

In the UI, each text that names a camera uses the form `Camera <list number> · <name>`
[UI 11-20]. The camera list and the tiles (the preview and the player) use the short form `Cam <list number> · <name>`
instead; the error texts and the recording panel keep the form `Camera <list number> · <name>` [U Q1368] [[ADR-WAD0](../decisions/entries/WAD0-decision-of-the-user-on-the-short-camera-label-on-the-tiles-q1368.md)]. The agent chose these other places for the long form; the owner can change them: the warnings, the frame rate legend and statistics view, the hover tooltips and the aria-labels of the tiles and of the list, and `data-camera-label` [agent Q1368]. The texts of the server name a camera by its ID, as today. Section 1.8 gives the rule
that joins the two.

This spec uses British spelling.

## 1. Part 1: exposure

### 1.1 The rule

- The UI and the API have two exposure modes: `MANUAL` and `AUTO` [E1].
- `MANUAL`: the camera uses the value of the config. It never searches [G1]. The unit stays log2 of
  seconds (-7 = 1/128 s) [D35].
- A route with no time unit (a macOS route whose `exposure_unit` is `ev`, `native` or `native-data`
  [ux 4.4.6]): `exposure` holds the step index 0 to 7, 0 the darkest and 7 the brightest. Manual then
  shows eight plain steps with no time label, for now (item 10 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)). A value below 0 in a request
  is a log2 value: the source sets the step `v + 12`, clamped to 0 to 7, and the config stores that
  step. The status reports `exposure_unit`, so that a client knows the scale [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).
- The `MANUAL` clamp: a `MANUAL` value above -5 becomes -5 (`MAX_MANUAL_EXPOSURE` of
  `camera_config.py`, applied in `CameraGroupManager.create_or_update_camera_group`; item 5 of
  [ADR-6T78](../decisions/entries/6T78-choices-of-the-sfn26-integration.md)). It applies only to a
  route whose unit is a time. Until step 7b no route without a time unit exists, so the clamp of the
  main process stays as it is. Step 7b moves the clamp into the source, which knows its route, and a
  step value 0 to 7 is then never clamped [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
  Each clamp gives the warning `exposure_clamped` of 1.5 in the response of the apply request and in
  the status of the camera [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md).
- `AUTO`: SkellyCam finds a manual value with the exposure search of 1.3. The search runs at each
  open of the camera, at a change of the frame rate and when the user asks (1.2) [G1]. Each search is
  one shot on the open stream. SkellyCam holds its value until the next search. The camera control
  stays in its manual setting at all times [E1, E3, G4].
- The auto exposure of the camera is never a mode. On a native source (Media Foundation, V4L2,
  AVFoundation), SkellyCam never turns it on, also not at the start-up [E1, Q1, K2].
- One exception: the restore of the controls at the close of a camera [ux 4.7] can turn the auto
  exposure of the camera on again. It is not a mode, because the camera is then closed [K4].
- Exception for now: on Linux and macOS, the OpenCV source leaves the exposure to the camera. This is
  an exception to the rule above [Q11], accepted for now as a known limit of the OpenCV path (item 9
  of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)). Section 1.7 gives the detail. The native sources of Linux and macOS search as on Windows [K2].
- A camera with no working exposure control has no mode: no `MANUAL` and no `AUTO` (1.9) [K3].
- The sfn26 label "Recommend" and the sfn26 `AUTO` (the auto exposure of the camera) go away [E1].
- The exposure of a camera never changes during a take [E3, G4]. Each request that changes it during
  a take is refused (1.5).
- A new camera starts in `AUTO` [G1]. Its first value is -7, the value of the open before its first
  search (1.3a) [A7]. This replaces the default `MANUAL` -7 of E5.

### 1.2 When the search runs

A camera in `AUTO` runs the search in these cases [G1]:

1. (a) At each open of the camera: a connect; a tick of the camera while cameras are open (1.8); a
   reopen for a change of size; "apply again" of a `failed` or `dead` camera ("Update Cameras"); the
   reopen of the fall back to 30 fps of 2.4. The search runs after the warm-up, in the gate (1.3b)
   [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md).
2. (b) When the user changes the frame rate. The camera reopens at the new rate, and the search runs
   before the rate check judges the camera (1.3b, 2.3).
3. (c) When the user asks, on the open stream:
   - The user presses the button "Auto-set exposure (all cameras)" [E4]. Each selected camera that
     streams goes to `AUTO`, and each one runs the search.
   - The user presses the link "Search again" in the settings of one camera [Q2]. That camera runs
     the search.
   - The user switches a camera that streams from `MANUAL` to `AUTO` (an apply request). That camera
     runs the search.

A camera in `MANUAL` never searches [G1]. The search itself never reopens a camera. These events do
not run it:

- an apply request with the same config (`AUTO` with `AUTO`), which has no effect [cap 8.3];
- a live change of another control;
- the read of the controls each second.

A switch to `AUTO` while the camera does not stream only changes the stored config. The next open
searches (a).

### 1.3 The search

The search replicates `recommend_exposure` of [sfn26 `skellycam/core/camera_group/tasks/recommend_exposure.py`],
with the guard of the frame rate [E2]:

1. The values are -12 to -5, in that order [E6]. On a route with no time unit (1.1), the values are
   the steps 0 to 7, in that order: the step k takes the place of the value k - 12. The offset of item
   4 is then one step down, and the result is a step.
   The search tries only the values that are in the exposure range of the camera, in the same order.
   The source reads the range before the first set of the open (`exposure_range()`, which gives
   `(min, max, step)` or None on each source; on Media Foundation
   `IAMCameraControl::GetRange`). A value that is not on the step grid of the range (min plus a multiple
   of the step) is left out. A source that gives no range gets each value, with the rule of item 6. Reason: each test camera
   is outside -12 (the C922, the C930e and the Kiyo Pro have -11 to -2; the generic camera has -7 to 3), and
   Media Foundation gives the value to the camera as it is: the set fails, or the camera clamps it [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md).
2. For each value:
   1. Set the value (a bounded call of [cap 6.6]).
   2. Wait for 10 delivered frames that arrived after the set call returned, as sfn26 [Q4].
      A known difference: the code of today (`camera_loop.py`) takes the 11th frame in phase 1, because the loop
      reads the reply of a set one frame late. A later lane decides (lane 3c-C2, 2026-12-08). The gain walk of 1.3d
      counts the frames that the loop took before it read the reply, so it takes the 10th frame.
   3. Brightness: the mean of all pixels of the decoded image of the 10th frame, as sfn26
      (`np.mean`, all channels). A JPEG frame is decoded for this one time. The image comes from the bytes that
      passed the JPEG check. A frame with error flags, or a frame that does not decode, gives no brightness: the
      next frame measures [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 16.
   4. Rate: the formula of [cap 10.1], `(s_b - s_a) / (t_b - t_a)`, from the 10th frame (a) to the
      40th delivered frame (b) after the set: 30 intervals [Q4].
   5. The value keeps the rate when the rate is not more than 3 % below the mode rate
      (`rate_check.is_slow` is false) [E7].
   6. Early decision, as [cap 10.2]: the value does not keep the rate as soon as frame `s_a + 30`
      cannot arrive in time: `now - t_a > 30 / (0.97 x r)`. The search then goes to the next value at
      once [A1].
   7. A borderline value is measured again one time before the search drops it (Q522 of the user,
      "re-measure a borderline value"). A value is borderline when it does not keep the rate (item 5
      or item 6) and its measured rate is not more than 10 % below the mode rate (`measured >= 0.90 x r`).
      The window then grows to 60 intervals from frame a, with no new set and no new frames to settle:
      the rate from frame a to frame `s_a + 60` decides, with the early decision of item 6 for 60
      frames (`now - t_a > 60 / (0.97 x r)`). The frame that ended the first window (frame b, the last
      frame before the deadline, or a frame that came after the deadline) stays in the longer window.
      The rate of the whole window is the `measured_fps` of the trial, and the rate of the first window
      is its `first_fps` (1.5). A miss of the longer window drops the value. The search logs each
      measurement again. Reason: on real cameras one trial read 28.1 fps at
      a value that kept 30 fps at the next open (the C922 at -7 in one of five opens; the Kiyo Pro at -8
      in four of five), so the chosen value changed between opens. 28.1 fps is the reading of the early
      decision when frame `s_a + 30` comes a little late (29 intervals in `30 / (0.97 x 30)` s). The
      margin of 10 %, the one repeat and the window of 60 intervals are choices that the user accepted on 2026-11-21
      [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md). The longer window keeps a value
      that holds 30 fps after one late frame, and it does not give a slow value a second chance: with
      the arrival jitter of T-REQ-80, a value at 29.0 fps is kept in 11.8 % of the runs, 11.3 % with no
      repeat (a second window that decides alone gave 23.8 %). A value whose window missed two frames
      (28.1 fps over 30 intervals, 29.0 fps over 60) is dropped.
3. The search measures the rate at each value. It does not assume that a shorter exposure gives a
   higher rate [E8]. Measured: in its 60 fps mode, the C922 gave 59.7 fps at -7, 29.7 fps at -8, -9
   and -10, and 56.5 fps at -6 [M `research/usb_cameras/docs/free_run_log_20261120.md` §9].
4. The choice: of the values that kept the rate, take the value whose brightness is nearest to 127.5.
   Then go one step darker (offset -1), as sfn26 and the old helper [E6]. The darker value must also
   have kept the rate, and it must be -12 or more. Else the search keeps the nearest value [Q5].
   Example (the C922 at 60 fps): only -7 kept the rate, so the result is -7, not -8.
5. "Add light" [E7, Q6]: when the brightness at the brightest value that kept the rate is below 64 of
   255, the result carries the flag `add_light`. The search still holds its result, and it still
   applies the offset of item 4. 64 is a starting value. A camera run in a dim room sets the limit
   (T-REQ-25).
6. The search fails in these cases. A failed search sets the old value and the old
   `exposure_found_at_fps` again [E6]. The mode stays `AUTO`: `AUTO` is the stored mode, also after a
   failed switch from `MANUAL` [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md):
   - no value of item 1 is in the range of the camera, or, with no range, no value could be set
     (`no-value-in-range`) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md);
   - with no range (a source that gives none, for example OpenCV): a value whose set returns an error
     or whose read-back differs is not a failure. The search skips it as not supported by the camera,
     logs it, lists it in `skipped` of its result, and goes on with the next value. With a range, such a
     set inside the range fails the search as below [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) (a choice of the supervisor);
   - no value kept the rate;
   - a set call returned an error, or its read-back differed from the value (with a range);
   - the last set (the result, or the held value again) gave no reply within the limit of a bounded call
     and 1 s (`set-failed`) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md);
   - the search took more than its limit of 20 s [A2];
   - the group closed the camera, or the camera was unselected. Then the camera closes, and the
     search sets no value: the restore of the close sets the controls [ux 4.7] (1.9).
7. A hang of a set call is a hang of [cap 6.6]: the camera fails or dies, and the process ends hard.
   A stall of 2 s is a stall of [cap 9.5]. The search then has no restore step.

   This replaces the restore of `_recommend` that came from sfn26 (`camera_loop.py`, about lines 298
   to 324; [ADR-EQY4](../decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md)). That
   code set back the read state, with `before.auto`, on each exception, also on `_Stop`. The new
   rule: a failed search sets the held value again as a manual value (item 6); a camera that closes
   gets no set from the search; no exposure call of the search or of an open has `auto=True`. Only the
   restore at the close may set `auto=True` [ux 4.7] [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
8. The search ends with the result value set. The config stores `exposure_mode: "AUTO"`,
   `exposure: <result>` and `exposure_found_at_fps: <the mode rate>` [E3] [A3].

The frames and the time:

- 10 frames to settle and a rate window of 30 frames are starting values. A camera run confirms them
  (T-REQ-23) [Q4]. [cap 10.5] gives the evidence for the rate: a skip of 3 or more frames with a
  window of 30 to 90 frames gave 0 false alarms in 119 changes and caught 31 of 31 slower ones.
- At 30 fps with no slow value: 8 values x 40 frames = 320 frames, about 10.7 s. At 60 fps: about
  5.3 s.
- The worst case at 30 fps, with each value slow at 15 fps: 10 frames take 0.67 s, and the early
  decision comes 1.03 s after `t_a`. That is 8 x 1.7 s = 13.6 s. The limit of 20 s holds it, with
  margin for the eight set calls (1 to 3 ms each [cap 6.8]).
- A measurement again (1.3 item 2.7) adds about 1.0 s at 30 fps (about 0.5 s at 60 fps) for each
  borderline value; a 15 fps value is not borderline, so the worst case above does not change.
  On the lab cameras a search of 7 values took about 16 s, so a search with more than about three
  borderline values can pass 20 s and fail with `timed-out`. The limit stays 20 s. A camera run
  records how often a value is measured again (T-REQ-23, T-REQ-26)
  [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md). If camera runs show searches
  that pass 20 s for this reason, the user decides a new limit
  [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md).

Who does what:

- The control thread does each set, because the loop thread never calls `set_controls` after the
  start-up [U16]. The loop thread takes the frames and measures. The two threads pass one value at a
  time. The read of the controls each second waits while the search runs [A4].
- Each set of the search gives a reply to the loop, also a set that fails with an error that is not a
  `CaptureFailure`. Only the reply of the last set (item 8), or the end of its bounded wait (item 6), ends the
  search. A late reply of an earlier set does not end it [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) items 16 and 19.
- The camera process writes the result of each search into its status: the key `held`, with the held fields
  (`HELD_FIELDS` of `camera_loop.py`) and the search count. The main process copies it into its config one time for
  each search (`adopt_search_results` of `camera_group.py`). The result goes to the main process only through the
  status [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 2.
- A live change that waits in the queue of the loop lands before a requested search starts. During a search, a live
  change sets no state and starts no check. It keeps its other fields (for example the rotation), and the search
  keeps its held fields [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) items 15 and 20.
- Each camera searches on its own, in its own process, at its own pace. sfn26 sets one value on all
  cameras at the same time and waits for all; this spec does not, because the cameras of one group
  can need different times for one value [A5].
- The loop takes frames only at the rounds of the gate. "The 10th delivered frame" is then the first
  taken frame whose `source_frame_number` is 10 or more after the set. The same applies to the 40th
  frame. The formula counts delivered frames, so the gate does not change the rate of a push source
  [cap 10.1]. A frame that arrived in time and waits at the gate gives no early decision (agent 88
  of [cap 10.2]). This holds only on a source that pushes its frames. On the OpenCV source the
  formula counts the frames that the loop took, so the gate and the waits of the other cameras lower
  the rate. There the search gives no rate verdict (1.3c) [cap 10.6]
  [ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md).

### 1.3a The held value

- The held value is `exposure` of a camera config in `AUTO`. The new config field
  `exposure_found_at_fps: float | None = None` tells where it came from [A3]:
  - a number: the mode rate at which a search found the value;
  - `None`: no search found a value yet.
- The search sets both fields. A switch to `MANUAL` sets `exposure_found_at_fps` to `None` and keeps
  `exposure` as the manual value.
- Where it is kept: in the config of the server while the group runs, and in the stored settings of
  the UI (the desired config of each camera). After each response that carries configs (the button,
  "Search again"), the UI copies `exposure` and `exposure_found_at_fps` of each camera in `AUTO` into
  its desired config [A6]. For a search at an open, no response carries the result: the UI copies
  it from the live state (1.3b) [H1, B14]. Thus the held value is kept across a close and across a
  restart of the app.
- At an open, a camera in `AUTO` sets its held value as a manual value at step 5 of [cap 9.1]. Then
  it searches after the warm-up (1.3b) [G1]. The held value is set inside the search values: the values of
  1.3 item 1 that are in the exposure range of the camera. A held value that is not one of them is set at
  the nearest of them. When the range has no search value, a held value outside the range is set at the
  nearest end of the range. The config stores the read-back value. Examples: a new camera (-7) on a camera
  whose range starts at -6 opens at -6, then searches -6 and -5 [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md).
  A held value of -1 on a camera with the range -11 to -2 opens at -5, not at -2: -2 is a 250 ms exposure
  (4 fps), and the warm-up fails (seen on a real camera) [ADR-QJH6](../decisions/entries/QJH6-choices-of-the-fix-lane.md).
- The held value is not a start point of the search: the search tries -12 to -5 in order [E6]. The
  held value has two uses [B2]:
  - the warm-up and the first frames of the preview are near the last result;
  - a failed search sets it again (1.3 item 6).
- A camera in `AUTO` with no held value (`exposure_found_at_fps` is `None`) opens at its `exposure`
  value: -7 for a new camera [A7]. Then it searches, as each camera in `AUTO` [G1]. Until a search
  finds a value, its row says "Auto: no value found yet" (1.8) [B9], but only after a search of the
  running group started on it or failed. Before that, for example for a camera that the user has not
  tried to open, the row shows the chip `E: auto` and no warning (Q1056 of
  [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)).
- A reopen of a running camera (size or rate) uses the held value of its current config, not the
  `exposure` of the request, so that an old value in a request cannot replace it [A8]. With [G1],
  this value is only the value at the open and the value after a failed search.
- A held value found at another rate: each change of the rate searches again at the new rate, before
  the rate check judges the camera (1.3b) [G1]. After each search that finds a value,
  `exposure_found_at_fps` is the mode rate. It differs from the mode rate only after a failed search
  at a new rate. The row then shows the chip of `exposure_search_failed` (1.8). The row text "Found
  at 30 fps: search again" of the earlier draft goes [B9].

### 1.3b The search at an open

The order of an open of a camera in `AUTO` [G1, G2, B1]:

1. `starting`: the steps 1 to 7 of [cap 9.1] with the held value set at step 5, and the 90 warm-up
   frames of [cap 9.2]. A camera in `AUTO` has no start-up rate check of [cap 10.1].
2. `waiting`: the warm-up is done. The camera waits for the other selected cameras [cap 9.4].
3. `adjusting`: when no selected camera is `starting`, the camera goes into the gate and runs the
   search of 1.3 on its open stream. All cameras that open together search at the same time [G2].
   The preview shows [G2].
4. `checking`: the search has set its result, or the held value again after a failure. The check of
   [cap 10.2] judges the camera. This is the rate check of (b) in 1.2: it judges the value that the
   search found.
5. `ready` or `too_slow`, as after a live change.

A camera in `MANUAL` keeps the order of [cap 9.1] and its start-up rate check of [cap 10.1]: it goes
from `waiting` to `ready`.

Why: a camera in `starting` has no preview and is not in the gate [cap 8.1]. A start-up rate check at
the held value would judge the camera before the search, and fail it (stage `rate check`, closed)
before the search can find a value that keeps the rate [B1].

The limits [B3]:

- For a camera in `AUTO`, the ready limit of 15 s of [cap 9.3] counts from the open to the end of the
  warm-up.
- The search keeps its own limit of 20 s from its first set (1.3 item 6) [A2].
- The check after the search has the early decision of [cap 10.2].
- The apply request does not wait for the search (below) [H1]. It answers when each camera in `AUTO`
  is `adjusting`, `ready`, `too_slow`, `failed` or `dead`, and each other camera is in a state of
  `SETTLED_STATES` (`camera_status.py`), as today. Today the wait ends at `waiting`; for a camera in
  `AUTO` it now goes on until the camera is `adjusting`, which comes when no selected camera is
  `starting` [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md). That is about 1 s to open and 3 s of warm-up at 30 fps, so about 4 s for one
  camera. With more cameras it is longer: certify measured 5.8 s for three cameras [cert 4.7].
- Each wait of the main process uses `PARENT_WAIT_LIMIT_S` (30 s, `camera_group.py`): the wait of
  the apply above and the waits of the reopen of the fall back of 2.4, which waits as an apply. A camera
  process that gives no answer in that time is `failed` by `_give_up`, as today [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
  The wait of the endpoint of 1.5 for the end of each search uses `SEARCH_WAIT_LIMIT_S` (40 s: the search
  limit of 20 s, `GAIN_LIMIT_S` of 5 s of 1.3d, two bounded set calls of 5 s and 5 s of margin) [8KWZ 19, ADR-NXJ2](../decisions/entries/NXJ2-decisions-of-the-user-of-2026-12-09-q1370-to-q1381.md). At that limit, a
  camera whose process is alive and still `adjusting` is not marked `failed`; its result comes through the live
  status [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md). A camera whose search has not ended and that is not `adjusting` at that limit is
  `failed`, with the reason `no answer from the camera process in 40 s`. "Apply again" (`reset_for_start`) clears
  `search_requested` (1.5) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 17, with the limit of 40 s of [8KWZ 19, ADR-NXJ2] in place of its 35 s.
- A client that waits for the end of a search waits until no camera is `adjusting` or `checking`. It
  must allow 25 s from the apply response, at 30 fps and at 60 fps: the search limit of 20 s holds at
  each rate, and the check takes about 2.5 s at 30 fps and 1.3 s at 60 fps. The clock starts at the
  response, because the warm-up (about 4 s, up to 15 s) comes before the response [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md).
  (Step 3c, 2026-12-08.) With the gain phase of 1.3d, the client must allow 30 s.
- After a fall back of 2.4 that a search starts, the client must allow 45 s more from the time when
  the live state first holds the `rate_fallback` item: the ready limit of 15 s of the reopen at 30 fps,
  then 25 s for the search and its check, with margin. A usual fall back takes about 18 s (2.4).
  (Step 3c, 2026-12-08.) With the gain phase of 1.3d, the client must allow 50 s more.
- The search and the check then take, for each camera at 30 fps, about 10.7 s and 2.5 s. Thus a
  record start can come about 17 s after the apply. The worst case: 15 s, then 20 s, then about 3 s,
  so about 38 s. At 60 fps: about 1 s, 1.5 s, 5.3 s and 1.3 s, so about 9 s. The cameras of one apply
  search at the same time, so the group takes about as long as its slowest camera.

What a client sees [H1]:

- An apply request, or another request that opens cameras, does not wait for the searches. It
  answers when each camera is open and streaming. Each camera in `AUTO` is then `adjusting` (or
  already `ready` or `too_slow`, or `failed` or `dead`), by the wait rule above. Its config in the response holds the value of the open (the held value, or -7) and its
  old `exposure_found_at_fps`.
- The found values and the warnings arrive through the live status: the `app_state` message of the
  websocket, which the server sends each second when the state changes. The state holds `configs`
  and the status of each camera (`state`, `exposure_search`, `warnings`).
- During the search, the status of the camera has `state: "adjusting"` and
  `exposure_search.state: "running"` (1.5). The preview of each camera shows [G2].
- When `exposure_search.state` of a camera becomes `"done"`, the UI copies `exposure` and
  `exposure_found_at_fps` of that camera from `configs` of the state into its stored settings [B14].
  This replaces [A6] for a search that a response does not carry.
- A client with no websocket reads the same state from the new route `GET /camera/group/state`
  (1.5) [B15]. It reads it again until no camera is `adjusting` or `checking`.
- A recording cannot start until each camera has left `adjusting` [H1, G2]: a record start gets
  HTTP 409 until each camera is `ready` [cap 8.3]. The UI disables the record button while a camera
  is `adjusting`, with the tooltip "Setting exposure…" (1.8) [B14].

The other cameras [H2]:

- Only a camera that opens searches. When a tick adds a camera (1.8), "Update Cameras" retries a
  camera, or an apply reopens a camera for a changed size, only that camera searches. The other cameras
  get no set call. They keep running with their state, their values and their preview. A camera that was
  never in the running group joins it through a spare place, with no reopen of the others [cap 11.3]
  (must 6 and Q1055 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)). With no spare place left, the UI closes each camera and opens
  the selected cameras again, so each camera searches (1.8).
- The new camera joins the gate in `adjusting`. Thus at a value at which it is slow, it slows the
  rounds of the gate and the preview of each camera, for about 1 s for each slow value [E9].
- A record start waits for it: HTTP 409 until it is `ready` [G2].

A failed search at an open [H3]:

- The search sets the previous value again (the held value, or -7 with no held value), and the
  warning `exposure_search_failed` comes (1.5). `exposure_found_at_fps` keeps its old value. The
  camera keeps running. Then the check of [cap 10.2] judges the camera: `ready` or `too_slow`.
- A search that finds too little light holds its result with the flag `add_light` (1.3 item 5)
  [Q6]. The check then judges the result.
- A search never makes a camera `failed` [H3]. A camera that is `too_slow` keeps its preview and
  counts as streaming (Q10 of [ADR-VYS7](../decisions/entries/VYS7-answers-of-the-user-to-the-step-4b-spec-and-go-ahead-for-its-tests.md)). Its row shows the text of 1.5a.
- A hang, a stall or a removed device during the search: 1.3 item 7.

Pause [K1]:

- The pause is a display freeze in the UI only: the pause button, the menu item and Shift+Space
  freeze the image on the screen. It works at all times, also while a camera is `adjusting` and
  during a recording. It sends no request, and it does not touch the cameras [K1].
- Thus a search goes on while the display is frozen, and it ends as usual.
- The public pause route `PUT /camera/group/all/pause` (and the older
  `GET /camera/group/all/pause_unpause`) is removed [K1] ([ADR-V8RS](../decisions/entries/V8RS-pause-freezes-the-ui-display-only.md)). The internal pause that the record start
  uses stays [cap 9.4].

### 1.3c The search on a source that does not count delivered frames

The rules of this section come from Q1043 of
[ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md). They apply
to a source whose `counts_delivered_frames` is false: today the OpenCV source of Windows, the one OpenCV source
that searches (1.7) [cap 10.6].

- The search runs as in 1.3: the same values, sets, 10 frames to settle, brightness of the 10th frame, window of
  30 intervals and early decision of item 2.6. The early decision only ends the window, so the time limits of 1.3
  stay.
- Each value that the camera sets keeps the rate: `kept_rate` is true, whatever its measured rate. No value is
  measured again (item 2.7 does not apply), so `first_fps` is null. `measured_fps` is the rate of the window, or of
  the early decision.
- Each value logs one line at level INFO: `The exposure search measures <value>: <rate> fps at <mode rate> fps;
  no rate verdict on this source`, with `<rate>` to two decimals and `<mode rate>` in the form `%g`. A value
  whose window is outside the 3 % limit also logs the line of [cap 10.7].
- The choice is item 4 over all values that the camera set: the value nearest to 127.5, then one step darker
  when that value is also in the list and in the range. `add_light` is false, and the warning `add_light` never
  comes.
- The reason `no-value-kept-rate` cannot come. The other failures of item 6 stay (`set-failed`,
  `readback-differs`, `timed-out`, `no-value-in-range`, `camera-closed`), with the warning
  `exposure_search_failed` and the held value set again.
- After the search, the check of [cap 10.2] gives no verdict: the camera goes from `checking` to `ready`
  [cap 10.6].
- The row of the camera (1.8) shows the chip `E:<value> auto`. It never shows "Add light" or the text of 1.5a on
  this source. It can show `No working exposure found at <mode rate>fps - Try adding more light` for a failure above
  [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md).
- A value at which the camera is really slow can be chosen, for example the Kiyo Pro at -6 (28.7 fps in
  [cap 10.5]). No text tells it on this source. The Captured rate of the frame rate viewer shows the rate of
  the group. This follows from Q1043 (no exposure rejected for rate). The user accepted this consequence on
  2026-12-01 (Q1065, item 4 of [ADR-XJB0](../decisions/entries/XJB0-choices-of-the-slow-flag-lane.md)) and asked for a certify test of it on macOS and Linux.

### 1.3d Gain in the search (step 3c item 2)

Added on 2026-12-08. The user said: "Gain controls in the UI implemented and included in the auto-exposure method"
([ADR-4RBJ](../decisions/entries/4RBJ-decisions-of-the-user-on-step-3c-focus-gain-and-the-opencv-stage.md) rule 4).
The details are choices of the agent that the user accepted (Q1465, [ADR-YJB5](../decisions/entries/YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)): a mark [8KWZ n] is item n of
[ADR-8KWZ](../decisions/entries/8KWZ-choices-of-the-step-3c-focus-and-gain-spec.md), and [AP5N n] is rule n of
[ADR-AP5N](../decisions/entries/AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md), an answer of the user. The gain field, the camera's own auto gain and the live gain change are in
[cap 11.5.5].

A camera with a gain control is a camera whose read gives gain present, whose source gives a gain range
(`control_ranges()`, [cap 11.5.1]) and whose source takes the gain writes (`takes_focus_gain`, [cap 11.5.1]). Each other camera keeps the search of 1.3 with no change: the same sets, the
same frames, the same choice, the same `add_light` and the same failures [8KWZ 18]. A gain range whose maximum is
below its minimum, or whose step is 0 or less, gives no gain control. This is not an error [8KWZ 38].

The search of a camera with a gain control:

1. **The gain floor.** The search keeps `gain_before`, the gain of the last read of the controls (`controls_state`
   of `camera_loop.py`, new after each open, each set of the search, each live change and each read of 1 s), a
   choice of the agent (lane 3c-C2). Before the
   first exposure value, the search sets the gain to the low end of its range
   (`gain_min`) as a manual value, in one set of its own on the control thread. Thus each exposure trial
   measures the light at the lowest gain. The limit of 20 s of 1.3 item 6 starts at this set [8KWZ 19].
2. **Phase 1: exposure.** Items 1 to 4, 6 and 7 of 1.3, with no change. The result is the chosen exposure. Its
   trial gives `b_e`, the brightness at the chosen exposure and `gain_min`. Item 5 (`add_light`) moves to item 6
   below.
3. **Phase 2: the gain walk.** It runs only when phase 1 found a value (state `done`) and the condition
   `walk_gain` holds. `GAIN_TARGET` is 127.5, the target of 1.3 item 4, a starting value that T-CAP-288 confirms.
   - `walk_gain` is "the brightness of the longest kept value is below `ADD_LIGHT_BELOW` (64)", the condition of
     `add_light` of today (1.3 item 5) [AP5N 11]. In all other light the gain stays at `gain_min`. Reason:
     `choose()` (`exposure_search.py`) takes one value darker than the value nearest to the target (`OFFSET` -1,
     [E6]), so a walk at each `b_e` below `GAIN_TARGET` would raise the gain on almost each camera in normal light.
   - The cap: `gain_cap = gain_min + GAIN_CAP_SHARE x (gain_max - gain_min)`, rounded down to the step grid of
     the range. `GAIN_CAP_SHARE` is 0.5, a starting value that T-CAP-288 sets. It limits the noise of the image
     [AP5N 5].
   - The values: for k = 1 to 8, `gain_min + k x (gain_cap - gain_min) / 8`, each rounded to the nearest value
     of the step grid, with repeats removed, in rising order. A value at an exact half rounds up [8KWZ 38].
   - Each set of phase 2 holds the chosen exposure and the gain in one call. Reason: after phase 1 the camera is
     at the last exposure that the search tried, not at the chosen exposure [8KWZ 38].
   - For each value: set the gain (a bounded call of [cap 6.6]), wait for the 10th delivered frame that arrived
     after the set returned (1.3 item 2.2), and take its brightness (1.3 item 2.3). There is no rate window: a
     gain change does not change the exposure time. The check of [cap 10.2] after the search judges the rate,
     as today. [NV] that a gain change does not change the rate of a test camera: T-CAP-78.
   - The walk stops at the first value whose brightness is `GAIN_TARGET` or more. The chosen gain is the gain of
     that value or of the value before it (`gain_min` with `b_e` for the first value), whichever brightness is
     nearer to `GAIN_TARGET`. On a tie, the lower gain wins. Example: 119.5 at gain 95 and 135.5 at gain 111 give
     gain 95.
   - When no value reaches `GAIN_TARGET`, the chosen gain is `gain_cap`.
4. When phase 2 does not run because `walk_gain` is false, the chosen gain is `gain_min`.
5. **The end.** The last set of the search (1.3 item 8) sets the chosen exposure and the chosen gain in one
   call. The config stores `exposure_mode: "AUTO"`, `exposure`, `gain` and `exposure_found_at_fps`.
   When the read-back of that set gives the chosen exposure but another gain, the search keeps its exposure
   result, `gain_reason` is `readback-differs`, the warning `gain_search_failed` comes, and the config stores the
   gain of the read-back [8KWZ 32].
6. **`add_light`.** For a camera with a gain control whose phase 2 ran, the flag is true when the brightness at
   the chosen exposure and the chosen gain is below `ADD_LIGHT_BELOW` (64). With no phase 2, the flag follows the
   rule of today (1.3 item 5, the brightness of the longest kept value, `choose()` of `exposure_search.py`), so it
   is false whenever `walk_gain` is false: `b_e` alone never sets it.
   After a failed phase 2 (item 8), the flag is the flag of phase 1 [8KWZ 38].
   The text of the warning stays the text of 1.5.
7. **Time.** Phase 2 has its own limit `GAIN_LIMIT_S`, 5 s from its first set. At 30 fps, 8 values of 10 frames
   take about 2.7 s; at 60 fps about 1.3 s. A whole search can now take 25 s: the limits of 1.3b change with
   it (the client waits 30 s, `SEARCH_WAIT_LIMIT_S` is 40 s, the fall back adds 50 s).
8. **Failures.**
   - The set of the gain floor returns an error, or its read-back differs: the search goes on with no gain walk,
     and the warning `gain_search_failed` comes. The result has `gain` null. The last set of the search holds
     `gain_before` with the exposure: the result, or the held exposure after a failure. Reason: a failed set can
     have changed the gain [8KWZ 38].
   - A set of phase 2 returns an error, its read-back differs, or phase 2 passes `GAIN_LIMIT_S`: the search keeps
     its exposure result, and its last set sets the chosen exposure with `gain_min`. The warning
     `gain_search_failed` comes. `exposure_search.state` stays `done`, and `gain_reason` names the failure.
   - Phase 1 fails (a reason of 1.3 item 6, also `timed-out`), or the last set fails: the search sets the held
     exposure and `gain_before` (item 1), with the warning `exposure_search_failed`, so that the camera is not left
     at the gain floor [8KWZ 26]. Phase 2 does not run. `gain_before` is the held gain when the open set it.
   - A phase 2 failure keeps `gain_min`, not `gain_before`: the exposure of phase 1 was chosen at `gain_min`.
   - The set of the held values fails too (an error, or a read-back that differs): the search ends, with no
     retry. After a read-back, the config and the status hold the exposure and the gain of the read-back, and the
     text names them. After an error no read follows, so the code does not know the values: the config keeps the
     held values, which the next open sets, and the text says that the camera did not confirm them. The texts are
     in 1.5. The agent proposed these rules (lane 3c-C2). The user decided them: no retry, the values of the
     read-back after a read-back, and the held values with the text "did not confirm" after an error [U Q1371,
     [ADR-NXJ2](../decisions/entries/NXJ2-decisions-of-the-user-of-2026-12-09-q1370-to-q1381.md) item 2].
   - The config stores the gain that the last set holds: `gain_before` when there is no gain result. The
     warning `gain_search_failed` comes also after item 5 (lane 3c-C2).
   - A hang of a set: 1.3 item 7 ([cap 6.6]).
9. **The held values** (1.3a). `exposure` and `gain` are held together. `HELD_FIELDS` of `camera_loop.py` gets
   `gain`. An open in `AUTO` sets the held gain as a manual value at step 5 of [cap 9.1], after the held
   exposure. The config stores the read-back gain at each open [cap 11.5.5], so a held gain is `None` only before
   the first open; the open then leaves the gain as it finds it. A
   held gain outside the range, or off its grid, is set at the nearest value of the grid. A reopen for a size or
   rate change uses the held gain of the current config, as for the exposure [A8]. In `AUTO` each open searches
   (1.3b), also a reopen: the gain floor and the gain walk of that search are writes of the search, not a restore
   or a write of a kept value, so rule 14 of [ADR-AP5N](../decisions/entries/AP5N-decisions-of-the-user-on-focus-and-gain-of-step-3c-q1244-to-q1260.md) (a reopen keeps focus and gain)
   does not stop them.
10. **`MANUAL`.** No search. The exposure and the gain are the values of the config [cap 11.5.5]. A switch from
    `AUTO` to `MANUAL` keeps `exposure` and `gain` as the manual values.
11. **60 fps.** A gain change does not change the exposure time, so the rate guard of phase 1 (1.3 item 2.5) and
    the fall back of 2.4 do not change. The research of the user: 60 fps needs an exposure of 1/60 s or shorter,
    and low light compensation and HDR drop a camera to 30 fps. Thus at 60 fps phase 1 keeps only short
    exposures, and phase 2 makes the image brighter with gain. The search never turns on low light
    compensation or HDR. The text of `rate_fallback` keeps its form (2.4a item 4): it names the exposure only.
12. **The OpenCV source.** No gain in the search: the OpenCV source sets no gain in step 3c [cap 11.5.7]. 1.3c
    does not change. A source with no rate verdict (1.3c) gets no gain floor and no gain walk, also when it gives a
    gain range [8KWZ 38].
13. **The UI texts.** The tile text "Auto setting exposure..." (1.8) and the row text "Setting exposure…" stay
    for both phases. No new state: both phases are `adjusting`.
14. **For the loop.** The control thread applies a set of the search that holds the gain in one call: the exposure
    first, then the gain. It reads back both. The loop compares only the controls that it sent: a read-back with
    more controls is not a failure. Each call of `take_pending` gives the time, because the first set starts the
    limit of 20 s and the first set of phase 2 starts `GAIN_LIMIT_S`.

### 1.4 States and the other cameras

- The searching camera stays in the gate, with its preview. The other cameras keep streaming, with
  their preview. The gate still waits for each camera [E9]. Thus a value at which one camera is slow
  also slows the rounds of the gate, and the preview of each camera, for that value (about 1 s).
- A new state `adjusting` holds a camera while its search runs [Q7, G2]: preview yes, in the gate
  yes, as `ready`. A recording cannot start until each camera is done [G2], and a changed config of
  that camera is refused (HTTP 409).
- At an open, all cameras in `AUTO` that open together search at the same time (1.3b) [G2].
- After the search, the camera sets its result value. Its state goes to `checking`, and the check of
  [cap 10.2] decides `ready` or `too_slow`, as after a live change.
- A `too_slow` camera keeps its tile and counts as streaming (Q10 of [ADR-VYS7](../decisions/entries/VYS7-answers-of-the-user-to-the-step-4b-spec-and-go-ahead-for-its-tests.md)). This agrees with
  [cap 8.1] (`too_slow`: preview yes, in the gate yes).
- Code: `STATES` and `GATE_STATES` of `camera_status.py` have no `adjusting` today. Step 3 adds it to
  both, and not to `SETTLED_STATES`.
- Known weak point: the OpenCV source is a pull source. Its `source_frame_number` counts only the
  frames that the loop grabs. Thus with the OpenCV source (the temporary source of [cap 14.2] on
  Windows), a slow camera of the group can make the measured rate of another camera low, and that
  camera then does not keep a value that it can keep. The Media Foundation source does not have this
  fault. The OpenCV source on Windows goes at the end of phase 3 [D8].

### 1.5 API

Config:

- `CameraConfig.exposure_mode`: `"MANUAL"` or `"AUTO"`. A request with `"RECOMMEND"` is read as
  `"AUTO"`, so that old saved configs keep working. Thus it searches at the open [G6]. Each other
  value gets HTTP 422.
- The default of `CameraConfig()` is `exposure_mode: "AUTO"`, `exposure: -7` and
  `exposure_found_at_fps: None` [G1, H7]. A consumer that sends no mode (freemocap) then gets the
  search at each open. It sends `MANUAL` to keep its value.
- `exposure`: for `MANUAL` the value to set. For `AUTO` the held value (1.3a).
- `exposure_found_at_fps`: 1.3a. The name is a decision [G5].
- `same_config` (`camera_group.py`) compares the configs with `CameraConfig.__eq__` over all fields.
  It ignores `exposure_found_at_fps`, `camera_index` and `camera_name`: a request that differs only
  in them is the same config (no effect on the camera, not refused in a state of [cap 8.3]). An
  accepted request still stores the `camera_index` and `camera_name` of the request [H6] [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).

New endpoint. Its path is a decision [G5]. Its body, its response and its codes are [A11]:

```
POST /camera/group/exposure/auto
```

- With no body, it applies to each selected camera of the group (the button). The body
  `{"camera_ids": ["a1b2"]}` limits it to those cameras ("Search again"). A camera ID that is not
  selected gets HTTP 422.
- It sets each camera to `AUTO` and runs the search on each, at the same time. It returns when each
  search has ended, and it waits at most `SEARCH_WAIT_LIMIT_S` (40 s) for that (1.3b) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md).
- The endpoint asks each camera for its search with the shared flag `CameraStatus.search_requested`. The camera
  process clears the flag when it takes the request, also when it starts no search. The loop starts no requested
  search, and no search for a switch to `AUTO`, while the camera is paused or has a take writer. While the flag is
  set, a record start counts the camera as `adjusting` (HTTP 409), and an apply request that changes the config of
  the camera gets HTTP 409 [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) items 3, 14 and 20.
- Response 200:

  ```json
  {"camera_configs": {"a1b2": {"exposure_mode": "AUTO", "exposure": -8, "exposure_found_at_fps": 30.0, "...": "..."}},
   "results": {"a1b2": {"state": "done", "chosen": -8, "add_light": false, "reason": null,
                        "trials": [{"value": -12, "brightness": 22.4, "measured_fps": 30.01, "kept_rate": true,
                                    "first_fps": null}]}},
   "camera_failures": {},
   "warnings": []}
  ```

- Each trial has `value`, `brightness`, `measured_fps`, `kept_rate` and `first_fps`: the rate of the
  first window of a value that the search measured again (1.3 item 2.7), else null. The status
  `exposure_search` has the same trials [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md).
- (Step 3c, 2026-12-08, 1.3d.) Each result also has `gain` (the chosen gain, or null), `gain_trials` (a list of
  `{"gain": <value>, "brightness": <mean>}` in the order of the walk) and `gain_reason` (null, or `set-failed`,
  `readback-differs` or `timed-out` for a failed gain phase). For a camera with no gain control they are null, `[]`
  and null. A failed gain floor gives `gain_reason` `set-failed` or `readback-differs` and `gain` null [8KWZ 21].
- The response also holds the list `not_streaming`: the cameras of the request (with no body, each selected
  camera) that are not `ready`, `too_slow` or `checking`. A camera that the endpoint skips by 1.7 (the OpenCV
  source) or by 1.9 (no manual exposure) is not in this list [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 1.
- The `warnings` of the response hold the warnings of the search of each searched camera: `add_light`,
  `exposure_search_failed` and `gain_search_failed` (`SEARCH_WARNINGS` of `camera_loop.py`, lane 3c-C2).
- HTTP 409: no camera group runs; a recording runs [D36]; a search runs; a camera is `starting`,
  `waiting` or `adjusting`. The detail names each camera and its state [cap 8.3]. The 409 applies when any
  selected camera of the group is `starting`, `waiting` or `adjusting`, also a camera that the body does not name
  [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 6. The endpoint and an apply request also get HTTP 409 while a record start, a stop or an error
  end holds the lock of the take (`take_busy` of `camera_group.py`) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 14.
- A camera in `checking` is allowed: its check stops, and the search starts [A11].
- HTTP 422 for a camera whose source is OpenCV on Linux or macOS: `the exposure search does not run
  on the OpenCV source of this system` (1.7) [K2]. On Windows, the temporary OpenCV source searches
  (1.7). A camera with no working exposure control is not searched, and it gets no
  422: the warning `no_manual_exposure` names it (1.9) [K3].
  The camera process writes `searches` into its status (false on such an OpenCV source), and the endpoint reads it.
  The button gives this 422 only when each camera of the request is on such an OpenCV source; else it skips those cameras (1.7).
  "Search again" gives it when it names such a camera [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 5.
- `CameraGroupManager.search_exposure(camera_ids=None)` does the work of the endpoint, and it
  returns the same response. A program that runs the manager in its own process (certify) calls it
  with `await` [B18].
- The switch from `MANUAL` to `AUTO` in an apply request runs the same search for that camera. Its
  result arrives in the status `warnings` and `exposure_search` of the live state [H1].
- An apply request that opens a camera in `AUTO` runs the search at the open. It does not wait for
  the search: it answers when the cameras are open and streaming, and the result arrives through the
  live status (1.3b) [G1, H1]. The same holds for an apply that switches a camera that streams from
  `MANUAL` to `AUTO`: its response has the camera in `adjusting`. Until the search ends, the camera holds
  `exposure_mode` `AUTO` with the manual value as its held value [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 9.
- New route `GET /camera/group/state` [B15]: it returns `CameraGroupManager.to_state_dict()`, the
  object that the `app_state` message of the websocket sends as `state` (`camera_groups`, with
  `id`, `configs`, `cameras`, `alive`, `recording_in_progress` and the fields of [recorder.md](recorder.md)
  8.4 of each group). `alive` is true while the group runs and at least one selected camera lives: its
  camera process runs, and it is not `failed` or `dead`, not closing and not closed. Thus a group whose
  other cameras still record when one camera dies stays `alive`. The UI reads no field `alive`; it is
  not a filter for the tiles ([preview-4b.md](preview-4b.md) 4.5) [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md).
  A client with no websocket reads the result of a search there (1.3b). The state
  has no field `paused`: [ADR-V8RS](../decisions/entries/V8RS-pause-freezes-the-ui-display-only.md) removed it, and `CameraGroupState` has none. The display freeze
  of the UI is not in the state [K1].

Status ([cap 8.4]) adds `exposure_search` (the name is a decision [G5]): null before the first
search, else the `results` object of one camera above. `"state"` is `"running"`, `"done"` or
`"failed"`. It also has `count`: the number of searches that the camera started since the group
started (1 after the search at its first open). The main process keeps it for each camera ID for the
life of the group [B20] (changed on 2026-11-20, [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md)). A reopen for a size or rate change runs
inside the same camera process (`CameraLoop._reopen`); only "apply again" starts a new camera
process [cap 8.2]. Both keep the count. The store [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md): the shared counter `search_count`
(`multiprocessing.Value("q", 0)`) of `CameraStatus`, which the main process creates with the status.
The camera process adds one at the start of each search. `reset_for_start` does not clear it, and the
status of an unselected camera is kept (`removed_statuses` of `camera_manager.py`), so a reselect
keeps it too. A new group starts at 0. A client counts the searches with it.

`reason` of `exposure_search` has a fixed vocabulary [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md): `null` (the search found a value), or,
with `state` `"failed"`, one of `no-value-in-range` (no value of 1.3 item 1 is in the exposure range of
the camera) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md), `no-value-kept-rate` (no value kept the rate; at 60 fps this value
starts the fall back of 2.4), `set-failed` (a set call returned an error), `readback-differs` (the
read-back differed from the value), `timed-out` (the limit of 20 s from the first set) and `camera-closed`
(the group closed the camera, it was unselected, or a reopen for a change of the size, the rate, `capture_fourcc` or `bgr_ring` (`needs_reopen`) ended the search). A camera that fails or dies during its search gives
its failure code ([ux 4.6.3]) as the reason [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md).

Warnings ([cap 11.3] form: `kind`, `camera_ids`, `text`, `control`). The kinds `add_light` and
`exposure_search_failed` are a decision [G5]. Their texts are [A11]. They are not texts of a slow
camera, so they stay [H5]:

- `add_light`, control `exposure`:
  `Camera a1b2: add light. At 30 fps the brightest exposure that keeps the rate is -6, and the image is too dark (mean 41 of 255).`
- `exposure_search_failed`, control `exposure`:
  `Camera a1b2: the exposure search failed: no exposure from -12 to -5 keeps 30 fps. The exposure is -7 again.`
- `no_manual_exposure`, control `exposure` [K3]:
  `Camera a1b2 has no manual exposure. SkellyCam does not set its exposure.` The kind is a decision
  [K3]. The text is [B21]. Certify records the same case with its reason code `no-manual-exposure`.
- `exposure_clamped`, control `exposure` (1.1):
  `Camera a1b2: manual exposure -2 is above the limit -5. The exposure is -5.` The kind and the text
  are choices that the user accepted on 2026-11-21 [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md).
- `gain_search_failed`, control `gain` (step 3c, 1.3d) [8KWZ 21]:
  `Camera a1b2: the gain search failed: the camera refused the set of exposure -9 and gain 64 (<error text>). The
  gain is 0.` The set names each control that it holds: `the camera refused the set of gain 0 (<error text>)` for
  the gain floor. The other details are `gain 64 read back as 60` and `it took more than 5 s`. The last number is
  the gain that the camera has after the last set of the search: `gain_min` after a failed phase 2, `gain_before`
  after a failed gain floor, and the gain of the read-back after 1.3d item 5 [8KWZ 38].
- `control_change_failed`, control `focus` or `gain` (step 3c, [cap 11.5.2] item 6, 11.5.4, 11.5.5): the texts of
  [cap 11.5]. A live change of exposure keeps its item of [cap 11.2] in the response only.
- `control_value_clamped`, control `focus` or `gain` (step 3c, [cap 11.5.4], [AP5N 15]):
  `Camera a1b2: focus 300 is outside the range 0 to 250. SkellyCam set 250.` It has the lifetime of
  `control_change_failed`.

The text of `exposure_search_failed` names the reason: `no exposure from -12 to -5 is in the range of
the camera (-4 to 3)` or `no exposure from -12 to -5 could be set on the camera` (`no-value-in-range`) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md), `no exposure from -11 to -5 keeps 30 fps` with the first and
the last value that the search tried (`no-value-kept-rate`), `the camera refused exposure -9 (<error text>)` (`set-failed`), `exposure -9
read back as -8` (`readback-differs`), `it took more than 20 s` (`timed-out`). When the set of the held values
fails too (1.3d item 8), the detail adds `; then <the failure of that set>`, and the last sentence names the values
of the read-back, `The exposure is -8 and the gain is 0.`, or after an error says `The camera did not confirm
exposure -8 and gain 20.` (lane 3c-C2). `camera-closed` gives
no warning, because the camera closes [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).

The search response carries them. For a search that an apply starts, the live state carries them
[H1].

The owners and the lifetimes of the status `warnings` [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md):

- The camera process owns `add_light`, `exposure_search_failed` and `no_manual_exposure`. It writes
  them into a new array `CameraStatus.camera_warnings`. (Step 3c, 2026-12-08.) It also owns `gain_search_failed`,
  which has the lifetime of `exposure_search_failed`, and `control_change_failed` and `control_value_clamped` of focus or gain, which clear at
  the next open and at the next change of that control that succeeds [8KWZ 21]. `add_light` and `exposure_search_failed`
  clear at the next search or the next exposure change of that camera. `no_manual_exposure` comes
  again at each open.
- The main process owns `rate_fallback`, `start_failure` and `exposure_clamped`. It writes them into a
  new array `CameraStatus.group_warnings`. `rate_fallback` clears at the next apply request of the user, not
  at the reopen or the "apply again" of the fall back itself (2.4). `start_failure` clears at the next
  apply request of the user too. `exposure_clamped` clears at the next apply request of the user, and
  that request writes it again when it clamps again. It also clears when the main process copies the held
  value of a search into the config (the camera is then in `AUTO`) [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md).
- `start_failure` is one warning item of the apply response (`camera_ids`, `text`), and the server also logs it.
  A USB reset has its own text: Windows reports a USB device disconnection during the start, or a camera is not
  detected after the failure. Else the stages `start stream`, `first frame` and `warm-up` give the "no frames"
  text, and the stage `open` gives the "cannot open" text. Each other stage gives no item. The device list after
  the failure activates no camera, and the USB links come from the detection before the start. The failure
  objects of [cap 12] do not change. The UI does not show the item [[ADR-6T78](../decisions/entries/6T78-choices-of-the-sfn26-integration.md) item 10].
- The array `CameraStatus.warnings` keeps its job: the items of the recording that runs, written by
  the main process at the record start and cleared at the stop [cap 8.4, 11.3].
- `serialize()` joins the three arrays into the one list `warnings`. A record start, a stop and
  "apply again" (`reset_for_start`) clear neither `camera_warnings` nor `group_warnings`.

Failure codes are decided. [ux 4.6.3] holds the list. A camera that fails the start-up rate check
has the code `rate-low`. A failed search, too little light and a camera with no manual exposure are
warnings, not failures, so they have no failure code.

### 1.5a The texts of a slow camera

The text of a slow camera is exactly `Camera is slow. Try adding more light` [G3]. One case is
different, since 2026-12-17: the row of a slow camera whose exposure search failed (the warning
`exposure_search_failed`, or `exposure_search.state` `failed`) shows only
`No working exposure found at <mode rate>fps - Try adding more light`, and not the text of [G3]. The row shows one
message (1.8). The server reason does not change
[ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md).
A slow camera is one whose rate is below the limit (code `rate-low`). A camera whose rate is above
the limit (code `rate-high`) is not slow. It keeps its own text: the server reason
`declared 30.00 fps, measured 31.42 fps. The camera delivers more frames than its mode rate`, and in
the row `The camera delivers more frames than its mode rate` [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md). `slow_reason` of
`rate_check.py` serves both directions today (`camera_loop.py` start-up rate check); the code
chooses the text by the direction.
It replaces the texts of [Q8], the `too_slow` row text of [UI 11-20] and the texts of [A12]: "Add
light or lower the exposure, or set the exposure to Auto.", "Add light, then run the exposure search
again.", "Too slow at this exposure: lower the exposure" and "Too slow at this exposure: add light,
then search again".

| Where | `MANUAL` and `AUTO` |
|---|---|
| Reason of a camera that fails the start-up rate check ([cap 10.4], server) | `declared 30.00 fps, measured 25.76 fps. Camera is slow. Try adding more light` [H5] |
| Row of a `too_slow` camera (UI) | `Camera is slow. Try adding more light` [G3]; after a failed search, only `No working exposure found at 30fps - Try adding more light` [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md) |

- The server reason keeps the declared and the measured rates of D25 before the text. The text
  replaces the hints of D25.
- [H5] covers the row of a `too_slow` camera: it shows the text of [G3], with no numbers; the numbers stay in the
  detail of the API and in the log. The row and the error box of a `failed` camera with `rate-low` show the two rates
  since 2026-12-08, on the request of the owner for the box: the failure object gives `declared_fps` and
  `measured_fps` ([`windows-capture.md`](windows-capture.md) 12), and the UI shows them with "Adding more light may
  help, else this camera may not support <rate> fps." (`preview-4b.md` 5.6). The server reason keeps the text of
  this section [ADR-G46F](../decisions/entries/G46F-choices-of-the-tile-style-lane.md).
- The addition ` Or choose 30 fps.` of [Q8] goes, because the fall back of 2.4 is automatic at
  60 fps. The user accepted this removal as a group with the other choices of 4Z7T (Q1320) ([B8], [ADR-4Z7T](../decisions/entries/4Z7T-choices-after-the-search-at-each-open.md)).
- A camera in `AUTO` has no start-up rate check (1.3b). Thus in practice only a camera in `MANUAL`
  gets the server reason. A camera in `AUTO` that is slow is `too_slow` after its search and its
  check, and its row has the text.
- The text names no exposure value. A shorter exposure is not always faster: the C922 at 60 fps is
  slower at -8 than at -7 (1.3 item 3).
- On a source that does not count delivered frames (the OpenCV source), only the start-up rate check gives
  these texts. No camera of such a source is `too_slow`, so its row never has the text of a `too_slow`
  camera, and no `rate-high` row text comes (1.3c) [cap 10.6].

### 1.6 The auto exposure of the camera

SkellyCam never uses it on a native source, also not at the start-up [Q1, K2]. The restore at the
close is the one call that can turn it on again [K4, ux 4.7]. The reasons:

- The search tries each value from -12 to -5 anyway. A start point from the camera does not make the
  search shorter.
- The value that a camera reports in auto may not be its real exposure. Both cameras of the 60 fps
  test read back "auto, -10" [M `research/usb_cameras/docs/free_run_log_20261120.md` §9].
  [cap 17.3] also gives this as not known.
- The auto exposure of the camera changes the frame rate. The C922 in auto at 60 fps gave 37 fps at
  the start and 54 fps over 10 s (same file).

### 1.7 Linux and macOS (the OpenCV source)

The rule for a camera whose source is OpenCV [Q11, K2]:

- The native sources of Linux (V4L2) and macOS (AVFoundation) search as on Windows [K2] [ux 4.5].
  The rule below applies only to a camera whose source is OpenCV on Linux or macOS. The native
  sources end the exception of [Q11] for a native camera; the OpenCV source keeps it for now (item 9
  of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)).
- On the OpenCV source of Linux and macOS, the OpenCV source leaves the exposure to the camera. This
  is an exception to the rule of the user that the camera never sets its own exposure [E1]. The user
  knows it is an exception.
- The code changes for this [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md). Today `_apply_exposure` of `opencv_apply_config.py` forces
  the auto exposure of the camera only on Linux. On macOS it sets the camera's auto exposure for
  `AUTO` and a manual value for `MANUAL`. The new rule: the Linux branch covers macOS too
  (`sys.platform` `linux` or `darwin`), for each mode.
- On Windows, `_apply_exposure` makes no exposure call for `AUTO`, as for `RECOMMEND` today; it no
  longer sets the camera's own auto exposure. The loop sets the held value as a manual value at step
  5 of [cap 9.1], and the search runs (1.3b). This is case 1 of T-CAP-104 on Windows.
- For such a camera, the UI shows the exposure row as exactly "Exposure is set by the camera on this
  system" (item 9 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)) and hides
  the mode choice and the link "Search again". The endpoint of 1.5 gives HTTP 422 for it. A config
  with `AUTO` opens with no search, and the state `adjusting` never comes. A new camera starts in
  `AUTO` there too [G1]. The warning of [cap 11.3] comes at each record start (T-CAP-104).
- The button for all cameras stays when at least one camera can search. It searches only those.

What the OpenCV source can do:

- Linux: OpenCV V4L2 writes `CAP_PROP_EXPOSURE` to `V4L2_CID_EXPOSURE_ABSOLUTE`, in units of 100 µs,
  with `CAP_PROP_AUTO_EXPOSURE` set to 1 (manual) [NV]. Thus a value v of this spec is `2^v x 10,000`
  units, rounded with `floor(x + 0.5)` [ux A-18]: -12 is 2, -7 is 78, -5 is 313. Cameras round to
  their own steps [NV]. sfn26 skips the search on Linux,
  because its values are log2 seconds, not V4L2 units
  [sfn26 `skellycam/core/camera_group/camera_backend_manager.py`].
- macOS: the OpenCV AVFoundation backend does not set exposure, to the knowledge of the agent [NV].
  sfn26 runs its search on macOS; whether a set has an effect there is not known.
- On Windows the search runs with both sources (Media Foundation and the temporary OpenCV source of
  [cap 14.2]), because DirectShow and Media Foundation use the same log2 unit.

### 1.8 UI

- Camera settings (`CameraGridSettingsModal.tsx`): the row "Exposure" keeps the two choices Manual
  and Auto. Manual shows the value selector, as today. On a route with no time unit (1.1), Manual
  shows eight plain steps from darkest to brightest, with no time label (item 10 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)); Auto
  shows "Auto: step 6 of 8" (the step index plus 1), Manual shows "step 6 of 8", and the chip is
  `E:6/8` [ADR-F2KY](../decisions/entries/F2KY-rulings-of-the-user-after-the-third-consistency-check.md). Auto shows the held value as text, "Auto: -8",
  and the link "Search again", which runs the search for this camera only [Q2]. With no held value,
  the text is "Auto: no value found yet" [B9], and the link reads "Search". The link is disabled
  while the camera does not stream or a recording runs, and while a camera of a group is `starting`, `waiting` or
  `adjusting` (`searchBlocked` of `exposure-row.ts`) [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 12.
- `CameraConfigExposure.tsx` (the panel; deleted by Q1452, ADR-KK0S): the third choice "Recommend" went. `isDisabled` becomes
  `exposureMode === 'AUTO'`.
- `cameras-types.ts`: `EXPOSURE_MODES = ['MANUAL', 'AUTO']`; `CameraConfigSchema` gets
  `exposure_found_at_fps` (number or null). A saved config with `RECOMMEND` becomes `AUTO` when the
  store loads it, by the pure function `normalizeExposureMode(config)` [G6]. The i18n key `recommend` stays unused until a cleanup of the locale files.
  `createDefaultCameraConfig` sets `exposure_mode: 'AUTO'`, `exposure: -7` and
  `exposure_found_at_fps: null` [G1].
- Focus and gain (step 3c, 2026-12-08; [cap 11.5], 1.3d) [8KWZ 22]:
  - Camera settings (`CameraGridSettingsModal.tsx`): a row "Focus" and a row "Gain", after the exposure rows.
    The row "Focus" has a slider and no mode choice. Changed on 2026-12-09 ([ADR-GXE9](../decisions/entries/GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md) rule 2) [T34V 5]:
    - While the desired and the applied `focus` are null and the status gives focus `auto: true`, the row shows the
      text "Auto" (`focusAuto`) beside the slider. The slider shows the value of the status. The product does not
      write focus for this camera ([cap 11.5.2] item 1).
    - The release of the slider puts the value into the desired config and sends it at once (1.8a) [U Q1434]. The
      camera then holds manual focus at that value, and the stored settings keep it for the next open.
    - While the status gives focus `auto: false` and `auto_supported: true` ([cap 8.4]), the row shows a button "Auto"
      (`focusBackToAuto`, tooltip "Use the camera's own auto focus", `focusBackToAutoTooltip`) (ADR-GXE9 rule 8,
      Q1426 and Q1427). With `auto_supported` false or missing there is no button. A click puts `focus: 'auto'` into the desired config and
      sends it at once (1.8a, [cap 11.5.4]) [U Q1433]. After the answer the desired focus is null, and the row shows "Auto".
    - A camera whose focus reads auto off while its config holds no value (as found) shows the slider at the value
      of the status, with no text "Auto".
    The row "Gain" follows the exposure mode: in `MANUAL` a slider; in `AUTO` the text "Auto: gain 32" (`gainAutoValue`)
    with the held gain, or "Auto: set by the exposure search" (`gainAutoNoValue`) before the first open (the held
    gain is null only then, [cap 11.5.5]), and no slider. "Search again" stays the one link of the search.
  - Each slider takes `min`, `max` and `step` from `controls.<name>` of the live status ([cap 8.4]). Its value is
    the desired value, or the value of the status when the desired value is null. The ends and the value show
    under it, as the exposure row of the box does.
  - The row shows a text and no slider for a camera with no such control: "No focus control on this camera"
    (`noFocusControl`), "No gain control on this camera" (`noGainControl`); "Fixed focus" (`fixedFocus`) for
    a focus range whose `min` equals its `max`; "This camera gives no range for this control" (`noControlRange`),
    with the value of the status, for a streaming camera whose control has no range; and "This capture backend
    does not set this control" (`controlNotSettable`), with the value, when the status gives `settable: false`.
  - The slider is disabled, with its reason as the tooltip: "Open the camera to set this control"
    (`controlNeedsOpenCamera`) while the camera does not stream; "Stop the recording to change camera settings"
    (`stopRecordingToChangeSettings`) during a recording ([cap 11.5.4], D36, [AP5N 4]) [U Q1435] [SW0V 11].
  - A change goes into the desired config and goes at once, as each setting (1.8a) [U Q1433]. After a gain
    change the camera goes to `checking`, and its row shows the state as today. After a focus change the camera
    keeps its state: no `checking` ([cap 11.5.4], [AP5N 3]).
  - The row of the camera list (`CameraTreeItem.tsx`) shows the message "Focus not set" (`focusNotSet`) or "Gain not
    set" (`gainNotSet`) in the warning colour for a `control_change_failed` item of that control (for focus, since
    2026-12-09, only after a failed focus write of the product: an open with a focus value, a live change or the
    button "Auto" [T34V 8]), and "Gain search
    failed" (`gainSearchFailed`) for `gain_search_failed`, each with its text as the tooltip (`labelText`). The row
    shows only the first warning of focus or gain, in its one message line (the camera row below)
    [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md).
  - The box gets the two sliders through one new
    component `CameraConfigControl.tsx` (a range input with the min, the max and the step of the camera). The panel
    `CameraConfigPanel.tsx` is deleted (1.8a) [SW0V 1].
  - A pure function `controlRow(name, status, desired, streaming, recording, applied)` in
    `skellycam-ui/src/store/slices/cameras/control-row.ts` gives the row: hidden, a text key, or a slider with its
    range, its value and its disabled reason. `applied` is the config of the camera in the group state (empty when
    the group has no config for it); the text "Auto" needs its `focus` null (changed on 2026-12-09 by the code review).
  - `cameras-types.ts`: `CameraConfigSchema` gets `focus` (number, `'auto'` or null, since 2026-12-09) and `gain`
    (number or null); `createDefaultCameraConfig` sets both to null. A stored config with `focus_auto` or
    `gain_auto` loads, and the field is dropped.
  - `areConfigsEqual`: a desired `focus` or `gain` of null equals each actual value, and in `AUTO` the desired
    gain is not compared ([cap 11.5.4], 11.5.5). A desired focus `'auto'` never equals an actual value [T34V 5].
  - `copyHeldValues` copies `gain` with `exposure` and `exposure_found_at_fps`.
  - `configCopiedToAll` leaves out `focus` and `gain`: each belongs to one camera and its range.
  - The stored settings keep the desired `focus` and `gain` of each camera, and the next connect sends them
    ([cap 11.5.4]) [AP5N 7]. Before it sends, the UI clamps a desired value to the range of the status
    (the nearest value of the grid) and sets it to null for a control that the status gives as absent or not
    settable ([cap 11.5.4], [AP5N 15]). A desired focus `'auto'` goes as it is (see the next item), and the stored settings keep null
    for it [T34V 5]. Since 2026-12-09 each stored entry has `focusRule: 2`; a stored entry with no `focusRule: 2`
    loads with `focus: null`, one time, because an older build stored the focus that the camera read as the desired
    value [T34V 6].
  - The value `'auto'` in each function of `control-row.ts` (since 2026-12-09) [T34V 5]. Each passes `'auto'`
    through unchanged and never does arithmetic on it:
    - `clampToRange` takes only a number; no caller gives it `'auto'`.
    - `clampControls` (the fit of the desired config at each live state) leaves `'auto'` as it is.
    - `withControlRanges` (the apply request) sends `'auto'` as it is, also for a control that is absent or not
      settable: the server ignores it with one log line ([cap 11.5.2] item 4).
    - `controlRow`: with a desired `'auto'` the slider shows the value of the status, and the row shows the text
      "Auto" (the state that the request asks for).
    - `keepControls` takes the focus of the answer (null after "auto"); it keeps the desired `'auto'` only for an
      answer with no `focus` key (an older server).
  - The warning `control_value_clamped` shows as the message "Focus changed" (`focusClamped`) or "Gain changed"
    (`gainClamped`), in the warning colour, with its text as the tooltip.
  - The English texts go into `en-english.json`. The other locale files fall back to English (Q948 of
    ADR-318R), as for `cameraSettings`.
  - No auto focus of the app: it is a later item (ADR-4RBJ rule 3). A button "focus once" (the camera's own
    auto focus for a moment, then off) is an option that the user did not ask for. This spec does not design it.
- The camera list (`CameraConfigSidebarPanel.tsx`): an icon button "Auto-set exposure (all cameras)"
  in the header, next to the stream buttons. Its icon is a sun with a small "A" (`autoexposure-icon` of
  `icons.css`): `autoexposure_icon.svg` is 16 px with strokes of 1.155 px in #9B9B9B, as the other icons, with a
  sun of 7 rays at the top left and an "A" at the bottom right ([ADR-B4CD](../decisions/entries/B4CD-choices-of-the-second-ui-review-lane-a.md) item 12). The text "Auto-set exposure (all cameras)" is its tooltip and its accessible name
  [E4, Q1048 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)]. It is enabled when at least one selected camera streams
  and no recording runs, as the "Update Cameras" button is disabled during a recording [UI 11-20].
  Else its tooltip says why (`stopRecordingFirst`, or "Connect the cameras first"). It is also disabled while a
  camera of a group is `starting`, `waiting` or `adjusting` (`searchBlocked`), with the tooltip "Setting
  exposure…" [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 12. While it runs, it
  shows the loader icon, and its tooltip says "Setting exposure…".
- The buttons of the header are right-justified: the button group aligns to the right edge of the
  header [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). It wraps onto a new line inside it ([ADR-B4CD](../decisions/entries/B4CD-choices-of-the-second-ui-review-lane-a.md) item 16). No button of the header is outside the box of the sidebar
  at any window width [ADR-H6MG].
- Tooltips, for the whole app [Q1049, Q1051 of ADR-H6MG]: each tooltip shows inside the window, at least
  8 px from its edges (the 8 px: [ADR-B4CD item 16]). A hover tooltip (the `.tooltip-container` of a button or a cell) shows in one
  layer at the end of the document body (`tooltip-layer.ts`), not in place, so that no panel cuts it. The
  layer puts it on the side that its `tooltipPosition` names. When that side has no room, it uses the
  other side [ADR-B4CD item 16]. Then it moves the tooltip along the edge into the window (`placeTooltip` of
  `tooltip-place.ts`). It shows at a pointer hover and at a focus of its host (`focusin`) [ADR-B4CD item 16]. A long
  tooltip wraps at `min(400px, 100vw - 16px)` [ADR-B4CD items 3, 16]. It hides when
  the pointer leaves, when the focus goes, at Escape and when its host leaves the page. At a scroll and at a
  resize, the layer places it again, so a keyboard focus that scrolls its button into view keeps its tooltip
  [ADR-B4CD item 4]. The layer copies the
  DOM nodes of the tooltip (`cloneNode`). It never parses a text as HTML. When the text changes while the
  tooltip shows, a `MutationObserver` copies it again [ADR-B4CD item 2]. The in-place tooltip never shows
  (`display: none !important` in `tooltips.css`). The layer copies its visual classes and draws the arrow from
  `data-side` and `--tooltip-arrow` [ADR-B4CD item 3]. A disabled button cannot take the focus, so its reason
  tooltip shows only at a hover [ADR-B4CD item 5]. Each component that renders a `.tooltip-container` (for
  example `IconButton`, `ButtonSm`, `StartStopRecordingButton` and `FramerateStatisticsView`) calls
  `installTooltipLayer()` when its module loads; a later call does nothing. Thus the app and each harness page
  get the same layer, with no mount in `App` [ADR-B4CD item 1]. The interactive
  `PromptTooltip` stays in place, and moves itself into the window when it shows and at a resize, with the
  CSS property `translate` (`shiftInside` of `tooltip-place.ts`) [ADR-B4CD item 6].
- `IconButton` gives its button an accessible name: its `label`, else its tooltip text. Its prop
  `ariaExpanded` sets `aria-expanded` [ADR-B4CD item 11].
- The settings button of a camera (two sliders, `settings-icon`), in the row and on a tile, keeps its
  icon while its box is open. While the box is open, the button has the pressed shade (`activated`)
  and `aria-expanded="true"`. Both go when the box closes. One camera settings box is open at a time,
  from a row or from a tile (`openCameraSettingsId` of the UI slice) [Q1050 of ADR-H6MG]. The slice also
  keeps `openCameraSettingsFrom` (`row` or `tile`). A box that a tile opened belongs to the tile: the row of
  the same camera opens no second box, and its button has no shade [ADR-B4CD item 8]. The pressed shade is
  `--color-border-primary` (#4f4f4f), only on `.camera-settings-toggle.activated`; the global
  `.button.activated` does not change [ADR-B4CD item 7]. The tile button keeps its English text "Camera
  settings" in the code. The key `cameraSettings` is only in `en-english.json`; the other locale files fall
  back to English (Q948 of ADR-318R) [ADR-B4CD items 10, 15].
- The boxes "Connecting..." (also in its state "Service Unavailable") and "Connect Cameras" of
  `BasePanelLayout.tsx` keep the X. It hides the box until the connection state next changes [U Q1092]. In the
  code, a click calls `handleClose` of `promptTooltip.tsx`: the box hides, and it shows again when the state hides
  it and then shows it again (for example "Connect Cameras" after a connect and a close of all cameras). From
  "Connecting..." to "Service Unavailable" it stays hidden, because one box shows in both states. Whether it must show
  again then is open (item 9 of [ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md), `open-work.md`). The two boxes are
  in `ConnectionPrompts` of `skellycam-ui/src/layout/ConnectionPrompts.tsx` [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)].
- The camera list scrolls inside the sidebar. The header and its buttons stay fixed [U Q1088]. The header
  holds the count, the rate selector and the buttons. The lines under the header (the rate note and reason, the
  warning line, the error line) also stay fixed. Only `.camera-list-container` scrolls. A row that gets the
  keyboard focus scrolls into view. The panel `.camera-config-sidebar-panel` (`h-full`) fills the height of the
  sidebar; this makes the list scroll [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)].
- The message line of the list [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md). The texts under
  the header share one slot (`.camera-list-message`): the warning line of a group with no spare place and of
  `ring_not_closed` (below), the reason of the rate selector, and the note of the selector or "Checking 60 fps…"
  (2.8). The slot always takes one line, also when it is empty, so no row moves when a text comes or goes. It shows
  one text, by priority: the no-spare-place or ring-not-closed warning, then the rate reason, then the rate note (or
  "Checking 60 fps…"). The other texts are its tooltip. The error line is not in the slot.
- The settings button of a camera row always stays visible at the right of the row. The chips wrap to a second
  line [U Q1089]. The button stays inside the sidebar at each window width, and no chip covers it. It is at the
  right end of the first line, after the name. The USB chip is on the first line, after the name (3.5) [U Q1706]; the
  other chips are on the lines below it. The row shows the
  number as "Cam <n>" at each width. When the row is too narrow, the row drops the name and keeps the number
  [U Q1157] [[ADR-YK71](../decisions/entries/YK71-decision-of-the-user-on-the-number-of-the-camera-row-q1157.md)].
  The number always shows in full, also with the sidebar at its minimum. The minimum of the sidebar is a width in
  pixels, not a share of the window, with room for the checkbox, a whole "Cam nn" and the settings button at each
  window size [U Q1164]
  [[ADR-E6TG](../decisions/entries/E6TG-decision-of-the-user-on-the-minimum-sidebar-width-q1164.md)]. It is 160 px,
  so a whole "Cam nnn" also fits [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)]. These widths are the widths of the font Inter. The app bundles a pinned copy of Inter, so no font
  comes from the network at run time [U Q1171]
  [[ADR-VV21](../decisions/entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md), proposed]. When a small window forces the sidebar to its minimum and the window then grows, the sidebar goes
  back to the share of the window that it had before (28 % by default: `SidebarPanel` 28 and the main panel 72, so that the sizes sum to 100 and the share is exact [U Q1709] [[ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md)], or the share that it was dragged to)
  once that share is over 160 px [U Q1167, Q1169]
  [[ADR-YNB3](../decisions/entries/YNB3-decision-of-the-user-on-the-sidebar-after-a-window-grow-q1167.md)]. It stays at
  160 px while that share gives less, and never comes back wider. A drag or a collapse sets the share: a sidebar
  dragged to its minimum stays there, and a collapsed sidebar stays collapsed
  [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)]. The number
  is at least 40 px wide, so the names line up up to "Cam 99". A number of three digits is wider ("Cam 100" is
  about 46 px), and its name starts further right. The name takes the room that is left, and an ellipsis ends it
  when it does not fit. When less than 40 px is left for the name, the row drops the whole name. The name has
  `Camera <n> · <name>` (`cameraLabel`) as its `title`, so a hover shows the full label. In the Tab order, the
  checkbox comes first, then the settings button [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)].
- The drop-downs of the camera settings box (`NameDropdownSelector.tsx`): the button and the open
  list are as wide as the widest option, whatever option is selected. No option text is cut
  [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). Only these
  two drop-downs set `fitWidest`. Each other `NameDropdownSelector` (microphone, connection, server
  executable, the resolution list of the box) is not widened to its widest option, so a long device name does not widen its panel; its
  trigger wraps its text in an inline-grid span, and in a narrow parent the text ends in an ellipsis
  [ADR-B4CD items 9, 17].
- Each camera row (`CameraTreeItem.tsx`) [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md):
  - The lines of the row. The first line holds the checkbox, the label `Cam <n> · <name>` with the link chip of 3.5,
    and the settings button. The checkbox stays on the line of the name: a message that wraps or a failure line does
    not move it. The second line is the settings line: first the slot `beforeSettings` of the host
    ([`shared-packages.md`](shared-packages.md) 5.3), then the settings. The third line is the message line.
  - The settings are plain values with no box, in one strip with its own shade (`.camera-settings-row`). The strip is
    as wide as its values. The values are the resolution, the rotation, the format and the exposure chip: `E:-8` for
    `MANUAL` as today, `E:-8 auto` for `AUTO`, and `E: auto` for `AUTO` with no held value. The link chip of 3.5 keeps
    its box and its place by the name.
  - A row has no box. A thin line is between two camera rows. The first row has no line above it.
  - The message line shows at most one message, as plain text with no box. It is a polite live region
    (`role="status"`) that stays mounted and always takes one line. A longer message wraps. No row moves when a
    message of one line comes or goes, and a tick or an untick moves no row.
  - The message is the first of these, by priority:
    1. The failure of the camera, in one line (`preview-4b.md` 5.6), with the hint "Click Update Cameras to retry." while the camera
       is ticked and no recording runs.
    2. The exposure message, the first of:
       - "No manual exposure on this camera" for a `no_manual_exposure` warning (1.9);
       - `No working exposure found at <mode rate>fps - Try adding more light` when the search failed (the warning
         `exposure_search_failed`, or `exposure_search.state` `failed`) and the camera does not deliver more frames
         than its mode rate (1.5a);
       - for a `too_slow` camera, the text of 1.5a, in each mode [G3], or the `rate-high` text of 1.5a when its
         `measured_fps` is above its mode rate;
       - "Setting exposure…" for a camera in `adjusting`;
       - "Auto: no value found yet" for `AUTO` with no held value [B9], only when the camera is in the group and its
         `exposure_search.state` is `failed` or its `exposure_search.count` is 1 or more. Else the chip `E: auto`,
         with no message (Q1056 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)).
         The text "Auto: no value found yet" of the settings box does not change;
       - "Add light" for an `add_light` warning;
       - the line "The longest manual exposure is -5. The camera uses -5." for an `exposure_clamped` warning of a
         camera in `MANUAL` [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md).
    3. The first warning of focus or gain (the focus and gain item above).
    4. "Opening…" for a ticked camera that is `starting` or `waiting`, or that is not in the group while its tick
       waits to be sent or its request runs; "Closing…" for an unticked camera that is still in the group while its
       untick waits to be sent or its request runs [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)].
    5. The device note: the line of a hung camera or of `needs_detect` (`deviceRowNote`, below).
  - A message that tells of a problem is in the warning colour: a failure, the no-working-exposure text, the slow
    text, the `rate-high` text, "Add light", and a focus or gain warning (Dom, 2026-12-17). Each other message, for
    example "Setting exposure…", is gray. The retry hint is gray.
  - "Add light" and a focus or gain warning have the text of their warning as the tooltip, in the label form.
  - A hover highlights only the button under the pointer: the settings button, or a button in the slot of the host.
    The settings target of the row has no hover highlight and does not move when it is pressed. A click on the row
    still opens the settings (Dom, 2026-12-17).
  A pure function `exposureRowText(config, modeRate, state, warnings, measuredFps, search)` in
  `skellycam-ui/packages/cameras/store/exposure-row.ts` gives the exposure chip and the key of the first exposure
  message; `search` is `exposure_search` of the live status, undefined for a camera that no group has. The mode rate
  is `serverModeRate` (below). A pure function
  `selectionRowKey(camera, hasGroup, inTransit)` in `camera-updates.ts` gives "Opening…" and "Closing…"
  [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. The row text "Found at
  30 fps: search again" of the earlier draft goes, because each change of the rate searches again
  (1.3a) [B9].
- A camera in `adjusting` shows the text box "Auto setting exposure..." over its preview. The image keeps its full
  brightness (the request of the owner of 2026-12-08; `preview-4b.md` 5.6) [G2]
  [ADR-D2P6](../decisions/entries/D2P6-choices-of-the-tile-controls-lane.md).
- The record button is disabled while a camera is `adjusting`, with the tooltip "Setting exposure…"
  [G2, B14].
- Pause [K1]: the pause button, the menu item and Shift+Space freeze the image of each tile. They
  work at all times, also while a camera is `adjusting` and during a recording, and they send no
  request. The code does this already: `MainTabPanel.tsx` calls `setStreamPaused` of
  `ServerContextProvider.tsx` with `selectIsPaused`, and the guard "Stop Recording & Pause Cameras"
  is already gone. No new function `displayedFrame` comes; the freeze stays `setStreamPaused` [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
  The store keeps the live state while the display is frozen.
- The UI reads each search result from the live state, not from a response [H1]. A pure function
  `copyHeldValues(desired, state)` in `skellycam-ui/src/store/slices/cameras/exposure-row.ts` copies
  `exposure` and `exposure_found_at_fps` of each camera whose `exposure_search.state` is `"done"`
  into its desired config [B14]. It copies only when the desired config and the server config are both `AUTO`: a
  desired `MANUAL` is an edit of the user. After the response of the button, the UI first sets each camera whose
  search is `done` to `AUTO`, and then copies. The row uses the mode rate of the server (`serverModeRate`: the
  opened mode, else the server config) for the `rate-high` text [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 12.
- The row of a `too_slow` camera shows the text of 1.5a only, not the measured numbers. The numbers stay in the
  detail of the API and in the log [H5]. The row of a `failed` camera with `rate-low` shows the two rates since
  2026-12-08 (1.5a) [ADR-G46F](../decisions/entries/G46F-choices-of-the-tile-style-lane.md).
- Camera names in the UI: a tooltip or a line that shows a text of the server replaces each camera ID
  of the item's `camera_ids` with `Camera <list number> · <name>`, and drops the word "Camera" or
  "camera" just before the ID. A pure function `labelText(text, cameras)` does it [A13]. It replaces
  `withCameraLabels` of `skellycam-ui/src/store/slices/cameras/camera-labels.ts` (today the form
  `Camera 5 (USB Camera)`) in its three callers: `CameraConfigSidebarPanel.tsx`, `CameraTreeItem.tsx`
  and `RecordingInfoPanel.tsx`. `camera-labels.test.ts` changes to the new form [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md). The form
  `Camera <n> · <name>` is the ruling Q13 of [ADR-VYS7](../decisions/entries/VYS7-answers-of-the-user-to-the-step-4b-spec-and-go-ahead-for-its-tests.md).
  The tile label is the exception: it is `Cam <n> · <name>` (a function `shortCameraLabel`), [U Q1368] [[ADR-WAD0](../decisions/entries/WAD0-decision-of-the-user-on-the-short-camera-label-on-the-tiles-q1368.md)]. `labelText` does not use it, and it keeps the long form [agent Q1368].
- "Update Cameras": while cameras are open, the button only retries the failed cameras. It shows only
  when a ticked camera is `failed` or `dead` (Q1052 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md); it replaces the adds and the closes of
  [ADR-F2KY](../decisions/entries/F2KY-rulings-of-the-user-after-the-third-consistency-check.md) ruling 2, which the next bullet does). It does not reopen the other cameras. It
  names the failed cameras in `retry_camera_ids` of the apply request: only that list opens a `failed`
  or `dead` camera again [cap 8.3]. The Retry button of the tile of a failed camera sends the same request for
  that one camera (the request of the owner of 2026-12-08; `preview-4b.md` 5.6)
  [ADR-D2P6](../decisions/entries/D2P6-choices-of-the-tile-controls-lane.md). Each other apply of the UI (a settings change, the rate selector,
  Connect, a tick) sends no retry list (a decision of the user of 2026-11-21) [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md).
  After such an apply, a failed camera stays at "error" (the answer gives its failure [cap 8.3]): the
  "Update Cameras" button stays, and the answer does not replace the desired config of a camera that it
  reports as failed, so the edit of the user stays (`replacesDesired`). It is
  disabled during a recording, with the text "Stop the recording first" (the English text of the key
  `stopRecordingFirst`, which reads "Stop recording first" today).
- Selection while cameras are open (must 1, Q1052 to Q1055 and Q1061 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)). While the server has a
  group with at least one camera, a tick opens the camera and an untick closes it at once, with no
  "Update Cameras":
  - The UI sends the change as an apply request with only the changed cameras: an open with
    `use_this_camera` true and the desired config, a close with `use_this_camera` false. A pure
    function `selectionRequest(cameras, groupConfigs, pending, blocked, answered)` in `camera-updates.ts`
    gives the configs, or null.
  - The last tick wins. Whether a camera is in the group comes from the last answer of an apply request
    for it (`answered`), until a live state agrees with that answer; else from the live state. Thus a
    second click on a camera whose change is still being sent goes in the next request, also when the
    live state is still older than the answer [U Q1077]. The way (`answered`) is [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. An answer
    to a request that started before the last close of all cameras changes nothing, and a close or a
    lost server clears `answered` [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)].
  - One request at a time. While an apply request of the UI runs, nothing goes. When it ends, the UI
    sends the changes that came meanwhile in one request, so quick ticks join [U Q1077]. The same holds
    while a detection runs, and a tick made during a detection stays and goes after it [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)].
  - A request that gets HTTP 409 (another change of the cameras runs, or a camera starts or sets its
    exposure) is sent again at the next live state, about a second later. Ticks that come meanwhile wait and go with it.
    The 409 `camera-unchecked` of the gate (certify.md 2.5.1, 22.6) is not sent again: it opens the pop-up, the refused
    cameras stay ticked and closed [U Q1637], and the other cameras of the request go again at once
    ([ADR-F0RK](../decisions/entries/F0RK-choices-of-the-lane-that-turns-on-the-gate-in-the-skellycam-app.md)). A
    request that fails in another way is not sent again: the error line shows the reason
    [U Q1077].
  - A failed open keeps the failure of the row, and the camera stays ticked. No request sends it again
    by itself: "Update Cameras", or the Retry button of its tile (the same request), retries it. A tick never retries a `failed` or `dead` camera [cap 8.3], with one exception: the tick after a
    replug (below) [U Q1711].
  - The server adds a camera that was never in the group through a spare place, with no reopen of the
    others, and only that camera searches (1.3b) [cap 11.3]. When the response leaves the camera out
    (no spare place: the warning `cameras_left_out`), the UI closes each camera and opens the selected
    cameras again, as before, and shows, in the warning colour, the warning line "No spare camera place was left: each camera
    opened again." until the next tick, detection or close (Q1055; the text and when it clears: [U Q1081]).
    A ticked camera that is `failed` or `dead` does not open again in this way, and later no tick opens it:
    only "Update Cameras" does [U Q1078], or the Retry button of its tile with the same request (2026-12-08). The server holds this memory, not the UI: the connect of the reopen
    sends each selected camera, the failed ones too, with `carry_failures` true, and the server puts each
    camera that was `failed` or `dead` in the group it closed last into the new group in that state, with
    its failure and no process [cap 11.3]. Thus the camera is in the live state after the reopen, also after
    a reload of the UI or a lost and found server; it stays ticked and shows as failed with its failure; a
    tick does not open it (the rules above); "Update Cameras" sends it in `retry_camera_ids`, and the server
    starts it in the place that it holds. A close of all cameras by the user, then Connect, is a new start,
    as before this lane: that Connect sends no `carry_failures`, so it opens a camera that had failed [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)].
    The line adds "Camera 3 · Razer Kiyo Pro had failed: it stays closed. Update Cameras opens it
    again." for each such camera, in the label form [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)].
    When the close of this reopen answers with an error, the reopen goes on only when a live state that came after the
    close request shows no camera group, within 3 s. A group whose processes ended leaves the live state, also when
    only a ring did not close; a group with a camera that did not close stays ([`host-api.md`](host-api.md) 6). Else
    the apply fails with the error of the close, and nothing opens. Thus the reopen never opens a camera that did not
    close [U Q1174] [ADR-ZBR3](../decisions/entries/ZBR3-decision-of-the-user-after-a-ring-fails-to-close.md) [ADR-W5TP](../decisions/entries/W5TP-choices-of-the-ring-close-ui-lane.md).
    After a reopen that went on, the error line keeps the `detail` text of the close: it is the only report of a
    ring that failed at that close. A known limit: a lost connection goes to `RECONNECTING`, which keeps the old
    `serverPid` and the old `cameraGroups`. Only `DISCONNECTED` and `FAILED` call `serverDisconnected`, which sets
    `serverPid` to null. Thus a new server process that answers within the 3 s with no group passes the check. This
    needs a crash of the server and a manual relaunch within 3 s. No automatic restart of the server exists [[ADR-W5TP](../decisions/entries/W5TP-choices-of-the-ring-close-ui-lane.md)].
  - At 60 fps, a tick of a camera with no 60 fps mode at its size sets 30 fps for each camera and puts
    the reason under the selector (2.5; since 2026-12-08 the UI offers no 60 fps, see the note of 2.5). Each camera reopens and searches again (1.2 (b)) (Q1053). The
    request holds each camera of the group with its applied config at 30 fps, also a `failed` or `dead`
    one, which the server leaves closed with the new rate [cap 8.3], and the new camera [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)].
  - The request also holds each camera of the group whose number or name of the current detection
    differs from its applied config, with its applied config and the new number and name (8.1): a live
    change, no reopen. After a detection while cameras are open, the UI sends such a camera at once
    [U Q1079] [ADR-B4CD item 18]. Changed on 2026-12-16 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md): a ticked camera of the group that the
    detection no longer lists keeps its row, its tick and its tile, and no request closes it (the reopen after an
    unplug, below). The list drops the row of each other camera that the detection no longer lists.
  - During a recording, each camera checkbox is disabled, with the tooltip "Stop the recording first"
    (`stopRecordingFirst`) (Q1054). The tooltip is a hover tooltip of the layer of this section, and the
    checkbox names it with `aria-describedby`. "Opening…", "Closing…" and the warning line of a group with
    no spare place are polite live regions (`role="status"`) that stay mounted; only their text
    changes [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)].
  - An apply whose frame ring close failed answers with the warning `ring_not_closed`
    ([`host-api.md`](host-api.md) 6). The same warning line then shows, for each camera that the warning names,
    "Camera 2 · HD Pro Webcam C920: SkellyCam could not free the memory of its old frames. The camera is not
    affected. Restart SkellyCam to free that memory." in the label form (`ringNotClosed`). A camera with no row
    shows its ID. A later apply answer adds the cameras of its warning, each one time, after the cameras that the line
    shows. No apply answer clears this part of the line: it stays until a restart of SkellyCam or a lost server
    [U Q1174] [ADR-ZBR3](../decisions/entries/ZBR3-decision-of-the-user-after-a-ring-fails-to-close.md) [ADR-W5TP](../decisions/entries/W5TP-choices-of-the-ring-close-ui-lane.md). A close of all
    cameras does not clear it: the memory is still held, and after a ring failure the server answers that close
    with HTTP 500 ([`host-api.md`](host-api.md) 6) [U Q1170] [[ADR-VV21](../decisions/entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md), proposed].
  - A close of all cameras that answers with an error shows "Failed to close cameras: " and the `detail` text of the
    answer in the error line. The button "Close all cameras" is usable again when that answer arrives. After a
    close that answers 200, the button waits for the live state with no group, as before [U Q1174] [ADR-ZBR3](../decisions/entries/ZBR3-decision-of-the-user-after-a-ring-fails-to-close.md) [ADR-W5TP](../decisions/entries/W5TP-choices-of-the-ring-close-ui-lane.md).
  - A camera that a detection finds while cameras are open is listed unticked, also when the stored
    settings have it ticked. With no camera open, it is ticked as before (Q1061).
  - With no group, a tick only changes the list, and Connect opens the selected cameras, as before.
- Automatic rescan (Windows; lane C of Q1063, the last of the three lanes A, B and C of
  [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)). The server
  sends two numbers in the live state: `device_changes`, the count of the device notifications of [cap 7.6], and
  `detected_changes`, that count at the start of the last detection (null before the first). The marks [13D4 n]
  are the items of [ADR-13D4](../decisions/entries/13D4-choices-of-the-hot-plug-lane.md).
  - The cameras slice keeps `deviceChanges` and `detectedChanges` from each live state, and `deviceChangesSeen`,
    the `deviceChanges` at the start of the last detection of this UI (each detection sets it). A lost server
    sets the three to null [13D4 5]. A live state that shows a recording, and the answer of a stop request, set
    `deviceChangesSeen` to null, so that a rescan that the server refused with 409 at the start of a recording
    runs after the stop. A failed detection does not set it to null: the change of `loading` would send the
    refused request again in a loop [13D4 20].
  - When `deviceChanges` differs from `detectedChanges` and from `deviceChangesSeen`, and nothing blocks, the
    camera list runs the Detect path with `newOnly` (`POST /camera/detect?new_only=true`, which reads the modes only of
    new cameras [cap 7.6] (Q1060)). The pure function `autoRescanDue(changes, detected, seen, blocked)` of
    `camera-updates.ts` decides it. Thus a UI that connects after a camera came, or that comes back after a lost
    connection, rescans; a second UI does not rescan when the first one's detection already started (the server
    then shows the two numbers equal), and the server answers a request that comes at the same moment with the
    first one's result [cap 7.6 item 12] [13D4 5, 12].
  - During a recording the rescan waits. When the recording ends, one rescan runs, also after more than one
    notification (Q1062). The server refuses a rescan during a recording with HTTP 409 [cap 7.6 item 15].
  - While a detection or an apply request runs (`loading` is not 0), the rescan waits, and one rescan runs
    after the last one ends. A tick made while the rescan runs stays (`keepTicks`), and its request goes after
    it, as at Detect [13D4 17].
  - With no group: the new camera is ticked as at Detect (its stored tick, else ticked), and nothing opens until
    Connect (Q1061).
  - While cameras are open: the new camera is listed unticked, and no request opens it (Q1061). The rescan then
    does what Detect does while cameras are open: a camera of the group with a new number or name goes as a
    live change. A ticked camera of the group that the rescan no longer finds stays (the reopen after an unplug,
    below); a rescan closes no camera [U Q1708]. A rescan never opens a camera, also not a `failed` or `dead` one
    [U Q1078], with the one exception of the reopen after an unplug [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md).
  - A camera that leaves and comes back, and that is not a ticked camera of the group, is a new row: its row went
    at the removal (Q1079). While cameras are open it comes back unticked (Q1061). It has the default settings,
    because its stored settings went with its row [13D4 11]. A `dead` camera that the user closed (an untick)
    before it came back is such a new row: a tick sends an open with no retry list, and the server opens it, because
    its device left and came back (the tick after a replug, below) [U Q1711]. After Close All and Connect it is a plain new open
    ([cap 11.3], [ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)). The rescan does not
    read its modes [cap 7.6 item 13]. While the server holds the camera, it keeps its stored modes, so a replug on the
    same USB link copies them, with no activation and no `needs_detect` [cap 7.6 item 13]
    [ADR-9SG6](../decisions/entries/9SG6-choices-of-the-fixes-of-the-replug-retest.md). A `failed` camera that stays plugged in keeps its stored modes at a rescan,
    so a group at 60 fps stays at 60 fps [cap 7.6 item 13].
  - The tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md). The server holds two marks for each camera: its device left
    (`gone_ids`), and its device left and came back (`replugged_ids`). Only a detection that completed and did not list
    the device (a held camera is listed), or a device notice of its removal, marks a camera gone; a detection that
    raised marks nothing, and a virtual camera gets no mark. A later detection that lists a gone camera marks it
    replugged. A tick of a `failed` or `dead` camera that is not in the running group opens it, as a retry, when it is
    a camera whose device left and came back since the last open attempt of the camera: a detection that completed did not list its device, or a device notice named its removal, and a later detection lists it again. The order of the failure and the removal does not matter. Each open attempt of a camera ends both of its
    marks: a tick, Connect, a create, a retry, the reopen after an unplug, and this tick itself. So a camera that
    fails again after the open needs a new replug, or "Update Cameras" or Retry. No other apply opens it this way: an
    apply for another camera that carries the config of a ticked `dead` camera of the group, and a create with no
    running group, do not (T-REQ-225 to T-REQ-231). A replug that no detection and no notice saw gives no mark: the
    tick keeps the camera `failed` or `dead`, the answer names it in `camera_not_retried`, and its row shows the
    failure and the line "Click Update Cameras to retry." while it is ticked. A weak point: the detect route takes
    `backend_id`, and a detection with another backend lists none of the cameras of the system backend, so it marks
    each of them gone and the next detection marks them replugged. No client of the UI sends `backend_id`, so no path
    of the app reaches it (review of 2026-12-16).
  - The reopen after an unplug [U Q1705, Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). The pure functions `keptAfterDetect`, `reopenAfterDetect`
    and `reopenStep` of `camera-reopen.ts` decide it; the camera list runs them while it is shown, as the rescan.
    1. A detection (a rescan or a Detect) that no longer lists a ticked camera of the group keeps its row, its
       tick and its settings, and sends no close for it. The server keeps the camera in the group, `dead` with its
       reason [cap 6.7, 8.1], so its tile and the live state show `dead` and the reason until the user closes
       the tile (an untick) or the camera streams again. The camera need not be `dead` yet at the detection: a
       camera that the detection no longer lists is unplugged, and it goes `dead` at its next read [cap 6.7, 9.5].
    2. When a later detection lists the same device again, and the row is still ticked and its camera is
       `failed` or `dead`, the list waits `REOPEN_WAIT_MS` (1000 ms) after that detection and then sends "Update
       Cameras" for this camera one time (`retry_camera_ids` holds only it). The camera then goes `starting`,
       shows the start box (`preview-4b.md` 5.6), and streams.
    3. The same device: the same `camera_id`, and the same `vendor_id` and `product_id` when both rows have them.
       The detection sends no serial number and no `camera_key`: `camera_key` comes from `camera_id`
       (`recorder.md` 6.2), and on Windows `camera_id` comes from the Media Foundation link, which holds the device
       instance ID: one ID on each port for a camera with a serial number [cap 7.6 item 11]. Thus a camera with no serial number is accepted by its
       `camera_id` alone; on Windows its link, so its `camera_id`, depends on the port.
    4. During a recording, an apply or a detection that runs, or a 409 that waits for the live state, the reopen
       waits; it is not dropped. When nothing blocks it any more, it goes one time if the row is still ticked, its
       camera is still `failed` or `dead`, and the last detection still lists it.
    5. After an automatic reopen, no automatic reopen runs again for that camera until the user acts (Retry,
       "Update Cameras", or an untick), unless the camera streamed and was lost again `REOPEN_STABLE_MS`
       (60 000 ms) or more after the reopen. Thus a reopen that fails, and a camera that is lost again within 60 s,
       stay `dead` until the user acts.
    6. An untick (Close on the tile, or the box of the row) ends a reopen that waits, and the camera does not come
       back by itself after it [U Q1705].
    7. A reopen that waits ends when the camera streams again before it goes: another client (the app and a browser
       tab both rescan) sent its retry first. The server also does nothing for a retry of a camera that starts or
       streams: no close and no open (8.3 [cap], T-REQ-216).
    8. An apply for another camera (a settings change, a tick, the real-time start of a host, which sends each
       ticked config) carries the config of the `dead` camera, with no `retry_camera_ids`. The server neither opens
       nor closes it and does not fail the request; its answer names it in `camera_failures` and in the warning
       `camera_not_retried` [Z7F3] (T-REQ-217).
    9. A reopen is one request with one camera in `retry_camera_ids`, so the host sees one change of the camera
       set: `dead`, then `starting`, then streaming. No close and no second open goes with it.
    10. Linux and macOS have no device notifications, so no rescan runs [cap 7.6 item 9]: the tile stays `dead`
        until Retry, "Update Cameras" or a Detect that lists the camera again [NV].
    11. A replug so quick that no detection misses the camera, or a camera that a detection lists again before its
        tile has failed, gets no automatic reopen: no detection kept its row, so item 2 does not apply. The tile keeps
        its error, and Retry or "Update Cameras" opens it
        [ADR-9SG6](../decisions/entries/9SG6-choices-of-the-fixes-of-the-replug-retest.md).
  - A camera with `needs_detect` (the rescan did not read its modes: a held camera with no stored modes, a camera
    whose read hung, or a read that failed twice) shows the line "Click Detect new cameras to read its modes." (`modesNotRead`, English only, Q948 of
    ADR-318R) [13D4 13, 14].
  - A hung camera (`hung` true: its mode read hung in this server process, [cap 7.6 items 16, 17]), after a rescan
    or a Detect. Marks: [U Q1155], [U Q1156] and [U Q1159] to [U Q1161] are of
    [ADR-BFP7](../decisions/entries/BFP7-decisions-of-the-user-on-the-hung-camera.md); [K9S3 n] is item n of
    [ADR-K9S3](../decisions/entries/K9S3-choices-of-the-hung-camera-design-lane.md).
    - The rescan answers 200, so the other cameras show at once and no error line shows [U Q1155]. A Detect lists
      the other cameras and reports the hung one [U Q1156].
    - While the camera is held as hung, its row says that it needs a replug or an app restart [U Q1156, Q1159]:
      "This camera stopped responding. Unplug it and plug it in again, or restart SkellyCam." (`cameraHung`,
      English only, as `modesNotRead`). This line replaces the line of `needs_detect` for that row, because a
      Detect does not read it [U Q1159]. A pure function `deviceRowNote(deviceInfo)` of `camera-updates.ts` gives
      `cameraHung`, `modesNotRead` or null, in that order [K9S3 1].
    - Its checkbox is disabled, with the same text as its tooltip, and it is unticked, also with no group and a
      stored tick. No request names it with `use_this_camera` true. The server also leaves it closed and answers
      the warning `camera_hung` [cap 7.6 item 19] [U Q1160].
    - After it leaves and comes back (a replug, or a reset by itself), its row is the ordinary row of
      `needs_detect`: `hung` is false, the line is `modesNotRead`, and its checkbox works. No rescan reads it; a
      Detect reads it, and a tick opens it [cap 7.6 item 18] [U Q1161].
  - A Detect that a click started (the Detect button, the button of the tree header, the button of the settings
    window, the menu) sends `user_act` ([cap 7.6 item 17]). Each other detection sends no flag: the automatic Detect
    (`AUTO_DETECT`) and the rescan. Thus only a click reads a held camera [U Q1161] [31CX 1] ([ADR-31CX](../decisions/entries/31CX-choices-of-the-first-build-review-of-the-hung-camera.md)). A pure function `detectQuery(request)` of `camera-updates.ts` gives the query.
  - A row with `needs_detect` true is never ticked by default [K9S3 8]. With no group, it is unticked unless the
    list already holds a tick of the user for it: the stored tick and the default tick do not apply. The stored
    settings of a camera go when a detection does not list it, so a camera that comes back would else be ticked
    by default, and Connect would open it. This applies to each row with `needs_detect`: a released camera, a held
    camera with no stored modes (cap 7.6 item 13) and a new camera whose read failed twice (cap 7.6 item 14).
    While cameras are open, the rule of Q1061 already lists each new camera unticked. A hung row is unticked in each
    case, also over a tick of the list. `selectedAfterDetect` takes `needsDetect` and `hung`.
  - The rescan shows no dialog of the recording guard (it waits instead), and a failed rescan shows its error
    in the error line, as Detect does [13D4 17].
  - On Linux and macOS the server sends no new count, so no rescan runs: Detect stays manual [cap 7.6].
- The automatic Detect: when the UI is connected and the list is empty, one effect sends one Detect. It is the
  effect of the camera settings overlay (`CamerasViewSettingsOverlay.tsx`). The camera page always mounts it; the
  Playback page mounts it only when a take is loaded. The camera list sends no automatic Detect (T-REQ-209) (CR17 of the user, 2026-12-16)
  [[ADR-32PN](../decisions/entries/32PN-choices-of-the-ui-store-lane-part-2.md)].
- The requests of the camera list pause while the list is not shown (the Playback page): the tick requests and the
  rescan. Each request that becomes due while the list is hidden waits. When the list shows again, it sends each
  request that is due at that time, one time, as at each other change. A Detect of the user (the menu) still goes
  while the list is hidden, and the closes and the renumbers that its answer adds wait in the same way. The automatic
  Detect of the overlay is not paused (T-REQ-205 to T-REQ-207). The reopen after an unplug also waits: it sees only
  the detections while the list is shown, so a camera that leaves or comes back while the list is hidden stays `dead`
  until Retry or "Update Cameras" [[ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md)]
  [[ADR-B07E](../decisions/entries/B07E-choices-of-the-ui-store-lane-part-1.md)]. A store listener sends these
  requests (`startCameraRequests` of `camera-listeners.ts`): the camera list starts it when it mounts and stops it when
  it unmounts. At the start and after each action, it sends the tick request, then the rescan when a value that blocks
  or starts it changed (T-REQ-206, T-REQ-207, T-REQ-213) [[ADR-32PN](../decisions/entries/32PN-choices-of-the-ui-store-lane-part-2.md)].
- A camera on the OpenCV source of Windows: the server sends no `too_slow` state and no `add_light`
  warning after the start-up (1.3c). The UI needs no change for this: `exposureRowText` shows no such text
  when the state and the warnings do not have them.
- A camera on the OpenCV source of Linux or macOS: 1.7. A camera with no working exposure control:
  its exposure row says "No manual exposure on this camera" and has no mode choice (1.9) [K3, B21].

### 1.8a Each setting applies at once

The rule [U Q1433]: each setting of the camera settings box goes to its camera when the user changes it. "Copy to N
others" is the only control that uses the button "Update Settings". "Clear" becomes "Reset".

- The box (`CameraGridSettingsModal.tsx`) opens from the settings button of a row of the camera list in the side bar
  (`CameraConfigSidebarPanel.tsx`, which `LeftSidePanelContent.tsx` mounts) and from the tile. It is the only settings UI of a camera in the app. The app did not mount `CameraConfigPanel.tsx`,
  `CameraConfigTreeSection.tsx`, `CameraConfigTreeView.tsx`, `CameraConfigTreeViewHeader.tsx` and
  `CameraConfigModal.tsx` since commit 05433c39e ("Update UI using Pooya's frontend code (#120)"): the row opens the
  box. They are deleted, with `CameraGroupTreeItem.tsx` and the panel files `CameraConfigExposure.tsx`,
  `CameraConfigResolution.tsx` and `CameraConfigRotation.tsx` [U Q1452, ADR-4E3A rule 7, ADR-KK0S]. Thus the rule of the side bar [U Q1437] and its per-camera
  reset [U Q1436] are the rules of the box. The row gets no reset button of its own [U Q1451] [SW0V 1].
- The trigger and the request of each control [U Q1433, Q1434] [SW0V 2, 3]:

  | Control | Trigger | Request |
  |---|---|---|
  | Rotate (segments) | the click of a segment | the change |
  | Resolution (list) | the pick of an item | the change; the camera reopens (cap 11.2) |
  | Exposure (Manual, Auto) | the pick of an item | the change; Auto searches on the open stream (1.2 (c)) |
  | Change exposure (number) | a click of minus or plus; in the number field, Enter or the blur of the field | the value at that time; a typed key sends nothing |
  | Focus slider, gain slider | the release: pointer up, key up, blur | the value at the release; a move sends nothing |
  | Focus button "Auto" | the click | `focus: 'auto'` (1.8) |
  | Reset (this camera) | the click, with no question | the defaults of this camera (below) |
  | Reset all (icon) | the click, then "Reset" in the question | the defaults of each camera (below) |
  | Copy to N others | the click | no request: it prepares the other cameras |
  | Update Settings | the click | each prepared camera (below) |
  | Search again | its rule of 1.8, not changed | its own request (1.5) |

- A change puts the new value into the desired config of the camera and into the stored settings. Then the UI
  sends one apply request (`POST /camera/group/apply`, no `retry_camera_ids`) with only this camera and its whole
  desired config. It sends it only when the camera streams (it is in the group in `ready`, `checking`, `too_slow` or
  `recording`), no lock of the next item applies, and its desired config differs from its applied config (the config
  of the camera in the live group, `areConfigsEqual`). A pure function `settingsRequest(cameras, applied, ids,
  differs)` of `camera-updates.ts` gives the configs, or null [SW0V 3].
- A change that the UI does not send stays in the desired config and in the stored settings [SW0V 6]:
  - a camera with no group, or an unticked camera: Connect or its tick sends it (1.8);
  - a `failed` or `dead` camera: "Update Cameras" or the Retry button of its tile opens it with that config (1.8);
  - a camera that a lock blocks (only a race: the controls are disabled): "Update Settings" sends it later.
- The stored settings follow the list. One listener of the store writes them after each action that adds or removes
  a row, or changes the tick or the desired config of a row (`startPersistingCameraSettings` of `camera-listeners.ts`).
  No reducer writes them. An action that changes none of these writes nothing: a live state that comes before the
  first detection, also one with a fall back to 30 fps, keeps the stored settings (T-REQ-210). The `AUTO` that an
  exposure search puts into the desired config is stored (T-REQ-211). After each change the stored settings equal the
  entries of the rows (T-REQ-212) (CR16 of the user, 2026-12-16)
  [[ADR-32PN](../decisions/entries/32PN-choices-of-the-ui-store-lane-part-2.md)].
- The lock of the controls of a camera (a pure function `settingsLock(camera, recording, loading, applyingIds)` of
  `camera-updates.ts`). The first row that applies gives the text [U Q1434, Q1435] [SW0V 4]:

  | Condition | Text (key) |
  |---|---|
  | A recording runs | "Stop the recording to change camera settings" (`stopRecordingToChangeSettings`) |
  | An apply request of the UI runs, and it holds this camera | "Applying…" (`applyingSettings`) |
  | An apply request or a detection of the UI runs (`loading` is not 0) | "Another camera change runs. Wait for it to end." (`otherCameraChangeRuns`) |
  | The camera is `starting` or `waiting` | "Opening…" (`cameraOpening`) |
  | The camera is `adjusting` | "Setting exposure…" (`settingExposure`) |

  While a lock applies, the box shows its text in one line under the header (a polite live region,
  `role="status"`, that stays mounted). Each control of the box is disabled, except "Search again" and the close of
  the box: the rows, "Copy to N others", "Reset" and the slider button "Auto". The slots `applyingIds` of the
  cameras slice hold the cameras of the apply request that runs.
- The refusal of a request [U Q1454] [SW0V 5]. A request that the server refuses (an HTTP error, for example 409 or 422) or
  that fails with no answer (a network error of the fetch): the error line of the camera list shows the reason, as
  today. The desired config of each camera of the request goes back to its applied config, so each control shows what
  the camera does. No request goes again by itself. Reason: a control that keeps a value that the camera does not have tells the user a wrong fact, and the
  user can pick the value again. An answer 200 that reports the camera as failed (`camera_failures`, for example a
  reopen that failed) keeps the change in the desired config, as today (`replacesDesired`,
  [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md)): "Update Cameras" or Retry opens the camera with it.
  A live change that the camera refused gives the chip of 1.8 (`control_change_failed`), and the desired config takes
  the value of the answer, as today.
- The loss of the server connection while a request runs (`serverDisconnected`) [SW0V 16]. The lock ends at once:
  `loading` becomes 0 and `applyingIds` becomes empty. The desired config of each camera of the settings request that
  runs goes back to its applied config. Nothing goes. The slot `applyRestore` of the cameras slice holds these applied
  configs and the `requestId` of the request; only the answer of that request uses them. The UI has no time limit of
  its own for a request, and it does not retry. Thus a server that hangs with the connection up keeps the lock until
  its answer or the loss of the connection. `loading` is the length of the list `loadingIds` of the request ids that
  run (`selectIsLoading`: not 0); the store keeps only the list [[ADR-32PN](../decisions/entries/32PN-choices-of-the-ui-store-lane-part-2.md)]. An end of a request that is not in the list (it ended after the loss) changes no part of the state of the
  request that runs now: not `loading`, `applyingIds`, `error` and `selectionSending` (T-REQ-204). An answer that comes after the loss is handled as an answer, but it does
  not put the applied config back again.
- A blur of the number field or an Enter with no edit by the user sends nothing [SW0V 2]. Only a typed value, or a
  click of minus or plus, is an edit. Reason: the field shows the exposure in the range -13 to -5, so a stored value
  outside that range (or null) differs from the shown value, and a blur alone must not write it to the camera.
- A slider value or a typed number that the user does not release before the box closes is not sent [SW0V 15].
- "Copy to N others" (`configCopiedToAll`) copies the settings of this camera, with no focus and no gain (1.8), into
  the desired config of each other camera. It sends nothing [U Q1433].
- The close of the box drops a copy that "Update Settings" did not send [U Q1457] [SW0V 18]. At the first "Copy to N
  others" since the box opened (or since the last drop), the box keeps the desired config of each other camera from
  before the copy. For a camera that streams, that is its applied config with any change of its own that still
  waits. A click of "Update Settings" or of "Reset" in the question of "Reset all" drops that memory, and the copy
  stays. At the close of the box (a click outside, Escape, or the unmount) with a memory, the desired config of each
  of these cameras goes back to it, also in the stored settings (`desiredConfigsSet`). The close sends no request.
  Reason: a later change of camera B sends the whole desired config of B; it must not carry a copied resolution and
  reopen B.
- "Update Settings" sends one apply request with each camera that streams, has no lock and has a desired config that
  differs from its applied config (`settingsRequest` with no `ids`). After "Copy to N others", these are the cameras
  that took the copy. A camera that does not stream keeps the copy for its next open. The button is enabled only
  when such a camera exists, no recording runs and no apply request or detection of the UI runs. It has no other
  use [U Q1433] [SW0V 7].
- A config mismatch: the desired config differs from the last config that an answer gave for the camera
  (`!areConfigsEqual(actualConfig, desiredConfig)`). The store does not keep it as a field: the camera-list harness
  computes it, and no component of the app shows it
  [[ADR-32PN](../decisions/entries/32PN-choices-of-the-ui-store-lane-part-2.md)]. Its meaning stays. A difference now comes
  only from "Copy to N others", from a change of a camera that does not stream, or from a change that a failed open
  kept. This lane adds no mark [SW0V 13].
- Reset of one camera: the button "Reset" in the footer of the box, with the tooltip "Reset this camera to the
  default settings" (`resetCameraTooltip`). It asks no question: it changes one camera, and the user can change it
  back [U Q1436, Q1453] [SW0V 8]. The desired config of the camera becomes `resetConfig(defaults, current, focusStatus)`
  of `camera-updates.ts`: the config of `createDefaultCameraConfig` (1280 x 720, rotation none, `AUTO` with
  `exposure` -7 and `exposure_found_at_fps` null, `focus` null, `gain` null) with the frame rate and
  `use_this_camera` of the current desired config. The frame rate stays because it is one value for all cameras
  (2.2). The tick stays. The stored entry of the camera takes the defaults. Then the rule of a change applies: one
  apply request for this camera.
- The defaults of focus and gain. A desired `focus` or `gain` of null tells the product to write nothing (1.8, [cap
  11.5.2]). Thus a null focus does not give auto focus back to a camera that holds manual focus. `resetConfig`
  therefore sets `focus: 'auto'` when the live status gives focus `auto: false` and `auto_supported: true`, as the
  button "Auto" does (1.8). Else it sets null: the camera keeps its own auto focus, or it has no auto focus. The
  answer gives null, and the stored entry holds null. A null gain in `AUTO` (the default mode) leaves the gain to the
  search (1.3d, [cap 11.5.5]) [SW0V 8].
- A reset of a camera that is already in `AUTO` starts no search: the server keeps the held value of a camera that
  stays in `AUTO` (`camera_loop.py` `_apply_change`). "Search again" searches [SW0V 14].
- Reset of all cameras: the icon button at the place of "Clear" in the footer of the box (the icon `clear-icon`),
  with the tooltip and the accessible name "Reset all cameras to the default settings" (`resetAllCameraSettings`).
  A click shows the question "Reset all cameras to the default settings?" (`resetAllQuestion`) in the footer, with the
  buttons "Cancel" and "Reset". "Reset" sets the desired config of each camera to `resetConfig` and the stored
  settings to these configs: no stored entry of before stays. Then one apply request goes with each camera that
  `settingsRequest` gives, as "Update Settings" does. The ticks stay. Reason: the old "Clear" ticked each camera,
  and while cameras are open a tick opens a camera [U Q1436] [SW0V 9]. The button is disabled while a recording
  runs or an apply request or a detection of the UI runs.
- During a recording each control of the box is disabled with the text of the lock, also "Copy to N others",
  "Update Settings", "Reset" and "Reset all". Thus no setting can stop a recording. The box does not call
  `requestGuardedAction` [U Q1435] [SW0V 10]. Its other users stay: Connect, Detect and "Close all cameras" of the
  camera list, Connect of the grid, the menu items "Connect cameras" and "Close cameras", the disconnect of the
  server, and the files that the app does not mount.
- "Search again" keeps its rule of 1.8: it is disabled while the camera does not stream, while a recording runs, and
  while a camera of the group is `starting`, `waiting` or `adjusting` (`searchBlocked`). The lock of this section
  does not disable it.
- The English texts go into `en-english.json`. The key `clearCameraSettings` leaves `en-english.json`; the other
  locale files keep it unused until a cleanup of the locale files, as the key `recommend` (1.8) [SW0V 12].

### 1.8b The order of the requests (camera safety)

These rules hold for each request that a setting of the box sends. The lane that built 1.8a had a camera-safety read of these rules before the push [U Q1438].

1. One apply request of the UI runs at a time, for all cameras. The server takes one change of the cameras of a
   group at a time: a second apply request gets HTTP 409 while one runs (2.4a item 7; `_check_busy` of
   `camera_group_manager.py`). Thus while an apply request or a detection of the UI runs, the controls of each camera
   are locked (1.8a), and no setting request goes. The UI does not queue a change: the disabled control cannot take
   it, and the box shows why.
2. A camera that is `starting`, `waiting` or `adjusting` is locked. The server refuses a changed config for it with
   HTTP 409 (agent 45). After a pick of a resolution, the request lock holds the camera until the answer, and the
   reopen ends inside the request (`request_runs`). For a camera in `AUTO` the search comes after the answer (1.3b).
   The UI lock of that search starts only when a live state shows the camera `adjusting`. In the gap between the
   answer and that live state the controls are enabled. A second pick in the gap goes, and the server refuses it with
   HTTP 409 (agent 45) with no camera write; the refusal rule of 1.8a applies. Thus no second pick can start a second
   reopen or a change during the search [SW0V 17].
3. No path sends a request for each move of a slider or for each typed key. A slider sends at its release, the
   number field at Enter or blur.
4. "Reset all" and "Update Settings" send one apply request for all their cameras, not one for each camera.
5. No request goes again by itself after a refusal or a failure. (The resend of a tick after a 409, 1.8, applies
   only to ticks.)
6. A setting request names only cameras that stream, and it has no `retry_camera_ids`. Thus it never opens or
   reopens a `failed` or `dead` camera (the Kiyo Pro wedge rule, [cap 8.2]).
7. The largest number of camera control calls of one user action. A setting of one camera is one apply request for
   one camera. A live change makes at most 3 bounded calls: exposure, focus and gain ([cap 11.2], [cap 11.5.4]). A
   change of the resolution reopens the camera: at most 3 restore calls at the close ([cap 11.5.3]), 1 read and 1
   focus write at the open, and in `AUTO` the search: 1 gain floor, at most 8 exposure trials, at most 8 sets of the
   gain walk and 1 last set (1.3, 1.3d). That is at most 23 control calls for one camera. "Reset all" and "Update
   Settings" cause at most this for each camera of the request: the same calls as one Connect of these cameras. [NV]
   The number 23 comes from the spec text. No count on a real camera exists.

### 1.9 Edge cases

- A camera with no working exposure control (`present: false`; on macOS no route that sets the
  exposure [ux 4.4.6]; or, outside certify, a model whose evidence gives each exposure route the
  result `no` [cert 2.5]; an `unproven` route still gives the control, a proposed choice, item 12 of
  [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md)) [K3]:
  - it has no `MANUAL` and no `AUTO`; its search is skipped, and it is never `adjusting`;
  - each open reads the controls (`set_controls({})`) before the first set, and such a camera then gets no exposure
    set [ADR-GEH0](../decisions/entries/GEH0-choices-of-code-step-3.md) item 4;
  - at each open, the warning `no_manual_exposure` comes (1.5), and the camera goes from `waiting`
    to `ready` with its start-up rate check, as a camera in `MANUAL` [B21];
  - a request that names an exposure (a mode or a value) for it is not refused: the server ignores
    the value, and the warning comes. This replaces, for exposure, the HTTP 422 of [cap 11.5]; focus and gain
    have no 422 since step 3c ([cap 11.5.4], [AP5N 15]);
  - the button and "Search again" skip it, and the response names it with the warning.
- A camera dies during the search: it is `dead` [cap 8.2]. The other searches go on. The response
  of the button has its failure in `camera_failures`. For a search at an open, the live state shows
  the camera `dead` with its failure [H1].
- A second press of the button, or "Search again", while a search runs: HTTP 409.
- An apply request for a camera in `adjusting`: HTTP 409, as for `starting` [agent 45 of cap].
- Unselect of a camera in `adjusting`: allowed. The search stops, and the camera closes. The search
  sets no value again: the close restores the controls [ux 4.7]. The same holds when the group
  closes the camera (1.3 item 6).
- The 60 fps mode where only one value keeps the rate (the C922): 1.3 item 4.
- A camera whose rate falls only for a time after a set: the 10 frames to settle cover the change.
  A camera that needs longer can fail a value that it can keep. T-REQ-23 records this.
- The button when some selected cameras do not stream (`failed`, `dead`): only the cameras that
  stream search. The response names the others in its detail as "not streaming".
- A camera in `AUTO` held at a value found at 30 fps, when the user picks 60 fps: it reopens at 60 fps
  and searches there before its check (1.3b, 2.4) [G1].
- A tick adds a camera while the others run: only the new camera searches (1.3b) [H2] (must 6 of
  [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)). A fifth camera that was never in the group gets no spare place: each camera
  reopens and searches, with the warning line of 1.8 (Q1055).
- An untick of a `failed` or `dead` camera, then a tick of it: the camera comes back `failed` or `dead`
  with its failure, and its process does not start. Only "Update Cameras" (`retry_camera_ids`) opens it
  again [cap 8.3] [U Q1078]. Thus two clicks cannot reopen a wedged camera (the Kiyo Pro
  wedge rule, [cap 8.2]). The one exception is a camera whose device left and came back since the last open attempt of the camera: a detection that completed did not list its device, or a device notice named its removal, and a later detection lists it again: the tick then opens it (1.8) [U Q1711].
- A tick or an untick during a recording: the checkbox is disabled (1.8) (Q1054), and the server
  refuses each change during a take (D36).
- A camera is unselected while the other cameras search at an open: the others go on. A record
  start waits for each selected camera only [cap 9.4].

### 1.10 Changes to windows-capture.md

Applied on 2026-11-20 in [`windows-capture.md`](windows-capture.md) sections 1.3, 3, 4.3, 8.1 to 8.4,
9.1, 9.3, 9.4, 10.1, 10.4, 11.1 to 11.3, 11.5, 12, 14.1, 16.2, 16.3 and 20 (the note at its top).
The text below is the record of the change.

Change to section 1.3 (the item of D44): "A change of the UVC power line frequency control and a
flicker measurement [D44]. The "Add light" text of the exposure search is in
[`camera-requests.md`](camera-requests.md) 1.5 (2026-11-20)."

Change to section 3: add the row "`skellycam/core/camera/capture/exposure_search.py` | The exposure
search of `camera-requests.md` 1.3: the values, the choice, the flag `add_light`. Pure functions,
with the frame feed of the loop."

Change to section 4.3, row "Control thread": add "During an exposure search, it does each set of the
search, and it holds its read each second (`camera-requests.md` 1.3)."

Change to section 8.1: add the row "| `adjusting` | The exposure search runs on the open stream: at
an open of a camera in `AUTO`, after a change of the rate, or on request (`camera-requests.md` 1.2,
1.4). | yes | yes |". In the row `starting`, add "A camera in `AUTO` has no rate check here
(`camera-requests.md` 1.3b)." In the row `waiting`, write "Warm-up done and rate check passed (a
camera in `AUTO`: warm-up done)."

Change to section 8.2: the row "| `waiting` | no selected camera is in `starting` | `ready` |" becomes
two rows: "| `waiting` (a camera in `MANUAL`) | no selected camera is in `starting` | `ready` [D21]
|" and "| `waiting` (a camera in `AUTO`) | no selected camera is in `starting` | `adjusting`
(`camera-requests.md` 1.3b) |". Add the rows "| `ready`, `too_slow`, `checking` | the button,
"Search again", or a change of the mode from `MANUAL` to `AUTO` | `adjusting` |" and "| `adjusting` |
the search ended (with its result, or with the old setting after a failure) | `checking` |". Add
`adjusting` to the "From" cells of the rows "device removed; 2 s without a frame", "a bounded call
times out" and "unselect".

Change to section 8.3: add the row "| `adjusting` | blocked | refused | no effect | allowed |".

Change to section 8.4: add "`exposure_search` is null or the result object of `camera-requests.md`
1.5. `warnings` also holds the items of the camera process (`add_light`, `exposure_search_failed`,
`no_manual_exposure`) and of the main process (`rate_fallback`, `start_failure`), with the owners and
lifetimes of `camera-requests.md` 1.5. The route `GET /camera/group/state` returns the same state as
the `app_state` message of the websocket (`camera-requests.md` 1.5)." (Changed on 2026-11-20,
[ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).)

Change to section 9.1, step 5: "Set every control of the config (section 11). A camera in `AUTO`
sets its held value as a manual value. Its exposure search runs after the warm-up, in the state
`adjusting` (`camera-requests.md` 1.3b)."

Change to section 9.3: add "For a camera in `AUTO`, the 15 s count from the open to the end of the
warm-up. The exposure search has its own limit (`camera-requests.md` 1.3b)."

Change to section 10.1: add "A camera in `AUTO` has no start-up rate check. The check of 10.2 after
its exposure search judges it (`camera-requests.md` 1.3b)."

Change to section 10.4: replace the text with the server reason of `camera-requests.md` 1.5a:
`declared 30.00 fps, measured 25.76 fps. Camera is slow. Try adding more light`.

Change to section 11.1: replace the section with:

"- Modes: `MANUAL` and `AUTO` (`camera-requests.md` 1.1). `AUTO` is the exposure search of
  SkellyCam. It runs at each open, at a change of the rate and when the user asks, and it holds its
  result. A camera in `MANUAL` never searches. The auto exposure of the camera is never set on a
  native source, except by the restore at the close (`unix-capture.md` 4.7). This replaces the modes
  of D29 for exposure.
- The value keeps the unit of today: a power of two in seconds (-7 = 1/128 s) [D35].
- The search, its values, its frames and its rate guard: `camera-requests.md` 1.3. The held value:
  1.3a. The search at an open: 1.3b."

Change to section 11.2: add "A change of the mode from `MANUAL` to `AUTO` of a camera that streams
starts the exposure search on the open stream (`camera-requests.md` 1.2). A change from `AUTO` to
`MANUAL` is a live set of the value. A reopen of a camera in `AUTO` for a change of resolution or
rate runs the exposure search after the warm-up, in place of the start-up rate check
(`camera-requests.md` 1.3b)."

Change to section 11.3: the kinds are `auto_control`, `mixed_rate`, `control_change_failed`,
`add_light`, `exposure_search_failed`, `no_manual_exposure` and `rate_fallback`. On a native source,
`auto_control` no longer comes for exposure.

Change to section 11.5: add "A request that names an exposure for a camera with no working exposure
control is not refused. The value is ignored, and the warning `no_manual_exposure` comes
(`camera-requests.md` 1.9). The HTTP 422 stays for gain and focus."
(Step 3c, 2026-12-08: the last sentence no longer holds. Focus and gain have no 422; [cap 11.5.4], [AP5N 15].)

Change to section 9.4: add "This pause is internal. The public pause route
`PUT /camera/group/all/pause` (and the older `GET /camera/group/all/pause_unpause`) is removed. The pause of the UI is a display freeze and does not
touch the cameras (`camera-requests.md` 1.3b)."

Change to section 12, row `set controls`: "each control set and read-back at start". The example
reason becomes the server reason of `camera-requests.md` 1.5a.

Change to section 14.1: add "On the OpenCV source of Linux and macOS, the forced auto exposure stays
as an exception to the rule of `camera-requests.md` 1.1, and the exposure mode choice and the
exposure search are not offered for such a camera (`camera-requests.md` 1.7). The native sources
search."

Change to section 16.2:

- Each test that does not name an exposure mode uses `MANUAL -7`, so that the new default `AUTO` does
  not change its result [B12].
- T-CAP-18: the reason is the server reason of `camera-requests.md` 1.5a.
- T-CAP-34: the fake camera reports its exposure in auto (a script value), with the config in
  `MANUAL`; the rest stays. The reason: a config cannot ask for the camera auto exposure now.
- T-CAP-41: `MANUAL -7` and `AUTO` held at -9 with a brightness model in the fake. `MANUAL` opens
  with one manual set and no search. `AUTO` opens with one set of -9, then searches after the warm-up
  [G1]. `RECOMMEND` is read as `AUTO`, and it searches [G6].
- T-CAP-42: the fake reports its exposure in auto with no set through the config; the rest stays.
- T-CAP-53, T-CAP-94: the reason is the server reason of 1.5a.
- T-CAP-55: "in `AUTO`, with the exposure search at the open" in place of "with auto exposure".
  T-CAP-96 is retired with T-CAP-92 to T-CAP-98 (item 10 of ADR-22EJ): no change.
- T-CAP-104 case 1: on Windows the OpenCV source searches (1.7), so no `auto_control` comes; on Linux
  and macOS the warning comes (1.7).
- T-CAP-77: exposure leaves the test; it reads the auto focus only.
- `skellycam/tests/capture/capture_hardware.py` `SLOW_REASON`: the new forms.

Change to section 16.3: T-CAP-55 is "a dark room with the exposure search".

Change to section 20: add a note after D29: "Note: for exposure, JK79 of 2026-11-20 (which
supersedes C4FZ) replaces the modes of D29
([ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md))." Add the
same note after D44 for the "exposure advice", after D45 for the USB link display, and after D25 for
the text of a slow camera.

### 1.11 Tests

| ID | Kind | Set-up | Pass criterion |
|---|---|---|---|
| T-REQ-01 | fake | One fake at 30 fps, `ready` in `MANUAL -7`, `brightness` = (-12, 10), (-11, 20), (-10, 40), (-9, 70), (-8, 110), (-7, 150), (-6, 190), (-5, 230); rate 30 at each value; apply `AUTO`. | The fake gets the sets -12 to -5 in order, then -9 (-8 is nearest to 127.5, then one darker). The config holds `AUTO`, -9, `exposure_found_at_fps` 30. No `add_light`. State `adjusting`, `checking`, `ready`. |
| T-REQ-02 | fake | As T-REQ-01, with a new script field `rate_by_exposure` = (-6, 15), (-5, 15); press the button. | Open count stays 1; the JPEG ring name does not change; the ring gets frames during the search; state `ready` → `adjusting` → `checking` → `ready`; result -9: -6 and -5 are never kept; the trials of -6 and -5 have `kept_rate: false`. |
| T-REQ-03 | fake | The C922 pattern: mode 60 fps; `rate_by_exposure` 60 at -7 only, 29.7 at each other value; brightness nearest to 127.5 at -6; press the button. | Result -7 (-6 did not keep the rate; -8 did not keep it, so no offset). A rate is measured at each of the 8 values. |
| T-REQ-04 | fake | Brightness 50 at -5, darker below; rate 30 at each value; press the button. | Result -6; `add_light` true; the response and the status `warnings` hold `add_light` with the text of 1.5; the camera is `ready`. |
| T-REQ-05 | fake | The generic camera: 25.76 fps at each value; `ready` with `MANUAL -7`; press the button. | The search fails; the last set is `MANUAL -7`; the warning `exposure_search_failed` with its text; the camera then runs the check of [cap 10.2] and is `too_slow`, and it stays in the gate with its preview. |
| T-REQ-06 | fake | Connect one fake with `AUTO`, `exposure` -7 and `exposure_found_at_fps` `None`, with the brightness and the rates of T-REQ-01. | One set of -7 at step 5; no start-up rate check; the states `starting`, `waiting`, `adjusting`, `checking`, `ready`; the apply answers only when the camera is `adjusting` (or later), not at `waiting`; the fake holds its frames after the first set of the search until the response is read, so the response has the camera in `adjusting`, with `exposure` -7 and `exposure_found_at_fps` `None` in its config; then the sets -12 to -5, then -9; open count 1; the ring gets frames during the search; at the end, the live state holds `AUTO`, -9, `exposure_found_at_fps` 30 and `exposure_search.count` 1 [G1, G2, B1, H1, B20]. |
| T-REQ-07 | fake | The image follows a new exposure only from the 3rd frame after the set; frames that arrived before the set returned have the old brightness; press the button. | Result as in T-REQ-01; the brightness of each trial is the value of the 10th frame that arrived after the set returned. |
| T-REQ-08 | fake | One value at 10 fps, the others at 30, on the virtual clock; press the button. | The search leaves the slow value at `t_a + 30 / (0.97 x 30)` s, ±25 ms; that trial has `kept_rate: false`. |
| T-REQ-09 | fake | Each value at 5 fps (the fake still delivers); press the button. | The search fails at 20 s (±0.25 s) of the virtual clock; the old setting is set again. |
| T-REQ-77 | fake | The model of T-REQ-01; at -8 the frame `s_a + 30` comes 50 ms late, and the camera keeps 30 fps. Then -8 at 28.1 fps for each frame; then -8 at 25 fps. | No case without a repeat has a `first_fps`. First case: the early decision reads 28.1 fps; -8 is measured again over 60 intervals (30 fps) and kept, so the result is -9, not -7; `first_fps` is 28.1; the search takes about 1.0 s more than with no borderline value. Second case: -8 is measured again and dropped, with a `first_fps`. Third case: -8 is measured one time (25 fps is more than 10 % below 30), dropped, `first_fps` null. Each value is set one time (1.3 item 2.7). |
| T-REQ-80 | fake | One value, mode 30 fps, 600 runs with seeds; arrival jitter: gaussian with sd 2 ms, and 3 % of the frames 10 to 30 ms late, with the cadence kept. The value at 29.0 fps with and with no repeat; at 30.0 fps with the repeat. | At 29.0 fps the repeat keeps the value at most 1 point more often than no repeat; at 30.0 fps each run keeps it (1.3 item 2.7). |
| T-REQ-78 | fake | One fake with the brightness of T-REQ-01; apply `MANUAL -2`; press the button; apply `MANUAL -2` again; then apply `MANUAL -7`. | The first response has `warnings` with the item `exposure_clamped` (control `exposure`, the text of 1.5); the config holds -5; the status `warnings` hold the same item; after the button the camera is in `AUTO` and the status has no `exposure_clamped`; the third response and the status have it again; after the last apply the status has no `exposure_clamped` (1.1, 1.5). |
| T-REQ-79 | fake | Two fakes `ready`; one stops delivering and its camera process ends; then the other stops. | `alive` of `GET /camera/group/state` is true at the start and after the first death; false when both are `dead` (1.5) [ADR-NYT6](../decisions/entries/NYT6-choices-of-fix-lane-2.md). |
| T-REQ-10 | fake | Two fakes `ready`, A and B in `MANUAL`; apply B with `AUTO` only. During the search of B: a record start; an apply that changes the size of B. | Only B searches; A gets no set call; the rings of A and B get frames at each gate round during the search; the record start gets 409 that names B and `adjusting`; the apply gets 409. |
| T-REQ-11 | fake | A recording runs with two fakes. Press the button; send "Search again" for one camera; send an apply with `AUTO` for one camera. | Each gets 409; the fakes get no set call; the configs do not change. |
| T-REQ-12 | fake | Connect, reopen by a size change, reopen by a rate change, and "apply again" after a fail, each with one fake in `AUTO` held at -9 (`exposure_found_at_fps` 30) and the brightness of T-REQ-01 at each rate. In the reopens, the request holds `exposure` -5. | Each open gives one set of -9 at step 5, not -5 [A8], then a search after the warm-up [G1]; each ends with -9 and `exposure_found_at_fps` at the mode rate of that open. |
| T-REQ-13 | fake | Three fakes `ready`: two `MANUAL`, one `AUTO`; press the button; then press it again while it runs. | Each camera searches one time and ends in `AUTO` with its own value; the response has `results` for the three; the second press gets 409; `exposure_search.count` of each camera is one more than before the press [B20]. |
| T-REQ-14 | fake | Apply requests with `RECOMMEND`, `AUTO`, `MANUAL`, `CAMERA`; a connect with `RECOMMEND`; a new `CameraConfig()`. | `RECOMMEND` is stored as `AUTO`, and the connect searches [G6]; `CAMERA` gets 422; the default is `AUTO`, -7, `exposure_found_at_fps` `None` [G1, H7]; an apply of the current config with another `exposure_found_at_fps`, `camera_index` and `camera_name` while the camera is `adjusting` gets no 409 and no set call, and the new `camera_index` and `camera_name` are stored (1.5). |
| T-REQ-15 | fake | A spy on `set_controls` of the fake in each test of this table and in T-CAP-41. | No call with `ControlSetting(auto=True)` for exposure, except the restore at the close of [ux 4.7], which comes after the last frame is taken and only for a camera whose exposure was in auto before the open [K4]. |
| T-REQ-16 | fake | `ready` with `AUTO -9`, found at 30; apply `MANUAL -7`. | One live set of -7; no search; state `checking`, then `ready`; `exposure_found_at_fps` is `None`. |
| T-REQ-17 | fake | `live_set_faults`: the set of -9 returns an error; then the set of -9 reads back -8; then each value is slow so that the search passes 20 s (virtual clock); press the button each time. | The search fails each time; the last set is the old setting; `exposure_search.reason` is `set-failed`, `readback-differs`, `timed-out`; `exposure_search_failed` has the text of 1.5 for each reason; the camera stays open. |
| T-REQ-18 | fake | Three fakes search; one gives device removed during its search. | That camera is `dead`, with no restore set; the two others end their searches; `camera_failures` holds it. |
| T-REQ-19 | fake | Cameras in `MANUAL` that fail the start-up rate check at 30 and at 60; one camera in `AUTO` at 30 that delivers 25.76 fps at each value. | The two reasons have the form `declared 30.00 fps, measured 25.76 fps. Camera is slow. Try adding more light`, to the character, with no ` Or choose 30 fps.` [G3, H5, B8]; the `AUTO` camera gets no start-up reason, and it is `too_slow` after its search and its check (1.3b). At 60 the fall back of 2.4 follows, so the reason at 60 is read in the log line of the failure (2.4a item 8). |
| T-REQ-20 | fake | A fake with no exposure control (`present: false`); connect it in `AUTO`; press the button; apply `MANUAL -7` for it. | No search and no `adjusting` at the connect; the start-up rate check judges it as for `MANUAL`; the warning `no_manual_exposure` with the text of 1.5 at the open; the button skips it and names it with the warning; the apply gets no 422, and the fake gets no exposure set [K3, B21]. |
| T-REQ-21 | fake | (1) The OpenCV fake with the platform read as Linux, then as macOS: press the button; send "Search again"; apply `AUTO` on a running camera; connect a fake in `AUTO`. (2) A native fake source with the platform read as Linux, then as macOS: connect in `AUTO`. | (1) The button and "Search again" get 422 with the text of 1.5; the apply sets no value through a search; `_apply_exposure` sets the camera's auto exposure for `MANUAL` and `AUTO` on both systems (1.7); the connect runs no search, and no camera is `adjusting` (1.7). (2) The camera searches at the open as on Windows, with the same states [K2]. |
| T-REQ-22 | fake | "Search again" for one of three `ready` fakes; then the body with a camera ID that is not selected. | Only that camera searches; the others get no set call; the second request gets 422. |
| T-REQ-42 | fake | Three fakes connect in `AUTO` at 30 (a new group), each with its own brightness model; one fake takes 1 s longer to open. During the searches, a record start. | No camera is `adjusting` before the last camera leaves `starting`; then the three are `adjusting` together; the apply answers only after each camera is `adjusting` (the fakes hold their frames after the first set of each search until the response is read), with the three in `adjusting`, and not after the searches; the record start gets 409 that names each camera and `adjusting`; during its search, the status of each camera has `exposure_search.state` `"running"`; the rings get frames; the live state holds the three results after the last search [G2, B1, H1]. |
| T-REQ-43 | fake | Two fakes `ready` in `AUTO`, held at -9 and -8. An apply adds a third fake in `AUTO` (a tick, 1.8): a camera selected again after an unselect, and a camera that was never in the group (a spare place, [cap 11.3]). | Only the third camera searches; the two others get no set call and stay `ready` at -9 and -8; their rings get frames during the search; a record start during the search gets 409 that names the third camera [H2]. |
| T-REQ-44 | fake | The generic camera (25.76 fps at each value) connects in `AUTO` held at -7, found at 30. | No `failed` state and no start-up reason; the search fails with `exposure_search_failed`; the last set is -7; `exposure_found_at_fps` stays 30; the check gives `too_slow`; the camera stays in the gate with its preview [H3]. |
| T-REQ-45 | fake | One fake in `MANUAL -6`: connect; a reopen by a rate change; "apply again" after a fail. | No search in any case; one set of -6 at each open; the start-up rate check of [cap 10.1] judges each open; `waiting`, then `ready` [G1]. |
| T-REQ-46 | fake | On the virtual clock: one fake in `AUTO` whose warm-up ends 4 s after the open, and whose search takes 13 s (one value kept, each other value slow). | The camera does not fail with "not ready in 15 s"; the search ends with the kept value; the limit of 20 s of the search counts from its first set [B3]. |
| T-REQ-47 | fake | One fake connects in `AUTO` with the model of T-REQ-01. A client with no websocket reads `GET /camera/group/state` each 0.5 s from the apply to the end of the check. A hook calls `CameraGroupManager.to_state_dict()` in the same handler as each read. | Each body equals the dict of the hook of the same read; the camera is `adjusting` with `exposure_search.state` `"running"`, then `checking`, then `ready`; the last read holds `configs` with -9 and `exposure_found_at_fps` 30; no body has a field `paused` [H1, B15, K1]. |
| T-REQ-48 | fake | A group runs. Send `GET`, `PUT` and `POST` to `/camera/group/all/pause`, and `GET` to `/camera/group/all/pause_unpause`. | No pause route exists: each request gets 404 or 405, and no camera pauses [K1]. The tests of `skellycam/tests/capture/test_camera_control_contract.py` and `test_camera_router.py` hold these cases already; T-REQ-48 cites them. |
| T-REQ-49 | ui-unit | `copyHeldValues(desired, state)`: a camera with `exposure_search.state` `"running"`; the same camera with `"done"`, `exposure` -9 and `exposure_found_at_fps` 30 in `configs`; a camera with `"failed"`; a camera in `MANUAL`. | Only the `"done"` camera changes its desired config: -9 and 30; the others do not change [B14]. |
| T-REQ-62 | fake | Two fakes `adjusting` at an open. Unselect one; then close the group while the other searches. | The unselected camera closes, its search stops, and it gets no set of the old value: only the restore of the close [ux 4.7]; the other search goes on until the group closes; then that search fails with no restore set of its own; no camera is `failed` [H3]. |
| T-REQ-63 | fake | A set call of the search hangs (`live_set_faults` hang). | The camera fails or dies by [cap 6.6], the process ends hard, and no restore set comes (1.3 item 7). |
| T-REQ-64 | fake | A spy on the read each second (`set_controls({})`) during a search. | No read from the first set of the search to its end; the reads come again after the search (1.3, A4). |
| T-REQ-65 | fake | Two fakes at 30 fps, push sources, on the virtual clock; B delivers 15 fps at -5 and -6. A searches while B is at -6 (a new search on B at the same time). | The trials of A keep the rate at each value; A gets no early decision for a frame that arrived in time and waited at the gate [cap 10.2 agent 88]. |
| T-REQ-66 | fake | One fake `starting`, then `waiting`; press the button and send "Search again" in each state. | 409 each time; the detail names the camera and its state (1.5). |
| T-REQ-67 | fake | One fake `starting`, then `waiting`; apply 60 in each state. | 409 each time; nothing reopens (2.7). |
| T-REQ-68 | fake | A search ends with `add_light`. Then a live change of gain (3c), an apply with the same config, a record start and stop, and an apply with `MANUAL -7`. Then a fall back of 2.4 writes `rate_fallback`; its reopen and its "apply again" run; then a new apply request. | `add_light` stays in the status `warnings` after the first three; it goes after the apply with `MANUAL -7`; `rate_fallback` survives the reopen and the "apply again" of the fall back, and goes at the new apply request; the record items of `warnings` still clear at the stop (1.5). |
| T-REQ-69 | fake | Three fakes: one `ready`, one `failed`, one `dead`; press the button. | Only the `ready` camera searches; the response detail names the two others as "not streaming" (1.9). |
| T-REQ-70 | ui-unit | `normalizeExposureMode(config)` with `RECOMMEND`, `AUTO` and `MANUAL`, as the store loads saved settings. | `AUTO`, `AUTO`, `MANUAL`; the other fields do not change [G6]. |
| T-REQ-71 | ui-manual | The pause button while the cameras stream, while a camera is `adjusting`, and during a recording. | The tiles keep the shown frame (`setStreamPaused` of `MainTabPanel.tsx`); no request goes to the server; the camera rows still change when a new live state arrives; un-pause shows the current frame [K1]. |
| T-REQ-72 | fake | Run `await CameraGroupManager.search_exposure(camera_ids=None)` with no HTTP server, then `POST /camera/group/exposure/auto` on a second group with the same fakes. | The two responses are equal, apart from the measured times; the states and the `count` move in the same way [B18]. |
| T-REQ-27 | ui-unit | `exposureRowText`: `MANUAL -8`; `AUTO -8` found at 30 with mode rate 30; `AUTO` with no held value after a failed search (`exposure_search` `failed`, count 1); a camera in `adjusting`; `too_slow` in `MANUAL` and in `AUTO`; an `add_light` warning; an `exposure_clamped` warning in `MANUAL` and in `AUTO`; `MANUAL` step 2 and `AUTO` step 5 on a route with `exposure_unit` `ev`; `too_slow` with `measuredFps` 31.42 at mode rate 30; an `exposure_search_failed` warning in `MANUAL`; a `no_manual_exposure` warning in `AUTO`. | `E:-8`; `E:-8 auto`; `No working exposure found at {{fps}}fps - Try adding more light` (the English text before `fps` is put in) [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md); "Setting exposure…"; `Camera is slow. Try adding more light` for both `too_slow` cases, to the character [G3]; "Add light"; "The longest manual exposure is -5. The camera uses -5." in `MANUAL` only; `E:3/8` and "Auto: step 6 of 8", with no time label; `The camera delivers more frames than its mode rate` for the fast camera; `E:-8` and the no-working-exposure text; "No manual exposure on this camera" with no chip. Each case gives at most one message [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md). No case gives a "Found at" text [B9]. |
| T-REQ-105 | ui-browser | The harness page `camera-list` with four fake cameras in a group: three `ready` and one ticked and `failed` (so "Update Cameras" shows, Q1052); then each camera `ready` (no "Update Cameras"). Windows 560, 800, 1280 and 1600 px wide, 900 px high. | Each button of the header is inside the box of the sidebar panel, and `elementFromPoint` at its centre gives that button; the right edge of the last button is within 8 px of the inner right edge of the header; the auto-set exposure button shows no text, has the icon `autoexposure-icon` and the accessible name "Auto-set exposure (all cameras)" (1.8) [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). |
| T-REQ-106 | ui-unit | `placeTooltip(anchor, size, viewport, position)` of `tooltip-place.ts`: each `TooltipPosition` with room; the Detect case (anchor 17 to 45 px from the left, `pos-bottom`, a tooltip 140 px wide); an anchor at the right edge with `pos-bottom-left`; `pos-top` at the top edge; `pos-bottom` at the bottom edge; `pos-left` at the left edge; a tooltip wider than the window. | The box is at least 8 px inside the window, or 8 px from the left edge when it is wider than the window; the side is the named side when it has room, else the other side; the arrow points at the centre of the anchor and is at least 12 px from each end of the box (1.8). |
| T-REQ-107 | ui-browser | The page `camera-list` (three cameras open, one `failed`, so "Update Cameras" shows, Q1052) at 560, 800 and 1280 px wide, and the host view of the player with a take of 2 cameras at 800 and 1280 px (`skellycam-ui/src/components/playback/tests/browser/`; it hides the sync info, so it has 7 controls with a tooltip). Each button and cell with a tooltip: a pointer hover; each one that takes the focus: a focus (`focus()`). Then a `PromptTooltip` 20 px from the left edge of the page `camera-list`, on its left side. The shared walk is `src/components/ui-components/tests/harness/tooltip-walk.ts` ([ADR-B4CD](../decisions/entries/B4CD-choices-of-the-second-ui-review-lane-a.md) item 13). | One tooltip shows, in the layer, with the text of the in-place tooltip of that host; its box is at least 8 px inside the window; `elementFromPoint` at its centre is inside it; it hides when the pointer leaves or the focus goes; no in-place copy shows; each host of the page shows its tooltip. The prompt is at least 8 px inside the window, and its close button removes it (1.8). |
| T-REQ-108 | ui-browser | The page `camera-list`; the settings box of camera 0; each drop-down with each of its options selected; each list open. | The button of a drop-down is at least as wide as its widest option text and keeps its width when the selection changes; in the open list, each option text shows in full (`scrollWidth` not more than `clientWidth`) inside the list (1.8). The harness page waits for its web font before a test starts: no FontFace of the family Inter is still unloaded when `launch` returns (each loaded: the app bundles the font, T-REQ-157). |
| T-REQ-109 | ui-browser | The page `camera-list`: the settings button of camera 0 closed, open, then closed; then the settings button of camera 1 while the box of camera 0 is open. | Closed: the icon `settings-icon` and `aria-expanded="false"`. Open: the same icon (never `close-icon`), `aria-expanded="true"`, and a background colour that differs from the closed one by a contrast of at least 1.5:1. The second button closes the first box and opens its own: one box at a time (1.8) [Q1050]. |
| T-REQ-110 | ui-unit | `selectionRequest(cameras, groupConfigs, pending, blocked)`: no group; `blocked`; a pending tick of a camera not in the group; a pending untick of a camera of the group; a pending tick then untick of a camera not in the group; a pending virtual camera; a pending ticked `failed` camera of the group; a pending camera of the group with a new number; a pending ID of the group with no row; a pending tick of a camera at 30 fps while the group runs at 60 fps; a camera with no pending change. | null; null; that camera with `use_this_camera` true and its desired config; that camera with false; null; null; null (no retry); its applied config with the new number, true; its group config with false; each camera of the group with its applied config at 30 fps and true, and the new camera; nothing for it (1.8) [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). |
| T-REQ-111 | ui-unit | `selectedAfterDetect` for a new camera with a stored tick, with and without an open group; for a camera of the list; for a virtual camera; for a camera of the group with no row before. `pendingAfterDetect` with an open camera whose number changed and an ID of the group with no row. `pendingAfterReject` with the codes `409` and `422`. | Ticked with no group, unticked with a group (Q1061); the old tick; unticked; ticked; both IDs; the sent IDs back in the pending list for `409` only (1.8) [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). |
| T-REQ-112 | ui-unit | `selectionRowKey` for a ticked camera `starting`, `waiting`, not in the group and in transit, not in the group and not in transit, `failed`; an unticked camera in the group in transit and not in transit; any camera with no group. | `cameraOpening` ("Opening…") for the first three; null; null; `cameraClosing` ("Closing…"); null; null (1.8). |
| T-REQ-113 | ui-unit | `exposureRowText` for `AUTO` with no held value: no group (`search` undefined); in the group with `search` null (`starting`); `running` with count 1 in `adjusting`; `failed` with count 1; `done` with count 0. | `E: auto` with no row text; `E: auto`; "Setting exposure…"; the no-working-exposure text of 1.5a [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md); `E: auto` (1.8, Q1056 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)). |
| T-REQ-114 | ui-browser | The page `camera-list` with four fake cameras, three in a group and `ready`, the fourth unticked; the apply route answered by the test (`holdApplies` of the harness page). Tick the fourth; while its request is held, untick camera 1 and tick it again, and untick camera 2; release. Then a recording runs. Then camera 3 `failed` in the group. | The first request holds only the fourth camera with `use_this_camera` true, and its row shows "Opening…" in its `role="status"` element, which is mounted, empty, before the tick; no "Update Cameras" shows; after the release one request holds only camera 2 with false; during the recording each checkbox is disabled, a hover of it shows the tooltip "Stop the recording first" in the layer, and its `aria-describedby` names an element with that text; with camera 3 `failed`, "Update Cameras" shows, and its request holds only camera 3 in `retry_camera_ids` (1.8) [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md). |
| T-REQ-115 | ui-browser | The page `camera-list` with a tile of camera 0 (`CameraGridCell`): open the box from the row, then from the tile, then from the row again. | One camera settings box at a time: after the tile opens it, the row button has no pressed shade and `aria-expanded="false"`, and the tile button has both; the reverse after the row opens it (1.8, Q1050 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md); item 19 of [ADR-B4CD](../decisions/entries/B4CD-choices-of-the-second-ui-review-lane-a.md)). |
| T-REQ-116 | ui-browser | The page `camera-list` with four fake cameras, three in a group; the apply route answered by the test. (A) Tick camera 3; while its open is held, untick it; release; then a live state with camera 3. (B) Untick camera 2; while its close is held, tick it; release; then a live state with no camera 2. | (A) The second request holds only camera 3 with `use_this_camera` false, and it goes after the release, before the live state. (B) The second request holds only camera 2 with true. In each case two requests in total, and the last tick wins (1.8) [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. |
| T-REQ-117 | ui-unit | `selectionRequest` with `answered`: a pending ticked camera that the live group holds but the last answer closed; a pending unticked camera that the live group lacks but the last answer opened; at Q1053, a group at 60 fps with a `failed` camera. | An open with its desired config; a close; each camera of the group at 30 fps, the `failed` one too, and the new camera (1.8) [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. |
| T-REQ-118 | fake | Two fakes at 60 fps in a group, one `dead` (device removed); a third fake joins at 30 fps with the live one at 30 fps, first without the `dead` camera, then with it at 30 fps. | Without it: HTTP 422 (the `dead` camera counts at 60 fps). With it: 200; the `dead` camera stays `dead` with no new open, `camera_not_retried` names it, its config is at 30 fps; the third camera joins (1.8, [cap 8.3]) [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. |
| T-REQ-119 | ui-browser | The page `camera-list` with four fake cameras, three in a group, camera 2 `dead`; the test answers the apply route and leaves camera 3 out (no spare place), and answers the close of all cameras. Tick camera 3. | After the close, the second request holds cameras 0 to 3 with `carry_failures` true and no `retry_camera_ids`; camera 2 stays ticked and failed; the warning line (`role="status"`) names camera 2 in the label form (1.8, Q1055) [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. |
| T-REQ-120 | ui-unit | `reopenConfigs(selected, cameras)` with a `connected`, a `failed` and a `dead` camera. | The configs of the three cameras; the two failed ones in `failedIds`, for the warning line (1.8) [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. |
| T-REQ-121 | ui-browser | As T-REQ-119; then a live state of the new group (cameras 0, 1, 3, and 2 `dead`, as the server carries it); then a pick of a rotation in the settings box of camera 0 (a settings apply, changed on 2026-12-09, 1.8a); then "Update Cameras". | Camera 2 stays ticked and shows as failed with its failure; the settings apply holds only camera 0, with no retry list (1.8b item 6); "Update Cameras" shows, and its request holds only camera 2, in `retry_camera_ids` (1.8) [U Q1078]. |
| T-REQ-122 | ui-unit | `selectionRequest` with a pending ticked camera that is `failed` (status `error`) and not in the group. | null: no open (1.8) [U Q1078]. |
| T-REQ-126 | ui-browser | As T-REQ-121: (A) then the server is lost and found again, with the new group still holding camera 2 `dead`; (B) a live state of the old group (camera 2 `dead`) comes late, before the one of the new group. Tick camera 2 off and on in each case. | Camera 2 shows as failed; the untick sends a close and the tick an open of camera 2, each with no `retry_camera_ids`, so the server keeps it `dead` with no process (8.3 [cap], T-CAP-186) (1.8) [U Q1078]. |
| T-REQ-127 | ui-browser | Tick camera 3 with no spare place; the reopen is answered; a live state of the old group (no camera 3) comes late; untick camera 3. | The untick sends a close of camera 3: the answer of the reopen counts, although the reopen closed the cameras (1.8). |
| T-REQ-123 | ui-browser | Tick camera 3 while three cameras are open; Close All while its open is held; release it after the close; Connect cameras 0 to 2; tick camera 3. | The answer that came after the close changes nothing: the last tick sends an open of camera 3 (1.8). |
| T-REQ-124 | ui-browser | Tick camera 3; release the open; then a live state that is older than the answer (no camera 3); untick camera 3. | The untick sends a close of camera 3: a live state that does not agree with the answer does not replace it (1.8) [U Q1077]. |
| T-REQ-125 | ui-unit, ui-browser | `keepTicks(detected, current)`; in the page `camera-list`, Detect held while three cameras are open; tick camera 3 during it; then release Detect. | The ticks of the current list stay over the ticks of the detection; no apply goes while Detect runs; after it, one request opens camera 3, which stays ticked (1.8). |
| T-REQ-128 | ui-browser | The page `camera-list` with twelve fake cameras in a group, `ready`, camera 1 with an `add_light` warning. Windows 1280 px wide and 900, 700, 600 and 500 px high, and 800 px wide and 600 and 500 px high. For each row: the mouse wheel over the list until the row is in it. Then a focus (`focus()`) of the checkbox of row 0 and of the settings button of the last row. | The box of the list is inside the window; each row comes into it, and `elementFromPoint` at the centre of its checkbox and of its settings button gives that element; the header and each of its buttons keep their boxes (within 0.5 px), and the centre of each button gives that button; the focused element is in the box of the list (1.8) [U Q1088] [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)]. |
| T-REQ-129 | ui-browser | The page `camera-list` of T-REQ-128 at 1280, 1024 and 800 px wide (800 px is the smallest window of `window-manager.ts`), 900 px high; each row scrolled into view in turn. Then, in a new page with two-digit numbers of wide digits (88, 99, 80, ...), at 1280 x 900, 1024 x 900 and 800 x 600, a drag of the sidebar handle to x = 130 (below the minimum, above the halfway point to the collapse), and a real click on the settings button of the last row, twice. Then the sidebar at its default (28 %) at 1280 x 900 and 800 x 600. Then, in a new page with the name of camera 4 replaced by a name of 28 characters (rows 0 and 8 keep one name, "Logitech BRIO"), the sidebar at 28 % at 1280 x 900, 1024 x 900 and 800 x 600, then at 20 % at 800 x 600. | The settings button of each row is inside the row and the sidebar panel, its right edge is within 12 px of the right edge of the row, and `elementFromPoint` at its centre gives it; no chip overlaps it or the name; each chip is inside the row and the panel and is not cut (`scrollWidth` not more than `clientWidth`); the link chip on the line of the name is inside the one-line box of the name, its bottom border too ([ADR-4XKF](../decisions/entries/4XKF-decisions-of-the-user-on-the-live-test-findings-q1705-to-q1707.md)); at least 40 px of the name shows (the part of its box inside each box that clips it); at 1280 px the names of all rows start at one x (within 0.5 px). At the minimum sidebar, with two-digit and with three-digit numbers: the settings button of each row is inside the row and the sidebar and passes the hit test; the checkbox is inside the sidebar; the number shows "Cam <n>" in full; the first click opens the settings box and the second closes it; the sidebar has one width (within 1 px) at the three window sizes [U Q1164] [[ADR-E6TG](../decisions/entries/E6TG-decision-of-the-user-on-the-minimum-sidebar-width-q1164.md)]. In a new page at 1280 x 900, the window goes to 400, 500 and 1280 px wide: with the sidebar at its default, at 20 %, at its minimum and collapsed (a drag to the left edge; the sidebar is then less than 80 px), collapsed while the window goes to 1024 px, then expanded there by `expand()` (the collapse button) before the window goes to 400 and 1280 px, and a drag to x = 300 at 400 px. At 400 and 500 px each sidebar that is not collapsed is 160 px (within 1 px); back at 1280 px the default and the 20 % sidebar have their width of before, the minimum sidebar is 160 px, the collapsed sidebar is collapsed, within 2 px, and the expanded sidebar is more than 1.15 times its width at the expand; after the drag at 400 px, 1280 px gives the dragged share (more than twice the width of before) [U Q1167, Q1169] [[ADR-YNB3](../decisions/entries/YNB3-decision-of-the-user-on-the-sidebar-after-a-window-grow-q1167.md)] [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)]. At the default sidebar: each name has `Camera <n> · <name>` as its `title`; at 1280 px no name of rows 0 to 3 is cut and the names start at one x; at 800 px each of rows 0 to 3 shows more pixels of the name than of the number. With the long name, at each of the four sizes: in each row the number shows "Cam <n>" in full (its text complete, not cut in its box, and all of its text inside each box that clips it); of the name, at least 40 px shows or no part of it (at 28 % each name shows; at 20 % no name shows); a name that shows has the middle of its text within 1.5 px of the middle of the number; each name has `Camera <n> · <name>` as its `title`; at 1280 px each name except the long name shows in full; two rows with one name never show the same number (1.8) [U Q1089] [U Q1157] [[ADR-YK71](../decisions/entries/YK71-decision-of-the-user-on-the-number-of-the-camera-row-q1157.md)] [[ADR-60YZ](../decisions/entries/60YZ-choices-of-the-boxes-and-camera-list-lane.md)]. |
| T-REQ-130 | ui-browser | The page `camera-list`: the boxes of `BasePanelLayout.tsx` (`ConnectionPrompts`) in the states "Connecting...", "Service Unavailable" and "Connect Cameras". For each: a click on its X; the same state again; then no box (connected with cameras) and the state again. | Each box shows with one close button; the click hides it; it stays hidden in the same state; it shows again after the state hid it and shows it again (1.8) [U Q1092]. |
| T-REQ-74 | fake | One fake in `AUTO` at 30 fps; connect; then a reopen by a size change and a reopen by a rate change (each in the same camera process), "apply again" after a fail (a new camera process), and an unselect and a reselect. | `exposure_search.count` is 1, 2, 3, 4, 5 after each search; it never goes back to 1 while the group runs; a new group starts at 1 (1.5). |
| T-REQ-75 | fake | Step 7b (it needs the clamp in the source, 1.1). A native fake whose exposure route has no time unit (`exposure_unit` `native`), with a brightness model; connect in `AUTO`; then apply `MANUAL` with `exposure` -7, then with 2. | The search sets the steps 0 to 7 in order and stores a step; the status reports `exposure_unit` `native`; `MANUAL -7` stores the step 5; `MANUAL 2` stores the step 2 (1.1, 1.3). |
| T-REQ-28 | ui-unit | `labelText` with the text `Camera a1b2: add light. ...` and the list where a1b2 is number 2, "Logitech C922"; a text with two IDs; the cases of today's `camera-labels.test.ts`. | `Camera 2 · Logitech C922: add light. ...`; each ID replaced; an unknown ID stays; no file imports `withCameraLabels` (1.8). |
| T-REQ-29 | ui-manual | The app with three cameras in `AUTO`: a connect; the button; "Search again"; a switch to Auto while not streaming, then a connect; a restart of the app, then a connect. | At each connect, "Setting exposure…" shows over each preview, and the record button is disabled with that tooltip until each search ends [G2]; the button and link states and tooltips of 1.8; after the restart, the held value comes back from the stored settings, and the connect sets it first and then searches [B2]. |
| T-REQ-23 | hardware | Windows. The C922, the C930e and the Kiyo Pro at 1280x720 30 fps, `ready` in `MANUAL -7`; press the button. Then close, and connect the three in `AUTO`. | Each camera ends `ready` with its 10.2 check passed; no reopen during a search (open count 1); each search under 20 s. At the connect, the apply answers in about 4 s with the three `adjusting`; the three search at the same time after their warm-up; the time from the apply to its response, and to the end of each search in the live state, is recorded (1.3b) [H1]. The trials of each camera are recorded, so that the 10 frames to settle and the 30-frame window can be confirmed [Q4]; each trial with a `first_fps` (a value measured again, 1.3 item 2.7) is counted. |
| T-REQ-24 | hardware | Windows. The C922 alone at 1280x720 60 fps in `MANUAL -7`; press the button. | The result keeps 58.2 fps or more, or the search fails with its text. The trials are recorded (the notes predict -7). |
| T-REQ-25 | hardware | Windows, `SKELLYCAM_HARDWARE_DARK=1`. Each camera at 30 fps; press the button. | No camera holds a value at which its 10.2 check fails; the flag `add_light` and the brightness at the brightest kept value are recorded, so that the user can set the limit of 64 [Q6]. |
| T-REQ-26 | hardware | Windows. The Kiyo Pro alone in `AUTO`; connect and close five times; then press the button. | Each connect searches and reaches `ready` with its value, or records its diagnostics; the trials of each search are recorded, with the `first_fps` of each value measured again (1.3 item 2.7); the Kiyo Pro wedge rule applies [cap 16.1]. |
| T-REQ-99 | fake | One fake `ready` in `MANUAL -7`; each set takes 0.2 s, so frames arrive during the set; the fake keeps 30 fps for the 8 values of the search and goes to 20 fps at the last set; press the button. | The search ends `done` at -9 with 8 trials; then `too_slow` at t_a + 59 / (0.97 x 30) s, within ±25 ms, where t_a is the 16th taken frame from skipped frame 1 of [cap 10.2]: the anchor is not later than the start of the last set and not earlier than the frame that ended the last trial, and the frames of that set count [ADR-JWZ1](../decisions/entries/JWZ1-decision-of-the-user-on-the-exact-skip-after-a-search.md). |
| T-REQ-100 | fake | As T-REQ-99 with no wait in the first 8 sets, but the last set waits 7 s, longer than the 6 s limit of its answer; the fake keeps 30 fps until that set lands, then 20 fps; press the button. | The search fails with `set-failed` ("gave no answer in 6 s"); the anchor of the check is the time-out, at least 5.9 s after the start of the last set (6 s less 0.1 s for a step of the virtual clock), so no frame of the last trial counts; the check gives `too_slow`, not `ready` [cap 10.2] [ADR-0R76](../decisions/entries/0R76-choices-of-the-exact-skip-after-a-live-change.md). |
| T-REQ-103 | fake | Two push fakes `ready` in `MANUAL -7`, brightness (-12, 3), (-11, 5), (-10, 8), (-9, 12), (-8, 18), (-7, 25), (-6, 40), (-5, 60): A at 30 fps; B at 30 fps at -7 and 28.5 fps at each other value; press the button. | A: each trial reads 30.00 fps (within 0.05) and keeps the rate; result -6 with `add_light`; `ready`. B: only -7 keeps the rate; result -7 with `add_light`; `ready`. The verdicts of 1.3 still run on a push source [ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md). |
| T-REQ-104 | fake | As T-REQ-103 with two fake pull sources (`counts_delivered_frames` false: the count of taken frames, the arrival stamped at the read, BGR frames, no exposure range). The pull fake `PullFakeSource` holds no lock, so it runs on the virtual clock, and its tests are not timed ([ADR-XJB0](../decisions/entries/XJB0-choices-of-the-slow-flag-lane.md) item 8). | Under the gate the rate of A falls under the limit at the values where B is slow. Each trial of A and B keeps the rate with `first_fps` null; no `add_light`; result -6 for both; both end `ready`, never `too_slow`; for each camera, the log has the line of 1.3c for each of the 8 values and the line `the rate check measures ... no rate verdict on this source` of [cap 10.6] (1.3c) [ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md). |
| T-REQ-140 | ui-unit | `autoRescanDue(changes, detected, seen, blocked)`: (null, null, null, false); (2, 2, null, false); (3, 2, null, false); (3, 2, 3, false); (3, 2, null, true); (3, null, null, false); (null, 2, null, false). | false; false (no change since the last detection, also in another UI); true (a change; also the first state of a connection); false (this UI already rescanned for 3); false (it waits); true (no detection yet on this server); false (an older server) (1.8, automatic rescan) [ADR-13D4](../decisions/entries/13D4-choices-of-the-hot-plug-lane.md). |
| T-REQ-141 | ui-unit | A rescan while cameras are open: `selectedAfterDetect` for a new camera with a stored tick; `pendingAfterDetect` and then `selectionRequest` for a group of a `ready` camera and a `failed` camera, both with a new number, and a new camera unticked. | The new camera is unticked (Q1061); the request holds the `ready` camera as a live change only; it holds no open, not the new camera and not the `failed` one (Q1078) (1.8, automatic rescan). |
| T-REQ-142 | ui-browser | The page `camera-list` with four fake cameras, three in a group (no recording), `device_changes` 0 and `detected_changes` 0; the apply and detect routes answered by the test. Then `device_changes` 1, and the detection answers with a fifth camera that has `needs_detect`; then `device_changes` 2, and the detection answers without camera 1. Then the same with no group: `device_changes` 3 and a sixth camera. | No detection while the two counts are equal; exactly one detection for each new count, each with `new_only=true`, also while the live state still shows the old `detected_changes`. The fifth camera is listed unticked, its row says "Click Detect new cameras to read its modes.", and no request opens it. After the second, no request goes, and camera 1 keeps its row and its tick (changed on 2026-12-16, [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md); before, a request closed it [U Q1079]). With no group the sixth camera is ticked and no apply goes (1.8, automatic rescan) (Q1061). |
| T-REQ-143 | ui-browser | As T-REQ-142, during a recording: `device_changes` 1, then 2; then the recording stops. | No detection while the recording runs; exactly one detection after the stop, and no second one when it is answered (1.8, automatic rescan) (Q1062). |
| T-REQ-144 | ui-browser | As T-REQ-142: Detect is pressed and held; `device_changes` 1 comes; Detect is answered. Then a tick of camera 3 whose open is held; `device_changes` 2 comes; the open is answered. | No second detection while Detect runs; exactly one detection with `new_only=true` after it. No detection while the open runs; exactly one after it (1.8, automatic rescan) [ADR-13D4](../decisions/entries/13D4-choices-of-the-hot-plug-lane.md). |
| T-REQ-145 | ui-browser | Changed on 2026-12-16 [U Q1708, Q1711] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). The page `camera-list` with four fake cameras, three in a group, camera 2 `dead` (device removed); the server of the page keeps an unselected failed camera failed (`removed_failed`). (A) A rescan that no longer finds camera 2; then a rescan that finds it again. (B) In a new page, the same first rescan; an untick of camera 2; the rescan that finds it again; a tick of camera 2; then "Update Cameras". | (A) The first rescan sends no request; camera 2 keeps its row, its tick and its failure line. After the second rescan, no request within 500 ms, then exactly one request: "Update Cameras" with `retry_camera_ids` `[cam2]` and only camera 2 in `camera_configs` (1.8, the reopen after an unplug, items 1, 2 and 9). (B) The untick sends the close of camera 2. After the rescan that finds it again, no request in 2 s, and camera 2 is unticked (item 6, [U Q1705]). The tick sends an open with no `retry_camera_ids`, and the page server, as the server, opens it because its device came back: no failure and no "Update Cameras" [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md). (C) A new page, camera 2 `dead` with no rescan: an untick, then a tick. | (C) The tick sends no `retry_camera_ids`; camera 2 shows as failed with "Click Update Cameras to retry." (no replug, 8.3 [cap], T-CAP-183); "Update Cameras" sends camera 2 in `retry_camera_ids` [U Q1078]. |
| T-REQ-146 | ui-browser | The page `camera-list` with three cameras in a group. (A) The first live state already has `device_changes` 1 and `detected_changes` 0 (a camera came while no UI was connected). (B) The server is lost; a live state with `device_changes` 2 and `detected_changes` 1 comes after the reconnect. | (A) One `new_only` detection at once. (B) One `new_only` detection after the reconnect (1.8, automatic rescan) [ADR-13D4](../decisions/entries/13D4-choices-of-the-hot-plug-lane.md). |
| T-REQ-160 | ui-browser | The harness page `camera-list` with 4 cameras that each have a 60 fps mode at their size (`can60` true), then with cameras that have none; each time the detected configs say 60 fps, as a saved config can. | The desired rate of each camera in the store is 30; the selector shows 30 fps as the choice; its 60 fps option is disabled; no text under the selector or in the tooltip of the selector names "60 fps mode" or "59.94"; a click on the disabled option leaves 30 fps (2.5, the note of 2026-12-08) [ADR-0XH1](../decisions/entries/0XH1-the-ui-offers-no-60-fps-for-now.md). |
| T-REQ-147 | ui-unit | `rateChoice` for three selected cameras at 1280x720 with 60 fps: a `ready` camera, a `failed` camera whose detection kept its modes, and a new camera; then the same with the `failed` camera's `supportedModes` empty (what a rescan that dropped its modes gave). | 60 fps stays offered (`can60` true, no reason); with the empty modes, `can60` is false with "has no 60 fps mode": the reason why the server keeps the stored modes of a held camera [cap 7.6 item 13]. |
| T-REQ-148 | ui-browser | As T-REQ-142 with no recording in the live state. (A) `device_changes` 1; the server answers the rescan with 409 (a start of a recording runs, and the UI does not know it yet); then a live state with the recording, twice; then a live state with no recording. (B) `device_changes` 2; the rescan gets 409 again; then the answer of a start request and the answer of a stop request, with no live state between them. | (A) and (B): after the 409, no second detection while the start runs or the recording runs (no 409 loop); exactly one detection with `new_only=true` after the stop, and no second one when it is answered (1.8, automatic rescan) (Q1062) [ADR-13D4](../decisions/entries/13D4-choices-of-the-hot-plug-lane.md). |
| T-REQ-149 | ui-unit | `deviceRowNote` for a device with `hung` and `needsDetect`, with `hung` only, with `needsDetect` only, and with neither. `selectedAfterDetect` with no group for a camera with `needsDetect` and no stored tick, with a stored tick, and with a tick of the list; with `hung` and a tick of the list; with neither and no stored tick. Prevents: a hung row that asks for a Detect that cannot help, and a default tick of a camera whose modes were not read. | `cameraHung`, `cameraHung`, `modesNotRead`, null. Unticked, unticked, ticked; unticked; ticked (1.8, automatic rescan) [U Q1159] [K9S3 1, 8]. |
| T-REQ-150 | ui-browser | The page `camera-list` with three cameras in a group. `device_changes` 1; the rescan answers 200 with a new camera 4 that has `hung` and `needs_detect` and a new camera 5 with modes. Prevents: the other new cameras missing from the list, and a tick that opens a hung camera. | Cameras 4 and 5 are listed; no error line; row 4 says "This camera stopped responding. Unplug it and plug it in again, or restart SkellyCam." and not the `modesNotRead` line; its checkbox is disabled and unticked, with that text as its tooltip; a click on it sends no request; camera 5 can be ticked (1.8, automatic rescan) [U Q1155, Q1156, Q1159, Q1160]. |
| T-REQ-151 | ui-browser | The page `camera-list` with no group. Detect answers with cameras 1 and 2 and camera 3 with `hung` (stored settings tick it); Connect. Then a rescan whose answer has no camera 3; then a rescan with camera 3, `needs_detect` and no `hung`. | Cameras 1 and 2 are ticked; camera 3 is listed unticked with its hung line and a disabled checkbox; the Connect request does not select camera 3. The second answer drops row 3; the third (camera 3 with `needs_detect` and no `hung`) gives a new row 3 with the `modesNotRead` line and an enabled checkbox, unticked; a second Connect does not select camera 3 (1.8, automatic rescan) [U Q1156, Q1159, Q1161] [K9S3 8]. |
| T-REQ-152 | ui-unit | `detectQuery` of `AUTO_DETECT`, of a request with no flag, of `USER_DETECT` and of a request with `newOnly`. Prevents: the effect of an empty list reads a held camera, and a click that does not. | `''`, `''`, `'?user_act=true'`, `'?new_only=true'` (1.8) [31CX 1]. |
| T-REQ-153 | ui-browser | The page `camera-list` with no group: a click on Detect; then `device_changes` 1 (a rescan). | The Detect request has `user_act=true`; the rescan request has `new_only=true` and no `user_act` (1.8) [31CX 1]. |
| T-REQ-154 | fake | As T-REQ-32 (second case): one fake in `AUTO` whose check after its search fails at 60; a spy on `fall_back`. Prevents: the change of Q1168 stops the fall back of a camera that is only slow. | The watch starts the one fall back with no restart; the camera has its `rate_fallback` item and runs `ready` at 30 fps after three opens (2.4a items 3, 5) [ADR-15CJ](../decisions/entries/15CJ-decision-of-the-user-the-fall-back-watch-restarts-no-camera.md). |
| T-REQ-155 | ui-unit | `ringNotClosedIds(warnings)`: no list; a list with no `ring_not_closed` item; a list with a `cameras_left_out` item and two `ring_not_closed` items that name `b`, then `a` and `b`. | null; null; `['b', 'a']`: the cameras of each `ring_not_closed` item, each one time, in order (1.8) [U Q1170] [[ADR-VV21](../decisions/entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md), proposed]. |
| T-REQ-156 | ui-browser | The page `camera-list` with three cameras in a group; an untick of camera 2, answered with one `ring_not_closed` item that names camera 2; then a tick of camera 2, answered with no warning; then an untick of camera 1; then the server is lost. (B) In a new page for each answer, the same warning; then Close All, answered with HTTP 500 (as the server answers after a ring failure) or with HTTP 200. | After the first answer, the warning line (`role="status"`) shows "Camera 2 · HD Pro Webcam C920: SkellyCam could not free the memory of its old frames. The camera is not affected. Restart SkellyCam to free that memory."; after the second answer, the line still shows it [U Q1174]; an untick of camera 1, answered with one item that names cameras 1 and 2, adds the sentence of camera 1 after it; a lost server empties the line. (B) With each answer of Close All, the line still shows the warning (1.8) [U Q1170] [[ADR-VV21](../decisions/entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md), proposed]. |
| T-REQ-157 | ui-browser | The harness build `dist-player-harness` and the page `camera-list`. | No built file holds `fonts.googleapis.com` or `fonts.gstatic.com`; the built renderer holds at least one `.woff2` file; the page has at least one FontFace of Inter, and each is `loaded`; no resource entry of the page (`performance.getEntriesByType('resource')`) goes to a font host (1.8) [U Q1171] [[ADR-VV21](../decisions/entries/VV21-choices-of-the-ring-warning-and-bundled-font-lane.md), proposed]. |
| T-REQ-158 | ui-browser | The page `camera-list` with four cameras, three in a group; an untick of camera 2, answered with `ring_not_closed`; a tick of camera 3 that the answer leaves out (no spare place); Close All answers 500. (A) The fake server removes the group and sends a live state with no group before the answer. (B) The group stays; a live state with cameras 0 and 1 comes after the answer. (C) In a new page: four cameras, a live state with no group, then Connect Cameras; the answer leaves out camera 3, Close All answers 500 and the group stays, and no live state comes after the close request. Prevents: a reopen that opens a camera that did not close, a reopen that fails when only a ring did not close, and a reopen that counts the live state from before the close. | (A) The third request holds cameras 0, 1 and 3 with `carry_failures` true; the error line (`role="alert"`) shows the `detail` text of the close; the ring warning stays. (B) No third request, before and after the live state with cameras 0 and 1; the error line shows the `detail` text of the close. (C) After 3.5 s, no second request; the error line shows the `detail` text of the close (1.8) [U Q1174] [[ADR-W5TP](../decisions/entries/W5TP-choices-of-the-ring-close-ui-lane.md)] |
| T-REQ-159 | ui-browser | The page `camera-list` with three cameras in a group; Close All answers 500 and the group stays. Prevents: a Close All button that stays disabled, and a close error that does not show. | The button "Close all cameras" is enabled after the answer; the error line shows the `detail` text of the close (1.8) [U Q1174] [[ADR-W5TP](../decisions/entries/W5TP-choices-of-the-ring-close-ui-lane.md)] |
| T-REQ-161 | unit | Step 3c, 1.3d. Each existing fixture of `test_exposure_search.py` (the trials of T-REQ-01 to T-REQ-09 and the others), run with no gain range and again with a source whose gain is absent. Prevents: the gain change alters the search of a camera with no gain. | The sets, the trials, the chosen value, `add_light`, the reason and the warnings are equal to the result of the same fixture before step 3c; `gain` null, `gain_trials` `[]`, `gain_reason` null. A mutation target of the camera-safety review. |
| T-REQ-162 | unit | Step 3c, 1.3d. Gain range 0 to 255, step 1; the trials of phase 1 give the chosen -9 with `b_e` 30, and the longest kept value (-8) gives 60, so `walk_gain` is true; brightness at the chosen exposure rises 1.0 per gain step. | The first set is gain 0; phase 1 gives -9; phase 2 sets 16, 32, 48, 64, 79, 95, 111 (the values of 1.3d with `gain_cap` 127; brightness 46, 62, 78, 94, 109, 125, 141); it stops at 111 (141 is 127.5 or more) and chooses 95 (125 is 2.5 from the target, 141 is 13.5); the last set holds -9 and gain 95; `gain_trials` lists the seven values in order. |
| T-REQ-163 | unit | Step 3c, 1.3d. Gain range 0 to 255, step 1; the trials of phase 1 give the chosen -9 with `b_e` 45, and the longest kept value (-8) gives 90, so `walk_gain` is false [AP5N 11]. | No set of phase 2; the chosen gain is 0; `add_light` false (1.3d item 6: the rule of today, from the longest kept value, not from `b_e`). |
| T-REQ-164 | unit | Step 3c, 1.3d. `walk_gain` true. (1) Brightness at the cap 60; (2) brightness at the cap 100. | (1) The chosen gain is the cap; `add_light` true. (2) The chosen gain is the cap; `add_light` false. Neither value is above the cap. |
| T-REQ-165 | unit | Step 3c, 1.3d. Phase 2 with (1) a set error at the third gain value; (2) a read-back that differs; (3) no 10th frame within 5 s of the first gain set (a virtual clock). | `state` `done` with the exposure of phase 1; the last set holds that exposure and gain 0; `gain_reason` `set-failed`, `readback-differs`, `timed-out`; the warning `gain_search_failed` with the text of 1.5. |
| T-REQ-166 | fake | Step 3c, 1.3d. One fake with a gain range, in `AUTO`, held exposure -8 and held gain 20; connect. | Step 5 of [cap 9.1] sets -8, then gain 20; the search sets gain 0 first; each gain trial takes the 10th frame after its set returned; at the end the live state holds `exposure`, `gain` and `exposure_found_at_fps`, and the status `exposure_search` has `gain` and `gain_trials`. A second fake whose search fails (each value slow) sets -8 and gain 20 again. |
| T-REQ-167 | fake | Step 3c, 1.3d. A fake with a gain range whose set of the gain floor returns an error. Prevents: a gain failure that changes the exposure search. | The exposure sets and the choice are those of the same fake with no gain control; the warning `gain_search_failed`; `gain_reason` `set-failed`; no other gain set. A mutation target of the camera-safety review. |
| T-REQ-168 | fake | Step 3c, 1.3d. A fake with a gain range in `MANUAL` -7, `gain: 4`; then a switch to `AUTO`; then a switch back to `MANUAL`. | `MANUAL`: no search, gain 4. `AUTO`: the search with gain runs. Back to `MANUAL` with the held values: one live set of the exposure, and no gain set, because the gain already equals the held value (as [cap 11.5.4] and T-CAP-283); no search. This reading is a choice of the agent (lane 3c-C2). |
| T-REQ-169 | fake | Step 3c, 1.3d. As T-REQ-03 (the C922 pattern at 60 fps) with a gain range; then a fake whose search keeps no value at 60. | First: the result -7, then the gain walk; the check of [cap 10.2] runs after it. Second: the fall back of 2.4 as before; the text of `rate_fallback` has no gain. |
| T-REQ-170 | ui-unit | Step 3c, 1.8. `controlRow` for focus and gain: absent; range `min` equal to `max`; streaming with no range; `settable: false`; not streaming; a recording; streaming with range 0 to 250, step 5 and a desired value of null; `AUTO` for gain with and with no held gain. Added on 2026-12-09 [T34V 5]: focus streaming with status `auto: true`, value 30, and desired and applied focus null; the same with an applied focus 60 (changed on 2026-12-09 by the code review); status `auto: false` with a desired value of null, with `auto_supported` true, false and missing; a desired focus `'auto'`. | The text keys `noFocusControl`, `noGainControl`, `fixedFocus`, `noControlRange` and `controlNotSettable` (each with the value of the status); the disabled reasons `controlNeedsOpenCamera` and `stopRecordingFirst`; a slider with 0, 250, 5 and the value of the status; for gain in `AUTO` the text `gainAutoValue` or `gainAutoNoValue` and no slider. Added: a slider at 30 with the text key `focusAuto` and no button "Auto"; with the applied focus 60, no text key `focusAuto`; a slider at the value of the status with the button "Auto" (only with `auto_supported` true; no button for false or missing) and no text "Auto"; a slider with the text key `focusAuto`. |
| T-REQ-171 | ui-unit | Step 3c, 1.8. `areConfigsEqual` with a desired `focus` or `gain` of null against an actual 30; a desired 40 against 30; a desired gain 10 in `AUTO` against 32; a desired focus `'auto'` against an actual null and against 30 (added on 2026-12-09). | Equal, not equal, equal; not equal, not equal [T34V 5]. |
| T-REQ-172 | ui-unit | Step 3c, 1.8. `copyHeldValues` with a done search that holds -8 and gain 32; `configCopiedToAll` from a camera with focus 120 and gain 8. | The desired config gets -8, the found rate and gain 32; the other cameras keep their own `focus` and `gain`. |
| T-REQ-173 | ui-unit | Step 3c, 1.8. Load stored settings that have `focus_auto: true` and `gain_auto: false`, and stored settings with no `focus` or `gain`. Added on 2026-12-09 [T34V 6]: a stored entry with `focus: 120` and no `focusRule`; a stored entry with `focus: 120` and `focusRule: 2`; persist a desired focus `'auto'`. | Both load with no error; the fields `focus_auto` and `gain_auto` are gone; a missing `focus` or `gain` is null. Added: the first loads with `focus: null`; the second keeps 120; the persisted entry has `focus: null` and `focusRule: 2`. |
| T-REQ-174 | ui-browser | Step 3c, 1.8. The harness page `camera-list`: a fake camera in a group, streaming, with focus range 0 to 250, step 5, value 30; open its settings box; hold the right arrow key on the focus slider for 18 steps (to 120), then release it (changed on 2026-12-09, 1.8a). Added on 2026-12-09 [T34V 5]: the status gives focus `auto: true` and `auto_supported: true` first, then `auto: false` after the apply; then a new live state and a click on the button "Auto"; then a camera whose status gives `auto_supported: false`. Then a camera with focus absent; then a recording. | The slider has min 0, max 250, step 5 and shows 30 first, with the text "Auto"; one apply request goes, at the release, and it holds `focus: 120`; after it the row shows the button "Auto" and no text "Auto"; the second apply request holds `focus: "auto"`; the camera with `auto_supported: false` shows no button "Auto"; the camera with no focus shows "No focus control on this camera" and no slider; during the recording the slider is disabled, and its tooltip is "Stop the recording to change camera settings" [U Q1435]. |
| T-REQ-175 | ui-browser | Step 3c, 1.8. As T-REQ-174 with a gain range 0 to 255: the camera in `MANUAL`, then in `AUTO` with the held gain 32. | `MANUAL`: a gain slider with the range of the camera. `AUTO`: the text "Auto: gain 32", no gain slider, and the link "Search again". |
| T-REQ-176 | ui-browser | Step 3c, 1.8. The live status of a camera has `control_change_failed` for focus, then `gain_search_failed`. | The row shows the message "Focus not set", then "Gain search failed", in the warning colour, each with its text in the label form as the tooltip. |
| T-REQ-177 | ui-unit | Step 3c, 1.8 ([AP5N 7]). Persist and load the settings of a camera with `focus: 120` and `gain: 8`; build the connect request. | The loaded desired config holds 120 and 8, and the connect request sends them for that camera. |
| T-REQ-178 | fake | Step 3c, 1.3d item 8. A fake with a gain range, gain read 20 before the search, `AUTO` with held exposure -8 and held gain 20; (1) each exposure value is slow (phase 1 `no-value-kept-rate`); (2) phase 1 passes the limit of 20 s (`timed-out`, a virtual clock). Prevents: a camera left dark at the gain floor. | The search sets gain 0 first; after the failure the last set holds -8 and gain 20 (`gain_before`); the warning `exposure_search_failed`; the status gives gain 20. A mutation target of the camera-safety review. |
| T-REQ-179 | fake | Step 3c, 1.3d item 8. As T-REQ-178 with a good phase 1, but the last set of the search returns an error. | The camera gets the held exposure -8 and gain 20 again; the warning `exposure_search_failed`; the gain is not left at 0. A mutation target of the camera-safety review. |
| T-REQ-180 | unit | Step 3c, 1.3d item 5. The last set of the search reads back the chosen exposure and a gain 4 away from the chosen gain. | `state` `done` with the chosen exposure; `gain_reason` `readback-differs`; the warning `gain_search_failed`; the config holds the gain of the read-back. |
| T-REQ-181 | ui-unit | Step 3c, 1.8. The connect request of stored settings with `focus: 300` for a camera whose status gives focus 0 to 250, step 5, and with `gain: 8` for a camera whose status gives gain absent. | The request sends `focus: 250` and `gain: null`. |
| T-REQ-182 | fake | Step 3c, 1.3d item 8, through the loop. The walk of T-REQ-166; its set of gain 48 returns an error. | No later walk set; the last set holds the chosen exposure and `gain_min`; `state` `done`, `gain_reason` `set-failed`; the camera and the config hold that exposure and `gain_min`; the warning `gain_search_failed`; `add_light` of phase 1. A mutation target of the camera-safety review. |
| T-REQ-183 | fake | Step 3c, 1.3d items 7 and 8, through the loop. The walk of T-REQ-166; after its first set the fake delivers 1 fps (a virtual clock), so phase 2 passes `GAIN_LIMIT_S`. | As T-REQ-182, with `gain_reason` `timed-out` and the text `it took more than 5 s`. |
| T-REQ-184 | fake | Step 3c, 1.3d item 5, through the loop. The last set of the walk of T-REQ-166 reads back the chosen exposure and another gain. | No set after it; `state` `done` with the chosen exposure; `gain_reason` `readback-differs`; the camera and the config hold the gain of the read-back; the warning `gain_search_failed` gives that gain. A mutation target of the camera-safety review. |
| T-REQ-185 | fake | Step 3c, 1.3d item 8, through the loop. The last set of the walk of T-REQ-166 reads back another exposure. | The search fails with `readback-differs`; the held set (the held exposure and `gain_before`) follows; the camera and the config hold them; the warning `exposure_search_failed`. A mutation target of the camera-safety review. |
| T-REQ-186 | fake | Step 3c, 1.3d items 1 and 8, 1.5. After a search, the camera moves its gain, and the read of the controls gives the new gain. The button starts a search whose gain floor returns an error. | The last set holds `gain_before`, the gain of the read; the config holds that gain, not the gain of the config before the search; the response of the button and the status have the warning `gain_search_failed`. |
| T-REQ-187 | fake | Step 3c, 1.3d item 8. A search that fails, and whose held set fails too: (1) the set reads back another gain; (2) the set returns an error. | No retry. (1) The config and the status hold the values of the read-back, and the text of `exposure_search_failed` names them. (2) The text says that the camera did not confirm the held values; the config holds the held values. |
| T-REQ-188 | ui-unit | Added on 2026-12-09, 1.8 [T34V 5]. A desired focus `'auto'` through `clampControls` with a focus range 0 to 250, step 5; `withControlRanges` with that range, with focus absent and with `settable: false`; `keepControls` with an answer of `focus: null` and with an answer with no `focus` key; `controlRow` with status `auto: false`, value 60; then the sequence: set desired `'auto'`, fit the desired config to a new live state (`clampControls`), build the apply request. | `'auto'` each time (never `NaN`, never a number); `keepControls` gives null, then `'auto'`; `controlRow` gives a slider at 60 with the text key `focusAuto`; the request of the sequence holds `focus: "auto"`. |
| T-REQ-189 | ui-unit | Added on 2026-12-09, 1.8a [U Q1433]. `settingsRequest(cameras, applied, ids, differs)`: (a) camera a `ready`, desired rotation 1, applied rotation -1, `ids` [a]; (b) as (a) with the desired config equal to the applied config; (c) as (a) with camera a `failed`, `dead`, not in `applied`, and `available`; (d) as (a) with camera a `starting`, `waiting` and `adjusting`; (e) as (a) with camera a `checking`, `too_slow` and `recording`; (f) no `ids`, four cameras: a `ready` with a difference, b `ready` with none, c `failed` with a difference, d `adjusting` with a difference. | (a) `{a: desired of a}`; (b) null; (c) null for each; (d) null for each; (e) `{a: ...}` for each; (f) only `{a: ...}`: one object for one request. |
| T-REQ-190 | ui-unit | Added on 2026-12-09, 1.8a and 1.8b items 1 and 2 [U Q1434, Q1435]. `settingsLock(camera, recording, loading, applyingIds)` for each row of the lock table and for each pair of rows; the English texts of the keys. | Recording gives `stopRecordingToChangeSettings` over each other row; a request that holds the camera gives `applyingSettings`, another request or a detection gives `otherCameraChangeRuns`; `starting` and `waiting` give `cameraOpening`; `adjusting` gives `settingExposure`; `ready`, `checking`, `too_slow` and no state give null. The texts are, to the character: "Stop the recording to change camera settings", "Applying…", "Another camera change runs. Wait for it to end.", "Reset", "Reset this camera to the default settings", "Reset all cameras to the default settings", "Reset all cameras to the default settings?". `en-english.json` has no key `clearCameraSettings`. |
| T-REQ-191 | ui-unit | Added on 2026-12-09, 1.8a [U Q1436]. `resetConfig(defaults, current, focusStatus)` with a current config at 60 fps, unticked (`use_this_camera` false), rotation 1, 640 x 480, `MANUAL` -9, focus 120, gain 8; the focus status `{auto: false, auto_supported: true}`, `{auto: false}`, `{auto: true, auto_supported: true}` and none. | The defaults with framerate 60 and `use_this_camera` false; `focus` is `'auto'` only for the first status, else null; `gain` is null; rotation -1, 1280 x 720, `AUTO` -7, `exposure_found_at_fps` null. |
| T-REQ-192 | ui-unit | Added on 2026-12-09, 1.8a [U Q1435]. The source of `CameraGridSettingsModal.tsx`. | It does not call `requestGuardedAction` and does not import `RecordingGuardProvider`; it has no text "Clear"; it does not dispatch `camerasConnectOrUpdate` itself (only the thunks of 1.8a send). |
| T-REQ-193 | ui-browser | Added on 2026-12-09, 1.8a and 1.8b items 1 and 3 [U Q1434]. The page `camera-list`, two cameras in a group, `ready`, camera 0 in `MANUAL` with a gain range 0 to 255; the apply route answers only when the test releases it. (A) In the box of camera 0, a mouse drag of the gain slider through five positions, then the release. (B) While that request is held: the box of camera 0, then the box of camera 1. (C) The release of the answer. (D) In the box of camera 0, the number of "Change exposure": type -9, wait 1 s, then Enter. | (A) No request during the drag; one request after the release, with only camera 0 and the gain of the last position, and no `retry_camera_ids`. (B) In the box of camera 0 the gain slider and the rotate segments are disabled, and the line is "Applying…"; "Update Settings" is disabled; in the box of camera 1 the controls are disabled, and the line is "Another camera change runs. Wait for it to end.". (C) The controls are enabled; no other request went. (D) No request before Enter; then one request with only camera 0 and `exposure` -9. |
| T-REQ-194 | ui-browser | Added on 2026-12-09, 1.8a and 1.8b item 2 [U Q1433, Q1437, Q1438]. The page `camera-list`, three cameras. (A) No group: in the box of camera 0, a pick of the rotation 90°. (B) A group of cameras 0 and 1, `ready`: in the box of camera 0, a pick of 640 × 480; the answer is held; then released; then a live state with camera 0 `starting`; then `ready`. (C) A group of cameras 0 and 1 with camera 1 `failed`: in the box of camera 1, a pick of the rotation 90°. | (A) No request; the desired config of camera 0 holds rotation 0 (90°); Connect sends it. (B) One request with only camera 0 at 640 x 480; while it is held and while camera 0 is `starting` the list button of the resolution is disabled (the line "Applying…", then "Opening…"); at `ready` it is enabled; no second request. (C) No request; the desired config of camera 1 holds rotation 0; "Update Cameras" sends it with `retry_camera_ids` [cam1]. |
| T-REQ-195 | ui-browser | Added on 2026-12-09, 1.8a and 1.8b item 5. The page `camera-list`, two cameras in a group, `ready`, rotation none. (A) In the box of camera 0, a pick of the rotation 90°; the server answers HTTP 409. (B) The same with the pick of the resolution 640 x 480 from the list. | (A) The error line of the list shows the text of the answer; the desired config of camera 0 goes back to rotation -1, and the segment "0°" is active; no other request goes within 1.5 s; the controls are enabled. (B) The request holds 640 x 480 for camera 0 and the list shows 640 × 480 while it is held; after the 409 the error line shows, the desired resolution and the shown item are the applied ones, the list is enabled, and no other request goes within 1.5 s. |
| T-REQ-196 | ui-browser | Added on 2026-12-09, 1.8a [U Q1435]. The page `camera-list`, two cameras in a group, camera 0 in `AUTO`; a live state with a recording. The box of camera 0; a forced click on a rotate segment. | The line of the box is "Stop the recording to change camera settings"; the rotate segments, the list buttons, "Copy to 1 other", "Update Settings", "Reset", "Reset all cameras to the default settings" and "Search again" are disabled; the forced click sends no request and shows no box "Recording in Progress". |
| T-REQ-197 | ui-browser | Added on 2026-12-09, 1.8a [U Q1436]. The page `camera-list`, three cameras; cameras 0 and 1 in a group, `ready`, each at rotation 1, camera 0 with focus 120 and a status with focus `auto: false`, `auto_supported: true`; camera 2 unticked, rotation 1. (A) "Reset" in the box of camera 0, then the release of the answer. (B) "Reset all cameras to the default settings", then "Cancel". (C) Again, then "Reset". | (A) No question; one request with only camera 0: rotation -1, 1280 x 720, `AUTO`, `focus: "auto"`, frame rate 30. (B) The question "Reset all cameras to the default settings?" shows; "Cancel" sends nothing. (C) One request with only camera 1 (camera 0 has its defaults already); the desired config of camera 2 has rotation -1 and camera 2 stays unticked; the ticks of cameras 0 and 1 stay; the stored settings of each camera hold rotation -1. |
| T-REQ-198 | ui-browser | Added on 2026-12-09, 1.8a [U Q1433]. The page `camera-list`, three cameras in a group, `ready`; camera 0 at rotation 1 (applied); camera 2 `failed`. "Copy to 2 others" in the box of camera 0, then "Update Settings", then the release of the answer. | The copy sends no request; "Update Settings" is enabled after it and disabled before it; its one request holds only camera 1 with rotation 1 (camera 0 has no difference; camera 2 does not stream); the desired config of camera 2 keeps rotation 1; after the answer and the next live state "Update Settings" is disabled. |
| T-REQ-199 | ui-browser | Added on 2026-12-09 (fix round), 1.8a [SW0V 2]. The page `camera-list`, two cameras in a group, `ready`; camera 0 in `MANUAL` with `exposure` -3 (outside -13 to -5). In the box of camera 0, the number of "Change exposure": focus, then Enter; then focus again, then the blur of the field. | The field shows -5; no request goes after the Enter or after the blur. |
| T-REQ-200 | ui-browser | Added on 2026-12-09 (fix round), 1.8b item 1 [U Q1435]. The page `camera-list`, two cameras in a group. The thunk `applyCameraSettings` dispatched directly (no control): (A) during a recording, with a difference of camera 0, with `ids` [cam0] and with no `ids`; (B) after the recording, a difference of camera 0 sent and held, then a difference of camera 1, with `ids` [cam1] and with no `ids`. | (A) No request. (B) One request (camera 0) only; after its release no other request goes. |
| T-REQ-201 | ui-browser | Added on 2026-12-09 (fix round), 1.8a [SW0V 16]. The page `camera-list`, two cameras in a group, `ready`, rotation none. In the box of camera 0, a pick of 90°; the answer is held; then the loss of the server connection; then a pick of 90° again (no group now); then the held answer is released with HTTP 409. | After the loss: `loading` is 0, the line of the box is empty, and the desired config of camera 0 has rotation -1 again. The second pick sends nothing and puts rotation 0 into the desired config. The late 409 does not change it back. One request went in all. |
| T-REQ-202 | ui-browser | Added on 2026-12-09 (fix round), 1.8a [U Q1434]. The page `camera-list`, two cameras in a group, `ready`; camera 0 in `MANUAL` with `exposure` -7. In the box of camera 0, "Change exposure": a click of plus; the answer is held, then released, then the next live state; a click of minus, held; a forced click of plus while it is held. | The plus sends one request with `exposure` -6; the minus sends one request with `exposure` -7; while a request is held the plus button is disabled, and the forced click sends nothing. Two requests in all. |
| T-REQ-203 | ui-browser | Added on 2026-12-09 (fix round), 1.8a [U Q1457]. The page `camera-list`, two cameras in a group, `ready`, both in `MANUAL`; camera 0 at 640 x 480, camera 1 at 1280 x 720 with a gain range 0 to 255. (A) In the box of camera 0, "Copy to 1 other", then Escape. (B) In the box of camera 1, a key ArrowRight on the gain slider. (C) After the answer and the next live state: in the box of camera 0, "Copy to 1 other", "Update Settings", the release of the answer, then Escape. | (A) No request; after the close the desired config of camera 1 has 1280 x 720 again, also in the stored settings. (B) One request with only camera 1, at 1280 x 720, with `gain` 1. (C) One request with only camera 1 at 640 x 480; after the close the desired config of camera 1 keeps 640 x 480. Three requests in all. |
| T-REQ-204 | ui-browser | Added on 2026-12-09 (review fix), 1.8a [SW0V 16, ADR-KK0S]. The page `camera-list`, two cameras in a group, `ready`, rotation none. In the box of camera 0, a pick of 90°; the answer is held; the loss of the server connection; a new live group; a pick of 180°, also held. Then the first answer is released, once with HTTP 200 and once (a new run) with HTTP 409. | After the late first answer: `loading` is still 1, the line of the box says "Applying…", the segment 180° is disabled, and the error line of the list shows no text of the old answer. After the release of the second answer `loading` is 0. |
| T-REQ-205 | ui-browser | Added on 2026-12-15 (lane `ui-store`), 1.8 [ADR-B07E]. The page `camera-list`, four cameras, camera 3 unticked, a group of cameras 0 to 2 with `device_changes` 0 and `detected_changes` 0; `showList` unmounts and mounts the list. (A) A tick of camera 3 (held) and an untick of camera 2 (it waits); hide; the release of the answer. (B) A tick of camera 3 answered with HTTP 409; hide; a live state. (C) Hide; live states with `device_changes` 1, then 2. (D) Hide; the loss of the server connection; a live state with `device_changes` 0 and `detected_changes` null. (E) Hide; a Detect of the user whose answer no longer lists camera 1. Then each case shows the list. | No apply request and no detection while the list is hidden, other than the Detect of (E). After the show: (A) one request, the close of camera 2; (B) one request, the open of camera 3 again; (C) and (D) one rescan with `new_only=true`; (E) no request: camera 1 is a ticked camera of the group, so it keeps its row and its tick (changed on 2026-12-16 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md)). Nothing more. |
| T-REQ-206 | ui-browser | Added on 2026-12-15 (lane `ui-store`), 1.8 [13D4 17] [ADR-B07E]. The page `camera-list`, as T-REQ-205. A tick of camera 3 (held) and an untick of camera 2 (it waits); a live state with `device_changes` 1; the release of the first answer, then of the second. | No rescan while a request runs. After the first answer, the close of camera 2 goes first. The rescan goes only after the second answer. |
| T-REQ-207 | ui-browser | Added on 2026-12-15 (lane `ui-store`), 1.8 [13D4 20] [ADR-B07E]. The page `camera-list`, four cameras, a group of cameras 0 to 2 that records, `device_changes` 0, then 1. A live state ends the recording; the rescan answers HTTP 500; then the answer of a stop request. | One rescan only: the stop answer, which sets only `deviceChangesSeen` to null, does not send the failed rescan again. |
| T-REQ-208 | ui-browser | Added on 2026-12-15 (lane `ui-store`), 1.8 [G2, B14]. The page `camera-list`, two cameras; the tool bar of the collapsed sidebar (`CollapsedToolbar` of `LeftSidePanelContent.tsx`) with a camera that streams. Live states: each camera `ready`; camera 1 `adjusting`; camera 1 `adjusting` during a recording; each camera `ready`. | The record button is enabled, disabled, enabled (a stop is always possible) and enabled, as the record button of the recording panel. |
| T-REQ-209 | ui-browser | Added on 2026-12-16 (lane `ui-store`, CR17), 1.8 [ADR-32PN]. The page `preview` with `requests`: the overlay of the camera page and the camera list, an empty list, the provider connected to `ui_server.py` with no camera; each Detect answers no camera. 1.5 s of live states after the first Detect. | One Detect in all, with no `user_act`. |
| T-REQ-210 | ui-browser | Added on 2026-12-16 (lane `ui-store`, CR16), 1.8a [ADR-32PN]. The page `camera-list` with no camera; stored settings of camera 0 with `MANUAL`, `exposure` -5 and rotation 1. A live state with a group of camera 0 whose status has a `rate_fallback` warning; then a Detect that lists camera 0. | The desired config of camera 0 and its stored settings keep `MANUAL`, -5 and rotation 1. |
| T-REQ-211 | ui-browser | Added on 2026-12-16 (lane `ui-store`, CR16), 1.8a, 1.5 [ADR-32PN]. The page `camera-list`, two cameras; camera 0 set to `MANUAL`; then the answer of an exposure search with `done` for camera 0 and a config equal to its desired config in `AUTO`. | The desired config and the stored settings of camera 0 hold `AUTO`. |
| T-REQ-212 | ui-browser | Added on 2026-12-16 (lane `ui-store`, CR16), 1.8a [ADR-32PN]. The page `camera-list`, three cameras, a group of cameras 0 and 1. In turn: an untick of camera 2; a change of rotation of camera 0; its apply answered with HTTP 409; a Detect that no longer lists camera 2; a desired focus 300 of camera 1 and a live state with a focus range 0 to 250. Then, in a new page, camera 0 stored unticked before the first Detect, and a tick of it. | After each step the stored settings equal `buildPersistedEntry` of each row of the list: camera 2 unticked; rotation -1 again after the refusal; no entry of camera 2 after the Detect; focus 250; camera 0 of the new page stored ticked. |
| T-REQ-213 | ui-browser | Added on 2026-12-16 (lane `ui-store`, part 2), 1.8 [ADR-32PN]. The page `camera-list`, four cameras, a group of cameras 0 to 2, the applies held. A tick of camera 3; while its request runs, an untick and a tick of camera 1; the answer released; then a live state with cameras 0, 2 and 3. | One request went in all: the open of camera 3. The untick and the tick of camera 1 leave nothing that waits, so the live state that leaves camera 1 out sends no open. |

## 2. Part 2: one frame rate for all cameras

### 2.1 The rule

- The camera list has one frame rate choice for all cameras, at the top [F1].
- It offers 30 fps and 60 fps (the UI offers only 30 fps since 2026-12-08: 2.5). Nothing below 30 fps is offered [F3], and no size below the size
  floor (640 wide and 360 high, [`windows-capture.md`](windows-capture.md) 22.2, Q887 to Q889); 29.97 fps counts as 30 (2.6,
  item 8 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)). A rate above 60 fps is not offered [A14].
- The group runs at 60 fps only when each selected camera passed a real 60 fps rate check. Else the
  group runs at 30 fps, and the camera list says which camera could not [F2].
- A change of the rate is refused during a take [F4].

### 2.2 Where the value lives

- The UI writes the same value to `framerate` of each camera config in the apply request. The API
  keeps its field for each camera. No group field [Q13].
- The capture layer reads `config.framerate` of each camera, and the one-rate rule of D18
  ([cap 7.5]) already refuses a request with two rates (HTTP 422). Thus a consumer that sends its own
  configs (freemocap) gets the same rule, with no change of the API.
- The UI never sends -1 or 0. The API keeps -1 and 0 ("auto", D16) for other consumers, with no UI
  [A15]. The auto rate of D16 can give 60 to a camera that has no 30; the one-rate rule then refuses
  a mixed group, as today.

### 2.3 What an apply does when the rate changes

- A change of the rate reopens each camera whose rate changes, because `needs_reopen` gives true
  for a rate change [D31]. A reopen recreates the rings of that camera and repeats the warm-up and
  the rate check [cap 11.2]. Thus each selected camera reopens. A camera that is not selected does
  not open.
- A camera in `AUTO` reopens with its held value. After the warm-up, it searches at the new rate,
  before the check of [cap 10.2] judges it (1.3b) [G1]. It has no start-up rate check.
- A camera in `MANUAL` reopens with its value, and the start-up rate check of [cap 10.1] judges it.

### 2.4 The real 60 fps check and the fall back

**Note (2026-12-08).** Rule 10 of [ADR-YR30](../decisions/entries/YR30-decisions-of-the-user-after-the-design-review-of-the-phase-7-spec-q1293-to-q1304.md) replaces this fall back: a camera that cannot hold 60 fps fails, and the
other cameras run at 60 fps. That rule is decided, not built. For now the 60 fps lane only keeps 60 fps off in the
UI (the note of 2.5, [ADR-JHK0](../decisions/entries/JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 8). The change of rule 10 is its own lane with a design review (rule 7 of ADR-JHK0
replaces the place of that lane in rule 11 of ADR-YR30). Until then, the fall back of this section stays, with
[cert 5.3] and T-CERT-58.

This section is the one definition of the fall back to 30 fps. [ux 4.5] and [cert 8.2, 5.3] point
to it. In short:

1. When: the group rate of the request is 60 fps, and one selected camera fails at 60 fps: a camera in
   `MANUAL` (or with no working exposure control) at the stage `set mode` or `rate check`; a camera
   in `AUTO` whose search finds no value that holds 60 fps [H4]; or a camera in `AUTO` whose check
   after its search fails [B7]. The last case is decided by [F2] and [Q10]: the group runs at 60 fps
   only when each selected camera passes a real 60 fps rate check, and the server falls the group
   back to 30 fps one time [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
2. What: the main process applies the configs from before the request, at 30 fps, to each selected
   camera, one time for the group. Each camera reopens at 30 fps, and each camera in `AUTO` searches
   again.
3. What a client sees: no camera stays `failed` for that failure, and `camera_failures` does not hold
   it. The configs are at 30 fps, and one `rate_fallback` item names each camera that failed at
   60 fps: in the apply response for a failure at the start-up, else in the status `warnings` of the
   live state [B17]. Thus a client that asked for 60 fps reads `framerate` 30 and the
   `rate_fallback` item, not a `rate-low` failure. The time limits of a client that waits are in
   1.3b: 25 s from the apply response, and 45 s more after the `rate_fallback` item appears (30 s and 50 s with
   the gain phase of 1.3d).
4. No fall back: a failure at another stage (`open`, for example), a request at 30 fps, or a second
   failure at 30 fps (that camera stays `failed`).

The detail:

- When the user picks 60 fps while cameras stream, the UI sends the apply request at once. When no
  camera streams, the UI keeps the choice, and the next connect sends it.
- For a camera in `MANUAL`, the check is the start-up rate check of [cap 10.1] at 60 fps, over the
  warm-up frames 6 to 90 of each camera, with the exposure of its config. No other probe runs [A16].
- For a camera in `AUTO`, the check at 60 fps is its search at 60 fps and the check of [cap 10.2]
  after it (1.3b) [G1].
- The fall back [Q10]: when the group rate of a request is 60 fps, the main process applies the
  configs from before the request to each selected camera [A17] in these cases:
  - a selected camera fails at the stage `set mode` or `rate check` [A17];
  - the search of a camera in `AUTO` finds no value that keeps 60 fps [H4]. The fall back then starts
    at once, with no check of that camera;
  - the check of [cap 10.2] after the search of a camera in `AUTO` fails [B7], decided by [F2] and
    [Q10] (item 1 above). The fall back then starts when the check fails.

  For a new group, the configs from before the request are the configs of the request with
  `framerate` 30. Each camera then reopens at 30 fps (`failed` cameras by "apply again" [cap 8.3]),
  with its held value. Each camera in `AUTO` searches again at 30 fps (1.2 item 1) [G1].
- The fall back runs one time. A camera that also fails at 30 fps stays `failed`.
- A failure at another stage (`open`, for example "in use by another program") gives no fall back.
  That camera is `failed`, and the others run at 60 fps [A17].
- The fall back runs in the main process. It is one fall back for the group: a second camera that
  fails at 60 fps does not start a second one [H4].
- A fall back at the start-up (a camera in `MANUAL`, stage `set mode` or `rate check`) comes before
  the apply answers. A fall back that the search of a camera in `AUTO` starts comes after the apply
  has answered [H1]. It runs with no new request. Its `rate_fallback` items go into the status
  `warnings` of each camera that failed at 60 fps, and the configs at 30 fps go into the live state
  (1.3b) [B17].
- The result has the configs at 30 fps and one warning item of the kind `rate_fallback` for each
  camera that failed at 60 fps: in the apply response for a fall back at the start-up, else in the
  live state:
  `The group runs at 30 fps. Camera a1b2 measured 29.66 fps in its 60 fps mode at exposure -7.`
  The UI shows it with the label form, for example `Camera 2 · Razer Kiyo Pro measured ...` (1.8).
  `camera_failures` does not hold these failures, because the cameras run again.
- For a camera in `AUTO` whose search found no value, the measured rate and the exposure of the text
  are those of the trial with the highest measured rate [B7].
- The extra sentence of the earlier draft for a value found at another rate goes [B9]: a camera in
  `AUTO` searches at each rate (1.3a) [G1].
- Measured: the Kiyo Pro gave 29.7 to 30.4 fps in its 60 fps mode at each exposure from -7 to -10
  [M `research/usb_cameras/docs/free_run_log_20261120.md` §9]. Thus a group with the Kiyo Pro falls
  back to 30 fps.

The cost: each camera closes (272 to 1,122 ms [cap 6.9]), opens (about 0.9 s on the Kiyo Pro, same
file), and counts 90 warm-up frames (1.5 s at 60 fps). That is about 3 to 4 s for a group in
`MANUAL`. A fall back adds about 5 s more (warm-up of 3 s at 30 fps). The worst case is about 9 s.

With cameras in `AUTO`, each open also has a search and a check (1.3b) [G1]:

- At 60 fps: about 5.3 s of search and 1.3 s of check, so about 10 s in total. A camera that is slow
  at each value but one (the C922 pattern of 1.3 item 3) takes about 0.85 s for each slow value, so
  about 7 s of search.
- A fall back after a failed search at 60 fps (about 7 s): about 2 s to close and open, 3 s of
  warm-up, 10.7 s of search and 2.5 s of check at 30 fps, so about 18 s more.
- The worst case of a usual group is then about 30 s.

During this time, the selector shows "Checking 60 fps…": the UI reads the live state, and the text
stays until no selected camera is `starting`, `waiting`, `adjusting` or `checking` [H1]. Each camera
tile shows its state:
`starting` and `waiting` with no preview, then `adjusting` and `checking` with the preview.

How the result is kept [A18]:

- The main process keeps nothing new. The `rate_fallback` items of the response, or of the status
  `warnings`, are the result. The status keeps them until the next apply request of the user [B17].
  The reopen and the "apply again" of the fall back itself do not clear them: they are in
  `CameraStatus.group_warnings`, which `reset_for_start` does not clear (1.5) [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
- The main process tells "no value kept 60 fps" from other failures by `exposure_search.reason`
  `no-value-kept-rate` (1.5) [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).
- The UI keeps the last `rate_fallback` text for the app run and shows it under the selector. It
  clears the text at the next pick of the rate or at a new detection.
- The 60 fps choice stays available after a fall back. A new pick runs the check again, for example
  after the user adds light or changes an exposure [Q9].

### 2.4a The fall back in the code

The rules above do not give these points. Each item is a choice of the agent of step 4 that the user
accepted on 2026-11-21 [ADR-1T0S](../decisions/entries/1T0S-choices-of-step-4-one-frame-rate-and-the-fall-back.md):

1. The group rate of a request is 60 fps when the request selects a camera whose `framerate` is
   within 0.5 fps of 60, the tolerance of 2.5.
2. The configs from before the request: each camera of the group after the apply gets its config from
   before the request. A camera that the request adds, and each camera of a new group, gets the config
   of the request. Each config gets `framerate` 30. A camera that the request unselects stays closed.
3. The main process runs the fall back as an apply of these configs (`CameraGroup.apply`). The fall back
   has no whole-request check of [cap 8.3], and it does not clear the group warnings. Its retry list
   (`retry_camera_ids`, [cap 8.3]) holds each camera that failed at 60 fps, except a camera whose failure
   code (at the request, and again when the fall back runs) is a wedge code (`WEDGE_CODES`: `stalled`,
   `hung`, `device-removed`, `process-ended`); no other `failed` or `dead` camera opens again [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md).
   It also leaves out each camera of `hung_camera_ids` ([cap 7.6 item 19]) ([ADR-31CX](../decisions/entries/31CX-choices-of-the-first-build-review-of-the-hung-camera.md)
   item 6). The fall back that the watch starts (item 5) has an empty retry list: it starts no camera
   process again ([ADR-15CJ](../decisions/entries/15CJ-decision-of-the-user-the-fall-back-watch-restarts-no-camera.md),
   Q1168 of the user, which changes this item and item 5 of ADR-1T0S for the watch only). A camera that is only
   slow still goes to 30 fps: its running process takes the configs at 30 fps (a settings change, with a reopen
   of its source when the mode changes). A slow camera that is `failed` or `dead` when the watch fires, with a
   code that is not a wedge code, stays as it is, with `camera_not_retried`, until "Update Cameras" names it.
   Thus the watch opens no camera that a detection does not hold ([cap 7.6 item 17]). Before the reopen,
   it writes one `rate_fallback` item into `group_warnings` of each camera that failed at 60 fps. A fall
   back at the start-up also puts these items in `warnings` of the apply response. The item has `kind`,
   `camera_ids` (one camera) and `text`. It has no `control`, as `start_failure`.
4. The text gives the measured rate with two decimals, the mode rate as the shortest number (`60`,
   `59.94`) and the exposure as an integer. A camera in `MANUAL` gives the rate of its start-up rate
   check and the exposure of its config. A camera in `AUTO` whose check after its search failed gives
   the rate of that check and its held value. A camera that failed at the stage `set mode` has no
   measured rate. Its text is `The group runs at 30 fps. Camera a1b2 could not set its 60 fps mode.`
   A text with a measured rate and no exposure value ends after the mode: `... in its 60 fps mode.`
   A camera in `AUTO` whose search ran but gave no measured rate has the text
   `The group runs at 30 fps. Camera a1b2 found no exposure that keeps 60 fps.` The main process reads
   the mode rate, the measured rate and the exposure when it sees the failure, not when the fall back
   runs.
5. A fall back that a search starts: after an apply request at 60 fps, the watch thread of the group
   examines each camera in `AUTO` each 0.1 s (`WATCH_INTERVAL_S`). It starts the fall back when the last
   ended search of a camera came after the request and has the reason `no-value-kept-rate`, or when the
   camera is `too_slow` after such a search. The status field `held.count` (the search count of the
   ended search) is more than the search count before the request for such a search. The watch stops
   when the fall back starts, when no camera of the group is `starting`, `waiting`, `adjusting` or
   `checking`, at the next apply request of the user, at a search of the button or of "Search again",
   and at the close. Thus a search on request starts no fall back: it is not a request at 60 fps. The fall back
   that the watch starts restarts no camera process (item 3) ([ADR-15CJ](../decisions/entries/15CJ-decision-of-the-user-the-fall-back-watch-restarts-no-camera.md)).
6. The watch thread starts the fall back on the event loop of the group, as the end of a take after an
   error. The log gets a failure of the fall back.
7. One flag of the group (`request_runs`) tells that a change of the cameras runs: an apply request of
   the user from its whole-request check to its end, with its fall back at the start-up, and each fall
   back. The check of the flag and its set have no wait between them. While the flag is set, an apply
   request, a record start, the button and "Search again" get HTTP 409 with the reason
   `Another change of the cameras runs now. Send the request again when the cameras are ready.` Each
   apply request of the user also adds one to a request count of the group. The watch keeps the count
   of the request at 60 fps with its configs. On the event loop, a fall back of the watch does not run
   when its count is not the current count, or while the flag is set, and the log tells why. The watch
   clears its configs only when they are still the configs that it read. Thus two changes of the
   cameras never run at the same time, a fall back never replaces a later request of the user, and the
   `rate_fallback` items keep the lifetimes of 1.5. The close is not refused: it ends a change that
   runs. An apply request to a group whose close runs, or whose close failed (the teardown of a failed start keeps
   such a group listed with its flag set, [`windows-capture.md`](windows-capture.md) 11.3), gets HTTP 409 with the
   reason `The close of the cameras runs now or failed. Close the cameras, then send the request again.` [U Q1610]. This
   check comes before the check of the flag
   ([ADR-GN2W](../decisions/entries/GN2W-choices-of-the-memory-of-failed-cameras.md), proposed; [U Q1610] is a decision
   of the user in its item 11). A request that makes a group and is cancelled while the group starts tears the group
   down in the same way, and the cancel goes on to its caller (T-CAP-341, T-CAP-342). The close of a teardown runs in
   its own task, so a second cancel does not cut it. The group stays listed, and its cameras stay held, until that
   close ends. A close that raised keeps the group listed with its flag set
   ([ADR-5XBK](../decisions/entries/5XBK-choices-of-the-cancel-start-lane.md)). With no camera group, the flag `creating` of `CameraGroupManager` does the same job: an apply
   request that would make a group sets it with no wait after it found no group, and clears it at its
   end. A second apply request that finds no group while the flag is set gets the same HTTP 409 with the
   same reason. A close of all groups adds one to the count `closes` of the manager; a request that makes
   a group and finds the count changed after its detection gets HTTP 409 with the reason `The cameras
   were closed while the request ran. Send the request again.` and makes no group. Thus two requests never make two groups [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md).
8. T-REQ-19 at 60 fps: the fall back comes after the failure, so the status then holds the result at
   30 fps. The test reads the reason at 60 fps in the log line of the failure.
9. A recording is never changed by a change of the rate (a decision of the user). A fall back does not
   run during a take, during a record start (`take_busy`) or during a close. The log tells why. A
   record start that passes its check clears the configs of the watch.

### 2.5 When the UI offers 60 fps

**Note of 2026-12-08.** The owner said: "drop that message and disable the 60fps option for now. Tackling higher
fps will come later when we remove the lockstep gate". So the UI disables 60 fps for each camera set, chooses 30 fps
and shows no reason text and no tooltip for it. One switch, `OFFER_60` of `rate-choice.ts`, does this; `rateChoice` and
its tests stay. A stored or incoming choice of 60 ends at 30 in what the UI sends. The server and its 60 fps logic do
not change: a client of the API, for example FreeMoCap, can still ask for 60 fps [ADR-0XH1](../decisions/entries/0XH1-the-ui-offers-no-60-fps-for-now.md). The rules below hold
again when `OFFER_60` is true. T-REQ-160 tests the switch.

- 60 fps is enabled when each selected camera has a rate within 0.5 fps of 60 at its size in
  `supported_modes` (the mode choice of [cap 7.5]), and those rates are equal by D17.
- Else 60 fps is disabled. Its tooltip names each camera that has no 60 fps mode at its size, for
  example `Camera 3 · Logitech C930e has no 60 fps mode at 1920x1080`.
- A camera with 59.94 fps only at the size makes 60 fps disabled when another camera has 60, because
  D18 refuses 59.94 with 60. No new rate class for 59.94 and 60 [Q14].
- When 60 fps is the choice and the user ticks a camera that has no 60 fps mode, the UI sets 30 fps
  and shows the reason under the selector. While cameras are open, the tick sends this change at once:
  each camera reopens at 30 fps and searches again (1.8) (Q1053 of
  [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)).

### 2.6 The one-rate rule and the warning `mixed_rate`

- The rule of D18 stays. It is the enforcement in the API.
- With the choice 30 fps, a camera that has 29.97 and no 30 gets 29.97 [D15]. The group can then mix
  29.97 and 30. The warning `mixed_rate` of U15 stays as it is.
- The selector shows "30 fps" for a group at 29.97 fps.

### 2.7 Refusals

- During a take: HTTP 409 by D36 [F4]. The UI disables the selector while a recording runs, with the
  tooltip `stopRecordingFirst` ("Stop the recording first"), as the "Update Cameras" button
  [UI 11-20] (1.8).
- While a camera is `starting`, `waiting` or `adjusting`: HTTP 409 [agent 45 of cap]. The UI disables
  the selector in that time.

### 2.8 UI

- `CameraConfigSidebarPanel.tsx`: a `SegmentedControl` "30 fps | 60 fps" in the header, before the
  stream buttons. Since 2026-12-08 its 60 fps option is always disabled (the note of 2.5). It uses the house components of the header.
- The selector is in the flow of the header row. It is never drawn over another item. The selector uses
  the small size `segmented-control-sm` [ADR-66VD](../decisions/entries/66VD-decisions-of-the-user-on-the-first-ui-review-findings.md).
  When the header is too narrow for one row, its items wrap to the next row. The selector stays fully
  visible inside the sidebar at each window size ([ADR-A716](../decisions/entries/A716-choices-of-the-first-ui-review-lane.md) item 7).
- `SegmentedControl` is in the flow of its parent by default. Only the Cameras/Playback tab switch of
  `MainTabPanel.tsx` has the fixed place: it passes the class `main-segmented-control` (position
  absolute) [ADR-66VD](../decisions/entries/66VD-decisions-of-the-user-on-the-first-ui-review-findings.md). No other
  caller passes `main-segmented-control` [ADR-A716 item 6].
- The store slice gets one action that sets `framerate` of each camera config (desired) to the
  choice. The default choice is 30. `createDefaultCameraConfig` sets `framerate: 30` [A15].
- A pure function `rateChoice(cameras)` in a new file `skellycam-ui/src/store/slices/cameras/rate-choice.ts`
  gives `{can60: boolean, reasons: string[]}` from the selected cameras, their sizes and their
  `supported_modes`. The reasons use the label form.
- The per-camera rate control `CameraConfigFramerate.tsx` is not used by any rendered component. It
  goes [A15].

The rules above do not give these points. Each item is a choice that the user accepted on 2026-11-21
[ADR-1T0S](../decisions/entries/1T0S-choices-of-step-4-one-frame-rate-and-the-fall-back.md):

- The selector shows 60 fps when the desired `framerate` of the first selected camera (else of the
  first camera) is within 0.5 fps of 60. Else it shows 30 fps. A pure function `chosenRate(cameras)` in
  `rate-choice.ts` gives the choice.
- A pick sets the choice (the action `frameRateChosen`) and clears the note under the selector. When
  a camera streams, the UI then sends one apply request at once. It holds each camera of the group with
  its applied config (the config of the server) and the new rate. It holds no edit that the user did not
  apply, and no camera that is not in the group: a tick adds it (1.8). A pure function
  `rateRequestConfigs(groupConfigs, rate)` in `rate-choice.ts` gives the configs. The response of a
  pick does not replace the desired configs: an edit that the user did not apply stays. When the
  request fails, the choice goes to the rate of the group in the live state at that time, else to the
  rate before the pick (`groupRate` in `rate-choice.ts`).
- The selector is disabled during a recording ("Stop the recording first"), and while a camera is
  `starting`, `waiting` or `adjusting` (2.7, "Setting exposure…", as the button of 1.8). Each option is
  then a disabled button, also for the keyboard. The option 60 fps is a disabled button when `can60` is
  false. The reason is a visible text under the selector, and the selector names it with
  `aria-describedby`. `SegmentedControl` gets an optional field `disabled` for each option and an
  optional `describedBy`.
- The selection request of 1.8 also sends a camera of the group whose desired rate differs by more than 0.5 fps
  from the rate of the group in the live state, with its applied config and the desired rate (`selectionRequest`) [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md) [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md)]. A detection gives each camera the
  current choice: the rate of `chosenRate` of the camera list before the detection, else of the new
  list (`withChosenRate` in `rate-choice.ts`). Thus the tick of 2.5 and a new camera never give a
  request with two rates.
- `rateChoice`: a camera with an empty `supported_modes` has no 60 fps mode at its size. A camera with
  59.94 fps at its size, when another camera has 60, gets the reason
  `Camera 3 · Logitech C930e has 59.94 fps, not 60 fps, at 1280x720`. The UI keeps `supported_modes` of
  the detection result (`Camera.deviceInfo.supportedModes`). The reasons are in English only, as the
  texts of the server.
- The note under the selector: when a live state holds a `rate_fallback` item whose text the last live
  state did not hold, the UI sets `framerate` 30 in the desired config of each camera. It keeps the text of the
  item, in the label form of 1.8, as the note. A pure function `rateFallbackText(groups)` gives the text
  of the first `rate_fallback` item, or null. The note stays for the app run. A pick or a detection
  clears it. The tick of 2.5 puts its reason in the same note.
- "Checking 60 fps…" shows under the selector in place of the note from a pick of 60 fps that the UI
  sends, or from a new `rate_fallback` item in a live state where a camera is busy. It ends at a live
  state with no camera that is `starting`, `waiting`, `adjusting` or `checking`, while no apply request
  of the UI runs. A failed request also ends it. At the response of a pick that holds a camera in
  `AUTO`, the text stays until the next live state, because the cameras search after the response. At
  the response of another pick, the last live state decides. The pure functions
  `nextRateChecking(checking, busy, applying, newFallback)` and
  `rateCheckingAtResponse(checking, autoSent, busy)` in `rate-choice.ts` give the next value. Thus a
  later search on request or a restart does not show the text, and the text does not stay on when no
  camera is busy.
- The reason of the selector, its note and "Checking 60 fps…" share the one message line of the list with the
  warning line (1.8). The line shows one of them, and the others are its tooltip
  [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md).

### 2.9 Changes to windows-capture.md

Applied on 2026-11-20 in [`windows-capture.md`](windows-capture.md) sections 7.5, 8.2, 11.3 and 16.2.
The text below is the record of the change.

Change to section 7.5, item "Auto rate": add "The UI does not send the auto rate. It writes one rate,
30 or 60, to each camera (`camera-requests.md` 2.2). The API keeps -1 and 0 for other consumers."

Change to section 7.5: add the item "**Fall back to 30 fps**: a request whose group rate is 60 fps
falls back to the configs from before the request, one time, when a selected camera fails at
`set mode` or `rate check`, or when a camera in `AUTO` finds no exposure that keeps 60 fps or fails
the check after its search (`camera-requests.md` 2.4)." The last case is decided by [F2] and [Q10]
(2.4 item 1); W 7.5 and W 8.2 state it [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).

Change to section 8.2: add the rows "| `failed` at 60 fps (stage `set mode` or `rate check`) | the
fall back of `camera-requests.md` 2.4 | `starting` at 30 fps |" and "| `adjusting`, `checking` or
`too_slow` at 60 fps (a camera in `AUTO`) | the fall back of `camera-requests.md` 2.4 | `starting` at
30 fps |".

Change to section 11.3: the kind `rate_fallback` (see 1.10).

Change to section 16.2, T-CAP-20 item (3): "apply a request that gives all three cameras the rate
60, where each fake delivers 60."

### 2.10 Tests

| ID | Kind | Set-up | Pass criterion |
|---|---|---|---|
| T-REQ-30 | fake | Three fakes `ready` at 30 in `MANUAL -7`, each with 60 in its modes and delivering 60; apply 60 for each. | Each camera reopens one time; the group rate is 60; no `rate_fallback`; each is `ready`. |
| T-REQ-31 | fake | As T-REQ-30, but one fake delivers 29.66 fps in its 60 mode. | Each camera reopens two times (60, then 30); the response has configs at 30 and one `rate_fallback` item for that camera with "29.66"; `camera_failures` is empty; each is `ready`. |
| T-REQ-32 | fake | Three fakes `ready` at 30 in `AUTO`, each with 60 in its modes and the brightness of T-REQ-01; one delivers 29.66 fps at each value in its 60 mode; apply 60 for each. | The apply answers with the three at 60 in `adjusting`; each camera searches at 60; the search of the slow camera fails because no value keeps 60 fps, and the one fall back of the group starts with no check of that camera and with no new request [H4, B17]; each camera reopens at 30 and searches again [G1]; the live state then has the configs at 30 with `exposure_found_at_fps` 30, and the status `warnings` of the slow camera hold one `rate_fallback` item, with no sentence on a value found at another rate [B9]. Second case: the slow camera keeps 60 fps at -7 in its search, then delivers 29.66 fps in the check of [cap 10.2]: the same one fall back starts when the check fails [B7, F2, Q10]. |
| T-REQ-33 | fake | As T-REQ-30, but one fake is in use at the reopen. | No fall back; that camera is `failed`, stage `open`; the two others run at 60. |
| T-REQ-34 | fake | As T-REQ-31, and the slow fake also fails at 30. | One fall back only; that camera is `failed`, stage `rate check`, at 30; the others run at 30. |
| T-REQ-35 | fake | A new group (no group runs) connects at 60 in `MANUAL -7`; one fake delivers 29.66 at 60. | The group runs at 30; the response has `rate_fallback`. |
| T-REQ-36 | fake | A recording runs at 30; apply 60. | 409; nothing reopens. |
| T-REQ-37 | fake | A camera is `adjusting`; apply 60. | 409; the detail names the camera and `adjusting`. |
| T-REQ-41 | fake | A fake in `AUTO` held at -7, found at 30, delivering 60 at -7 and 30 at each other value at 60 fps; apply 60. | The apply answers with the camera `adjusting` at 60; the camera searches before its check judges it [G1]: the result is -7, and `exposure_found_at_fps` is 60 in the live state; then the check of [cap 10.2] passes, and the camera is `ready` at 60 [H1]. |
| T-REQ-38 | ui-unit | `rateChoice`: (1) all with 60 at their sizes; (2) one with 60 at 1280x720 only and set to 1920x1080; (3) one with 59.94 and one with 60; (4) no selected camera. | (1) `can60` true; (2) false, the reason has the label form and 1920x1080; (3) false; (4) false. |
| T-REQ-39 | ui-manual | The app with the C922 and the Kiyo Pro streaming at 30 in `AUTO`; pick 60; pick 60 again. | "Checking 60 fps…" shows; the previews show while the cameras search at 60, then at 30; then 30 fps is the choice, with the `rate_fallback` text for `Camera n · Razer Kiyo Pro` under the selector; 60 stays available, and the second pick runs the check again. |
| T-REQ-40 | hardware | Windows. The C922 and the C930e at 1280x720 in `MANUAL -7`; pick 60, then 30. Then the same in `AUTO`. | The result (60 or the fall back) and the time of each change are recorded; no camera stays `failed`. In `AUTO`, the time of each search at 60 fps and at 30 fps is recorded. |
| T-REQ-84 | fake | One fake in `AUTO` with 30 and 60 in its modes and the brightness of T-REQ-01, `ready` at 60 after an apply of 60. The watch of the group makes no round from the apply until the end of the search below. Then the fake delivers 29.66 fps after each later set (`rate_after_change`); press the button; then the watch makes its rounds again. | The search fails with `no-value-kept-rate`; no fall back: the camera stays at 60 with no new open, and no status has a `rate_fallback` item (2.4a item 5). The test fails when the button search does not stop the watch, at each thread timing. |
| T-REQ-85 | fake | Three fakes in `MANUAL -7` with 30 and 60 in their modes; C delivers 29.66 fps. All three `ready` at 30; unselect C; apply 60 for A and B; then a request that names only C, at 60. | A and B run at 60 before the last request. After it: one fall back; A, B and C run at 30 and are `ready`; C has one `rate_fallback` item; A and B have none (2.4a item 2). |
| T-REQ-86 | fake | One fake whose detection lists 60 fps (`detected_modes`), but whose source has 30 fps only; `MANUAL -7`; connect at 60. | The apply answers 200 with the config at 30 and one `rate_fallback` item with the text `The group runs at 30 fps. Camera <id> could not set its 60 fps mode.`; `camera_failures` is empty; the camera is `ready` (2.4a item 4). |
| T-REQ-87 | ui-unit | `rateChoice`: (1) a selected camera with an empty `supported_modes`; (2) one camera with 59.94 only and one with 60 at 1280x720. | (1) `can60` false, the reason `Camera 1 · Cam A has no 60 fps mode at 1280x720`; (2) false, the reason `Camera 1 · Cam A has 59.94 fps, not 60 fps, at 1280x720` (2.8). |
| T-REQ-88 | ui-unit | `chosenRate`: the first selected camera at 60, at 59.94, at 30, at 29.97; no selected camera; no camera. | 60, 60, 30, 30, the rate of the first camera, 30 (2.8). |
| T-REQ-89 | ui-unit | `rateRequestConfigs` with the applied configs of A and B (B unticked in the list, still in the group), A with a pending edit in the list, and C ticked but not in the group; rate 60. | A and B with their applied configs, `framerate` 60 and `use_this_camera` true; no pending edit; no C (2.8). |
| T-REQ-90 | ui-unit | `rateFallbackText` with no item, with a `rate_fallback` item and with an `add_light` item; `nextRateChecking` with a new fall back item; while checking with a busy camera, with no busy camera while an apply runs, and with no busy camera and no apply; not checking with a busy camera (a later search on request, with an old item); a new item with no busy camera. `rateCheckingAtResponse` with a camera in `AUTO` and no busy camera, and with no camera in `AUTO` and no busy camera. `groupRate` with a group at 30, with a group at 60, and with no group. | null, the text, null; true, true, true, false, false, false; true, false; 30, 60, the rate before the pick (2.8). |
| T-REQ-91 | fake | One fake in `AUTO` at 30, then an apply of 60 where the search keeps no value but the check passes (`ready`). The watch of the group makes no round until a take runs; then it makes its rounds. During the take, `CameraGroup.fall_back` is also called on the event loop. | The take keeps running at 60 with no new open; no status has a `rate_fallback` item; the log has a line that the fall back did not run; the record start cleared the configs of the watch (2.4a item 9). |
| T-REQ-92 | fake | One fake in `AUTO` at 30 delivers 29.66 fps; apply 60. The fall back that the search starts waits on the event loop until a request of the user (`MANUAL -9` at 30) has answered. | The request of the user answers 200; the fall back does not run, and the log tells why; the camera runs `MANUAL -9` at 30; no status has a `rate_fallback` item (2.4a item 7). |
| T-REQ-93 | fake | As T-REQ-92, but the apply of the fall back waits until a request of the user (`MANUAL -9` at 30) has answered; then the fall back ends; then a new request of the user. | The first request of the user gets 409 with the reason of 2.4a item 7; the camera then runs the configs of the fall back, with its `rate_fallback` item; the new request clears the item (2.4a item 7, 1.5). |
| T-REQ-94 | fake | One camera `ready` at 30. On the event loop, `CameraGroup.fall_back` with a camera that has no measured rate after a search, then with a camera whose mode rate at the failure was 60, then with a measured rate and no exposure value. | The texts `The group runs at 30 fps. Camera <id> found no exposure that keeps 60 fps.`, `... measured 29.66 fps in its 60 fps mode at exposure -7.` and `... measured 29.66 fps in its 60 fps mode.` (2.4a item 4). |
| T-REQ-98 | ui-unit | `replacesDesired` for the response of a pick, of a settings request and for a camera that the request did not send. | false, true, false: the response of a pick keeps the unapplied edits of the list (2.8). |
| T-REQ-96 | fake | Two fakes `ready` at 30 in `MANUAL -7`; B delivers 29.66 fps. A request at 60 for both; its apply waits after it returned. During the wait: a request at 30 with `exposure` -9, a press of the button and "Search again" for A. | Each gets 409 with the reason of 2.4a item 7. Then the first request falls back: both cameras run at 30 with -7; B has one `rate_fallback` item (2.4a item 7). Also: two apply requests while no group exists, the detection of the first one slow: the second gets the same 409 (the flag `creating`), a third after it still gets it, and one group is made [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md). |
| T-REQ-97 | fake | As T-REQ-96, but with no wait in the product code: the reopen of A at 60 waits in its open (`hold_opens`), so B fails at 60 while A is `starting`. Then a request for B alone at 30 with -9. | That request gets 409. After the release of A, the first request falls back: A and B run at 30 and are `ready`; no camera is `dead` (2.4a item 7). |
| T-REQ-101 | ui-browser | The harness page `camera-list`: `CameraConfigSidebarPanel` with four fake detected cameras in the store and no server. Two cases: no camera has a 60 fps mode, and each camera has one. Since 2026-12-08 no reason text shows in either case (the note of 2.5). Windows 560, 800, 1280 and 1600 px wide, each 500 and 900 px high. | The box of the selector overlaps no other item of the header (the count, each button), no reason or note line and no camera row; it is inside the box of the sidebar panel; at the centre of each option, `elementFromPoint` gives that option, or the selector itself for a disabled option, which takes no pointer events (`.disabled` of `components.css`) (2.8) ([ADR-A716](../decisions/entries/A716-choices-of-the-first-ui-review-lane.md) item 3). |
| T-REQ-95 | ui-unit | `pendingCameraChanges` with a group camera whose desired rate is 30 and applied rate 60, one at 30 and 29.97, and one ticked camera not in the group; `withChosenRate` with an old list at 60 and a new list at 30, and with an empty old list. | The first camera is in `renumber`, the second is not, the third is in `add`; each new camera gets 60, then the rate of the first selected camera of the new list (2.8). |

## 3. Part 3: USB link label

### 3.1 The rule

- Each camera in the camera list has a label `USB 2` or `USB 3` next to its name [L1].
- The label shows the speed of the link of the camera now. A USB 3 camera in a USB 2 port shows
  `USB 2` [L2].
- The value is a new field of the detection result [L3]. Each operating system has a test [L4].
- A link speed that cannot be read shows `USB ?`. A virtual camera shows the label `virtual` [Q12].
- Later, not now: a click on the label opens a diagram of the cameras on their USB controllers [L5].
  Section 3.8 names it as future work only.

### 3.2 The field

`CameraDeviceInfo` gets one field. Its name and its values are a decision [G8] (they were [A19]):

```python
usb_link: Literal["USB 1", "USB 2", "USB 3", "unknown"] = "unknown"
```

- `USB 3` covers each SuperSpeed link (5, 10 and 20 Gbit/s). `USB 2` is high speed (480 Mbit/s).
  `USB 1` is low or full speed (1.5 or 12 Mbit/s).
- `unknown`: not a USB camera (a built-in PCI or MIPI camera, a network camera), a virtual camera, a
  lookup that failed, or a system with no lookup. A failed lookup never fails the detection.
- A virtual camera keeps `usb_link: "unknown"`. The field gets no value `virtual`, because the
  detection result already has `virtual: true` [W5], and the UI reads that flag. This is the smallest
  change [A20].
- The name is `usb_link`, not the sfn26 `usb_version` [G8]: the value is the speed of the link now,
  not the USB version of the device. The values are the sfn26 values, with `unknown` in place of `None`, so
  that the UI shows the value as it comes.
- The lookup runs in the detection, one time for each camera. The value is the speed at the time of
  the detection. A camera that moves to another port is a new device at the next detection [cap 7.2].

### 3.3 What sfn26 does, and its limits

[sfn26 `skellycam/core/device_detection/usb_connection.py`], called by `detect_available_cameras` for
each camera:

- Windows: it parses the device path (`\\?\usb#vid_xxxx&pid_xxxx...#<instance>#{guid}`) to the device
  instance and the USB IDs. It finds the device node (`CM_Locate_DevNodeW`) and walks up at most four
  parents (`CM_Get_Parent`). At each parent, it tries to open the hub interface
  (`GUID_DEVINTERFACE_USB_HUB`) with `CreateFileW`. At the hub, it reads the port number of the child
  (`CM_DRP_ADDRESS`) and sends `IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX` for the port. It checks
  that the USB IDs at the port are those of the camera. Then it sends
  `IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX_V2`: the flag "operating at SuperSpeed or higher"
  gives `USB 3`; else the legacy speed byte gives `USB 1` (0, 1), `USB 2` (2) or `USB 3` (3).
  - Limits: a path that is not `usb#...` gives `None` (built-in, virtual). The port number comes from
    `CM_DRP_ADDRESS`; the USB ID check catches a wrong address but then gives `None`. No admin rights
    are needed. The research script [M `research/usb_cameras/bandwidth/win_usb_topology.py`] finds
    the same speed in another way: it enumerates each hub and maps the driver key of each port to
    the device instance. It also notes that the legacy speed byte cannot express SuperSpeed, so the V2
    flags decide. These connection-information calls go to the hub driver only. The research script
    also reads descriptors (traffic to the camera); the label must not [A21].
  - The Media Foundation link of this branch has the same form as the DirectShow path, so the parse
    applies [NV for the four test cameras].
- Linux: from `/sys/class/video4linux/videoN/device`, it resolves the link and walks up the parents
  to the first folder with a file `speed` (Mbit/s). 5000 or more gives `USB 3`, 480 or more `USB 2`,
  else `USB 1`. Limits: a non-USB camera has no `speed`, so `None`. Not run on hardware by this team
  [NV].
- macOS: the AVFoundation unique ID of a USB camera starts with `0x` and the 8 hex digits of its USB
  location ID. It runs `ioreg -a -r -c IOUSBHostDevice -d 1` (time limit 5 s) and finds the device
  with that `locationID`. `USBSpeed` 4 or more gives `USB 3`, 3 gives `USB 2`, 1 or 2 gives `USB 1`.
  Limits: sfn26 states "Not yet verified on Mac hardware"; a built-in or Continuity camera gives
  `None`. On this branch, `cv2_enumerate_cameras` gives the unique ID as `path` on macOS
  (`macos_backend.py`), so the parse applies [NV].
- On each system, an exception gives `None`, and the detection goes on.

### 3.4 The rule of this spec

- The sfn26 module is ported as `skellycam/core/device_detection/usb_connection.py`, with the
  values of 3.2: its function `usb_link(path)` gives the label of one camera
  ([ADR-EQY4](../decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md); this
  replaces the module name of [A22]).
- Windows: the lookup runs in the detection child of [cap 7.1], as a bounded call with a limit of
  1 s for each camera. Today `_add_usb_links` of `detect_cameras_devices.py` calls it after the
  detection child returns, with no limit; the code changes to this rule. A call past the limit gives `unknown`, and the child ends hard at its end as
  [cap 7.1] says for a hang [A23]. The hub calls are a seam (one function for each IOCTL), so that a
  test can give the bytes.
- Linux and macOS: the functions of sfn26, called in `detect_available_cameras` (as today).
- The UI label is built in step 5 [L1] (3.5 and 3.6 give the label).
- A virtual camera gets `unknown` with no lookup. Today the lookup runs for virtual cameras too
  (`_add_usb_links` of `detect_cameras_devices.py`); the code changes to this rule.

### 3.5 What the label shows

- The camera list shows a camera only after a detection returns. The label is part of that row. Thus
  before the first detection ends there is no row and no label.
- While a new detection runs, each row keeps its old label. The new result replaces it.
- The chip is on the first line of the row, right after the name, so that it reads as a fact of the camera and not as
  a setting. The user asked on 2026-12-16: "I liked the previous 'virtual' tag FreeMoCap used to identify virtual
  cameras. Can we use that style tag for all connection types, which then keeps it next to the camera name? It's then
  clear it's informational only, not a setting, like the values under the camera name." Each of the five chips below
  has the style of that tag: the class `info-chip` of `@skellycam/style` (a 1 px border in `--color-border-secondary`,
  corner 4 px, padding 0 4 px), with `text sm text-gray`. The line under the name holds only the settings of 1.8
  (resolution, rotation, format, exposure), as plain values in a shaded strip. The message of the row is on its own
  line below them [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md). The chip gives way to the name: when the first
  line has no room for the whole name and the chip, the chip goes to the hidden second line of the label, and the name
  keeps the rules of 1.8 (T-REQ-129) [U Q1706] [ADR-4XKF](../decisions/entries/4XKF-decisions-of-the-user-on-the-live-test-findings-q1705-to-q1707.md).
- `USB 3`, `USB 2`, `USB 1`: the value, as a chip after the name, with the tooltip "Connected at USB 3
  speed (5 Gbit/s or more)", "Connected at USB 2 speed (480 Mbit/s)" or "Connected at USB 1 speed
  (12 Mbit/s or less)".
- `unknown` on a camera that is not virtual: the chip `USB ?`, with the tooltip "SkellyCam could not
  read the USB link of this camera" [Q12].
- A virtual camera (`virtual: true`): the chip `virtual`, with the tooltip "A virtual camera: it has
  no USB link" [Q12]. Its row is greyed [G9], and its tick box is disabled, because a request that
  names it gets HTTP 422 [W5] [B11].
- Which camera is virtual: the detection decides it, by the name or by the device link [G9]. The rule
  is in [`windows-capture.md`](windows-capture.md) 7.1 (the change of 3.7). This spec has no second
  definition [B11]. Thus an NDI camera, whose link is under `\\?\root#`, shows greyed as `virtual`.
- A pure function `linkChip(deviceInfo)` gives the chip text and the tooltip.

### 3.6 API and UI changes

- `CameraDeviceInfo.usb_link` (3.2). `POST /camera/detect` returns it. No other endpoint changes.
- `cameras-types.ts`: `DetectCamerasResponse.cameras[]` gets `usb_link` and `virtual`;
  `Camera.deviceInfo` gets `usbLink` (it has `virtual` already).
- `CameraTreeItem.tsx`: the chip of 3.5 after the name, in the label of the "Camera info row" (3.5) [U Q1706].
- The camera name is the most prominent text of the row: `text md text-white` (12 px, the primary text
  colour, weight 500, not bold). The number `Cam <n>` and the chips are quieter: `text sm text-gray`
  (11 px, `--color-text-muted`). The chips are the link chip of 3.5 and the size, rotation, format and
  exposure values of 1.8. A message of 1.8 that tells of a problem has the warning colour. Each quieter text keeps a
  contrast of at least 4.5:1 against the row, against the settings strip and against the hover background of a
  button [ADR-66VD](../decisions/entries/66VD-decisions-of-the-user-on-the-first-ui-review-findings.md)
  [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md). The one
  exception is the row of a virtual camera: it is drawn at opacity 0.5 on purpose (3.5, [G9]), so its
  quieter texts have about 2.5:1 ([ADR-A716](../decisions/entries/A716-choices-of-the-first-ui-review-lane.md) item 8).

### 3.7 Changes to windows-capture.md

Applied on 2026-11-20 in [`windows-capture.md`](windows-capture.md) sections 1.3, 7.1, 16.2 (T-CAP-105)
and 16.5. Where this text and that spec differ, that spec holds the facts of the code: the USB link and
the event-log check are ported from sfn26, so section 1.3 keeps the event-log check as ported, and
section 7.1 names `usb_connection.py`. The text below is the record of the change.

Change to section 1.3: delete the item "The USB link display" from the D45 item. The item becomes
"The Windows event-log check [D45]. The USB link label is in `camera-requests.md` part 3
(2026-11-20)."

Change to section 7.1: add "`usb_link` is the speed of the USB link now (`camera-requests.md` 3.2).
The lookup runs in the detection child, bounded at 1 s for each camera."

Change to section 7.1, the item of W5 [G9]: "Detection marks a camera virtual (`virtual: true`) when
its friendly name contains "virtual", on each OS, or, on Windows, when its link starts with
`\\?\root#` (a root-enumerated device with no hardware bus, for example an NDI camera) or
`\\?\swd#vcamdevapi#` (the virtual camera API of Windows 11). Each other link stays real. A request
that names a virtual camera gets HTTP 422 [W5]." This is the rule that item 6 of
[ADR-FTC3](../decisions/entries/FTC3-fixes-of-the-second-capture-ci-run-and-the-first-hardware-run.md)
proposes, and that `media_foundation/detect.py` has. Change to section 16.2, T-CAP-105: add a fake
whose link starts with `\\?\root#` and whose name does not contain "virtual"; it is virtual too.

Change to section 16.5, row D45: "T-REQ-50 to T-REQ-59 (the USB link label of `camera-requests.md`)".

### 3.8 Future work (not now)

A click on the label opens a diagram of the cameras on their USB controllers and hubs [L5]. The
research script finds the controller of each hub from the parent chain (the first `PCI\` parent).
No spec and no test now.

### 3.9 Tests

| ID | Kind | Set-up | Pass criterion |
|---|---|---|---|
| T-REQ-50 | fake | Extends `skellycam/tests/capture/test_usb_connection.py`. Linux function with a `sysfs` tree in a temporary folder: `speed` 1.5, 12, 480, 5000, 10000, 20000; a camera with no `speed`; `/dev/video9` with no folder. Runs on each OS. | `USB 1`, `USB 1`, `USB 2`, `USB 3`, `USB 3`, `USB 3`, `unknown`, `unknown`. |
| T-REQ-51 | fake | Extends `skellycam/tests/capture/test_usb_connection.py`. macOS function with a stand-in `ioreg` plist: location IDs with `USBSpeed` 4 and 3; the unique ID `FaceTime HD Camera`; an `ioreg` call that times out. Runs on each OS. | `USB 3`, `USB 2`, `unknown`, `unknown`. |
| T-REQ-52 | fake | Extends `skellycam/tests/capture/test_usb_connection.py` (the parse is the regex `WINDOWS_DEVICE_PATH` of `usb_connection.py`). Windows parse: a Media Foundation link with `#{e5323777-f976-4f5b-9b55-b94699c46e44}\global`; a `root#image#` link. Runs on each OS (pure). | The instance, `vid` and `pid` of the link; the second gives `unknown`. |
| T-REQ-53 | fake | Windows decode with the IOCTL seam: V2 flag 1 set; flag clear and speed byte 2; speed byte 0; USB IDs at the port that differ from the camera. Runs on each OS (pure). | `USB 3`, `USB 2`, `USB 1`, `unknown`. Only the two connection-information codes are sent; no descriptor request. |
| T-REQ-54 | fake | Extends `skellycam/tests/capture/test_usb_connection.py`. Detection with a lookup that raises, with a virtual camera by its name, and with a camera whose link starts with `\\?\root#` and whose name does not contain "virtual". | The detection returns each camera; the field is `unknown` for each; the two virtual cameras have `virtual: true` and get no lookup call [G9]. |
| T-REQ-55 | fake | Windows only [U18]: the detection child with a lookup that hangs. | That camera has `unknown`; the detection returns within 9 s: `STEP_LIMIT_S` (7 s, `media_foundation/detect.py`) plus 2 s. |
| T-REQ-59 | ui-unit | `linkChip` with `USB 3`, `USB 2`, `USB 1`, `unknown`, and `unknown` with `virtual: true`. | The chips `USB 3`, `USB 2`, `USB 1`, `USB ?`, `virtual`, with the tooltips of 3.5. |
| T-REQ-214 | ui-browser | Added on 2026-12-16 (lane `camera-live-findings`), 3.5 [U Q1706] [ADR-4XKF](../decisions/entries/4XKF-decisions-of-the-user-on-the-live-test-findings-q1705-to-q1707.md). The page `fake-host` of [`shared-packages.md`](shared-packages.md) 9, two cameras with `usb_link` `USB 3`, after a detection. | The chip `USB 3` of the first row has the tooltip of 3.5 and the class `info-chip`; it is on the line of the name (centres within 3 px), right of the name and left of the settings button, and its whole box, the bottom border too, is inside the one-line box of the name (`.camera-row-name-group`); it has a 1 px solid border, a corner of 4 px and no wrap; the settings chips (`camera-config-chip`) are there, and none of them is the link chip. With the list 200 px wide, the name is not cut and the chip is hidden (not the top element at its centre). |
| T-REQ-215 | ui-browser | Added on 2026-12-16 (lane `camera-live-findings`), 1.8 [U Q1709] [[ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md)]. The page `camera-list`, three cameras named "Logitech Webcam C930e", "c922 Pro Stream Webcam" and "Razer Kiyo Pro", at 1280 x 900, the sidebar at the default size of `SidebarPanel` (no resize). | Each name is whole (not cut), and the link chip of each row is inside the one-line box of the name. |
| T-REQ-216 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the reopen after an unplug, item 7 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). `skellycam/tests/capture/test_camera_requests.py`: two fakes in a group, one `dead`; an apply with each config and `retry_camera_ids` of the `dead` camera; at once the same apply again (a second client). | Both answers 200. The first opens the camera again; the second answers with no failure, and the opens and closes of the two fakes do not change; the camera then is `ready`. |
| T-REQ-217 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the reopen after an unplug, item 8 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). Two fakes in a group, one `dead`; a detection that no longer lists the `dead` camera; an apply with a new exposure of the other camera and the config of the `dead` camera, with no `retry_camera_ids`. | 200. `camera_failures` holds only the `dead` camera and the only warning is `camera_not_retried` for it. It stays `dead`; no open and no close of it, and no close of the other camera, which takes the new exposure. |
| T-REQ-218 | ui-unit | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the reopen after an unplug, item 1 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). `keptAfterDetect` and `pendingAfterDetect` with a group of a ticked `dead` camera, a ticked `ready` camera, an unticked camera of the group and a ticked camera that is not in the group, none of them in the detection. | The two ticked cameras of the group are kept, and `pendingAfterDetect` with the kept rows gives no close for them; the other two are not kept, and the unticked camera of the group goes as a close. |
| T-REQ-219 | ui-unit | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the reopen after an unplug, items 2 and 3 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). `reopenAfterDetect` and `reopenStep`: a ticked `dead` camera of the group that a detection does not list, then a detection that lists it; steps at 999 ms and 1000 ms, and one more step. Then the same with another `vendor_id` or `product_id` in the second detection, and with no `vendor_id` and `product_id` in either. | The step at 999 ms sends nothing and asks for a wake-up in 1 ms; the step at 1000 ms sends the camera; the next step sends nothing. With another `vendor_id` or `product_id`, nothing goes; with neither field, the camera goes. |
| T-REQ-220 | ui-unit | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the reopen after an unplug, items 4 to 7 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). `reopenStep` with a due reopen: blocked (a recording) at 1000 ms, then not blocked; an untick before 1000 ms; the camera streams before 1000 ms; the camera is not listed by a detection before 1000 ms. After an automatic reopen: the camera streams and is lost at 30 s, then listed again; lost at 60 s; a reopen that never streams; a Retry of the user (`reopenAfterUserRetry`) after a loss at 30 s; an untick and a tick. | Blocked: nothing goes, and the camera goes one time at the first step that is not blocked. The untick, the stream and the missing detection end the reopen: nothing goes. A loss at 30 s and a reopen that never streams give no second reopen; a loss at 60 s gives one; after a Retry of the user, and after an untick and a tick, a later return gives one. |
| T-REQ-221 | ui-browser | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the reopen after an unplug, item 4 [U Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). The page `camera-list` as T-REQ-145 (A); the live state shows a recording before the second rescan ends; the recording ends 2 s later. | No request during the recording; exactly one "Update Cameras" of camera 2 after it ends. |
| T-REQ-222 | ui-browser | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the reopen after an unplug, items 1, 2 and 9 [U Q1705, Q1708] [ADR-J3FH](../decisions/entries/J3FH-decisions-of-the-user-on-the-reopen-after-an-unplug-the-sidebar-and-the-control-read-q1708-to-q1710.md). The page `fake-host` of [`shared-packages.md`](shared-packages.md) 9, three cameras in a group; camera 1 is unplugged: the live state shows it `dead` with the reason "device removed" and a new `device_changes`; it is plugged in again with a new `device_changes`; the live states then show it `starting` and `ready`. | After the unplug: the tile of camera 1 stays, with the reason and Retry and Close, its row stays ticked, and no apply goes. After the plug-in: one apply only, "Update Cameras" of camera 1 alone with `retry_camera_ids` `[cam1]`; the tile shows the start box, then the stream. Over the whole run the camera set of the host changes one time: the apply calls hold no close and no other open. |
| T-REQ-223 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 8.1 [ADR-9SG6](../decisions/entries/9SG6-choices-of-the-fixes-of-the-replug-retest.md): two fakes, A with the number 0 and B with 1; B is removed after frame 120 and goes `dead`. An apply that gives A the number 1; then a retry of B with 1; then a retry of B with 0. | 200, and A holds 1; then 422 that names the number 1; then no 422. |
| T-REQ-224 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 8.1 [ADR-9SG6](../decisions/entries/9SG6-choices-of-the-fixes-of-the-replug-retest.md): as T-REQ-223, but the user closes B (`use_this_camera` false) while it is `dead`; then an apply that gives A the number 1; then a tick of B with 1 and no retry. | Each apply gets 200; B comes back `dead` (8.3). |
| T-REQ-225 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md): two fakes streaming; B goes `dead` (its device stops) and the user closes it; a detection that does not list B, then one that lists it; a tick of B (no retry). | No `camera_not_retried`; one more open of B; B goes `ready`. |
| T-REQ-226 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md): the other order: while B streams, the device notice of its removal; then B goes `dead`, the user closes it, a detection lists it; a tick of B. | B opens and goes `ready`. |
| T-REQ-227 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md): B `dead` and closed; no detection and no notice sees it leave; a detection that lists it; a tick of B. | B stays `dead`, with `camera_not_retried` and no open (the wedge rule, [U Q1078]). |
| T-REQ-228 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md): as T-REQ-225, then B streams and goes `dead` again with no new replug; an untick and a tick. | B stays `dead` with `camera_not_retried`: the replug served one open. |
| T-REQ-229 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md): B `dead` and still ticked (in the group); an unplug and a replug seen by two detections; an apply for A that carries the config of B with no retry. | B stays `dead` with `camera_not_retried` and no open: only a tick (a select of a camera that is not in the group) opens this way. |
| T-REQ-230 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md): B closed while it is healthy; an unplug and a replug seen by two detections; a tick opens B (a plain open); B streams and goes `dead`; an untick and a tick. | B stays `dead`: each open attempt ends the marks. |
| T-REQ-231 | fake | Added on 2026-12-16 (lane `camera-live-findings`), 1.8, the tick after a replug [U Q1711] [ADR-7JZK](../decisions/entries/7JZK-decision-of-the-user-on-the-tick-after-a-replug-q1711.md): B `dead` and closed; a detection whose device list raises (500); then a detection that lists each camera; a tick of B. | B stays `dead`: a detection that did not complete marks no camera gone. |
| T-REQ-232 | ui-browser | Added on 2026-12-16 (lane `camera-live-findings`), 8.1 and 1.8 [ADR-9SG6](../decisions/entries/9SG6-choices-of-the-fixes-of-the-replug-retest.md): the page `camera-list`, whose server refuses two equal numbers among the cameras that can stream; cameras 0 to 2 in a group, camera 1 `dead`. A rescan without camera 1 that gives camera 2 the number 1; then a rescan with camera 1 back (A) at number 1 and camera 2 at 2, (B) at number 2 and camera 2 at 1. | The renumber of camera 2 to 1 is accepted. (A) The renumber of camera 2 back to 2 goes and is answered before the reopen of camera 1 at 1; (B) no renumber, the reopen of camera 1 at 2. No 422, no error line. |
| T-REQ-233 | ui-unit | Added on 2026-12-17, 1.5a and 1.8 [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md): `exposureRowText` of a camera in `AUTO` with no found value: slow with a failed search; slow with no failed search; slow with a failed search and more frames than the mode rate; `adjusting` with an `add_light` warning; slow with `add_light` and a failed search. | The keys are `noWorkingExposure`, `cameraIsSlow`, `cameraDeliversMoreFrames` and `settingExposure`. Each result has one key or less. |
| T-REQ-234 | ui-browser | Added on 2026-12-17, 1.8 [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md): the page `camera-list` at 1280 x 800, two cameras. A message of a camera and a message of the list come and go. | No row and no checkbox moves. A thin line is between two rows. The settings are plain values in a shaded strip. The link chip keeps its box. |
| T-REQ-235 | ui-browser | Added on 2026-12-17, 1.8 and 2.8 [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md) item 8: the page `camera-list`, three cameras in a group, the applies held. A rate reason, then a no-spare-place warning at the same time. | The list message line shows one text: the warning wins over the rate reason. The rate reason is the tooltip and keeps its id. No row moves when the second text comes. |
| T-REQ-102 | ui-browser | The harness page `camera-list` of T-REQ-101, at 1280 x 800, with an `add_light` warning on one camera. | In each row, the font size of the name is larger, and the name is brighter (relative luminance), than the number and each chip; the number and each chip have a contrast of at least 4.5:1 against the row background, against the settings strip and against the hover background of the settings button; a hover of the name gives the row no background, and a hover of the settings button gives that button its own background; the message "Add light" is plain text with no border, in the warning colour (3.6) [ADR-8Y9N](../decisions/entries/8Y9N-one-message-per-camera-row.md). |
| T-REQ-56 | hardware | Windows. The Kiyo Pro in a USB 3 port, then the same Kiyo Pro in a USB 2 port (or behind a USB 2 hub); the C922 and the C930e. Compare with the output of the research script. | `USB 3`, then `USB 2`; `USB 2` for the C922 and the C930e; each value agrees with the speed of the research script. |
| T-REQ-57 | hardware | Linux and macOS (phase 0, the user): the same cameras and ports as T-REQ-56. Compare with `lsusb -t` (Linux) or `system_profiler SPUSBDataType` (macOS). | Each value agrees with the speed that the system tool gives. |
| T-REQ-58 | ui-manual | The app after a detection, and during a second detection, with a virtual camera present and an NDI camera (Windows). | The chips and tooltips of 3.5; the chip `virtual` on the virtual camera and on the NDI camera; their rows are greyed and their tick boxes are disabled [G9, B11]; old chips stay during the second detection. |

## 4. Choices of the agent

Each choice is [An]. [ADR-Y6F6](../decisions/entries/Y6F6-camera-request-choices.md) holds the same
list. The choices of the first draft that the user decided are in section 5. The decisions [Gn] of
section 5a decided or replaced some choices. Each such choice has its mark below. The user accepted the
other choices as a group on 2026-12-08 (Q1320, [ADR-JHK0](../decisions/entries/JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

1. The early decision of 10.2 for each value, with 30 frames (1.3).
2. The time limit of a search is 20 s (1.3).
3. The config keeps `exposure_mode: "AUTO"` with the held value in `exposure`, and the new field
   `exposure_found_at_fps` (1.3, 1.3a). **Decided by [G5].**
4. The control thread does the sets and the loop measures; the read each second waits (1.3).
5. Each camera searches on its own, not one value on all cameras at a time; in the gate, the 10th and
   40th frames are the first taken frames at or after those counts (1.3).
6. The UI copies the held value from each response into its stored settings (1.3a).
7. A camera in `AUTO` with no held value starts at its `exposure` value (-7 for a new camera); its
   row offers the search (1.3a). **The part "it does not search by itself" is replaced by [G1]: it
   searches at the open. The start value -7 stays (Q1320).**
8. A reopen of a running camera keeps the held value of its current config, not the value of the
   request (1.3a).
9. A held value found at another rate: the row says "Found at N fps: search again"; the
   `rate_fallback` text tells how to reach 60 fps (1.3a, 2.4). **Replaced by [G1] and [B9].**
10. `RECOMMEND` in a request is read as `AUTO` (1.5). **Decided by [G6].**
11. The endpoint `POST /camera/group/exposure/auto` with the optional body `camera_ids`, its
    response, its codes, the status field `exposure_search`, and the warning kinds `add_light` and
    `exposure_search_failed` with their texts (1.5). **The names are decided by [G5]. The body, the
    response, the codes and the texts stay (Q1320).** A camera in `checking` is allowed: its check stops,
    and the search starts (1.5).
12. The one set of texts of a slow camera: the `MANUAL` reason adds "or lower the exposure", and the
    `AUTO` row text "Too slow at this exposure: add light, then search again" (1.5a). **Replaced by
    [G3] and [B8].**
13. Server texts keep camera IDs; the UI replaces each listed ID with the label form (1.8).
14. No rate above 60 fps is offered (2.1).
15. The UI never sends -1 or 0; the API keeps them; `CameraConfigFramerate.tsx` goes; the UI default
    is 30 (2.2, 2.8).
16. The real 60 fps check is the start-up rate check at 60 fps; no other probe (2.4). **Now for a
    camera in `MANUAL` only; a camera in `AUTO`: [G1], [B1].**
17. The fall back runs only for the stages `set mode` and `rate check`, with the warning
    `rate_fallback` (2.4). **[B7] adds the cases of a camera in `AUTO`.**
18. Only the UI keeps the last fall back text, for the app run (2.4).
19. The field `usb_link` with the values `USB 1`, `USB 2`, `USB 3`, `unknown` (3.2). **Decided by
    [G8].**
20. A virtual camera keeps `usb_link: "unknown"`; the UI shows `virtual` from the flag `virtual`
    (3.2, 3.5).
21. The label sends no request to the camera: only the connection-information calls at the hub
    (3.3).
22. Port the sfn26 module as `skellycam/core/device_detection/usb_link.py` (3.4). **The code ports it
    as `usb_connection.py` (ADR-EQY4); 3.4 uses that name.**
23. On Windows, a bounded lookup of 1 s for each camera in the detection child (3.4).

Choices after the decisions [Gn]. Each choice is [Bn].
[ADR-4Z7T](../decisions/entries/4Z7T-choices-after-the-search-at-each-open.md) holds the same list.
The answers [Hn] of section 5b decided some of them. Each such choice has its mark below.

1. A camera in `AUTO` has no start-up rate check: `starting` to the end of the warm-up, `waiting`,
   `adjusting` when no selected camera is `starting`, then the check of 10.2 (1.3b).
2. The held value is not a start point of the search. It is the value at the open and the value
   after a failed search (1.3a).
3. For a camera in `AUTO`, the ready limit of 15 s ends at the end of the warm-up; the search keeps
   its limit of 20 s (1.3b).
4. An apply request that opens a camera in `AUTO` returns when each search has ended (1.3b).
   **Rejected by [H1]: the apply answers when the cameras are open and streaming.**
5. Only a camera that opens searches; "Update Cameras" does not touch the other cameras (1.3b).
   **Accepted by [H2].**
6. A failed search at an open sets the held value again and goes on to the check; a search never
   makes a camera `failed` (1.3b). **Accepted by [H3].**
7. At 60 fps, the fall back also runs when a camera in `AUTO` finds no value that keeps 60 fps, or
   fails the check after its search; the text then uses its trial with the highest rate (2.4).
   **The first case is accepted by [H4]. The second case is decided by [F2] and [Q10] (2.4). The user
   accepted the text as a group (Q1320).**
8. The server reason keeps the declared and measured rates before the text of [G3]; " Or choose
   30 fps." goes; the warnings keep their own texts (1.5, 1.5a). **Accepted by [H5], except the
   removal of " Or choose 30 fps.", which the user accepted as a group (Q1320).**
9. The row text "Found at N fps", and the `rate_fallback` sentence for a value found at another
   rate, go; "Auto: no value found yet" (1.3a, 1.8, 2.4).
10. The UI fills `camera_index` and `camera_name` from the current detection; the recorder uses the
    `camera_index` of the request for the order of `group_position`; no new field in the take files
    (section 8). **Accepted by [H6].**
11. The rule of [G9] stays in the capture spec (a change to its 7.1); the UI greys the row of a
    virtual camera and disables its tick box (3.5, 3.7).
12. Each T-CAP, T-UNX and T-REQ test that does not name an exposure mode uses `MANUAL -7` (1.10,
    1.11, 2.10).
13. The default of `CameraConfig()` in the API is also `AUTO` (1.5). **Accepted by [H7].**
14. The UI takes the result of a search at an open from the live state (`copyHeldValues`); the tile
    and the record button show "Setting exposure…" while a camera is `adjusting` (1.3b, 1.8). Since
    2026-12-08 the tile shows "Auto setting exposure..." (1.8).
15. A client with no websocket reads the same state from the new route `GET /camera/group/state`
    (1.3b, 1.5).
16. Withdrawn: the pause rules during a search. [K1] makes them moot.
17. A fall back that a camera in `AUTO` starts after the apply has answered runs with no new request;
    its `rate_fallback` items go into the status `warnings` until the next apply request, and the
    configs at 30 fps into the live state (2.4).
18. `CameraGroupManager.search_exposure(camera_ids=None)` starts a search in the process of the
    manager (certify); the endpoint calls it (1.5).
19. The field `paused` of the state means the internal pause of a record start only; the display
    freeze of the UI is the pure function `displayedFrame` (1.5, 1.8). **Withdrawn:
    [ADR-V8RS](../decisions/entries/V8RS-pause-freezes-the-ui-display-only.md) removed the field, and the freeze stays `setStreamPaused` (1.8) [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).**
20. `exposure_search.count`: the number of searches since the camera process started (1.5).
    **Changed by [ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md): since the group started, kept by the main process for each camera ID.**
21. A camera with no working exposure control: the text of `no_manual_exposure`, the row text "No
    manual exposure on this camera", and the start-up rate check as for `MANUAL` (1.5, 1.8, 1.9).

## 5. Decisions of the user of 2026-11-20

The user answered the 14 questions of the first draft on 2026-11-20
([ADR-C4FZ](../decisions/entries/C4FZ-camera-requests.md)). The body of this spec applies each one,
except Q3 and Q8, which the decisions of section 5a replace.

1. **Q1.** SkellyCam never turns on the auto exposure of the camera, also not at the start-up (1.1,
   1.6).
2. **Q2.** A link "Search again" in the camera settings runs the search for that one camera, beside
   the button for all cameras (1.2, 1.8).
3. **Q3.** The search runs only when the user asks: the button for all cameras, "Search again" for
   one camera, or a switch of a camera to Auto. A connect, a reopen for a size or rate change, and
   "apply again" use the held value and do not search. The user accepted the recommendation of the
   supervisor, not of the first draft (1.2, 1.3a, 2.3, 2.4). **Replaced by [G1]: Auto searches at
   each open, at a change of the rate and when the user asks.**
4. **Q4.** The search waits 10 frames after each set, takes the brightness from the 10th frame, and
   measures the rate over the next 30 frames. These are starting values; a camera run confirms them
   (1.3, T-REQ-23).
5. **Q5.** The one-step-darker offset is skipped when the darker value did not keep the rate (1.3).
6. **Q6.** "Add light" shows when the brightest value that kept the rate gives a mean below 64 of
   255. The search still holds its result. A camera run in a dim room sets the limit (1.3,
   T-REQ-25).
7. **Q7.** The new state `adjusting` (1.4).
8. **Q8.** The texts of a slow camera of the first draft (1.5a). **Replaced by [G3]: "Camera is
   slow. Try adding more light".**
9. **Q9.** After a fall back to 30 fps, the 60 fps choice stays available, and a new pick runs the
   check again (2.4).
10. **Q10.** The main process returns the whole group to 30 fps, one time, and says which camera
    could not hold 60 fps (2.4).
11. **Q11.** On Linux and macOS, the forced camera auto exposure of today stays until phase 7, and
    the mode choice and the button are not offered there. The user was told that this is an
    exception to his rule until phase 7 (1.1, 1.7). **Changed by item 9 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md): "for now", not
    "until phase 7"; the UI text is "Exposure is set by the camera on this system".**
12. **Q12.** A link speed that cannot be read shows `USB ?`. A virtual camera shows `virtual` (3.5).
13. **Q13.** The UI writes the one rate into each camera config; no new group field (2.2).
14. **Q14.** A group with 59.94 fps against 60 fps is not offered 60 fps (2.5).

## 5a. Decisions of the user of 2026-11-20, second set

The user decided G1 to G9 on 2026-11-20
([ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md), which
supersedes ADR-C4FZ). The body of this spec applies each one.

1. **G1.** A camera in Auto runs the search (a) at each open, (b) when the user changes the frame
   rate, before the rate check judges the camera, and (c) when the user asks. A camera in Manual
   never searches. A new camera starts in Auto. This reverses Q3 and the "one time, when the user
   asks" of E3, and it replaces E5 (1.1, 1.2, 1.3a, 1.3b, 2.3, 2.4).
2. **G2.** During the search (about 10 s for each camera at 30 fps; all cameras search at the same
   time), the preview shows, the state is `adjusting`, and a recording cannot start until each
   camera is done (1.3b, 1.4, 1.8).
3. **G3.** The text of a slow camera is exactly "Camera is slow. Try adding more light", in every
   case (1.5a).
4. **G4.** No change: the exposure does not change during a take; Auto is the one-shot search of
   SkellyCam on the open stream; the auto exposure of the camera is never a mode (1.1).
5. **G5.** The names `exposure_found_at_fps`, `POST /camera/group/exposure/auto`,
   `exposure_search`, `add_light` and `exposure_search_failed` (1.5). Items 3 and 11 of section 4,
   for the names only.
6. **G6.** An old `RECOMMEND` is read as Auto, and so it searches at the open (1.5). Item 10 of
   section 4.
7. **G7.** A take uses the camera number of the camera list. The UI sends the number and the name
   of the current detection with each apply request, and the recorder writes the number of the
   request (section 8).
8. **G8.** One field `usb_link` with `USB 1`, `USB 2`, `USB 3`, `unknown` (3.2). Item 19 of
   section 4.
9. **G9.** A camera is virtual also by its device link (on Windows, `\\?\root#` or
   `\\?\swd#vcamdevapi#`), so that NDI cameras show greyed as "virtual". The rule belongs to the
   detection of `windows-capture.md` 7.1 (3.5, 3.7).

## 5b. Answers of the user on the choices [Bn], 2026-11-20

The user answered on 2026-11-20
([ADR-379P](../decisions/entries/379P-answers-on-the-choices-after-the-search-at-each-open.md)). The
body of this spec applies each one.

1. **H1.** B4 is rejected. An apply or open request does not wait for the searches. It answers when
   the cameras are open and streaming (about 4 s), with the cameras in `adjusting`. The found values
   and the warnings arrive through the live status. A recording cannot start until each camera has
   left `adjusting` (1.3b, 1.5, 2.4).
2. **H2.** B5 is accepted: "Update Cameras" searches only the new or the reopened camera (1.3b).
3. **H3.** B6 is accepted: a failed search at an open leaves the camera running at its previous
   value, judged `ready` or `too_slow`, never `failed` (1.3b).
4. **H4.** B7 is accepted for this case: at 60 fps, a camera in `AUTO` that finds no value that
   holds 60 fps starts the one fall back of the group to 30 fps (2.4).
5. **H5.** The camera row shows exactly "Camera is slow. Try adding more light". The measured
   numbers stay in the detail of the API and in the log. The warnings keep their own texts (1.5,
   1.5a, 1.8).
6. **H6.** B10 is accepted: the camera number decides only the order in the take (section 8).
7. **H7.** B13 is accepted: the default exposure mode of `CameraConfig()` is Auto (1.5).
8. **H8.** The public pause route and the pause button of the UI stay (1.3b, 1.8). **Replaced by
   [K1]: the pause is a display freeze in the UI only, and the public route goes.**

The user also confirmed that [G9] decides item 6 of
[ADR-FTC3](../decisions/entries/FTC3-fixes-of-the-second-capture-ci-run-and-the-first-hardware-run.md)
(3.7).

## 5c. Decisions of the user of 2026-11-20, third set

The user decided K1 to K4 on 2026-11-20
([ADR-6QFG](../decisions/entries/6QFG-pause-in-the-ui-search-on-native-sources-and-restore-at-close.md),
which supersedes ADR-379P and keeps H1 to H7). The body of this spec applies each one.

1. **K1.** The pause is a display freeze in the UI only (the button, the menu item and Shift+Space).
   It works at all times, also during `adjusting` and during a recording, and it does not touch the
   cameras. The public pause route goes. The internal pause of the record start stays (1.3b, 1.5,
   1.8, 1.10).
2. **K2.** The search also runs on the native sources of Linux and macOS. The HTTP 422 and "no
   `adjusting`" apply only to a camera on the OpenCV source and to a camera of K3 (1.1, 1.5, 1.7).
3. **K3.** A camera with no working exposure control gets no Manual and no Auto: no search, no
   `adjusting`, the warning `no_manual_exposure`, and a request that names an exposure for it is not
   refused (1.5, 1.9, 1.10).
4. **K4.** The restore of the controls at the close is the one call that can turn the auto exposure
   of the camera on again (1.1, 1.6, T-REQ-15).

## 6. Other decisions of the same day that this spec must agree with

These decisions of the user of 2026-11-20 on the UI were relayed by the supervisor. [ADR-F2KY](../decisions/entries/F2KY-rulings-of-the-user-after-the-third-consistency-check.md) holds
them, or cites the entry that holds them. This spec agrees with them:

- A `too_slow` camera keeps its tile and counts as streaming (Q10 of [ADR-VYS7](../decisions/entries/VYS7-answers-of-the-user-to-the-step-4b-spec-and-go-ahead-for-its-tests.md)). Its row says
  "Too slow at this exposure: lower the exposure" (1.4, 1.5a). **The row text is replaced by [G3]:
  "Camera is slow. Try adding more light".**
- The "Update Cameras" button is disabled during a recording, with the text "Stop the recording
  first" (1.8, 2.7) [ADR-F2KY](../decisions/entries/F2KY-rulings-of-the-user-after-the-third-consistency-check.md). One "Update Cameras" button at the top adds, closes and retries
  cameras and does not reopen the others (1.8). **Replaced for the adds and the closes by Q1052 of
  [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md): a tick opens and an untick closes at once; the button only retries (1.8).**
- A virtual camera shows greyed with the label `virtual`, and it cannot be selected ([G9], [Q12],
  3.5).
- On a control route with no time unit, the exposure shows as "step k of 8", the chip `E:k/8`, and
  in Auto "Auto: step k of 8" (1.8).
- Camera failure reasons will get a fixed failure code beside the text. Not accepted yet (1.5).
  **Now decided: [ux 4.6.3] holds the codes (1.5).**
- The label form for a camera everywhere in the UI is `Camera <list number> · <name>` (0, 1.8;
  Q13 of [ADR-VYS7](../decisions/entries/VYS7-answers-of-the-user-to-the-step-4b-spec-and-go-ahead-for-its-tests.md)),
  except the camera list and the tiles: they use `Cam <list number> · <name>` [U Q1368] [[ADR-WAD0](../decisions/entries/WAD0-decision-of-the-user-on-the-short-camera-label-on-the-tiles-q1368.md)]. The tooltips and the aria-labels of the tiles and of the list keep the long form [agent Q1368].

## 7. What must be tried on real cameras before the code is trusted

1. The 10 frames to settle and the rate window of 30 frames, on each camera (T-REQ-23) [Q4].
2. The limit of 64 for "Add light", in a dim room (T-REQ-25) [Q6].
3. The C922 at 60 fps through the search: the notes measured -6 to -10 only; -12, -11 and -5 are not
   known (T-REQ-24).
4. The search at 60 fps after a pick of 60 fps, and the fall back of 2.4 with cameras in `AUTO`
   (T-REQ-40).
5. The C922 with the Kiyo Pro open at 60 fps: one test gave 46.5 fps over frames 6 to 90 and 58.7 fps
   over 10 s (not repeated). The start-up check can then fail a camera that reaches 60 fps later.
6. The Kiyo Pro under five searches at five connects (T-REQ-26, the wedge rule).
7. The USB link of each test camera through its Media Foundation link, and the Kiyo Pro in a USB 2
   port (T-REQ-56).
8. The Linux and macOS link lookups (phase 0, T-REQ-57).
9. The search on the native sources of Linux and macOS: the V4L2 exposure units [ux A-18] and the
   macOS exposure routes [ux 4.5], on real cameras [K2].
10. The time of a connect with three cameras in `AUTO`, with the search at the open (T-REQ-23,
    1.3b).

## 8. Part 4: the camera number of a take

### 8.1 The rule

- A take uses the camera number of the camera list [G7]. The camera list shows `Cam <n>`, where n
  is `index` of the detection result of the camera (`CameraTreeItem.tsx`).
- The UI sends the number and the name of the current detection with each apply request [G7]: it
  sets `camera_index` and `camera_name` of each config from the current detection result. A stored
  desired config can hold the values of an earlier detection. The request never sends them [H6].
- The server keeps the `camera_index` of the request. It does not replace it with a value of its
  own detection or of the source [H6]. `camera_index` stays unique among the cameras of a group that can stream
  after the request. A `failed` or `dead` camera that the request does not retry (`retry_camera_ids`) is not counted,
  and nor is a camera that a carry keeps failed (11.3 of `windows-capture.md`). On Windows an unplug moves the numbers
  of the cameras after it in the device list, so the rescan can give another camera the number of the `dead` camera
  that the reopen after an unplug keeps (1.8). A retry of the `dead` camera with a number that another camera holds
  still gets 422 (T-REQ-223, T-REQ-224) [ADR-9SG6](../decisions/entries/9SG6-choices-of-the-fixes-of-the-replug-retest.md).
- The recorder writes the number of the request [G7]: `group_position` follows the order of the
  `camera_index` of the request (item 19 of section 16 of [`recorder.md`](recorder.md), a choice of
  its agent). No new
  field goes into the take files [H6]. A new field needs a change of the file format.
- A pure function `withDetectionNumbers(configs, cameras)` in
  `skellycam-ui/src/store/slices/cameras/camera-number.ts` sets the two fields [H6].

### 8.2 Changes to recorder.md

Applied on 2026-11-20 in item 19 of section 16 of [`recorder.md`](recorder.md). The text below is the
record of the change.

Change to item 19 of section 16: "`group_position` is the order of the cameras in the take:
the order of the `camera_index` of the apply request, which is the camera number of the camera list
of the UI (`camera-requests.md` 8.1)."

### 8.3 Tests

| ID | Kind | Set-up | Pass criterion |
|---|---|---|---|
| T-REQ-60 | ui-unit | `withDetectionNumbers`: a stored config of camera a1b2 with `camera_index` 0 and the name "Old name"; a detection result that lists a1b2 with `index` 2 and the name "Logitech C922". | The request config has `camera_index` 2 and `camera_name` "Logitech C922"; each other field does not change [G7]. |
| T-REQ-61 | fake | Two fakes; the apply request gives camera A `camera_index` 2 and camera B `camera_index` 0; the source order is A, then B. Start a take. | The configs of the response keep 2 and 0; in the manifest, B has `group_position` 0 and A has 1 [G7, H6]. |

### 8.4 The UI when a take ends by itself with an error

The user decided: when a take ends by itself with an error, the record button returns to "Start",
and the error and the summary of the take show at once, with no click on "Stop" [ADR-H0BQ](../decisions/entries/H0BQ-user-rulings-of-the-spec-integration.md). The server side
is [`recorder.md`](recorder.md) 8.4: the live state gets `take_state` `"ended_with_error"` and
`ended_take_summary`. The behaviour is the ruling of the user; the two fields are the design of item 16 of
[ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md), which the user accepted (Q762).

- The recording slice reads `take_state` of each group from each live state. A change to
  `"ended_with_error"` sets `isRecording` false, clears `recordingName`, `startedAt` and `duration`,
  and sets `completionData` from `ended_take_summary.summary`, as a stop response does.
- The UI shows the error text of `ended_take_summary.take_error` with the camera label of 1.8, and the summary
  dialog of a stop.
- It shows them one time for each take: a pure function `endedTakeNotice(previous, state)` in
  `skellycam-ui/src/store/slices/recording/ended-take.ts` gives the notice only when the group is in
  `"ended_with_error"` with a take (its folder, else its name) that no notice showed yet. It gives `null`
  while the state stays there, and when a record start that fails gives the old take again. A record
  start that succeeds (`"recording"`) clears the shown take, so a later take in the same folder shows its
  notice [ADR-QJH6](../decisions/entries/QJH6-choices-of-the-fix-lane.md).
- The UI sends no stop request for such a take.

| ID | Kind | Set-up | Pass criterion |
|---|---|---|---|
| T-REQ-73 | ui-unit | `endedTakeNotice`: a state with `take_state` `"recording"`; then `"ended_with_error"` with `ended_take_summary`; the same state again; then `"none"`. | `null`; the notice with the error text, the camera label and the summary; `null`; `null` (8.4). |
| T-REQ-76 | ui-manual | The app with two cameras records; the writer of one is held past the stall limit (a test build), or the disk is removed. | Within about 1 s, the record button shows "Start", and the error and the summary show with no click on "Stop" (8.4). |
