"""T-CAP-210 to T-CAP-217, T-CAP-224 to T-CAP-227, T-CAP-231 and T-CAP-232: the group frame of the first frame of a
ring, the ring generation of a group and its snapshot (specs/windows-capture.md 5.2, 5.3; specs/frame-ring.md 7.9;
specs/host-api.md 3 to 5; ADR-7YBD Q1130, Q1131; design ADR-241P).

The rule check: each frame that the recorder gets (its `frame_number` g, the gate count, and its source frame
number s) is ring frame k of the ring of its camera with the source frame number s, and g = `first_group_frame` + k.
"""
import queue
import threading
from types import SimpleNamespace

import pytest

from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_status import CameraStatus
from skellycam.core.ipc.frame_ring import FrameRingCreator, FrameRingReader, FrameRingWriter, PixelFormat, ReadResult
from skellycam.tests.capture.capture_session import Spies, capture_app, ready_app_steps
from skellycam.tests.capture.fake_source import FakeScript
from skellycam.tests.capture_timings.loop_harness import GROUP_ID, FakeRing, ScriptSource, Topic, VClock, loop_module

MODES = ((640, 480, 30, 1, "MJPG"), (1280, 720, 30, 1, "MJPG"))
TAKE_FRAMES = 30


# ----- helpers -----

def first_group_frame(name):
    reader = FrameRingReader.attach(name)
    try:
        return reader.first_group_frame
    finally:
        reader.close()


def take(app, tmp_path, spies, camera_ids, name):
    """A take of TAKE_FRAMES frames or more for each camera. Returns the sequence number of the spies at its start."""
    since = spies._seq
    response = app.record_start(tmp_path, name)
    assert response.status_code == 200, response.text
    app.wait(lambda: all(len([e for e in spies.of("record", c) if e["seq"] > since]) >= TAKE_FRAMES
                         for c in camera_ids), "the frames of the take")
    assert app.record_stop().status_code == 200
    return since


def rule_check(app, spies, camera_id, since):
    """The rule check of T-CAP-210 for the current ring of `camera_id` and the take that started at `since`.
    Returns (`first_group_frame`, {source frame number: ring frame number})."""
    name = app.group.ring_infos[camera_id].jpeg_ring_name
    first = first_group_frame(name)
    assert first >= 0, f"camera {camera_id}: first_group_frame {first}"
    ring_frames = {e["sfn"]: e["frame_number"] for e in spies.of("jpeg") if e["ring"] == name}
    records = [e for e in spies.of("record", camera_id) if e["seq"] > since]
    assert len(records) >= TAKE_FRAMES
    for record in records:
        assert record["sfn"] in ring_frames, f"camera {camera_id}: recorded sfn {record['sfn']} not in its ring"
        k = ring_frames[record["sfn"]]
        assert record["frame_number"] == first + k, (camera_id, record["frame_number"], first, k)
    return first, ring_frames


def scripts(count, **b):
    return [FakeScript(**(b if i == 1 else {})) for i in range(count)]


class RecordingRing(FakeRing):
    """A fake JPEG ring that keeps its first group frame and, at each write, (gate count, ring frame number, source
    frame number, frames that the source gave so far)."""

    def __init__(self, clock):
        super().__init__(clock)
        self.first = -1
        self.rows = []
        self.loop = None

    def set_first_group_frame(self, value):
        if value >= 0 and self.first < 0:
            self.first = value

    def write(self, payload, **fields):
        super().write(payload, **fields)
        self.rows.append((self.loop.gate_count, fields["frame_number"], fields["source_frame_number"],
                          self.loop.source.frames))


