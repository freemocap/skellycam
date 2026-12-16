"""T-UNX-70 to T-UNX-72, T-UNX-111 and T-UNX-112: the diagnostics of each camera, their path to the main process,
the counters of the shared loop, the frame hashes and the order of the close (specs/unix-capture.md 4.2 items 2 and
3, 4.6).

The diagnostics go on their own topic, `TopicTypes.DIAGNOSTICS` (ADR-AC5B item 24). The main process keeps
the newest dict of each camera; `serialize()` and `app_state` hold only the counter subset.

T-UNX-70 runs the fake source in real camera processes (PROCESS workers). The OpenCV fake and the case of a
dict over the limit replace module names of this process, so they run with THREAD workers. T-UNX-71 and
T-UNX-72 run with THREAD workers and the virtual clock; the spies see each ring write and each camera writer
frame.
"""

import hashlib
import json
import pickle
import threading
import time

import pytest

from skellycam.tests.capture.capture_session import (
    CaptureApp, OpenCVFakeFactory, Spies, block_payloads, capture_app, capture_logs, product, ready_app_steps)
from skellycam.tests.capture.fake_source import FakeScript

SOURCE_MODULE = "skellycam.core.camera.capture.source"
FRAME_LOG = [[k, k, 1_000_000 + k, 2_000_000 + k, 50_000 + k] for k in range(64)]


def diagnostics_of(app, camera_id):
    return app.group.diagnostics(camera_id)


@pytest.mark.capture_timing  # real camera processes: a new dict each second of real time
def test_t_unx_70_the_diagnostics_path_with_process_workers(monkeypatch):
    """T-UNX-70: a fake whose dict has 64 `frame_log` rows (and 60 hash keys of the loop) in a real camera
    process. A new dict comes each second; the accessors give the full newest dict, under 32 KiB, whole;
    `serialize()` and `app_state` hold only the counter subset; `CameraStatus.info` holds no diagnostics; no
    diagnostics message goes into `finished`."""
    source = product(SOURCE_MODULE)
    from skellycam.core.ipc.pubsub.pubsub_topics import DiagnosticsMessage, RecordingFinishedMessage

    with capture_app(monkeypatch, [FakeScript(diagnostics={"frame_log": FRAME_LOG})], workers="process",
                     warm_up_frames=20) as app:
        ready_app_steps(app)
        camera_id = app.factory.camera_ids[0]
        app.wait(lambda: diagnostics_of(app, camera_id).get("sha256_29"), "a dict with 30 hashes", timeout=30)
        seen, deadline = set(), time.monotonic() + 3.5
        while time.monotonic() < deadline:
            seen.add(diagnostics_of(app, camera_id)["frames"])
            time.sleep(0.05)
        assert len(seen) >= 3, f"{len(seen)} different dicts in 3.5 s"
        full = diagnostics_of(app, camera_id)
        assert set(full) == set(source.DIAGNOSTIC_KEYS)
        assert full["frame_log"] == FRAME_LOG
        assert all(full[f"sha256_{i:02d}"] and full[f"sha256_frame_{i:02d}"] is not None for i in range(30))
        assert len(pickle.dumps(DiagnosticsMessage(camera_id=camera_id, diagnostics=full))) < 32 * 1024
        assert app.manager.diagnostics() == {camera_id: full}
        status = app.status(camera_id)
        assert list(status["diagnostics"]) == list(source.COUNTER_KEYS)
        assert status["diagnostics"]["frames"] in seen | {full["frames"]} and status["diagnostics"]["backend"] is None
        state = json.dumps(app.manager.to_state_dict())  # the `state` of the `app_state` message
        assert "frame_log" not in state and "sha256" not in state and '"encoded_by_skellycam"' in state
        info = app.group.cameras.orchestrator.camera_statuses[camera_id].info_dict()
        assert "diagnostics" not in info and "frame_log" not in json.dumps(info)
        assert all(isinstance(message, RecordingFinishedMessage) for message in app.group.group_take.finished)


