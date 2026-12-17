"""The take level in the main process: start_take, Take.finish (specs/recorder.md, 4.2, 6, 8.1)."""
import datetime
import hashlib
import logging
import math
import sys
import time
import unicodedata
import uuid
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from skellycam.core.take_recorder import folder_files, sidecar
from skellycam.core.take_recorder.camera_key import camera_key_and_label
from skellycam.core.take_recorder.completion import complete_pair
from skellycam.core.take_recorder.mkv import MkvFile
from skellycam.core.take_recorder.placeholder import JpegLayout, can_build, parse_sof
from skellycam.core.take_recorder.stop_stats import stop_response_fields

logger = logging.getLogger(__name__)

CLOCKS = {"win32": "windows_qpc", "linux": "linux_monotonic", "darwin": "macos_uptime_raw"}  # SFF-772
RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


@dataclass(frozen=True, kw_only=True)
class TakeCamera:
    camera_id: str
    nominal_rate: tuple  # (num, den)
    width: int
    height: int
    rotation_cw_deg: int
    capture_format: str  # "MJPG", "YUYV" or "H264"
    layout: JpegLayout | None  # from the SOF of the camera's last good frame before the take (6.4)
    os_name: str | None
    vendor_id: str | None
    product_id: str | None
    backend: str
    os_index: int | None
    requested: dict
    controls: dict  # {"exposure": (log2 seconds, auto), "gain": (value, auto), "focus": (value, auto)}


@dataclass(frozen=True)
class CameraTakeSpec:
    """What a camera process needs to write its pair. It pickles."""

    camera_id: str
    mkv_path: Path
    csv_path: Path
    header: tuple  # the (key, value) pairs of the header lines of 6.5
    take_start_host_ns: int
    num: int
    den: int
    width: int
    height: int
    layout: JpegLayout | None
    queue_size: int
    stall_limit_s: float


@dataclass(frozen=True)
class TakeCameraFiles:
    """One camera of the take: its place, its key and label (6.2), and its pair in the take folder (6.1)."""

    camera: object  # a TakeCamera: not annotated, beartype checks it and FreeMoCap passes objects with only `camera_id`
    position: int
    key: str
    label: str
    video: str
    timing: str


@dataclass(frozen=True)
class TakeSummary:
    stop_response: dict  # the fields of StopRecordingResponse (8.2)
    results: list  # the CameraTakeResult (or None) of each camera
    warnings: list  # the warnings that finish wrote


def _check_name(rec: str) -> None:
    """SFF-715."""
    if not 1 <= len(rec.encode("utf-8")) <= 128:
        raise ValueError(f"the recording name must be 1 to 128 bytes of UTF-8: {rec!r}")
    if any(unicodedata.category(c) == "Cc" or c in './\\:*?"<>|' for c in rec):
        raise ValueError(f"the recording name holds a control character, a '.' or one of / \\ : * ? \" < > |: {rec!r}")
    if rec != rec.strip(" ") or rec.upper() in RESERVED_NAMES:
        raise ValueError(f"the recording name starts or ends with a space, or is a Windows device name: {rec!r}")


def _check_camera(camera: TakeCamera) -> None:
    num, den = camera.nominal_rate
    if not (1 <= num <= 2**20 and 1 <= den <= 2**20):  # SFF-750
        raise ValueError(f"camera {camera.camera_id}: num and den of the nominal rate must be 1 to 2^20")
    if Fraction(num, den) > 1000:  # SFF-736
        raise ValueError(f"camera {camera.camera_id}: a nominal rate above 1000 frames per second")
    if camera.capture_format == "H264":  # SFF-734
        raise ValueError(f"camera {camera.camera_id}: H.264 capture is not recorded")
    if camera.layout is not None and not can_build(camera.layout):
        raise ValueError(f"camera {camera.camera_id}: no placeholder for the JPEG layout {camera.layout.factors}")


