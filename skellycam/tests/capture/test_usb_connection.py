"""Each platform's USB link lookup reports 'USB 3', 'USB 2', 'USB 1' or 'unknown', never None or an error."""
import os
import plistlib
from types import SimpleNamespace

import pytest

from skellycam.core.device_detection import usb_connection as connection


@pytest.mark.parametrize(("megabits", "expected"), [(1.5, "USB 1"), (12, "USB 1"), (480, "USB 2"),
                                                    (5000, "USB 3"), (10000, "USB 3"), (20000, "USB 3")])
def test_linux_speeds_map_to_usb_generations(megabits, expected):
    assert connection.usb_link_from_megabits(megabits) == expected


@pytest.mark.parametrize(("speed", "expected"), [(0, "unknown"), (1, "USB 1"), (2, "USB 1"), (3, "USB 2"),
                                                 (4, "USB 3"), (5, "USB 3"), (6, "USB 3"), (None, "unknown")])
def test_iokit_speeds_map_to_usb_generations(speed, expected):
    assert connection.usb_link_from_iokit_speed(speed) == expected


def test_linux_reads_the_speed_of_the_usb_device_above_the_video_interface(tmp_path):
    camera = tmp_path / "class" / "video4linux" / "video2"
    (camera / "device").mkdir(parents=True)
    (camera / "speed").write_text("480\n")
    assert connection._linux_usb_link("/dev/video2", sys_root=tmp_path) == "USB 2"
    assert connection._linux_usb_link("/dev/video9", sys_root=tmp_path) == "unknown"


def test_macos_matches_the_location_id_in_the_avfoundation_unique_id(monkeypatch):
    listing = plistlib.dumps([{"locationID": 0x14100000, "USBSpeed": 4}, {"locationID": 0x14200000, "USBSpeed": 3}])
    monkeypatch.setattr(connection.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout=listing))
    assert connection._macos_usb_link("0x14200000046d0825") == "USB 2"
    assert connection._macos_usb_link("0x14100000046d0825") == "USB 3"
    assert connection._macos_usb_link("FaceTime HD Camera") == "unknown"


def test_windows_device_paths_parse_and_non_usb_paths_are_unknown():
    match = connection.WINDOWS_DEVICE_PATH.match(
        r"\\?\usb#vid_32e4&pid_5234&mi_00#6&fadbf3b&0&0000#{65e8773d-8f56-11d0-a3b9-00a0c9223196}\global")
    assert match.group("instance") == r"usb#vid_32e4&pid_5234&mi_00#6&fadbf3b&0&0000"
    assert (match.group("vid"), match.group("pid")) == ("32e4", "5234")
    assert connection.WINDOWS_DEVICE_PATH.match(r"\\?\root#image#0000#{65e8773d-8f56-11d0-a3b9-00a0c9223196}") is None


def test_lookup_failures_report_unknown_instead_of_raising(monkeypatch):
    monkeypatch.setattr(connection.platform, "system", lambda: "Linux")
    monkeypatch.setattr(connection, "_linux_usb_link", lambda path: (_ for _ in ()).throw(OSError("no sysfs")))
    assert connection.usb_link("/dev/video0") == "unknown"
    assert connection.usb_link(None) == "unknown"


def test_linux_reads_the_product_text_of_the_usb_device_above_the_video_interface(tmp_path):
    """certify.md 9.4 rule 4: the sysfs file `product` of the USB device (the folder with `idProduct`)."""
    camera = tmp_path / "class" / "video4linux" / "video2"
    (camera / "device").mkdir(parents=True)
    (camera / "idProduct").write_text("085c\n")
    (camera / "product").write_text("C922 Pro Stream Webcam\n")
    assert connection._linux_product_text("/dev/video2", sys_root=tmp_path) == "C922 Pro Stream Webcam"
    assert connection._linux_product_text("/dev/video9", sys_root=tmp_path) is None


