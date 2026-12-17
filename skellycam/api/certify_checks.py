"""The certify check manager of the SkellyCam server: its holds, its state field and its end (`specs/certify.md` 22.3).

The `CheckManager` is the shared one of `skellycam/certify_app`; this module is SkellyCam's own.
"""
import asyncio
import contextlib
import logging
import time
from dataclasses import dataclass

from fastapi import FastAPI

from skellycam.certify_app.quick_check import CAMERA_CANCEL_GRACE_SECONDS, CheckManager
from skellycam.certify_app.state import PipelineHold, to_plain
from skellycam.core.camera_group.camera_group_manager import CameraGroupManager, get_or_create_camera_group_manager

logger = logging.getLogger(__name__)

REFRESH_SECONDS = 0.5  # as FreeMoCap: the dialog follows the progress of a check at this rate
END_POLL_SECONDS = 0.2
HOLD_TEXTS = {"cameras": "the live view (press Close all cameras to turn it off)",  # the labels of the SkellyCam UI
              "recording": "a recording (press Stop Recording first)"}


@dataclass
class SkellyCamCheckManager(CheckManager):
    camera_group_manager: CameraGroupManager | None = None

    def hold_text(self, hold: PipelineHold) -> str:
        return HOLD_TEXTS.get(hold.kind, hold.kind)  # the base text names the group id


_manager: SkellyCamCheckManager | None = None
_state_error: str | None = None


def set_check_manager(manager: SkellyCamCheckManager | None) -> None:
    global _manager
    _manager = manager


def check_manager() -> SkellyCamCheckManager:
    if _manager is None:
        raise RuntimeError("The server has no certify check manager")
    return _manager


def start(app: FastAPI) -> SkellyCamCheckManager:
    """Make the check manager of the server (after the base folder exists: it reads a crash record of the last
    session), turn on the gate of an unchecked model, and start the outbox retry of the relay."""
    from skellycam.certify_app.relay import reporting_enabled, start_outbox_retry
    manager = SkellyCamCheckManager(global_kill_flag=app.state.global_kill_flag,
                                    worker_registry=app.state.worker_registry,
                                    camera_group_manager=get_or_create_camera_group_manager(app))
    set_check_manager(manager)
    # specs/certify.md 2.5.1 item 1 [U Q1628]: on only while this manager exists, because the pop-up needs it
    # With no relay address certify is off, so the pop-up stays off too.
    manager.camera_group_manager.ask_unchecked = reporting_enabled()
    start_outbox_retry()
    return manager


def holds() -> tuple[PipelineHold, ...]:
    """Each open group (`cameras`, or `recording` during a take), `detect` while a Detect runs, then each claim of a
    kind not listed yet. It must not take the admission lock: the shared code reads it under that lock."""
    manager = check_manager()
    cameras = manager.camera_group_manager
    held = [PipelineHold("recording" if group.get("recording_in_progress") else "cameras", str(group_id))
            for group_id, group in cameras.to_state_dict()["camera_groups"].items()]
    # shortcut: a cancelled Detect whose thread outlives the lock is not seen (specs/certify.md 23.3).
    if cameras.detect_lock.locked():
        held.append(PipelineHold("detect", "running"))
    kinds = {hold.kind for hold in held}
    return tuple(held + [claim for claim in list(manager.claims) if claim.kind not in kinds])


def certification_state() -> dict | None:
    """The `certification` field of `app_state`: None while the server has no manager or before the first status
    read."""
    manager = _manager
    if manager is None:
        return None
    global _state_error
    try:
        state = manager.shared_state(holds())
        plain = None if state is None else to_plain(state)
    except Exception as error:  # 22.3 item 6: a certify fault must not stop the camera state of the same message
        if repr(error) != _state_error:  # one log line for an error that repeats at each tick
            logger.exception("The certification state could not be read; app_state sends null")
        _state_error = repr(error)
        return None
    _state_error = None
    return plain


async def refresh_loop(global_kill_flag) -> None:
    """Refresh the check manager until the kill flag is set. A failed pass is logged, and the next pass tries again:
    a fault of the certify status must not stop the camera app (unlike FreeMoCap's loop, which sets the flag)."""
    last_error = None
    while not global_kill_flag.value:
        try:
            await asyncio.to_thread(check_manager().refresh)
            last_error = None
        except Exception as error:
            if repr(error) != last_error:  # one log line for an error that repeats
                logger.exception("The certify status could not be refreshed; the next pass tries again")
            last_error = repr(error)
        await asyncio.sleep(REFRESH_SECONDS)


async def end_check() -> None:
    """Cancel a running check, wait until its job ended, then shut the manager down. `shutdown()` alone clears the run
    before the child ends, so a camera start would pass the admission while the child still holds the cameras."""
    manager = _manager
    if manager is None:
        return
    try:
        if manager.running:
            manager.cancel()
            deadline = time.monotonic() + CAMERA_CANCEL_GRACE_SECONDS
            while manager.running and time.monotonic() < deadline:
                await asyncio.to_thread(manager.refresh)
                if manager.running:
                    await asyncio.sleep(END_POLL_SECONDS)
    except Exception:  # the exit goes on: the shutdown below still ends the job
        logger.exception("The certify check could not be ended in order")
    try:  # it never raises: the ordered camera close comes after it
        await asyncio.to_thread(manager.shutdown)
    except Exception:
        logger.exception("The certify check manager could not be shut down")


async def stop(task: asyncio.Task | None) -> None:
    """The end of the lifespan: end the check, stop the refresh loop, turn off the gate, and drop the manager."""
    await end_check()
    if task is not None:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
    if _manager is not None:
        _manager.camera_group_manager.ask_unchecked = False
    set_check_manager(None)
