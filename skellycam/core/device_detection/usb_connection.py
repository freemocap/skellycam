"""The USB link of a camera: "USB 3", "USB 2", "USB 1" or "unknown".

Reported as a fact for the camera list and error messages; it says nothing about which settings
will work. Returns "unknown" whenever the link cannot be determined, so camera detection never
fails because of it.

- Windows: the camera's DirectShow device path leads (Configuration Manager) to the USB device and
  the hub port it is attached to; the hub reports whether that port operates at SuperSpeed
  [@windowsUsbConnectionFlags] [@windowsCfgmgrDeviceAddress].
- Linux: the video4linux device's USB device reports its speed in sysfs [@linuxSysfsUsbSpeed].
- macOS: the AVFoundation unique ID of a USB camera begins with its USB location ID, and the
  IOUSBHostDevice with that location ID reports its connection speed [@macosIOUSBHostSpeed].
  Not yet verified on Mac hardware.

`usb_product_text` gives the product string in the firmware of the USB camera (iProduct), read with no open of
the camera, or None (specs/certify.md 9.4 rule 4): Windows `DEVPKEY_Device_BusReportedDeviceDesc` of the USB
device, Linux the sysfs file `product` of the USB device, macOS `USB Product Name` of the `IOUSBHostDevice`.

`usb_place` gives the place of the USB camera as a `UsbPlace`. It opens no camera, and it never raises.

- `controller` is the ID of the USB host controller of the camera, or None. It is the PCI vendor ID and the PCI
  device ID in lower-case hex, `vvvv:dddd`. A controller in an Apple silicon chip is not on PCI. For this
  controller, the value is the IOKit class name, for example `AppleT8103USBXHCI`. The value is never a bus
  number, a bus address, a location ID or a serial number.
- `hub_depth` is the number of USB hubs between the USB device of the camera and the host controller, or None.
  The value 0 tells that the camera is on a root port.
- Each value can be None alone. A controller value that does not match `PCI_CONTROLLER` or `APPLE_CONTROLLER`
  becomes None.
- Linux: the name of the USB device folder in sysfs, for example `3-1.4`, gives the port path. Each `.` in the
  port path is one hub. The first PCI device above that folder is the controller if its class is `0x0c03`.
- Windows: the walk goes up the Configuration Manager parents of the camera to the first `PCI\\` node. Each
  `USB\\` node between the USB device of the camera and the `USB\\ROOT_HUB` node is one hub. The `PCI\\` node
  above the root hub is the controller. [NV] Not verified on Windows hardware.
- macOS: the location ID in the AVFoundation unique ID gives one nibble for each port. The number of ports less
  one is the hub depth. `ioreg -a -l -t -r -c IOUSBHostDevice -d 1` gives the ancestors of each USB device. The
  first PCI device above the USB device is the controller. If no PCI device is above the Apple xHCI driver, the
  class name of that driver is the controller. [NV] Not verified on Mac hardware.
"""
import logging
import platform
import plistlib
import re
import struct
import subprocess
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

USB_HUB_INTERFACE = "{f18a0e88-c30c-11d0-8815-00a0c906bed8}"  # GUID_DEVINTERFACE_USB_HUB
IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX = 0x220448
IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX_V2 = 0x22045C
CM_DRP_ADDRESS = 0x1D
OPERATING_AT_SUPERSPEED_OR_HIGHER = 0x1
WINDOWS_DEVICE_PATH = re.compile(
    r"^\\\\\?\\(?P<instance>usb#vid_(?P<vid>[0-9a-f]{4})&pid_(?P<pid>[0-9a-f]{4})[^#]*#[^#]+)#\{", re.IGNORECASE)
MACOS_USB_UNIQUE_ID = re.compile(r"0x(?P<location>[0-9a-f]{8})[0-9a-f]{8}", re.IGNORECASE)


