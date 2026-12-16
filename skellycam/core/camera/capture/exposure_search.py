"""The exposure search of specs/camera-requests.md 1.3: the values, the frame feed, the choice and the flag
`add_light`; with a gain range, the gain floor and the gain walk of 1.3d. Pure: no camera and no clock. The shared loop gives it each frame and each set result, and it does
each set that `pending` names on the control thread (1.3 "Who does what").

For the loop (1.3d [8KWZ]): `pending` is an int (an exposure set, as before) or a dict (a gain set). The control thread
applies a dict set in one call, the exposure first and then the gain, and reads back both. The loop compares only the
keys that it sent: a read-back with more keys is not a failure. `take_pending` must always get `now`, because the
first set starts the limit of 20 s and the first set of phase 2 starts the limit of 5 s.
"""
import logging
import math
from collections.abc import Callable

from skellycam.core.camera.capture import rate_check

logger = logging.getLogger(__name__)

VALUES = tuple(range(-12, -4))  # 1.3 item 1 [E6]: -12 to -5, in that order; -4 gives about 16 fps (ADR-JMS0 H)
SETTLE_FRAMES = 10  # 1.3 item 2.2 [Q4]: the 10th delivered frame after the set returned
RATE_FRAMES = 30  # 1.3 item 2.4 [Q4]: from the 10th to the 40th delivered frame
TARGET_BRIGHTNESS = 127.5  # 1.3 item 4: half of 255
OFFSET = -1  # 1.3 item 4 [E6]: one step darker than the nearest value
ADD_LIGHT_BELOW = 64.0  # 1.3 item 5 [Q6]: a starting value; T-REQ-25 sets it
LIMIT_NS = 20_000_000_000  # 1.3 item 6 [A2]: from the first set
BORDERLINE = 0.10  # 1.3 item 2.7 [Q522, NYT6]: a miss not more than 10 % below the mode rate is measured again once
GAIN_TARGET = TARGET_BRIGHTNESS  # 1.3d item 3: a starting value; T-CAP-288 confirms it
GAIN_CAP_SHARE = 0.5  # 1.3d item 3 [AP5N 5]: the walk stops at half of the gain range; T-CAP-288 sets it
GAIN_STEPS = 8  # 1.3d item 3: the walk has up to 8 values
GAIN_LIMIT_NS = 5_000_000_000  # 1.3d item 7: phase 2 has 5 s from its first set


def search_values(exposure_range: tuple | None) -> tuple:
    """1.3 item 1: the values of VALUES in the range (min, max, step), on its step grid; with no range, each value."""
    low, high, step = exposure_range or (VALUES[0], VALUES[-1], 1)
    step = step if step and step > 0 else 1
    return tuple(value for value in VALUES if low <= value <= high and (value - low) % step == 0)


def gain_walk(gain_range: tuple) -> tuple:
    """1.3d item 3: the cap is gain_min + GAIN_CAP_SHARE x (gain_max - gain_min), down to the step grid; the values
    are gain_min + k x (cap - gain_min) / 8 for k = 1 to 8, each at the nearest grid value (a half goes up), with no
    repeat, in rising order. The last value is the cap."""
    low, high, step = gain_range
    step = step if step and step > 0 else 1
    cap = low + math.floor(GAIN_CAP_SHARE * (high - low) / step) * step
    return tuple(sorted({low + math.floor(k * (cap - low) / GAIN_STEPS / step + 0.5) * step
                         for k in range(1, GAIN_STEPS + 1)}))


def early_deadline_ns(t_a: int, mode_rate: float, frames: int = RATE_FRAMES) -> int:
    """1.3 item 2.6 [A1]: frame s_a + 30 cannot arrive in time after t_a + 30 / (0.97 x r); 60 for a repeat (2.7)."""
    return t_a + round(frames / ((1 - rate_check.LIMIT) * mode_rate) * 1e9)


def choose(trials: list[dict]) -> tuple[int | None, bool, str | None]:
    """1.3 items 4 to 6: (chosen value, add_light, reason). The nearest kept value to 127.5, then one step darker
    when that value also kept the rate and is in the range [Q5]. No kept value: the reason `no-value-kept-rate`."""
    kept = {trial["value"]: trial for trial in trials if trial["kept_rate"]}
    if not kept:
        return None, False, "no-value-kept-rate"
    nearest = min(kept.values(), key=lambda trial: abs(trial["brightness"] - TARGET_BRIGHTNESS))["value"]
    chosen = nearest + OFFSET if nearest + OFFSET in kept and nearest + OFFSET >= VALUES[0] else nearest
    return chosen, kept[max(kept)]["brightness"] < ADD_LIGHT_BELOW, None


