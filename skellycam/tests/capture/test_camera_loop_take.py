"""The take of the camera loop (recorder.md section 10, ADR-P5VE, ADR-8ZPD): a take start that fails sets no
`recording_in_progress` and arms no hashes, and after a caught stall the loop gives nothing more.

The loop runs on the test thread with the virtual clock of `loop_harness`. No camera and no real wait.
"""

from skellycam.tests.capture_timings.loop_harness import (
    ScriptSource, VClock, end_take, frames, make_loop, start_take, take_spec)


def assert_no_take(loop, spec, text):
    """The record start fails with `text` (ADR-P5VE): no writer, no file, and the main process does not unpause
    (`camera_group.py` reads `recording_in_progress` and `writer_failure`)."""
    assert text in loop.status.info_dict()["writer_failure"]
    assert not loop.status.recording_in_progress.value
    assert loop.hash_trigger != "recording"
    assert not spec.mkv_path.exists() and not spec.csv_path.exists()
    loop.gate.record = True
    frames(loop, 3)  # the frames of the take go only to the ring
    assert loop.finished == []


def test_a_take_spec_after_the_take_ended_starts_no_writer(monkeypatch, tmp_path):
    """The spec comes after the take ended (no first recording frame): no writer (ADR-P5VE)."""
    clock = VClock()
    loop = make_loop(monkeypatch, clock, ScriptSource(clock))
    loop._arm_hashes("ready")
    frames(loop, 2)
    spec = take_spec(tmp_path)
    loop._start_take(spec)
    assert_no_take(loop, spec, "the take ended before its writer started")


def test_a_take_writer_that_does_not_start_sets_no_recording(monkeypatch, tmp_path):
    """The writer start raises (here: the spec of another camera, D41): the camera runs on with no take."""
    clock = VClock()
    loop = make_loop(monkeypatch, clock, ScriptSource(clock))
    loop._arm_hashes("ready")
    frames(loop, 2)
    loop.gate.first_recording_frame_number.value = loop.gate_count + 1
    spec = take_spec(tmp_path, camera_id="c3d4")
    loop._start_take(spec)
    assert_no_take(loop, spec, "the take writer did not start")


def test_no_give_after_a_caught_stall(monkeypatch, tmp_path):
    """recorder.md 4.3, 5.2: a stall of the writer is caught and reported one time; then the loop gives no frame, and
    the end of its last wait does not move."""
    from skellycam.core.take_recorder import RecorderStalled

    clock = VClock()
    loop = make_loop(monkeypatch, clock, ScriptSource(clock))
    start_take(loop, tmp_path)
    writer = loop.take_writer
    gives = []

    def stalled(frame):
        gives.append(frame.frame_number)
        raise RecorderStalled("stall")

    monkeypatch.setattr(writer, "give", stalled)
    frames(loop, 1)
    waited = loop.last_wait_end
    assert gives == [loop.gate_count] and waited == clock.now()
    assert [message.error for message in loop.finished] == [f"disk stall on camera {loop.camera_id}"]
    frames(loop, 3)
    assert len(gives) == 1 and loop.last_wait_end == waited
    assert len(loop.finished) == 1
    end_take(loop)
    assert not loop.status.recording_in_progress.value
