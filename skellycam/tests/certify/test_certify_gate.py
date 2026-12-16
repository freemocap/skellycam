"""T-CERT-360 to T-CERT-367 and T-CERT-369: the gate of an unchecked model (specs/certify.md 2.5.1, host-api.md 6b;
ADR-6M27). Stand-in groups and stand-in detections only: no test opens a camera or reads a device."""
import json
import multiprocessing
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from skellycam.core.camera import identity
from skellycam.core.camera.capture import camera_checks
from skellycam.core.camera_group.camera_group import RequestRefused
from skellycam.core.camera_group.camera_group_manager import CameraGroupManager
from skellycam.core.certify import catalog, check_rows, opencv_block, processes, run, session_host
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.tests.capture.test_device_notifications import (  # noqa: F401 — `hung_setup` is a fixture
    Detection, _camera, _config, hung_setup, real_router)

BACKEND = catalog.system_backend()


def test_catalog_keeps_the_two_identity_names_that_freemocap_calls():
    """ADR-CM2T: FreeMoCap's `test_unchecked_cameras.py` calls `catalog.system_backend` and `catalog.device_key`."""
    assert catalog.system_backend is identity.system_backend and catalog.device_key is identity.device_key


def cam(name, vendor_id=0xFEED, product_id=1, product=None, **fields):
    """A marked stand-in camera of the model (USB id, product text), with its modes in the stored detection."""
    return _camera(name, backend=BACKEND, vendor_id=vendor_id, product_id=product_id, product=product,
                   modes_read=True, **fields)


def model(camera) -> dict:
    return {"device": catalog.device_key(camera), "product": camera.product}


def row(camera) -> dict:
    """A row of the record of checked models (certify.md 2.5) for the model of `camera` on this system."""
    return dict(device=catalog.device_key(camera), product=camera.product, backend=BACKEND, level="quick",
                os_key=camera_checks.current_os_key(), abi=camera_checks.current_abi(),
                platform=camera_checks.current_platform())


def no_detection(k, kwargs):
    raise AssertionError("the gate started a detection")


@pytest.fixture
def record(monkeypatch):
    """The record of checked models and the evidence file, as lists that a test changes."""
    out = SimpleNamespace(rows=[], evidence=[])
    monkeypatch.setattr(camera_checks, "read_rows", lambda path=None: list(out.rows))
    monkeypatch.setattr(camera_checks, "read_evidence", lambda path=camera_checks.EVIDENCE_PATH: list(out.evidence))
    return out


@pytest.fixture
def gate(hung_setup, record):
    """The real manager behind stand-in groups; no detection may run; the switch on."""
    ns = hung_setup
    ns.record = record
    ns.use(Detection(ns.manager, no_detection))

    def detected(*cameras):
        ns.manager.detected_cameras = {camera.camera_id: camera for camera in cameras}

    ns.detected = detected
    ns.manager.ask_unchecked = True
    return ns


async def apply(ns, *cameras, unchecked=None, not_now=()):
    """(status, detail of a refusal): `create_or_update_camera_group` of these cameras."""
    options = {} if unchecked is None and not not_now else dict(
        unchecked=unchecked, not_now_models=[model(camera) for camera in not_now])
    try:
        await ns.manager.create_or_update_camera_group(
            {camera.camera_id: _config(camera, n) for n, camera in enumerate(cameras)}, **options)
    except RequestRefused as refused:
        return refused.status_code, refused.detail
    return 200, None


def refused_ids(detail) -> list:
    return [item["camera_ids"] for item in detail["models"]]


def opened(ns) -> set:
    return {camera_id for camera_id, _ in ns.opened}


async def test_t_cert_360_the_switch_is_off_by_default(hung_setup, record):
    """T-CERT-360, 2.5.1 item 1 [U Q1615]: with the switch at its default the apply opens an unchecked camera; with
    `True`, an apply that adds a second unchecked camera to the group gets 409 and opens nothing."""
    ns = hung_setup
    ns.use(Detection(ns.manager, no_detection))
    a, b = cam("a", product_id=1), cam("b", product_id=2)
    ns.manager.detected_cameras = {camera.camera_id: camera for camera in (a, b)}
    assert await apply(ns, a) == (200, None) and opened(ns) == {a.camera_id}
    ns.manager.ask_unchecked = True
    status, detail = await apply(ns, a, b)
    assert status == 409 and refused_ids(detail) == [[b.camera_id]], detail
    assert opened(ns) == {a.camera_id}
    assert CameraGroupManager(global_kill_flag=multiprocessing.Value("b", False),
                              worker_registry=Mock(spec=WorkerRegistry)).ask_unchecked is False


async def test_t_cert_361_a_refusal_then_not_now_then_the_set_stays(gate, record):
    """T-CERT-361, 2.5.1 items 3 to 6 [U Q1603]: the 409 names the unchecked model B only, changes nothing, and
    "Not now" for B opens A and B; after a close, the same apply with no field opens them (the set stays)."""
    a, b = cam("a", product_id=1), cam("b", product_id=2)
    gate.detected(a, b)
    record.rows.append(row(a))
    status, detail = await apply(gate, a, b)
    assert status == 409
    assert set(detail) == {"code", "models", "message"} and detail["code"] == "camera-unchecked"
    assert detail["models"] == [{"device": "feed:0002", "product": None, "name": "b", "camera_ids": [b.camera_id]}]
    assert isinstance(detail["message"], str) and detail["message"]
    assert gate.opened == [] and not gate.manager.camera_groups and not gate.manager.creating
    assert not gate.manager.opening_camera_ids and not gate.manager.not_now_models
    assert await apply(gate, a, b, unchecked="not-now", not_now=[b]) == (200, None)
    assert opened(gate) == {a.camera_id, b.camera_id}
    gate.manager.camera_groups.clear()
    gate.opened.clear()
    assert await apply(gate, a, b) == (200, None) and opened(gate) == {a.camera_id, b.camera_id}