def test_t_unx_70_a_dict_over_the_limit_is_not_sent(monkeypatch):
    """T-UNX-70: a fake whose dict is over 32 KiB: no dict reaches the main process, and the camera process
    logs it one time. The camera runs on."""
    with capture_logs() as logs, capture_app(monkeypatch, [FakeScript(diagnostics={"subtypes": "x" * 40_000})]) as app:
        ready_app_steps(app)
        camera_id = app.factory.camera_ids[0]
        app.wait_clock(3.0, "three seconds of the camera")
        assert app.group.diagnostics(camera_id) == {} and app.manager.diagnostics() == {camera_id: {}}
        assert app.state(camera_id) == "ready"
        assert app.status(camera_id)["diagnostics"] == {}
    lines = [m for m in logs.messages() if "diagnostics not sent" in m]
    assert len(lines) == 1 and "over the limit" in lines[0], lines


def test_t_unx_70_the_opencv_dict(monkeypatch):
    """T-UNX-70: the OpenCV source gives `backend` `opencv` and null for every other source key."""
    source = product(SOURCE_MODULE)
    factory = OpenCVFakeFactory(monkeypatch)
    app = CaptureApp(monkeypatch, factory)
    try:
        ready_app_steps(app)
        camera_id = factory.camera_ids[0]
        app.wait(lambda: app.group.diagnostics(camera_id), "the first dict")
        full = app.group.diagnostics(camera_id)
        assert full["backend"] == "opencv"
        assert all(full[key] is None for key in source.SOURCE_KEYS if key != "backend"), \
            {key: full[key] for key in source.SOURCE_KEYS if full[key] is not None}
    finally:
        app.close()


def final_dict(app, camera_id, stop, close_marked=True):
    """Stop the camera (a stall), wait until it is `dead` and return its close dict: the first dict with `fail_code`
    `stalled` and `t_close_ms` set. The fake source sets `t_close_ms` only in its close. The failure dict comes
    first; the decode stage still runs then, so it can miss a decode. The loop stops the decode stage before it builds
    the close dict (Q1176, ADR-0TSX; T-UNX-111), so the close dict holds each decode. The OpenCV source sets no `t_close_ms` (`close_marked=False`): this returns the first `stalled` dict."""
    stop()
    app.wait_state(camera_id, "dead")
    app.wait(lambda: app.group.diagnostics(camera_id).get("fail_code") == "stalled" and (
        not close_marked or app.group.diagnostics(camera_id).get("t_close_ms") is not None), "the dict of the close")
    return app.group.diagnostics(camera_id)


def test_t_unx_71_counters_of_mjpg_passthrough_and_of_a_bgr_ring(monkeypatch):
    """T-UNX-71: MJPG passthrough with the fake source: `encoded_by_skellycam` 0. With a BGR ring:
    `decoded_by_skellycam` is the count of the decodes of the decode stage."""
    for bgr_ring in (False, True):
        with capture_app(monkeypatch, [FakeScript()]) as app:
            spies = Spies(monkeypatch, app)
            camera_id = app.factory.camera_ids[0]
            ready_app_steps(app, [app.config(camera_id, bgr_ring=bgr_ring)])
            app.wait(lambda: len(spies.of("jpeg")) > 60, "frames in the ring")
            full = final_dict(app, camera_id, app.factory.sources[camera_id].stop_now)
            assert full["encoded_by_skellycam"] == 0
            assert full["decoded_by_skellycam"] == (len(spies.of("imdecode")) if bgr_ring else 0)
            if bgr_ring:
                assert full["decoded_by_skellycam"] > 0


