# XJB0 — Choices of the slow flag lane

**Status:** absorbed into [`specs/windows-capture.md#101-at-start-up-d22`](../../specs/windows-capture.md#101-at-start-up-d22), [`specs/windows-capture.md#106-a-source-that-does-not-count-delivered-frames-the-opencv-source`](../../specs/windows-capture.md#106-a-source-that-does-not-count-delivered-frames-the-opencv-source), [`specs/windows-capture.md#107-the-line-of-a-window-outside-the-limit`](../../specs/windows-capture.md#107-the-line-of-a-window-outside-the-limit), [`specs/windows-capture.md#141-linux-and-macos-d46`](../../specs/windows-capture.md#141-linux-and-macos-d46), [`specs/camera-requests.md#13c-the-search-on-a-source-that-does-not-count-delivered-frames`](../../specs/camera-requests.md#13c-the-search-on-a-source-that-does-not-count-delivered-frames), [`specs/camera-requests.md#15a-the-texts-of-a-slow-camera`](../../specs/camera-requests.md#15a-the-texts-of-a-slow-camera), [`specs/camera-requests.md#17-linux-and-macos-the-opencv-source`](../../specs/camera-requests.md#17-linux-and-macos-the-opencv-source), [`specs/camera-requests.md#18-ui`](../../specs/camera-requests.md#18-ui), [`specs/camera-requests.md#111-tests`](../../specs/camera-requests.md#111-tests), 2026-12-07 (commit to dom/housekeeping-5; was accepted, 2026-12-01 (user, Q1065, [ADR-V54P](V54P-opencv-block-decisions.md)); proposed, 2026-12-01 (agent of `dom/slow-flag-triage`)).

## Decision

The answers of the user are in
[ADR-N5HR](N5HR-decisions-of-the-user-on-the-slow-flag-of-the-opencv-source.md). The lane made these further
choices:

1. **A capability attribute, not a name.** A source tells the loop that it counts delivered frames by the class
   attribute `counts_delivered_frames` (`windows-capture.md` 10.6). `OpenCVSource` has `False`;
   `MediaFoundationSource` and the fake push source have `True`; a source with no attribute counts as `True`, as the
   loop already reads `searches` with `getattr`. The name `opencv` already serves other rules (the JPEG encoder
   name, the raw format), and a later pull source gets the rule from its own attribute.
2. **Each OS.** The attribute belongs to the class, so the OpenCV source of Linux and macOS gives no verdict
   after the start-up too. There the search does not run (`camera-requests.md` 1.7); the 10.2 check and the
   blocks of 10.3 follow 10.6.
3. **The start-up check keeps its verdict on the OpenCV source.** The loop reads the warm-up frames alone,
   before the gate (`windows-capture.md` 10.1). The generic camera read 25.73 fps there on 2026-12-01, and 10.5
   gives 25.74 fps.
4. **The search with no verdict** (`camera-requests.md` 1.3c): the early decision still ends a window, so the
   time limits of 1.3 hold; no value is measured again; the choice runs over each value that the camera set;
   `add_light` is false also for a dark image, because Q1043 says no "add light". Thus no text tells the user to
   add light on this source. A consequence that the user has not ruled on: the search can choose a value at
   which the camera is really slow (the Kiyo Pro at -6: 28.7 fps), and nothing on this source reports it.
5. **No verdict in both directions.** The 10.2 check of the OpenCV source also gives no `rate-high` verdict, and a
   block of 10.3 gives no "slow" warning (Q1043: "no slow").
6. **The line of 10.7.** Level INFO. Every window after the start-up whose rate is outside the 3 % limit gives it,
   on each source, also with no verdict, so that the OpenCV source still shows a slow window. The start-up check
   does not give it: it runs alone and its reason already gives the rate. The gap is measured between the arrival
   times of taken frames, the quantity that the rate uses. The loop adds the gate and read waits in each pass with its
   own clock (`camera_loop.perf_counter_ns`), always, not only when the capture timings are on: one read before
   the gate, one before and one after the read. In T-REQ-104 the line tells the two cameras apart: the camera at
   30 fps waited about 1050 ms at the gate in a window of 1.05 s, and the slow camera waited about 1000 ms in the
   read.
7. **No UI change.** The server sends no `too_slow` and no `add_light` for an OpenCV camera after the start-up, and
   `exposureRowText` shows no text without them. No new UI text says that the rate is not checked.
8. **The test fake.** `PullFakeSource` in `skellycam/tests/capture/fake_source.py` has the schedule of the push
   fake behind a pull read: `source_frame_number` counts the frames that the loop took, `arrival_ns` is the clock
   time when the read starts (as the old DirectShow stamp after `grab()`), the frames are BGR, the exposure range
   is not reported, and `counts_delivered_frames` is false. It holds no lock, so it runs on the virtual clock, and
   its tests are not timed.
9. **One commit for the spec and the log.** The spec links the new entries, and the link check runs at each
   commit. Thus the spec and the decision log land in one commit, before the failing tests.

## Reason

Each choice is the smallest one that builds Q1043 to Q1046 and keeps each other rule.

## Evidence

A repro on 2026-12-01 with the real loop and gate, the real clock and process workers, under the shared timing
lock, with two fake cameras at 1280x720 (a throwaway test, not committed). "Pull" is the fake behind a pull read
that stamps at the start of the read, as the OpenCV source did; "push" is the fake as it is.

| Case | Camera at 30.00 fps: search, 10.2 check | Second camera: search, 10.2 check, end |
|---|---|---|
| push, 30.00 and 29.2 | 30.00, 30.00 | 29.20, 29.20, `ready` |
| pull, 30.00 and 30.00 (also with a set of 100 ms, or a control read of 60 ms each second) | 29.2 to 30.3, all kept | the same |
| pull, 30.00 and 29.2 | 29.1 to 29.2, first windows 28.1 | 28.6, every value dropped, `too_slow` at 28.6 |
| pull, 30.00 and 29.5 | 29.4 to 29.7 | -11, -6 and -5 dropped at 28.6 |
| pull with the stamp after the read, 30.00 and 29.2 | 29.2 to 29.8, 29.22 | 29.2, 29.22, `ready` |

A push camera at a true 30.00 fps with arrival jitter (uniform up to 8 ms, normal sd 2 to 8 ms) missed no
search window and no 10.2 window in 20,000 runs of each case, with the product `ExposureSearch` and
`rate_check`.

## Alternatives rejected

- **A check on the name `opencv`.** It ties the rule to one name; see item 1.
- **No early decision on the OpenCV source.** A slow value would then wait for its whole window, and a search
  with slow values could pass the limit of 20 s.