async def test_t_cert_362_not_now_admits_only_the_named_model_of_the_request(gate, record):
    """T-CERT-362, 2.5.1 items 5 and 6 [U Q1603]: "Not now" for B in a request of B and C refuses C and keeps only B;
    a named model that the request does not hold is not kept; one USB id with two product texts is two models; a
    value other than "not-now" gets 422."""
    a = cam("a", product_id=1)
    b, c = cam("b", product_id=2), cam("c", product_id=3)
    d1, d2 = cam("d1", product_id=4, product="Cam D one"), cam("d2", product_id=4, product="Cam D two")
    gate.detected(a, b, c, d1, d2)
    record.rows.append(row(a))
    status, detail = await apply(gate, b, c, unchecked="not-now", not_now=[b])
    assert status == 409 and refused_ids(detail) == [[c.camera_id]]
    assert gate.manager.not_now_models == {("feed:0002", None)}
    status, detail = await apply(gate, d2, unchecked="not-now", not_now=[d1, a])
    assert status == 409 and detail["models"] == [{"device": "feed:0004", "product": "Cam D two", "name": "Cam D two",
                                                   "camera_ids": [d2.camera_id]}]
    assert gate.manager.not_now_models == {("feed:0002", None)}, "a named model that is not in the request"
    assert await apply(gate, b) == (200, None)
    for value in ("checked", "Not now", ""):
        status, detail = await apply(gate, c, unchecked=value)
        assert status == 422, value
    assert opened(gate) == {b.camera_id}


async def test_t_cert_363_the_gate_examines_only_the_marked_cameras_that_the_request_adds(gate, record):
    """T-CERT-363, 2.5.1 item 3: a camera with no backend, one with no USB id, one of a `verified` model, a hung
    camera, an open camera whose record row went, and an unselected camera of the group that the request selects
    again are not examined; each 409 names only the unchecked control camera X."""
    x = cam("x", product_id=9)
    plain = _camera("plain", vendor_id=0xFEED, product_id=5, modes_read=True)  # no backend: not marked
    nousb = _camera("nousb", backend=BACKEND, modes_read=True)
    good = cam("good", product_id=6)
    hung = cam("hung", product_id=7)
    a, u = cam("a", product_id=1), cam("u", product_id=8)
    gate.detected(x, plain, nousb, good, hung, a, u)
    record.evidence.append({**row(good), "state": "verified"})
    gate.manager.hung_camera_ids.add(hung.camera_id)
    status, detail = await apply(gate, plain, nousb, good, hung, x)
    assert status == 409 and refused_ids(detail) == [[x.camera_id]], detail
    record.rows.append(row(a))
    gate.manager.ask_unchecked = False
    assert await apply(gate, a, u) == (200, None)
    group = gate.groups[-1]
    group.cameras.removed_statuses[u.camera_id] = group.cameras.orchestrator.camera_statuses.pop(u.camera_id)
    del group.configs[u.camera_id]  # u is unselected (8.3)
    gate.manager.ask_unchecked = True
    record.rows.clear()  # the row of the open camera a goes
    status, detail = await apply(gate, a, u, x)
    assert status == 409 and refused_ids(detail) == [[x.camera_id]], detail
    status, _ = await apply(gate, a, u, x, hung, unchecked="not-now", not_now=[x])
    assert status == 200 and hung.camera_id not in opened(gate) and {u.camera_id, x.camera_id} <= opened(gate)


async def test_t_cert_364_the_server_reads_the_record_again(gate, record, tmp_path, monkeypatch):
    """T-CERT-364, 2.5.1 item 7 [U Q1603]: a model that the record holds after a 409, with no detection between, opens;
    after `refresh_checked()` it is not in `unchecked_models()`; with a record that does not parse, each marked model
    is refused."""
    a, b = cam("a", product_id=1), cam("b", product_id=2)
    gate.detected(a, b)
    record.rows.append(row(a))
    assert (await apply(gate, a, b))[0] == 409
    assert [item["device"] for item in gate.manager.unchecked_models()] == ["feed:0002"]
    record.rows.append(row(b))
    assert await apply(gate, a, b) == (200, None)
    gate.manager.refresh_checked()
    assert gate.manager.unchecked_models() == []
    bad = tmp_path / "camera_checks.json"
    bad.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(camera_checks, "read_rows",
                        lambda path=None: camera_checks._read(bad, "rows", lambda data: data.get("format") == 1))
    gate.manager.camera_groups.clear()
    status, detail = await apply(gate, a, b)
    assert status == 409 and refused_ids(detail) == [[a.camera_id], [b.camera_id]]


async def test_t_cert_365_the_read_only_check_gives_the_refusal(gate, record):
    """T-CERT-365, 2.5.1 item 8: `unchecked_refusal` gives the detail of the 409, or None with "Not now" or with the
    switch off; it keeps no model, starts no detection and opens no camera."""
    a, b = cam("a", product_id=1), cam("b", product_id=2)
    gate.detected(a, b)
    record.rows.append(row(a))
    configs = {camera.camera_id: _config(camera, n) for n, camera in enumerate((a, b))}
    detail = gate.manager.unchecked_refusal(configs)
    status, refused = await apply(gate, a, b)
    assert status == 409 and detail == refused
    assert gate.manager.unchecked_refusal(configs, "not-now", [model(b)]) is None
    assert gate.manager.not_now_models == set()
    gate.manager.ask_unchecked = False
    assert gate.manager.unchecked_refusal(configs) is None
    assert gate.opened == [] and not gate.manager.camera_groups


