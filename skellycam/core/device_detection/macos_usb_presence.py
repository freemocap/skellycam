"""Ask a USB camera on macOS whether it is still attached.

macOS can keep listing a camera that was unplugged while streaming: the kernel logs failed
transactions but no disconnect, so AVFoundation, ioreg and OpenCV all still report it. The standard
USB GET_STATUS request goes to the device itself, so an unplugged one cannot answer it. The request
is read-only and is sent without opening the device, so it does not disturb a streaming camera.
"""
import ctypes
import ctypes.util
import logging
import re
import sys
from functools import lru_cache
from typing import NamedTuple

logger = logging.getLogger(__name__)

# The AVFoundation unique ID of a USB camera is its 32-bit USB location, vendor ID and product ID,
# printed as one hexadecimal number without leading zeros.
MACOS_USB_UNIQUE_ID = re.compile(r"0x[0-9a-f]{9,16}", re.IGNORECASE)

_IO_RETURN_SUCCESS = 0
_NOT_ATTACHED_ERRORS = {
    0xE00002C0: "no such device",
    0xE00002ED: "device not responding",
}
_REQUEST_TIMEOUT_MS = 500
_ATTEMPTS = 2

_USER_CLIENT_TYPE = bytes.fromhex("9dc7b7809ec011d4a54f000a27052861")
_PLUGIN_INTERFACE = bytes.fromhex("c244e858109c11d491d40050e4c6426f")
_DEVICE_INTERFACE_182 = bytes.fromhex("152fc496489111d59d52000a27801e86")

# Slots in the IOUSBLib.h / IOCFPlugIn.h function tables.
_QUERY_INTERFACE_SLOT = 1
_RELEASE_SLOT = 3
_DEVICE_REQUEST_TO_SLOT = 30

_CF_STRING_UTF8 = 0x08000100
_CF_NUMBER_SINT64 = 4


class _UUIDBytes(ctypes.Structure):
    _fields_ = [("value", ctypes.c_uint8 * 16)]


class _DeviceRequest(ctypes.Structure):
    _fields_ = [
        ("bmRequestType", ctypes.c_uint8),
        ("bRequest", ctypes.c_uint8),
        ("wValue", ctypes.c_uint16),
        ("wIndex", ctypes.c_uint16),
        ("wLength", ctypes.c_uint16),
        ("pData", ctypes.c_void_p),
        ("wLenDone", ctypes.c_uint32),
        ("noDataTimeout", ctypes.c_uint32),
        ("completionTimeout", ctypes.c_uint32),
    ]


class UsbAnswer(NamedTuple):
    result: int
    data: bytes


def usb_location(device_path: str | None) -> int | None:
    """The USB location in an AVFoundation unique ID, or None for a camera that is not on USB."""
    if not device_path or not MACOS_USB_UNIQUE_ID.fullmatch(device_path):
        return None
    return int(device_path, 16) >> 32


def usb_camera_is_attached(device_path: str | None) -> bool | None:
    """Whether the camera answers on USB. None when that cannot be determined."""
    if sys.platform != "darwin":
        return None
    location = usb_location(device_path)
    if location is None:
        return None
    try:
        for attempt in range(_ATTEMPTS):
            result = _get_status(location)
            if result is None:
                return None
            if result == _IO_RETURN_SUCCESS:
                return True
            if result not in _NOT_ATTACHED_ERRORS:
                logger.debug(f"USB status of camera {device_path} is inconclusive: 0x{result:08x}")
                return None
        logger.info(f"Camera {device_path} is listed by macOS but unplugged: {_NOT_ATTACHED_ERRORS[result]}")
        return False
    except Exception as error:  # a missing fact must not break camera detection
        logger.debug(f"USB status of camera {device_path} unknown: {type(error).__name__} - {error}")
        return None


@lru_cache(maxsize=1)
def _libraries() -> tuple[ctypes.CDLL, ctypes.CDLL]:
    iokit = ctypes.CDLL(ctypes.util.find_library("IOKit"))
    cf = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))
    pointer, u32 = ctypes.c_void_p, ctypes.c_uint32
    iokit.IOServiceMatching.argtypes, iokit.IOServiceMatching.restype = [ctypes.c_char_p], pointer
    iokit.IOServiceGetMatchingServices.argtypes = [u32, pointer, ctypes.POINTER(u32)]
    iokit.IOIteratorNext.argtypes, iokit.IOIteratorNext.restype = [u32], u32
    iokit.IOObjectRelease.argtypes = [u32]
    iokit.IORegistryEntryCreateCFProperty.argtypes = [u32, pointer, pointer, u32]
    iokit.IORegistryEntryCreateCFProperty.restype = pointer
    iokit.IOCreatePlugInInterfaceForService.argtypes = [
        u32, pointer, pointer, ctypes.POINTER(pointer), ctypes.POINTER(ctypes.c_int32)]
    cf.CFStringCreateWithCString.argtypes = [pointer, ctypes.c_char_p, u32]
    cf.CFStringCreateWithCString.restype = pointer
    cf.CFNumberGetValue.argtypes = [pointer, ctypes.c_long, pointer]
    cf.CFNumberGetValue.restype = ctypes.c_bool
    cf.CFUUIDCreateFromUUIDBytes.argtypes, cf.CFUUIDCreateFromUUIDBytes.restype = [pointer, _UUIDBytes], pointer
    cf.CFRelease.argtypes = [pointer]
    return iokit, cf