def usb_link(device_path: str | None) -> str:
    """The USB link of the camera at the detection `device_path`, or "unknown"."""
    if not device_path:
        return "unknown"
    try:
        system = platform.system()
        if system == "Windows":
            return _windows_usb_link(device_path)
        if system == "Linux":
            return _linux_usb_link(device_path)
        if system == "Darwin":
            return _macos_usb_link(device_path)
    except Exception as error:  # a missing fact must not break camera detection
        logger.debug(f"USB connection of {device_path} unknown: {type(error).__name__} - {error}")
    return "unknown"


def usb_link_from_megabits(megabits_per_second: float | int) -> str:
    """Kernel sysfs speeds: 1.5/12 (USB 1), 480 (USB 2), 5000/10000/20000 (USB 3)."""
    if megabits_per_second >= 5000:
        return "USB 3"
    return "USB 2" if megabits_per_second >= 480 else "USB 1"


def usb_link_from_iokit_speed(speed: int | None) -> str:
    """tIOUSBHostConnectionSpeed: 1 full, 2 low, 3 high, 4 super, 5 super+, 6 super+ x2."""
    if speed is None or speed <= 0:
        return "unknown"
    if speed >= 4:
        return "USB 3"
    return "USB 2" if speed == 3 else "USB 1"


def _linux_usb_link(device_path: str, sys_root: Path = Path("/sys")) -> str:
    # /sys/class/video4linux/videoN/device is the USB interface; the USB device above it has `speed`.
    device = sys_root / "class" / "video4linux" / Path(device_path).name / "device"
    if not device.exists():
        return "unknown"
    resolved = device.resolve()
    for directory in (resolved, *resolved.parents):
        speed = directory / "speed"
        if speed.is_file():
            return usb_link_from_megabits(float(speed.read_text().strip()))
        if directory == sys_root:
            break
    return "unknown"


def _macos_usb_device(device_path: str) -> dict | None:
    """The IOUSBHostDevice of the AVFoundation unique ID, or None."""
    match = MACOS_USB_UNIQUE_ID.fullmatch(device_path)
    if not match:
        return None  # not a USB camera (built-in, Continuity or virtual)
    location = int(match.group("location"), 16)
    listing = subprocess.run(["ioreg", "-a", "-r", "-c", "IOUSBHostDevice", "-d", "1"],
                             capture_output=True, check=True, timeout=5).stdout
    return next((device for device in plistlib.loads(listing) if device.get("locationID") == location), None)


def _macos_usb_link(device_path: str) -> str:
    device = _macos_usb_device(device_path)
    return "unknown" if device is None else usb_link_from_iokit_speed(device.get("USBSpeed"))


