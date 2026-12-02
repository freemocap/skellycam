"""T-CAP-190 to T-CAP-198: the device notifications of Windows and the rescan of new cameras only
(specs/windows-capture.md 7.6, Q1060 and Q1064 of ADR-H6MG, choices of ADR-13D4).

The OS boundary is the object `api` of `DeviceNotifier`: the two functions of `cfgmgr32.dll`. Each test but
T-CAP-195 and T-CAP-198 gives a fake `api` and calls the callback directly, so it runs on each OS with the
platform read as Windows. T-CAP-195 needs the package `media_foundation/` (Windows only, U18). T-CAP-198 registers
against the real `cfgmgr32.dll` with no device event: it opens no camera, so it is safe on a CI runner with no
camera.
"""

import asyncio
import ctypes
import logging
import sys
import threading
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.tests.capture.fake_source import FakeDetectionBackend, fake_link

NOTIFY_MODULE = "skellycam.core.device_detection.device_notifications"
QUIET_S = 0.2
WINDOWS_ONLY = pytest.mark.skipif(sys.platform != "win32", reason="cfgmgr32 and media_foundation are Windows only (7.6, U18)")
ARRIVAL, REMOVAL = 0, 1  # CM_NOTIFY_ACTION_DEVICEINTERFACEARRIVAL, ...REMOVAL (learn.microsoft.com)


def notify_module():
    import importlib

    return importlib.import_module(NOTIFY_MODULE)


class FakeCfgmgr32:
    """The two functions of `cfgmgr32.dll` (7.6 item 1). It keeps the filter, the callback object and each call."""

    def __init__(self, register_code: int = 0, on_unregister=None):
        self.register_code = register_code
        self.on_unregister = on_unregister
        self.callback = None
        self.filter = None
        self.registered: list[int] = []
        self.unregistered: list[tuple[int, int]] = []  # (handle, thread id)

    def CM_Register_Notification(self, filter_ref, context, callback, handle_ref):  # noqa: N802 (the Windows name)
        self.filter = filter_ref._obj
        self.callback = callback
        if self.register_code != 0:
            return self.register_code
        handle_ref._obj.value = 0x5150
        self.registered.append(0x5150)
        return 0

    def CM_Unregister_Notification(self, handle):  # noqa: N802
        value = handle.value if hasattr(handle, "value") else handle
        self.unregistered.append((value, threading.get_ident()))
        if self.on_unregister is not None:
            self.on_unregister()
        return 0

    def fire(self, action: int = ARRIVAL) -> int:
        """A notification, as the system thread pool calls the callback."""
        return self.callback(None, None, action, None, 0)

    def fire_from_thread(self, action: int = ARRIVAL) -> tuple[int, int]:
        """The callback on another thread: (its return value, the id of that thread)."""
        out = {}

        def run():
            out["thread"] = threading.get_ident()
            out["code"] = self.fire(action)

        thread = threading.Thread(target=run)
        thread.start()
        thread.join(5)
        return out["code"], out["thread"]


@pytest.fixture()
def windows(monkeypatch):
    """The platform read as Windows by the module, on each OS."""
    monkeypatch.setattr(notify_module().platform, "system", lambda: "Windows")


def real_manager():
    """A `CameraGroupManager` with a kill flag and a mock worker registry, as in test_camera_group_manager.py."""
    import multiprocessing

    from skellycam.core.camera_group.camera_group_manager import CameraGroupManager

    registry = MagicMock(spec=WorkerRegistry)
    registry.heartbeat_timestamp = multiprocessing.Value("d", 0.0)
    return CameraGroupManager(global_kill_flag=multiprocessing.Value("b", False), worker_registry=registry)


def make(api, changes: list, debounce_s: float = QUIET_S):
    return notify_module().DeviceNotifier(lambda: changes.append(threading.get_ident()), api=api, debounce_s=debounce_s)


# ---------------------------------------------------------------------------
# T-CAP-190: one rescan after the quiet time; a burst gives one
# ---------------------------------------------------------------------------

