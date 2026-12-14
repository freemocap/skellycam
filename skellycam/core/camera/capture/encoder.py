"""The JPEG encode at capture of a YUY2 or NV12 frame (specs/windows-capture.md, sections 13.2 and 22.2; the names of
ADR-3WCA items 6 and 7, which section 22.6 states).

Live capture uses `cv2.imencode` only (`cv2_jpeg`, `FrameEncoder`), at quality 90 with the chroma of the source and a
full-range JPEG [V6] (Q1140, Q1143, ADR-QT8V). Quick Sync (`mjpeg_qsv` through PyAV) stays here for certify only: the
check of 22.7 (`system:quick-sync`) and the rate check of 22.7 item 10 (`system:quick-sync-rate:...`, Q1146). Its
re-introduction in live capture belongs to phase 8, the removal of the lockstep gate. The CPU rate check of certify
(`system:jpeg-encode-rate:...`, `check_jpeg_encode_rate`) measures `cv2_jpeg` with the same rows as the Quick Sync rate.
"""

import logging
import time
from dataclasses import dataclass
from fractions import Fraction

import cv2
import numpy as np

from skellycam.core.camera.capture import bounded as capture_bounded
from skellycam.core.camera.capture.source import BOUNDED_CALL_LIMIT_S, CaptureFailure
from skellycam.core.ipc.frame_ring.decode import raw_to_bgr

logger = logging.getLogger(__name__)
QUICK_SYNC_LIMIT_S = BOUNDED_CALL_LIMIT_S  # 22.7 item 3: the limit of the detection calls, from the child start
RATE_LIMIT_S = 15.0  # 22.7 item 10: the hard limit of one rate child (certify.md 3.6.2) [ADR-E30T]
RATE_ROWS = (("30", 30, 60), ("60", 60, 60), ("max", None, 120))  # certify.md 3.6.2: (key, rate or unpaced, frames)

QUALITY = 90  # notes: Encoder settings, one setting for both encoders
ASYNC_DEPTH = 2  # Quick Sync holds one frame [notes: Encoder settings]
_SAMPLING = {"YUY2": cv2.IMWRITE_JPEG_SAMPLING_FACTOR_422, "NV12": cv2.IMWRITE_JPEG_SAMPLING_FACTOR_420}
_PIX_FMT = {"YUY2": "yuyv422", "NV12": "nv12"}


