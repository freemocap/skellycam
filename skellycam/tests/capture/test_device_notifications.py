"""T-CAP-190 to T-CAP-208: the device notifications of Windows and the rescan of new cameras only
(specs/windows-capture.md 7.6, Q1060, Q1062 and Q1064 of ADR-H6MG, choices of ADR-13D4).

The OS boundary is the object `api` of `DeviceNotifier`: the two functions of `cfgmgr32.dll`. The tests give a fake
`api` and call the callback directly, so they run on each OS with the platform read as Windows. The quiet time runs
on a fake event loop with its own clock: no test of the notifier sleeps or reads the wall clock (review R2).
T-CAP-195, T-CAP-202 and T-CAP-208 need the package `media_foundation/` (Windows only, U18). T-CAP-198 registers against the
real `cfgmgr32.dll` with no device event: it opens no camera, so it is safe on a CI runner with no camera.
"""

import ctypes
import logging
import sys
import threading
import types
import uuid
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.tests.capture.fake_source import FakeDetectionBackend, fake_link

NOTIFY_MODULE = "skellycam.core.device_detection.device_notifications"
ROUTER_MODULE = "skellycam.api.http.cameras.camera_router"
QUIET_S = 0.2
WINDOWS_ONLY = pytest.mark.skipif(sys.platform != "win32", reason="cfgmgr32 and media_foundation are Windows only (7.6, U18)")
ARRIVAL, REMOVAL = 0, 1  # CM_NOTIFY_ACTION_DEVICEINTERFACEARRIVAL, ...REMOVAL (learn.microsoft.com)


def notify_module():
    import importlib

    return importlib.import_module(NOTIFY_MODULE)


def router_module():
    import importlib

    return importlib.import_module(ROUTER_MODULE)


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


class FakeTimer:
    def __init__(self, when, function, args):
        self.when, self.function, self.args = when, function, args
        self.cancelled = self.done = False

    def cancel(self):
        self.cancelled = True


class FakeLoop:
    """The two loop calls of `DeviceNotifier`, on a clock of its own. `run` runs what the callbacks handed over;
    `advance` moves the clock and runs each timer that is due, in order."""

    def __init__(self):
        self.now = 0.0
        self.handed: list = []  # (thread id, function, args)
        self.timers: list[FakeTimer] = []

    def call_soon_threadsafe(self, function, *args):
        self.handed.append((threading.get_ident(), function, args))

    def call_later(self, delay, function, *args):
        timer = FakeTimer(self.now + delay, function, args)
        self.timers.append(timer)
        return timer

    def run(self):
        while self.handed:
            _, function, args = self.handed.pop(0)
            function(*args)

    def advance(self, seconds: float):
        self.run()
        end = self.now + seconds
        while due := sorted((t for t in self.timers if not (t.cancelled or t.done) and t.when <= end + 1e-9),
                            key=lambda t: t.when):
            timer = due[0]
            self.now, timer.done = timer.when, True
            timer.function(*timer.args)
        self.now = end


@pytest.fixture()
def windows(monkeypatch):
    """The platform read as Windows by the module, on each OS."""
    monkeypatch.setattr(notify_module().platform, "system", lambda: "Windows")


@pytest.fixture()
def loop(monkeypatch):
    """The fake event loop that `DeviceNotifier.start` gets (review R2: no wall clock)."""
    fake = FakeLoop()
    monkeypatch.setattr(notify_module(), "asyncio", types.SimpleNamespace(get_running_loop=lambda: fake))
    return fake


def real_manager():
    """A `CameraGroupManager` with a kill flag and a mock worker registry, as in test_camera_group_manager.py."""
    import multiprocessing

    from skellycam.core.camera_group.camera_group_manager import CameraGroupManager

    registry = MagicMock(spec=WorkerRegistry)
    registry.heartbeat_timestamp = multiprocessing.Value("d", 0.0)
    return CameraGroupManager(global_kill_flag=multiprocessing.Value("b", False), worker_registry=registry)


def make(api, changes: list, loop: FakeLoop):
    return notify_module().DeviceNotifier(lambda: changes.append((threading.get_ident(), loop.now)), api=api,
                                          debounce_s=QUIET_S)


# ---------------------------------------------------------------------------
# T-CAP-190: one rescan after the quiet time; a burst gives one
# ---------------------------------------------------------------------------

