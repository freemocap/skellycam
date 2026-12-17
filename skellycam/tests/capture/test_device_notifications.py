"""T-CAP-190 to T-CAP-208 and T-CAP-245 to T-CAP-262: the device notifications of Windows, the rescan of new cameras
only and the hung camera (specs/windows-capture.md 7.6, Q1060, Q1062 and Q1064 of ADR-H6MG, choices of ADR-13D4;
Q1155, Q1156, Q1158 to Q1163 of ADR-BFP7, choices of ADR-K9S3).

The OS boundary is the object `api` of `DeviceNotifier`: the two functions of `cfgmgr32.dll`. The tests give a fake
`api` and call the callback directly, so they run on each OS with the platform read as Windows. The quiet time runs
on a fake event loop with its own clock: no test of the notifier sleeps or reads the wall clock (review R2).
T-CAP-195, T-CAP-202 and T-CAP-208 need the package `media_foundation/` (Windows only, U18). T-CAP-198 registers against the
real `cfgmgr32.dll` with no device event: it opens no camera, so it is safe on a CI runner with no camera.
"""

import asyncio
import ctypes
import logging
import sys
import threading
import time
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

    def fire(self, action: int = ARRIVAL, link: str | None = None, size: int | None = None, tail: str = "") -> int:
        """A notification, as the system thread pool calls the callback. With `link`, the event data holds a
        `CM_NOTIFY_EVENT_DATA` of an interface (7.6 item 3); `size` is the `EventDataSize` given (default: the full
        data); `tail` is more text that lies after that size in memory."""
        if link is None:
            return self.callback(None, None, action, None, 0)
        text = (link + tail + "\0").encode("utf-16-le")
        self.event_data = ctypes.create_string_buffer(bytes(24) + text, 24 + len(text))  # FilterType 0, Reserved 0, GUID
        given = 24 + len((link + "\0").encode("utf-16-le")) if size is None else size
        return self.callback(None, None, action, ctypes.addressof(self.event_data), given)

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
    return notify_module().DeviceNotifier(lambda removed=frozenset(): changes.append((threading.get_ident(), loop.now)),
                                          api=api, debounce_s=QUIET_S)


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
    monkeypatch.setattr(camera_checks, "mark_devices", lambda cameras, **_: cameras)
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



@WINDOWS_ONLY
@pytest.mark.parametrize("when", ["during-a-read", "before-the-start"])
def test_t_cap_340_a_caller_kills_the_detection_child_through_progress(tmp_path, when):
    """T-CAP-340, 7.6 item 16 (certify.md 2.4 [U Q1621]): `progress` of the detection gets the child of `in_child`,
    so a certify run can kill it at the end of the run. A kill during the mode read of B ends the call at once with
    `process-ended` and `hung_camera_id` B. A `kill` flag set before the call ends the child at its start: it reads
    no camera, and the call names none."""
    import importlib

    from skellycam.core.camera.capture.source import CaptureFailure

    detect = importlib.import_module("skellycam.core.camera.capture.media_foundation.detect")
    links = [fake_link(k) for k in range(2)]
    log = tmp_path / "reads.txt"
    backend = FakeDetectionBackend(tuple((f"Camera {k}", links[k], ((1280, 720, 30, 1, "MJPG"),)) for k in range(2)),
                                   hang_link=links[1], read_log=str(log))
    progress, box = ({"kill": True} if when == "before-the-start" else {}), {}

    def call():
        try:
            detect.detect_media_foundation_cameras(backend=backend, known={}, progress=progress)
        except CaptureFailure as failure:
            box["failure"] = failure
    thread = threading.Thread(target=call, daemon=True)
    thread.start()
    if when == "during-a-read":
        deadline = time.monotonic() + 30
        while progress.get("alive") != links[1] and time.monotonic() < deadline:
            time.sleep(0.01)
        assert progress.get("alive") == links[1], progress
        killed_at = time.monotonic()
        progress["child"].kill()
        thread.join(3.0)
        assert not thread.is_alive() and time.monotonic() - killed_at < 3.0, "the call waits for the bounded limit"
        assert (box["failure"].code, box["failure"].hung_camera_id) == ("process-ended", detect.camera_id_of(links[1]))
    else:
        deadline = time.monotonic() + 30
        while "child" not in progress and time.monotonic() < deadline:
            time.sleep(0.01)
        progress["child"].join(3.0)
        assert not progress["child"].is_alive(), "the child runs on after its start"
        thread.join(30)  # a child killed in its bootstrap closes no pipe end: the call ends at its limit (`hung`)
        assert not thread.is_alive()
        assert getattr(box["failure"], "hung_camera_id", None) is None
        assert _reads(log) == [], "the child read a camera"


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


@pytest.mark.capture_timing  # spawned detection children must answer within the 5 s limit; slow under load
@WINDOWS_ONLY
def test_t_cap_344_a_held_camera_that_is_unplugged_and_comes_back_keeps_its_modes(tmp_path, real_path):
    """T-CAP-344, 7.6 item 13 [ADR-9SG6] (the retest of 2026-12-16): a Detect reads each camera; camera 0 is `dead`
    and held; a rescan with camera 0 unplugged does not list it; a rescan after the replug on the same link reads no
    camera, and camera 0 has its stored modes and no `needs_detect`. A camera that is not held is not kept."""
    client, manager, _, use = real_path
    links, backend, log = _four_cameras(tmp_path)
    use(backend)
    first = client.post("/skellycam/camera/detect")
    assert first.status_code == 200, first.text
    ids = [c["camera_id"] for c in first.json()["cameras"]]
    modes = first.json()["cameras"][0]["supported_modes"]
    _reads(log)
    manager.closed_failures = {ids[0]: ("dead", {"stage": "streaming", "code": "device-removed"})}
    use(FakeDetectionBackend(tuple(device for device in backend.devices_and_modes if device[1] not in (links[0], links[1])),
                             read_log=str(log)))
    manager.device_changed()
    unplugged = client.post("/skellycam/camera/detect?new_only=true")
    assert unplugged.status_code == 200, unplugged.text
    assert ids[0] not in {c["camera_id"] for c in unplugged.json()["cameras"]}
    assert set(manager.absent_held) == {ids[0]}, "the held camera is kept, camera 1 (not held) is not"
    use(backend)
    manager.device_changed()
    back = client.post("/skellycam/camera/detect?new_only=true")
    assert back.status_code == 200, back.text
    assert _reads(log) == [links[1]], "only camera 1, which is not held and has no stored row, is read"
    row = {c["camera_id"]: c for c in back.json()["cameras"]}[ids[0]]
    assert row["modes_read"] and not row["needs_detect"] and row["supported_modes"] == modes
    assert manager.absent_held == {}


@pytest.mark.capture_timing  # the hang lasts the bounded limit of 5 s (6.6)
@WINDOWS_ONLY
def test_t_cap_208_the_rescan_path_holds_a_hung_camera(tmp_path, real_path):
    """T-CAP-208, 7.6 item 16 [U Q1155]: through the same real path, a rescan whose mode read of B hangs answers 200
    after one more pass, lists B as hung and holds it; the next rescan reads no camera again, not B."""
    client, manager, detect, use = real_path
    links = [fake_link(k) for k in range(3)]
    log = tmp_path / "reads.txt"
    use(FakeDetectionBackend(tuple((f"Camera {k}", links[k], ((1280, 720, 30, 1, "MJPG"),)) for k in range(3)),
                             hang_link=links[1], read_log=str(log)))
    manager.device_changed()
    first = client.post("/skellycam/camera/detect?new_only=true")
    assert first.status_code == 200, first.text
    hung = detect.camera_id_of(links[1])
    assert manager.hung_camera_ids == {hung}
    row = {c["camera_id"]: c for c in first.json()["cameras"]}[hung]
    assert row["hung"] and row["needs_detect"] and not row["modes_read"]
    _reads(log)
    manager.device_changed()
    answer = client.post("/skellycam/camera/detect?new_only=true")
    assert answer.status_code == 200, answer.text
    assert _reads(log) == [], "the hung camera is not read again, and the others are known"


# ---------------------------------------------------------------------------
# T-CAP-196, T-CAP-197, T-CAP-200, T-CAP-201, T-CAP-203: the endpoint and the live state
# ---------------------------------------------------------------------------