async def test_t_cert_366_unchecked_models_uses_the_stored_marks_and_the_plan_labels(gate, record, monkeypatch):
    """T-CERT-366, host-api.md 6b: one item for each unchecked model in the order of the detection, with the label of
    `details.unchecked` of the plan for the same devices; no virtual camera; `not_now` after a "Not now"; no firmware
    read."""
    a = cam("a", product_id=1, product="Cam A")
    b1, b2 = cam("b1", product_id=2, product="Cam B"), cam("b2", product_id=2, product="Cam B")
    virtual = cam("v", product_id=3, product="Cam V", virtual=True)
    plain = _camera("plain", vendor_id=0xFEED, product_id=5)
    devices = [a, b1, virtual, plain, b2]
    gate.detected(*devices)
    record.rows.append(row(a))
    monkeypatch.setattr(identity, "model_product", lambda device, terms=(): device.product)
    planned = run.plan("quick", devices=devices, private_terms=())["details"]["unchecked"]
    gate.manager.refresh_checked()

    def no_read(*args, **kwargs):
        raise AssertionError("a firmware read")

    monkeypatch.setattr(identity, "model_product", no_read)
    monkeypatch.setattr(identity, "firmware_text", no_read)
    items = gate.manager.unchecked_models()
    assert [item["label"] for item in items] == [u["label"] for u in planned if u["device"] == "feed:0002"]
    assert items == [{"device": "feed:0002", "product": "Cam B", "name": "Cam B", "label": items[0]["label"],
                      "camera_ids": [b1.camera_id, b2.camera_id], "not_now": False}]
    gate.manager.not_now_models.add(("feed:0002", "Cam B"))
    assert gate.manager.unchecked_models()[0]["not_now"] is True


async def test_t_cert_367_camera_ids_for_labels_takes_each_camera_of_the_model(gate, record):
    """T-CERT-367, host-api.md 6b [U Q1604]: the fallback (a) takes each camera of the model of a label from the
    stored detection and from a fresh device list; a model that neither holds takes each camera of its USB id; a
    `nousb` label each camera with no USB id; None each camera that is not virtual. A failed device list leaves the
    stored detection."""
    m1, m2 = cam("m1", product_id=1, product="Cam M"), cam("m2", product_id=1, product="Cam M")
    n1, n2 = cam("n1", product_id=2), cam("n2", product_id=2)
    nousb = _camera("nousb", backend=BACKEND)
    virtual = cam("v", product_id=3, virtual=True)
    gate.detected(m1, n1, n2, nousb, virtual)
    fresh = [m2, n1]
    gate.use(Detection(gate.manager, lambda k, kwargs: list(fresh)))

    def label(camera, product=None, n=0):
        return f"{identity.model_name(BACKEND, camera.vendor_id, camera.product_id, product)}.{n}"

    ids = gate.manager.camera_ids_for_labels
    assert ids([label(m1, "Cam M")]) == {m1.camera_id, m2.camera_id}
    assert ids([label(n1, n=1)]) == {n1.camera_id, n2.camera_id}
    assert ids([label(m1, "Another text")]) == {m1.camera_id, m2.camera_id}, "the USB id of a model in no list"
    assert ids([label(nousb)]) == {nousb.camera_id}
    assert ids(None) == {m1.camera_id, m2.camera_id, n1.camera_id, n2.camera_id, nousb.camera_id}
    assert ids([]) == set()
    every = {m1.camera_id, m2.camera_id, n1.camera_id, n2.camera_id, nousb.camera_id}
    for bad in ("garbage", "cam.x.0", "cam.v4l2.feed.0", "cam.v4l2.zzzz-0001.0", "cam.v4l2.feed-0001-ab.0",
                "cam.v4l2.feed-0001.x", "cam..feed-0001.0", None, 7):  # no known form: fail closed (review L5)
        assert ids([label(m1, "Cam M"), bad]) == every, bad
    gate.use(Detection(gate.manager, no_detection))
    assert ids([label(m1, "Cam M")]) == {m1.camera_id}


async def test_t_cert_369_create_and_start_runs_the_same_gate(gate, record):
    """T-CERT-369, 2.5.1 item 2: `create_and_start_camera_group` refuses an unchecked camera with the 409 of item 4 and
    makes no group."""
    b = cam("b", product_id=2)
    gate.detected(b)
    with pytest.raises(RequestRefused) as refused:
        await gate.manager.create_and_start_camera_group({b.camera_id: _config(b, 0)})
    assert refused.value.status_code == 409 and refused_ids(refused.value.detail) == [[b.camera_id]]
    assert gate.opened == [] and not gate.manager.camera_groups


def test_t_cert_361_the_router_answers_the_detail_as_json(real_router, record, monkeypatch):
    """T-CERT-361 and T-CERT-362 at the router: the 409 is `{"detail": {...}}`; a value of `unchecked` other than
    "not-now" gets 422. No group is made (a stand-in start fails the test) and no detection runs."""
    client, manager = real_router

    async def no_start(*args, **kwargs):
        raise AssertionError("a group was made")

    monkeypatch.setattr(manager, "_create_and_start", no_start)
    monkeypatch.setattr(manager, "_check_request", lambda configs, group: ([], True))
    module = __import__("sys").modules[CameraGroupManager.__module__]
    monkeypatch.setattr(module, "detect_available_cameras", Mock(side_effect=AssertionError("a detection")))
    b = cam("b", product_id=2)
    manager.detected_cameras = {b.camera_id: b}
    manager.ask_unchecked = True
    body = {"camera_configs": {b.camera_id: json.loads(_config(b, 0).model_dump_json())}}
    response = client.post("/skellycam/camera/group/apply", json=body)
    assert response.status_code == 409, response.text
    assert response.json()["detail"]["code"] == "camera-unchecked"
    assert response.json()["detail"]["models"][0]["camera_ids"] == [b.camera_id]
    response = client.post("/skellycam/camera/group/apply", json={**body, "unchecked": "checked"})
    assert response.status_code == 422, response.text