def hold_one_decode(monkeypatch, app, spies, camera_id):
    """After `armed` is set, the decode stage holds the next frame that it takes, before `decoded += 1`. The close
    of the source waits until the main process has the failure dict and keeps it in `failure`. Then it releases the
    decode stage and waits until the stage is idle, so the close dict comes after each decode."""
    decode_module = product("skellycam.core.camera.capture.decode")
    take, source = decode_module.WaitingPlace.take, app.factory.sources[camera_id]
    close = source.close
    hold = dict(armed=threading.Event(), held=threading.Event(), released=threading.Event(), failure=None,
                at_hold=None)
    idle = threading.Event()

    def held_take(place, timeout_s):
        item = take(place, timeout_s)
        if item is not None and hold["armed"].is_set() and not hold["held"].is_set():
            hold["at_hold"] = len(spies.of("imdecode"))
            hold["held"].set()
            hold["released"].wait(10.0)
        elif item is None and hold["released"].is_set():
            idle.set()  # no frame waits: the stage did each decode
        return item

    def held_close(*args, **kwargs):
        if hold["held"].is_set():  # no assert here: this runs on the camera loop thread
            deadline = time.monotonic() + 10.0
            while app.group.diagnostics(camera_id).get("fail_code") != "stalled" and time.monotonic() < deadline:
                time.sleep(0.005)
            hold["failure"] = app.group.diagnostics(camera_id)
            hold["released"].set()
            idle.wait(10.0)
        return close(*args, **kwargs)

    monkeypatch.setattr(decode_module.WaitingPlace, "take", held_take)
    monkeypatch.setattr(source, "close", held_close)
    return hold


def test_t_unx_71_the_failure_dict_can_miss_a_decode_and_final_dict_does_not(monkeypatch):
    """T-UNX-71, the order that `final_dict` needs: the decode stage holds a frame while the loop builds the failure
    dict, and decodes it before the close dict. The failure dict misses that decode; the dict of `final_dict`
    equals the spy."""
    with capture_app(monkeypatch, [FakeScript()]) as app:
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, bgr_ring=True)])
        hold = hold_one_decode(monkeypatch, app, spies, camera_id)
        app.wait(lambda: len(spies.of("jpeg")) > 60, "frames in the ring")
        hold["armed"].set()
        try:
            app.wait(hold["held"].is_set, "a held decode")
            full = final_dict(app, camera_id, app.factory.sources[camera_id].stop_now)
        finally:
            hold["released"].set()
        failure = hold["failure"]
        assert failure["fail_code"] == "stalled" and failure["t_close_ms"] is None
        assert failure["decoded_by_skellycam"] == hold["at_hold"]
        assert full["decoded_by_skellycam"] == len(spies.of("imdecode")) > hold["at_hold"]


def hold_until_stop(monkeypatch):
    """After `armed` is set, the decode stage holds the next frame that it takes, before `decoded += 1`. Only the
    start of `DecodeStage.stop` releases it (the test releases it too, in its `finally`). `events` gets
    `stop_started` at each stop after `watch` is set."""
    decode_module = product("skellycam.core.camera.capture.decode")
    take, stop = decode_module.WaitingPlace.take, decode_module.DecodeStage.stop
    hold = dict(armed=threading.Event(), held=threading.Event(), released=threading.Event(),
                watch=threading.Event(), events=[])

    def held_take(place, timeout_s):
        item = take(place, timeout_s)
        if item is not None and hold["armed"].is_set() and not hold["held"].is_set():
            hold["held"].set()
            hold["released"].wait(10.0)
        return item

    def released_stop(stage):
        if hold["watch"].is_set():
            hold["events"].append("stop_started")
        hold["released"].set()  # before the join of the real stop: no deadlock
        return stop(stage)

    monkeypatch.setattr(decode_module.WaitingPlace, "take", held_take)
    monkeypatch.setattr(decode_module.DecodeStage, "stop", released_stop)
    return hold


def test_t_unx_111_the_close_dict_holds_a_decode_that_ends_at_the_stop(monkeypatch):
    """T-UNX-111: the decode stage holds a frame through the failure dict and through the close of the source; only
    the stop of the decode stage releases it. The loop stops the decode stage before it builds the close dict, so
    the close dict equals the spy."""
    with capture_app(monkeypatch, [FakeScript()]) as app:
        spies = Spies(monkeypatch, app)
        camera_id = app.factory.camera_ids[0]
        ready_app_steps(app, [app.config(camera_id, bgr_ring=True)])
        hold = hold_until_stop(monkeypatch)
        app.wait(lambda: len(spies.of("jpeg")) > 60, "frames in the ring")
        hold["armed"].set()
        try:
            app.wait(hold["held"].is_set, "a held decode")
            full = final_dict(app, camera_id, app.factory.sources[camera_id].stop_now)
            status = app.group.cameras.orchestrator.camera_statuses[camera_id]
            app.wait(lambda: status.closed.value, "the loop ended")
        finally:
            hold["released"].set()
        assert full["t_close_ms"] is not None
        assert full["decoded_by_skellycam"] == len(spies.of("imdecode"))


