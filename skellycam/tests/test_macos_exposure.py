"""Exposure on macOS goes to the camera as USB Video Class requests."""
from unittest.mock import Mock

import cv2
import pytest

from skellycam.core.camera import macos_exposure
from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera.config.image_rotation_types import RotationTypes
from skellycam.core.camera.opencv.opencv_helpers import opencv_apply_config
from skellycam.core.device_detection.macos_usb_presence import UsbAnswer

STALLED = 0xE000404F
CONFIGURATION = bytes([9, 2, 0, 0, 2, 1, 0, 0x80, 250])
VIDEO_CONTROL_INTERFACE = bytes([9, 4, 3, 0, 1, 0x0E, 0x01, 0, 0])
AUDIO_INTERFACE = bytes([9, 4, 0, 0, 0, 0x01, 0x01, 0, 0])
MICROPHONE_TERMINAL = bytes([12, 0x24, 0x02, 9, 0x01, 0x02, 0, 1, 0, 0, 0, 0])
CAMERA_TERMINAL = bytes([18, 0x24, 0x02, 5, 0x01, 0x02, 0, 0, 0, 0, 0, 0, 0, 0, 3, 0x2A, 0, 2])
PROCESSING_UNIT = bytes([13, 0x24, 0x05, 2, 5, 0, 0, 3, 0x7F, 0x17, 0, 0, 0])


class FakeCamera:
    def __init__(self, shortest=1, longest=5000, automatic_modes=0x09, refused=0):
        self.time, self.mode = 157, 8
        self.gain, self.default_gain = 32, 32
        self.limits = {0x82: shortest, 0x83: longest}
        self.automatic_modes, self.refused = automatic_modes, refused
        body = AUDIO_INTERFACE + MICROPHONE_TERMINAL + VIDEO_CONTROL_INTERFACE + CAMERA_TERMINAL + PROCESSING_UNIT
        self.descriptors = CONFIGURATION[:2] + (9 + len(body)).to_bytes(2, "little") + CONFIGURATION[4:] + body

    def request(self, location, request_type, request, value, index, data):
        if self.refused:
            self.refused -= 1
            return UsbAnswer(STALLED, b"")
        if request_type == 0x80:
            return UsbAnswer(0, self.descriptors[:data])
        control = value >> 8
        if index == 2 << 8 | 3:
            assert control == 4
            if self.default_gain is None:
                return UsbAnswer(STALLED, b"")
            if request == 0x01:
                self.gain = int.from_bytes(data, "little")
                return UsbAnswer(0, data)
            return UsbAnswer(0, (self.default_gain if request == 0x87 else self.gain).to_bytes(data, "little"))
        assert index == 5 << 8 | 3
        if request == 0x01:
            number = int.from_bytes(data, "little")
            if control == 2:
                self.mode = number
            else:
                assert self.mode == 1, "the exposure time is only accepted in manual mode"
                self.time = number
            return UsbAnswer(0, data)
        if control == 2:
            return UsbAnswer(0, bytes([self.automatic_modes if request == 0x84 else self.mode]))
        return UsbAnswer(0, self.limits.get(request, self.time).to_bytes(data, "little"))


@pytest.fixture
def camera(monkeypatch):
    camera = FakeCamera()
    monkeypatch.setattr(macos_exposure, "_usb_location", lambda camera_id: 0x00100000)
    monkeypatch.setattr(macos_exposure, "usb_device_request", lambda *request: camera.request(*request))
    return camera


def config(mode="MANUAL", exposure=-7):
    return CameraConfig(camera_id="cam", camera_index=0, exposure_mode=mode, exposure=exposure)


@pytest.mark.parametrize("exposure, hundred_microseconds", [(-5, 312), (-7, 78), (-10, 10), (-13, 1)])
def test_manual_exposure_reaches_the_camera_and_reads_back(camera, exposure, hundred_microseconds):
    applied = macos_exposure.apply_macos_exposure(config(exposure=exposure))
    assert (camera.mode, camera.time) == (1, hundred_microseconds)
    assert applied == ("MANUAL", exposure)


def test_a_time_the_camera_cannot_do_reports_what_it_uses(camera):
    camera.limits[0x82] = 3
    assert macos_exposure.apply_macos_exposure(config(exposure=-13)).exposure == -12
    assert camera.time == 3


