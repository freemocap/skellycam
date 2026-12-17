"""The capture interface (specs/windows-capture.md, section 4; names of ADR-HP7D item 6).

This module does not import `comtypes`. Each system can import it.
"""

import dataclasses
import inspect
import logging
import os
import threading
from collections import deque
from dataclasses import dataclass
from functools import partial
from typing import Protocol, get_protocol_members

import numpy as np

from skellycam.core.camera.capture.failure_codes import default_code

logger = logging.getLogger(__name__)
FIRST_FRAME_TIMEOUT_S = 5.0
BOUNDED_CALL_LIMIT_S = 5.0


@dataclass(frozen=True)
class CapturedFrame:
    """One frame that `read_frame` gives (4.2)."""
    payload: bytes | np.ndarray
    format: str
    arrival_ns: int
    sample_ns: int
    delivered_len: int
    driver_error: bool
    source_frame_number: int
    discontinuity: bool


@dataclass(frozen=True)
class OpenedMode:
    width: int
    height: int
    fps_num: int
    fps_den: int
    format: str
    device_path: str
    os_range: str | None = None  # YUY2, NV12: the range flag of the OS, "limited" or "full"; None: not set (13.3)


@dataclass(frozen=True)
class CaptureRequest:
    """A framerate of -1 or 0 means "auto" (7.5)."""
    camera_id: str
    width: int
    height: int
    framerate: float
    capture_fourcc: str = "MJPG"


@dataclass(frozen=True)
class ControlSetting:
    """One item of `changes` of `set_controls`. A value of None does not change the value."""
    auto: bool
    value: int | None


@dataclass(frozen=True)
class ControlValue:
    present: bool
    auto: bool
    value: int | None


ControlState = dict[str, ControlValue]


class CaptureFailure(Exception):
    """A failure of a source, with a stage of section 12 and a code of unix-capture.md 4.6.3."""

    def __init__(self, stage: str, reason: str, *, hung: bool = False, code: str | None = None,
                 facts: dict | None = None):
        super().__init__(reason)
        self.stage, self.reason, self.hung = stage, reason, hung
        self.code = code or default_code(stage, hung)
        self.facts = facts or {}  # extra fields of the failure object, e.g. the rates of `rate-low` (section 12)

    def __reduce__(self):
        # Exception pickles only `args`; keep the stage, `hung`, the code and the facts across a process boundary.
        return partial(CaptureFailure, hung=self.hung, code=self.code, facts=self.facts), (self.stage, self.reason)


class CaptureSource(Protocol):
    """The four calls of 4.1, `replaced_count`, `diagnostics()` and each member that the camera loop reads. Each source
    states each member: the loop gives none a default, and `missing_members` fails a source that lacks one at its
    open (windows-capture.md 4.1, ADR-8ZPD). No product function takes this as an annotation, and it stays not
    runtime-checkable: beartype refuses such a hint at import, or with `@runtime_checkable` calls each property."""

    name: str  # the status `source` and `device.backend` of a take (recorder.md 6.7)
    searches: bool  # camera-requests.md 1.7: false on the OpenCV source of Linux and macOS
    takes_focus_gain: bool  # windows-capture.md 11.5.1
    counts_delivered_frames: bool  # windows-capture.md 10.6: false for a pull source that counts only taken frames
    timing_steps: tuple[str, ...]  # capture-timings.md 5.4; () for none
    retrieve_ns: tuple[int, int] | None  # the OpenCV retrieve of the last frame (capture-timings.md 3.1); else None
    # The loop writes `timing_set` (a `StepSet`) on a source with `timing_steps`, and the source writes its steps into
    # it (capture-timings.md 5.1). A source that also runs with no loop keeps a class default (`OFF_SET`).

    def open(self, request: CaptureRequest) -> OpenedMode: ...

    def read_frame(self, timeout_s: float) -> CapturedFrame | None: ...

    def set_controls(self, changes: dict[str, ControlSetting]) -> ControlState: ...

    def close(self, restore: bool = True, keep: tuple = ()) -> None: ...
    # `restore=False`: the loop failed (unix-capture.md 4.7): no set and no read-back at the close. `keep`: the control
    # names that a reopen keeps (windows-capture.md 11.5.3 item 6), for example ("focus", "gain")

    @property
    def replaced_count(self) -> int: ...

    def diagnostics(self) -> dict: ...

    def exposure_range(self) -> tuple[int, int, int] | None: ...
    # (min, max, step) of the exposure control, read before the first set of the open; None: not known. The exposure
    # search tries only the values in it (camera-requests.md 1.3 item 1).

    def control_ranges(self) -> dict[str, tuple]: ...
    # name -> (min, max, step, default, auto_supported); no key when the range is not known (windows-capture.md 11.5.1).