def test_t_cap_196_new_only_passes_the_last_result_and_the_held_cameras(real_router, monkeypatch):
    """T-CAP-196, 7.6 items 6 and 17 [U Q1156]: `POST /camera/detect?new_only=true` gives the last detection result as
    `known` and the held cameras as `hold`; with no flag, no `known`, and `hold` is the hung cameras."""
    client, manager = real_router
    last = {"a1b2": _camera("a1b2", modes_read=True)}
    manager.detected_cameras = last
    manager.closed_failures = {"dead": ("dead", {"stage": "streaming", "reason": "test"})}
    hung = _camera("hung")
    manager.hung_camera_ids.add(hung.camera_id)
    detect = MagicMock(return_value=[hung])  # a list that holds it: no release (7.6 item 18)
    monkeypatch.setattr(router_module(), "detect_available_cameras", detect)
    manager.device_changed()
    assert client.post("/skellycam/camera/detect?new_only=true").status_code == 200
    assert detect.call_args.kwargs.get("known") == last
    assert detect.call_args.kwargs.get("hold") == {"dead", hung.camera_id}
    assert client.post("/skellycam/camera/detect?user_act=true").status_code == 200
    assert detect.call_args.kwargs.get("known") is None and detect.call_args.kwargs.get("hold") == {hung.camera_id}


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


@pytest.mark.alone  # Q1584: a no-trip window of 0.5 s of real time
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


