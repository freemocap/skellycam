"""The take of a camera group (specs/recorder.md 8 to 10): the start, the stop and the error end of a take, one at a
time under `_end_lock`, and the state of the take. Its own module because the take has its own lock, state and spec;
it drives the cameras of its group through `group` (`cameras`, `ipc`, `configs`, `_loop`) and reads the flags of the
group (`request_runs`, `fall_back_armed`) at a record start."""
import asyncio
import logging
import queue
import time
from fractions import Fraction
from pathlib import Path

from pydantic import TypeAdapter

from skellycam import __version__
from skellycam.core.camera_group.camera_orchestrator import FRAME_LOCK_WAIT_S
from skellycam.core.camera_group.camera_status import FAILED_STATES
from skellycam.core.camera_group.refusals import REQUEST_RUNS, RequestRefused
from skellycam.core.ipc.frame_ring import rotation_to_cw_deg
from skellycam.core.ipc.pubsub.pubsub_manager import TopicTypes
from skellycam.core.ipc.pubsub.pubsub_topics import RecordingInfoMessage
from skellycam.core.recorders.videos.recording_info import RecordingInfo
from skellycam.core.take_recorder import JpegLayout, Take, TakeCamera, TakeSummary, start_take
from skellycam.core.types.type_overloads import CameraIdString
from skellycam.utilities.wait_functions import await_10ms

logger = logging.getLogger(__name__)

BOUNDED_JOIN_S = 10.0  # the join of an ended or terminated camera process
GIVE_UP_AFTER_EXIT_S = 1.0  # the result message of an ended camera process can still be in the queue
TAKE_QUEUE_SECONDS = 3.0  # recorder.md 5.1; starting value [C6DE D2]
TAKE_STALL_LIMIT_S = 10.0  # recorder.md 5.3; starting value [C6DE D2]
STALL_MARGIN_S = 5.0  # recorder.md 5.3 item 4 [agent 25]
# recorder.md 6.7, SFF-800: the capture format of a take for each opened format (22.2 [Q808])
TAKE_FORMATS = {"MJPG": "MJPG", "YUY2": "YUYV", "NV12": "NV12", "H264": "H264"}
TAKE_START_LIMIT_S = 10.0  # each camera starts its writer within this time of the take spec
MICROPHONE_REFUSED = "audio recording returns in step 5b; start again with no microphone"  # recorder.md 10 item 13
WRITER = f"skellycam {__version__.lstrip('v')}"  # SFF-712
RESULT_POLL_S = 0.1  # the step of the wait for the results of the cameras (8.1 step 4), as the watch of the group