async def test_t_cap_190_one_rescan_after_the_quiet_time_and_one_for_a_burst(windows):
    """T-CAP-190, 7.6 items 2 and 4: one arrival gives one change after the quiet time, not before; a burst of
    arrivals and removals gives one; a removal gives one; two arrivals further apart than the quiet time give two.
    The filter is the interface class `KSCATEGORY_VIDEO_CAMERA` with `FilterType` 0, `Flags` 0 and `Reserved` 0."""
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes)
    assert notifier.start() is True
    try:
        f = api.filter
        assert f.cbSize == ctypes.sizeof(f) and f.FilterType == 0 and f.Flags == 0 and f.Reserved == 0
        guid = f.u.ClassGuid
        expected = uuid.UUID(notify_module().KSCATEGORY_VIDEO_CAMERA)
        assert (guid.Data1, guid.Data2, guid.Data3, bytes(guid.Data4)) == (
            expected.fields[0], expected.fields[1], expected.fields[2], expected.bytes[8:])

        api.fire(ARRIVAL)
        await asyncio.sleep(QUIET_S / 2)
        assert changes == [], "no change before the quiet time ends"
        await asyncio.sleep(QUIET_S * 1.5)
        assert len(changes) == 1

        for action in (ARRIVAL, REMOVAL, ARRIVAL, REMOVAL, ARRIVAL):
            api.fire(action)
            await asyncio.sleep(0.02)
        await asyncio.sleep(QUIET_S * 2)
        assert len(changes) == 2, "a burst gives one change"

        api.fire(REMOVAL)
        await asyncio.sleep(QUIET_S * 2)
        assert len(changes) == 3, "a removal gives one change"

        api.fire(ARRIVAL)
        await asyncio.sleep(QUIET_S * 2)
        api.fire(ARRIVAL)
        await asyncio.sleep(QUIET_S * 2)
        assert len(changes) == 5, "two arrivals apart give two changes"
    finally:
        notifier.stop()


# ---------------------------------------------------------------------------
# T-CAP-191: the callback is small; the work runs on the event loop
# ---------------------------------------------------------------------------

async def test_t_cap_191_the_callback_returns_at_once_and_the_change_runs_on_the_loop(windows):
    """T-CAP-191, 7.6 item 3: the callback on another thread returns 0 (ERROR_SUCCESS); `on_change` runs on the
    thread of the event loop, never on the thread of the callback."""
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes)
    assert notifier.start()
    try:
        code, callback_thread = api.fire_from_thread(ARRIVAL)
        assert code == 0
        await asyncio.sleep(QUIET_S * 2)
        assert changes == [threading.get_ident()], "one change, on the thread of the loop"
        assert callback_thread not in changes
    finally:
        notifier.stop()


# ---------------------------------------------------------------------------
# T-CAP-192: a failed registration: the feature is off, Detect stays
# ---------------------------------------------------------------------------

async def test_t_cap_192_a_failed_registration_turns_the_feature_off_with_one_line(windows, caplog, monkeypatch):
    """T-CAP-192, 7.6 item 8 [U Q1064]: a CONFIGRET other than 0, then a load error. `start` is false, one WARNING
    line names the reason, `stop` unregisters nothing, and the server state still reads."""
    manager = real_manager()
    api = FakeCfgmgr32(register_code=3)
    notifier = notify_module().DeviceNotifier(manager.device_changed, api=api, debounce_s=QUIET_S)
    with caplog.at_level(logging.WARNING, logger=NOTIFY_MODULE):
        assert notifier.start() is False
    lines = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(lines) == 1 and lines[0].getMessage().startswith("Device notifications are off")
    assert "3" in lines[0].getMessage()
    notifier.stop()
    assert api.unregistered == []
    assert manager.to_state_dict()["device_changes"] == 0

    caplog.clear()

    def no_dll():
        raise OSError("cfgmgr32.dll not found")

    monkeypatch.setattr(notify_module(), "load_cfgmgr32", no_dll)
    notifier = notify_module().DeviceNotifier(manager.device_changed, debounce_s=QUIET_S)
    with caplog.at_level(logging.WARNING, logger=NOTIFY_MODULE):
        assert notifier.start() is False
    lines = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(lines) == 1 and "cfgmgr32.dll not found" in lines[0].getMessage()
    notifier.stop()


# ---------------------------------------------------------------------------
# T-CAP-193: the stop: one unregister, never in the callback; a late callback does nothing
# ---------------------------------------------------------------------------

