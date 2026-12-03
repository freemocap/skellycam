"""Device notifications of Windows: a rescan when a camera is plugged in or out (specs/windows-capture.md 7.6).

`DeviceNotifier` registers with `CM_Register_Notification` of `cfgmgr32.dll` for the interface class
`KSCATEGORY_VIDEO_CAMERA` (Q1064 of ADR-H6MG: no poll). The callback only schedules a call on the event loop; after a
quiet time of `DEBOUNCE_S`, `on_change(removed)` runs once on the loop, with the links of the removals of the burst
(7.6 items 3, 4 and 18). On Linux and macOS nothing registers. The two
`cfgmgr32` functions come in `api`, so the tests run with a fake on each OS (choices of ADR-13D4).
"""

import asyncio
import ctypes
import logging
import platform
import uuid

logger = logging.getLogger(__name__)

DEBOUNCE_S = 1.0  # one rescan for a burst of notifications [ADR-13D4 item 4]
KSCATEGORY_VIDEO_CAMERA = "{E5323777-F976-4F5B-9B55-B94699C46E44}"  # the class of each Media Foundation link (7.6)
CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE = 0
CM_NOTIFY_ACTION_DEVICEINTERFACEREMOVAL = 1
LINK_OFFSET = 24  # CM_NOTIFY_EVENT_DATA: FilterType, Reserved, then u.DeviceInterface: ClassGuid (16), SymbolicLink
CR_SUCCESS = 0
CM_GET_DEVICE_INTERFACE_LIST_PRESENT = 0
ERROR_SUCCESS = 0
MAX_DEVICE_ID_LEN = 200


class GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16), ("Data3", ctypes.c_uint16),
                ("Data4", ctypes.c_ubyte * 8)]


class _FilterUnion(ctypes.Union):
    _fields_ = [("ClassGuid", GUID), ("hTarget", ctypes.c_void_p), ("InstanceId", ctypes.c_uint16 * MAX_DEVICE_ID_LEN)]


class CM_NOTIFY_FILTER(ctypes.Structure):  # noqa: N801 (the Windows name)
    _fields_ = [("cbSize", ctypes.c_uint32), ("Flags", ctypes.c_uint32), ("FilterType", ctypes.c_int),
                ("Reserved", ctypes.c_uint32), ("u", _FilterUnion)]


# DWORD CALLBACK (HCMNOTIFICATION, PVOID, CM_NOTIFY_ACTION, PCM_NOTIFY_EVENT_DATA, DWORD); one convention on x64
CALLBACK = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(
    ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)


def load_cfgmgr32():
    """The two functions of the system `cfgmgr32.dll`, with their argument types."""
    dll = ctypes.WinDLL("cfgmgr32")
    dll.CM_Register_Notification.argtypes = [ctypes.c_void_p, ctypes.c_void_p, CALLBACK, ctypes.c_void_p]
    dll.CM_Register_Notification.restype = ctypes.c_uint32
    dll.CM_Unregister_Notification.argtypes = [ctypes.c_void_p]
    dll.CM_Unregister_Notification.restype = ctypes.c_uint32
    dll.CM_Get_Device_Interface_List_SizeW.argtypes = [ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(GUID),
                                                        ctypes.c_wchar_p, ctypes.c_ulong]
    dll.CM_Get_Device_Interface_List_SizeW.restype = ctypes.c_uint32
    dll.CM_Get_Device_Interface_ListW.argtypes = [ctypes.POINTER(GUID), ctypes.c_wchar_p, ctypes.c_wchar_p,
                                                  ctypes.c_ulong, ctypes.c_ulong]
    dll.CM_Get_Device_Interface_ListW.restype = ctypes.c_uint32
    return dll


def _video_camera_filter() -> CM_NOTIFY_FILTER:
    g = uuid.UUID(KSCATEGORY_VIDEO_CAMERA)
    f = CM_NOTIFY_FILTER(cbSize=ctypes.sizeof(CM_NOTIFY_FILTER), FilterType=CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE)
    f.u.ClassGuid = GUID(g.fields[0], g.fields[1], g.fields[2], (ctypes.c_ubyte * 8)(*g.bytes[8:]))
    return f