# ---------------------------------------------------------------------------
# T-CERT-368: `wedged_out` of certify (2.4) [U Q1604, Q1616]
# ---------------------------------------------------------------------------

class StandInSession:
    """The session of a run whose `_drive` the test gives: it opens nothing."""

    def __init__(self, *args):
        pass

    def finish(self):
        return False

    def stop(self, mode="kill"):
        pass

    def exit_code(self):
        return None


ROLES = ("wedged", "stalled", "unclosed", "not_restored", "healthy", "in_open", "running")


def held_run(monkeypatch, tmp_path, drive, level="quick"):
    """A quick `run()` of one stand-in camera for each role of ROLES, each its own model; `drive(rows, label)` writes
    the rows and gives the `_Driven`. Returns (the report or the error, the held IDs, the role of each ID, the texts of
    the report, the record and the progress)."""
    devices = [_camera(role, vendor_id=0xFEED, product_id=n + 1) for n, role in enumerate(ROLES)]
    names = dict(zip(ROLES, (label for label, _, _ in identity.camera_units(devices, BACKEND, ()))))
    monkeypatch.setattr(session_host, "_ThreadSession", StandInSession)
    monkeypatch.setattr(session_host, "_drive", lambda session, rows, *args, **kwargs: drive(rows, names))
    held, messages = set(), []
    checks = tmp_path / "camera_checks.json"
    try:
        result = run.run(level, progress=messages.append, devices=devices, manager=object(),
                         recording_folder=tmp_path / "recordings", checks_path=checks,
                         evidence_path=tmp_path / "evidence.json", wedged_out=held)
    except Exception as error:  # noqa: BLE001 — the test checks the error
        result = error
    texts = [json.dumps(result) if isinstance(result, dict) else "", json.dumps(messages),
             checks.read_text(encoding="utf-8") if checks.exists() else ""]
    return result, held, {d.camera_id: role for d, role in zip(devices, ROLES)}, texts


def driven(stop, clean, facts=None, pending=()):
    return session_host._Driven(current=None, stop=stop, error=None, pending=list(pending), clean=clean,
                                facts={**dict(touched=[], before={}, release={}, prior={}, unclosed=[]),
                                       **(facts or {})})


def opens(rows, names, roles, result="pass", reason=None):
    for role in roles:
        rows[f"{names[role]}:opens"] = check_rows._row(f"{names[role]}:opens", result, reason)


def assert_no_id(held_ids, texts):
    import re

    for camera_id in held_ids:
        for text in texts:
            assert not re.search(rf"(?<![0-9A-Za-z]){camera_id}(?![0-9A-Za-z])", text), camera_id


def test_t_cert_368_a_clean_run_holds_only_the_cameras_that_certify_never_opens_again(monkeypatch, tmp_path):
    """T-CERT-368, 2.4 [U Q1616]: after a clean end, the `camera-wedged` camera, the `stalled` camera and the camera
    whose close did not end are held; the camera whose restore failed and the healthy cameras are not."""
    def drive(rows, names):
        opens(rows, names, [r for r in ROLES if r != "stalled"])
        opens(rows, names, ["stalled"], "fail", "stalled")
        return driven(None, True, dict(
            touched=list(names.values()), unclosed=[names["unclosed"]],
            release={names["wedged"]: "camera-wedged", names["not_restored"]: "camera-not-restored",
                     names["unclosed"]: "camera-not-restored"}))

    result, held, roles, texts = held_run(monkeypatch, tmp_path, drive)
    assert isinstance(result, dict), result
    assert {roles[camera_id] for camera_id in held} == {"wedged", "stalled", "unclosed"}
    assert_no_id(roles, texts)


def test_t_cert_368_a_cancel_holds_the_cameras_in_their_open_or_with_a_step_running(monkeypatch, tmp_path):
    """T-CERT-368, 2.4, 8.3 [U Q1616]: after a cancel, the camera in its open and the camera with a step running are
    held; the others are not."""
    def drive(rows, names):
        opens(rows, names, [r for r in ROLES if r != "in_open"])
        return driven("cancelled", False, dict(touched=list(names.values())),
                      pending=[f"{names['running']}:rate"])

    result, held, roles, texts = held_run(monkeypatch, tmp_path, drive)
    assert isinstance(result, dict), result
    assert {roles[camera_id] for camera_id in held} == {"in_open", "running"}
    assert_no_id(roles, texts)


@pytest.mark.parametrize("stop", ["timed-out", "crashed", "bad-output", "abandoned"])
def test_t_cert_368_a_stop_that_is_a_fault_holds_each_camera_of_each_selected_model(monkeypatch, tmp_path, stop):
    """T-CERT-368, 2.4 [U Q1604]: after a time-out, a crash, output that is not a result or an abandon, each camera of
    each selected model is held."""
    def drive(rows, names):
        opens(rows, names, ROLES)
        return driven(stop, False, dict(touched=list(names.values())))

    result, held, roles, texts = held_run(monkeypatch, tmp_path, drive)
    assert isinstance(result, dict), result
    assert held == set(roles)
    assert_no_id(roles, texts)


def test_t_cert_368_a_raise_during_the_session_holds_each_camera_and_goes_on(monkeypatch, tmp_path):
    """T-CERT-368, 2.4 [U Q1604] (review B2): an exception that leaves the session loses its facts; each camera of
    each selected model is held, and the exception goes on to the caller."""
    def drive(rows, names):
        raise RuntimeError("the session failed")

    result, held, roles, texts = held_run(monkeypatch, tmp_path, drive)
    assert isinstance(result, RuntimeError), result
    assert held == set(roles)
    assert_no_id(roles, texts)


