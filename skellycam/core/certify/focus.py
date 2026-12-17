"""The auto focus step of a certify run (specs/certify.md 5.4.1): its steps, its waits and its notice rule.

Each function takes the `Session` of `session.py` as its first argument. `session.py` imports this module in the
function that calls it, because this module imports `Stopped`, `row` and `NO_WATCH` from `session.py`.
"""

import asyncio
import logging
import time

import cv2
import numpy as np

from skellycam.core.camera.capture.camera_loop import grid_value
from skellycam.core.certify import catalog
from skellycam.core.certify.session import NO_WATCH, Stopped, row

logger = logging.getLogger(__name__)

# 5.4.1, the auto focus step [C8GP 7, 8]; not calibrated
FOCUS_FRAMES, FOCUS_MOST_FRAMES, FOCUS_SKIP_FRAMES = 30, 90, 60  # a measure: 30 frames that decode of at most 90
FOCUS_WAIT_S = 5.0  # each frame wait
FOCUS_READ_WAIT_S = 2.2  # after step 1: the control thread reads the controls each second (cap 11.4)
FOCUS_APPLY_LIMIT_S = 35.0  # the product gives up on an apply after 30 s (PARENT_WAIT_LIMIT_S)
CONTROL_READ_S = 1.1  # one periodic control read (cap 11.4), as `settings_step`


def gray_eighth(payload) -> np.ndarray | None:
    """The gray frame at 1/8 size (4.6, the measure of T-CAP-77), or None when it does not decode."""
    if payload is None:
        return None
    return cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_8)


def four_digits(value):
    """C 5.8 rule 6: 4 significant digits."""
    return None if value is None else float(f"{value:.4g}")


def focus_read_true(sharpness_auto, sharpness_off, sharpness_auto_again):
    """5.4.1 [U Q1422; C8GP 9]: True when the sharpness with auto focus off is at least `SHARPNESS_RATIO_MIN` times
    the sharpness with auto focus on; None when the sharpness with auto focus on again is not known or below that."""
    floor = catalog.SHARPNESS_RATIO_MIN * sharpness_auto
    if sharpness_auto_again is None or sharpness_auto_again < floor:
        return None
    return sharpness_off >= floor


async def focus_step(session):
    """5.4.1: one camera at a time, the first unit of each model, each Kiyo Pro last."""
    last = tuple(u.label for u in session.units if catalog.kiyo_pro(u.device))
    for label in catalog.focus_order([u.label for u in session.units], last):
        unit = next(u for u in session.units if u.label == label)
        names = catalog.camera_names(unit.label, unit.base, session.level, session.unix)["focus"]
        if names and unit in session.live:  # a camera that never got `ready`: its rows are filled (`prior`)
            await focus_camera(session, unit, *names)


def kill_set(session) -> bool:
    flag = getattr(session.manager, "global_kill_flag", None)
    return bool(getattr(flag, "value", False))


def focus_status(session, unit) -> dict:
    return (session.status(unit).get("controls") or {}).get("focus") or {}


def step_scan(session, unit, running):
    """After each step: the camera under test with its running check, each other live camera with its first check
    with no result (`live-at-close`)."""
    session.scan([unit], running=lambda u: running)
    session.scan([u for u in session.live if u is not unit])


async def next_frames(session, unit, usable, most, limit_s=FOCUS_WAIT_S) -> list:
    """The next frames of the ring of the camera (4.4), up to `usable` frames that decode out of at most `most`
    frames, in at most `limit_s`: the gray frames at 1/8 size."""
    watch = session.watches.get(unit.label, NO_WATCH)
    tap, images, seen = [], [], 0
    if watch is NO_WATCH:
        await asyncio.sleep(limit_s)
        return images
    watch.taps.append(tap)
    try:
        deadline = time.monotonic() + limit_s
        while len(images) < usable and seen < most and time.monotonic() < deadline:
            while tap and len(images) < usable and seen < most:
                seen += 1
                image = gray_eighth(tap.pop(0))
                if image is not None:
                    images.append(image)
            await asyncio.sleep(0.005)
    finally:
        watch.taps.remove(tap)
    return images


