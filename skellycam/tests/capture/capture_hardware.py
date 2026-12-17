"""Helpers of the hardware tests of phase 3 (specs/windows-capture.md, sections 16.1 to 16.4).

The hardware tests run only with `SKELLYCAM_HARDWARE=1` (conftest). They use the real
`CameraGroupManager` with the source of section 14.2 (`source_factory=None`), chosen with
`SKELLYCAM_WINDOWS_CAPTURE`. One camera process opens each camera, except where a test must spy on
the frame path in the process; it then uses a THREAD worker and says so.

Kiyo Pro rule (16.1, D23): on a fault of the Kiyo Pro, the test records the diagnostics, marks the
camera dead and does not use it again in that run.

Results: each test appends JSON lines to `SKELLYCAM_HARDWARE_RESULTS` (default: a file in the temp
folder of the OS). The file is not in the repository. The tests of 16.8 also write a JSON summary in the
temporary folder of pytest (`write_summary`).

Stop rule (ADR-JHK0 rule 8): after the first wedge or the first failed restore of a run, `STOPPED` holds the
reason, and the conftest skips each later hardware test. A wedged camera gets no call. After a failed restore
on a camera that still answers, `second_restore` makes one more restore with the restore call of the product
(`recheck` of certify), reads back, and records both results.
"""

import contextlib
import json
import os
import re
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from skellycam.tests.capture.capture_session import CaptureApp, product, quiet_logging

LABELS = ("C922", "C930e", "Kiyo Pro", "generic")
GOOD = ("C922", "C930e", "Kiyo Pro")
GOOD_IN_ORDER = ("C930e", "C922", "Kiyo Pro")  # ADR-JHK0 rule 8 (Q1332): the C930e, the C922, the Kiyo Pro last
DEAD = set()  # labels of cameras that this run must not use again (Kiyo Pro rule)
STOPPED = []  # ADR-JHK0 rule 8: the reason of the first wedge or failed restore of this run
HAND_RESTORE = []  # each block of `stop_all`: the controls of a camera that the owner restores by hand
RESTORED = ("exposure", "focus", "gain")  # the controls that the product changes (windows-capture.md 11.5)
RESULTS = Path(os.environ.get("SKELLYCAM_HARDWARE_RESULTS",
                              Path(tempfile.gettempdir()) / "skellycam_capture_hardware.jsonl"))
SLOW_REASON = re.compile(r"^declared (\d+\.\d\d) fps, measured (\d+\.\d\d) fps\. Camera is slow\. Try adding more light$")


def record_result(test_id, **data):
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS.open("a", encoding="utf-8") as file:
        file.write(json.dumps(dict(test=test_id, utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **data),
                              default=str) + "\n")
    print(f"{test_id}: result written to {RESULTS}")


# Media Foundation names the Kiyo Pro "USB Video Device" (first hardware run, 2026-11-20): match by USB IDs first.
USB_IDS = {(0x046D, 0x085C): "C922", (0x046D, 0x0843): "C930e", (0x1532, 0x0E05): "Kiyo Pro"}


def label_of(camera):
    """The test label of a detected camera; None for a camera that is not a test camera (a virtual or
    software camera, for example NDI, which has no USB vendor ID)."""
    found = USB_IDS.get((camera.get("vendor_id"), camera.get("product_id")))
    if found:
        return found
    for label in GOOD:
        if label.lower() in camera["name"].lower():
            return label
    return "generic" if camera.get("vendor_id") is not None and not camera.get("virtual") else None