def _get_status(location: int) -> int | None:
    """The IOReturn of GET_STATUS for the USB device at `location`; None if macOS lists no device there."""
    answer = usb_device_request(location, request_type=0x80, request=0, value=0, index=0, data=2)
    return None if answer is None else answer.result


def usb_device_request(location: int, request_type: int, request: int, value: int, index: int,
                       data: bytes | int) -> UsbAnswer | None:
    """Send one control request to the USB device at `location`; None if macOS lists no device there.

    `data` is the bytes to send, or the number of bytes to receive.
    """
    service = _usb_service(location)
    if service is None:
        return None
    iokit, cf = _libraries()
    client_type = cf.CFUUIDCreateFromUUIDBytes(None, _uuid(_USER_CLIENT_TYPE))
    plugin_type = cf.CFUUIDCreateFromUUIDBytes(None, _uuid(_PLUGIN_INTERFACE))
    plugin, device = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        score = ctypes.c_int32()
        if iokit.IOCreatePlugInInterfaceForService(
                service, client_type, plugin_type, ctypes.byref(plugin), ctypes.byref(score)) or not plugin:
            return None
        query = _method(plugin, _QUERY_INTERFACE_SLOT, ctypes.c_int32, _UUIDBytes, ctypes.POINTER(ctypes.c_void_p))
        if query(plugin, _uuid(_DEVICE_INTERFACE_182), ctypes.byref(device)) or not device:
            return None
        length = data if isinstance(data, int) else len(data)
        buffer = (ctypes.c_uint8 * length)(*(b"" if isinstance(data, int) else data))
        device_request = _DeviceRequest(
            bmRequestType=request_type, bRequest=request, wValue=value, wIndex=index, wLength=length,
            pData=ctypes.addressof(buffer), noDataTimeout=_REQUEST_TIMEOUT_MS, completionTimeout=_REQUEST_TIMEOUT_MS)
        send = _method(device, _DEVICE_REQUEST_TO_SLOT, ctypes.c_uint32, ctypes.POINTER(_DeviceRequest))
        result = send(device, ctypes.byref(device_request))
        return UsbAnswer(result=result, data=bytes(buffer)[:device_request.wLenDone])
    finally:
        for interface in (device, plugin):
            if interface:
                _method(interface, _RELEASE_SLOT, ctypes.c_uint32)(interface)
        for reference in (client_type, plugin_type):
            cf.CFRelease(reference)
        iokit.IOObjectRelease(service)


def _usb_service(location: int) -> int | None:
    iokit, cf = _libraries()
    iterator = ctypes.c_uint32()
    if iokit.IOServiceGetMatchingServices(0, iokit.IOServiceMatching(b"IOUSBHostDevice"), ctypes.byref(iterator)):
        return None
    key = cf.CFStringCreateWithCString(None, b"locationID", _CF_STRING_UTF8)
    try:
        while service := iokit.IOIteratorNext(iterator):
            if _number_property(service, key) == location:
                return service
            iokit.IOObjectRelease(service)
        return None
    finally:
        cf.CFRelease(key)
        iokit.IOObjectRelease(iterator)


def _number_property(service: int, key: int) -> int | None:
    iokit, cf = _libraries()
    reference = iokit.IORegistryEntryCreateCFProperty(service, key, None, 0)
    if not reference:
        return None
    try:
        value = ctypes.c_int64()
        return value.value if cf.CFNumberGetValue(reference, _CF_NUMBER_SINT64, ctypes.byref(value)) else None
    finally:
        cf.CFRelease(reference)


def _uuid(value: bytes) -> _UUIDBytes:
    return _UUIDBytes((ctypes.c_uint8 * 16).from_buffer_copy(value))


def _method(interface: ctypes.c_void_p, slot: int, result_type, *argument_types):
    table = ctypes.cast(interface, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.CFUNCTYPE(result_type, ctypes.c_void_p, *argument_types)(table[slot])
