"""Evidence of ADR-8ZPD: the wall time of one `CameraLoop._pass` with the fake pull source of `loop_harness`
(`ScriptSource`: MJPG frames, no camera, no wait), with the capture timings off and on.

Run: `uv run python -B decisions/scripts/measure_camera_loop_pass.py`. Each case: ROUNDS rounds of PASSES passes on a
new loop, after WARM passes. It prints the median, the best and the worst round in ns per pass.
"""
import statistics
import sys
import time

from _pytest.monkeypatch import MonkeyPatch

from skellycam.tests.capture_timings import loop_harness as h

ROUNDS, PASSES, WARM = 30, 3000, 300


def one_round(on):
    mp = MonkeyPatch()
    try:
        clock = h.VClock()
        source = h.ScriptSource(clock)
        loop = h.make_loop(mp, clock, source, on=on)
        for _ in range(WARM):
            loop._pass()
        t0 = time.perf_counter_ns()
        for _ in range(PASSES):
            loop._pass()
        return (time.perf_counter_ns() - t0) / PASSES
    finally:
        mp.undo()


def main():
    print(sys.version.split()[0], "rounds", ROUNDS, "passes", PASSES)
    for on in (False, True):
        rounds = sorted(one_round(on) for _ in range(ROUNDS))
        print(f"timing {'on ' if on else 'off'}: median {statistics.median(rounds):8.0f}  best {rounds[0]:8.0f}"
              f"  worst {rounds[-1]:8.0f}  ns/pass")


main()