class HardwareApp(CaptureApp):
    """`CaptureApp` with the real source of section 14.2 and the real detection."""

    def __init__(self, monkeypatch, *, workers="process", source="media_foundation"):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        import skellycam.api.http.cameras.camera_router as camera_router
        from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
        from skellycam.core.ipc.process_management.managed_worker import WorkerMode
        from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry

        import multiprocessing

        product("skellycam.core.camera.capture.camera_loop")
        monkeypatch.setenv("SKELLYCAM_WINDOWS_CAPTURE", source)
        quiet_logging(monkeypatch)
        self.factory, self.clock, self.tracker = None, None, None
        self.kill = multiprocessing.Value("b", False)
        mode = WorkerMode.THREAD if workers == "thread" else WorkerMode.PROCESS
        self.registry = WorkerRegistry(global_kill_flag=self.kill, worker_mode=mode)
        self.manager = CameraGroupManager(global_kill_flag=self.kill, worker_registry=self.registry, source_factory=None)
        monkeypatch.setattr(camera_router, "get_or_create_camera_group_manager", lambda app: self.manager)
        app = FastAPI()
        app.include_router(camera_router.camera_router, prefix="/skellycam")
        self.client = TestClient(app, raise_server_exceptions=False)
        self.client.__enter__()
        self.devices = {}

    def detect(self):
        cameras = super().detect()["cameras"]
        self.devices = {label_of(c): c for c in cameras if label_of(c)}
        return cameras

    def camera_id(self, label):
        if label in DEAD:
            pytest.skip(f"the {label} is marked dead in this run (Kiyo Pro rule)")
        if label not in self.devices:
            pytest.skip(f"the {label} is not connected")
        return self.devices[label]["camera_id"]

    def config(self, camera_id, width=1280, height=720, framerate=30.0, exposure_mode="MANUAL", exposure=-7, **changes):
        from skellycam.core.camera.config.camera_config import CameraConfig
        from skellycam.core.camera.config.image_resolution import ImageResolution

        device = next(d for d in self.devices.values() if d["camera_id"] == camera_id)
        return CameraConfig(camera_id=camera_id, camera_index=device["index"], camera_name=device["name"],
                            resolution=ImageResolution(width=width, height=height), framerate=framerate,
                            exposure_mode=exposure_mode, exposure=exposure, **changes)


@contextlib.contextmanager
def hardware_app(monkeypatch, **args):
    # a detection activates each camera, also a dead Kiyo Pro: after a stop or a dead camera no test detects (H1)
    if STOPPED or DEAD:
        pytest.skip(f"no detection after a stop or a dead camera (ADR-JHK0 rule 8): {STOPPED or sorted(DEAD)}")
    app = HardwareApp(monkeypatch, **args)
    try:
        app.detect()
        yield app
    finally:
        app.close()


@contextlib.contextmanager
def kiyo_pro_rule(app, label, test_id):
    """Record the diagnostics of a Kiyo Pro fault and mark the camera dead for this run. A wedge of any camera
    stops the run (ADR-JHK0 rule 8)."""
    try:
        yield
    except BaseException as error:
        if label == "Kiyo Pro":
            _mark_dead(app, label, test_id, repr(error))
        _stop_on_wedge(app, label, test_id, error)
        raise
    status = _stop_on_wedge(app, label, test_id)
    if label == "Kiyo Pro" and status is not None and status.get("state") in ("failed", "dead"):
        # T-CAP-54, 55 and 57 record a failed rate check as a result; each other failure is a fault
        result = (test_id in ("T-CAP-54", "T-CAP-55", "T-CAP-57") and status.get("state") == "failed"
                  and (status.get("failure") or {}).get("stage") == "rate check")
        if not result:
            _mark_dead(app, label, test_id, json.dumps(status, default=str))


def _stop_on_wedge(app, label, test_id, error=None):
    """ADR-JHK0 rule 8: a wedge code in the status of the camera, or a hung error, stops all. Returns the status."""
    status = None
    with contextlib.suppress(Exception):
        status = app.status(app.devices[label]["camera_id"])
    if wedged(status=status, error=error):
        stop_all(test_id, label, "wedged", last=status_state(status), status=status,
                 error=None if error is None else repr(error))
    return status


def _mark_dead(app, label, test_id, diagnostics):
    """The Kiyo Pro rule (16.1, D23), and each Kiyo Pro fault stops all, also one with no wedge code (H1)."""
    status = None
    with contextlib.suppress(Exception):
        status = app.status(app.devices[label]["camera_id"])
    DEAD.add(label)
    stop_all(test_id, label, "Kiyo Pro fault", last=status_state(status), kiyo_pro_fault=diagnostics, status=status)


def mode_list_follows_7_3(modes):
    """The structural rules of 7.3 that a mode list shows without its native types."""
    sizes = [(m["width"], m["height"]) for m in modes]
    assert sizes == sorted(sizes, key=lambda s: (-s[0] * s[1], -s[0])) and len(set(sizes)) == len(sizes)
    for mode in modes:
        rates = mode["framerates"]
        assert rates and rates == sorted(set(rates)), mode
        assert all(round(r, 2) == r and r >= 29.97 for r in rates), mode


