"""The disk checks of certify (specs/certify.md 3.6.11 and 6.2, U Q612 and Q613).

- `system:recording-space` (quick): the kind of the disk of the recording folder. The row is `record-only`.
  No write test runs.
- `system:disk` (full): the product take recorder writes synthetic JPEG frames in the work folder. There is one
  camera writer for each camera that passed, at the size, the rate and the mean JPEG size of that camera, for 20 s.
  Then a second take has two writers for each camera (twice the load) for 10 s. The check fails when a `give`
  waits longer than `GIVE_WAIT_LIMIT_MS`, when the recorder stalls, or when a write fails. A FAT file system fails
  before the first write.

The kind of a disk is one of `DISK_KINDS`. `disk_kind` never raises. Each operating system has a small pure function
that takes the raw facts, so that a test can give fake facts:

- Linux: the block device of the mount, from `st_dev` or from the mount table, in sysfs. A partition goes up to its
  whole disk. A device mapper or md device goes down to its first slave. An `nvme` name gives `nvme`; a `usbN` bus
  in the sysfs path, or the `removable` flag, gives `usb`; the flag `queue/rotational` gives `hdd` or `ssd`. A
  network file system gives `network`.
- Windows: `GetDriveTypeW` (`DRIVE_REMOTE` gives `network`, `DRIVE_REMOVABLE` gives `usb`), then
  `IOCTL_STORAGE_QUERY_PROPERTY`: the `BusType` of `StorageDeviceProperty` (`BusTypeNvme` gives `nvme`, `BusTypeUsb`
  gives `usb`) and `IncursSeekPenalty` of `StorageDeviceSeekPenaltyProperty` (`hdd`, else `ssd`). [NV] Not run on
  Windows.
- macOS: `diskutil info -plist <mount point>`: `BusProtocol` (`PCI-Express` or `Apple Fabric` gives `nvme`, `USB` or
  `Thunderbolt` gives `usb`), then `SolidState` (`ssd` or `hdd`). A network file system type gives `network`. [NV]
  Not run on macOS.

The report gets the kind and numbers only: never a path, a device name, a volume label or the text of an error.
"""

import contextlib
import logging
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from fractions import Fraction
from pathlib import Path

from skellycam.core.capture_timings import CAPACITY, TimingControl
from skellycam.core.ipc.frame_ring import NO_SAMPLE_NS
from skellycam.core.take_recorder import (
    CameraTakeWriter,
    JpegLayout,
    RecorderFrame,
    RecorderStalled,
    RecorderWriteError,
    TakeCamera,
    build_placeholder,
    start_take,
)
from skellycam.core.take_recorder.folder_files import FAT_NAMES, file_system

logger = logging.getLogger(__name__)

DISK_KINDS = ("nvme", "ssd", "hdd", "usb", "network", "unknown")
GIVE_WAIT_LIMIT_MS = 500  # [A, not calibrated]
DISK_CHECK, SPACE_CHECK = "system:disk", "system:recording-space"
PHASE_SECONDS = (20.0, 10.0)  # the real load, then twice the load [U Q612]
WRITER = "skellycam certify"
LAYOUT_FACTORS = ((2, 1), (1, 1), (1, 1))  # 4:2:2, the layout of the real camera JPEGs (recorder.md 6.4)
FREE_SPACE_FACTOR = 2  # the free space must be at least 2 times the bytes that the check plans to write [A]
POLL_S = 0.05  # the main thread reads `stop` at this interval
MIB = 1 << 20

# File system types of a network share, in lower case: the names of /proc/self/mountinfo and of statfs on macOS.
NETWORK_FILE_SYSTEMS = frozenset({
    "nfs", "nfs4", "cifs", "smb3", "smbfs", "ncpfs", "afs", "9p", "ceph", "glusterfs", "lustre", "davfs", "webdav",
    "afpfs", "sshfs", "fuse.sshfs", "fuse.rclone", "fuse.glusterfs", "fuse.s3fs", "fuse.cephfs",
})
NO_DISK_FILE_SYSTEMS = frozenset({"tmpfs", "ramfs", "overlay", "squashfs", "devtmpfs"})
NO_DISK_NAMES = ("loop", "zram", "ram")  # a block device with no physical disk of its own