def test_phase_g_runs_before_the_summary_items_of_the_new_checks(monkeypatch, tmp_path):
    """2.4, 3.7 (review of the merge of fork PR 4): phase G restores the touched cameras after a stop that is not
    clean before the `usb-controller` and `codec` items are made, so a raise in that code cannot skip the restore."""
    from skellycam.core.certify import phase_g

    calls = []

    def phase(*args, **kwargs):
        calls.append(args[3])  # the stop
        return set()

    def broken(*args, **kwargs):
        raise RuntimeError("the items failed")

    def drive(rows, names):
        opens(rows, names, ROLES)
        return driven("cancelled", False, dict(touched=list(names.values())), pending=[f"{names['running']}:rate"])

    monkeypatch.setattr(phase_g, "_phase_g", phase)
    monkeypatch.setattr(check_rows, "_usb_controller_items", broken)
    result, held, roles, texts = held_run(monkeypatch, tmp_path, drive)
    assert isinstance(result, RuntimeError), result  # the error still goes to the caller
    assert calls == ["cancelled"]


# ---------------------------------------------------------------------------
# T-CERT-410: a cancelled or abandoned check writes no record row (2.5) [U Q1702]
# ---------------------------------------------------------------------------

def record_rows(tmp_path):
    checks = tmp_path / "camera_checks.json"
    return json.loads(checks.read_text(encoding="utf-8"))["rows"] if checks.exists() else []


def judged_run(monkeypatch, tmp_path, stop, clean=False):
    """A quick `run()` of the stand-in units of T-CERT-368, each with `opens` `pass`, that ends with `stop`."""
    def drive(rows, names):
        opens(rows, names, ROLES)
        return driven(stop, clean, dict(touched=list(names.values())))

    result, _, _, _ = held_run(monkeypatch, tmp_path, drive)
    assert isinstance(result, dict), result
    return result


@pytest.mark.parametrize("stop", ["cancelled", "abandoned"])
def test_t_cert_410_a_cancelled_or_abandoned_check_writes_no_record_row(monkeypatch, tmp_path, stop):
    """T-CERT-410, 2.5 [U Q1702]: each unit opened and judged `opens`, then the person cancels (or the app abandons):
    no record row, so each model stays unchecked and the pop-up comes again."""
    judged_run(monkeypatch, tmp_path, stop)
    assert record_rows(tmp_path) == []


@pytest.mark.parametrize(("stop", "clean"), [("over-budget", False), (None, True)])
def test_t_cert_410_a_check_with_no_cancel_still_counts(monkeypatch, tmp_path, stop, clean):
    """T-CERT-410, 2.5 [U Q1702]: the end of the quick budget and an end with no stop still write a row for each
    model, `partial` included, as before."""
    judged_run(monkeypatch, tmp_path, stop, clean)
    rows = record_rows(tmp_path)
    assert len(rows) == len(ROLES), rows
    assert {row["item"] for row in rows} <= {"pass", "fail", "partial"} and "partial" in {r["item"] for r in rows}


def test_t_cert_410_an_earlier_row_stays_after_a_cancelled_check(monkeypatch, tmp_path):
    """T-CERT-410, 2.5 [U Q1702]: a cancelled check leaves the record file as it was, so an earlier row of the same
    model stays valid."""
    judged_run(monkeypatch, tmp_path, None, clean=True)
    checks = tmp_path / "camera_checks.json"
    data = json.loads(checks.read_text(encoding="utf-8"))
    data["rows"] = [dict(row, item="pass") for row in data["rows"]]  # an earlier pass of each model
    checks.write_text(json.dumps(data), encoding="utf-8")
    before = checks.read_bytes()
    judged_run(monkeypatch, tmp_path, "cancelled")
    assert (tmp_path / "camera_checks.json").read_bytes() == before


def test_phase_g_runs_after_a_raise_in_the_disk_check(monkeypatch, tmp_path):
    """2.4, 3.6.11 (review of the merge of fork PR 4): a raise in the preparation of `system:disk` (here the loads)
    gives the row `not-run` `raised` with the fact `error`, and phase G still restores the cameras after a session
    that did not end clean."""
    from skellycam.core.certify import phase_g

    calls = []

    def phase(*args, **kwargs):
        calls.append(args[3])  # the stop
        return set()

    def broken(*args, **kwargs):
        raise RuntimeError("the loads failed")

    def drive(rows, names):
        opens(rows, names, ROLES)
        return driven(None, False, dict(touched=list(names.values())))

    monkeypatch.setattr(phase_g, "_phase_g", phase)
    monkeypatch.setattr(run, "_disk_loads", broken)
    result, held, roles, texts = held_run(monkeypatch, tmp_path, drive, level="full")
    assert isinstance(result, dict), result
    assert calls == [None]
    row = next(c for c in result["checks"] if c["name"] == catalog.DISK)
    assert (row["result"], row["reason"], row["facts"]["error"]) == ("not-run", "raised", "RuntimeError")


@pytest.mark.parametrize("outcome", ["cancelled", "halted"])
def test_t_cert_368_an_opencv_probe_that_a_cancel_stops_is_held(monkeypatch, outcome):
    """T-CERT-368, 2.4, 10.8 [U CR34]: a camera of the OpenCV block whose probe was killed at a cancel (`cancelled`)
    is held, and its row stays `camera-not-restored`; a probe that ended by itself after its halt (`halted`, no code)
    holds no camera and gives no row."""
    device = _camera("o", vendor_id=0xFEED, product_id=1)
    monkeypatch.setattr(opencv_block, "_opencv_camera", lambda *args: (outcome, None, []))
    held = set()
    unit = dict(label="cam.opencv.feed-0001.0", device=device, name="Fake camera", product=None, kind="rate")
    cleanup, _ = opencv_block.opencv_block([unit], BACKEND, {}, run._Stops(None, None), run._Progress(None, "full"),
                                           {}, {}, held=held)
    if outcome == "cancelled":
        assert held == {device.camera_id}
        assert [(row["name"], row["reason"]) for row in cleanup] == [("release:cam.opencv.feed-0001.0",
                                                                      "camera-not-restored")]
    else:
        assert held == set() and cleanup == []