def raw_shape(fmt: str, width: int, height: int) -> tuple:
    """13.2: YUY2 `(height, width, 2)`, NV12 `(height * 3 / 2, width)`."""
    return (height, width, 2) if fmt == "YUY2" else (height * 3 // 2, width)


def y_outside(raw: np.ndarray, fmt: str) -> tuple[int, int]:
    """13.3: (the Y values outside 16 to 235, all Y values) of one raw frame."""
    y = raw[..., 0] if fmt == "YUY2" else raw[: raw.shape[0] * 2 // 3]
    return int(np.count_nonzero((y < 16) | (y > 235))), int(y.size)


def cv2_jpeg(raw: np.ndarray, fmt: str, full_range: bool, quality: int = QUALITY) -> tuple[bytes, np.ndarray]:
    """(the JPEG, the BGR image that it encodes): the conversion with the decided range, then `cv2.imencode`."""
    bgr = raw_to_bgr(raw, fmt, full_range)
    params = [int(cv2.IMWRITE_JPEG_QUALITY), quality, int(cv2.IMWRITE_JPEG_SAMPLING_FACTOR), int(_SAMPLING[fmt])]
    return cv2.imencode(".jpg", bgr, params)[1].tobytes(), bgr


class QuickSyncEncoder:
    """`mjpeg_qsv` of PyAV at `async_depth` 2: `encode(raw)` gives the JPEGs that came out, in input order."""

    def __init__(self, fmt: str, width: int, height: int, quality: int):
        import av  # only where Quick Sync is used

        self._av, self.format, self.width, self.height = av, fmt, width, height
        context = av.CodecContext.create("mjpeg_qsv", "w")
        context.width, context.height, context.pix_fmt = width, height, _PIX_FMT[fmt]
        context.time_base = Fraction(1, 30)
        context.options = {"global_quality": str(quality), "async_depth": str(ASYNC_DEPTH)}
        context.color_range = 2  # full range in (MPEG range is 1)
        context.open()
        self._context, self._pts = context, 0

    def encode(self, raw: np.ndarray) -> list[bytes]:
        if raw.shape != raw_shape(self.format, self.width, self.height):
            raise ValueError(f"a raw frame of shape {raw.shape}")
        frame = self._av.VideoFrame.from_ndarray(raw, format=_PIX_FMT[self.format])  # a new frame: the encoder holds one
        frame.color_range, frame.pts = 2, self._pts
        self._pts += 1
        return [bytes(packet) for packet in self._context.encode(frame)]

    def flush(self) -> list[bytes]:
        return [bytes(packet) for packet in self._context.encode(None)]

    def close(self) -> None:
        self._context = None


def open_quick_sync_encoder(format: str, width: int, height: int, *, quality: int) -> QuickSyncEncoder:  # noqa: A002
    """ADR-3WCA item 7. Raises when Quick Sync does not open."""
    return QuickSyncEncoder(format, width, height, quality)


@dataclass(frozen=True)
class QuickSyncCheck:
    """The answer of `check_quick_sync` (22.7 item 2). `failure`: None, "timed-out", "crashed", "no-jpeg" or the class
    name of the error."""
    works: bool
    failure: str | None
    check_ms: float
    encode_ms: float | None
    exit_code: int | None


def _encode_test_frame() -> bool:
    """The encode of the check, in the check child only (22.7 item 2): True when a JPEG comes out. Raises when Quick
    Sync does not open (no Intel GPU, no driver, a build of FFmpeg with no QSV)."""
    # 22.2 [YQN1 12]: a test frame of 1280x720 (the user: at least 640x480, ideally 720p)
    encoder = open_quick_sync_encoder("NV12", 1280, 720, quality=QUALITY)
    try:
        jpegs = encoder.encode(np.full(raw_shape("NV12", 1280, 720), 128, np.uint8)) + encoder.flush()
    finally:
        encoder.close()
    return bool(jpegs) and jpegs[0][:2] == b"\xff\xd8"


def _check_in_child(check, sender) -> None:
    """The check child: one message ("ok", (works, ms)) or ("error", (class name, text, ms))."""
    t0 = time.perf_counter()
    try:
        works = bool((check or _encode_test_frame)())  # None: this child's own import, never a patch of the parent
    except Exception as error:
        sender.send(("error", (type(error).__name__, str(error), (time.perf_counter() - t0) * 1e3)))
    else:
        sender.send(("ok", (works, (time.perf_counter() - t0) * 1e3)))


def check_quick_sync(*, limit_s: float = QUICK_SYNC_LIMIT_S, check=None,
                     ignore_ctrl_c: bool = False) -> QuickSyncCheck:
    """The Quick Sync check in a child process with a time limit (22.7 items 2 to 5). Never raises an `Exception`."""
    t0 = time.perf_counter()
    encode_ms = exit_code = None
    times = {}  # the time of the answer or the kill, before the join of the child (22.7 item 2)
    try:
        kind, value = capture_bounded.in_child("quick sync", "the Quick Sync check process", _check_in_child, (check,),
                                               limit_s=limit_s, name="skellycam quick sync check", times=times,
                                               ignore_ctrl_c=ignore_ctrl_c)  # certify.md 9.3.1 rule 2
        if kind == "ok":
            works, encode_ms = value
            failure = None if works else "no-jpeg"
            logger.info(f"Quick Sync JPEG encoder {'works' if works else 'gave no JPEG; cv2.imencode is used'} "
                        f"({(times['answer'] - t0) * 1e3:.0f} ms)")
        else:  # the encode raised: the normal answer of a machine with no Quick Sync, at INFO (22.7 item 4)
            failure, text, encode_ms = value
            works = False
            logger.info(f"Quick Sync JPEG encoder not available ({failure}: {text}); cv2.imencode is used")
    except CaptureFailure as error:
        works = False
        if error.code == "hung":
            failure = "timed-out"
            logger.warning(f"Quick Sync check: time-out after {limit_s:g} s; cv2.imencode is used")
        else:
            failure, exit_code = "crashed", getattr(error, "exit_code", None)
            logger.warning(f"Quick Sync check: the check process crashed with exit code {exit_code}; "
                           f"cv2.imencode is used")
    except Exception as error:  # the child did not start, or its answer is not a result
        works, failure = False, type(error).__name__
        logger.warning(f"Quick Sync check: error {failure}: {error}; cv2.imencode is used")
    return QuickSyncCheck(works, failure, (times.get("answer", time.perf_counter()) - t0) * 1e3, encode_ms, exit_code)


def _rate_frames(fmt: str, width: int, height: int) -> list:
    """certify.md 3.6.2: two synthetic raw frames, made in memory: a horizontal ramp of 16 to 235 with a fixed noise."""
    shape = raw_shape(fmt, width, height)
    rng = np.random.default_rng(0)
    ramp = np.linspace(16, 235, shape[1], dtype=np.float32).reshape((1, shape[1]) + (1,) * (len(shape) - 2))
    return [np.clip(ramp + rng.normal(0, 8, shape), 16, 235).astype(np.uint8) for _ in range(2)]


def measure_rate(encoder, frames, count: int, rate, *, clock=time.perf_counter, sleep=time.sleep,
                 cpu=time.process_time) -> dict:
    """certify.md 3.6.2: give `count` frames to `encoder.encode`, one each 1 / `rate` s (`rate` None: no pause), then
    flush. Frame k is late when its JPEG comes out after `t0 + (k + 2) / rate`, or never. Never raises for an
    `encode` or `flush` that raises: `failure` is its class name."""
    period = 1.0 / rate if rate else 0.0
    out_at, calls, held_max, failure = [], [], 0, None
    c0, t0 = cpu(), clock()
    try:
        for k in range(count):
            if period and (wait := t0 + k * period - clock()) > 0:
                sleep(wait)
            start = clock()
            jpegs = encoder.encode(frames[k % len(frames)])
            end = clock()
            calls.append(end - start)
            out_at += [end] * len(jpegs)
            held_max = max(held_max, len(calls) - len(out_at))
        tail = encoder.flush()
        out_at += [clock()] * len(tail)
    except Exception as error:
        failure = type(error).__name__
    elapsed, cpu_s, n = clock() - t0, cpu() - c0, len(calls)
    ms = np.array(calls) * 1e3
    result = dict(frames_in=n, frames_out=len(out_at), held_max=held_max,
                  encode_ms_p50=round(float(np.percentile(ms, 50)), 2) if n else None,
                  encode_ms_p99=round(float(np.percentile(ms, 99)), 2) if n else None,
                  encode_ms_max=round(float(ms.max()), 2) if n else None,
                  cpu_ms_per_frame=round(cpu_s * 1e3 / n, 2) if n else None, failure=failure)
    if period:
        result["late_frames"] = sum(1 for k in range(n) if k >= len(out_at) or out_at[k] > t0 + (k + 2) * period)
    else:
        result["fps"] = round(n / elapsed, 1) if elapsed > 0 else None
    return result


def _rate_in_child(fmt, width, height, opener, sender) -> None:
    """The rate child (22.7 item 10): each row of `RATE_ROWS` with a new encoder. One message ("ok", {rows,
    open_error}) or ("error", class name)."""
    try:
        frames, rows, open_error = _rate_frames(fmt, width, height), {}, None
        for key, rate, count in RATE_ROWS:
            t0 = time.perf_counter()
            try:
                encoder = (opener or open_quick_sync_encoder)(fmt, width, height, quality=QUALITY)
            except Exception as error:  # no Intel GPU, no driver, an FFmpeg with no QSV, macOS
                open_error = type(error).__name__
                break
            open_ms = round((time.perf_counter() - t0) * 1e3, 1)
            try:
                rows[key] = dict(measure_rate(encoder, frames, count, rate), open_ms=open_ms)
            finally:
                encoder.close()
    except Exception as error:
        sender.send(("error", type(error).__name__))
    else:
        sender.send(("ok", dict(rows=rows, open_error=open_error)))


def check_quick_sync_rate(format: str, width: int, height: int, *, limit_s: float = RATE_LIMIT_S,  # noqa: A002
                          opener=None, ignore_ctrl_c: bool = False) -> dict:
    """The Quick Sync rate of one format and size, in a child with a hard limit (22.7 item 10; certify.md 3.6.2).
    Never raises an `Exception`; opens no camera and writes no file."""
    out = dict(failure=None, exit_code=None, open_error=None, rows={})
    try:
        kind, value = capture_bounded.in_child("quick sync rate", "the Quick Sync rate process", _rate_in_child,
                                               (format, width, height, opener), limit_s=limit_s,
                                               name="skellycam quick sync rate",
                                               ignore_ctrl_c=ignore_ctrl_c)  # certify.md 9.3.1 rule 2
        if kind == "ok":
            out.update(value)
        else:
            out["failure"] = value
    except CaptureFailure as error:
        out["failure"] = "timed-out" if error.code == "hung" else "crashed"
        out["exit_code"] = getattr(error, "exit_code", None)
    except Exception as error:  # the child did not start, or its answer is not a result
        out["failure"] = type(error).__name__
    if out["failure"]:
        logger.warning(f"Quick Sync rate check {format} {width}x{height}: {out['failure']}")
    return out


# The CPU JPEG encode rate (certify.md 3.6.2, the rows `system:jpeg-encode-rate:<format>:<w>x<h>@30`, `@60` and
# `:max`): the encode of live capture (`cv2_jpeg`) with the same pace, frames and limit as the Quick Sync rate.
JPEG_ENCODE_IMPLEMENTATION = "libjpeg-turbo"  # the JPEG library of the OpenCV wheel ("JPEG: build-libjpeg-turbo")


class CpuJpegEncoder:
    """`cv2_jpeg` with the encoder interface of `measure_rate`: `encode(raw)` gives the JPEG of `raw` in that call.
    The encoder holds no frame, so `flush` gives no JPEG. The input range is limited (`full_range` False)."""

    def __init__(self, fmt: str, width: int, height: int, quality: int = QUALITY):
        if fmt not in _SAMPLING:
            raise ValueError(f"no CPU JPEG encode for the format {fmt!r}")
        self.format, self.width, self.height, self.quality = fmt, width, height, quality

    def encode(self, raw: np.ndarray) -> list[bytes]:
        if raw.shape != raw_shape(self.format, self.width, self.height):
            raise ValueError(f"a raw frame of shape {raw.shape}")
        return [cv2_jpeg(raw, self.format, full_range=False, quality=self.quality)[0]]

    def flush(self) -> list[bytes]:
        return []

    def close(self) -> None:
        """Nothing to release: `cv2.imencode` holds no frame and no device."""


def _cpu_rate_in_child(fmt, width, height, keys, sender) -> None:
    """The CPU rate child: each row of `RATE_ROWS` whose key is in `keys` (None: all), with a new `CpuJpegEncoder`. One message ("ok", {rows,
    open_error}) or ("error", class name). `open_error` is always None: the CPU encoder has no device to open."""
    try:
        frames, rows = _rate_frames(fmt, width, height), {}
        for key, rate, count in RATE_ROWS:
            if keys is not None and key not in keys:
                continue
            t0 = time.perf_counter()
            encoder = CpuJpegEncoder(fmt, width, height, quality=QUALITY)
            open_ms = round((time.perf_counter() - t0) * 1e3, 1)
            try:
                rows[key] = dict(measure_rate(encoder, frames, count, rate), open_ms=open_ms)
            finally:
                encoder.close()
    except Exception as error:
        sender.send(("error", type(error).__name__))
    else:
        sender.send(("ok", dict(rows=rows, open_error=None)))


def check_jpeg_encode_rate(format: str, width: int, height: int, *, limit_s: float = RATE_LIMIT_S,  # noqa: A002
                           ignore_ctrl_c: bool = False, keys=None) -> dict:
    """The CPU JPEG encode rate of one format and size, in a child with a hard limit (certify.md 3.6.2). `keys`: the
    keys of `RATE_ROWS` to measure (None: all; quick measures only "30"). The answer has the shape of the answer of
    `check_quick_sync_rate`. Never raises an `Exception`; opens no camera and writes
    no file."""
    out = dict(failure=None, exit_code=None, open_error=None, rows={})
    try:
        kind, value = capture_bounded.in_child("jpeg encode rate", "the JPEG encode rate process", _cpu_rate_in_child,
                                               (format, width, height, None if keys is None else tuple(keys)), limit_s=limit_s,
                                               name="skellycam jpeg encode rate",
                                               ignore_ctrl_c=ignore_ctrl_c)  # certify.md 9.3.1 rule 2
        if kind == "ok":
            out.update(value)
        else:
            out["failure"] = value
    except CaptureFailure as error:
        out["failure"] = "timed-out" if error.code == "hung" else "crashed"
        out["exit_code"] = getattr(error, "exit_code", None)
    except Exception as error:  # the child did not start, or its answer is not a result
        out["failure"] = type(error).__name__
    if out["failure"]:
        logger.warning(f"JPEG encode rate check {format} {width}x{height}: {out['failure']}")
    return out


class FrameEncoder:
    """The encode of one open of a camera in YUY2 or NV12 (13.2, 22.2 [V3]): `cv2.imencode` only [U Q1143].

    `feed(frame)` gives the frames whose JPEG is ready, in the order of the source: (frame, JPEG, BGR image). Today
    that is the frame of the call, in that call: the encoder holds no frame. A raw frame of the wrong length is not
    encoded; its JPEG is `b""` and its BGR image None (the loop flags it). The list form and `close` stay, so that the
    re-introduction of Quick Sync at phase 8 changes no loop code (22.6 item 7)."""

    name = "cv2"  # the status field `jpeg_encoder` (22.2 [V3, U Q1145])

    def __init__(self, fmt: str, width: int, height: int, full_range: bool):
        self.format, self.width, self.height, self.full_range = fmt, width, height, full_range

    def feed(self, frame) -> list[tuple]:
        if frame.payload.shape != raw_shape(self.format, self.width, self.height):
            return [(frame, b"", None)]
        jpeg, bgr = cv2_jpeg(frame.payload, self.format, self.full_range)
        return [(frame, jpeg, bgr)]

    def close(self) -> None:
        """Nothing to release: `cv2.imencode` holds no frame and no device."""