def test_t_cap_190_one_rescan_after_the_quiet_time_and_one_for_a_burst(windows, loop):
    """T-CAP-190, 7.6 items 2 and 4: one arrival gives one change after the quiet time, not before; a burst of
    arrivals and removals gives one, due a quiet time after its last notification; a removal gives one; two arrivals
    further apart than the quiet time give two. The filter is the interface class `KSCATEGORY_VIDEO_CAMERA` with
    `FilterType` 0, `Flags` 0 and `Reserved` 0."""
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes, loop)
    assert notifier.start() is True
    f = api.filter
    assert f.cbSize == ctypes.sizeof(f) and f.FilterType == 0 and f.Flags == 0 and f.Reserved == 0
    guid = f.u.ClassGuid
    expected = uuid.UUID(notify_module().KSCATEGORY_VIDEO_CAMERA)
    assert (guid.Data1, guid.Data2, guid.Data3, bytes(guid.Data4)) == (
        expected.fields[0], expected.fields[1], expected.fields[2], expected.bytes[8:])

    api.fire(ARRIVAL)
    loop.advance(0.1)
    assert changes == [], "no change before the quiet time ends"
    loop.advance(0.1)
    assert [at for _, at in changes] == pytest.approx([0.2])

    start = loop.now
    for action in (ARRIVAL, REMOVAL, ARRIVAL, REMOVAL, ARRIVAL):
        api.fire(action)
        loop.advance(0.02)
    assert len(changes) == 1, "no change inside the burst"
    loop.advance(0.3)
    assert len(changes) == 2, "a burst gives one change"
    assert changes[1][1] == pytest.approx(start + 0.08 + QUIET_S), "a quiet time after the last notification"

    api.fire(REMOVAL)
    loop.advance(0.3)
    assert len(changes) == 3, "a removal gives one change"

    api.fire(ARRIVAL)
    loop.advance(0.4)
    api.fire(ARRIVAL)
    loop.advance(0.4)
    assert len(changes) == 5, "two arrivals apart give two changes"
    notifier.stop()


# ---------------------------------------------------------------------------
# T-CAP-191: the callback is small; the work runs on the event loop
# ---------------------------------------------------------------------------

def test_t_cap_191_the_callback_only_hands_one_call_to_the_loop(windows, loop):
    """T-CAP-191, 7.6 item 3: the callback on another thread returns 0 (ERROR_SUCCESS) and only hands one call to
    the loop; `on_change` runs only when the loop runs, on the thread of the loop."""
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes, loop)
    assert notifier.start()
    code, callback_thread = api.fire_from_thread(ARRIVAL)
    assert code == 0
    assert [thread for thread, _, _ in loop.handed] == [callback_thread], "one call handed over, by the callback"
    assert changes == [], "nothing ran on the callback thread"
    loop.advance(QUIET_S)
    assert [thread for thread, _ in changes] == [threading.get_ident()]
    notifier.stop()


# ---------------------------------------------------------------------------
# T-CAP-192: a failed registration: the feature is off, Detect stays
# ---------------------------------------------------------------------------

def test_t_cap_192_a_failed_registration_turns_the_feature_off_with_one_line(windows, loop, caplog, monkeypatch):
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

def test_t_cap_193_stop_unregisters_once_and_a_late_callback_does_nothing(windows, loop):
    """T-CAP-193, 7.6 items 3 and 7: an arrival, then `stop` before the quiet time ends; the quiet time is cancelled;
    the unregister runs once, with the handle, on the thread of the loop; the callback object is still held while it
    runs; a callback during and after `stop` returns 0 and hands nothing over; a second `stop` does nothing; no
    Python thread is left."""
    threads_before = threading.active_count()
    during = {}
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes, loop)

    def pending_callback():
        during["held"] = notifier.c_callback is api.callback
        during["code"] = api.fire(ARRIVAL)

    api.on_unregister = pending_callback
    assert notifier.start()
    api.fire(ARRIVAL)
    loop.run()
    assert [t.cancelled for t in loop.timers] == [False], "a quiet time runs"
    notifier.stop()
    assert [t.cancelled for t in loop.timers] == [True], "the stop cancels it"
    assert api.unregistered == [(0x5150, threading.get_ident())], "once, with the handle, on the loop thread"
    assert during == {"held": True, "code": 0}
    code, callback_thread = api.fire_from_thread(REMOVAL)
    assert code == 0 and callback_thread != threading.get_ident()
    assert loop.handed == [], "the callbacks during and after the stop hand nothing over"
    notifier.stop()
    assert len(api.unregistered) == 1, "a second stop does nothing"
    loop.advance(1.0)
    assert changes == [], "no change after the stop"
    assert threading.active_count() == threads_before


