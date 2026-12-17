"""T-CAP-289 to T-CAP-294, T-CAP-298, T-CAP-300, T-CAP-301 and T-CAP-304: the restore record of focus and gain (step 3c;
specs/windows-capture.md 11.5.3 items 4 to 6 and 16.8; specs/unix-capture.md 4.7 and 4.7.1).

These tests drive `FakeSource` and the product `ControlRestore` directly, on the virtual clock. A `Keeper` is the
restore keeper that the camera process makes (`camera_worker.py`): the record in memory and its file of
`restore_store.py`. A "new group" is a new keeper with the record that the main process reads from the file
(`read_entries`). `open_like_the_loop` makes the calls of an open of the shared loop (9.1 steps 5 and 6): the read,
the exposure set, then the focus and the gain write by the rule of 11.5.2 item 1. The shared loop makes no focus or
gain write yet, and its reopen does not give `keep` yet (lane B of step 3c). The tests of the same paths through the
camera loop come with that lane.
"""

import json
import multiprocessing
from dataclasses import replace
from types import SimpleNamespace

import pytest

from skellycam.core.camera.capture import restore_store
from skellycam.core.camera.capture import source as shared
from skellycam.core.camera.capture.source import CaptureFailure, CaptureRequest, ControlRestore, ControlSetting, ControlValue
from skellycam.tests.capture.fake_source import FakeScript, FakeSource, FakeSourceFactory, VirtualClock

FOCUS_AUTO = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", True, True, 30))
FOCUS_GAIN_AUTO = (("exposure", True, False, -6), ("gain", True, True, 12), ("focus", True, True, 30))
GAIN_AUTO = (("exposure", True, False, -6), ("gain", True, True, 12), ("focus", True, False, 30))
ALL_AUTO = (("exposure", True, True, -6), ("gain", True, True, 12), ("focus", True, True, 30))


class Keeper:
    """The restore keeper of a camera process (`camera_worker.py`): the record in memory, and its file."""

    def __init__(self, folder=None, ident=None, record=None):
        self.folder, self.ident, self.record, self.writes = folder, ident, record or {}, 0

    def restore_record(self):
        return self.record

    def set_restore_record(self, record):
        self.record, self.writes = record, self.writes + 1
        restore_store.write_entry(self.folder, self.ident, record)


class Camera:
    """One fake camera with its restore folder and its key (4.7.1)."""

    def __init__(self, script, folder):
        self.factory = FakeSourceFactory([script])
        self.script, self.folder = script, folder
        self.camera_id = self.factory.camera_ids[0]
        self.device = self.factory.device_infos()[0]
        self.ident = restore_store.identity(self.device, folder)
        self.log = self.factory.logs[self.camera_id]

    def path(self):
        return restore_store.entry_path(self.folder, self.ident["key"])

    def entry(self):
        return json.loads(self.path().read_text(encoding="utf-8"))

    def keeper(self, monkeypatch):
        """A new camera process of a new group: the main process reads the file (4.7.1)."""
        records = restore_store.read_entries(self.folder, [self.camera_id], {self.camera_id: self.device},
                                             {self.camera_id: self.ident})
        keeper = Keeper(self.folder, self.ident, records.get(self.camera_id))
        if monkeypatch is None:
            shared.RESTORE_RECORDS[self.camera_id] = keeper
        else:
            monkeypatch.setitem(shared.RESTORE_RECORDS, self.camera_id, keeper)
        return keeper

    def source(self, script=None):
        return FakeSource(script or self.script, camera_id=self.camera_id, link=self.factory.links[0],
                          clock=VirtualClock(), log=self.log)


