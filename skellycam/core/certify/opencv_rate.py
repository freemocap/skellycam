"""The probe of the OpenCV block of a full certify run (specs/certify.md 10.8, Q1065 to Q1076): one camera alone,
through the product `OpenCVSource`, at its own auto exposure and at each search value; or, for an iPhone or an iPad
used as a camera, its auto rate and the controls that its OpenCV capture accepts.

`measure` runs in a spawn probe child (`children._opencv_child`), or in a test in a thread. It gives each event with
`send`: ("stage", name) before each step, ("row", suffix, result, reason, numbers), ("cleanup", code) and
("end", None). It keeps no frame: it reads only the brightness.
"""

import math
import time

import cv2
import numpy as np

from skellycam.core.camera.capture import exposure_search, rate_check
from skellycam.core.camera.capture.opencv_source import OpenCVSource
from skellycam.core.camera.capture.source import ControlSetting
from skellycam.core.camera.opencv.opencv_helpers.create_cv2_video_capture import FailedToReadFrameFromCameraException
from skellycam.core.camera.opencv.opencv_helpers.opencv_apply_config import (
    AUTO_EXPOSURE_SETTING,
    MANUAL_EXPOSURE_SETTING,
)

SKIP_FRAMES = 15  # 10.8 [U Q1072]: after a set; the window starts at the 15th frame
WINDOW_FRAMES = 90  # intervals of each window
WARM_UP_FRAMES = rate_check.WARM_UP_FRAMES  # 90: the auto window starts there
STARTUP_FIRST = rate_check.WINDOW_FIRST  # 6: `startup_fps` is frames 6 to 90, the start-up rule
BRIGHT_FRAME = exposure_search.SETTLE_FRAMES  # 10: the brightness frame of the search (1.3 item 2.3)
STALL_S = 2.0  # no frame for 2 s is a stall (10.7 rule 5)
WINDOW_LIMIT_S = 8.0  # a window ends 8 s after its first frame at the latest
TICK_FRAMES = 10  # the probe sends a message at least each 10 frames
SILENCE_S = 30.0  # the limit of the probe child with no message (9.3)
TOTAL_S = 300.0  # the limit of the probe child in all
START_LIMIT_S = 60.0  # for the start of the probe child (its imports)
UNITS = {"media-foundation": "log2-s", "v4l2": "100us", "avfoundation": "unknown"}
AUTO, SWEEP, CHOSEN, CONTROLS = "opencv-rate:auto", "opencv-rate:sweep", "opencv-rate:chosen", "opencv-controls"
LIMITS = dict(rate_tolerance=rate_check.LIMIT, skip_frames=SKIP_FRAMES, window_frames=WINDOW_FRAMES,
              warm_up_frames=WARM_UP_FRAMES, stall_s=STALL_S, window_limit_s=WINDOW_LIMIT_S, child_silence_s=SILENCE_S,
              child_total_s=TOTAL_S)
FOURCC_MJPG, FOURCC_YUY2 = cv2.VideoWriter.fourcc(*"MJPG"), cv2.VideoWriter.fourcc(*"YUY2")
# Q1076: (control, properties, the change from the read values, a read of 0 or less cannot be put back)
PHONE_CONTROLS = (
    ("exposure", (cv2.CAP_PROP_EXPOSURE,), lambda r: (r[0] - 1,), False),
    ("auto_exposure", (cv2.CAP_PROP_AUTO_EXPOSURE,),
     lambda r: (AUTO_EXPOSURE_SETTING if r[0] == MANUAL_EXPOSURE_SETTING else MANUAL_EXPOSURE_SETTING,), False),
    ("gain", (cv2.CAP_PROP_GAIN,), lambda r: (r[0] + 1,), False),
    ("brightness", (cv2.CAP_PROP_BRIGHTNESS,), lambda r: (r[0] + 1,), False),
    ("fps", (cv2.CAP_PROP_FPS,), lambda r: (30 if r[0] == 15 else 15,), True),
    ("frame_size", (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT),
     lambda r: (1280, 720) if tuple(r) == (640, 480) else (640, 480), True),
    ("format", (cv2.CAP_PROP_FOURCC,), lambda r: (FOURCC_YUY2 if r[0] == FOURCC_MJPG else FOURCC_MJPG,), True),
)