class GroupTake:
    """The take of one camera group. One record start, stop or error end runs at a time (`_end_lock`)."""

    def __init__(self, group):  # no annotation: `camera_group.py` imports this module
        self.group = group
        self.recording_ids = []
        self.finished = []  # the result messages that the watch took from their queue
        self.take = None  # the `Take` that runs
        self.ended_take = None  # the `TakeSummary` of a take that an error ended; the next stop request returns it
        self.ended_take_summary = None  # the live state of that take (recorder.md 8.4)
        self.take_error = None  # (text, camera_id) of the first stall or write error of the take (5.3, 5.4)
        self._end_lock = asyncio.Lock()
        self._end_tasks = set()  # the shielded take starts and stops that run (recorder.md 9.1)

    @property
    def busy(self) -> bool:
        """A take runs, or a record start, a stop or an error end runs (it holds the lock of the take) (D36)."""
        return self.take is not None or self._end_lock.locked()

    def take_finished(self) -> None:
        """Move each message of the camera writers from its queue to `finished`. A stall or a write error of one
        camera ends the take for every camera (recorder.md 5.3, 5.4) [C5]."""
        while True:
            try:
                message = self.group.ipc.recording_finished_subscription.get_nowait()
            except queue.Empty:
                return
            if message.result is None and message.error is not None:
                if self.take is not None and self.take_error is None:
                    self.take_error = (message.error, message.camera_id)
                    logger.error(f"The take ends: {message.error}")
                    future = asyncio.run_coroutine_threadsafe(self._end_after_error(), self.group._loop)
                    future.add_done_callback(self._log_failed_end)
            else:
                self.finished.append(message)

    @staticmethod
    def _log_failed_end(future) -> None:
        """`run_coroutine_threadsafe` keeps an exception in its future; nothing else would see it."""
        error = None if future.cancelled() else future.exception()
        if error is not None:
            logger.error(f"The end of the take after an error failed: {error!r}", exc_info=error)

    async def start_recording(self, recording_info: RecordingInfo, devices: dict | None = None) -> list:
        """Start a take (recorder.md section 10 items 3 to 5, 13). Return the warnings of 11.3. One start, stop or
        error end at a time: a second start waits for the finish of a failed start (ADR-P5VE)."""
        async def locked() -> list:
            async with self._end_lock:
                return await self._start_recording(recording_info, devices)

        return await self._shielded(locked())

    async def _shielded(self, body):
        """recorder.md 9.1 item 3 [ADR-9V4Y]: a cancel of the caller (a request that uvicorn cancels at its limit) does
        not cancel a take start or stop. The task holds `_end_lock` to its end; a later stop or close waits for it."""
        task = asyncio.ensure_future(body)
        self._end_tasks.add(task)

        def ended(done) -> None:
            self._end_tasks.discard(done)
            if not done.cancelled():
                done.exception()  # read: asyncio does not log it as lost; `lost` below logs it when no caller waits

        def lost(done) -> None:
            error = None if done.cancelled() else done.exception()
            if error is not None and not isinstance(error, RequestRefused):
                logger.error(f"The take start or stop of group {self.group.id} failed after its caller was cancelled: "
                             f"{error!r}", exc_info=error)

        task.add_done_callback(ended)
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            task.add_done_callback(lost)  # the caller is gone: nobody else gets the outcome
            raise

    async def await_take_end(self) -> None:
        """Wait until no take start, stop or error end runs (recorder.md 9.1 item 3): the close of all groups calls it
        before `close`, so a start that has not set `self.take` yet ends first."""
        async with self._end_lock:
            pass

    async def _start_recording(self, recording_info: RecordingInfo, devices: dict | None) -> list:
        statuses = self.group.cameras.orchestrator.camera_statuses
        if recording_info.mic_device_index >= 0:
            raise RequestRefused(422, MICROPHONE_REFUSED)  # [C1]
        blocking = [f"camera {camera_id} is {'adjusting' if status.search_requested.value else status.serialize()['state']}"
                    for camera_id, status in list(statuses.items())
                    if not status.ready or status.search_requested.value]  # a search that is asked for (1.5)
        if blocking or self.take is not None:  # a recording starts only when each selected camera is `ready` (8.3)
            raise RequestRefused(409, "A recording needs each selected camera ready: " + "; ".join(blocking or ["a recording runs"]))
        if self.group.request_runs:
            raise RequestRefused(409, REQUEST_RUNS)
        self.group.fall_back_armed = None  # camera-requests.md 2.4a item 9: a rate change never disturbs a recording
        folder = Path(recording_info.recording_directory) / recording_info.recording_name
        if folder.is_dir() and any(folder.iterdir()):
            raise RequestRefused(409, f"The take folder holds files: {folder}")  # [agent 16]
        warnings = []
        for camera_id, status in list(statuses.items()):
            controls = status.info_dict().get("controls") or {}
            # 11.3 (step 3c): exposure, gain and focus; not focus and gain of a source that does not set them; not focus
            # of a camera whose config holds no focus value: its own auto focus is the chosen state (ADR-GXE9 rule 8)
            no_focus = getattr(self.group.configs.get(camera_id), "focus", None) is None
            auto = [name for name in ("exposure", "focus", "gain") if (controls.get(name) or {}).get("auto")
                    and (controls.get(name) or {}).get("settable", True) and not (name == "focus" and no_focus)]
            items = [dict(kind="auto_control", camera_ids=[camera_id], control=name,
                          text=f"Camera {camera_id}: {name} is in auto mode at the start of the recording")
                     for name in auto]
            status.set_warning_items(items)
            warnings += items
        # The take order (group_position) is the order of the request's camera_index (camera-requests.md 8.1)
        self.recording_ids = sorted(statuses, key=lambda camera_id: self.group.configs[camera_id].camera_index)
        self.take_error = None
        self.finished.clear()  # a late message of an earlier take
        await self.group.cameras.pause(await_paused=True)  # each camera gives the layout of its last good frame
        orchestrator = self.group.cameras.orchestrator
        take, sent = None, False
        try:
            cameras = [self._take_camera(camera_id, (devices or {}).get(camera_id)) for camera_id in self.recording_ids]
            try:
                take = await asyncio.to_thread(start_take, folder, recording_info.recording_name, cameras, writer=WRITER,
                                               queue_seconds=TAKE_QUEUE_SECONDS, stall_limit_s=TAKE_STALL_LIMIT_S)
            except ValueError as error:  # a bad name, a FAT disk (D3), a camera that the format refuses
                raise RequestRefused(422, str(error))
            specs = {camera_id: take.camera_spec(camera_id) for camera_id in self.recording_ids}  # before any goes out
            orchestrator.last_frame = -1
            orchestrator.first_recording_frame_number.value = orchestrator.largest_gate_count() + 3  # [M7, review B4]
            self.take = take
            for camera_id in self.recording_ids:
                statuses[camera_id].update_info(writer_failure=None)
            sent = True  # from here, a camera can have a writer
            self.group.ipc.pubsub.topics[TopicTypes.RECORDING_INFO].publish(RecordingInfoMessage(take_specs=specs))
            await self._await_writers()
        except BaseException as error:
            for status in list(statuses.values()):
                status.set_warning_items([])
            self.take = None
            try:
                if sent:
                    # Each camera with a writer ends it at its next frame, with no row; a camera that gets its take
                    # spec from now on refuses it (`CameraLoop._start_take`).
                    orchestrator.last_frame = orchestrator.first_recording_frame_number.value
                # No wait: a camera that still opens its files cannot unpause in time, and the group runs on.
                await orchestrator.unpause(await_unpaused=False)
            finally:
                if take is not None:
                    await self._finish_failed_start(take, error, wait=sent)
            raise
        if self.ended_take is not None:  # its files and manifest are finished; only the stop response goes (8.4)
            logger.warning(f"A new take starts: the summary of the take "
                           f"{self.ended_take.stop_response.get('recording_name')} that an error ended was not "
                           f"fetched by a stop request")
            self.ended_take = self.ended_take_summary = None
        try:
            await orchestrator.unpause(await_unpaused=True)
        except (RuntimeError, TimeoutError) as error:  # each writer started: the take runs on
            logger.warning(f"The record start could not unpause each camera in time ({error}); the take runs on")
        for item in warnings:
            logger.warning(item["text"])
        logger.info(f"Started recording for camera group ID: {self.group.id} with recording name: "
                    f"{recording_info.recording_name}")
        return warnings

    async def _finish_failed_start(self, take: Take, error: BaseException, wait: bool) -> None:
        """Decision D of the user (2026-11-20): a record start that fails finishes the take folder at once, with
        zero rows and a `take_error`. It waits first for each camera that has a writer or can still start one
        (in the gate): its result, or its refusal (`writer_failure`). Thus no live writer has its files
        completed (8.1 step 4). With `wait` false, no take spec went out, so no camera is waited for."""
        orchestrator, ids = self.group.cameras.orchestrator, self.recording_ids
        statuses = orchestrator.camera_statuses
        try:
            self.recording_ids = [camera_id for camera_id in ids if wait and (
                statuses[camera_id].recording_in_progress.value or statuses[camera_id].in_gate)]
            results, dead, running = await asyncio.to_thread(self._collect_results)
            await asyncio.to_thread(take.finish, [results.get(camera_id) for camera_id in ids], frame_count=0,
                                    ended_by_error=f"the record start failed: {error}", dead_cameras=dead,
                                    running_cameras=running)
        except Exception as finish_error:
            logger.exception(f"The take folder of the failed record start could not be finished: {finish_error!r}")
        finally:
            self.recording_ids = ids
            orchestrator.first_recording_frame_number.value = -1
            orchestrator.last_frame = -1

    def _take_camera(self, camera_id: CameraIdString, device) -> TakeCamera:
        """The take facts of one camera (recorder.md 4.2, 6.7) from its config, status and detection."""
        config, info = self.group.configs[camera_id], self.group.cameras.orchestrator.camera_statuses[camera_id].info_dict()
        mode, layout, controls = info.get("mode") or {}, info.get("layout"), info.get("controls") or {}
        if mode.get("fps_num"):
            rate = (mode["fps_num"], mode["fps_den"])
        else:  # OpenCV reports no rate: the requested rate, or 30 for "auto" (ADR-PDD3 W2)
            fraction = Fraction(config.framerate if config.framerate > 0 else 30).limit_denominator(1001)
            rate = (fraction.numerator, fraction.denominator)
        # recorder.md 6.7, windows-capture.md 22.2 [Q808, N72V 4]: the opened format, in the names of SFF-800
        opened = mode.get("format") if mode.get("format") in TAKE_FORMATS else config.capture_fourcc
        capture_format = TAKE_FORMATS.get(opened, opened)
        source = info.get("source")
        backend = ((device.backend_name if device is not None and device.backend_name else "opencv").lower()
                   if source == "opencv" else "media_foundation" if source is None else source)
        return TakeCamera(
            camera_id=camera_id, nominal_rate=rate, width=mode.get("width", config.resolution.width),
            height=mode.get("height", config.resolution.height), rotation_cw_deg=rotation_to_cw_deg(config.rotation),
            capture_format=capture_format,
            layout=JpegLayout(layout["width"], layout["height"], tuple(map(tuple, layout["factors"]))) if layout else None,
            os_name=device.name if device is not None else None,
            vendor_id=f"{device.vendor_id:04x}" if device is not None and device.vendor_id is not None else None,
            product_id=f"{device.product_id:04x}" if device is not None and device.product_id is not None else None,
            backend=backend, os_index=device.index if device is not None else config.camera_index,
            requested=dict(width=config.resolution.width, height=config.resolution.height,
                           framerate=config.framerate, capture_format=capture_format,
                           exposure_mode=config.exposure_mode.lower()),
            controls={name: (value["value"], value["auto"]) for name, value in controls.items() if value.get("present")})

    async def _await_writers(self) -> None:
        """Wait, paused, until each live camera of the take started its writer: row 0 is then one agreed group
        frame for every camera (recorder.md 10 item 4)."""
        statuses = self.group.cameras.orchestrator.camera_statuses
        deadline = time.monotonic() + TAKE_START_LIMIT_S
        while True:
            failures = [statuses[camera_id].info_dict().get("writer_failure") for camera_id in self.recording_ids]
            pending = [camera_id for camera_id, failure in zip(self.recording_ids, failures)
                       if not failure and not statuses[camera_id].recording_in_progress.value
                       and statuses[camera_id].in_gate]
            if not pending:
                if any(failures):
                    raise RuntimeError("; ".join(failure for failure in failures if failure))
                return
            if time.monotonic() >= deadline or not self.group.ipc.running:
                raise RuntimeError(f"Cameras did not start their take writer: {pending}")
            await await_10ms()

    async def stop_recording(self) -> TakeSummary:
        """Stop the take (recorder.md 8.1). After a take that an error ended, return its summary once."""
        async def locked() -> TakeSummary:
            async with self._end_lock:  # one end at a time: a second stop waits, then gets the 409
                if self.take is None:
                    if self.ended_take is None:
                        raise RequestRefused(409, "No recording runs")
                    summary, self.ended_take, self.ended_take_summary = self.ended_take, None, None
                    return summary
                return await self._end_take()

        return await self._shielded(locked())

    async def _end_after_error(self) -> None:
        """A stall or a write error ends the take at once for every camera (5.3, 5.4) [C5]."""
        async with self._end_lock:
            if self.take is not None:
                error, camera_id = self.take_error or (None, None)  # `_end_take` clears it
                summary = await self._end_take()
                self.ended_take, self.ended_take_summary = summary, dict(  # JSON gives a NaN statistic as null
                    take_error=error, camera_id=camera_id,
                    summary=TypeAdapter(dict).dump_python(summary.stop_response, mode="json"))

    async def _end_take(self) -> TakeSummary:
        """8.1, under `_end_lock`: set the last frame, wait for each camera (D1), then `Take.finish`."""
        take = self.take
        orchestrator = self.group.cameras.orchestrator
        statuses = orchestrator.camera_statuses
        try:
            # No pause (S11, ADR-F8C0): a paused camera does not read, and the waiting place of a push source
            # replaces each frame that comes in the pause, so the first frame after it had `gap`. The gate lets a
            # camera hold one frame more than the largest count, so the take ends two group frames after it.
            # The read of the gate count and the write of the last frame are under the lock of the last frame: a
            # camera reads that value with its lock, so it decides no new frame between them. A last frame that a
            # camera set first (the end with no take level) stays.
            # The wait for that lock is bounded (unix-capture.md 4.10): a camera killed while it held the lock keeps it
            # for ever. With no lock in FRAME_LOCK_WAIT_S the take ends as an error; the values go with no lock.
            last, lock = orchestrator.last_recording_frame_number.get_obj(), orchestrator.last_recording_frame_number.get_lock()
            locked = lock.acquire(timeout=FRAME_LOCK_WAIT_S)
            try:
                if not locked and self.take_error is None:
                    self.take_error = (f"no lock of the last frame of the take in {FRAME_LOCK_WAIT_S:g} s", None)
                    logger.error(f"The take ends: {self.take_error[0]}")
                if last.value == -1:
                    count = orchestrator.largest_gate_count()
                    if count == -1:  # no camera left in the gate: the take ends after the latest group frame
                        count = max(statuses[camera_id].frame_count.value for camera_id in self.recording_ids
                                    if camera_id in statuses) - 1
                    # At least the first frame: when no camera reached it, the take has no row, not a negative count.
                    last.value = max(count + 2, orchestrator.first_recording_frame_number.value)
            finally:
                if locked:
                    lock.release()
            # A guard: a camera that is still paused records to the last frame. No wait.
            await orchestrator.unpause(await_unpaused=False)
            frame_count = last.value - orchestrator.first_recording_frame_number.value  # recorder.md 7.6
            results, dead, running = await asyncio.to_thread(self._collect_results)
            error, error_camera = self.take_error or (None, None)
            summary = await asyncio.to_thread(
                take.finish, [results.get(camera_id) for camera_id in self.recording_ids], frame_count=frame_count,
                ended_by_error=error, dead_cameras=dead, error_camera=error_camera, running_cameras=running)
        finally:
            self.take = self.take_error = None
            orchestrator.first_recording_frame_number.value = -1
            orchestrator.last_frame = -1  # the take ended: no camera decides on it
            for status in list(statuses.values()):
                status.set_warning_items([])
        logger.info(f"Stopped recording for camera group ID: {self.group.id} with recording name: {take.rec}")
        return summary

    def _collect_results(self) -> tuple[dict, dict, set]:
        """8.1 step 4: wait for the result of each camera while its writer makes progress [C6DE D1]. A camera
        whose writer stays stuck has its process ended and is `failed` (5.3 item 6). The files of a camera are
        touched only after its result came or its process was joined [review B2]: the third item holds each
        camera whose process still runs after a kill."""
        statuses, workers = self.group.cameras.orchestrator.camera_statuses, self.group.cameras.camera_workers
        pending, results, dead, ended_since = set(self.recording_ids), {}, {}, {}
        started = time.monotonic()
        stuck = []
        while pending:
            self.take_finished()
            for message in [m for m in self.finished if m.result is not None]:
                self.finished.remove(message)
                if message.camera_id in pending:
                    results[message.camera_id] = message.result
                    pending.discard(message.camera_id)
                    if message.result.error == "disk stall":
                        stuck.append(message.camera_id)
                    if message.result.error is not None and self.take_error is None:  # an error during the stop
                        self.take_error = (f"disk stall on camera {message.camera_id}" if message.result.error
                                           == "disk stall" else message.result.error, message.camera_id)
            now = time.monotonic()
            for camera_id in list(pending):
                worker, status = workers.get(camera_id), statuses.get(camera_id)
                if worker is None or worker.worker.exitcode is not None:
                    if now - ended_since.setdefault(camera_id, now) > GIVE_UP_AFTER_EXIT_S:
                        if worker is not None:
                            worker.join(timeout=BOUNDED_JOIN_S)
                        if status is not None:
                            status.recording_in_progress.value = False  # a process that ended hard left it set
                        info = status.info_dict() if status is not None else {}
                        exitcode = None if worker is None else worker.worker.exitcode
                        failure = info.get("failure") or {}
                        dead[camera_id] = ("hang" if info.get("hung") else failure.get("reason")
                                           if failure.get("code") == "stalled" else f"exit code {exitcode}")
                        pending.discard(camera_id)
                elif status is None or now - max(status.writer_progress_at.value, started) > TAKE_STALL_LIMIT_S + STALL_MARGIN_S:
                    stuck.append(camera_id)
                    pending.discard(camera_id)
                    if self.take_error is None:
                        self.take_error = (f"disk stall on camera {camera_id}", camera_id)
                elif not status.recording_in_progress.value and status.info_dict().get("writer_failure"):
                    pending.discard(camera_id)  # its writer did not start: no result, and no file of its own
            if pending:
                time.sleep(RESULT_POLL_S)
        running = set()
        for camera_id in stuck:
            if not self._end_stuck_camera(camera_id):
                running.add(camera_id)
            dead[camera_id] = "disk stall"
        for camera_id in results:
            status = statuses.get(camera_id)
            if camera_id not in dead and status is not None and status.state in FAILED_STATES:
                dead[camera_id] = ((status.info_dict().get("failure") or {}).get("reason")) or status.state
        return results, dead, running

    def _end_stuck_camera(self, camera_id: CameraIdString) -> bool:
        """5.3 item 6 [C6]: end the process (terminate, join, and kill when it still runs); the camera is `failed`,
        stage `recording`. Return False when the process still runs: the take level must not touch its files."""
        status, worker = self.group.cameras.orchestrator.camera_statuses[camera_id], self.group.cameras.camera_workers.get(camera_id)
        status.recording_in_progress.value = False  # the take level completes its files after the join (7.4)
        status.should_close.value = True
        ended = True
        if worker is not None:
            worker.worker.terminate()
            worker.join(timeout=BOUNDED_JOIN_S)
            if worker.is_alive():
                worker.worker.kill()
                worker.join(timeout=BOUNDED_JOIN_S)
                ended = not worker.is_alive()
            if not ended:
                logger.error(f"The process of camera {camera_id} still runs after a kill; its files stay as they are")
        status.update_info(failure=dict(camera_id=camera_id, stage="recording", reason="disk stall", code="disk-stall"))
        self.group._note_failure(camera_id, "disk-stall")
        status.set_state("failed")
        logger.error(f"Camera {camera_id} failed during recording: disk stall")
        return ended
