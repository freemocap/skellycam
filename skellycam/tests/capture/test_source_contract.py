"""The source contract of the camera loop (windows-capture.md 4.1, ADR-8ZPD): each source states each member that the
loop reads, a source that lacks one fails before any driver call, and the status `source` of a Media Foundation camera
gives `device.backend: "media_foundation"` to a take (recorder.md 6.7). No camera."""

import sys
from types import SimpleNamespace

import pytest

from skellycam.tests.capture.fake_source import FakeSource, PullFakeSource
from skellycam.tests.capture_timings.loop_harness import CAMERA_ID, ScriptSource, VClock, make_loop


def source_classes():
    from skellycam.core.camera.capture.opencv_source import OpenCVSource
    from skellycam.tests.certify.test_certify_opencv_rate import CloseRaises

    classes = [OpenCVSource, FakeSource, PullFakeSource, ScriptSource, CloseRaises]
    if sys.platform == "win32":  # the media_foundation package is Windows only (U18)
        from skellycam.core.camera.capture.media_foundation.source import MediaFoundationSource
        classes.append(MediaFoundationSource)
    return classes


def test_each_source_states_each_member():
    from skellycam.core.camera.capture.source import missing_members

    for source_class in source_classes():
        assert missing_members(source_class) == [], source_class.__qualname__


class Full:
    """A source with each member. Each driver call is logged; the open fails, so that a loop that opens ends."""
    name, searches, takes_focus_gain, counts_delivered_frames, timing_steps, retrieve_ns = (
        "fake", False, True, True, (), None)
    replaced_count = 0

    def __init__(self):
        self.calls = []

    def open(self, request):
        from skellycam.core.camera.capture.source import CaptureFailure
        self.calls.append("open")
        raise CaptureFailure("open", "the test source does not open")

    def read_frame(self, timeout_s):
        self.calls.append("read_frame")

    def set_controls(self, changes):
        self.calls.append("set_controls")
        return {}

    def close(self, restore=True, keep=()):
        self.calls.append("close")

    def diagnostics(self):
        from skellycam.core.camera.capture.source import empty_diagnostics
        return empty_diagnostics("fake")

    def exposure_range(self):
        return None

    def control_ranges(self):
        return {}


@pytest.mark.parametrize("missing", ["retrieve_ns", "control_ranges", "takes_focus_gain"])
def test_a_source_that_lacks_a_member_fails_before_each_driver_call(monkeypatch, missing):
    """The loop never gives the member a default: the camera is `failed` at the stage `open`, the reason names the
    member, and the source gets no open, no control set and no close."""
    clock = VClock()
    loop = make_loop(monkeypatch, clock, ScriptSource(clock))
    partial = type("Partial", (), {key: value for key, value in vars(Full).items()
                                    if key not in (missing, "__dict__", "__weakref__")})()
    loop.source_factory = lambda config: partial
    loop.source, loop.started, loop.ring_writer = None, False, None
    loop.run()
    failure = loop.status.info_dict()["failure"]
    assert loop.status.state == "failed" and failure["stage"] == "open"
    assert missing in failure["reason"], failure
    assert partial.calls == []


@pytest.mark.skipif(sys.platform != "win32", reason="the media_foundation package is Windows only (U18)")
def test_a_media_foundation_take_gives_the_backend_media_foundation(monkeypatch):
    """CR15, recorder.md 6.7: the loop writes the status `source` of the real `MediaFoundationSource` before its open
    (no COM call here: the open fails), and the take facts of that camera give `device.backend: "media_foundation"`."""
    from skellycam.core.camera.capture.media_foundation.source import MediaFoundationSource
    from skellycam.core.camera.capture.source import CaptureFailure
    from skellycam.core.camera_group.group_take import GroupTake

    def no_open(request):
        raise CaptureFailure("open", "the test opens no camera")

    clock = VClock()
    source = MediaFoundationSource()
    monkeypatch.setattr(source, "open", no_open)
    loop = make_loop(monkeypatch, clock, source)
    with pytest.raises(CaptureFailure):
        loop._start_up()
    take = SimpleNamespace(group=SimpleNamespace(configs={CAMERA_ID: loop.config},
                                                 cameras=SimpleNamespace(orchestrator=loop.gate)))
    assert GroupTake._take_camera(take, CAMERA_ID, device=None).backend == "media_foundation"
