"""The shared camera loop (specs/windows-capture.md, sections 5, 8 to 12).

One loop in each camera process serves each source (D6). The loop reads the time only through the
module name `perf_counter_ns`, so that a test can give it a virtual clock (ADR-HP7D item 12).
"""
import hashlib
import logging
import os
import pickle
import queue
import threading
import time
from collections import deque
from collections.abc import Callable
from multiprocessing import parent_process

import cv2
import numpy as np

from skellycam.core import capture_timings
from skellycam.core.camera.capture import encoder as capture_encoder
from skellycam.core.camera.capture import rate_check
from skellycam.core.camera.capture.failure_codes import WEDGE_CODES
from skellycam.core.camera.capture.exposure_search import (
    ExposureSearch,
    add_light_text,
    failed_text,
    gain_failed_text,
    search_values,
)
from skellycam.core.camera.capture.decode import DecodeInput, DecodeStage, decode_jpeg
from skellycam.core.camera.capture.modes import NO_FLOOR_MODE, NO_SIZE_MODE, RAW_FORMATS, at_floor, rates_equal, size_at_floor
from skellycam.core.camera.capture.source import (
    BOUNDED_CALL_LIMIT_S,
    CONTROL_NAMES,
    HASH_COUNT,
    CapturedFrame,
    CaptureFailure,
    CaptureRequest,
    ControlSetting,
    ControlState,
    empty_diagnostics,
    missing_members,
)
from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera.config.image_resolution import ImageResolution
from skellycam.core.camera_group.camera_orchestrator import FRAME_LOCK_WAIT_S
from skellycam.core.camera_group.camera_group_ipc import CameraGroupIPC
from skellycam.core.camera_group.camera_orchestrator import CameraOrchestrator
from skellycam.core.camera_group.camera_setup_failure import CameraSetupFailure
from skellycam.core.camera_group.camera_status import SEARCHABLE_STATES
from skellycam.core.ipc.frame_ring import (
    ERROR_FLAGS,
    FrameFlag,
    FrameRingWriter,
    check_jpeg,
    rotation_to_cw_deg,
)
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes
from skellycam.core.ipc.pubsub.pubsub_topics import (
    DeviceExtractedConfigMessage,
    DiagnosticsMessage,
    RecordingFinishedMessage,
)
from skellycam.core.take_recorder import (
    CameraTakeWriter,
    RecorderFrame,
    RecorderStalled,
    RecorderWriteError,
    parse_sof,
)
from skellycam.core.types.type_overloads import TopicSubscriptionQueue

logger = logging.getLogger(__name__)

perf_counter_ns = time.perf_counter_ns

STALL_NS = 2_000_000_000  # 9.5, D38
READY_LIMIT_NS = 15_000_000_000  # 9.3, D21
CONTROL_READ_INTERVAL_S = 1.0  # 11.4, U16
RECENT_FRAMES = 1024  # 10.2 [ADR-0R76]: the taken frames that a check gets: a set of 5 s (the bounded call) at 200 fps
JPEG_Q90 = [int(cv2.IMWRITE_JPEG_QUALITY), 90]  # ring 2.3, 8.8
DIAGNOSTICS_INTERVAL_NS = 1_000_000_000  # unix-capture.md 4.2 item 2: one dict each second
DIAGNOSTICS_LIMIT_BYTES = 32 * 1024  # the pickled message; a larger dict is not sent
DIAGNOSTICS_FLUSH_S = 1.0  # the longest wait of a camera process for its close dict to reach the pipe
SEARCH_WARNINGS = ("add_light", "exposure_search_failed", "gain_search_failed")  # 1.5: they clear at the next search
HELD_FIELDS = ("exposure_mode", "exposure", "exposure_found_at_fps", "gain")  # the held values of 1.3a and 1.3d item 9
# [GEH0]: the reply of the last set of a search comes within the limit of a bounded call (6.6) and a margin
FINAL_SET_LIMIT_NS = round((BOUNDED_CALL_LIMIT_S + 1.0) * 1e9)
FOCUS_GAIN = ("focus", "gain")  # windows-capture.md 11.5: the open writes focus, then gain (9.1 step 5)
CONTROL_ITEMS = ("control_change_failed", "control_value_clamped")  # of focus and gain (11.5.2 item 6, 11.5.4)
RANGE_FIELDS = ("min", "max", "step", "default", "auto_supported")  # `control_ranges()` (11.5.1), D-4 keys


def grid_value(value: int, control_range: tuple | None) -> int:
    """11.5.2 item 4, 11.5.4 [AP5N 15]: the nearest value of the step grid in the range (half up); with no range, the
    value. `control_range` is (min, max, step, default, auto_supported)."""
    if control_range is None:
        return value
    low, high, step = control_range[:3]
    value = min(max(value, low), high)
    if step and step > 0:
        value = low + int((value - low) / step + 0.5) * step
        if value > high:
            value -= step
    return value


def _controls_text(value: int | dict) -> str:
    """The controls of a set of the search for a text of camera-requests.md 1.5: `exposure -9` or `exposure -9 and gain
    0` (1.3d)."""
    if isinstance(value, dict):
        return " and ".join(f"{name} {setting}" for name, setting in value.items())
    return f"exposure {value}"


def _far(got, wanted: int, control_range: tuple | None) -> bool:
    """11.5.2 item 1: the read is more than one step from the wanted value (step 0 when not known)."""
    step = control_range[2] if control_range is not None and control_range[2] and control_range[2] > 0 else 0
    return got.value is None or abs(got.value - wanted) > step


class _Stop(Exception):
    """The group closes this camera."""


class _Hung(Exception):
    """A bounded call of the control thread did not return (6.6)."""


def camera_loop(source_factory: Callable, config: CameraConfig, ipc: CameraGroupIPC, orchestrator: CameraOrchestrator,
                update_camera_settings_subscription: TopicSubscriptionQueue,
                shm_subscription: TopicSubscriptionQueue,
                recording_info_subscription: TopicSubscriptionQueue) -> None:
    """Run one camera until the group closes it, or until it fails or dies. Never raises for a camera failure.

    `source_factory(config)` gives a new source for each open (ADR-HP7D item 10).
    """
    CameraLoop(source_factory, config, ipc, orchestrator, update_camera_settings_subscription, shm_subscription,
               recording_info_subscription).run()


def start_take_writer(camera_id, spec, progress=None, alive=None, timing=None) -> CameraTakeWriter:
    """Start the camera writer of a take (recorder.md 10 item 5). A spec of another camera is refused (D41)."""
    if spec.camera_id != camera_id:
        raise ValueError(f"the take spec of camera {spec.camera_id} came to camera {camera_id}")
    return CameraTakeWriter.start(spec, progress=progress, alive=alive, timing=timing)


def needs_reopen(requested: CameraConfig, current: CameraConfig) -> bool:
    """A change of resolution or rate reopens the camera (D31). Each other change is live (11.2)."""
    return ((requested.resolution, requested.capture_fourcc, requested.bgr_ring)
            != (current.resolution, current.capture_fourcc, current.bgr_ring)
            or (requested.framerate > 0 and not rates_equal(requested.framerate, current.framerate)))


