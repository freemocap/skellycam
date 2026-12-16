"""The pure rules of focus and gain of the camera loop (specs/windows-capture.md 11.5, ADR-8ZPD). No state."""
import logging

from skellycam.core.camera.capture.source import ControlSetting
from skellycam.core.camera.config.camera_config import CameraConfig

logger = logging.getLogger(__name__)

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


def far(got, wanted: int, control_range: tuple | None) -> bool:
    """11.5.2 item 1: the read is more than one step from the wanted value (step 0 when not known)."""
    step = control_range[2] if control_range is not None and control_range[2] and control_range[2] > 0 else 0
    return got.value is None or abs(got.value - wanted) > step


def clamped(camera_id: str, name: str, asked: int, control_range: tuple | None) -> tuple[int, list]:
    """11.5.4 [AP5N 15]: a value outside the range or off its grid goes to the nearest value of the grid, with one
    log line and the item `control_value_clamped`; no HTTP 422."""
    value = grid_value(asked, control_range)
    if value == asked:
        return value, []
    low, high, step = control_range[:3]
    where = (f"is outside the range {low} to {high}" if not low <= asked <= high
             else f"is not a step of the range {low} to {high} (step {step})")
    text = f"Camera {camera_id}: {name} {asked} {where}. SkellyCam set {value}."
    logger.warning(text)
    return value, [dict(kind="control_value_clamped", camera_ids=[camera_id], control=name, text=text)]


def no_control_text(camera_id: str, name: str) -> str:
    return f"Camera {camera_id} has no {name} control. SkellyCam does not set its {name}."


def no_auto_focus_text(camera_id: str) -> str:
    return f"Camera {camera_id} does not support auto focus. SkellyCam does not set it."


def control_failed_text(camera_id: str, name: str, setting: ControlSetting, reason: str) -> str:
    """The text of `control_change_failed` of a focus or gain write at an open (11.5.2 item 6, 11.5.4, 11.5.5)."""
    if name == "focus" and setting.auto:
        return f"Camera {camera_id}: auto focus could not be turned on: {reason}."
    if name == "focus":
        return f"Camera {camera_id}: the focus could not be fixed: {reason}. Auto focus can still be on."
    return f"Camera {camera_id}: the gain could not be set: {reason}."


def kept_focus_gain(requested: CameraConfig, current: CameraConfig) -> CameraConfig:
    """11.5.4 [8KWZ 25]: a request with None keeps the current focus and gain; a camera in `AUTO` keeps its held gain
    (11.5.5)."""
    update = {}
    if requested.focus is None:
        update["focus"] = current.focus
    if requested.gain is None or requested.exposure_mode == "AUTO":
        update["gain"] = current.gain
    return requested.model_copy(update=update) if update else requested