def missing_members(source) -> list[str]:
    """The members of `CaptureSource` that `source` (an instance or a class) lacks. A property is found, not called."""
    return sorted(name for name in get_protocol_members(CaptureSource)
                  if inspect.getattr_static(source, name, _MISSING) is _MISSING)


_MISSING = object()


class CaptureWaitingPlace:
    """The waiting place of 4.3: at most one frame, and the newest frame wins.

    A replaced frame counts in `replaced`, and its discontinuity moves to the frame that replaces
    it. An error marker waits behind a frame that waits: `take` gives the frame, and each later
    `take` raises the failure. A put waits only for the lock.
    """

    def __init__(self):
        self._condition = threading.Condition()
        self._frame: CapturedFrame | None = None
        self._error: CaptureFailure | None = None
        self.replaced = 0

    def put(self, frame: CapturedFrame) -> None:
        with self._condition:
            if self._frame is not None:
                self.replaced += 1
                if self._frame.discontinuity and not frame.discontinuity:
                    frame = dataclasses.replace(frame, discontinuity=True)
            self._frame = frame
            self._condition.notify()

    def put_error(self, failure: CaptureFailure) -> None:
        with self._condition:
            self._error = failure
            self._condition.notify()

    def take(self, timeout_s: float) -> CapturedFrame | None:
        """The frame that waits, or None after `timeout_s`. Raises the failure of an error marker."""
        with self._condition:
            self._condition.wait_for(lambda: self._frame is not None or self._error is not None, timeout_s)
            frame, self._frame = self._frame, None
            if frame is None and self._error is not None:
                raise self._error
            return frame


# ----- diagnostics (specs/unix-capture.md 4.6) -----

CONTROL_NAMES = ("exposure", "gain", "focus", "white_balance", "power_line")
_CONTROL_FIELDS = ("present", "min", "max", "step", "default", "auto_supported", "native_id", "value", "auto", "set_rc",
                   "get_rc", "before", "before_auto", "route_proven")
HASH_COUNT = 30  # D-11
# The keys of the shared loop (4.2 item 3): D-10 and D-11.
LOOP_KEYS = ("decoded_by_skellycam", "encoded_by_skellycam",
             *(f"sha256_{i:02d}" for i in range(HASH_COUNT)), *(f"sha256_frame_{i:02d}" for i in range(HASH_COUNT)),
             "sha256_trigger", "dht_inserted", "dqt_sha256", "dqt_distinct", "dht_present")
