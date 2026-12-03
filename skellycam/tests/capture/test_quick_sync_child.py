"""The Quick Sync check in a child process with a time limit (specs/windows-capture.md 22.7, Q879): T-CAP-166 to
T-CAP-171, T-CAP-173, T-CAP-175; and the rate check of certify (22.7 item 10, Q1146): T-CAP-240 to T-CAP-244.

The tests that start a child are `capture_timing`, as the detection child tests are: a child start is slow under
load. They use the fakes of `quick_sync_child_fakes`, which a `spawn` child imports by name. No test needs an Intel
GPU; T-CAP-171 and T-CAP-244 run the real encode in a child, and either answer passes. T-CAP-240 to T-CAP-242 start
no child and run on a virtual clock. T-CAP-172 and T-CAP-174 are removed (Q1144, ADR-QT8V): the manager no longer
runs the check.
"""

import logging
import subprocess
import sys
import time

import numpy as np
import psutil
import pytest

from skellycam.tests.capture import quick_sync_child_fakes as fakes
from skellycam.tests.capture.capture_session import capture_logs, product

ENCODER_MODULE = "skellycam.core.camera.capture.encoder"
WINDOWS = sys.platform == "win32"


def descendants():
    return {p.pid for p in psutil.Process().children(recursive=True)}


def assert_no_new_child(before, wait_s=2.0):
    """22.7 item 5: no check child is left (a process listing)."""
    deadline = time.monotonic() + wait_s
    while (left := {pid for pid in descendants() - before if psutil.pid_exists(pid)}) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not left, f"a check child is still alive: {left}"


def quick_sync_lines(handler, level):
    return [message for levelno, message, _ in handler.records if levelno == level and "Quick Sync" in message]


def check(**kwargs):
    """`check_quick_sync` with the logs of this process. Gives (result, INFO lines, WARNING lines, seconds)."""
    encoder = product(ENCODER_MODULE)
    with capture_logs() as handler:
        t0 = time.perf_counter()
        result = encoder.check_quick_sync(**kwargs)
        seconds = time.perf_counter() - t0
    return result, quick_sync_lines(handler, logging.INFO), quick_sync_lines(handler, logging.WARNING), seconds


@pytest.mark.capture_timing  # a spawned child must answer within the 5 s limit; slow under load
def test_t_cap_166_a_check_that_gives_a_jpeg_works():
    """T-CAP-166, 22.7 items 2 and 4: a fake check that gives True. `works` True, `failure` null, both times above 0,
    no exit code; one INFO line, no WARNING line."""
    before = descendants()
    result, infos, warnings, _ = check(check=fakes.gives_true)
    assert result.works is True and result.failure is None and result.exit_code is None, result
    assert result.check_ms > 0 and result.encode_ms is not None and result.encode_ms >= 0, result
    assert result.check_ms >= result.encode_ms, result
    assert len(infos) == 1 and "works" in infos[0], infos
    assert not warnings, warnings
    assert_no_new_child(before)


@pytest.mark.capture_timing  # a spawned child must answer within the 5 s limit; slow under load
def test_t_cap_167_a_check_that_gives_no_jpeg():
    """T-CAP-167, 22.7 item 4: a fake check that gives False. `works` False, `failure` `no-jpeg`; no WARNING line."""
    result, infos, warnings, _ = check(check=fakes.gives_false)
    assert (result.works, result.failure, result.exit_code) == (False, "no-jpeg", None), result
    assert result.encode_ms is not None, result
    assert len(infos) == 1, infos
    assert not warnings, warnings


@pytest.mark.capture_timing  # real time: the limit of 1 s plus the kill
def test_t_cap_168_a_check_that_hangs_is_killed_at_the_limit():
    """T-CAP-168, 22.7 items 3 to 5: a fake check that hangs for 60 s, with a limit of 1 s. The call returns within
    1 s + 2 s with `timed-out`; one WARNING line with "time-out"; no child is left."""
    before = descendants()
    result, _, warnings, seconds = check(check=fakes.hangs, limit_s=1.0)
    assert seconds <= 1.0 + 2.0, f"the check returned after {seconds:.2f} s"
    assert (result.works, result.failure, result.encode_ms, result.exit_code) == (False, "timed-out", None, None), \
        result
    assert result.check_ms >= 1000.0, result
    assert len(warnings) == 1 and "time-out" in warnings[0] and "cv2.imencode is used" in warnings[0], warnings
    assert_no_new_child(before)


@pytest.mark.capture_timing  # a spawned child must answer within the 5 s limit; slow under load
@pytest.mark.parametrize("fake, code", [(fakes.exits_3, 3)] + (
    [(fakes.exits_access_violation, fakes.ACCESS_VIOLATION)] if WINDOWS else []))
