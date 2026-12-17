"""The child script of the console interrupt tests of specs/certify.md 9.3.1 (T-CERT-250, T-CERT-251, T-CERT-254,
T-CERT-255, T-CERT-256; ADR-BRH4).

`python ctrl_c_child.py <folder> <case>` makes one certify run with fakes only. It opens no real camera: it gives
fake `devices` and a picklable fake source factory, or patches the detection and the Quick Sync check to fake targets
(rule 15.2). It gives `checks_path`, `evidence_path` and `recording_folder` in `<folder>` (rule 15.1), so the run
never takes the real `certify.lock` and never writes the real record of checked models. It patches the same product
calls as the certify `conftest.py`: the Quick Sync checks, the camera interfaces, the firmware text, the private terms,
the build file and the gap of the progress messages.

The cases: `take` (a cancel handler; the test sends the interrupt during the quick take), `phase-g` (the progress
callable moves the clock of `session_host` past the deadline and sets the cancel, so the cancel is not held (9.3);
the phase G open of the first camera blocks until the file `go`), `no-handler` (as `take`,
with no handler), `detect` and `quick-sync` (`devices=None`; the fake child of that step waits 2 s), `in-child`
(`bounded.in_child` alone), `in-child-no-handler` (as `in-child`, with no handler) and `opencv` (the OpenCV block of
`full` in a probe child).

The files in `<folder>`: `steps.jsonl` (each progress step), `signals.jsonl` (each signal that the handler got),
`report.json` (the report, or `{"raised": ...}`), `answered-<step>.json` (a fake child of `in_child` answered),
`waiting-<step>.flag` (a fake child of `in_child` waits now), `slept-<step>.flag` (it ended its wait), `close-<camera>-<pid>.json` (a fake camera closed),
`phase-g-<camera>.flag` (a phase G open blocks now), `phase-g-set-<camera>.json` (the controls after a phase G set)
and `manual.flag` (the OpenCV probe set a manual exposure).
"""

import json
import multiprocessing
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from skellycam.tests.capture.fake_source import FakeScript, FakeSource, FakeSourceFactory, PullFakeSource

RECHECK = "skellycam certify recheck"  # the name of a phase G child (phase_g.py)
MOVED_EXPOSURE = -9  # the value of a control that a camera kept after the run (the "before" value is -6)
CHILD_WAIT_S = 2.0  # rule 15.2: the fake child of the detection or of the Quick Sync check waits this long
OS_KEY, ABI = "11 26H2", "lp64"


def _append(path, **data):
    with open(path, "a", encoding="utf-8") as out:
        out.write(json.dumps(data) + "\n")


def _wait_for(path, limit_s=60.0):
    deadline = time.monotonic() + limit_s
    while not Path(path).exists():
        if time.monotonic() > deadline:
            raise RuntimeError(f"no file {Path(path).name} in {limit_s:g} s")
        time.sleep(0.02)


class _Records:
    """The writes of a fake camera that the test reads from another process."""
    folder = ""
    block = None  # the camera_id whose phase G open waits for the file `go`

    def write(self, name, **data):
        (Path(self.folder) / name).write_text(json.dumps(data), encoding="utf-8")

    def open(self, request):
        recheck = multiprocessing.current_process().name == RECHECK
        if recheck and self.camera_id == self.block:
            self.write(f"phase-g-{self.camera_id}.flag")
            _wait_for(Path(self.folder) / "go")
        opened = super().open(request)
        if recheck:  # the camera kept a changed control after the run
            self._controls["exposure"][1:] = [False, MOVED_EXPOSURE]
        return opened

    def set_controls(self, changes):
        state = super().set_controls(changes)
        if changes and multiprocessing.current_process().name == RECHECK:
            self.write(f"phase-g-set-{self.camera_id}.json", exposure=state["exposure"].value,
                       auto=state["exposure"].auto)
        if any(name == "exposure" and not setting.auto for name, setting in changes.items()):
            self.write("manual.flag")
        return state

    def close(self, restore=True, keep=()):
        restored = bool(restore and self._opened)
        super().close(restore, keep)
        self.write(f"close-{self.camera_id}-{os.getpid()}.json", restored=restored, time=time.time(),
                   process=multiprocessing.current_process().name)


class RecordingSource(_Records, FakeSource):
    pass


class RecordingPullSource(_Records, PullFakeSource):
    pass


@dataclass
class Fakes(FakeSourceFactory):
    """The picklable fake factory of the run: each source writes its records in `folder`."""
    folder: str = ""
    block: str | None = None

    def __call__(self, config):
        source = super().__call__(config)
        source.folder, source.block = self.folder, self.block
        return source


def fake_child(step, folder, sender):
    """The fake target of `bounded.in_child` (rule 15.2): it waits, then answers."""
    Path(folder, f"waiting-{step}.flag").write_text("", encoding="utf-8")
    time.sleep(CHILD_WAIT_S)
    Path(folder, f"slept-{step}.flag").write_text("", encoding="utf-8")
    sender.send(("ok", step))