def test_macos_reads_the_usb_product_name_by_the_location_id(monkeypatch):
    """certify.md 9.4 rule 4: the IORegistry property `USB Product Name` of the `IOUSBHostDevice`."""
    listing = plistlib.dumps([{"locationID": 0x14100000, "USB Product Name": "C922 Pro Stream Webcam"},
                              {"locationID": 0x14200000}])
    monkeypatch.setattr(connection.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout=listing))
    assert connection._macos_product_text("0x14100000046d0825") == "C922 Pro Stream Webcam"
    assert connection._macos_product_text("0x14200000046d0825") is None
    assert connection._macos_product_text("FaceTime HD Camera") is None


def test_the_product_text_is_none_when_it_cannot_be_read(monkeypatch):
    """certify.md 9.4 rule 4: a text that cannot be read is None, never an error."""
    monkeypatch.setattr(connection.platform, "system", lambda: "Linux")
    monkeypatch.setattr(connection, "_linux_product_text", lambda path: (_ for _ in ()).throw(OSError("no sysfs")))
    assert connection.usb_product_text("/dev/video0") is None
    assert connection.usb_product_text(None) is None
    assert connection._windows_product_text(r"\\?\root#image#0000#{65e8773d-8f56-11d0-a3b9-00a0c9223196}") is None


def test_a_media_foundation_link_parses():
    """Detection on Windows gives the Media Foundation link as the path (windows-capture.md 7.2)."""
    match = connection.WINDOWS_DEVICE_PATH.match(
        r"\\?\usb#vid_046d&pid_0825&mi_00#7&1c2a3b4&0&0000#{e5323777-f976-4f5b-9b55-b94699c46e44}\global")
    assert match.group("instance") == r"usb#vid_046d&pid_0825&mi_00#7&1c2a3b4&0&0000"


def test_detection_gives_each_camera_its_usb_link(monkeypatch):
    import cv2
    from cv2_enumerate_cameras.camera_info import CameraInfo

    from skellycam.core.device_detection import detect_cameras_devices as detection

    monkeypatch.setattr(detection.platform, "system", lambda: "Linux")
    monkeypatch.setattr(detection, "enumerate_cameras", lambda apiPreference: [
        CameraInfo(0, "a", "/dev/video0", 0x046D, 0x0825, cv2.CAP_V4L2),
        CameraInfo(2, "b", "/dev/video2", 0x046D, 0x0826, cv2.CAP_V4L2)])
    monkeypatch.setattr(detection, "usb_link", lambda path: {"/dev/video0": "USB 2"}.get(path, "unknown"))
    cameras = detection.detect_available_cameras(backend_id=cv2.CAP_V4L2)
    assert [camera.usb_link for camera in cameras] == ["USB 2", "unknown"]
    assert cameras[0].model_dump()["usb_link"] == "USB 2"  # the /camera/detect response carries it


# ----- usb_place: the host controller and the hub depth -----

def _sysfs_name(name):
    """A sysfs folder name. Windows refuses a colon in a path, so there the fake tree has `_` in its place; the code
    reads no folder name that has a colon."""
    return name.replace(":", "_") if os.name == "nt" else name


def _fake_sysfs_camera(sys_root, usb_device_dirs, controller_files, video="video2"):
    """A fake sysfs: a controller folder, the USB device folders below it, and a video4linux link to the interface."""
    controller = sys_root / "devices" / _sysfs_name("pci0000:00") / _sysfs_name("0000:00:14.0")
    controller.mkdir(parents=True)
    for name, text in controller_files.items():
        (controller / name).write_text(text)
    interface = controller / "usb3"
    for name in usb_device_dirs:
        interface = interface / name
    interface = interface / _sysfs_name(f"{usb_device_dirs[-1]}:1.0")
    interface.mkdir(parents=True)
    camera = sys_root / "class" / "video4linux" / video
    camera.mkdir(parents=True)
    try:
        (camera / "device").symlink_to(interface)
    except OSError:  # Windows without the right to make symbolic links
        pytest.skip("the fake sysfs tree needs symbolic links")
    return controller


USB_CONTROLLER_FILES = {"vendor": "0x8086\n", "device": "0xA36D\n", "class": "0x0c0330\n"}