def open_like_the_loop(source, *, focus=None, gain=None, exposure=-7):
    """The calls of an open of the shared loop: the read, the exposure set, then focus and gain with auto off. Focus is
    written only for a focus value, when the read gives auto on or another value (windows-capture.md 11.5.2 items 1
    and 4, ADR-GXE9); gain also with no value when the read gives auto on (11.5.5)."""
    source.open(CaptureRequest(camera_id=source.camera_id, width=640, height=480, framerate=30.0))
    state = source.set_controls({})
    source.set_controls({"exposure": ControlSetting(auto=False, value=exposure)})
    for name, wanted in (("focus", focus), ("gain", gain)):
        got = state[name]
        if got.present and (name == "gain" or wanted is not None) and (
                got.auto or wanted is not None and got.value != wanted):
            source.set_controls({name: ControlSetting(auto=False, value=wanted)})
    return state


def first_open_in_a_child(script, folder, config=None, then=None):
    """The first open in a camera process that `FakeScript.exit_on_control` ends (os._exit(3)). `then`: a set after
    the open, with `exit_on_control` armed only for it."""
    camera = Camera(script, folder)
    camera.keeper(None)
    source = camera.source(replace(script, exit_on_control=None) if then else script)
    open_like_the_loop(source, **(config or {}))
    if then:
        source.script = script
        source.set_controls(then)


def run_first_open_in_a_child(script, folder, config=None, then=None):
    child = multiprocessing.get_context("spawn").Process(target=first_open_in_a_child,
                                                         args=(script, folder, config, then))
    child.start()
    child.join(120)
    assert child.exitcode == 3, child.exitcode


def close_settings(camera, source, **close):
    """The settings of the close of `source`, in order."""
    start = len(camera.log.settings)
    source.close(**close)
    return [setting for setting in camera.log.settings[start:] if setting]


def second_open_restores_focus(camera, monkeypatch, script=None, value=30, name="focus"):
    """A new group opens the camera with no focus value: its first read takes "before" auto on from the record, it makes
    no write of `name`, and its close sets `name` auto on and clears the record."""
    camera.keeper(monkeypatch)
    source = camera.source(script)
    start = len(camera.log.settings)
    open_like_the_loop(source)
    assert not [setting for setting in camera.log.settings[start:] if name in setting]
    assert source._restore.before[name] == ControlValue(True, True, value)
    sets = [setting for setting in close_settings(camera, source) if name in setting]
    assert sets == [{name: ControlSetting(auto=True, value=value)}]
    assert source.diagnostics()["restore_ok"] is True
    assert not camera.path().exists()


def assert_no_null_ask(record):
    assert all(value[1] is not None for value in record.get("ask", {}).values()), record


def test_t_cap_289_a_hang_of_the_focus_write_of_the_open_keeps_auto_focus_for_the_next_open(monkeypatch, tmp_path):
    """T-CAP-289: focus reads auto on, 30; config `focus: 30`. The focus write of the open hangs after the ask. The
    record file (version 2) holds "before" `[true, true, 30]` and the ask `[false, 30]`, no null. The camera took the
    write (it reads auto off, 30). A new group takes "before" auto on from the record; its close sets focus auto on."""
    script = FakeScript(controls=FOCUS_AUTO, keeps_controls=True, hang_on_control="focus", hang_s=1.5)
    camera = Camera(script, tmp_path)
    camera.keeper(monkeypatch)
    camera.log.arm_hang()
    with pytest.raises(CaptureFailure) as hung:
        open_like_the_loop(camera.source(), focus=30)
    assert hung.value.hung
    entry = camera.entry()
    assert entry["version"] == 2
    record = entry["record"]
    assert record["before"]["focus"] == [True, True, 30] and record["ask"]["focus"] == [False, 30], record
    assert "focus" not in record["set"]
    assert_no_null_ask(record)
    camera.log.device_controls["focus"][1:] = [False, 30]  # the driver took the write before its call hung
    second_open_restores_focus(camera, monkeypatch)