def interface_links(api=None) -> list[str]:
    """The lower-case links of the present interfaces of `KSCATEGORY_VIDEO_CAMERA`, the class of item 2. A list
    query of the configuration manager: it activates no device (certify `system:camera-links`, 7.6 item 18)."""
    api = api if api is not None else load_cfgmgr32()
    guid = _video_camera_filter().u.ClassGuid
    size = ctypes.c_ulong()
    code = api.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), ctypes.byref(guid), None,
                                                  CM_GET_DEVICE_INTERFACE_LIST_PRESENT)
    if code != CR_SUCCESS:
        raise OSError(f"CM_Get_Device_Interface_List_SizeW returned {code}")
    buffer = ctypes.create_unicode_buffer(size.value)
    # shortcut: a device that arrives between the two calls gives CR_BUFFER_SMALL (the check reports crashed); retry
    # if a report shows it
    code = api.CM_Get_Device_Interface_ListW(ctypes.byref(guid), None, buffer, size.value,
                                             CM_GET_DEVICE_INTERFACE_LIST_PRESENT)
    if code != CR_SUCCESS:
        raise OSError(f"CM_Get_Device_Interface_ListW returned {code}")
    return [link.lower() for link in buffer[:size.value].split("\0") if link]


def removal_link(action: int, event_data, event_data_size: int) -> str | None:
    """7.6 item 3: the lower-case link of an interface removal. It reads no byte past `event_data_size`; None for
    each other action, null data, another filter type, a size below 26 or a link with no null inside the size."""
    if action != CM_NOTIFY_ACTION_DEVICEINTERFACEREMOVAL or not event_data or event_data_size < LINK_OFFSET + 2:
        return None
    if ctypes.c_int.from_address(event_data).value != CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE:
        return None
    chars = (event_data_size - LINK_OFFSET) // 2
    link, null, _ = ctypes.string_at(event_data + LINK_OFFSET, 2 * chars).decode("utf-16-le", "replace").partition("\0")
    return link.lower() if null else None


class DeviceNotifier:
    """One registration for the life of the server. `start` and `stop` run on the event loop of the server."""

    def __init__(self, on_change, *, api=None, debounce_s: float = DEBOUNCE_S):
        self._on_change = on_change
        self._api = api
        self._debounce_s = debounce_s
        self._loop = None
        self._timer = None
        self._handle = None
        self._stopping = False
        self._removed = set()  # the removal links of the burst (7.6 item 4)
        self.c_callback = None  # held from the registration until the unregister returns (7.6 item 7)

    def start(self) -> bool:
        """Register; False, with one WARNING line on a failure, when the feature is off (7.6 items 8, 9)."""
        if platform.system() != "Windows":
            return False
        try:
            api = self._api if self._api is not None else load_cfgmgr32()
            self._api = api
            self._loop = asyncio.get_running_loop()
            self.c_callback = CALLBACK(self._notified)
            handle = ctypes.c_void_p()
            code = api.CM_Register_Notification(ctypes.byref(_video_camera_filter()), None, self.c_callback,
                                                ctypes.byref(handle))
            if code != CR_SUCCESS:
                raise OSError(f"CM_Register_Notification returned {code}")
        except Exception as error:
            self.c_callback = None
            logger.warning(f"Device notifications are off ({error}): use Detect to find a camera that is plugged "
                           f"in or out.")
            return False
        self._handle = handle
        logger.info("Device notifications are on: a camera plugged in or out starts a rescan")
        return True

    def stop(self) -> None:
        """Unregister once, on the loop thread, never in the callback (7.6 item 7). A second call finds no handle."""
        self._stopping = True
        if self._timer is not None:
            self._timer.cancel()
        if self._handle is not None:
            self._api.CM_Unregister_Notification(self._handle)  # waits for callbacks that run; they never wait
        self._handle = None
        self.c_callback = None

    def _notified(self, notification, context, action, event_data, event_data_size) -> int:
        """The callback, on a thread of the system: schedule one call on the loop and return (7.6 item 3)."""
        try:
            if not self._stopping:
                self._loop.call_soon_threadsafe(self._restart_quiet_time,
                                                removal_link(action, event_data, event_data_size))
        except Exception:  # a closed loop at the shutdown: nothing to do
            pass
        return ERROR_SUCCESS

    def _restart_quiet_time(self, link: str | None = None) -> None:
        if self._stopping:
            return
        if link:
            self._removed.add(link)
        if self._timer is not None:
            self._timer.cancel()
        self._timer = self._loop.call_later(self._debounce_s, self._quiet_time_ended)

    def _quiet_time_ended(self) -> None:
        self._timer = None
        removed, self._removed = frozenset(self._removed), set()
        if not self._stopping:
            self._on_change(removed)