def test_t_cert_368_the_fact_unclosed_reaches_the_caller():
    """T-CERT-368, 2.4: the session fact `unclosed` is well formed and `_drive` keeps it."""
    from skellycam.tests.certify.test_certify_review import FakeSession

    session = FakeSession([("fact", ("unclosed", "cam.x.0")), ("end", None)])
    out = session_host._drive(session, {}, run._Progress(None, "quick"), run._Stops(None, None), 10 ** 12,
                              "over-budget")
    assert out.stop is None and out.facts["unclosed"] == ["cam.x.0"]


def test_t_cert_368_a_close_that_did_not_end_holds_the_camera(monkeypatch, tmp_path, caplog):
    """T-CERT-368, 2.4 with T-CERT-179: the session names the camera whose process did not end (`unclosed`); its raise
    is a crash, so each camera of each selected model is held."""
    from skellycam.tests.certify.test_certify_close import process_runs, run_close

    seen, facts, real = [], [], session_host._drive

    def spy(*args, **kwargs):
        out = real(*args, **kwargs)
        facts.append(out.facts)
        return out

    def plant(app, group, first):
        seen.append(first)
        return process_runs(app, group, first)

    monkeypatch.setattr(session_host, "_drive", spy)
    held = set()
    report, (first, second), error = run_close(monkeypatch, tmp_path, caplog, plant, wedged_out=held)
    assert error == "CamerasNotClosed" and facts[0]["unclosed"] == [first]
    assert seen[0] in held and len(held) == 2
    assert_no_id(held, [json.dumps(report)])


LINK = "\\\\?\\usb#vid_feed&pid_0001&mi_00#7&1a2b3c4d&0&0000#{e5323777-f976-4f5b-9b55-b94699c46e44}\\global"


def hang_run(monkeypatch, tmp_path, held, level="quick", named=True, hang_s=0.0, reading=True, kills=None,
             unkillable=False, listed=(), events=None, busy=False, start_s=0.0, at_kill="end", log=None, **options):
    """`run()` with a stand-in for its own detection. With `hang_s` 0 the detection ends at once with a hang that names
    camera 3e2f (or no camera). Else its stand-in child reads the modes of `LINK` (or reads no camera) until
    `kill_tree` ends it (not with `unkillable`) or for `hang_s`; a child that a kill ends names `LINK`, as
    `_hung_camera` does. The device list with no modes of the plan gives `listed`. `kills` gets each pid of
    `kill_tree`, and `events` gets "kill" in the order of the progress messages. `start_s`: the child is still in its
    start for this long, and a `progress["kill"]` set before its end kills it there, as `in_child` does; `log` gets
    "killed at its start" or "read". `at_kill`: "late-alive", the `alive` link of the read comes 0.3 s after the kill
    (a message that the reader had not read yet); "devices", the answer with the devices comes at the kill. Returns the
    report, or the error that the run raised."""
    import itertools
    import threading

    from skellycam.core.camera.capture.media_foundation import detect
    from skellycam.core.camera.capture.source import CaptureFailure

    children, pids = {}, itertools.count(4000)
    kills = [] if kills is None else kills

    def hang(*, modes=True, progress=None, **_):
        if progress is None:  # `_enumerate`: the device list with no modes
            return list(listed)
        if not hang_s:
            failure = CaptureFailure("detection", "the mode list did not answer in 5 s", hung=True, code="hung")
            if named:
                failure.hung_camera_id = "3e2f"
            raise failure
        log_ = [] if log is None else log
        time.sleep(start_s)
        child = SimpleNamespace(pid=next(pids), ended=threading.Event())
        children[child.pid] = child
        progress["child"] = child
        if progress.get("kill"):
            log_.append("killed at its start")
            raise CaptureFailure("detection", "the detection process did not answer in 7 s", code="hung")
        progress["alive"] = LINK if reading and modes and at_kill != "late-alive" else None
        log_.append("read")
        if not child.ended.wait(hang_s):
            return []
        if at_kill == "devices":
            return [_camera("answered", vendor_id=0xFEED, product_id=1)]
        if at_kill == "late-alive":
            time.sleep(0.3)
            progress["alive"] = LINK
            time.sleep(3.0)
            return []
        failure = CaptureFailure("detection", "the detection process ended with code 1", code="process-ended")
        if progress["alive"]:
            failure.hung_camera_id = detect.camera_id_of(progress["alive"])
        raise failure

    def kill_tree(pid, real=processes.kill_tree):
        if pid not in children:  # a real child of the run, for example of its git read
            return real(pid)
        kills.append(pid)
        if events is not None:
            events.append("kill")
        if not unkillable:
            children[pid].ended.set()

    monkeypatch.setattr(detect, "detect_media_foundation_cameras", hang)
    monkeypatch.setattr(processes, "kill_tree", kill_tree)
    monkeypatch.setattr(identity, "system_backend", lambda: "media-foundation")
    monkeypatch.setattr(run, "_group_open", lambda: busy)
    if events is not None:
        options["progress"] = lambda message: events.append(message["state"])
    try:
        return run.run(level, checks_path=tmp_path / "camera_checks.json", evidence_path=tmp_path / "evidence.json",
                       recording_folder=tmp_path / "recordings", wedged_out=held, **options)
    except Exception as error:  # noqa: BLE001 — the test checks the error
        return error