def test_t_cap_207_a_hung_camera_is_held_and_a_detect_skips_it(real_router, monkeypatch):
    """T-CAP-207, 7.6 items 16 and 17 [U Q1155, Q1156]: a rescan in which the mode read of B hangs answers 200 after
    one more pass and holds B; the next two rescans get B in `hold` while the other rows update; a Detect gets B in
    `hold` and lists B as hung; the hold stays."""
    client, manager = real_router
    b = _camera("b")
    calls = []

    def detect(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise _hang(b)
        return _listed(kwargs, _camera("a").model_copy(update={"name": f"A {len(calls)}"}), b)

    monkeypatch.setattr(router_module(), "detect_available_cameras", detect)
    manager.device_changed()
    assert client.post("/skellycam/camera/detect?new_only=true").status_code == 200
    assert b.camera_id in manager.hung_camera_ids
    for n in (3, 4):
        manager.device_changed()
        answer = client.post("/skellycam/camera/detect?new_only=true").json()
        assert b.camera_id in calls[-1]["hold"], "B is not activated again"
        assert answer["cameras"][0]["name"] == f"A {n}", "the other rows update"
        assert answer["cameras"][1]["needs_detect"] and answer["cameras"][1]["hung"]
    answer = client.post("/skellycam/camera/detect?user_act=true")
    assert answer.status_code == 200
    assert b.camera_id in calls[-1]["hold"] and calls[-1].get("known") is None, "a Detect skips the hung camera"
    assert answer.json()["cameras"][1]["hung"] and not answer.json()["cameras"][1]["needs_detect"]
    assert b.camera_id in manager.hung_camera_ids, "a Detect does not release the hold"
    manager.device_changed()
    client.post("/skellycam/camera/detect?new_only=true")
    assert b.camera_id in calls[-1]["hold"]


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
    manager.released_camera_ids.add("e")  # 7.6 item 18 [U Q1161]: a hung camera after a replug stays held
    assert manager.held_camera_ids() == {"a", "f", "d", "r", "c", "h", "e"}, "each camera of a group, open ones too"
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


# ---------------------------------------------------------------------------
# T-CAP-245 to T-CAP-265: the hung camera (7.6 items 3, 12 and 16 to 19; ADR-BFP7, ADR-K9S3)
# ---------------------------------------------------------------------------
# The router endpoint and the manager run on one event loop (the lock binds to it): the async tests call the endpoint
# function and the manager directly. The detection is a stand-in; a group is a stand-in with no camera process.

MANAGER_MODULE = "skellycam.core.camera_group.camera_group_manager"
LIMIT_S = 10.0  # only a hang of the test fails on it
HUNG_TEXT = "Camera {} stopped responding: it stays closed. Unplug it and plug it in again, or restart the app."  # Q1617


def _hang(camera):
    """The failure of a detection whose child hung in the mode read of `camera` (7.6 item 16)."""
    from skellycam.core.camera.capture.source import CaptureFailure

    failure = CaptureFailure("detection", f"the mode list of {camera.path} did not answer in 5 s", hung=True)
    failure.hung_camera_id = camera.camera_id
    return failure


def _listed(kwargs, *cameras):
    """The rows of one pass, as `detect_media_foundation_cameras` gives them: a held camera is not read."""
    rows = []
    for camera in cameras:
        held = camera.camera_id in kwargs.get("hold", ())
        rows.append(camera.model_copy(update={"modes_read": not held,
                                              "needs_detect": held and kwargs.get("known") is not None}))
    return rows


class Detection:
    """A stand-in detection: `script(n, kwargs)` gives the rows of pass n (-1: the device list of the check after a
    failed start) or raises. It records each call, with whether `detect_lock` was held. `gate` (a threading.Event)
    makes the first pass wait until the test sets it."""

    def __init__(self, manager, script, gate=None):
        self.manager, self.script, self.gate = manager, script, gate
        self.calls, self.started = [], threading.Event()

    def passes(self) -> list:
        return [call for call in self.calls if call.get("modes") is not False]

    def __call__(self, **kwargs):
        self.calls.append({**kwargs, "locked": self.manager.detect_lock.locked()})
        if kwargs.get("modes") is False:
            return self.script(-1, kwargs)
        self.started.set()
        if self.gate is not None and len(self.passes()) == 1:
            assert self.gate.wait(LIMIT_S), "the test did not release the detection"
        return self.script(len(self.passes()) - 1, kwargs)


def _status(state="ready"):
    value = lambda v: types.SimpleNamespace(value=v)  # noqa: E731
    return types.SimpleNamespace(state=state, recording_in_progress=value(False), search_requested=value(False),
                                 search_count=value(0), info_dict=lambda: {}, ready=True)


class StandInGroup:
    """A group with no camera process: it records each open (camera, lock held) and can hold or fail an open."""

    @property
    def __class__(self):  # the type checks of the manager (beartype) take it as a `CameraGroup`, as `Mock(spec=...)`
        from skellycam.core.camera_group.camera_group import CameraGroup

        return CameraGroup

    def __init__(self, manager, opened):
        self.id, self.manager, self.opened = "g", manager, opened
        self.configs, self.request_runs, self.take, self.take_busy = {}, False, None, False
        self._closing = False  # as `CameraGroup`: the busy check reads it (camera-requests.md 2.4a item 7)
        self.fall_back_armed, self.request_count = None, 0
        self.cameras = types.SimpleNamespace(orchestrator=types.SimpleNamespace(camera_statuses={}),
                                             removed_statuses={}, removed_failed={}, restore_identities={},
                                             lost_workers=[], camera_workers={}, removed_workers={})
        self.fail_open, self.hold_open = set(), None

    @property
    def camera_ids(self):
        return list(self.configs)

    def adopt_search_results(self):
        pass

    def clear_group_warnings(self):
        pass

    def add_group_warning(self, item):
        pass

    def mode_rate(self, camera_id):
        return None

    async def open(self, configs) -> dict:
        for camera_id in configs:
            self.opened.append((camera_id, self.manager.detect_lock.locked()))
        if self.hold_open is not None:
            assert await asyncio.to_thread(self.hold_open.wait, LIMIT_S), "the test did not release the open"
        for camera_id, config in configs.items():
            self.configs[camera_id] = config
            self.cameras.orchestrator.camera_statuses[camera_id] = _status()
        return {camera_id: {"stage": "open", "reason": "test"} for camera_id in configs if camera_id in self.fail_open}

    async def apply(self, configs, retry):
        return await self.open({camera_id: config for camera_id, config in configs.items()
                                if config.use_this_camera and camera_id not in self.configs}), []

    async def start_recording(self, recording_info, devices):
        from skellycam.core.camera_group.camera_group import REQUEST_RUNS, RequestRefused

        if self.request_runs:  # as `GroupTake._start_recording`
            raise RequestRefused(409, REQUEST_RUNS)
        return []


@pytest.fixture()
def hung_setup(monkeypatch):
    """A real manager behind the endpoint function, a stand-in group factory, and `use(detection)` that gives one
    stand-in detection to each path (the router's name for Detect and the rescan, the manager's name for the apply)."""
    import importlib

    manager = real_manager()
    router = router_module()
    monkeypatch.setattr(router, "get_or_create_camera_group_manager", lambda app: manager)
    monkeypatch.setattr(router, "RETRY_AFTER_S", 0)
    ns = types.SimpleNamespace(manager=manager, opened=[], groups=[], router=router,
                               manager_module=importlib.import_module(MANAGER_MODULE))

    async def create_and_start(configs, extra_spares=0):
        group = StandInGroup(manager, ns.opened)
        group.fail_open = set(ns.fail_open)
        ns.groups.append(group)
        manager.camera_groups[group.id] = group
        return group, await group.open(dict(configs))

    ns.fail_open = set()
    monkeypatch.setattr(manager, "_create_and_start", create_and_start)
    monkeypatch.setattr(manager, "_check_request", lambda *_: ([], True))  # the content checks of 8.3

    def use(detection):
        monkeypatch.setattr(router, "detect_available_cameras", detection)
        monkeypatch.setattr(ns.manager_module, "detect_available_cameras", detection)
        return detection

    ns.use = use
    return ns


async def _detect(ns, new_only=False, user=True):
    """The endpoint function of `POST /camera/detect`: (status, rows by camera_id). `user`: the Detect button
    (`user_act`); False: the automatic Detect of a UI that finds an empty list (7.6 item 17)."""
    from fastapi import HTTPException
    from starlette.requests import Request

    request = Request({"type": "http", "method": "POST", "path": "/camera/detect", "headers": [], "query_string": b"",
                       "scheme": "http", "server": ("test", 80), "root_path": "", "app": None})
    try:
        # the automatic call leaves `user_act` out: the default of the endpoint must be the automatic meaning
        flags = dict(user_act=True) if user else {}
        answer = await ns.router.cameras_detect_endpoint(request, new_only=new_only, **flags)
    except HTTPException as error:
        return error.status_code, {}
    return 200, {camera.camera_id: camera for camera in answer.cameras}


def _config(camera, number):
    from skellycam.core.camera.config.camera_config import CameraConfig

    return CameraConfig(camera_id=camera.camera_id, camera_index=number, use_this_camera=True)


async def _apply(ns, *cameras, retry=()):
    """`create_or_update_camera_group`: (status, warnings)."""
    from skellycam.core.camera.capture.source import CaptureFailure
    from skellycam.core.camera_group.camera_group import RequestRefused

    try:
        _, _, warnings = await ns.manager.create_or_update_camera_group(
            {camera.camera_id: _config(camera, n) for n, camera in enumerate(cameras)}, retry=list(retry))
    except RequestRefused as refused:
        return refused.status_code, []
    except CaptureFailure:  # a second hang: the router answers 500
        return 500, []
    return 200, warnings


async def _group(ns, *cameras):
    """A running stand-in group with these cameras (their modes are in the stored result, so no detection runs)."""
    ns.manager.detected_cameras.update({camera.camera_id: camera.model_copy(update={"modes_read": True})
                                        for camera in cameras})
    status, _ = await _apply(ns, *cameras)
    assert status == 200
    return ns.groups[-1]


async def _record(ns, tmp_path):
    from skellycam.core.camera_group.camera_group import RequestRefused
    from skellycam.core.recorders.videos.recording_info import RecordingInfo

    try:
        await ns.manager.start_recording_all_groups(RecordingInfo(recording_name="t", recording_directory=str(tmp_path)))
    except RequestRefused as refused:
        return refused.status_code
    return 200


async def _until(event):
    assert await asyncio.to_thread(event.wait, LIMIT_S), "the stand-in detection did not start"


def test_t_cap_245_a_hang_in_a_rescan_holds_the_camera_and_answers_200(real_router, monkeypatch):
    """T-CAP-245, 7.6 item 16 [U Q1155]: the first pass hangs on B; one more pass lists A, B held and a new C; the
    answer is 200, so C shows at once, and B is held."""
    client, manager = real_router
    a, b, c = _camera("a"), _camera("b"), _camera("c")
    manager.detected_cameras = {a.camera_id: a.model_copy(update={"modes_read": True})}
    calls = []

    def detect(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise _hang(b)
        return _listed(kwargs, a, b, c)

    monkeypatch.setattr(router_module(), "detect_available_cameras", detect)
    manager.device_changed()
    answer = client.post("/skellycam/camera/detect?new_only=true")
    assert answer.status_code == 200, answer.text
    assert len(calls) == 2 and b.camera_id in calls[1]["hold"]
    rows = {row["camera_id"]: row for row in answer.json()["cameras"]}
    assert list(rows) == [a.camera_id, b.camera_id, c.camera_id]
    assert rows[b.camera_id]["hung"] and rows[b.camera_id]["needs_detect"] and not rows[b.camera_id]["modes_read"]
    assert rows[c.camera_id]["modes_read"] and not rows[c.camera_id]["hung"]
    assert manager.hung_camera_ids == {b.camera_id}
    assert manager.detected_changes == manager.device_changes
    assert set(manager.detected_cameras) == set(rows)


def test_t_cap_246_the_passes_of_one_request_are_bounded(real_router, monkeypatch):
    """T-CAP-246, 7.6 items 14 and 16 [K9S3 2]: two hangs give 500 after exactly two passes; a hang, then a failed
    read, then its retry give 200 after exactly three passes."""
    client, manager = real_router
    monkeypatch.setattr(router_module(), "RETRY_AFTER_S", 0)
    b, c, d = _camera("b"), _camera("c"), _camera("d")
    calls = []

    def two_hangs(**kwargs):
        calls.append(kwargs)
        if len(calls) > 2:  # a third pass: no loop, the answer is wrong
            return []
        raise _hang(b if len(calls) == 1 else c)

    monkeypatch.setattr(router_module(), "detect_available_cameras", two_hangs)
    manager.device_changed()
    before = manager.detected_changes
    assert client.post("/skellycam/camera/detect?new_only=true").status_code == 500
    assert len(calls) == 2 and manager.hung_camera_ids == {b.camera_id, c.camera_id}
    assert manager.detected_changes == before and manager.detected_cameras == {}

    calls.clear()
    manager.hung_camera_ids.clear()

    def hang_then_retry(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise _hang(b)
        if len(calls) == 2:
            return _listed(kwargs, b) + [d.model_copy(update={"needs_detect": True})]
        return _listed(kwargs, b, d)

    monkeypatch.setattr(router_module(), "detect_available_cameras", hang_then_retry)
    manager.device_changed()
    answer = client.post("/skellycam/camera/detect?new_only=true")
    assert answer.status_code == 200, answer.text
    assert len(calls) == 3 and all(b.camera_id in call["hold"] for call in calls[1:])
    assert {row["camera_id"]: row["modes_read"] for row in answer.json()["cameras"]}[d.camera_id]


def test_t_cap_247_a_detect_skips_a_hung_camera_and_holds_a_first_hang(real_router, monkeypatch):
    """T-CAP-247, 7.6 items 16 and 17 [U Q1156, Q1163]: a Detect does not read a hung camera and answers 200; a first
    hang in a Detect holds that camera after one more pass."""
    client, manager = real_router
    a, b, c = _camera("a"), _camera("b"), _camera("c")
    manager.hung_camera_ids.add(b.camera_id)
    calls = []
    monkeypatch.setattr(router_module(), "detect_available_cameras",
                        lambda **kwargs: calls.append(kwargs) or _listed(kwargs, a, b, c))
    answer = client.post("/skellycam/camera/detect?user_act=true")
    assert answer.status_code == 200
    assert len(calls) == 1 and calls[0]["hold"] == {b.camera_id} and calls[0].get("known") is None
    rows = {row["camera_id"]: row for row in answer.json()["cameras"]}
    assert rows[b.camera_id]["hung"] and not rows[b.camera_id]["needs_detect"] and not rows[b.camera_id]["modes_read"]
    assert rows[a.camera_id]["modes_read"] and rows[c.camera_id]["modes_read"]
    assert manager.hung_camera_ids == {b.camera_id}

    calls.clear()

    def first_hang(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise _hang(c)
        return _listed(kwargs, a, b, c)

    monkeypatch.setattr(router_module(), "detect_available_cameras", first_hang)
    answer = client.post("/skellycam/camera/detect?user_act=true")
    assert answer.status_code == 200
    rows = {row["camera_id"]: row for row in answer.json()["cameras"]}
    assert rows[c.camera_id]["hung"] and not rows[c.camera_id]["needs_detect"]
    assert manager.hung_camera_ids == {b.camera_id, c.camera_id}


@pytest.mark.capture_timing  # the hang lasts the bounded limit of 5 s (6.6)
@WINDOWS_ONLY
def test_t_cap_248_a_hung_camera_gets_one_mode_read_in_a_server_run(tmp_path, real_path):
    """T-CAP-248, 7.6 items 16 to 18 [U Q1155, Q1156, Q1161]: through the real path to the child, B hangs once; no
    later rescan or Detect reads it, also after a removal and an arrival."""
    client, manager, detect, use = real_path
    links = [fake_link(k) for k in range(3)]
    log = tmp_path / "reads.txt"
    use(FakeDetectionBackend(tuple((f"Camera {k}", links[k], ((1280, 720, 30, 1, "MJPG"),)) for k in range(3)),
                             hang_link=links[1], read_log=str(log)))
    hung = detect.camera_id_of(links[1])
    answers = []
    manager.device_changed()
    answers.append(client.post("/skellycam/camera/detect?new_only=true"))
    manager.device_changed()
    answers.append(client.post("/skellycam/camera/detect?new_only=true"))
    answers += [client.post("/skellycam/camera/detect"), client.post("/skellycam/camera/detect")]
    for answer in answers:
        assert answer.status_code == 200, answer.text
        assert {c["camera_id"]: c["hung"] for c in answer.json()["cameras"]}[hung]
    manager.device_changed(frozenset({links[1].lower()}))  # the removal
    assert hung in manager.released_camera_ids and hung not in manager.hung_camera_ids
    answers = [client.post("/skellycam/camera/detect?new_only=true")]
    manager.device_changed()  # the arrival
    answers.append(client.post("/skellycam/camera/detect?new_only=true"))
    for answer in answers:
        row = {c["camera_id"]: c for c in answer.json()["cameras"]}[hung]
        assert not row["hung"] and row["needs_detect"] and not row["modes_read"]
    assert log.read_text(encoding="utf-8").splitlines().count(links[1]) == 1, "one mode read of B in the run"


def test_t_cap_249_a_removal_link_makes_a_hung_camera_eligible(windows, loop):
    """T-CAP-249, 7.6 items 3, 4, 5 and 18 [K9S3 3]: the removal link of B moves B to `released_camera_ids`; an
    arrival, another link, no data and two short sizes release nothing and still count; a burst keeps the link."""
    manager = real_manager()
    link = r"\\?\USB#VID_046D&PID_085E&MI_00#7&1&0&0000#{E5323777-F976-4F5B-9B55-B94699C46E44}\GLOBAL"
    b = _camera(link.lower())
    api, seen = FakeCfgmgr32(), []

    def on_change(removed=frozenset()):
        seen.append(removed)
        manager.device_changed(removed)

    notifier = notify_module().DeviceNotifier(on_change, api=api, debounce_s=QUIET_S)
    assert notifier.start()

    def fire(*args, **kwargs):
        assert api.fire(*args, **kwargs) == 0
        loop.advance(QUIET_S)

    for case in ((ARRIVAL, link), (REMOVAL, link.replace("0000", "0001")), (REMOVAL, None)):
        manager.hung_camera_ids = {b.camera_id}
        fire(*case)
        assert manager.hung_camera_ids == {b.camera_id} and not manager.released_camera_ids, case
    fire(REMOVAL, link, size=25)
    fire(REMOVAL, link, size=24 + 2 * (len(link) - 5), tail="")  # the size cuts the link before its null
    assert seen[-2:] == [frozenset(), frozenset()], "a short size gives no link"
    assert manager.hung_camera_ids == {b.camera_id} and not manager.released_camera_ids
    assert manager.device_changes == 5, "each notification still counts"
    api.fire(REMOVAL, link)
    loop.advance(0.02)
    api.fire(ARRIVAL, link)
    loop.advance(QUIET_S)
    assert seen[-1] == frozenset({link.lower()}), "one change for the burst, with the removal link in lower case"
    assert manager.released_camera_ids == {b.camera_id} and not manager.hung_camera_ids
    assert manager.device_changes == 6
    notifier.stop()


async def test_t_cap_250_only_an_unplug_releases_and_a_release_reads_nothing(hung_setup):
    """T-CAP-250, 7.6 item 18 [U Q1156, Q1161] [K9S3 3]: lists that hold B, a failed detection and the device list
    of a failed start release nothing; a list without B moves B to `released_camera_ids`; then no rescan reads B, and a
    Detect does."""
    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    present = {"b": True, "fail": False}

    def script(n, kwargs):
        if n == -1:
            return [a]  # the device list of the check after a failed start: no B
        if present["fail"]:
            raise RuntimeError("the detection child ended")
        return _listed(kwargs, a, b) if present["b"] else _listed(kwargs, a)

    detection = ns.use(Detection(ns.manager, script))
    ns.fail_open = {a.camera_id}
    await _group(ns, a)  # its open fails: the check after a failed start lists the devices (`modes=False`)
    assert any(call.get("modes") is False for call in detection.calls), "the check after a failed start ran"
    ns.manager.camera_groups.clear()
    ns.manager.hung_camera_ids.add(b.camera_id)
    await _group(ns, a)
    assert any(call.get("modes") is False for call in detection.calls[-1:]), "the device list without B ran"
    ns.manager.camera_groups.clear()
    ns.manager.device_changed()
    assert (await _detect(ns, new_only=True))[0] == 200
    assert (await _detect(ns))[0] == 200
    present["fail"] = True
    ns.manager.device_changed()
    assert (await _detect(ns, new_only=True))[0] == 500
    present["fail"] = False
    assert ns.manager.hung_camera_ids == {b.camera_id} and not ns.manager.released_camera_ids
    present["b"] = False
    ns.manager.device_changed()
    assert (await _detect(ns, new_only=True))[0] == 200
    assert ns.manager.released_camera_ids == {b.camera_id} and not ns.manager.hung_camera_ids
    present["b"] = True
    ns.manager.device_changed()
    status, rows = await _detect(ns, new_only=True)
    assert status == 200 and b.camera_id in detection.calls[-1]["hold"]
    assert rows[b.camera_id].needs_detect and not rows[b.camera_id].hung and not rows[b.camera_id].modes_read
    status, rows = await _detect(ns)
    assert b.camera_id not in detection.calls[-1]["hold"] and rows[b.camera_id].modes_read
    assert not ns.manager.released_camera_ids


async def test_t_cap_251_the_apply_detection_takes_the_lock_and_the_hold(hung_setup):
    """T-CAP-251, 7.6 items 12, 16 and 19 [U Q1158] [K9S3 4, 7]: the detection of an apply runs under the lock with
    the stored result as `known` and the held cameras as `hold`; the opens see the lock free; a hang there holds the
    camera after one more pass and the apply goes on."""
    ns = hung_setup
    a, b, n, r = _camera("a"), _camera("b"), _camera("n"), _camera("r")
    hang = {"on": False}

    def script(k, kwargs):
        if hang["on"] and k == 0:
            raise _hang(b)
        return _listed(kwargs, a, b, n, r)

    detection = ns.use(Detection(ns.manager, script))
    group = await _group(ns, a)
    ns.manager.released_camera_ids.add(r.camera_id)
    held_before = ns.manager.held_camera_ids()
    stored = ns.manager.detected_cameras
    changes = ns.manager.detected_changes
    assert (await _apply(ns, a, n))[0] == 200
    call = detection.passes()[-1]
    assert call["locked"] and call["known"] is stored and call["hold"] == held_before
    assert r.camera_id in call["hold"]
    assert ns.opened and all(not locked for _, locked in ns.opened), "no open while the lock is held"
    assert n.camera_id in ns.manager.detected_cameras and ns.manager.detected_changes == changes
    assert not ns.manager.detect_lock.locked()

    hang["on"] = True
    detection.calls.clear()
    ns.manager.detected_cameras.pop(n.camera_id)
    group.configs.pop(n.camera_id)
    assert (await _apply(ns, a, n))[0] == 200
    assert len(detection.passes()) == 2 and b.camera_id in detection.passes()[1]["hold"]
    assert b.camera_id in ns.manager.hung_camera_ids
    assert ns.manager.detected_cameras[b.camera_id].needs_detect


async def test_t_cap_252_an_apply_never_opens_a_hung_camera(hung_setup):
    """T-CAP-252, 7.6 items 18 and 19 [U Q1160, Q1161] [K9S3 5]: a hung camera is not opened by an apply, also with
    `retry_camera_ids`; the answer warns `camera_hung`. An apply with no group that selects only the hung camera
    selects no camera: 422. After a release, a tick opens it and it leaves the set."""
    from skellycam.core.camera_group.camera_group_manager import CameraGroupManager

    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, b)))
    ns.manager.detected_cameras = {c.camera_id: c.model_copy(update={"modes_read": True}) for c in (a, b)}
    ns.manager.hung_camera_ids.add(b.camera_id)
    from skellycam.core.camera_group.camera_group import RequestRefused

    stub, ns.manager._check_request = ns.manager._check_request, CameraGroupManager._check_request.__get__(ns.manager)
    unread = ns.manager.detected_cameras[b.camera_id]  # unread modes: the real check would let B open
    ns.manager.detected_cameras[b.camera_id] = unread.model_copy(update={"modes_read": False})
    with pytest.raises(RequestRefused) as refused:
        await ns.manager.create_or_update_camera_group({b.camera_id: _config(b, 0)})
    assert (refused.value.status_code, refused.value.detail) == (422, "The request selects no camera")
    assert ns.opened == [] and not ns.manager.camera_groups and not ns.manager.creating
    ns.manager._check_request, ns.manager.detected_cameras[b.camera_id] = stub, unread
    for retry in ((), (), (b.camera_id,)):  # no group, then the group, then "Update Cameras"
        status, warnings = await _apply(ns, a, b, retry=retry)
        hung = [w for w in warnings if w["kind"] == "camera_hung"]
        assert status == 200 and [w["camera_ids"] for w in hung] == [[b.camera_id]], retry
        assert hung[0]["text"] == HUNG_TEXT.format(b.camera_id)
    assert b.camera_id not in dict(ns.opened) and a.camera_id in dict(ns.opened)
    ns.manager.hung_camera_ids.clear()
    ns.manager.released_camera_ids.add(b.camera_id)
    status, warnings = await _apply(ns, a, b)
    assert status == 200 and b.camera_id in dict(ns.opened) and not ns.manager.released_camera_ids


async def test_t_cap_338_hold_hung_holds_a_camera_until_an_unplug(hung_setup):
    """T-CAP-338, 7.6 items 18 and 19, host-api.md 6b [U Q1604, Q1617]: `hold_hung` puts A into the set object that the
    groups hold and takes it out of `released_camera_ids`. An apply does not open A and warns `camera_hung` with the
    text of item 19; B opens. A Detect while A is unplugged releases A, with no `device_changed` (a host can send
    none); the next apply opens A."""
    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    listed = [a, b]
    ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, *listed)))
    ns.manager.detected_cameras = {c.camera_id: c.model_copy(update={"modes_read": True}) for c in (a, b)}
    held = ns.manager.hung_camera_ids
    ns.manager.released_camera_ids.add(a.camera_id)
    ns.manager.hold_hung({a.camera_id})
    assert ns.manager.hung_camera_ids is held and a.camera_id in held
    assert a.camera_id not in ns.manager.released_camera_ids
    status, warnings = await _apply(ns, a, b)
    hung = [w for w in warnings if w["kind"] == "camera_hung"]
    assert status == 200 and [w["camera_ids"] for w in hung] == [[a.camera_id]]
    assert hung[0]["text"] == HUNG_TEXT.format(a.camera_id)
    assert a.camera_id not in dict(ns.opened) and b.camera_id in dict(ns.opened)
    listed.remove(a)  # unplugged
    assert (await _detect(ns))[0] == 200
    assert a.camera_id in ns.manager.released_camera_ids and a.camera_id not in held
    assert ns.manager.device_changes == 0
    listed.append(a)  # plugged in again
    status, _ = await _apply(ns, a, b)
    assert status == 200 and a.camera_id in dict(ns.opened)


