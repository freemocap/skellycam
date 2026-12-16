"""The disk checks of certify: `system:disk` and `system:recording-space` (specs/certify.md 3.6.11 and 6.2, U Q612
and Q613). The kind of the disk comes from fake facts for each OS. The write test runs the product recorder for a short
time in the test folder."""

import errno
import os
import time
from pathlib import Path

import pytest

from skellycam.core.certify import disk
from skellycam.core.take_recorder import CameraTakeWriter, RecorderStalled, RecorderWriteError, parse_sof

LOAD = (640, 480, 30, 40_000)  # one camera: 640x480 at 30 fps, JPEG frames of 40 kB
SHORT = (0.6, 0.3)
PRIVATE = "planted error text: share vault-7, label TAKES"  # an error text that must not go into a row
NUMBERS = {"file_system", "cameras", "need_mb_per_s", "write_mb_per_s", "fsync_ms_max", "give_waits",
           "give_wait_ms_max", "queue_high_water_s", "cameras_supported"}


# ---------------------------------------------------------------------------
# Fake sysfs trees
# ---------------------------------------------------------------------------

def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="ascii")


def _disk(sys_root: Path, device_path: str, *, rotational="0", removable="0") -> Path:
    """A whole disk at `sys_root/devices/<device_path>`, with its two flags."""
    node = sys_root / "devices" / device_path
    _write(node / "queue" / "rotational", rotational + "\n")
    _write(node / "removable", removable + "\n")
    return node


def _partition(disk_node: Path, name: str) -> Path:
    node = disk_node / name
    _write(node / "partition", "1\n")
    return node


