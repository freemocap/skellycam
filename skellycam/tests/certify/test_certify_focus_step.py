"""The auto focus step of one camera with a scripted session (specs/certify.md 5.4.1): T-CERT-397 to T-CERT-402.

Each test calls `focus_camera` on a real `Session` with a fake manager: the product apply changes the focus state
of the status at once, or never ends (`FOCUS_APPLY_LIMIT_S` is 0.05 s). `scan` is scripted (a camera leaves the run
at a given scan), and `measure` and `next_frames` give fixed values with no frame. No camera, no child process, and
no wait longer than the apply limit.
"""

import asyncio
import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest

SESSION = importlib.import_module("skellycam.core.certify.session")
STEP = STEP_VALUES = importlib.import_module("skellycam.core.certify.focus")  # the home of the step and of its limits
SHARPNESS = [(1000.0, 120.0), (900.0, 120.0), (1000.0, 120.0)]  # A, B and C: no blur, mid grey


class Camera:
    """The status of one camera with auto focus on at 30, and the product apply of a focus change."""

    def __init__(self, camera_id, hang=()):
        self.camera_id, self.hang, self.asked = camera_id, set(hang), []
        self.focus = dict(present=True, settable=True, auto_supported=True, min=0, max=250, step=5, default=0,
                          auto=True, value=30)
        self.status = SimpleNamespace(serialize=lambda: {"state": "ready", "controls": {"focus": dict(self.focus)}})
        self.config = SimpleNamespace(model_copy=lambda update: SimpleNamespace(**update))


class Manager:
    def __init__(self, cameras, kill=False):
        self.cameras = {camera.camera_id: camera for camera in cameras}
        self.group = SimpleNamespace(
            cameras=SimpleNamespace(orchestrator=SimpleNamespace(camera_statuses={
                cid: camera.status for cid, camera in self.cameras.items()})),
            configs={cid: camera.config for cid, camera in self.cameras.items()}, camera_diagnostics={})
        self.group.cameras.camera_workers = {}
        self.camera_groups = {"group": self.group}
        self.global_kill_flag = SimpleNamespace(value=kill)

    async def close_all_camera_groups(self):
        pass

    async def create_or_update_camera_group(self, configs):
        ((cid, config),) = configs.items()
        camera = self.cameras[cid]
        camera.asked.append(config.focus)
        if config.focus in camera.hang:
            await asyncio.Event().wait()  # the apply never ends
        camera.focus.update(auto=True) if config.focus == "auto" else camera.focus.update(auto=False,
                                                                                         value=config.focus)


class Step:
    """A session with the cameras `c` and `d`. `leave_at` and `raise_at` count the scans that hold `c` (1: the
    first scan of the step; 2: after measure A; 3: after the wait of step 2; 4: after the write; 5: after step 3;
    6: after measure B or, after an error in steps 3 and 4, the scan of step 5; 7: after step 5; 8: after the
    frames of step 6; 9: after measure C). `measure_error` is the measure of `c` (1 to 3) that raises. `refuse`
    holds the check names whose `begin` raises `Stopped`. `scanned` holds the labels and the running check of each
    scan."""

    def __init__(self, monkeypatch, tmp_path, hang=(), kill=False, leave_at=None, measure_error=None, refuse=()):
        self.cameras = [Camera("c0", hang), Camera("d0")]
        self.manager = Manager(self.cameras, kill)
        self.units = [SESSION.Unit(label=label, camera_id=f"{label}0", index=n, base=(640, 480, 30.0), module="m",
                                   device=None) for n, label in enumerate("cd")]
        self.rows, self.facts, self.begins, self.scanned = {}, [], [], []

        def begin(name):
            if name in refuse:
                raise SESSION.Stopped()
            self.begins.append(name)
        self.session = SESSION.Session(self.manager, self.units, Path(tmp_path), "full", False, begin,
                                       lambda row: self.rows.setdefault(row["name"], row),
                                       lambda kind, value: self.facts.append((kind, value)), None)
        self.session.live = list(self.units)
        self.session.before = {unit.label: {"focus": {"auto": True}} for unit in self.units}
        self.scans, self.measures = 0, {"c": 0, "d": 0}

        def scan(units, running=None):
            self.scanned.append(([unit.label for unit in units], running and running(units[0])))
            if self.units[0] in units:
                self.scans += 1
                if self.scans == leave_at:
                    self.session.left["c"] = "process-ended"

        async def measure(session, unit):
            self.measures[unit.label] += 1
            if unit.label == "c" and self.measures["c"] == measure_error:
                raise RuntimeError("an error in a measure")
            return SHARPNESS[self.measures[unit.label] - 1]

        async def next_frames(session, unit, usable, most, limit_s=None):
            return []
        self.session.scan = scan
        monkeypatch.setattr(STEP, "measure", measure)
        monkeypatch.setattr(STEP, "next_frames", next_frames)
        for name, value in (("FOCUS_READ_WAIT_S", 0.0), ("CONTROL_READ_S", 0.0), ("FOCUS_APPLY_LIMIT_S", 0.05)):
            monkeypatch.setattr(STEP_VALUES, name, value)

    def run(self, label="c"):
        unit = next(u for u in self.units if u.label == label)
        asyncio.run(STEP.focus_camera(self.session, unit, f"{label}:auto-off:af", f"{label}:control:autofocus"))

    def close(self, **close_dict):
        self.manager.group.camera_diagnostics["c0"] = close_dict
        STEP.focus_close(self.session, self.manager.group)

    def reason(self, name):
        row = self.rows.get(name)
        return row and (row["result"], row["reason"])