# ----- the tests of step 3c (windows-capture.md 16.8): summary, stop rule, in-process source, pass rules -----

RATE_TOLERANCE = 0.03  # T-CAP-78 "the measured rate does not drop": not more than the 3 % of the rate check (10.1)
SEARCH_REASONS = ("no-value-in-range", "no-value-kept-rate", "set-failed", "readback-differs", "timed-out",
                  "camera-closed")  # camera-requests.md 1.5; a failure code of unix-capture.md 4.6.3 is a reason too


def write_summary(folder, test_id, data) -> Path:
    """The recorded numbers of one test as JSON in `folder` (the temporary folder of pytest). No image. After a stop it
    also holds `stopped` and the `hand_restore` blocks (M2)."""
    path = Path(folder) / f"{test_id}.json"
    extra = dict(stopped=list(STOPPED), hand_restore=list(HAND_RESTORE)) if STOPPED or HAND_RESTORE else {}
    path.write_text(json.dumps(dict(test=test_id, **data, **extra), default=str, indent=1), encoding="utf-8")
    print(f"{test_id}: summary written to {path}")
    return path


def stop_all(test_id, label, reason, before=None, last=None, **data):
    """ADR-JHK0 rule 8: record the reason; the conftest then skips each later hardware test of this run. M2: one block
    for the owner (the camera, each control with its state before and its last known state, "restore by hand"),
    printed, recorded and kept for the JSON summary; one block for each camera. Nothing goes into the data folder of
    the app."""
    before, last = before or {}, last or {}
    STOPPED.append(f"{test_id} {label}: {reason}")
    block = next((b for b in HAND_RESTORE if b["camera"] == label), None)
    if block is not None:  # one block for each camera: a second reason (a Kiyo Pro fault that is a wedge) joins it
        block["reason"] += f"; {reason}"
        for name in dict.fromkeys([*before, *last]):
            state = block["controls"].setdefault(name, dict(before=None, last=None))
            state["before"] = state["before"] or before.get(name)
            state["last"] = state["last"] or last.get(name)
        record_result(test_id, camera=label, stop_all=reason, hand_restore=block, **data)
        return
    block = dict(camera=label, test=test_id, reason=reason, action="restore by hand",
                 controls={name: dict(before=before.get(name), last=last.get(name)) for name in dict.fromkeys([*before,
                                                                                                           *last])})
    HAND_RESTORE.append(block)
    lines = [f"===== {test_id}: the hardware tests stop (ADR-JHK0 rule 8). Camera: {label}. Reason: {reason}"]
    lines += [f"  {name}: before {state['before']}, last known {state['last']}" for name, state in block["controls"].items()]
    lines += ["  The state of the controls is not known." if not block["controls"] else "",
              f"  restore by hand: the {label}", "====="]
    print("\n" + "\n".join(line for line in lines if line), flush=True)
    record_result(test_id, camera=label, stop_all=reason, hand_restore=block, **data)


def wedged(diagnostics=None, status=None, error=None) -> bool:
    """A wedge code (unix-capture.md 4.6.3) in the diagnostics, in the failure of the status, or on the error; or a
    hung call."""
    from skellycam.core.camera.capture.failure_codes import WEDGE_CODES

    codes = {(diagnostics or {}).get("fail_code"), ((status or {}).get("failure") or {}).get("code"),
             getattr(error, "code", None)}
    return bool(codes & set(WEDGE_CODES)) or bool(getattr(error, "hung", False))


def held_state(state) -> dict:
    """The state of the restored controls from a `ControlState`, in the form that `recheck` of certify takes."""
    return {name: dict(present=value.present, auto=value.auto, value=value.value)
            for name, value in state.items() if name in RESTORED}


def differs(before: dict, after: dict, notes: dict | None = None) -> list:
    """The names of `before` whose state `after` does not hold: present and auto, and with auto off the value
    (16.8, T-CAP-287). [U Q1403]: with auto exposure on before and after, the gain value is not compared (a camera
    can move its gain itself while its auto exposure is on, also with no auto flag of gain); `notes` gets both
    values."""
    exposure_auto = all((state.get("exposure") or {}).get("auto") for state in (before, after))

    def key(name, item):
        if item is None:
            return None
        value = None if item["auto"] or (name == "gain" and exposure_auto) else item["value"]
        return item["present"], item["auto"], value
    found = [name for name in before if key(name, before[name]) != key(name, after.get(name))]
    gain_before, gain_after = before.get("gain"), after.get("gain")
    if (notes is not None and exposure_auto and gain_before and gain_after and "gain" not in found
            and gain_before["value"] != gain_after["value"]):
        notes["gain"] = (f"gain {gain_before['value']} before and {gain_after['value']} after: not compared, because "
                         f"auto exposure was on before and after [U Q1403]")
    return found