# ---------------------------------------------------------------------------
# T-CAP-194: off Windows nothing is registered
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("system", ["Linux", "Darwin"])
def test_t_cap_194_off_windows_nothing_is_registered(monkeypatch, loop, caplog, system):
    """T-CAP-194, 7.6 item 9: with the platform read as Linux, then macOS, `start` is false, the fake gets no call
    and no WARNING line is written."""
    monkeypatch.setattr(notify_module().platform, "system", lambda: system)
    api, changes = FakeCfgmgr32(), []
    notifier = make(api, changes, loop)
    with caplog.at_level(logging.DEBUG, logger=NOTIFY_MODULE):
        assert notifier.start() is False
    notifier.stop()
    assert api.callback is None and api.registered == [] and api.unregistered == []
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


# ---------------------------------------------------------------------------
# T-CAP-195, T-CAP-202: the rescan reads the modes only of new cameras (Q1060), not of a held camera
# ---------------------------------------------------------------------------

def _reads(log) -> list[str]:
    """The links whose native modes the detection child read, then a fresh log."""
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    log.unlink(missing_ok=True)
    return sorted(lines)


def _four_cameras(tmp_path):
    links = [fake_link(k) for k in range(4)]
    modes = {0: ((1280, 720, 30, 1, "MJPG"),), 1: ((1920, 1080, 30, 1, "MJPG"),), 2: ((640, 480, 30, 1, "MJPG"),),
             3: ((1280, 720, 60, 1, "MJPG"),)}
    log = tmp_path / "reads.txt"
    backend = FakeDetectionBackend(tuple((f"Camera {k}", links[k], modes[k]) for k in range(4)), read_log=str(log))
    return links, backend, log


@pytest.mark.capture_timing  # a spawned detection child must answer within the 5 s limit; slow under load
@WINDOWS_ONLY
def test_t_cap_195_the_rescan_reads_the_modes_only_of_new_cameras(tmp_path, monkeypatch):
    """T-CAP-195, 7.1 and 7.6 item 6 [U Q1060]: with `known` (A and B read, C not read), only C and the new D are
    read; A and B keep their modes. With no `known`, each camera is read (Detect keeps the full scan). With the USB
    link of A changed since its read (review R1), A is read again. The detection runs in its child, as in the product
    (the test process never imports comtypes); the fake logs each read."""
    import importlib

    detect = importlib.import_module("skellycam.core.camera.capture.media_foundation.detect")
    links, backend, log = _four_cameras(tmp_path)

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

    monkeypatch.setattr(detect, "usb_link", lambda path: "USB 2" if path == links[0] else "unknown")
    detect.detect_media_foundation_cameras(backend=backend, known=known)
    assert _reads(log) == sorted([links[0], links[2], links[3]]), "A moved to another port: read again; B not"


@pytest.mark.capture_timing  # a spawned detection child must answer within the 5 s limit; slow under load
@WINDOWS_ONLY
def test_t_cap_202_the_rescan_does_not_activate_a_held_camera_and_keeps_valid_modes(tmp_path):
    """T-CAP-202, 7.6 item 13 (reviews D2 and 1): A is held and not in `known` (a dead camera that left and came back):
    not read, `modes_read` false, `needs_detect`. B is held and in `known` (a failed camera that stays plugged in): it
    keeps its modes, so 60 fps stays offered. C is known. No camera is read. A Detect reads A."""
    import importlib

    detect = importlib.import_module("skellycam.core.camera.capture.media_foundation.detect")
    links, backend, log = _four_cameras(tmp_path)
    full = detect.detect_media_foundation_cameras(backend=backend)
    _reads(log)
    a, b, c, d = full
    known = {camera.camera_id: camera for camera in (b, c, d)}

    found = {x.camera_id: x for x in detect.detect_media_foundation_cameras(backend=backend, known=known,
                                                                            hold={a.camera_id, b.camera_id})}
    assert _reads(log) == [], "no camera is activated"
    assert not found[a.camera_id].modes_read and found[a.camera_id].needs_detect
    assert found[b.camera_id].supported_modes == b.supported_modes and not found[b.camera_id].needs_detect
    assert found[c.camera_id].modes_read and not found[c.camera_id].needs_detect

    detect.detect_media_foundation_cameras(backend=backend)
    assert links[0] in _reads(log), "a Detect reads the held camera"


