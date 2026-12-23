import pytest

from skellycam.core.device_detection import macos_usb_presence as presence

NOT_RESPONDING = 0xE00002ED
NOT_PERMITTED = 0xE00002E2


@pytest.mark.parametrize("path, location", [
    ("0x10000032e69221", 0x00100000),
    ("0x2100000343f930a", 0x02100000),
    ("0x14200000046d0825", 0x14200000),
    ("FaceTime HD Camera", None),
    ("47B4B64B-7067-4B9C-AD2B-AE273A71F4B5", None),
    (None, None),
])
def test_usb_location_from_the_avfoundation_unique_id(path, location):
    assert presence.usb_location(path) == location


@pytest.mark.parametrize("results, attached", [
    ([0], True),
    ([NOT_RESPONDING, NOT_RESPONDING], False),
    ([NOT_RESPONDING, 0], True),  # one missed answer is not an unplug
    ([NOT_PERMITTED], None),
    ([None], None),
    ([OSError("no IOKit")], None),
])
def test_only_a_definite_non_answer_means_unplugged(monkeypatch, results, attached):
    answers = iter(results)

    def answer(location):
        result = next(answers)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(presence.sys, "platform", "darwin")
    monkeypatch.setattr(presence, "_get_status", answer)
    assert presence.usb_camera_is_attached("0x10000032e69221") is attached


def test_other_platforms_never_report_an_unplug(monkeypatch):
    monkeypatch.setattr(presence.sys, "platform", "linux")
    assert presence.usb_camera_is_attached("0x10000032e69221") is None