def compare_after_close(test_id, label, camera_id, summary, make_source=None) -> None:
    """T-CAP-287: compare `summary["after"]` with `summary["before"]` (`differs`). A difference is a failed restore
    too (ADR-JHK0 rule 8): `second_restore`, then stop all. Writes `differs`, `notes` and `second_restore` into
    `summary`."""
    summary["notes"] = {}
    summary["differs"] = differs(summary["before"], summary["after"], summary["notes"])
    if summary["differs"] and not STOPPED:
        summary["second_restore"] = second_restore(
            test_id, label, camera_id, summary["before"],
            dict(restore=summary.get("restore"), differs=summary["differs"]), make_source, last=summary["after"])


def restore_before(diagnostics: dict) -> dict:
    """The "before" state of the restored controls from the D-4 keys (`<name>_before`, `<name>_before_auto`)."""
    return {name: dict(present=True, auto=diagnostics[f"{name}_before_auto"], value=diagnostics[f"{name}_before"])
            for name in RESTORED if diagnostics.get(f"{name}_before") is not None}


def last_state(diagnostics: dict) -> dict:
    """The last known state of the restored controls from the D-4 keys (the last read of the source)."""
    return {name: dict(present=diagnostics[f"{name}_present"], auto=diagnostics.get(f"{name}_auto"),
                       value=diagnostics.get(f"{name}_value"))
            for name in RESTORED if (diagnostics or {}).get(f"{name}_present") is not None}


def status_state(status) -> dict:
    """The last known state of the restored controls from the `controls` of a status."""
    controls = (status or {}).get("controls") or {}
    return {name: {key: controls[name].get(key) for key in ("present", "auto", "value")}
            for name in RESTORED if controls.get(name)}


def first_read_ran(diagnostics: dict) -> bool:
    """The source made its first read of the controls (a not-null `<name>_before_auto`), so it could change them."""
    return any(key.endswith("_before_auto") and value is not None for key, value in (diagnostics or {}).items())


def second_restore(test_id, label, camera_id, before, first, make_source=None, last=None):
    """ADR-JHK0 rule 8: one more restore with the restore call of the product (`recheck` of certify, 8.3: a plain
    open, a set of each control that differs from `before`, a read-back, a close with no restore), then stop all.
    The Kiyo Pro gets it too, as each camera that still answers (the owner, Q1380); a wedged camera never comes here.
    `make_source`: a test seam; None for the Media Foundation source."""
    from skellycam.core.camera.camera_worker import media_foundation_process
    from skellycam.core.camera.capture.source import CaptureRequest
    from skellycam.core.certify.phase_g import recheck

    request = CaptureRequest(camera_id=camera_id, width=1280, height=720, framerate=30.0)
    try:
        with media_foundation_process(make_source is None):
            second = recheck(make_source() if make_source else _media_foundation_source(), request, before)
    except Exception as error:  # the open or a call failed (also a hang): record it; nothing more is tried
        second = f"failed: {error!r}"
    stop_all(test_id, label, "failed restore", before=before, last=last, first=first, second=second)
    return second


def check_restore(test_id, label, camera_id, diagnostics, error=None, make_source=None) -> str:
    """ADR-JHK0 rule 8 after each close. A wedge stops all with no call. A restore that did not run after a first read
    (for example `control_stuck`, or a close with restore=False) stops all with no call (H2). A failed restore gets
    `second_restore`. Returns "ok", "nothing to restore" (no first read), "wedged", "not run" or the result of the
    second restore."""
    before, last = restore_before(diagnostics), last_state(diagnostics)
    if wedged(diagnostics=diagnostics, error=error):
        stop_all(test_id, label, "wedged: no call", before=before, last=last, diagnostics=diagnostics)
        return "wedged"
    if diagnostics.get("restore_ok"):
        return "ok"
    if diagnostics.get("restore_ok") is None:
        if not first_read_ran(diagnostics):
            return "nothing to restore"
        stop_all(test_id, label, "the restore did not run: no call", before=before, last=last, diagnostics=diagnostics)
        return "not run"
    return second_restore(test_id, label, camera_id, before,
                          dict(restore_ok=False, restore_failed=diagnostics.get("restore_failed")), make_source, last)