async def test_t_cap_193_stop_unregisters_once_and_a_late_callback_does_nothing(windows):
    """T-CAP-193, 7.6 items 3 and 7: an arrival, then `stop` before the quiet time ends; the unregister runs once,
    with the handle, on the thread of the loop; the callback object is still held while it runs; a callback during
    and after `stop` returns 0 and schedules nothing; a second `stop` does nothing; no Python thread is left."""
    threads_before = threading.active_count()
    during = {}
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes)

    def pending_callback():
        during["held"] = notifier.c_callback is api.callback
        during["code"] = api.fire(ARRIVAL)

    api.on_unregister = pending_callback
    assert notifier.start()
    api.fire(ARRIVAL)
    notifier.stop()
    assert api.unregistered == [(0x5150, threading.get_ident())], "once, with the handle, on the loop thread"
    assert during == {"held": True, "code": 0}
    code, callback_thread = api.fire_from_thread(REMOVAL)
    assert code == 0 and callback_thread != threading.get_ident()
    notifier.stop()
    assert len(api.unregistered) == 1, "a second stop does nothing"
    await asyncio.sleep(QUIET_S * 2)
    assert changes == [], "no change after the stop"
    assert threading.active_count() == threads_before


# ---------------------------------------------------------------------------
# T-CAP-194: off Windows nothing is registered
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("system", ["Linux", "Darwin"])
async def test_t_cap_194_off_windows_nothing_is_registered(monkeypatch, caplog, system):
    """T-CAP-194, 7.6 item 9: with the platform read as Linux, then macOS, `start` is false, the fake gets no call
    and no WARNING line is written."""
    monkeypatch.setattr(notify_module().platform, "system", lambda: system)
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes)
    with caplog.at_level(logging.DEBUG, logger=NOTIFY_MODULE):
        assert notifier.start() is False
    notifier.stop()
    assert api.callback is None and api.registered == [] and api.unregistered == []
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


# ---------------------------------------------------------------------------
# T-CAP-195: the rescan reads the modes only of new cameras (Q1060)
# ---------------------------------------------------------------------------

def _reads(log) -> list[str]:
    """The links whose native modes the detection child read, then a fresh log."""
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    log.unlink(missing_ok=True)
    return sorted(lines)


@pytest.mark.capture_timing  # a spawned detection child must answer within the 5 s limit; slow under load
@WINDOWS_ONLY
def test_t_cap_195_the_rescan_reads_the_modes_only_of_new_cameras(tmp_path):
    """T-CAP-195, 7.1 and 7.6 item 6 [U Q1060]: with `known` (A and B read, C not read), only C and the new D are
    read; A and B keep their modes. With no `known`, each camera is read (Detect keeps the full scan). The detection
    runs in its child, as in the product (the test process never imports comtypes); the fake logs each read."""
    import importlib

    detect = importlib.import_module("skellycam.core.camera.capture.media_foundation.detect")
    log = tmp_path / "reads.txt"
    links = [fake_link(k) for k in range(4)]
    modes = {0: ((1280, 720, 30, 1, "MJPG"),), 1: ((1920, 1080, 30, 1, "MJPG"),), 2: ((640, 480, 30, 1, "MJPG"),),
             3: ((1280, 720, 60, 1, "MJPG"),)}
    backend = FakeDetectionBackend(tuple((f"Camera {k}", links[k], modes[k]) for k in range(4)), read_log=str(log))

    full = detect.detect_media_foundation_cameras(backend=backend)
    assert _reads(log) == sorted(links), "with no known result, each camera is read"
    known = {camera.camera_id: camera for camera in full[:3]}
    known[full[2].camera_id] = full[2].model_copy(update={"modes_read": False, "supported_modes": []})

    found = detect.detect_media_foundation_cameras(backend=backend, known=known)
    assert _reads(log) == sorted([links[2], links[3]]), "only the camera not read and the new camera"
    by_id = {camera.camera_id: camera for camera in found}
    for camera in full:
        assert by_id[camera.camera_id].supported_modes == camera.supported_modes
        assert by_id[camera.camera_id].modes_read


# ---------------------------------------------------------------------------
# T-CAP-196: the endpoint and the live state
# ---------------------------------------------------------------------------

def test_t_cap_196_new_only_passes_the_last_result_and_the_state_counts_changes(client, mock_camera_group_manager):
    """T-CAP-196, 7.6 items 5 and 6: `POST /camera/detect?new_only=true` gives the last detection result as
    `known`; with no flag `known` is None. `to_state_dict()` holds `device_changes`."""
    last = {"a1b2": MagicMock()}
    mock_camera_group_manager.detected_cameras = last
    with patch("skellycam.api.http.cameras.camera_router.detect_available_cameras", return_value=[]) as detect:
        assert client.post("/skellycam/camera/detect?new_only=true").status_code == 200
        assert detect.call_args.kwargs.get("known") is last
        assert client.post("/skellycam/camera/detect").status_code == 200
        assert detect.call_args.kwargs.get("known") is None

    manager = real_manager()
    assert manager.to_state_dict()["device_changes"] == 0
    manager.device_changed()
    manager.device_changed()
    assert manager.to_state_dict()["device_changes"] == 2