# Windows (winioctl.h, fileapi.h)
DRIVE_REMOVABLE, DRIVE_FIXED, DRIVE_REMOTE = 2, 3, 4
BUS_TYPE_ISCSI, BUS_TYPE_USB, BUS_TYPE_NVME = 9, 7, 17
IOCTL_STORAGE_QUERY_PROPERTY = 0x2D1400
STORAGE_DEVICE_PROPERTY, STORAGE_SEEK_PENALTY_PROPERTY = 0, 7

# macOS (`diskutil info -plist`)
MACOS_NVME_BUSES = ("PCI-Express", "PCI", "Apple Fabric", "NVMe")
MACOS_USB_BUSES = ("USB", "Thunderbolt")


# ---------------------------------------------------------------------------
# The kind of the disk
# ---------------------------------------------------------------------------

def disk_kind(folder) -> str:
    """The kind of the disk that holds `folder`. Never raises: 'unknown' on any error."""
    try:
        path = _existing(folder)
        if sys.platform == "win32":
            return windows_disk_kind(*_windows_facts(path))
        if sys.platform == "darwin":
            return macos_disk_kind(file_system(path), _macos_facts(path))
        return _linux_kind_of(path)
    except Exception as error:  # a missing fact must not stop the check
        logger.debug("the disk kind is not known: %s", type(error).__name__)
        return "unknown"


def _existing(folder) -> Path:
    """`folder`, or its nearest parent that exists, as an absolute path."""
    path = Path(folder).absolute()
    while not path.exists() and path.parent != path:
        path = path.parent
    return path


def _known(kind) -> str:
    return kind if kind in DISK_KINDS else "unknown"


# --- Linux ---

def _linux_kind_of(path: Path) -> str:
    path = path.resolve()
    st = os.stat(path)
    with open("/proc/self/mountinfo", encoding="utf-8") as handle:
        mount = linux_mount(path, handle.read())
    if mount is None:
        return "unknown"
    fstype, source, mount_dev = mount
    source_name = None
    if source.startswith("/dev/"):
        with contextlib.suppress(OSError):
            source_name = Path(os.path.realpath(source)).name  # /dev/mapper/<name> is a link to ../dm-N
    return linux_disk_kind((os.major(st.st_dev), os.minor(st.st_dev)), fstype, mount_dev=mount_dev,
                           source_name=source_name)


def linux_mount(path: Path, mountinfo: str):
    """(file system type, mount source, (major, minor)) of the mount point of `path` in the text of
    /proc/self/mountinfo, or None. The last match of the longest mount point wins."""
    best, found = None, None
    for line in mountinfo.splitlines():
        fields, _, rest = line.partition(" - ")
        parts, after = fields.split(" "), rest.split(" ")
        if len(parts) < 5 or len(after) < 2:
            continue
        mount = Path(_unescape(parts[4]))
        if (path == mount or path.is_relative_to(mount)) and (best is None or len(mount.parts) >= len(best.parts)):
            major, _, minor = parts[2].partition(":")
            dev = (int(major), int(minor)) if major.isdigit() and minor.isdigit() else None
            best, found = mount, (after[0], _unescape(after[1]), dev)
    return found


def _unescape(text: str) -> str:
    """The octal escapes (\\040 and the like) of /proc/self/mountinfo."""
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), text)


def linux_disk_kind(dev, fstype, *, mount_dev=None, source_name=None, sys_root=Path("/sys")) -> str:
    """The kind of the disk from the Linux facts. `dev` and `mount_dev` are (major, minor) or None: the device of the
    file and the device of the mount. `source_name` is the name of the block device of the mount source (for
    example `nvme0n1p2` or `dm-0`), or None. The sysfs tree is under `sys_root`."""
    fstype = (fstype or "").lower()
    if fstype in NETWORK_FILE_SYSTEMS or fstype.startswith("nfs") or fstype.startswith("smb"):
        return "network"
    if fstype in NO_DISK_FILE_SYSTEMS:
        return "unknown"
    sys_root = Path(sys_root)
    node = None
    candidates = [sys_root / "dev" / "block" / f"{d[0]}:{d[1]}" for d in (dev, mount_dev) if d is not None]
    if source_name:
        candidates.append(sys_root / "class" / "block" / source_name)
    for candidate in candidates:
        if candidate.exists():
            node = candidate.resolve()
            break
    if node is None:
        return "unknown"
    disk = _linux_whole_disk(node)
    return "unknown" if disk is None else _linux_kind_of_disk(disk, sys_root.resolve())


