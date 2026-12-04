# Phase 3 capture specification: Windows native capture (3a, 3b, 3c)

Status: accepted by the user on 2026-11-19, with the agent choices of section 18
([ADR-4CQC](../decisions/entries/4CQC-phase-3-windows-capture-spec-and-test-list.md)). The failing
tests of a step come before the product code of that step. The decisions D1 to D49 are accepted
by the user ([ADR-EN7A](../decisions/entries/EN7A-phase-3-windows-capture-decisions.md)). Section
20 gives each one in full. The user gave fifteen answers on 2026-11-19, to the questions of the three
drafts and to one agent choice
([ADR-QKX1](../decisions/entries/QKX1-answers-of-the-user-to-the-phase-3-spec-questions.md)). The user
gave eight more answers U16 to U23 on 2026-11-19, after the review of the failing tests of step 3a
([ADR-HB4Z](../decisions/entries/HB4Z-answers-u16-to-u23-of-the-user-to-the-review-of-the-3a-tests.md)). They correct this spec. Items 65 to 78 of section 18 came with that pass. The user gave eight
more decisions W1 to W8 on 2026-11-19 and 2026-11-20, after the review of the 3a code ([ADR-PDD3](../decisions/entries/PDD3-decisions-of-the-user-on-items-65-to-78-and-the-3a-review.md)).
W1 accepts items 65 to 78, with the changes of W2 and W3.

Note of 2026-11-20 (the connection of the take recorder of step 5a, [ADR-YNM2](../decisions/entries/YNM2-connection-of-the-take-recorder-to-the-shared-loop.md)): the edits of section 14 of
[`recorder.md`](recorder.md) are made, with the decisions R1 to R5, M1 to M5, C1, C5 and C6 of that spec. The changed sections
are 1.3, 1.4, 2.3, 5.1, 5.4, 5.5, 5.7, 6.6, 8.1, 8.2, 9.5, 11.3, 11.5, 11.6, 12, 13.2, 13.3, 16.2 and
17.2. The interim rules U4, U5 and U12 are removed; section 20 keeps their text. The tests T-CAP-09,
T-CAP-10, T-CAP-35 and T-CAP-85 are replaced by T-REC-41 to T-REC-44 of [`recorder.md`](recorder.md).

Note of 2026-11-20 (exposure on each source, one frame rate, the USB link, [ADR-22EJ](../decisions/entries/22EJ-decisions-of-the-user-for-linux-and-macos-native-capture.md),
[ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md), [ADR-6QFG](../decisions/entries/6QFG-pause-in-the-ui-search-on-native-sources-and-restore-at-close.md),
[ADR-FC1C](../decisions/entries/FC1C-choices-of-the-spec-integration.md)): the user ruled that the camera's own auto exposure is never a mode, on Windows too.
[`camera-requests.md`](camera-requests.md) owns the exposure search (its algorithm, its states, its names and its limits), the 60 fps
fall back and the USB link lookup. [`unix-capture.md`](unix-capture.md) owns the failure codes, the diagnostics keys, the restore of
the controls at the close and the main-process stall watch. Their changes to this spec are applied in
sections 1.3, 3, 4.3, 6.6, 6.7, 6.9, 7.1, 7.5, 8.1 to 8.4, 9.1, 9.3, 9.4, 9.5, 10.1, 10.4, 11.1 to
11.3, 11.5, 12, 14.1, 16.2, 16.3, 16.5, 16.6 and 20. They replace D29, the text of 10.4 and the
`AUTO` and `RECOMMEND` modes of 11.1. The tests T-CAP-18, T-CAP-20, T-CAP-34, T-CAP-41, T-CAP-42,
T-CAP-53, T-CAP-55, T-CAP-77, T-CAP-94, T-CAP-104 and T-CAP-105 change with them. T-CAP-92 to T-CAP-98 are
retired: the certify checks are the hardware tests of Linux and macOS (item 10 of ADR-22EJ).

Note of 2026-11-25 (exclusive access, [ADR-AA4X](../decisions/entries/AA4X-decisions-of-the-user-on-exclusive-access-of-a-camera.md)):
section 21 is accepted by the user, with the choices of ADR-FR2J (Q813, [ADR-5PAR](../decisions/entries/5PAR-decisions-of-the-user-on-the-control-read-the-holder-and-the-exclusive-access-drafts.md)). It adds the activity monitor, the control
monitor, the code `0x80070020`, the take marks and the tests T-CAP-130 to T-CAP-146. Where section 21 and an older
section differ, section 21 is the rule.

Note of 2026-12-01 (the Windows default, [ADR-8KZZ](../decisions/entries/8KZZ-decision-of-the-user-media-foundation-is-the-default-on-windows.md)):
Media Foundation is the default source on Windows (Q1042). This replaces "OpenCV stays the default" of D8 and the
words "While OpenCV is the default" of U1; section 20 keeps their text. The changed sections are 14.2, 16.1, 16.2,
16.4, 16.5 and 16.7. T-CAP-179 replaces T-CAP-43.

## 0. How to read this spec

Marks:

- **[Dn]**: decision n of the user, 2026-11-19 (section 20,
  [ADR-EN7A](../decisions/entries/EN7A-phase-3-windows-capture-decisions.md)).
- **[Un]**: answer n of the user to a question of a draft or to an agent choice, 2026-11-19 (section 20,
  [ADR-QKX1](../decisions/entries/QKX1-answers-of-the-user-to-the-phase-3-spec-questions.md) for U1 to
  U15, [ADR-HB4Z](../decisions/entries/HB4Z-answers-u16-to-u23-of-the-user-to-the-review-of-the-3a-tests.md) for U16 to U23).
- **[Wn]**: decision n of the user after the review of the 3a code, 2026-11-19 and 2026-11-20
  (section 20, [ADR-PDD3](../decisions/entries/PDD3-decisions-of-the-user-on-items-65-to-78-and-the-3a-review.md)).
- **[ring x.y]**: section x.y of [`frame-ring.md`](frame-ring.md), the accepted phase 2 spec
  ([ADR-50G8](../decisions/entries/50G8-phase-2-frame-ring-spec.md)). This spec cites the ring spec.
  It does not repeat it.
- **[P §n]**: section n of `research/NATIVE_JPEG_CAPTURE_PLAN.md`. **[notes: row]**: a row of the
  decision tables in `research/frame_ring_buffer/docs/jpeg_ring_design_notes_20261117.md`. **[M
  file]**: measured; the file holds the result. **[proto file]**: the research prototype
  `research/usb_cameras/suite/windows/pymf/<file>` does this. Each of these files is on branch
  `dom/research` at commit fc95be447 of this repository. They are not on this branch.
- **[NV]**: not verified. The prototype does not prove it, or nobody measured it.
- **[agent n]**: an agent filled a gap that the decisions, the ring spec and the plan do not fix.
  Section 18, item n, lists each one. Section 19 holds the questions for the user.

This spec uses British spelling. Code names (`CameraConfig`, `should_grab_by_id`) are from branch
`dom/native-jpeg`, read on 2026-11-19. The spec cites files, not line numbers.

## 1. Purpose, scope, non-goals, terms

### 1.1 Purpose

Phase 3 replaces OpenCV capture on Windows with pure-Python Media Foundation through `comtypes`,
with no compiled extension, built on `development-streaming` [D1]. The camera JPEG goes untouched to the recorder path and to the JPEG
ring [D2]. One shared camera loop serves three sources: Media Foundation, OpenCV and a fake source
for tests [D6].

### 1.2 Scope

| Step | Delivers |
|---|---|
| 3a | MJPG modes through Media Foundation. The shared loop, the capture interface, the fake source, Media Foundation detection and `camera_id`, `supported_modes`, the start-up rules, the rate check, the camera states, live exposure changes, failure reports, the Windows fix of T-RING-46, the CI job [D2, D11, D14, D42, D47, D48]. |
| 3b | Uncompressed modes (YUY2, NV12): the JPEG encoder, the central Quick Sync check and the range rule, chosen through `capture_fourcc` [D2, D19]. |
| 3c | The full mode list as a second field, gain and focus controls, white balance and power line frequency read only [D2, D14, D43, D44]. The last commit of phase 3 deletes the OpenCV source on Windows [D8]. |

Each step has its own tests and its own camera run [D2].

### 1.3 Non-goals

- H.264 modes: listed as not selectable in the 3c list, never opened; `supported_modes` of 3a stays
  MJPG only [D4, U8].
- Rust [D1]. (Changed on 2026-11-20: the work is based on upstream `sfn26`. The merge keeps this
  camera layer and the recorder, and each Rust part is removed [ADR-EQY4](../decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md).)
- The USB link display [D45]. (Changed on 2026-11-20: detection gives the USB link of each camera, and
  a failed start gets an explanation that uses the Windows event-log check, ports from `sfn26`
  [ADR-EQY4](../decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md). The USB link
  label of the UI is in [`camera-requests.md`](camera-requests.md) part 3, and step 5 builds it (L1).)
- A change of the UVC power line frequency control and a flicker measurement [D44]. The "Add light"
  text of the exposure search is in [`camera-requests.md`](camera-requests.md) 1.5 (2026-11-20).
- Linux and macOS native capture (phase 7) and the hardware runs of phase 0 [D5, D46].
- The removal of the lockstep gate (phase 8) [D5, ring 2.2].
- UVC PTS/SCR timestamps, driver or registry changes (tier 0 only) [P §2].

### 1.4 Decided elsewhere

| Subject | Where | This spec |
|---|---|---|
| What the writer receives per frame | [ring 5.1] | Section 4.2 maps each item to the sources. |
| Recorder first, then the ring | [ring 5.3] | Section 5.1 keeps the order. |
| Ring recreation on a mode change | [ring 7.5] | Section 5.3 and the state model reuse it. |
| BGR ring, decode stage, waiting place | [ring 8.2, 8.3] | Section 5.5 feeds it. |
| Uncompressed hand-over to the BGR ring | [ring 8.7] | Section 13 adds only the capture side. |
| OpenCV as a source | [ring 8.8] | Section 14 keeps it on Linux and macOS. |
| libjpeg warnings | [ring 8.9], [ADR-E817](../decisions/entries/E817-choices-of-the-2b-code.md) item 7 | Section 5.6 gives the Windows fix [D42]. |
| No thread spins | [ring 8.10] | Section 4.3 applies it to capture. |
| Mode list fields | [ring 9] | Section 7.4 fills them in 3c. |
| Encoder, Quick Sync check, range rule | [notes: JPEG encoder, Encoder check, Encoder settings, Input range] | Section 13. |
| One process per camera; no fallback | [P §3] | Kept. |
| The recorder | [`recorder.md`](recorder.md) | Section 5.1 gives it each recorded frame (note of 2026-11-20). |

D23 replaces the plan statement "a camera that fails or hangs at open stops the session from
starting" [P §3]. D38 replaces the plan statement that native capture only "reports a slow or stalled camera"
mid-take [P §3].

### 1.5 Terms

| Term | Meaning |
|---|---|
| source | An object that gives frames of one camera to the shared loop (section 4). |
| shared loop | The one camera loop in each camera process. It knows the gate, the recorder and the rings [D6]. |
| push source | A source whose frames arrive on a thread of the source (Media Foundation, fake). |
| delivered frame | A frame that the source got from the camera. |
| taken frame | A delivered frame that the shared loop took through `read_frame`. |
| replaced frame | A delivered frame that a newer frame replaced before the loop took it [D26]. |
| mode rate | The frame rate of the mode that Media Foundation reports as set after the open [D22]. |
| warm-up | The first 90 frames after the controls are set and read back. They are discarded [D21]. |
| selected camera | A camera in the group with `use_this_camera` true. |
| gate | The lockstep gate, `CameraOrchestrator.should_grab_by_id` (`camera_group/camera_orchestrator.py`). |
| bounded call | A call that runs on a worker thread with a time limit [D10, proto bounded.py]. |

## 2. Steps and their done lists

### 2.1 Step 3a [D48]

Step 3a is done when:

1. All fake-source tests pass on the Windows development machine and on the Windows, Linux and macOS
   CI runners [U20]. The Windows-only tests of 16.1 pass on Windows and are skipped on the other
   systems [U18]. The tests of the kind "local" (T-CAP-49, T-CAP-50) pass on the Windows development
   machine; they do not run in CI.
2. The hardware tests pass on the C922, the C930e and the Kiyo Pro, and the rate check refuses the
   generic camera. T-CAP-54 and T-CAP-55 (D49) are part of this item. They record results and have
   no pass value (16.3). The Linux and macOS hardware tests T-CAP-92 to T-CAP-98 are not part of this
   list. They are retired on 2026-11-20: certify checks replace them (16.2).
3. A three-camera recording, OpenCV loop against native loop, gives equal frame counts across
   cameras, a group rate within 1 % of 30 fps, and no lost camera frame that the replaced-frame count
   does not explain. Both counts start at the first frame that the camera takes in the gate (5.2).
   Section 16.4 gives the run [agent 40].
4. T-CAP-49 (idle CPU of the shared loop under 2 % of one core, the rule of T-RING-31) and T-RING-46
   pass on Windows. T-RING-31 is retired with the phase 2 loop [W8]. The product code of step
   3a changes T-RING-46 and removes its expected-failure mark on Windows, because the warning pipe
   moves to the main process (5.6) [U17].

### 2.2 Step 3b [agent 37]

Step 3b is done when:

1. All fake-source tests of 3a and 3b pass on the three platforms of 2.1 item 1.
2. The 3b hardware tests pass: each test camera that offers a YUY2 or NV12 mode at 30 fps or more
   (at any size) opens in it, and its range decision agrees with
   `research/frame_ring_buffer/yuy2_range/FINDINGS.md` (C922 and C930e limited; Kiyo Pro full). The
   same file states that the C930e and the C922 offer YUY2 at 1280x720 only up to 10 fps. Under the
   floor of U11, the 3b hardware tests use YUY2 640x480 at 30 on the C922 and the C930e, YUY2
   1280x720 at 30 on the Kiyo Pro, and NV12 1280x720 at 30 on the generic camera (the generic camera
   can fail the rate check there).
3. A recording with one mode rate for the group and at least one camera in an uncompressed mode
   gives equal frame counts, a group rate within 1 % of the mode rate, no lost frame that the
   replaced-frame count does not explain, and no encoder fallback.
4. T-RING-47 passes, and T-CAP-49 still passes on Windows [W8].

### 2.3 Step 3c [agent 37]

Step 3c is done when:

1. All fake-source tests of 3a, 3b and 3c pass on the three platforms of 2.1 item 1.
2. The 3c hardware test of D49 (T-CAP-77) runs on the C922, the C930e and the Kiyo Pro, and its
   results are recorded (16.3). Gain and focus set and read back on each camera that has them. White
   balance and power line frequency are read; step 5d writes them to the capture info.
3. The full mode list of each of the four test cameras agrees with the descriptor list of the
   prototype for the same camera.
4. The last commit of phase 3 deletes the OpenCV source on Windows and the source setting [D8]. After
   it, all fake-source tests and T-CAP-76 pass.

## 3. Module layout and dependencies

The prototype stays where it is. The product module is new and smaller, and it is written from the
proven calls of the prototype [D7]. The layout [agent 1]:

| Path | Content |
|---|---|
| `skellycam/core/camera/capture/source.py` | `CaptureSource` protocol, `CapturedFrame`, `OpenedMode`, `ControlState`, `CaptureFailure` (section 4). No `comtypes` import. |
| `skellycam/core/camera/capture/camera_loop.py` | The shared loop. It replaces `opencv/opencv_camera_loop.py`. Note, 2026-11-20: the old loop, its worker method and its own helpers are deleted ([ADR-037V](../decisions/entries/037V-completion-of-w8-the-phase-2-loop-and-its-tests.md)). |
| `skellycam/core/camera/capture/exposure_search.py` | The exposure search of [`camera-requests.md`](camera-requests.md) 1.3: the values, the choice, the flag `add_light`. Pure functions, with the frame feed of the loop. |
| `skellycam/core/camera/capture/bounded.py` | The generic bounded call of 6.6, with no COM and with a limit argument ([`unix-capture.md`](unix-capture.md) 4.1). |
| `skellycam/core/camera/capture/failure_codes.py` | The failure codes and their default by stage ([`unix-capture.md`](unix-capture.md) 4.1, 4.6.3). Pure. |
| `skellycam/core/camera/capture/camera_checks.py` | The reader of the record of checked models ([`unix-capture.md`](unix-capture.md) 4.1, 4.9). On Windows the source choice does not read it (14.2). |
| `skellycam/core/camera/capture/rate_check.py` | The rate formula, the limits, the early decision (section 10). Pure functions. |
| `skellycam/core/camera/capture/modes.py` | `supported_modes`, the mode choice, the auto rate, the rate tolerance, the group rate rule (section 7). Pure functions. |
| `skellycam/core/camera/capture/media_foundation/` | `com.py` (interface declarations), `bounded.py` (a wrapper of the generic bounded call that joins the MTA in each worker), `errors.py` (HRESULT to reason, pure), `detect.py`, `source.py` (`MediaFoundationSource`). Windows only: the whole package, and each module can import `comtypes`. Its tests run on Windows only (16.1) [U18]. |
| `skellycam/core/camera/capture/opencv_source.py` | `OpenCVSource`, from the code in `opencv/opencv_helpers/` (section 14). |
| `skellycam/core/camera/camera_worker.py` | The worker target becomes `camera_worker_method`, the current `opencv/opencv_camera_worker_method.py` with a source choice. |
| `skellycam/tests/capture/` | The tests of section 16 and the fake source `fake_source.py` [agent 2]. |

Dependencies:

- `comtypes==1.5.0; sys_platform == "win32"` in `pyproject.toml` [D7]. The prototype pins 1.5.0.
  PyPI listed 1.5.0 as the latest release on 2026-11-19 (released 2026-11-09).
- No compiled extension and no import of `_skellycam_rust` [D1].
- PyAV (`av==19.0.2`, already pinned) gives Quick Sync in 3b [notes: JPEG encoder].
- `cv2_enumerate_cameras` stays for Linux and macOS. On Windows, detection uses Media Foundation
  [D11].

## 4. Capture interface [D6]

### 4.1 Calls

A source has four calls [D6]:

| Call | Does | Returns or raises |
|---|---|---|
| `open(request) -> OpenedMode` | Opens the camera, chooses the mode, starts the stream and waits for the first frame (section 6 for Media Foundation). | `OpenedMode`: width, height, `fps_num`, `fps_den` (the mode rate), format, the device path. Raises `CaptureFailure` with a stage and a reason. |
| `read_frame(timeout_s) -> CapturedFrame or None` | Gives the newest frame that the loop has not taken. If there is none, it waits for the next one, at most `timeout_s` [D26]. | A `CapturedFrame`, or `None` after the timeout. Raises `CaptureFailure` after a stream error. |
| `set_controls(changes) -> ControlState` | Sets each control in `changes`, then reads each control back [D20]. `changes = {}` only reads [agent 3]. | The read-back state of every control (section 11.4). Raises `CaptureFailure` on a hung call. |
| `close() -> None` | Closes in the order of section 6.9. Each step is bounded. | Raises `CaptureFailure` with stage `close` after a hung step. |

The source also has `replaced_count` (an int): the frames that a newer frame replaced since the open
[D26, D27]. The loop reads it at the first frame that the camera takes in the gate, and it reports
the difference from then on (5.2) [agent 49].

`request` holds the requested width, height, rate (a value of -1 or 0 means "auto" [D16]), the
format (`capture_fourcc`, MJPG unless 3b [D19]) and the device to open (section 6.2).

### 4.2 What `read_frame` returns per frame

`CapturedFrame` carries the items of [ring 5.1] that come from capture, plus three more:

| Field | Type | Media Foundation | OpenCV | Fake |
|---|---|---|---|---|
| `payload` | `bytes` (MJPG); `numpy.ndarray` (YUY2, NV12 in 3b; BGR from OpenCV) | One `bytes` object, copied out of the `IMFMediaBuffer` of the sample [proto mf.py `process_sample`] | The decoded BGR image of `retrieve` | A synthetic JPEG made by `cv2.imencode` |
| `format` | str | `MJPG`, `YUY2`, `NV12` | `BGR` | any of these |
| `arrival_ns` | int | `perf_counter_ns()` at entry to `OnReadSample` [D28] | `perf_counter_ns()` after `retrieve()` returns (10.6) [ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md) | as scripted |
| `sample_ns` | int | `100 x IMFSample::GetSampleTime` [agent 10] [NV] | `NO_SAMPLE_NS` | as scripted |
| `delivered_len` | int | the current length of the media buffer | set by the loop: `len` of the re-encoded JPEG | as scripted |
| `driver_error` | bool | `False` [agent 11] [NV] | `False` | as scripted |
| `source_frame_number` | int | the running count of delivered frames since the open, from 0 [D27] | the count of successful grabs since the open, from 0 [agent 5]: the frames that the loop took, not the frames that the camera delivered (10.6) | as scripted |
| `discontinuity` | bool | `MFSampleExtension_Discontinuity` is non-zero [proto mf.py] | `False` | as scripted |

A gap in `source_frame_number` between two taken frames shows only the frames that the gate did not
take, because the count counts delivered samples [D27]. A frame that the camera drops leaves no gap
there. It shows only in the `DISCONTINUITY` flag [D34] [NV: that Media Foundation sets the
discontinuity attribute on the next sample after a drop]. The shared loop computes `frame_number`
itself (section 5.3).

The `sample_ns` rule [agent 10]: the source writes `NO_SAMPLE_NS` for the rest of the open when a
sample time is later than its arrival time, or more than 200 ms earlier. T-CAP-59 checks the rule on
the cameras.

### 4.3 Threading rules

| Thread | Rule |
|---|---|
| Media Foundation callback thread (a work-queue thread of Media Foundation) | `OnReadSample` takes `arrival_ns` first. It copies the buffer into one `bytes` object, puts the frame in the waiting place, and issues the next `ReadSample` [proto mf.py `ReaderCallback`]. It does no file I/O, no logging per frame, no decode and no wait other than the waiting-place lock. It never raises into Media Foundation. |
| Waiting place | One place per source, at most one frame. A new frame replaces a waiting frame, and the replaced frame counts in `replaced_count` [D26]. When the replaced frame carried a discontinuity, the frame that replaces it carries it too. Thus the next taken frame has the flag [D34] [agent 46]. A source error puts an error marker in the place. The marker wakes the loop at once, and `read_frame` raises `CaptureFailure` [agent 50]. When a frame waits, the marker waits behind it: `read_frame` gives the frame, and the next call raises at once. The marker never replaces a frame [agent 66]. The source uses the rules of `WaitingPlace` of the ring package (`skellycam/core/ipc/frame_ring/decode.py`), with these two additions [agent 4]. The put never waits longer than the time to take the lock [ring 8.3]. |
| Camera loop thread | Waits only in `read_frame`, on the condition of the waiting place, with a timeout [ring 8.10]. It never polls in a loop without a block or a sleep of at least 1 ms. After the start-up, it never calls `set_controls` [U16]. |
| Control thread | One thread for each camera process [U16]. From the end of the start-up, it reads the controls one time per second with `set_controls({})` (11.4), also during a take (21.6, Q811; it pauses during a take only for a camera model that certify shows it harms), and it applies each live control change (11.2). It sleeps between the reads, with no spin [ring 8.10]. It never waits on the gate. A hung control call blocks only this thread; the loop thread keeps taking frames until the camera process ends (6.6). During an exposure search, it does each set of the search, and it holds its read each second ([`camera-requests.md`](camera-requests.md) 1.3). |
| Bounded-call workers | One short-lived thread per bounded call [proto bounded.py]. Each joins the multithreaded apartment (MTA) first [agent 43]. |
| Decode thread (BGR ring) | As [ring 8.2, 8.3]. |

No thread of the camera process spins [ring 8.10]. T-CAP-49 checks this on the shared loop [D48]. T-RING-31,
the test of the phase 2 loop, is retired [W8].

### 4.4 The three sources

| Source | OS | How it meets the interface |
|---|---|---|
| `MediaFoundationSource` | Windows | Section 6. A push source: an async `IMFSourceReader` with an `IMFSourceReaderCallback` [proto mf.py]. |
| `OpenCVSource` | Linux, macOS; Windows only while the setting of section 14.2 chooses it | A pull source. `read_frame` calls `grab()` and `retrieve()` and returns the BGR image. `replaced_count` stays 0. Section 14. |
| `FakeSource` | all (tests) | A push source on its own thread with a scripted list of modes, arrival times, controls and faults (section 16.1). |

## 5. The shared loop

### 5.1 Steps of one frame

For each taken frame, the loop does these steps in this order:

1. **Gate.** Wait until `should_grab_by_id` is true for this camera (5.2).
2. **Read.** `read_frame` gives the newest frame [D26].
3. **Stall watch.** Section 9.5 and 8.2.
4. **JPEG.** MJPG: the payload is the JPEG. BGR (OpenCV): `cv2.imencode` at quality 90 [ring 2.3,
   8.8]. YUY2 or NV12: the encoder of section 13.
5. **Capture check.** `check_jpeg(payload, delivered_len=..., driver_error=...)` [ring 5.2]. If
   `discontinuity` is true, add `DISCONTINUITY` to the flags [D34].
6. **Recorder.** If the frame is recorded, give it to the recorder ([`recorder.md`](recorder.md) section 10) [ring 5.3].
7. **JPEG ring.** `FrameRingWriter.write` with `newer_frame_waiting=False` [agent 6].
8. **BGR ring.** If the camera has a BGR ring, put the BGR image in the waiting place of the decode
   stage (5.5) [ring 5.3 step 4].
9. **Counts.** Set `frame_count` in the camera status, as the 2a loop does.

A failing ring write does not stop capture or recording, as in the 2a loop [ring 5.3].

### 5.2 Lockstep gate with a push source [D26]

- When the gate opens for a camera, the loop takes the newest frame that it has not taken yet. If
  there is none, it waits for the next one [D26].
- Frames that arrive while the gate is closed are replaced by newer frames and counted in
  `replaced_count` [D26].
- At stop, the loop logs one line per camera with the number of frames replaced since the first frame
  that the camera took in the gate [D27] [agent 49]. Thus this count and the gaps of
  `source_frame_number` between taken frames cover the same span.
- The gate counts only cameras in the states `checking`, `too_slow`, `ready` and `recording`
  (section 8). A camera in `starting`, `waiting`, `failed` or `dead` does not hold the gate back
  [agent 47]. This follows from D23 and D38: the other cameras keep their preview and
  their recording. `should_grab_by_id` and `CameraOrchestrator.all_ready` must change for this.
  Today they need the status of every camera to be ready.
- This holds for the count rule only. While a camera is `waiting` and no camera is `starting`,
  `should_grab_by_id` refuses each camera of the group: the gate freezes until each `waiting` camera has joined
  (9.4). The join relies on this freeze: each camera that joins reads the gate counts while no camera takes a new
  frame, so it joins at one round. This item states the behaviour of the code; it is no new rule
  ([ADR-241P](../decisions/entries/241P-choices-of-the-design-of-the-first-public-api-lane.md) item 4, proposed). T-CAP-224 tests it.
- A camera that joins the gate again (after "apply again" or a mode change) starts with the largest
  gate count of the group [agent 5]. A camera that joins through a spare place (11.3) does the same.
- A spare place (11.3) is a status with no camera process. Its state is none until a camera takes it, so
  it is never `starting`, `waiting` or a state of the gate, and it never holds the gate or the move from
  `waiting` of the other cameras. A camera process looks up only its own status by its ID; the gate reads
  the other statuses only by value. Thus the key under which a camera process keeps a spare does not
  matter. The spare places are Q1055 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md); these rules of their state and key are [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md), proposed].

### 5.3 Frame numbers [D27]

- `frame_number` in the ring is the count of frames that the loop took since the ring was created,
  from 0 [ring 7.5, A17] [agent 5].
- The group frame of a frame is its gate count (below). The gate lets a camera take frame n + 1 only when each
  camera in the gate has a gate count of n or more (5.2). Each ring publishes the group frame of its first frame
  [ring 7.9] [U Q1130] ([ADR-7YBD](../decisions/entries/7YBD-decisions-of-the-user-on-the-first-public-api-lane.md)). Ring frame k has the group frame `first_group_frame + k` of its ring
  ([ADR-241P](../decisions/entries/241P-choices-of-the-design-of-the-first-public-api-lane.md) item 2, proposed). Frames of the cameras of a group with the same group frame have the same
  gate count. The ring frame numbers of two cameras are equal only while their
  rings have the same `first_group_frame`, for example the rings made at the start of the group while no ring was
  made again. After a retry, an untick and a tick, a mode change or a join through a spare place, they differ.
  Before 2026-12-02, this item said that the frame numbers stay equal under the gate; that was true only while no
  ring was made again. [`host-api.md`](host-api.md) section 5 gives the pairing contract for a host
  ([ADR-241P](../decisions/entries/241P-choices-of-the-design-of-the-first-public-api-lane.md) items 2 and 4, proposed).
- Frames with the same group frame (before 2026-12-02: "the same number", ADR-7YBD) can be up to about one frame
  period apart in time, because the gate pairs frames by count and not by the nearest time; a later stage of the work on the gate addresses this
  ([ADR-WWR1](../decisions/entries/WWR1-decision-of-the-user-on-frames-with-the-same-number.md), Q719). The interim relay sends the newest frame of each camera on its own (5.8) [U13].
- `source_frame_number` in the ring is the running count of the source (4.2) [D27].
- The gate count (`frame_count` of the camera status, and the frame number of the old frame record)
  continues across a ring recreation, as `check_for_new_config` does today [agent 5].
- After a ring recreation [ring 7.5], `frame_number` starts at 0 again. After a reopen, the source
  count starts at 0 again.

### 5.4 Timestamps [D28, D41]

- The frame time for the recorder and the ring lookup is `arrival_ns` [D28].
- `sample_ns` goes into the slot header and into the CSV of the recorder [D28].
- The Media Foundation and fake sources do not stamp `pre_frame_retrieve_ns` and
  `post_frame_retrieve_ns`.
- Each camera process has its own camera writer. The connection refuses a take spec whose `camera_id`
  is not the camera of the process [D41].
- The nominal rate of the recorder is the mode rate ([`recorder.md`](recorder.md) 6.5).

### 5.5 Decode for the BGR ring [D9]

The decode of a JPEG runs only for a BGR ring, in the decode stage [ring 8.2 to 8.4]. (Changed on
2026-11-20: the interim decode for the old recorder and its rule U5 are removed.)

### 5.6 libjpeg warnings on Windows [D42]

- The main process gives each camera process a pipe as its error output before OpenCV loads [D42].
  This applies the fix of [ADR-E817](../decisions/entries/E817-choices-of-the-2b-code.md) item 7 and [ring 8.9] on Windows.
- The main process holds the read end. One thread per camera process reads the pipe and logs each
  different line one time per minute at most, with a count [ring 8.9] [agent 42]. In [ring 8.9] the
  camera process reads the pipe. Section 17.2 lists this difference.
- How a spawned process gets the pipe as its standard error handle is [NV]. `multiprocessing` does
  not pass standard handles on Windows by default. The code must show a method, and T-RING-46 must
  pass on Windows [D48].
- The stand-in child of T-RING-46 calls `limit_libjpeg_warnings()` itself. Thus T-RING-46 and its
  expected-failure mark on Windows change together with the product code of step 3a [U17].

### 5.7 A recording with a dead camera [M1]

A dead camera during a recording: [`recorder.md`](recorder.md) 7.3. Its process runs to the end of the recording and writes
placeholders [M1]. (Changed on 2026-11-20: the interim rule U4 is removed.)

### 5.8 The interim preview relay (until phase 4) [U13]

- The websocket relay of [ring 2.3] sends the newest frame of each camera on its own. It does not
  wait for equal frame numbers [U13]. `CameraGroup.read_latest_ring_frames` changes for this.
- Thus the preview frames of different cameras can be one gate round apart. After one camera is
  reopened, the preview of the other cameras continues.
- The relay leaves out a camera that has no frame to show, for example a camera in `starting`. Each
  frame header carries the frame number of its own frame. The message header carries the largest
  of them [agent 54].
- Phase 4 replaces this relay [U13]. Section 17.2 lists the difference from [ring 2.3].

### 5.9 The queues of a closed group

A closed camera group leaves no pubsub manager in `CAMERA_GROUP_PUB_SUB_MANAGERS`
(`skellycam/core/ipc/pubsub/pubsub_manager.py`), and no open queue or pipe of that group
([ADR-2SX2](../decisions/entries/2SX2-acceptance-of-the-choices-of-fix-lane-7-and-its-follow-ups.md) item 2).
Without this rule, each group kept its queues, their pipes and their feeder threads for the life of the process
([ADR-R394](../decisions/entries/R394-choices-of-fix-lane-7.md) item 2).

- `CameraGroup.close` closes the queues of the group as its last step, after these steps: the stop of the take,
  the end of each camera process or thread of the group, the end of the watch thread of the group, and the last
  read of the diagnostics. Thus no camera writes to a queue after its close, and no message that the main process
  reads is lost.
- The close removes the manager of the group from `CAMERA_GROUP_PUB_SUB_MANAGERS` and closes each subscription
  of each topic, and the queue of the setup failures (`CameraGroupIPC.setup_failures`). A queue that never had a `put` has no feeder thread, so its close also closes its two pipe ends.
  The end of the process does not wait for a feeder thread of a closed queue.
- A close that raises, for example for a camera that cannot be killed, keeps the queues. A later close closes
  them.
  Such a close still closes and unlinks the rings of each camera, and a ring that fails to close does not stop
  the close of the next ring ([`host-api.md`](host-api.md) section 6) ([ADR-241P](../decisions/entries/241P-choices-of-the-design-of-the-first-public-api-lane.md) item 7, proposed).
- The shared log queue (`LogsTopic.publication`) is not a queue of a group. It stays open.

## 6. The Media Foundation source

Each call and interface below is in the prototype [proto mf.py, com.py, bounded.py], unless marked
[NV].

### 6.1 Process set-up

- Each camera process calls `CoInitializeEx` with the MTA and `MFStartup(MF_VERSION)` one time, before
  the first Media Foundation call [proto com.py] [agent 43].
- At the end, it calls `MFShutdown` and `CoUninitialize` only when no bounded call was abandoned
  [proto bounded.py]. Otherwise it ends hard (6.6).

### 6.2 Open by device path [D12]

1. Enumerate: `MFCreateAttributes`, `IMFAttributes::SetGUID(MF_DEVSOURCE_ATTRIBUTE_SOURCE_TYPE,
   MF_DEVSOURCE_ATTRIBUTE_SOURCE_TYPE_VIDCAP_GUID)`, `MFEnumDeviceSources`. Read
   `MF_DEVSOURCE_ATTRIBUTE_FRIENDLY_NAME` and `MF_DEVSOURCE_ATTRIBUTE_SOURCE_TYPE_VIDCAP_SYMBOLIC_LINK`
   of each `IMFActivate` [proto mf.py `enum_mf`]. Each open enumerates again [proto mf.py
   `open_session`].
2. Match: keep the one device whose `camera_id` (7.2) equals the `camera_id` of the config. Release the
   other `IMFActivate` objects. No device: failure, stage `open`, reason "camera not found" [agent 48]. Two
   devices: failure, stage `open` [D13] [agent 12].
3. Activate: `IMFActivate::ActivateObject(IID_IMFMediaSource)`, bounded. A call that returns after its
   time limit shuts down its own source [proto mf.py `activate`].
4. Query `IAMCameraControl`, `IAMVideoProcAmp` and `IKsControl` from the `IMFMediaSource` [proto mf.py
   `get_ifaces`].
5. Create the reader: `MFCreateSourceReaderFromMediaSource` with `MF_READWRITE_DISABLE_CONVERTERS = 1`,
   `MF_SOURCE_READER_DISCONNECT_MEDIASOURCE_ON_SHUTDOWN = 1` and `MF_SOURCE_READER_ASYNC_CALLBACK` set
   to the callback object, bounded [proto mf.py `make_reader`].

The camera is never opened by its index [D12].

### 6.3 Mode choice [D15, D16, D17]

1. List the native types of the first video stream: `IMFSourceReader::GetNativeMediaType` with index
   0, 1, ... until it fails. Read `MF_MT_SUBTYPE`, `MF_MT_FRAME_SIZE` and `MF_MT_FRAME_RATE` of each
   [proto mf.py `choose_on`].
2. Choose by section 7.5. Never take the first match: Media Foundation lists a synthesized NV12 type
   immediately before each MJPG type [proto parse.py `select_native_type`, `flag_types`].
3. `SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS, FALSE)`, then
   `SetStreamSelection(MF_SOURCE_READER_FIRST_VIDEO_STREAM, TRUE)`, then
   `SetCurrentMediaType(MF_SOURCE_READER_FIRST_VIDEO_STREAM, NULL, type)`, bounded.
4. Read back with `GetCurrentMediaType`. The subtype, the size and `fps_num`/`fps_den` must equal the
   chosen type. If not, failure, stage `set mode` [proto mf.py `choose_on`].
5. The read-back rate is the mode rate. The rate check compares with it [D22], and the config stores
   it [D17].

### 6.4 Stream start and first frame

1. Issue the first `ReadSample(MF_SOURCE_READER_FIRST_VIDEO_STREAM, 0, NULL, NULL, NULL, NULL)`,
   bounded [proto mf.py `open_session`].
2. Wait for the first sample, at most 5 s from the first `ReadSample` [agent 14]. This is a wait,
   not a hung call: the async `ReadSample` returned, and no sample came. A timeout or a failed
   HRESULT gives a failure with stage `first frame`. Then the close runs with its bounded steps
   (6.9). The process does not end hard for this.
3. `open` returns after the first frame [D20].

### 6.5 The callback

`OnReadSample(hr, stream_index, flags, timestamp, sample)` [proto mf.py `ReaderCallback`]:

1. `arrival_ns = perf_counter_ns()`.
2. A failed `hr`, or `MF_SOURCE_READERF_ERROR`: record the first error, put the error marker in the
   waiting place (it wakes the loop, 4.3), and do not issue a new read. `MF_SOURCE_READERF_ENDOFSTREAM`: the same, with the reason "end of stream".
3. A sample: `IMFSample::ConvertToContiguousBuffer`, lock the `IMFMediaBuffer`, copy the current
   length into one `bytes` object, unlock. Read `GetSampleTime` and `MFSampleExtension_Discontinuity`.
   Increment the source count. Put the frame in the waiting place.
4. A null sample (a stream tick) is not a frame.
5. Issue the next `ReadSample` unless the source is closing [proto mf.py].

### 6.6 Bounded calls and the hard end of the process [D10]

- These calls are bounded: enumerate, `ActivateObject`, the reader creation, the mode set, the first
  `ReadSample`, each control call, `Flush`, each release and each `Shutdown` [D10, proto
  bounded.py].
- The bounded call is the generic call of `capture/bounded.py`, and the Media Foundation wrapper
  joins the MTA in each worker ([`unix-capture.md`](unix-capture.md) 4.1).
- Each bounded call has a time limit of 5 s [agent 14]. Only a call that does not return within its
  limit is a hang. The wait for the first frame is not a call (6.4). The prototype used 5 s
  [M `research/usb_cameras/docs/windows_results_20261113.md` §2.2]. On the four test cameras, the
  first frame took 75 to 597 ms (same file, §2.1).
- On a hang, the camera process first reports the failure (section 12) to the main process. Then it
  ends itself with `os._exit` and a non-zero exit code [D10, proto bounded.py] [agent 16]. It does not
  call `MFShutdown` or `CoUninitialize`. It does not run the finalisation of the interpreter.
- On a hang during a recording, the camera process reports, then ends at once. The main process
  completes its files after the process has ended ([`recorder.md`](recorder.md) 7.4) [R4, M5]. (Changed on 2026-11-20: the
  interim rule U12 is removed.)
- After the start-up, each control call runs on the control thread (4.3) [U16]. While it hangs, the
  loop thread keeps taking frames, so the camera does not hold the gate, and the other cameras lose
  no frame. After the limit, the camera process reports and ends hard, as for each hang.
- The main process treats the exit of a camera process that reported a failure as the failure of that
  camera. It does not treat it as a crash of the backend [D10] [agent 16].
- The main process cleans up only that camera: its rings, its worker and its status [D10].
- Other cameras are not touched [D10].
- A bounded call keeps its own COM reference. Thus a hung call never uses an object that the caller
  released [proto mf.py `ref`].

### 6.7 Errors: in use, device removed, stall

| Event | Detection | Result |
|---|---|---|
| In use by another program | `0xC00D3704` (`MF_E_HW_MFT_FAILED_START_STREAMING`), `0xC00D3EA3` (`MF_E_VIDEO_RECORDING_DEVICE_PREEMPTED`), `0x80070964` (`ERROR_DEVICE_IN_USE`), `0x800700AA` (`ERROR_BUSY`) at any open stage [proto parse.py `error_class`] [agent 15]. Measured: a second open of a held C930e failed with `0xC00D3704` at the first frame [M `research/usb_cameras/docs/windows_results_20261113.md` §2.4]. | Failed, reason "in use by another program" [D13]. |
| Device removed | `0xC00D3EA2` (`MF_E_VIDEO_RECORDING_DEVICE_INVALIDATED`), `0x80070651` (`ERROR_DEVICE_REMOVED`), `0x8007048F` (`ERROR_DEVICE_NOT_CONNECTED`), `0x800701B1` (`ERROR_NO_SUCH_DEVICE`) in `OnReadSample` [proto parse.py `error_class`] [agent 15]. | Dead at once [D38]. |
| Other stream error, end of stream | Any other failed `hr`, `MF_SOURCE_READERF_ERROR`, `MF_SOURCE_READERF_ENDOFSTREAM`. | The error marker makes `read_frame` raise at once (4.3, 6.5). The camera is dead at once, with the HRESULT name or "end of stream" as the reason [agent 62]. |
| Stall | No frame for 2 s and no error (9.5). | Dead [D38]. The 2 s rule applies only to this silence. |

Each failure carries a failure code of [`unix-capture.md`](unix-capture.md) 4.6.3 (section 12): the in-use HRESULTs give
`camera-in-use`, the removal HRESULTs give `device-removed`, `0x800718CF`
(`USB_INSUFFICIENT_BANDWIDTH`) gives `usb-bandwidth`, and each other HRESULT gives `open-failed` at
the open and `stream-error` in streaming ([`unix-capture.md`](unix-capture.md) 4.2 item 1, T-UNX-77).

Section 21 (accepted on 2026-11-25) adds `0x80070020` to the in-use set, names the holder of a `0xC00D3704` when the
activity monitor shows one, and adds the other processes that the activity monitor shows.

### 6.8 Controls

- Exposure and focus: `IAMCameraControl::GetRange`, `Get`, `Set` with `CameraControl_Exposure` and
  `CameraControl_Focus`. Gain, white balance, power line frequency: `IAMVideoProcAmp` with
  `VideoProcAmp_Gain`, `VideoProcAmp_WhiteBalance`, `VideoProcAmp_PowerLineFrequency`. Where the
  `IAM` interface rejects a control, use `IKsControl::KsProperty` with `KSPROPERTY_TYPE_GET` and
  `KSPROPERTY_TYPE_SET` [proto mf.py `read_ctl`, `set_ctl`].
- Flags: `CameraControl_Flags_Auto` (1) and `CameraControl_Flags_Manual` (2) [proto mf.py
  `apply_set`].
- One bounded call does read before, set, read back [proto mf.py `apply_set`]. Measured: 194 control
  sets returned `S_OK` in 1.0 to 3.0 ms and read back correctly
  [M `research/usb_cameras/docs/startup_rate_check_20261119.md`].
- After a control call times out, the source does not touch the interfaces again [proto mf.py
  `run_controls`]. The camera fails (section 6.6).

### 6.9 Close order

This is the order of the prototype [proto mf.py `close_session`]. Each step is bounded. A step that
does not return stops the close there, and section 6.6 applies:

1. Stop issuing reads. Wait for a `ReadSample` issue that is in progress (bounded, waits of 1 ms).
2. `IMFSourceReader::Flush(MF_SOURCE_READER_ALL_STREAMS)`, then wait for `OnFlush`.
3. Release the reader.
4. Release `IAMCameraControl`, `IAMVideoProcAmp` and `IKsControl`.
5. `IMFMediaSource::Shutdown`.
6. `IMFActivate::ShutdownObject`.

Between step 1 and step 2, the source restores the controls ([`unix-capture.md`](unix-capture.md) 4.7): it sets each changed control
back to its value and flags from before the open, and reads it back. The restore is on by default. A
failed restore is recorded (`restore_ok`, `restore_failed`), and the close goes on (T-UNX-78).

Measured: stop to released took 272 to 1,122 ms on the four test cameras
[M `research/usb_cameras/docs/windows_results_20261113.md` §2.1].

## 7. Detection, `camera_id` and modes

### 7.1 Detection on Windows [D11]

- In step 3a, `detect_available_cameras` on Windows uses Media Foundation (6.2 step 1), not
  `cv2_enumerate_cameras` [D11].
- For each device, it activates the source and lists the native types (6.3 step 1) to fill
  `supported_modes`, then closes in the order of 6.9.
- These calls are bounded. Detection runs in a short-lived child process. The child returns the result
  to the main process and ends itself hard after a hang, so that a hung camera cannot block the main
  process [agent 17].
- `CameraDeviceInfo` keeps its fields. `index` is the enumeration index (for display only [D12]),
  `name` the friendly name, `path` the symbolic link, `vendor_id` and `product_id` from the link [proto
  parse.py `parse_usb_ids`].
- A detection result in which two cameras have the same `camera_id` is refused, as the code does
  today [D13].
- `path` is the link as the OS gives it [W6]. `modes_read` is true when detection read the native
  mode list [agent 80].
- Detection marks a camera virtual (`virtual: true`) when its friendly name contains "virtual", on
  each OS, or, on Windows, when its link starts with `\\?\root#` (a root-enumerated device with no
  hardware bus, for example an NDI camera) or `\\?\swd#vcamdevapi#` (the virtual camera API of
  Windows 11). Each other link stays real. A request that names a virtual camera gets HTTP 422 [W5]
  ([`camera-requests.md`](camera-requests.md) 3.5, G9 of [ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md)).
- `usb_link` is the speed of the USB link now ([`camera-requests.md`](camera-requests.md) 3.2). The module
  `skellycam/core/device_detection/usb_connection.py` is ported from `sfn26`
  ([ADR-EQY4](../decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md)). Today
  `_add_usb_links` of `detect_cameras_devices.py` calls it after the detection child returns, with no
  time limit, also for a virtual camera. [`camera-requests.md`](camera-requests.md) 3.4 moves the lookup into the detection child, bounded at 1 s for each camera,
  and runs no lookup for a virtual camera. The UI label is built in step 5 (L1).
- The main process keeps the last detection result, by `camera_id`, for the whole-request check of
  8.3 and 7.5 [U17]. When that result does not hold each selected camera of a request, the apply
  request runs the detection first [agent 79]. That detection takes the detection lock and skips the held
  cameras, as the rescans do (7.6 item 19) [U Q1158].
- The automatic rescan after a device notification reads the modes only of the cameras that this result
  does not hold (7.6 item 6) [U Q1060].

### 7.2 `camera_id` [D11]

- `camera_id` uses the same hash function as today (`CameraDeviceInfo.camera_id`: SHA-256, the first 2
  bytes as 4 hex digits) of the Media Foundation symbolic link [D11].
- The input is the symbolic link in lower case [agent 13]. The prototype matches links without case
  [proto mf.py `open_session`]. Only the hash input is in lower case; `path` keeps the case of the OS
  [W6].
- Every Windows camera gets a new ID one time [D11].

### 7.3 `supported_modes` (3a) [D14]

`CameraDeviceInfo.supported_modes` has the shape of upstream `sfn26` (`CaptureMode` in
`detect_cameras_devices.py`):

```json
"supported_modes": [
  {"width": 1920, "height": 1080, "framerates": [30.0]},
  {"width": 1280, "height": 720, "framerates": [30.0, 60.0]},
  {"width": 640, "height": 480, "framerates": [29.97, 30.0]}
]
```

Rules [D14]:

- MJPG modes only. One entry for each size.
- Sizes by area, largest first; for equal areas, by width, largest first.
- Rates ascending. Duplicates merged after rounding.
- A rate is `fps_num / fps_den`, rounded to 2 decimal places [agent 18]. Thus 30.00003 reports as 30
  and 29.97 stays 29.97. JSON writes 30 as `30.0`. It is the same number for a JSON reader.
- Rates below 29.97 fps are left out. A size with no rate left is left out [U11]. A size below the size
  floor is left out too (640 wide and 360 high, 22.2 [U Q887, Q888]).
- A camera whose mode list cannot be read has `supported_modes = []`, as on `sfn26`.

### 7.4 Full mode list (3c) [D14]

In step 3c, `CameraDeviceInfo` gets a second field, `capture_modes` [agent 19]. Each item has the
fields of `CameraMode` [ring 9] plus the rounded rate:

```json
"capture_modes": [
  {"width": 1280, "height": 720, "fps_num": 30, "fps_den": 1, "framerate": 30.0,
   "format": "MJPG", "uncompressed": false, "selectable": true, "reason": null},
  {"width": 1280, "height": 720, "fps_num": 10, "fps_den": 1, "framerate": 10.0,
   "format": "YUY2", "uncompressed": true, "selectable": false, "reason": "below 30 fps"},
  {"width": 1280, "height": 720, "fps_num": 30, "fps_den": 1, "framerate": 30.0,
   "format": "H264", "uncompressed": false, "selectable": false, "reason": "never opened"}
]
```

- MJPG, YUY2 and NV12 modes are listed. A size and rate in MJPG and YUY2 is listed two times [ring 9].
- YUY2, NV12 and RAW have `uncompressed: true` [ring 9].
- H.264 and RAW modes are listed with `selectable: false`. They are never opened [ring 9, D4, U8].
  `supported_modes` of 3a stays MJPG only.
- An NV12 type that comes immediately before an MJPG type of the same size and rate is left out: Media
  Foundation made it from the MJPG type [proto parse.py `flag_types`] [agent 19] [NV for cameras
  other than the four test cameras].
- Order: sizes as in 7.3, rates ascending, and for one size and rate MJPG first ("JPEG preferred")
  [D14] [agent 19].
- A mode of a size below the size floor (22.2 [U Q887, Q888]) is listed with `selectable: false` and the
  reason "below 640x360" [YQN1 2]. A mode below 29.97 fps is listed with `selectable: false` and the reason "below 30 fps" [U11]
  [agent 53]. The field `reason` is null for a selectable mode. H.264 and RAW modes have
  the reason "never opened" [agent 53].
- `supported_modes` stays as in 7.3.

### 7.5 Mode choice, auto rate, group rate

- **Mode choice** [D15]: exactly the requested size, in the requested format (MJPG unless 3b [D19]), at
  the rate nearest to the request within 0.5 fps. Of two equally near rates, the first in the native
  list wins [proto parse.py `select_native_type`]. No such mode: the camera fails, stage `set mode`,
  with a message that lists its modes in the form of 7.3.
- **Size floor** [U Q887, Q888]: skellycam does not offer a mode below 640 wide and 360 high either.
  The rules of the size floor are in 22.2. A camera whose every mode is below a floor is not usable
  (22.2).
- **Floor of 30 fps** [U11]: skellycam does not offer a mode below 30 fps. A mode at 29.97 fps counts
  as 30: the floor is 30000/1001 fps.
  - The floor applies to the exact rate of the chosen mode (`fps_num / fps_den`, before rounding for
    display), not to the requested number [agent 58].
  - A request of -1 or 0 is "auto". The floor never refuses it.
  - A request between 29.47 and 29.97 fps follows D15 (the nearest mode within 0.5 fps). It is
    accepted when the chosen mode is at the floor or above.
  - A request whose nearest mode is below the floor is refused. A request more than 0.5 fps below the
    floor can never choose a mode at the floor. The whole-request check refuses it on each source
    (HTTP 422) [agent 55].
  - Where each case is decided [agent 58]: in the whole-request check (HTTP 422) when the
    detection data already shows that the camera has no mode at the floor or above at that size, or
    that the nearest mode is below the floor; else at the open, stage `set mode`. A camera with
    `modes_read` and an empty `supported_modes` has no mode at the floor [agent 80]. The reason is "no
    mode at 30 fps or more" in both cases [U11].
- **Auto rate** [D16]: a requested rate of -1 or 0 means 30 fps if the camera has 30 in MJPG at the
  requested size, else the highest rate that it has there. No region rule. Only the modes at the
  floor or above count [U11]. Because 29.97 counts as 30, a camera with 29.97 and 60 but no 30 at
  the size gets 29.97 [agent 57]. The UI does not send the auto rate. It writes one rate, 30 or 60, to
  each camera ([`camera-requests.md`](camera-requests.md) 2.2). The API keeps -1 and 0 for other consumers.
- **Fall back to 30 fps**: a request whose group rate is 60 fps falls back to the configs from before
  the request, one time, when a selected camera fails at `set mode` or `rate check`, or when a camera
  in `AUTO` finds no exposure that keeps 60 fps or fails the check after its search
  ([`camera-requests.md`](camera-requests.md) 2.4).
- **Stored rate** [D17]: the config stores the mode rate, so -1 becomes the real rate.
- **Tolerance** [D17]: frame rates compare with a relative tolerance of 0.0001
  (`math.isclose(a, b, rel_tol=1e-4)`).
- **One rate per group** [D18]: while the gate exists, all cameras of a group must have the same mode
  rate. The rule compares mode rates, not measured rates. A request for a group with different mode
  rates is refused as a whole, and no camera is opened [U7].
- The rule runs in the whole-request check (8.3), before any open, on each source [U7, U10]
  [agent 20].
- Media Foundation: the check compares the mode rates that 7.5 gives from the detection data. For
  MJPG it uses `supported_modes`. For a YUY2 or NV12 request of 3b, it uses the full native type list
  that detection keeps: the list that 3c publishes as `capture_modes` [agent 20]. From step 3b, it uses
  `capture_modes` for an MJPG request too, when detection has that list, so that the raw-mode open of
  22.2 applies [N72V 3].
- OpenCV: the check compares the requested rates. They must be all equal (with the tolerance of D17)
  or all auto [agent 56]. On Windows during the build, the check uses the Media Foundation
  detection data for both sources [agent 56].
- After the open, OpenCV can report different real rates for the cameras. That gives a warning only.
  It is not a refusal, and no camera is closed [agent 56]. The warning is a log record at WARNING and
  an item of the kind `mixed_rate` in the `warnings` list of the apply response [W3]. Linux and macOS behaviour is not
  tested until phase 0 [D46].
- **Rate class 30** [U15]: the one-rate rule treats 30000/1001 (29.97) and 30/1 (30) as one rate
  class. This is the exception to the tolerance of 0.0001 of D17 for D18. Each other difference is
  still refused, for example 30 with 60, or 29.97 with 60. The rate check of each camera uses its own
  mode rate [U15].
- A group that mixes the two rates of the class is allowed, with a warning [U15]:
  - Under the gate, the group runs at the lower rate: 29.97 rounds per second. A camera at the higher
    rate delivers one frame more than the gate takes about every `1 / (r_high - r_low)` seconds.
    That frame is replaced, counted in `replaced_count` and in the gaps of `source_frame_number`
    (D27), and missing from the recording. No frame is repeated, because the gate waits for the next
    frame.
  - The interval uses the exact mode rates (`fps_num / fps_den`). For 30000/1001 and 30/1 it is
    1001/30 s = 33.4 s. The text gives it in whole seconds [agent 63].
  - The text has this form, with camera IDs: "Cameras a1b2 and c3d4 run at 29.97 fps, cameras e5f6
    and a7b8 at 30 fps. The group runs at 29.97 fps. Cameras e5f6 and a7b8 skip one frame about
    every 33 s; each skipped frame is counted and is missing from the recording." [U15]
  - The warning goes into the `warnings` list of the response of the apply request and into the
    log, in the form of 11.3, with the kind `mixed_rate` [U15] [agent 63].
- On a running group, the rule is part of the check of the whole request (8.3) [U10]. Example: three
  cameras run at 30 fps, and a request asks one of them for 60. The one-rate rule refuses the
  request, and all three cameras keep running at 30 [U10].
- **H.264** [D4]: never chosen and never opened.

### 7.6 Device notifications: a rescan when a camera arrives or leaves

Marks of this section: **[U Qn]** is answer Qn of the user of 2026-12-01
([ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)).
**[13D4 n]** is item n of [ADR-13D4](../decisions/entries/13D4-choices-of-the-hot-plug-lane.md), a choice of
the agent that the user did not decide (proposed). **[U Q1155]**, **[U Q1156]**, **[U Q1158]** and **[U Q1159]**
to **[U Q1163]** are answers of the user of 2026-12-03 ([ADR-BFP7](../decisions/entries/BFP7-decisions-of-the-user-on-the-hung-camera.md)).
**[U Q1166]** is an answer of the user of 2026-12-03 ([ADR-DSD9](../decisions/entries/DSD9-decision-of-the-user-camera-changes-wait-for-a-detection.md)).
**[U Q1165]** is an answer of the user of 2026-12-03 ([ADR-7NM0](../decisions/entries/7NM0-decision-of-the-user-on-detect-and-open-cameras.md)).
**[K9S3 n]** is item n of [ADR-K9S3](../decisions/entries/K9S3-choices-of-the-hung-camera-design-lane.md), a
choice of the agent that the user did not decide (proposed). The UI side is in
[`camera-requests.md`](camera-requests.md) 1.8 ("Automatic rescan").

Rules of the user:

- On Windows, the server learns that a camera is plugged in or out through `CM_Register_Notification`.
  No periodic check of the device list runs [U Q1064] (it replaces the check each 2 s of Q1059).
- When the registration fails at the start, the server logs it, and Detect is the only way to rescan
  [U Q1064].
- An automatic rescan reads the modes only of a camera that was plugged in. Detect keeps the full scan of
  7.1 [U Q1060].
- On Linux and macOS this section adds nothing: the feature is absent there, and Detect stays the only way
  to rescan (Q1059 put Linux and macOS later).

Rules of this spec:

1. The module `skellycam/core/device_detection/device_notifications.py` has the class
   `DeviceNotifier(on_change, *, api=None, debounce_s=DEBOUNCE_S)`. `api` is an object with the two
   functions `CM_Register_Notification` and `CM_Unregister_Notification`. With `api` None, `start` loads
   them from `cfgmgr32.dll` with `ctypes`. No new dependency comes. The tests give a fake `api` and call
   the callback directly, on each OS [13D4 1].
2. The filter: one registration, `CM_NOTIFY_FILTER` with `FilterType` `CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE`,
   `Flags` 0, `Reserved` 0 and the interface class `KSCATEGORY_VIDEO_CAMERA`
   `{E5323777-F976-4F5B-9B55-B94699C46E44}`. Each Media Foundation link of the four test cameras ends with
   that class [M `research/frame_ring_buffer/yuy2_range/results/*.json`]. The product reads that class in
   the link too (`create_cv2_video_capture.py`). `KSCATEGORY_CAPTURE` and `KSCATEGORY_VIDEO` are not
   registered: a camera driver registers its camera interface under `KSCATEGORY_VIDEO_CAMERA`, and the two
   others only for DirectShow [13D4 2].
3. The callback is small. It schedules one call on the event loop of the server (`loop.call_soon_threadsafe`)
   and returns `ERROR_SUCCESS` (0). It does not block, it never calls `CM_Unregister_Notification`, and it
   catches each exception. After `stop` starts, it does nothing [13D4 3]. It reads one fact of the event data:
   for the action `CM_NOTIFY_ACTION_DEVICEINTERFACEREMOVAL` (1) with `FilterType` 0, it copies
   `u.DeviceInterface.SymbolicLink` in lower case and gives it with the call. The link starts at byte 24 of
   `EventData` (after `FilterType`, `Reserved` and `ClassGuid`). The copy reads at most
   `(EventDataSize - 24) // 2` characters and stops at the first null character. Each other action, a null
   `EventData`, another `FilterType`, an `EventDataSize` below 26, or a link with no null character inside that
   size gives no link, and the call still counts as a change (item 18) [K9S3 3].
4. On the event loop, each notification starts the quiet time of `DEBOUNCE_S` (1.0 s) again. When the quiet
   time ends, `on_change(removed)` runs one time, with the set of the links of item 3 since the last call.
   Thus a burst (one camera with more than one interface, or a removal and an arrival of one re-plug) gives
   one rescan [13D4 4], and the removal of that re-plug is not lost [K9S3 3].
5. The signal is a state, not an event. `on_change` is `CameraGroupManager.device_changed`: it adds 1 to
   `device_changes`, and it applies the release of item 18 to each removed link. `detected_changes` is the value
   of `device_changes` at the start of the last detection that succeeded (of Detect or of the rescan; the
   detection inside an apply request does not count); it is null before the first one. `to_state_dict()` holds
   both, so the `app_state` message of each websocket carries them. When they differ, a camera came or went since the last detection: a UI that connects later, or after a
   lost connection, sees that and rescans ([`camera-requests.md`](camera-requests.md) 1.8). At a notification
   the server opens, closes and detects no camera [13D4 5].
6. `POST /camera/detect?new_only=true`: the detection takes the last detection result of 7.1 as `known`. A
   camera whose link (in lower case) is in `known` with `modes_read` true, and whose USB link now
   (`usb_link(path)`) is the `usb_link` recorded at that read, keeps `supported_modes`, `capture_modes` and
   `modes_read` of `known`, and its device is not activated. Each other camera is read as in 7.1, except the
   cameras of item 13. With no flag, the full scan of 7.1 runs [U Q1060]. The result replaces the last
   detection result, as for Detect [13D4 6]. The USB link check matters because the link of a camera with a
   USB serial number is the same on each port: a camera moved from a USB 3 port to a USB 2 port (also inside
   the quiet time) has other modes. Other facts can change across a re-plug of one link and are not checked: a
   firmware update can change the mode list, and only Detect reads it again. The number and the name come from
   the enumeration at each detection [13D4 15].
7. Start and stop: the lifespan of the app starts the registration after the start-up, before it serves,
   and stops it first at the shutdown, before the close of the camera groups, also when the lifespan ends with
   an exception (`try`/`finally`). `stop` sets the stop flag, cancels a quiet time that runs, then calls
   `CM_Unregister_Notification` one time, on the thread of the event loop, never in the callback. The `ctypes`
   callback object stays referenced from the registration until `CM_Unregister_Notification` returns. A second
   `stop` finds no handle and does nothing. No Python thread is made [13D4 7].
8. Failure: when `cfgmgr32.dll` or a function cannot load, or `CM_Register_Notification` returns a code other
   than `CR_SUCCESS` (0), the feature is off for the run: one log line at WARNING, "Device notifications
   are off (<reason>): use Detect to find a camera that is plugged in or out.", and no retry. The server
   runs on [U Q1064] [13D4 8].
9. Off Windows, `start` registers nothing, loads nothing, writes no WARNING line and returns false [13D4 9].
10. A camera that is open and is unplugged: the server does nothing more than for an arrival. The camera
    process finds the removal itself (6.7, "device removed"; 9.5, the stall watch) and goes `dead`. The UI
    rescan then closes it, as a Detect does (Q1079 of
    [ADR-0YV1](../decisions/entries/0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md)) [13D4 10].
11. A camera that is plugged in again is the camera of its link (7.2): the same link gives the same
    `camera_id`. The link holds the device instance ID. A USB device with a serial number keeps one instance
    ID on each port; with no serial number, the PnP manager adds information about the parent, so the ID
    depends on the port (`IRP_MN_QUERY_ID`, below) [13D4 11] [NV on the test cameras]. A `dead` camera that is
    plugged in again with the same link is the case of 8.3: its row went at the rescan that closed it, so it
    comes back as a new row, unticked while cameras are open; a tick does not open it while the group lives,
    because the group holds it in `removed_failed` (the answer names it in `camera_not_retried`); only "Update
    Cameras" (`retry_camera_ids`) opens it [U Q1078]; after Close All and Connect it is a plain new open (11.3,
    [ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md), proposed) (T-CAP-183, T-REQ-145).
12. One detection at a time: the endpoint takes `detect_lock` of the manager for each detection. A
    `new_only` request that finds `detected_changes` equal to `device_changes` (another client started a
    detection for this change) runs no detection and answers the last detection result. Thus two UIs that see
    one change send two requests, and one detection runs: the second request waits for the first and gets its
    result. A detection that fails puts `detected_changes` back to its value before [13D4 12].
    Each path that can read the modes of a camera takes `detect_lock` for its detection: Detect, the rescan and the
    detection of an apply request (item 19). One rule for each path [U Q1158]. The rules that keep the lock free
    of a deadlock [K9S3 7]:
    - A path holds the lock only for its detection passes and the write of the stored result, of
      `hung_camera_ids`, of `released_camera_ids` and of `opening_camera_ids` (item 17). An apply request takes it
      also when it needs no detection [U Q1166]. It never holds it while a camera opens or closes, while a
      take starts or stops, or while it waits for `creating`, `request_runs` or a group close. An apply request
      sets its own `request_runs` or `creating` before it waits for the lock (item 19); a detection never waits
      for these flags, so this makes no cycle.
    - No path waits for the lock while it holds another lock or flag that a detection waits for. A detection
      waits for nothing but the lock and its child.
    - A record start, a record stop, a close and an exposure search never take the lock and never wait for it.
    - A `new_only` request checks for a recording again after it gets the lock (item 15): a take can start
      while the request waits for the lock.
    - The device list of the check after a failed start (`detect_available_cameras(modes=False)`) activates no
      camera, so it takes no lock. Certify runs its own detection in its own run and is not in this rule.
13. Hardware safety: a `new_only` rescan does not activate a camera that this server session holds
    (`held_camera_ids()`): each camera of a group, also an open one (whether a mode read of an open camera
    disturbs its stream is not known [NV], so it is not read), a camera in `removed_failed` of a group, a camera
    of `closed_failures`, a camera whose mode read hung (`hung_camera_ids`, item 16), a hung camera after a
    replug (`released_camera_ids`, item 18), and a camera that an apply opens now (`opening_camera_ids`, item 17).
    A held camera whose stored modes pass
    item 6 keeps them, because a copy activates nothing: a `failed` camera that stays plugged in keeps its
    60 fps modes, so the rate choice of 2.5 of `camera-requests.md` does not drop the group to 30 fps. A held
    camera with no such modes is listed with `modes_read` false and `needs_detect` true. Its modes are read only
    by a Detect or by "Update Cameras", and never while it is in `hung_camera_ids` (items 17, 19). The
    detection of an apply request uses the same hold (item 19) [U Q1158]. Thus a wedged Kiyo Pro that drops off
    USB and comes back (its row and its stored modes went at the rescan that closed it) is not activated with no
    action of the user [13D4 13]. Items 16 to 19 keep this sentence true for a camera whose mode read hung: a
    replug or a drop-off by itself only moves it into the hold of this item, and only an act of the user (a
    Detect or a tick) reads it [U Q1161].
14. A new camera whose mode read fails in a `new_only` rescan: the same request reads it one more time after
    `RETRY_AFTER_S` (2 s), with the result of the first pass as `known`, so only the cameras that still have no
    modes are read. One retry for each request, never more; no timer stays. If the second read also fails, the
    camera has `needs_detect` true, and its row says that Detect is needed (`camera-requests.md` 1.8)
    [13D4 14].
15. During a recording, `POST /camera/detect?new_only=true` answers HTTP 409 "A recording runs: the rescan
    waits until it ends" (Q1062). The UI already waits; this rule keeps another client, or a UI with a late
    state, from reading modes during a take. The check runs before the request waits for `detect_lock` and again
    after it gets it [K9S3 7]. Detect with no flag is not changed [13D4 16].
16. A camera whose mode read hung: when a detection ends because its child hung or ended (a bounded call of 6.6
    passed its limit, the child gave no answer and was ended, or it crashed), the camera that the child was
    reading goes into `hung_camera_ids` of the manager. It stays there until a replug (item 18) or the end of the
    server process. The child names the link in its `alive` message before each mode read. An ordinary read
    error is not a hang [13D4 19].
    The same request then runs one more pass, with that camera in the hold, and answers HTTP 200, so the other
    cameras that came at the same moment are in the list at once [U Q1155]. The same rule applies to a first hang
    in a Detect (item 17) [U Q1163] and in the detection of an apply request (item 19) [K9S3 4]. The order in one
    request [K9S3 3]: the hung camera goes into `hung_camera_ids` first; then the release by the device list of
    item 18 applies to the list of the next pass. The bounds of one request [K9S3 2]: one more pass for a hang
    and one retry of item 14, never more. A second hang in the same request puts that camera in
    `hung_camera_ids` too, and the request answers HTTP 500 as a failed detection (item 12).
    The row of a camera in `hung_camera_ids` has `hung` true (a new field of `CameraDeviceInfo`, default false)
    [K9S3 1] and `modes_read` false. `needs_detect` is true in the answer of a rescan [U Q1155] and in the stored
    result that the detection of an apply request writes, and false in the answer of a Detect of the user (item
    17). While
    the camera is in `hung_camera_ids`, the UI shows the text of a hung camera in place of the `needs_detect`
    line [U Q1159] ([`camera-requests.md`](camera-requests.md) 1.8).
17. A Detect says whether a click of the user started it: the query flag `user_act`, default false [31CX 1].
    A Detect with `user_act` true (the Detect button, the menu) holds the cameras of `hung_camera_ids` and the open
    cameras [U Q1165]. It does not activate a camera that hung earlier in this server process. It lists that camera
    with `hung` true, `modes_read` false and `needs_detect` false (a Detect cannot read it), and it reads each other
    camera as in 7.1. It answers
    HTTP 200, with no wait on the hung camera [U Q1156]. A Detect does not release a camera of
    `hung_camera_ids`: only a replug, a drop-off by itself, or a new server process does (item 18) [U Q1156].
    A first hang in a Detect follows item 16 [U Q1163]. Each other held camera of item 13 is read by a Detect of
    the user, as before, also a camera of `released_camera_ids`.
    Open cameras: no detection reads a camera that is open [U Q1165]. The rest of this paragraph is the choice of
    the lane [31CX 6]. An open camera is a camera of a
    group whose status is not `failed` or `dead` (also one that starts), or a camera of `opening_camera_ids` of the
    manager. A `failed` or `dead` camera of a group is not open: a Detect of the user reads it (item 13). The Detect
    of the user passes the stored rows of the open cameras as `known` (no `known` when no camera is open), so the
    row of an open camera after a Detect is its stored row. An open camera with no stored modes is not read: its row
    has `modes_read` false and `needs_detect` false, because a Detect cannot read it while it is open; close it
    first. The rescan, the automatic Detect and the detection of an apply request hold each camera of a group
    already (items 13, 19). The hold of a pass is the state at the start of the pass: a camera that closes during
    the pass keeps its stored row in that pass, and the next detection reads it. An apply request (each camera
    change: a tick, an untick, an exposure, a mode) takes `detect_lock` also when it needs no detection, so it
    waits until a running Detect or rescan ends [U Q1166]. The supervisor estimates the longest wait at about 15
    to 20 s, when that detection meets a hung camera; this is an estimate, not a measurement. Under the lock it puts its selected cameras in
    `opening_camera_ids` until it ends (an exit of each kind). Thus no camera opens while a detection runs, and each
    later detection holds the cameras that the apply opens. An apply that waited for the lock checks the stored
    result under the lock, so it uses the result of the detection that it waited for. A fall back of 2.4
    ([`camera-requests.md`](camera-requests.md) 2.4a) never starts a camera of `hung_camera_ids` again: each
    group holds the set object of the manager, and the manager changes that set only in place (T-CAP-268). Inside an
    apply it opens only cameras of that apply, which are in `opening_camera_ids`. The fall back of the watch (2.4a
    item 5) takes no lock and adds nothing to `opening_camera_ids`, because it starts no camera process again
    ([ADR-15CJ](../decisions/entries/15CJ-decision-of-the-user-the-fall-back-watch-restarts-no-camera.md), Q1168 of the user): it
    only changes the settings of cameras whose process runs, and a camera that is not `failed` or `dead` is open,
    so each detection holds it during that change. A camera that is `failed` or `dead` when the watch fires stays
    as it is (T-CAP-267). A Detect with no `user_act` (the automatic Detect
    of a UI that finds an empty list: a reload, a second client) holds each camera of `held_camera_ids()` and
    passes the stored rows of those cameras as `known`: a held camera is not activated and keeps its stored modes,
    and each other camera is read as in 7.1. Thus a client that forgets the flag reads no held camera [U Q1161]
    [31CX 1]. Marks [31CX n] are items of [ADR-31CX](../decisions/entries/31CX-choices-of-the-first-build-review-of-the-hung-camera.md), proposed.
18. A replug only makes a hung camera eligible [U Q1161]. Windows cannot tell a replug from a camera that resets
    itself (a drop-off, a hub reset, a restart by a vendor tool), so both give the same result. The camera moves
    from `hung_camera_ids` to `released_camera_ids` of the manager when one of these shows that it was unplugged
    [K9S3 3]:
    - a device notification of a removal (item 3) whose link (in lower case) gives its `camera_id` (7.2);
    - a detection of item 12 that succeeds and whose device list does not hold it.

    These release nothing: a detection that fails, a device list with `modes=False` (the check after a failed
    start), and a removal that comes before the camera is in `hung_camera_ids` (a removal during the hang
    itself; there is no memory of removals). A camera of `released_camera_ids` is held by item 13: a rescan or
    the detection of an apply request does not read it. It is listed with `needs_detect` true and the ordinary
    line of `needs_detect` (`modesNotRead`), not the text of a hung camera. Only an act of the user reads it: a
    Detect with `user_act` (item 17), or a tick that opens it (item 19) [U Q1161]. It leaves `released_camera_ids`
    when a Detect of the user reads its
    modes or an apply request attempts to open it (a failed open also removes it) [K9S3 3]. If it hangs again, it
    goes back into `hung_camera_ids`. A new server
    process starts with both sets empty. Thus each hang read of a camera in one server process follows an act of
    the user, or is the first read of that camera. The removal link is `u.DeviceInterface.SymbolicLink` of the
    interface class of item 2; that it equals the Media Foundation link of the camera (case aside) is [NV] on
    the test cameras. The certify check `system:camera-links` ([`certify.md`](certify.md) 3.6.2) compares the
    present links of that class with the links of the detection; the fact stays [NV] until a report gives it
    [31CX 3]. When it is not equal, the device list still releases the camera at the next detection while
    it is unplugged.
19. The detection of an apply request (7.1, [agent 79]) [U Q1158]. It takes `detect_lock` (item 12; an apply takes
    it also with no detection, item 17), passes
    the stored result as `known` and `held_camera_ids()` as the hold, and follows the hang rule of item 16
    [K9S3 4]. Thus it reads only a camera that the stored result does not hold and that is not held. Its result
    replaces the stored result, as today. It does not change `detected_changes` (item 5). More rules:
    - A request that names a camera of `hung_camera_ids` with `use_this_camera` true does not open it, also
      when `retry_camera_ids` names it: an open activates the source and reads its native types (6.3), which
      is a mode read [U Q1160]. This includes a camera that hung in the detection of the same request. The
      camera stays closed with no process. The answer has a warning item of the kind `camera_hung` with the text
      "Camera <id> stopped responding when its modes were read: it stays closed. Unplug it and plug it in again,
      or restart SkellyCam." [K9S3 5]. The other cameras of the request open as usual. A request with no group
      that selects only hung cameras selects no camera: HTTP 422 (8.3) [K9S3 5]. No detection reads an open camera
      (item 17) [U Q1165], so an open camera never becomes hung. One path puts a camera in `hung_camera_ids` and in
      the configs of a group: a `failed` camera of a group that hangs in a Detect of the user. The request removes
      each hung camera before the group gets the request, so "Update Cameras" does not open it, and the fall back of
      2.4 leaves out each camera of `hung_camera_ids` (item 17) [31CX 6]. Q1078 ("Update Cameras" opens a
      `failed` or `dead` camera again, item 11) does not apply to a hung camera. A tick
      of a camera of `released_camera_ids` opens it, as an act of the user [U Q1161].
    - No mode is read during a take [U Q1162]. The order [K9S3 6]: for an existing group, the request runs the
      409 checks of the take and of `request_runs` and sets `request_runs` before it waits for `detect_lock`.
      These checks move out of the whole-request check (8.3, `_check_request`) to this step: that check refused
      when `request_runs` was set, so it would refuse each request that set the flag first. Three orders change
      [31CX 4]: the 409 checks come before the 422 content checks, `adopt_search_results` does not run for a
      request refused here, and the check of `closes` covers an existing group too. A record
      start refuses while `request_runs` is set (`_start_recording`), so no take can start while the request
      waits. With no group, `creating` is set before the wait, as today, and no take can run. The request puts
      the group (or the manager, for `creating`) into `flagged` in the same step that sets the flag, with no
      `await` between them. Thus the `finally` of `create_or_update_camera_group` clears the flag on each exit:
      a cancelled wait, a refusal, and an HTTP 500 after a second hang. A request refused here gets HTTP 409 with the text
      "A recording runs or starts: no change is possible" (D36) and runs no detection. The content checks of 8.3
      (HTTP 422) stay after the detection, because they need its data.
    - A close while the request waits for the lock [K9S3 6]: the request records `closes` before it waits, for a
      new group and for an existing group. If `closes` changed when its detection ends, it answers HTTP 409
      "The cameras were closed while the request ran. Send the request again." and opens no camera.

Evidence notes (read on learn.microsoft.com on 2026-12-02):

- `CM_Register_Notification(PCM_NOTIFY_FILTER pFilter, PVOID pContext, PCM_NOTIFY_CALLBACK pCallback,
  PHCMNOTIFICATION pNotifyContext)` returns `CR_SUCCESS` or a `CR_` error code. Minimum client: Windows 8.
  DLL: `CfgMgr32.dll`. The callback is `DWORD CALLBACK (HCMNOTIFICATION hNotify, PVOID Context,
  CM_NOTIFY_ACTION Action, PCM_NOTIFY_EVENT_DATA EventData, DWORD EventDataSize)`. It returns
  `ERROR_SUCCESS`, except `ERROR_CANCELLED` for a query remove, and no other value. "Be sure to handle Plug
  and Play device events as quickly as possible." A blocking operation goes to another thread. The function
  does not notify existing interfaces. A handle is closed with `CM_Unregister_Notification`.
  <https://learn.microsoft.com/en-us/windows/win32/api/cfgmgr32/nf-cfgmgr32-cm_register_notification>
- `CM_Unregister_Notification(HCMNOTIFICATION NotifyContext)`: "Do not call CM_Unregister_Notification from a
  notification callback. Doing so may cause a deadlock because CM_Unregister_Notification waits for pending
  callbacks to finish." Notifications can still come until it is called.
  <https://learn.microsoft.com/en-us/windows/win32/api/cfgmgr32/nf-cfgmgr32-cm_unregister_notification>
- `CM_NOTIFY_FILTER`: `cbSize`, `Flags`, `FilterType`, `Reserved` (set to 0), then a union of
  `DeviceInterface.ClassGuid` (a `GUID`), `DeviceHandle.hTarget` (a `HANDLE`) and
  `DeviceInstance.InstanceId[MAX_DEVICE_ID_LEN]` (`WCHAR`). For `CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE`,
  `ClassGuid` is the interface class.
  <https://learn.microsoft.com/en-us/windows/win32/api/cfgmgr32/ns-cfgmgr32-cm_notify_filter>
- `CM_NOTIFY_ACTION_DEVICEINTERFACEARRIVAL` is 0 (an interface of the filter is enabled), and
  `CM_NOTIFY_ACTION_DEVICEINTERFACEREMOVAL` is the next value, 1 (it is disabled).
  <https://learn.microsoft.com/en-us/windows/win32/api/cfgmgr32/ne-cfgmgr32-cm_notify_action>
- `MAX_DEVICE_ID_LEN` is 200 in `cfgmgr32.h`, and an instance ID with no unique ID of the bus gets the
  information of the parent. <https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/irp-mn-query-id>
- `KSCATEGORY_VIDEO_CAMERA` is `{E5323777-F976-4f5b-9B55-B94699C46E44}`.
  <https://learn.microsoft.com/en-us/windows-hardware/drivers/install/kscategory-video-camera>. A camera
  driver registers under `KSCATEGORY_VIDEO_CAMERA` "so it can be enumerated", and under `KSCATEGORY_VIDEO`
  (`{6994AD05-93EF-11D0-A3CC-00A0C9223196}`) and `KSCATEGORY_CAPTURE` (`{65E8773D-8F56-11D0-A3B9-00A0C9223196}`)
  for DirectShow applications.
  <https://learn.microsoft.com/en-us/windows-hardware/drivers/stream/frame-server-custom-media-source>
- The registration takes no window handle (the signature above), unlike `RegisterDeviceNotification`.
- `CM_NOTIFY_EVENT_DATA` (read on 2026-12-03): `FilterType`, `Reserved`, then a union. For
  `CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE`, `u.DeviceInterface` holds `ClassGuid` and `SymbolicLink`, "the symbolic
  link path of the device interface to which the notification event data pertains" (item 3).
  <https://learn.microsoft.com/en-us/windows/win32/api/cfgmgr32/ns-cfgmgr32-cm_notify_event_data>
- [NV] Not stated on these pages: the thread of the callback (a thread of the system thread pool), the
  numeric values of `CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE` (0) and of `CR_SUCCESS` (0) (the page of
  `CM_NOTIFY_FILTER_TYPE` gave 404), the delivery of a notification to a console process with no message
  loop, and the behaviour in a PyInstaller build (`cfgmgr32.dll` is a system DLL, not bundled). T-CAP-198
  checks the registration and its codes in a console process; the manual plug check of the user checks the
  delivery. [NV] The category that `MFEnumDeviceSources` enumerates is not named on its pages; the links of
  the test cameras show `KSCATEGORY_VIDEO_CAMERA`.

## 8. Camera states

### 8.1 States

| State | Meaning | Preview | In the gate |
|---|---|---|---|
| `starting` | Open, mode, stream start, first frame, controls, read-back, warm-up, rate check [D20, D21, D22]. Also after "apply again" and after a resolution or rate change [D23, D31]. A camera in `AUTO` has no rate check here ([`camera-requests.md`](camera-requests.md) 1.3b). | no | no |
| `waiting` | Warm-up done and rate check passed (a camera in `AUTO`: warm-up done). The camera waits paused for the other selected cameras [D21] [agent 51]. | no | no |
| `adjusting` | The exposure search runs on the open stream: at an open of a camera in `AUTO`, after a change of the rate, or on request ([`camera-requests.md`](camera-requests.md) 1.2, 1.4). | yes | yes |
| `failed` | The start failed: cannot open, in use, no mode, not ready in 15 s, rate check failed [D23]; or the writer of the recorder stayed stuck past its limit (disk stall) [C6]. The camera is closed. | no | no |
| `checking` | The rate check after a live control change runs [D32, D33]. | yes | yes |
| `too_slow` | The rate check after a live change failed [D32]. The camera stays open. | yes | yes |
| `ready` | Open, checked, no recording. | yes | yes |
| `recording` | Recording runs. | yes | yes |
| `dead` | Device removed, or 2 s without a frame [D38]. The camera is closed. | no | no |

### 8.2 Transitions

| From | Event | To |
|---|---|---|
| (none) | group apply | `starting` |
| `starting` | a start failure (section 9, 10.1), also no first frame in 5 s (6.4) | `failed`; the close runs with its bounded steps |
| `starting` | device removed; 2 s without a frame after the first frame | `failed`, with the current stage [agent 23] |
| `starting` | a bounded call times out (a hang) | `failed`; the process ends hard (6.6) |
| `starting` | warm-up done and rate check passed | `waiting` [agent 51] |
| `waiting` (a camera in `MANUAL`) | no selected camera is in `starting` | `ready` [D21] |
| `waiting` (a camera in `AUTO`) | no selected camera is in `starting` | `adjusting` ([`camera-requests.md`](camera-requests.md) 1.3b) |
| `ready`, `too_slow`, `checking` | the button "Auto-set exposure", "Search again", or a change of the mode from `MANUAL` to `AUTO` | `adjusting` |
| `adjusting` | the search ended (with its result, or with the old setting after a failure) | `checking` |
| `failed` at 60 fps (stage `set mode` or `rate check`) | the fall back of [`camera-requests.md`](camera-requests.md) 2.4 | `starting` at 30 fps |
| `adjusting`, `checking` or `too_slow` at 60 fps (a camera in `AUTO` whose search keeps no value, or whose check after its search fails) | the fall back of [`camera-requests.md`](camera-requests.md) 2.4 | `starting` at 30 fps |
| `ready`, `too_slow`, `checking` | live change of exposure, gain or focus [D31] | `checking` |
| `checking` | rate check passed | `ready` |
| `checking` | rate check failed | `too_slow` [D32] |
| `ready`, `too_slow`, `checking` | change of resolution or rate [D31] | `starting` (only this camera) |
| `ready`, `too_slow`, `checking` | a live control change fails without a hang | the same state: the camera keeps running with its earlier values; the response reports the failed change [U14] |
| `failed`, `dead` | "apply again": the request names the camera in `retry_camera_ids`, with the same config or a changed config (8.3) | `starting` (only this camera) [D23] [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md) |
| `ready` | recording starts | `recording` |
| `recording` | recording stops | `ready` |
| `recording` | camera slows down | `recording`, with a warning [D39] |
| `recording` | the take ends because of a disk stall or a write error of any camera, and this camera's writer finished | `ready` [C5, C6] |
| `recording` | this camera's writer is stuck past the limit of [`recorder.md`](recorder.md) 5.3 | `failed`, stage `recording`, reason "disk stall"; the main process ends the process [C6] |
| `waiting`, `adjusting`, `checking`, `too_slow`, `ready`, `recording` | device removed; 2 s without a frame | `dead` [D38] |
| `waiting`, `adjusting`, `checking`, `too_slow`, `ready`, `recording` | a bounded call times out (a hang) | `dead`, stage `streaming`; the process ends hard (6.6) [agent 60]; a hung control call is on the control thread, so the loop does not stop before the hard end [U16] |
| `starting`, `waiting`, `adjusting`, `failed`, `checking`, `too_slow`, `ready`, `dead` | unselect | removed from the group; an open camera is closed [D23] [agent 24] |

skellycam never moves a camera from `failed` or `dead` to `starting` by itself [D23]. A failed camera
records its diagnostics, is marked, and is never revived (Kiyo Pro wedge rule) [D23].

The camera process of a camera that fails at start reports the failure, closes the camera and ends.
The process of a camera that dies while no recording runs reports, closes the source with the bounded
steps of 6.9 and ends. During a recording, it first writes placeholders to the end of the recording
and ends its camera writer ([`recorder.md`](recorder.md) 7.3) [D38, M1]. After a hang, the process ends at once [R4]. "Apply again" starts a new camera process [agent 22].

A camera that dies while no recording runs is treated as a `failed` camera [U6].

### 8.3 What each state allows

| State | Start a recording | A changed config in an apply request | The same config in an apply request | Unselect |
|---|---|---|---|---|
| `starting` | blocked [agent 25] | refused [agent 45] | no effect [agent 45] | allowed |
| `waiting` | blocked [agent 25] | refused [agent 45] | no effect | allowed |
| `adjusting` | blocked | refused | no effect | allowed |
| `failed` | blocked [D23] | in `retry_camera_ids`: reopens only this camera with the new config [D23, D25] [agent 45]; else no effect | in `retry_camera_ids`: reopens only this camera [D23]; else no effect | allowed [D23] |
| `checking` | blocked [D33] | live change (restarts the check) [agent 27], or reopen for a resolution or rate | no effect | allowed |
| `too_slow` | blocked [D32] | live change, or reopen for a resolution or rate [D31, D32] | no effect | allowed |
| `ready` | allowed, when every selected camera is `ready` | live change, or reopen for a resolution or rate [D31] | no effect | allowed |
| `recording` | (runs) | refused [D36] | refused [D36] | refused [D36] |
| `dead` | blocked [U6] | in `retry_camera_ids`: reopens only this camera with the new config [U6]; else no effect | in `retry_camera_ids`: reopens only this camera [U6]; else no effect | allowed |

- A recording starts only when every selected camera is `ready` [D23, D32, D33] [agent 25].
- HTTP codes, one rule [agent 25]: 422 for a request that is not valid by its content (mixed rates, a
  rate below the floor, an unknown size or control); 409 for a valid request that the current state
  does not allow (recording, checking, starting). The detail names each camera that blocks and why.
- "Apply again" is a new request to `/camera/group/apply` that names the camera in its list
  `retry_camera_ids` (a list of camera IDs; empty by default). For a camera in `failed` or `dead`, the
  request can carry the same config or a changed config: rate, resolution, exposure or other
  controls. It reopens only that camera, with the config of the request [D23, D25]. The other cameras
  keep their process, rings and preview [D23]. A live settings change never restarts a camera (a
  decision of the user of 2026-11-21): a request that names a `failed` or `dead` camera (or a camera
  whose process ended) but not in `retry_camera_ids` leaves it as it is, with its process and its
  failure. Its stored config takes only the `framerate` of the request, so that the group keeps one
  rate. The answer names each such camera: its failure is in `camera_failures`, and one warning
  `camera_not_retried` (`camera_ids`, and the text `Camera <id> failed and did not open again: name it
  in retry_camera_ids to open it again`) lists them. Such a camera does not start the fall back of
  [req 2.4] and gets no `start_failure` text. The field `carry_failures` of a request that makes a group keeps
  the failed cameras of the last closed group failed (11.3). An ID in `retry_camera_ids` that is unknown, that is not
  `failed` or `dead`, or that is not in `camera_configs` is ignored, with no 422. A camera that is not in the group, and a camera that the request selects again after
  an unselect, need no retry list [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md). One exception: a camera that was `failed` or `dead`
  when it was unselected comes back to the group in that state, with its failure and no new process,
  when a request selects it again without it in `retry_camera_ids`. The answer names it as a camera left
  alone (`camera_failures` and `camera_not_retried`). Thus an unselect and a select never reopen a
  wedged camera (8.2) [U Q1078] ([ADR-0YV1](../decisions/entries/0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md)). A camera that was never in the group joins through a spare place (11.3).
- For a camera in `ready`, `checking` or `too_slow`, a changed config is a live change or a reopen of
  that camera (11.2) [D31].
- "Unselect" is `use_this_camera: false` for the camera in a request to `/camera/group/apply`. The
  group closes the camera and removes it from the gate and from the record check [agent 24]. A later
  request that selects it again starts it again [agent 87].
- The main process first checks a request as a whole: the config values, the one-rate rule (7.5) and
  the states of this table. A camera of the group that the request does not name counts with its
  current config [agent 87]. A refused request gets 422 or 409 by the rule above. It changes
  nothing, also on a running group [U10].
- After the check, the main process applies the change of each camera on its own. A camera whose
  reopen-type change fails (a resolution or rate change, "apply again") becomes `failed`, and the
  other cameras are not touched [U10].
- A live control change (exposure, gain, focus) that fails without a hang leaves the camera running
  in its earlier state. The set call returned an error, or the read-back differs from the value that
  was set. The response reports the failed change for that camera. The camera does not become
  `failed` [U14]. A change that needs a reopen and fails still gives a `failed` camera [U10].

### 8.4 Status report [agent 21]

`CameraStatus.serialize()` (in `CameraState.status`) keeps its keys and adds:

```json
{
  "state": "too_slow",
  "failure": null,
  "mode": {"width": 1280, "height": 720, "fps_num": 30, "fps_den": 1, "format": "MJPG"},
  "measured_fps": 28.71,
  "warnings": [],
  "controls": {
    "exposure": {"present": true, "auto": false, "value": -6},
    "gain": {"present": true, "auto": false, "value": 0},
    "focus": {"present": true, "auto": true, "value": 30}
  }
}
```

- `failure` is null or the object of section 12.
- `measured_fps` is the result of the last rate check, or null. It is not rounded [U17].
- `replaced_count` is the count of the stop line of 5.2: the frames replaced since the first frame
  that the camera took in the gate. The camera process sets it at each taken frame and at the stop
  [W4].
- `state` is one of the states of 8.1.
- `controls` holds `exposure`, `gain` and `focus` from 3a, read only. skellycam sets gain and focus
  through the config from 3c [D30, D43] [agent 31].
- `warnings` holds the items of 11.3 for the recording that runs [agent 33].
- `exposure_search` is null or the result object of [`camera-requests.md`](camera-requests.md) 1.5. `warnings` also holds the items
  of the camera process (`add_light`, `exposure_search_failed`, `no_manual_exposure`) and the items of
  the main process (`rate_fallback`, `start_failure`, `exposure_clamped`). The owners, the storage and the lifetimes of
  these items are in [`camera-requests.md`](camera-requests.md) 1.5 [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md). The route `GET /camera/group/state` returns the same
  state as the `app_state` message of the websocket ([`camera-requests.md`](camera-requests.md) 1.5).
- `diagnostics` holds only the counter subset of [`unix-capture.md`](unix-capture.md) 4.2 item 2. The full dict of 4.6.2 goes to the
  main process as a message, not through the status. `failure` holds the failure code (section 12).
- The response of `/camera/group/apply` adds `camera_failures`: a dict from `camera_id` to the
  failure object of section 12 [agent 21].

## 9. Start-up

### 9.1 Order [D20]

1. Open (6.2).
2. Choose the mode (6.3).
3. Start the stream (6.4).
4. Wait for the first frame (6.4).
5. Set every control of the config (section 11). A camera in `AUTO` sets its held value as a manual
   value. Its exposure search runs after the warm-up, in the state `adjusting` ([`camera-requests.md`](camera-requests.md) 1.3b).
6. Read each control back. The config stores the read-back values, as today: the config comes from
   `extract_config_from_cv2_capture`, which reads the device [agent 44].
7. Count the warm-up frames (9.2).

Reason: on the C930e the gain read 6 before the stream started and 0 after it started [D20]
[M `research/usb_cameras/docs/startup_rate_check_20261119.md`].

### 9.2 Warm-up [D21]

- Each camera discards 90 warm-up frames [D21]. They do not go to the ring or the recorder.
- The loop takes each warm-up frame. The gate does not apply in `starting`.
- The warm-up counts the frames that the camera delivers (by `source_frame_number`), from the first
  frame after the controls are read back (9.1 step 6). A frame that the loop misses still counts.
  Thus the warm-up frames 6 to 90 of 10.1 are delivered frames [U17].
- In 3b, the range rule examines the discarded frames (section 13.3) [D21].

### 9.3 Ready limit [D21]

- Each camera must be ready within 15 s [D21]. The time counts from the start of the open (9.1 step 1)
  to the end of the rate check [agent 14].
- A camera that is not ready in time fails, stage `warm-up`, reason "not ready in 15 s"
  [agent 48].
- The shared loop in the camera process owns the 15 s timer. It checks the deadline between the steps
  of 9.1 and on each warm-up frame. A bounded call that runs at the deadline is not cut short. The
  camera fails when the call returns. If the call does not return, its own 5 s limit applies (6.6)
  [agent 14].
- For a camera in `AUTO`, the 15 s count from the open to the end of the warm-up. The exposure search
  has its own limit ([`camera-requests.md`](camera-requests.md) 1.3b).
- The first frame has its own 5 s limit (6.4). A camera that fails it has the stage `first frame`.
- The warm-up stays 90 frames, and the ready limit stays 15 s [D21]. With the floor of 29.97 fps
  (U11), 90 frames take about 3 s, so 15 s is ample.

### 9.4 Wait for the others [D21]

- Cameras wait paused until all are ready [D21]. The state of a camera that waits is `waiting` (8.1). "All" means every selected camera that has not
  failed [D23].
- A camera that waits keeps its stream. Its waiting place keeps the newest frame only.
- The pause of a record start is internal. The public pause route `PUT /camera/group/all/pause` (and
  the older `GET /camera/group/all/pause_unpause`) is removed ([ADR-V8RS](../decisions/entries/V8RS-pause-freezes-the-ui-display-only.md)). The pause of the UI is a display freeze and does not touch the cameras ([`camera-requests.md`](camera-requests.md) 1.3b).

### 9.5 Stall watch

- After the first frame, the loop compares `perf_counter_ns()` with the arrival time of the last
  delivered frame on each pass. `read_frame` waits at most until 2 s after the last arrival.
- The watch does not depend on the gate. A camera that waits at the gate still sees its frames arrive.
- 2 s without a frame: `dead` in an open state, `failed` in `starting` [D38] [agent 23].
- A started camera that fails is `dead` at once, before its files and its close [agent 82].
- The watch restarts after each wait of the loop in the recorder ([`recorder.md`](recorder.md) 5.2), and after each wait at the
  gate [agent 32]. This applies to each source, push and pull (E of [ADR-JMS0](../decisions/entries/JMS0-review-decisions.md), 2026-11-20).
- The main process also watches each camera ([`unix-capture.md`](unix-capture.md) 4.10) [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md): the shared loop adds one to the
  shared counter `alive_count` at each loop pass, for each source (OpenCV and Media Foundation
  alike). A camera in `waiting`, `adjusting`, `checking`, `too_slow` or `ready` (also with a
  recording) whose counter did not change for 2.5 s (the limit of 2 s plus a head start of 0.5 s for the rule of
  this section), with its process alive, no failure reported, no
  pause (`should_pause`) and no close started, is removed from the gate, marked `dead` with the code
  `stalled`, and its process ends. When frames stop, the rule of this section decides: it ends the read 2 s after
  the last arrival, and the watch counts from a later point and waits the head start past it (Q863, Q874,
  [`unix-capture.md`](unix-capture.md) 4.10). The two give the same code `stalled`. The main-process watch also catches a `read_frame` that
  never returns; for the OpenCV source a read or a control call that blocks longer than 2.5 s ends the
  camera, by design. `SKELLYCAM_STALL_WATCH=0` turns the watch off ([`unix-capture.md`](unix-capture.md) 4.10).

## 10. Rate check

### 10.1 At start-up [D22]

- Window: warm-up frames 6 to 90 [D22].
- Rate = (frames - 1) / (last arrival time - first arrival time) [D22]. The loop computes it as
  `(s_b - s_a) / (t_b - t_a)`, where a and b are taken frames, `s` is `source_frame_number` and `t` is
  `arrival_ns`. On a source that pushes its frames (Media Foundation, the fake source), `s` counts every
  delivered frame and `t` is the time that the frame came. Then this is the same number when the gate or a
  slow loop makes the loop miss a frame [agent 26]. This holds only on such a source. The OpenCV source pulls
  its frames, and the formula does not measure the camera there (10.6)
  [ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md).
- The start-up check stays valid on the OpenCV source, with its verdict. The loop reads the warm-up frames
  alone, before the camera joins the gate (9.4), and it does no other work between two reads. Thus it misses
  no frame that the camera delivers at the mode rate, and the rate is the rate of the camera. Evidence: the
  generic camera read 25.73 fps on the OpenCV source of Windows on 2026-12-01, and 10.5 gives 25.74 fps; fake
  pull sources at 30.00, 29.2 and 28.8 fps read 29.99 to 30.01, 29.21 and 28.81 fps at start-up
  ([ADR-XJB0](../decisions/entries/XJB0-choices-of-the-slow-flag-lane.md)).
- Limit: the camera fails when the rate is more than 3 % below or more than 3 % above the mode rate
  [D22]. At a mode rate of 30 fps, a rate from 29.1 to 30.9 passes.
- The reference is the mode rate (6.3 step 5), not the requested rate [D22].
- The start-up check has no early decision. The 15 s limit (9.3) bounds it [agent 27].
- A camera in `AUTO` has no start-up rate check. The check of 10.2 after its exposure search judges it
  ([`camera-requests.md`](camera-requests.md) 1.3b).
- A camera that fails gets the message of 10.4. The generic camera fails by design. There is no
  override [D24].
- With the OpenCV source and no reported rate (0 or less), the reference is the requested rate of
  the config, and 30 fps for "auto". The check runs as above, and the status reports the measured
  rate [W2]. This replaces the rule of D46 that runs the check only with a reported rate.
- When the first frame of the window is also frame 90 or later, the window ends at the next
  delivered frame, so that it is never empty [agent 26].

### 10.2 After a live control change [D32]

- Skip 15 frames, then measure over the next 60 frames with the formula and the 3 % limit of 10.1
  [D32].
- After a live control change, skipped frame 1 is the first frame that the loop takes whose arrival time
  is later than the time that the control thread reads just before it calls the set of the change, also
  when the loop took that frame before it read the result of the change [ADR-53VB](../decisions/entries/53VB-decision-of-the-user-on-the-exact-skip-after-a-live-change.md).
- After an exposure search ([`camera-requests.md`](camera-requests.md) 1.3) whose last set answers,
  skipped frame 1 is the first frame that the loop takes whose arrival time is later than the time that the
  loop reads just before it sends that set to the control thread, also when the loop took that frame before
  it read the answer [ADR-JWZ1](../decisions/entries/JWZ1-decision-of-the-user-on-the-exact-skip-after-a-search.md).
- The last set is the set of the result, or the held value again after a failure; a set of the held value
  that answers is under the rule above [ADR-0R76](../decisions/entries/0R76-choices-of-the-exact-skip-after-a-live-change.md).
- When the last set of a search gives no answer in `FINAL_SET_LIMIT_NS` (6 s), skipped frame 1 is the first
  frame that the loop takes whose arrival time is later than the time that the loop reads when that limit
  runs out, so no frame from before that time counts [ADR-0R76](../decisions/entries/0R76-choices-of-the-exact-skip-after-a-live-change.md)
  [ADR-F4N7](../decisions/entries/F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md).
- Early decision: the camera is too slow as soon as the 60 frames can no longer arrive in time
  [D32]. With `t_a` the arrival of the first frame of the window and `r` the mode rate, that is when
  `now - t_a > 59 / (0.97 x r)` and frame `s_a + 59` has not arrived. A frame that arrived in time and
  waits at the gate or in a pause gives no decision [agent 88].
- A rate above the limit is known when the window is complete. That is the earliest time.
- While the check runs, the state is `checking`. A recording cannot start [D33].
- A camera that fails is `too_slow`. It stays open with its preview, and recording is blocked until a
  later change passes the check [D32].
- On a source that does not count delivered frames (the OpenCV source), the check gives no verdict. It
  measures and logs the rate, and the camera goes to `ready` (10.6).
- A new change while a check runs starts a new check [agent 27].
- A change can lower the frame rate for a moment while the camera adjusts [D31]. A frame that a camera
  drops after a change is normal, with no warning [D34]. It shows only in the `DISCONTINUITY` flag
  (4.2). `source_frame_number` counts delivered samples, so it has no gap for such a frame.

### 10.3 During a recording [D39]

- The loop measures the rate over each block of 60 delivered frames with the formula of 10.1
  [agent 28].
- A block more than 3 % below the mode rate starts a "slow" period and gives one warning with the
  camera ID and the measured rate. The next block at a normal rate ends the period. Each new slow
  period gives one more warning [agent 28].
- On a source that does not count delivered frames (the OpenCV source), a block gives no "slow" warning.
  A block outside the 3 % limit gives the line of 10.7 (10.6).
- The recording continues [D39].

### 10.4 Message of a slow camera [D25]

The reason gives the declared rate and the measured rate [D25], then the text of a slow camera of
[`camera-requests.md`](camera-requests.md) 1.5a:

`declared 30.00 fps, measured 25.76 fps. Camera is slow. Try adding more light`

This text is for a rate below the limit (code `rate-low`). A rate above the limit (code `rate-high`)
has its own text: `declared 30.00 fps, measured 31.42 fps. The camera delivers more frames than its
mode rate` ([`camera-requests.md`](camera-requests.md) 1.5a) [ADR-AC5B](../decisions/entries/AC5B-choices-of-the-third-consistency-check.md).

### 10.5 Why the median is forbidden, and the numbers [D22]

- Arrival times sit on a grid of about 16 ms. Intervals are about 32 ms or 48 ms, never 33.3 ms
  [M `research/usb_cameras/docs/startup_rate_check_20261119.md`].
- The generic camera has 56 % intervals of 32 ms and 43 % of 48 ms. Its median gives 31 fps. Its true
  rate is 25.8 fps. A median rule passed it in 564 of 564 opens. The elapsed-time rate caught it in
  all of them (same file).
- Good cameras over frames 6 to 90: the lowest rate was 29.64 fps in 1,432 opens (same file). That is
  0.54 fps above the 3 % limit of 29.1.
- After a live change, skip 15 and a window of 90 frames gave 0 false alarms in 119 changes and caught
  31 of 31 slower ones. A skip of 3 or more with a window of 30 to 90 gave the same result (same
  file).
- Steady rates at 30 fps declared (same file):

  | Exposure | C922 | C930e | Kiyo Pro | Generic camera |
  |---|---|---|---|---|
  | -7 | 30.0 | 30.1 | 29.9 | 25.74 |
  | -6 | 30 | 30 | 28.7 | 25.74 |
  | -5 | 30 | 30 | 23.1 | 25.74 |
  | -4 | 16.0 | 16.0 | 19.5 | 25.74 |
  | -3 | 8.0 | 8.0 | 14.7 | 25.74 |

### 10.6 A source that does not count delivered frames (the OpenCV source)

The rules of this section come from
[ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md) (Q1043,
Q1044, Q1046).

- The formula of 10.1 measures the camera only when the source pushes its frames: `s` counts each frame that
  the camera delivered, and `t` is the time that the frame came, also when the loop takes it later.
- The OpenCV source pulls its frames. `s` counts the frames that the loop took, and the driver drops the
  frames that came while the loop did not read (Windows DirectShow keeps one frame and drops each later frame
  until the read [M `research/usb_cameras/docs/timestamp_accuracy_options.md`]).
  Under the gate (5.2), a camera that waits for a slower camera loses frames, and its rate is the rate of the
  group. A control call or a control read of another camera of the group stops the loop of that camera, and the
  wait reaches each camera through the gate.
- Thus a rate that the 10.2 check, an exposure search or a block of 10.3 measures on the OpenCV source is not
  the rate of the camera. On 2026-12-01 the C922 got the slow text and the flag `add_light` on the OpenCV source
  of Windows, while it keeps 30 fps from -7 to -5 (10.5). With fake pull sources at 30.00 and 29.2 fps under the
  gate, the camera at 30.00 fps read 29.1 to 29.2 fps, and the camera at 29.2 fps read 28.6 fps; with a push
  source both read their own rate ([ADR-XJB0](../decisions/entries/XJB0-choices-of-the-slow-flag-lane.md)).
- A source tells the loop which kind it is by the class attribute `counts_delivered_frames`:
  `MediaFoundationSource` and the fake push source have `True`; `OpenCVSource` has `False`. A source with no
  such attribute counts as `True`.
- On a source with `counts_delivered_frames` false, the loop gives no rate verdict after the start-up:
  - The check of 10.2 measures its window as before. It logs the line `Camera <id>: the rate check measures
    <rate> fps at <mode rate> fps; no rate verdict on this source`, sets `measured_fps` in the status, and the
    camera goes to `ready`, not `too_slow`, in both directions. Its early decision ends the window, with the
    same line.
  - The exposure search drops no value for its rate, measures no value again and sets no `add_light`
    ([`camera-requests.md`](camera-requests.md) 1.3c).
  - A block of 10.3 gives no "slow" warning.
- The start-up check of 10.1 keeps its verdict on each source (10.1).
- `arrival_ns` of the OpenCV source is `perf_counter_ns()` after `retrieve()` returns, not after `grab()`. On
  Windows DirectShow, `grab()` returns at once and `retrieve()` waits for the frame, so the stamp after `grab()`
  was the time that the loop started to wait, up to one frame period early, and late by the age of a frame that
  was waiting. The stamp after `retrieve()` is the time that the frame is in the hands of the loop. Recorded
  arrival times of the OpenCV source are now later by the wait of `retrieve()`, up to one frame period. The
  readers of `arrival_ns` (the rate formula, the preview rate, the recorder, the stall watch of 9.5) need no
  change: none of them needs the stamp before the retrieve.

### 10.7 The line of a window outside the limit

Each window of a rate check after the start-up whose rate is more than 3 % below or above the mode rate gives
one log line at level INFO: the window of the 10.2 check, the window that decides a value of the exposure search
(the longer window when the value is measured again), and a block of 10.3. This holds on each source, also on a
source that gives no verdict (10.6). The start-up check of 10.1 does not give it ([ADR-XJB0](../decisions/entries/XJB0-choices-of-the-slow-flag-lane.md))
[ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md) (Q1045).

`Camera <id>: <window> measures <rate> fps at <mode rate> fps: <n> frames taken in <d> s; <g> ms waited at the gate; <w> ms waited in the read; longest gap between takes <gap> ms`

- `<window>` is `the rate check`, `the exposure search at <value>` or `the recording block`.
- `<rate>` and `<d>` have two decimals, `<mode rate>` has the form `%g`, and `<g>`, `<w>` and `<gap>` are whole
  milliseconds.
- `<n>`: the frames that the loop took from frame a (the first frame of the window) to the last taken frame of
  the window, both included.
- `<d>`: from the arrival of frame a to the end of the window: the arrival of the frame that ends it, or the time
  of the decision when no frame came.
- `<g>`: the time that the loop waited at the gate (5.1 step 1) in the same span. `<w>`: the time of its
  `read_frame` calls in the same span.
- `<gap>`: the longest time between the arrival times of two taken frames that follow each other in the window;
  when the window ends with no frame, also the time from the last taken frame to the decision.
- A large `<g>` tells that the camera waited for the group. A large `<w>` with a large `<gap>` tells that the
  camera itself was slow.

## 11. Controls

### 11.1 Exposure [D29, D35]

Changed on 2026-11-20 ([ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md)): this section replaces the modes of D29 for exposure.

- Modes: `MANUAL` and `AUTO` ([`camera-requests.md`](camera-requests.md) 1.1). `AUTO` is the exposure search of SkellyCam. It runs at each
  open, at a change of the rate and when the user asks, and it holds its result. A camera in `MANUAL`
  never searches. The auto exposure of the camera is never set on a native source, except by the
  restore at the close ([`unix-capture.md`](unix-capture.md) 4.7). A request with `RECOMMEND` is read as `AUTO`.
- The value keeps the unit of today: a power of two in seconds (-7 = 1/128 s) [D35]. This is the unit
  of `CameraControl_Exposure`. (A macOS route with no time unit holds a step index; [`camera-requests.md`](camera-requests.md) 1.1.)
- The search, its values, its frames and its rate guard: [`camera-requests.md`](camera-requests.md) 1.3. The held value: 1.3a. The search
  at an open: 1.3b. The search runs in the shared loop and the control thread. Its frames are not
  warm-up frames.
- Before 2026-11-20, `RECOMMEND` was a one-time search at the open that ended in `MANUAL`, with the
  range -12 to -5 and the offset -1 (H of [ADR-JMS0](../decisions/entries/JMS0-review-decisions.md)).
  The search of [`camera-requests.md`](camera-requests.md) 1.3 keeps the range and the offset.

### 11.2 Live changes [D31]

- A change of exposure, gain or focus is applied live, without a reopen, on the control thread of
  4.3 [D31, U16]. Then the check of 10.2 runs.
- A live change that fails without a hang leaves the camera in its earlier state (8.3) [U14]. The
  response of the apply request carries an item of the kind `control_change_failed` in its
  `warnings` list, in the form of 11.3 [agent 64].
- A change of resolution or frame rate reopens only that camera, recreates its rings [ring 7.5] and
  repeats the warm-up and the rate check [D31].
- During a recording, each setting change is refused [D36].
- A change of the mode from `MANUAL` to `AUTO` of a camera that streams starts the exposure search on
  the open stream ([`camera-requests.md`](camera-requests.md) 1.2). A change from `AUTO` to `MANUAL` is a live set of the value. A reopen of
  a camera in `AUTO` for a change of resolution or rate runs the exposure search after the warm-up, in
  place of the start-up rate check ([`camera-requests.md`](camera-requests.md) 1.3b).

### 11.3 Auto mode at record start [D37]

- If a control is still in an auto mode when a recording starts, the recording starts, and the auto
  mode stays on [D37].
- The warning is machine-readable [D37]. The response of the record start carries a `warnings` list
  [agent 33]:

  ```json
  {"started": true,
   "warnings": [{"kind": "auto_control", "camera_ids": ["a1b2"], "control": "exposure",
                 "text": "Camera a1b2: exposure is in auto mode at the start of the recording"}]}
  ```

- Each warning item has the same form: `kind`, `camera_ids`, `text`, and `control` where a control
  applies [agent 33]. The kinds are `auto_control`, `mixed_rate` (7.5), `ring_not_closed` (an apply answer only,
  [`host-api.md`](host-api.md) 6, [ADR-7YBD](../decisions/entries/7YBD-decisions-of-the-user-on-the-first-public-api-lane.md) item 13, Q1151), `control_change_failed`
  (11.2), and `add_light`, `exposure_search_failed`, `no_manual_exposure` and `rate_fallback`
  ([`camera-requests.md`](camera-requests.md) 1.5, 2.4). On a native source, `auto_control` no longer comes for exposure.
- Spare places (Q1055 of [ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)): a group makes 4 spare statuses (`SPARE_PLACES` of `camera_manager.py`)
  when it is made, and each camera process gets them at its spawn, with the statuses of the group and of
  each unselected camera. An apply to a running group that selects a camera that was never in the group
  gives that camera one spare status, then starts it as a camera selected again after an unselect (8.3):
  a new camera process, only that camera opens, and it joins the gate with the largest gate count (5.2).
  The other cameras keep their process, rings, values and preview, and get no set call. The camera takes
  the frame rate of its request, which the whole-request check of 8.3 holds to the one rate of the group
  (7.5). Its rings open as for "apply again", so the preview and a later take get it. During a take the
  request is refused (D36). The main process keys the spare status to the ID of the camera [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md), proposed]. A status
  that a camera took stays its own, also after an unselect, so a group takes at most 4 new cameras; a new
  group, after "Close All" and a connect, has 4 again [U Q1080] ([ADR-0YV1](../decisions/entries/0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md)). Before the start, the camera gets its restore record and the identity of its restore file, as at the
  creation of a group ([`unix-capture.md`](unix-capture.md) 4.7, 4.7.1) [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md), proposed].
- With no spare place left, the camera stays out: it cannot join the gate of the other cameras. The
  `warnings` of that apply response then have one item
  of the kind `cameras_left_out`, with the IDs of those cameras and the text "Camera `<id>` cannot join a
  running group: close the cameras and open them again" ("Cameras `<id>`, `<id>`" for two or more). Only
  that response has the item [ADR-QJH6](../decisions/entries/QJH6-choices-of-the-fix-lane.md).
- Carried failures [U Q1078] ([ADR-0YV1](../decisions/entries/0YV1-decisions-of-the-user-on-the-tick-to-open-choices.md)): the close of all groups keeps, for each camera of a closed group that is
  `failed` or `dead`, its state and its failure, until the next group is made; this holds also for a camera that
  was unselected while `failed` or `dead` (8.3). The camera manager writes this memory at its close, as it writes
  the restore records. An apply request that makes a group with `carry_failures` true (the reopen of all cameras
  of `camera-requests.md` 1.8) puts each camera of that memory that `retry_camera_ids` does not name into the
  new group in its state, with its failure and no camera process: a camera that the request selects is in the
  group; any other camera is in the state of an unselected failed camera, so that a later select keeps it failed
  (8.3). Each takes a spare status, so that a later retry joins the gate (5.2), and the group makes one spare
  status more for each, so that 4 places stay for new cameras [U Q1080] and no carried camera is left out. Each
  gets the identity of its restore file (`unix-capture.md` 4.7.1). The memory decides, not the request: a camera
  that did not fail stays a plain open. A request with no `carry_failures` (Connect after a close of all cameras
  by the user) is a new start, as before this lane: it opens a camera that had failed [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md), proposed]. The memory is
  cleared when the group is made, not before: a start that fails keeps it. A carried camera was never started, so it
  takes no part in the fall back to 30 fps of [req 2.4] and gets no `start_failure` text (the fifth review). A later apply treats the camera as each
  `failed` or `dead` camera (8.3): only `retry_camera_ids` starts it, in its place. The live state lists it with
  its status. The field and this form (one flag; the server memory) are [[ADR-6YX0](../decisions/entries/6YX0-choices-of-the-tick-to-open-lane.md), proposed].
- The status (8.4) shows the same items in `warnings`, and `auto: true` for the control [agent 33].
- The camera process also logs the text as a warning.
- The capture info records it in `controls.<name>.auto` [D37].
- Today the endpoint returns `true`. The new response shape changes this for each consumer
  [agent 33].

### 11.4 Read-back and current values [D20, D30]

- Each control is read back after it is set [D20].
- While a camera is open, the status reports the current value of exposure, gain and focus, also
  when the control is in auto. Thus a consumer can show the value and set manual with exactly that
  value [D30].
- From 3a, the status reports exposure, gain and focus, read only. The control thread (4.3) reads them
  one time per second with `set_controls({})` [D30, U16] [agent 31]. Gain and focus are set through the config from 3c
  [D43].
- The read goes on during a take. On a build with no control monitor it also finds a change by another program
  (21.6, Q811). It pauses during a take only for a camera model that certify shows it harms (21.6).
- The setting `SKELLYCAM_CONTROL_READ=0` turns this read off, as `SKELLYCAM_RESTORE_CONTROLS=0` turns off the
  restore ([`unix-capture.md`](unix-capture.md) 4.7). The off half of the certify check
  `<label>:control-read:gaps` uses it in the session child ([`certify.md`](certify.md) 20.9, item 1 of
  [ADR-J1HD](../decisions/entries/J1HD-choices-of-the-control-read-check.md)). Not built.
- Whether a camera in auto mode reports its true current value is not known (section 17.3).

### 11.5 Gain, focus, white balance, power line frequency (3c) [D43, D44]

- `CameraConfig` gets `gain: int | None = None`, `gain_auto: bool = False`, `focus: int | None =
  None` and `focus_auto: bool = False` [D43] [agent 30]. `None` means that skellycam does not set the
  value.
- A control that a camera lacks is reported as absent (`present: false`). A request to set it gets HTTP
  422 with a clear message: `Camera {camera_id} has no {control} control` [D43] [agent 48].
- A request that names an exposure for a camera with no working exposure control is not refused. The
  value is ignored, and the warning `no_manual_exposure` comes ([`camera-requests.md`](camera-requests.md) 1.9). The HTTP 422 stays for
  gain and focus.
- White balance is read only. Its value and auto flag go to the capture info (step 5d) [D43].
- The power line frequency control is never set in phase 3. Step 3c reads it; it goes to the
  capture info (step 5d) [D44].

### 11.6 Capture data of a recording [agent 32]

The capture data goes to the capture info JSON and the manifest ([`recorder.md`](recorder.md) 6.7). (Changed on 2026-11-20:
the recording info JSON of phase 3 is no longer written [R5].)

## 12. Failure reporting [D40]

- A camera failure is a structured object with the camera ID, the stage and the reason, and also a
  text in the wording of upstream [D40]:

  ```json
  {"camera_id": "a1b2", "stage": "rate check", "code": "rate-low",
   "reason": "declared 30.00 fps, measured 25.76 fps. Camera is slow. Try adding more light"}
  ```

- `code` is a failure code of [`unix-capture.md`](unix-capture.md) 4.6.3, beside `stage` and `reason` ([`unix-capture.md`](unix-capture.md) 4.2 item 1).

  `Camera a1b2 failed during rate check: declared 30.00 fps, measured 25.76 fps. ...`

- The first failure of each camera is kept [D40, U9].
- The failure is written before any shutdown flag is set [D40]. The current `report_setup_failure`
  (`camera_group/camera_group_ipc.py`) keeps this order. It must stop setting
  `shutdown_camera_group_flag` for a start failure, because the other cameras stay open [D23].
- For an exception, the reason is `{type}: {message}`, as `CameraSetupFailure.__str__` gives today
  [agent 35]. The diagnostics (each bounded step with its HRESULT and time, as the prototype records
  them) go to the log [D23] [agent 35].
- Stage names [agent 34]:

  | Stage | Covers |
  |---|---|
  | `detection` | the Media Foundation enumeration and the mode list (7.1) |
  | `open` | find the device by `camera_id`, `ActivateObject`, the reader creation |
  | `set mode` | the mode choice, `SetCurrentMediaType`, the read-back; no such mode |
  | `start stream` | the first `ReadSample` issue |
  | `first frame` | the wait for the first sample |
  | `set controls` | each control set and read-back at start |
  | `warm-up` | the 90 warm-up frames; not ready in 15 s; a stall in `starting` |
  | `rate check` | the start-up rate check |
  | `streaming` | device removed, 2 s without a frame, a hung control call while open |
  | `close` | a hung close step |
  | `recording` | the writer of the recorder stuck past its limit (disk stall) [C6] |

- A camera process also ends when the main process writes no heartbeat for 10 s (L of [ADR-JMS0](../decisions/entries/JMS0-review-decisions.md), added on
  2026-11-20). It sets no global kill flag. The camera gets the state `dead` with the reason "lost the
  server's heartbeat" (stage `streaming`). It finishes a running take as [`recorder.md`](recorder.md)
  section 9 says, releases the camera and ends; a later apply opens it again. A camera that had not
  started (a heartbeat lost during its start-up) gets the state `failed` after its close, with the stage
  of its start-up step and the same reason (8.2); the apply response names the failure. The main process
  reads only the flags of the group, not the heartbeat, so a stale heartbeat does not stop the group
  (round 5 of the fixes, 2026-11-20).

- "In use by another program" is the text of D13. The text of 10.4 follows D25 and [`camera-requests.md`](camera-requests.md) 1.5a. The texts "camera not
  found", "not ready in 15 s", "device removed", "no frame for 2 s", "end of stream" and the control
  error of 11.5
  are [agent 48].

## 13. Uncompressed modes (3b) [D2, D19]

[ring 8.7] and the design notes give the ring side, the encoder, the Quick Sync check and the range
rule [notes: Uncompressed modes, JPEG encoder, Encoder check, Encoder settings, Input range]. This
section adds only what capture adds. Section 22 adds the answers V1 to V4 and V6 of the user and the
test list of the encode at capture (2026-11-25).

### 13.1 Choice

- `capture_fourcc` asks for `YUY2` or `NV12`. The default is `MJPG` [D19]. The mode choice of 7.5
  uses the requested format. The floor of 29.97 fps applies to each format [U11], and so does the size
  floor of 22.2 [U Q887].
- A synthesized NV12 type (7.4) is never chosen. A request with no native type of the format fails,
  stage `set mode` [agent 19].
- The full mode list of 3c then gives the proper choice [D19].

### 13.2 Frames

- The source gives the raw frame as one new object: YUY2 as `(height, width, 2)` uint8, NV12 as
  `(height x 3 / 2, width)` uint8, as `DecodeInput` expects [ring 8.7].
- A raw frame whose length is not the expected size is not encoded. Its slot is flagged
  `CAPTURE_ERROR` [agent 36]. Whether the contiguous buffer has row padding is [NV].
- The JPEG encoder runs at capture, also when not recording [notes: Uncompressed modes]. It is the
  software encoder `capture.encoder.cv2_jpeg` (`cv2.imencode`): quality 90, the chroma of the source and
  the full range of 22.2 [V6]. It is the only encoder of live capture, the same software route as each
  other encode [U Q1140, Q1143]
  ([ADR-QT8V](../decisions/entries/QT8V-decisions-of-the-user-on-quick-sync-out-of-live-capture.md)). It gives
  the JPEG of a frame in the pass that read the frame, and holds no frame.
- Quick Sync is out of live code [U Q1140]. Live capture never checks for Quick Sync and never opens its
  encoder. The encoder and the check of 22.7 stay in `capture.encoder`, used only by certify and its
  tests: `system:quick-sync` and the rows `system:quick-sync-rate:...` ([`certify.md`](certify.md) 3.6.2)
  tell whether Quick Sync works on each system [U Q1140, Q1146]. They are [NV] off the development
  machine until a certify report gives those rows. This change comes before the merge of the first
  public-API lane [U Q1147].
- The re-introduction of Quick Sync in live capture belongs to the stage that removes the lockstep gate
  (phase 8) [U Q1140]. Until then the Quick Sync rules of the notes (depth 2, one frame held, one check
  for each app run, the fallback during a take) [notes: Encoder check, Encoder settings] do not apply to
  live capture.
- The recorder takes the encoded JPEG. A BGR conversion runs only for a BGR ring [ring 8.7].

### 13.3 Range rule

- The camera config gets `input_range: "auto" | "limited" | "full"`, default `auto`
  [notes: Input range] [agent 36 for the field name].
- `auto`: during the 90 discarded warm-up frames, count the Y values outside 16 to 235. If more than
  1 % are outside, the camera is full range. Else, the flag of the OS decides (limited if not set)
  [notes: Input range] [D21].
- The decision is made one time for each camera loop (22.2 [U Q881]), before the first recorded frame, and
  never changes in a session. The
  camera process logs the range ([`recorder.md`](recorder.md) 6.7).
- The decision is made at the end of the warm-up of the first raw open of the camera loop. The share is
  over all Y values of the warm-up frames together. The log line has the form "Camera `<id>`: input
  range `full` or `limited` (`<why>`)". A change of `input_range` does not reopen the camera [U Q887].

## 14. The OpenCV source

The retry count of an open [U Q1091, [ADR-V54P](../decisions/entries/V54P-opencv-block-decisions.md)]: `OpenCVSource.open_retries` is the count of retries
of a failed open or a failed first read (`retry_count` of `create_cv2_video_capture`). Its default is 5, and with
the default the source makes the same call as before the setting existed. Only the probe of
[`certify.md`](certify.md) 10.8 sets 0 on its own source, so that a camera that gives no first frame is opened one
time, not six times. The user accepted this change of capture code, which departs from the letter of Q1068 ("no
capture code change"). The stated risk: with a single open, a healthy camera whose first frame comes later than the
first-read wait of its backend (about 1 s on Windows; the Kiyo Pro was measured at 0.82 to 0.91 s) is reported
"wedged, please replug" falsely.

### 14.1 Linux and macOS [D46]

- The OpenCV source stays on Linux and macOS, with the JPEG re-encode of [ring 2.3, 8.8] [D6].
- The start-up rules apply to it: warm-up (9.2), the ready limit (9.3), the failed-camera flag
  (section 8) and one rate per group (7.5) [D46].
- The rate check runs on each OpenCV camera. The reference is the reported rate, or the requested
  rate (30 fps for "auto") when OpenCV reports no rate [W2]. Only the start-up check gives a verdict there;
  the later checks give none, on each OS (10.6).
- The size floor of 22.2 applies to the OpenCV source as the rate floor does [U Q889]: a request for a size
  below the floor is refused in the whole-request check [YQN1 3], and a camera whose open reports a size
  below the floor fails, stage `set mode` [YQN1 4] [NV for Linux and macOS until a certify report].
- The floor of U11: a request below the floor is refused in the whole-request check, as on each
  source. When OpenCV reports a real rate above 0 and below 29.97 after the open, the camera fails,
  stage `set mode`, reason "no mode at 30 fps or more". When OpenCV reports no rate (0 or less), the
  floor is not checked (D46) [agent 59].
- The forced auto exposure on Linux (`opencv_apply_config.py`) stays, for now, as an exception to the
  rule of [`camera-requests.md`](camera-requests.md) 1.1. The exposure mode choice and the exposure search are not offered for a camera on
  the OpenCV source of Linux or macOS, and the UI says "Exposure is set by the camera on this system"
  ([`camera-requests.md`](camera-requests.md) 1.7, item 9 of [ADR-BVK7](../decisions/entries/BVK7-certify-rulings-of-the-user-one-test-one-row.md)).
  The native sources of Linux and macOS search ([`unix-capture.md`](unix-capture.md) 4.5). With D37, each Linux recording on the
  OpenCV source then gives the auto warning one time for each camera (17.3).
- Linux and macOS behaviour is not tested on hardware until phase 0 [D46]. The fake-source tests and
  the tests with the OpenCV fake (`FakeCapture` of `skellycam/tests/frame_ring/ring_session.py`) run on
  the Linux and macOS CI runners [U20]. T-CAP-99 to T-CAP-104 check the rules of this section with
  the OpenCV fake [U23]. The hardware tests T-CAP-92 to T-CAP-98 are retired on 2026-11-20: the
  certify checks of [`unix-capture.md`](unix-capture.md) 6.7 replace them (item 10 of ADR-22EJ).

### 14.2 Windows: the temporary setting and the deletion [D8]

- While phase 3 is built, the environment variable `SKELLYCAM_WINDOWS_CAPTURE` chooses the source on
  Windows: `media_foundation` (the default) or `opencv` [D8] [agent 38]. Media Foundation is the default
  from 2026-12-01, before the comparison run of 16.4 (Q1042 of
  [ADR-8KZZ](../decisions/entries/8KZZ-decision-of-the-user-media-foundation-is-the-default-on-windows.md)).
  An empty value counts as no setting
  ([ADR-EK5S](../decisions/entries/EK5S-choices-of-the-media-foundation-default-lane.md) item 2). A wrong
  value gives an error that names the allowed values.
- `SKELLYCAM_WINDOWS_CAPTURE=opencv` is the way back to the OpenCV source on Windows. The packaged app
  reads it too: the UI starts the server with its own environment. The Media Foundation code is pure Python
  (`ctypes`, `comtypes==1.5.0` and the system DLLs `mfplat.dll`, `mf.dll`, `mfreadwrite.dll` and `ole32.dll`),
  and detection on Windows already imports it in the packaged app (7.1), so `skellycam.spec` gets no new
  entry for the default [ADR-EK5S item 5] [NV: the packaged app with the new default].
- No fallback: a camera that the Media Foundation source cannot open fails, with its stage and reason
  (section 12). The server does not try the OpenCV source for it [P §3, D8]. The failure text does not
  name the setting: this section names it [ADR-EK5S item 1].
- Certify uses the native source whatever the setting ([`certify.md`](certify.md) 2.1) [ADR-EK5S item 6].
- The comparison run of 16.4 is not a gate for the default. It stays the gate for the deletion: the last
  commit of phase 3 deletes the OpenCV source on Windows and the setting, after the comparison run
  passes [D8]. On Windows there is then no fallback [P §3, D8].
- The shared loop has no "reset after 30 slow frames" reopen (`check_framerate_reset`) and no
  burned-in frame stamp (`draw_doubled_text`), on each OS, from step 3a [D8, U2].
- While the setting chooses OpenCV on Windows, detection is Media Foundation [D11]. The OpenCV source
  finds its DirectShow device by the device instance part of the Media Foundation link: the part
  before the interface class GUID [U1] [NV: that both links hold the same instance part].

## 15. CI [D47]

- A new workflow `.github/workflows/capture.yml` [agent 39], made on the pattern of
  `.github/workflows/ring-arm64.yml`: the same pinned actions (by full SHA), uv `0.13.7`, Python
  `3.13.18`, `permissions: contents: read`, a concurrency group.
- Trigger: each push to `dom/native-jpeg` that changes `skellycam/core/camera/**`,
  `skellycam/core/camera_group/**`, `skellycam/core/device_detection/**`,
  `skellycam/core/recorders/**`, `skellycam/core/timestamps/**`, `skellycam/core/ipc/frame_ring/**`,
  `skellycam/api/**`, `skellycam/tests/**`, `specs/windows-capture.md`, `specs/frame-ring.md`,
  `pyproject.toml`, `uv.lock` or `.github/workflows/capture.yml`; and by hand [D47] [agent 39].
- The three jobs run the same selection: `uv run pytest skellycam/tests/capture -m "not camera_hardware
  and not capture_local"`. It holds the fake-source tests and the OpenCV-source tests [D47, U20].
- Job `capture-windows` on the runner label `windows-2025` [agent 39]. It also loads the Media
  Foundation module (T-CAP-46). The Windows-only tests of 16.1 run only in this job [U18].
- Job `capture-linux` on the runner label `ubuntu-24.04` [agent 39]: install PortAudio as the arm64
  job does, then run the selection [D47].
- Job `capture-macos` on the runner label `macos-15` (Apple Silicon) [U20] [agent 74]:
  `opencv-contrib-python` 5.1.0.95 has macOS wheels for macOS 15 and later only. The `sounddevice`
  wheel for macOS holds PortAudio, so the job has no install step for it. The job also runs the
  portable ring tests (`-m ring_portable`, with `SKELLYCAM_RING_FULL=1`, as `ring-arm64.yml`). Few such
  runners exist: no other job waits for this job, it has its own concurrency group with
  `cancel-in-progress`, and a time limit of 40 minutes [agent 74]. The job runs only by hand
  (`if: github.event_name == 'workflow_dispatch'`), not on a push
  [ADR-N14T](../decisions/entries/N14T-decisions-of-the-user-on-the-ci-review-of-2026-11-25.md).
- The hosted runners do not run the tests with the marker `capture_local` (T-CAP-49, T-CAP-50).
  They need the Windows development machine [D48] [agent 2].
- The arm64 job stays as it is (ring tests only) [D47].
- The workflow does not raise the open-file limit of its runner (item 2 of [ADR-N14T](../decisions/entries/N14T-decisions-of-the-user-on-the-ci-review-of-2026-11-25.md)).
- The Media Foundation module loads `mfplat.dll` at the first Media Foundation call, not at import.
  Whether a hosted Windows runner has Media Foundation is [NV]. T-CAP-46 passes without it
  [agent 39].

## 16. Tests

### 16.1 Kinds

- **fake**: a test with `FakeSource` or the OpenCV fake. It runs on each OS and in CI [D3]. The fake
  source scripts: the native mode list; arrival times (also the generic-camera pattern on a 16 ms
  grid); control values (also a value that resets when the stream starts, as on the C930e); and faults
  (in use at open, a hang at a given call, device removed at frame k, a stall at frame k, a dropped
  frame with discontinuity, a missing control).
- **hardware**: needs the cameras. It has the marker `camera_hardware` and runs only when the user says
  so, with `SKELLYCAM_HARDWARE=1` [D3] [agent 2]. One camera process opens each camera. On a Kiyo Pro
  fault, the test records the diagnostics, marks the camera dead and does not use it again in that run
  [D23].
- **CI**: a check of the CI job itself.
- **local**: a test with the fake source that runs only on the Windows development machine. It has
  the marker `capture_local`, and the hosted runners leave it out (section 15) [agent 2]. T-CAP-49
  and T-CAP-50 are of this kind.
- **pace**: a test whose result depends on the pace of the machine or on a wall-clock limit. It has
  the marker `pace` (a decision of the user of 2026-11-23, Q619: "A red workflow should mean a real
  fault") [ADR-81RE](../decisions/entries/81RE-decisions-of-the-user-on-the-restore-file-the-take-rate-and-pace-tests.md).
  On a real machine it runs strict, in the normal run. Each workflow of `.github/workflows/` runs the
  tests of its paths with `-m "not pace"` in its blocking step. The tests with the markers `ring_slow` and
  `capture_timing` stay in that blocking step on the hosted runners (Q884) [ADR-N2VE](../decisions/entries/N2VE-decisions-of-the-user-on-the-ci-triage-and-the-stall-watch-code.md). Then it runs `-m pace` in a step of its
  own with `continue-on-error: true` and `SKELLYCAM_PACE_MARGIN: "3"`: a failure there shows as a
  failed step, and the workflow stays green. `skellycam/tests/pace.py` gives the margin (`margin()`,
  1 when the setting is not there). In a `pace` test, the tolerance of each bound (the part of the bound
  past its nominal value, for example 0.5 s of a bound of 5.5 s for a limit of 5 s) is the strict
  tolerance times the margin. The nominal value does not move: a limit of 5 s that ends at 4 s still
  fails. An upper bound on a duration percentile (T-RING-23: write p99 under 1.0 ms) has no nominal
  value: its whole bound is the tolerance, and the margin multiplies it.
  A `pace` test holds only its bounds of time. Each other check of the same run is in a test with no
  marker, in the blocking step, with a loose bound of time (10 times the limit) where it waits: a test
  that fails for a reason that does not depend on the pace (for example a camera process that gives no
  answer, or wrong ring data) blocks [ADR-HQE5](../decisions/entries/HQE5-choices-of-fix-lane-4.md).
  The `pace` tests: the times of T-UNX-26, the sample-minus-arrival value of T-UNX-76, the close time of
  the hanging restore of F7, the writer p99 of T-RING-12 and of T-RING-23, the writer p99 after the reader
  kill of T-RING-36 (Q960 [ADR-TG83](../decisions/entries/TG83-decision-of-the-user-on-the-t-ring-36-writer-p99.md)), and the rows of the gaps of
  the slow stop (`test_a_slow_stop_has_a_gap_only_on_the_last_row`), and the `give` waits of the short stall of
  T-REC-STALL (`test_t_rec_stall_short_has_no_give_wait`, Q905 [ADR-P3EZ](../decisions/entries/P3EZ-decision-of-the-user-on-the-give-wait-check-of-the-short-stall-test.md)), and the waits, the read count and the log lines of the slow holder of the status locks
  (`test_a_live_but_slow_holder_waits_once_and_logs_one_line`, Q917 [ADR-N7ZR](../decisions/entries/N7ZR-decisions-of-the-user-on-the-test-workflow-and-the-slow-holder-test.md)). The `give` waits of T-REC-36
  (`test_t_rec_36_has_no_give_wait`, [U Q922] [ADR-D2YZ](../decisions/entries/D2YZ-decisions-of-the-user-on-t-rec-36-t-prv-17-and-the-slow-holder-reading.md)) and the count of T-PRV-17 (`test_t_prv_17_b_gets_15_messages_within_1_s`,
  [U Q923]) are `pace` tests too. Their other checks are in blocking
  tests of the same files: `test_a_slow_stop_ends_each_camera_at_the_last_frame` holds the row counts
  ([`recorder.md`](recorder.md) 12.1). The long-interval test of T-UNX-76 has no bound of time and no
  marker.
  The user applied this rule to more tests on 2026-11-24 (Q669 to Q672)
  [ADR-F4N7](../decisions/entries/F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md). Each of these
  real-time tests is two tests on one run: a blocking test with the checks of the logic and loose waits, and a
  `pace` test with the bounds of time. More `pace` tests: the time-out of T-CAP-04; the exit time and the gap of
  T-CAP-40; the gap of T-CAP-82 (the limit of 100 ms of U16 is strict on a real machine; on CI it warns, it does
  not block); the arrivals of a row of `test_a_camera_selected_again_shares_the_gate_with_a_restarted_camera`; the
  largest gap of the loop passes of `test_the_watch_ends_no_healthy_camera_under_load` with THREAD workers, and
  with PROCESS workers (Q721, [ADR-2AQT](../decisions/entries/2AQT-decision-of-the-user-on-the-gap-of-the-stall-test-with-process-workers.md)); and
  the shares and the counts of messages of [`preview.md`](preview.md) 9.2. The blocking half of the test under load
  keeps, with PROCESS workers: no healthy camera is ended, both cameras stay `ready`, and the loops keep passing
  (more than 30 passes in the 12 s, Q721). With THREAD workers the camera loops share the GIL of the test process, a
  mode that the product does not use, and a loop that gets no GIL for 2 s ends by the in-process rule (CI run
  45933928951, [evidence](../decisions/evidence/stall-watch-under-load-thread-20261127.md)). There the check "no
  camera ended" is the `pace` test `test_no_camera_ends_under_load_with_thread_workers` [U Q931]
  [ADR-6PJ2](../decisions/entries/6PJ2-decisions-of-the-user-on-q929-to-q941.md). `ready` and more than 30 passes
  stay blocking for each camera that did not end, and each loop must pass under the load (at least one pass).
  Whether these two checks may move too is a question of
  [ADR-9GHT](../decisions/entries/9GHT-choices-of-the-answers-lane-of-q929-to-q955.md) (proposed). T-CAP-110 (16.2) and the gate test
  have no fixed count of rows (Q671): conditions replace the counts. The gate test waits for frame 300 of camera A
  with a loose time limit (100 s), not for 12 s, and the take must hold the gap of A. After frame 300 it waits for 30 ring
  frames of A, not for a source frame number: a ring frame of a take is one row, and a loop that waits lets the
  source replace frames ([`recorder.md`](recorder.md) 5.2)
  [ADR-EZT1](../decisions/entries/EZT1-the-gate-test-counts-rows-not-source-frames.md). Its checks are the row
  counts, the gap of A, at least 5 rows of A after the gap, and a median difference of the row arrivals after the
  gap under half the gap. No permanent test stalls the take writer: the gate test holds the rule.
  The nominal value of a gap between two frames of one camera is one frame period (1/30 s), so the tolerance of
  the limit of 100 ms is 67 ms. The nominal value of the time between the arrivals of one row of two cameras is 0.
  A blocking half has a loose bound of 1 s on a gap of 100 ms
  [ADR-B7YV](../decisions/entries/B7YV-choices-of-fix-lane-6.md).
  On a virtual clock, each camera loop thread holds the clock from its start, before its first wait on the
  clock, as the control thread does for a request
  [ADR-DC43](../decisions/entries/DC43-choices-of-fix-lane-5.md)
  ([ADR-F4N7](../decisions/entries/F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md), Q673).
  At the start of a group, each camera loop thread of the group holds the clock before the first thread starts.
  While such a thread is not started, the forced steps do not move the clock. The start of the group starts the
  thread or drops it [ADR-R394](../decisions/entries/R394-choices-of-fix-lane-7.md).
  This rule replaces the words "until then only forced steps move the time" of item 8 of ADR-B7YV (item 1 of
  [ADR-2SX2](../decisions/entries/2SX2-acceptance-of-the-choices-of-fix-lane-7-and-its-follow-ups.md)).
  T-CAP-91 stays a blocking test with no change: these two rules fix the cause of its CI failure, and a change of
  product code or a move to `pace` for it needs the user (item 3 of ADR-R394 and of ADR-N14T).
  A camera loop at the lockstep gate does not hold the virtual clock while its gate stays shut. When its gate
  opens, the loop holds the clock until its next gate probe. The forced steps still move the clock, so a loop that
  does not come back cannot stop it
  [ADR-7GC1](../decisions/entries/7GC1-choices-of-the-gate-on-the-test-clock-and-the-end-of-t-cap-05.md)
  ([ADR-B1DE](../decisions/entries/B1DE-decisions-of-the-user-on-the-share-level-and-the-test-clock.md), Q692).
  A test thread that reads a ring in real time on a virtual clock holds the clock while the head of the ring is a
  set number of frames past its last read (`capture_session.hold_clock_while_behind`; by default half of the slots
  of the ring): the ring watch of certify 8 frames (its ring holds 1 s), the reader of T-RING-40 the default. The
  thread of the certify watch holds the clock from its start and leaves it at its end. In the open step of certify, the time also holds from the open of
  each JPEG ring until a watch reads it or the ring closes (`capture_session.install_watch_clock`). That hold hides
  the race of [`certify.md`](certify.md) 4.4 in each THREAD test, so T-CERT-151 covers the race with PROCESS
  workers [ADR-2HW5](../decisions/entries/2HW5-choices-of-the-ci-triage-of-the-first-test-run-on-dom-integration.md) ([ADR-N2VE](../decisions/entries/N2VE-decisions-of-the-user-on-the-ci-triage-and-the-stall-watch-code.md), Q883).
  From the open of its JPEG ring until its first read, the reader of T-RING-40 also holds the clock while the ring
  holds half of its slots or more (`capture_session.hold_clock_from_the_ring_open`): CI run 45912461226 got `LAPPED`
  at frame 0, because the camera ran before the reader attached.

Systems [U18, U20, U21]:

- The package `media_foundation/` is Windows only [U18]. Thus T-CAP-22, T-CAP-23, T-CAP-24 and
  T-CAP-48 run on the Windows development machine and on the Windows CI job, and are skipped on
  other systems (a skip by platform). T-CAP-46 (the Media Foundation module) is Windows only too. The
  kinds of these tests do not change. T-CAP-179 (the setting of 14.2) replaces T-CAP-43 and runs on each
  system: it sets the platform that `camera_worker` reads
  ([ADR-EK5S](../decisions/entries/EK5S-choices-of-the-media-foundation-default-lane.md) item 3).
- The other fake-source tests, the OpenCV-source tests and T-CAP-45 run on Windows, Linux and macOS
  [U20]. A test that runs the OpenCV source with no source factory (`ring_session.patch_fakes`) sets
  `SKELLYCAM_WINDOWS_CAPTURE=opencv`, because Media Foundation is the default on Windows (14.2). A manager
  test with no source factory that does not test a source (`TestExposureClamp` of
  `test_camera_group_manager.py`, `test_the_manager_adds_one_start_failure_warning`) does not set it: its
  detection stubs give `capture_modes=None`, so it starts no Quick Sync check [ADR-EK5S item 4].
- The hardware tests T-CAP-51 to T-CAP-60 and T-CAP-88 run on Windows. T-CAP-92 to T-CAP-98 are their
  counterparts with the OpenCV source on Linux and macOS [U21]. They are skipped on Windows, and they
  run in phase 0 on the word of the user. 16.7 gives the state of each test on each system [U22].

Limits produced by the fake source:

- The first-frame limit (6.4) and the bounded-call limit (6.6) are inside the `open` and the calls of
  each source. With the fake source, the fake produces them: it waits `FIRST_FRAME_TIMEOUT_S` and
  `BOUNDED_CALL_LIMIT_S` as a source does, then raises its failure. Thus T-CAP-80, T-CAP-40, T-CAP-82
  and T-CAP-85 check how the loop, the camera process and the main process handle the failure.
- No hardware test checks the real limits of the Media Foundation source: no test can make a camera
  hang. T-CAP-52 and T-CAP-54 show only that normal opens stay under them. Section 17.2 item 13
  holds this point.

Switches of the hardware tests [agent 73]:

- `SKELLYCAM_HARDWARE=1`: each hardware test runs; without it, each is skipped [agent 2].
- `SKELLYCAM_HARDWARE_DARK=1`: T-CAP-55 runs; it needs a dark room. (T-CAP-96 is retired, item 10 of
  ADR-22EJ.)
- `SKELLYCAM_HARDWARE_UNPLUG=1`: T-CAP-58 and T-CAP-95 run; they need a person who unplugs a camera.
- `SKELLYCAM_HARDWARE_RESULTS`: the file of the recorded results (JSON lines). The default is a file
  in the temporary folder of the system. It is not in the repository.

Run rules [agent 2]:

- T-CAP-179 runs only before the last commit of phase 3. That commit deletes it with the setting.
  T-CAP-43 is replaced by T-CAP-179 on 2026-12-01; its row stays for the record.
- T-CAP-76 comes in the last commit of phase 3. It runs only after that commit.

The pass thresholds that this table adds to the decisions (for example the times of T-CAP-03 and
T-CAP-36) are [agent 41]. They can be changed when the tests are written.

### 16.2 Test list

| ID | Step | Kind | What it does | Pass criterion |
|---|---|---|---|---|
| T-CAP-01 | 3a | fake | Read 100 frames from a fake source. | Each `CapturedFrame` has every field of 4.2 with its type; `source_frame_number` increases by 1 per delivered frame; `arrival_ns` increases. |
| T-CAP-02 | 3a | fake | The fake delivers frames 0 to 4 before the first `read_frame`, then frame 5 after it. | The read gives frame 4; `replaced_count` is 4; the next read waits and gives frame 5. |
| T-CAP-03 | 3a | fake | A consumer holds the waiting place busy; the producer puts 1,000 frames. | Each put takes at most 1 ms at p99; no put waits on the consumer. |
| T-CAP-04 | 3a | fake | `read_frame(2.0)` with no frame. | It returns `None` after 2.0 s (±0.1 s); the thread uses under 2 % of one core while it waits. The blocking test: `None`, not before 1.9 s and not after 20 s, and the share of the core. The `pace` test `test_t_cap_04_read_frame_returns_within_its_tolerance`: not after 2.1 s (16.1) [ADR-F4N7](../decisions/entries/F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md). |
| T-CAP-05 | 3a | fake | Three fake cameras, each in a 30 fps mode, in one group. The frames of each fake are on one 100 ms grid of the clock. One fake delivers 60 frames per second from 20 s to 30 s of the clock while the two others hold the gate at 30 rounds per second; at 30 s it drops one frame and goes back to 30 fps. Each fake delivers its last frame at 40 s [agent 65]. | The ring frame counts differ by at most one, and the last frames of the rings arrive within 1 ms of each other ([ADR-8ACV](../decisions/entries/8ACV-decision-of-the-user-on-the-end-check-of-t-cap-05.md), Q696); for each camera, the sum of the gaps of `source_frame_number` between taken frames, from the first frame taken in the gate, equals the increase of `replaced_count` from that frame; the fast camera has 200 or more replaced frames; one log line per camera at stop with that count; the last frames of the three fakes are on one gate round. The window ends at 29.995 s, because the fake rounds each interval to whole ns ([ADR-6EKB](../decisions/entries/6EKB-choices-of-the-3a-review-fixes.md)). |
| T-CAP-06 | 3a | fake | Run, change the resolution, run again. | Ring `frame_number` is 0, 1, 2, ... in each ring; `source_frame_number` is the source count; the gate count continues across the change. |
| T-CAP-07 | 3a | fake | Fake with scripted arrival and sample times; record 30 frames. | Slot `arrival_ns` and `sample_ns` equal the source values; the CSV time of each recorded frame is the recorder CSV `arrival_ns` (note of 2026-11-20); a source with no sample time writes `NO_SAMPLE_NS`. |
| T-CAP-08 | 3a | fake | Spy on the recorder, the JPEG ring write and the BGR hand-over. | For each frame: recorder, then JPEG ring, then BGR [ring 5.3]; a ring write that raises leaves the recorder and the next frame unaffected. |
| T-CAP-09 | 3a | fake | MJPG fake, with and without recording, with and without a BGR ring; count `cv2.imdecode` calls. | Replaced by T-REC-41 (note of 2026-11-20). |
| T-CAP-10 | 3a | fake | The fake delivers a cut-off JPEG during a recording. | Replaced by T-REC-42 (note of 2026-11-20). |
| T-CAP-11 | 3a | fake | (1) The fake drops a frame on the camera side: the next delivered sample has the discontinuity attribute. (2) A sample with the attribute is replaced in the waiting place before the loop takes it. | In both cases the next taken frame has `DISCONTINUITY`; in case 1, `source_frame_number` has no gap; no warning is logged up to frame 200 (the fake then stops, and the dead camera logs a warning). |
| T-CAP-12 | 3a | fake | Fake with an exposure that resets to -5 when the stream starts; config `MANUAL -7`. | Call order: open with first frame, set controls, read back, warm-up; the config holds the read-back value -7. |
| T-CAP-13 | 3a | fake | Two fake cameras; one opens 3 s later. | The first 90 frames after read-back reach neither the ring nor the recorder; the first camera is `waiting` and paused until the second has passed its check; then both are `ready`. |
| T-CAP-14 | 3a | fake | One fake with mode rate 30. Its first frame comes 0.2 s after the first `ReadSample`; from then on it delivers 5 fps, so that 90 warm-up frames need 18 s. | Failed, stage `warm-up`, reason "not ready in 15 s", at 15.0 to 15.5 s after the open. |
| T-CAP-15 | 3a | fake | Fake with scripted arrival times; the loop misses frames 40 to 45. | The start-up rate equals `(n - 1) / (t_90 - t_6)` over the delivered frames 6 to 90, to 0.001 fps. |
| T-CAP-16 | 3a | fake | Each fake camera in its own group: fakes at 29.2, 29.0, 30.8 and 31.0 fps with mode rate 30; a fake with no 30 at the size, whose auto rate (-1) gives mode rate 60, and that delivers 60 fps. | 29.2 and 30.8 pass; 29.0 and 31.0 fail; the auto case passes against 60, not against 30. |
| T-CAP-17 | 3a | fake | Arrival times on a 16 ms grid: 56 % 32 ms and 43 % 48 ms (generic camera); 92 % 32 ms and 8 % 48 ms (good camera). | The generic pattern fails, the good pattern passes; a median of the same intervals gives above 29.1 fps for the generic pattern (proves the pattern). |
| T-CAP-18 | 3a | fake | The generic pattern of T-CAP-17 at start. | The reason is the server reason of [`camera-requests.md`](camera-requests.md) 1.5a (10.4), with 30.00 and the measured rate. |
| T-CAP-19 | 3a | fake | Three fakes; one is in use at open. | That camera is `failed` with "in use by another program"; the other two reach `ready` with preview; a record start returns 409 and names it; after 60 s, its open count is still 1. |
| T-CAP-20 | 3a | fake | After T-CAP-19: (0) apply the same configs, and a changed exposure of a good camera, with no retry list; (1) apply the same configs again with the failed camera in `retry_camera_ids`; (2) fail the camera again and apply it with a changed exposure in the retry list; (3) apply a request that gives all three cameras the rate 60, where each fake delivers 60. | (0): the failed camera stays `failed` and does not open again; the good camera takes the change live [ADR-Z7F3](../decisions/entries/Z7F3-choices-of-fix-lane-3.md). (1) and (2): only the failed camera opens again, in (2) with the new exposure; the ring names and the process IDs of the others do not change. (3): each camera reopens at 60. |
| T-CAP-21 | 3a | fake | After T-CAP-19, apply with `use_this_camera: false` for the failed camera. | The camera leaves the group; a record start succeeds with two cameras. |
| T-CAP-22 | 3a | fake | Map each HRESULT of 6.7 (pure function, no COM). Windows only [U18]. | In-use codes give "in use by another program"; device-removed codes give "device removed"; other codes give their name: `0x80004005` gives `E_FAIL`, `0xC00D3E85` gives `MF_E_SHUTDOWN` [agent 70]. |
| T-CAP-23 | 3a | fake | A detection result with two links that give the same `camera_id`. Windows only [U18]. | Refused with an error that names both links. |
| T-CAP-24 | 3a | fake | Hash known Media Foundation links in mixed case. Windows only [U18]. | `camera_id` equals the SHA-256 rule of today on the lower-case link. |
| T-CAP-25 | 3a | fake | Build `supported_modes` from native types with MJPG, YUY2, a synthesized NV12, H.264, duplicates, 30000/1001, 10000000/333333, 60/1, 24/1 and 15/2. | The exact JSON of the 7.3 rules: MJPG only, order, 29.97, 30.0 and 60.0; no 24 and no 7.5; no duplicates; a size with only low rates is left out. |
| T-CAP-26 | 3a | fake | Choose modes: request 30 when the camera has 29.97 and 30; request 60 at a size that has only 30; a size it lacks; a size that only H.264 has. | 30; no mode for the other three, and each failure lists the modes; H.264 is never chosen or opened. |
| T-CAP-27 | 3a | fake | Requests of -1 and 0: with 30 at the size; with 60 but no 30; with only 15 and 24. | 30; 60; failed with "no mode at 30 fps or more". |
| T-CAP-28 | 3a | fake | Open with -1; compare 30.0 and 30.00003, 30 and 29.97. | The config stores the mode rate; the first pair is equal, the second is not. |
| T-CAP-29 | 3a | fake | Group of two with mode rates 30 and 60; group of two with -1 that both give 30. | The first apply fails and opens no camera; the second opens both. |
| T-CAP-30 | 3a | fake | Change the exposure, then the resolution, of one camera of two. | Exposure: no reopen, same ring name, state `checking`; resolution: only that camera reopens, new rings, warm-up and rate check again; the other camera keeps its preview. |
| T-CAP-31 | 3a | fake | After a live change, the fake goes to 20 fps; after a later change, to 30 fps. Again with a set that takes 0.2 s, so frames arrive during the set. | State `checking`, then `too_slow` at t_a + 59 / (0.97 x 30) s = t_a + 2.0275 s, within ±25 ms, where t_a is the arrival of the first frame of the window: the 16th taken frame from skipped frame 1 of 10.2, also with the slow set; this is before the window could end at 20 fps (t_a + 2.95 s); preview continues; record start returns 409; the next change at 30 fps gives `ready`. |
| T-CAP-32 | 3a | fake | Start a recording while a camera is `checking`. | 409, the detail names the camera and `checking`. |
| T-CAP-33 | 3a | fake | Apply a change during a recording. | 409; the camera config and the ring name do not change. |
| T-CAP-34 | 3a | fake | Start a recording with the config in `MANUAL`; the fake reports its exposure in auto (a script value), because a config cannot ask for the auto exposure of the camera now. | The recording starts; the response `warnings` holds the camera, `exposure` and the text of 11.3; the status shows the same item; the log has the text; the capture info has `controls.exposure_us.auto` true (note of 2026-11-20). |
| T-CAP-35 | 3a | fake | Three fakes record; one gives device removed at its next frame after 60 recorded frames [agent 68]. | That camera is `dead` at once; its files are finished; its timing file ends at its last frame; the multi-frame rows after it hold the two live cameras: the time of each such row is the mean of the times of the two live cameras [agent 68]; the two keep recording to the stop; `dead_cameras` holds its ID and `last_frame_number`. Replaced by T-REC-43 (note of 2026-11-20). |
| T-CAP-36 | 3a | fake | One fake stops delivering after `ready`. | `dead` between 2.0 and 2.25 s after its last arrival, not before. |
| T-CAP-37 | 3a | fake | During a recording, one fake goes to 27 fps for 5 s, then back to 30. | One warning with the camera and the rate, from 27 to under 29.1 fps (the first block below the limit can hold slow and normal frames) [agent 72]; the recording continues; a later slow period gives one more warning. |
| T-CAP-38 | 3a | fake | Two failures of one camera, then a group shutdown. | The object has `camera_id`, `stage`, `reason`; the text is `Camera {id} failed during {stage}: {reason}`; the first failure stays; it is in the queue before the flag changes. |
| T-CAP-39 | 3a | fake | Record with the fake source and with the OpenCV fake; give the recorder a frame with a wrong camera ID. | The wrong camera ID is refused with an error (note of 2026-11-20: the CSV column part goes with the old CSV; the refusal is of a take spec whose `camera_id` is not the camera of the process). |
| T-CAP-40 | 3a | fake | A fake source in a real camera process hangs in `open` past the limit, at the reopen after a resolution change, while a second camera streams in `ready` [agent 69]. | The failure arrives with stage `open`; the process exits within the limit plus 2 s; the main process cleans up only that camera; the second camera has no gap above 100 ms. The blocking test: each check, with the exit within 10 times the limit and no gap above 1 s. The `pace` test `test_t_cap_40_the_exit_and_the_gap_are_within_their_tolerance`: the exit within the limit plus 2 s, and no gap above 100 ms (16.1) [ADR-F4N7](../decisions/entries/F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md). |
| T-CAP-41 | 3a | fake | `MANUAL -7`, `AUTO` held at -9, and `RECOMMEND`, with a brightness model in the fake. | The fake gets the values in log2 seconds; `MANUAL` opens with one manual set and no search; `AUTO` opens with one set of -9, then searches after the warm-up; `RECOMMEND` is read as `AUTO`, and it searches ([`camera-requests.md`](camera-requests.md) 1.3b, 1.5). |
| T-CAP-42 | 3a | fake | The fake reports its exposure in auto, with no set through the config; the fake changes its exposure from -6 to -5, its gain from 0 to 4 and its focus from 30 to 40, with no set through the config. | Within 2 s, the status shows `exposure` with `auto: true` and `value: -5`, and the new gain and focus values. |
| T-CAP-43 | 3a | fake | On Windows: no setting, `opencv`, `media_foundation`, a wrong value. Runs only before the last commit of phase 3. Replaced by T-CAP-179 on 2026-12-01. | OpenCV, OpenCV, Media Foundation, an error that names the allowed values. |
| T-CAP-44 | 3a | fake | The OpenCV fake under the shared loop, with a reported rate of 30 and of 0. | Warm-up and rate check in both: with 0, against the requested rate, and `ready` with `measured_fps` within 3 % of 30 [W2]; the ring gets a q90 JPEG with no burned-in stamp (it decodes to the fake image); the BGR ring gets the OpenCV image. |
| T-CAP-45 | 3a | CI | Read `pyproject.toml` and `uv.lock`. | `comtypes==1.5.0` with the marker `sys_platform == "win32"`; locked at 1.5.0. |
| T-CAP-46 | 3a | CI | On the Windows runner: import the Media Foundation module; if `mfplat.dll` loads, call `MFStartup`, enumerate, `MFShutdown`. | The import passes; the interface declarations exist; an enumeration returns a list. |
| T-CAP-47 | 3a | fake | Search the package. | No compiled extension of its own and no `_skellycam_rust` import. |
| T-CAP-48 | 3a | fake | Detection with a fake enumeration that hangs for one device. Windows only [U18]. | The detection child ends; the call returns within the limit plus 2 s with an error; the main process keeps running. |
| T-CAP-49 | 3a | local | Marker `capture_local`. Run the rule of T-RING-31 with the shared loop on the Windows development machine: a camera process paused for 10 s. | Process CPU under 2 % of one core [D48]. It replaces T-RING-31 [W8]. |
| T-CAP-50 | 3a | local | Marker `capture_local`. Run T-RING-46 on the Windows development machine. | It passes [D42, D48]. |
| T-CAP-51 | 3a | hardware | Detect with four cameras connected; then detect again while two of them stream. | Four cameras with new IDs and the `supported_modes` of 7.3; the streaming cameras show no arrival gap above 100 ms. |
| T-CAP-52 | 3a | hardware | Open the C922, the C930e and the Kiyo Pro at 1280x720 MJPG 30 through Media Foundation, one at a time. | Each reaches `ready`; for 300 frames the ring payload is byte-equal to the bytes that the callback copied; the rate check passes. |
| T-CAP-53 | 3a | hardware | Open the generic camera at 1280x720 MJPG 30 in `MANUAL -7`. | `failed`, stage `rate check`, the reason of 10.4 with a measured rate within 0.5 fps of 25.76 [D24] [agent 71]. |
| T-CAP-54 | 3a | hardware | Each camera at each offered MJPG rate at 1280x720: 30 on each camera, 60 on the C922 and the Kiyo Pro [D49, U11]. | For each rate: the measured rate and the check result are recorded; a camera that fails gives the reason of 10.4. |
| T-CAP-55 | 3a | hardware | Each camera opened in a dark room in `AUTO`, with the exposure search at the open [D49]. | For each camera: state, measured rate and reason are recorded; no traceback. |
| T-CAP-56 | 3a | hardware | Another program holds the C930e; apply a group with it and the C922. | The C930e is `failed` with "in use by another program"; the C922 is `ready`. |
| T-CAP-57 | 3a | hardware | Exposure steps -7, -6, -5, -4 on each camera while open. | Each change gives `checking`, then `ready` or `too_slow` as table 10.5 predicts; the Kiyo Pro at -6 is recorded. |
| T-CAP-58 | 3a | hardware | Record with the C922 and the C930e; the user unplugs the C922 at 20 s. | The C922 is `dead` at once; the C930e records to the stop; the manifest has `camera_dead` for the C922, and its file has placeholders to the stop (note of 2026-11-20). |
| T-CAP-59 | 3a | hardware | Compare `sample_ns` and `arrival_ns` for 300 frames per camera. | The difference is recorded per camera; the source applies the `NO_SAMPLE_NS` rule of 4.2 as the recorded values require. |
| T-CAP-60 | 3a | hardware | The comparison run of 16.4 [D48]. | 16.4. |
| T-CAP-61 | 3b | fake | Request YUY2 and NV12 where the fake lists native and synthesized types. | Native types are chosen; a synthesized NV12 is never chosen; a missing format fails at `set mode`. |
| T-CAP-62 | 3b | fake | YUY2 and NV12 fakes with `cv2.imencode`. | The ring gets a q90 JPEG with the chroma of the source (4:2:2 from YUY2, 4:2:0 from NV12). |
| T-CAP-63 | 3b | fake | Sessions with and without an uncompressed camera; count the Quick Sync checks. | No check runs; each uncompressed camera shows `jpeg_encoder` "cv2" [U Q1144]. Before 2026-12-02: one check per app run, only with an uncompressed camera; each camera process gets the result. |
| T-CAP-64 | 3b | fake | Removed on 2026-12-02 with the Quick Sync path of live capture [U Q1144]; its row stays for the record. The encoder fails at frame 200 of a take. | Later frames use `cv2.imencode`; held frames are encoded from the raw frames; no frame is lost; the first frame after the event has `DISCONTINUITY`; the event is counted and logged. |
| T-CAP-65 | 3b | fake | Warm-up frames with 0.5 % and 2 % of Y values outside 16 to 235, with the OS flag "limited". | 0.5 %: limited; 2 %: full; the decision does not change later in the session; the log holds it (note of 2026-11-20). |
| T-CAP-66 | 3b | fake | A YUY2 frame that is 100 bytes short. | Not encoded; slot flagged `CAPTURE_ERROR`. |
| T-CAP-67 | 3b | fake | Record in YUY2 with the BGR ring off (before 2026-12-02: with Quick Sync on) [U Q1144]. | The recorder gets the encoded JPEG (note of 2026-11-20): the `cv2` JPEG, with the same bytes as the ring frame. |
| T-CAP-68 | 3b | hardware | YUY2 640x480 at 30 on the C922 and the C930e; YUY2 1280x720 at 30 on the Kiyo Pro; NV12 1280x720 at 30 on the generic camera. | Each reaches `ready` or fails with a reason; the range decision agrees with the yuy2_range evidence; the software encoder (`cv2.imencode`) is used, and no frame is held (each frame in gives its JPEG out in the same call) [U Q1150 of [ADR-BFP7](../decisions/entries/BFP7-decisions-of-the-user-on-the-hung-camera.md)]. Until 2026-12-03 the condition was "Quick Sync is used on the development machine"; it does not apply while Quick Sync is out of live capture [U Q1140]. |
| T-CAP-69 | 3b | hardware | The 3b recording of 2.2 item 3. | 2.2 item 3. |
| T-CAP-70 | 3b | fake | A group with one fake in YUY2 at a mode rate of 30 and one in MJPG at 60. | The apply fails and opens no camera (D18 with D19). |
| T-CAP-71 | 3c | fake | Build `capture_modes` from the native types of T-CAP-25. | The JSON of 7.4: MJPG and YUY2 both listed, MJPG first; H.264 and RAW `selectable: false` with "never opened"; modes below 29.97 fps `selectable: false` with "below 30 fps"; synthesized NV12 left out. |
| T-CAP-72 | 3c | fake | Set gain and focus, manual and auto, live. | Each value is set and read back; no reopen; state `checking`. |
| T-CAP-73 | 3c | fake | A fake without focus; config with `focus: 40`. | Status `present: false`; the set returns the error text of 11.5. |
| T-CAP-74 | 3c | fake | Record with white balance and power line frequency values in the fake. | Both are in the capture info (step 5d); the fake gets no set call for either (note of 2026-11-20). |
| T-CAP-75 | 3c | fake | Gain and focus in auto; the fake changes their values. | The status shows the new values with `auto: true`. |
| T-CAP-76 | 3c | fake | Comes in the last commit of phase 3 and runs only after it: import the OpenCV source on Windows; search for `SKELLYCAM_WINDOWS_CAPTURE`, `check_framerate_reset`, `draw_doubled_text`. | The import fails on Windows; no name is left outside history documents. |
| T-CAP-77 | 3c | hardware | With auto focus on, read the reported focus value; set manual focus with that value; compare the image before and after [D49]. Exposure is not in this test: no config sets the auto exposure of the camera now. | For each camera: whether the reported value is true, and the image difference, are recorded. |
| T-CAP-78 | 3c | hardware | Set and read back gain and focus; read white balance and power line frequency, on four cameras. | Each control that a camera has reads back the set value; absent ones show `present: false`; the read-only values are recorded. |
| T-CAP-79 | 3c | hardware | Detect the four cameras. | `capture_modes` agrees with the descriptor list of the prototype for each camera. |
| T-CAP-80 | 3a | fake | A fake whose first frame comes 6 s after the first `ReadSample`. | Failed, stage `first frame`, 5.0 to 5.25 s after the first `ReadSample`; the close runs with its bounded steps; the process does not end hard. |
| T-CAP-81 | 3a | fake | Two fakes, no recording; one stops delivering. | It is `dead` and treated as `failed` [U6]: a record start returns 409; an apply reopens only it. |
| T-CAP-82 | 3a | fake | Two fakes are `ready`; a control read of one hangs past its limit, on the control thread [U16]. | That camera reports stage `streaming` and its process ends hard; the main process cleans up only it; the other camera has no gap above 100 ms [U16]. The blocking test: each check, with no gap above 1 s. The `pace` test `test_t_cap_82_the_other_camera_has_no_gap_above_100_ms`: the limit of 100 ms of U16, strict on a real machine; on CI it warns, it does not block (16.1) [ADR-F4N7](../decisions/entries/F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md). |
| T-CAP-83 | 3a | fake | Each fake camera in its own group: (1) a request of 25; (2) a request of 30 for a camera whose detection data has only 15 and 24 at the size; (3) the same, but the detection data shows 30 and the open finds only 24; (4) a request of 29.97 where the camera has 29.97; (5) auto for a camera with 29.97 and 60 at the size. | (1) and (2) get 422 and change nothing; (3) fails, stage `set mode`, "no mode at 30 fps or more"; (4) opens at 29.97; (5) opens at 29.97 [U11]. |
| T-CAP-84 | 3a | fake | Three fakes run at 30 fps: (1) a request asks one for 60; (2) a request changes the size of two cameras, and the open of one fails in the fake. | (1) gets 422, and all three keep running at 30 with unchanged rings; (2) the failing camera is `failed`, the other has the new size, and the third is not touched [U10]. |
| T-CAP-85 | 3a | fake | During a recording, a bounded call of one fake hangs (the control read on the control thread [U16]). Case 1: the recorder of that camera needs 1 s to close its file. Case 2: it needs 8 s. | The failure is reported; case 1: the file is finished, and the process ends hard within 1.5 s of the report; case 2: the process ends hard 5.0 to 5.5 s after the report; in both cases the other cameras keep recording with no gap above 100 ms [U12, U16]. Replaced by T-REC-44 (note of 2026-11-20). |
| T-CAP-86 | 3a | fake | Three fakes with preview; reopen one camera by a change of its resolution. Capture relay messages during the reopen. | Each message holds the newest frame of each camera that has one; the frames of the other two cameras keep advancing while the third is `starting`; the third comes back after `ready` [U13]. |
| T-CAP-87 | 3a | fake | Shared loop with the OpenCV fake on each OS: 60 frames, each 70 ms late (more than 2 x the period). | No reopen: the open count stays 1; each ring JPEG decodes to the fake image, with no stamp [U2]. |
| T-CAP-88 | 3a | hardware | With `SKELLYCAM_WINDOWS_CAPTURE=opencv` in the new loop, open the C922, the C930e and the Kiyo Pro. | Each opens the DirectShow device whose device instance part equals that of the Media Foundation link that detection named for its `camera_id`, and the friendly names agree [U1]. |
| T-CAP-89 | 3b | fake | A YUY2 request at 1280x720 for a fake with YUY2 only at 10 fps there; then at 640x480 where it has 30. | The first gets 422 with "no mode at 30 fps or more"; the second opens [U11]. |
| T-CAP-90 | 3a | fake | A camera is `ready` with `MANUAL -7`. (1) A live exposure change to -5: the fake set call returns an error. (2) The same change: the set returns success, but the read-back is -6. | In both cases: the camera stays `ready`; its config keeps exposure -7 (the test does not check the value that the status reads) [agent 67]; the ring name stays; the apply response has a `control_change_failed` item for that camera; no other camera changes [U14]. |
| T-CAP-91 | 3a | fake | One group: a fake at 30000/1001 and a fake at 30/1; run for a simulated 100 s. Then a request that adds a camera at 60. | The apply response has one `mixed_rate` item with the camera IDs, "29.97 fps", "30 fps" and "about every 33 s"; the log has the text; the group rate is 29.97; the `replaced_count` of the 30 fps camera is 3 (±1); the request with 60 gets 422 [U15]. |

| T-CAP-92 | 3a | hardware | Linux and macOS, counterpart of T-CAP-52 [U21]: open the C922, the C930e and the Kiyo Pro at 1280x720 30 through the OpenCV source, one at a time. | Each reaches `ready`; for 300 frames the ring JPEG decodes to a 1280x720 image; `measured_fps` is within 3 % of 30, also with no reported rate [W2]. |
| T-CAP-93 | 3a | hardware | Linux and macOS, counterpart of T-CAP-54 [U21]: each camera at 1280x720: 30 on each camera, 60 on the C922 and the Kiyo Pro. | For each rate: state, measured rate and failure are recorded; a rate-check failure gives the reason of 10.4. No pass value. |
| T-CAP-94 | 3a | hardware | Linux and macOS, counterpart of T-CAP-53 [U21]: open the generic camera at 1280x720 30. | `failed`, stage `rate check`, the reason of 10.4 with a measured rate within 0.5 fps of 25.76; with no reported rate, the check uses the requested rate [W2]. |
| T-CAP-95 | 3a | hardware | Linux and macOS, counterpart of T-CAP-58 [U21]: record with the C922 and the C930e; the user unplugs the C922 at 20 s. | OpenCV gives no device-removed event: the C922 is `dead` 2.0 to 2.5 s after its last ring frame [agent 76]; the C930e records to the stop; the manifest has `camera_dead` for the C922, and its file has placeholders to the stop (note of 2026-11-20). |
| T-CAP-96 | 3a | hardware | Linux and macOS, counterpart of T-CAP-55 [U21]: each camera opened in a dark room with auto exposure. | For each camera: state, measured rate and reason are recorded; no traceback. |
| T-CAP-97 | 3a | hardware | Linux and macOS, counterpart of T-CAP-57 [U21]: open at `MANUAL -8`; exposure steps -7, -6, -5, -4 while open. | Each change gives `checking`, then `ready` or `too_slow`; with no reported rate, the check uses the requested rate [W2]. States, rates and read-back values are recorded; no predicted state, because table 10.5 holds Media Foundation values and Linux forces auto exposure (14.1) [agent 76]. |
| T-CAP-98 | 3a | hardware | Linux and macOS, counterpart of T-CAP-60 [U21]: the C922, the C930e and the Kiyo Pro at 1280x720 30 through the OpenCV source, lockstep, one recording of 60 s. | Equal frame counts; a group rate from 29.7 to 30.3; for each camera, the gaps of `source_frame_number` equal its replaced count of the stop line. The reference run with the OpenCV loop of today is a separate run. |
| T-CAP-99 | 3a | fake | OpenCV fake [U23]: (1) a request of 25; (2) a request of 30, and OpenCV reports a real rate of 24 after the open; (3) a request of 30, and OpenCV reports no rate. | (1) 422, and no camera opens; (2) failed, stage `set mode`, "no mode at 30 fps or more"; (3) `ready`, with no floor check, and `measured_fps` within 3 % of 30: the check uses the requested rate [W2, agent 59]. |
| T-CAP-100 | 3a | fake | Two OpenCV fakes [U23]: (1) requests of 30 and 60; (2) both requests auto, and OpenCV reports 30 for one and 60 for the other after the open. | (1) 422, and no camera opens; (2) both reach `ready`; a log record at WARNING names both camera IDs, and the apply response has one `mixed_rate` item with both [agent 75, W3]; no camera is closed [agent 56]. |
| T-CAP-101 | 3a | fake | The OpenCV fake delivers 25 fps [U23]. (1) OpenCV reports 30. (2) OpenCV reports no rate. | (1) failed, stage `rate check`, the reason of 10.4 with declared 30.00 and a measured rate within 0.75 fps of 25 [agent 78]; (2) the same: the check uses the requested rate [W2]. |
| T-CAP-102 | 3a | fake | Three OpenCV fakes; one cannot open [U23]. | That camera is `failed` with stage `open`; the other two reach `ready` with preview; a record start returns 409 and names it [D23]. |
| T-CAP-103 | 3a | fake | Two OpenCV fakes record; the grabs of one start to fail, as after an unplug [U23]. | That camera is `dead` 2.0 to 2.25 s after its last ring frame [agent 78]; the other camera keeps recording to the stop; the manifest has `camera_dead` for it [D38, M8] (note of 2026-11-20). |
| T-CAP-104 | 3a | fake | Two OpenCV fakes, two recordings [U23]. (1) The config asks for `AUTO`. (2) The config asks for `MANUAL`; Linux only, because the OpenCV source forces auto exposure there (14.1). | (1) On Windows, the OpenCV source searches ([`camera-requests.md`](camera-requests.md) 1.7), so the camera is in a manual setting and no `auto_control` comes; on Linux and macOS, the OpenCV source leaves the exposure to the camera, so each record start gives the `auto_control` warning for `exposure` one time for each camera [D37]. (2) Each record start gives that warning one time for each camera. |
| T-CAP-105 | 3a | fake | Three fakes; the friendly name of one contains "virtual"; the link of one starts with `\\?\root#` and its name does not contain "virtual". (1) Detect, then apply the three. (2) Apply the three with no detection result. | Detection shows `virtual: true` for the two; both requests get 422 that names the camera; no camera opens; in (2), the apply request ran the detection [W5, agent 79]. |
| T-CAP-106 | 3a | fake | A Media Foundation link in mixed case, in `CameraDeviceInfo` and in `MediaFoundationDeviceInfo` (the second on Windows only [U18]). | The mixed-case and the lower-case link give one `camera_id`, the rule of 7.2; `path` keeps the case [W6]. |
| T-CAP-107 | 3a | fake | Two fakes on a 100 ms grid; one delivers 60 fps from 8 s to 12 s of the clock. | The status shows `replaced_count` above 0; at the end, it equals the count of the stop line and the gaps of `source_frame_number` [W4]. |
| T-CAP-108 | 3a | fake | Three fakes record; one gives device removed, and its close takes 2 s. | It is `dead` before its close starts; the two others record on with no gap above 100 ms [D38, agent 82]. Note of 2026-11-20: the close comes after the end of the recording [M1]. |
| T-CAP-109 | 3a | fake | Two fakes in camera processes; the process of one ends with `os._exit(3)`: (1) at the open; (2) at frame 300 during a recording. | (1) `failed`, stage `open`, and the apply response holds it; the other is `ready`. (2) `dead`, stage `streaming`; the other records on; the stop returns 200 and the manifest has `camera_dead` for it with the exit code (note of 2026-11-20). The reason is "camera process ended (exit code 3)" [agent 81]. |
| T-CAP-110 | 3a | fake | A recording of 10 s; then the control read of one fake hangs. | The process ends hard; after the stop, the manifest has `camera_dead` with the reason "hang" and the `last_frame` of the last row of its sidecar with a block, not `none`, and `camera_file_short` [R4, M5, M8] (note of 2026-11-20; before, the files message of U12). The last row with a block is not before the row of the frame count of that camera that the test reads when it arms the hang; no fixed count of rows [ADR-F4N7](../decisions/entries/F4N7-decisions-of-the-user-on-the-pace-tests-of-fix-lane-6.md). |
| T-CAP-111 | 3a | fake | `OpenCVSource` with a stand-in capture: the loop thread reads 300 frames while a second thread reads the controls. | No two calls on the capture overlap [agent 85]. |
| T-CAP-112 | 3a | fake | Frames 2 to 95 arrive together, 94 ms after frame 1. | `ready`, with `measured_fps` within 3 % of 30; no failure of an empty window [agent 26]. |
| T-CAP-113 | 3a | fake | Two fakes are `ready`; the second delivers 1.6 fps for 12 s, so the first waits at the gate. A live exposure change of the first. | The check ends `ready`, with `measured_fps` within 3 % of 30, not `too_slow` [agent 88]. |
| T-CAP-114 | 3a | fake | Two fakes are `ready`; then the close of all groups. | `CAMERA_GROUP_PUB_SUB_MANAGERS` has no entry for the group; each subscription queue of the group refuses a `put` (it is closed), and the read end of each subscription queue and of the queue of the setup failures is closed (5.9) [ADR-2SX2]. |
| T-CAP-176 | 3a | fake | One push fake `ready` in `MANUAL -7`; a live exposure change after which it delivers 15 fps. | `too_slow`; one INFO line of 10.7 for `the rate check`, with 29 to 32 frames taken, 0 ms waited at the gate, at least 1500 ms waited in the read, and a longest gap of 66 to 68 ms ([ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md), Q1045). |
| T-CAP-177 | 3a | fake | `OpenCVSource` with a stand-in capture: `grab()` returns at once, `retrieve()` waits 20 ms and records the time when it ends. Read 5 frames. | The `arrival_ns` of each frame is at or after the end of its `retrieve()` (10.6, Q1044). |
| T-CAP-178 | 3a | fake | One fake pull source (`counts_delivered_frames` false) at 30 fps, `ready`; a recording; during it the fake delivers 20 fps for 5 s. | No "slow during the recording" warning; at least one INFO line of 10.7 for `the recording block` (10.3, 10.6, Q1043). |
| T-CAP-179 | 3a | fake | `select_capture_source()` with the platform `win32`: no setting, an empty value, `opencv`, `media_foundation`, a wrong value; with the platforms `linux` and `darwin`: no setting and `media_foundation`. Runs only before the last commit of phase 3. | `win32`: Media Foundation, Media Foundation, OpenCV, Media Foundation, an error that names the allowed values; `linux` and `darwin`: OpenCV in each case (14.2, Q1042). |
| T-CAP-180 | 3a | fake | `CameraOrchestrator` with two statuses and 4 spare `CameraStatus()` in each combination of the states of 8.1 for the two; then one fake camera `ready` with THREAD workers, whose camera process holds 4 spare statuses that never change. | `should_grab_by_id` and `largest_gate_count` give the same values with and without the spares; the camera reaches `ready` and its gate count goes up by at least 30 in 1 s of the virtual clock (5.2). |
| T-CAP-181 | 3a | fake | PROCESS workers; two fakes; a group of A `ready`; an apply that selects only B (never in the group); then a take of A and B, and its stop. | 200 with no `cameras_left_out`; the process, the JPEG ring name and the open count of A do not change, and A gets no set call (the set count of the fake, which the processes share); B goes `starting`, `waiting`, `ready`; in one snapshot (A read before and after B, unchanged) the gate counts of A and B differ by at most 1; the take starts and its stop response counts frames for A and B (5.2, 11.3). |
| T-CAP-182 | 3a | fake | Six fakes; a group of the first; an apply for each of the other five, one after the other. | The first four join with no `cameras_left_out`; the fifth answers 200 with one `cameras_left_out` item, its ID and the text of 11.3, and stays out of the group; the next apply has no such item (11.3). |
| T-CAP-184 | 3a | fake | PROCESS workers; A `ready`; B joins through a spare and is `ready`; then B stops delivering (a stall). | While B stalls and is still in the gate, the gate count of A goes up by at most 1 in 0.5 s (B is read after A); after B is `dead`, A takes frames again: A gates on the spare status that B took, so the spare is one status shared by the camera processes (5.2, 11.3). |
| T-CAP-185 | 3a | fake | The restore folder of `unix-capture.md` 4.7.1 (a fake on each OS); A `ready`; B, with its own exposure in auto, joins through a spare. | B's camera process writes B's restore file at its first set: the identity of a joining camera reaches its process (11.3). |
| T-CAP-186 | 3a | fake | A and B `ready`; B is `dead` (device removed); a close of all groups; an apply of A and B with `carry_failures` true; an untick and a tick of B; then a retry of B. Then: with no `carry_failures`; with `carry_failures` and B in `retry_camera_ids`; a plain connect between two closes; B unticked while `dead` before the close and not in the request; one carried camera, then 4 new cameras; 5 `dead` cameras carried; the restore folder. | With the flag: B is in the group, `dead` with its failure, with no camera process and no open of the fake, and the live state lists it; A opens; the untick and the tick keep it `dead`; the retry opens B exactly once, and it is `ready`. With no flag, B opens. With B in the retry list, B opens. After a plain connect the memory is gone, and B opens at a carry. The unticked B is in the unselect state, and a later select keeps it `dead`. The 4 new cameras join with no `cameras_left_out`. Each of the 5 is in the group, `dead`, with no `cameras_left_out`. The carried camera has the identity of its restore file (11.3) [U Q1078]. |
| T-CAP-183 | 3a | fake | Two fakes `ready`; B is `dead` (device removed, a wedge code); an unselect of B, then a select of B with no retry list; then a select of B in `retry_camera_ids`. | After the select: B is in the group, `dead` with its failure, its process does not start (no new open), and the answer has `camera_not_retried` for B; after the retry B opens and is `ready`; A gets no new open (8.3). |
| T-CAP-190 | 3a | fake | `DeviceNotifier` with a fake `api` and a fake event loop with its own clock (no sleep, no wall clock), quiet time 0.2 s, on each OS with the platform read as Windows. One arrival; the clock at 0.1 s, then 0.2 s; a burst of 3 arrivals and 2 removals 20 ms apart on the fake clock; one removal; two arrivals 0.4 s apart. | The filter has `cbSize`, `FilterType` 0, `Flags` 0, `Reserved` 0 and the class `KSCATEGORY_VIDEO_CAMERA`; no `on_change` at 0.1 s, one at 0.2 s; one for the burst, due 0.2 s after its last notification; one for the removal; two for the two arrivals (7.6 items 2, 4). |
| T-CAP-191 | 3a | fake | As T-CAP-190; the callback is called from another thread. | Each call returns 0; the callback thread only hands one call to the loop (`call_soon_threadsafe`); `on_change` runs only when the loop runs, on the thread of the loop, never on the thread of the callback (7.6 item 3). |
| T-CAP-192 | 3a | fake | As T-CAP-190; the fake `CM_Register_Notification` returns 3; then an `api` whose load raises `OSError`. | `start` returns false; one WARNING line that starts "Device notifications are off" and names the code or the error; `stop` calls no `CM_Unregister_Notification`; the server state still reads (`to_state_dict`), with `device_changes` 0 (7.6 item 8) [U Q1064]. |
| T-CAP-193 | 3a | fake | As T-CAP-190: one arrival, then `stop` before the quiet time ends; the fake `CM_Unregister_Notification` calls the callback while it runs; a callback after `stop`; a second `stop`; the fake clock past the quiet time; the count of Python threads before `start` and after `stop`. | No `on_change`; the quiet time is cancelled; `CM_Unregister_Notification` is called once, with the handle of the registration, on the thread of the loop, not on a callback thread; the callback object given to the registration is still held while it runs; the callbacks during and after `stop` return 0 and hand nothing to the loop; the thread count is the same (7.6 items 3, 7). |
| T-CAP-194 | 3a | fake | `DeviceNotifier` with a fake `api`, with the platform read as Linux, then as macOS. | `start` returns false; the fake gets no call; no WARNING line (7.6 item 9). |
| T-CAP-195 | 3a | fake | Windows only (the package `media_foundation/`, [U18]): the detection of 7.1 in its child, with a `FakeDetectionBackend` that logs each `native_modes` call to a file. `known`: cameras A and B with `modes_read` true, camera C with `modes_read` false; the devices are A, B, C and a new camera D. Then no `known`. Then `known` again, with the USB link of A now different from the link recorded at its read (A moved to a USB 2 port). | With `known`: `native_modes` runs for C and D only; A and B keep their modes from `known`, and D has its own modes. With no `known`: it runs for A, B, C and D [U Q1060]. With the changed USB link: A is read again, B is not (7.6 item 6) [13D4 15]. |
| T-CAP-196 | 3a | fake | The test app with the mock manager: `POST /camera/detect?new_only=true`, then `POST /camera/detect`. | The first detection gets the last detection result as `known` and the held cameras as `hold`; the second gets no `known`, and its `hold` is `hung_camera_ids` (7.6 items 6, 17) [U Q1156]. |
| T-CAP-197 | 3a | fake | A real `CameraGroupManager` behind the camera router, with a fake detection: the start; two `device_changed` with no client; a Detect; a rescan whose detection raises; one more `device_changed`. | `device_changes` 0 and `detected_changes` null at the start, so a UI that connects rescans; 2 and null after the changes; 2 and 2 after the Detect; the failed rescan puts back 2; 3 and 2 after the last change, in `to_state_dict()` (7.6 items 5, 12). |
| T-CAP-198 | 3a | fake | Windows only: `DeviceNotifier` with the real `cfgmgr32.dll`; `start`, then `stop`. No device event is made, and no camera is opened, so the test is safe on a CI runner with no camera. | `CM_Register_Notification` returns 0 and a handle that is not null; `CM_Unregister_Notification` returns 0; `start` returns true; no WARNING line (7.6 items 2, 7). |
| T-CAP-199 | 3a | fake | `app_lifespan` with the set-up of `test_shutdown.py` and a fake `DeviceNotifier` that records its calls; the close of the camera groups records too; then, with the kill flag set back to false, a lifespan whose body raises. | The notifier is made and started before the app serves; at the shutdown it stops first, before the close of the camera groups, also when the body raises, and the kill flag is set again (7.6 item 7). Added after the code: a mutation check of item 7 found no test. |
| T-CAP-200 | 3a | fake | A real `CameraGroupManager` behind the camera router; a fake detection that waits until the test releases it; after one `device_changed`, two `new_only` requests at the same time (two UIs). | One detection runs; the second request answers after the first, with the same cameras; `detected_changes` equals `device_changes` (7.6 item 12). |
| T-CAP-201 | 3a | fake | As T-CAP-200 while a recording runs: a `new_only` request, then a Detect with no flag. | The `new_only` request gets HTTP 409 with the text of 7.6 item 15 and runs no detection; the Detect runs (7.6 item 15) (Q1062). |
| T-CAP-202 | 3a | fake | Windows only: the detection of 7.1 in its child with the read log of T-CAP-195. A is held and not in `known` (a `dead` camera that left and came back); B is held and in `known`, read (a `failed` camera that stays plugged in); C is in `known`, read. Then a Detect with no `known`. | No camera is read. A has `modes_read` false and `needs_detect` true. B keeps its modes (60 fps stays offered) and has no `needs_detect`; C keeps its modes. The Detect reads A (7.6 item 13). |
| T-CAP-203 | 3a | fake | As T-CAP-200, with `RETRY_AFTER_S` 0: a rescan whose first pass gives a new camera C with `needs_detect` and whose second pass reads it; then a camera D that fails both passes; then a held camera E with `needs_detect`. | C: two passes, the second with the first result as `known`; C ends with its modes. D: exactly two passes, and D keeps `needs_detect`. E: one pass, no retry for a held camera (7.6 item 14). |
| T-CAP-204 | 3a | fake | A `CameraGroupManager` with a stand-in group: statuses `ready`, `failed` and `dead`, one camera in `removed_failed`, one in `closed_failures`, one in `hung_camera_ids`, one in `released_camera_ids`; then a take that runs. | `held_camera_ids()` gives each of them, the `ready` camera of the group too; `recording()` is false, then true (7.6 items 13, 15, 16, 18) [K9S3 3]. |
| T-CAP-205 | 3a | fake | Windows only: `detect_available_cameras(known=..., hold=...)` with a stand-in for `detect_media_foundation_cameras` that records its arguments (in the style of `test_the_device_list_looks_up_no_usb_link`). | The stand-in gets the same `known` and `hold` (7.6 item 13). |
| T-CAP-206 | 3a | fake | Windows only: the detection of 7.1 in its child with a `FakeDetectionBackend` whose mode read of B hangs; then the same with B in `hold`. | The first detection raises `CaptureFailure` with `hung_camera_id` the `camera_id` of B; the second reads A and C, not B, and returns at once (7.6 item 16). |
| T-CAP-207 | 3a | fake | A real `CameraGroupManager` behind the camera router; a stand-in detection: the first pass of a rescan raises a hang of camera B; then two rescans; then a Detect; then a rescan. | The hung rescan answers 200 after one more pass and puts B in `hung_camera_ids`; each of the next two rescans gets B in `hold`, and the other cameras of its answer update; the Detect gets B in `hold` and lists B with `hung` true; the last rescan still has B in `hold` (7.6 items 16, 17) [U Q1155, Q1156]. Changed on 2026-12-03: before, the hung rescan answered 500 and a Detect read B and cleared the hold. |
| T-CAP-208 | 3a | fake | Windows only: the camera router with a real `CameraGroupManager`, the real `detect_available_cameras` and the detection child that it spawns, with the `FakeDetectionBackend` of T-CAP-195 as the default `backend` (the parent pickles it to the child). (1) A Detect; a rescan with camera A in `closed_failures`; a rescan after the stored result loses camera D. (2) A rescan whose mode read of B hangs; then a rescan. | (1) The Detect reads each camera; the first rescan reads no camera, and A keeps its stored modes with no `needs_detect`; the second rescan reads only D (7.6 items 6, 13). (2) The first rescan answers 200, lists B with `hung` and `needs_detect` true, and `hung_camera_ids` is the `camera_id` of B; the second answers 200 and reads no camera again, not B (7.6 item 16) [U Q1155; changed on 2026-12-03, before: 500]. The whole path from the endpoint to the child, as the third review of lane C ran it. |
| T-CAP-210 | 3a | fake | THREAD workers on the virtual clock, with the spies of the frame path; three fakes in one group from its start; then a take of 30 frames or more. | `first_group_frame` is 0 for each ring; the rule check: each frame that the recorder gets (its `frame_number` g and its `source_frame_number` s) is the ring frame k with the source frame number s of the ring of that camera, and g = `first_group_frame` + k; for each group frame, the ring frame numbers of the three cameras are equal (no change for a camera in the group since its start, [ring 7.9]). Catches: a value of -1 or 1, a value from the ring count. |
| T-CAP-211 | 3a | fake | THREAD workers on the virtual clock, with the spies; A and B `ready`. Four cases, each followed by a take of 30 frames or more: B `dead` (device removed), then "apply again" of B; an untick of B, then a tick; a resolution change of B; C joins through a spare place. | For B (C): `first_group_frame` is more than 0; the rule check of T-CAP-210 passes for each camera; for one group frame, the ring frame numbers of A and B (C) differ, so the ring was made again. Catches: a value one too small or one too large, a host that pairs by ring frame number. |
| T-CAP-212 | 3a | fake | A real `CameraLoop` (the harness of the capture timings tests) in `waiting`, with a stub orchestrator, joins the gate and takes frames. Cases: the gate counts of the others are L - 1 and L; the largest count is L - 1 when the loop reads it and another camera then takes frame L; the own count is above the largest; two loops join at one time with no camera in the gate (largest -1). | `first_group_frame` is the count of the join plus 1: L + 1; L; the own count plus 1; 0 for each of the two loops. The gate count of each ring write equals `first_group_frame` plus its ring frame number. Catches: the smallest count, the own count in place of the largest, a value from the ring count. |
| T-CAP-213 | 3a | fake | A real `CameraLoop` in `waiting` with a real JPEG ring and a reader; the stub orchestrator has a second camera in `starting`, then `ready`. A spy on `set_state`. | While the other camera is `starting`, the loop stays `waiting` and the reader gives -1; at the call of `set_state` that leaves `waiting`, the reader already gives 0 or more, and `head` is still -1; the value never changes after. Catches: a store at the first write, a store at the attach, a creator that writes 0, a reader that keeps its first load. |
| T-CAP-214 | 3a | fake | THREAD workers; three fakes, A and B in the group. The events in order: the start; B `dead` (device removed), its loop ends and the watch closes its ring; "apply again" of B; an untick of B; a tick of B; C joins through a spare place; a resolution change of B; a live exposure change; an apply with no effect; the close. | `ring_generation` is 0 before the start and then changes by 1, 1, 1, 1, 1, 1, 2, 0, 0 and 1; between the untick and the tick the key of B is missing. Catches: no change at the close by the watch or at a spare join, two changes for one call, a change at a live change. |
| T-CAP-215 | 3a | fake | THREAD workers; A and B `ready`. A helper thread runs `_close_rings([B])` under the ring lock, and the reader close of B waits on an event; another thread calls `ring_snapshot()`. | The snapshot thread is still waiting after a join of 0.2 s; after the event it returns the generation plus 1 and the ring names without B. No sleep in the test or in a mutation: a snapshot that does not take the lock returns at once with the old values. Catches: a snapshot without the ring lock. |
| T-CAP-216 | 3a | fake | THREAD workers; a group of two fakes; an untick and a tick of B. | `to_state_dict()` and `GET /camera/group/state` give `ring_generation` equal to the attribute after each event; the state holds no ring name. Catches: a missing field, a stale value. |
| T-CAP-217 | 3a | fake | THREAD workers; a spy on `CameraLoop._process` keeps the gate count of each frame; a test host that knows only `ring_snapshot()`, `ring_generation`, `FrameRingReader` and `host-api.md` 3 to 5 (it never reads `ring_readers`); A and B `ready`; then "apply again" of B, an untick and a tick of B, a join of C through a spare place, and a resolution change of B. | After each event the host reads frames of each new ring; the group frame of each frame that it read is the gate count that the loop gave that frame, so frames that it pairs by group frame have one gate count; the host never reads a reader that it closed. Catches: a generation that does not change at a spare join (the host never attaches C), a value that differs from the gate count. |
| T-CAP-218 | 3a | fake | A manager with two groups (stand-ins whose close returns); `close_camera_groups()`. Also with no manager, and with a manager with no group. | Each returns `{}`; `close_camera_groups` is `close_camera_groups_before_exit`. Catches: a return of `None`. |
| T-CAP-219 | 3a | fake | THREAD workers; a group of A and Z, where the worker of Z gives "alive" after the kill; a second group C (a stand-in). `close_camera_groups()`. | It returns `{"Z": "the camera process still runs after a kill"}` and raises nothing; the rings of A and Z are closed and unlinked; group C is closed and leaves `camera_groups`; the group of A and Z stays in `camera_groups`. Catches: a stop at the first group, rings left open, a raise. |
| T-CAP-220 | 3a | fake | THREAD workers; a group of A and B; the `close_and_unlink` of the ring of A raises `OSError("x")`. By `close_camera_groups()`, then a second close and a new apply; and by `DELETE /camera/group/close/all`, then `GET /camera/group/state` and a second `DELETE`. | The first close returns `{"A": "OSError: x"}`; the ring of B is closed and unlinked; the queues of the group are closed; the group leaves `camera_groups`; the second close returns `{}`; the new apply makes a new group whose cameras are `ready`. The route answers 500 with A one time; the state then has no group; the second `DELETE` answers 200. Catches: a `_close_rings` that stops at A; a group that stays listed after a ring failure. |
| T-CAP-221 | 3a | fake | A real group of A and B whose `_close_cameras` raises `ValueError("x")`; a second group C (a stand-in). | It returns `{"A": "ValueError: x", "B": "ValueError: x"}`; group C is closed. Catches: a camera left out, group C not closed. |
| T-CAP-222 | 3a | fake | THREAD workers; a group of A and B: B is `dead` (device removed), its loop ended and the watch closed its ring before the close. Also `CameraManager.close()` with a worker that ends only after the kill. | The first returns `{}`, and the state before the close shows the failure of B; the second raises nothing. Catches: a dead camera or a late exit counted as a failure to close. |
| T-CAP-223 | 3a | fake | Group 1 (a stand-in) whose close raises `CamerasNotClosed({"Z": ...})`, group 2 (a stand-in) that closes. `close_all_camera_groups()`; `DELETE /camera/group/close/all`. | `close_all_camera_groups` closes group 2, then raises one `CamerasNotClosed`, a `RuntimeError`, that carries `{"Z": ...}`; the route answers 500 with Z in its detail. Catches: a route that answers 200, a raise before group 2. |
| T-CAP-224 | 3a | fake | `CameraOrchestrator` with A and B `ready` (gate counts 5 and 5, then 5 and 6) and C `waiting`; then also D `starting`. | With C `waiting` and no camera `starting`, `should_grab_by_id` is false for A, B and C; with D `starting`, A and B follow the count rule again (5.2). Catches: a gate that lets a camera take a frame while another camera joins. |
| T-CAP-225 | 3a | fake | THREAD workers, with the spies; A and B `ready`; A `dead` (device removed), then B `dead` after more frames; one "apply again" of both; then a take. | Both values are 0 or more; the rule check of T-CAP-210 passes for both; when the values differ (the order of the two joins decides it), the ring with the lower value has frames whose group frame is below the value of the other ring (no partner). Catches: a join that makes the values disagree with the gate counts. |
| T-CAP-226 | 3a | fake | Removed on 2026-12-03 [U Q1153] (Quick Sync left live capture, [U Q1140]); its row stays for the record. The item that brings Quick Sync back restates the pairing rule with a test [U Q1153]. It made a real `CameraLoop` of a YUY2 camera with the fake Quick Sync encoder (it held one frame) join the gate and take frames. | It asserted: at each ring write the gate count is `first_group_frame` plus the ring frame number, and the frame is the frame that the loop read one pass before. It cannot run now: `FrameEncoder` has no Quick Sync argument, and no live encoder holds a frame. |
| T-CAP-227 | 3a | fake | THREAD workers; a group of A and B. `_close_rings([A, B])` where the reader close of A raises `OSError`; `_close_rings` where it raises a `BaseException` of the test; `_open_rings` of two cameras where the attach of the second reader raises. | Each call changes `ring_generation` by 1; the first records the failure of A and still closes B; the other two raise. Catches: a generation that a raise skips. |
| T-CAP-228 | 3a | fake | THREAD workers; a group of A and B; the `close_and_unlink` of the ring of B raises `OSError("x")`; B goes `dead` (device removed), and the watch closes its ring; then `close_camera_groups()`. | It returns `{"B": "OSError: x"}`. Catches: a failure of the watch path that the close result loses. |
| T-CAP-229 | 3a | fake | `CameraManager` with a stand-in worker of camera1 that gives "alive" after the kill; "apply again" of camera1 (`restart_camera`) with a new stand-in worker; then `close()`. | `close()` raises `CamerasNotClosed` with camera1 and the text of 6; the new worker is closed. Catches: an old process that a retry dropped. |
| T-CAP-230 | 3a | fake | `CameraManager` with a stand-in worker of camera1 that gives "alive" after the kill; an untick of camera1 (`remove_camera`); then `close()`. | `close()` raises `CamerasNotClosed` with camera1 (the id of the unticked camera) and the text of 6. Catches: a zombie of `removed_workers` with no id. |
| T-CAP-231 | 3a | fake | THREAD workers on the virtual clock; a group of A, B and C, where C delivers 5 frames per second (its start lasts until the limit of 15 s) and B stops delivering frames after its warm-up, in `waiting`. A reader of the ring of B. | The reader gives -1 while B is `waiting`; B goes `dead`; the reader then gets `CLOSED`, and the value was never set. Catches: a ring at -1 that stays open after its camera died. |
| T-CAP-232 | 3a | fake | THREAD workers; A and B `ready`; a resolution change of B, in a thread; `_open_rings` of the group waits on an event before it opens the new ring; another thread calls `ring_snapshot()`. | The snapshot thread is still waiting after a join of 0.2 s; after the event it returns the generation plus 2 and the new ring name of B: no snapshot sees B missing. No sleep: an open outside the lock of the close gives a snapshot without B. Catches: a close and an open of a mode change in two holds of the lock. |
| T-CAP-233 | 3a | fake | THREAD workers; A and B `ready`; the `close_and_unlink` of the ring of B raises `OSError("x")`; an untick of B; then `close_camera_groups()`. | The apply answers 200 with one warning item of the kind `ring_not_closed` that names B with the text; the key of B left `ring_infos`; the close returns `{"B": "OSError: x"}`. Catches: a failure that the apply hides or raises. Also: untick, tick and untick B again with the same failure text: each untick answers one item; and a failure of the watch before an apply is no warning of that apply. |
| T-CAP-234 | 3a | fake | THREAD workers; one camera A, unticked, so the group has no camera in its configs; its `_close_cameras` raises `ValueError("x")`. Then the same with no unticked process left; and a stand-in group with no camera whose close raises. | The result is `{"A": "ValueError: x"}`, then `{"group:<id>": "ValueError: x"}`, then a key `group:<id>` for the stand-in: never `{}`. Catches: a failed close reported as all closed. Also: an error outside the close of the cameras (its `await_take_end`) of a group with only the unticked A is keyed by A. |
| T-CAP-245 | 3a | fake | `real_router` (a real `CameraGroupManager` behind the camera router) with a stand-in detection that records each pass: the first pass of a rescan raises a hang of B (`hung_camera_id`); the second pass gives A (stored), B (held) and a new camera C with modes. Prevents: the other new cameras stay out of the list until the next plug. | HTTP 200; exactly two passes; the second has B in `hold`; the answer lists A, B and C; B has `hung` true, `needs_detect` true and `modes_read` false; C has its modes; `hung_camera_ids` is {B}; `detected_changes` equals `device_changes`; the stored result is the answer (7.6 item 16) [U Q1155]. |
| T-CAP-246 | 3a | fake | As T-CAP-245, with `RETRY_AFTER_S` 0. (1) The first pass hangs on B, the second hangs on C. (2) The first pass hangs on B; the second gives D with `needs_detect` (a failed read); the retry pass reads D. Prevents: a request with no end. A stand-in pass after the second gives an empty list, so a third pass fails the test and does not loop. | (1) HTTP 500; exactly two passes; `hung_camera_ids` is {B, C}; `detected_changes` is back to its value before; the stored result does not change. (2) HTTP 200; exactly three passes; B is in `hold` in the second and the third; D ends with its modes (7.6 items 14, 16) [K9S3 2]. |
| T-CAP-247 | 3a | fake | `real_router`: B in `hung_camera_ids`; a Detect with a stand-in that gives A and C read and B held. Then a Detect whose first pass hangs on C (C hangs for the first time). Prevents: each Detect waits 5 to 7 s on the hung camera and fails. | The first Detect: one pass, its `hold` is {B} with no `known`; HTTP 200; B has `hung` true, `needs_detect` false and `modes_read` false; A and C have their modes; `hung_camera_ids` is still {B}. The second: HTTP 200 after one more pass; C has `hung` true and `needs_detect` false; `hung_camera_ids` is {B, C} (7.6 items 16, 17) [U Q1156, Q1163]. |
| T-CAP-248 | 3a | fake | Windows only: the `real_path` fixture of T-CAP-208 (the endpoint, the real `detect_available_cameras` and its child), with a `FakeDetectionBackend` whose mode read of B hangs and a read log. A rescan; a rescan after one more `device_changed`; two Detects; then `device_changed` with the removal link of B, a rescan, `device_changed` with no link (the arrival), a rescan. Prevents: a second mode read of a hung camera with no act of the user. | The read log has exactly one `native_modes` call for B over the eight requests; each request answers 200; B has `hung` true until the removal, then `hung` false, `needs_detect` true and `modes_read` false; B is in `released_camera_ids` after the removal (7.6 items 16 to 18) [U Q1155, Q1156, Q1161]. |
| T-CAP-249 | 3a | fake | `DeviceNotifier` with the `FakeCfgmgr32` and the `FakeLoop` of T-CAP-190, extended so that the fake calls the callback with an action, a `CM_NOTIFY_EVENT_DATA` that holds a link, and an `EventDataSize`. A real `CameraGroupManager` with B in `hung_camera_ids`. A removal (action 1) with the link of B in upper case; an arrival (action 0) with the link of B; a removal of another link; a removal with a null `EventData`; a removal of B with `EventDataSize` 25, and one whose size cuts the link before its null character (the bytes after the size hold the rest of the link and a null); a removal and an arrival of B 20 ms apart (one burst). Prevents: a replug that does not make the camera eligible, a release with no replug, and a read past the event data. | The removal of B moves B from `hung_camera_ids` to `released_camera_ids` at the end of the quiet time and adds 1 to `device_changes`; the arrival alone, the other link, the null data and the two short sizes release nothing but still add 1, and the callback reads no byte past `EventDataSize`; the burst gives one `on_change` whose `removed` holds the link of B in lower case; each callback returns 0 and does no more than hand one call to the loop (7.6 items 3, 4, 5, 18) [K9S3 3]. |
| T-CAP-250 | 3a | fake | `real_router` with a stand-in detection; B in `hung_camera_ids`. A rescan whose device list holds B; a Detect whose device list holds B; a rescan that raises (a failed detection) and whose list would not hold B; the check after a failed start (`modes=False`) with a list without B; a rescan whose device list does not hold B; a rescan whose list holds B again; a Detect. Prevents: a release with no unplug, and an automatic read after a release. | B stays in `hung_camera_ids` after the first rescan, the Detect, the failed rescan and the `modes=False` list; the rescan without B moves B to `released_camera_ids`; the next rescan has B in `hold`, does not read B, and lists B with `needs_detect` true and `hung` false; the Detect reads B, and B leaves `released_camera_ids` (7.6 item 18) [U Q1156, Q1161] [K9S3 3]. |
| T-CAP-251 | 3a | fake | A real `CameraGroupManager`, a stand-in group (a stand-in for `_create_and_start` and for a running group, no camera process) that records each open and whether `detect_lock` is held at each open, and a stand-in detection that records its arguments and whether the lock is held while it runs. The router endpoint and the manager run on one event loop. An apply that selects a camera that the stored result does not hold; then an apply whose detection hangs on B (not selected) in its first pass. Prevents: an apply that reads a held camera, or reads at the same time as a rescan. | The detection runs with the lock held; each open of the stand-in group sees the lock free; `known` is the stored result and `hold` is `held_camera_ids()` (with `released_camera_ids`); the result replaces the stored result; `detected_changes` does not change. The hang: one more pass with B in `hold`, B in `hung_camera_ids` with `needs_detect` true in the stored result, and the apply goes on (7.6 items 12, 16, 19) [U Q1158] [K9S3 4, 7]. |
| T-CAP-252 | 3a | fake | As T-CAP-251, B in `hung_camera_ids` and in the stored result. An apply with no group that selects only B, with the real whole-request check; an apply with no group that selects A and B; an apply to the group that selects B; the same with B in `retry_camera_ids`; then B moved to `released_camera_ids` (7.6 item 18) and an apply that selects B (a tick). Prevents: a tick or "Update Cameras" opens a hung camera. | The apply of B alone gets HTTP 422, makes no group and opens nothing. The stand-in group gets no open of B in the next three; each answer has one warning item `camera_hung` that names B, with the text of 7.6 item 19; A opens. After the release, B opens, and B leaves `released_camera_ids` (7.6 items 18, 19) [U Q1160, Q1161] [K9S3 5]. |
| T-CAP-253 | 3a | fake | `real_router` with the stand-in group of T-CAP-251 and a stand-in detection that waits until the test releases it; each request runs under a test limit of 10 s that only fails a hang. (a) An apply that needs a detection while a rescan waits in its detection. (b) A rescan while the detection of an apply waits. (c) A rescan while an apply waits in a stand-in open (its detection done). (d) A Detect while a rescan waits. (e) A Detect while the detection of an apply waits; then an apply while a Detect waits. Prevents: a deadlock on the detection lock. | (a) The apply waits; after the release of the rescan, its own detection runs; both answer 200. (b) The rescan waits, then runs its own detection (the apply did not change `detected_changes`); both answer. (c) The rescan does not wait for the open; it answers while the open is held. (d) The Detect runs after the rescan. (e) Each second request waits; a second Detect runs its own detection, and a second apply uses the result of the Detect and runs none [31CX 6]; both answer. In each case one detection runs at a time, and the lock is free at the end (7.6 item 12) [U Q1158] [K9S3 7]. |
| T-CAP-254 | 3a | fake | As T-CAP-253, with a record start that the test can hold. (a) A record start while a rescan waits in its detection. (b) A Detect waits in its detection; a rescan waits for the lock; a take starts; the Detect is released. (c) During a take, an apply to the group that selects a camera that the stored result does not hold. (d) A Detect waits in its detection; an apply to the group that needs a detection waits for the lock; a record start comes. Prevents: a mode read during a take, and a take start that waits for a detection. Also (c) with no take object and a camera of the group whose status records. | (a) The start answers while the detection is held; the rescan then answers 200 (it started before the take). (b) The rescan gets HTTP 409 with the text of 7.6 item 15 and runs no detection. (c) HTTP 409 "A recording runs or starts: no change is possible", and the stand-in is not called. (d) The record start gets HTTP 409 at once (`request_runs` is set), with no wait; after the release the apply runs its detection and answers 200 (7.6 items 12, 15, 19) [U Q1162] [K9S3 6, 7]. In (c) with a recording camera: HTTP 409 that ends with "recording cameras: A", no detection, and the flag clear [31CX 4]. |
| T-CAP-255 | 3a | fake | As T-CAP-251: an apply with a group that selects A and a new camera B that the stored result does not hold; the first pass of its detection hangs on B; the second pass gives A and B held. Prevents: the request that found the hang opens the camera that hung. | The stand-in group gets no open of B; the answer has the warning `camera_hung` that names B; A opens; B is in `hung_camera_ids` (7.6 items 16, 19) [U Q1160] [K9S3 4, 5]. |
| T-CAP-256 | 3a | fake | `real_router` with a stand-in detection that records each pass and each read: the first pass of a rescan hangs on B (the hang knocks B off USB); the second pass has no B in its device list; then B comes back: a rescan whose list holds B; a second such rescan; a Detect. Prevents: a hang that drops the camera off USB and an automatic re-read when it comes back. | The first rescan answers 200; B goes into `hung_camera_ids` first, then moves to `released_camera_ids` by the list of the second pass; the two rescans after B comes back have B in `hold`, do not read B, and list B with `needs_detect` true and `hung` false; only the Detect reads B (7.6 items 16, 18) [U Q1161] [K9S3 3]. |
| T-CAP-257 | 3a | fake | `real_router` with a stand-in detection that waits in its first pass until the test releases it, then raises a hang of B. While it waits, `device_changed` with the removal link of B; then the release; the second pass lists B. Prevents: a removal during the hang that frees the camera that hung. | After the request, B is in `hung_camera_ids` and not in `released_camera_ids`; the next rescan has B in `hold` and lists B with `hung` true (7.6 item 18) [K9S3 3]. |
| T-CAP-258 | 3a | fake | As T-CAP-253: a rescan waits in its detection; an apply to the group that needs a detection waits for the lock; a close of all groups; the rescan is released. Then the same with no group (the apply makes a group). Prevents: an apply that opens cameras after the user closed them. | Each apply answers HTTP 409 "The cameras were closed while the request ran. Send the request again." after its detection; the stand-in group gets no open; `request_runs` and `creating` are clear at the end (7.6 item 19) [K9S3 6]. |
| T-CAP-259 | 3a | fake | `real_router` with a stand-in detection: B in `released_camera_ids`; a Detect whose first pass hangs on B; then a rescan. Then B in `released_camera_ids` again and an apply that selects B, whose stand-in open fails. Prevents: a released camera that hangs again stays eligible, and a failed open keeps it eligible. | The Detect answers 200 after one more pass; B is in `hung_camera_ids` and not in `released_camera_ids`, and its row has `hung` true; the rescan has B in `hold` and lists B with `hung` true. After the failed open, B is not in `released_camera_ids` (7.6 items 16 to 18) [U Q1161, Q1163] [K9S3 3]. |
| T-CAP-260 | 3a | fake | As T-CAP-251, on one event loop. (a) The test holds `detect_lock`; an apply to the group that needs a detection waits for it; the task of the apply is cancelled. (b) An apply with no group whose detection hangs twice (HTTP 500). (c) The same as (b) for an apply to the group. (d) An apply to the group that needs no detection, with no other request. After each, a record start. Prevents: a flag that stays set and blocks each later take or apply, and a request that refuses itself. | (a) to (c): `request_runs` and `creating` are clear after the request ends, and the record start succeeds. (d) The apply succeeds: its own `request_runs` does not refuse it (7.6 item 19) [K9S3 6]. A third pass of the stand-in detection answers an empty list, so a loop fails the test and does not hang it. |
| T-CAP-261 | 3a | fake | The stand-in group of T-CAP-251 with A; F in `closed_failures`, B in `hung_camera_ids`, R in `released_camera_ids`, F and R in the stored result; a stand-in detection that lists A, B, F, N and R. A Detect with no `user_act`, then a Detect with `user_act`. Prevents: the automatic Detect of a UI that finds an empty list reads a released camera (review finding 1). | The first detection gets A, B, F and R as `hold` and the stored rows of A, F and R as `known`; N is read, R is not, B is `hung`, and R stays in `released_camera_ids`. The second gets A and B as `hold` and the stored row of A as `known` [U Q1165]; R is read and leaves the set (7.6 items 13, 17, 18) [U Q1161] [31CX 1]. |
| T-CAP-262 | 3a | fake | The stand-in detection of T-CAP-257: it waits in its first pass, then raises a hang of B. A rescan is cancelled while the pass waits; then the pass ends. Prevents: a hang that is lost when its request ends first (review finding 4). | B goes into `hung_camera_ids` when the thread ends; the next rescan holds B and lists it with `hung` (7.6 item 16) [31CX 2]. |
| T-CAP-263 | 3a | fake | The stand-in group of T-CAP-251 with A and O ready, F `failed` and D `dead`; A in the stored result with a mark, O with no stored modes; B in `hung_camera_ids`; a stand-in detection that lists A, O, F, D, B and N and keeps a `known` row with modes, as the backend. A Detect of the user; an automatic Detect; a rescan; an apply that needs a detection. Prevents: a detection reads an open camera (review finding 2). | The Detect of the user holds A, O and B and passes the stored rows of A and O as `known`; the row of A is its stored row; O has `modes_read`, `needs_detect` and `hung` false; F, D and N are read; B is `hung`. Each other detection holds A and O and gives the stored row of A (7.6 items 13, 17, 19) [U Q1165] [31CX 6]. |
| T-CAP-264 | 3a | fake | As T-CAP-263 with A open and M, P in the stored result. (a) A Detect waits in its detection; an apply selects A and M (no detection needed). (b) An apply that opens P waits in a stand-in open; a Detect runs. (c) A Detect waits in its detection; A closes; the Detect ends; a second Detect. Prevents: a camera that opens or closes while a detection reads it. | (a) No open while the Detect waits; the Detect holds only A (the state at the start of its pass); then the apply opens M with the lock free; `opening_camera_ids` is empty at the end. (b) The Detect holds P while the open runs; the set is empty after the apply. (c) The first Detect holds A; the second does not (7.6 items 12, 17) [U Q1166] [31CX 6]. |
| T-CAP-265 | 3a | fake | The stand-in group of T-CAP-251 with A and F, F `failed`; a Detect of the user whose first pass hangs on F; then "Update Cameras" with A and F and `retry_camera_ids` F; the group records each apply. Prevents: a hung camera of a group that a retry opens. | F is `hung` and still in the configs of the group; the answer has a `camera_hung` item for F; the group gets no F (7.6 items 17, 19) [U Q1165] [31CX 6]. |
| T-CAP-266 | 3a | fake | As T-CAP-264: an apply that opens P waits in a stand-in open; a rescan; an automatic Detect. Then P in `opening_camera_ids` (one group runs at a time, so the test puts it there) and an apply that needs a detection. Prevents: a camera that is being opened is read by a detection that is not the Detect of the user (review of the fix round, item 2). | The rescan, the automatic Detect and the detection of the apply each hold P (7.6 items 13, 17) [31CX 6]. |
| T-CAP-267 | 3a | fake | A stand-in group with A `too_slow`, F `failed`, H `failed` and in `hung_camera_ids`; the real `fall_back` with A, F and H as `slow`, then the real start of the fall back of the watch; the apply records its retry list. Prevents: a fall back that starts a hung camera, or a camera that no detection holds (review of the fix round, item 3). | The fall back inside an apply retries A and F, not H; the fall back of the watch retries no camera (7.6 items 17, 19; `camera-requests.md` 2.4a items 3, 5) [31CX 6]. |
| T-CAP-268 | 3a | fake | A real `CameraGroupManager`; its `_create_and_start` makes a real `CameraGroup` (no IPC, no camera process) with A and H `failed`; then a Detect of the user whose first pass hangs on H; a removal of H; a second hang of H; `fall_back` with A and H after each step. Prevents: a group that does not see a later hang, because the manager rebinds the set or the group has its own set (review of the fix round, item 1). | The retry list is A, then A and H after the release, then A after the second hang (7.6 items 16, 18, 19) [31CX 6]. |

T-CAP-92 to T-CAP-104 come from the answers U21 and U23 of the user; their step is 3a. T-CAP-92 to
T-CAP-98 are retired on 2026-11-20 (item 10 of ADR-22EJ); their rows stay for the record.

Changed on 2026-11-20 ([`camera-requests.md`](camera-requests.md) 1.10): each test that does not name an exposure mode uses `MANUAL -7`,
so that the new default `AUTO` does not change its result. `SLOW_REASON` of
`skellycam/tests/capture/capture_hardware.py` takes the form of 10.4. The tests of the public pause
route in `skellycam/tests/capture/test_camera_control_contract.py` and `skellycam/tests/capture/test_camera_router.py`
check the 404 of T-REQ-48 in place of the pause. T-CAP-114 comes with 5.9 (ADR-2SX2); its step is 3a. T-CAP-105 to
T-CAP-113 come with the fixes of the review of the 3a code (W4 to W6, [ADR-6EKB](../decisions/entries/6EKB-choices-of-the-3a-review-fixes.md)); their step is 3a.
T-CAP-176 to T-CAP-178 come with 10.6 and 10.7 on 2026-12-01
([ADR-N5HR](../decisions/entries/N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md)); their
step is 3a, and the counts of 16.6 do not hold them.
T-CAP-180 to T-CAP-186 come with the spare places on 2026-12-01 ([ADR-H6MG](../decisions/entries/H6MG-decisions-of-the-user-on-the-second-ui-review-findings.md)); their step is 3a, and the counts of
16.6 do not hold them.
T-CAP-190 to T-CAP-208 come with the device notifications of 7.6 on 2026-12-02 (Q1064 of ADR-H6MG,
[ADR-13D4](../decisions/entries/13D4-choices-of-the-hot-plug-lane.md)); their file is
`skellycam/tests/capture/test_device_notifications.py`, their step is 3a, and the counts of 16.6 do not hold them.
T-CAP-245 to T-CAP-268 come with the hung camera rules of 7.6 items 12 and 16 to 19 on 2026-12-03 (Q1155, Q1156,
Q1158 to Q1163 of [ADR-BFP7](../decisions/entries/BFP7-decisions-of-the-user-on-the-hung-camera.md),
[ADR-K9S3](../decisions/entries/K9S3-choices-of-the-hung-camera-design-lane.md)). Their file is
`skellycam/tests/capture/test_device_notifications.py`, their step is 3a, and the counts of 16.6 do not hold them.
T-CAP-261 and T-CAP-262 come from the first review of the build [31CX 1, 2], and T-CAP-263 to T-CAP-268 from
Q1165 and its review [31CX 6]; T-CAP-196, T-CAP-204, T-CAP-207, T-CAP-208, T-CAP-253, T-CAP-260 and T-CAP-261
changed.
No test opens a camera or runs the real detection backend.
T-CAP-179 comes with the Windows default on 2026-12-01
([ADR-8KZZ](../decisions/entries/8KZZ-decision-of-the-user-media-foundation-is-the-default-on-windows.md)) and
replaces T-CAP-43; its step is 3a, and the counts of 16.6 do not hold it.
T-CAP-210 to T-CAP-234 come with the first public-API lane on 2026-12-02 ([ADR-7YBD](../decisions/entries/7YBD-decisions-of-the-user-on-the-first-public-api-lane.md), Q1129 to
Q1131; design [ADR-241P](../decisions/entries/241P-choices-of-the-design-of-the-first-public-api-lane.md), proposed); `host-api.md` 8 lists them. Their step is 3a, and the counts of 16.6
do not hold them.

### 16.3 Hardware tests of D49

T-CAP-54 (each offered MJPG rate at 720p: 30 on each camera, and 60 on the C922 and the Kiyo Pro
[U11]), T-CAP-55 (a dark room with the exposure search) and T-CAP-77
(the auto focus value and the image after the switch to manual) are the hardware tests of D49. They record
results. They have no fixed pass value, because the decisions do not give one.

### 16.4 Comparison run [D48]

- The run is not a gate for the default source on Windows: the user made Media Foundation the default
  before it (14.2, Q1042 of [ADR-8KZZ](../decisions/entries/8KZZ-decision-of-the-user-media-foundation-is-the-default-on-windows.md)).
  It stays item 3 of the done list of step 3a (2.1) and the gate for the deletion of the OpenCV source on
  Windows (D8).
- Three cameras: the C922, the C930e and the Kiyo Pro, at 1280x720 MJPG 30 fps, lockstep, lights on,
  one recording of 60 s for each run [agent 40].
- The reference run uses the OpenCV loop of today: the last commit of `dom/native-jpeg` before phase
  3, in a second worktree, as the comparison of step 2a did [agent 40].
- The native run uses the shared loop with the Media Foundation source.
- Pass, for the native run: equal frame counts across cameras; a group rate within 1 % of 30 fps
  (29.7 to 30.3); for each camera, the gaps of `source_frame_number` equal the increase of its
  `replaced_count`, both from the first frame that the camera takes in the gate (5.2) [D48]. The OpenCV run is the reference
  [U3].
- The result goes to an evidence entry, as the summary of the 2026-11-18 comparison in
  `decisions/open-work.md`.

### 16.5 Decision to tests

| Decision | Tests |
|---|---|
| D1 | T-CAP-46, T-CAP-47 |
| D2 | T-CAP-52, T-CAP-62, T-CAP-63, T-CAP-64, T-CAP-66, T-CAP-68, T-CAP-69 |
| D3 | no test: the method of the spec; section 16.1 applies it |
| D4 | T-CAP-26, T-CAP-71 |
| D5 | no test: the order of the phases |
| D6 | T-CAP-01, T-CAP-08, T-CAP-44 |
| D7 | T-CAP-45, T-CAP-46 |
| D8 | T-CAP-76, T-CAP-179 (T-CAP-43 until 2026-12-01) |
| D9 | T-CAP-09, T-CAP-10, T-CAP-67 |
| D10 | T-CAP-40, T-CAP-48, T-CAP-80, T-CAP-82, T-CAP-85 |
| D11 | T-CAP-24, T-CAP-51 |
| D12 | T-CAP-52 (opens by path); no index call exists in the source |
| D13 | T-CAP-19, T-CAP-22, T-CAP-23, T-CAP-56 |
| D14 | T-CAP-25, T-CAP-51, T-CAP-71, T-CAP-79 |
| D15 | T-CAP-26, T-CAP-83 |
| D16 | T-CAP-27, T-CAP-83 |
| D17 | T-CAP-28 |
| D18 | T-CAP-29, T-CAP-70, T-CAP-84, T-CAP-91 |
| D19 | T-CAP-61, T-CAP-70 |
| D20 | T-CAP-12 |
| D21 | T-CAP-13, T-CAP-14, T-CAP-65 |
| D22 | T-CAP-15, T-CAP-16, T-CAP-17 |
| D23 | T-CAP-19, T-CAP-20, T-CAP-21 |
| D24 | T-CAP-17, T-CAP-53 |
| D25 | T-CAP-18, T-CAP-20, T-CAP-53 |
| D26 | T-CAP-02, T-CAP-03, T-CAP-04, T-CAP-05 |
| D27 | T-CAP-05, T-CAP-06 |
| D28 | T-CAP-07, T-CAP-59 |
| D29 | T-CAP-41 |
| D30 | T-CAP-42, T-CAP-75, T-CAP-77 |
| D31 | T-CAP-30, T-CAP-72, T-CAP-90 |
| D32 | T-CAP-31, T-CAP-57 |
| D33 | T-CAP-32 |
| D34 | T-CAP-11 |
| D35 | T-CAP-41 |
| D36 | T-CAP-33 |
| D37 | T-CAP-34 |
| D38 | T-CAP-35, T-CAP-36, T-CAP-58, T-CAP-81, T-CAP-82, T-CAP-108, T-CAP-109 |
| D39 | T-CAP-37 |
| D40 | T-CAP-38 |
| D41 | T-CAP-39 |
| D42 | T-CAP-50 |
| D43 | T-CAP-72, T-CAP-73, T-CAP-74, T-CAP-78 |
| D44 | T-CAP-74, T-CAP-78 |
| D45 | T-REQ-50 to T-REQ-59 (the USB link label of [`camera-requests.md`](camera-requests.md)) |
| D46 | T-CAP-44; hardware: no test until phase 0 [D46] |
| D47 | T-CAP-46; the jobs of section 15 run the fake tests |
| D48 | T-CAP-49, T-CAP-50, T-CAP-52, T-CAP-53, T-CAP-60 |
| D49 | T-CAP-54, T-CAP-55, T-CAP-77 |
| U1 | T-CAP-88 |
| U2 | T-CAP-87; T-CAP-76 (names gone on Windows) |
| U3 | T-CAP-60 |
| U4 | T-CAP-35 |
| U5 | T-CAP-10 |
| U6 | T-CAP-81 |
| U7 | T-CAP-29, T-CAP-70 |
| U8 | T-CAP-71 |
| U9 | T-CAP-38 |
| U10 | T-CAP-84 |
| U11 | T-CAP-25, T-CAP-27, T-CAP-54, T-CAP-71, T-CAP-83, T-CAP-89 |
| U12 | T-CAP-85 |
| U13 | T-CAP-86 |
| U14 | T-CAP-90 |
| U15 | T-CAP-91 |
| U16 | T-CAP-82, T-CAP-85, T-CAP-42 |
| U17 | T-CAP-15 (warm-up count, `measured_fps`), T-CAP-29 and T-CAP-83 (detection data), T-CAP-50 (T-RING-46) |
| U18 | T-CAP-22, T-CAP-23, T-CAP-24, T-CAP-48 (Windows only) |
| U19 | no test: the API entry [ADR-HP7D](../decisions/entries/HP7D-python-api-of-capture-as-the-3a-tests-assume-it.md) |
| U20 | the jobs of section 15; T-CAP-45 and the OpenCV-source tests on three systems |
| U21 | T-CAP-92 to T-CAP-98 |
| U22 | no test: the parity table of 16.7 |
| U23 | T-CAP-99 to T-CAP-104 |
| W1 | no test: the acceptance of items 65 to 78 |
| W2 | T-CAP-44, T-CAP-99, T-CAP-101; hardware: T-CAP-92, T-CAP-94, T-CAP-97 |
| W3 | T-CAP-100 |
| W4 | T-CAP-107 |
| W5 | T-CAP-105 |
| W6 | T-CAP-106 |
| W7 | `skellycam/tests/capture/test_utf8_console.py` |
| W8 | T-CAP-49 (T-RING-31 is retired) |

### 16.6 Counts

By step and kind. A cell gives the tests on Windows / Linux / macOS (16.1, 16.7) [U18, U20, U21].

| Step | fake | hardware | CI | local | Total |
|---|---|---|---|---|---|
| 3a | 72 (72 / 67 / 67) | 18 (11 / 7 / 7) | 2 (2 / 1 / 1) | 2 (2 / 0 / 0) | 94 (87 / 75 / 75) |
| 3b | 9 (9 / 9 / 9) | 2 (2 / 0 / 0) | 0 | 0 | 11 (11 / 9 / 9) |
| 3c | 6 (6 / 5 / 5) | 3 (3 / 0 / 0) | 0 | 0 | 9 (9 / 5 / 5) |
| All | 87 (87 / 81 / 81) | 23 (16 / 7 / 7) | 2 (2 / 1 / 1) | 2 (2 / 0 / 0) | 114 (107 / 89 / 89) |

T-CAP-80 to T-CAP-114 are at the end of the table; their step is in the table. T-CAP-106 runs on each
system; its case for `MediaFoundationDeviceInfo` runs on Windows only. 25 tests run on
Windows only: T-CAP-22, 23, 24, 43, 46, 48, 49, 50, the 11 Windows hardware tests of 3a, and T-CAP-68,
69, 76, 77, 78 and 79. 7 tests run on Linux and macOS only: T-CAP-92 to T-CAP-98. These 7 are
retired on 2026-11-20 (16.2); the counts above still hold them. T-CAP-64 is removed on 2026-12-02 [U Q1144];
the counts above still hold it.

### 16.7 Parity of the systems [U22]

One row for each test: its state on Windows, Linux and macOS. "runs": the test runs on that
system (the hardware tests on the word of the user). "counterpart": another test checks the same
rule there. "no counterpart until phase 7": no test there yet, with the reason below. "not
applicable": the rule does not exist on that system [agent 77]. This table is the to-do list of
phase 7 for Linux and macOS [U22].

Reasons:

- (a) The package `media_foundation/` is Windows only [U18]. On Linux and macOS, detection is
  `cv2_enumerate_cameras`, with no mode list and no device link.
- (b) A local test of the Windows development machine. T-RING-31, the test of the phase 2 loop on each
  system, is retired [W8].
- (c) The setting and its deletion exist on Windows only (14.2).
- (d) OpenCV gives no sample time (`NO_SAMPLE_NS`) and no in-use reason; they come from Media
  Foundation.
- (e) Uncompressed modes, the full mode list and the `IAM`/`IKsControl` controls come through the
  Media Foundation source. The OpenCV source gives BGR and no mode list. Its opened mode (the `mode`
  of the status, 8.4) has the FOURCC that `CAP_PROP_FOURCC` gives, or `BGR` when the backend gives 0 or a
  negative value [ADR-QJH6](../decisions/entries/QJH6-choices-of-the-fix-lane.md).
- (f) The DirectShow device path exists on Windows only (U1).
- (g) On Linux and macOS, the limit of libjpeg warnings already works in the camera process; T-RING-46
  runs there in the ring tests.
- (h) The device notifications of 7.6, the detection that reads only new cameras and its hold of failed
  cameras exist on Windows only;
  on Linux and macOS, Detect is the only rescan (7.6).

| ID | Windows | Linux | macOS |
|---|---|---|---|
| T-CAP-01 | runs | runs | runs |
| T-CAP-02 | runs | runs | runs |
| T-CAP-03 | runs | runs | runs |
| T-CAP-04 | runs | runs | runs |
| T-CAP-05 | runs | runs | runs |
| T-CAP-06 | runs | runs | runs |
| T-CAP-07 | runs | runs | runs |
| T-CAP-08 | runs | runs | runs |
| T-CAP-09 | runs | runs | runs |
| T-CAP-10 | runs | runs | runs |
| T-CAP-11 | runs | runs | runs |
| T-CAP-12 | runs | runs | runs |
| T-CAP-13 | runs | runs | runs |
| T-CAP-14 | runs | runs | runs |
| T-CAP-15 | runs | runs | runs |
| T-CAP-16 | runs | runs | runs |
| T-CAP-17 | runs | runs | runs |
| T-CAP-18 | runs | runs | runs |
| T-CAP-19 | runs | runs | runs |
| T-CAP-20 | runs | runs | runs |
| T-CAP-21 | runs | runs | runs |
| T-CAP-22 | runs | no counterpart until phase 7 (a) | no counterpart until phase 7 (a) |
| T-CAP-23 | runs | no counterpart until phase 7 (a) | no counterpart until phase 7 (a) |
| T-CAP-24 | runs | no counterpart until phase 7 (a) | no counterpart until phase 7 (a) |
| T-CAP-25 | runs | runs | runs |
| T-CAP-26 | runs | runs | runs |
| T-CAP-27 | runs | runs | runs |
| T-CAP-28 | runs | runs | runs |
| T-CAP-29 | runs | runs | runs |
| T-CAP-30 | runs | runs | runs |
| T-CAP-31 | runs | runs | runs |
| T-CAP-32 | runs | runs | runs |
| T-CAP-33 | runs | runs | runs |
| T-CAP-34 | runs | runs | runs |
| T-CAP-35 | runs | runs | runs |
| T-CAP-36 | runs | runs | runs |
| T-CAP-37 | runs | runs | runs |
| T-CAP-38 | runs | runs | runs |
| T-CAP-39 | runs | runs | runs |
| T-CAP-40 | runs | runs | runs |
| T-CAP-41 | runs | runs | runs |
| T-CAP-42 | runs | runs | runs |
| T-CAP-43 | replaced by T-CAP-179 | not applicable (c) | not applicable (c) |
| T-CAP-44 | runs | runs | runs |
| T-CAP-45 | runs | runs | runs |
| T-CAP-46 | runs | no counterpart until phase 7 (a) | no counterpart until phase 7 (a) |
| T-CAP-47 | runs | runs | runs |
| T-CAP-48 | runs | no counterpart until phase 7 (a) | no counterpart until phase 7 (a) |
| T-CAP-49 | runs | no counterpart until phase 7 (b) | no counterpart until phase 7 (b) |
| T-CAP-50 | runs | not applicable (g) | not applicable (g) |
| T-CAP-51 | runs | no counterpart until phase 7 (a) | no counterpart until phase 7 (a) |
| T-CAP-52 | runs | counterpart T-CAP-92 (phase 0) | counterpart T-CAP-92 (phase 0) |
| T-CAP-53 | runs | counterpart T-CAP-94 (phase 0) | counterpart T-CAP-94 (phase 0) |
| T-CAP-54 | runs | counterpart T-CAP-93 (phase 0) | counterpart T-CAP-93 (phase 0) |
| T-CAP-55 | runs | counterpart T-CAP-96 (phase 0) | counterpart T-CAP-96 (phase 0) |
| T-CAP-56 | runs | no counterpart until phase 7 (d) | no counterpart until phase 7 (d) |
| T-CAP-57 | runs | counterpart T-CAP-97 (phase 0) | counterpart T-CAP-97 (phase 0) |
| T-CAP-58 | runs | counterpart T-CAP-95 (phase 0) | counterpart T-CAP-95 (phase 0) |
| T-CAP-59 | runs | no counterpart until phase 7 (d) | no counterpart until phase 7 (d) |
| T-CAP-60 | runs | counterpart T-CAP-98 (phase 0) | counterpart T-CAP-98 (phase 0) |
| T-CAP-61 | runs | runs | runs |
| T-CAP-62 | runs | runs | runs |
| T-CAP-63 | runs | runs | runs |
| T-CAP-64 | removed [U Q1144] | removed [U Q1144] | removed [U Q1144] |
| T-CAP-65 | runs | runs | runs |
| T-CAP-66 | runs | runs | runs |
| T-CAP-67 | runs | runs | runs |
| T-CAP-68 | runs | no counterpart until phase 7 (e) | no counterpart until phase 7 (e) |
| T-CAP-69 | runs | no counterpart until phase 7 (e) | no counterpart until phase 7 (e) |
| T-CAP-70 | runs | runs | runs |
| T-CAP-71 | runs | runs | runs |
| T-CAP-72 | runs | runs | runs |
| T-CAP-73 | runs | runs | runs |
| T-CAP-74 | runs | runs | runs |
| T-CAP-75 | runs | runs | runs |
| T-CAP-76 | runs | not applicable (c) | not applicable (c) |
| T-CAP-77 | runs | no counterpart until phase 7 (e) | no counterpart until phase 7 (e) |
| T-CAP-78 | runs | no counterpart until phase 7 (e) | no counterpart until phase 7 (e) |
| T-CAP-79 | runs | no counterpart until phase 7 (e) | no counterpart until phase 7 (e) |
| T-CAP-80 | runs | runs | runs |
| T-CAP-81 | runs | runs | runs |
| T-CAP-82 | runs | runs | runs |
| T-CAP-83 | runs | runs | runs |
| T-CAP-84 | runs | runs | runs |
| T-CAP-85 | runs | runs | runs |
| T-CAP-86 | runs | runs | runs |
| T-CAP-87 | runs | runs | runs |
| T-CAP-88 | runs | not applicable (f) | not applicable (f) |
| T-CAP-89 | runs | runs | runs |
| T-CAP-90 | runs | runs | runs |
| T-CAP-91 | runs | runs | runs |
| T-CAP-92 | not applicable: Windows runs T-CAP-52 | runs (phase 0) | runs (phase 0) |
| T-CAP-93 | not applicable: Windows runs T-CAP-54 | runs (phase 0) | runs (phase 0) |
| T-CAP-94 | not applicable: Windows runs T-CAP-53 | runs (phase 0) | runs (phase 0) |
| T-CAP-95 | not applicable: Windows runs T-CAP-58 | runs (phase 0) | runs (phase 0) |
| T-CAP-96 | not applicable: Windows runs T-CAP-55 | retired (item 10 of ADR-22EJ) | retired (item 10 of ADR-22EJ) |
| T-CAP-97 | not applicable: Windows runs T-CAP-57 | runs (phase 0) | runs (phase 0) |
| T-CAP-98 | not applicable: Windows runs T-CAP-60 | runs (phase 0) | runs (phase 0) |
| T-CAP-99 | runs | runs | runs |
| T-CAP-100 | runs | runs | runs |
| T-CAP-101 | runs | runs | runs |
| T-CAP-102 | runs | runs | runs |
| T-CAP-103 | runs | runs | runs |
| T-CAP-104 | runs (case 1) | runs (cases 1 and 2) | runs (case 1) |
| T-CAP-105 | runs | runs | runs |
| T-CAP-106 | runs | runs (`CameraDeviceInfo` case) | runs (`CameraDeviceInfo` case) |
| T-CAP-107 | runs | runs | runs |
| T-CAP-108 | runs | runs | runs |
| T-CAP-109 | runs | runs | runs |
| T-CAP-110 | runs | runs | runs |
| T-CAP-111 | runs | runs | runs |
| T-CAP-112 | runs | runs | runs |
| T-CAP-113 | runs | runs | runs |
| T-CAP-114 | runs | runs | runs |
| T-CAP-176 | runs | runs | runs |
| T-CAP-177 | runs | runs | runs |
| T-CAP-178 | runs | runs | runs |
| T-CAP-179 | runs | runs | runs |
| T-CAP-180 | runs | runs | runs |
| T-CAP-181 | runs | runs | runs |
| T-CAP-182 | runs | runs | runs |
| T-CAP-183 | runs | runs | runs |
| T-CAP-184 | runs | runs | runs |
| T-CAP-185 | runs | runs | runs |
| T-CAP-186 | runs | runs | runs |
| T-CAP-190 | runs | runs | runs |
| T-CAP-191 | runs | runs | runs |
| T-CAP-192 | runs | runs | runs |
| T-CAP-193 | runs | runs | runs |
| T-CAP-194 | runs | runs | runs |
| T-CAP-195 | runs | not applicable (h) | not applicable (h) |
| T-CAP-196 | runs | runs | runs |
| T-CAP-197 | runs | runs | runs |
| T-CAP-198 | runs | not applicable (h) | not applicable (h) |
| T-CAP-199 | runs | runs | runs |
| T-CAP-200 | runs | runs | runs |
| T-CAP-201 | runs | runs | runs |
| T-CAP-202 | runs | not applicable (h) | not applicable (h) |
| T-CAP-203 | runs | runs | runs |
| T-CAP-204 | runs | runs | runs |
| T-CAP-205 | runs | not applicable (h) | not applicable (h) |
| T-CAP-206 | runs | not applicable (h) | not applicable (h) |
| T-CAP-207 | runs | runs | runs |
| T-CAP-208 | runs | not applicable (h) | not applicable (h) |
| T-CAP-210 | runs | runs | runs |
| T-CAP-211 | runs | runs | runs |
| T-CAP-212 | runs | runs | runs |
| T-CAP-213 | runs | runs | runs |
| T-CAP-214 | runs | runs | runs |
| T-CAP-215 | runs | runs | runs |
| T-CAP-216 | runs | runs | runs |
| T-CAP-217 | runs | runs | runs |
| T-CAP-218 | runs | runs | runs |
| T-CAP-219 | runs | runs | runs |
| T-CAP-220 | runs | runs | runs |
| T-CAP-221 | runs | runs | runs |
| T-CAP-222 | runs | runs | runs |
| T-CAP-223 | runs | runs | runs |
| T-CAP-224 | runs | runs | runs |
| T-CAP-225 | runs | runs | runs |
| T-CAP-226 | removed [U Q1153] | removed [U Q1153] | removed [U Q1153] |
| T-CAP-227 | runs | runs | runs |
| T-CAP-228 | runs | runs | runs |
| T-CAP-229 | runs | runs | runs |
| T-CAP-230 | runs | runs | runs |
| T-CAP-231 | runs | runs | runs |
| T-CAP-232 | runs | runs | runs |
| T-CAP-233 | runs | runs | runs |
| T-CAP-234 | runs | runs | runs |
| T-CAP-245 | runs | runs | runs |
| T-CAP-246 | runs | runs | runs |
| T-CAP-247 | runs | runs | runs |
| T-CAP-248 | runs | not applicable (h) | not applicable (h) |
| T-CAP-249 | runs | runs | runs |
| T-CAP-250 | runs | runs | runs |
| T-CAP-251 | runs | runs | runs |
| T-CAP-252 | runs | runs | runs |
| T-CAP-253 | runs | runs | runs |
| T-CAP-254 | runs | runs | runs |
| T-CAP-255 | runs | runs | runs |
| T-CAP-256 | runs | runs | runs |
| T-CAP-257 | runs | runs | runs |
| T-CAP-258 | runs | runs | runs |
| T-CAP-259 | runs | runs | runs |
| T-CAP-260 | runs | runs | runs |
| T-CAP-261 | runs | runs | runs |
| T-CAP-262 | runs | runs | runs |
| T-CAP-263 | runs | runs | runs |
| T-CAP-264 | runs | runs | runs |
| T-CAP-265 | runs | runs | runs |
| T-CAP-266 | runs | runs | runs |
| T-CAP-267 | runs | runs | runs |
| T-CAP-268 | runs | runs | runs |

Short form: Windows runs 107 tests, Linux 89 and macOS 89. 7 Windows hardware tests have a counterpart
on Linux and macOS. 14 tests have no counterpart there until phase 7 (reasons a, b, d, e), and 4 tests
are not applicable there (reasons c, f, g).

## 17. Measurements, open points, weak points

### 17.1 Measurements still to make

| ID | Measurement | Step |
|---|---|---|
| M-CAP-1 | CPU per camera process with the native loop and the interim decode, four cameras at 720p30, recording and not recording | 3a |
| M-CAP-2 | Time from open to `ready` per camera (open, first frame, warm-up, check) | 3a |
| M-CAP-3 | The relation of `sample_ns` to `arrival_ns` (T-CAP-59) | 3a |
| M-CAP-4 | Detection time with activation of each device, and its effect on streaming cameras (T-CAP-51) | 3a |
| M-CAP-5 | Whether the hosted Windows runner has Media Foundation | 3a |
| M-CAP-6 | Rates of each camera at each offered rate (30, and 60 where offered) and in a dark room (T-CAP-54, T-CAP-55) | 3a |
| M-CAP-7 | Whether a camera in auto mode reports its true value (T-CAP-77) | 3c |

### 17.2 Open points

Differences from the ring spec. The ring spec is accepted, so this spec does not edit it. The user
decides each one:

1. [ring 4] lists two events that set `DISCONTINUITY`. D34 adds a third: a discontinuity that capture
   reports, also when it came with a replaced frame (4.3).
2. [ring 5.1] says "+1 per frame that capture delivers" [A17]. With a push source, this spec counts
   the frames that the loop takes (5.3), and `source_frame_number` counts the delivered frames [D27].
3. [ring 5.3] and its open question 3 (the skip trigger). While the gate exists, this spec never sets
   `newer_frame_waiting` (5.1 step 7). Phase 8 decides.
4. [ring 9] says that in 2a the mode list holds only the opened mode. In 3c, `capture_modes` fills it,
   with the format from the Media Foundation subtype.
5. Resolved by step 5a.
6. [ring 8.9] reads the libjpeg pipe in the camera process. On Windows, D42 puts the read end in the
   main process (5.6).
7. [ring 2.3] fills the relay at the newest frame number that all cameras have. U13 sends the newest
   frame of each camera on its own (5.8).

Other open points:

8. The child monitor of the worker registry treats an unexpected exit as a crash of the backend today
   (comment in `opencv_camera_worker_method.py`). Section 6.6 needs it to treat a reported failure as
   a camera failure.
9. How a spawned camera process gets a pipe as its standard error handle on Windows (5.6) [NV].
10. `RECOMMEND` searched exposures from -12 to -4. At -4 the Logitech cameras give 16 fps (10.5), so a
    recommended value could fail the rate check after the open. Resolved on 2026-11-20: the range ends at
    -5 (H of [ADR-JMS0](../decisions/entries/JMS0-review-decisions.md)).
11. The in-use codes at stages other than the first frame are [NV]. Only `0xC00D3704` at the first
    frame is measured. Section 21.9 lists the facts of exclusive access that are [NV], with the certify
    check that verifies each one.
13. No test checks the real time limits of the Media Foundation source: the first-frame limit of 6.4
    and the bounded-call limit of 6.6. No hardware test can make a camera hang, and the fake source
    produces these limits itself (16.1). T-CAP-52 and T-CAP-54 show only that normal opens stay under
    them.
14. The parity table of 16.7 is the to-do list of phase 7 for Linux and macOS [U22].

### 17.3 Known weak points (from the decisions)

- The 3 % limit rests on about 2,000 opens of four cameras on one machine.
- The Kiyo Pro slows down at exposure -6 (28.7 fps) and longer, so it fails the check at settings
  that the Logitech cameras accept.
- Whether a camera in auto mode reports its true current value is unknown until the hardware test.
- The cause of the 25.76 fps of the generic camera is not known.
- Opens during control changes showed dips to 20 to 25 fps on the C930e and the Kiyo Pro in a few
  percent of opens in older data. The cause is not known.

- No test camera declares 29.97 fps. All four declare 30.00003 and 60.0002 fps (frame intervals
  333333 and 166666 in units of 100 ns) in the USB descriptors of the suite run of 2026-11-19
  (`research/usb_cameras/results/windows/`, branch `dom/research`). Thus the rate class of U15 rests
  on fake-source tests only.

A known effect of this spec: while a Linux camera uses the OpenCV source, each recording gives the
auto warning of D37 one time for that camera, because the OpenCV source forces auto exposure on Linux
(14.1).

## 18. Choices of the agent

Each item fills a gap that the decisions, the answers of the user, the ring spec and the plan do
not fix. The body marks each one [agent n].

1. The module layout and names of section 3.
2. The fake source in `skellycam/tests/capture/fake_source.py`; the markers `camera_hardware` (with
   `SKELLYCAM_HARDWARE=1`) and `capture_local` (the kind "local"); the run rules of T-CAP-43 and
   T-CAP-76.
3. `set_controls({})` reads all controls, so the interface keeps the four calls of D6.
4. The source uses the rules of `WaitingPlace` of the ring package for "newest wins" (D26), with two
   additions (items 46 and 50).
5. Ring `frame_number` counts the frames that the loop takes; the OpenCV source count is its grab
   count; the gate count continues across a ring recreation; a camera that joins the gate again
   takes the largest gate count of the group.
6. `newer_frame_waiting=False` while the gate exists.
7. The old frame record gets `arrival_ns` in both grab stamps.
8. The interim decode runs only for a recorded frame or a camera with a BGR ring.
9. The old recorder gets the mode rate as its frame rate.
10. `sample_ns = 100 x GetSampleTime`, and the `NO_SAMPLE_NS` rule of 4.2.
11. `driver_error` is always `False` for Media Foundation.
12. The source opens the device whose hashed link equals the `camera_id` of the config (no new
    config field); a second match is a failure.
13. `camera_id` hashes the lower-case link.
14. A time limit of 5 s for each bounded call and for the first frame; the 15 s of D21 count from
    the open to the end of the rate check; the shared loop owns this timer, and a call that runs at
    the deadline is not cut short.
15. The HRESULT sets for "in use" and "device removed" (from `parse.py` of the prototype).
16. On a hang: report, then `os._exit` with a non-zero code; the main process treats this as a
    camera failure. During a recording, the files are first finished (U12).
17. Detection runs in a short-lived child process.
18. Rates rounded to 2 decimal places.
19. The field name `capture_modes`, its fields, its order, and leaving out a synthesized NV12; a 3b
    request never takes a synthesized NV12.
20. The one-rate rule runs in the whole-request check before any open, on each source; it uses the
    mode rates from the detection data (Media Foundation; `supported_modes`, or the full native type
    list for a 3b request).
21. The state names, the status fields and `camera_failures` in the apply response.
22. A camera that fails at start ends its process; a dead camera process ends after its close steps;
    "apply again" starts a new process.
23. Device removed or a 2 s stall in `starting` is `failed` with the current stage, not `dead`.
24. "Unselect" is `use_this_camera: false` in an apply request.
25. A recording starts only when every selected camera is `ready`; one HTTP rule: 422 for a request
    that is not valid by its content, 409 for a valid request that the state does not allow.
26. The rate formula through `source_frame_number` differences.
27. No early decision at start-up; a new live change restarts the check.
28. The rule of the slow warning during a recording (blocks of 60 frames, one warning per slow
    period).
29. `RECOMMEND` runs in the shared loop with today's range and settle count, before the read-back;
    the stored config then holds `MANUAL` and the found value, as today.
30. The config names `gain`, `gain_auto`, `focus`, `focus_auto`; `None` means "not set".
31. The status reports exposure, gain and focus from 3a, read only; the loop reads them one time per
    second.
32. Phase 3 writes the camera data into the existing recording info JSON (`capture`,
    `dead_cameras`).
33. The `warnings` list in the responses of the record start and the apply request and in the
    status: one item form (`kind`, `camera_ids`, `text`, `control`), the kind `auto_control`, and the
    fixed text of D37.
34. The stage names of section 12.
35. The reason of an exception is `{type}: {message}`; the diagnostics go to the log.
36. 3b: the field `input_range`; a raw frame of the wrong length is flagged `CAPTURE_ERROR`; one BGR
    conversion for each recorded frame, shared by the old recorder and the BGR ring.
37. The done lists of 3b and 3c.
38. The setting of D8 is the environment variable `SKELLYCAM_WINDOWS_CAPTURE`.
39. The CI file name, the runner labels `windows-2025` and `ubuntu-24.04`, the test selection, and
    the late load of `mfplat.dll`.
40. The comparison run: three cameras, 60 s for each run, the OpenCV loop of today in a second
    worktree as the reference.
41. The pass thresholds that the test table adds.
42. The main process reads the error pipe of each camera process and limits the lines.
43. COM: the MTA in the loop thread and in the bounded-call workers; `MFStartup` in each camera
    process.
44. The config stores the read-back values (today's behaviour).
45. The cells of `starting`, `waiting` and `failed` in table 8.3.
46. A discontinuity of a replaced frame moves to the frame that replaces it.
47. The states that the gate counts (5.2); `should_grab_by_id` and `all_ready` change for them.
48. The reason texts "camera not found", "not ready in 15 s", "device removed", "no frame for 2 s",
    "end of stream" and the control error of 11.5.
49. `replaced_count` is reported from the first frame that the camera takes in the gate, so that it
    covers the span of the gaps exactly.
50. A source error puts an error marker in the waiting place, which wakes the loop.
51. The state `waiting` between the passed rate check and `ready`.
52. `last_frame_number` in the recording info is the gate count of the last recorded frame.
53. The field `reason` of `capture_modes`, and its texts "below 30 fps" and "never opened".
54. The relay leaves out a camera with no frame to show; the message header carries the largest
    frame number.
55. A request more than 0.5 fps below the floor gets HTTP 422 on each source.
56. OpenCV: the one-rate check compares the requested rates (all equal or all auto); on Windows
    during the build it uses the Media Foundation detection data; different real rates after the open
    give a warning only.
57. Auto chooses 29.97 when a camera has 29.97 and 60 but no 30 at the size (a reading of U11).
58. The floor applies to the exact rate of the chosen mode; where each floor case is decided (422 in
    the whole-request check, or stage `set mode` at the open).
59. OpenCV and the floor: a real rate above 0 and below 29.97 after the open fails the camera; no
    reported rate: the floor is not checked.
60. A bounded call that times out while the camera is open gives `dead`, stage `streaming`.
61. The interim decode runs on the loop thread.
62. A stream error or the end of the stream makes the camera dead at once, not after 2 s.
63. The kind `mixed_rate`, and the interval in whole seconds in its text.
64. A failed live change is reported as a `warnings` item of the kind `control_change_failed`.

Items 65 to 78 came with the answers U16 to U23 ([ADR-HB4Z](../decisions/entries/HB4Z-answers-u16-to-u23-of-the-user-to-the-review-of-the-3a-tests.md)). The user accepted them on 2026-11-20 [W1], with the changes of W2 (item 76) and W3 (item 75).

65. The script of T-CAP-05: a 100 ms grid, one fake at 60 fps from 20 s to 30 s of the clock, one
    dropped frame at 30 s, the last frame at 40 s, and 200 or more replaced frames.
66. An error marker waits behind a frame that waits; the marker never replaces a frame (4.3).
67. T-CAP-90 case 2 checks the exposure of the config, not the value that the status reads.
68. T-CAP-35: the removal at the next frame after 60 recorded frames; a multi-frame row after the dead
    camera has the mean time of the two live cameras.
69. T-CAP-40: the hang is at the reopen after a resolution change.
70. T-CAP-22: `0x80004005` gives `E_FAIL`, `0xC00D3E85` gives `MF_E_SHUTDOWN`; no text for an unknown
    code is tested.
71. T-CAP-53 and T-CAP-94: "near 25.76" is within 0.5 fps.
72. T-CAP-37: the warned rate is from 27 to under 29.1 fps.
73. The switches `SKELLYCAM_HARDWARE_DARK`, `SKELLYCAM_HARDWARE_UNPLUG` and `SKELLYCAM_HARDWARE_RESULTS`.
74. The macOS job: the label `macos-15`, its own job and concurrency group with `cancel-in-progress`, a
    time limit of 40 minutes, and the portable ring tests in that job.
75. T-CAP-100: the warning of different real rates is a log record at WARNING that names both cameras.
    W3 adds the `mixed_rate` item of the apply response.
76. The criteria of T-CAP-92 to T-CAP-98 where OpenCV cannot give what the Windows test needs: no rate
    check with no reported rate, an unplug is dead 2.0 to 2.5 s after the last frame, no predicted
    state from table 10.5. W2 rejects the first part: the check uses the requested rate.
77. The state "not applicable" of the parity table (16.7).
78. The OpenCV fake has `supported_modes = []` in its detection result (as on Linux and macOS);
    T-CAP-101 accepts 25 +/- 0.75 fps; T-CAP-103 accepts 2.0 to 2.25 s.

Items 79 to 90 came with the fixes of the review of the 3a code. [ADR-6EKB](../decisions/entries/6EKB-choices-of-the-3a-review-fixes.md) holds them in full. They wait
for a decision of the user.

79. An apply request runs the detection first when the kept result does not hold each selected camera.
80. `CameraDeviceInfo.modes_read`; with an empty `supported_modes` it gives 422 "no mode at 30 fps or
    more".
81. A camera process that ends with no final state: `failed` (stage `open`) in `starting`, else
    `dead` (stage `streaming`), reason "camera process ended (exit code N)".
82. A started camera that fails is `dead` at once; then its files, its control thread and its close.
83. The main process takes each files message from its queue at once; the hard end flushes the queue
    within the 5 s of U12, in one thread.
84. "Apply again" waits 10 s for the old camera process, then kills it.
85. The OpenCV source: one lock for the capture; gain and focus are absent when OpenCV reads -1.
86. One WARNING for each run of failed periodic control reads.
87. A camera selected again after an unselect starts again with its status; the whole-request check
    uses the current config of each camera that a request does not name.
88. The early decision of 10.2 comes only from a frame that did not come in time.
89. A paused camera sleeps 50 ms between its passes.
90. The phase 2 loop stays until the user decides the tests that also call it (W8).

## 19. Questions for the user

None open. The user answered Q-e and Q-f of the third draft on 2026-11-19 (U14, U15).

## 20. Decisions of the user (D1 to D49)

The user decided these on 2026-11-19
([ADR-EN7A](../decisions/entries/EN7A-phase-3-windows-capture-decisions.md)). They are binding. D23
and D38 replace the two older plan statements of 1.4.

**Route and steps**

- D1: Phase 3 is next. Pure-Python Media Foundation through comtypes, no compiled extension, built on
  `development-streaming`. It is meant to replace the Python capture work of the upstream branch
  `sfn26` later. No Rust. No merge of `sfn26` is planned; `sfn26` is a source of ideas only.
  (Changed on 2026-11-20: the work is based on upstream `sfn26`; pull requests go against upstream
  `development` [ADR-EQY4](../decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md).)
- D2: Three steps, each with its own tests and its own camera run. 3a: MJPG modes, the camera's JPEG
  passes untouched to the recorder path and the JPEG ring. 3b: uncompressed modes (YUY2, NV12):
  encoder, central Quick Sync check, range rule (already decided in the ring spec and the design
  notes). 3c: the full mode list and the controls.
- D3: A new spec `specs/windows-capture.md` before any code. Two kinds of tests: fake-source tests
  that run everywhere and in CI; hardware tests with a marker that need the cameras and run only on
  the user's word.
- D4: No H.264 modes in phase 3: not listed as selectable, not opened.
  - Note: the user corrected the wording on 2026-11-19 ([ADR-QKX1](../decisions/entries/QKX1-answers-of-the-user-to-the-phase-3-spec-questions.md), U8). H.264 and RAW
    modes are listed as not selectable in the 3c list, and never opened. `supported_modes` of 3a
    stays MJPG only.
- D5: Phase order: 3, 4, 5, 6, the certify part of skellycam, phase 0 (Linux and macOS hardware runs,
  done through the certify suite), 7, 8. Passing certify is the gate before phase 8.

**Structure**

- D6: One shared camera loop that knows the lockstep gate, the recorder and the rings; a small
  capture interface (open, read a frame, set controls, close) with three sources: Media Foundation
  (Windows), OpenCV (Linux and macOS, kept, with the JPEG re-encode of the ring spec 8.8), and a fake
  source for tests.
- D7: A new, smaller product module in the implementation worktree, written from the proven calls of
  the research prototype (`research/usb_cameras/suite/windows/pymf/` on branch `dom/research`). The
  prototype stays where it is. `comtypes` becomes a Windows-only dependency with an exact pin (the
  prototype pins 1.5.0; check the latest version before pinning).
- D8: While phase 3 is built, a setting chooses the source on Windows (OpenCV stays the default). The
  OpenCV source on Windows and that setting are deleted in the last commit of phase 3, after the
  comparison run passes. (Earlier decisions of the plan: OpenCV capture is deleted on Windows, no
  fallback; the "reset after 30 slow frames" reopen and the burned-in frame stamp go with it.)
- D9: Recorder during phase 3: the old recorder (decoded image in, H.264 out) stays until phase 5.
  The camera process decodes each JPEG once to feed it. When a BGR ring is on, the same decoded image
  feeds the BGR ring (no second decode). Phase 5 removes this decode. Measured decode cost: 2.60 ms at
  720p, 5.42 ms at 1080p (`cv2.imdecode`, one thread).
- D10: Every Media Foundation call that can hang (open, set mode, first frame, flush, release) has a
  time limit. On a hang the camera process reports the failure, then ends itself hard; the main
  process cleans up. Other cameras are not touched.
  - Note: for a hang during a recording, the user added an interim rule on 2026-11-19
    ([ADR-QKX1](../decisions/entries/QKX1-answers-of-the-user-to-the-phase-3-spec-questions.md), U12): finish the files of that camera for at most 5 s, then end hard.

**Detection, identity, modes**

- D11: Camera detection on Windows moves to Media Foundation in step 3a. `camera_id` = the same hash
  function as today, of the Media Foundation device path (symbolic link). Every Windows camera gets a
  new ID once.
- D12: A camera is opened by its device path, never by its index.
- D13: A camera that another program holds is reported as failed with the reason "in use by another
  program". A detection result in which two cameras get the same `camera_id` is refused.
- D14: `supported_modes` is filled from Media Foundation already in step 3a, in the shape of upstream
  `sfn26`: a list of `{width: int, height: int, framerates: list[float]}`, MJPG modes only, one entry
  per size, sizes ordered by area descending then width descending, rates ascending, duplicates
  merged. Rates are rounded so that 30.00003 reports as 30 and 29.97 stays 29.97 (the freemocap UI
  matches a rate by exact number). The richer list (format, "uncompressed" label, both MJPG and YUY2
  listed, JPEG preferred; see ring spec section 9) comes in step 3c as a second field.
- D15: Mode choice: exactly the requested size, in MJPG, at the nearest frame rate within 0.5 fps. If
  no such mode exists, the camera fails with a message that lists its modes.
- D16: "Auto" frame rate (requested rate -1 or 0): 30 fps if the camera has it in MJPG at the
  requested size, else the highest rate it has there. No region rule.
- D17: The config stores the rate of the chosen mode (so -1 becomes the real rate). Frame rates are
  compared with a relative tolerance of 0.0001.
- D18: While the lockstep gate exists, all cameras of a group must have the same mode frame rate; a
  group with different rates is refused. The rule compares mode rates, not measured rates.
  - Note: the user added on 2026-11-19 ([ADR-QKX1](../decisions/entries/QKX1-answers-of-the-user-to-the-phase-3-spec-questions.md), U15) that 29.97 and 30 fps are one
    rate class for this rule. A group that mixes them is allowed, with a warning.
- D19: Step 3b: the existing `capture_fourcc` setting asks for YUY2 or NV12 (default MJPG), until the
  mode list of 3c gives a proper choice.

**Start-up**

- D20: Order: open; choose the mode; start the stream; wait for the first frame; set every control;
  read each control back; then count the warm-up frames. Reason: on the C930e the gain read 6 before
  the stream started and 0 after it started.
- D21: Each camera discards 90 warm-up frames and must be ready within 15 s. Cameras wait paused until
  all are ready. (The range rule of step 3b examines discarded start frames.)
- D22: Start-up rate check. Rate = (frames - 1) / (last arrival time - first arrival time) over
  warm-up frames 6 to 90. The camera fails when the rate is more than 3 % below or above the rate of
  the mode that Media Foundation reports as set after the open (not the requested rate). The median
  interval must not be used: arrival times sit on a grid of about 16 ms, and the generic camera (56 %
  32 ms intervals, 43 % 48 ms) has the median of a 31 fps camera at a true 25.8 fps. Evidence:
  `research/usb_cameras/docs/startup_rate_check_20261119.md` on `dom/research`.
- D23: A camera that fails at start (cannot open, in use, no mode, not ready in 15 s, rate check
  failed) is flagged with its reason. The other cameras stay open and keep their preview. The start
  of a recording is blocked while a selected camera is failed. Two ways out: "apply again" reopens
  only the failed camera; or the user unselects it, and recording is allowed with the rest. skellycam
  never reopens a failed camera by itself (Kiyo Pro wedge rule: record the diagnostics, mark it dead,
  never revive it). This replaces the earlier plan decision "a camera that fails at open stops the
  session from starting".
- D24: The generic test camera (declares 30, delivers 25.76) fails the rate check by design. No
  override setting.
- D25: The failure message of a slow camera gives the declared rate, the measured rate, and two hints
  in this order: add light or shorten the exposure; or choose a rate the camera reaches.
  (Note: for the text of a slow camera, [ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md) of 2026-11-20 replaces the hints: 10.4.)

**While cameras are open (no recording)**

- D26: Lockstep with a camera that pushes frames: when the gate opens for a camera, it gives the
  newest frame that has not been taken yet; if there is none, it waits for the next one. Frames that
  arrive while the gate is closed are replaced by newer ones and counted.
- D27: `source_frame_number` in the ring = the camera's own running count of delivered frames (a gap
  shows frames that lockstep did not take). The number of replaced frames per camera is logged at
  stop.
- D28: Frame time for the recorder and the ring lookup = arrival time, `perf_counter_ns` at callback
  entry. The Media Foundation sample time is carried in `sample_ns` and not used yet (phase 5
  decides).
- D29: Exposure modes MANUAL, AUTO (the camera's own auto exposure) and RECOMMEND (a one-time search
  at open that ends in MANUAL) stay. The goal is that auto modes are off during a recording. Before a
  recording, a consumer (freemocap) may use the camera's auto mode to set focus or exposure, then flip
  to manual to lock it. (Note: for exposure, [ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md) of 2026-11-20, which supersedes C4FZ, replaces the
  modes of D29: 11.1.)
- D30: The camera status reports the current value of exposure, gain and focus while cameras are
  open, also when the control is in auto, so a consumer can show it and set manual with exactly that
  value.
- D31: A change of exposure, gain or focus is applied live, without reopening. A change of resolution
  or frame rate reopens only that camera, recreates its rings, and repeats the warm-up and the rate
  check. A change can lower the frame rate for a moment while the camera adjusts.
- D32: After a live control change: skip 15 frames, then measure the rate over the next 60 frames with
  the formula of D22 and the 3 % limit, and decide early when the result is certain (a too-slow camera
  is declared as soon as the 60 frames can no longer arrive in time). A camera that fails is marked
  "too slow": it stays open with its preview, and recording is blocked until a later change passes
  the check. Evidence: the camera test in `startup_rate_check_20261119.md` (194 live changes;
  disturbance 0 to 16 frames; exposure -6 gives 28.7 fps on the Kiyo Pro, -4 gives 16 fps on the
  Logitech cameras).
- D33: The start of a recording is blocked while a rate check runs; status "checking".
- D34: A frame that a camera drops after a control change (Kiyo Pro: 5 in 51 changes) is normal:
  visible in the frame counter gap and the `DISCONTINUITY` flag, no warning.
  - Note: the body corrects "visible in the frame counter gap" (4.2, 10.2). `source_frame_number`
    counts the samples that the camera delivers, so a frame that the camera drops leaves no gap. It
    shows only in the `DISCONTINUITY` flag. A gap shows only frames that lockstep replaced (D27).
- D35: The exposure value keeps today's unit: a power of two in seconds (-7 = 1/128 s).

**During a recording**

- D36: Setting changes are refused during a recording.
- D37: If a control is still in an auto mode when a recording starts: start the recording anyway,
  leave the auto mode on, send a warning that names the camera and the control (so freemocap can catch
  it), and record in the capture info that the control was in auto for that take. Ideally freemocap
  never does this.
- D38: A camera is dead at once on a device-removed error from Media Foundation, and after 2 s without
  a frame otherwise. The dead camera leaves the gate, its files are finished, and the session reports
  the camera and its last frame. The other cameras keep recording (upstream stops the whole group;
  this differs on purpose). The recording must state the dead camera and its last frame clearly,
  because frame counts are then unequal across cameras.
- D39: A camera that slows down during a recording: a warning with the camera and the measured rate;
  the recording continues.

**Reporting, controls, smaller items**

- D40: A camera failure is reported as a structured object (camera ID, stage, reason) and also as a
  text in the wording of upstream: `Camera {id} failed during {stage}: {reason}`. The first failure is
  kept, and it is written before any shutdown flag is set.
- D41: A timestamp column is written only when that stage was stamped. A frame whose camera ID does
  not match the config is refused.
- D42: The Windows fix for T-RING-46 (libjpeg warning limit) is in step 3a: the main process gives
  each camera process a pipe as its error output before OpenCV loads ([ADR-E817](../decisions/entries/E817-choices-of-the-2b-code.md) item 7).
- D43: Step 3c adds gain and focus to the camera config (each a manual value and the camera's auto
  flag). White balance is read only and written to the capture info. A control that a camera lacks is
  reported as absent; setting it is an error with a clear message.
- D44: The UVC power line frequency control is not changed in phase 3. Step 3c reads it and writes it
  to the capture info. A flicker measurement and exposure advice are a later item outside phase 3.
  (Note: the "Add light" advice of the exposure search is in [`camera-requests.md`](camera-requests.md) 1.5, [ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md).)
- D45: Not in phase 3 (later, with the camera identity work of phase 5): the USB link display (USB 2
  or 3 per camera) and the Windows event-log check that explains a start failure as a USB removal.
  (Changed on 2026-11-20: both are ported from `sfn26` [ADR-EQY4](../decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md).
  The UI label of the link is in [`camera-requests.md`](camera-requests.md) part 3, [ADR-JK79](../decisions/entries/JK79-exposure-search-at-each-open-and-camera-requests.md); step 5 builds it (L1).)
- D46: The start-up rules (warm-up, rate check, failed-camera flag, one rate per group) apply to the
  OpenCV source too (Linux, macOS), but the rate check runs there only when OpenCV reports a real
  frame rate (> 0) for the camera. Linux and macOS behaviour is not tested until phase 0.
  - Note: W2 replaces "the rate check runs there only when OpenCV reports a real frame rate": with no
    reported rate, the check uses the requested rate, and 30 fps for "auto" ([ADR-PDD3](../decisions/entries/PDD3-decisions-of-the-user-on-items-65-to-78-and-the-3a-review.md)).
  - Note: U21 writes the Linux and macOS hardware tests now; they run in phase 0. U20 and U23 run the
    OpenCV-source tests with the OpenCV fake on Linux and macOS in CI ([ADR-HB4Z](../decisions/entries/HB4Z-answers-u16-to-u23-of-the-user-to-the-review-of-the-3a-tests.md)).

**Tests, CI, done**

- D47: A new GitHub Actions job runs the fake-source tests and loads the Media Foundation module on a
  Windows runner, and runs the fake-source tests on a plain Linux runner, on pushes to
  `dom/native-jpeg`, with pinned versions (pattern: `.github/workflows/ring-arm64.yml`). The arm64 job
  stays as it is (ring tests only).
  - Note: U20 adds a macOS runner (Apple Silicon) to the CI of phase 3, with the fake-source tests,
    the OpenCV-source tests and the portable ring tests. For CI, this replaces the earlier plan that
    macOS stays out until phase 0 ([ADR-HB4Z](../decisions/entries/HB4Z-answers-u16-to-u23-of-the-user-to-the-review-of-the-3a-tests.md)).
- D48: Step 3a is done when: (1) all fake-source tests pass on the Windows development machine, the
  Windows CI runner and the plain Linux runner; (2) the hardware tests pass on the C922, C930e and
  Kiyo Pro, and the generic camera is refused by the rate check; (3) a three-camera recording, OpenCV
  loop against native loop, gives equal frame counts across cameras, a group rate within 1 % of 30
  fps, and no camera frame lost that the replaced-frame count does not explain; (4) T-RING-31 (idle
  CPU under 2 % of one core) and T-RING-46 pass on Windows. Matching lists for 3b and 3c.
  - Note: U20 adds the macOS CI runner to item (1). The Linux and macOS hardware tests of U21 are not
    in this list; they wait for phase 0. By W8, T-CAP-49 replaces T-RING-31 in item (4). By U17,
    T-RING-46 changes with the 3a code ([ADR-HB4Z](../decisions/entries/HB4Z-answers-u16-to-u23-of-the-user-to-the-review-of-the-3a-tests.md)).
- D49: Hardware tests that the spec must hold (they run on the user's word): each camera at each of
  its declared MJPG rates at 720p (does it deliver that rate?); each camera opened in a dark room with
  auto exposure; with auto exposure and auto focus on, does each camera report its true current
  value, and does the image stay the same after the switch to manual with that value?

**Answers of the user to the three drafts, 2026-11-19 ([ADR-QKX1](../decisions/entries/QKX1-answers-of-the-user-to-the-phase-3-spec-questions.md))**

- U1: While OpenCV is the default on Windows during the build, the OpenCV source finds its camera by
  the device part of the Media Foundation link.
- U2: The shared loop has no burned-in frame stamp and no "reopen after 30 slow frames" on any OS,
  from step 3a.
- U3: The pass limits of the comparison run apply to the native run. The OpenCV run is the reference.
- U4: A dead camera during a recording: the timing file of each camera ends at its own last frame;
  the multi-frame rows continue with the cameras that are alive; the recording info names the dead
  camera and its last frame. This is an interim rule of phase 3. It must change back in phase 5.
- U5: A flagged frame gives the old recorder the last good image again, and the count is logged at
  stop. This is an interim rule of phase 3. It must change back in phase 5.
- U6: A camera that dies while no recording runs is treated as a failed camera.
- U7: A request for a group with different mode rates is refused as a whole, and no camera is opened.
- U8: The 3c list holds H.264 and RAW modes with `selectable: false`. They are never opened. This
  corrects the wording of D4.
- U9: The first failure is kept for each camera.
- U10: A request is checked as a whole first. A refused request (409 or 422) changes nothing, also on
  a running group. Then the change of each camera is applied on its own. A camera whose change fails
  becomes `failed`, and the other cameras are not touched. Example: three cameras run at 30 fps, a
  request asks one of them for 60; the one-rate rule refuses the request, and all three keep running
  at 30.
- U11: skellycam does not offer modes below 30 fps. They are left out of `supported_modes` and are not
  selectable in the 3c list. A request for one is refused. A mode at 29.97 fps counts as 30 (the floor
  is 29.97). A camera with no mode at 30 fps or more at the requested size fails with the reason "no
  mode at 30 fps or more". The D49 test of each declared rate at 720p shrinks to 30 on each camera and
  60 on the C922 and the Kiyo Pro. The warm-up stays 90 frames and the ready limit 15 s.
- U12: On a hang during a recording, try to finish the files of that camera for at most 5 s, then end
  the process hard. This is an interim rule. It goes with the recorder of phase 5, whose files survive
  a hard stop.
- U13: The interim preview relay sends the newest frame of each camera on its own, without waiting for
  equal frame numbers. Preview frames of different cameras can then be one gate round apart. Phase 4
  replaces this relay.
- U14: A live control change that fails without a hang leaves the camera running in its earlier
  state. The failed change is reported for that camera in the response. The camera does not become
  `failed`. A change that needs a reopen and fails still gives a `failed` camera (U10).
- U15: A group with a camera in a 29.97 fps mode and a camera in a 30 fps mode is allowed, and
  skellycam warns the user. The warning says that the 30 fps cameras skip one frame about every
  1 / (30 - 29.97) s (1001/30 s = 33.4 s for the exact rates), that each skipped frame is counted and
  is missing from the recording, and that the group runs at 29.97 fps. The interval comes from the
  exact mode rates. The warning goes into the `warnings` list of the apply response and into the log.
  The one-rate rule treats 29.97 and 30 as one rate class; each other difference is refused.

**Answers of the user to the review of the failing tests of step 3a, 2026-11-19 ([ADR-HB4Z](../decisions/entries/HB4Z-answers-u16-to-u23-of-the-user-to-the-review-of-the-3a-tests.md))**

- U16: The control read of one time per second and each live control change run on a separate
  thread of the camera process, not on the loop thread. A hung control call can never hold the gate.
  The thread sleeps between reads. On a hang the camera still dies as specified (report, U12 during a
  recording, hard end), and the other cameras lose no frames.
- U17: (a) The warm-up counts the frames that the camera delivers, from the first frame after the
  controls are read back. (b) `measured_fps` in the status is not rounded. (c) The main process keeps
  the last detection result, by `camera_id`, for the whole-request check. (d) T-RING-46 and its
  expected-failure mark change with the product code of step 3a, because the warning pipe moves to
  the main process.
- U18: The whole package `media_foundation/` is Windows only and can load `comtypes` anywhere. Its
  tests (T-CAP-22, 23, 24, 48) run on Windows only and are skipped on other systems.
- U19: The user accepts [ADR-HP7D](../decisions/entries/HP7D-python-api-of-capture-as-the-3a-tests-assume-it.md),
  as corrected by U18.
- U20: CI on three systems: the capture workflow gets an Apple Silicon macOS job (macOS 15 or later)
  with the fake-source tests, the OpenCV-source tests and the portable ring tests. The arm64 Linux job
  stays.
- U21: Each Windows hardware test that does not depend on Media Foundation gets a counterpart with
  the OpenCV source on Linux and macOS (T-CAP-92 to T-CAP-98). They use the same switches, select by
  platform, and run in phase 0 on the word of the user.
- U22: A parity table of the tests on Windows, Linux and macOS (16.7). It is the to-do list of phase 7.
- U23: More fake-source tests for the OpenCV source (T-CAP-99 to T-CAP-104): the floor, the one-rate
  rule on requested rates and the warning for different real rates, the start-up rate check with and
  without a reported rate, a camera that fails at open, a camera that stops during a recording, and
  the auto-exposure warning on Linux. They run on the three CI systems.

**Decisions of the user after the review of the 3a code, 2026-11-19 and 2026-11-20 ([ADR-PDD3](../decisions/entries/PDD3-decisions-of-the-user-on-items-65-to-78-and-the-3a-review.md))**

- W1: Items 65 to 78 of section 18 are accepted as written, except as W2 and W3 change them.
- W2: The first part of item 76 is rejected. When OpenCV reports no frame rate, the start-up check
  still measures the rate over the warm-up frames 6 to 90 and compares it with the requested rate of
  the config (30 for "auto"), with the 3 % limit. A slower camera fails at start-up, as on Windows.
  The status reports the measured rate.
- W3: Item 75: the warning of different real rates on OpenCV is a log record at WARNING and an item
  of the `warnings` list of the apply response, with the kind `mixed_rate`.
- W4: Step 3a adds `replaced_count` to the status of each camera, counted from the first frame that
  the camera takes in the gate.
- W5: Detection shows a virtual camera with `virtual: true`. A request that names one is refused
  with 422. The support of virtual cameras is a later task.
- W6: The device `path` is stored and shown as the OS gives it. Only the input of the `camera_id`
  hash is in lower case.
- W7: `stdout` and `stderr` are reconfigured to UTF-8 at the entry point of skellycam and in each
  worker, before the logging is configured.
- W8: The phase 2 camera loop is dead code. It is deleted, with the code that only it uses, together
  with T-RING-31, which tests only that loop. T-CAP-49 covers the same rule on the shared loop.

## 21. Exclusive access of a camera

Status: accepted by the user on 2026-11-25, with the choices of the agent (Q813, [ADR-5PAR](../decisions/entries/5PAR-decisions-of-the-user-on-the-control-read-the-holder-and-the-exclusive-access-drafts.md)). The rules come
from the decisions of the user of 2026-11-25
([ADR-AA4X](../decisions/entries/AA4X-decisions-of-the-user-on-exclusive-access-of-a-camera.md)). The details
that the user did not decide are choices of the agent
([ADR-FR2J](../decisions/entries/FR2J-choices-of-the-exclusive-access-and-overlap-specs.md)). The failing tests come
before the code. The Windows build lane can start (Q799). Section 4.13
of [`unix-capture.md`](unix-capture.md) holds the Linux and macOS parts. They land with phase 7.

Marks: **[Qn]** is decision Qn of ADR-AA4X. **[X n]** is item n of ADR-FR2J. **[S n]** is a primary source of
the research of 2026-11-25 ([the evidence of ADR-AA4X](../decisions/evidence/AA4X-exclusive-access-research.md)). A fact that the research only inferred is [NV]. A certify check
of [`certify.md`](certify.md) section 20 verifies each of them (21.9).

### 21.1 The rule [Q771, Q781]

- skellycam needs exclusive control of each camera that it uses (Q771). This is a rule of the product, not only
  of certify.
- No OS gives a full exclusive lock. Thus skellycam holds the strongest lock that each OS offers, and it treats
  each other process that the OS shows on the camera by the rules of 21.3 (Q781).
- Windows: the controlling mode, plus the activity monitor of 21.3. The controlling mode is the default when no
  share-mode attribute is set, and the source sets none (6.2). Only one controlling source can be active at a
  time [S1]. Any number of shared-mode readers can join while it streams [S1]. [NV] that the source has no way to
  refuse them: no source names one.
- A camera that skellycam does not hold in this way is `camera-in-use`. It is not used for a take (Q771).
- skellycam never closes another program. It does not scan the processes of the system before an open (Q768).

### 21.2 Own processes and other processes [Q796]

- Only the processes of the same camera group are own processes (Q796). Each other process is another process.
  This includes a camera process of another skellycam group, for example in the server of freemocap, and a
  session child of certify.
- In one group, only the camera process of a camera attaches to that camera. Thus the source compares each
  process id of a report with its own process id [X 1]. A risk: at a reopen, the camera process of the earlier
  open of the same group can still be attached while it ends, and the new process then counts it as another process.
  The reopen then fails with `camera-in-use` or gets a short `camera_attached` warning. T-CAP-145 tests it.

### 21.3 The activity monitor [Q781, Q782]

- The camera process creates one sensor activity monitor (`MFCreateSensorActivityMonitor`, Windows 10 1703 or
  later [S2]) before step 3 of 6.2, and starts it [X 29]. Each call is bounded (6.6). The source stops the monitor at
  step 1 of the close (6.9).
- The monitor reports each process that is attached to a camera, with its process id, its streaming state and
  its streaming mode (controller or shared) [S3, S4]. It also reports a process that is attached and does not
  stream [M `research/usb_cameras/docs/windows_results_20261110.md` §9: LogiTuneAgent on four cameras].
- The source keeps the newest report of its own camera: the symbolic link of the report gives the `camera_id` of
  the camera by the rule of 7.2 [X 2].
- A **streaming other process** is another process (21.2) whose streaming state is "streaming". It makes the
  camera "in use" (Q782, answer (b)).
- An **attached other process** is another process that is attached and does not stream. It does not make the
  camera "in use". It gives the warning `camera_attached` with its name (21.8) (Q782). Such a process can change
  the settings of the camera with no stream. 21.6 tells how skellycam finds a change.
- The name of a process is the file name of its image, with no folder: `OpenProcess` with
  `PROCESS_QUERY_LIMITED_INFORMATION`, then `QueryFullProcessImageNameW`, then the last part of the path [X 3].
  The folder can hold the user name, so skellycam never keeps, shows or logs it. When a call fails, the name is
  "another program".
- With no monitor (a build before 1703, or a failed create), the source works as before this section: only the
  HRESULTs of 6.7 tell "in use". The diagnostics key `activity_monitor` is `false` [X 4].
- [NV] that `OnActivitiesReport` comes again for each process that joins later. [S5] says only that it comes
  "when a new report is available". Certify `<label>:in-use-mid-take` verifies it.

### 21.4 At the open [Q782, Q785]

1. Before `ActivateObject` (6.2 step 3), the source waits for the first report of the monitor, at most 1 s
   [X 5]. [NV] that the first report comes within 1 s; certify `<label>:in-use:other-program` reports it
   (`first_report_ms`). A streaming other process gives the failure `camera-in-use`, stage `open`, with the reason of 21.8. An
   attached other process gives the warning `camera_attached`.
2. After the first frame (6.4), the source reads the newest report again, by the same rule. A streaming other
   process then gives the same failure, stage `first frame` [X 5].
3. The in-use set of 6.7 gets the sharing-violation code `0x80070020` (`ERROR_SHARING_VIOLATION`) (Q785). It
   gives `camera-in-use` at each open stage, as the other in-use codes do.
4. When an open fails with `0xC00D3704` (`MF_E_HW_MFT_FAILED_START_STREAMING`), the source reads the newest
   report (Q785). With a streaming other process, the code is `camera-in-use`, and the reason names the process.
   With no other process seen, or with no monitor, the code stays `camera-in-use`, with the reason "in use by another
   program, or not enough USB bandwidth" [X 6]. The monitor can miss a holder: on 2026-11-10 `activity_after.json`
   (22:05:59Z) did not show Signal, which was a Frame Server client on the C930e until it was closed at about
   22:06Z, and an earlier report listed a client `?:39608` that could not be named
   [M `research/usb_cameras/docs/windows_results_20261110.md` §9]. The code becomes `usb-bandwidth` only after a
   certify result shows `0xC00D3704` with no holder (`group:open`, 21.9). The text of this HRESULT is "lack of
   hardware resources". It was measured one time only, with a process of our own type as the holder
   [M `research/usb_cameras/docs/windows_results_20261113.md` §2.4].
5. A record start while a camera of the group has a streaming other process gets HTTP 409. The detail names the
   camera and the process, as T-CAP-19 does for a failed camera [X 7].

### 21.5 While the camera is open, and during a take [Q783]

- The monitor runs from the open to the close.
- A streaming other process that joins while the camera is open gives the warning `camera_shared` at once, with
  its name. The camera stays open, and it keeps its state (Q783).
- During a take, the take keeps recording (Q783). The camera gets a take mark `camera_shared` (21.7) from the
  first frame after the join to the last frame before the leave, or to the end of the take. Each join gives one
  interval.
- An attached other process that joins gives `camera_attached`. It gives no take mark by itself.
- When the other process leaves, its warning goes.

### 21.6 Control changes by other processes [Q768, Q784, Q797]

- **Windows 11 build 22621 or later** (`sys.getwindowsversion().build`): the source creates a camera control
  monitor (`MFCreateCameraControlMonitor` [S6]) for its camera, with the wildcard subscription for each control
  [S7]. It adds the subscription before `Start`: a subscription after `Start` gives `MF_E_INVALIDREQUEST` (the review
  of 2026-11-25 read this in [S7]).
  It starts the monitor after the first frame, and the monitor runs to the close [X 30]. Each `OnChange` is a control change, except
  a change of a control that the source itself set in the last 1 s [X 8]. [NV] that `OnChange` comes for a change
  of the own process: [S6] says "when another app makes changes".
- **Older builds** (each Windows 10 build, and Windows 11 before 22621): the read of 11.4, one time each second,
  stays during a take, and it finds a change by another program (Q811). Each read compares exposure, gain and focus
  by the rule of the read-back at the take start below (the auto flag always, the value only in manual). A
  difference gives the warning `control_changed_by_other` and a take mark `camera_control_changed` at the row of the
  next frame after the read. Q811 supersedes the words "no poll during a take" of Q784 for this read. Its reason:
  the four Kiyo Pro wedges "all began at a stream start or stop, never mid-stream and never during control polling
  alone" [M `research/usb_cameras/docs/kiyo_pro_wedge_research.md` §1], and one read each second is not a burst. No
  other control read is added during a take.
- **A model that the read harms** (Q811). The certify check `<label>:control-read:gaps` ([`certify.md`](certify.md)
  20.9) measures the frame gaps around each read for each camera model. When the local record or the shipped row of
  the model says that the check failed (the local row has `control_read` `harms`, or the shipped row has the limit
  code `control-read-harms`), the read of 11.4 pauses during a take for a camera of that model, on each build
  ([ADR-J1HD](../decisions/entries/J1HD-choices-of-the-control-read-check.md) item 4, accepted by Q843 of
  [ADR-88HQ](../decisions/entries/88HQ-decisions-of-the-user-on-q842-to-q856.md)). The
  status then shows the last value read. On a build with no control monitor, the read-back at the take end then finds
  a change; on a build with it, the control monitor does. With no evidence, or with `control_read` `ok`, the read
  stays. The setting `SKELLYCAM_CONTROL_READ=0` turns the read off on each build (11.4).
- **Read-back at the take start** (each build, Q768): at the record start, the control thread reads each control
  one time (one bounded `set_controls({})`). For exposure, gain and focus it compares the auto flag always, and the
  value only for a control that is in manual: a take can start with a control in auto (11.3, D37), and the value of
  a control in auto changes by itself [X 37]. A difference from the config gives the warning `control_changed_by_other` and
  a take mark `camera_control_changed` at row 0. The source does not set the value back [X 9].
- **Read-back at the take end** (builds with no control monitor, for a model whose read pauses during a take):
  one read after the last frame of the take.
  A difference from the read of the take start, by the same rule (the auto flag always, the value only in manual),
  gives a take mark `camera_control_changed` with `row=unknown`.
- A control change that the control monitor finds during a take gives the warning `control_changed_by_other` and
  a take mark at the row of the next frame. Outside a take, it gives only the warning.
- The accepted gap (Q797): on a build with no control monitor, a change by an attached tool is found at the next read
  of 11.4, up to 1 s late; for a model whose read pauses during a take, only the read-back at the take end finds it.
  The warning `camera_attached` names the tool before the take, so that the person can quit it.
- QX-1 is decided (Q811, answer (b)): see the two items on older builds above.

### 21.7 The take marks [Q783]

The take marks are warnings of the manifest ([`recorder.md`](recorder.md) 6.6), beside `camera_gap` and
`camera_dead`. Their `detail` is a text for people (SFF-727), in these forms [X 11]:

| Code | `detail` |
|---|---|
| `camera_shared` | `rows=<a>-<b> by=<name>`: rows of the timing sidecar of that camera. A join before the take start gives `a` = 0. A process that stays to the end gives `b` = the last row. |
| `camera_control_changed` | `row=<k> control=<exposure, gain, focus or other>`, or `row=unknown control=<name>` after the read-back at the take end. The OS does not name the process that changed a control. |

A reader can then flag the frames of that interval. The format of skellyspecs must list the two codes, and
[`recorder.md`](recorder.md) 6.6 must name them. Both changes are owed ([open-work.md](../decisions/open-work.md)).

### 21.8 Messages, and the line before a take [Q758, Q768, Q782]

- The warnings of the status (8.4) [X 12]: `camera_attached` ("<name> is attached to this camera and can change
  its settings. Quit it before a take."), `camera_shared` ("<name> also streams this camera.") and
  `control_changed_by_other` ("Another program changed <control>."). Their owners, storage and lifetimes go into
  [`camera-requests.md`](camera-requests.md) 1.5 (owed).
- The in-use failure names the process where the OS gives it: "in use by <name>. Quit it and try again". With no
  name: "in use by another program" (D13).
- The UI shows one line before a take (Q768): "Close other camera apps (for example LogiTune, Razer Synapse, Teams,
  browser tabs)". The UI spec [`preview-4b.md`](preview-4b.md) must take the line (owed). Certify gives the same
  line before a run ([`certify.md`](certify.md) 20.1).

### 21.9 Facts not verified

| Fact | Source | Certify check |
|---|---|---|
| The monitor reports a reader that joins after the start | [S5], inferred | `<label>:in-use-mid-take` |
| A shared reader can change exposure, gain and focus | [S1]: shared instances can change the legacy controls | `<label>:in-use-mid-take` |
| The source has no way to refuse a shared reader | inferred: no source names one | `<label>:in-use-mid-take` |
| The first report of the monitor comes within 1 s | inferred | `<label>:in-use:other-program` (`first_report_ms`) |
| The monitor shows each holder | refuted in part: it missed Signal on 2026-11-10 (21.4 item 4) | `<label>:in-use:other-program` (`holder_seen`) |
| A DirectShow client goes through Frame Server, so the monitor sees it | not checked | `<label>:in-use:other-program` |
| What a second program in exclusive mode gets | not checked | `<label>:in-use:other-program` |
| `0xC00D3704` with no holder is a USB bandwidth refusal | inferred | `group:open` reports the code and `holder_seen`; until a result shows it, the code stays `camera-in-use` |
| Shared readers exist on Windows 10, through MediaCapture | inferred | none; `<label>:in-use-mid-take` is `not-run` before build 26100 |

### 21.10 Test list

The IDs start at T-CAP-130. Thus they do not collide with the IDs of branches that are not merged [X 13]. Each test
uses a fake activity monitor and a fake control monitor (seams of the fake source), unless its kind is "windows".

| ID | Step | Kind | What it does | Pass criterion |
|---|---|---|---|---|
| T-CAP-130 | 3a | fake | The fake monitor reports, before the open: (1) another process that streams; (2) another process that is attached and does not stream; (3) only the own process id; (4) no report in 1 s. | (1) `failed`, code `camera-in-use`, stage `open`, the reason names the process; no `ActivateObject`. (2) `ready`, with the warning `camera_attached` that names it. (3) and (4) `ready` with no warning. |
| T-CAP-131 | 3a | fake | A streaming other process joins after `ActivateObject` and before the first frame. | `failed`, code `camera-in-use`, stage `first frame`. |
| T-CAP-132 | 3a | fake | Map `0x80070020` and each code of the in-use set of 6.7 (the map is plain Python, so the test runs on each OS). | Each gives `camera-in-use` at each open stage. |
| T-CAP-133 | 3a | fake | An open fails with `0xC00D3704`: (1) the monitor shows a streaming other process; (2) it shows none; (3) there is no monitor. | (1) `camera-in-use`, the reason names the process; (2) and (3) `camera-in-use` with the reason "in use by another program, or not enough USB bandwidth"; never `usb-bandwidth` (21.4 item 4). |
| T-CAP-134 | 3a | fake | Two fakes record 10 s. At 3 s a streaming other process joins the first; it leaves at 6 s. | The take records to the stop with no lost frame; `camera_shared` is in the status from the join to the leave; the manifest has one `camera_shared` with the rows of 3 s to 6 s and the name; the second camera has no mark. |
| T-CAP-135 | 3a | fake | A record start while a streaming other process is on one camera. | HTTP 409; the detail names the camera and the process; no take starts. |
| T-CAP-136 | 3a | fake | Build 22621: the fake control monitor sends a change of exposure during a take, and a second change 0.5 s after an own set of exposure. Build 22000: the same take. | 22621: one `control_changed_by_other` and one `camera_control_changed` mark at the row of the next frame; the change after the own set gives nothing. 22000: no `MFCreateCameraControlMonitor` call. |
| T-CAP-137 | 3a | fake | Build 19045 (Q811). A take where the fake changed exposure from -7 to -5 before the record start; a second take where the fake changes gain at 4.2 s; a third take with focus in auto whose value changes, and whose auto flag another process then turns off. | First take: the warning at the start and a mark at row 0. Second take: the one-second reads go on; one `camera_control_changed` mark at the row of the next frame after the first read that sees the new gain (at most 1 s after 4.2 s); no end read. Third take: no mark for the value of focus in auto; one mark for its auto flag. |
| T-CAP-146 | 3a | fake | Build 19045. A model whose local record row has `control_read` `harms`; a second model with no such row; a third whose shipped row has `control-read-harms`. A take of 10 s of each; the fake changes gain at 4 s during each. | First model: no control read between the read of the take start and the read of the take end; one mark `row=unknown control=gain`; the status shows the value of the start read. Second model: a read each second, and the mark at the row after the first read that sees the change. Third model: as the first. On build 22621 the first model also has no read during the take, and the control monitor gives the mark. |
| T-CAP-138 | 3a | fake | The fake name call returns the path of `LogiTuneAgent.exe` in a user folder; then it fails. | The warning text and the log hold `LogiTuneAgent.exe` and no folder; after the failure, "another program". |
| T-CAP-139 | 3a | fake | `MFCreateSensorActivityMonitor` fails, as on a build before 1703. | The camera opens as before this section; `activity_monitor` is `false`; no warning. |
| T-CAP-140 | 3a | fake | A process of another camera group of skellycam (another process id) streams the camera. | The rule of an other process: `camera-in-use` (Q796). |
| T-CAP-141 | 3a | fake | Open and close a camera; then a close that hangs at step 2 of 6.9. | The monitor (and the control monitor on build 22621) stops at step 1 of the close, before the flush; in the hang case it was stopped before the hang. |
| T-CAP-142 | 3a | fake | Two fakes; the fake monitor sends a report with a streaming other process on the link of the second camera only. | The first camera opens with no warning; the second is `camera-in-use` (21.3: each source reads only the report of its own link). |
| T-CAP-143 | 3a | fake | A take of 10 s; at 4 s an attached other process that does not stream joins. | The warning `camera_attached` from 4 s; no take mark; the take records to the stop. |
| T-CAP-144 | 3a | fake | Build 22621: the order of the control monitor calls. | `AddControlSubscription` comes before `Start`; a fake that answers a later subscription with `MF_E_INVALIDREQUEST` is never reached. |
| T-CAP-145 | 3a | fake | A reopen of a camera in the same group while the earlier camera process of that camera still shows in the report for 0.5 s. | The result is recorded: `camera-in-use` or a short `camera_attached`, as 21.2 says; no hang. The test documents the risk of 21.2; it does not decide it. |

Tests of each rule: 21.1 and 21.2 by T-CAP-130, 140 and 145; 21.3 by T-CAP-130, 138, 139, 141 and 142; 21.4 by
T-CAP-130 to 133 and 135; 21.5 by T-CAP-134 and 143; 21.6 by T-CAP-136, 137, 144 and 146; 21.7 by T-CAP-134, 136 and 137;
21.8 by T-CAP-130, 134 and 138. The line before a take (21.8) is a UI text; the 4b UI tests check it. The hardware
side of these rules is the certify checks of section 20 of [`certify.md`](certify.md).

## 22. Step 3b on `dom/integration`: JPEG encode at capture (2026-11-25)

### 22.1 Source and status

- The user decided on 2026-11-24 to build the JPEG encode at capture for uncompressed cameras, tests
  first (Q689, [ADR-CD2C](../decisions/entries/CD2C-decision-of-the-user-on-the-jpeg-encode-at-capture.md)).
  Thus each take is JPEG-MKV, also for a camera in a YUY2 or NV12 mode.
- Section 13 and the 3b rows of 16.2 are accepted
  ([ADR-4CQC](../decisions/entries/4CQC-phase-3-windows-capture-spec-and-test-list.md)). The user
  corrected step 3b with the answers V1 to V7 on 2026-11-19
  ([ADR-8MTY](../decisions/entries/8MTY-answers-v1-to-v7-of-the-user-to-the-3b-and-3c-tests.md)).
  Those answers and their failing tests were on branch `dom/3bc-tests`, which did not merge.
- On 2026-11-25 the user answered Q807 to Q810
  ([ADR-B95N](../decisions/entries/B95N-decisions-of-the-user-on-the-raw-mode-open-the-yuyv-format-and-the-3b-choices.md)):
  a camera with no MJPG mode at the floor opens its raw mode (Q807); a YUY2 take records `YUYV`
  (Q808); the 3c tests move in a later lane (Q809); the items of 22.6 are accepted (Q810).
- This section states the 3b part of V1 to V4 and V6 on this branch. Other lanes edit 16.2, 16.6 and
  16.7 at this time. When the lanes merge, the rows of 22.3 move to 16.2, and the counts of 16.6 and
  16.7 change with them (22.6 item 17).
- A mark [3WCA n] is item n of 22.6, the Python API that the tests use (Q810). A mark [N72V n] is item
  n of [ADR-N72V](../decisions/entries/N72V-choices-of-the-raw-mode-open-and-the-yuyv-format.md), a
  choice of an agent that the user accepted on 2026-11-26 (Q845). A mark [U Qn] is a decision of the
  user of 2026-11-26
  ([ADR-8WY3](../decisions/entries/8WY3-decisions-of-the-user-on-the-raw-mode-open-and-its-flag.md),
  [ADR-4TBY](../decisions/entries/4TBY-decisions-of-the-user-on-the-review-of-the-3b-code.md),
  [ADR-25VS](../decisions/entries/25VS-decisions-of-the-user-on-the-later-opens-and-the-size-floor.md),
  [ADR-Y2RN](../decisions/entries/Y2RN-decisions-of-the-user-on-the-size-floor-review-and-certify-quick-runs.md)). A mark
  [YQN1 n] is item n of [ADR-YQN1](../decisions/entries/YQN1-choices-of-the-size-floor.md), a proposed choice of
  an agent. A mark [ZEK6 n] is item n of
  [ADR-ZEK6](../decisions/entries/ZEK6-choices-of-the-jpeg-encode-at-capture-code.md), a choice of the agent
  that wrote the code, which the user accepted (Q881, Q886, Q887).
  V5 (OpenCV controls, except the empty mode list) and V7 (3c hardware) are not part of this section.

### 22.2 Rules of step 3b

- **Full mode list in 3b.** `CameraDeviceInfo` gets `capture_modes` (7.4) in step 3b [V1]. Its item is
  `CaptureModeEntry` [3WCA 1]. An exact duplicate is listed one time [3WCA 2]. For one size, the
  rounded rates ascend [3WCA 2]. For one size and rounded rate, MJPG comes first [D14], then the other
  formats in the order of the native list [3WCA 2]. H.264 and RAW have the reason "never opened"
  [agent 53] at each rate [3WCA 2]. A synthesized NV12 type is left out [agent 19]. With the OpenCV
  source, detection gives `capture_modes = []` [V5].
- **Whole-request check [V1, agent 20].** For a YUY2 or NV12 request, the check of 7.5 in the main
  process uses `capture_modes`, not `supported_modes`. A camera with no usable mode is refused (the size
  floor below).
- **Auto rate for YUY2 and NV12 [V2].** An auto rate (-1 or 0) looks at the modes of the requested
  format at the requested size: 30 if that format has 30, else 29.97, else its highest rate at the
  floor or above. With none, the camera fails at `set mode` with "no mode at 30 fps or more".
- **A camera with no MJPG mode [Q807].** An MJPG request (the default) for a camera with no MJPG mode
  at 30 fps or more at the requested size, but with a YUY2 or NV12 mode at 30 fps or more at that size
  [U Q881], opens the raw mode. The camera logs one line, and its frames are encoded to JPEG at capture. YUY2 comes before
  NV12 [N72V 1, U Q845]. The rate follows 7.5 for the raw format, and the auto rate of V2 [N72V 1]. The
  line is at INFO, one for each open of the raw mode. It holds the camera ID, the words "no MJPG mode"
  and the opened format [N72V 2]. The whole-request check of 7.5 applies the same rule with
  `capture_modes`, so the main process does not refuse a request that the raw mode serves [N72V 3]. A
  camera with an MJPG mode at the floor at that size opens MJPG and logs no such line. No UI flag shows
  the raw-mode open: the log line and the `capture_format` of the take are enough for now [U Q846].
- **Size floor [U Q887, Q888, Q889].** As with rates below 30 fps, skellycam ignores each mode of a size
  below 640x480; 640x360 is allowed too. A size is at the floor when its width is 640 or more and its
  height is 360 or more [U Q898] (one function, `modes.size_at_floor`) [YQN1 1, U Q900]. The floor applies everywhere
  the rate floor of U11 does: each OS, the native sources and the OpenCV source, and the mode list that
  the UI offers [U Q889]. It leaves a mode out of `supported_modes` (7.3), of the choice of a mode (7.5,
  13.1, the raw-mode open of Q807) and of the auto rate. `capture_modes` (7.4) lists such a mode with
  `selectable: false` and the reason "below 640x360"; a mode below both floors has this reason
  [YQN1 2]. A request for a size below the floor is refused as a request with no mode at the floor
  rate is: in the whole-request check (HTTP 422), else at the open, stage `set mode`, code
  `below-floor`, with the reason "no mode of 640x360 or more" [YQN1 3]. The 422 of a requested size below
  the floor says so: "camera `<id>`: the requested size `<w>x<h>` is below the smallest size 640x360"
  [YQN1 9]. After the open, a source that reports a size below the floor (the OpenCV source) fails the
  same way (14.1) [YQN1 4].
- **A camera with no usable mode [U Q887, Q889].** A camera whose every mode is below the size floor or
  below 30 fps is not usable: each request that selects it gets HTTP 422. This changes the behaviour
  of step 3a for a camera with modes of 640x360 or more at no rate of 30 fps or more and others below
  640x360. When a mode of the camera is below the size floor, the text names that floor:
  "camera `<id>` has no mode of 640x360 or more at 30 fps", with no list of modes [YQN1 9]; else the text
  of 7.5 stays.
- **The size in the UI [U Q888, Q889].** The resolution control (`CameraConfigResolution`) offers only
  sizes at the floor: its presets are 640x480, 1280x720 and 1920x1080, and a custom size below the floor
  is not applied [YQN1 5]. When the chosen size is below 1280x720 (a width below 1280 or a height below
  720), a note under the control tells the user that hand and face tracking will be limited by the
  resolution. The note does not block the choice. Its English text is "Hand and face tracking will be
  limited at this resolution. 1280 × 720 or more gives the best tracking." (key
  `trackingLimitedByResolution`) [YQN1 6, U Q900]. The note shows when the width is below 1280 or the height is
  below 720, so 960x960 shows it too [YQN1 11]. The second resolution control, in the settings of a grid
  tile (`CameraGridSettingsModal`), shows the same note; each control points at it with
  `aria-describedby` [YQN1 6]. A custom size below the floor is not applied: the typed numbers stay, and
  an error line under the control says "The smallest size is 640 × 360" (key `smallestSizeIs640x360`,
  in the error style of the camera list, `role="alert"`); the inputs point at it with `aria-describedby`
  [U Q899]. The line goes at a valid custom size, at a preset, at an empty field and when the resolution
  changes from another control. The two texts are also in the locale files of Spanish, Chinese
  (Simplified) and Arabic, the three languages of the docs copies; the other 37 locales fall back to English until
  there are native-speaker translations, and a native speaker reviews the three before a release [U Q900, Q948,
  ADR-CM9S 2]. A translation keeps "1280 × 720" and "640 × 360" as in English (T-CAP-165). In the Arabic file each
  size is in a left-to-right isolate (U+2066 before it, U+2069 after it), else the right-to-left text shows
  "720 × 1280". No test checks that all locale files have the same keys. The note and the line use the gray and the error text styles of the camera
  list. The UI has its own copy of the two bounds in `resolution-floor.ts`, with its unit test (T-CAP-165)
  [U Q900]. The default size of a camera config is 1280x720, the size that the user
  calls ideal (Q888).
- **The format of a raw take [Q808].** A take of a camera in YUY2 records `requested.capture_format`
  `"YUYV"` (SFF-800; [`recorder.md`](recorder.md) 6.7). This also applies to a camera that opened its
  raw mode by Q807: the take records the opened format, not the requested format [N72V 4]. A take of a
  camera in NV12 records `"NV12"`: SFF-800 on skellyspecs main lists it since 2026-11-26 (Q849)
  [U Q877]. The mode label of the ring (`CameraRingInfo.mode`) shows the requested format [U Q881].
- **Encoder in the status [V3].** The status has `jpeg_encoder`: `"cv2"` for a camera whose JPEG is
  encoded at capture (YUY2, NV12, and each camera of the OpenCV source), `null` for a camera that gives
  its own JPEG (MJPG). While Quick Sync is out of live code (13.2), the value is never `"quick_sync"`
  [U Q1145] ([ADR-QT8V](../decisions/entries/QT8V-decisions-of-the-user-on-quick-sync-out-of-live-capture.md)).
- **No fallback reports while Quick Sync is out [U Q1140, Q1143].** The software encoder of 13.2 has no
  fallback and holds no frame. Thus a camera gives no fallback WARNING line, no stop line with
  `encoder fallbacks`, no `warnings` item `encoder_fallback`, and its status has no flag `encoder_failed`.
  Until 2026-12-02 these reports [V3, 3WCA 3, 3WCA 7], the limit of held frames [U Q878, ZEK6 16], the drop
  of held frames at a close and the `cv2` route of an encoder that does not open [U Q881], and `cv2` for
  each later open after a fallback [U Q886, YQN1 8, YQN1 10] came with the Quick Sync path. Its
  re-introduction at phase 8 (13.2) decides them again. The check of 22.7 encodes one NV12 test frame of
  1280x720: the user asked for at least 640x480, ideally 720p (Q887), and an agent chose 720p [YQN1 12].
- **OpenCV source [V4].** A YUY2 or NV12 request gives a `cv2.imencode` JPEG at quality 90 of the
  image that OpenCV delivers. No Quick Sync check runs. `jpeg_encoder` is `"cv2"`. There is no input
  range: no range line in the log, because [`recorder.md`](recorder.md) 6.7 gives the range to the
  log only (22.6 item 18).
- **Full-range JPEG [V6].** The JPEG is always full range. `cv2` converts a limited-range frame with
  its default conversion, and a full-range frame with a full-range conversion. (With Quick Sync, before
  2026-12-02 and again after phase 8: a limited-range frame gets the range-expanding table first, and a
  full-range frame goes in unchanged.)
  The decoded JPEG matches the full-range BGR of the source (T-CAP-152), and the BGR ring image
  matches its decoded JPEG (T-CAP-153), within a mean absolute difference of 3 levels [3WCA 12]. The
  full-range conversion takes the frame to limited range by a table (BT.601), then uses the default
  OpenCV conversion. The tables run through `cv2.LUT`. The BGR ring uses the decided range (this closes
  22.4): it gets the image that `cv2` encoded [U Q887]. (With Quick Sync, from phase 8, the decode
  thread converts the raw frame with `DecodeInput.full_range` [ring 8.7].)
- **No Quick Sync check in the main process [U Q1140, Q1143].** The manager runs no Quick Sync check and
  starts no check child, so a raw request waits for no check. The camera status has no flag
  `quick_sync`. Until 2026-12-02 the manager ran the check of 22.7 in a worker thread at the first
  accepted request with a raw camera, and wrote the result into that flag [U Q887].
- **The recorder (note of 2026-11-20).** The camera writer of the take gets the encoded JPEG, with
  the same bytes as the ring frame of the same source frame [ring 5.3]. Each block of the camera file
  is that JPEG (22.6 item 19).

### 22.3 Test list of the encode at capture

The tests are in `skellycam/tests/capture/test_uncompressed.py`. The self-tests of their helpers are
in `test_helpers_uncompressed.py`. Each test runs on fake sources with THREAD workers and the virtual
clock. No test measures time. Before the product code, each test fails on an assertion or on a named
missing module, not with an error at collection (22.6 item 20).

| ID | Step | Kind | What | Pass when |
|---|---|---|---|---|
| T-CAP-61 | 3b | fake | As 16.2, and an auto rate (-1 and 0) at sizes where YUY2 has 30 and 60, 29.97 and 60, 24 and 60, and only 10, and MJPG has 30 [V2]. | As 16.2; the auto rate of V2; "no mode at 30 fps or more" at the size with only 10. |
| T-CAP-62 | 3b | fake | As 16.2. | As 16.2. |
| T-CAP-63 | 3b | fake | As 16.2: the case with no Quick Sync [U Q1144]. | As 16.2: no check runs, and `jpeg_encoder` is "cv2" [V3]. The case with Quick Sync is removed (2026-12-02). |
| T-CAP-64 | 3b | fake | Removed [U Q1144] (16.2). | Before 2026-12-02: as 16.2; the three reports of the fallback of 22.2 [V3, 3WCA 3]. |
| T-CAP-65 | 3b | fake | As 16.2. | As 16.2; "the log holds it": at least one log line of the camera gives "input range", then "limited" or "full", and each one gives the decision (22.6 item 18). |
| T-CAP-66 | 3b | fake | As 16.2, with `cv2.imencode` (the case with the fake Quick Sync encoder is removed on 2026-12-02 [U Q1144]). | As 16.2; the frames after the short frame are JPEGs with no flag (22.6 item 23). |
| T-CAP-67 | 3b | fake | As 16.2. | The recorder rule of 22.2 (22.6 item 19). |
| T-CAP-70 | 3b | fake | As 16.2. | As 16.2; the 422 names the one-rate rule (22.6 item 20). |
| T-CAP-71 | 3b | fake | Build `capture_modes` from the native types of T-CAP-25, with a native NV12 type and a RAW type added [V1]. | The JSON of 7.4 and 22.2. |
| T-CAP-89 | 3b | fake | As 16.2. | As 16.2, through `capture_modes` [V1]. |
| T-CAP-150 | 3b | fake | The OpenCV fake with `capture_fourcc` YUY2 and NV12; record [V4]. Also, since 2026-12-02 [U Q1140, Q1144], the native fake source with a YUY2 and with an NV12 camera, with the Quick Sync fake that reports "available". | No Quick Sync check runs; `jpeg_encoder` is "cv2"; each ring JPEG is byte-equal to the q90 `cv2.imencode` JPEG of an OpenCV image; no log line of the camera gives an input range. The native cameras: `jpeg_encoder` is "cv2"; no Quick Sync check runs and no Quick Sync encoder opens; each call of `FrameEncoder.feed` gives back the frame of that call, so each ring frame has the source frame number of the frame read in its own pass; each ring JPEG is a q90 JPEG with the chroma of the source. |
| T-CAP-151 | 3b | fake | OpenCV detection with a fake `cv2_enumerate_cameras`; Linux and macOS [V5]. | `capture_modes` is `[]` and `supported_modes` is `[]` for each camera. |
| T-CAP-152 | 3b | fake | YUY2 and NV12 fakes with `cv2.imencode` (the cases with the fake Quick Sync encoder are removed on 2026-12-02 [U Q1144]): (1) limited-range frames; (2) full-range frames (2 % of Y outside 16 to 235) [V6]. | The decoded ring JPEG equals the full-range BGR of the source within a mean absolute difference of 3 levels: (1) the default OpenCV conversion (limited range in); (2) the full-range BT.601 conversion. |
| T-CAP-153 | 3b | fake | As T-CAP-152, with the BGR ring on [V6] (with `cv2.imencode` only since 2026-12-02 [U Q1144]). | The BGR ring image of each frame equals the decoded ring JPEG of the same frame within 3 levels. |
| T-CAP-154 | 3b | fake | An MJPG request at 640x480 at 30 fps for four fakes: MJPG at 15 and YUY2 at 30 there; NV12 only there; NV12 and YUY2 there; MJPG at 30 and YUY2 there (each fake also has MJPG at 30 at 1280x720; the sizes follow the size floor of 22.2, Q887); record [Q807, Q808]. | The first three open YUY2, NV12 and YUY2, reach `ready`, log one line of 22.2 each, give ring JPEGs with the chroma of the source, show `jpeg_encoder` "cv2" and record `YUYV` for YUY2; the fourth opens MJPG, logs no such line and records `MJPG`. |
| T-CAP-155 | 3b | fake | A YUY2 request (`capture_fourcc`) records a take [Q808]. | `requested.capture_format` of the capture info is `"YUYV"`; each block of the camera file is a 4:2:2 JPEG. |
| T-CAP-156 | 3b | fake | Removed on 2026-12-02, both tests [U Q1144]. A request for YUY2 with a slow Quick Sync check; during the check, an exposure change that holds in its apply [ZEK6 2]. Also a request that the one-rate rule refuses, with a YUY2 camera. | The YUY2 request gets 409 with the reason of [`camera-requests.md`](camera-requests.md) 2.4a item 7; two changes never run at once. The refused request (422) runs no Quick Sync check. |
| T-CAP-157 | 3b | fake | Removed on 2026-12-02 [U Q1144]. A fake Quick Sync encoder that takes each frame and gives no JPEG and no error [U Q878]. | The camera falls back to `cv2.imencode` at the third frame; the first ring frame has `DISCONTINUITY`; the ring frames are exactly the frames given to the encoder; the WARNING line and the stop line come. |
| T-CAP-158 | 3b | fake | Removed on 2026-12-02 [U Q1144]. Quick Sync holds one frame; a reopen (BGR ring on), then the close [U Q881]. | Each encoder closes with one frame more in than out; each JPEG out is a ring frame of its own frame. |
| T-CAP-159 | 3b | fake | Removed on 2026-12-02 [U Q1144]. The encoder fails while no take runs; then a reopen [ZEK6 7]. | No `encoder_fallback` item; the WARNING line; the reopen opens no Quick Sync encoder; one fallback in the stop line. |
| T-CAP-161 | 3b | fake | Removed on 2026-12-02, both tests [U Q1144]. The encoder fails; then the group closes and a new group opens the camera in YUY2 again [U Q886]. | No second Quick Sync encoder opens; `jpeg_encoder` is "cv2" in the new group. |
| T-CAP-162 | 3b | fake | `supported_modes`, `capture_modes` and the mode choice with modes of 320x240, 424x240, 480x360, 600x480, 639x480, 640x359, 640x360 and 640x480 [U Q887, Q888]. | Only 640x480 and 640x360 are in `supported_modes` and selectable; the others have the reason "below 640x360"; a request for each of them fails at `set mode` with "no mode of 640x360 or more"; the raw-mode open of Q807 never opens a size below the floor. |
| T-CAP-163 | 3b | fake | A request for 320x240 to a fake with a mode there, with the MJPG and with the OpenCV detection data [U Q887, Q889]. | HTTP 422 with "no mode of 640x360 or more"; no camera opens. |
| T-CAP-164 | 3b | fake | The OpenCV fake opens and reports 320x240 for a request of 640x480 [U Q887, Q889]. | The camera fails, stage `set mode`, code `below-floor`, reason "no mode of 640x360 or more". |
| T-CAP-165 | 3b | UI unit | `resolution-floor.ts` of the UI: the size floor and the note of 22.2 [U Q888, Q889]. | 640x480, 640x360, 1280x720 are at the floor and 320x240, 424x240, 480x360, 639x480, 640x359 are not; the note shows for 640x480, 640x360, 1279x720 and 1280x719, not for 1280x720 and 1920x1080; the English text is as 22.2; the `es`, `zh-CN` and `ar` files have both keys, with "1280 × 720" and "640 × 360" unchanged. |
| T-CAP-160 | 3b | fake | `input_range` "full" and "limited" against the share of the warm-up; "auto" with the OS flag "full" [ZEK6 4]. | The log gives the set range; the ring JPEG is the full-range BGR of the source with that range, within 3 levels. |

The fake tests use sizes at the size floor of 22.2: 640x480 in place of 320x240, 1280x720 for a second
size, and 640x360 at 100 fps for T-RING-40 (two rings of about 89 MiB) [YQN1 7, U Q903].

T-CAP-150 to T-CAP-153 are T-CAP-105, T-CAP-106, T-CAP-109 and T-CAP-110 of `dom/3bc-tests` and of
ADR-8MTY. On this branch T-CAP-105 to T-CAP-114 are other tests (22.6 item 16). T-CAP-151 runs on
Linux and macOS only: on Windows, detection is Media Foundation (D11). Each other test runs on the
three systems. The fake Quick Sync encoder takes its input as full range, as Quick Sync does
[notes: Input range], and it keeps the chroma of the source (22.6 item 25). Since 2026-12-02 only T-CAP-150 uses
it, to show that live capture never opens it [U Q1144]. The rows of the removed tests stay for the record.

### 22.4 Open point

- The conversion of a raw frame to BGR for the BGR ring. [ring 8.7] says that it uses the decided
  input range of the camera.
  [ADR-467Z](../decisions/entries/467Z-step-2b-self-check-stop-opencv-threads-and-yuv-conversion.md)
  item 4 accepted the default OpenCV conversion, which takes the input as limited range. The two
  differ for a full-range camera. The conversion that passes T-CAP-152 and T-CAP-153 is the one that
  the product keeps [V6].

### 22.5 Tests that run later

These tests are not written or not run in this step. They are timed or CPU-heavy, or they need
cameras. The brief of the lane leaves them out (22.6 item 24).

- T-CAP-68 and T-CAP-69 (3b hardware, 16.2), and T-CAP-79 (`capture_modes` against the list of the
  prototype on the four cameras, step 3b by V1).
- The encode time of each frame with `cv2.imencode`, at 640x480, 1280x720 and 1920x1080, for YUY2 and
  NV12, with one to four cameras at 30 fps. The times of Quick Sync come from the certify rows
  `system:quick-sync-rate:...` ([`certify.md`](certify.md) 3.6.2) [U Q1146].
- The CPU of the camera process on the `cv2.imencode` path at 30 fps, with one to four cameras, with
  and without the BGR ring.
- T-CAP-49 (idle CPU under 2 % of one core) with a camera in an uncompressed mode.
- The 3b recording of 2.2 item 3.

### 22.6 Python API and rules of the port

The user accepted these items on 2026-11-25 (Q810). Items 1 to 14 were ADR-3WCA, and items 15 to 26
were ADR-0Z2F, items 1 to 12. `capture` is `skellycam.core.camera.capture`. Items 4, 5, 11, 13 and 14
are for the 3c and hardware tests that stay on `dom/3bc-tests` (Q809).

What a consumer sees:

1. `CaptureModeEntry` (pydantic, in `detect_cameras_devices.py`) is the item of `capture_modes` (V1),
   with the fields of 7.4 in the order of its JSON.
2. `capture_modes` (7.4): an exact duplicate (size, `fps_num`, `fps_den`, format) is listed one time.
   For one size, the rounded rates ascend. For one size and rounded rate, MJPG comes first, then the
   other formats in the order of the native list. H.264 and RAW have the reason "never opened" at
   each rate.
3. Until 2026-12-02, and again when Quick Sync comes back (13.2) [U Q1140]: an encoder fallback (V3): the
   `warnings` item has the kind `encoder_fallback`. It is in the status
   `warnings` while the take runs. The WARNING line holds the camera ID and `cv2.imencode`. At stop,
   each camera with an encoder logs a line with the camera ID, then `encoder fallbacks`, then the
   count.
4. A request to set a control that the status of a running camera shows as absent gets 422 with the
   text of 11.5.
5. OpenCV source (V5): "no white balance value" means that `CAP_PROP_WB_TEMPERATURE` reads 0 or less.
   The power line frequency is null, because OpenCV has no property for it.

The Python names and the test rules:

6. Until 2026-12-02: `capture.encoder.quick_sync_works() -> bool` was the central check (13.2), and the
   `CameraGroupManager` kept its result for one app run. Both are out of live code [U Q1140, Q1143].
7. `capture.encoder.open_quick_sync_encoder(format, width, height, *, quality)` gives an encoder with
   `encode(raw) -> list[bytes]` (the JPEGs that came out, in input order), `flush() -> list[bytes]`
   and `close()`. An exception from `encode` or `flush` is an encoder failure. Since 2026-12-02 only
   certify uses it (22.7 item 9) [U Q1140]; the loop rules of a failure (no second use, the held frames
   encoded again, "the first frame after the event") come back with Quick Sync at phase 8.
   `capture.encoder.FrameEncoder(format, width, height, full_range)` is the encoder of a raw open: its
   `feed(frame)` gives a list of (frame, JPEG, BGR image), today the frame of that call only, and its
   `name` is "cv2". The list form stays, so that the re-introduction changes no loop code [U Q1143].
8. `OpenedMode.os_range: str | None = None`: the range flag of the OS for the opened type
   (`"limited"`, `"full"`, or `None` when not set).
9. A raw frame of the wrong length is a 1-D uint8 array of the delivered bytes. `delivered_len` is
   its length.
10. `capture.modes.capture_modes(native) -> list[CaptureModeEntry]`. `choose_mode` uses
    `request.capture_fourcc`, the auto rate of V2, and never takes a synthesized NV12 type.
11. The control names `white_balance` and `power_line_frequency` in `ControlState`. `set_controls({})`
    reads them (11.4).
12. T-CAP-152 and T-CAP-153 (V6) accept a mean absolute difference of 3 levels.
13. Hardware switch `SKELLYCAM_HARDWARE_PROTOTYPE_MODES` (T-CAP-79): a JSON file outside the
    repository, with the native types of the prototype for each camera label, in the form of
    `flag_types` of its `parse.py` (`subtype`, `width`, `height`, `fps_num`, `fps_den`, `flags`).
14. T-CAP-76: the "history documents" are the files under `decisions/` and `specs/`. It comes with the
    3c tests, with a skip mark that the last commit of phase 3 removes.

Media Foundation (2026-11-26, [U Q887]): the range flag of the OS is `MF_MT_VIDEO_NOMINAL_RANGE` of
the current type (1 is full, 2 is limited, else not set). A raw frame is a NumPy view of the copied
bytes, with no second copy; `delivered_len` is its byte count.

The port of the 3b tests from `dom/3bc-tests`:

15. Scope: only the fake tests of step 3b moved: T-CAP-61 to T-CAP-67, T-CAP-70, T-CAP-71, T-CAP-89
    and T-CAP-150 to T-CAP-153, with the helpers in `uncompressed.py`, their self-tests and the raw
    path of `fake_source.py`. The 3c tests, the hardware tests and the 3c spec edits of V5 and V7 stay
    on `dom/3bc-tests`.
16. T-CAP-105, T-CAP-106, T-CAP-109 and T-CAP-110 of `dom/3bc-tests` and of ADR-8MTY are T-CAP-150 to
    T-CAP-153 here. The exclusive-access lane uses T-CAP-130 to T-CAP-140.
17. The text of step 3b is this section, not edits in 7.4, 8.4, 13, 14 and 16. When the lanes merge,
    the rows of 22.3 move to 16.2, and sections 7.4, 8.4 and 14 get the rules of 22.2.
18. The range of a camera is in the log only: a log line of the camera gives "input range", then
    "limited" or "full". A camera of the OpenCV source has no such line.
19. T-CAP-67 checks the take recorder: each frame that the camera writer gets is the `cv2` JPEG (the Quick
    Sync JPEG before 2026-12-02 [U Q1144]),
    with the same bytes as the ring frame of the same source frame, with no gap in the frame numbers,
    and each block of the camera file is one of these JPEGs.
20. Before the product code, a test fails on an assertion or on a named missing module. The fake gives
    `os_range` only when the product `OpenedMode` has the field, and `capture_modes` only when
    `modes.capture_modes` exists. `QuickSyncFake(available=False)` replaces nothing when
    `capture.encoder` does not exist; `available=True` then fails the test with the module name; any
    other missing module is raised. The tests assert that the status has `jpeg_encoder` before they
    read it. T-CAP-70 checks that the 422 names the one-rate rule.
21. The helpers that `capture_session.py` does not have are in `uncompressed.py`: `BgrImages` keeps a
    copy of each BGR ring image, and `stop_line_count(messages, camera_id, word)` reads a stop line.
22. T-CAP-150 runs on the virtual clock of `OpenCVFakeFactory`. It checks "no Quick Sync check" only
    when `capture.encoder` exists. `QuickSyncFake` counts a call of `check_quick_sync` (and of
    `quick_sync_works`, which live code no longer has) as a check.
23. In T-CAP-66 the frames after the short frame must also be JPEGs that decode.
24. The tests of 22.5 are left out of this step: they are timed or CPU-heavy, or they need cameras.
25. The fake Quick Sync encoder keeps the chroma of the source (4:2:2 from YUY2, 4:2:0 from NV12). A
    self-test checks it.
26. The read path of the decision log was at 92 % after the merge of fix lane 8. ADR-TC9B, ADR-53VB,
    ADR-JWZ1 and ADR-8ACV are absorbed (the user accepted this with Q810).

### 22.7 The Quick Sync check in a child process (Q879)

The user decided on 2026-11-26, spec and tests first: the check of 13.2 runs in a child process with a time limit,
and a hang or a crash means "no Quick Sync, use OpenCV" (Q879,
[ADR-4TBY](../decisions/entries/4TBY-decisions-of-the-user-on-the-review-of-the-3b-code.md) item 4). A mark
[VTW3 n] is item n of [ADR-VTW3](../decisions/entries/VTW3-choices-of-the-quick-sync-check-in-a-child-process.md), a
choice of an agent that the user accepted (Q937 of
[ADR-6PJ2](../decisions/entries/6PJ2-decisions-of-the-user-on-q929-to-q941.md)). Since 2026-12-02 only certify calls
the check [U Q1140]: items 6 to 8 give the route of the product before that date, which comes back with Quick Sync
at phase 8 (13.2).

1. **One mechanism.** The bounded child call of the detection (7.1) becomes one function of
   `capture/bounded.py`: `in_child(stage, what, target, args, *, limit_s, name)`. It starts a child with the
   `spawn` method, gives it the sending end of a pipe (`target(*args, sender)`), and returns the first message that
   is not `("alive", None)`. Each message must come within `limit_s`. A child with no message in time is killed:
   `CaptureFailure` with the code `hung`. A child that ends with no message gives `CaptureFailure` with the code
   `process-ended`, and the exit code of the child is in `exit_code`. At its end the call joins the child, and it
   kills a child that is still alive. Detection (7.1) and the Quick Sync check use this function. No other child
   mechanism is added [VTW3 1].
2. **The calls.** `capture.encoder.check_quick_sync(*, limit_s=QUICK_SYNC_LIMIT_S, check=None) -> QuickSyncCheck`
   runs the encode of the one NV12 test frame of 1280x720 (22.2 [YQN1 12]) in a child, through `in_child`. `check`
   is the seam of the tests: a module function with no argument that stands for the encode and gives True for a
   JPEG. With None the child takes the real encode from its own import of the module. `QuickSyncCheck`
   has `works` (bool), `failure` (null, or the value of item 4), `check_ms` (from the start of the child to its
   answer, or to the kill), `encode_ms` (the open, the encode and the flush in the child; null when the child gave
   no answer) and `exit_code` (the exit code of a child that crashed, else null). It never raises an `Exception`.
   Until 2026-12-02 `quick_sync_works() -> bool` was the central check of the manager (22.6 item 6): it gave
   `check_quick_sync().works`, and False on macOS with no child. It is out of live code [U Q1140]. The encode never
   runs in the main process [VTW3 2].
3. **The limit.** `QUICK_SYNC_LIMIT_S` is `BOUNDED_CALL_LIMIT_S` (5 s), the limit of the detection calls. The limit
   counts from the start of the child, so it holds the start of the child, its imports and the encode. On the
   development machine the whole check through a child took 1.03 to 1.08 s: the start of the child and the import of
   the encoder module 0.42 to 0.45 s, the encode with the import of PyAV 0.54 to 0.57 s (five runs, 2026-11-26). The
   first start of a child after a pause took 1.17 s for the imports only. Thus 5 s is about 4.7 times the measured
   time. The limit is not calibrated for other machines: `system:quick-sync` reports `check_ms` [VTW3 3].
4. **The answers.** Each answer other than a JPEG is "no Quick Sync, use OpenCV" (`works` False) [U Q879]:

   | What happens | `failure` | Log |
   |---|---|---|
   | The child gives a JPEG (it starts with `FF D8`). `works` True. | null | one INFO line "Quick Sync JPEG encoder works" with `check_ms` |
   | The child gives no JPEG. | `no-jpeg` | one INFO line, as before this section |
   | The encode raises in the child (no Intel GPU, no driver, a build of FFmpeg with no QSV). | the class name of the error, never its text | one INFO line with the class and the text, as before this section |
   | No answer within the limit. The child is killed. | `timed-out` | one WARNING line with "time-out" and the limit |
   | The child ends with no answer (a crash, an access violation, `os._exit`). | `crashed` | one WARNING line with "crashed" and the exit code |
   | Another error of the child call (the child does not start, its answer is not a result). | the class name of the error | one WARNING line with "error", the class and the text |

   Each WARNING line ends with "cv2.imencode is used". An encode that raises is the normal answer on a machine with
   no Intel GPU, so it stays at INFO; only a fault of the child is a WARNING [VTW3 4].
5. **No process left.** After a time-out or a crash no check child is left: the call kills the child and joins it.
   A child that gives its answer and then does not end is joined for 5 s, then killed; its answer stands, and
   `check_ms` is still the time to the answer. The user decided that such a child means "does not work", with one
   WARNING line (Q938 of ADR-6PJ2); that is not built yet (open work: since 2026-12-02 it applies to the answer
   that certify reports), and T-CAP-175 tests the code of today. A child whose start fails (a target that does not pickle) can exist for a short time on Windows,
   because the process starts before the pickling; it ends by itself within about 2 s. A test checks each case with
   a process listing [VTW3 5].
6. **App start.** Until 2026-12-02 the child started only at the first accepted request that opened a raw camera
   (22.2). Since then no request starts it [U Q1140]. The start of the app starts no check child. The app already imports PyAV at its start (the
   take recorder, `take_recorder/mkv.py`), so the check adds no import to the start of the app; the child imports
   the encoder module and PyAV again, in its own process [VTW3 6].
7. **The wait of the request.** Until 2026-12-02 (no wait since then [U Q1140]): the worker thread of 22.2 waited
   for the child: about 1.05 s on the development
   machine (0.55 s before this section), at most the limit and the join. Then the whole-request check runs again
   (22.2), so the check of `request_runs` and its set have no wait between them
   ([`camera-requests.md`](camera-requests.md) 2.4a item 7). A request that the check refuses (422 or 409) starts no
   child [ZEK6 2] [VTW3 7].
8. **One time for each app run.** Until 2026-12-02 (out of live code since then [U Q1140]): the manager keeps the
   answer for its lifetime, also False after a time-out or a
   crash, and never starts a second check child in that app run [3WCA 6] [U Q879]. A lock of the manager holds the
   check: a second request that needs the answer while the check runs waits for that answer and starts no child.
   Only the request that ran the check writes the switch of 22.2 [VTW3 17]. The camera processes get it through the
   status flag `quick_sync` (22.2).
9. **certify.** The record-only check `system:quick-sync` ([`certify.md`](certify.md) 3.6.2) calls
   `check_quick_sync()`, the product call (certify 2.2). It does not set the answer of a manager [VTW3 8].
10. **The rate check of certify [U Q1146].** `capture.encoder.check_quick_sync_rate(format, width, height, *,
   limit_s=RATE_LIMIT_S, opener=None) -> dict` encodes synthetic frames of one format and size with Quick Sync in a
   child, through `in_child` (item 1), with a hard limit for the whole child (`RATE_LIMIT_S`, 15 s). It never
   raises an `Exception`, opens no camera and writes no file. The dict has `failure` (null, `timed-out`, `crashed`
   or a class name), `exit_code`, `open_error` (null or the class name of an open that raised) and `rows`, the
   result of `capture.encoder.measure_rate` for each measured row ("30", "60", "max"). `opener` is the seam of the
   tests: a module function that stands for `open_quick_sync_encoder`, as `check` of item 2. `measure_rate(encoder,
   frames, count, rate, *, clock, sleep, cpu)` runs in the child; its clock, sleep and CPU calls are seams, so its
   tests need no child and no real time.
   [`certify.md`](certify.md) 3.6.2 gives what it measures and the rows `system:quick-sync-rate:...`
   ([ADR-E30T](../decisions/entries/E30T-choices-of-the-quick-sync-out-of-live-capture-lane.md), proposed).

The tests are in `skellycam/tests/capture/test_quick_sync_child.py`. The tests that start a child are marked
`capture_timing`, as the detection tests of 7.1 are (a child start is slow under load). They use fake checks in the
module `skellycam/tests/capture/quick_sync_child_fakes.py`, because a `spawn` child imports its target by name.
T-CAP-240 to T-CAP-242 start no child and use a virtual clock.

| ID | Step | Kind | What | Pass when |
|---|---|---|---|---|
| T-CAP-166 | 3b | fake child | `check_quick_sync` with a fake check that gives True. | `works` True, `failure` null, `check_ms` and `encode_ms` above 0, `exit_code` null; one INFO line, no WARNING line. |
| T-CAP-167 | 3b | fake child | A fake check that gives False. | `works` False, `failure` `no-jpeg`; no WARNING line. |
| T-CAP-168 | 3b | fake child | A fake check that hangs (60 s), with `limit_s` 1. | The call returns within 1 s + 2 s; `works` False, `failure` `timed-out`, `encode_ms` null; one WARNING line with "time-out"; no child is left (process listing). |
| T-CAP-169 | 3b | fake child | A fake check that ends its process with `os._exit(3)`; on Windows also with the code of an access violation (`0xC0000005`). | `works` False, `failure` `crashed`, `exit_code` 3 (and 3221225477); one WARNING line with "crashed" and the code; no child is left. |
| T-CAP-170 | 3b | fake child | A fake check that raises `RuntimeError`; and a check that cannot reach the child (a target that does not pickle). | The first: `works` False, `failure` `RuntimeError`, no WARNING line. The second: `works` False, `failure` the class name of the error, one WARNING line with "error". |
| T-CAP-171 | 3b | child | `check_quick_sync()` with the encode of the main process replaced by a function that records a call (before 2026-12-02: `quick_sync_works()`, and its macOS case) [U Q1144]. | A result comes back and the encode of the main process never ran. |
| T-CAP-172 | 3b | fake | Removed on 2026-12-02 [U Q1144]. The manager with `check_quick_sync` replaced by a counter that gives `timed-out`: an accepted MJPG request, a refused YUY2 request (422), then an accepted YUY2 request, then a second accepted YUY2 request. | The MJPG request and the refused request make no call; the accepted YUY2 request makes one call; the second request makes none; the status flag `quick_sync` of the camera is False. |
| T-CAP-173 | 3b | process | A new interpreter imports `skellycam.app`. | No child process of that interpreter exists after the import. |
| T-CAP-174 | 3b | fake | Removed on 2026-12-02 [U Q1144]. A group of two MJPG cameras runs; two YUY2 requests come at the same time, the second while a slow check of the first runs. | One check starts; each request ends with 200 or 409; the manager keeps the one answer. |
| T-CAP-175 | 3b | fake child | A fake check that gives True, then holds the exit of its child for 60 s. | `works` True; `check_ms` under 4000 (the time to the answer); the call returns after the join of 5 s; no child is left. |
| T-CAP-240 | 3b | fake | `measure_rate` (item 10, certify 3.6.2) with a fake encoder that holds one frame and a virtual clock: 60 frames at 30 fps, 60 at 60 fps, 120 with no pause [U Q1146]. | `frames_in` = `frames_out` (60, 60, 120); `held_max` 1; `late_frames` 0 at 30 and at 60; the unpaced result has no `late_frames` and has `fps` = frames over the virtual time; the encode times are the virtual times of the calls; no real time passes. |
| T-CAP-241 | 3b | fake | `measure_rate` with a fake that holds two frames, and with fakes whose call takes 40 ms and 20 ms of the virtual clock. | The hold of two: `held_max` 2 and each frame late at 30 fps but the last two, which the flush gives at once; 40 ms: each frame late at 30 fps; 20 ms: none late at 30 fps and each frame late at 60 fps. |
| T-CAP-242 | 3b | fake | `measure_rate` with a fake whose `encode` raises `RuntimeError` at its tenth call. | `failure` is `RuntimeError`; `frames_in` 9; no exception comes out. |
| T-CAP-243 | 3b | fake child | `check_quick_sync_rate` with a fake opener whose encoder hangs (limit 1 s), a fake opener that raises `RuntimeError`, and a fake opener that ends its process with `os._exit(3)`. | The hang: the call returns within 1 s + 2 s with `failure` `timed-out`; the raise: `open_error` `RuntimeError` and no measured row; the exit: `failure` `crashed` and `exit_code` 3; no child is left (process listing). |
| T-CAP-244 | 3b | child | The real `check_quick_sync_rate("NV12", 1280, 720)`. | Either `open_error` is set (no Quick Sync on this machine), or the three rows have `frames_out` = `frames_in` and `held_max` at most 1, with no `failure`; no child is left. |

Until 2026-12-02, T-CAP-156 (22.3) checked that the check of `request_runs` and its set have no wait between
them, with a slow check in place of `quick_sync_works`. The tests of the detection child (T-CAP-23, T-CAP-24, T-CAP-48) check the
detection through `in_child`.
