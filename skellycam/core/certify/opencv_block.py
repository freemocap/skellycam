"""The block of the OpenCV source in a full certify run: each camera alone, in a probe child, after the session
(specs/certify.md 10.8)."""

import contextlib
import multiprocessing
import queue
import threading
import time

from skellycam.core.camera import identity
from skellycam.core.certify import catalog, check_rows, children, opencv_rate, phase_g, processes, session_host
from skellycam.core.certify.session import Unit


OPENCV_BASE = catalog.DEFAULT_BASE  # 10.8: the OpenCV detection reads no mode list


def opencv_skip(native_units, release, stalled=(), windows=()):
    """2.3: a camera that wedged in the session is never opened again (Q1084); a camera that stalled in the session
    (`stalled`, its labels) counts as wedged too (G770), and so does a camera whose window of the auto focus step is
    still open (`windows`, 5.4.1 item 9). With such a camera, an OpenCV camera with no sure match (its
    `camera_id` is no camera of the session) is skipped too when it has the model of that camera or no USB ids."""
    wedged = [u for u in native_units if release.get(u.label) == "camera-wedged" or u.label in stalled
              or u.label in windows]
    ids, models = {u.camera_id for u in wedged}, {identity.device_key(u.device) for u in wedged}
    known = {u.camera_id for u in native_units}

    def skip(device):
        if device.camera_id in ids:
            return True
        if not wedged or device.camera_id in known:
            return False
        key = identity.device_key(device)
        return key is None or key in models
    return skip


def opencv_in_child(factory, camera_id, index, base, kind, backend, sender, halt) -> None:
    """The work of the probe child of one camera (10.8, `children._opencv_child`): the product `OpenCVSource`, or the
    fake of a test. A message on `halt`, or a closed caller end, halts the probe (9.3)."""
    if factory is None:
        from skellycam.core.camera.capture.opencv_source import OpenCVSource
        factory = OpenCVSource

    def halted():
        try:
            return halt.poll()
        except (OSError, EOFError):  # the caller closed its end or died: an error here is a halt too
            return True
    config, request = phase_g._config_and_request(camera_id, index, base, capture_fourcc="MJPG")
    opencv_rate.measure(factory(config), request, kind, backend, sender.send, should_stop=halted)


class _ChildProbe:
    def __init__(self, factory, config, request, kind, backend):
        context = multiprocessing.get_context("spawn")
        self.receiver, sender = context.Pipe(duplex=False)
        halt, self.halt_sender = context.Pipe(duplex=False)  # a pipe, not an Event: a dead child holds no lock
        self.process = context.Process(target=children._opencv_child, name="skellycam certify opencv probe",
                                       args=(factory, request.camera_id, config.camera_index,
                                             (request.width, request.height, request.framerate), kind, backend, sender,
                                             halt))
        self.process.start()
        sender.close()
        halt.close()

    def get(self, timeout):
        try:
            return self.receiver.recv() if self.receiver.poll(timeout) else None
        except (EOFError, OSError):
            time.sleep(timeout)
            return None

    def alive(self):
        return not processes._sentinels([self.process.sentinel], 0)

    def halt(self):
        with contextlib.suppress(OSError):  # the child ended: it needs no halt
            self.halt_sender.send(None)

    def stop(self):
        processes.kill_tree(self.process.pid)

    def finish(self, limit_s=processes.EXIT_LIMIT_S):
        deadline = time.monotonic() + limit_s
        # 9.3.1: a Ctrl-C with a handler ends one wait on Windows (`_sentinels` gives nothing); wait to the deadline
        while (left := deadline - time.monotonic()) > 0 and not processes._sentinels([self.process.sentinel], left):
            pass
        if self.alive():
            processes.kill_tree(self.process.pid)
        processes._reap(self.process)
        self.receiver.close()
        self.halt_sender.close()


class _ThreadProbe:
    """The probe in a thread of this process, for the tests: a stop takes effect at the next frame."""

    def __init__(self, factory, config, request, kind, backend):
        from skellycam.core.certify import opencv_rate
        self.events, self.halted = queue.Queue(), threading.Event()
        source = factory(config)
        clock = getattr(getattr(factory, "clock", None), "now_ns", None) or time.perf_counter_ns
        self.thread = threading.Thread(target=opencv_rate.measure, name="certify opencv probe", daemon=True,
                                       args=(source, request, kind, backend, self.events.put, clock,
                                             self.halted.is_set))
        self.thread.start()

    def get(self, timeout):
        try:
            return self.events.get(timeout=timeout)
        except queue.Empty:
            return None

    def alive(self):
        return self.thread.is_alive()

    def halt(self):
        self.halted.set()

    def stop(self):
        self.halted.set()
        self.thread.join(1.0)

    def finish(self, limit_s=processes.EXIT_LIMIT_S):
        self.thread.join(limit_s)