class ExposureSearch:
    """One search on the open stream. `pending` is the value to set next (None while a set runs or after the end);
    `result` is None until the end, then the `exposure_search` object of 1.5 without `count`."""

    def __init__(self, mode_rate: float, start_ns: int | None = None, exposure_range: tuple | None = None,
                 rate_verdict: bool = True, gain_range: tuple | None = None, gain_before: int | None = None):
        """`start_ns`: the time of the first set; None: the first `take_pending(now_ns)` sets it (1.3 item 6).
        `exposure_range`: (min, max, step) of the camera, as `exposure_range()` of each source gives it; the search
        tries only the values in it, on its step grid (1.3 item 1). With no range, a value that the camera cannot set
        is skipped (1.3 item 6). `rate_verdict`: false on a source that does not count delivered frames: each value
        keeps the rate, none is measured again, and `add_light` is false (1.3c). `gain_range`: (min, max, step) of
        a camera with a gain control (1.3d), else None: the search of 1.3 with no change [8KWZ 18]. `gain_before`: the
        gain of the read just before the floor; a failed search sets it again (1.3d item 8). A camera has no gain
        control when its range is not valid (maximum below minimum, or step 0 or less), when `gain_before` is None,
        and on a source with no rate verdict (1.3d item 12) [8KWZ]."""
        valid = gain_range is not None and gain_range[1] >= gain_range[0] and (gain_range[2] or 0) > 0
        gain_range = gain_range if valid and gain_before is not None and rate_verdict else None
        self.mode_rate = mode_rate
        self.rate_verdict = rate_verdict
        # windows-capture.md 10.7: called with (value, s_a, measured, end_ns) for the window that decides a value
        self.on_decided: Callable[[int, int, float, int | None], None] | None = None
        self.limit_ns = None if start_ns is None else start_ns + LIMIT_NS
        self.strict = exposure_range is not None
        low, high, _ = exposure_range or (VALUES[0], VALUES[-1], 1)
        self.values = search_values(exposure_range)
        self.skipped: list[int] = []  # values that the camera could not set, with no range (1.3 item 6) [GEH0]
        self.trials: list[dict] = []
        self.pending: int | None = self.values[0] if self.values else None
        self.result: dict | None = None
        self.detail: str | None = None  # the reason text of a failure (1.5)
        self._value: int | None = None
        self._returned_ns: int | None = None
        self._first: int | None = None
        self._a: tuple[int, int, float] | None = None  # (s_a, t_a, brightness of the 10th frame)
        self._deadline: int | None = None
        self._last: tuple[int, int] | None = None
        self._frames = RATE_FRAMES  # the intervals of the window from frame a: 60 for a repeat (1.3 item 2.7)
        self._first_fps: float | None = None  # the rate of the first window of a repeated value (1.3 item 2.7)
        self.gain_range, self.gain_before = gain_range, gain_before
        self.gain_floor = False  # the set of gain_min returned with no error (1.3d item 1)
        self.gain_trials: list[dict] = []
        self.gain_reason: str | None = None
        self.gain_detail: str | None = None  # the detail of the warning `gain_search_failed` (1.5)
        self.gain_limit_ns: int | None = None
        self._walk: tuple | None = None  # the values of phase 2 while it runs (1.3d item 3)
        self._chosen: int | None = None  # the result of phase 1, its `add_light` and its brightness `b_e`
        self._add_light = False
        self._b_e: float | None = None
        if self.values and gain_range is not None:
            self.pending = {"gain": gain_range[0]}  # 1.3d item 1: the gain floor before the first exposure value
        if not self.values:
            self.fail("no-value-in-range", f"no exposure from {VALUES[0]} to {VALUES[-1]} is in the range of the "
                                           f"camera ({low} to {high})")

    @property
    def wake_ns(self) -> int | None:
        """The latest time for the next decision with no frame: the early deadline, or the limit of 20 s."""
        times = [t for t in (self._deadline, self.limit_ns, self.gain_limit_ns) if t is not None]
        return min(times) if times else None

    def set_done(self, value: int | dict, returned_ns: int, error: str | None = None,
                 readback: int | dict | None = None) -> None:
        """The set of `value` returned at `returned_ns`, with an error text, or with its read-back value. A dict is a
        set that holds the gain (1.3d), and its read-back is a dict of the same controls."""
        if self.result is not None:
            return
        if isinstance(value, dict):
            self._gain_set_done(value, returned_ns, error, readback)
            return
        refused = error is not None or (readback is not None and readback != value)
        if refused and not self.strict:  # [GEH0, supervisor]: with no range, a value the camera cannot set is skipped
            logger.info(f"The exposure search skips {value}: not supported by the camera "
                        f"({error if error is not None else f'read back as {readback}'})")
            self.skipped.append(value)
            self._next(value)
        elif error is not None:
            self.fail("set-failed", f"the camera refused exposure {value} ({error})")
        elif readback is not None and readback != value:
            self.fail("readback-differs", f"exposure {value} read back as {readback}")
        else:
            self._value, self._returned_ns, self._first, self._a, self._deadline = value, returned_ns, None, None, None
            self._frames, self._first_fps = RATE_FRAMES, None

    def frame(self, sfn: int, arrival_ns: int, brightness: Callable[[], float | None]) -> None:
        """A taken frame: its `source_frame_number`, its arrival and a call that gives the mean of its image, or None
        for a frame with error flags or that does not decode: the next frame then measures (1.3 item 2.3)."""
        if self.result is not None or self._returned_ns is None or arrival_ns <= self._returned_ns:
            return
        self._last = (sfn, arrival_ns)
        if self._first is None:
            self._first = sfn
        if self._walk is not None:  # 1.3d item 3: the brightness of the 10th frame, and no rate window
            mean = brightness() if sfn >= self._first + SETTLE_FRAMES - 1 else None
            if mean is not None:
                self._gain_trial(float(mean))
            return
        if self._a is None:
            mean = brightness() if sfn >= self._first + SETTLE_FRAMES - 1 else None
            if mean is not None:
                self._a = (sfn, arrival_ns, float(mean))
                self._deadline = early_deadline_ns(arrival_ns, self.mode_rate)
            return
        if sfn >= self._a[0] + self._frames:
            self._trial(rate_check.measured_rate(self._a[0], self._a[1], sfn, arrival_ns))
        elif arrival_ns > self._deadline:  # a later frame came after the deadline: frame s_a + 30 (60) was late
            self._trial(rate_check.measured_rate(self._a[0], self._a[1], sfn, arrival_ns), early=True)

    def no_frame(self, now_ns: int) -> None:
        """No frame came by `now_ns` (the loop waited until `wake_ns`)."""
        if self.result is None and self._returned_ns is not None and self._a is not None and now_ns >= self._deadline:
            sfn = self._last[0] if self._last is not None else self._a[0]
            self._trial(rate_check.measured_rate(self._a[0], self._a[1], sfn, now_ns), early=True, end_ns=now_ns)
        self.tick(now_ns)

    def tick(self, now_ns: int) -> None:
        if self.result is None and self.limit_ns is not None and now_ns >= self.limit_ns:
            self.fail("timed-out", "it took more than 20 s")
        if self.result is None and self.gain_limit_ns is not None and now_ns >= self.gain_limit_ns:
            self._gain_failed("timed-out", f"it took more than {GAIN_LIMIT_NS / 1e9:g} s")

    def cancel(self, reason: str = "camera-closed") -> None:
        """The group closed the camera, or it was unselected: no warning, and the search sets nothing (1.9). A camera
        that failed or died gives its failure code as the reason [GEH0]."""
        if self.result is None:
            self.fail(reason, None)

    def _trial(self, measured: float, early: bool = False, end_ns: int | None = None) -> None:
        if not self.rate_verdict:  # 1.3c: the rate is logged, and it decides nothing
            logger.info(f"The exposure search measures {self._value}: {measured:.2f} fps at {self.mode_rate:g} fps; "
                        f"no rate verdict on this source")
            kept = True
        else:
            kept = not early and not rate_check.is_slow(measured, self.mode_rate)
        if not kept and self._first_fps is None and measured >= (1 - BORDERLINE) * self.mode_rate:
            # 1.3 item 2.7 [NYT6]: the window grows to 60 intervals from frame a; its whole rate decides
            self._first_fps, self._frames = measured, 2 * RATE_FRAMES
            logger.info(f"The exposure search measures {self._value} again: {measured:.2f} fps at "
                        f"{self.mode_rate:g} fps")
            self._deadline = early_deadline_ns(self._a[1], self.mode_rate, self._frames)
            return
        if self.on_decided is not None:
            self.on_decided(self._value, self._a[0], measured, end_ns)
        self.trials.append(dict(value=self._value, brightness=self._a[2], measured_fps=measured, kept_rate=kept,
                                first_fps=self._first_fps))
        self._next(self._value)

    def _next(self, value: int) -> None:
        """The next value after `value`, or the choice after the last value."""
        index = self.values.index(value) + 1
        self._returned_ns, self._a, self._deadline = None, None, None
        if index < len(self.values):
            self.pending = self.values[index]
            return
        if not self.trials:  # no value could be set (with no range)
            self.fail("no-value-in-range", f"no exposure from {VALUES[0]} to {VALUES[-1]} could be set on the camera")
            return
        chosen, add_light, reason = choose(self.trials)
        tried = [trial["value"] for trial in self.trials]
        if reason is not None:
            self.fail(reason, f"no exposure from {tried[0]} to {tried[-1]} keeps {self.mode_rate:g} fps")
            return
        self._chosen, self._add_light = chosen, add_light and self.rate_verdict
        if self.gain_floor and self._add_light:  # 1.3d item 3: `walk_gain` is the condition of `add_light` [AP5N 11]
            self._b_e = next(trial["brightness"] for trial in self.trials if trial["value"] == chosen)
            self._walk, self.limit_ns = gain_walk(self.gain_range), None  # phase 2 has its own limit (item 7)
            self.pending = {"exposure": chosen, "gain": self._walk[0]}
            return
        self._done(self.gain_range[0] if self.gain_floor else None, self._add_light)

    def _done(self, gain: int | None, add_light: bool) -> None:
        self._walk, self._returned_ns = None, None
        self.result = dict(state="done", chosen=self._chosen, add_light=add_light, reason=None, trials=self.trials,
                           skipped=self.skipped, gain=gain, gain_trials=self.gain_trials, gain_reason=self.gain_reason)

    def _gain_set_done(self, value: dict, returned_ns: int, error: str | None, readback: dict | None) -> None:
        """1.3d items 1, 3 and 8: the set of the gain floor, or a set of phase 2 (the chosen exposure and a gain)."""
        differs = [name for name in value if readback is not None and readback.get(name) != value[name]]
        if error is not None:
            controls = " and ".join(f"{name} {setting}" for name, setting in value.items())
            self._gain_failed("set-failed", f"the camera refused the set of {controls} ({error})")
        elif differs:
            name = "gain" if "gain" in differs else differs[0]
            self._gain_failed("readback-differs", f"{name} {value[name]} read back as {readback.get(name)}")
        elif self._walk is None:
            self.gain_floor, self.pending = True, self.values[0]
        else:
            self._value, self._returned_ns, self._first = value["gain"], returned_ns, None

    def _gain_trial(self, brightness: float) -> None:
        """1.3d item 3: stop at the first value at GAIN_TARGET or more, and take it or the value before it, whichever
        is nearer to GAIN_TARGET (the lower gain on a tie); with no such value, the cap."""
        self.gain_trials.append(dict(gain=self._value, brightness=brightness))
        self._returned_ns = None
        if brightness >= GAIN_TARGET:
            before = self.gain_trials[-2] if len(self.gain_trials) > 1 else dict(gain=self.gain_range[0],
                                                                                  brightness=self._b_e)
            nearer = abs(before["brightness"] - GAIN_TARGET) <= abs(brightness - GAIN_TARGET)
            pick = before if nearer else self.gain_trials[-1]
        elif len(self.gain_trials) < len(self._walk):
            self.pending = {"exposure": self._chosen, "gain": self._walk[len(self.gain_trials)]}
            return
        else:
            pick = self.gain_trials[-1]
        self._done(pick["gain"], pick["brightness"] < ADD_LIGHT_BELOW)  # 1.3d item 6

    def _gain_failed(self, reason: str, detail: str) -> None:
        """1.3d item 8: a failed floor goes on as a camera with no gain control; a failed phase 2 keeps the exposure
        of phase 1 with gain_min (and `add_light` of phase 1)."""
        self.gain_reason, self.gain_detail = reason, detail
        if self._walk is None:
            self.pending = self.values[0]
        else:
            self._done(self.gain_range[0], self._add_light)

    def fail(self, reason: str, detail: str | None) -> None:
        self.pending, self.detail = None, detail
        self.result = dict(state="failed", chosen=None, add_light=False, reason=reason, trials=self.trials,
                           skipped=self.skipped, gain=None, gain_trials=self.gain_trials, gain_reason=self.gain_reason)

    def take_pending(self, now_ns: int | None = None) -> int | dict | None:
        """The value to set now: an exposure value, or a dict of the controls of a gain set (1.3d). The first set
        taken with `now_ns` starts the limit of 20 s (1.3 item 6); the first set of phase 2 starts its limit of 5 s
        (1.3d item 7)."""
        value, self.pending = self.pending, None
        if value is not None and now_ns is not None:
            if self._walk is not None and self.gain_limit_ns is None:
                self.gain_limit_ns = now_ns + GAIN_LIMIT_NS
            elif self._walk is None and self.limit_ns is None:
                self.limit_ns = now_ns + LIMIT_NS
        return value

    def final_set(self, held_exposure: int) -> int | dict:
        """The last set of the search after its end (1.3 items 6 and 8, 1.3d items 5 and 8): the result, or the held
        exposure after a failure. After a set of the gain floor, one call that also holds the chosen gain (done, with
        the floor held), or gain_before (failed, or a failed floor), so that the camera is not left at the floor or at
        the gain of a failed set [8KWZ]."""
        done = self.result["state"] == "done"
        exposure = self.result["chosen"] if done else held_exposure
        if self.gain_range is None or not self.values:  # no set of the gain floor
            return exposure
        return {"exposure": exposure, "gain": self.result["gain"] if done and self.gain_floor else self.gain_before}

    def final_gain_readback(self, gain: int) -> None:
        """1.3d item 5 [8KWZ 32]: the last set read back the chosen exposure but another gain. The exposure result
        stays; the result holds the gain of the read-back."""
        self.gain_detail = f"gain {self.result['gain']} read back as {gain}"
        self.result.update(gain=gain, gain_reason="readback-differs")