def test_t_cap_290_a_kill_between_the_ask_and_the_read_back_keeps_auto_focus(monkeypatch, tmp_path):
    """T-CAP-290: as T-CAP-289, with `exit_on_control` focus: the camera process ends with os._exit after `changed()`
    and before `after_set()`. Then a new group opens the camera, which reads auto off, 30."""
    script = FakeScript(controls=FOCUS_AUTO, exit_on_control="focus")
    camera = Camera(script, tmp_path)
    run_first_open_in_a_child(script, tmp_path, dict(focus=30))
    record = camera.entry()["record"]
    assert record["before"]["focus"] == [True, True, 30] and record["ask"]["focus"] == [False, 30], record
    assert_no_null_ask(record)
    after_the_kill = (("exposure", True, False, -7), ("gain", True, False, 0), ("focus", True, False, 30))
    second_open_restores_focus(camera, monkeypatch, replace(script, controls=after_the_kill, exit_on_control=None))


def test_t_cap_291_a_failed_restore_set_keeps_auto_focus_for_the_next_open(monkeypatch, tmp_path):
    """T-CAP-291: config `focus: 30`; the restore set of focus at the close returns an error. `restore_ok` is false; the record holds the
    ask `[true, 30]` and "set last" `[false, 30]`. A new group (the camera reads auto off, 30) takes "before" auto on;
    its close sets auto on and clears the record."""
    script = FakeScript(controls=FOCUS_AUTO, keeps_controls=True, live_set_faults=("error",))
    camera = Camera(script, tmp_path)
    camera.keeper(monkeypatch)
    source = camera.source()
    open_like_the_loop(source, focus=30)
    for _ in range(100):
        source.read_frame(1.0)  # then the restore sets are live sets, and the first one gets the fault
    source.close()
    assert source.diagnostics()["restore_ok"] is False
    record = camera.entry()["record"]
    assert record["ask"]["focus"] == [True, 30] and record["set"]["focus"] == [False, 30], record
    assert camera.log.device_controls["focus"][1:] == [False, 30]
    second_open_restores_focus(camera, monkeypatch, replace(script, live_set_faults=()))


@pytest.mark.parametrize("new_open", ["fails before its first read", "fails after its first read"])
def test_t_cap_292_a_reopen_whose_new_open_fails(monkeypatch, tmp_path, new_open):
    """T-CAP-292: focus and gain are auto on before, `focus: 30`; the close of a reopen keeps them (`keep`). (1) The new open fails
    before its first control read: no restore of focus or gain runs; the record keeps both with "before" auto on, and
    a new group takes them from the record, and its close sets both auto on. (2) The new open fails after its first
    read: its close restores both auto on (the last close) and clears the record.

    At this level the failure of (2) is a stream error of the source (`stream-error`), which is no wedge, so the close
    restores (4.7). The row names `rate-low`: that failure comes from the start-up rate check of the camera loop, so
    lane B tests it through the loop. The source gets the same close (`close()` with the restore) for both."""
    before_read = new_open == "fails before its first read"
    script = FakeScript(controls=FOCUS_GAIN_AUTO, keeps_controls=True, fail_opens=(2,) if before_read else ())
    camera = Camera(script, tmp_path)
    keeper = camera.keeper(monkeypatch)
    source = camera.source()
    open_like_the_loop(source, focus=30)
    reopen = close_settings(camera, source, keep=("focus", "gain"))
    assert reopen == [{"exposure": ControlSetting(auto=False, value=-6)}]
    record = camera.entry()["record"]
    assert record["names"] == ["focus", "gain"], record
    assert (record["before"]["focus"], record["before"]["gain"]) == ([True, True, 30], [True, True, 12])
    second = camera.source()
    if before_read:
        with pytest.raises(CaptureFailure):
            second.open(CaptureRequest(camera_id=camera.camera_id, width=640, height=480, framerate=30.0))
        assert camera.entry()["record"]["before"]["gain"] == [True, True, 12]
        third = camera.source()
        camera.keeper(monkeypatch)
        open_like_the_loop(third)
        closing = close_settings(camera, third)
    else:
        second = camera.source(replace(script, removed_after_frame=5, removed_code="stream-error"))
        open_like_the_loop(second)
        assert getattr(keeper, "kept_before", None) is None  # the first read took it
        with pytest.raises(CaptureFailure) as failed:
            for _ in range(100):
                second.read_frame(1.0)
        assert failed.value.code == "stream-error"
        closing = close_settings(camera, second)  # `stream-error` is no wedge: the close restores (4.7)
    assert closing[:2] == [{"focus": ControlSetting(auto=True, value=30)}, {"gain": ControlSetting(auto=True, value=12)}]
    assert not camera.path().exists()