@pytest.mark.parametrize("offered, chosen", [(0x09, 8), (0x03, 2), (0x0F, 8)])
def test_automatic_exposure_uses_a_mode_the_camera_offers(camera, offered, chosen):
    camera.automatic_modes, camera.mode = offered, 1
    assert macos_exposure.apply_macos_exposure(config("AUTO")) == ("AUTO", -7)
    assert camera.mode == chosen


def test_one_refused_request_is_sent_again(camera):
    camera.refused = 1
    assert macos_exposure.apply_macos_exposure(config()) == ("MANUAL", -7)


def test_a_camera_without_exposure_control_is_reported_as_automatic(camera, monkeypatch):
    camera.descriptors = CONFIGURATION[:2] + (9).to_bytes(2, "little") + CONFIGURATION[4:]
    assert macos_exposure.apply_macos_exposure(config()).mode == "AUTO"
    monkeypatch.setattr(macos_exposure, "_usb_location", lambda camera_id: None)
    assert macos_exposure.apply_macos_exposure(config()).mode == "AUTO"


def test_the_opencv_backend_reports_the_exposure_in_use(camera, monkeypatch):
    monkeypatch.setattr(opencv_apply_config.sys, "platform", "darwin")
    monkeypatch.setattr(opencv_apply_config, "logger", Mock())
    capture = Mock(spec=cv2.VideoCapture)
    capture.isOpened.return_value = True
    capture.get.side_effect = lambda setting: {
        cv2.CAP_PROP_FRAME_WIDTH: 1280, cv2.CAP_PROP_FRAME_HEIGHT: 720, cv2.CAP_PROP_FPS: 30}.get(setting, 0)
    monkeypatch.setattr("skellycam.core.camera.opencv.opencv_helpers.opencv_extract_config.platform", "darwin")
    applied = opencv_apply_config.apply_camera_configuration(capture, None, config(exposure=-9))
    assert (applied.exposure_mode, applied.exposure) == ("MANUAL", -9)

    rotated = applied.model_copy(update={"rotation": RotationTypes.ROTATE_180})
    camera.refused = 99
    kept = opencv_apply_config.apply_camera_configuration(capture, applied, rotated)
    assert (kept.exposure_mode, kept.exposure) == ("MANUAL", -9)


def test_detection_tells_which_cameras_have_an_exposure_that_can_be_set(camera):
    usb_camera = "0x10000032e69221"
    assert macos_exposure.macos_manual_exposure_available(usb_camera) is True
    assert macos_exposure.macos_manual_exposure_available("FaceTime HD Camera") is False
    camera.refused = 99
    assert macos_exposure.macos_manual_exposure_available(usb_camera) is None
    camera.refused = 0
    camera.limits = {0x82: 157, 0x83: 157}
    assert macos_exposure.macos_manual_exposure_available(usb_camera) is False
    camera.descriptors = CONFIGURATION[:2] + (9).to_bytes(2, "little") + CONFIGURATION[4:]
    assert macos_exposure.macos_manual_exposure_available(usb_camera) is False


def test_manual_exposure_restores_a_gain_left_at_its_minimum(camera):
    camera.gain = 0
    macos_exposure.apply_macos_exposure(config("AUTO"))
    assert camera.gain == 0
    macos_exposure.apply_macos_exposure(config())
    assert camera.gain == 32


def test_a_camera_without_gain_control_still_gets_its_exposure(camera):
    camera.default_gain = None
    assert macos_exposure.apply_macos_exposure(config(exposure=-6)) == ("MANUAL", -6)
    camera.descriptors = camera.descriptors.replace(PROCESSING_UNIT, b"")
    assert macos_exposure.apply_macos_exposure(config(exposure=-9)) == ("MANUAL", -9)


def test_a_camera_that_ignores_the_shortest_time_still_goes_dark(camera, monkeypatch):
    monkeypatch.setattr(macos_exposure, "_SECONDS_TO_SHOW_A_TIME", 0)
    shown = []

    def request(*arguments):
        answer = camera.request(*arguments)
        if camera.time >= 5 and (not shown or shown[-1] != camera.time):
            shown.append(camera.time)
        return answer

    monkeypatch.setattr(macos_exposure, "usb_device_request", request)
    assert macos_exposure.apply_macos_exposure(config(exposure=-12)) == ("MANUAL", -12)
    assert (shown[-1], camera.time) == (5, 2)
