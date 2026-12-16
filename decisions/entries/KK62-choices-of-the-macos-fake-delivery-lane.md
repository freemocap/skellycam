# KK62 — Choices of the macOS fake-delivery lane: the reader of the fake delivers due frames, one browser worker on macOS CI, the timer step

**Status:** proposed, 2026-12-16 (lane `macos-fake-delivery`; the user answered Q1657 to Q1660 "yes").

## Decision

1. **Q1657, the fake.** On the real clock, `FakeSource.read_frame` (`skellycam/tests/capture/fake_source.py`) calls
   `_deliver_until(now)` before its take, and once more when the take gives None, then takes with a time-out of 0.
   Each frame keeps its scheduled `arrival_ns`, and `source_frame_number` counts each delivered frame. The reader
   checks the stop event and delivers under the lock of the fake, and `close` sets the stop event under that lock. So
   once `close` returned, the reader delivers no frame, also when its delivery started before the close. The 3 % limit, the deadline and the window do not change. A
   test that needs a slow camera sets it in its script (`rate`, `slow_period`, `intervals_ms`, `rate_windows`, holds).
   `specs/windows-capture.md` 16.1 states the rule.
2. **Q1657, the lasting check.** `test_fake_reader_delivers_the_due_frames_of_a_late_delivery_thread`
   (`skellycam/tests/capture/test_helpers.py`) runs a fake whose delivery thread wakes only each 70 ms. Each read
   waits up to 5 ms past the arrival of the next frame. Each read must give a frame on its schedule, and the reader and
   the thread must put each frame once and in order. It has no marker: a late reader also gets a frame that is due.
   `test_fake_reader_delivers_no_frame_after_close` holds a reader inside its delivery while `close` runs, and checks
   that no frame comes after `close` returned.
3. **Q1657, T-CERT-256 at 10 fps: not done.** The probe opens the fake through the product `choose_mode`. A 10 fps
   mode is below the floor of 30 fps (U11), so the open fails with `below-floor`. A 30 fps mode that delivers 10 fps
   fails `opencv-rate:auto` with `rate-low`, because the reference is the mode rate. Both break T-CERT-256 on each
   system. The lane leaves `ctrl_c_child.py` unchanged and asks the user (Q912: no limit or bound changes without the
   user). `specs/certify.md` 23.2 tracks T-CERT-256 on macOS as not verified.
4. **Q1658.** `workers` of `skellycam-ui/playwright.player.config.ts` is 1 on CI on Linux and on macOS (`darwin`),
   and 2 on Windows CI. `specs/player.md` 12 states it.
5. **Q1660.** The tool `tools/timer_lateness.py` measures 1000 calls of `threading.Event().wait(0.033)` and prints
   p50, p95 and the maximum lateness in ms as a Markdown table. The step "Measure the timer lateness" of the job
   `backend-tests` of `test.yml` runs it on one leg for each OS (shard `rest`, or the one leg of the quick tier), adds the
   table to the step summary, and has `continue-on-error: true`. The step runs on an idle runner before the tests, so
   its numbers are a lower bound of the lateness under the load of the tests; the table heading says so. The tool returns 0. Its first line is `script-purpose: ci (test.yml)`. The gate job does
   not change.

## Reason

- On the macOS runner the delivery thread woke each 65 to 80 ms in place of each 33 ms. Frame `s_a + 59` then came
  after the deadline of the early check (windows-capture.md 10.2), and certify gave `rate-low` (28.4 to 28.6 fps)
  for a fake that has the right schedule: T-CERT-261, T-CERT-12 and T-CERT-277 [step-1] failed. The read at the
  deadline now puts the due frame itself. [NV] on macOS until a macOS CI run passes.
- The fake and its reader both deliver under the lock of the fake (`_deliver_until` holds `self._lock`), so
  `_next_sfn` moves once for each frame. Without the lock around the stop in `close`, a reader that had passed the stop
  check could put frames after `close` returned (the test of item 2 put 6).
- Q1658: in the macOS player run 49804377686 (2 workers), T-PRV-43 got ready messages for 38 of 126 frames while a
  second preview test ran on the other worker. One worker on macOS changes how CI runs the tests, not a limit.
- The reader's change does not help a pull fake that waits in a long take: the take waits for the late thread. That
  is the T-CERT-256 failure (12.83 fps), so it needs the user's answer to item 3.
- The timer step gives the numbers for the three tests of Q1660 (the 150-row floor of the recorder, the no-gap check
  of the stop test and the 100 ms allowance of T-PRV-47). The lane does not change these tests.

## Evidence

- Windows 11, Python 3.13.18, this machine: the test of item 2 fails before the change of item 1 (`AssertionError:
  [0, None]`: the read for frame 1 gave None), and passes 5 of 5 runs after it. The close test of item 2 fails without
  the lock around the stop in `close` (7 frames after the close, 1 when it returned), and passes 3 of 3 runs with it.
- Windows 11, Python 3.13.18, this machine: `tools/timer_lateness.py` gave p50 0.21 ms, p95 0.82 ms, max 1.35 ms
  (one run of 1000 calls). The macOS numbers come from the CI step. [NV]

## Alternatives rejected

- A 10 fps mode in the `opencv` case of `ctrl_c_child.py`: the open fails at the floor of 30 fps (item 3).
- The fake reader waits only up to the next due time, then delivers: on macOS the timed wait of the reader is late
  too, so it does not fix a pull fake. It also changes more than Q1657 asks.
- The timer step on each shard: about 33 s on each of 8 legs on a push and 12 on a PR, for samples of the same
  runner images.