def test_t_cap_293_a_hung_restore_set_keeps_auto_focus_for_the_next_open(monkeypatch, tmp_path):
    """T-CAP-293: config `focus: 30`; the restore set of focus at the close hangs. A new group opens the camera: (1) it reads auto off, 30;
    (2) it reads auto on, 30 (the set took effect). In both cases its first read takes "before" auto on; its close sets
    auto on and clears the record."""
    for case in ("auto off", "auto on"):
        folder = tmp_path / case.replace(" ", "_")
        script = FakeScript(controls=FOCUS_AUTO, keeps_controls=True, hang_on_control="focus", hang_s=1.5)
        camera = Camera(script, folder)
        camera.keeper(monkeypatch)
        source = camera.source()
        open_like_the_loop(source, focus=30)
        camera.log.arm_hang()
        with pytest.raises(CaptureFailure) as hung:
            source.close()
        assert hung.value.hung
        record = camera.entry()["record"]
        assert record["ask"]["focus"] == [True, 30] and record["set"]["focus"] == [False, 30], record
        if case == "auto on":
            camera.log.device_controls["focus"][1:] = [True, 30]
        second_open_restores_focus(camera, monkeypatch)


def stand_in_keeper(record=None):
    keeper = SimpleNamespace(record=record or {}, writes=0)

    def write(new):
        keeper.record, keeper.writes = new, keeper.writes + 1
    keeper.restore_record, keeper.set_restore_record = (lambda: keeper.record), write
    return keeper


def test_t_cap_294_the_record_of_version_2(monkeypatch, tmp_path):
    """T-CAP-294, unix-capture.md 4.7 and 4.7.1: (1) `changed()` with the value that the source resolved from a read of
    30 writes the ask `[false, 30]` and leaves "set last" (a None value is refused: see the test after this one); (2) `after_set` makes the read-back "set last" and removes the ask, with no
    second write when the read-back equals the ask; (3) a version 1 record with no ask reads as today; (4) a record
    with an ask and no "set last" is valid, and a read that matches the ask takes "before"; (5) an ask with a null
    value is not valid; (6) the record that a first read saves after it matched only the ask is valid."""
    keeper = stand_in_keeper()
    monkeypatch.setitem(shared.RESTORE_RECORDS, "cam", keeper)
    restore = ControlRestore("cam")
    restore.read({"focus": ControlValue(True, True, 30)})
    restore.changed({"focus": ControlSetting(auto=False, value=30)})  # (1) the setting that the source resolved
    assert keeper.record["ask"]["focus"] == [False, 30] and "focus" not in keeper.record["set"], keeper.record
    writes = keeper.writes
    restore.after_set({"focus": ControlValue(True, False, 30)})  # (2) the read-back equals the ask
    assert keeper.writes == writes, keeper.record
    restore.changed({"focus": ControlSetting(auto=False, value=40)})
    restore.after_set({"focus": ControlValue(True, False, 35)})  # (2) another read-back
    assert keeper.record["set"]["focus"] == [False, 35] and "focus" not in keeper.record["ask"], keeper.record

    version_1 = {"names": ["exposure"], "before": {"exposure": [True, True, -6]}, "set": {"exposure": [False, -7]}}
    assert restore_store.valid_record(version_1)  # (3)
    camera = Camera(FakeScript(), tmp_path)
    camera.path().write_text(json.dumps({"version": 1, "key": camera.ident["key"], "vendor_id": camera.device.vendor_id,
                                         "product_id": camera.device.product_id, "written_utc": "2026-12-08T00:00:00+00:00",
                                         "record": version_1}), encoding="utf-8")
    assert camera.keeper(monkeypatch).record == version_1
    old = ControlRestore(camera.camera_id)
    old.read({"exposure": ControlValue(True, False, -7)})
    assert old.before["exposure"] == ControlValue(True, True, -6)

    ask_only = {"names": ["focus"], "before": {"focus": [True, True, 30]}, "set": {}, "ask": {"focus": [False, 30]}}
    assert restore_store.valid_record(ask_only)  # (4)
    keeper = stand_in_keeper(ask_only)
    monkeypatch.setitem(shared.RESTORE_RECORDS, "cam", keeper)
    matched = ControlRestore("cam")
    matched.read({"focus": ControlValue(True, False, 30)})
    assert matched.before["focus"] == ControlValue(True, True, 30)
    assert restore_store.valid_record(keeper.record) and keeper.record["set"]["focus"] == [False, 30], keeper.record  # (6)

    null_ask = {"names": ["focus"], "before": {"focus": [True, True, 30]}, "set": {}, "ask": {"focus": [False, None]}}
    assert not restore_store.valid_record(null_ask)  # (5)
    assert not restore_store.valid_record({"names": ["focus"], "before": {"focus": [True, True, 30]}, "set": {}, "ask": {}})