def add_light_text(camera_id: str, mode_rate: float, trials: list[dict]) -> str:
    """The text of the warning `add_light` (1.5) [A11]."""
    brightest = max((trial for trial in trials if trial["kept_rate"]), key=lambda trial: trial["value"])
    return (f"Camera {camera_id}: add light. At {mode_rate:g} fps the brightest exposure that keeps the rate is "
            f"{brightest['value']}, and the image is too dark (mean {brightest['brightness']:.0f} of 255).")


def gain_failed_text(camera_id: str, detail: str, gain: int) -> str:
    """The text of the warning `gain_search_failed` (1.5) [8KWZ 21]. `gain`: the gain that the camera has now."""
    return f"Camera {camera_id}: the gain search failed: {detail}. The gain is {gain}."


def failed_text(camera_id: str, detail: str, held: int) -> str:
    """The text of the warning `exposure_search_failed` (1.5) [A11]."""
    return f"Camera {camera_id}: the exposure search failed: {detail}. The exposure is {held} again."


def controls_text(value: int | dict) -> str:
    """The controls of a set of the search for a text of 1.5: `exposure -9` or `exposure -9 and gain 0` (1.3d)."""
    if isinstance(value, dict):
        return " and ".join(f"{name} {setting}" for name, setting in value.items())
    return f"exposure {value}"


def brightness(payload: bytes, image, flags: int) -> float | None:
    """1.3 item 2.3: the mean of all pixels of the decoded image (`np.mean`, all channels), as sfn26. The bytes
    that passed the JPEG check; None for a frame with error flags or that does not decode [GEH0]."""
    # Imported in the call: the other users of this module (camera_group, certify) need no decoder.
    import numpy as np

    from skellycam.core.camera.capture.decode import decode_jpeg
    from skellycam.core.ipc.frame_ring import ERROR_FLAGS

    if flags & ERROR_FLAGS:
        return None
    if image is None:
        image = decode_jpeg(payload)
    return float(np.mean(image)) if image is not None else None