@WINDOWS_ONLY
def test_t_cap_205_the_hold_reaches_the_media_foundation_detection(monkeypatch):
    """T-CAP-205, 7.6 item 13 (review 2): `detect_available_cameras` hands `known` and `hold` to
    `detect_media_foundation_cameras` (a stand-in, in the style of `test_the_device_list_looks_up_no_usb_link`)."""
    import importlib

    from skellycam.core.camera.capture import camera_checks
    from skellycam.core.device_detection import detect_cameras_devices

    detect = importlib.import_module("skellycam.core.camera.capture.media_foundation.detect")
    got = {}
    monkeypatch.setattr(detect, "detect_media_foundation_cameras", lambda **kwargs: got.update(kwargs) or [])
    monkeypatch.setattr(camera_checks, "mark_devices", lambda cameras: cameras)
    known = {"a1b2": _camera("a1b2")}
    detect_cameras_devices.detect_available_cameras(known=known, hold={"dead"})
    assert got["known"] is known and got["hold"] == {"dead"}


@pytest.mark.capture_timing  # the hang lasts the bounded limit of 5 s (6.6)
@WINDOWS_ONLY
def test_t_cap_206_a_hung_mode_read_names_its_camera_and_a_hold_skips_it(tmp_path):
    """T-CAP-206, 7.6 item 16 (review 3): the mode read of B hangs; the detection raises `CaptureFailure` with
    `hung_camera_id` of B. With B in `hold` the next detection reads the others and not B."""
    import importlib

    from skellycam.core.camera.capture.source import CaptureFailure

    detect = importlib.import_module("skellycam.core.camera.capture.media_foundation.detect")
    links = [fake_link(k) for k in range(3)]
    log = tmp_path / "reads.txt"
    backend = FakeDetectionBackend(tuple((f"Camera {k}", links[k], ((1280, 720, 30, 1, "MJPG"),)) for k in range(3)),
                                   hang_link=links[1], read_log=str(log))
    with pytest.raises(CaptureFailure) as failure:
        detect.detect_media_foundation_cameras(backend=backend, known={})
    hung = detect.camera_id_of(links[1])
    assert failure.value.hung_camera_id == hung
    _reads(log)
    found = detect.detect_media_foundation_cameras(backend=backend, known={}, hold={hung})
    assert _reads(log) == sorted([links[0], links[2]]), "B is not activated again"
    assert {x.camera_id: x.needs_detect for x in found}[hung]


# ---------------------------------------------------------------------------
# T-CAP-208: the real path from the endpoint to the detection child, with a fake backend
# ---------------------------------------------------------------------------

@pytest.fixture()
def real_path(monkeypatch):
    """The camera router with a real `CameraGroupManager` and the real `detect_available_cameras`; `use(backend)`
    gives the fake backend to the detection child (the parent pickles the default of `backend` to the child)."""
    import importlib

    detect = importlib.import_module("skellycam.core.camera.capture.media_foundation.detect")
    fn = getattr(detect.detect_media_foundation_cameras, "__wrapped__", detect.detect_media_foundation_cameras)
    manager = real_manager()
    module = router_module()
    monkeypatch.setattr(module, "get_or_create_camera_group_manager", lambda app: manager)
    monkeypatch.setattr(module, "RETRY_AFTER_S", 0.1)
    app = FastAPI()
    app.include_router(module.camera_router, prefix="/skellycam")
    with TestClient(app) as client:
        yield client, manager, detect, lambda backend: monkeypatch.setitem(fn.__kwdefaults__, "backend", backend)