def test_linux_place_of_a_camera_on_a_root_port(tmp_path):
    _fake_sysfs_camera(tmp_path, ["3-2"], USB_CONTROLLER_FILES)
    assert connection._linux_usb_place("/dev/video2", sys_root=tmp_path) == connection.UsbPlace("8086:a36d", 0)


def test_linux_place_of_a_camera_behind_one_hub(tmp_path):
    _fake_sysfs_camera(tmp_path, ["3-1", "3-1.4"], USB_CONTROLLER_FILES)
    assert connection._linux_usb_place("/dev/video2", sys_root=tmp_path) == connection.UsbPlace("8086:a36d", 1)


def test_linux_place_has_no_controller_when_the_controller_is_not_on_pci(tmp_path):
    """An ARM SoC controller is a platform device: it has no files `vendor` and `device`."""
    _fake_sysfs_camera(tmp_path, ["1-1", "1-1.2", "1-1.2.3"], {})
    assert connection._linux_usb_place("/dev/video2", sys_root=tmp_path) == connection.UsbPlace(None, 2)


def test_linux_place_refuses_a_pci_device_that_is_not_a_usb_controller(tmp_path):
    _fake_sysfs_camera(tmp_path, ["3-2"], {"vendor": "0x8086\n", "device": "0xa36d\n", "class": "0x060400\n"})
    assert connection._linux_usb_place("/dev/video2", sys_root=tmp_path) == connection.UsbPlace(None, 0)


def test_linux_place_of_a_missing_device_is_unknown(tmp_path):
    assert connection._linux_usb_place("/dev/video9", sys_root=tmp_path) == connection.UsbPlace(None, None)


WINDOWS_ROOT_HUB = r"USB\ROOT_HUB30\4&2B5C8A1&0&0"
WINDOWS_CONTROLLER = r"PCI\VEN_8086&DEV_A36D&SUBSYS_00000000&REV_10\3&11583659&0&A0"


@pytest.mark.parametrize(("ids", "expected"), [
    ([r"USB\VID_046D&PID_0825\SERIAL", WINDOWS_ROOT_HUB, WINDOWS_CONTROLLER], ("8086:a36d", 0)),
    ([r"USB\VID_046D&PID_0825\SERIAL", r"USB\VID_05E3&PID_0610\5&1&0&2", WINDOWS_ROOT_HUB, WINDOWS_CONTROLLER],
     ("8086:a36d", 1)),
    ([r"USB\VID_046D&PID_0825\SERIAL", r"USB\VID_05E3&PID_0610\6&2&0&1", r"USB\VID_2109&PID_2817\5&1&0&3",
      WINDOWS_ROOT_HUB, WINDOWS_CONTROLLER], ("8086:a36d", 2)),
    ([r"USB\VID_046D&PID_0825&MI_00\7&1C2A3B4&0&0000", r"USB\VID_046D&PID_0825\SERIAL", WINDOWS_ROOT_HUB,
      WINDOWS_CONTROLLER], ("8086:a36d", 0)),
    ([r"USB\VID_046D&PID_0825\SERIAL", r"USB\VID_05E3&PID_0610\5&1&0&2", WINDOWS_ROOT_HUB,
      r"ACPI\QCOM0597\1"], (None, 1)),
    ([r"USB\VID_046D&PID_0825\SERIAL"], (None, None)),
], ids=["root_port", "one_hub", "two_hubs", "composite_interface", "no_pci_node", "walk_stopped"])
def test_windows_place_from_the_device_instance_ids(ids, expected):
    assert connection.windows_place_from_ids(ids, 0x046D, 0x0825) == connection.UsbPlace(*expected)


@pytest.mark.parametrize(("location", "expected"), [
    (0x14100000, 0), (0x14120000, 1), (0x14123000, 2), (0x00100000, 0), (0x14000000, None)])
def test_macos_hub_depth_comes_from_the_port_nibbles_of_the_location_id(location, expected):
    assert connection.macos_hub_depth(location) == expected


def _registry(*ancestors, camera):
    """A parsed `ioreg -a -t` plist: each node holds the next one in IORegistryEntryChildren."""
    node = camera
    for ancestor in reversed(ancestors):
        node = {**ancestor, "IORegistryEntryChildren": [node]}
    return [node]