def _windows_usb_link(device_path: str) -> str:
    import ctypes
    from ctypes import wintypes

    match = WINDOWS_DEVICE_PATH.match(device_path)
    if not match:
        return "unknown"  # not a USB camera (built-in PCI, network or virtual)
    vendor, product = int(match.group("vid"), 16), int(match.group("pid"), 16)
    cfgmgr = ctypes.WinDLL("cfgmgr32")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                     wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                         ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                                         ctypes.c_void_p]
    invalid_handle = wintypes.HANDLE(-1).value

    def device_id(node: wintypes.DWORD) -> str:
        buffer = ctypes.create_unicode_buffer(512)
        if cfgmgr.CM_Get_Device_IDW(node, buffer, len(buffer), 0) != 0:
            raise OSError("CM_Get_Device_IDW failed")
        return buffer.value

    def ioctl(handle, code: int, payload: bytes, out_size: int) -> bytes:
        buffer = ctypes.create_string_buffer(payload, max(len(payload), out_size))
        returned = wintypes.DWORD()
        if not kernel32.DeviceIoControl(handle, code, buffer, len(payload), buffer, out_size,
                                        ctypes.byref(returned), None):
            raise OSError(ctypes.get_last_error(), f"DeviceIoControl 0x{code:X} failed")
        return buffer.raw[:returned.value]

    node = wintypes.DWORD()
    if cfgmgr.CM_Locate_DevNodeW(ctypes.byref(node), match.group("instance").replace("#", "\\"), 0) != 0:
        return "unknown"
    for _ in range(4):  # video interface -> USB device -> hub (composite devices add one level)
        parent = wintypes.DWORD()
        if cfgmgr.CM_Get_Parent(ctypes.byref(parent), node, 0) != 0:
            return "unknown"
        hub_path = "\\\\?\\" + device_id(parent).replace("\\", "#") + "#" + USB_HUB_INTERFACE
        hub = kernel32.CreateFileW(hub_path, 0x40000000, 0x2, None, 3, 0, None)  # GENERIC_WRITE, FILE_SHARE_WRITE, OPEN_EXISTING
        if hub == invalid_handle:
            node = parent  # not a hub: keep walking up
            continue
        try:
            address, length = wintypes.DWORD(), wintypes.ULONG(4)
            if cfgmgr.CM_Get_DevNode_Registry_PropertyW(node, CM_DRP_ADDRESS, None, ctypes.byref(address),
                                                        ctypes.byref(length), 0) != 0:
                return "unknown"
            port = address.value
            info = ioctl(hub, IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX, struct.pack("<I", port) + b"\0" * 600, 604)
            port_vendor, port_product = struct.unpack_from("<HH", info, 12)
            if (port_vendor, port_product) != (vendor, product):
                return "unknown"  # the address did not identify this camera's port
            flags = struct.unpack_from("<I", ioctl(hub, IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX_V2,
                                                    struct.pack("<IIII", port, 16, 0x7, 0), 16), 12)[0]
            if flags & OPERATING_AT_SUPERSPEED_OR_HIGHER:
                return "USB 3"
            return {0: "USB 1", 1: "USB 1", 2: "USB 2", 3: "USB 3"}.get(info[23], "unknown")
        finally:
            kernel32.CloseHandle(hub)
    return "unknown"


# ----- the product string in the firmware (certify.md 9.4 rule 4) -----

DEVPROP_TYPE_STRING = 0x12
# DEVPKEY_Device_BusReportedDeviceDesc: {540b947e-8b40-45bc-a8a2-6a0b894cbda2}, 4
BUS_REPORTED_DEVICE_DESC = ("{540b947e-8b40-45bc-a8a2-6a0b894cbda2}", 4)


def usb_product_text(device_path: str | None) -> str | None:
    """The product string in the firmware of the USB camera at the detection `device_path`, or None when it cannot
    be read. It opens no camera."""
    if not device_path:
        return None
    try:
        system = platform.system()
        if system == "Windows":
            return _windows_product_text(device_path)
        if system == "Linux":
            return _linux_product_text(device_path)
        if system == "Darwin":
            return _macos_product_text(device_path)
    except Exception as error:  # a missing fact must not break certify
        logger.debug(f"USB product text unknown: {type(error).__name__}")
    return None


def _windows_product_text(device_path: str) -> str | None:
    match = WINDOWS_DEVICE_PATH.match(device_path)
    if not match:
        return None  # not a USB camera
    import ctypes
    import uuid
    from ctypes import wintypes

    class DevPropKey(ctypes.Structure):
        _fields_ = [("fmtid", ctypes.c_byte * 16), ("pid", wintypes.ULONG)]

    cfgmgr = ctypes.WinDLL("cfgmgr32")
    instance = match.group("instance")
    node = wintypes.DWORD()
    if cfgmgr.CM_Locate_DevNodeW(ctypes.byref(node), instance.replace("#", "\\"), 0) != 0:
        return None
    if "&mi_" in instance.lower():  # an interface of a composite device: the iProduct string is on its USB device
        parent = wintypes.DWORD()
        if cfgmgr.CM_Get_Parent(ctypes.byref(parent), node, 0) != 0:
            return None
        node = parent
    fmtid, pid = BUS_REPORTED_DEVICE_DESC
    key = DevPropKey((ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(fmtid).bytes_le), pid)
    kind, buffer = wintypes.ULONG(), ctypes.create_unicode_buffer(512)
    size = wintypes.ULONG(ctypes.sizeof(buffer))
    if cfgmgr.CM_Get_DevNode_PropertyW(node, ctypes.byref(key), ctypes.byref(kind), buffer, ctypes.byref(size),
                                       0) != 0 or kind.value != DEVPROP_TYPE_STRING:
        return None
    return buffer.value or None


