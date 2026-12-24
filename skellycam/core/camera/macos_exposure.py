"""Set a USB camera's exposure on macOS.

OpenCV's AVFoundation backend ignores exposure settings and always reports 0, which leaves the camera
in automatic exposure. USB cameras carry the standard USB Video Class exposure controls, so the
requests go to the camera itself. That works while it streams, and does not open the device.
"""
import logging
import math
import time
from functools import lru_cache
from typing import NamedTuple

from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera.config.exposure_modes import ExposureModes
from skellycam.core.device_detection.macos_usb_presence import usb_device_request, usb_location

logger = logging.getLogger(__name__)

_GET_DESCRIPTOR, _CONFIGURATION_DESCRIPTOR = 0x06, 0x0200
_SET_CUR, _GET_CUR, _GET_MIN, _GET_MAX, _GET_RES, _GET_DEF = 0x01, 0x81, 0x82, 0x83, 0x84, 0x87
_DEVICE_TO_HOST, _CLASS_INTERFACE_IN, _CLASS_INTERFACE_OUT = 0x80, 0xA1, 0x21

_INTERFACE_DESCRIPTOR, _CLASS_SPECIFIC_DESCRIPTOR = 0x04, 0x24
_VIDEO_CONTROL = (0x0E, 0x01)
_INPUT_TERMINAL, _CAMERA_TERMINAL_TYPE = 0x02, 0x0201
_PROCESSING_UNIT = 0x05

_MODE_CONTROL, _TIME_CONTROL = 0x02, 0x04
_GAIN_CONTROL = 0x04
_MANUAL = 0x01
# Cameras offer one or both of these; each lets the camera choose the exposure time.
_AUTOMATIC_MODES = (0x08, 0x02)
_TIME_UNITS_PER_SECOND = 10_000
_ATTEMPTS = 2
# About -11. Some cameras report a shorter time but keep showing the one before.
_SHORTEST_TIME_ALWAYS_SHOWN = 5
_SECONDS_TO_SHOW_A_TIME = 0.1


class CameraTerminal(NamedTuple):
    interface: int
    terminal: int
    processing_unit: int | None = None


class AppliedExposure(NamedTuple):
    mode: str
    exposure: int


def apply_macos_exposure(config: CameraConfig) -> AppliedExposure:
    """Set the exposure and return what the camera reports it is using.

    A camera without these controls stays automatic, and is reported so.
    """
    try:
        location = _usb_location(config.camera_id)
        if location is not None:
            return _apply(location, config)
        reason = "it is not a USB camera"
    except (OSError, LookupError) as error:
        reason = str(error)
    if config.exposure_mode != ExposureModes.AUTO.name:
        logger.warning(f"Camera {config.camera_id} stays in automatic exposure: {reason}")
    return AppliedExposure(ExposureModes.AUTO.name, config.exposure)


def macos_manual_exposure_available(device_path: str | None) -> bool | None:
    """Whether the camera lets us choose its exposure time. None when it did not answer clearly."""
    location = usb_location(device_path)
    if location is None:
        return False
    try:
        terminal = _camera_terminal(location)
        return (_read(location, terminal, _GET_MAX, _TIME_CONTROL, 4)
                > _read(location, terminal, _GET_MIN, _TIME_CONTROL, 4))
    except LookupError:
        return False
    except OSError as error:
        logger.debug(f"Exposure controls of camera {device_path} unknown: {error}")
        return None


def with_macos_exposure(config: CameraConfig) -> CameraConfig:
    applied = apply_macos_exposure(config)
    return config.model_copy(update={"exposure_mode": applied.mode, "exposure": applied.exposure})


def _apply(location: int, config: CameraConfig) -> AppliedExposure:
    terminal = _camera_terminal(location)
    if config.exposure_mode == ExposureModes.AUTO.name:
        supported = _read(location, terminal, _GET_RES, _MODE_CONTROL, 1)
        mode = next((mode for mode in _AUTOMATIC_MODES if supported & mode), None)
        if mode is None:
            raise LookupError("the camera offers no automatic exposure mode")
        _write(location, terminal, _MODE_CONTROL, 1, mode)
        return AppliedExposure(config.exposure_mode, config.exposure)
    _write(location, terminal, _MODE_CONTROL, 1, _MANUAL)
    shortest = _read(location, terminal, _GET_MIN, _TIME_CONTROL, 4)
    longest = _read(location, terminal, _GET_MAX, _TIME_CONTROL, 4)
    requested = round(2.0 ** config.exposure * _TIME_UNITS_PER_SECOND)
    exposure_time = max(1, shortest, min(longest, requested))
    if exposure_time < _SHORTEST_TIME_ALWAYS_SHOWN <= longest:
        # A camera that ignores the shorter time is then left dark instead of at any brightness.
        _write(location, terminal, _TIME_CONTROL, 4, _SHORTEST_TIME_ALWAYS_SHOWN)
        time.sleep(_SECONDS_TO_SHOW_A_TIME)
    _write(location, terminal, _TIME_CONTROL, 4, exposure_time)
    actual = _read(location, terminal, _GET_CUR, _TIME_CONTROL, 4)
    if actual <= 0:
        raise OSError("the camera reported no exposure time")
    _restore_default_gain(location, terminal, config.camera_id)
    return AppliedExposure(config.exposure_mode, round(math.log2(actual / _TIME_UNITS_PER_SECOND)))


