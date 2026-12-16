# 4H48 evidence — the rate of the real-time fake cameras under CPU load

The study of Q1632 ([ADR-4H48](../entries/4H48-pace-the-mock-camera-by-an-absolute-deadline.md)). It changes no product
code, no test code and no limit.

## 1. The CI failures

| Run (`Tests`) | Head | System | Test | What failed |
|---|---|---|---|---|
| 49645631930 | 1a82d5eac | Windows | T-CERT-256 `[ctrl-c]` | `opencv-rate:auto` `fail` `rate-low`: `measured_fps` 22.29, `startup_fps` 30.1 |
| 49645631930 | 1a82d5eac | Linux | T-RING-37 (mode change) | "timed out: first new BGR frame"; the log has "declared 30.00 fps, measured 29.09 fps" for camera 0 and camera 1 |
| 49645631930 | 1a82d5eac | Windows | `test_blocking_behavior` of the mock | 10 reads at 60 fps took 0.263 s; the bound is 0.25 s |
| 49681976127 | f76925e4f | Linux, shard `rest` | T-RING-47 | "timed out: 10 BGR frames"; the log has "declared 30.00 fps, measured 29.09 fps" |

T-REC-19 (`test_queue_and_writer.py`) also failed in run 49645631930 on Windows. It is left out: it uses no fake
camera. Each failure came in phase 1 (4 workers of `pytest-xdist`). The start-up rate check (specs/windows-capture.md 10.1)
fails a camera outside 3 % of its mode rate: at 30 fps, below 29.10 fps (`rate_check.LIMIT = 0.03`,
`skellycam/core/camera/capture/rate_check.py:3`). A camera that fails it gives no frame, so the test times out on its
first frame.

## 2. How each fake paces its frames

There are three real-time fakes. Each test that uses the virtual clock (`VirtualClock`) is out of scope: its time does
not depend on the load.

### 2.1 `MockVideoCapture` (the fake of `fake_session`): a sleep from the end of the last read

`skellycam/tests/mocks/camera_mock.py:38-46`:

```python
target_interval = 1.0 / self._fps
now = time.time()
elapsed = now - self._last_frame_time
if elapsed < target_interval:
    sleep_time = target_interval - elapsed
    time.sleep(sleep_time)
self._last_frame_time = time.time()
```

The next frame is due one interval after the time when the last sleep ended, not one interval after the time when the
last frame was due. Each late wake (the overshoot of `time.sleep`, a wait for a CPU, a wait for the GIL) adds to the
period, and the mock never gets the time back. A read that comes later than one interval (a slow loop) also moves the
schedule. Thus the mean period is `1/fps + mean lateness`. The 3 % limit allows a mean lateness of 1.03 ms at 30 fps
and of 0.52 ms at 60 fps.

The product reads it through `OpenCVSource` (`ring_session.FakeCapture.grab` calls `MockVideoCapture.read`). The frame
number is the grab count and the time is the clock after `retrieve()`
(`skellycam/core/camera/capture/opencv_source.py:98-100`), so each late frame lowers the measured rate. `fake_session`
runs the cameras as threads of the test process (`WorkerMode.THREAD`, `skellycam/tests/frame_ring/ring_session.py:106`),
so the camera threads also share the GIL with the test.

Users of the class:

- `ring_session.FakeCapture`, through `fake_session` and `ring_children.py`: T-RING-25, 26, 27, 37, 39, 45 and 47. These
  tests use the real-time pacing.
- `capture_session.OpenCVFake` (`capture_session.py:800`), about 15 tests through `OpenCVFakeFactory`. The factory
  passes `clock=self.clock` (`capture_session.py:917`), so a grab waits on the virtual clock and never calls
  `MockVideoCapture.read`. Its pacing is not used. T-CAP-296 is one of these tests.
- `test_focus_gain.FocusMock` (T-CAP-296, through `OpenCVFakeFactory`, so on the virtual clock as above).
- `skellycam/tests/mocks/test_camera_mock.py`, the test of the mock.

### 2.2 `FakeSource` on `RealClock` (push): an absolute schedule with catch-up