@pytest.mark.capture_timing  # spawned detection children must answer within the 5 s limit; slow under load
@WINDOWS_ONLY
def test_t_cap_208_the_rescan_path_reads_only_new_cameras_and_keeps_held_modes(tmp_path, real_path):
    """T-CAP-208, 7.6 items 6 and 13 (third review of lane C): router, `detect_available_cameras` and the spawned
    child. A Detect reads each camera; a rescan reads none of the known ones and not the held one, and the held one
    keeps its stored modes; a rescan after a camera leaves the stored result reads only that camera."""
    client, manager, _, use = real_path
    links, backend, log = _four_cameras(tmp_path)
    use(backend)
    first = client.post("/skellycam/camera/detect")
    assert first.status_code == 200, first.text
    assert _reads(log) == sorted(links), "a Detect reads each camera"
    ids = [c["camera_id"] for c in first.json()["cameras"]]
    manager.closed_failures = {ids[0]: ("dead", {"stage": "streaming", "reason": "test"})}
    manager.device_changed()
    second = client.post("/skellycam/camera/detect?new_only=true")
    assert second.status_code == 200, second.text
    assert _reads(log) == [], "known cameras are not read, the held one is not read"
    rows = {c["camera_id"]: c for c in second.json()["cameras"]}
    assert rows[ids[0]]["supported_modes"] and not rows[ids[0]]["needs_detect"], "held and stored: keeps its modes"
    manager.detected_cameras.pop(ids[3])
    manager.device_changed()
    third = client.post("/skellycam/camera/detect?new_only=true")
    assert third.status_code == 200, third.text
    assert _reads(log) == [links[3]], "only the camera that is not in the stored result"


@pytest.mark.capture_timing  # the hang lasts the bounded limit of 5 s (6.6)
@WINDOWS_ONLY
def test_t_cap_208_the_rescan_path_holds_a_hung_camera(tmp_path, real_path):
    """T-CAP-208, 7.6 item 16: through the same real path, a rescan whose mode read of B hangs answers 500 and holds
    B; the next rescan answers 200, reads A and C, and does not read B again."""
    client, manager, detect, use = real_path
    links = [fake_link(k) for k in range(3)]
    log = tmp_path / "reads.txt"
    use(FakeDetectionBackend(tuple((f"Camera {k}", links[k], ((1280, 720, 30, 1, "MJPG"),)) for k in range(3)),
                             hang_link=links[1], read_log=str(log)))
    manager.device_changed()
    assert client.post("/skellycam/camera/detect?new_only=true").status_code == 500
    assert manager.hung_camera_ids == {detect.camera_id_of(links[1])}
    _reads(log)
    manager.device_changed()
    answer = client.post("/skellycam/camera/detect?new_only=true")
    assert answer.status_code == 200, answer.text
    assert _reads(log) == sorted([links[0], links[2]]), "the hung camera is not read again"


# ---------------------------------------------------------------------------
# T-CAP-196, T-CAP-197, T-CAP-200, T-CAP-201, T-CAP-203: the endpoint and the live state
# ---------------------------------------------------------------------------

def test_t_cap_196_new_only_passes_the_last_result_and_the_held_cameras(client, mock_camera_group_manager):
    """T-CAP-196, 7.6 item 6: `POST /camera/detect?new_only=true` gives the last detection result as `known` and the
    held cameras as `hold`; with no flag, neither."""
    last = {"a1b2": MagicMock()}
    mock_camera_group_manager.detected_cameras = last
    mock_camera_group_manager.held_camera_ids.return_value = {"dead"}
    mock_camera_group_manager.recording.return_value = False
    with patch(f"{ROUTER_MODULE}.detect_available_cameras", return_value=[]) as detect:
        assert client.post("/skellycam/camera/detect?new_only=true").status_code == 200
        assert detect.call_args.kwargs.get("known") is last
        assert detect.call_args.kwargs.get("hold") == {"dead"}
        assert client.post("/skellycam/camera/detect").status_code == 200
        assert "known" not in detect.call_args.kwargs and "hold" not in detect.call_args.kwargs


@pytest.fixture()
def real_router(monkeypatch):
    """The camera router with a real `CameraGroupManager`; `calls` holds the keyword arguments of each detection."""
    manager = real_manager()
    module = router_module()
    monkeypatch.setattr(module, "get_or_create_camera_group_manager", lambda app: manager)
    app = FastAPI()
    app.include_router(module.camera_router, prefix="/skellycam")
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, manager


def _camera(camera_id, **fields):
    from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo

    return CameraDeviceInfo(index=0, name=camera_id, path=camera_id, **fields)