SOURCE_KEYS = (
    "backend",
    "requested_fourcc", "granted_fourcc", "requested_w", "requested_h", "granted_w", "granted_h", "requested_fps_num",
    "requested_fps_den", "granted_fps_num", "granted_fps_den", "delivered", "video_settings",
    "bytesused_equals_payload",  # D-1
    "clock", "tstamp_src", "ts_conversion", "sample_time_kept", "sample_minus_arrival_p5_ms",
    "sample_minus_arrival_p50_ms", "sample_minus_arrival_p95_ms", "later_than_arrival", "frame_log",  # D-2
    "frames", "sequence_available", "sequence_gaps", "sequence_lost", "discontinuity_flags", "error_flag_frames",
    "zero_bytes", "drops_reported", "poll_timeouts", "format_changes", "long_intervals",
    "long_intervals_with_seq_gap",  # D-3
    *(f"{c}_{f}" for c in CONTROL_NAMES for f in _CONTROL_FIELDS),
    "exposure_unit", "exposure_native_at_m7", "control_path", "ae_off_ok", "af_off_ok", "ae_back_on_after_s",
    "restore_ok", "restore_failed",  # D-4
    "fail_code", "native_code", "native_domain", "call", "fail_stage", "failed_calls", "busy_call",  # D-5
    "t_enumerate_ms", "t_open_ms", "t_set_mode_ms", "t_buffers_ms", "t_stream_on_ms", "t_first_frame_ms",
    "t_controls_ms", "t_close_ms",  # D-6
    "id_source", "has_serial",  # D-7
    "access", "tcc", "center_stage", "portrait", "studio_light", "reactions", "edge_light",  # D-8
    "usb_alt",  # D-9
    "kernel", "driver", "nodrop_param", "clock_param", "hwtimestamps_param", "buffers_requested", "buffers_granted",
    "interval_types", "nodes_seen", "nodes_skipped_meta", "modes_listed", "mjpg_sizes",  # Linux
    "macos", "subtypes", "notifications_seen", "sync_clock_is_host",  # macOS
)
DIAGNOSTIC_KEYS = SOURCE_KEYS + LOOP_KEYS
# The subset of `CameraStatus.serialize()` and `app_state` (4.2 item 2): no `frame_log`, no hash.
COUNTER_KEYS = ("backend", "frames", "sequence_gaps", "sequence_lost", "discontinuity_flags", "error_flag_frames",
                "zero_bytes", "drops_reported", "poll_timeouts", "format_changes", "long_intervals",
                "long_intervals_with_seq_gap", "later_than_arrival", "decoded_by_skellycam", "encoded_by_skellycam",
                "dht_inserted", "restore_ok", "restore_failed", "fail_code")
FRAME_LOG_ROWS = 64
DIFFERENCES_KEPT = 256


def empty_diagnostics(backend: str | None = None) -> dict:
    """Every source key, null (4.6.1)."""
    return {**dict.fromkeys(SOURCE_KEYS), "backend": backend}


RESTORE_SETTING = "SKELLYCAM_RESTORE_CONTROLS"  # "0" turns the restore off, for a debug run only (4.7)
# 4.7 [NYT6]: camera_id -> the keeper of the shared record of the "before" values (the status of the camera, which
# the camera process puts here), with `restore_record()` and `set_restore_record(record)`. The record survives the
# camera process. The restore of a reopen also puts `kept_before` on the keeper (memory only, windows-capture.md
# 11.5.3 item 6) [8KWZ 37].
RESTORE_RECORDS: dict = {}
RESTORE_ORDER = ("focus", "gain", "exposure")  # windows-capture.md 11.5.3 item 4: the auto exposure flag is the last set


def _holds(got: ControlValue, wanted, step: int) -> bool:
    """4.7 [Z7F3]: the read `got` holds `wanted` ([auto, value]): the same auto flag, and with auto off a value not more
    than one step away."""
    return wanted is not None and got.auto == wanted[0] and (
        got.auto or got.value == wanted[1]
        or got.value is not None and wanted[1] is not None and abs(got.value - wanted[1]) <= step)