async def test_t_cap_253_no_deadlock_on_the_detection_lock(hung_setup):
    """T-CAP-253, 7.6 item 12 [U Q1158] [K9S3 7] [31CX 6]: an apply and a rescan, a rescan and an apply detection, a Detect
    and a rescan, a Detect and an apply each wait only for the other's detection; an apply that waited needs no
    detection of its own; a rescan does not wait for an open."""
    ns = hung_setup
    a, n = _camera("a"), _camera("n")
    rescan = lambda: _detect(ns, new_only=True)  # noqa: E731
    detect = lambda: _detect(ns)  # noqa: E731
    apply = lambda: _apply(ns, a, n)  # noqa: E731

    def fresh():
        gate = threading.Event()
        detection = ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, n), gate=gate))
        ns.manager.detected_cameras.pop(n.camera_id, None)
        for group in ns.groups:
            group.configs.pop(n.camera_id, None)
        ns.manager.device_changed()
        ns.opened.clear()
        return gate, detection

    await _group(ns, a)
    for first, second in ((rescan, apply), (apply, rescan), (detect, rescan), (detect, apply), (apply, detect)):
        gate, detection = fresh()
        one = asyncio.create_task(first())
        await _until(detection.started)
        ns.manager.device_changed()  # a Detect covers the change of its start: the rescan has a new one
        two = asyncio.create_task(second())
        await asyncio.sleep(0.05)
        waited = not two.done()
        gate.set()
        results = await asyncio.wait_for(asyncio.gather(one, two), LIMIT_S)
        assert waited, (first, second)
        assert [result[0] for result in results] == [200, 200], results
        # an apply that waited checks the stored result under the lock: it uses the detection it waited for [31CX 6]
        assert len(detection.passes()) == (1 if second is apply else 2), "one detection at a time"
        assert not any(call["locked"] is False for call in detection.passes())
        assert not ns.manager.detect_lock.locked()

    gate, detection = fresh()  # a rescan while an apply waits in an open: no wait for the open
    gate.set()
    ns.groups[-1].hold_open = threading.Event()
    applying = asyncio.create_task(apply())
    for _ in range(500):
        if n.camera_id in dict(ns.opened) and ns.groups[-1].configs.get(n.camera_id) is None:
            break
        await asyncio.sleep(0.01)
    ns.manager.device_changed()
    status, _ = await asyncio.wait_for(rescan(), LIMIT_S)
    assert status == 200 and not applying.done(), "the rescan answers while the open is held"
    ns.groups[-1].hold_open.set()
    assert (await asyncio.wait_for(applying, LIMIT_S))[0] == 200