MAC_CAMERA = {"IOObjectClass": "IOUSBHostDevice", "locationID": 0x14100000, "idVendor": 0x046D}
MAC_ROOT = {"IOObjectClass": "IORegistryEntry", "IORegistryEntryName": "Root"}


def test_macos_controller_is_the_pci_id_of_the_nearest_pci_ancestor():
    registry = _registry(
        MAC_ROOT, {"IOObjectClass": "IOPCIDevice", "vendor-id": b"\x86\x80\x00\x00", "device-id": b"\x6d\xa3\x00\x00",
                   "class-code": b"\x30\x03\x0c\x00"},
        {"IOObjectClass": "AppleIntelCNLUSBXHCI"}, {"IOObjectClass": "AppleUSBXHCIPort"}, camera=MAC_CAMERA)
    assert connection.macos_controller_from_registry(registry, 0x14100000) == "8086:a36d"
    assert connection.macos_controller_from_registry(registry, 0x14200000) is None


def test_macos_controller_on_apple_silicon_is_the_xhci_class_name():
    registry = _registry(
        MAC_ROOT, {"IOObjectClass": "AppleARMIODevice", "IORegistryEntryName": "usb-drd0"},
        {"IOObjectClass": "AppleT8103USBXHCI"}, {"IOObjectClass": "AppleUSBXHCIPort"}, camera=MAC_CAMERA)
    assert connection.macos_controller_from_registry(registry, 0x14100000) == "AppleT8103USBXHCI"


def test_macos_controller_refuses_a_class_name_that_fails_the_pattern():
    long_name = "Apple" + "X" * 41 + "USBXHCI"
    registry = _registry(MAC_ROOT, {"IOObjectClass": long_name}, camera=MAC_CAMERA)
    assert connection.macos_controller_from_registry(registry, 0x14100000) is None
    registry = _registry(MAC_ROOT, {"IOObjectClass": "IOUSBHostDevice"}, camera=MAC_CAMERA)
    assert connection.macos_controller_from_registry(registry, 0x14100000) is None


def test_macos_place_keeps_the_hub_depth_when_ioreg_fails(monkeypatch):
    def failing_run(*args, **kwargs):
        raise OSError("no ioreg")
    monkeypatch.setattr(connection.subprocess, "run", failing_run)
    assert connection._macos_usb_place("0x14120000046d0825") == connection.UsbPlace(None, 1)
    assert connection._macos_usb_place("FaceTime HD Camera") == connection.UsbPlace(None, None)


def test_macos_place_reads_the_ioreg_tree(monkeypatch):
    registry = _registry(MAC_ROOT, {"IOObjectClass": "AppleT6000USBXHCI"}, camera=MAC_CAMERA)
    listing = plistlib.dumps(registry)
    monkeypatch.setattr(connection.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout=listing))
    assert connection._macos_usb_place("0x14100000046d0825") == connection.UsbPlace("AppleT6000USBXHCI", 0)


def test_the_usb_place_is_unknown_when_it_cannot_be_read(monkeypatch):
    monkeypatch.setattr(connection.platform, "system", lambda: "Linux")
    monkeypatch.setattr(connection, "_linux_usb_place", lambda path: (_ for _ in ()).throw(OSError("no sysfs")))
    assert connection.usb_place("/dev/video0") == connection.UsbPlace(None, None)
    assert connection.usb_place(None) == connection.UsbPlace(None, None)
    assert connection._windows_usb_place(r"\\?\root#image#0000#{65e8773d-8f56-11d0-a3b9-00a0c9223196}") == \
        connection.UsbPlace(None, None)


@pytest.mark.parametrize(("value", "expected"), [
    ("8086:a36d", "8086:a36d"), ("8086:A36D", None), ("3-1.4", None), ("0x14100000", None),
    ("AppleT8103USBXHCI", "AppleT8103USBXHCI"), ("Apple", None), ("Apple T8103", None), (None, None)])
def test_the_controller_value_must_match_one_of_the_two_patterns(value, expected):
    assert connection.checked_controller(value) == expected