def test_t_cap_169_a_check_that_crashes_its_child(fake, code):
    """T-CAP-169, 22.7 items 4 and 5: a fake check that ends its process with `os._exit(3)`, and on Windows with the
    code of an access violation. `crashed` with the exit code; one WARNING line with "crashed" and the code; no child
    is left."""
    before = descendants()
    result, _, warnings, _ = check(check=fake)
    assert (result.works, result.failure, result.encode_ms, result.exit_code) == (False, "crashed", None, code), result
    assert len(warnings) == 1 and "crashed" in warnings[0] and str(code) in warnings[0], warnings
    assert "cv2.imencode is used" in warnings[0], warnings
    assert_no_new_child(before)


@pytest.mark.capture_timing  # a spawned child must answer within the 5 s limit; slow under load
def test_t_cap_170_an_encode_that_raises_and_an_error_of_the_child_call():
    """T-CAP-170, 22.7 item 4: a fake check that raises `RuntimeError` is the answer of the check (no WARNING line);
    a check that cannot reach the child (a lambda does not pickle) is an error of the child call: one WARNING line
    with "error" and the class."""
    result, infos, warnings, _ = check(check=fakes.raises)
    assert (result.works, result.failure, result.exit_code) == (False, "RuntimeError", None), result
    assert result.encode_ms is not None, result
    assert len(infos) == 1 and "RuntimeError" in infos[0], infos
    assert not warnings, warnings
    before = descendants()
    result, _, warnings, _ = check(check=lambda: True)
    assert result.works is False and result.failure not in (None, "no-jpeg", "timed-out", "crashed"), result
    assert result.failure.isidentifier(), f"`failure` must be a class name: {result.failure!r}"
    assert len(warnings) == 1 and "error" in warnings[0] and result.failure in warnings[0], warnings
    assert_no_new_child(before)


@pytest.mark.capture_timing  # the real encode in a child: about 1 s on the development machine
def test_t_cap_171_the_encode_never_runs_in_the_main_process(monkeypatch):
    """T-CAP-171, 22.7 item 2 [U Q1144]: `check_quick_sync()` with the encode of the main process replaced by a
    recorder gives a result, and the recorder never runs: the child takes the encode from its own import. (Before
    2026-12-02 it called `quick_sync_works()`, with a case for macOS.)"""
    encoder = product(ENCODER_MODULE)
    calls = []
    monkeypatch.setattr(encoder, "_encode_test_frame", lambda: calls.append("main") or True)
    result = encoder.check_quick_sync()
    assert isinstance(result.works, bool)
    assert result.encode_ms is not None or result.failure in ("timed-out", "crashed"), result
    assert not calls, "the encode of the check ran in the main process"


@pytest.mark.capture_timing  # real time: the join of 5 s after the answer, then the kill
def test_t_cap_175_a_child_that_answers_and_then_hangs_at_exit():
    """T-CAP-175, 22.7 items 2 and 5: the child gives a good answer and then does not end. `check_ms` is the time to
    the answer (well under the join of 5 s); the call kills the child, and no child is left."""
    before = descendants()
    result, _, _, seconds = check(check=fakes.answers_then_hangs_at_exit)
    assert result.works is True and result.failure is None, result  # the behaviour of today: a question for Dom
    assert result.check_ms < 4000.0, f"check_ms {result.check_ms:.0f} is not the time to the answer"
    assert seconds >= 4.5, f"the call did not wait for the exit of the child ({seconds:.2f} s)"
    assert_no_new_child(before)