async def test_t_cap_254_no_mode_read_during_a_take_and_no_take_waits(hung_setup, tmp_path, monkeypatch):
    from skellycam.core.camera_group.camera_group import RequestRefused

    """T-CAP-254, 7.6 items 12, 15 and 19 [U Q1162] [K9S3 6, 7]: a take start does not wait for a detection; a rescan
    that waited for the lock while a take started gets 409; an apply during a take gets 409 before its detection; a
    take start while an apply waits for the lock gets 409 at once."""
    ns = hung_setup
    a = _camera("a")
    gate = threading.Event()
    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, _camera("m"), _camera("p")),
                                 gate=gate))
    group = await _group(ns, a)

    ns.manager.device_changed()  # (a)
    rescan = asyncio.create_task(_detect(ns, new_only=True))
    await _until(detection.started)
    assert await asyncio.wait_for(_record(ns, tmp_path), LIMIT_S) == 200, "the start does not wait for the detection"
    gate.set()
    assert (await asyncio.wait_for(rescan, LIMIT_S))[0] == 200

    gate.clear()  # (b)
    detection.calls.clear()
    detection.started.clear()
    taking = {"on": False}
    monkeypatch.setattr(ns.manager, "recording", lambda: taking["on"])
    detecting = asyncio.create_task(_detect(ns))
    await _until(detection.started)
    ns.manager.device_changed()
    waiting = asyncio.create_task(_detect(ns, new_only=True))
    await asyncio.sleep(0.05)
    taking["on"] = True
    gate.set()
    assert (await asyncio.wait_for(detecting, LIMIT_S))[0] == 200
    assert (await asyncio.wait_for(waiting, LIMIT_S))[0] == 409
    assert len(detection.passes()) == 1
    taking["on"] = False

    detection.calls.clear()  # (c)
    group.take_busy = True  # a take runs: the manager reads only `take_busy` (D36)
    assert (await _apply(ns, a, _camera("m")))[0] == 409
    assert detection.calls == []
    group.take_busy = False
    status = group.cameras.orchestrator.camera_statuses[a.camera_id]
    status.recording_in_progress.value = True  # a camera records with no take object (D36)
    with pytest.raises(RequestRefused) as refused:
        await ns.manager.create_or_update_camera_group({c.camera_id: _config(c, k) for k, c in enumerate((a, _camera("m")))})
    assert refused.value.status_code == 409 and refused.value.detail.endswith(f"recording cameras: {a.camera_id}")
    assert detection.calls == [] and not group.request_runs
    status.recording_in_progress.value = False

    gate.clear()  # (d)
    detection.calls.clear()
    detection.started.clear()
    detecting = asyncio.create_task(_detect(ns))
    await _until(detection.started)
    applying = asyncio.create_task(_apply(ns, a, _camera("q")))  # q is in no stored result: its apply detects
    await asyncio.sleep(0.05)
    assert not applying.done()
    assert await asyncio.wait_for(_record(ns, tmp_path), 1.0) == 409, "request_runs is set before the wait"
    gate.set()
    assert (await asyncio.wait_for(detecting, LIMIT_S))[0] == 200
    assert (await asyncio.wait_for(applying, LIMIT_S))[0] == 200


