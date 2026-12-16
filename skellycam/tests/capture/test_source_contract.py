"""The source contract of the camera loop (windows-capture.md 4.1): the status `source` of a Media Foundation camera
gives `device.backend: "media_foundation"` to a take (recorder.md 6.7). No camera."""

import sys
from types import SimpleNamespace

import pytest

from skellycam.tests.capture_timings.loop_harness import CAMERA_ID, VClock, make_loop


@pytest.mark.skipif(sys.platform != "win32", reason="the media_foundation package is Windows only (U18)")
def test_a_media_foundation_take_gives_the_backend_media_foundation(monkeypatch):
    """CR15, recorder.md 6.7: the loop writes the status `source` of the real `MediaFoundationSource` before its open
    (no COM call here: the open fails), and the take facts of that camera give `device.backend: "media_foundation"`."""
    from skellycam.core.camera.capture.media_foundation.source import MediaFoundationSource
    from skellycam.core.camera.capture.source import CaptureFailure
    from skellycam.core.camera_group.camera_group import CameraGroup

    def no_open(request):
        raise CaptureFailure("open", "the test opens no camera")

    clock = VClock()
    source = MediaFoundationSource()
    monkeypatch.setattr(source, "open", no_open)
    loop = make_loop(monkeypatch, clock, source)
    with pytest.raises(CaptureFailure):
        loop._start_up()
    group = SimpleNamespace(configs={CAMERA_ID: loop.config}, cameras=SimpleNamespace(orchestrator=loop.gate))
    assert CameraGroup._take_camera(group, CAMERA_ID, device=None).backend == "media_foundation"