@pytest.mark.capture_timing  # a new interpreter imports the app: a few seconds under load
def test_t_cap_173_the_app_import_starts_no_check_child():
    """T-CAP-173, 22.7 item 6: a new interpreter imports `skellycam.app`; no child process of it exists after the
    import."""
    code = ("import psutil, skellycam.app; "
            "print(len(psutil.Process().children(recursive=True)))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.strip().splitlines()[-1] == "0", out.stdout


# ---------------------------------------------------------------------------
# T-CAP-240 to T-CAP-244: the rate check of certify (22.7 item 10; certify.md 3.6.2; Q1146)
# ---------------------------------------------------------------------------

class VirtualTime:
    """The clock of `measure_rate`: `sleep` and each fake call move it; no real time passes."""

    def __init__(self):
        self.now = 100.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class HoldingEncoder:
    """A fake encoder that holds `hold` frames and takes `call_s` of the virtual clock for each call."""

    def __init__(self, time_, hold=1, call_s=0.002, fail_at=None):
        self.time, self.hold, self.call_s, self.fail_at = time_, hold, call_s, fail_at
        self.inside, self.calls = 0, 0

    def encode(self, raw):
        self.calls += 1
        if self.fail_at is not None and self.calls >= self.fail_at:
            raise RuntimeError("a fake encode error")
        self.time.now += self.call_s
        self.inside += 1
        out = max(0, self.inside - self.hold)
        self.inside -= out
        return [b"\xff\xd8"] * out

    def flush(self):
        out, self.inside = self.inside, 0
        return [b"\xff\xd8"] * out


def measure(encoder, time_, count, rate):
    frames = [np.zeros((4, 4, 2), np.uint8)]
    return product(ENCODER_MODULE).measure_rate(encoder, frames, count, rate, clock=time_.clock, sleep=time_.sleep,
                                                cpu=lambda: 0.0)


def test_t_cap_240_measure_rate_with_one_frame_held():
    """T-CAP-240, 22.7 item 10: a fake that holds one frame, 2 ms for each call: 60 frames at 30 fps and at 60 fps,
    120 with no pause. All frames come out, one is held at most, none is late; the unpaced result has `fps` and no
    `late_frames`; the encode times are the virtual times of the calls."""
    for count, rate in ((60, 30), (60, 60)):
        time_ = VirtualTime()
        result = measure(HoldingEncoder(time_), time_, count, rate)
        assert (result["frames_in"], result["frames_out"], result["held_max"]) == (count, count, 1), result
        assert result["late_frames"] == 0 and result["failure"] is None and "fps" not in result, result
        assert result["encode_ms_p50"] == result["encode_ms_max"] == 2.0, result
        assert time_.sleeps, "the paced rows did not wait between frames"
    time_ = VirtualTime()
    result = measure(HoldingEncoder(time_), time_, 120, None)
    assert (result["frames_in"], result["frames_out"], result["held_max"]) == (120, 120, 1), result
    assert "late_frames" not in result and not time_.sleeps, result
    assert result["fps"] == pytest.approx(120 / (120 * 0.002), rel=1e-6), result


def test_t_cap_241_measure_rate_counts_late_frames():
    """T-CAP-241: a fake that holds two frames is late on each frame at 30 fps but the last two, which the flush gives
    at once; a call of 40 ms is late on each frame at 30 fps; a call of 20 ms is on time at 30 fps and late on each
    frame at 60 fps."""
    time_ = VirtualTime()
    result = measure(HoldingEncoder(time_, hold=2), time_, 60, 30)
    assert (result["held_max"], result["late_frames"], result["frames_out"]) == (2, 58, 60), result
    time_ = VirtualTime()
    assert measure(HoldingEncoder(time_, call_s=0.040), time_, 60, 30)["late_frames"] == 60
    time_ = VirtualTime()
    assert measure(HoldingEncoder(time_, call_s=0.020), time_, 60, 30)["late_frames"] == 0
    time_ = VirtualTime()
    assert measure(HoldingEncoder(time_, call_s=0.020), time_, 60, 60)["late_frames"] == 60


def test_t_cap_242_measure_rate_with_an_encode_that_raises():
    """T-CAP-242: an `encode` that raises at its tenth call gives `failure` `RuntimeError` and `frames_in` 9; no
    exception comes out."""
    time_ = VirtualTime()
    result = measure(HoldingEncoder(time_, fail_at=10), time_, 60, 30)
    assert (result["failure"], result["frames_in"]) == ("RuntimeError", 9), result


@pytest.mark.capture_timing  # real time: children, a limit of 1 s plus the kill
def test_t_cap_243_the_rate_child_hangs_raises_or_crashes():
    """T-CAP-243, 22.7 item 10: a fake opener whose encoder hangs, with a limit of 1 s: the call returns within
    1 s + 2 s with `timed-out`. A fake opener that raises: `open_error` `RuntimeError` and no measured row. A fake
    opener that ends its process with code 3: `crashed` with `exit_code` 3. No child is left."""
    encoder = product(ENCODER_MODULE)
    before = descendants()
    t0 = time.perf_counter()
    result = encoder.check_quick_sync_rate("NV12", 1280, 720, limit_s=1.0, opener=fakes.opener_hangs)
    seconds = time.perf_counter() - t0
    assert seconds <= 1.0 + 2.0, f"the rate check returned after {seconds:.2f} s"
    assert (result["failure"], result["rows"]) == ("timed-out", {}), result
    result = encoder.check_quick_sync_rate("NV12", 1280, 720, opener=fakes.opener_raises)
    assert (result["failure"], result["open_error"], result["rows"]) == (None, "RuntimeError", {}), result
    result = encoder.check_quick_sync_rate("NV12", 1280, 720, opener=fakes.opener_exits_3)
    assert (result["failure"], result["exit_code"]) == ("crashed", 3), result
    assert_no_new_child(before)


@pytest.mark.capture_timing  # the real encode in a child: about 5 s on the development machine
def test_t_cap_244_the_real_rate_check_of_one_case():
    """T-CAP-244, 22.7 item 10: the real `check_quick_sync_rate("NV12", 1280, 720)`. Either Quick Sync does not open
    here (`open_error`), or the three rows have all frames out, at most one frame held, and no failure."""
    before = descendants()
    result = product(ENCODER_MODULE).check_quick_sync_rate("NV12", 1280, 720)
    assert result["failure"] is None, result
    if result["open_error"] is None:
        assert set(result["rows"]) == {"30", "60", "max"}, result
        for row in result["rows"].values():
            assert row["failure"] is None and row["frames_out"] == row["frames_in"] > 0, row
            assert row["held_max"] <= 1, row
    assert_no_new_child(before)