def _linux_whole_disk(node: Path, depth: int = 0):
    """The whole disk of a block node: up from a partition, down from a device mapper or md device to its first
    slave."""
    if depth > 8:
        return None
    if (node / "partition").exists():
        node = node.parent
    slaves = node / "slaves"
    names = sorted(p.name for p in slaves.iterdir()) if slaves.is_dir() else []
    if names:
        return _linux_whole_disk((slaves / names[0]).resolve(), depth + 1)
    return node


def _linux_kind_of_disk(disk: Path, sys_root: Path) -> str:
    if disk.name.startswith(NO_DISK_NAMES):
        return "unknown"
    try:
        parts = disk.relative_to(sys_root).parts
    except ValueError:
        parts = disk.parts
    if any(part.startswith("usb") and part[3:].isdigit() for part in parts) or _read(disk / "removable") == "1":
        return "usb"
    if disk.name.startswith("nvme") or "nvme" in parts:
        return "nvme"
    rotational = _read(disk / "queue" / "rotational")
    if rotational == "1":
        return "hdd"
    if rotational == "0":
        return "ssd"
    return "unknown"


def _read(path: Path):
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return None


# --- Windows ---

def windows_disk_kind(drive_type, bus_type, seek_penalty) -> str:
    """The kind of the disk from the Windows facts: the `GetDriveTypeW` value, the `STORAGE_BUS_TYPE` of the device
    (or None) and its `IncursSeekPenalty` (True, False or None). [NV] Not run on Windows."""
    if drive_type == DRIVE_REMOTE:
        return "network"
    if drive_type == DRIVE_REMOVABLE:
        return "usb"
    if drive_type != DRIVE_FIXED:
        return "unknown"
    if bus_type == BUS_TYPE_USB:
        return "usb"
    if bus_type == BUS_TYPE_ISCSI:
        return "network"
    if bus_type == BUS_TYPE_NVME:
        return "nvme"
    if seek_penalty is True:
        return "hdd"
    if seek_penalty is False:
        return "ssd"
    return "unknown"


def _windows_facts(path: Path):
    """(drive type, bus type or None, seek penalty or None) of the volume of `path`. [NV] Not run on Windows."""
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    root = ctypes.create_unicode_buffer(261)
    if not kernel32.GetVolumePathNameW(str(path), root, 261):
        return None, None, None
    drive_type = kernel32.GetDriveTypeW(root.value)
    if drive_type != DRIVE_FIXED:
        return drive_type, None, None
    volume = ctypes.create_unicode_buffer(261)
    if not kernel32.GetVolumeNameForVolumeMountPointW(root.value, volume, 261):
        return drive_type, None, None
    create = kernel32.CreateFileW
    create.restype = wintypes.HANDLE
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                       wintypes.DWORD, wintypes.HANDLE]
    control = kernel32.DeviceIoControl
    control.restype = wintypes.BOOL
    control.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.LPVOID,
                        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    # No access right is needed for IOCTL_STORAGE_QUERY_PROPERTY; FILE_SHARE_READ | FILE_SHARE_WRITE; OPEN_EXISTING.
    handle = create(volume.value.rstrip("\\"), 0, 3, None, 3, 0, None)
    if handle in (None, ctypes.c_void_p(-1).value):
        return drive_type, None, None

    def query(property_id, size):
        query_in = property_id.to_bytes(4, "little") + bytes(8)  # PropertyId, PropertyStandardQuery, padding
        out = ctypes.create_string_buffer(1024)
        returned = wintypes.DWORD(0)
        if not control(handle, IOCTL_STORAGE_QUERY_PROPERTY, query_in, len(query_in), out, 1024,
                       ctypes.byref(returned), None) or returned.value < size:
            return None
        return out.raw[:returned.value]

    try:
        device = query(STORAGE_DEVICE_PROPERTY, 32)  # STORAGE_DEVICE_DESCRIPTOR: BusType at offset 28
        bus_type = None if device is None else int.from_bytes(device[28:32], "little")
        penalty = query(STORAGE_SEEK_PENALTY_PROPERTY, 9)  # DEVICE_SEEK_PENALTY_DESCRIPTOR: the flag at offset 8
        seek_penalty = None if penalty is None else bool(penalty[8])
    finally:
        kernel32.CloseHandle(handle)
    return drive_type, bus_type, seek_penalty


# --- macOS ---