@pytest.mark.parametrize("held", [False, True], ids=["no-hold", "hold"])
def test_t_unx_112_the_order_of_the_close_after_a_stall_during_a_take(monkeypatch, tmp_path, held):
    """T-UNX-112: two fakes record; one has a BGR ring and stalls during the take (D38). With `hold`, its decode
    stage holds a frame until the stop of the stage. The order in the camera that stalled: the take end
    (`RECORDING_FINISHED` published), the return of `source.close`, the start of `DecodeStage.stop`, the close
    dict published. The sidecar of each camera has the frame count of the take, with and without the hold."""
    from skellycam.core.ipc.pubsub.pubsub_topics import DiagnosticsTopic, RecordingFinishedTopic
    from skellycam.tests.capture.capture_session import take_rows

    with capture_app(monkeypatch, [FakeScript(), FakeScript()]) as app:
        spies = Spies(monkeypatch, app)
        dying, other = app.factory.camera_ids
        ready_app_steps(app, [app.config(dying, bgr_ring=True), app.config(other)])
        hold = hold_until_stop(monkeypatch)
        events, source = hold["events"], app.factory.sources[dying]
        finished_publish, diagnostics_publish, close = \
            RecordingFinishedTopic.publish, DiagnosticsTopic.publish, source.close

        def spy_finished(topic, message, **kwargs):
            if hold["watch"].is_set() and message.camera_id == dying:
                events.append("take_end")
            return finished_publish(topic, message, **kwargs)

        def spy_diagnostics(topic, message, **kwargs):
            if hold["watch"].is_set() and message.camera_id == dying and \
                    message.diagnostics.get("t_close_ms") is not None:
                events.append("close_dict")
            return diagnostics_publish(topic, message, **kwargs)

        def spy_close(*args, **kwargs):
            result = close(*args, **kwargs)
            if hold["watch"].is_set():
                events.append("close_returned")
            return result

        monkeypatch.setattr(RecordingFinishedTopic, "publish", spy_finished)
        monkeypatch.setattr(DiagnosticsTopic, "publish", spy_diagnostics)
        monkeypatch.setattr(source, "close", spy_close)
        assert app.record_start(tmp_path).status_code == 200
        app.wait(lambda: len(spies.of("record", dying)) >= 60, "60 recorded frames")
        try:
            if held:
                hold["armed"].set()
                app.wait(hold["held"].is_set, "a held decode")
            hold["watch"].set()
            source.stop_now()
            app.wait_state(dying, "dead")
            stopped = app.record_stop()
            assert stopped.status_code == 200, stopped.text
            status = app.group.cameras.orchestrator.camera_statuses[dying]
            app.wait(lambda: status.closed.value, "the loop of the camera that stalled ended")
        finally:
            hold["released"].set()
        frame_count = stopped.json()[0]["number_of_frames"]
    assert events == ["take_end", "close_returned", "stop_started", "close_dict"], events
    assert [len(take_rows(tmp_path, cid)) for cid in (dying, other)] == [frame_count, frame_count]


def test_t_unx_112_a_hung_close_stops_the_decode_stage_only_with_the_rings():
    """T-UNX-112, the hung close (a hand-built loop): `source.close` raises a hung failure. The loop sends no close
    dict; the decode stage stops in `_close_rings`, after the end state and before `hard_end`, as before Q1176."""
    from types import SimpleNamespace

    from skellycam.core.camera.capture.camera_loop import CameraLoop
    from skellycam.core.camera.capture.source import CaptureFailure
    from skellycam.core.camera_group.camera_status import CameraStatus

    events = []

    def hung_close(restore):
        events.append("close")
        raise CaptureFailure("close", "no return in 5 s", hung=True)

    loop = CameraLoop.__new__(CameraLoop)
    loop.camera_id, loop.search, loop.failure_code, loop.end_state = "aaaa", None, None, "failed"
    loop.status = CameraStatus()
    loop.status.set_state = lambda state: events.append(f"state {state}")
    loop.source = SimpleNamespace(close=hung_close)
    loop.decode_stage, loop.decoded_closed = SimpleNamespace(stop=lambda: events.append("stop"), decoded=0), 0
    loop.bgr_ring_writer = loop.ring_writer = None
    loop.replaced_total = 0
    loop._finish_take = loop._stop_control = loop._add_replaced = loop._close_encoder = lambda: None
    loop._flush_diagnostics = lambda: None
    loop._retire = lambda role: None
    loop._fail = lambda failure: events.append("fail")
    loop._publish_diagnostics = lambda: events.append("close_dict")
    loop.hard_end = lambda: events.append("hard_end")
    loop._end(hung=False)
    assert events == ["close", "fail", "state failed", "stop", "hard_end"], events
    assert loop.decode_stage is None and loop.status.closed.value