def _opencv_camera(unit, backend, seam, stops, reporter, rows, names) -> tuple:
    """One camera of the block: (outcome, the stage reached, the cleanup codes of the probe). The rows of the camera
    are in `rows` after the call (9.3: a cancel gives `cancelled`; a time-out or a crash is a wedge, 2.3). At a cancel
    the probe gets a halt and `GRACE_S` to restore, close and send `end` (outcome `halted`); else it is killed
    (`cancelled`)."""
    device = unit["device"]
    config, request = phase_g._config_and_request(device.camera_id, device.index, OPENCV_BASE, capture_fourcc="MJPG")
    by_suffix = {name.split(":", 1)[1]: name for name in names}
    probe = (_ThreadProbe if seam.get("thread") else _ChildProbe)(seam.get("factory"), config, request, unit["kind"],
                                                                  backend)
    silence, total = seam.get("limit_s", opencv_rate.SILENCE_S), seam.get("total_s", opencv_rate.TOTAL_S)
    started, last_at, stage, codes, outcome, halted_at = time.monotonic(), None, None, [], None, None
    try:
        while outcome is None:
            if halted_at is None and stops.cause() is not None:
                probe.halt()
                halted_at = time.monotonic()
            event = probe.get(0.2)
            now = time.monotonic()
            if event is not None:
                last_at = now
                if event[0] == "stage":
                    stage = event[1]
                    running = opencv_rate.stage_row(stage, unit["kind"])
                    if running is not None and rows.get(by_suffix[running]) is None:
                        reporter.send("running", rows, step=by_suffix[running])  # 9.6
                elif event[0] == "row":
                    name = by_suffix[event[1]]
                    rows[name] = check_rows._row(name, event[2], event[3], None, **event[4])
                elif event[0] == "cleanup":
                    codes.append(event[1])
                elif event[0] == "end":
                    outcome = "ended" if halted_at is None else "halted"
                    break
            if halted_at is not None:  # 9.3 [U CR34]: a probe that does not end by itself in the grace is killed
                if now - halted_at > session_host.GRACE_S or (event is None and not probe.alive()):
                    probe.stop()
                    outcome = "cancelled"
            # 9.3: a limit with no message (the probe sends one at least each 10 frames) and a limit in all
            elif now - started > total or (now - last_at > silence if last_at is not None
                                         else now - started > opencv_rate.START_LIMIT_S):
                probe.stop()
                outcome = "timed-out"
            elif event is None and not probe.alive():  # 9.3.1 rule 5: with no message at a cancel, `cancelled`
                outcome = "cancelled" if last_at is None and stops.cause() is not None else "crashed"
    finally:
        if outcome is None:  # 9.3.1 rule 9.3: an exception (a KeyboardInterrupt) leaves no probe child behind
            probe.halt()
            probe.finish(session_host.GRACE_S)
        else:
            probe.finish()
    running = by_suffix.get(opencv_rate.stage_row(stage, unit["kind"])) if stage else None
    for name in names:
        if rows.get(name) is not None:
            continue
        if outcome in ("timed-out", "crashed"):  # 2.3: a call that does not return, or a process that ended
            rows[name] = (check_rows._row(name, "fail", outcome, None, stage=stage) if name == running
                          else check_rows._row(name, "not-run", "prior-failure"))
        else:
            rows[name] = check_rows._row(name, "not-run",
                                         "cancelled" if outcome in ("cancelled", "halted") else "prior-failure")
    if outcome in ("timed-out", "crashed"):
        codes.append("camera-wedged")
    return outcome, stage, codes


def opencv_block(units, backend, seam, stops, reporter, rows, before_by_id, source_factory=None, manager=None,
                 skip=None, mapped=None, release=None, held=None) -> tuple:
    """10.8: each camera of the block alone, one after the other, after the session. Returns (cleanup rows,
    notices). `skip(device)` names a camera that is not opened (2.3, `opencv_skip`). On Windows, after a probe that
    ended, also after a halt once the probe began its open (9.3 [U CR34]), each camera gets the re-check of 8.3 with
    Media Foundation and the first "before" values of the session (`source_factory` and `manager` are the seams of
    the run). A camera whose probe was killed at a cancel is not opened again (8.3 item 14, X8XE q6): it is
    `camera-not-restored`. The code of a camera that the session also had (`mapped`: its `camera_id` to its session
    label) goes into `release` (the facts of phase G), so that phase G gives its one row
    and never opens it again; each other code gives a cleanup row of the block. `held` (a set) gets the `camera_id` of
    each camera whose probe was killed at a cancel (2.4 `wedged_out`)."""
    seam, mapped = seam or {}, mapped or {}
    release = release if release is not None else {}
    cleanup, notices = [], []
    for unit in units:
        names = catalog.opencv_names(unit["label"], unit["kind"])
        device = unit["device"]
        if stops.cause() is not None:
            for name in names:
                rows[name] = check_rows._row(name, "not-run", "cancelled")
            continue
        if skip is not None and skip(device):
            for name in names:
                rows[name] = check_rows._row(name, "not-run", "prior-failure")
            continue
        outcome, stage, codes = _opencv_camera(unit, backend, seam, stops, reporter, rows, names)
        before = before_by_id.get(device.camera_id)
        if outcome == "cancelled":
            codes.append("camera-not-restored")
            if held is not None:
                held.add(device.camera_id)
        # a probe halted before its first stage never opened the camera: nothing to re-check
        elif (outcome == "ended" or outcome == "halted" and stage is not None) and "camera-wedged" not in codes \
                and backend == "media-foundation" and before:
            target = Unit(label=unit["label"], camera_id=device.camera_id, index=device.index, base=OPENCV_BASE,
                          module=unit["name"], device=device)
            state = phase_g._recheck(target, before, source_factory, manager, phase_g.RECHECK_LIMIT_S)
            if state in ("replug", "not-restored"):  # as phase G: `replug` is a wedge
                codes.append("camera-wedged" if state == "replug" else "camera-not-restored")
        code = "camera-wedged" if "camera-wedged" in codes else "camera-not-restored" if codes else None
        if code is None:
            continue
        if device.camera_id in mapped:  # the wedge wins over an earlier code of that camera
            if code == "camera-wedged":
                release[mapped[device.camera_id]] = code
            else:
                release.setdefault(mapped[device.camera_id], code)
        else:
            cleanup.append(check_rows._row(f"release:{unit['label']}", "fail", code))
            notices.append({"code": code, "values": {"camera": unit["name"]}})
    return cleanup, notices