def macos_disk_kind(fstype, info) -> str:
    """The kind of the disk from the macOS facts: the statfs type name and the dictionary of
    `diskutil info -plist` (or None). [NV] Not run on macOS."""
    if (fstype or "").lower() in NETWORK_FILE_SYSTEMS:
        return "network"
    if not isinstance(info, dict):
        return "unknown"
    bus = info.get("BusProtocol") or info.get("Protocol")
    if bus in MACOS_USB_BUSES:
        return "usb"
    if bus in MACOS_NVME_BUSES:
        return "nvme"
    if bus == "Disk Image":
        return "unknown"
    solid = info.get("SolidState")
    if solid is True:
        return "ssd"
    if solid is False:
        return "hdd"
    return "unknown"


def _macos_facts(path: Path):
    """The dictionary of `diskutil info -plist` of the mount point of `path`, or None. [NV] Not run on macOS."""
    mount = path.resolve()
    while not os.path.ismount(mount) and mount.parent != mount:
        mount = mount.parent
    done = subprocess.run(["diskutil", "info", "-plist", str(mount)], capture_output=True, timeout=10, check=False)
    if done.returncode != 0:
        return None
    return plistlib.loads(done.stdout)


# ---------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------

def recording_space_row(folder) -> dict:
    """The row of `system:recording-space` in quick: the kind of the disk only."""
    return dict(name=SPACE_CHECK, result="record-only", reason=None, numbers=dict(volume_kind=disk_kind(folder)))


def _row(result, reason=None, numbers=None, facts=None) -> dict:
    out = dict(name=DISK_CHECK, result=result, reason=reason, numbers=dict(numbers or {}))
    if facts:
        out["facts"] = facts
    return out


def _error_facts(error: BaseException, stage: str) -> dict:
    """The failure facts of an error: its class name, its errno when it has one, and the stage. Never its text."""
    facts = dict(error=type(error).__name__)
    if isinstance(getattr(error, "errno", None), int):
        facts["errno"] = error.errno
    facts["stage"] = stage
    return facts


def synthetic_jpeg(width: int, height: int, size: int) -> bytes:
    """A JPEG of `width` x `height` (4:2:2) of about `size` bytes: the black placeholder of the recorder with COM
    segments of random bytes after the SOI. Random bytes do not compress, also on a disk that compresses. The
    recorder does not decode a frame, so the image content has no effect."""
    base = build_placeholder(JpegLayout(width, height, LAYOUT_FACTORS))
    fill = max(0, int(size) - len(base))
    segments = []
    while fill >= 4:
        body = min(fill - 4, 65533)
        segments.append(b"\xff\xfe" + (body + 2).to_bytes(2, "big") + os.urandom(body))
        fill -= body + 4
    return base[:2] + b"".join(segments) + base[2:]


def _rate(rate) -> tuple:
    value = Fraction(rate).limit_denominator(1001)
    return value.numerator, value.denominator