def test_t_cap_298_the_restore_order_is_focus_gain_exposure(monkeypatch, tmp_path):
    """T-CAP-298, windows-capture.md 11.5.3 item 4: exposure, focus and gain are auto on; MANUAL -7, `focus: 30`. The
    close sets
    focus, then gain, then exposure, each auto on."""
    camera = Camera(FakeScript(controls=ALL_AUTO), tmp_path)
    camera.keeper(monkeypatch)
    source = camera.source()
    open_like_the_loop(source, focus=30)
    assert close_settings(camera, source) == [{"focus": ControlSetting(auto=True, value=30)},
                                              {"gain": ControlSetting(auto=True, value=12)},
                                              {"exposure": ControlSetting(auto=True, value=-6)}]


def test_t_cap_300_the_ask_holds_the_value_that_the_write_used(monkeypatch, tmp_path):
    """T-CAP-300, windows-capture.md 11.5.3 item 5 (changed on 2026-12-09 to gain: an open writes no focus with no
    value): gain reads auto on, 12 at the first read, and 40 at the read just before the gain write (a gain that the
    camera moves); `gain: None`; the process ends after the ask. The ask in the record is `[false, 40]`. A new group
    (the camera reads gain auto off, 40) takes "before" auto on; its close sets gain auto on."""
    script = FakeScript(controls=GAIN_AUTO, moves_before_write=("gain", 40), exit_on_control="gain")
    camera = Camera(script, tmp_path)
    run_first_open_in_a_child(script, tmp_path)
    record = camera.entry()["record"]
    assert record["ask"]["gain"] == [False, 40] and record["before"]["gain"] == [True, True, 12], record
    assert "focus" not in record["names"], record
    after_the_kill = (("exposure", True, False, -7), ("gain", True, False, 40), ("focus", True, False, 30))
    second_open_restores_focus(camera, monkeypatch, replace(script, controls=after_the_kill, exit_on_control=None,
                                                            moves_before_write=None), value=12, name="gain")


