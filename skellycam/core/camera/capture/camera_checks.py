"""The reader of the record of checked models and of the shipped evidence file (specs/unix-capture.md 4.2
item 8, 4.9; specs/certify.md 2.5, 11.2, 11.3). Pure file I/O. It never writes a file: certify owns the
writer of the record.

- The record: `camera_checks.json` in the skellycam base folder, `{"format": 1, "rows": [...]}`.
- The evidence file: `skellycam/core/camera/camera_evidence.json`, shipped in the package.

A missing file, a file that cannot be read and a file that does not parse count as no rows; the reader
logs that one time for each file, and never raises for the file.
"""

import contextlib
import json
import logging
import platform
import re
import struct
from pathlib import Path

logger = logging.getLogger(__name__)

CHECKS_FILE = "camera_checks.json"
EVIDENCE_PATH = Path(__file__).resolve().parents[1] / "camera_evidence.json"
_logged: set[str] = set()
ARCHES = {"x86_64": "x86_64", "amd64": "x86_64", "x64": "x86_64", "arm64": "arm64", "aarch64": "arm64"}
_PLATFORM = re.compile(r"[a-z0-9][a-z0-9._-]{0,31}-[a-z0-9][a-z0-9._]{0,31}-(x86_64|arm64)")  # report-format 3.10


def _read(path: Path, list_key: str, check) -> list:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not check(data) or not isinstance(data.get(list_key), list):
            raise ValueError("not the form of certify.md 2.5 or 11.2")
        return [row for row in data[list_key] if isinstance(row, dict)]
    except (OSError, ValueError) as error:  # json.JSONDecodeError is a ValueError
        if str(path) not in _logged:
            _logged.add(str(path))
            logger.info(f"{path}: no rows ({type(error).__name__}: {error})")
        return []


def read_rows(path: Path | None = None) -> list[dict]:
    """The rows of the record of checked models, in file order (a later row of a key replaces an earlier one)."""
    if path is None:
        from skellycam.system.default_paths import get_default_skellycam_base_folder_path
        path = Path(get_default_skellycam_base_folder_path()) / CHECKS_FILE
    return _read(path, "rows", lambda data: data.get("format") == 1)


def read_evidence(path: Path = EVIDENCE_PATH) -> list[dict]:
    """The `cameras` rows of the shipped evidence file."""
    return _read(path, "cameras", lambda data: data.get("schema") == 1)


def _newest(rows: list[dict], device: str, backend: str, os_key: str, abi: str, level: str | None = None,
            product: str | None = None) -> dict | None:
    """The newest row of the model (the USB id and the product text, certify.md 2.5, skellyspecs ADR-ABF7) on this
    backend, OS key and ABI. A row with no `product` has the product `null`, so a row from before the product text
    matches only a model with no product text."""
    found = None
    for row in rows:
        if ((row.get("device"), row.get("product"), row.get("backend"), row.get("os_key"), row.get("abi"))
                == (device, product, backend, os_key, abi) and (level is None or row.get("level") == level)):
            found = row
    return found


def checked(rows: list[dict], device: str, backend: str, os_key: str, abi: str, *, platform_key: str | None,
            product: str | None = None) -> bool:
    """A `quick` or `full` row of the model on this backend, ABI and platform (certify.md 2.5 [U Q1566], ADR-99EA).
    `platform_key` None: this system has no platform key. A row with no `platform` counts on Linux (`v4l2`: a new
    kernel never resets it), and elsewhere when the text of its OS key before the first space is that of `os_key`."""
    main = os_key.split(" ")[0]
    return any((row.get("device"), row.get("product"), row.get("backend"), row.get("abi"))
               == (device, product, backend, abi)
               and (row["platform"] == platform_key if row.get("platform") is not None
                    else isinstance(row.get("os_key"), str)
                    and (backend == "v4l2" or row["os_key"].split(" ")[0] == main))
               for row in rows)


def local_pass(rows: list[dict], device: str, backend: str, os_key: str, abi: str, *,
               product: str | None = None) -> bool:
    """The local pass of certify.md 11.3: the newest row of the key is `full`, and each turn-on check passed."""
    row = _newest(rows, device, backend, os_key, abi, product=product)
    gate = row.get("gate") if row is not None and row.get("level") == "full" else None
    return isinstance(gate, dict) and bool(gate) and all(value == "pass" for value in gate.values())


def control_routes(rows: list[dict], device: str, backend: str, os_key: str, abi: str, *,
                   product: str | None = None) -> dict:
    """The result of each route of exposure, gain and focus of the newest `full` row of the key (certify.md 2.5)."""
    row = _newest(rows, device, backend, os_key, abi, level="full", product=product)
    return dict(row.get("controls") or {}) if row is not None else {}


def evidence_state(cameras: list[dict], device: str, backend: str, os_key: str, abi: str, *,
                   product: str | None = None) -> str:
    """`verified`, `known-bad` or `unknown` (a key with no row) (certify.md 11.2). A `known-bad` row with no `product`
    applies to each camera of the USB id, also when a row has the exact text [U Q1552]. A `verified` row applies only
    to the exact model."""
    plain = _newest(cameras, device, backend, os_key, abi)
    if plain is not None and plain.get("state") == "known-bad":
        return "known-bad"
    row = _newest(cameras, device, backend, os_key, abi, product=product)
    return row["state"] if row is not None and row.get("state") in ("verified", "known-bad") else "unknown"