class _Phase:
    """One take: a writer and a feed thread for each camera. Each feed thread gives frames at the rate of its camera
    and times each `give`."""

    def __init__(self, folder: Path, loads, seconds: float, clock):
        self.folder, self.loads, self.seconds, self.clock = folder, loads, seconds, clock
        self.halt = threading.Event()
        self.writers, self.threads, self.results = [], [], []
        self.given = [0] * len(loads)
        self.give_max_s = [0.0] * len(loads)
        self.errors = [None] * len(loads)  # (error, stage)
        self.timing = TimingControl(time.perf_counter_ns)
        self.timing.on = True  # the writers sample `fsync` (capture-timings.md 5.1)
        self.started = self.ended = None

    def cameras(self):
        out = []
        for i, (width, height, rate, payload) in enumerate(self.loads):
            out.append(TakeCamera(
                camera_id=f"{0xd000 + i:04x}", nominal_rate=_rate(rate), width=width, height=height,
                rotation_cw_deg=0, capture_format="MJPG", layout=JpegLayout(width, height, LAYOUT_FACTORS),
                os_name=None, vendor_id=None, product_id=None, backend="synthetic", os_index=None,
                requested=dict(width=width, height=height, framerate=float(rate), capture_format="MJPG",
                               exposure_mode="manual"),
                controls={}))
        return out

    def start(self) -> None:
        cameras = self.cameras()
        take = start_take(self.folder, "disk", cameras, writer=WRITER)
        for camera in cameras:
            self.writers.append(CameraTakeWriter.start(take.camera_spec(camera.camera_id), timing=self.timing))

    def feed(self, i: int) -> None:
        width, height, rate, payload = self.loads[i]
        num, den = _rate(rate)
        period = den / num
        writer, clock = self.writers[i], self.clock
        slot = k = 0
        try:
            while not self.halt.is_set():
                due = self.started + slot * period
                if due >= self.started + self.seconds:
                    break
                wait = due - clock()
                if wait > 0 and self.halt.wait(wait):
                    break
                frame = RecorderFrame(payload=payload, frame_number=k, arrival_ns=time.perf_counter_ns(),
                                      sample_ns=NO_SAMPLE_NS, source_frame_number=slot, flags=0,
                                      delivered_len=len(payload), rotation_cw_deg=0)
                before = clock()
                writer.give(frame)
                after = clock()
                self.give_max_s[i] = max(self.give_max_s[i], after - before)
                k += 1
                slot += 1
                late = int((after - self.started) / period)
                if late >= slot:  # a slow `give` loses the slots that passed, as a camera loses those frames
                    slot = late + 1
        except Exception as error:  # the main thread reads it
            self.errors[i] = (error, "write")
            self.halt.set()
        finally:
            self.given[i] = k

    def run(self, stop) -> bool:
        """Feed for `seconds`, then end each writer. Return True when `stop` asked to cancel."""
        self.started = self.clock()
        for i in range(len(self.loads)):
            thread = threading.Thread(target=self.feed, args=(i,), name=f"certify-disk-feed-{i}", daemon=True)
            self.threads.append(thread)
            thread.start()
        cancelled = False
        end = self.started + self.seconds
        while any(t.is_alive() for t in self.threads):
            if stop is not None and stop():
                cancelled = True
                self.halt.set()
            if self.clock() >= end:
                self.halt.set()
            if self.halt.is_set():
                time.sleep(POLL_S / 5)  # the feed threads see `halt` and end
            else:
                self.halt.wait(POLL_S)
        for thread in self.threads:
            thread.join()
        self.end_writers()
        return cancelled

    def end_writers(self) -> None:
        for i, writer in enumerate(self.writers):
            if len(self.results) > i:
                continue
            try:
                self.results.append(writer.end(self.given[i]))
            except Exception as error:
                self.results.append(None)
                if self.errors[i] is None:
                    self.errors[i] = (error, "end")
        self.ended = self.clock()

    def mkv_bytes(self) -> int:
        media = self.folder / "synchronized_videos"
        return sum(p.stat().st_size for p in media.glob("*.mkv")) if media.is_dir() else 0

    def fsync_ms_max(self):
        values = []
        for writer in self.writers:
            samples = writer.timing_set.samples.get("fsync")
            if samples is not None and samples.total:
                values.extend(samples.values[i % CAPACITY] for i in range(max(0, samples.total - CAPACITY),
                                                                         samples.total))
        return max(values) / 1e6 if values else None

    def stalled(self) -> bool:
        return any(e is not None and isinstance(e[0], RecorderStalled) for e in self.errors) or any(
            r is not None and r.error == "disk stall" for r in self.results)

    def write_error(self):
        """(error, stage) of the first write error, or None. A writer that stopped on a write error keeps only the
        text of the error, so its class is `RecorderWriteError`."""
        for entry in self.errors:
            if entry is not None and not isinstance(entry[0], RecorderStalled):
                return entry
        for result in self.results:
            if result is not None and result.error is not None and result.error != "disk stall":
                return RecorderWriteError(), "end"
        return None


def disk_row(folder, loads, *, stop=None, seconds=PHASE_SECONDS, clock=time.monotonic) -> tuple[dict, dict]:
    """Run system:disk. `loads` is a list of (width, height, rate, jpeg_bytes) for each passed camera. `stop` is a
    callable that returns True when the run is cancelled; the main thread reads it each `POLL_S`. Returns (row,
    recording_disk). The row has the keys name, result, reason and numbers; a failed row can also have `facts`
    (error class name, errno, stage). The check writes only in a sub-folder that it makes in `folder`, and deletes
    that sub-folder before it returns."""
    folder = Path(folder)
    kind = disk_kind(folder)
    recording_disk = dict(kind=kind, write_mib_s=None)
    loads = [(int(w), int(h), r, int(b)) for w, h, r, b in loads]
    if not loads:
        return _row("not-run", "no-camera"), recording_disk
    if stop is not None and stop():
        return _row("not-run", "cancelled"), recording_disk
    cameras = len(loads)
    need = sum(b * float(r) for _, _, r, b in loads)  # bytes per second at the real load
    name = file_system(folder)
    numbers = dict(file_system=name, cameras=cameras, need_mb_per_s=round(need / 1e6, 1))
    if name is not None and name.lower() in FAT_NAMES:
        return _row("fail", "fat-disk", numbers), recording_disk
    made_folder = not folder.exists()
    work = None
    try:
        folder.mkdir(parents=True, exist_ok=True)
        planned = need * (seconds[0] + 2 * seconds[1])
        if shutil.disk_usage(folder).free < FREE_SPACE_FACTOR * planned:
            return _row("not-run", "disk-full", numbers), recording_disk
        work = Path(tempfile.mkdtemp(prefix="disk-", dir=folder))
        return _measure(work, loads, numbers, recording_disk, stop, seconds, clock)
    except Exception as error:  # a fault outside a take, for example the work folder
        return _row("fail", "write-error", numbers, _error_facts(error, "start")), recording_disk
    finally:
        if work is not None:
            shutil.rmtree(work, ignore_errors=True)
        if made_folder:
            with contextlib.suppress(OSError):
                folder.rmdir()