class ControlRestore:
    """The restore of the controls at the close (unix-capture.md 4.7), for one open of one camera.

    The source gives each read-back to `read` (the first one is the "before" state, taken before any set),
    each `changes` to `changed` before it sets them (with each None value resolved from the read just before), the
    read-back after each set to `after_set`, and calls `restore` in its close, before the stream stops. `restore` sets
    each changed control back to its "before" value and auto flag (the one set that may turn the camera's own auto
    exposure, auto focus or auto gain on again), and reads it back. A failed restore is logged and counted; the close
    goes on. A hung call raises (6.6).

    The record (4.7, 4.7.1 version 2) [8KWZ 23]: `ask` holds the resolved ask of a set until its read-back, and `set`
    holds the last read-back. The next open takes "before" of a control whose read holds `set` or `ask`."""

    def __init__(self, camera_id: str):
        self.camera_id = camera_id
        self.before: ControlState | None = None
        self.names: set[str] = set()
        self.ok: bool | None = None
        self.failed: int | None = None
        self._keeper = RESTORE_RECORDS.get(camera_id)
        self._set: dict[str, list] = {}  # name -> [auto, value]: the last read-back (4.7) [NYT6]
        self._ask: dict[str, list] = {}  # name -> [auto, value]: the ask of a set with no read-back yet [8KWZ 23]
        self._asking: set[str] = set()  # the names of the last `changed()`: its read-back removes only their ask

    def read(self, state: ControlState, steps: dict | None = None, ranges: dict | None = None) -> None:
        """`steps`: name -> the step of the control's range at this open (None or not above 0: not known). `ranges`:
        name -> (min, max) of the control at this open, when the source knows it (4.7.1)."""
        if self.before is not None:
            return
        self.before = dict(state)
        record = self._keeper.restore_record() if self._keeper is not None else None
        kept = getattr(self._keeper, "kept_before", None) or {}
        if not record and not kept:
            return
        try:
            self._take_record(record or {}, kept, state, steps or {}, ranges or {})
        except (TypeError, ValueError, AttributeError, IndexError) as error:  # 4.7.1: a bad record never fails an open
            logger.warning(f"Camera {self.camera_id}: the restore record could not be used ({type(error).__name__}); "
                           f"it is dropped")
            self.before, self.names, self._set = dict(state), set(), {}
            self._take_record({}, kept, state, steps or {}, ranges or {})  # the kept names are memory of this process
        if kept:
            self._keeper.kept_before = None  # a later open of this process uses the record and its value match
        self._save()

    def _take_record(self, record: dict, kept: dict, state: ControlState, steps: dict, ranges: dict) -> None:
        # An earlier open got no restore (4.7) [NYT6]: a control whose read holds the value of `set` or of `ask` (with
        # auto off within one step [Z7F3]: a camera can round at a new open) takes its "before" value from the record;
        # the record drops each other control, and a "before" value outside the range of the camera (4.7.1). A name of
        # `kept` (the reopen of this process) takes "before" from it with no value match [8KWZ 37]. A control that
        # matches stores its current read as `set`, so that each saved record is valid.
        for name in dict.fromkeys([*record.get("names", ()), *kept]):
            got = state.get(name)
            if name in kept:
                before, matched = kept[name], True
            else:
                before = record.get("before", {}).get(name)
                step = max(steps.get(name) or 0, 0)
                matched = got is not None and any(_holds(got, record.get(part, {}).get(name), step)
                                                  for part in ("set", "ask"))
            low_high = ranges.get(name)
            if (before is None or got is None or not before[1] and before[2] is not None and low_high is not None
                    and not low_high[0] <= before[2] <= low_high[1]):
                continue
            if matched:
                self.before[name] = ControlValue(*before)
                self.names.add(name)
                self._set[name] = [got.auto, got.value]

    def changed(self, changes: dict) -> None:
        """Before the set (4.7): the record holds the names and the resolved ask (never a null value) [8KWZ 23]. The
        source resolves each None value from its one read just before this call (windows-capture.md 11.5.3 item 5). A
        None value that comes here raises before the write: the camera must not get a value that the record does not
        hold, and an earlier read can be more than one step from the value of the write."""
        unknown = [name for name, setting in changes.items() if setting.value is None]
        if unknown:
            raise CaptureFailure("set controls", f"no value is known for the ask of {', '.join(unknown)}",
                                 code="control-failed")
        asked = {name: [setting.auto, setting.value] for name, setting in changes.items()}
        self._asking = set(asked)
        if all(name in self.names and self._ask.get(name, self._set.get(name)) == value for name, value in asked.items()):
            return
        self.names.update(asked)
        self._ask.update(asked)
        self._save()

    def after_set(self, state: ControlState) -> None:
        """The read-back after a set: the value that the camera took is "set last", and the ask of that set goes (the ask
        of an earlier set that failed stays: unix-capture.md 4.7). The record is written again only when the read-back
        differs from the ask (or from "set last" with no ask): an equal record matches the next open as well (11.5.3
        item 5)."""
        took = {name: [state[name].auto, state[name].value] for name in self.names if name in state}
        moved = any((self._ask.get(name) if name in self._asking and name in self._ask else self._set.get(name)) != value
                    for name, value in took.items())
        self._set.update(took)
        for name in self._asking & set(took):
            self._ask.pop(name, None)
        self._asking = set()
        if moved:
            self._save()

    def _save(self) -> None:
        if self._keeper is None or self.before is None:
            return
        before = {name: [value.present, value.auto, value.value] for name, value in self.before.items()
                  if name in self.names}
        self._keeper.set_restore_record(dict(
            before=before, names=sorted(self.names), set={n: v for n, v in self._set.items() if n in self.names},
            ask={n: v for n, v in self._ask.items() if n in self.names}) if self.names else {})

    def restore(self, set_controls, keep: tuple = ()) -> None:
        """`set_controls(changes) -> ControlState` sets the changes and reads the controls back. `keep`: names that a
        reopen keeps (windows-capture.md 11.5.3 item 6): no set for them; their "before" state goes to
        `keeper.kept_before` for the next open of this process, and a restore with no failure keeps only their part
        of the record [8KWZ 37]."""
        if os.environ.get(RESTORE_SETTING) == "0" or not self.before:
            return
        if self._keeper is None:
            keep = ()  # no keeper: no camera process of the app, so no reopen; restore each name
        kept = sorted(self.names & set(keep))
        if kept:
            self._keeper.kept_before = {name: [self.before[name].present, self.before[name].auto, self.before[name].value]
                                        for name in kept if name in self.before}
        failed = 0
        order = sorted(self.names - set(keep),
                       key=lambda n: (RESTORE_ORDER.index(n) if n in RESTORE_ORDER else len(RESTORE_ORDER), n))
        for name in order:
            before = self.before.get(name)
            if before is None or not before.present:
                continue
            try:
                got = set_controls({name: ControlSetting(auto=before.auto, value=before.value)}).get(name)
                problem = None if got is not None and got.auto == before.auto and (
                    before.auto or got.value == before.value) else f"it read back {got}"
            except CaptureFailure as failure:
                if failure.hung:
                    raise
                problem = failure.reason
            if problem is not None:
                failed += 1
                logger.warning(f"Camera {self.camera_id}: the restore of {name} at the close failed: {problem}")
        self.ok, self.failed = failed == 0, failed
        if self.ok:  # the camera holds its own values again, except the kept names
            self.names = set(kept)
            self._save()

    def fill(self, diagnostics: dict) -> None:
        diagnostics.update(restore_ok=self.ok, restore_failed=self.failed)
        for name, value in (self.before or {}).items():
            if name in CONTROL_NAMES:
                diagnostics.update({f"{name}_before": value.value, f"{name}_before_auto": value.auto})