def current_os_key() -> str:
    """certify.md 11.2: Windows the release and the feature version (`11 26H2`); macOS the major version;
    Linux the kernel major and minor version."""
    system = platform.system()
    if system == "Windows":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
                feature = winreg.QueryValueEx(key, "DisplayVersion")[0]
        except OSError:
            feature = "unknown"
        return f"{platform.release()} {feature}"
    if system == "Darwin":
        return platform.mac_ver()[0].split(".")[0]
    return ".".join(platform.release().split(".")[:2])


# IMAGE_FILE_MACHINE_* of the native machine that IsWow64Process2 gives (Windows 10 1709 and later)
WINDOWS_MACHINES = {0xAA64: "arm64", 0x8664: "x86_64", 0x014C: "x86", 0x01C4: "arm"}


def native_machine(system: str | None = None, *, machine: str | None = None, rosetta=None, windows_native=None) -> str:
    """The architecture of the CPU, not of the Python process (report-format 3.10), as skellytracker makes it: an
    x86_64 Python under Rosetta 2 (`sysctl.proc_translated` is 1) or under the x64 emulation of Windows on Arm (the
    native machine of `IsWow64Process2` is ARM64) gives arm64 [U new checks, OS key]. `rosetta` and `windows_native`
    are the seams of the tests. Falls back to `platform.machine()` when the OS gives no answer. Drop this helper when
    the copy script brings the same code from FreeMoCap."""
    system = system or platform.system()
    machine = machine if machine is not None else platform.machine()
    if system == "Darwin":
        with contextlib.suppress(Exception):
            if (rosetta or _rosetta)() == 1:
                return "arm64"
    elif system == "Windows":
        with contextlib.suppress(Exception):
            native = WINDOWS_MACHINES.get((windows_native or _windows_native)())
            if native is not None:
                return native
    return machine


def _rosetta() -> int | None:
    """The sysctl value `sysctl.proc_translated`: 1 for a process under Rosetta 2, 0 for a native process, None on an
    Intel Mac, which has no such name [NV]."""
    import ctypes

    value, size = ctypes.c_int(0), ctypes.c_size_t(ctypes.sizeof(ctypes.c_int))
    libc = ctypes.CDLL(None)
    if libc.sysctlbyname(b"sysctl.proc_translated", ctypes.byref(value), ctypes.byref(size), None, 0) != 0:
        return None
    return value.value


def _windows_native() -> int | None:
    """The native machine of IsWow64Process2: arm64 (0xAA64) on Windows on Arm, also in an emulated x64 process [NV]."""
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.windll.kernel32
    process, native = wintypes.USHORT(0), wintypes.USHORT(0)
    if not kernel32.IsWow64Process2(kernel32.GetCurrentProcess(), ctypes.byref(process), ctypes.byref(native)):
        return None
    return native.value


def current_platform() -> str | None:
    """certify.md 2.5, ADR-99EA: the OS key of the certify contract (report-format 3.10, `host.os.key`),
    `<id>-<version>-<arch>`, for example `windows-11-x86_64`. None (the whole key null, 3.10) when a part cannot be
    read: no `ID` in `/etc/os-release`, a Windows build that is not a number, a processor type outside 3.10. It never
    raises."""
    try:
        system = platform.system()
        arch = ARCHES.get(native_machine(system).lower())
        if system == "Windows":
            name, version = "windows", "11" if int(platform.version().split(".")[2]) >= 22000 else "10"
        elif system == "Darwin":
            name, version = "macos", platform.mac_ver()[0].split(".")[0]
        else:
            release = platform.freedesktop_os_release()
            name, version = release["ID"], release.get("VERSION_ID", "rolling").replace("-", "_")
    except Exception:  # 3.10: a part that cannot be read makes the key null; a caller never gets an error
        return None
    key = f"{name}-{version}-{arch}".lower()
    return key if arch is not None and _PLATFORM.fullmatch(key) else None


def current_abi() -> str:
    """certify.md 11.2: `lp64` for a 64-bit process, `ilp32` for a 32-bit one."""
    return "lp64" if struct.calcsize("P") == 8 else "ilp32"


def mark_devices(devices: list, *, checks_path: Path | None = None, evidence_path: Path = EVIDENCE_PATH,
                 os_key: str | None = None, abi: str | None = None, platform_key: str | None = None,
                 product=None) -> list:
    """Set `evidence` and `checked` of each detected camera with a backend and USB ids (unix-capture.md 4.2
    item 8). Returns the same list. `product(device)` gives the product text of the model (certify.md 3.1,
    skellyspecs ADR-ABF7); the caller gives it, because this module reads only files. With no `product`, each model
    has the product `null`."""
    rows, cameras = read_rows(checks_path), read_evidence(evidence_path)
    os_key, abi = os_key or current_os_key(), abi or current_abi()
    platform_key = platform_key or current_platform()
    for device in devices:
        if device.backend is None or device.vendor_id is None or device.product_id is None:
            continue
        key = (f"{device.vendor_id:04x}:{device.product_id:04x}", device.backend, os_key, abi)
        text = product(device) if product is not None else None
        device.evidence = evidence_state(cameras, *key, product=text)
        device.checked = checked(rows, *key, platform_key=platform_key, product=text)
    return devices