def _measure(work, loads, numbers, recording_disk, stop, seconds, clock):
    cameras = len(loads)
    payloads = {}
    feeds = []
    for width, height, rate, size in loads:
        key = (width, height, size)
        if key not in payloads:
            payloads[key] = synthetic_jpeg(width, height, size)
        feeds.append((width, height, rate, payloads[key]))
    phases, clean = [], []
    for index, (phase_loads, phase_seconds) in enumerate(((feeds, seconds[0]), (feeds + feeds, seconds[1]))):
        phase = _Phase(work / f"take-{index + 1}", phase_loads, phase_seconds, clock)
        phases.append(phase)
        try:
            phase.start()
        except Exception as error:
            phase.end_writers()
            numbers.update(_phase_numbers(phases, cameras, clean))
            return _row("fail", "write-error", numbers, _error_facts(error, "start")), recording_disk
        if phase.run(stop):
            return _row("not-run", "cancelled"), recording_disk
        fault = _fault(phase)
        clean.append(fault is None)
        if fault is not None:
            numbers.update(_phase_numbers(phases, cameras, clean))
            recording_disk["write_mib_s"] = _mib_s(phases)
            reason, facts = fault
            return _row("fail", reason, numbers, facts), recording_disk
        if stop is not None and stop():
            return _row("not-run", "cancelled"), recording_disk
    numbers.update(_phase_numbers(phases, cameras, clean))
    recording_disk["write_mib_s"] = _mib_s(phases)
    return _row("pass", None, numbers), recording_disk


def _fault(phase: _Phase):
    """(reason, facts) of a phase that did not pass, or None. A write error comes first, then a stall, then a slow
    `give`."""
    error = phase.write_error()
    if error is not None:
        return "write-error", _error_facts(*error)
    if phase.stalled():
        return "disk-stall", None
    if max(phase.give_max_s, default=0.0) * 1000 > GIVE_WAIT_LIMIT_MS:
        return "disk-slow", None
    return None


def _rate_of(phase: _Phase):
    """The bytes per second of the MKV files of a phase: from the first `give` to the return of the last `end`."""
    if phase.started is None or phase.ended is None or phase.ended <= phase.started:
        return None
    return phase.mkv_bytes() / (phase.ended - phase.started)


def _mib_s(phases):
    rates = [r for r in map(_rate_of, phases) if r is not None]
    return int(round(max(rates) / MIB / 10) * 10) if rates else None


def _phase_numbers(phases, cameras, clean) -> dict:
    rates = [r for r in map(_rate_of, phases) if r is not None]
    fsyncs = [v for v in (p.fsync_ms_max() for p in phases) if v is not None]
    results = [r for p in phases for r in p.results if r is not None]
    gives = [g for p in phases for g in p.give_max_s]
    high_water = [r.queue_high_water * den / num
                  for p in phases for r, (_, _, rate, _) in zip(p.results, p.loads) if r is not None
                  for num, den in (_rate(rate),)]
    supported = 0
    if clean and clean[0]:
        supported = cameras * (2 if len(clean) > 1 and clean[1] else 1)
    return dict(
        write_mb_per_s=round(max(rates) / 1e6, 1) if rates else None,
        fsync_ms_max=round(max(fsyncs), 1) if fsyncs else None,
        give_waits=sum(r.give_wait_count for r in results),
        give_wait_ms_max=round(max(gives) * 1000, 1) if gives else None,
        queue_high_water_s=round(max(high_water), 2) if high_water else None,
        cameras_supported=supported,
    )