class FrameLog:
    """D-2 and D-3 of the frames of one open: `frame_log` (the last 64 rows), the sample-minus-arrival
    percentiles of the last 256 differences, and `later_than_arrival`. The percentiles run only in `fill`."""

    def __init__(self, period_ns: int | None = None):
        self.rows = deque(maxlen=FRAME_LOG_ROWS)
        self.differences = deque(maxlen=DIFFERENCES_KEPT)
        self.later_than_arrival = 0
        self.period_ns, self.last_arrival_ns, self.long_intervals = period_ns, None, 0  # D-3: over 1.5 periods

    def add(self, source_frame_number: int, sequence: int | None, raw_ts_ns: int | None, arrival_ns: int,
            bytesused: int) -> None:
        self.rows.append([source_frame_number, sequence, raw_ts_ns, arrival_ns, bytesused])
        if self.period_ns and self.last_arrival_ns is not None:
            self.long_intervals += arrival_ns - self.last_arrival_ns > 1.5 * self.period_ns
        self.last_arrival_ns = arrival_ns
        if raw_ts_ns is not None:
            self.differences.append(raw_ts_ns - arrival_ns)
            self.later_than_arrival += raw_ts_ns > arrival_ns

    def fill(self, diagnostics: dict) -> None:
        diagnostics["frame_log"] = [list(row) for row in list(self.rows)]
        diagnostics["later_than_arrival"] = self.later_than_arrival
        if self.period_ns:
            diagnostics["long_intervals"] = self.long_intervals
        values = sorted(self.differences)
        for p in (5, 50, 95):
            diagnostics[f"sample_minus_arrival_p{p}_ms"] = (
                values[min(len(values) - 1, len(values) * p // 100)] / 1e6 if values else None)