ON = ("focus", ("c", "on"))
NOT_RESTORED = ("release", ("c", "camera-not-restored"))
RESTORED = dict(t_close_ms=5.0, restore_ok=True, focus_auto=True)


# ---------------------------------------------------------------------------
# T-CERT-397: the window, "on" and the release fact
# ---------------------------------------------------------------------------

def test_t_cert_397_on_closes_the_window_once(monkeypatch, tmp_path):
    """T-CERT-397, 5.4.1 the notice: step 5 sends `"on"` one time and closes the window, so a close dict that shows
    auto focus on sends no second `"on"`."""
    step = Step(monkeypatch, tmp_path)
    step.run()
    assert step.facts == [ON] and step.session.windowed == set()
    step.close(**RESTORED)
    assert step.facts == [ON], "a second \"on\" after the close"


@pytest.mark.parametrize("hang", [30, "auto"], ids=["write", "step-5"])
def test_t_cert_397_an_apply_that_does_not_end_is_not_restored(monkeypatch, tmp_path, hang):
    """T-CERT-397, 5.4.1 the end table [C8GP 24]: the apply of the write or of step 5 does not end in its limit:
    the check gets `fail` `timed-out`, the window stays open, and a close that gives no `"on"` sends
    `release` `camera-not-restored` for the camera."""
    step = Step(monkeypatch, tmp_path, hang={hang})
    step.run()
    assert step.reason("c:auto-off:af" if hang == 30 else "c:control:autofocus") == ("fail", "timed-out")
    assert step.session.windowed == {"c"} and ON not in step.facts
    step.close()
    assert step.facts[-1:] == [NOT_RESTORED], "no release for the camera with the apply that did not end"


# ---------------------------------------------------------------------------
# T-CERT-398: an error and a camera that leaves in steps 3 and 4
# ---------------------------------------------------------------------------

def test_t_cert_398_an_error_in_measure_b_goes_out_after_step_5(monkeypatch, tmp_path):
    """T-CERT-398, 5.4.1 safety property (b) [6NQA 7]: an error in measure B: step 5 turns auto focus on and sends
    `"on"`, then the error leaves the step."""
    step = Step(monkeypatch, tmp_path, measure_error=2)
    with pytest.raises(RuntimeError, match="an error in a measure"):
        step.run()
    assert step.cameras[0].asked == [30, "auto"] and step.facts == [ON]


def test_t_cert_398_an_error_and_a_camera_that_left_go_out_with_no_step_5(monkeypatch, tmp_path):
    """T-CERT-398 [6NQA 9]: an error in measure B, and the scan before step 5 finds that the camera left: no step 5,
    and the error leaves the step."""
    step = Step(monkeypatch, tmp_path, measure_error=2, leave_at=6)
    with pytest.raises(RuntimeError, match="an error in a measure"):
        step.run()
    assert step.cameras[0].asked == [30] and ON not in step.facts