def close_and_check(app, label, test_id, camera_id) -> tuple:
    """Close the group (the restore of the product), then `check_restore` on the dict that the camera sent at its
    close. A close that does not give HTTP 200 stops all with no call: the product can still hold the camera (H2). A
    close with no dict of the camera stops all too. Each caller applied the camera before. Returns (the diagnostics,
    the result of `check_restore`, "close failed" or "no close dict")."""
    response = app.client.delete("/skellycam/camera/group/close/all")
    diagnostics = {}
    with contextlib.suppress(Exception):
        diagnostics = app.manager.diagnostics().get(camera_id) or {}
    if response.status_code != 200:
        stop_all(test_id, label, f"the group close gave HTTP {response.status_code}: the product can still hold the "
                                 f"camera; no call", before=restore_before(diagnostics), last=last_state(diagnostics),
                 diagnostics=diagnostics)
        return diagnostics, "close failed"
    if not diagnostics:  # the group was torn down (a failed group start): no dict, so the restore is not known
        stop_all(test_id, label, "no close dict: the restore is not known")
        return diagnostics, "no close dict"
    return diagnostics, check_restore(test_id, label, camera_id, diagnostics)


def _media_foundation_source():
    from skellycam.core.camera.capture.media_foundation.source import MediaFoundationSource
    return MediaFoundationSource()


@contextlib.contextmanager
def source_in_process(monkeypatch, label, test_id, device, folder, make_source=None):
    """A source of one camera in the test process (16.8), open at 1280x720 MJPG 30. A restore keeper in
    `RESTORE_RECORDS` writes each record to the restore folder `folder`, so that a crash or a hang leaves a record.
    The close (the restore) is in a `finally`; after a hung call the session makes no call (6.8), and `check_restore`
    stops all. A fault of the Kiyo Pro records the diagnostics of the source, marks it dead and stops all, with no
    retry. Yields a namespace with `source`, `records` (each record that the source wrote), and after the block
    `diagnostics` and `restore`."""
    from skellycam.core.camera.camera_worker import media_foundation_process
    from skellycam.core.camera.capture import restore_store, source as shared
    from skellycam.core.camera.capture.source import CaptureFailure, CaptureRequest

    camera_id = device["camera_id"]
    ident = restore_store.identity(SimpleNamespace(path=device.get("path"), vendor_id=device.get("vendor_id"),
                                                   product_id=device.get("product_id")), folder)
    session = SimpleNamespace(source=None, records=[], diagnostics=None, restore=None)

    def keep(record):
        session.records.append(record)
        restore_store.write_entry(folder, ident, record)
    monkeypatch.setitem(shared.RESTORE_RECORDS, camera_id, SimpleNamespace(
        restore_record=lambda: session.records[-1] if session.records else {}, set_restore_record=keep))
    error = close_error = None
    with media_foundation_process(make_source is None):
        session.source = source = make_source() if make_source else _media_foundation_source()
        opened = False
        try:
            source.open(CaptureRequest(camera_id=camera_id, width=1280, height=720, framerate=30.0))
            opened = True
            yield session
        except BaseException as failure:
            error = failure
            raise
        finally:
            if opened and not getattr(error, "hung", False):  # a failed open closed itself (6.4 step 2)
                try:
                    source.close()
                except CaptureFailure as failure:
                    close_error = failure
            session.diagnostics = source.diagnostics()
            if label == "Kiyo Pro" and (error is not None or close_error is not None):
                DEAD.add(label)
                stop_all(test_id, label, "Kiyo Pro fault", before=restore_before(session.diagnostics),
                         last=last_state(session.diagnostics), kiyo_pro_fault=repr(error or close_error),
                         diagnostics=session.diagnostics)
            session.restore = check_restore(test_id, label, camera_id, session.diagnostics, close_error or error,
                                            make_source)
    if close_error is not None:
        raise close_error