def joining_loop(monkeypatch, clock, orchestrator, camera_id, ring=None, source=None):
    """A real `CameraLoop` in `waiting` (the harness of the capture timings tests) on `orchestrator`, with an open
    fake source and a ring; the test drives it with `_pass()`."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes

    module = loop_module()
    monkeypatch.setattr(module, "perf_counter_ns", clock.now)
    topics = {name: Topic() for name in (TopicTypes.DIAGNOSTICS, TopicTypes.RECORDING_FINISHED,
                                         TopicTypes.EXTRACTED_CONFIG)}
    ipc = SimpleNamespace(group_id=GROUP_ID, should_continue=True, running=True,
                          pubsub=SimpleNamespace(topics=topics), report_setup_failure=lambda report: None)
    config = CameraConfig(camera_id=camera_id, camera_index=0, exposure_mode="MANUAL", exposure=-7)
    source = source or ScriptSource(clock)
    loop = module.CameraLoop(lambda _config: source, config, ipc, orchestrator, queue.Queue(), queue.Queue(),
                             queue.Queue())
    loop.source = loop._new_source(config)
    if ring is None:
        ring = RecordingRing(clock)
    if isinstance(ring, RecordingRing):
        ring.loop = loop
    loop.ring_writer = ring
    loop.started, loop.stage = True, "streaming"
    loop.last_arrival = clock.now()
    loop.next_diagnostics_ns = clock.now() + module.DIAGNOSTICS_INTERVAL_NS
    loop.status.set_state("waiting")
    return loop


def orchestrator_of(**counts):
    """An orchestrator with the camera "own" (`waiting`) and a `ready` camera for each keyword, with its gate count."""
    statuses = {"own": CameraStatus()}
    for camera_id, count in counts.items():
        status = statuses[camera_id] = CameraStatus()
        status.set_state("ready")
        status.frame_count.value = count
    return CameraOrchestrator.from_statuses(statuses)


# ----- T-CAP-210 and T-CAP-211: the rule check against the recorder -----

def test_t_cap_210_a_camera_in_the_group_since_its_start(monkeypatch, tmp_path):
    """T-CAP-210, 5.3 and ring 7.9: each ring of a group from its start has `first_group_frame` 0, the rule check
    passes, and the ring frame numbers of the three cameras are equal for each group frame."""
    with capture_app(monkeypatch, scripts(3)) as app:
        spies = Spies(monkeypatch, app)
        ready_app_steps(app)
        ids = app.factory.camera_ids
        since = take(app, tmp_path, spies, ids, "take")
        rings = {camera_id: rule_check(app, spies, camera_id, since) for camera_id in ids}
        assert [first for first, _ in rings.values()] == [0, 0, 0]
        by_group_frame = {}
        for camera_id in ids:
            for record in [e for e in spies.of("record", camera_id) if e["seq"] > since]:
                by_group_frame.setdefault(record["frame_number"], set()).add(rings[camera_id][1][record["sfn"]])
        assert all(len(numbers) == 1 for numbers in by_group_frame.values())


@pytest.mark.parametrize("kind", ["retry", "untick", "mode", "spare"])
def test_t_cap_211_the_pairing_after_each_kind_of_restart(monkeypatch, tmp_path, kind):
    """T-CAP-211, 5.3 and host-api.md 5: after "apply again", an untick and a tick, a resolution change and a join
    through a spare place, the ring of the camera that joined again has `first_group_frame` above 0, the rule check
    passes for each camera, and the ring frame numbers of the two cameras differ."""
    b_script = dict(on_arm="remove") if kind == "retry" else dict(modes=MODES) if kind == "mode" else {}
    with capture_app(monkeypatch, scripts(3 if kind == "spare" else 2, **b_script)) as app:
        spies = Spies(monkeypatch, app)
        ids = app.factory.camera_ids
        first_id, second = ids[0], ids[1]
        app.detect()
        assert app.apply([app.config(first_id), app.config(second)]).status_code == 200
        app.wait_state(first_id, "ready")
        app.wait_state(second, "ready")
        old = app.ring_name(second)
        joined = second
        if kind == "retry":
            app.factory.logs[second].arm()
            app.wait_state(second, "dead")
            assert app.apply([app.config(second)], retry=[second]).status_code == 200
        elif kind == "untick":
            assert app.apply([app.config(second, use_this_camera=False)]).status_code == 200
            assert app.apply([app.config(second)]).status_code == 200
        elif kind == "mode":
            assert app.apply([app.config(second, width=1280, height=720)]).status_code == 200
        else:
            joined = ids[2]
            assert app.apply([app.config(joined)]).status_code == 200
        app.wait_state(joined, "ready")
        app.wait(lambda: app.ring_name(joined) != old, "a new ring")
        members = [first_id, second] + ([joined] if kind == "spare" else [])
        since = take(app, tmp_path, spies, members, "take")
        firsts = {camera_id: rule_check(app, spies, camera_id, since)[0] for camera_id in members}
        assert firsts[first_id] == 0 and firsts[joined] > 0, firsts


# ----- T-CAP-212 and T-CAP-213: the join against a stub orchestrator -----

def test_t_cap_212_the_join_takes_the_largest_gate_count(monkeypatch):
    """T-CAP-212 (a), (c): the others at L - 1 and L give L + 1; an own count above the largest gives that count plus
    1. The gate count of each ring write is `first_group_frame` plus its ring frame number."""
    clock = VClock()
    orchestrator = orchestrator_of(x=9, y=10)
    loop = joining_loop(monkeypatch, clock, orchestrator, "own")
    loop._pass()
    assert loop.status.state == "ready" and loop.ring_writer.first == 11
    orchestrator.camera_statuses["x"].frame_count.value = 10
    for _ in range(3):
        loop._pass()
        for status in (orchestrator.camera_statuses["x"], orchestrator.camera_statuses["y"]):
            status.frame_count.value = loop.gate_count
    assert loop.ring_writer.rows and all(gate == 11 + k for gate, k, _, _ in loop.ring_writer.rows)

    orchestrator = orchestrator_of(x=10, y=10)
    orchestrator.camera_statuses["own"].frame_count.value = 50
    loop = joining_loop(monkeypatch, VClock(), orchestrator, "own")
    loop._pass()
    assert loop.ring_writer.first == 51


def test_t_cap_212_a_frame_in_hand_and_two_joins_at_one_time(monkeypatch):
    """T-CAP-212 (b), (d): the largest count is L - 1 at the join and another camera then takes frame L (a frame in
    hand): the value is L, and the first frame of the loop has gate count L. Two loops join at one time with no
    camera in the gate: each value is 0."""
    orchestrator = orchestrator_of(x=9, y=9)
    loop = joining_loop(monkeypatch, VClock(), orchestrator, "own")
    loop._pass()
    assert loop.ring_writer.first == 10
    orchestrator.camera_statuses["y"].frame_count.value = 10  # y took frame 10 after the join read the largest
    loop._pass()
    assert loop.ring_writer.rows[0][:2] == (10, 0)

    clock = VClock()
    statuses = {"one": CameraStatus(), "two": CameraStatus()}
    orchestrator = CameraOrchestrator.from_statuses(statuses)
    loops = [joining_loop(monkeypatch, clock, orchestrator, camera_id) for camera_id in statuses]
    for each in loops:
        each._pass()
    assert [each.ring_writer.first for each in loops] == [0, 0]


def test_t_cap_213_the_value_is_stored_at_the_join(monkeypatch):
    """T-CAP-213, ring 7.9: while another camera is `starting`, the loop stays `waiting` and its ring gives -1; at the
    call of `set_state` that leaves `waiting` the ring already gives 0 or more and has no frame; the value stays."""
    creator = FrameRingCreator.create(camera_id="own", camera_index=0, pixel_format=PixelFormat.JPEG, width=640,
                                      height=480, fps_num=30, fps_den=1, history_s=1.0)
    writer = FrameRingWriter.attach(creator.name)
    reader = FrameRingReader.attach(creator.name)
    try:
        orchestrator = orchestrator_of(other=-1)
        other = orchestrator.camera_statuses["other"]
        other.set_state("starting")
        loop = joining_loop(monkeypatch, VClock(), orchestrator, "own", ring=writer)
        loop._pass()
        assert loop.status.state == "waiting" and reader.first_group_frame == -1
        seen = []
        set_state = loop.status.set_state

        def spy(state):
            if state != "waiting":
                seen.append((state, reader.first_group_frame, reader.read(0).result))
            set_state(state)

        loop.status.set_state = spy
        other.set_state("ready")
        loop._pass()
        assert seen and seen[0][0] == "ready", seen
        assert seen[0][1] >= 0 and seen[0][2] is ReadResult.NOT_YET_WRITTEN, seen
        value = seen[0][1]
        for _ in range(5):
            loop._pass()
            other.frame_count.value = loop.gate_count
        assert reader.read_newest().result is ReadResult.OK and reader.first_group_frame == value
    finally:
        reader.close()
        writer.close()
        creator.close_and_unlink()


# ----- T-CAP-214 to T-CAP-217: the generation, the snapshot, the state, a host -----

def test_t_cap_214_the_generation_at_each_event(monkeypatch):
    """T-CAP-214, host-api.md 3: the generation changes by one for each call that changes `ring_infos`."""
    from skellycam.core.camera_group.camera_group import CameraGroup

    assert CameraGroup.__dataclass_fields__["ring_generation"].default == 0
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove", modes=MODES), FakeScript()]) as app:
        a, b, c = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(a), app.config(b)]).status_code == 200
        app.wait_state(b, "ready")
        group = app.group
        steps = [group.ring_generation]

        def step(apply=None, wait=None):
            if apply is not None:
                response = apply()
                assert response.status_code == 200, response.text
            if wait is not None:
                app.wait(wait, "the event")
            steps.append(group.ring_generation)

        app.factory.logs[b].arm()
        step(wait=lambda: app.state(b) == "dead" and b not in group.ring_infos)
        step(lambda: app.apply([app.config(b)], retry=[b]), lambda: app.state(b) == "ready")
        step(lambda: app.apply([app.config(b, use_this_camera=False)]), lambda: b not in group.ring_infos)
        step(lambda: app.apply([app.config(b)]), lambda: app.state(b) == "ready")
        step(lambda: app.apply([app.config(c)]), lambda: app.state(c) == "ready")
        step(lambda: app.apply([app.config(b, width=1280, height=720)]), lambda: app.state(b) == "ready")
        step(lambda: app.apply([app.config(b, width=1280, height=720, exposure=-6)]))
        step(lambda: app.apply([app.config(b, width=1280, height=720, exposure=-6)]))
        app.client.delete("/skellycam/camera/group/close/all")
        steps.append(group.ring_generation)
        assert [after - before for before, after in zip(steps, steps[1:])] == [1, 1, 1, 1, 1, 2, 0, 0, 1], steps
        assert steps[0] == 1


def test_t_cap_215_the_snapshot_is_of_one_moment(monkeypatch):
    """T-CAP-215, host-api.md 3: a thread takes snapshots while B is unticked and ticked 10 times. No generation comes
    with two sets of ring names, and each new generation has a set that differs from the last one."""
    with capture_app(monkeypatch, scripts(2)) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        group = app.group
        seen, stop = [], threading.Event()

        def poll():
            while not stop.is_set():
                generation, infos = group.ring_snapshot()
                seen.append((generation, frozenset(info.jpeg_ring_name for info in infos.values())))

        thread = threading.Thread(target=poll, daemon=True)
        thread.start()
        try:
            for _ in range(10):
                assert app.apply([app.config(b, use_this_camera=False)]).status_code == 200
                assert app.apply([app.config(b)]).status_code == 200
                app.wait_state(b, "ready")
        finally:
            stop.set()
            thread.join(10)
        by_generation = {}
        for generation, names in seen:
            by_generation.setdefault(generation, set()).add(names)
        assert all(len(sets) == 1 for sets in by_generation.values()), by_generation
        order = sorted(by_generation)
        assert len(order) >= 10
        for before, after in zip(order, order[1:]):
            assert by_generation[before] != by_generation[after], (before, after)


def test_t_cap_216_the_live_state_carries_the_generation(monkeypatch):
    """T-CAP-216, host-api.md 3: `to_state_dict()` and `GET /camera/group/state` give the generation after each
    event, and no ring name."""
    with capture_app(monkeypatch, scripts(2)) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        group = app.group

        def check():
            for state in (app.manager.to_state_dict(), app.client.get("/skellycam/camera/group/state").json()):
                assert state["camera_groups"][group.id]["ring_generation"] == group.ring_generation
                assert app.ring_name(a) not in str(state)

        check()
        assert app.apply([app.config(b, use_this_camera=False)]).status_code == 200
        check()
        assert app.apply([app.config(b)]).status_code == 200
        app.wait_state(b, "ready")
        check()


class HostStandIn:
    """A host of host-api.md 3 to 5: it knows `ring_snapshot()`, `ring_generation` and `FrameRingReader`. Its thread
    reads each ring with the probe pattern and keeps (camera, ring name, frame number, source frame number, group
    frame) of each frame that it reads with `OK`."""

    def __init__(self, group):
        self.group = group
        self.readers = {}  # camera_id: (name, reader, last)
        self.closed_names = set()
        self.frames = []
        self.read_after_close = False
        self.generation = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _attach(self):
        self.generation, infos = self.group.ring_snapshot()
        for camera_id in list(self.readers):
            name, reader, _ = self.readers[camera_id]
            if camera_id not in infos or infos[camera_id].jpeg_ring_name != name:
                self._close(camera_id)
        for camera_id, info in infos.items():
            if camera_id not in self.readers:
                try:
                    self.readers[camera_id] = (info.jpeg_ring_name, FrameRingReader.attach(info.jpeg_ring_name), -1)
                except (FileNotFoundError, ValueError):
                    pass  # gone since the snapshot; the next generation tells

    def _close(self, camera_id):
        name, reader, _ = self.readers.pop(camera_id)
        reader.close()
        self.closed_names.add(name)

    def _run(self):
        while not self._stop.is_set():
            if self.generation != self.group.ring_generation:
                self._attach()
            for camera_id in list(self.readers):
                name, reader, last = self.readers[camera_id]
                if name in self.closed_names:
                    self.read_after_close = True
                check = reader.read(last + 2)
                if check.result is ReadResult.CLOSED:
                    self._close(camera_id)
                    continue
                read = reader.read(last + 1) if check.result is ReadResult.NOT_YET_WRITTEN else reader.read_newest()
                if read.result in (ReadResult.LAPPED, ReadResult.NOT_YET_WRITTEN, ReadResult.CLOSED):
                    continue  # host-api.md 4: `last` changes on each other result
                self.readers[camera_id] = (name, reader, max(last, read.frame_number))
                first = reader.first_group_frame
                if read.result is ReadResult.OK and first >= 0:
                    self.frames.append((camera_id, name, read.frame_number, read.source_frame_number,
                                        first + read.frame_number))
            self._stop.wait(0.001)

    def stop(self):
        self._stop.set()
        self._thread.join(10)
        for camera_id in list(self.readers):
            self._close(camera_id)


def test_t_cap_217_a_host_reattaches_by_generation_and_pairs_by_group_frame(monkeypatch):
    """T-CAP-217, host-api.md 3 to 5: a host that never reads `ring_readers` follows each kind of restart by the
    generation, and the group frame of each frame that it reads is the gate count that the loop gave that frame (a
    spy on `CameraLoop._process`). So two frames that it pairs by group frame have the same gate count."""
    loop_class = loop_module().CameraLoop
    process, truth = loop_class._process, {}

    def spy(loop, frame, *args, **kwargs):
        process(loop, frame, *args, **kwargs)
        truth[(loop.ring_writer.name, frame.source_frame_number)] = loop.gate_count

    monkeypatch.setattr(loop_class, "_process", spy)
    with capture_app(monkeypatch, [FakeScript(), FakeScript(on_arm="remove", modes=MODES), FakeScript()]) as app:
        a, b, c = app.factory.camera_ids
        app.detect()
        assert app.apply([app.config(a), app.config(b)]).status_code == 200
        app.wait_state(b, "ready")
        host = HostStandIn(app.group)
        members = [a, b]
        events = [
            lambda: (app.factory.logs[b].arm(), app.wait_state(b, "dead"),
                     app.apply([app.config(b)], retry=[b])),
            lambda: (app.apply([app.config(b, use_this_camera=False)]), app.apply([app.config(b)])),
            lambda: (members.append(c), app.apply([app.config(c)])),
            lambda: app.apply([app.config(b, width=1280, height=720)]),
        ]

        def read_on_current_rings(camera_id):
            name = app.ring_name(camera_id)
            return [frame for frame in list(host.frames) if frame[0] == camera_id and frame[1] == name]

        try:
            for number, event in enumerate(events):
                event()
                for camera_id in members:
                    app.wait_state(camera_id, "ready")
                app.wait(lambda: all(host.readers.get(camera_id, ("",))[0] == app.ring_name(camera_id)
                                     for camera_id in members), "the host follows the new rings")
                app.wait(lambda: all(len(read_on_current_rings(camera_id)) >= 5 for camera_id in members),
                         "the host reads frames of each new ring")
            for camera_id, name, _, sfn, group_frame in list(host.frames):
                assert truth[(name, sfn)] == group_frame, (camera_id, name, sfn, group_frame, truth[(name, sfn)])
        finally:
            host.stop()
        assert not host.read_after_close


# ----- T-CAP-224 to T-CAP-227 -----

def test_t_cap_224_the_gate_freezes_while_a_camera_waits():
    """T-CAP-224, 5.2: while C is `waiting` and no camera is `starting`, no camera takes a frame; with D `starting`,
    A and B follow the count rule again."""
    statuses = {name: CameraStatus() for name in "ABCD"}
    for name in "AB":
        statuses[name].set_state("ready")
        statuses[name].frame_count.value = 5
    statuses["C"].set_state("waiting")
    orchestrator = CameraOrchestrator.from_statuses(statuses)
    for counts in ((5, 5), (5, 6)):
        statuses["A"].frame_count.value, statuses["B"].frame_count.value = counts
        assert [orchestrator.should_grab_by_id(name) for name in "ABC"] == [False, False, False], counts
    statuses["D"].set_state("starting")
    assert [orchestrator.should_grab_by_id(name) for name in "AB"] == [True, False]


def test_t_cap_225_each_camera_starts_again_at_one_time(monkeypatch, tmp_path):
    """T-CAP-225, host-api.md 5: A and B die, B later; one "apply again" of both. The rule check passes for both;
    when the values differ, the ring with the lower value has frames with no partner."""
    with capture_app(monkeypatch, [FakeScript(on_arm="remove"), FakeScript(on_arm="remove")]) as app:
        spies = Spies(monkeypatch, app)
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        app.factory.logs[a].arm()
        app.wait_state(a, "dead")
        count = app.group.cameras.orchestrator.camera_statuses[b].frame_count
        start = count.value
        app.wait(lambda: count.value > start + 60, "B runs alone")
        app.factory.logs[b].arm()
        app.wait_state(b, "dead")
        assert app.apply([app.config(a), app.config(b)], retry=[a, b]).status_code == 200
        app.wait_state(a, "ready")
        app.wait_state(b, "ready")
        since = take(app, tmp_path, spies, [a, b], "take")
        (first_a, frames_a), (first_b, frames_b) = (rule_check(app, spies, camera_id, since) for camera_id in (a, b))
        assert first_a >= 0 and first_b >= 0
        if first_a != first_b:
            low, high, frames = (first_a, first_b, frames_a) if first_a < first_b else (first_b, first_a, frames_b)
            assert any(low + k < high for k in frames.values()), "the lower ring has no frame alone"


def test_t_cap_226_quick_sync_gives_the_count_to_the_frame_of_one_pass_before(monkeypatch):
    """T-CAP-226, 5.3: a YUY2 camera with the Quick Sync fake (one frame held) joins and takes frames. At each ring
    write the gate count is `first_group_frame` plus the ring frame number, and the frame is the frame that the
    loop read one pass before."""
    from skellycam.core.camera.capture import encoder as encoder_module
    from skellycam.tests.capture.uncompressed import QuickSyncFake

    clock = VClock()
    source = ScriptSource(clock, raw=True)
    loop = joining_loop(monkeypatch, clock, CameraOrchestrator.from_statuses({"own": CameraStatus()}), "own",
                        source=source)
    QuickSyncFake(monkeypatch, available=True)
    loop.raw_format, loop.full_range = "YUY2", False
    loop.encoder = encoder_module.FrameEncoder("YUY2", 640, 480, False, True)
    loop._pass()
    assert loop.ring_writer.first == 0
    for _ in range(10):
        loop._pass()
    rows = loop.ring_writer.rows
    assert len(rows) >= 8
    for gate, k, sfn, frames in rows:
        assert gate == loop.ring_writer.first + k
        assert sfn == frames - 2, rows


class _Stop(BaseException):
    """A raise that `_close_rings` does not catch."""


def test_t_cap_227_the_generation_survives_a_raise(monkeypatch):
    """T-CAP-227, host-api.md 3: a reader close that raises `OSError` is recorded and B still closes; a raise of a
    `BaseException` and an attach that raises after a partial update still change the generation."""
    with capture_app(monkeypatch, scripts(2)) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        group = app.group
        configs = {camera_id: group.configs[camera_id] for camera_id in (a, b)}
        reader_a = group.ring_readers[a]
        close_a = reader_a.close

        def failing_close():
            close_a()
            raise OSError("x")

        reader_a.close = failing_close
        before = group.ring_generation
        with group._ring_lock:
            group._close_rings([a, b])
        assert group.ring_generation == before + 1
        assert group.close_failures == {a: "OSError: x"} and not group.ring_infos
        with group._ring_lock:
            group._open_rings(configs)
        ring_b = group.rings[b]

        def stop():
            raise _Stop()

        ring_b.close_and_unlink, real_close = stop, ring_b.close_and_unlink
        before = group.ring_generation
        with pytest.raises(_Stop), group._ring_lock:
            group._close_rings([b])
        assert group.ring_generation == before + 1
        real_close()
        attach = FrameRingReader.attach
        calls = []

        def attach_once(name):
            calls.append(name)
            if len(calls) == 2:
                raise OSError("attach")
            return attach(name)

        monkeypatch.setattr(FrameRingReader, "attach", staticmethod(attach_once))
        with group._ring_lock:
            group._close_rings([a])
        before = group.ring_generation
        with pytest.raises(OSError), group._ring_lock:
            group._open_rings(configs)
        assert group.ring_generation == before + 1


# ----- T-CAP-231 and T-CAP-232 -----

def test_t_cap_231_a_ring_at_minus_1_ends_closed(monkeypatch):
    """T-CAP-231, host-api.md 5: B stalls in `waiting` while C starts slowly; the ring of B gives -1, then `CLOSED`
    after B is `dead`."""
    group_scripts = [FakeScript(), FakeScript(stop_after_frame=110), FakeScript(rate=5.0)]
    with capture_app(monkeypatch, group_scripts) as app:
        a, b, c = app.factory.camera_ids
        app.detect()
        thread = threading.Thread(target=lambda: app.apply([app.config(cid) for cid in (a, b, c)]), daemon=True)
        thread.start()
        try:
            app.wait(lambda: app.group_or_none() is not None and b in app.group.ring_infos, "the ring of B")
            reader = FrameRingReader.attach(app.group.ring_infos[b].jpeg_ring_name)
            try:
                app.wait(lambda: app.state(b) == "waiting", "B waits")
                values = []
                while app.state(b) == "waiting":
                    values.append(reader.first_group_frame)
                app.wait_state(b, "dead")
                app.wait(lambda: reader.read(0).result is ReadResult.CLOSED, "the ring of B closes")
                assert values and set(values) == {-1}, values
                assert reader.first_group_frame == -1
            finally:
                reader.close()
        finally:
            thread.join(60)


def test_t_cap_232_a_mode_change_keeps_the_key_and_adds_2(monkeypatch):
    """T-CAP-232, host-api.md 3: during a resolution change of B, no snapshot lacks B; the old ring gets no frame
    and is not closed while B is `starting`; then the name changes and the generation goes up by 2 at once."""
    with capture_app(monkeypatch, [FakeScript(), FakeScript(modes=MODES)]) as app:
        a, b = app.factory.camera_ids
        ready_app_steps(app)
        group = app.group
        old = app.ring_name(b)
        reader = FrameRingReader.attach(old)
        seen, probes, stop = [], [], threading.Event()

        def poll():
            last = -1
            while not stop.is_set():
                generation, infos = group.ring_snapshot()
                seen.append((generation, infos.get(b) and infos[b].jpeg_ring_name))
                if infos.get(b) and infos[b].jpeg_ring_name == old:
                    newest = reader.read_newest()
                    last = max(last, newest.frame_number)
                    if app.state(b) == "starting":
                        probes.append(reader.read(last + 1).result)

        thread = threading.Thread(target=poll, daemon=True)
        thread.start()
        try:
            before = group.ring_generation
            assert app.apply([app.config(b, width=1280, height=720)]).status_code == 200
            app.wait_state(b, "ready")
        finally:
            stop.set()
            thread.join(10)
            reader.close()
        assert all(name is not None for _, name in seen), "a snapshot without B"
        assert ReadResult.NOT_YET_WRITTEN in probes, probes[:10]
        generations = {generation for generation, _ in seen}
        assert before in generations and before + 2 in generations and before + 1 not in generations, generations
        assert group.ring_generation == before + 2