def test_t_cert_398_a_camera_that_left_in_step_4_gets_no_step_5(monkeypatch, tmp_path):
    """T-CERT-398, 5.4.1 step 5: the camera left the run in step 4: no step 5, no `"on"`, and the step makes no
    write to a later camera."""
    step = Step(monkeypatch, tmp_path, leave_at=6)
    step.run()
    assert step.cameras[0].asked == [30], "step 5 ran on a camera that left"
    assert ON not in step.facts


def test_t_cert_398_the_kill_flag_skips_step_5(monkeypatch, tmp_path):
    """T-CERT-398, 5.4.1 the caller dies: with the kill flag of the manager set, step 5 makes no apply (the close of
    `_watch_caller` restores), sends no `"on"`, the window stays open, and the step stops."""
    step = Step(monkeypatch, tmp_path, kill=True)
    step.run()
    assert step.cameras[0].asked == [30], "step 5 ran with the kill flag set"
    assert ON not in step.facts and step.session.windowed == {"c"} and step.session.focus_stopped


# ---------------------------------------------------------------------------
# T-CERT-399: the stop rule after a camera that left
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("leave_at", [2, 3, 6, 8], ids=["step-1", "step-2-wait", "step-4", "step-6"])
def test_t_cert_399_a_camera_that_left_stops_the_step(monkeypatch, tmp_path, leave_at):
    """T-CERT-399, 5.4.1 the stop rule [U Q1471]: the camera leaves the run in step 1, in the wait of step 2, in
    step 4 or in step 6: the step makes no write to the next camera, whose two checks are `not-run`
    `focus-step-stopped`."""
    step = Step(monkeypatch, tmp_path, leave_at=leave_at)
    step.run()
    step.run("d")
    assert step.cameras[1].asked == [], "a write to the next camera"
    assert {step.reason("d:auto-off:af"), step.reason("d:control:autofocus")} == {("not-run", "focus-step-stopped")}


# ---------------------------------------------------------------------------
# T-CERT-400: a refused begin of the write; T-CERT-401: the scans after each step
# ---------------------------------------------------------------------------

def test_t_cert_400_a_refused_begin_of_the_write_makes_no_write(monkeypatch, tmp_path):
    """T-CERT-400, 5.4.1 the session item 2: the caller refuses `begin("c:auto-off:af")`: `Stopped` leaves the step,
    with no write and no window."""
    step = Step(monkeypatch, tmp_path, refuse={"c:auto-off:af"})
    with pytest.raises(SESSION.Stopped):
        step.run()
    assert step.cameras[0].asked == [], "a write after a refused begin"
    assert step.session.windowed == set()


def test_t_cert_401_each_step_scans_the_other_cameras(monkeypatch, tmp_path):
    """T-CERT-401, 5.4.1 (after each step): each scan of the camera under test with its running check is followed by
    a scan of each other live camera with no running check (its first check with no result, `live-at-close`)."""
    step = Step(monkeypatch, tmp_path)
    step.run()
    steps = [n for n, (labels, running) in enumerate(step.scanned) if labels == ["c"] and running]
    assert len(steps) == 8, step.scanned  # after A, the wait, the write, step 3, B, step 5, the frames of step 6, C
    assert all(step.scanned[n + 1] == (["d"], None) for n in steps), "a step with no scan of the other camera"


# ---------------------------------------------------------------------------
# T-CERT-402: the close marks a wedged camera before the notice rule
# ---------------------------------------------------------------------------

def test_t_cert_402_a_camera_that_hung_at_the_write_is_wedged_not_not_restored(monkeypatch, tmp_path):
    """T-CERT-402, 5.4.1 the notice and 8.3: the write did not end and the close dict gives `fail_code` `hung` with no
    restore. `close_step` marks the camera wedged before the notice rule, so the first release fact of the camera,
    the one that the caller keeps, is `camera-wedged`, and the notice rule sends nothing for it."""
    step = Step(monkeypatch, tmp_path, hang={30})
    step.run()
    step.session.touched = [step.units[0]]
    step.manager.group.camera_diagnostics["c0"] = dict(fail_code="hung", t_close_ms=None, restore_ok=None)
    asyncio.run(step.session.close_step())
    releases = [value for kind, value in step.facts if kind == "release"]
    assert releases == [("c", "camera-wedged")], releases
