"""Self-tests of the two speed settings of the fake (ADR-J0T5): `FakeScript.hang_s` and
`FakeSourceFactory.warm_up_frames`.

`hang_s` makes the hang of the fake shorter. The product limit `BOUNDED_CALL_LIMIT_S` stays 5.0.
`warm_up_frames` makes the warm-up of the camera loop shorter. It changes `rate_check.WARM_UP_FRAMES` only in a
camera process (PROCESS workers) or through the monkeypatch of `capture_app` (THREAD workers). The default stays
90. One test starts a process; the others run in this process, most on the virtual clock.
"""

import multiprocessing
import time
from types import SimpleNamespace

import pytest

from skellycam.tests.capture.capture_session import capture_app, product, ready_app_steps
from skellycam.tests.capture.fake_source import FakeScript, FakeSource, FakeSourceFactory, VirtualClock

RATE_CHECK = "skellycam.core.camera.capture.rate_check"
SOURCE = "skellycam.core.camera.capture.source"
FRAME_NS = 10**9 / 30  # the fakes deliver 30 fps


def test_hang_s_shortens_only_the_hang_of_the_fake():
    """A hang of 1.5 s raises the hung failure after 1.5 s of clock time. The product limit stays 5.0 s."""
    source = FakeSource(FakeScript(hang_at="open", hang_armed=True, hang_s=1.5), clock=VirtualClock())
    with pytest.raises(product(SOURCE).CaptureFailure) as failure:
        source.open(None)  # the hang comes before the mode choice, so the request is not read
    assert failure.value.hung and failure.value.stage == "open"
    assert failure.value.reason == "open did not return in 1.5 s"
    assert source.clock.now_ns() - VirtualClock.START_NS == 1_500_000_000
    assert product(SOURCE).BOUNDED_CALL_LIMIT_S == 5.0


def test_hang_s_must_be_above_0():
    assert FakeScript(hang_s=1).hang_s == 1  # an int is valid too ("1 to 1.5 s")
    with pytest.raises(AssertionError):
        FakeScript(hang_s=0.0)


def test_warm_up_frames_must_be_above_the_window_start():
    """The warm-up window of the rate check starts at frame `WINDOW_FIRST` (6), so a shorter warm-up must end
    after it."""
    with pytest.raises(AssertionError):
        FakeSourceFactory([FakeScript()], warm_up_frames=product(RATE_CHECK).WINDOW_FIRST)


def test_warm_up_frames_does_not_change_this_process_from_the_factory():
    """The factory call in the test process (THREAD workers) does not set the value: it would stay for the whole
    session. `capture_app` sets it with a monkeypatch. The monkeypatch here puts 90 back if the guard fails."""
    rate_check = product(RATE_CHECK)
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(rate_check, "WARM_UP_FRAMES", 90)
        factory = FakeSourceFactory([FakeScript()], warm_up_frames=20)
        factory(SimpleNamespace(camera_id=factory.camera_ids[0]))
        assert rate_check.WARM_UP_FRAMES == 90


@pytest.mark.parametrize("warm_up_frames, low, high", [(None, 89, None), (20, 19, 45)])
def test_capture_app_warm_up_frames_on_thread_workers(warm_up_frames, low, high):
    """THREAD workers on the virtual clock: the camera leaves the warm-up after about `warm_up_frames` frames
    (state `waiting` or `ready`). The default stays 90 frames. After the monkeypatch context, the value is 90 again, and the
    copy of the OpenCV block of certify (`opencv_rate.WARM_UP_FRAMES`) is never changed."""
    rate_check = product(RATE_CHECK)
    args = {} if warm_up_frames is None else {"warm_up_frames": warm_up_frames}
    with pytest.MonkeyPatch.context() as monkeypatch:
        with capture_app(monkeypatch, [FakeScript()], track=True, **args) as app:
            assert rate_check.WARM_UP_FRAMES == (warm_up_frames or 90)
            assert product("skellycam.core.certify.opencv_rate").WARM_UP_FRAMES == 90
            ready_app_steps(app)
            camera_id = app.factory.camera_ids[0]
            log = app.factory.logs[camera_id]
            opened = next(t for name, t, _ in log.events if name == "open")
            # one camera can pass `waiting` within one read of the fake, so the tracker can see `ready` first
            waiting = next((t for t, state in app.tracker.states(camera_id) if state in ("waiting", "ready")), None)
            assert waiting is not None, app.tracker.states(camera_id)
            frames = (waiting - opened) / FRAME_NS
            assert frames >= low, f"left the warm-up after {frames:.1f} frames"
            assert high is None or frames < high, f"left the warm-up after {frames:.1f} frames"
    assert rate_check.WARM_UP_FRAMES == 90


def _child_hangs(factory, camera_id, out):
    """In the camera process: make the source as the camera loop does, then open it (it hangs)."""
    rate_check = __import__(RATE_CHECK, fromlist=["WARM_UP_FRAMES"])
    source = factory(SimpleNamespace(camera_id=camera_id))
    t0 = time.perf_counter()
    try:
        source.open(None)
    except Exception as failure:  # noqa: BLE001 - its facts go to the parent
        out.put((rate_check.WARM_UP_FRAMES, getattr(failure, "hung", None), str(getattr(failure, "reason", failure)),
                 time.perf_counter() - t0))


def test_both_settings_reach_a_camera_process():
    """The factory goes to a spawned process with its scripts, as to a camera process. There, the factory call sets
    the warm-up, and the hang of the script is 0.2 s. This process keeps 90."""
    factory = FakeSourceFactory([FakeScript(hang_at="open", hang_armed=True, hang_s=0.2)], warm_up_frames=20)
    out = multiprocessing.Queue()
    process = multiprocessing.Process(target=_child_hangs, args=(factory, factory.camera_ids[0], out))
    process.start()
    try:
        warm_up, hung, reason, elapsed = out.get(timeout=60)
    finally:
        process.join(60)
    assert process.exitcode == 0
    assert (warm_up, hung, reason) == (20, True, "open did not return in 0.2 s")
    assert elapsed >= 0.2
    assert product(RATE_CHECK).WARM_UP_FRAMES == 90