def _linux_product_text(device_path: str, sys_root: Path = Path("/sys")) -> str | None:
    # /sys/class/video4linux/videoN/device is the USB interface; the USB device above it has `idProduct` and `product`
    device = sys_root / "class" / "video4linux" / Path(device_path).name / "device"
    if not device.exists():
        return None
    resolved = device.resolve()
    for directory in (resolved, *resolved.parents):
        if (directory / "idProduct").is_file():
            product = directory / "product"
            return (product.read_text(encoding="utf-8", errors="replace").strip() or None) if product.is_file() else None
        if directory == sys_root:
            break
    return None


def _macos_product_text(device_path: str) -> str | None:
    device = _macos_usb_device(device_path)
    return None if device is None else device.get("USB Product Name") or None


# ----- the place of the camera: its host controller and its hub depth -----

PCI_CONTROLLER = re.compile(r"^[0-9a-f]{4}:[0-9a-f]{4}$")
APPLE_CONTROLLER = re.compile(r"^Apple[A-Za-z0-9]{1,40}$")
APPLE_XHCI_CLASS = re.compile(r"^Apple[A-Za-z0-9]*USBXHCI$")  # the xHCI driver class, for example AppleT8103USBXHCI
USB_CONTROLLER_CLASS = 0x0C03  # PCI base class 0x0c (serial bus), subclass 0x03 (USB)
LINUX_USB_DEVICE_NAME = re.compile(r"^\d+-(?P<ports>\d+(?:\.\d+)*)$")  # for example 3-1.4: bus 3, ports 1.4
WINDOWS_USB_DEVICE_ID = re.compile(r"^USB\\VID_(?P<vid>[0-9A-F]{4})&PID_(?P<pid>[0-9A-F]{4})(?P<rest>[^\\]*)\\",
                                   re.IGNORECASE)
WINDOWS_PCI_ID = re.compile(r"^PCI\\VEN_(?P<vendor>[0-9A-F]{4})&DEV_(?P<device>[0-9A-F]{4})", re.IGNORECASE)
WINDOWS_WALK_LIMIT = 16
REGISTRY_CHILDREN = "IORegistryEntryChildren"


@dataclass(frozen=True)
class UsbPlace:
    """The place of a USB camera. Each value is None when it is not known."""
    controller: str | None = None
    hub_depth: int | None = None


def usb_place(device_path: str | None) -> UsbPlace:
    """The host controller and the hub depth of the USB camera at the detection `device_path`.
    It opens no camera. It never raises: an error gives `UsbPlace(None, None)`."""
    if not device_path:
        return UsbPlace()
    try:
        system = platform.system()
        if system == "Windows":
            return _windows_usb_place(device_path)
        if system == "Linux":
            return _linux_usb_place(device_path)
        if system == "Darwin":
            return _macos_usb_place(device_path)
    except Exception as error:  # a missing fact must not break detection or certify
        logger.debug(f"USB place unknown: {type(error).__name__}")
    return UsbPlace()


def checked_controller(value: str | None) -> str | None:
    """The controller ID when it matches `PCI_CONTROLLER` or `APPLE_CONTROLLER`, else None."""
    if not isinstance(value, str):
        return None
    return value if PCI_CONTROLLER.fullmatch(value) or APPLE_CONTROLLER.fullmatch(value) else None