@pytest.mark.parametrize("level", ["quick", "full"])
@pytest.mark.parametrize("named", [True, False], ids=["named", "no-camera"])
def test_t_cert_368_a_mode_read_hang_in_the_detection_of_the_run_is_held(monkeypatch, tmp_path, named, level):
    """T-CERT-368, 2.4 [U Q1604] (review K1): a mode read that hangs in the detection of the run names its camera
    (`hung_camera_id`); that camera is held, also in `full`, where the hang stops the run as `timed-out`, and its ID is
    not in the report. A hang that names no camera came in the device list, which activates no camera: it holds
    nothing."""
    held = set()
    report = hang_run(monkeypatch, tmp_path, held, level, named)
    assert isinstance(report, dict), report
    detect_row = next(check for check in report["checks"] if check["name"] == "detect")
    assert (detect_row["result"], detect_row["reason"]) == ("fail", "timed-out")
    assert held == ({"3e2f"} if named else set())
    assert_no_id({"3e2f"}, [json.dumps(report)])


@pytest.mark.parametrize("case", ["abandoned", "raise"])
def test_t_cert_368_a_detection_hang_stays_held_after_an_abandon_or_a_raise(monkeypatch, tmp_path, case):
    """T-CERT-368, 2.4 [U Q1604] (review K1, round 3): an abandon that comes after the hung detection, or a raise of
    the run after it, still holds the hung camera."""
    import threading

    held, options = set(), {}
    if case == "abandoned":  # the abandon comes after the detection ended, when the run builds its context
        options["abandon"] = abandon = threading.Event()
        context = run._Context
        monkeypatch.setattr(run, "_Context", lambda *args: (abandon.set(), context(*args))[1])
    else:
        monkeypatch.setattr(run, "_Context", Mock(side_effect=RuntimeError("the run failed")))
    result = hang_run(monkeypatch, tmp_path, held, **options)
    assert isinstance(result, RuntimeError if case == "raise" else dict), result
    assert held == {"3e2f"}


def stop_soon(seconds=0.2):
    import threading

    stop = threading.Event()
    timer = threading.Timer(seconds, stop.set)
    timer.daemon = True
    timer.start()
    return stop


def stop_options(stop) -> dict:
    """The options of `run()` for a stop that comes while the detection still reads: a cancel, an abandon or the end
    of the budget of quick."""
    return dict(cancel={"cancel": stop_soon()}, abandon={"abandon": stop_soon()}, budget={"budget_s": 0.2})[stop]


@pytest.mark.parametrize("unkillable", [False, True], ids=["killed", "kill-does-not-end-it"])
@pytest.mark.parametrize("reading", [True, False], ids=["reading", "reading-none"])
@pytest.mark.parametrize("stop", ["cancel", "abandon", "budget"])
def test_t_cert_370_a_stop_during_a_mode_read_kills_the_detection_and_holds_only_its_camera(
        monkeypatch, tmp_path, stop, reading, unkillable):
    """T-CERT-370, 2.4 and 9.3 [U Q1621]: a detection of the run that still runs at the end of the run is killed at
    once with its tree, after "cleaning-up". Only the camera that it was reading at the kill is held (none when it read
    none), also when the kill does not end the child; no other camera of the device list is held, and the run does not
    wait for the read."""
    from skellycam.core.camera.capture.media_foundation import detect

    held, kills, events = set(), [], []
    other = _camera("other", vendor_id=0xFEED, product_id=2)
    t0 = time.monotonic()
    report = hang_run(monkeypatch, tmp_path, held, hang_s=30.0, reading=reading, kills=kills, unkillable=unkillable,
                      listed=[other], events=events, **stop_options(stop))
    assert isinstance(report, dict), report
    assert time.monotonic() - t0 < 5.0, "the run waits for the read"
    assert kills == [4000]
    assert held == ({detect.camera_id_of(LINK)} if reading else set())
    assert events.index("cleaning-up") < events.index("kill") and events.count("cleaning-up") == 1, events
    assert_no_id({detect.camera_id_of(LINK)}, [json.dumps(report)])


def test_t_cert_370_a_child_still_in_its_start_at_the_end_of_the_run_is_killed_there(monkeypatch, tmp_path):
    """T-CERT-370, 2.4 [U Q1621] (review L-b 1): a cancel while the child of the detection is still in its start (no
    `progress["child"]` yet) sets `progress["kill"]`, so the child dies at its start and reads no camera."""
    held, kills, log = set(), [], []
    report = hang_run(monkeypatch, tmp_path, held, hang_s=30.0, kills=kills, start_s=2.0, log=log, cancel=stop_soon())
    assert isinstance(report, dict), report
    deadline = time.monotonic() + 10
    while not log and time.monotonic() < deadline:
        time.sleep(0.02)
    assert log == ["killed at its start"]
    assert (kills, held) == ([], set())


def test_t_cert_370_an_alive_link_that_comes_after_the_kill_is_held(monkeypatch, tmp_path):
    """T-CERT-370, 2.4 [U Q1621] (review L-b 2): the reader gets the `alive` link of the read only after the kill (it
    was still in the pipe); the wait of `DRAIN_S` takes it, so that camera is held."""
    from skellycam.core.camera.capture.media_foundation import detect

    held = set()
    report = hang_run(monkeypatch, tmp_path, held, hang_s=30.0, at_kill="late-alive", cancel=stop_soon())
    assert isinstance(report, dict), report
    assert held == {detect.camera_id_of(LINK)}


def test_t_cert_370_a_detection_that_answers_at_the_kill_holds_nothing(monkeypatch, tmp_path):
    """T-CERT-370, 2.4 [U Q1621] (review L-b 3): the answer with the devices comes at the kill; the detection ended, so
    the camera of its last `alive` link is not held."""
    held, kills = set(), []
    report = hang_run(monkeypatch, tmp_path, held, hang_s=30.0, at_kill="devices", kills=kills, cancel=stop_soon())
    assert isinstance(report, dict), report
    assert (kills, held) == ([4000], set())