# ---------------------------------------------------------------------------
# T-CAP-197: an arrival opens nothing (Q1078)
# ---------------------------------------------------------------------------

async def test_t_cap_197_an_arrival_opens_no_camera(windows):
    """T-CAP-197, 7.6 item 5 [U Q1078]: a notification only counts. No method that makes, changes or closes a group
    runs, so no camera opens, also not a failed or dead one."""
    manager = real_manager()
    spies = {name: AsyncMock() for name in ("create_or_update_camera_group", "create_and_start_camera_group",
                                             "close_all_camera_groups", "search_exposure")}
    for name, spy in spies.items():
        setattr(manager, name, spy)
    api = FakeCfgmgr32()
    notifier = notify_module().DeviceNotifier(manager.device_changed, api=api, debounce_s=QUIET_S)
    assert notifier.start()
    try:
        api.fire(ARRIVAL)
        api.fire(REMOVAL)
        await asyncio.sleep(QUIET_S * 2)
        api.fire(ARRIVAL)
        await asyncio.sleep(QUIET_S * 2)
    finally:
        notifier.stop()
    assert manager.device_changes == 2
    assert manager.camera_groups == {}
    for name, spy in spies.items():
        assert not spy.called, name
    assert not manager.worker_registry.method_calls, "no worker is made"


# ---------------------------------------------------------------------------
# T-CAP-198: the real cfgmgr32.dll, no device event
# ---------------------------------------------------------------------------

@WINDOWS_ONLY
async def test_t_cap_198_register_and_unregister_against_the_real_cfgmgr32(caplog):
    """T-CAP-198, 7.6 items 2 and 7: the real `cfgmgr32.dll` in this console process. Register returns 0 and a
    handle that is not null; unregister returns 0. No camera is opened and no device event is made."""
    module = notify_module()
    real = module.load_cfgmgr32()
    codes = {}

    class Recording:
        def CM_Register_Notification(self, *args):  # noqa: N802
            codes["register"] = real.CM_Register_Notification(*args)
            codes["handle"] = args[3]._obj.value
            return codes["register"]

        def CM_Unregister_Notification(self, handle):  # noqa: N802
            codes["unregister"] = real.CM_Unregister_Notification(handle)
            return codes["unregister"]

    notifier = module.DeviceNotifier(lambda: None, api=Recording(), debounce_s=QUIET_S)
    with caplog.at_level(logging.WARNING, logger=NOTIFY_MODULE):
        assert notifier.start() is True
        notifier.stop()
    assert codes["register"] == 0 and codes["handle"], codes
    assert codes["unregister"] == 0
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


# ---------------------------------------------------------------------------
# T-CAP-199: the lifespan starts the notifier and stops it first at the shutdown
# ---------------------------------------------------------------------------

async def test_t_cap_199_the_lifespan_starts_the_notifier_and_stops_it_before_the_close(monkeypatch, tmp_path):
    """T-CAP-199, 7.6 item 7: the lifespan starts the registration before it serves, and stops it first at the
    shutdown, before the close of the camera groups. The set-up of the lifespan is the one of test_shutdown.py."""
    import multiprocessing
    from unittest.mock import Mock

    from fastapi import FastAPI

    import skellycam.app as app_module

    events = []

    class Notifier:
        def __init__(self, on_change):
            events.append("made")

        def start(self):
            events.append("start")
            return False

        def stop(self):
            events.append("stop")

    async def close():
        events.append("close of the groups")

    for name in ("ensure_bytecode_compiled", "initialize_telemetry", "shutdown_telemetry"):
        monkeypatch.setattr(app_module, name, lambda: None)
    monkeypatch.setattr(app_module, "get_default_skellycam_base_folder_path", lambda: tmp_path)
    monkeypatch.setattr(app_module, "close_camera_groups_before_exit", close)
    monkeypatch.setattr(app_module, "DeviceNotifier", Notifier)
    monkeypatch.setattr(app_module, "logger", Mock())
    app = FastAPI()
    app.state.global_kill_flag = multiprocessing.Value("b", False)
    async with app_module.app_lifespan(app):
        events.append("serving")
    assert events == ["made", "start", "serving", "stop", "close of the groups"]