def _linux_usb_place(device_path: str, sys_root: Path = Path("/sys")) -> UsbPlace:
    # /sys/class/video4linux/videoN/device is the USB interface, for example .../0000:00:14.0/usb3/3-1/3-1.4/3-1.4:1.0
    device = sys_root / "class" / "video4linux" / Path(device_path).name / "device"
    if not device.exists():
        return UsbPlace()
    stops = {sys_root, sys_root.resolve()}
    resolved = device.resolve()
    controller, hub_depth = None, None
    for directory in (resolved, *resolved.parents):
        if directory in stops:
            break
        name = LINUX_USB_DEVICE_NAME.fullmatch(directory.name)
        if hub_depth is None and name:
            hub_depth = name.group("ports").count(".")  # the first such folder is the USB device of the camera
        if (directory / "vendor").is_file() and (directory / "device").is_file():  # the first PCI device above
            class_file = directory / "class"
            if class_file.is_file() and int(class_file.read_text().strip(), 16) >> 8 == USB_CONTROLLER_CLASS:
                vendor = (directory / "vendor").read_text().strip().lower().removeprefix("0x")
                product = (directory / "device").read_text().strip().lower().removeprefix("0x")
                controller = checked_controller(f"{vendor}:{product}")
            break
    return UsbPlace(controller, hub_depth)


def windows_place_from_ids(ids: list[str], vendor: int, product: int) -> UsbPlace:
    """The place from the device instance IDs of the camera and its ancestors, from the camera up.

    The USB device of the camera is the node `USB\\VID_vvvv&PID_pppp\\...` with no `&MI_`. Each `USB\\` node between
    it and the `USB\\ROOT_HUB` node is a hub. The `PCI\\VEN_xxxx&DEV_yyyy` node above the root hub is the controller.
    """
    upper = [str(instance).upper() for instance in ids]

    def is_camera_device(instance: str) -> bool:
        match = WINDOWS_USB_DEVICE_ID.match(instance)
        return bool(match) and "&MI_" not in match.group("rest") and (
            int(match.group("vid"), 16), int(match.group("pid"), 16)) == (vendor, product)

    device = next((index for index, instance in enumerate(upper) if is_camera_device(instance)), None)
    root = next((index for index, instance in enumerate(upper)
                 if index > (device if device is not None else -1) and instance.startswith("USB\\ROOT_HUB")), None)
    hub_depth = None
    if device is not None and root is not None:
        hub_depth = sum(1 for instance in upper[device + 1:root] if instance.startswith("USB\\"))
    controller = None
    if root is not None and root + 1 < len(upper):
        match = WINDOWS_PCI_ID.match(upper[root + 1])
        if match:
            controller = checked_controller(f"{match.group('vendor')}:{match.group('device')}".lower())
    return UsbPlace(controller, hub_depth)


def _windows_usb_place(device_path: str) -> UsbPlace:
    match = WINDOWS_DEVICE_PATH.match(device_path)
    if not match:
        return UsbPlace()  # not a USB camera (built-in PCI, network or virtual)
    import ctypes
    from ctypes import wintypes

    cfgmgr = ctypes.WinDLL("cfgmgr32")
    node = wintypes.DWORD()
    if cfgmgr.CM_Locate_DevNodeW(ctypes.byref(node), match.group("instance").replace("#", "\\"), 0) != 0:
        return UsbPlace()
    ids: list[str] = []
    for _ in range(WINDOWS_WALK_LIMIT):
        buffer = ctypes.create_unicode_buffer(512)
        if cfgmgr.CM_Get_Device_IDW(node, buffer, len(buffer), 0) != 0:
            break
        ids.append(buffer.value)
        if buffer.value.upper().startswith("PCI\\"):
            break
        parent = wintypes.DWORD()
        if cfgmgr.CM_Get_Parent(ctypes.byref(parent), node, 0) != 0:
            break
        node = parent
    return windows_place_from_ids(ids, int(match.group("vid"), 16), int(match.group("pid"), 16))