def test_t_cap_301_a_reopen_takes_before_from_kept_before_and_not_from_a_drifted_value(monkeypatch, tmp_path):
    """T-CAP-301, windows-capture.md 11.5.3 item 6 [8KWZ 37, AP5N 17]: gain auto on 12 and focus auto on 30; MANUAL -7.
    The close of a reopen keeps focus and gain (`keep`) and puts their "before" state on `keeper.kept_before`. At the
    first read of the new open the camera gives gain 40 and focus 90, both manual (`reopen_shift`). The new open takes
    "before" auto on from `kept_before`, not the drifted manual values, and removes `kept_before`; the open writes gain
    12 and focus 30 again; the last close sets focus auto on, then gain auto on.

    Lane B must supply the same path through the camera loop: `_reopen` calls `close(keep=("focus", "gain"))`, and the
    new open writes the kept values again (11.5.2 item 1)."""
    script = FakeScript(controls=FOCUS_GAIN_AUTO, keeps_controls=True, reopen_shift=(("gain", 28), ("focus", 60)))
    camera = Camera(script, tmp_path)
    keeper = camera.keeper(monkeypatch)
    source = camera.source()
    open_like_the_loop(source, focus=30)
    assert close_settings(camera, source, keep=("focus", "gain")) == [{"exposure": ControlSetting(auto=False, value=-6)}]
    assert keeper.kept_before == {"focus": [True, True, 30], "gain": [True, True, 12]}
    second = camera.source()
    state = open_like_the_loop(second, focus=30, gain=12)
    assert (state["gain"], state["focus"]) == (ControlValue(True, False, 40), ControlValue(True, False, 90))
    assert second._restore.before["gain"] == ControlValue(True, True, 12)
    assert second._restore.before["focus"] == ControlValue(True, True, 30)
    assert getattr(keeper, "kept_before", None) is None
    writes = [setting for setting in camera.log.settings if set(setting) & {"focus", "gain"}]
    assert writes[-2:] == [{"focus": ControlSetting(auto=False, value=30)}, {"gain": ControlSetting(auto=False, value=12)}]
    assert close_settings(camera, second)[:2] == [{"focus": ControlSetting(auto=True, value=30)},
                                                  {"gain": ControlSetting(auto=True, value=12)}]
    assert not camera.path().exists()


@pytest.mark.parametrize("reads", ["auto on", "auto off"])
@pytest.mark.parametrize("stop", ["hang", "exit"])
def test_t_cap_304_a_kill_or_a_hang_during_the_write_of_auto(monkeypatch, tmp_path, stop, reads):
    """T-CAP-304, windows-capture.md 11.5.3 item 9 [T34V 4]: focus reads auto on, 30; an open with `focus: 60` (auto off,
    60); then the write of "auto" (`ControlSetting(auto=True, value=None)`): (1) hangs after `changed()`; (2) ends the
    process after `changed()`. The record holds "before" `[true, true, 30]` and the ask `[true, 60]`, no null. A new
    group opens with `focus: None`: (a) it reads auto on; (b) it reads auto off, 60. In both, it takes "before" auto on
    from the record and makes no focus write; its close sets focus auto on, 30 and clears the record."""
    auto = {"focus": ControlSetting(auto=True, value=None)}
    if stop == "hang":
        script = FakeScript(controls=FOCUS_AUTO, keeps_controls=True, hang_on_control="focus", hang_s=1.5)
        camera = Camera(script, tmp_path)
        camera.keeper(monkeypatch)
        source = camera.source()
        open_like_the_loop(source, focus=60)
        camera.log.arm_hang()
        with pytest.raises(CaptureFailure) as hung:
            source.set_controls(auto)
        assert hung.value.hung
        camera.log.hang_armed.value = 0
        camera.log.device_controls["focus"][1:] = [reads == "auto on", 60]
        again = replace(script, hang_on_control=None)
    else:
        script = FakeScript(controls=FOCUS_AUTO, exit_on_control="focus")
        camera = Camera(script, tmp_path)
        run_first_open_in_a_child(script, tmp_path, dict(focus=60), auto)
        after = (("exposure", True, False, -7), ("gain", True, False, 0), ("focus", True, reads == "auto on", 60))
        again = replace(script, controls=after, exit_on_control=None)
    record = camera.entry()["record"]
    assert record["before"]["focus"] == [True, True, 30] and record["ask"]["focus"] == [True, 60], record
    assert_no_null_ask(record)
    second_open_restores_focus(camera, monkeypatch, again)