class Wedged(Exception):
    """A stall, or a call that the source reports as hung (2.3)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class Stopped(Exception):
    """The caller halted the probe (a cancel, 9.3)."""


def exposure_value(value: int, backend: str):
    """10.8: the value of the set for the search value v: on Linux the units of 100 us (ux A-18), else v."""
    return math.floor(2 ** value * 10000 + 0.5) if backend == "v4l2" else value


def rate_result(measured: float, reference: float) -> tuple:
    """10.8 [U Q1069, Q1070]: the 3 % limit of the start-up check (cap 10.1). A slow rate in a dim room stays
    `fail` `rate-low`, with the brightness in the row: the dark rule of 4.6 does not apply here."""
    if rate_check.within_limit(measured, reference):
        return ("pass", None)
    return ("fail", "rate-low" if rate_check.is_slow(measured, reference) else "rate-high")


def stage_row(stage: str, kind: str) -> str | None:
    """The row that a step of the probe judges; None for the restore."""
    if kind == "phone":
        return CONTROLS if stage in ("open", "auto", "controls") else None
    return {"open": AUTO, "auto": AUTO, "sweep": SWEEP, "chosen": CHOSEN, "controls": CONTROLS}.get(stage)


def exposure_calls(source, backend: str) -> tuple:
    """(set_manual(native) -> (set, read-back), restore() -> bool): the product call `set_controls` on Windows and
    for a source with no OpenCV capture; on Linux and macOS a manual value on the capture of the source."""
    capture = getattr(source, "_capture", None)

    def restore():
        """Q1075: the camera's own auto exposure, the state that the product leaves on Linux and macOS (1.7)."""
        state = source.set_controls({"exposure": ControlSetting(auto=True, value=None)})
        done = bool(state["exposure"].auto)
        if backend == "v4l2" and capture is not None:
            with source._lock:
                done = done and capture.get(cv2.CAP_PROP_AUTO_EXPOSURE) == AUTO_EXPOSURE_SETTING
        return done

    if backend == "media-foundation" or capture is None:
        def set_manual(native):
            got = source.set_controls({"exposure": ControlSetting(auto=False, value=native)})["exposure"].value
            return got == native, got
        return set_manual, restore

    def set_manual(native):
        # shortcut: the product source turns the auto exposure on at each set on Linux and macOS (camera-requests.md
        # 1.7), so the probe sets the manual value on its capture under its lock (10.8, Q1068); upgrade when the
        # source can set a manual value there
        with source._lock:
            done = capture.set(cv2.CAP_PROP_AUTO_EXPOSURE, MANUAL_EXPOSURE_SETTING) and capture.set(
                cv2.CAP_PROP_EXPOSURE, float(native))
            got = _number(capture.get(cv2.CAP_PROP_EXPOSURE))
        return bool(done) and got == native, got
    return set_manual, restore


def _number(value):
    if value is None:
        return None
    value = float(value)
    return int(value) if value.is_integer() else round(value, 3)