class CameraLoop:
    encoder = None  # the JPEG encoder of a YUY2 or NV12 open (13.2); a class default for a loop that a test builds
    _warnings_lock = threading.Lock()  # the loop and the control thread both write `camera_warnings`; one per process
    control_stuck = False  # a control call still ran after the wait of the stop: no close of this loop restores (11.5.3)

    def __init__(self, source_factory, config, ipc, orchestrator, update_sub, shm_sub, recording_sub):
        self.source_factory, self.config, self.ipc, self.orchestrator = source_factory, config, ipc, orchestrator
        self.source = None
        self.camera_id = config.camera_id
        self.status = orchestrator.camera_statuses[config.camera_id]
        self.update_sub, self.shm_sub, self.recording_sub = update_sub, shm_sub, recording_sub
        self.gate_count = -1  # the frame number of the gate (5.3); it continues across a reopen
        self.ring_writer: FrameRingWriter | None = None
        self.bgr_ring_writer: FrameRingWriter | None = None
        self.decode_stage: DecodeStage | None = None
        self.old_ring_name: str | None = None
        self.ring_count = 0
        self.first_group_frame = -1  # the group frame of ring frame 0 of this open (ring 7.9)
        self.reference_rate = 0.0
        self.last_arrival = 0
        self.last_number = -1
        self.recent_frames: deque[tuple[int, int]] = deque(maxlen=RECENT_FRAMES)  # (sfn, arrival) of taken frames
        self.last_wait_end = 0  # the end of the last wait of the loop at the gate or in `give` (recorder.md 5.2)
        # 10.7: (sfn, arrival, gate wait total, read wait total) of each taken frame; the totals only grow
        self.take_log: deque[tuple[int, int, int, int]] = deque(maxlen=RECENT_FRAMES)
        self.gate_total_ns = self.read_total_ns = 0
        self.read_started: int | None = None  # the start of the `_read` of `_pass` that runs
        self.rate_verdict = True  # 10.6: false on a source that does not count delivered frames
        self.stage = "open"
        self.started = False
        self.take_writer: CameraTakeWriter | None = None
        self.take_failed = False  # after a stall or a write error the loop calls only `end` (recorder.md 4.3)
        self.last_good_payload: bytes | None = None  # its SOF gives the placeholder layout (recorder.md 6.4)
        self.check: dict | None = None  # the check after a live change (10.2)
        self.block: tuple[int, int] | None = None  # the block of a recording (10.3)
        self.slow = False
        self.replaced_base: int | None = None
        self.replaced_total = 0
        self.control: _ControlThread | None = None
        # The exposure search (camera-requests.md 1.3): the search, the config fields before it, the value of its
        # last set (None while it tries the values) and the results of its sets from the control thread.
        self.search: ExposureSearch | None = None
        self.search_before: dict | None = None
        self.search_final: int | None = None
        self.search_final_ns = 0  # when the last set of the search went to the control thread
        self.search_replies = queue.Queue()
        self.no_exposure = False  # the camera has no working exposure control (camera-requests.md 1.9) [K3]
        self.exposure_range: tuple | None = None  # (min, max, step) of the camera at this open (1.3 item 1) [GEH0]
        self.controls_state: dict | None = None  # the last read of the controls (8.4)
        self.af_off_ok: bool | None = None  # D-4: the focus of the read-back of the open (windows-capture.md 11.5.2 item 5)
        # The JPEG encode of a YUY2 or NV12 camera (13.2, 22.2): the encoder of this open and the input range that is
        # decided one time (13.3).
        self.encoder: capture_encoder.FrameEncoder | None = None
        self.raw_format: str | None = None
        self.full_range: bool | None = None
        self.signals = queue.Queue()
        self.hung = threading.Event()
        self._failure_lock = threading.Lock()
        self.failed = False
        self.lost_heartbeat = False  # not a camera fault: the close restores the controls (unix-capture.md 4.7)
        self.end_state: str | None = None  # the state that the end sets after the close
        # The diagnostics of the loop (unix-capture.md 4.2 item 3, 4.6.2 D-10, D-11)
        self.next_diagnostics_ns = 0
        self.diagnostics_logged = False  # one log line for a dict over the limit or a failed dict
        self.failure_code = self.failure_stage = None
        self.encoded = self.decoded_closed = self.dht_inserted = 0
        self.hash_trigger: str | None = None
        self.hashes: list[tuple[int, str]] = []  # (source_frame_number, SHA-256) of the bytes of the ring and recorder
        self.dqt_hashes: list[str] = []
        self.dht_present: bool | None = None
        # The capture timings (capture-timings.md 5.1): one control for each process, the set of this thread, the
        # set of each other writer instance by role ("source", "decode", "writer"), and the one reader.
        self.loop_thread = threading.current_thread()
        self.timing = capture_timings.TimingControl(lambda: perf_counter_ns())  # the module name: a test clock
        self.timing.on = bool(self.status.log_capture_times.value)  # a group made after a change to on starts on
        self.loop_steps = capture_timings.StepSet(self.timing, capture_timings.LOOP_STEPS)
        self.timing_sets: dict = {}
        self.timing_reader = capture_timings.WindowReader()
        self.timing_seq = 0
        self.timing_last: dict | None = None  # the last summary: a publish of another thread sends it again
        self.timing_start_ns = self.timing.clock() if self.timing.on else 0
        self.wait_ns = self.gate_ns = 0  # the waits of the passes since the last frame (3.1)
        self.timings_logged = False  # one log line for a fault of the timings
        for subscription in getattr(self.ipc.pubsub.topics.get(TopicTypes.DIAGNOSTICS), "subscriptions", ()):
            # The main process stops reading at the group close: an exit must not wait to flush a full pipe of
            # diagnostics (multiprocessing joins the feeder thread of each queue at the exit). A lost dict is no loss.
            subscription.cancel_join_thread()

    # ----- the run -----

    def run(self) -> None:
        hung = lost = False
        try:
            self._start_up()
            while self.ipc.should_continue and not self.status.should_close.value:
                self._pass()
            # The loop left with no stop flag and the group running: the heartbeat was lost. Read here, not in the
            # `finally`: no second read of the clock (a heartbeat that came back would hide the reason), and a
            # re-select clears the stop flag after the end; another BaseException is no lost heartbeat.
            lost = not self.status.should_close.value and self.ipc.running
        except _Stop:
            lost = not self.status.should_close.value and self.ipc.running
        except _Hung:
            hung = True
        except CaptureFailure as failure:
            hung = failure.hung
            self._fail(failure, at_end=not hung)
        except Exception as error:
            logger.exception(f"Camera {self.camera_id} loop error: {error}")
            self._fail(CaptureFailure(self.stage, f"{type(error).__name__}: {error}"), at_end=True)
        finally:
            if lost and not self.failed:
                self._lost_heartbeat()
            self._end(hung)

    def _lost_heartbeat(self) -> None:
        """Decision L: no heartbeat of the server for 10 s. This camera ends; its take files are finished and its
        camera released by `_end`. A live main process gets the reason in the status and ends the take with it."""
        text = "lost the server's heartbeat"
        self.lost_heartbeat = True
        if self.take_writer is not None:
            self.ipc.pubsub.topics[TopicTypes.RECORDING_FINISHED].publish(
                RecordingFinishedMessage(camera_id=self.camera_id, error=f"camera {self.camera_id} {text}"))
        self._fail(CaptureFailure(self.stage, text), at_end=not self.started)  # not started: `failed` after its close

    def _pass(self) -> None:
        self.status.alive_count.value += 1  # the main-process stall watch (unix-capture.md 4.10)
        if self.hung.is_set():
            raise _Hung()
        now = perf_counter_ns()
        if now >= self.next_diagnostics_ns:
            self.next_diagnostics_ns = now + DIAGNOSTICS_INTERVAL_NS
            self._publish_diagnostics()
        self._check_updates()
        if self.search is not None:
            self._search_step()
        if self.status.state == "waiting":
            self._wait_pass()
            return
        if self.status.should_pause.value:
            if not self.status.is_paused.value:
                self._publish_layout()  # a take starts paused: the take level reads the layout then
                self.status.is_paused.value = True
            time.sleep(0.05)  # T-CAP-49: a paused camera process uses under 2 % of one core
            return
        self.status.is_paused.value = False
        timing = self.timing
        on = timing.on
        if on:
            t0 = timing.clock()
        g0 = perf_counter_ns()  # 10.7: the wait at the gate
        if not self.orchestrator.should_grab_by_id(camera_id=self.camera_id):
            time.sleep(0.001)  # no spin at the gate (4.3)
            self.last_wait_end = perf_counter_ns()
            self.gate_total_ns += self.last_wait_end - g0
            if on:
                self.gate_ns += self.last_wait_end - t0  # 3.1: the read that exists ends a refused pass
            return
        if on:
            t1 = timing.clock()
            self.gate_ns += t1 - t0
        self.read_started = perf_counter_ns()
        self.gate_total_ns += self.read_started - g0
        frame = self._read()
        self.read_total_ns += perf_counter_ns() - self.read_started
        self.read_started = None
        t2 = None
        if on:
            retrieve = self.source.retrieve_ns if frame is not None and frame.format == "BGR" else None
            if retrieve is not None:  # 3.1: the OpenCV wait ends at the read before its retrieve (no read of its own)
                self.wait_ns += retrieve[0] - t1
            else:
                t2 = timing.clock()
                self.wait_ns += t2 - t1
        if frame is not None:
            if on:
                steps = self.loop_steps
                steps.add("camera_wait", self.wait_ns)
                steps.add("gate_wait", self.gate_ns)
            self.wait_ns = self.gate_ns = 0
            if self.encoder is not None and frame.format in RAW_FORMATS:
                self._encode(frame, on, t2)
            else:
                self._process(frame, on)

    def _read(self, deadline_ns: int | None = None) -> CapturedFrame | None:
        """`read_frame` with the stall watch (9.5): it waits at most until 2 s after the last arrival, or after
        the end of the last wait of the loop at the gate or in `give` (recorder.md 5.2, agent 32)."""
        since = max(self.last_arrival, self.last_wait_end)
        wake = since + STALL_NS
        for limit in (deadline_ns, self.check and self.check["deadline"], self.search and self.search.wake_ns):
            if limit:
                wake = min(wake, limit)
        frame = self.source.read_frame(max(wake - perf_counter_ns(), 0) / 1e9)
        if frame is None:
            if perf_counter_ns() - since >= STALL_NS:
                raise CaptureFailure(self.stage, "no frame for 2 s", code="stalled")
            check = self.check
            now = perf_counter_ns()
            if check is not None and check["deadline"] is not None and now >= check["deadline"]:
                # 10.2: no frame came by the deadline, so frame s_a + 59 cannot be in time
                self._too_slow(rate_check.measured_rate(*check["start"], self.last_number, now), check["start"][0], now)
            if self.search is not None:
                self.search.no_frame(now)
            return None
        self.last_arrival, self.last_number = frame.arrival_ns, frame.source_frame_number
        return frame

    # ----- start-up (9) -----

    def _start_up(self) -> None:
        self.started = False
        self.encoded = self.decoded_closed = self.dht_inserted = 0  # the counters of D-10 and D-11 count each open
        self._arm_hashes(None)  # the hashes of an earlier open go; the first `ready` arms a new set
        self.wait_ns = self.gate_ns = 0  # capture-timings.md 3.1: the start-up reads are not measured
        self.stage = "open"
        self.status.set_state("starting")
        self.status.update_info(failure=None, measured_fps=None)
        deadline = perf_counter_ns() + READY_LIMIT_NS
        config = self.config
        self.source = self._new_source(config)
        self.rate_verdict = self.source.counts_delivered_frames  # 10.6
        # `searches`: false for the OpenCV source of Linux and macOS (camera-requests.md 1.7); the endpoint reads it
        self.status.update_info(source=self.source.name, searches=self.source.searches)
        opened = self.source.open(CaptureRequest(camera_id=self.camera_id, width=config.resolution.width,
                                                 height=config.resolution.height, framerate=config.framerate,
                                                 capture_fourcc=config.capture_fourcc))
        self.last_arrival, self.last_number = perf_counter_ns(), -1
        self.recent_frames.clear()  # the source frame numbers start again at each open
        self.take_log.clear()
        # 10.2 [ADR-9K4F]: a reopen ends the check, also one whose live change the loop did not read yet. An old deadline
        # set `too_slow` inside the warm-up, and the stall watch then ended a healthy camera
        self.check, self.signals = None, queue.Queue()
        rate = opened.fps_num / opened.fps_den if opened.fps_num > 0 else 0.0
        if rate and not at_floor(rate):
            raise CaptureFailure("set mode", NO_FLOOR_MODE, code="below-floor")  # 14.1: OpenCV reports a rate under the floor
        if opened.width > 0 and not size_at_floor(opened.width, opened.height):
            raise CaptureFailure("set mode", NO_SIZE_MODE, code="below-floor")  # 14.1, 22.2 [YQN1 4]: a size under the floor
        # D22; with no reported rate (OpenCV), the requested rate and 30 for "auto" (ADR-PDD3 W2)
        self.reference_rate = rate or (config.framerate if config.framerate > 0 else rate_check.AUTO_REFERENCE_FPS)
        opencv = self.source.name == "opencv"
        self.status.update_info(mode=dict(width=opened.width, height=opened.height, fps_num=opened.fps_num,
                                          fps_den=opened.fps_den, format=opened.format),
                                jpeg_encoder="cv2" if opencv else None)
        # 13.2: a YUY2 or NV12 frame of a native source is encoded here; the OpenCV source gives BGR (14.1)
        self.raw_format = opened.format if opened.format in RAW_FORMATS and not opencv else None
        if self.raw_format and config.capture_fourcc == "MJPG":  # 22.2 [Q807, N72V 2]
            logger.info(f"Camera {self.camera_id}: no MJPG mode at 30 fps or more at {opened.width}x{opened.height}; "
                        f"it opens {self.raw_format}, and its frames are encoded to JPEG")
        raw_shape = capture_encoder.raw_shape(self.raw_format, opened.width, opened.height) if self.raw_format else None
        outside = [0, 0]  # 13.3: the Y values outside 16 to 235 in the warm-up frames, and all Y values
        self._check_deadline_of_start(deadline)
        self.stage = "set controls"
        self._set_start_controls(deadline)
        self._check_deadline_of_start(deadline)
        first = self.source.read_frame(0.0)  # a frame that waits since the read-back; later frames are warm-up frames
        if first is not None:
            self.last_arrival, self.last_number = first.arrival_ns, first.source_frame_number
        s0 = self.last_number + 1
        self.config = self.config.model_copy(update=dict(
            resolution=ImageResolution(width=opened.width, height=opened.height),
            framerate=rate or config.framerate))  # D17: the config stores the mode rate
        self.last_good_payload = None
        self._publish_config()
        self.stage = "warm-up"
        window_start = None
        while True:  # 9.2: 90 delivered frames, counted by `source_frame_number`
            frame = self._read_in_start(deadline)
            if frame is None:
                continue
            warm_up_frame = frame.source_frame_number - s0 + 1
            if raw_shape is not None and frame.payload.shape == raw_shape:
                count, total = capture_encoder.y_outside(frame.payload, self.raw_format)
                outside[0] += count
                outside[1] += total
            if window_start is None and warm_up_frame >= rate_check.WINDOW_FIRST:
                window_start = (frame.source_frame_number, frame.arrival_ns)
            # an empty window (the first frame seen is frame 90 or later) waits for one more frame
            if warm_up_frame >= rate_check.WARM_UP_FRAMES and frame.source_frame_number > window_start[0]:
                break
        if not self._searches():  # camera-requests.md 1.3b: a camera in AUTO has no start-up rate check
            self.stage = "rate check"
            measured = rate_check.measured_rate(*window_start, frame.source_frame_number, frame.arrival_ns)
            self.status.update_info(measured_fps=measured)
            if not rate_check.within_limit(measured, self.reference_rate):
                slow = rate_check.is_slow(measured, self.reference_rate)
                # section 12: a slow camera also gives the two rates of its reason, as numbers with 2 decimals
                facts = dict(declared_fps=round(self.reference_rate, 2), measured_fps=round(measured, 2)) if slow else None
                raise CaptureFailure("rate check", rate_check.slow_reason(self.reference_rate, measured),
                                     code="rate-low" if slow else "rate-high", facts=facts)
        if self.raw_format:
            self._open_encoder(opened, *outside)
        self.started = True
        self.stage = "streaming"
        self.status.set_state("waiting")
        self.control = _ControlThread(self)
        self._publish_diagnostics()  # at the end of the open
        self.next_diagnostics_ns = perf_counter_ns() + DIAGNOSTICS_INTERVAL_NS

    def _open_encoder(self, opened, outside: int, total: int) -> None:
        """13.3: decide the input range one time, before the first recorded frame, and log it (recorder.md 6.7). Then
        the encoder of 13.2: `cv2.imencode`, the only encoder of live capture [U Q1143]."""
        if self.full_range is None:
            setting = self.config.input_range
            if setting != "auto":
                self.full_range, why = setting == "full", "set in the camera config"
            elif total and outside / total > 0.01:
                self.full_range = True
                why = f"{100 * outside / total:.2f} % of the Y values of the warm-up are outside 16 to 235"
            else:
                self.full_range = opened.os_range == "full"
                why = f"the flag of the OS is {opened.os_range or 'not set'}"
            logger.info(f"Camera {self.camera_id}: input range {'full' if self.full_range else 'limited'} ({why})")
        self.encoder = capture_encoder.FrameEncoder(self.raw_format, opened.width, opened.height, self.full_range)
        self.status.update_info(jpeg_encoder=self.encoder.name)

    def _close_encoder(self) -> None:
        encoder, self.encoder = self.encoder, None
        if encoder is not None:
            encoder.close()

    def _encode(self, frame: CapturedFrame, on: bool, t0: int | None = None) -> None:
        """5.1 step 4 for YUY2 and NV12 (13.2): each frame whose JPEG came out goes on through the loop. One
        `jpeg_encode` sample for each call of `feed` (capture-timings.md 5.4 [ZEK6 11]): it starts at the read that
        ends `camera_wait` (`t0`). `_process` reads the clock again after `should_record_frame_number` (5.3)."""
        ready = self.encoder.feed(frame)
        if on:
            self.loop_steps.add("jpeg_encode", self.timing.clock() - t0)
        for item, jpeg, bgr in ready:
            self._process(item, on, jpeg=jpeg, bgr=bgr)

    def _new_source(self, config: CameraConfig):
        """A new source of the factory, checked before each driver call: a source that lacks a member of the contract
        fails here and never gets a default (windows-capture.md 4.1, ADR-8ZPD). A source with steps of its own
        (`timing_steps`) gets its own StepSet (capture-timings.md 5.1, 5.4)."""
        source = self.source_factory(config)
        missing = missing_members(source)
        if missing:
            raise TypeError(f"the source {type(source).__name__} has no {', '.join(missing)}")
        if source.timing_steps:
            source.timing_set = self.timing_sets["source"] = capture_timings.StepSet(self.timing, source.timing_steps)
        return source

    def _retire(self, role: str) -> None:
        """5.1: the set of a closed source, a stopped decode stage or an ended writer goes into the next summary."""
        self.timing_reader.retire(self.timing_sets.pop(role, None))

    def _check_deadline_of_start(self, deadline: int) -> None:
        if not self.ipc.should_continue or self.status.should_close.value:
            raise _Stop()
        if perf_counter_ns() >= deadline:
            raise CaptureFailure("warm-up", "not ready in 15 s", code="not-ready")

    def _read_in_start(self, deadline: int) -> CapturedFrame | None:
        """A start-up read: the 15 s limit is checked between the steps and on each warm-up frame (9.3)."""
        self._check_deadline_of_start(deadline)
        return self._read(deadline)

    def _set_start_controls(self, deadline: int) -> None:
        """9.1 steps 5 and 6. The config stores the read-back values (agent 44). `AUTO` sets its held value as a
        manual value (camera-requests.md 1.3a). The one call of an open with `auto=True` is the write of the request
        value `focus: "auto"` (windows-capture.md 11.5.2 item 4)."""
        value = self.config.exposure
        readback = self.source.set_controls({})  # a read: a camera with no exposure control gets no set (1.9)
        exposure = readback.get("exposure")
        self.no_exposure = exposure is not None and not exposure.present
        text = f"Camera {self.camera_id} has no manual exposure. SkellyCam does not set its exposure."
        self._replace_warnings(("no_manual_exposure",), [
            dict(kind="no_manual_exposure", camera_ids=[self.camera_id], control="exposure", text=text)
        ] if self.no_exposure else [])  # it comes again at each open (1.5)
        self.exposure_range = None if self.no_exposure else self.source.exposure_range()
        if self.no_exposure:
            logger.warning(text)
        else:
            if self.config.exposure_mode == "AUTO" and self.exposure_range is not None:
                # 1.3a: the held value is set at the nearest search value (with none, inside the range of the
                # camera), and the config stores the read-back
                low, high, _ = self.exposure_range  # (min, max, step), the one shape of each source
                values = search_values(self.exposure_range)
                opened_at = min(values, key=lambda v: abs(v - value)) if values else min(max(value, low), high)
                if opened_at != value:
                    logger.info(f"Camera {self.camera_id}: the held exposure {value} is not a search value in the "
                                f"range {low} to {high} of the camera; it opens at {opened_at}")
                    value = opened_at
            readback = self.source.set_controls({"exposure": ControlSetting(auto=False, value=value)})
        exposure = readback.get("exposure")
        if exposure is not None and exposure.present and exposure.value is not None:
            value = exposure.value
        self.config = self.config.model_copy(update=dict(exposure=value))
        self._publish_controls(self._set_focus_gain(readback))

    def _ranges(self) -> dict:
        return self.source.control_ranges()

    def _set_focus_gain(self, readback: ControlState) -> ControlState:
        """windows-capture.md 11.5.2 and 11.5.5: after the exposure call, focus and then gain, each in one bounded call
        of its own. Focus is written only for a focus value of the config (ADR-GXE9 rule 1): a number by the rule of
        11.5.2 item 1 (a write when the camera reads auto on, or when the read is more than one step from it), and the
        request value "auto" with auto on (item 4); with `focus: None` no call, and the camera stays as found. Gain: a
        write when the camera reads auto on, or when the config gives a value and the read is more than one step from
        it. A failure with no hang does not fail the open (item 6); a hang raises (item 7). The config stores each
        read-back of a written number; it never stores "auto" or a focus read with no value asked (item 5, T34V 1).
        Returns the last read."""
        takes = self.source.takes_focus_gain
        ranges = self._ranges() if takes else {}
        items, update, asked_focus = [], {}, self.config.focus
        if not takes and asked_focus == "auto":  # 11.5.2 item 4: ignored with one log line
            logger.info(f"Camera {self.camera_id}: this source does not set the focus. SkellyCam ignores focus auto.")
            update["focus"] = None
        for name in FOCUS_GAIN if takes else ():
            got, wanted, control_range = readback.get(name), getattr(self.config, name), ranges.get(name)
            if got is None or not got.present:  # the row "absent": no call, one log line for a given value
                if wanted is not None:
                    logger.info(self._no_control_text(name))
                update[name] = None
                continue
            if control_range is not None and control_range[0] == control_range[1]:  # a fixed lens: no call
                update[name] = None if name == "focus" else got.value  # [T34V 14]
                continue
            if name == "focus" and not isinstance(wanted, int):  # None: no write (GXE9 rule 1); "auto": item 4
                update[name] = None
                if wanted is None or got.auto:
                    continue
                if not (control_range and control_range[4]):
                    logger.info(self._no_auto_focus_text())
                    continue
                setting = ControlSetting(auto=True, value=None)
            else:
                if wanted is not None:
                    wanted, clamped = self._clamped(name, wanted, control_range)
                    items += clamped
                if not (got.auto or (wanted is not None and _far(got, wanted, control_range))):
                    update[name] = got.value
                    continue
                setting = ControlSetting(auto=False, value=wanted)
            try:
                readback = self.source.set_controls({name: setting})
                got = readback.get(name) or got
                reason = None if got.auto == setting.auto else f"it still reads auto {'on' if got.auto else 'off'}"
            except CaptureFailure as failure:
                if failure.hung:
                    raise
                reason = failure.reason
            if reason is not None:
                text = self._control_failed_text(name, setting, reason)
                logger.warning(text)
                items.append(dict(kind="control_change_failed", camera_ids=[self.camera_id], control=name, text=text))
            if not setting.auto:  # a failed focus write keeps the asked value, so the next open writes it again [T34V 2]
                update[name] = wanted if name == "focus" and reason is not None else got.value
        focus = readback.get("focus")  # D-4 `af_off_ok`: null for an absent focus, a source that sets no focus, and a
        # config with no focus value (the product asked for no write, 11.5.2 item 5 [T34V 3])
        self.af_off_ok = (None if not takes or focus is None or not focus.present or not isinstance(asked_focus, int)
                          else not focus.auto)
        if update:
            self.config = self.config.model_copy(update=update)
        self._replace_warnings(CONTROL_ITEMS, items, FOCUS_GAIN)  # the items of an earlier open clear (11.5.2 item 6)
        return readback

    def _no_control_text(self, name: str) -> str:
        return f"Camera {self.camera_id} has no {name} control. SkellyCam does not set its {name}."

    def _no_auto_focus_text(self) -> str:
        return f"Camera {self.camera_id} does not support auto focus. SkellyCam does not set it."

    def _control_failed_text(self, name: str, setting: ControlSetting, reason: str) -> str:
        """The text of `control_change_failed` of a focus or gain write at an open (11.5.2 item 6, 11.5.4, 11.5.5)."""
        if name == "focus" and setting.auto:
            return f"Camera {self.camera_id}: auto focus could not be turned on: {reason}."
        if name == "focus":
            return f"Camera {self.camera_id}: the focus could not be fixed: {reason}. Auto focus can still be on."
        return f"Camera {self.camera_id}: the gain could not be set: {reason}."

    def _clamped(self, name: str, asked: int, control_range: tuple | None) -> tuple[int, list]:
        """11.5.4 [AP5N 15]: a value outside the range or off its grid goes to the nearest value of the grid, with one
        log line and the item `control_value_clamped`; no HTTP 422."""
        value = grid_value(asked, control_range)
        if value == asked:
            return value, []
        low, high, step = control_range[:3]
        where = (f"is outside the range {low} to {high}" if not low <= asked <= high
                 else f"is not a step of the range {low} to {high} (step {step})")
        text = f"Camera {self.camera_id}: {name} {asked} {where}. SkellyCam set {value}."
        logger.warning(text)
        return value, [dict(kind="control_value_clamped", camera_ids=[self.camera_id], control=name, text=text)]

    def _replace_warnings(self, kinds: tuple, items: list, controls: tuple | list | None = None) -> None:
        """Replace the `camera_warnings` items of `kinds` (only those of `controls`, when given) with `items`. One lock:
        the loop and the control thread both write the list (camera-requests.md 1.5)."""
        with self._warnings_lock:
            kept = [item for item in self.status.warning_items("camera_warnings")
                    if item.get("kind") not in kinds or (controls is not None and item.get("control") not in controls)]
            self.status.set_warning_items(kept + list(items), "camera_warnings")

    def _wait_pass(self) -> None:
        """`waiting` (9.4): keep the stream, take no frame to the rings, join the gate with the others."""
        if self.ring_writer is None:
            self._attach_rings()
            if self.ring_writer is None:
                time.sleep(0.001)  # the main process makes the rings now; no read, so no stall in this short wait
                return
            self.last_arrival = perf_counter_ns()
            # 4.10 [4PPS item 10]: the watch counts from after the start of the clock of the in-process rule
            self.status.alive_count.value += 1
        self._read()
        if any(status.state == "starting" for status in list(self.orchestrator.camera_statuses.values())):
            return
        count = max(int(self.status.frame_count.value), self.orchestrator.largest_gate_count())
        self.gate_count = count
        self.first_group_frame = count + 1  # ring 7.9: stored before the state leaves `waiting` (host-api.md 5)
        self.ring_writer.set_first_group_frame(self.first_group_frame)
        self.status.frame_count.value = count
        self.ring_count = 0
        self.status.connected.value = True
        self._arm_hashes("ready")  # the first move to `ready` of this open (D-11); a live change does not arm
        if self._searches():
            self._start_search()  # camera-requests.md 1.3b: `waiting` to `adjusting`
        else:
            self.status.set_state("ready")

    # ----- the exposure search (camera-requests.md 1.3, 1.3b) -----

    def _searches(self) -> bool:
        """A camera in `AUTO` searches, except on a source that cannot (the OpenCV source of Linux and macOS, 1.7)."""
        return self.config.exposure_mode == "AUTO" and self.source.searches and not self.no_exposure

    def _start_search(self) -> None:
        """The one-shot search on the open stream, in the state `adjusting`. A check that runs stops (1.5)."""
        self.check = None
        self.status.search_count.value += 1
        self._replace_warnings(SEARCH_WARNINGS, [])
        self.search_before = {name: getattr(self.config, name) for name in HELD_FIELDS}
        while not self.search_replies.empty():  # a late reply of an earlier search
            self.search_replies.get_nowait()
        # 1.3d: a camera with a gain control gets the gain floor and the gain walk; `gain_before` is the last read. A
        # source with `takes_focus_gain` false sets no gain (windows-capture.md 11.5.1).
        gain = (self.controls_state or {}).get("gain")
        gain_range = (self._ranges().get("gain") if gain is not None and gain.present
                      and self.source.takes_focus_gain else None)
        self.search, self.search_final = ExposureSearch(
            self.reference_rate, None, self.exposure_range, rate_verdict=self.rate_verdict,
            gain_range=gain_range[:3] if gain_range else None, gain_before=gain.value if gain_range else None), None
        self.search.on_decided = self._search_window  # 10.7
        self.status.update_info(exposure_search=dict(state="running", chosen=None, add_light=False, reason=None,
                                                     trials=[], skipped=[]))
        self.status.set_state("adjusting")

    def _search_step(self) -> None:
        """One pass: take the results of the sets, send the next set to the control thread, and at the end set the
        result (or the held value after a failure) one more time (1.3 items 6 and 8). With a gain control the sets of
        the end also hold the gain: the chosen gain, or `gain_before` after a failure (1.3d items 5 and 8)."""
        search = self.search
        while not self.search_replies.empty():
            value, returned_ns, error, readback = self.search_replies.get_nowait()
            if self.search_final is None:
                search.set_done(value, returned_ns, error, readback)
                if isinstance(value, dict) and "exposure" in value:
                    # 1.3d item 3: a gain trial takes the 10th frame after the set returned, so the frames that the loop
                    # took before it read this reply count. The loop keeps no image of them: when the 10th frame is one
                    # of them (a reply later than 9 frames), the next frame measures, as after a frame that does not
                    # decode (1.3 item 2.3)
                    for sfn, arrival_ns in [frame for frame in self.recent_frames if frame[1] > returned_ns]:
                        search.frame(sfn, arrival_ns, lambda: None)
                continue
            if value != self.search_final:  # a reply of a value tried before the result
                continue
            if (isinstance(value, dict) and error is None and search.result["state"] == "done"
                    and readback.get("exposure") == value["exposure"] and readback.get("gain") is not None):
                if readback["gain"] != value["gain"]:  # 1.3d item 5 [8KWZ 32]: the exposure result stays
                    search.final_gain_readback(readback["gain"])
                readback = value
            if error is None and (readback is None or readback == value):
                self._end_search(self.search_final_ns)
                return
            if error:
                text = (f"the camera refused the set of {_controls_text(value)} ({error})" if isinstance(value, dict)
                        else f"the camera refused exposure {value} ({error})")
            else:
                name = next(n for n in value if readback.get(n) != value[n]) if isinstance(value, dict) else None
                text = (f"{name} {value[name]} read back as {readback.get(name)}" if name
                        else f"exposure {value} read back as {readback}")
            then = None if search.result["state"] == "done" else text  # the set of the held value after a failure
            if then is None:
                search.fail("set-failed" if error else "readback-differs", text)
            held = search.final_set(self.search_before["exposure"])  # 1.3d item 8: with `gain_before`
            if value == held:  # the held value failed too: no retry; the config and the text give what the camera has
                self._end_search(self.search_final_ns, held_failed=(value, None if error else readback, then))
                return
            self.search_final, self.search_final_ns = held, perf_counter_ns()
            self.control.requests.put(("search", held))
        now = perf_counter_ns()
        if self.search_final is not None and now - self.search_final_ns > FINAL_SET_LIMIT_NS:
            if search.result["state"] == "done":  # [GEH0]: no camera stays `adjusting` for ever
                search.fail("set-failed", f"the set of {_controls_text(self.search_final)} gave no answer in "
                                          f"{FINAL_SET_LIMIT_NS / 1e9:g} s")
            self._end_search(now)  # 10.2 [ADR-0R76]: no answer: the check counts no frame from before the time-out
            return
        search.tick(now)
        if search.result is None:
            value = search.take_pending(perf_counter_ns())  # the first set starts the limit of 20 s
            if value is not None:
                self.control.requests.put(("search", value))
        elif self.search_final is None:
            self.search_final = search.final_set(self.search_before["exposure"])
            self.search_final_ns = perf_counter_ns()
            self.control.requests.put(("search", self.search_final))

    def _end_search(self, after_ns: int, held_failed: tuple | None = None) -> None:
        """The config holds the result, or its fields of before the search after a failure; then the check of 10.2
        from `after_ns`: the time read just before the last set went to the control thread when that set answered
        [ADR-JWZ1], or the time-out when it gave no answer [ADR-0R76]. `held_failed`: (the set, its read-back or None
        after an error, the text of its failure or None when it was the first failure) when the set of the held value
        failed (1.3d item 8)."""
        search, before = self.search, self.search_before
        self.search = None
        result = search.result
        gain = result.get("gain")
        # 1.3d items 1 and 8: a last set that holds the gain holds `gain_before`, the gain of the read, not of the config
        kept_gain = before["gain"] if search.gain_range is None else search.gain_before
        if result["state"] == "done":  # 1.3d item 5: the chosen gain, or `gain_before` with no gain result
            self.config = self.config.model_copy(update=dict(
                exposure_mode="AUTO", exposure=result["chosen"], exposure_found_at_fps=self.reference_rate,
                gain=kept_gain if gain is None else gain))
            texts = [("add_light", add_light_text(self.camera_id, self.reference_rate, result["trials"]))
                     ] if result["add_light"] else []
        else:  # [GEH0]: AUTO stays the stored mode; the camera keeps its held values
            exposure, text = before["exposure"], failed_text(self.camera_id, search.detail, before["exposure"])
            if held_failed is not None:  # no retry: the config and the text give the values of the read-back
                asked, got, then = held_failed
                asked = asked if isinstance(asked, dict) else {"exposure": asked}
                got = got if got is None or isinstance(got, dict) else {"exposure": got}
                detail = search.detail if then is None else f"{search.detail}; then {then}"
                if got is not None and None not in got.values():
                    exposure, kept_gain = got["exposure"], got.get("gain", kept_gain)
                    end = f"The exposure is {exposure}" + (f" and the gain is {got['gain']}" if "gain" in got else "")
                    text = f"Camera {self.camera_id}: the exposure search failed: {detail}. {end}."
                else:  # no read after the failure: the config keeps the held values, which the next open sets
                    text = (f"Camera {self.camera_id}: the exposure search failed: {detail}. The camera did not "
                            f"confirm {_controls_text(asked)}.")
            self.config = self.config.model_copy(update=dict(exposure_mode="AUTO", exposure=exposure,
                                                             exposure_found_at_fps=before["exposure_found_at_fps"],
                                                             gain=kept_gain))
            texts = [("exposure_search_failed", text)]
        if result.get("gain_reason") is not None:  # 1.5 [8KWZ 21]: the text gives the gain after the last set
            texts.append(("gain_search_failed", gain_failed_text(self.camera_id, search.gain_detail, self.config.gain)))
        for _, text in texts:
            logger.warning(text)
        self._replace_warnings(SEARCH_WARNINGS, [
            dict(kind=kind, camera_ids=[self.camera_id], control="gain" if kind == "gain_search_failed" else "exposure",
                 text=text) for kind, text in texts])
        # `held`: the main process copies the held value into its config once for each search (camera_group.py)
        self.status.update_info(exposure_search=result, held=dict(
            count=self.status.search_count.value, **{name: getattr(self.config, name) for name in HELD_FIELDS}))
        self._start_check(after_ns)  # `self.search` is None: the frames taken since then count once

    def _start_check(self, after_ns: int) -> None:
        """A new check of 10.2 from `after_ns` (see the callers). Each frame that the loop took after `after_ns`,
        before this call, counts, so the skip of 15 is exact [ADR-53VB, ADR-JWZ1, ADR-0R76]."""
        self.check = dict(after=after_ns, first=None, start=None, deadline=None)
        self.status.set_state("checking")
        for sfn, arrival_ns in [frame for frame in self.recent_frames if frame[1] > after_ns]:
            self._feed_check(sfn, arrival_ns)

    def _brightness(self, payload: bytes, image, flags: int) -> float | None:
        """1.3 item 2.3: the mean of all pixels of the decoded image (`np.mean`, all channels), as sfn26. The bytes
        that passed the JPEG check; None for a frame with error flags or that does not decode [GEH0]."""
        if flags & ERROR_FLAGS:
            return None
        if image is None:
            image = decode_jpeg(payload)
        return float(np.mean(image)) if image is not None else None

    def _measured_brightness(self, payload: bytes, image, flags: int) -> float | None:
        """`_brightness` in the bracket of `exposure_search_brightness` (capture-timings.md 3.1)."""
        timing = self.timing
        if not timing.on:
            return self._brightness(payload, image, flags)
        t0 = timing.clock()
        value = self._brightness(payload, image, flags)
        self.loop_steps.add("exposure_search_brightness", timing.clock() - t0)
        return value

    def _attach_rings(self) -> None:
        while not self.shm_sub.empty():
            info = self.shm_sub.get().ring_infos.get(self.camera_id)
            # A message that names the old ring is stale: it came for a change of another camera (ring 7.2).
            if info is not None and info.jpeg_ring_name != self.old_ring_name:
                self.ring_writer = FrameRingWriter.attach(info.jpeg_ring_name)
                if info.bgr_ring_name:
                    self._start_decode(FrameRingWriter.attach(info.bgr_ring_name))
                return

    def _start_decode(self, writer: FrameRingWriter) -> None:
        self.bgr_ring_writer = writer
        self.decode_stage = DecodeStage(writer, timing=self.timing)
        self.timing_sets["decode"] = self.decode_stage.timing_set
        self.decode_stage.start()

    # ----- each frame (5.1) -----

    def _process(self, frame: CapturedFrame, on: bool = False, jpeg: bytes | None = None,
                 bgr: np.ndarray | None = None) -> None:
        """`on`: the capture timings measure this frame. Brackets that follow one another share one clock read (`t`),
        so the loop reads the clock at most 10 times for each frame (capture-timings.md 5.3). `jpeg`: the JPEG of a
        YUY2 or NV12 frame (13.2; `b""` for a frame of the wrong length), with `bgr`, the image that `cv2` encoded."""
        if self.replaced_base is None:
            self.replaced_base = self.source.replaced_count  # the first frame in the gate (5.2, agent 49)
        self.gate_count += 1
        number = self.gate_count
        should_record, should_finish = self.orchestrator.should_record_frame_number(frame_number=number)
        timing, steps = self.timing, self.loop_steps
        if on:
            t = timing.clock()
        image = None
        if frame.format == "BGR":
            image = frame.payload
            payload = cv2.imencode(".jpg", image, JPEG_Q90)[1].tobytes()
            if on:
                t, t0 = timing.clock(), t
                steps.add("jpeg_encode", t - t0)
            delivered_len = len(payload)
            self.encoded += 1
        elif jpeg is not None:
            image, payload, delivered_len = bgr, jpeg, len(jpeg)
            self.encoded += bool(jpeg)
        else:
            payload, delivered_len = frame.payload, frame.delivered_len
        # 13.2 [agent 36]: a raw frame of the wrong length is not encoded; its slot is flagged CAPTURE_ERROR
        payload, flags = check_jpeg(payload, delivered_len=delivered_len,
                                    driver_error=frame.driver_error or jpeg == b"")
        if on:
            t, t0 = timing.clock(), t
            steps.add("capture_check", t - t0)
        if frame.discontinuity:
            flags |= FrameFlag.DISCONTINUITY  # D34
        if not flags & ERROR_FLAGS:
            self.last_good_payload = payload
        if flags & FrameFlag.DHT_INSERTED:
            self.dht_inserted += 1
        if len(self.hashes) < HASH_COUNT and (self.hash_trigger == "ready" or (self.hash_trigger and should_record)):
            self._hash(payload, frame.source_frame_number, flags)
            if on:
                t, t0 = timing.clock(), t
                steps.add("frame_hash", t - t0)
        fields = dict(frame_number=self.ring_count, arrival_ns=frame.arrival_ns, sample_ns=frame.sample_ns,
                      source_frame_number=frame.source_frame_number, flags=int(flags),
                      rotation_cw_deg=rotation_to_cw_deg(self.config.rotation))
        if should_record:  # the recorder first, then the ring, with the same bytes (ring 5.3, 5.7)
            self._give(RecorderFrame(payload=payload, frame_number=number, arrival_ns=frame.arrival_ns,
                                     sample_ns=frame.sample_ns, source_frame_number=frame.source_frame_number,
                                     flags=int(flags), delivered_len=delivered_len,
                                     rotation_cw_deg=fields["rotation_cw_deg"]))
            if on:
                t, t0 = timing.clock(), t
                steps.add("recorder_give", t - t0)
        elif should_finish and self.take_writer is not None:
            self._close_take()
            if on:
                t = timing.clock()  # take_end has its own bracket
        self.ring_count += 1
        try:
            self.ring_writer.write(payload, **fields)
            if on:
                t, t0 = timing.clock(), t
                steps.add("ring_write", t - t0)
                steps.add("arrival_to_published", t - frame.arrival_ns)
            if self.decode_stage is not None:
                # The one decode is in the decode stage; the recorder needs none (recorder.md 10 item 6, D9).
                if image is not None:
                    item = DecodeInput(payload=image, source="BGR", first_group_frame=self.first_group_frame, **fields)
                elif jpeg is not None:  # a raw frame with no BGR image (13.2: of the wrong length), with its range
                    item = DecodeInput(payload=frame.payload, source=frame.format, full_range=bool(self.full_range),
                                       first_group_frame=self.first_group_frame, **fields)
                else:
                    item = DecodeInput(payload=payload, source="JPEG", first_group_frame=self.first_group_frame, **fields)
                self.decode_stage.waiting_place.put(item)
        except Exception as error:  # a failing ring write does not stop capture or recording (ring 5.3)
            logger.exception(f"Frame ring write failed for camera {self.camera_id}: {error}")
        self.status.frame_count.value = number
        self.status.replaced_count.value = self.replaced_total + self.source.replaced_count - self.replaced_base
        self.recent_frames.append((frame.source_frame_number, frame.arrival_ns))
        self.take_log.append((frame.source_frame_number, frame.arrival_ns, self.gate_total_ns, self.read_total_ns))
        self._feed_check(frame.source_frame_number, frame.arrival_ns)
        if self.search is not None:
            self.search.frame(frame.source_frame_number, frame.arrival_ns,
                              lambda: self._measured_brightness(payload, image, flags))
        self._feed_block(frame)

    def _feed_check(self, sfn: int, arrival_ns: int) -> None:
        """The check after a live change (10.2): skip 15 delivered frames, then measure over 60. Skipped frame 1
        is the first frame that arrived after `after` (the start of the set) [ADR-53VB]."""
        check = self.check
        if check is None or self.search is not None or arrival_ns <= check["after"]:
            return
        if check["first"] is None:
            check["first"] = sfn
        if check["start"] is None:
            if sfn >= check["first"] + rate_check.CHECK_SKIP:
                check["start"] = (sfn, arrival_ns)
                check["deadline"] = rate_check.early_deadline_ns(arrival_ns, self.reference_rate)
            return
        if sfn < check["start"][0] + rate_check.CHECK_FRAMES - 1:
            if arrival_ns > check["deadline"]:
                # 10.2: a later frame came after the deadline, so frame s_a + 59 did not come in time
                self._too_slow(rate_check.measured_rate(*check["start"], sfn, arrival_ns), check["start"][0])
            return
        measured = rate_check.measured_rate(*check["start"], sfn, arrival_ns)
        self.check = None
        self.status.update_info(measured_fps=measured)
        within = rate_check.within_limit(measured, self.reference_rate)
        self._log_check(check["start"][0], measured, within)
        if not self._check_waits():  # a newer change starts a new check (agent 27)
            self.status.set_state("ready" if within or not self.rate_verdict else "too_slow")  # 10.6: no verdict

    def _too_slow(self, measured: float, s_a: int, end_ns: int | None = None) -> None:
        """The early decision of 10.2. Only a frame that did not come decides it: a frame that came in time
        but waits (paused, or at the gate) gives no decision.

        `measured` is the rate of the window up to the decision: the frames delivered since frame s_a, over
        the time since t_a. It is below the limit by the rule of the deadline. The status shows it (8.4)."""
        self.check = None
        if self.search is not None:
            return
        self.status.update_info(measured_fps=measured)
        self._log_check(s_a, measured, False, end_ns)
        if not self._check_waits():
            self.status.set_state("too_slow" if self.rate_verdict else "ready")  # 10.6: no verdict

    def _log_check(self, s_a: int, measured: float, within: bool, end_ns: int | None = None) -> None:
        """The log lines of a 10.2 check that decided: the line of 10.7 outside the limit, and the measured rate on a
        source with no verdict (10.6)."""
        if not within:
            self._window_line("the rate check", s_a, measured, end_ns)
        if not self.rate_verdict:
            logger.info(f"Camera {self.camera_id}: the rate check measures {measured:.2f} fps at "
                        f"{self.reference_rate:g} fps; no rate verdict on this source")

    def _search_window(self, value: int, s_a: int, measured: float, end_ns: int | None) -> None:
        """10.7: the window that decided a value of the exposure search."""
        if not rate_check.within_limit(measured, self.reference_rate):
            self._window_line(f"the exposure search at {value}", s_a, measured, end_ns)

    def _window_line(self, window: str, s_a: int, measured: float, end_ns: int | None = None) -> None:
        """10.7: one line for a rate window outside the limit, from frame `s_a` to the last taken frame, or to
        `end_ns` when the window ended with no frame."""
        taken = [entry for entry in self.take_log if entry[0] >= s_a]
        if not taken:
            return
        times = [entry[1] for entry in taken]
        if end_ns is not None and end_ns > times[-1]:
            times.append(end_ns)
        reading = perf_counter_ns() - self.read_started if self.read_started is not None else 0
        gap = max((b - a for a, b in zip(times, times[1:])), default=0)
        logger.info(f"Camera {self.camera_id}: {window} measures {measured:.2f} fps at {self.reference_rate:g} fps: "
                    f"{len(taken)} frames taken in {(times[-1] - times[0]) / 1e9:.2f} s; "
                    f"{(self.gate_total_ns - taken[0][2]) / 1e6:.0f} ms waited at the gate; "
                    f"{(self.read_total_ns + reading - taken[0][3]) / 1e6:.0f} ms waited in the read; "
                    f"longest gap between takes {gap / 1e6:.0f} ms")

    def _feed_block(self, frame: CapturedFrame) -> None:
        """10.3: one warning for each slow period of a recording; blocks of 60 delivered frames."""
        if self.take_writer is None:
            self.block, self.slow = None, False
            return
        if self.block is None:
            self.block = (frame.source_frame_number, frame.arrival_ns)
            return
        if frame.source_frame_number < self.block[0] + rate_check.BLOCK_FRAMES:
            return
        measured = rate_check.measured_rate(*self.block, frame.source_frame_number, frame.arrival_ns)
        if not rate_check.within_limit(measured, self.reference_rate):
            self._window_line("the recording block", self.block[0], measured)
        slow = self.rate_verdict and rate_check.is_slow(measured, self.reference_rate)  # 10.6: no "slow"
        if slow and not self.slow:
            logger.warning(f"Camera {self.camera_id} is slow during the recording: {measured:.2f} fps")
        self.slow = slow
        self.block = (frame.source_frame_number, frame.arrival_ns)

    # ----- changes (8.3, 11.2) and recordings -----

    def _check_updates(self) -> None:
        if not self.update_sub.empty():
            requested = self.update_sub.get().requested_configs.get(self.camera_id)
            if requested is not None:
                self._apply_change(requested)
        while not self.recording_sub.empty():
            spec = self.recording_sub.get().take_specs.get(self.camera_id)
            if spec is not None:
                self._start_take(spec)
        while not self.signals.empty():  # first: a queued live change lands before a search starts
            kind, after_ns, config = self.signals.get_nowait()
            if self.search is not None:  # [GEH0]: its other fields (rotation) land; the search keeps its held fields
                self.config = config.model_copy(update={name: getattr(self.config, name) for name in HELD_FIELDS})
                continue
            self.config = config
            if kind == "check":  # windows-capture.md 11.5.4 [AP5N 3]: a focus change ("config") starts no check
                self._start_check(after_ns)  # 10.2: the frames taken after the change and before this read count
        if self.status.search_requested.value:
            self._requested_search()

    def _requested_search(self) -> None:
        """The button or "Search again" (camera-requests.md 1.2 (c)): the camera goes to `AUTO` and searches. Never
        during a take, and only on a stream that runs (1.5); the main process checks the states first."""
        if (self.search is None and self.take_writer is None and not self.status.should_pause.value
                and not self.no_exposure and self.status.state in SEARCHABLE_STATES):
            self._start_search()
            self.config = self.config.model_copy(update=dict(exposure_mode="AUTO"))
        self.status.search_requested.value = False  # last: the main process then sees the new count and state

    def _check_waits(self) -> bool:
        """A newer change that starts a check waits (agent 27); a focus change ("config") does not (11.5.4)."""
        with self.signals.mutex:  # shortcut: the private deque of queue.Queue, one read with its own lock
            return any(item[0] == "check" for item in self.signals.queue)

    def _kept_focus_gain(self, requested: CameraConfig, current: CameraConfig) -> CameraConfig:
        """windows-capture.md 11.5.4 [8KWZ 25]: a request with None keeps the current focus and gain; a camera in `AUTO`
        keeps its held gain (11.5.5)."""
        update = {}
        if requested.focus is None:
            update["focus"] = current.focus
        if requested.gain is None or requested.exposure_mode == "AUTO":
            update["gain"] = current.gain
        return requested.model_copy(update=update) if update else requested

    def _focus_gain_changes(self, requested: CameraConfig, current: CameraConfig) -> tuple[dict, list, dict]:
        """windows-capture.md 11.5.4, 11.5.5: the live changes of focus and gain of a request, the clamp items, and the
        config values (the current value of a control that the request cannot change)."""
        changes, items, values = {}, [], {}
        takes = self.source.takes_focus_gain
        for name in FOCUS_GAIN:
            asked = getattr(requested, name)
            if asked is None or asked == getattr(current, name):
                continue
            control = (self.controls_state or {}).get(name)
            value = getattr(current, name)
            if not takes or control is None or not control.present:  # ignored with one log line, as at the open
                logger.info(self._no_control_text(name) if takes else
                            f"Camera {self.camera_id}: this source does not set the {name}. SkellyCam ignores {name} {asked}.")
                if asked == "auto":
                    value = None  # the config never stores "auto" (11.5.4 [T34V 13])
            elif asked == "auto":  # 11.5.4 [T34V 4]: back to the camera's own auto focus, in one bounded call
                value = None
                control_range = self._ranges().get(name)
                if not (control_range and control_range[4]):
                    logger.info(self._no_auto_focus_text())
                elif not control.auto:
                    changes[name] = ControlSetting(auto=True, value=None)  # the call form of the restore (11.5.3)
                if name not in changes:  # an "auto" with no call: the config holds None, so the focus items clear
                    self._replace_warnings(CONTROL_ITEMS, [], [name])
            else:
                value, clamped = self._clamped(name, asked, self._ranges().get(name))
                items += clamped
                if value != getattr(current, name):
                    changes[name] = ControlSetting(auto=False, value=value)
            values[name] = value
        return changes, items, values

    def _apply_change(self, requested: CameraConfig) -> None:
        current = self.config
        requested = self._kept_focus_gain(requested, current)
        if needs_reopen(requested, current):
            self._reopen(requested)
            return
        if requested.exposure_mode == "AUTO" and current.exposure_mode != "AUTO" and self.search is None \
                and self.source.searches and not self.no_exposure \
                and not self.status.should_pause.value and self.take_writer is None:  # 1.1 [G4]: never in a take
            # camera-requests.md 1.2 (c): a switch to AUTO searches on the open stream; the response sees `adjusting`
            self._start_search()  # it keeps the MANUAL setting of before, for a failed search (1.3 item 6)
            self.config = requested.model_copy(update=dict(
                framerate=current.framerate, resolution=current.resolution, exposure=current.exposure,
                exposure_found_at_fps=current.exposure_found_at_fps, focus=current.focus))
            # The owner, 2026-12-08: the focus of the request applies too. The control thread sets it before the first
            # exposure trial (its queue is in order). The gain is the held gain in AUTO (11.5.5), so only focus remains.
            changes, items, values = self._focus_gain_changes(requested, current)
            if changes:  # the control thread publishes the config with the read-back, for the response
                self.control.requests.put((self.config.model_copy(update=values), changes, items))
                return
            if items:
                self._replace_warnings(("control_value_clamped",), items, [item["control"] for item in items])
            self.config = self.config.model_copy(update=values)  # for example "auto" with no call: focus None
            self._publish_config(warnings=items)
            return
        adopted = requested.model_copy(update=dict(framerate=current.framerate, resolution=current.resolution))
        if requested.exposure_mode == "MANUAL":
            adopted = adopted.model_copy(update=dict(exposure_found_at_fps=None))  # camera-requests.md 1.3a
        else:
            adopted = adopted.model_copy(update=dict(exposure=current.exposure,
                                                     exposure_found_at_fps=current.exposure_found_at_fps))
        changes, items = {}, []
        if self.no_exposure:  # 1.9 [K3]: an exposure in a request is ignored, not refused; the warning stays
            pass
        elif requested.exposure_mode == "MANUAL" and (current.exposure_mode, current.exposure) != ("MANUAL", requested.exposure):
            changes["exposure"] = ControlSetting(auto=False, value=requested.exposure)
        more, items, values = self._focus_gain_changes(requested, current)
        changes.update(more)
        adopted = adopted.model_copy(update=values)
        if changes:
            if "exposure" in changes:
                self._replace_warnings(SEARCH_WARNINGS, [])  # 1.5: an exposure change
            # A failed change publishes self.config: it must hold the request's number and name (camera-requests.md 8.1)
            self.config = current.model_copy(update=dict(camera_index=requested.camera_index,
                                                         camera_name=requested.camera_name))
            self.control.requests.put((adopted, changes, items))  # live, on the control thread (U16)
            return
        if items:  # a clamp to the value that the camera holds: no set; the item still goes out (11.5.4)
            self._replace_warnings(("control_value_clamped",), items, [item["control"] for item in items])
        self.config = adopted
        self._publish_config(warnings=items)

    def _reopen(self, requested: CameraConfig) -> None:
        """A change of resolution or rate reopens only this camera and recreates its rings (D31, ring 7.5)."""
        self.status.set_state("starting")  # the stall watch is off during the close (unix-capture.md 4.10)
        self._stop_control()
        if self.control_stuck:  # 11.5.3 item 6: no new open; `_end` closes with no restore, and the record stays
            raise CaptureFailure("streaming", f"a control call did not end in {BOUNDED_CALL_LIMIT_S + 1.0:g} s; the "
                                             f"camera is closed with no restore", code="control-failed")
        self.status.set_state("starting")  # again: a live change of the control thread can set `checking` (F3)
        self._close_rings()
        self._add_replaced()
        self._close_encoder()
        self.source.close(restore=True, keep=FOCUS_GAIN)  # windows-capture.md 11.5.3 item 6 [8KWZ 37]
        self._retire("source")
        if self.search is not None:  # [GEH0]: as `_end`, the search ends as `camera-closed` in the status
            self.search.cancel()
            self.status.update_info(exposure_search=self.search.result)
            self.search = None
        if requested.exposure_mode == "AUTO":  # camera-requests.md 1.3a [A8]: the held value, not the request's
            requested = requested.model_copy(update=dict(exposure=self.config.exposure,
                                                         exposure_found_at_fps=self.config.exposure_found_at_fps))
        self.config = requested  # `_apply_change` kept the current focus and gain (11.5.4 [8KWZ 25])
        self._start_up()

    # ----- the take (recorder.md section 10) -----

    def _start_take(self, spec) -> None:
        if self.take_writer is not None:
            self._close_take()
        orchestrator = self.orchestrator
        if orchestrator.first_recording_frame_number.value == -1 or orchestrator.last_frame != -1:
            # The take ended (or its start failed) before this spec came: no writer (ADR-P5VE).
            text = f"camera {self.camera_id}: the take ended before its writer started"
            logger.warning(text)
            self.status.update_info(writer_failure=text)
            return
        timing = self.timing
        on = timing.on
        try:
            self.status.alive_count.value += 1  # the file open can take long; the watch is off in the pause too
            if on:
                t0 = timing.clock()
            self.take_writer = start_take_writer(self.camera_id, spec, self.status.writer_progress_at,
                                                 self.status.alive_count, timing=timing)
            if on:
                self.loop_steps.add("take_start", timing.clock() - t0)
            self.timing_sets["writer"] = self.take_writer.timing_set
            self.status.alive_count.value += 1
        except Exception as error:  # the camera runs on; the record start fails with this text (ADR-P5VE)
            text = f"camera {self.camera_id}: the take writer did not start: {error}"
            logger.error(text)
            self.status.update_info(writer_failure=text)
            return
        self.take_failed = False
        self._arm_hashes("recording")  # D-11: the recorded frames of each record start
        self.status.recording_in_progress.value = True  # the main process unpauses when each camera has it

    def _give(self, frame: RecorderFrame | None) -> None:
        """Give a frame, or a `missing` row for None. After a stall or a write error, nothing (4.3)."""
        if self.take_writer is None or self.take_failed:
            return
        try:
            if frame is None:
                self.take_writer.give_missing()
            else:
                self.take_writer.give(frame)
        except (RecorderStalled, RecorderWriteError) as error:
            self.take_failed = True
            text = f"disk stall on camera {self.camera_id}" if isinstance(error, RecorderStalled) else str(error)
            logger.error(f"Camera {self.camera_id}: the take ends: {text}")
            # The main process ends the take for every camera (recorder.md 5.3, 5.4) [C5].
            self.ipc.pubsub.topics[TopicTypes.RECORDING_FINISHED].publish(
                RecordingFinishedMessage(camera_id=self.camera_id, error=text))
        finally:
            self.last_wait_end = perf_counter_ns()

    def _close_take(self) -> None:
        """`_end_take` at the frame that finishes the take."""
        self._end_take()

    def _end_take(self) -> None:
        """End the camera writer with the frame count of the take (7.6) and send its result at once.

        With no last frame, the take did not end, and the frame count of the take is not known. When the take
        goes on (this camera ends alone), `abandon` writes the queued frames and the take level completes the
        pair after the join (7.4). When no take level follows (the group stops, the main process is gone),
        the first camera that ends sets the last frame of the take after the latest group frame, so that each
        camera finishes its pair with the same rows (placeholders to that frame, 7.3) and its `# end` line."""
        writer, self.take_writer = self.take_writer, None
        timing = self.timing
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
                        self.loop_steps.add("take_end", timing.clock() - t0)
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
                        latest = max(self.orchestrator.largest_gate_count(), self.gate_count)
                        self.orchestrator.last_frame = max(latest + 2, self.orchestrator.first_recording_frame_number.value)
                finally:
                    lock.release()
            frame_count = self.orchestrator.take_frame_count()
            if on:
                t0 = timing.clock()
            result = writer.end(frame_count)
            if on:
                self.loop_steps.add("take_end", timing.clock() - t0)
            self.ipc.pubsub.topics[TopicTypes.RECORDING_FINISHED].publish(
                RecordingFinishedMessage(camera_id=self.camera_id, result=result))
        finally:
            self._retire("writer")
            self.status.recording_in_progress.value = False

    def _missing_until_end(self) -> None:
        """A camera that died during a take: one placeholder row for each new group frame, up to the last
        frame of the take (recorder.md 7.3, section 10 item 7) [M1]. Blocking sleeps of 1 ms (4.3)."""
        number = self.gate_count
        orchestrator = self.orchestrator
        while self.ipc.should_continue and not self.status.should_close.value:
            last = orchestrator.last_frame
            # With no camera left in the gate, the last group frame of the stop is the one to reach.
            group = max(orchestrator.largest_gate_count(), last - 1 if last != -1 else -1)
            while number < group:
                number += 1
                self.status.frame_count.value = number
                if orchestrator.should_record_frame_number(frame_number=number)[0]:
                    self._give(None)
            if orchestrator.should_record_frame_number(frame_number=number + 1)[1]:
                return
            time.sleep(0.001)

    def _publish_layout(self) -> None:
        layout = None
        if self.last_good_payload is not None:
            try:
                sof = parse_sof(self.last_good_payload)
                layout = dict(width=sof.width, height=sof.height, factors=sof.factors)
            except ValueError:
                pass
        self.status.update_info(layout=layout)

    # ----- failures and the end -----

    def _fail(self, failure: CaptureFailure, at_end: bool = False) -> None:
        """Report the first failure (section 12): the failure object, then the state (8.2).

        A started camera is `dead` at once, so that it leaves the gate before its files and its close (6.7).
        A camera that fails at start is `failed` after its close (8.2), when `at_end`."""
        with self._failure_lock:
            if self.failed:
                if failure.code in WEDGE_CODES:  # windows-capture.md 11.3 [ADR-GN2W]: the memory blocks on it
                    self.status.update_info(later_failure=dict(camera_id=self.camera_id, stage=failure.stage,
                                                               reason=failure.reason[:2048], code=failure.code))
                return
            self.failed = True
        stage = failure.stage
        if self.started:  # ADR-HP7D item 7: after the start-up, a failure is a `streaming` failure
            stage = "close" if stage == "close" else "streaming"
        report = CameraSetupFailure(camera_id=self.camera_id, stage=stage, reason=failure.reason)
        # 4.10 [4PPS item 11]: `info` first, because the watch stops there and the put can wait
        # the fixed keys win over a fact of the same name, so the report never fails here
        self.status.update_info(failure={**failure.facts, "camera_id": report.camera_id, "stage": report.stage,
                                         "reason": report.reason[:2048], "code": failure.code})
        self.ipc.report_setup_failure(report)
        self.failure_code, self.failure_stage = failure.code, report.stage
        if at_end and not self.started:
            self.end_state = "failed"
        else:
            self.status.set_state("dead" if self.started else "failed")
        logger.warning(str(report))
        self._publish_diagnostics()

    def _finish_take(self) -> None:
        if self.take_writer is None:
            return
        if self.failed and self.started:  # dead while its process runs: placeholders to the end (M1)
            self._missing_until_end()
        if self.take_writer is not None:
            self._close_take()

    def hard_end(self) -> None:
        """6.6: after a hang, end the camera process at once with no clean-up. The main process completes the
        files of a take after the process ended (recorder.md 7.4) [R4]. THREAD workers only end the thread."""
        if parent_process() is None:
            return
        self.status.update_info(hung=True)  # the take level gives the reason "hang" (recorder.md 7.4)
        os._exit(1)

    def _end(self, hung: bool) -> None:
        self.status.closing.value = True  # the stall watch is off in each close, also from the group flags (F9)
        if self.search is not None:  # camera-requests.md 1.3 item 6: the search sets nothing; the close restores
            self.search.cancel((self.failure_code or "camera-closed") if self.failed else "camera-closed")
            self.status.update_info(exposure_search=self.search.result)
            self.search = None
        if hung:
            self.hard_end()
        try:
            self._finish_take()  # before the close: a slow close does not delay the end of the take (D38)
        finally:
            if not hung:
                self._stop_control()
                self._add_replaced()
                self._close_encoder()
                if self.source is not None:
                    try:
                        # 4.7 [Z7F3]: a wedged camera is closed with no restore; each other failure (and a lost heartbeat) restores
                        self.source.close(restore=self.failure_code not in WEDGE_CODES and not self.control_stuck)
                    except CaptureFailure as failure:
                        self._fail(failure)
                        hung = failure.hung
                    self._retire("source")
                    if not hung:
                        self._stop_decode()  # Q1176 [0TSX]: the close dict holds the last decode
                        self._publish_diagnostics()  # at the close
                        self._flush_diagnostics()
            if self.end_state:
                self.status.set_state(self.end_state)
            self._close_rings()
            self._add_replaced()
            self.status.replaced_count.value = self.replaced_total
            logger.info(f"Camera {self.camera_id} stop: replaced {self.replaced_total} frames since its first "
                        f"frame in the gate")
            if hung:
                self.hard_end()
            self.status.connected.value = False
            self.status.closed.value = True
            logger.debug(f"Camera {self.camera_id} loop ended")

    def _stop_decode(self) -> None:
        if self.decode_stage is not None:
            self.decode_stage.stop()
            self.decoded_closed += self.decode_stage.decoded
            self.decode_stage = None  # a second call does not stop or count the stage again
            self._retire("decode")

    def _close_rings(self) -> None:
        self._stop_decode()  # the decode thread is the only writer of the BGR ring: it ends first
        if self.bgr_ring_writer is not None:
            self.bgr_ring_writer.close()
            self.bgr_ring_writer = None
        if self.ring_writer is not None:
            self.old_ring_name = self.ring_writer.name
            self.ring_writer.close()
            self.ring_writer = None

    def _add_replaced(self) -> None:
        if self.replaced_base is not None:
            self.replaced_total += self.source.replaced_count - self.replaced_base
            self.replaced_base = None

    def _stop_control(self) -> None:
        """Stop the control thread. The thread makes no control call after the stop, so the wait covers the one bounded
        call (6.6) in flight. When the thread is still in a call after the wait, `control_stuck` is set: each later
        close of this loop runs with no restore, so no restore set can meet a late write of that call, and the record
        stays (11.5.3 item 5)."""
        control, self.control = self.control, None
        if control is None or threading.current_thread() is control.thread:
            return
        control.stop.set()
        control.requests.put(None)
        control.thread.join(BOUNDED_CALL_LIMIT_S + 1.0)
        if control.thread.is_alive():
            self.control_stuck = True
            logger.warning(f"Camera {self.camera_id}: a control call still runs after {BOUNDED_CALL_LIMIT_S + 1.0:g} s; "
                           f"no close of this camera restores the controls")

    # ----- diagnostics (unix-capture.md 4.2 items 2 and 3) -----

    def _arm_hashes(self, trigger: str | None) -> None:
        """D-11: a new set of 30 hashes replaces the old set."""
        self.hashes, self.dqt_hashes, self.dht_present, self.hash_trigger = [], [], None, trigger

    def _hash(self, payload: bytes, source_frame_number: int, flags: int) -> None:
        self.hashes.append((source_frame_number, hashlib.sha256(payload).hexdigest()))
        self.dqt_hashes.append(hashlib.sha256(dqt_segments(payload)).hexdigest())
        if not flags & ERROR_FLAGS:
            self.dht_present = bool(self.dht_present) or not flags & FrameFlag.DHT_INSERTED

    def _loop_diagnostics(self) -> dict:
        stage, hashes, dqt = self.decode_stage, list(self.hashes), list(self.dqt_hashes)
        data = dict(decoded_by_skellycam=self.decoded_closed + (stage.decoded if stage is not None else 0),
                    encoded_by_skellycam=self.encoded, dht_inserted=self.dht_inserted,
                    sha256_trigger=self.hash_trigger, dqt_sha256=dqt[0] if dqt else None,
                    dqt_distinct=len(set(dqt)) if dqt else None, dht_present=self.dht_present)
        for i in range(HASH_COUNT):
            data[f"sha256_frame_{i:02d}"], data[f"sha256_{i:02d}"] = hashes[i] if i < len(hashes) else (None, None)
        return data

    def _flush_diagnostics(self) -> None:
        """A camera process waits at most 1 s until its close dict is in the pipe; then it exits anyway, so a full
        pipe never blocks the exit (the main process reads during the group close). THREAD workers share the
        queue object with the main process: nothing to flush."""
        if parent_process() is None:
            return
        deadline = time.monotonic() + DIAGNOSTICS_FLUSH_S
        for subscription in getattr(self.ipc.pubsub.topics.get(TopicTypes.DIAGNOSTICS), "subscriptions", ()):
            subscription.close()  # the feeder thread writes what waits, then ends
            feeder = getattr(subscription, "_thread", None)  # shortcut: a private name of multiprocessing.Queue
            if feeder is not None:
                feeder.join(max(0.0, deadline - time.monotonic()))

    def _publish_diagnostics(self) -> None:
        """The full dict to the main process. A dict over 32 KiB (pickled) is not sent, and is logged one time.
        It carries the capture timings of the window that ends (capture-timings.md 6.2)."""
        timing = self.timing
        on_loop = threading.current_thread() is self.loop_thread
        measured = on_loop and timing.on
        if measured:
            t0 = timing.clock()
        try:
            data = self.source.diagnostics() if self.source is not None else empty_diagnostics()
            data.update(self._loop_diagnostics())
            self._fill_controls(data)
            if data.get("fail_code") is None and self.failure_code is not None:
                data.update(fail_code=self.failure_code, fail_stage=self.failure_stage)
            message = DiagnosticsMessage(camera_id=self.camera_id, diagnostics=data, timings=self._timings(on_loop))
            size = len(pickle.dumps(message))
            if size > DIAGNOSTICS_LIMIT_BYTES:
                raise ValueError(f"the diagnostics have {size} bytes, over the limit of {DIAGNOSTICS_LIMIT_BYTES}")
            self.ipc.pubsub.topics[TopicTypes.DIAGNOSTICS].publish(message, print_log=False)
        except Exception as error:  # the diagnostics never stop a camera
            if not self.diagnostics_logged:
                self.diagnostics_logged = True
                logger.warning(f"Camera {self.camera_id}: diagnostics not sent: {type(error).__name__}: {error}")
        if measured:  # 3.1: its sample goes into the next window
            self.loop_steps.add("diagnostics_publish", timing.clock() - t0)

    def _fill_controls(self, data: dict) -> None:
        """D-4 (unix-capture.md 4.6.2): `af_off_ok` and the range keys of `control_ranges()`, where the source left
        them null (windows-capture.md 11.5.2 item 5, T-CAP-284)."""
        if data.get("af_off_ok") is None:
            data["af_off_ok"] = self.af_off_ok
        if self.source is None:
            return
        for name, control_range in self._ranges().items():
            if name in CONTROL_NAMES:
                for field, value in zip(RANGE_FIELDS, control_range):
                    if data.get(f"{name}_{field}") is None:
                        data[f"{name}_{field}"] = value

    def _timings(self, on_loop: bool) -> dict | None:
        """5.1: only the loop thread reads the buffers; another thread sends the last summary again. A fault of the
        timings sends None and is logged one time: the diagnostics dict still goes."""
        if not on_loop:
            return self.timing_last
        try:
            return self._take_timings()
        except Exception as error:
            self.timing_last = None
            if not self.timings_logged:
                self.timings_logged = True
                logger.warning(f"Camera {self.camera_id}: capture timings not sent: {type(error).__name__}: {error}")
            return None

    def _take_timings(self) -> dict | None:
        """Close the window on the loop thread (5.1, 5.2). The switch applies here (2 item 4): the window that ends
        gives a summary only when the switch was on for it and still is, else None. The next window starts here."""
        timing = self.timing
        was_on = timing.on
        timing.on = on = bool(self.status.log_capture_times.value)
        if on != was_on:
            self.wait_ns = self.gate_ns = 0  # no wait of a pass that was not measured goes into a sample
        windows = self.timing_reader.read([self.loop_steps, *self.timing_sets.values()])
        summary = None
        if on:
            now = timing.clock()
            if was_on:
                summary = capture_timings.build_summary(
                    source="camera", camera_group_id=getattr(self.ipc, "group_id", None), camera_id=self.camera_id,
                    clock="perf_counter_ns", seq=self.timing_seq, window_end_ns=now,
                    window_ns=now - self.timing_start_ns, step_ids=self._timing_steps(), windows=windows)
                self.timing_seq += 1
            self.timing_start_ns = now
        self.timing_last = summary
        return summary

    def _timing_steps(self) -> tuple:
        """5.4: the steps that apply to this camera."""
        steps = capture_timings.CAMERA_STEPS + tuple(self.source.timing_steps)
        if self.raw_format and "jpeg_encode" not in steps:  # 13.2: the encode of a YUY2 or NV12 frame
            steps += ("jpeg_encode",)
        return steps + capture_timings.BGR_STEPS if self.config.bgr_ring else steps

    # ----- publishing -----

    def _publish_config(self, warnings: list | None = None) -> None:
        self.ipc.pubsub.topics[TopicTypes.EXTRACTED_CONFIG].publish(
            DeviceExtractedConfigMessage(extracted_config=self.config, warnings=warnings or None))

    def _publish_controls(self, readback: ControlState) -> None:
        """8.4: each control with its range fields (null when not known); focus and gain also give `settable`
        (windows-capture.md 11.5.4)."""
        self.controls_state = readback
        ranges, takes = self._ranges(), self.source.takes_focus_gain
        controls = {}
        for name, value in readback.items():
            control_range = ranges.get(name)
            controls[name] = dict(present=value.present, auto=value.auto, value=value.value,
                                  **dict(zip(RANGE_FIELDS[:4], control_range[:4] if control_range else (None,) * 4)))
            if name in FOCUS_GAIN:
                controls[name]["settable"] = takes
            if name == "focus":  # 8.4 [T34V 12]: the UI shows its button "Auto" only when it is true
                controls[name]["auto_supported"] = control_range[4] if control_range else None
        self.status.update_info(controls=controls)


