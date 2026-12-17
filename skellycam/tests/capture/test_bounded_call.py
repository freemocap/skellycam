"""T-UNX-26, the shared part: the generic bounded call of `capture/bounded.py` with a limit argument
(specs/unix-capture.md 4.1; specs/windows-capture.md 3, 6.6).

The V4L2 source of step 7a calls it with the limit of 11 s for A-13; its fake (`STREAMOFF` and `S_FMT`)
waits for that step. Here the generic call runs plain functions that hang or are slow. The Media
Foundation wrapper runs the generic call and joins the MTA in each worker: that test runs on Windows only,
in a fresh process, as `test_media_foundation_com.py` does.
"""

import subprocess
import sys
import threading
import time

import pytest

from skellycam.tests.capture.capture_session import product
from skellycam.tests.pace import margin

BOUNDED_MODULE = "skellycam.core.camera.capture.bounded"


# A timed wait of the OS (`Event.wait`) can end a little before its limit on the clock of `perf_counter`: seen
# 10.99986 s for 11 s and 4.9996 s for 5 s on a loaded Windows machine. The limit is still proven to 2 ms.
EARLY_S = 0.002


@pytest.fixture(scope="module")
def t_unx_26_run():
    """The run of T-UNX-26: a close step that hangs (default limit 5 s); a slow call of 8 s with the limit of 11 s; a
    call that hangs with the limit of 11 s, at the same time. One run for the blocking test and the `pace` test."""
    bounded, source = product(BOUNDED_MODULE), product("skellycam.core.camera.capture.source")
    assert bounded.DEFAULT_LIMIT_S == 5.0 and bounded.SLOW_CALL_LIMIT_S == 11.0
    never = threading.Event()
    before = bounded.abandoned()
    results = {}

    def run(name, *args, **kwargs):
        t0 = time.perf_counter()
        try:
            results[name] = ("value", bounded.call(*args, **kwargs), time.perf_counter() - t0)
        except source.CaptureFailure as failure:
            results[name] = ("failure", failure, time.perf_counter() - t0)

    threads = [threading.Thread(target=run, args=("streamoff", "close", "STREAMOFF", never.wait)),
               threading.Thread(target=run, args=("slow s-fmt", "set mode", "S_FMT", lambda: time.sleep(8.0) or 7),
                                kwargs=dict(limit_s=bounded.SLOW_CALL_LIMIT_S)),
               threading.Thread(target=run, args=("hung s-fmt", "set mode", "S_FMT", never.wait),
                                kwargs=dict(limit_s=bounded.SLOW_CALL_LIMIT_S))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(120)
    return results, bounded.abandoned() - before


@pytest.mark.capture_timing  # real time: the limits of 5 s and 11 s
def test_t_unx_26_generic_bounded_call_with_a_limit(t_unx_26_run):
    """T-UNX-26: `hung`, stage `close`, not before 5 s; the slow call returns its value; the hung call gives `hung`,
    not before 11 s; each hung call counts in `abandoned()`. Blocking: the bound above is loose (10 times the limit);
    `test_t_unx_26_the_bounded_calls_end_within_their_tolerance` holds the strict upper bounds (16.1)."""
    results, abandoned = t_unx_26_run
    kind, failure, took = results["streamoff"]
    assert kind == "failure" and (failure.stage, failure.code, failure.hung) == ("close", "hung", True)
    assert failure.reason == "STREAMOFF did not return in 5 s"
    assert 5.0 - EARLY_S <= took <= 50.0, took
    assert results["slow s-fmt"][:2] == ("value", 7) and 8.0 <= results["slow s-fmt"][2] < 11.0
    kind, failure, took = results["hung s-fmt"]
    assert kind == "failure" and (failure.stage, failure.code) == ("set mode", "hung")
    assert failure.reason == "S_FMT did not return in 11 s"
    assert 11.0 - EARLY_S <= took <= 110.0, took
    assert abandoned == 2


@pytest.mark.pace  # Q619: only the bounds of time; the tolerances of 0.5 s grow by the margin on a hosted runner
@pytest.mark.capture_timing
def test_t_unx_26_the_bounded_calls_end_within_their_tolerance(t_unx_26_run):
    """T-UNX-26, the bounds of time: the hung calls end within 0.5 s (times the margin) after their limits."""
    results, _ = t_unx_26_run
    assert results["streamoff"][2] <= 5.0 + 0.5 * margin(), results["streamoff"]
    assert results["hung s-fmt"][2] <= 11.0 + 0.5 * margin(), results["hung s-fmt"]


def test_a_bounded_call_gives_the_value_or_the_error_of_the_function():
    """6.6: a call that returns in time gives its value; its exception reaches the caller unchanged; a
    function that returns after the caller gave up runs `on_late` with its value on the worker."""
    bounded, source = product(BOUNDED_MODULE), product("skellycam.core.camera.capture.source")
    assert bounded.call("open", "a quick call", lambda: 3) == 3
    with pytest.raises(source.CaptureFailure) as error:
        bounded.call("open", "a failing call", lambda: (_ for _ in ()).throw(
            source.CaptureFailure("open", "camera not found", code="not-found")))
    assert error.value.code == "not-found"
    late = threading.Event()
    with pytest.raises(source.CaptureFailure):
        bounded.call("open", "a late call", lambda: time.sleep(0.3) or 9, on_late=lambda value: late.set(),
                     limit_s=0.1)
    assert late.wait(2.0)


def test_t_cap_343_a_quick_control_read_of_each_second_writes_no_log_line(caplog, monkeypatch):
    """T-CAP-343 (6.6 [U Q1707]): the control read of each second (`_ControlThread`) that returns in less than 100 ms
    writes no line; a read of 100 ms or more writes its time; a control call of the start-up or of a live change, and
    each other step, keep their lines however quick; a failed read keeps its WARNING line."""
    bounded, source = product(BOUNDED_MODULE), product("skellycam.core.camera.capture.source")
    loop_module = product("skellycam.core.camera.capture.camera_loop")
    caplog.set_level("DEBUG", logger=BOUNDED_MODULE)

    def lines():
        found = [record.getMessage() for record in caplog.records if record.name == BOUNDED_MODULE]
        caplog.clear()
        return found

    def control_call(seconds=0.0):
        return bounded.call("set controls", "a control call", lambda: time.sleep(seconds) or {})

    # the wiring: the control thread reads after its timeout, inside the quiet block
    reads = []
    loop = loop_module.CameraLoop.__new__(loop_module.CameraLoop)  # the type hint of `_ControlThread`; no camera
    loop.camera_id, loop.search, loop._publish_controls = "cam", None, lambda readback: reads.append(1)
    loop.source = type("Source", (), dict(set_controls=lambda self, changes: control_call()))()
    monkeypatch.setattr(loop_module, "CONTROL_READ_INTERVAL_S", 0.02)
    thread = loop_module._ControlThread(loop)
    deadline = time.monotonic() + 5.0
    while len(reads) < 3 and time.monotonic() < deadline:
        time.sleep(0.01)
    thread.stop.set()
    thread.requests.put(None)
    thread.thread.join(5.0)
    assert len(reads) >= 3 and lines() == []

    with bounded.quiet_below(loop_module.QUIET_READ_MS):
        control_call(0.12)
    assert [line.split(" ok in ")[0] for line in lines()] == ["set controls: a control call:"]
    control_call()  # a set of the start-up or a live change: no quiet block
    bounded.call("open", "ActivateObject", lambda: 1)
    assert [line.split(" ok in ")[0] for line in lines()] == ["set controls: a control call:", "open: ActivateObject:"]
    with pytest.raises(source.CaptureFailure), bounded.quiet_below(loop_module.QUIET_READ_MS):
        bounded.call("set controls", "a control call", lambda: (_ for _ in ()).throw(
            source.CaptureFailure("set controls", "no gain control", code="control-failed")))
    assert [line.split(" after ")[0] for line in lines()] == ["set controls: a control call: no gain control"]
    control_call()
    assert len(lines()) == 1, "the block ends with its call, also after a failure"


MTA_CHILD = """
import ctypes
from skellycam.core.camera.capture.media_foundation import bounded

def apartment():
    kind, qualifier = ctypes.c_int(), ctypes.c_int()
    assert ctypes.WinDLL("ole32.dll").CoGetApartmentType(ctypes.byref(kind), ctypes.byref(qualifier)) == 0
    return kind.value

print("APTTYPE", bounded.call("open", "the apartment", apartment))
try:
    bounded.call("open", "a hang", lambda: __import__("time").sleep(2), limit_s=0.2)
except Exception as error:
    print("HUNG", error.code, error.reason)
print("ABANDONED", bounded.abandoned())
"""


@pytest.mark.skipif(sys.platform != "win32", reason="the media_foundation package is Windows only (U18)")
def test_the_media_foundation_wrapper_joins_the_mta_and_takes_a_limit():
    """W 6.6: the wrapper of `media_foundation/bounded.py` runs the generic call; each worker is in the MTA
    (APTTYPE_MTA = 1); the limit argument reaches the generic call; `abandoned()` counts the hung call."""
    process = subprocess.run([sys.executable, "-c", MTA_CHILD], capture_output=True, text=True, timeout=120)
    assert process.returncode == 0, process.stderr[-2000:]
    assert "APTTYPE 1" in process.stdout, process.stdout
    assert "HUNG hung a hang did not return in 0.2 s" in process.stdout, process.stdout
    assert "ABANDONED 1" in process.stdout, process.stdout