def _link(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(os.path.relpath(target, link.parent))


def _dev_link(sys_root: Path, dev: tuple, node: Path) -> None:
    _link(sys_root / "dev" / "block" / f"{dev[0]}:{dev[1]}", node)


@pytest.fixture
def sys_root(tmp_path):
    if os.name == "nt":
        pytest.skip("the fake sysfs tree needs symbolic links")
    return tmp_path / "sys"


def test_linux_nvme_partition(sys_root):
    nvme = _disk(sys_root, "pci0000:00/0000:00:1d.0/0000:3d:00.0/nvme/nvme0/nvme0n1")
    _dev_link(sys_root, (259, 2), _partition(nvme, "nvme0n1p2"))
    assert disk.linux_disk_kind((259, 2), "ext4", sys_root=sys_root) == "nvme"


def test_linux_ssd_and_hdd(sys_root):
    ssd = _disk(sys_root, "pci0000:00/0000:00:17.0/ata1/host0/target0:0:0/0:0:0:0/block/sda", rotational="0")
    hdd = _disk(sys_root, "pci0000:00/0000:00:17.0/ata2/host1/target1:0:0/1:0:0:0/block/sdb", rotational="1")
    _dev_link(sys_root, (8, 1), _partition(ssd, "sda1"))
    _dev_link(sys_root, (8, 17), _partition(hdd, "sdb1"))
    assert disk.linux_disk_kind((8, 1), "ext4", sys_root=sys_root) == "ssd"
    assert disk.linux_disk_kind((8, 17), "xfs", sys_root=sys_root) == "hdd"


def test_linux_usb_by_bus_and_by_removable(sys_root):
    on_usb = _disk(sys_root, "pci0000:00/0000:00:14.0/usb2/2-1/2-1:1.0/host6/target6:0:0/6:0:0:0/block/sdc")
    card = _disk(sys_root, "pci0000:00/0000:00:17.0/ata3/host2/target2:0:0/2:0:0:0/block/sdd", removable="1")
    _dev_link(sys_root, (8, 33), _partition(on_usb, "sdc1"))
    _dev_link(sys_root, (8, 48), card)
    assert disk.linux_disk_kind((8, 33), "exfat", sys_root=sys_root) == "usb"
    assert disk.linux_disk_kind((8, 48), "ext4", sys_root=sys_root) == "usb"


def test_linux_device_mapper_goes_to_its_slave(sys_root):
    """A btrfs file has an anonymous device: the mount source (`dm-0`, an encrypted volume) gives the disk."""
    nvme = _disk(sys_root, "pci0000:00/0000:00:1d.0/0000:3d:00.0/nvme/nvme0/nvme0n1")
    part = _partition(nvme, "nvme0n1p3")
    mapper = sys_root / "devices" / "virtual" / "block" / "dm-0"
    _write(mapper / "queue" / "rotational", "0\n")
    _link(mapper / "slaves" / "nvme0n1p3", part)
    _link(sys_root / "class" / "block" / "dm-0", mapper)
    assert disk.linux_disk_kind((0, 44), "btrfs", mount_dev=(0, 44), source_name="dm-0", sys_root=sys_root) == "nvme"


@pytest.mark.parametrize("fstype", ["nfs4", "cifs", "smb3", "fuse.sshfs", "9p"])
def test_linux_network_file_system(sys_root, fstype):
    assert disk.linux_disk_kind((0, 50), fstype, sys_root=sys_root) == "network"


def test_linux_unknown(sys_root):
    loop = sys_root / "devices" / "virtual" / "block" / "loop3"
    _write(loop / "queue" / "rotational", "0\n")
    _dev_link(sys_root, (7, 3), loop)
    assert disk.linux_disk_kind((7, 3), "squashfs", sys_root=sys_root) == "unknown"
    assert disk.linux_disk_kind((7, 3), "ext4", sys_root=sys_root) == "unknown"  # a loop device has no disk
    assert disk.linux_disk_kind((8, 99), "ext4", sys_root=sys_root) == "unknown"  # no such device
    assert disk.linux_disk_kind(None, "tmpfs", sys_root=sys_root) == "unknown"


def test_linux_mount_table():
    mountinfo = "\n".join([
        "28 1 254:0 / / rw,relatime - ext4 /dev/vda rw",
        "40 28 0:44 / /media/my\\040disk rw,relatime - btrfs /dev/mapper/vault rw",
        "41 28 0:50 / /mnt/share rw - cifs //server/share rw",
        "bad line",
    ])
    assert disk.linux_mount(Path("/srv/a"), mountinfo) == ("ext4", "/dev/vda", (254, 0))
    assert disk.linux_mount(Path("/media/my disk/takes"), mountinfo) == ("btrfs", "/dev/mapper/vault", (0, 44))
    assert disk.linux_mount(Path("/mnt/share/x"), mountinfo)[0] == "cifs"
    assert disk.linux_mount(Path("/"), "") is None


@pytest.mark.parametrize(("facts", "kind"), [
    ((disk.DRIVE_REMOTE, None, None), "network"),
    ((disk.DRIVE_REMOVABLE, None, None), "usb"),
    ((disk.DRIVE_FIXED, disk.BUS_TYPE_USB, False), "usb"),
    ((disk.DRIVE_FIXED, disk.BUS_TYPE_NVME, False), "nvme"),
    ((disk.DRIVE_FIXED, 11, True), "hdd"),  # BusTypeSata
    ((disk.DRIVE_FIXED, 11, False), "ssd"),
    ((disk.DRIVE_FIXED, 11, None), "unknown"),
    ((disk.DRIVE_FIXED, disk.BUS_TYPE_ISCSI, False), "network"),
    ((5, None, None), "unknown"),  # DRIVE_CDROM
    ((None, None, None), "unknown"),
])
def test_windows_facts(facts, kind):
    assert disk.windows_disk_kind(*facts) == kind


@pytest.mark.parametrize(("fstype", "info", "kind"), [
    ("smbfs", None, "network"),
    ("apfs", {"BusProtocol": "Apple Fabric", "SolidState": True}, "nvme"),
    ("apfs", {"BusProtocol": "PCI-Express", "SolidState": True}, "nvme"),
    ("exfat", {"BusProtocol": "USB", "SolidState": True}, "usb"),
    ("apfs", {"BusProtocol": "Thunderbolt"}, "usb"),
    ("hfs", {"BusProtocol": "SATA", "SolidState": False}, "hdd"),
    ("apfs", {"BusProtocol": "SATA", "SolidState": True}, "ssd"),
    ("apfs", {"BusProtocol": "Disk Image", "SolidState": True}, "unknown"),
    ("apfs", None, "unknown"),
    ("apfs", {}, "unknown"),
])
def test_macos_facts(fstype, info, kind):
    assert disk.macos_disk_kind(fstype, info) == kind


def test_disk_kind_never_raises(monkeypatch, tmp_path):
    def broken(folder):
        raise OSError(errno.EIO, PRIVATE)

    monkeypatch.setattr(disk, "_existing", broken)
    assert disk.disk_kind(tmp_path) == "unknown"


def test_disk_kind_of_the_test_folder(tmp_path):
    assert disk.disk_kind(tmp_path) in disk.DISK_KINDS
    assert disk.disk_kind(tmp_path / "not" / "made") in disk.DISK_KINDS


# ---------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------

def test_recording_space_row(tmp_path):
    row = disk.recording_space_row(tmp_path)
    assert set(row) == {"name", "result", "reason", "numbers"}
    assert (row["name"], row["result"], row["reason"]) == ("system:recording-space", "record-only", None)
    assert set(row["numbers"]) == {"volume_kind"}
    assert row["numbers"]["volume_kind"] in disk.DISK_KINDS
    assert list(tmp_path.iterdir()) == []


def test_synthetic_jpeg_has_the_size_and_the_layout():
    payload = disk.synthetic_jpeg(1920, 1080, 200_000)
    assert abs(len(payload) - 200_000) <= 3
    layout = parse_sof(payload)
    assert (layout.width, layout.height, layout.factors) == (1920, 1080, disk.LAYOUT_FACTORS)
    assert payload.endswith(b"\xff\xd9")
    small = disk.synthetic_jpeg(64, 48, 10)  # smaller than the placeholder: the placeholder alone
    assert parse_sof(small).width == 64


def test_no_camera(tmp_path):
    row, recording_disk = disk.disk_row(tmp_path, [])
    assert row == dict(name="system:disk", result="not-run", reason="no-camera", numbers={})
    assert recording_disk["kind"] in disk.DISK_KINDS and recording_disk["write_mib_s"] is None
    assert list(tmp_path.iterdir()) == []


def test_short_run_passes(tmp_path):
    started = time.monotonic()
    row, recording_disk = disk.disk_row(tmp_path, [LOAD], seconds=SHORT)
    assert time.monotonic() - started < 10
    assert set(row) == {"name", "result", "reason", "numbers"}
    assert (row["name"], row["result"], row["reason"]) == ("system:disk", "pass", None)
    numbers = row["numbers"]
    assert set(numbers) == NUMBERS
    assert numbers["cameras"] == 1 and numbers["cameras_supported"] == 2
    assert numbers["need_mb_per_s"] == 1.2
    assert numbers["write_mb_per_s"] > 0 and numbers["give_wait_ms_max"] < disk.GIVE_WAIT_LIMIT_MS
    assert isinstance(numbers["give_waits"], int) and numbers["queue_high_water_s"] >= 0
    assert numbers["fsync_ms_max"] is not None and numbers["fsync_ms_max"] >= 0  # the end of each take syncs
    assert recording_disk["kind"] in disk.DISK_KINDS
    assert isinstance(recording_disk["write_mib_s"], int) and recording_disk["write_mib_s"] % 10 == 0
    assert list(tmp_path.iterdir()) == []


def test_a_new_work_folder_is_deleted(tmp_path):
    folder = tmp_path / "work" / "certify"
    row, _ = disk.disk_row(folder, [LOAD], seconds=(0.2, 0.1))
    assert row["result"] == "pass"
    assert not folder.exists()


def test_cancel_before_the_start(tmp_path):
    started = time.monotonic()
    row, recording_disk = disk.disk_row(tmp_path, [LOAD], stop=lambda: True)
    assert time.monotonic() - started < 2
    assert (row["result"], row["reason"]) == ("not-run", "cancelled")
    assert recording_disk["write_mib_s"] is None
    assert list(tmp_path.iterdir()) == []


def test_cancel_during_the_run(tmp_path):
    started = time.monotonic()
    row, recording_disk = disk.disk_row(tmp_path, [LOAD], stop=lambda: time.monotonic() - started > 0.3)
    assert time.monotonic() - started < 5
    assert (row["result"], row["reason"]) == ("not-run", "cancelled")
    assert list(tmp_path.iterdir()) == []


def test_fat_disk_fails_before_a_write(monkeypatch, tmp_path):
    monkeypatch.setattr(disk, "file_system", lambda folder: "vfat")
    row, _ = disk.disk_row(tmp_path, [LOAD], seconds=SHORT)
    assert (row["result"], row["reason"]) == ("fail", "fat-disk")
    assert row["numbers"]["file_system"] == "vfat"
    assert list(tmp_path.iterdir()) == []


def test_stall_fails_with_disk_stall(monkeypatch, tmp_path):
    def stalled(self, frame):
        raise RecorderStalled(PRIVATE)

    monkeypatch.setattr(CameraTakeWriter, "give", stalled)
    row, _ = disk.disk_row(tmp_path, [LOAD], seconds=SHORT)
    assert (row["result"], row["reason"]) == ("fail", "disk-stall")
    assert row["numbers"]["cameras_supported"] == 0
    assert PRIVATE not in repr(row)
    assert list(tmp_path.iterdir()) == []


def test_write_error_gives_the_class_name_only(monkeypatch, tmp_path):
    def broken(self, frame):
        raise RecorderWriteError(PRIVATE)

    monkeypatch.setattr(CameraTakeWriter, "give", broken)
    row, _ = disk.disk_row(tmp_path, [LOAD], seconds=SHORT)
    assert (row["result"], row["reason"]) == ("fail", "write-error")
    assert row["facts"] == dict(error="RecorderWriteError", stage="write")
    assert set(row) == {"name", "result", "reason", "numbers", "facts"}
    assert PRIVATE not in repr(row)
    assert list(tmp_path.iterdir()) == []


def test_start_error_gives_its_errno(monkeypatch, tmp_path):
    def full(*args, **kwargs):
        raise OSError(errno.ENOSPC, PRIVATE)

    monkeypatch.setattr(disk, "start_take", full)
    row, recording_disk = disk.disk_row(tmp_path, [LOAD], seconds=SHORT)
    assert (row["result"], row["reason"]) == ("fail", "write-error")
    assert row["facts"] == dict(error="OSError", errno=errno.ENOSPC, stage="start")
    assert PRIVATE not in repr(row)
    assert recording_disk["write_mib_s"] is None
    assert list(tmp_path.iterdir()) == []


def test_slow_give_fails_with_disk_slow(monkeypatch, tmp_path):
    real = CameraTakeWriter.give

    def slow(self, frame):
        if frame.frame_number == 3:
            time.sleep(disk.GIVE_WAIT_LIMIT_MS / 1000 + 0.1)
        real(self, frame)

    monkeypatch.setattr(CameraTakeWriter, "give", slow)
    row, _ = disk.disk_row(tmp_path, [LOAD], seconds=(1.0, 0.5))
    assert (row["result"], row["reason"]) == ("fail", "disk-slow")
    assert row["numbers"]["give_wait_ms_max"] > disk.GIVE_WAIT_LIMIT_MS
    assert list(tmp_path.iterdir()) == []


def test_too_little_free_space(monkeypatch, tmp_path):
    monkeypatch.setattr(disk.shutil, "disk_usage", lambda folder: type("Usage", (), {"free": 1000})())
    row, _ = disk.disk_row(tmp_path, [LOAD], seconds=SHORT)
    assert (row["result"], row["reason"]) == ("not-run", "disk-full")
    assert list(tmp_path.iterdir()) == []