def _p95(values):
    values = sorted(values)
    return round(values[min(len(values) - 1, len(values) * 95 // 100)] / 1e6, 1) if values else None


def read_window(source, after_ns, first, last, bright_at, should_stop, tick=lambda: None) -> tuple:
    """Read the frames that arrived after `after_ns` (all with None), counted from 1, up to frame `last`, or to the
    first frame more than WINDOW_LIMIT_S after frame `first`. Returns (numbers, points): the rate from frame `first`,
    the brightness of frame `bright_at`, the longest interval and the p95 of the retrieve time of the window, and
    (s, t) of frames 6 and `first`. No frame for STALL_S raises `Wedged("stalled")`. `tick()` runs each TICK_FRAMES
    frames, so that the caller sees a live probe."""
    n, points, bright, longest, retrieves, previous, end = 0, {}, None, 0, [], None, None
    while n < last:
        if should_stop():
            raise Stopped()
        frame = source.read_frame(STALL_S)
        if frame is None:
            raise Wedged("stalled")
        if after_ns is not None and frame.arrival_ns <= after_ns:
            continue
        n += 1
        if n % TICK_FRAMES == 0:
            tick()
        mark = (frame.source_frame_number, frame.arrival_ns)
        if n == bright_at:
            bright = round(float(np.mean(frame.payload)), 1)
        if n in (STARTUP_FIRST, first):
            points[n] = mark
        if n > first:
            longest = max(longest, frame.arrival_ns - previous)
            timing = getattr(source, "retrieve_ns", None)
            if timing:
                retrieves.append(timing[1] - timing[0])
        if n >= first:
            previous, end = frame.arrival_ns, mark
            if frame.arrival_ns - points[first][1] > WINDOW_LIMIT_S * 1e9:
                break
    rate = round(rate_check.measured_rate(*points[first], *end), 2) if end != points[first] else None
    return dict(fps=rate, brightness=bright, interval_max_ms=round(longest / 1e6, 1),
                retrieve_ms_p95=_p95(retrieves)), points


def try_controls(source) -> tuple:
    """Q1076: (numbers, every change back) for an iPhone or an iPad. Each control is changed, read back, set to its
    read value again and read back, before the next. A control whose value cannot be read is not tried (null)."""
    capture, out, back = getattr(source, "_capture", None), {}, True

    def get(prop):
        try:
            return _number(capture.get(prop))
        except Exception:
            return None

    def put(prop, value):
        try:
            return bool(capture.set(prop, float(value)))
        except Exception:
            return False

    def same(props, values):
        return all(get(p) is not None and abs(get(p) - v) < 0.5 for p, v in zip(props, values))

    for name, props, change, positive in PHONE_CONTROLS:
        read = tuple(get(p) for p in props) if capture is not None else (None,) * len(props)
        if name == "frame_size":
            out["frame_w_read"], out["frame_h_read"] = read
        else:
            out[f"{name}_read"] = read[0]
        accepted = restored = None
        if all(v is not None and v != -1 and (v > 0 or not positive) for v in read):
            new = change(read)
            with source._lock:
                accepted = all(put(p, v) for p, v in zip(props, new)) and same(props, new)
                for p, v in zip(props, read):
                    put(p, v)
                restored = same(props, read)
            back = back and restored
        out[f"{name}_accepted"], out[f"{name}_restored"] = accepted, restored
    return out, back


def measure(source, request, kind, backend, send, clock=time.perf_counter_ns, should_stop=lambda: False) -> None:
    """The steps of 10.8 for one camera; `kind` is `rate` (three rows) or `phone` (the controls row)."""
    rows = [CONTROLS] if kind == "phone" else [AUTO, SWEEP, CHOSEN, CONTROLS]  # Q1082: a controls row for each
    sent, where = set(), dict(stage=None, value=None)

    def row(suffix, result, reason=None, **numbers):
        sent.add(suffix)
        send(("row", suffix, result, reason, numbers))

    def rest(reason):
        for suffix in rows:
            if suffix not in sent:
                row(suffix, "not-run", reason)

    def begin(stage):
        if stage != "restore" and should_stop():  # 9.3: no check with camera writes starts after a halt
            raise Stopped()
        where["stage"] = stage
        send(("stage", stage))

    def hung(error):
        if getattr(error, "hung", False):
            raise Wedged("hung") from error

    def tick():
        send(("alive", None))

    sent_codes = set()

    def cleanup(code):
        """Each cleanup code one time."""
        if code not in sent_codes:
            sent_codes.add(code)
            send(("cleanup", code))

    def controls_step():
        """Q1082, Q1076: the controls, then one frame within STALL_S: a change of the frame size or the format can
        break the stream with no hang (G770)."""
        begin("controls")
        values, done = try_controls(source)
        if source.read_frame(STALL_S) is None:
            raise Wedged("stalled")
        return values, done

    restore, restored = None, False

    def put_back():
        """One restore and the close, after a halt or an error of the open source. A hung call is a wedge: no close,
        and no re-check after it."""
        if restore is None or restored:
            return
        try:
            back = restore()
        except Exception as failure:
            if getattr(failure, "hung", False):
                cleanup("camera-wedged")
                return
            back = False
        if not back:
            cleanup("camera-not-restored")
        try:
            source.close(restore=False)
        except Exception:
            pass

    try:
        begin("open")
        if isinstance(source, OpenCVSource):  # G770 item 11: one open, no retry of a camera with no first frame
            if not hasattr(OpenCVSource, "open_retries"):  # a rename must not bring the five retries back
                raise AttributeError("OpenCVSource has no open_retries")
            source.open_retries = 0
        try:
            opened = source.open(request)
        except Exception as error:
            hung(error)
            if isinstance(error.__cause__, FailedToReadFrameFromCameraException):
                raise Wedged("first-frame-timeout") from error  # G770: it opened and gave no frame: a wedge
            row(rows[0], "not-run", "open-failed")
            rest("prior-check-failed")
            return
        set_manual, restore = exposure_calls(source, backend)
        mode_fps = opened.fps_num / opened.fps_den if opened.fps_num > 0 else None
        reference = mode_fps or request.framerate
        begin("auto")
        window, points = read_window(source, None, WARM_UP_FRAMES, WARM_UP_FRAMES + WINDOW_FRAMES, WARM_UP_FRAMES,
                                     should_stop, tick)
        auto = dict(measured_fps=window["fps"],
                    startup_fps=round(rate_check.measured_rate(*points[STARTUP_FIRST], *points[WARM_UP_FRAMES]), 2),
                    brightness=window["brightness"], mode_fps=None if mode_fps is None else round(mode_fps, 2),
                    granted_w=opened.width, granted_h=opened.height, interval_max_ms=window["interval_max_ms"],
                    retrieve_ms_p95=window["retrieve_ms_p95"])
        if kind == "phone":
            controls, back = controls_step()
            row(CONTROLS, "record-only", None, **auto, **controls)
        else:
            row(AUTO, *rate_result(window["fps"], reference), **auto)
            begin("sweep")
            numbers, trials = {}, []
            for value in exposure_search.VALUES:
                where["value"] = value
                key = f"m{-value}"
                t_set = clock()
                try:
                    done, got = set_manual(exposure_value(value, backend))
                except Exception as error:
                    hung(error)
                    done, got = False, None
                numbers[f"readback_at_{key}"] = got
                if not done:  # skipped, as the search with no range (1.3 item 6)
                    continue
                result, _ = read_window(source, t_set, SKIP_FRAMES, SKIP_FRAMES + WINDOW_FRAMES, BRIGHT_FRAME,
                                        should_stop, tick)
                numbers[f"fps_at_{key}"], numbers[f"brightness_at_{key}"] = result["fps"], result["brightness"]
                trials.append(dict(value=value, brightness=result["brightness"], kept_rate=True))  # 1.3c
            where["value"] = None
            row(SWEEP, "record-only", None, **numbers, values_set=len(trials))
            begin("chosen")
            chosen = exposure_search.choose(trials)[0] if trials else None
            if chosen is None:
                row(CHOSEN, "not-run", "no-manual-exposure")
            else:
                fps = numbers[f"fps_at_m{-chosen}"]
                row(CHOSEN, *rate_result(fps, reference), chosen=chosen, measured_fps=fps)
            controls, back = controls_step()  # Q1082: the controls only; the auto numbers are in the auto row
            row(CONTROLS, "record-only", None, **controls)
        begin("restore")
        restored = True
        try:
            back = restore() and back
        except Exception as error:
            hung(error)
            back = False
        if not back:
            cleanup("camera-not-restored")
        source.close(restore=False)
    except Wedged as wedge:  # 2.3: record, mark dead, never revive: no restore and no close
        running = stage_row(where["stage"], kind)
        if running is not None and running not in sent:
            facts = dict(stage=where["stage"], **({"value": where["value"]} if where["value"] is not None else {}))
            row(running, "fail", wedge.reason, **facts)
        rest("prior-failure")
        cleanup("camera-wedged")
    except Stopped:  # 9.3 [U CR34]: the rows that did not end stay with the caller (`cancelled`)
        put_back()
    except Exception as error:  # another error (a cv2.error, a bug): name its class; the camera is not wedged
        running = stage_row(where["stage"], kind)
        if running is not None and running not in sent:
            row(running, "fail", type(error).__name__, stage=where["stage"])
        rest("prior-check-failed")
        put_back()  # one restore: the close of the normal path can raise after it
    finally:
        send(("end", None))