def test_t_cert_370_a_run_with_no_wedged_out_has_no_kill_step(monkeypatch, tmp_path):
    """T-CERT-370, 2.4 (review L4): with `wedged_out` None the run neither kills its detection nor waits for it."""
    kills = []
    t0 = time.monotonic()
    report = hang_run(monkeypatch, tmp_path, None, hang_s=30.0, kills=kills, cancel=stop_soon())
    assert isinstance(report, dict), report
    assert time.monotonic() - t0 < 5.0
    assert kills == []


def test_t_cert_370_a_refused_run_kills_and_holds_nothing_of_its_device_list(monkeypatch, tmp_path):
    """T-CERT-370, 2.4 (review L2): a run that a group of this process refuses runs a detection with no modes; at a
    cancel during that list, nothing is killed and nothing is held."""
    held, kills = set(), []
    report = hang_run(monkeypatch, tmp_path, held, hang_s=1.0, kills=kills, busy=True, cancel=stop_soon())
    assert isinstance(report, dict), report
    assert (kills, held) == ([], set())


def test_t_cert_370_an_interrupt_in_the_kill_step_loses_no_held_camera(monkeypatch, tmp_path):
    """T-CERT-370, 2.4 (review L1): `wedged_out` gets the IDs before the kill step, so a KeyboardInterrupt in that
    step loses no ID that the run already knew."""
    held = set()
    monkeypatch.setattr(run, "_kill_detection", Mock(side_effect=KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        hang_run(monkeypatch, tmp_path, held)
    assert held == {"3e2f"}


def test_t_cert_390_an_interrupt_in_the_cleaning_up_message_still_kills_the_detection(monkeypatch, tmp_path):
    """T-CERT-390, 2.4 and 9.3 [U Q1621]: a progress callable that raises KeyboardInterrupt at "cleaning-up" while the
    detection still reads: the kill step and the second update of `wedged_out` still run, so the detection is killed
    and the camera that it read is held; the interrupt goes to the caller."""
    from skellycam.core.camera.capture.media_foundation import detect

    held, kills = set(), []

    def progress(message):
        if message["state"] == "cleaning-up":
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        hang_run(monkeypatch, tmp_path, held, hang_s=30.0, kills=kills, cancel=stop_soon(), progress=progress)
    assert kills == [4000]
    assert held == {detect.camera_id_of(LINK)}


def test_t_cert_391_the_cleaning_up_message_after_an_early_raise(monkeypatch, tmp_path):
    """T-CERT-391, 9.6 and C 2.3: a raise of the run before it planned its checks: the "cleaning-up" message still
    comes, with the one `detect` check and no result, and no "done" message follows."""
    messages = []
    monkeypatch.setattr(run, "_Context", Mock(side_effect=RuntimeError("the run failed")))
    result = hang_run(monkeypatch, tmp_path, set(), progress=messages.append)
    assert isinstance(result, RuntimeError), result
    assert [m["state"] for m in messages] == ["starting", "running", "cleaning-up"]
    assert messages[-1] == {"package": "skellycam", "kind": "quick", "state": "cleaning-up", "step": None,
                            "checks": [{"section": None, "name": "detect", "result": None}], "done": 0,
                            "total": None, "seconds_left": None}


def opencv_run(monkeypatch, tmp_path, outcomes):
    """A full `run()` with no native camera and an OpenCV block of one camera for each item of `outcomes` (the
    outcome of its probe, its codes, or an error that the probe raises). Returns (report or error, held, devices)."""
    devices = [_camera(f"o{n}", vendor_id=0xFEED, product_id=n + 1) for n in range(len(outcomes))]
    by_id = {device.camera_id: outcome for device, outcome in zip(devices, outcomes)}

    def probe(unit, *args):
        outcome = by_id[unit["device"].camera_id]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome[0], None, list(outcome[1])

    monkeypatch.setattr(opencv_block, "_opencv_camera", probe)
    held = set()
    try:
        result = run.run("full", devices=[], opencv=dict(devices=devices), opencv_checks=True,
                         checks_path=tmp_path / "camera_checks.json", evidence_path=tmp_path / "evidence.json",
                         recording_folder=tmp_path / "recordings", wedged_out=held)
    except Exception as error:  # noqa: BLE001 — the test checks the error
        result = error
    return result, held, devices


def test_t_cert_368_the_opencv_block_reaches_wedged_out(monkeypatch, tmp_path):
    """T-CERT-368, 2.4, 10.8 (review M1): in a whole run, the OpenCV camera whose probe a cancel stopped and the one
    with a `release:<label>` row `camera-wedged` are held; a healthy one is not; no ID is in the report."""
    result, held, (cancelled, wedged, healthy) = opencv_run(
        monkeypatch, tmp_path, [("cancelled", []), ("ended", ["camera-wedged"]), ("ended", [])])
    assert isinstance(result, dict), result
    assert [(row["name"], row["reason"]) for row in result["cleanup"]] == [
        ("release:cam.opencv.feed-0001.0", "camera-not-restored"),
        ("release:cam.opencv.feed-0002.0", "camera-wedged")]
    assert held == {cancelled.camera_id, wedged.camera_id}
    assert_no_id({c.camera_id for c in (cancelled, wedged, healthy)}, [json.dumps(result)])


def test_t_cert_368_a_raise_in_the_opencv_block_holds_each_camera_of_the_block(monkeypatch, tmp_path):
    """T-CERT-368, 2.4 (review M1): a raise in the OpenCV block holds each camera of the block, also with no native
    camera, and goes on to the caller."""
    result, held, devices = opencv_run(monkeypatch, tmp_path, [("ended", []), RuntimeError("the probe failed")])
    assert isinstance(result, RuntimeError), result
    assert held == {device.camera_id for device in devices}
