"""Phase G of a certify run: after a stop, a time-out or a crash, each touched camera is opened again and its
controls are set back (specs/certify.md 8.3, 9.3.1 rule 7)."""

import multiprocessing
import threading
import time

from skellycam.core.camera.capture.source import CaptureRequest, ControlSetting
from skellycam.core.certify import check_rows, children, processes
from skellycam.core.certify.session import Unit


RECHECK_LIMIT_S = 5.0  # 8.3: after a cancel, at most 5 s for each touched camera
RECHECK_CRASH_LIMIT_S = 20.0  # 8.3: after a crash or a time-out, at most 20 s for each camera
ANSWER_END_S = 1.0  # 9.3.1 rule 7.4: after its answer a phase G child gets this long to end, then the kill


def _config_and_request(camera_id, index, base, **extra) -> tuple:
    """The `CameraConfig` and the `CaptureRequest` of one camera at `base` (width, height, rate)."""
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera.config.image_resolution import ImageResolution

    width, height, rate = base
    return (CameraConfig(camera_id=camera_id, camera_index=index, resolution=ImageResolution(width=width, height=height),
                         framerate=rate, **extra),
            CaptureRequest(camera_id=camera_id, width=width, height=height, framerate=rate, **extra))


def recheck(source, request, before) -> str:
    """A plain open; a control that differs from its first "before" value is set back. Returns `healthy`,
    `restored` or `not-restored`; an open that fails raises."""
    source.open(request)
    try:
        now = source.set_controls({})
        changes = {name: ControlSetting(auto=b["auto"], value=b["value"]) for name, b in before.items()
                   if name in now and now[name].present and (now[name].auto != b["auto"]
                                                             or (not b["auto"] and now[name].value != b["value"]))}
        if not changes:
            return "healthy"
        got = source.set_controls(changes)
        ok = all(got[name].auto == s.auto and (s.auto or got[name].value == s.value) for name, s in changes.items())
        return "restored" if ok else "not-restored"
    finally:
        source.close(restore=False)


def recheck_in_child(source_factory, camera_id, index, base, before) -> str:
    """The work of the phase G child (`children._recheck_child`), after its `ready`; an open that fails raises."""
    from skellycam.core.camera.camera_worker import media_foundation_process

    config, request = _config_and_request(camera_id, index, base)
    with media_foundation_process(source_factory is None):
        if source_factory is None:
            from skellycam.core.camera.capture.media_foundation.source import MediaFoundationSource
            source = MediaFoundationSource()
        else:
            source = source_factory(config)
        return recheck(source, request, before)


class _RecheckChild:
    """One phase G child: its pipe and its sentinel (9.3.1 rule 7)."""

    def __init__(self, source_factory, unit: Unit, before: dict):
        context = multiprocessing.get_context("spawn")
        self.receiver, sender = context.Pipe(duplex=False)
        self.process = context.Process(target=children._recheck_child, name="skellycam certify recheck",
                                       args=(source_factory, unit.camera_id, unit.index, tuple(unit.base), before,
                                             sender))
        self.eof = False
        try:
            self.process.start()
        finally:
            sender.close()

    def wait(self, timeout):
        """Until a message, the end of the child or `timeout`."""
        processes._sentinels([self.process.sentinel] if self.eof else [self.receiver, self.process.sentinel],
                             max(0.0, timeout))

    def message(self):
        """The next message, or None."""
        if self.eof:
            return None
        try:
            return self.receiver.recv() if self.receiver.poll(0) else None
        except (EOFError, OSError):
            self.eof = True
            return None

    def ended(self) -> bool:
        return bool(processes._sentinels([self.process.sentinel], 0))

    def wait_end(self, timeout):
        from multiprocessing.connection import wait
        wait([self.process.sentinel], max(0.0, timeout))

    def kill(self):
        processes.kill_tree(self.process.pid)

    def close(self):
        self.receiver.close()
        if self.ended():
            processes._reap(self.process)