def test_t_cap_197_the_live_state_holds_the_changes_and_the_last_detected_count(real_router, monkeypatch):
    """T-CAP-197, 7.6 items 5 and 12 (review D1): a plug with no client leaves the two numbers different, so a UI that
    connects later rescans; a detection records the count at its start; a failed detection puts it back."""
    client, manager = real_router
    state = lambda: (manager.to_state_dict()["device_changes"], manager.to_state_dict()["detected_changes"])  # noqa: E731
    assert state() == (0, None), "no detection yet: a UI that connects rescans"
    manager.device_changed()
    manager.device_changed()
    assert state() == (2, None)
    monkeypatch.setattr(router_module(), "detect_available_cameras", lambda **kwargs: [])
    assert client.post("/skellycam/camera/detect").status_code == 200
    assert state() == (2, 2)

    def broken(**kwargs):
        raise RuntimeError("the detection child ended")

    manager.device_changed()
    monkeypatch.setattr(router_module(), "detect_available_cameras", broken)
    assert client.post("/skellycam/camera/detect?new_only=true").status_code == 500
    assert state() == (3, 2), "a failed detection puts the recorded count back"


def test_t_cap_200_two_rescans_at_once_run_one_detection(real_router, monkeypatch):
    """T-CAP-200, 7.6 item 12 (review D1): two UIs send a rescan for one change at the same moment. One detection
    runs; the second request waits for it and answers its result."""
    client, manager = real_router
    release, started, calls = threading.Event(), threading.Event(), []

    def held(**kwargs):
        calls.append(kwargs)
        started.set()
        release.wait(10)
        return [_camera("new1")]

    monkeypatch.setattr(router_module(), "detect_available_cameras", held)
    manager.device_changed()
    answers = {}

    def post(name):
        answers[name] = client.post("/skellycam/camera/detect?new_only=true")

    # Each wait has a limit and the release is in a finally, so a broken lock fails the test and never hangs it
    # (a request thread left waiting on the closed test client kept the process alive in a mutation check).
    first = threading.Thread(target=post, args=("first",), daemon=True)
    second = threading.Thread(target=post, args=("second",), daemon=True)
    try:
        first.start()
        assert started.wait(10), "the first detection did not start"
        second.start()
        second.join(0.5)
        second_waited = second.is_alive()
    finally:
        release.set()
        first.join(10)
        second.join(10)
    assert not first.is_alive() and not second.is_alive(), "a request did not end within 10 s"
    assert second_waited, "the second request waits while the first detection runs"
    assert len(calls) == 1, "one detection"
    assert answers["first"].status_code == answers["second"].status_code == 200
    assert answers["second"].json() == answers["first"].json(), "the second gets the first one's result"
    assert manager.detected_changes == manager.device_changes == 1


def test_t_cap_201_a_rescan_during_a_recording_gets_409(real_router, monkeypatch):
    """T-CAP-201, 7.6 item 15 (Q1062): during a recording a `new_only` request gets 409 and runs no detection; a
    Detect with no flag runs."""
    client, manager = real_router
    calls = []
    monkeypatch.setattr(router_module(), "detect_available_cameras", lambda **kwargs: calls.append(kwargs) or [])
    monkeypatch.setattr(manager, "recording", lambda: True)
    manager.device_changed()
    answer = client.post("/skellycam/camera/detect?new_only=true")
    assert answer.status_code == 409 and "A recording runs: the rescan waits until it ends" in answer.text
    assert calls == []
    assert client.post("/skellycam/camera/detect").status_code == 200
    assert len(calls) == 1


def test_t_cap_203_one_retry_of_a_failed_mode_read(real_router, monkeypatch):
    """T-CAP-203, 7.6 item 14 (review D4): a new camera whose read fails is read once more in the same request, with
    the first result as `known`; a camera that fails twice keeps `needs_detect` after exactly two passes; a held
    camera gets no retry."""
    client, manager = real_router
    monkeypatch.setattr(router_module(), "RETRY_AFTER_S", 0)
    passes = []

    def detection(results):
        def detect(**kwargs):
            passes.append(kwargs)
            return results[len(passes) - 1]
        return detect

    c = _camera("c", needs_detect=True)
    monkeypatch.setattr(router_module(), "detect_available_cameras", detection([[c], [_camera("c", modes_read=True)]]))
    manager.device_changed()
    answer = client.post("/skellycam/camera/detect?new_only=true").json()
    assert len(passes) == 2 and c.camera_id in passes[1]["known"], "a second pass with the first result as known"
    assert answer["cameras"][0]["modes_read"] and not answer["cameras"][0]["needs_detect"]

    passes.clear()
    monkeypatch.setattr(router_module(), "detect_available_cameras", detection(
        [[_camera("d", needs_detect=True)], [_camera("d", needs_detect=True)], [_camera("d", modes_read=True)]]))
    manager.device_changed()
    answer = client.post("/skellycam/camera/detect?new_only=true").json()
    assert len(passes) == 2, "exactly one retry"
    assert answer["cameras"][0]["needs_detect"]

    passes.clear()
    e = _camera("e", needs_detect=True)
    monkeypatch.setattr(manager, "held_camera_ids", lambda: {e.camera_id})
    monkeypatch.setattr(router_module(), "detect_available_cameras", detection([[e], [_camera("e", modes_read=True)]]))
    manager.device_changed()
    client.post("/skellycam/camera/detect?new_only=true")
    assert len(passes) == 1, "no retry for a held camera"