def test_t_cap_294_an_ask_with_no_value_is_refused_before_the_write(monkeypatch):
    """T-CAP-294 (1), windows-capture.md 11.5.3 item 5: the source resolves each None value before `changed()`. A None
    value that reaches `changed()` raises `control-failed` before the write, and the record does not change: no write
    to the camera with no ask in the record, and no ask from an earlier read."""
    keeper = stand_in_keeper()
    monkeypatch.setitem(shared.RESTORE_RECORDS, "cam", keeper)
    restore = ControlRestore("cam")
    restore.read({"exposure": ControlValue(True, True, -6), "focus": ControlValue(True, True, 30)})
    with pytest.raises(CaptureFailure) as refused:
        restore.changed({"exposure": ControlSetting(auto=False, value=-7), "focus": ControlSetting(auto=False, value=None)})
    assert refused.value.code == "control-failed"
    assert keeper.writes == 0 and keeper.record == {} and not restore.names


def test_a_restore_with_no_keeper_ignores_keep(monkeypatch):
    """windows-capture.md 11.5.3 item 6: a source with no keeper (outside a camera process of the app) has no reopen.
    Its restore ignores `keep`: it sets focus back too, in the order focus, exposure."""
    monkeypatch.delitem(shared.RESTORE_RECORDS, "alone", raising=False)
    device = {"exposure": ControlValue(True, True, -6), "focus": ControlValue(True, True, 30)}

    def set_controls(changes):
        for name, setting in changes.items():
            device[name] = ControlValue(True, setting.auto, setting.value)
        return dict(device)

    restore = ControlRestore("alone")
    restore.read(dict(device))
    for change in ({"exposure": ControlSetting(False, -7)}, {"focus": ControlSetting(False, 30)}):
        restore.changed(change)
        restore.after_set(set_controls(change))
    sets = []
    restore.restore(lambda changes: (sets.append(changes), set_controls(changes))[1], keep=("focus", "gain"))
    assert sets == [{"focus": ControlSetting(True, 30)}, {"exposure": ControlSetting(True, -6)}]
    assert restore.ok is True


def test_a_bad_record_in_memory_keeps_kept_before(monkeypatch):
    """4.7.1 and windows-capture.md 11.5.3 item 6: the record in memory is bad, and the reopen of this process left
    `kept_before`. The open drops the record but still takes "before" of focus from `kept_before`, not the manual value
    that the camera reads now."""
    keeper = stand_in_keeper({"names": 5})
    keeper.kept_before = {"focus": [True, True, 30]}
    monkeypatch.setitem(shared.RESTORE_RECORDS, "cam", keeper)
    restore = ControlRestore("cam")
    restore.read({"focus": ControlValue(True, False, 90)})
    assert restore.before["focus"] == ControlValue(True, True, 30) and restore.names == {"focus"}
    assert keeper.kept_before is None and keeper.record["names"] == ["focus"]


def test_an_absent_control_fails_before_changed(monkeypatch, tmp_path):
    """windows-capture.md 16.8 ("the same order" as Media Foundation): a set of a control that the camera does not have
    raises before `changed()`, so the record never names it."""
    absent = (("exposure", True, False, -6), ("gain", True, False, 0), ("focus", False, False, None))
    camera = Camera(FakeScript(controls=absent), tmp_path)
    keeper = camera.keeper(monkeypatch)
    source = camera.source()
    source.open(CaptureRequest(camera_id=camera.camera_id, width=640, height=480, framerate=30.0))
    source.set_controls({})
    with pytest.raises(CaptureFailure, match="no focus control"):
        source.set_controls({"focus": ControlSetting(auto=False, value=40)})
    assert "focus" not in (keeper.record.get("names") or []) and keeper.writes == 0
    source.close()


