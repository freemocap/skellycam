# script-purpose: local-study (the delivered rate of the test fake cameras under CPU load, ADR-4H48)
"""The delivered rate of the three real-time fake cameras of the tests under a synthetic CPU load (ADR-4H48).

No camera is opened. The kinds:

- `mock30`, `mock60`: `MockVideoCapture` (tests/mocks, the fake of `fake_session`), read by two camera threads in one
  process, each with a JPEG encode of the BGR frame (a mirror of the camera loop with the OpenCV source, not the
  product loop). Pacing: a sleep from the end of the last read.
- `mock30-deadline`, `mock60-deadline`: the same, with a read that sleeps to an absolute deadline (the first read plus
  one interval, then one interval more for each read) and does not sleep when it is late (option a of the entry).
  This variant is only in this script.
- `pull30`: `PullFakeSource` at 1280x720 (the fake of T-CERT-256), one reader that takes the mean of each frame (the
  OpenCV probe reads only the brightness).
- `push30`: `FakeSource` at 640x480, one reader.

The rate is `rate_check.measured_rate` of the product over frames 6 to 90 (the start-up window, 10.1) and, for
`pull30`, also over frames 90 to 180 (the auto window of the OpenCV probe). A reading counts frames as the product
does: the grab count and the clock after the read for the mock kinds, `source_frame_number` and `arrival_ns` of the
fake for the others.

The load: N processes that each run 20 ms of Python, then one JPEG encode of 640x480, with no end. All processes,
also this one, are pinned to the same `--cpus` logical CPUs (4 by default, the size of a CI runner).

Run: uv run python decisions/scripts/measure_fake_rate_under_load.py --out <file.jsonl>
"""

import argparse
import json
import multiprocessing as mp
import platform
import statistics
import sys
import threading
import time

import cv2
import numpy as np
import psutil

KINDS = ("mock30", "mock30-deadline", "mock60", "mock60-deadline", "pull30", "push30")
LIMIT = 0.03  # checked against rate_check.LIMIT in main()


def burn(stop, cpus):
    psutil.Process().cpu_affinity(cpus)
    cv2.setNumThreads(1)
    image = np.random.default_rng(1).integers(0, 255, (480, 640, 3), np.uint8)
    while not stop.is_set():
        t0, x = time.perf_counter(), 0
        while time.perf_counter() - t0 < 0.02:
            x += 1
        cv2.imencode(".jpg", image)


def rate(points, first, last):
    from skellycam.core.camera.capture import rate_check

    return rate_check.measured_rate(*points[first], *points[last])


