"""Evidence of ADR-8ZPD: the wall time of one `CameraLoop._pass` with the fake pull source of `loop_harness`
(`ScriptSource`, no camera, no wait).

Run: `uv run python -B decisions/scripts/measure_camera_loop_pass.py`. For an A/B, put a `git archive` of each commit
first on `PYTHONPATH` (the script then imports that copy, not the worktree). Each case: ROUNDS rounds of PASSES passes
on a new loop, after WARM passes. It prints the median, the best and the worst round in ns per pass.

The first two cases (MJPG, no take, no decode stage, timings off and on) were the only cases of the first runs. The
three more cases reach the frame lines that ADR-8ZPD changed, each with a stub that does no I/O for each frame:
- take: a take with a real camera writer whose `give` does nothing (`take.give`, `last_wait_end`);
- decode: `bgr_ring` with a decode stage whose `put` does nothing (the decode input);
- bgr on: a BGR source with the switch on (`retrieve_ns`); `cv2.imencode` gives a fixed JPEG, so the encode of the
  frame does not hide the loop lines.
"""
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
from _pytest.monkeypatch import MonkeyPatch

from skellycam.tests.capture_timings import loop_harness as h

ROUNDS, PASSES, WARM = 30, 3000, 300


def take_writer(loop):
    take = getattr(loop, "take", None)  # after the lane: `loop.take.writer`; before: `loop.take_writer`
    return take.writer if take is not None else loop.take_writer


def one_round(on, case="mjpg", passes=PASSES):
    mp = MonkeyPatch()
    folder = None
    writer = None
    try:
        clock = h.VClock()
        source = h.ScriptSource(clock, bgr=case == "bgr")
        loop = h.make_loop(mp, clock, source, on=on, bgr_ring=case == "decode")
        if case == "decode":
            loop.decode_stage = SimpleNamespace(waiting_place=SimpleNamespace(put=lambda item: None), decoded=0)
        if case == "bgr":
            fixed = np.frombuffer(h.JPEG, np.uint8)
            mp.setattr(cv2, "imencode", lambda ext, image, params: (True, fixed))
        if case == "take":
            folder = Path(tempfile.mkdtemp())
            h.start_take(loop, folder)
            writer = take_writer(loop)
            mp.setattr(writer, "give", lambda frame: None)
        for _ in range(WARM):
            loop._pass()
        t0 = time.perf_counter_ns()
        for _ in range(passes):
            loop._pass()
        return (time.perf_counter_ns() - t0) / passes
    finally:
        mp.undo()
        if writer is not None:
            writer.abandon()
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)


def report(label, rounds):
    rounds = sorted(rounds)
    print(f"{label}: median {statistics.median(rounds):8.0f}  best {rounds[0]:8.0f}  worst {rounds[-1]:8.0f}  ns/pass")


def main():
    print(sys.version.split()[0], "rounds", ROUNDS, "passes", PASSES)
    for on in (False, True):
        report(f"timing {'on ' if on else 'off'}", [one_round(on) for _ in range(ROUNDS)])
    report("take off  ", [one_round(False, "take") for _ in range(ROUNDS)])
    report("decode off", [one_round(False, "decode") for _ in range(ROUNDS)])
    report("bgr on    ", [one_round(True, "bgr", 1000) for _ in range(ROUNDS)])


main()
