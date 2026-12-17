"""Self-tests of the fake source knobs of the auto focus step (specs/certify.md 5.4.1, the test support [C8GP 25]):
`<name>_auto` in each diagnostics dict, `control_at_frame`, `skip_before`, `detail_by_focus` and `set_log`. Each test
runs one fake in this process on the virtual clock. No camera is used.
"""

import json

import cv2
import numpy as np

from skellycam.core.camera.capture.source import CaptureRequest, ControlSetting
from skellycam.tests.capture.fake_source import FakeScript, FakeSource, VirtualClock, detailed_jpeg

FOCUS_ON = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 30))


def opened(**values):
    source = FakeSource(FakeScript(controls=FOCUS_ON, **values), clock=VirtualClock())
    source.open(CaptureRequest(camera_id="0", width=640, height=480, framerate=30.0))
    return source


def sharpness(payload):
    image = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_8)
    return cv2.Laplacian(image, cv2.CV_64F).var()


def frames(source, count):
    return [source.read_frame(1.0) for _ in range(count)]


def test_each_diagnostics_dict_has_the_auto_flag_of_each_control():
    """`<name>_auto` from the controls of the fake, as Media Foundation gives it; the close dict keeps it beside
    `t_close_ms` and `restore_ok`."""
    source = opened()
    data = source.diagnostics()
    assert (data["exposure_auto"], data["gain_auto"], data["focus_auto"]) == (False, False, True)
    source.set_controls({"focus": ControlSetting(auto=False, value=30)})
    assert source.diagnostics()["focus_auto"] is False
    source.close()
    data = source.diagnostics()
    assert data["focus_auto"] is True and data["restore_ok"] is True and data["t_close_ms"] is not None


def test_control_at_frame_changes_the_state_from_that_frame():
    source = opened(control_at_frame=(("focus", True, 34, 5),))
    frames(source, 3)
    assert source._read_back()["focus"].value == 30
    frames(source, 5)
    assert source._read_back()["focus"].value == 34 and source._read_back()["focus"].auto is True


def test_skip_before_leaves_the_control_out_of_the_restore_record():
    """`focus_before_auto` is null, and the close restore makes no focus set."""
    source = opened(skip_before=("focus",))
    source.set_controls({})
    data = source.diagnostics()
    assert data.get("focus_before_auto") is None and data["exposure_before_auto"] is False
    source.set_controls({"focus": ControlSetting(auto=False, value=30)})
    sets = len(source.log.settings)
    source.close()
    assert not [s for s in source.log.settings[sets:] if "focus" in s]


def test_detail_by_focus_gives_one_blur_for_each_count_of_focus_sets():
    source = opened(detail_by_focus=(0, 32, 8))
    a = sharpness(frames(source, 2)[-1].payload)
    source.set_controls({"focus": ControlSetting(auto=False, value=30)})
    b = sharpness(frames(source, 2)[-1].payload)
    source.set_controls({"focus": ControlSetting(auto=True, value=None)})
    c = sharpness(frames(source, 2)[-1].payload)
    assert a > c > b > 100
    assert sharpness(detailed_jpeg(640, 480, 64)) < 100  # a large blur is below the floor of 5.4.1


def test_set_log_writes_each_set_with_changes(tmp_path):
    path = tmp_path / "sets.jsonl"
    source = opened(set_log=str(path))
    source.set_controls({})
    source.set_controls({"focus": ControlSetting(auto=False, value=30)})
    source.set_controls({"focus": ControlSetting(auto=True, value=None)})
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [line["changes"] for line in lines] == [{"focus": [False, 30]}, {"focus": [True, 30]}]
    assert {line["camera_id"] for line in lines} == {"0"}