async def test_t_cap_255_a_camera_that_hangs_in_the_apply_detection_is_not_opened(hung_setup):
    """T-CAP-255, 7.6 items 16 and 19 [U Q1160] [K9S3 4, 5]."""
    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, b)))
    await _group(ns, a)

    def script(k, kwargs):
        if k == 0:
            raise _hang(b)
        return _listed(kwargs, a, b)

    detection.script = script
    status, warnings = await _apply(ns, a, b)
    assert status == 200 and [w["camera_ids"] for w in warnings if w["kind"] == "camera_hung"] == [[b.camera_id]]
    assert b.camera_id not in dict(ns.opened) and b.camera_id in ns.manager.hung_camera_ids


async def test_t_cap_256_a_hang_that_drops_the_camera_off_gives_no_automatic_read(hung_setup):
    """T-CAP-256, 7.6 items 16 and 18 [U Q1161] [K9S3 3]: B hangs and drops off USB; the list of the next pass has no
    B; when B comes back, no rescan reads it; a Detect does."""
    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    state = {"b": True}

    def script(k, kwargs):
        if k == 0:
            state["b"] = False  # the hang knocks B off USB
            raise _hang(b)
        return _listed(kwargs, a, b) if state["b"] else _listed(kwargs, a)

    detection = ns.use(Detection(ns.manager, script))
    ns.manager.device_changed()
    assert (await _detect(ns, new_only=True))[0] == 200
    assert ns.manager.released_camera_ids == {b.camera_id} and not ns.manager.hung_camera_ids
    state["b"] = True
    for _ in range(2):
        ns.manager.device_changed()
        status, rows = await _detect(ns, new_only=True)
        assert status == 200 and b.camera_id in detection.calls[-1]["hold"]
        assert rows[b.camera_id].needs_detect and not rows[b.camera_id].hung
    status, rows = await _detect(ns)
    assert b.camera_id not in detection.calls[-1]["hold"] and rows[b.camera_id].modes_read


async def test_t_cap_257_a_removal_during_the_hang_releases_nothing(hung_setup):
    """T-CAP-257, 7.6 item 18 [K9S3 3]: the removal of B comes while the pass that hangs on B still runs."""
    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    gate = threading.Event()

    def script(k, kwargs):
        if k == 0:
            raise _hang(b)
        return _listed(kwargs, a, b)

    detection = ns.use(Detection(ns.manager, script, gate=gate))
    ns.manager.device_changed()
    rescan = asyncio.create_task(_detect(ns, new_only=True))
    await _until(detection.started)
    ns.manager.device_changed(frozenset({b.path.lower()}))
    gate.set()
    assert (await asyncio.wait_for(rescan, LIMIT_S))[0] == 200
    assert ns.manager.hung_camera_ids == {b.camera_id} and not ns.manager.released_camera_ids
    ns.manager.device_changed()
    status, rows = await _detect(ns, new_only=True)
    assert b.camera_id in detection.calls[-1]["hold"] and rows[b.camera_id].hung


async def test_t_cap_258_a_close_while_the_apply_waits_ends_it(hung_setup):
    """T-CAP-258, 7.6 item 19 [K9S3 6]: a close of all groups while an apply waits for the lock: 409 and no open."""
    ns = hung_setup
    a, n = _camera("a"), _camera("n")
    for with_group in (True, False):
        gate = threading.Event()
        ns.manager.camera_groups.clear()
        ns.manager.detected_cameras.clear()
        if with_group:
            ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, n)))
            await _group(ns, a)
        detection = ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, n), gate=gate))
        ns.opened.clear()
        ns.manager.device_changed()
        rescan = asyncio.create_task(_detect(ns, new_only=True))
        await _until(detection.started)
        applying = asyncio.create_task(_apply(ns, a, n))
        await asyncio.sleep(0.05)
        ns.manager.closes += 1  # what `close_all_camera_groups` counts
        ns.manager.camera_groups.clear()
        gate.set()
        await asyncio.wait_for(rescan, LIMIT_S)
        assert (await asyncio.wait_for(applying, LIMIT_S))[0] == 409, with_group
        assert ns.opened == [], with_group
        assert not ns.manager.creating and not any(group.request_runs for group in ns.groups)


async def test_t_cap_259_a_released_camera_that_hangs_again_is_hung(hung_setup):
    """T-CAP-259, 7.6 items 16 to 18 [U Q1161, Q1163] [K9S3 3]: a released camera that hangs in a Detect is hung
    again; a released camera whose open fails leaves the set."""
    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    ns.manager.released_camera_ids.add(b.camera_id)

    def script(k, kwargs):
        if k == 0:
            raise _hang(b)
        return _listed(kwargs, a, b)

    detection = ns.use(Detection(ns.manager, script))
    status, rows = await _detect(ns)
    assert status == 200 and rows[b.camera_id].hung
    assert ns.manager.hung_camera_ids == {b.camera_id} and not ns.manager.released_camera_ids
    ns.manager.device_changed()
    status, rows = await _detect(ns, new_only=True)
    assert b.camera_id in detection.calls[-1]["hold"] and rows[b.camera_id].hung

    ns.manager.hung_camera_ids.clear()
    ns.manager.released_camera_ids.add(b.camera_id)
    ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, b)))
    group = await _group(ns, a)
    group.fail_open = {b.camera_id}
    await _apply(ns, a, b)
    assert b.camera_id in dict(ns.opened), "the apply attempted to open it"
    assert not ns.manager.released_camera_ids, "a failed open also leaves the set"


async def test_t_cap_260_each_exit_of_an_apply_clears_its_flag(hung_setup, tmp_path):
    """T-CAP-260, 7.6 item 19 [K9S3 6]: a cancelled wait, a second hang (500) with and without a group, and a plain
    apply: `request_runs` and `creating` are clear afterwards, and a record start succeeds."""
    ns = hung_setup
    a, n = _camera("a"), _camera("n")
    ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, n)))
    group = await _group(ns, a)

    async with ns.manager.detect_lock:  # (a) the wait of the apply is cancelled
        applying = asyncio.create_task(_apply(ns, a, n))
        await asyncio.sleep(0.05)
        assert not applying.done() and group.request_runs
        applying.cancel()
        with pytest.raises(asyncio.CancelledError):
            await applying
    assert not group.request_runs and not ns.manager.creating
    assert await _record(ns, tmp_path) == 200

    calls = []

    def two_hangs(**kwargs):
        calls.append(kwargs)
        if len(calls) > 2:  # a third pass: no loop, the answer is wrong
            return []
        raise _hang(_camera(f"h{len(calls)}"))

    ns.use(two_hangs)  # (c) with the group
    assert (await _apply(ns, a, n))[0] == 500 and len(calls) == 2
    assert not group.request_runs and await _record(ns, tmp_path) == 200
    ns.manager.camera_groups.clear()  # (b) with no group
    calls.clear()
    assert (await _apply(ns, n))[0] == 500 and len(calls) == 2
    assert not ns.manager.creating

    ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, n)))  # (d) a plain apply to the group
    group = await _group(ns, a)
    assert (await _apply(ns, a))[0] == 200, "the flag of the request does not refuse it"
    assert not group.request_runs and await _record(ns, tmp_path) == 200