def test_a_read_back_removes_only_the_ask_of_its_own_set(monkeypatch):
    """unix-capture.md 4.7: the restore set of focus fails (no read-back), then the restore set of exposure reads back.
    The ask of focus stays in the record until a read-back of its own set, also when a later write of the record
    comes. A read-back of exposure that equals its ask, while focus reads its "set last" value, writes nothing: the
    pending ask of focus is not the value that this read-back is compared with. That second rule changes only the count
    of writes (the record then matches the same camera states), so the test asserts the count."""
    keeper = stand_in_keeper()
    monkeypatch.setitem(shared.RESTORE_RECORDS, "cam", keeper)
    restore = ControlRestore("cam")
    restore.read({"exposure": ControlValue(True, True, -6), "focus": ControlValue(True, True, 30)})
    restore.changed({"exposure": ControlSetting(False, -7)})
    restore.after_set({"exposure": ControlValue(True, False, -7), "focus": ControlValue(True, True, 30)})
    restore.changed({"focus": ControlSetting(False, 30)})
    restore.after_set({"exposure": ControlValue(True, False, -7), "focus": ControlValue(True, False, 30)})
    restore.changed({"focus": ControlSetting(True, 30)})  # the restore set of focus fails: no read-back
    restore.changed({"exposure": ControlSetting(True, -6)})
    writes = keeper.writes
    restore.after_set({"exposure": ControlValue(True, True, -6), "focus": ControlValue(True, False, 30)})
    assert keeper.writes == writes, keeper.record
    assert keeper.record["ask"]["focus"] == [True, 30]
    restore.changed({"exposure": ControlSetting(False, -8)})
    restore.after_set({"exposure": ControlValue(True, False, -9), "focus": ControlValue(True, False, 30)})
    assert keeper.record["ask"]["focus"] == [True, 30] and keeper.record["set"]["exposure"] == [False, -9], keeper.record


def test_a_version_1_file_with_an_ask_is_damaged(monkeypatch, tmp_path):
    """4.7.1: a file of version 1 has no `ask`. A version 1 file with an ask is damaged: the main process drops it and
    removes the file. The same record is valid in a file of version 2."""
    record = {"names": ["focus"], "before": {"focus": [True, True, 30]}, "set": {"focus": [False, 30]},
              "ask": {"focus": [False, 30]}}
    assert restore_store.valid_record(record) and not restore_store.valid_record(record, version=1)
    camera = Camera(FakeScript(), tmp_path)
    camera.path().write_text(json.dumps({"version": 1, "key": camera.ident["key"], "vendor_id": camera.device.vendor_id,
                                         "product_id": camera.device.product_id, "written_utc": "2026-12-08T00:00:00+00:00",
                                         "record": record}), encoding="utf-8")
    assert camera.keeper(monkeypatch).record == {}
    assert not camera.path().exists()


def test_each_source_close_takes_keep():
    """windows-capture.md 11.5.3 item 6: the reopen of the camera loop calls `close(keep=("focus", "gain"))`. Each
    source and each test double of a source takes `keep` (OpenCV and the doubles ignore it), so that call cannot raise
    a TypeError."""
    import inspect

    from skellycam.core.camera.capture.opencv_source import OpenCVSource
    from skellycam.tests.capture_timings.loop_harness import ScriptSource
    from skellycam.tests.certify.test_certify_opencv_rate import CloseRaises

    for close in (shared.CaptureSource.close, OpenCVSource.close, FakeSource.close, ScriptSource.close,
                  CloseRaises.close):
        assert inspect.signature(close).parameters["keep"].default == (), close.__qualname__
