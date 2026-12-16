"""The camera writer of a take in the camera loop (specs/recorder.md section 10, ADR-8ZPD).

Only the loop thread calls a `TakeSink`. The loop keeps the decisions around it: it arms the hashes and sets
`recording_in_progress` after a start that returns true, and it moves the end of its last wait after a give that
returns true.
"""
import logging
import time

from skellycam.core.camera.capture.loop_timings import LoopTimings
from skellycam.core.camera_group.camera_orchestrator import FRAME_LOCK_WAIT_S
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes
from skellycam.core.ipc.pubsub.pubsub_topics import RecordingFinishedMessage
from skellycam.core.take_recorder import CameraTakeWriter, RecorderFrame, RecorderStalled, RecorderWriteError

logger = logging.getLogger(__name__)


def start_take_writer(camera_id, spec, progress=None, alive=None, timing=None) -> CameraTakeWriter:
    """Start the camera writer of a take (recorder.md 10 item 5). A spec of another camera is refused (D41)."""
    if spec.camera_id != camera_id:
        raise ValueError(f"the take spec of camera {spec.camera_id} came to camera {camera_id}")
    return CameraTakeWriter.start(spec, progress=progress, alive=alive, timing=timing)


class TakeSink:
    def __init__(self, camera_id: str, status, orchestrator, ipc, timings: LoopTimings):
        self.camera_id, self.status, self.orchestrator, self.ipc, self.timings = (
            camera_id, status, orchestrator, ipc, timings)
        self.writer: CameraTakeWriter | None = None
        self.writer_failed = False  # after a stall or a write error the loop calls only `end` (recorder.md 4.3)

    def start(self, spec, gate_count: int) -> bool:
        """Start the writer of `spec`, after the end of an older take. True only when the writer started; each
        failure sets `writer_failure`, and the camera runs on (ADR-P5VE)."""
        if self.writer is not None:
            self.end(gate_count)
        orchestrator = self.orchestrator
        if orchestrator.first_recording_frame_number.value == -1 or orchestrator.last_frame != -1:
            # The take ended (or its start failed) before this spec came: no writer (ADR-P5VE).
            text = f"camera {self.camera_id}: the take ended before its writer started"
            logger.warning(text)
            self.status.update_info(writer_failure=text)
            return False
        timing = self.timings.timing
        on = timing.on
        try:
            self.status.alive_count.value += 1  # the file open can take long; the watch is off in the pause too
            if on:
                t0 = timing.clock()
            self.writer = start_take_writer(self.camera_id, spec, self.status.writer_progress_at,
                                            self.status.alive_count, timing=timing)
            if on:
                self.timings.loop_steps.add("take_start", timing.clock() - t0)
            self.timings.add("writer", self.writer.timing_set)
            self.status.alive_count.value += 1
        except Exception as error:  # the camera runs on; the record start fails with this text (ADR-P5VE)
            text = f"camera {self.camera_id}: the take writer did not start: {error}"
            logger.error(text)
            self.status.update_info(writer_failure=text)
            return False
        self.writer_failed = False
        return True

    def give(self, frame: RecorderFrame | None) -> bool:
        """Give a frame, or a `missing` row for None. After a stall or a write error, nothing (4.3). True when the
        writer was called, also when it stalled: then its wait ended now (recorder.md 5.2)."""
        if self.writer is None or self.writer_failed:
            return False
        try:
            if frame is None:
                self.writer.give_missing()
            else:
                self.writer.give(frame)
        except (RecorderStalled, RecorderWriteError) as error:
            self.writer_failed = True
            text = f"disk stall on camera {self.camera_id}" if isinstance(error, RecorderStalled) else str(error)
            logger.error(f"Camera {self.camera_id}: the take ends: {text}")
            # The main process ends the take for every camera (recorder.md 5.3, 5.4) [C5].
            self.ipc.pubsub.topics[TopicTypes.RECORDING_FINISHED].publish(
                RecordingFinishedMessage(camera_id=self.camera_id, error=text))
        return True

    def end(self, gate_count: int) -> None:
        """End the camera writer with the frame count of the take (7.6) and send its result at once.

        With no last frame, the take did not end, and the frame count of the take is not known. When the take
        goes on (this camera ends alone), `abandon` writes the queued frames and the take level completes the
        pair after the join (7.4). When no take level follows (the group stops, the main process is gone),
        the first camera that ends sets the last frame of the take after the latest group frame, so that each
        camera finishes its pair with the same rows (placeholders to that frame, 7.3) and its `# end` line."""
        writer, self.writer = self.writer, None
        timing, steps = self.timings.timing, self.timings.loop_steps
        on = timing.on
        try:
            if self.orchestrator.last_frame == -1:
                lock = self.orchestrator.last_recording_frame_number.get_lock()
                # A bounded wait (unix-capture.md 4.10): a camera killed while it held the lock keeps it for ever.
                locked = not self.ipc.should_continue and lock.acquire(timeout=FRAME_LOCK_WAIT_S)
                if not locked:
                    if on:
                        t0 = timing.clock()
                    error = writer.abandon()
                    if on:
                        steps.add("take_end", timing.clock() - t0)
                    if not self.ipc.should_continue:  # with no lock: this camera ends its part of the take alone
                        error = error or (f"camera {self.camera_id}: no lock of the last frame of the take in "
                                          f"{FRAME_LOCK_WAIT_S:g} s")
                        logger.error(error)
                    if error is not None:  # the take level ends the take with this error (recorder.md 5.4)
                        self.ipc.pubsub.topics[TopicTypes.RECORDING_FINISHED].publish(
                            RecordingFinishedMessage(camera_id=self.camera_id, error=error))
                    return
                try:
                    if self.orchestrator.last_frame == -1:
                        # The gate lets another camera be one frame ahead, in hand but not yet counted: + 2.
                        latest = max(self.orchestrator.largest_gate_count(), gate_count)
                        self.orchestrator.last_frame = max(latest + 2, self.orchestrator.first_recording_frame_number.value)
                finally:
                    lock.release()
            frame_count = self.orchestrator.take_frame_count()
            if on:
                t0 = timing.clock()
            result = writer.end(frame_count)
            if on:
                steps.add("take_end", timing.clock() - t0)
            self.ipc.pubsub.topics[TopicTypes.RECORDING_FINISHED].publish(
                RecordingFinishedMessage(camera_id=self.camera_id, result=result))
        finally:
            self.timings.retire("writer")
            self.status.recording_in_progress.value = False

    def finish(self, dead: bool, gate_count: int) -> None:
        """The end of the loop, before the close (D38). `dead`: the camera died while its process runs, so it gives
        placeholders to the end of the take first (M1)."""
        if self.writer is None:
            return
        if dead:
            self._missing_until_end(gate_count)
        if self.writer is not None:
            self.end(gate_count)

    def _missing_until_end(self, gate_count: int) -> None:
        """A camera that died during a take: one placeholder row for each new group frame, up to the last
        frame of the take (recorder.md 7.3, section 10 item 7) [M1]. Blocking sleeps of 1 ms (4.3)."""
        number = gate_count
        orchestrator = self.orchestrator
        while self.ipc.should_continue and not self.status.should_close.value:
            last = orchestrator.last_frame
            # With no camera left in the gate, the last group frame of the stop is the one to reach.
            group = max(orchestrator.largest_gate_count(), last - 1 if last != -1 else -1)
            while number < group:
                number += 1
                self.status.frame_count.value = number
                if orchestrator.should_record_frame_number(frame_number=number)[0]:
                    self.give(None)
            if orchestrator.should_record_frame_number(frame_number=number + 1)[1]:
                return
            time.sleep(0.001)