async def test_t_cap_261_an_automatic_detect_holds_each_held_camera(hung_setup):
    """T-CAP-261, 7.6 items 13, 17 and 18 [U Q1161] [31CX 1] (review finding 1): a Detect with no `user_act` (the
    effect of a UI that finds an empty list) holds each held camera, with the stored rows of the held cameras as
    `known`; a released camera stays released. The Detect of the user holds only the hung cameras and reads it."""
    ns = hung_setup
    a, b, f, n, r = (_camera(name) for name in "abfnr")
    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _listed(kwargs, a, b, f, n, r)))
    await _group(ns, a)
    ns.manager.detected_cameras.update({c.camera_id: c.model_copy(update={"modes_read": True}) for c in (f, r)})
    ns.manager.closed_failures = {f.camera_id: ("dead", {"stage": "streaming", "reason": "test"})}
    ns.manager.hung_camera_ids.add(b.camera_id)
    ns.manager.released_camera_ids.add(r.camera_id)
    held = {a.camera_id, b.camera_id, f.camera_id, r.camera_id}
    status, rows = await _detect(ns, user=False)
    call = detection.passes()[-1]
    assert status == 200 and call["hold"] == held, "the default is the automatic Detect"
    assert set(call["known"]) == {a.camera_id, f.camera_id, r.camera_id}, "the stored rows of the held cameras only"
    assert rows[n.camera_id].modes_read and not rows[r.camera_id].modes_read and rows[b.camera_id].hung
    assert ns.manager.released_camera_ids == {r.camera_id}, "no automatic read of a released camera"
    status, rows = await _detect(ns, user=True)
    call = detection.passes()[-1]
    assert status == 200 and call["hold"] == {a.camera_id, b.camera_id}, "the hung camera and the open camera [U Q1165]"
    assert set(call["known"]) == {a.camera_id}
    assert rows[r.camera_id].modes_read and not ns.manager.released_camera_ids


async def test_t_cap_262_a_cancelled_rescan_keeps_the_hang(hung_setup):
    """T-CAP-262, 7.6 item 16 (review finding 4): a rescan that is cancelled while its detection thread runs; the
    thread then raises a hang of B. B goes into `hung_camera_ids`, and the next rescan holds it."""
    ns = hung_setup
    a, b = _camera("a"), _camera("b")
    gate = threading.Event()

    def script(k, kwargs):
        if k == 0:
            raise _hang(b)
        return _listed(kwargs, a, b)

    detection = ns.use(Detection(ns.manager, script, gate=gate))
    ns.manager.device_changed()
    rescan = asyncio.create_task(_detect(ns, new_only=True))
    await _until(detection.started)
    rescan.cancel()
    with pytest.raises(asyncio.CancelledError):
        await rescan
    gate.set()
    for _ in range(500):
        if ns.manager.hung_camera_ids:
            break
        await asyncio.sleep(0.01)
    assert ns.manager.hung_camera_ids == {b.camera_id}, "the hang of the cancelled request is kept"
    ns.manager.device_changed()
    status, rows = await _detect(ns, new_only=True)
    assert status == 200 and b.camera_id in detection.passes()[-1]["hold"] and rows[b.camera_id].hung


def _kept(kwargs, *cameras):
    """As `_listed`, and as the backend: a camera of `known` whose modes were read keeps that row (a copy)."""
    known = kwargs.get("known") or {}
    return [known[camera.camera_id].model_copy() if camera.camera_id in known and known[camera.camera_id].modes_read
            else row for camera, row in zip(cameras, _listed(kwargs, *cameras))]


async def test_t_cap_263_no_detection_reads_an_open_camera(hung_setup):
    """T-CAP-263, 7.6 items 13, 17 and 19 [U Q1165] [31CX 6]: each detection holds each camera that is open in a
    group and passes its stored row. A camera of a group that is `failed` or `dead` is not open: a Detect of the user
    reads it (13D4 13). An open camera with no stored modes is not read: its row has `modes_read` and `needs_detect`
    false. The row of an open camera after a Detect is its stored row."""
    ns = hung_setup
    a, o, f, d, b, n = (_camera(name) for name in "aofdbn")
    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _kept(kwargs, a, o, f, d, b, n)))
    group = await _group(ns, a, o, f, d)
    statuses = group.cameras.orchestrator.camera_statuses
    statuses[f.camera_id].state, statuses[d.camera_id].state = "failed", "dead"
    stored = ns.manager.detected_cameras
    stored[a.camera_id] = stored[a.camera_id].model_copy(update={"usb_link": "USB 3"})  # a mark of the stored row
    stored[o.camera_id] = stored[o.camera_id].model_copy(update={"modes_read": False, "needs_detect": True})
    stored_a = stored[a.camera_id].model_dump()
    ns.manager.hung_camera_ids.add(b.camera_id)
    status, rows = await _detect(ns, user=True)
    call = detection.passes()[-1]
    assert status == 200 and call["hold"] == {a.camera_id, o.camera_id, b.camera_id}, call["hold"]
    assert set(call["known"]) == {a.camera_id, o.camera_id}, "the stored rows of the open cameras"
    assert rows[a.camera_id].model_dump() == stored_a, "the row of an open camera is unchanged"
    assert (rows[o.camera_id].modes_read, rows[o.camera_id].needs_detect, rows[o.camera_id].hung) == (False,) * 3
    assert all(rows[c.camera_id].modes_read for c in (f, d, n)), "a failed or dead camera of a group is read"
    assert rows[b.camera_id].hung and not rows[b.camera_id].modes_read
    for name, run in (("automatic", lambda: _detect(ns, user=False)), ("rescan", lambda: _detect(ns, new_only=True))):
        ns.manager.device_changed()
        status, rows = await run()
        assert status == 200 and {a.camera_id, o.camera_id} <= detection.passes()[-1]["hold"], name
        assert rows[a.camera_id].model_dump() == stored_a, name
    ns.manager.detected_cameras.pop(n.camera_id)
    assert (await _apply(ns, a, n))[0] == 200
    assert {a.camera_id, o.camera_id} <= detection.passes()[-1]["hold"], "the detection of an apply"


async def test_t_cap_264_an_open_or_a_close_during_a_detect(hung_setup):
    """T-CAP-264, 7.6 items 12 and 17 [U Q1166] [31CX 6]: an apply takes the lock also with no detection, so no
    camera opens while a detection runs; the hold of a pass is the state at its start; a camera that an apply opens
    is held from then until the apply ends; a camera that closes during a pass keeps its stored row in that pass."""
    ns = hung_setup
    a, m, p = _camera("a"), _camera("m"), _camera("p")
    gate = threading.Event()
    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _kept(kwargs, a, m, p), gate=gate))
    group = await _group(ns, a)
    ns.manager.detected_cameras.update({c.camera_id: c.model_copy(update={"modes_read": True}) for c in (m, p)})
    ns.opened.clear()
    detecting = asyncio.create_task(_detect(ns))
    await _until(detection.started)
    applying = asyncio.create_task(_apply(ns, a, m))
    await asyncio.sleep(0.05)
    assert not ns.opened and not applying.done(), "no open while a detection runs"
    gate.set()
    status, rows = await asyncio.wait_for(detecting, LIMIT_S)
    assert status == 200 and detection.passes()[0]["hold"] == {a.camera_id}, "the state at the start of the pass"
    assert (await asyncio.wait_for(applying, LIMIT_S))[0] == 200
    assert ns.opened == [(m.camera_id, False)] and ns.manager.opening_camera_ids == set()

    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _kept(kwargs, a, m, p)))
    group.hold_open = threading.Event()
    applying = asyncio.create_task(_apply(ns, a, m, p))
    for _ in range(500):
        if p.camera_id in dict(ns.opened):
            break
        await asyncio.sleep(0.01)
    assert p.camera_id not in group.cameras.orchestrator.camera_statuses, "the open runs"
    status, _ = await _detect(ns)
    assert status == 200 and p.camera_id in detection.passes()[-1]["hold"], "a camera that an apply opens is held"
    group.hold_open.set()
    assert (await asyncio.wait_for(applying, LIMIT_S))[0] == 200 and ns.manager.opening_camera_ids == set()
    group.hold_open = None

    gate = threading.Event()
    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _kept(kwargs, a, m, p), gate=gate))
    detecting = asyncio.create_task(_detect(ns))
    await _until(detection.started)
    group.cameras.orchestrator.camera_statuses.pop(a.camera_id)  # the close of A during the pass
    group.configs.pop(a.camera_id)
    gate.set()
    status, rows = await asyncio.wait_for(detecting, LIMIT_S)
    assert status == 200 and a.camera_id in detection.passes()[0]["hold"] and rows[a.camera_id].modes_read
    status, _ = await _detect(ns)
    assert status == 200 and a.camera_id not in detection.passes()[-1]["hold"], "the next Detect reads it"