def mock_kind(fps, deadline, frames):
    from skellycam.tests.mocks.camera_mock import MockVideoCapture

    class DeadlineMock(MockVideoCapture):
        """Option a: the schedule starts at the first read, which is due one interval later; each next read is due one
        interval after the last due time. A late read does not sleep, so the mean rate holds. The catch-up has no
        limit (a real driver keeps a few buffers)."""
        _due = None

        def read(self):
            now = time.perf_counter()
            if self._due is None:
                self._due = now + 1.0 / self._fps
            if self._due > now:
                time.sleep(self._due - now)
            self._due += 1.0 / self._fps
            self._frame_count += 1
            return True, self._generate_frame()

    results = {}

    def camera(name):
        mock = (DeadlineMock if deadline else MockVideoCapture)()
        mock._fps = float(fps)
        points = {}
        for n in range(frames + 1):
            ok, image = mock.read()
            points[n] = (n, time.perf_counter_ns())  # 10.6: the grab count and the clock after the read
            cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        results[name] = points

    threads = [threading.Thread(target=camera, args=(str(i),)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return [dict(camera=name, startup=rate(points, 6, 90), whole=rate(points, 6, frames))
            for name, points in sorted(results.items())]


def fake_kind(pull, frames):
    from skellycam.core.camera.capture.source import CaptureRequest
    from skellycam.tests.capture.fake_source import FakeScript, FakeSource, PullFakeSource, RealClock

    width, height = (1280, 720) if pull else (640, 480)
    source = (PullFakeSource if pull else FakeSource)(FakeScript(modes=((width, height, 30, 1, "MJPG"),)),
                                                      clock=RealClock())
    source.open(CaptureRequest(camera_id="0", width=width, height=height, framerate=30.0))
    points, n = {}, 0
    try:
        while n <= frames:
            frame = source.read_frame(2.0)
            if frame is None:
                raise RuntimeError("no frame in 2 s")
            points[n] = (frame.source_frame_number, frame.arrival_ns)
            if pull:
                float(frame.payload.mean())
            n += 1
        replaced = source.replaced_count
    finally:
        source.close()
    row = dict(camera="0", startup=rate(points, 6, 90), whole=rate(points, 6, frames), replaced=replaced)
    if pull:
        row["probe_auto"] = rate(points, 90, frames)
    return [row]


def measure(kind):
    if kind.startswith("mock"):
        return mock_kind(int(kind[4:6]), kind.endswith("deadline"), 120)
    return fake_kind(kind == "pull30", 180 if kind == "pull30" else 120)


def main():
    from skellycam.core.camera.capture import rate_check

    assert rate_check.LIMIT == LIMIT
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--loads", default="0,1,2,3,4")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--cpus", type=int, default=4)
    parser.add_argument("--kinds", default=",".join(KINDS))
    args = parser.parse_args()
    cpus = list(range(args.cpus))
    psutil.Process().cpu_affinity(cpus)
    context = mp.get_context("spawn")
    env = dict(python=sys.version.split()[0], opencv=cv2.__version__, numpy=np.__version__, psutil=psutil.__version__,
               platform=platform.platform(), logical_cpus=psutil.cpu_count(), pinned_cpus=cpus,
               switch_interval_s=sys.getswitchinterval())
    with open(args.out, "a", encoding="utf-8") as out:
        out.write(json.dumps(dict(env=env)) + "\n")
        for run in range(args.runs):
            for load in (int(x) for x in args.loads.split(",")):
                stop = context.Event()
                burners = [context.Process(target=burn, args=(stop, cpus), daemon=True) for _ in range(load)]
                for p in burners:
                    p.start()
                time.sleep(1.5 if load else 0.0)  # the burners import and start
                try:
                    for kind in args.kinds.split(","):
                        for row in measure(kind):
                            row.update(kind=kind, load=load, run=run)
                            out.write(json.dumps(row) + "\n")
                            out.flush()
                            print(json.dumps(row), flush=True)
                finally:
                    stop.set()
                    for p in burners:
                        p.join(5)
                        if p.is_alive():
                            p.terminate()
    summarize(args.out)


def summarize(path):
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if '"kind"' in line]
    print(f"{'kind':16} {'load':>4} {'n':>3} {'startup mean':>12} {'min':>7} {'max':>7} {'fail 3%':>7} {'whole mean':>10}")
    for kind in KINDS:
        for load in sorted({r["load"] for r in rows}):
            group = [r for r in rows if r["kind"] == kind and r["load"] == load]
            if not group:
                continue
            nominal = float(kind[4:6])
            s = [r["startup"] for r in group]
            fails = sum(1 for v in s if abs(v - nominal) > LIMIT * nominal)
            extra = ""
            if kind == "pull30":
                p = [r["probe_auto"] for r in group]
                extra = f"  probe 90-180: mean {statistics.mean(p):.2f} min {min(p):.2f} max {max(p):.2f}"
            print(f"{kind:16} {load:>4} {len(s):>3} {statistics.mean(s):>12.2f} {min(s):>7.2f} {max(s):>7.2f} "
                  f"{fails:>7} {statistics.mean(r['whole'] for r in group):>10.2f}{extra}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--summary"]:
        summarize(sys.argv[2])
    else:
        main()