async def measure(session, unit) -> tuple:
    """(sharpness, luma) of the next 30 frames that decode (the measure of T-CAP-77), or (None, None)."""
    images = await next_frames(session, unit, FOCUS_FRAMES, FOCUS_MOST_FRAMES)
    if len(images) < FOCUS_FRAMES:
        return None, None
    sharpness = sum(cv2.Laplacian(image, cv2.CV_64F).var() for image in images) / len(images)
    return float(sharpness), float(sum(image.mean() for image in images) / len(images))


async def focus_apply(session, unit, value) -> bool:
    """One live change of focus through the product (the slider, or the button "Auto"). False when the apply did
    not end in 35 s; it is not cancelled (5.4.1, the waits)."""
    group = session.group()
    task = asyncio.ensure_future(session.manager.create_or_update_camera_group(
        {unit.camera_id: group.configs[unit.camera_id].model_copy(update=dict(focus=value))}))
    ended, _ = await asyncio.wait({task}, timeout=FOCUS_APPLY_LIMIT_S)
    if not ended:
        session.applies.append(task)
        return False
    if task.exception() is not None:  # the status and the scan tell what the camera did
        logger.warning(f"certify: the focus change of {unit.label} failed: {task.exception()!r}")
    return True


async def focus_camera(session, unit, af, autofocus):
    label, module = unit.label, unit.module

    def both(reason, **numbers):  # a `not-run` before the write: `done` rows with no `begin`
        session.done(row(af, "not-run", reason, module))
        session.done(row(autofocus, "not-run", reason, module, **numbers))

    def prior_row():  # the camera left or wedged: no row here. `_fill` gives each check with no result the reason
        return None   # of the `prior` fact, and `_not_reached` folds them into one row [ADR-0Z6Q item 11; 6NQA 6]

    session.scan([unit])
    if session.gone(unit) or session.status(unit).get("state") not in ("ready", "too_slow"):
        return prior_row()  # wedged: `prior-failure`; left or not ready: `prior-check-failed`
    if session.focus_stopped:
        return both("focus-step-stopped")
    focus = focus_status(session, unit)
    before_auto = (session.before.get(label, {}).get("focus") or {}).get("auto")
    if not focus.get("present"):
        return both("control-absent")
    # 3.8 item 5: a camera known to have no auto focus, also on a source that does not set focus; no range is not
    # known (min and max null), so it falls to the rows below
    if focus.get("auto_supported") is False or (focus.get("min") is not None and focus.get("min") == focus.get("max")):
        return both("no-auto-focus")
    if focus.get("settable") is not True:
        return both("focus-not-settable")
    if focus.get("auto_supported") is not True or focus.get("min") == focus.get("max"):
        return both("no-auto-focus")
    if focus.get("auto") is not True or before_auto is False:
        return both("auto-off-as-found")
    if before_auto is None:
        return both("focus-before-unknown")
    # step 1: measure A, auto focus on
    sharpness_auto, luma_mean = await measure(session, unit)
    step_scan(session, unit, af)
    if session.gone(unit):
        session.focus_stopped = True
        return prior_row()
    measured = dict(sharpness_auto=four_digits(sharpness_auto), luma_mean=four_digits(luma_mean))
    if sharpness_auto is None:
        return both("no-frame")
    for reason, low in (("too-dark", luma_mean < catalog.DARK_LUMA), ("too-bright", luma_mean > catalog.BRIGHT_LUMA),
                        ("too-little-detail", sharpness_auto < catalog.SHARPNESS_FLOOR)):
        if low:
            return both(reason, **measured)
    # step 2: the write
    await asyncio.to_thread(time.sleep, FOCUS_READ_WAIT_S)
    step_scan(session, unit, af)
    if session.gone(unit):
        session.focus_stopped = True
        return prior_row()
    focus = focus_status(session, unit)
    if focus.get("value") is None:
        return both("no-focus-value", **measured)
    control_range = tuple(focus.get(k) for k in ("min", "max", "step", "default", "auto_supported"))
    focus_value = grid_value(focus["value"], control_range if None not in control_range[:3] else None)
    session.begin(af)  # a refusal raises `Stopped`: no write
    session.windowed.add(label)
    if not await focus_apply(session, unit, focus["value"]):
        session.done(row(af, "fail", "timed-out", module, focus_value=focus_value))
        session.unanswered.add(label)
        session.focus_stopped = True
        return prior_row()
    step_scan(session, unit, af)
    if session.gone(unit):
        session.focus_stopped = True
        if session.left.get(label) == "open-failed":
            session.unanswered.add(label)
        return prior_row()
    focus = focus_status(session, unit)
    passed = refused = False
    if focus.get("auto") is False and focus.get("value") == focus_value:
        session.done(row(af, "pass", None, module, focus_value=focus_value))
        try:
            session.begin(autofocus)
            passed = True
        except Stopped:
            refused = True
    else:
        session.done(row(af, "fail", "auto-not-off" if focus.get("auto") else "readback-differs", module,
                         focus_value=focus_value, readback_auto=focus.get("auto"), readback_value=focus.get("value")))
        session.focus_stopped = True
    sharpness_off = error = None
    if passed:  # steps 3 and 4: settle, then measure B (a stop cause waits for their end)
        try:
            await next_frames(session, unit, FOCUS_FRAMES, FOCUS_FRAMES)
            step_scan(session, unit, autofocus)
            if not session.gone(unit):
                sharpness_off, _ = await measure(session, unit)
                step_scan(session, unit, autofocus)
        except Exception as caught:  # step 5 still runs after the answered write; the error goes on after it
            error = caught
            try:  # step 5 only for a camera that a scan since the write found live [6NQA 9]
                session.scan([unit])
            except Exception:  # not checked: no step 5; the close restore and the notice apply
                session.focus_stopped = True
                raise error
        if session.gone(unit):
            session.focus_stopped = True
            if error is not None:
                raise error
            return
    # step 5: the restore at once
    on = False
    try:
        if not kill_set(session):
            if not await focus_apply(session, unit, "auto"):
                if autofocus not in session.results and passed:
                    session.done(row(autofocus, "fail", "timed-out", module))
                session.unanswered.add(label)
            else:
                await asyncio.to_thread(time.sleep, CONTROL_READ_S)  # a failed set publishes nothing (cap 11.4)
                step_scan(session, unit, autofocus)
                if session.gone(unit) and session.left.get(label) == "open-failed":
                    session.unanswered.add(label)
                on = not session.gone(unit) and focus_status(session, unit).get("auto") is True
    except Exception as late:
        if error is None:
            raise
        session.focus_stopped = True
        raise late from error  # the first error stays in the chain [6NQA 9]
    if on:
        session.windowed.discard(label)
        session.fact("focus", (label, "on"))
    else:
        session.focus_stopped = True
    if error is not None:
        raise error
    if refused:
        raise Stopped()
    if autofocus in session.results:
        return
    if not passed:  # `auto-off:af` failed
        return session.done(row(autofocus, "not-run", "prior-check-failed", module))
    if sharpness_off is None:
        return session.done(row(autofocus, "not-run", "no-frame", module, **measured))
    # step 6: measure C, auto focus on again
    sharpness_again = None
    if on:
        await next_frames(session, unit, FOCUS_SKIP_FRAMES, FOCUS_SKIP_FRAMES)
        step_scan(session, unit, autofocus)
        if not session.gone(unit):
            sharpness_again, _ = await measure(session, unit)
            step_scan(session, unit, autofocus)
        if session.gone(unit):
            session.focus_stopped = True
            return
    session.done(row(autofocus, "pass", None, module,
                     focus_read_true=focus_read_true(sharpness_auto, sharpness_off, sharpness_again),
                     sharpness_auto=four_digits(sharpness_auto), sharpness_off=four_digits(sharpness_off),
                     sharpness_auto_again=four_digits(sharpness_again), luma_mean=four_digits(luma_mean)))


def focus_close(session, group):
    """5.4.1, the notice [C8GP 13, 24]: "on" for a camera whose window is open when its close dict shows that a
    restore ran in the close (`t_close_ms` and `restore_ok` not null) and gives `focus_auto` true; never for a
    wedged camera. A camera with a give-up or a time-out at a focus write and no "on" is `camera-not-restored`."""
    for unit in session.units:
        if unit.label not in session.windowed or unit.label in session.wedged:
            continue
        data = group.camera_diagnostics.get(unit.camera_id) or {}
        if (data.get("t_close_ms") is not None and data.get("restore_ok") is not None
                and data.get("focus_auto") is True):
            session.windowed.discard(unit.label)
            session.fact("focus", (unit.label, "on"))
        elif unit.label in session.unanswered:
            session.fact("release", (unit.label, "camera-not-restored"))