def macos_hub_depth(location: int) -> int | None:
    """The hub depth from a 32-bit USB location ID: the top byte is the bus, then one nibble for each port, high to
    low. A zero nibble ends the port path. The depth is the number of ports less one."""
    ports = 0
    for shift in range(20, -1, -4):
        if (location >> shift) & 0xF == 0:
            break
        ports += 1
    return ports - 1 if ports else None


def _iokit_number(value) -> int | None:
    # ioreg -a gives a data property, for example vendor-id, as little-endian bytes
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, (bytes, bytearray)) and 1 <= len(value) <= 8:
        return int.from_bytes(value[:4], "little")
    return None


def _is_pci_device(node: dict) -> bool:
    return node.get("IOObjectClass") == "IOPCIDevice" or (
        isinstance(node.get("vendor-id"), (bytes, bytearray)) and isinstance(node.get("device-id"), (bytes, bytearray)))


def _macos_pci_id(node: dict) -> str | None:
    vendor, device = _iokit_number(node.get("vendor-id")), _iokit_number(node.get("device-id"))
    if vendor is None or device is None or vendor > 0xFFFF or device > 0xFFFF:
        return None
    class_code = _iokit_number(node.get("class-code"))
    if class_code is not None and class_code >> 8 != USB_CONTROLLER_CLASS:
        return None  # the nearest PCI device is not a USB controller
    return checked_controller(f"{vendor:04x}:{device:04x}")


def _registry_chain(registry, location: int) -> list[dict] | None:
    """The nodes from the top of the parsed ioreg plist down to the USB device with `location`, or None."""
    stack = [(node, []) for node in (registry if isinstance(registry, list) else [registry])]
    while stack:
        node, above = stack.pop()
        if not isinstance(node, dict):
            continue
        chain = [*above, node]
        if node.get("locationID") == location and (
                "idVendor" in node or node.get("IOObjectClass") == "IOUSBHostDevice"):
            return chain
        children = node.get(REGISTRY_CHILDREN)
        if isinstance(children, list):
            stack.extend((child, chain) for child in reversed(children))
    return None


def macos_controller_from_registry(registry, location: int) -> str | None:
    """The controller of the USB device with `location` in a parsed `ioreg -a -t` plist (IOService plane), or None.

    The walk goes up from the USB device. The first PCI device is the controller. When the walk finds an Apple xHCI
    driver class first, the provider of the driver is the controller if it is a PCI device. Else the class name of
    the driver is the controller (Apple silicon).
    """
    chain = _registry_chain(registry, location)
    if chain is None:
        return None
    ancestors = chain[-2::-1]  # nearest first, the USB device of the camera not included
    for index, node in enumerate(ancestors):
        if _is_pci_device(node):
            return _macos_pci_id(node)
        object_class = node.get("IOObjectClass")
        if isinstance(object_class, str) and APPLE_XHCI_CLASS.fullmatch(object_class):
            provider = ancestors[index + 1] if index + 1 < len(ancestors) else None
            if provider is not None and _is_pci_device(provider):
                return _macos_pci_id(provider)
            return checked_controller(object_class)
    return None


def _macos_usb_place(device_path: str) -> UsbPlace:
    match = MACOS_USB_UNIQUE_ID.fullmatch(device_path)
    if not match:
        return UsbPlace()  # not a USB camera (built-in, Continuity or virtual)
    location = int(match.group("location"), 16)
    controller = None
    try:
        listing = subprocess.run(["ioreg", "-a", "-l", "-t", "-r", "-c", "IOUSBHostDevice", "-d", "1"],
                                 capture_output=True, check=True, timeout=5).stdout
        controller = macos_controller_from_registry(plistlib.loads(listing), location)
    except Exception as error:  # the hub depth stays known without the IORegistry
        logger.debug(f"USB controller unknown: {type(error).__name__}")
    return UsbPlace(controller, macos_hub_depth(location))