def gray_numbers(payload) -> tuple | None:
    """(sharpness, mean) of one JPEG frame: the variance of a Laplacian of the gray 1/8 frame, and its mean (16.8,
    T-CAP-77). None for a frame that does not decode."""
    import cv2
    import numpy as np

    image = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_8)
    if image is None:
        return None
    return float(cv2.Laplacian(image, cv2.CV_64F).var()), float(image.mean())


def frame_numbers(source, count=30, timeout_s=2.0) -> dict:
    """The means of `gray_numbers` over the next `count` frames that decode (at most 3 x `count` frames)."""
    values = []
    for _ in range(3 * count):
        frame = source.read_frame(timeout_s)
        assert frame is not None, f"no frame in {timeout_s:g} s"
        numbers = gray_numbers(frame.payload)
        if numbers is not None:
            values.append(numbers)
        if len(values) == count:
            return dict(sharpness=sum(v[0] for v in values) / count, mean=sum(v[1] for v in values) / count,
                        frames=count)
    raise AssertionError(f"only {len(values)} of {3 * count} frames decoded")


def written_value(records, name):
    """The value that the source wrote for `name`: the resolved ask of the first record that names it (11.5.3
    item 5: the record holds the ask before the write, never null)."""
    return next((record["ask"][name][1] for record in records if name in record.get("ask", {})), None)


def focus_gate(written, readback, before, after) -> list:
    """The note rule of T-CAP-77 (a measurement since 2026-12-09, GXE9 5; it was the gate of AP5N 12): the read-back
    gives auto off and the value written; the sharpness after is at least 0.8 of the sharpness before. Returns the
    problems; a problem gives the note "blurs after auto off"."""
    problems = []
    if readback != [False, written]:
        problems.append(f"focus read back {readback}, not [False, {written}]")
    if after["sharpness"] < 0.8 * before["sharpness"]:
        problems.append(f"sharpness {after['sharpness']:.1f} after is below 0.8 of {before['sharpness']:.1f} before")
    return problems


def search_problems(result, search_s, gain_range, state, limit_s) -> list:
    """The pass rule of T-CAP-288: the search ends `done` or with a reason of camera-requests.md 1.5, in `limit_s`;
    the chosen gain is not above the cap of 1.3d; the camera ends `ready` or `too_slow`. `gain_range`: (min, max,
    step) of the status, or None."""
    from skellycam.core.camera.capture.exposure_search import gain_walk
    from skellycam.core.camera.capture.failure_codes import CODES

    if not result:
        return ["no search result"]
    problems = []
    if result.get("state") != "done" and result.get("reason") not in SEARCH_REASONS + CODES:
        problems.append(f"the search ended {result.get('state')} with the reason {result.get('reason')}")
    if search_s is None or search_s > limit_s:
        problems.append(f"the search took {search_s} s; the limit is {limit_s:g} s")
    if result.get("gain") is not None and gain_range is not None and None not in gain_range:
        cap = max(gain_walk(tuple(gain_range)))
        if result["gain"] > cap:
            problems.append(f"the chosen gain {result['gain']} is above the cap {cap}")
    if state not in ("ready", "too_slow"):
        problems.append(f"the camera ended {state}")
    return problems


def rate_of(frames) -> float | None:
    """Frames per second of ring frames (frame_number, arrival_ns, ...) from the first to the last arrival."""
    if len(frames) < 2 or frames[-1][1] <= frames[0][1]:
        return None
    return (len(frames) - 1) * 1e9 / (frames[-1][1] - frames[0][1])