async def test_t_cap_265_a_hung_camera_of_a_group_is_never_opened(hung_setup):
    """T-CAP-265, 7.6 items 17 and 19 [U Q1165] [31CX 6]: the one path to a camera in both `hung_camera_ids` and the
    configs of a group: a `failed` camera of a group that hangs in a Detect of the user. "Update Cameras" does not
    pass it to the group: it stays closed with a `camera_hung` warning."""
    ns = hung_setup
    a, f = _camera("a"), _camera("f")
    ns.use(Detection(ns.manager, lambda k, kwargs: _raise(_hang(f)) if k == 0 else _listed(kwargs, a, f)))
    group = await _group(ns, a, f)
    group.cameras.orchestrator.camera_statuses[f.camera_id].state = "failed"
    status, rows = await _detect(ns)
    assert status == 200 and rows[f.camera_id].hung and f.camera_id in group.configs
    applied = []
    apply = group.apply

    async def recorded(configs, retry):
        applied.append((set(configs), set(retry)))
        return await apply(configs, retry)
    group.apply = recorded
    status, warnings = await _apply(ns, a, f, retry=[f.camera_id])
    assert status == 200 and [w["camera_ids"] for w in warnings if w["kind"] == "camera_hung"] == [[f.camera_id]]
    assert f.camera_id not in applied[-1][0], "the group never gets the hung camera"


def _raise(error):
    raise error


async def test_t_cap_266_each_detection_holds_a_camera_that_an_apply_opens(hung_setup):
    """T-CAP-266, 7.6 items 13 and 17 [31CX 6]: while an apply opens P, a rescan and an automatic Detect hold P. One
    group runs at a time, so no apply detection runs during an open of another apply: the test puts P in
    `opening_camera_ids` itself, and the detection of an apply holds it."""
    ns = hung_setup
    a, n, p = _camera("a"), _camera("n"), _camera("p")
    detection = ns.use(Detection(ns.manager, lambda k, kwargs: _kept(kwargs, a, n, p)))
    group = await _group(ns, a)
    ns.manager.detected_cameras[p.camera_id] = p.model_copy(update={"modes_read": True})
    group.hold_open = threading.Event()
    applying = asyncio.create_task(_apply(ns, a, p))
    for _ in range(500):
        if p.camera_id in dict(ns.opened):
            break
        await asyncio.sleep(0.01)
    assert p.camera_id not in group.cameras.orchestrator.camera_statuses, "the open runs"
    ns.manager.device_changed()
    for name, run in (("rescan", lambda: _detect(ns, new_only=True)), ("automatic", lambda: _detect(ns, user=False))):
        status, _ = await run()
        assert status == 200 and p.camera_id in detection.passes()[-1]["hold"], name
    group.hold_open.set()
    assert (await asyncio.wait_for(applying, LIMIT_S))[0] == 200
    group.hold_open = None
    ns.manager.opening_camera_ids.add(p.camera_id)  # the open of another apply
    ns.manager.detected_cameras.pop(n.camera_id, None)
    assert (await _apply(ns, a, n))[0] == 200
    assert p.camera_id in detection.passes()[-1]["hold"], "the detection of an apply"


async def test_t_cap_267_a_fall_back_never_starts_a_hung_camera(hung_setup):
    """T-CAP-267, 7.6 items 17 and 19 [31CX 6], camera-requests.md 2.4a items 3 and 5: a fall back inside an apply
    leaves each camera of `hung_camera_ids` out of its retry list; the fall back of the watch starts no camera
    process again, so each camera that it changes is open and held by each detection."""
    from functools import partial

    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera_group.camera_group import CameraGroup

    a, f, h = "a", "f", "h"  # A too slow; F failed; H failed and hung
    statuses = {a: _status("too_slow"), f: _status("failed"), h: _status("failed")}
    applied = []

    async def apply(configs, retry):
        applied.append(list(retry))
        return {}, []

    group = types.SimpleNamespace(_closing=False, take=None, take_busy=False, request_runs=False, request_count=1,
                                  add_group_warning=lambda item: None, hung_camera_ids={h}, apply=apply,
                                  cameras=types.SimpleNamespace(orchestrator=types.SimpleNamespace(
                                      camera_statuses=statuses)))
    group.fall_back = partial(CameraGroup.fall_back, group)
    configs = {c: CameraConfig(camera_id=c, camera_index=i, use_this_camera=True, framerate=30.0)
               for i, c in enumerate((a, f, h))}
    slow = {c: (None, None, None) for c in (a, f, h)}
    await group.fall_back(configs, slow)
    assert applied[-1] == [a, f], "inside an apply: no hung camera"
    await CameraGroup._fall_back_after_search(group, configs, slow, 1)
    assert applied[-1] == [], "the watch starts no camera process again"


async def test_t_cap_268_a_group_of_the_manager_sees_each_later_hang(monkeypatch):
    """T-CAP-268, 7.6 items 16, 18 and 19 [31CX 6]: the group that `_create_and_start` makes holds the set
    `hung_camera_ids` of the manager itself. A hang that comes after the group exists, a release and a second hang
    each reach `fall_back` of that group. A rebind of the set by the manager, or a group with its own set, fails."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera_group.camera_group import CameraGroup

    manager = real_manager()
    a, h = _camera("a"), _camera("h")
    statuses = {c.camera_id: _status("failed") for c in (a, h)}
    for status in statuses.values():
        status.log_capture_times = types.SimpleNamespace(value=False)

    def create(**kwargs):  # the real class with no IPC and no camera process
        from skellycam.core.camera.camera_manager import CameraManager
        from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC

        ipc, cameras = MagicMock(spec=CameraGroupIPC), MagicMock(spec=CameraManager)
        ipc.group_id, ipc.pubsub = "g", MagicMock()
        cameras.removed_statuses, cameras.orchestrator = {}, types.SimpleNamespace(camera_statuses=statuses)
        cameras.lost_workers, cameras.camera_workers, cameras.removed_workers = [], {}, {}
        return CameraGroup(ipc=ipc, configs=dict(kwargs["camera_configs"]), cameras=cameras)

    monkeypatch.setattr(CameraGroup, "create", create)
    monkeypatch.setattr(CameraGroup, "start", lambda self: asyncio.sleep(0, result={}))
    configs = {c.camera_id: CameraConfig(camera_id=c.camera_id, camera_index=i, use_this_camera=True, framerate=30.0)
               for i, c in enumerate((a, h))}
    group, _ = await manager._create_and_start(configs)
    retries = []

    async def apply(configs, retry):
        retries.append(sorted(retry))
        return {}, []

    group.apply, group.add_group_warning = apply, lambda item: None

    async def hang_then_list():
        calls = []

        def detect(**kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                raise _hang(h)
            return _listed(kwargs, a, h)
        async with manager.detect_lock:
            await manager.detect_cameras(detect, hold_all=False)

    slow = {c.camera_id: (None, None, None) for c in (a, h)}
    await hang_then_list()
    await group.fall_back(configs, slow)
    assert retries[-1] == [a.camera_id], "a hang after the group exists"
    manager.device_changed(removed=frozenset({h.path}))
    assert h.camera_id in manager.released_camera_ids
    await group.fall_back(configs, slow)
    assert retries[-1] == sorted([a.camera_id, h.camera_id]), "a released camera is not hung"
    await hang_then_list()
    await group.fall_back(configs, slow)
    assert retries[-1] == [a.camera_id], "a second hang"