def start_take(folder, rec, cameras, *, writer, clock=None, lock_timeout_s=10.0, queue_seconds=3.0,
               stall_limit_s=10.0) -> "Take":
    """Create the take folder, write the capture info and the manifest (`recording`) under the lock.
    A refusal raises ValueError before the first write."""
    folder = Path(folder)
    _check_name(rec)
    for camera in cameras:
        _check_camera(camera)
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):  # SFF-719 [agent 16]
        raise ValueError(f"the take folder is not empty: {folder}")
    folder_files.check_file_system(folder)  # D3: no FAT disk
    (folder / folder_files.MEDIA).mkdir(parents=True, exist_ok=True)
    open(folder / folder_files.LOCK_NAME, "xb").close()
    host_clock, utc_clock = clock or (time.perf_counter_ns, time.time_ns)
    host_ns = host_clock()
    utc_ns = utc_clock()  # at once after the host clock (SFF-774)
    offset_min = int(datetime.datetime.now().astimezone().utcoffset().total_seconds() // 60)
    take = Take(folder, rec, list(cameras), writer=writer, host_ns=host_ns, utc_ns=utc_ns, offset_min=offset_min,
                lock_timeout_s=lock_timeout_s, queue_seconds=queue_seconds, stall_limit_s=stall_limit_s)
    with folder_files.take_lock(folder / folder_files.LOCK_NAME, lock_timeout_s):
        take.write_folder_files("recording", folder_files.summary(take), [])
    return take


class Take:
    def __init__(self, folder, rec, cameras, *, writer, host_ns, utc_ns, offset_min, lock_timeout_s, queue_seconds,
                 stall_limit_s):
        self.folder, self.rec, self.writer = folder, rec, writer
        self.take_uuid = uuid.uuid4().hex
        self.take_start_host_ns, self.take_start_utc_ns, self.utc_offset_min = host_ns, utc_ns, offset_min
        self.lock_timeout_s, self.queue_seconds, self.stall_limit_s = lock_timeout_s, queue_seconds, stall_limit_s
        self.camera_files = []
        for position, camera in enumerate(cameras):
            key, label = camera_key_and_label(camera.camera_id)  # 6.2 [C3]
            stem = f"{folder_files.MEDIA}/{rec}.{label}"
            self.camera_files.append(TakeCameraFiles(camera, position, key, label, f"{stem}.mkv", f"{stem}.csv"))
        self.info_name = f"{rec}_info.json"

    @property
    def keys(self) -> list:
        """The camera keys in take order. FreeMoCap pins its copy of the key rule to this list."""
        return [files.key for files in self.camera_files]

    def camera_spec(self, camera_id) -> CameraTakeSpec:
        files = next(f for f in self.camera_files if f.camera.camera_id == camera_id)
        camera = files.camera
        num, den = camera.nominal_rate
        header = (
            (folder_files.FORMAT_FIELD, "video_timing"), ("format_version", folder_files.FORMAT_VERSION),
            ("format_prerelease", folder_files.FORMAT_PRERELEASE), ("writer", self.writer),
            ("take_uuid", self.take_uuid), ("take_start_host_ns", self.take_start_host_ns),
            ("take_start_utc_ns", self.take_start_utc_ns), ("utc_offset_min", self.utc_offset_min),
            ("clock", CLOCKS[sys.platform]), ("clock_hz", ""), ("group_size", len(self.camera_files)),
            ("audio_count", 0),
            ("group_position", files.position), ("camera_key", files.key), ("camera_label", files.label),
            ("nominal_rate", f"{num}/{den}"), ("display_rotation", camera.rotation_cw_deg),
        )
        return CameraTakeSpec(
            camera_id=camera_id, mkv_path=self.folder / files.video,
            csv_path=self.folder / files.timing, header=header, take_start_host_ns=self.take_start_host_ns,
            num=num, den=den, width=camera.width, height=camera.height, layout=camera.layout,
            queue_size=math.ceil(Fraction(str(self.queue_seconds)) * num / den), stall_limit_s=self.stall_limit_s)

    def write_folder_files(self, state, summary, warnings) -> None:
        """The capture info, then the manifest; the caller holds the lock (6.8)."""
        info = folder_files.json_bytes(folder_files.capture_info(self))
        folder_files.write_whole(self.folder / self.info_name, info, self.lock_timeout_s)
        manifest_path = self.folder / folder_files.MANIFEST_NAME
        existing = folder_files.read_json(manifest_path)
        manifest = folder_files.manifest(self, existing, state=state, info_sha=hashlib.sha256(info).hexdigest(),
                                         warnings=warnings, summary_value=summary)
        folder_files.write_whole(manifest_path, folder_files.json_bytes(manifest), self.lock_timeout_s)

    def _complete(self, camera_id, frame_count):
        """7.4 for one camera. A camera process that ended in `start` left no usable CSV header, so it
        wrote no block: the take level then writes a camera file with no block in place of what is
        there (a missing file or a cut header)."""
        spec = self.camera_spec(camera_id)
        mkv = spec.mkv_path
        try:
            csv = sidecar.read_strict(spec.csv_path)
        except (FileNotFoundError, ValueError):
            csv = None
            mkv.unlink(missing_ok=True)
        if not mkv.exists():
            empty = MkvFile(mkv, num=spec.num, den=spec.den, width=spec.width, height=spec.height)
            empty.close_container()
            empty.raw.close()
        return complete_pair(mkv, spec.csv_path, frame_count, self.writer, spec.header, csv=csv)

    def finish(self, results, *, frame_count, ended_by_error=None, dead_cameras=None,
               error_camera=None, running_cameras=()) -> TakeSummary:
        """The end of the take (8.1 step 5). The caller passes a result, or None, for each camera only
        after the camera's writer ended or its process was joined [review B2]. `error_camera` is the
        `camera_id` of the camera of `ended_by_error`, when the caller knows it (F-5). The files of each
        camera of `running_cameras` (a process that a kill did not end) are not completed (8.1 step 4), and
        the manifest then stays `recording` with a `take_error` for that camera."""
        dead_cameras = dead_cameras or {}
        # 7.4 for each camera first, then the strict reads (8.1 step 5). Each camera on its own: a fault
        # of one camera is logged and reported, and never stops the others or the manifest.
        shorts, faults = [], {}
        for files in self.camera_files:
            camera = files.camera
            if camera.camera_id in running_cameras:
                shorts.append(None)
                continue
            try:
                shorts.append(self._complete(camera.camera_id, frame_count))
            except Exception as error:
                logger.exception("camera %s: the files could not be completed", camera.camera_id)
                shorts.append(None)
                faults[camera.camera_id] = error
        # The read after the completion: 7.4 can write the CSV. The stop response uses its rows (8.1 step 5.5).
        warnings, sidecars, read_rows = [], [], []
        for files, blocks in zip(self.camera_files, shorts):
            camera, key = files.camera, files.key
            read = None
            try:
                read = sidecar.read_strict(self.folder / files.timing).rows
                rows, stored_px = read, self._stored_px(camera, self.folder / files.video, read)
            except Exception as error:
                logger.exception("camera %s: the timing sidecar could not be read", camera.camera_id)
                faults.setdefault(camera.camera_id, error)
                rows, stored_px = [], f"{camera.width}x{camera.height}"
            if camera.camera_id in faults:
                warnings.append(self._warning("take_error", key, f"camera {camera.camera_id}: the files could not "
                                                                 f"be completed: {faults[camera.camera_id]!r}"))
            if len(rows) != frame_count:  # 7.6: a defect
                logger.error("camera %s: %d rows, expected %d", camera.camera_id, len(rows), frame_count)
                warnings.append(self._warning("take_error", key, f"camera {camera.camera_id}: {len(rows)} rows, "
                                                                 f"expected {frame_count}"))
            read_rows.append(read)
            sidecars.append((rows, stored_px))
            gaps, _ = sidecar.counts(rows)
            if gaps:  # decision F of the user (2026-11-20): the first gap, by its row and its two source frame numbers
                k = next(i for i, r in enumerate(rows) if r.flags & sidecar.GAP)
                warnings.append(self._warning("camera_gap", key, f"row={k} from={rows[k - 1].source_frame_number} "
                                                                 f"to={rows[k].source_frame_number}"))
            if camera.camera_id in dead_cameras:
                last = next((r.frame for r in reversed(rows) if not r.flags & sidecar.MISSING), "none")
                warnings.append(self._warning("camera_dead", key,
                                              f"last_frame={last} reason={dead_cameras[camera.camera_id]}"))
            if blocks is not None:
                warnings.append(self._warning("camera_file_short", key, f"blocks={blocks} rows={frame_count}"))
            if camera.camera_id in running_cameras:
                warnings.append(self._warning("take_error", key, f"camera {camera.camera_id}: its process still runs "
                                                                 f"after a kill; its files are not completed"))
        if ended_by_error is not None:
            # camera_key (F-5): the camera that the caller names, else the first camera whose result
            # holds an error, else null.
            if error_camera is None:
                error_camera = next((r.camera_id for r in results if r is not None and r.error is not None), None)
            key = next((f.key for f in self.camera_files if f.camera.camera_id == error_camera), None)
            warnings.append(self._warning("take_error", key, ended_by_error))
        # `finished` means that every file of the take is finished (8.1, SFF-724): not with a camera that runs.
        state = "recording" if running_cameras else "finished"
        try:
            with folder_files.take_lock(self.folder / folder_files.LOCK_NAME, self.lock_timeout_s):
                self.write_folder_files(state, folder_files.summary(self, sidecars) if state == "finished"
                                        else folder_files.summary(self), warnings)
        except OSError as error:  # a lock timeout, a reader that holds a file open, or a full disk
            logger.error("the manifest stays `recording`: %r", error)  # step 5c repairs the take (6.8)
        stop = stop_response_fields(read_rows, recording_name=self.rec, recording_path=self.folder,
                                    frame_count=frame_count)
        return TakeSummary(stop_response=stop, results=list(results), warnings=warnings)

    @staticmethod
    def _warning(code, camera_key, detail) -> dict:
        return {"code": code, "source": "skellycam", "camera_key": camera_key, "detail": detail}

    @staticmethod
    def _stored_px(camera, mkv, rows):
        """The size of the first block that is not a placeholder, else of the mode (SFF-728; format
        ADR-5B03 item 5 and ADR-76NN item 12)."""
        row = next((r for r in rows if r.byte_offset is not None and not r.flags & sidecar.MISSING), None)
        if row is None:
            return f"{camera.width}x{camera.height}"
        with open(mkv, "rb") as handle:
            handle.seek(row.byte_offset)
            payload = handle.read(row.byte_size)
        try:
            layout = parse_sof(payload)
        except ValueError:
            return f"{camera.width}x{camera.height}"
        return f"{layout.width}x{layout.height}"