def test_t_cap_207_a_hung_camera_is_held_until_a_detect_reads_it(real_router, monkeypatch):
    """T-CAP-207, 7.6 item 16 (review 3): a rescan in which the mode read of B hangs answers 500 and holds B; the
    next two rescans get B in `hold` while the other rows update; a Detect gets no `hold`, and its read of B clears
    the hold."""
    from skellycam.core.camera.capture.source import CaptureFailure

    client, manager = real_router
    b = _camera("b")
    calls = []

    def detect(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            failure = CaptureFailure("detection", f"the mode list of {b.path} did not answer in 5 s", hung=True)
            failure.hung_camera_id = b.camera_id
            raise failure
        held = b.camera_id in kwargs.get("hold", ())
        return [_camera("a", modes_read=True).model_copy(update={"name": f"A {len(calls)}"}),
                b.model_copy(update={"modes_read": not held, "needs_detect": held})]

    monkeypatch.setattr(router_module(), "detect_available_cameras", detect)
    manager.device_changed()
    assert client.post("/skellycam/camera/detect?new_only=true").status_code == 500
    assert b.camera_id in manager.hung_camera_ids
    for n in (2, 3):
        manager.device_changed()
        answer = client.post("/skellycam/camera/detect?new_only=true").json()
        assert b.camera_id in calls[-1]["hold"], "B is not activated again"
        assert answer["cameras"][0]["name"] == f"A {n}", "the other rows update"
        assert answer["cameras"][1]["needs_detect"]
    assert client.post("/skellycam/camera/detect").status_code == 200
    assert "hold" not in calls[-1], "a Detect may read it"
    assert b.camera_id not in manager.hung_camera_ids, "its read clears the hold"
    manager.device_changed()
    client.post("/skellycam/camera/detect?new_only=true")
    assert b.camera_id not in calls[-1]["hold"]


# ---------------------------------------------------------------------------
# T-CAP-204: the held cameras and the recording of the manager
# ---------------------------------------------------------------------------

def test_t_cap_204_held_cameras_and_recording(monkeypatch):
    """T-CAP-204, 7.6 items 13, 15 and 16: `held_camera_ids()` gives each camera of a group (also a ready one), each
    `removed_failed`, `closed_failures` and hung camera; `recording()` follows the take."""
    manager = real_manager()
    status = lambda state: types.SimpleNamespace(state=state, recording_in_progress=types.SimpleNamespace(value=False))  # noqa: E731
    statuses = {"a": status("ready"), "f": status("failed"), "d": status("dead")}
    group = types.SimpleNamespace(take=None, take_busy=False, cameras=types.SimpleNamespace(
        removed_failed={"r": "dead"}, orchestrator=types.SimpleNamespace(camera_statuses=statuses)))
    manager.camera_groups = {"g": group}
    manager.closed_failures = {"c": ("dead", {"stage": "streaming", "reason": "device removed"})}
    manager.hung_camera_ids.add("h")
    assert manager.held_camera_ids() == {"a", "f", "d", "r", "c", "h"}, "each camera of a group, open ones too"
    assert manager.recording() is False
    statuses["a"].recording_in_progress.value = True
    assert manager.recording() is True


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
    shutdown, before the close of the camera groups, also when the body raises. The set-up of the lifespan is the
    one of test_shutdown.py."""
    import multiprocessing
    from unittest.mock import Mock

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

    assert app.state.global_kill_flag.value

    events.clear()
    app.state.global_kill_flag.value = False
    with pytest.raises(RuntimeError):
        async with app_module.app_lifespan(app):
            raise RuntimeError("the server ends with an error")
    assert events == ["made", "start", "stop", "close of the groups"], "the stop runs in a finally"
    assert app.state.global_kill_flag.value, "the kill flag is set also after an exception"