def dqt_segments(payload: bytes) -> bytes:
    """The DQT segments of a JPEG before its first SOS (D-11 `dqt_sha256`)."""
    found, i, n = [], 2, len(payload)
    while i + 4 <= n and payload[i] == 0xFF and payload[i + 1] != 0xDA:
        if payload[i + 1] == 0xFF:  # a fill byte before a marker
            i += 1
            continue
        end = i + 2 + int.from_bytes(payload[i + 2:i + 4], "big")
        if payload[i + 1] == 0xDB:
            found.append(payload[i:end])
        i = end
    return b"".join(found)


class _ControlThread:
    """One thread for each camera process (4.3, U16): it reads the controls one time per second and
    applies each live control change. A hung call blocks only this thread."""

    def __init__(self, loop: CameraLoop):
        self.loop = loop
        self.requests = queue.Queue()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name=f"controls {loop.camera_id}", daemon=True)
        self.thread.start()

    def _run(self) -> None:
        loop = self.loop
        failing = False
        while not self.stop.is_set():
            try:
                request = self.requests.get(timeout=CONTROL_READ_INTERVAL_S)
            except queue.Empty:
                request = ()
            if self.stop.is_set() or request is None:
                return
            try:
                if request and isinstance(request[0], str):
                    self._search_set(request[1])
                elif request:
                    self._live_change(*request)
                elif loop.search is None:  # camera-requests.md 1.3 [A4]: no read while the search runs
                    loop._publish_controls(loop.source.set_controls({}))
            except CaptureFailure as failure:
                if failure.hung:
                    loop._fail(failure)
                    loop.hung.set()
                    loop.hard_end()
                    return
                # one warning for each run of failed reads, not one each second
                (logger.debug if failing else logger.warning)(
                    f"Camera {loop.camera_id}: control read failed: {failure.reason}")
                failing = True
                continue
            except Exception as error:
                logger.exception(f"Camera {loop.camera_id} control thread error: {error}")
            failing = False

    def _search_set(self, value: int | dict) -> None:
        """One set of the exposure search (camera-requests.md 1.3): an exposure value, or a dict that holds the gain,
        set in one call with the exposure first (1.3d item 14). The loop gets (value, return time, error text,
        read-back): the exposure value, or a dict of only the sent controls. No call after the stop; a hang raises, as
        each control call (6.6)."""
        loop = self.loop
        if self.stop.is_set():  # the close or a reopen: no call after the stop (see `_stop_control`)
            return
        values = value if isinstance(value, dict) else {"exposure": value}
        names = [name for name in ("exposure", "gain") if name in values]
        try:
            readback = loop.source.set_controls({name: ControlSetting(auto=False, value=values[name]) for name in names})
        except CaptureFailure as failure:
            if failure.hung:
                raise
            loop.search_replies.put((value, perf_counter_ns(), failure.reason, None))
            return
        except Exception as error:  # [GEH0]: each failed set gives a reply, so the search never waits for ever
            logger.exception(f"Camera {loop.camera_id}: the exposure set of {value} raised: {error}")
            loop.search_replies.put((value, perf_counter_ns(), f"{type(error).__name__}: {error}", None))
            return
        returned = perf_counter_ns()
        loop._publish_controls(readback)
        got = {name: state.value if (state := readback.get(name)) is not None and state.present else None
               for name in names}
        loop.search_replies.put((value, returned, None, got if isinstance(value, dict) else got["exposure"]))

    def _live_change(self, config: CameraConfig, changes: dict[str, ControlSetting], items: list = ()) -> None:
        """11.2, U14: a change that fails without a hang leaves the camera in its earlier state. Each control is one
        bounded call. A focus or gain change needs the equal read-back (windows-capture.md 11.5.4 [AP5N 16]); a live
        focus change starts no rate check, a gain change does (11.5.4 [AP5N 3], Q1246). `items`: the clamp items."""
        loop = self.loop
        after_ns = perf_counter_ns()
        failed, done = {}, {}
        for name, wanted in changes.items():
            if self.stop.is_set():  # the close or a reopen: no call after the stop (see `_stop_control`)
                failed[name] = f"Camera {loop.camera_id}: the {name} change was not applied: the camera closes"
                continue
            back_to_auto = name == "focus" and wanted.auto  # the request `focus: "auto"` (11.5.4 [T34V 4])
            try:
                readback = loop.source.set_controls({name: wanted})
            except CaptureFailure as failure:
                if failure.hung:
                    raise
                failed[name] = (f"Camera {loop.camera_id}: auto focus could not be turned on: {failure.reason}."
                                if back_to_auto else f"Camera {loop.camera_id}: the {name} change failed: {failure.reason}")
                continue
            loop._publish_controls(readback)
            got = readback.get(name)
            if back_to_auto:
                if got is None or not got.auto:
                    failed[name] = f"Camera {loop.camera_id}: auto focus could not be turned on: it still reads auto off."
                    continue
                done[name] = None  # the config holds `focus: None`, not the value read (11.5.4)
                continue
            if name == "exposure":
                bad = not wanted.auto and got is not None and not got.auto and got.value != wanted.value
            else:
                bad = got is None or got.auto or got.value != wanted.value
            if bad:
                failed[name] = (f"Camera {loop.camera_id}: the {name} change to {wanted.value} failed; the camera "
                                f"read back {got.value if got is not None else None}"
                                f"{' with auto on' if got is not None and got.auto and name != 'exposure' else ''}")
                continue
            done[name] = got.value if got is not None else None
        for text in failed.values():
            logger.warning(text)
        if "exposure" in failed:  # the camera keeps its earlier state, with the request's number and name
            config = loop.config
        else:
            config = config.model_copy(update={name: getattr(loop.config, name) for name in failed})
        # a focus or gain that is done with None is a focus "auto" that worked: the config holds None also when the
        # exposure of the same request failed and `config` is the earlier one (11.5.4 [T34V 4])
        config = config.model_copy(update={name: value for name, value in done.items()
                                           if value is not None or name in FOCUS_GAIN})
        warnings = list(items) + [dict(kind="control_change_failed", camera_ids=[loop.camera_id], control=name, text=text)
                                  for name, text in failed.items() if name in FOCUS_GAIN]
        touched = list(dict.fromkeys([name for name in changes if name in FOCUS_GAIN] + [item["control"] for item in items]))
        if touched:  # the items of a control clear at its next change that succeeds (11.5.2 item 6)
            loop._replace_warnings(CONTROL_ITEMS, [item for item in warnings if item["control"] in touched], touched)
        check = "exposure" in done or "gain" in done
        if check and loop.search is None:  # a search that runs keeps `adjusting` (1.4)
            loop.status.set_state("checking")  # before the response, so that a record start sees it (D33)
        if done or "exposure" not in failed:
            loop.signals.put(("check" if check else "config", after_ns, config))
        loop.ipc.pubsub.topics[TopicTypes.EXTRACTED_CONFIG].publish(DeviceExtractedConfigMessage(
            extracted_config=config, control_change_failed=failed.get("exposure"), warnings=warnings or None))