`skellycam/tests/capture/fake_source.py:911` makes the schedule: `arrival += self._interval_ns(arrival)`. Frame k is due
at the arrival of frame k - 1 plus one interval, and the arrival is the scheduled time, not the clock time. The delivery
thread (`_deliver_loop`, line 1041) sleeps to the next due time and then calls
`self._deliver_until(time.perf_counter_ns())` (line 1050), which puts each frame that is due. After a late wake it puts
all late frames at once. Each frame has its scheduled `arrival_ns` and its own `source_frame_number`, and the rate
formula counts each delivered frame, also one that the waiting place replaced
(`rate_check.measured_rate`, `rate_check.py:12-14`). Thus the measured rate is the scheduled rate under each load. The
comment at `fake_source.py:1145-1146` says the same: "The fake arrival times come from a schedule, so the start-up rate
check stays exact."

### 2.3 `PullFakeSource` on `RealClock`: the push schedule behind a pull read

`fake_source.py:1076-1077`: `number, self._takes = self._takes, self._takes + 1` and `arrival_ns=started`. The frame
number counts the reads that got a frame, and the time is the clock time when the read started. A frame that the
reader did not take before the next frame came is replaced and lost (line 1057: "Frames that came while the loop did not
read are lost, as in the driver"). Thus the measured rate is the rate at which the reader takes frames: it falls when
the reader is late by more than one interval, and when the delivery thread puts two late frames at once. The pacing of
the delivery thread does not cause the loss. It is the model of the OpenCV driver, on purpose.

Users with `RealClock`: T-CERT-256 (`ctrl_c_child.py`, the OpenCV probe in a child process at 1280x720) and some tests
of `test_certify_focus_stops.py` and `test_certify_opencv_rate.py` (for example `StallsInRealTime`). The tests of
`test_rate_verdict.py` and most OpenCV probe tests use the virtual clock.

## 3. Measurements

Script: [measure_fake_rate_under_load.py](../scripts/measure_fake_rate_under_load.py) (its docstring gives each kind).
Command: `uv run python decisions/scripts/measure_fake_rate_under_load.py --out <file>` with the defaults (loads 0 to
4, 3 runs, 4 CPUs), under the exclusive test lock of the machine, 2026-12-15 21:27 to 21:33. Windows 11 (build 26300),
Python 3.13.18, OpenCV 5.1.0, NumPy 2.5.5, psutil 7.2.2, 28 logical CPUs, all processes pinned to logical CPUs 0 to 3
(the size of a CI runner), switch interval 5 ms. The raw output was not kept in git.

The load is synthetic: N processes that each run 20 ms of Python and then one JPEG encode of 640x480, with no end. Load
3 is the nearest to phase 1 of CI: the test and 3 other workers on 4 CPUs. Load 4 is one process more than the CPUs.
The mock kinds are a mirror of the camera loop (two camera threads in one process, each with a JPEG encode of each
frame), not the product loop. `n` counts cameras times runs. "Fail" counts the start-up windows (frames 6 to 90) outside
3 % of the nominal rate.

| Kind | Load | n | Start-up mean (fps) | Min | Max | Fail |
|---|---|---|---|---|---|---|
| `mock30` (today) | 0 | 6 | 29.75 | 29.74 | 29.77 | 0 |
| `mock30` | 1 | 6 | 29.67 | 29.58 | 29.70 | 0 |
| `mock30` | 2 | 6 | 28.41 | 27.86 | 29.12 | 5 |
| `mock30` | 3 | 6 | 27.02 | 26.57 | 27.51 | 6 |
| `mock30` | 4 | 6 | 26.89 | 25.45 | 28.13 | 6 |
| `mock30-deadline` | 0 to 4 | 30 | 29.98 to 30.02 (per load) | 29.85 | 30.09 | 0 |
| `mock60` (today) | 0 | 6 | 58.59 | 58.52 | 58.65 | 0 |
| `mock60` | 1 | 6 | 58.33 | 57.86 | 58.69 | 2 |
| `mock60` | 2 | 6 | 55.65 | 54.26 | 57.99 | 6 |
| `mock60` | 3 | 6 | 51.98 | 50.15 | 55.10 | 6 |
| `mock60` | 4 | 6 | 47.78 | 40.43 | 56.51 | 6 |
| `mock60-deadline` | 0 to 4 | 30 | 59.94 to 60.07 (per load) | 59.72 | 60.22 | 0 |
| `pull30` (1280x720) | 0 to 3 | 12 | 29.94 to 30.00 (per load) | 29.83 | 30.09 | 0 |
| `pull30` | 4 | 3 | 29.70 | 29.10 | 30.03 | 0 |
| `push30` | 0 to 4 | 15 | 30.00 | 30.00 | 30.00 | 0 |

The first run (21:27 to 21:33) measured a deadline variant that gave frame 0 at the first read, and frame k one
interval later each. The proposed design of the entry waits one interval for frame 0 too. The two differ only in frame
0, which is outside the window 6 to 90, so the numbers above still hold. A second run (22:07 to 22:09, the same
command with `--kinds mock30-deadline,mock60-deadline`, 3 runs, the exclusive lock) measured the proposed design:

| Kind | Load 0 | Load 1 | Load 2 | Load 3 | Load 4 | Min | Max | Fail |
|---|---|---|---|---|---|---|---|---|
| `mock30-deadline` (proposed design), mean of n=6 | 30.00 | 30.00 | 30.10 | 30.00 | 29.96 | 29.75 | 30.33 | 0 of 30 |
| `mock60-deadline` (proposed design), mean of n=6 | 60.01 | 60.00 | 60.00 | 60.16 | 59.96 | 59.49 | 61.01 | 0 of 30 |

The catch-up in the script has no limit, as in the proposed design. A real driver keeps only a few buffers, so after a
long stall it loses frames where the mock gives them all at once.

The auto window of the probe (frames 90 to 180) of `pull30` had a mean of 29.84 to 30.02 fps for each load; the lowest
value was 29.51 at load 4.

What the numbers show, on this machine only:

1. The mock of today loses rate with each load step. At load 3 (the nearest to CI) each start-up window failed the
   3 % limit at 30 fps. Without load it is already 0.8 % slow at 30 fps and 2.3 % slow at 60 fps: the sleep from the end
   of the last read adds the lateness of each wake.
2. The same mock with an absolute deadline held its rate within 0.5 % at each load, at 30 and at 60 fps.
3. The push fake is exact by construction (2.2).
4. The pull fake held its rate here. The 22.29 fps of T-CERT-256 in CI did not come again with this load: in that test
   the reader is the OpenCV probe in a child process at 1280x720, and its reader was late, not the schedule (2.3).
   The cause of that loss is CPU time of the reader on the CI runner [NV].

Each number is a fact about this machine. For Linux and macOS, and for the CI runners, each number is not verified
[NV]. The CI failures in section 1 agree with point 1: 29.09 fps of the mock under 4 workers on Linux.

## 4. Options

| Option | What changes | Cost | Risk | The tests that measure rate |
|---|---|---|---|---|
| (a) The mock paces by an absolute deadline: the first read is due one interval after it starts, and each next read one interval after the last due time; a late read does not sleep | `MockVideoCapture.read` in `skellycam/tests/mocks/camera_mock.py`, about 6 lines; the push fake already works so | One small test lane; the full run checks each user of the mock | After a stall, the mock gives the late frames at once, as a driver with a frame that waits. The catch-up has no limit, while a real driver keeps a few buffers. It does not model a camera that is slow: no test of `fake_session` needs that (a slow camera is a `FakeSource` script with `rate=`) | No limit, window or bound changes. The start-up check of `fake_session` sees the declared rate when the loop keeps up on average. `test_blocking_behavior` keeps its bounds: 10 reads still take 10 intervals |
| (b) Keep the mock and the `alone` markers of Q1620 and Q1625 | Nothing | The `fake_session` tests stay in phase 2, one at a time | The mock stays 0.8 % slow at 30 fps and 2.3 % slow at 60 fps with no load, so a busy machine can still fail a test in phase 2 | None |
| (c) A test reads the delivered rate and judges against it | The tests of `fake_session` set the reference of the start-up check to the delivered rate | A seam in the product check, or a patch of `rate_check` in each test | The check then tests nothing: it is a looser check, and Q912 needs the user for it | The start-up check of these tests stops to test the rate |

None of the options helps T-CERT-256: its pull fake keeps its schedule, and the reader is late. It keeps its `alone`
marker (Q1620).