def main():
    import signal
    import threading
    from types import SimpleNamespace

    from skellycam.core.camera.capture import bounded, encoder
    from skellycam.core.camera.capture.media_foundation import detect
    from skellycam.core.camera import identity
    from skellycam.core.certify import run
    from skellycam.core.device_detection import device_notifications
    from skellycam.tests.certify.conftest import WORKS, rate_answer
    from skellycam.tests.certify.test_certify import SOURCE_FACTS

    folder, case = Path(sys.argv[1]), sys.argv[2]
    if sys.platform == "win32":  # a keyboard console: Ctrl-C is on, also when the test runner started with it off
        import ctypes

        ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)  # as server_take_child.py; the children inherit it
    cancel = threading.Event()

    def handler(signum, frame):
        cancel.set()
        _append(folder / "signals.jsonl", signal=signum, time=time.time())

    if case not in ("no-handler", "in-child-no-handler"):
        signal.signal(signal.SIGINT, handler)
        if hasattr(signal, "SIGBREAK"):
            signal.signal(signal.SIGBREAK, handler)

    def answered(step, call):
        value = call()  # an exception (the child ended with no answer) writes no file
        (folder / f"answered-{step}.json").write_text("{}", encoding="utf-8")
        return value

    def in_child(step):
        return bounded.in_child(step, f"the fake {step} child", fake_child, (step, str(folder)), limit_s=30.0,
                                name=f"skellycam fake {step}", ignore_ctrl_c=True)  # a child of a certify run

    if case in ("in-child", "in-child-no-handler"):
        (folder / "report.json").write_text(json.dumps({"answer": list(in_child("in-child"))}), encoding="utf-8")
        return

    # the patches of the certify conftest.py: no real Quick Sync check, camera interface, firmware text or git read
    run.PROGRESS_GAP_S = 0.0
    run._private_terms = lambda: ()
    run.BUILD_INFO = folder / "installed" / "skellycam" / "build_info.json"
    identity.firmware_text = lambda device: device.name
    identity.model_product = lambda device, private_terms=(): None
    device_notifications.interface_links = lambda: []
    encoder.check_quick_sync_rate = lambda *args, **kwargs: rate_answer()
    encoder.check_quick_sync = lambda **kwargs: SimpleNamespace(**WORKS)

    controls = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, False, 30))
    if case == "opencv":
        script = FakeScript(modes=((1280, 720, 30, 1, "MJPG"),), controls=(("exposure", True, True, -7),
                                                                           ("gain", True, False, 0)),
                            rate_by_exposure=tuple((v, 30) for v in range(-12, -4)), exposure_range=(-13, 400))
        factory = Fakes([script], source_class=RecordingPullSource, folder=str(folder))
    else:
        scripts = [FakeScript(modes=((640, 480, 30, 1, "MJPG"),), brightness=((-7, 120), (-8, 60)), controls=controls,
                              diagnostics=dict(SOURCE_FACTS)) for _ in range(2)]  # `good()` of test_certify.py
        factory = Fakes(scripts, source_class=RecordingSource, folder=str(folder), warm_up_frames=20)
    devices = factory.device_infos()
    label_of = {device.camera_id: label for label, device, _ in identity.camera_units(devices, identity.system_backend(), ())}
    first = label_of.get(devices[0].camera_id)
    jump = SimpleNamespace(offset=0.0)
    if case == "phase-g":
        factory.block = devices[0].camera_id
        from skellycam.core.certify import session_host

        class Clock:
            def __getattr__(self, name):
                return getattr(time, name)

            def monotonic(self):
                return time.monotonic() + jump.offset
        session_host.time = Clock()

    def progress(message):
        step = (message.get("step") or {}).get("name")
        _append(folder / "steps.jsonl", step=step, state=message["state"], time=time.time())
        # T-CERT-251: the cancel at the begin of the first check after `<label>:opens` of the first camera, after the
        # deadline: a held cancel would close the group, and phase G would open no camera (9.3 [U CR29])
        if case == "phase-g" and step is not None and any(
                c["name"] == f"{first}:opens" and c["result"] is not None for c in message["checks"]):
            jump.offset = 1e6
            cancel.set()

    options = dict(checks_path=folder / "camera_checks.json", evidence_path=folder / "camera_evidence.json",
                   recording_folder=folder / "recordings", os_key=OS_KEY, abi=ABI, private_terms=())
    level = "quick"
    found = factory.device_infos()
    detect.detect_media_foundation_cameras = lambda **kwargs: found  # rule 15.2: never the real detection
    if case in ("detect", "quick-sync"):
        if case == "detect":
            detect.detect_media_foundation_cameras = lambda **kwargs: answered(
                "detect", lambda: in_child("detect") and found)
        else:
            encoder.check_quick_sync = lambda **kwargs: answered(
                "quick-sync", lambda: in_child("quick-sync") and SimpleNamespace(**WORKS))
        options.update(devices=None, source_factory=factory)
    elif case == "opencv":
        level = "full"
        options.update(devices=[], opencv=dict(devices=devices, factory=factory, thread=False), opencv_checks=True)
    else:
        options.update(devices=devices, source_factory=factory)
    try:
        report = run.run(level, progress, cancel, **options)
    except KeyboardInterrupt:
        (folder / "report.json").write_text(json.dumps({"raised": "KeyboardInterrupt", "time": time.time()}),
                                            encoding="utf-8")
        return
    if case in ("detect", "quick-sync"):  # the fake child still answers after the cancel (rule 2)
        deadline = time.monotonic() + 10.0
        while not (folder / f"answered-{case}.json").exists() and time.monotonic() < deadline:
            time.sleep(0.05)
    (folder / "report.json").write_text(json.dumps(report), encoding="utf-8")


if __name__ == "__main__":
    # as skellycam/__main__.py and the test conftest.py: the shared values of the fakes go to spawn children, and the
    # default start method of POSIX (fork) makes them in a context that spawn refuses
    multiprocessing.set_start_method("spawn", force=True)
    # the fakes must pickle by their module name, not as `__main__`: the camera processes import them
    from skellycam.tests.certify.ctrl_c_child import main as main_of_module
    main_of_module()