def test_t_unx_71_counters_of_the_opencv_source(monkeypatch):
    """T-UNX-71: the OpenCV fake (BGR frames): `encoded_by_skellycam` is the frame count of the ring."""
    factory = OpenCVFakeFactory(monkeypatch)
    app = CaptureApp(monkeypatch, factory)
    try:
        spies = Spies(monkeypatch, app)
        ready_app_steps(app)
        camera_id = factory.camera_ids[0]
        app.wait(lambda: len(spies.of("jpeg")) > 60, "frames in the ring")
        # the loop thread counts each frame of this source before the stall: the failure dict is final
        full = final_dict(app, camera_id, factory.captures[camera_id].stop, close_marked=False)
        assert full["encoded_by_skellycam"] == len(spies.of("jpeg", camera_id)) > 60
        assert full["decoded_by_skellycam"] == 0
    finally:
        app.close()


def sha256(data):
    return hashlib.sha256(bytes(data)).hexdigest()


def hash_set(full):
    return [(full[f"sha256_frame_{i:02d}"], full[f"sha256_{i:02d}"]) for i in range(30)]


def test_t_unx_72_frame_hashes(monkeypatch, tmp_path):
    """T-UNX-72: two cameras reach `ready`; one sends no DHT. 30 hashes after the first `ready`, each with its
    `source_frame_number`, each the SHA-256 of the ring slot of that frame; no warm-up frame is hashed; a live
    change that ends in `ready` again does not replace them; a record start gives a new set, each hash the
    SHA-256 of the ring slot and of the MKV block of that frame; `dht_inserted` counts the camera with no DHT."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(no_dht=True)]) as app:
        spies = Spies(monkeypatch, app, keep_payloads=True)
        ready_app_steps(app)
        with_dht, no_dht = app.factory.camera_ids
        for camera_id in (with_dht, no_dht):
            app.wait(lambda: diagnostics_of(app, camera_id).get("sha256_29"), f"30 hashes of {camera_id}")
        ring = {camera_id: {e["sfn"]: e for e in spies.of("jpeg", camera_id)} for camera_id in (with_dht, no_dht)}
        first = {}
        for camera_id in (with_dht, no_dht):
            full = diagnostics_of(app, camera_id)
            first[camera_id] = hash_set(full)
            assert full["sha256_trigger"] == "ready"
            sfns = [sfn for sfn, _ in first[camera_id]]
            assert sfns == sorted(sfns) and len(set(sfns)) == 30
            assert min(sfns) >= min(ring[camera_id]), "a warm-up frame was hashed"
            for sfn, digest in first[camera_id]:
                assert digest == sha256(ring[camera_id][sfn]["payload"]), sfn
            assert full["dqt_distinct"] == 1 and full["dqt_sha256"]
        assert diagnostics_of(app, with_dht)["dht_present"] is True
        assert diagnostics_of(app, with_dht)["dht_inserted"] == 0
        assert diagnostics_of(app, no_dht)["dht_present"] is False
        assert diagnostics_of(app, no_dht)["dht_inserted"] > 0

        response = app.apply([app.config(with_dht, exposure=-6), app.config(no_dht)])  # a live change
        assert response.status_code == 200, response.text
        app.wait_state(with_dht, "ready")
        app.wait_clock(2.0, "dicts after the live change")
        assert hash_set(diagnostics_of(app, with_dht)) == first[with_dht], "a live change armed the set"

        assert app.record_start(tmp_path).status_code == 200
        for camera_id in (with_dht, no_dht):
            app.wait(lambda: diagnostics_of(app, camera_id).get("sha256_trigger") == "recording"
                     and diagnostics_of(app, camera_id).get("sha256_29"), f"the record set of {camera_id}")
        app.wait_clock(1.0, "frames after the set")
        assert app.record_stop().status_code == 200
        for camera_id in (with_dht, no_dht):
            record_set = hash_set(diagnostics_of(app, camera_id))
            assert record_set != first[camera_id]
            ring_now = {e["sfn"]: e for e in spies.of("jpeg", camera_id)}
            recorded = {e["sfn"]: e for e in spies.of("record", camera_id)}
            blocks = {sha256(payload) for payload in block_payloads(tmp_path, camera_id)}
            for sfn, digest in record_set:
                assert digest == sha256(ring_now[sfn]["payload"]) == sha256(recorded[sfn]["payload"]), sfn
                assert digest in blocks, sfn


@pytest.mark.capture_timing
def test_f4_the_close_dict_reaches_the_main_process(monkeypatch):
    """F4 (the experiment `close_dict_lost.py`): with real camera processes, the dict that each camera sends at
    its close reaches the main process: after the close of the group, `CameraGroupManager.diagnostics()` holds
    `restore_ok`, `restore_failed` and `t_close_ms` of each camera."""
    scripts = [FakeScript(controls=(("exposure", True, True, -6),)), FakeScript(controls=(("exposure", True, True, -6),))]
    with capture_app(monkeypatch, scripts, workers="process", warm_up_frames=20) as app:
        ready_app_steps(app)
        assert app.client.delete("/skellycam/camera/group/close/all").status_code == 200
        found = app.manager.diagnostics()
    assert set(found) == set(app.factory.camera_ids)
    for camera_id, data in found.items():
        assert (data["restore_ok"], data["restore_failed"]) == (True, 0), (camera_id, data["restore_ok"])
        assert isinstance(data["t_close_ms"], float), (camera_id, data["t_close_ms"])


@pytest.mark.capture_timing
def test_f10_a_failure_of_the_main_process_sets_fail_code(monkeypatch):
    """F10: a camera process that ends with no final state (`_mark_ended`): the dict that the main process keeps
    and the counter subset of the status get `fail_code` `process-ended`."""
    with capture_app(monkeypatch, [FakeScript(exit_at="frame:300"), FakeScript()], workers="process") as app:
        ready_app_steps(app)
        ended = app.factory.camera_ids[0]
        app.wait_state(ended, "dead", timeout=30)
        app.wait(lambda: app.group.diagnostics(ended).get("fail_code") == "process-ended", "the fail code")
        assert app.status(ended)["diagnostics"]["fail_code"] == "process-ended"


def test_f10_a_restart_clears_the_counters_and_a_reopen_the_hashes(monkeypatch):
    """F10: "apply again" (`reset_for_start`) clears the counter subset of the status; a reopen clears the D-11
    hashes of the earlier open until its own first `ready`."""
    from skellycam.core.camera_group.camera_status import CameraStatus

    status = CameraStatus()
    status.diagnostics = {"frames": 3}
    status.reset_for_start()
    assert status.diagnostics == {}
    modes = ((640, 480, 30, 1, "MJPG"), (1280, 720, 30, 1, "MJPG"))
    with capture_app(monkeypatch, [FakeScript(modes=modes)]) as app:
        ready_app_steps(app)
        camera_id = app.factory.camera_ids[0]
        app.wait(lambda: diagnostics_of(app, camera_id).get("sha256_29"), "30 hashes")
        loop_module = product("skellycam.core.camera.capture.camera_loop")
        seen = []
        start_up = loop_module.CameraLoop._start_up

        def spy(loop):
            result = start_up(loop)
            seen.append((loop.hash_trigger, list(loop.hashes)))  # at the end of the open, before `ready`
            return result
        monkeypatch.setattr(loop_module.CameraLoop, "_start_up", spy)
        assert app.apply([app.config(camera_id, width=1280, height=720)]).status_code == 200
        app.wait_state(camera_id, "ready")
    assert seen == [(None, [])], seen