def change_problems(change) -> list:
    """The pass rule of T-CAP-78 for one change. Gain [U Q1407]: the first read-back after the set must equal the set
    value (no tolerance). That is `reads[0]`, the first status read after the apply returned: the apply response waits
    for the end of the live change, and the live change publishes the read-back of its set before that end, so no read
    of before the set can come. A `control_change_failed` item for gain in the response (the product found the read-back
    of the set not equal) is a failure too. A later move of the value by the camera goes in `change["note"]`."""
    problems, readback, name, value = [], change["readback"], change["control"], change["value"]
    if name == "gain":
        first = (change.get("reads") or [None])[0]
        failed = [w for w in change.get("warnings") or []
                  if w.get("kind") == "control_change_failed" and w.get("control") == "gain"]
        set_ok = not (first is None or first["auto"] is not False or first["value"] != value or failed)
        if not set_ok:
            problems.append(f"gain {value}: the first read-back is {first}; product warnings {failed}")
        if readback["auto"] is not False:
            problems.append(f"gain {value}: auto gain is on at the end: {readback}")
        moved = [v for v in [r["value"] for r in change.get("reads", [])[1:]] + [readback["value"]] if v != value]
        if set_ok and moved:
            change["note"] = f"the camera moved gain from {value} to {moved[-1]} after the set"
    elif value == "auto":  # back to auto focus [ADR-01TC]: the lens moves, so only the auto flag is compared
        if readback["auto"] is not True:
            problems.append(f"focus auto read back {readback}")
    elif readback["auto"] is not False or readback["value"] != value:
        problems.append(f"{name} {value} read back {readback}")
    if change["state"] != "ready":
        problems.append(f"{change['control']} {change['value']}: the camera ended {change['state']}")
    if change["control"] == "focus":
        if "checking" in change["states"]:
            problems.append(f"focus {change['value']} started a check")
        if None in (change["rate_before"], change["rate_after"]) or (
                change["rate_after"] < (1 - RATE_TOLERANCE) * change["rate_before"]):
            problems.append(f"focus {change['value']}: the rate went from {change['rate_before']} to {change['rate_after']}")
    return problems


def auto_focus_on(name, control) -> bool:
    """True for a focus whose status gives `auto: true` and `auto_supported: true`. Such a camera can go back to the
    state of the open with `focus: "auto"` (11.5.4) [ADR-01TC]."""
    return name == "focus" and control.get("auto") is True and control.get("auto_supported") is True


def run_live_changes(controls, change, changes=None) -> tuple:
    """The live changes of T-CAP-78: focus, then gain. A change to the value that the camera holds is the same config
    (windows-capture.md 8.3, T-CAP-283: no set, no `checking`), so each change goes to another value: first the range
    minimum (the minimum plus one step, in the range, when the camera holds the minimum), then back to the value of
    the open. A focus with auto on at the open (`auto_focus_on`) gets the range minimum, then `"auto"`: the state of
    the open [ADR-01TC]. A control with no range, or with no other value, gets no change. `change(name, value)` makes one change
    and gives its dict (see `change_problems`). After a change that leaves the camera not `ready`, no further change
    comes (L2). `changes`: the list of the caller, so that the changes made before a raise stay in its summary.
    Returns (the changes, the problems, the notes)."""
    changes = [] if changes is None else changes
    problems, notes = [], {}
    for name in ("focus", "gain"):
        control = controls.get(name)
        if not control or not control.get("present"):
            if not control or control.get("present") is not False:
                problems.append(f"the status gives no `present: false` for {name}")
            continue
        low, high, held = control.get("min"), control.get("max"), control.get("value")
        if None in (low, high, held):
            notes[f"{name}_not_changed"] = "no range, or no value at the open"
            continue
        step = control.get("step") if (control.get("step") or 0) > 0 else 1
        if auto_focus_on(name, control):  # config focus None: the minimum is a change also when the lens reads it
            first, back = low, "auto"
        else:
            first, back = (low if held != low else min(low + step, high)), held
            if first == held:
                notes[f"{name}_not_changed"] = "no change possible"
                continue
        for value in (first, back):
            changes.append(change(name, value))
            problems.extend(change_problems(changes[-1]))
            if changes[-1]["state"] != "ready":
                notes["stopped"] = f"{name} {value}: the camera is {changes[-1]['state']}, not ready; no further change"
                return changes, problems, notes
    return changes, problems, notes


def wait_for_detection(label, present, detect=None, timeout_s=120.0, pause_s=1.0):
    """List the devices each `pause_s` until the camera `label` is (or is not) connected. The list has no mode list
    (`modes=False`): it activates no camera (L1). Returns the device dict of `label`, or None when it is gone."""
    if detect is None:
        from skellycam.core.device_detection.detect_cameras_devices import detect_available_cameras as detect
    deadline = time.monotonic() + timeout_s
    while True:
        found = {}
        for device in (camera.model_dump() for camera in detect(modes=False)):
            found.setdefault(label_of(device), device)
        if (label in found) == present:
            return found.get(label)
        assert time.monotonic() < deadline, f"the {label} is {'not ' if present else ''}connected after {timeout_s:g} s"
        time.sleep(pause_s)