def _recheck_loop(start, limit_s: float, clock=time.monotonic) -> str:
    """9.3.1 rule 7: `start()` gives a new child. The limit holds for all the children of the camera together. A child
    that ended with no `ready` (its sentinel shows the end) is started again within the limit. At the limit with no
    `ready`: `not-restored`; after a `ready` with no answer: `replug`. Rule 9.2: at a `BaseException` the child gets
    the rest of the limit to end by itself, and only then the kill. After an answer the child gets `ANSWER_END_S` to
    end, and then the kill."""
    deadline = clock() + limit_s
    child, ready = start(), False
    try:
        while True:
            if clock() >= deadline:
                child.kill()
                return "replug" if ready else "not-restored"
            child.wait(deadline - clock())
            message = child.message()
            if message == "ready":
                ready = True
            elif message is not None:
                child.wait_end(ANSWER_END_S)  # not a daemon: the exit of the caller would wait for it with no limit
                if not child.ended():
                    child.kill()
                return message
            elif child.ended() and ready:
                return "replug"  # it touched the camera and gave no answer
            elif child.ended() and clock() < deadline:
                child.close()
                child = start()
    except BaseException:
        child.wait_end(deadline - clock())  # a second Ctrl-C ends this wait: the child ignores it and ends by itself
        if not child.ended():
            child.kill()
        raise
    finally:
        child.close()


def _recheck(unit: Unit, before: dict, source_factory, manager, limit_s: float) -> str:
    """One camera, at most `limit_s` for all its children (`_recheck_loop`), or in a thread with the source factory
    of the test manager."""
    if manager is not None:
        config, request = _config_and_request(unit.camera_id, unit.index, unit.base)
        box = []

        def target():
            try:
                box.append(recheck(manager.source_factory(config), request, before))
            except BaseException:
                box.append("replug")
        thread = threading.Thread(target=target, name="certify recheck", daemon=True)
        thread.start()
        thread.join(limit_s)
        return box[0] if box else "replug"
    return _recheck_loop(lambda: _RecheckChild(source_factory, unit, before), limit_s)


def _phase_g(context, units, facts, stop, judged, clean, source_factory, manager, cleanup, notices):
    """8.3: a cleanup row and a notice for each camera that is not healthy after the run.

    When the session closed its group itself (`clean`), the close facts decide, as in quick with no stop. Else,
    after a stop, a time-out or a crash, each touched camera that is not wedged is judged again:
    - a camera whose `opens` has no result was in the middle of its open, and a camera with a step running at the
      stop can be in a hang that is not yet declared: it is never opened again, and it is `camera-not-restored`;
    - a camera in use by another program, or one with no known "before" values (no control was set), needs nothing;
    - else a plain open of at most 5 s (20 s after a crash or a time-out) sets each control back.
    Returns the labels of the first kind (2.4 `wedged_out`).
    """
    states = {label: "replug" if code == "camera-wedged" else "not-restored"
              for label, code in facts["release"].items()}
    never = set()
    if stop is not None and not clean:
        limit = RECHECK_CRASH_LIMIT_S if stop in ("crashed", "timed-out", "bad-output") else RECHECK_LIMIT_S
        for unit in units:
            if unit.label not in facts["touched"] or unit.label in states or unit.base is None:
                continue
            before = facts["before"].get(unit.label)
            if unit.label not in judged:
                states[unit.label] = "not-restored"
                never.add(unit.label)
            elif before:
                state = _recheck(unit, before, source_factory, manager, limit)
                if state in ("replug", "not-restored"):
                    states[unit.label] = state
    names = {c["label"]: c["name"] for c in context.cameras}
    for unit in units:
        state = states.get(unit.label)
        if state is None:
            continue
        code = "camera-wedged" if state == "replug" else "camera-not-restored"
        cleanup.append(check_rows._row(f"release:{unit.label}", "fail", code, unit.module))
        notices.append({"code": code, "values": {"camera": names[unit.label]}})
    return never