def _restore_default_gain(location: int, terminal: CameraTerminal, camera_id: str) -> None:
    """Cameras keep their gain between apps, and one left at its minimum is nearly black in manual exposure."""
    if terminal.processing_unit is None:
        return
    unit = CameraTerminal(terminal.interface, terminal.processing_unit)
    try:
        default = _read(location, unit, _GET_DEF, _GAIN_CONTROL, 2)
        gain = _read(location, unit, _GET_CUR, _GAIN_CONTROL, 2)
        if gain != default:
            _write(location, unit, _GAIN_CONTROL, 2, default)
            logger.info(f"Camera {camera_id}: gain was {gain}, set to the camera's default {default}")
    except OSError as error:
        logger.debug(f"Camera {camera_id}: gain left as it is: {error}")


@lru_cache(maxsize=32)
def _known_usb_location(camera_id: str) -> int:
    from cv2_enumerate_cameras import enumerate_cameras

    from skellycam.core.camera.determine_backend import determine_opencv_camera_backend
    from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo

    for info in enumerate_cameras(determine_opencv_camera_backend().id):
        device = CameraDeviceInfo.from_camera_info(info)
        if device.camera_id == camera_id:
            location = usb_location(device.path)
            if location is not None:
                return location
    raise LookupError(f"macOS lists no USB camera {camera_id}")


def _usb_location(camera_id: str) -> int | None:
    try:
        return _known_usb_location(camera_id)
    except LookupError:
        return None


def _camera_terminal(location: int) -> CameraTerminal:
    header = _request(location, _DEVICE_TO_HOST, _GET_DESCRIPTOR, _CONFIGURATION_DESCRIPTOR, 0, 9)
    length = int.from_bytes(header[2:4], "little")
    return find_camera_terminal(
        _request(location, _DEVICE_TO_HOST, _GET_DESCRIPTOR, _CONFIGURATION_DESCRIPTOR, 0, length))


def find_camera_terminal(descriptors: bytes) -> CameraTerminal:
    """The camera terminal in a USB configuration descriptor, which holds the exposure controls."""
    interface = None
    found = None
    processing_unit = None
    position = 0
    while position + 2 <= len(descriptors) and descriptors[position] >= 2:
        descriptor = descriptors[position:position + descriptors[position]]
        if descriptor[1] == _INTERFACE_DESCRIPTOR and len(descriptor) >= 9:
            interface = descriptor[2] if (descriptor[5], descriptor[6]) == _VIDEO_CONTROL else None
        elif (interface is not None and len(descriptor) >= 8 and descriptor[1] == _CLASS_SPECIFIC_DESCRIPTOR
              and descriptor[2] == _INPUT_TERMINAL
              and int.from_bytes(descriptor[4:6], "little") == _CAMERA_TERMINAL_TYPE):
            found = found or CameraTerminal(interface=interface, terminal=descriptor[3])
        elif (interface is not None and len(descriptor) >= 4 and descriptor[1] == _CLASS_SPECIFIC_DESCRIPTOR
              and descriptor[2] == _PROCESSING_UNIT):
            processing_unit = processing_unit or descriptor[3]
        position += len(descriptor)
    if found is None:
        raise LookupError("the camera has no USB exposure controls")
    return found._replace(processing_unit=processing_unit)


def _read(location: int, terminal: CameraTerminal, request: int, control: int, size: int) -> int:
    return int.from_bytes(_request(location, _CLASS_INTERFACE_IN, request, control << 8,
                                   terminal.terminal << 8 | terminal.interface, size), "little")


def _write(location: int, terminal: CameraTerminal, control: int, size: int, value: int) -> None:
    _request(location, _CLASS_INTERFACE_OUT, _SET_CUR, control << 8,
             terminal.terminal << 8 | terminal.interface, value.to_bytes(size, "little"))


def _request(location: int, request_type: int, request: int, value: int, index: int, data: bytes | int) -> bytes:
    for _ in range(_ATTEMPTS):
        answer = usb_device_request(location, request_type, request, value, index, data)
        if answer is None:
            raise OSError("macOS no longer lists the camera on USB")
        if answer.result == 0:
            return answer.data
    raise OSError(f"the camera refused USB request 0x{request:02x} for 0x{value:04x}: 0x{answer.result:08x}")
