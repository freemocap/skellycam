"""The crash record of a certify run (`skellycam/certify_app/crash_record.py`) with the fake second app "CamApp".

A check writes the record while it runs. An ordinary end removes it. A record that the app finds at launch, or that a
dead child leaves, becomes an incomplete report and the failure of the crashed pair. Nothing runs again. The check of
one pair comes from `PairManager`, a stand-in for the subclass of an app (FreeMoCap: its check of one EP on one GPU).
The tests came from FreeMoCap `freemocap/tests/test_crash_record.py` at `0766df7b`. The tests of the FreeMoCap checks
stay in FreeMoCap.
"""
import json
import multiprocessing
import os
import time
from dataclasses import dataclass

import pytest

from skellycam.certify_app import crash_record, report_store, start_check
from skellycam.certify_app.quick_check import CheckManager
from skellycam.certify_app.relay import report_file_for
from skellycam.certify_app.state import CertificationPair, StartCheckResult
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry

EP, DEVICE = "fake-ep", "gpu:10de:2484:0"
LABEL = "fake-ep@10de-2484-0"
RUNNING = {"package": "skellytracker", "kind": "quick", "state": "running", "step": {"name": f"{LABEL}:video"},
           "checks": [{"name": "cpu:video", "result": "pass"}, {"name": "cpu:live", "result": "not-run"},
                      {"name": f"{LABEL}:probe", "result": "pass"}, {"name": f"{LABEL}:video", "result": None},
                      {"name": f"{LABEL}:live", "result": None}, {"name": LABEL, "result": None}],
           "done": 3, "total": 6, "seconds_left": 9}
MEDIA = {"name": "camapp-frames", "role": "frames"}  # CamApp's `test_media` item of an interrupted run of its own


def certify_until_cancelled(level, progress, cancel, **options):
    progress(RUNNING)
    while not cancel.is_set():
        time.sleep(0.05)
    return {"checks": [{"name": LABEL, "result": "not-run", "reason": "cancelled"}], "evidence": {"reasons": ["cancelled"]}}


def certify_crash(level, progress, cancel, **options):
    progress(RUNNING)
    time.sleep(1.0)  # the backend's refresh takes the message before the child dies
    os._exit(3)


def pair_job(progress, cancel, wrap, *, certify) -> tuple:  # module-level: a check child imports it
    """The check of one pair in the check's child: `(result, reason)` of its last check."""
    last = wrap(certify)("quick", progress, cancel)["checks"][-1]
    return last["result"], last.get("reason")


@dataclass
class PairManager(CheckManager):
    """The shared manager with the check of one pair of an app."""
    certify: object = None  # a module-level stand-in for the certify function of the pair's package
    last_result: tuple | None = None  # (execution provider, device key, result, reason)

    def item_ended(self, pair: CertificationPair, result: tuple) -> None:
        self.last_result = (pair.execution_provider, pair.device_key, *result)

    def item_job(self, pair: CertificationPair, options: dict) -> tuple:
        return pair_job, {"certify": self.certify}


@pytest.fixture
def failures(camapp):
    """Each crashed check that CamApp's `on_crash` gets (FreeMoCap: `record_provider_failure`)."""
    calls = []
    camapp.replace(on_crash=lambda record, crashed: crashed is not None and calls.append(crashed))
    yield calls
    crash_record.remove()
    start_check.record_path().unlink(missing_ok=True)


def _manager(**options):
    flag = multiprocessing.Value("b", False)
    return PairManager(global_kill_flag=flag, worker_registry=WorkerRegistry(global_kill_flag=flag,
                       worker_mode=WorkerMode.PROCESS), read_status=lambda: ("host", (), None, ()),
                       read_start_needed=lambda: True, **options)


def _run_until_ended(manager, certify, until=lambda manager: False):
    manager.certify = certify
    manager.start(pair=CertificationPair(EP, DEVICE), seconds_estimate=None, holds=lambda: ())
    assert crash_record.read()["message"] is None  # written before the first check
    deadline = time.monotonic() + 60
    while manager.running and time.monotonic() < deadline:
        manager.refresh()
        if until(manager):
            manager.cancel()
        time.sleep(0.2)
    assert not manager.running


def _crashed_reports() -> dict:
    """Each interrupted run's report of CamApp's hand-in list, by id."""
    reports = (report_store.read_report(row["report_id"]) for row in report_store.pending_reports())
    return {report["id"]: report for report in reports if "interrupted" in report["evidence"]["reasons"]}


def _new_report(before: dict) -> dict:
    (report,) = [report for report_id, report in _crashed_reports().items() if report_id not in before]
    return report


def test_t_cert_450_the_record_names_the_running_check_and_an_ordinary_end_removes_it(failures):
    manager = _manager()
    seen = []

    def running(manager):
        record = crash_record.read()
        if record and record["message"]:
            seen.append(record)
            return True
        return False

    before = _crashed_reports()
    _run_until_ended(manager, certify_until_cancelled, running)
    assert seen[0]["message"]["step"]["name"] == f"{LABEL}:video"
    assert seen[0]["pair"] == {"execution_provider": EP, "device_key": DEVICE} and seen[0]["level"] == "quick"
    assert crash_record.read() is None and not crash_record.path().exists()
    assert _crashed_reports().keys() == before.keys() and failures == []
    manager.shutdown()


def test_t_cert_451_a_child_that_dies_keeps_the_same_record_as_a_crash_of_the_app(failures):
    manager, before = _manager(), _crashed_reports()
    _run_until_ended(manager, certify_crash)
    assert manager.last_result[2:] == ("crashed", "exit-code-3")
    assert not crash_record.path().exists()
    report = _new_report(before)
    crashed = next(check for check in report["checks"] if check["name"] == f"{LABEL}:video")
    # format 1.13.0, 5.8 rule 9: the exit code is the failure fact `exit_code`, not a number
    assert crashed == {"name": f"{LABEL}:video", "result": "fail", "reason": "crashed", "facts": {"exit_code": 3}}
    assert failures == [f"{LABEL}:video"]
    manager.shutdown()


def test_t_cert_452_a_record_found_at_launch_is_an_incomplete_report_and_a_failure_of_its_pair_only(failures):
    crash_record.write({"level": "quick", "pair": {"execution_provider": EP, "device_key": DEVICE},
                        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "message": RUNNING})
    before = _crashed_reports()
    manager = _manager()
    assert not crash_record.path().exists()
    assert manager.last_result == (EP, DEVICE, "fail", "crashed")
    assert not manager.running and manager.run is None  # nothing runs again by itself
    assert failures == [f"{LABEL}:video"]
    report = _new_report(before)
    assert [(check["name"], check["result"], check["reason"]) for check in report["checks"]] == [
        ("cpu:video", "pass", None), ("cpu:live", "not-run", "reason-lost"), (f"{LABEL}:probe", "pass", None),
        (f"{LABEL}:video", "fail", "crashed"), (f"{LABEL}:live", "not-run", "interrupted"), (LABEL, "not-run", "interrupted")]
    assert report["package"]["name"] == "skellytracker" and report["evidence"]["valid"] is False
    assert "test_media" not in report  # the progress of another package does not tell which file its checks read
    _, data, _ = report_file_for([report["id"]], None)
    text = data.decode("utf-8")
    assert "skellytracker" in text and "quick run · incomplete · not valid as evidence:" in text
    assert "| skellytracker | | The check stopped with an error. |" in text


def test_t_cert_453_a_start_check_found_at_launch_releases_the_gated_starts(failures, camapp):
    camapp.replace(interrupted_media=lambda checks: [MEDIA])
    message = {**RUNNING, "package": "camapp", "step": {"name": "posthoc-session"},
               "checks": [{"name": "build-identity", "result": "pass"}, {"name": "posthoc-session", "result": None},
                          {"name": "blender", "result": None}]}
    crash_record.write({"level": "quick", "pair": None, "created_utc": "2026-11-20T10:00:00Z", "message": message})
    before = _crashed_reports()
    manager = _manager()
    manager.refresh()
    assert manager.start_results == (StartCheckResult("camapp", "fail", "crashed"),)
    assert manager.start_released and not manager.start_required and not manager.running
    assert failures == ["posthoc-session"]  # no pair: the app's `on_crash` gets it, and stores what it needs
    report = _new_report(before)
    assert [check["result"] for check in report["checks"]] == ["pass", "fail", "not-run"]
    assert report["test_media"] == [MEDIA]  # the app's media of its own interrupted run (format 3.9)
    # a finished start check on this platform, of any version (FreeMoCap ADR-KW7P); the report stays in the hand-in list
    record = json.loads(start_check.record_path().read_text(encoding="utf-8"))
    assert (record["platform"], record["results"]) == (start_check.platform_key(), [["camapp", "fail", "crashed"]])
    assert start_check.start_check_needed() is False and start_check.start_check_needed(full=True) is start_check._has_checks()
    start_check.record_path().write_text(json.dumps({**record, "versions": {**record["versions"], "camapp": "0.0.0"}}),
                                         encoding="utf-8")
    assert start_check.start_check_needed() is False, "a new version does not ask again"


def test_t_cert_454_a_held_record_is_removed_after_a_short_retry_or_else_marked_as_ended(camapp, tmp_path, monkeypatch):
    """Another program (backup, sync, antivirus) can hold the file at the end of a check: `remove()` tries again for at
    most about 1 s, then marks the file as ended in place, so the next start records no interrupted run."""
    record = tmp_path / "running-check.json"
    monkeypatch.setattr(crash_record, "path", lambda: record)
    sleeps = []
    monkeypatch.setattr(crash_record.time, "sleep", sleeps.append)
    real_unlink, calls = type(record).unlink, []

    def unlink_held(self, missing_ok=False, fails=2):
        calls.append(self)
        if len(calls) <= fails:
            raise PermissionError(32, "The process cannot access the file because it is being used by another process")
        return real_unlink(self, missing_ok=missing_ok)

    crash_record.write({"level": "quick", "pair": None, "created_utc": "2026-11-20T10:00:00Z", "message": RUNNING})
    monkeypatch.setattr(type(record), "unlink", unlink_held)
    crash_record.remove()
    assert not record.exists() and sleeps == [0.1, 0.2]

    crash_record.write({"level": "quick", "pair": None, "created_utc": "2026-11-20T10:00:00Z", "message": RUNNING})
    calls.clear()
    sleeps.clear()
    monkeypatch.setattr(type(record), "unlink", lambda self, missing_ok=False: unlink_held(self, missing_ok, fails=99))
    crash_record.remove()
    assert len(calls) == 5 and sum(sleeps) <= 1.0
    assert json.loads(record.read_text(encoding="utf-8")) == {"ended": True} and crash_record.read() is None
    before = _crashed_reports()
    manager = _manager()  # the next start
    assert manager.start_results == () and manager.last_result is None and _crashed_reports().keys() == before.keys()
    manager.shutdown()
    crash_record.write({"level": "quick", "pair": None, "created_utc": "2026-11-20T10:00:00Z", "message": None})
    assert crash_record.read() is not None, "the next check writes its record over the ended one"

    monkeypatch.setattr(type(record), "unlink", real_unlink)
    with open(record, encoding="utf-8"):  # a real open handle: on Windows it refuses a delete, not a write
        crash_record.remove()
        assert crash_record.read() is None
    crash_record.remove()
    assert not record.exists()


CAMERA = {"package": "skellycam", "kind": "quick", "state": "running", "step": {"section": None, "name": "detect"},
          "checks": [{"section": None, "name": "detect", "result": None}], "done": 0, "total": 3, "seconds_left": None}


@pytest.mark.parametrize("message", [RUNNING, CAMERA, None], ids=["skellytracker", "skellycam", "no-message"])
def test_t_cert_455_a_start_check_that_crashed_in_another_packages_part_is_a_finished_one(failures, message):
    """FreeMoCap ADR-KW7P (owner, C5): a crash of the check child counts as finished in each package's part. skellycam
    runs first: a crash before any progress message is in its part, and its package is not known."""
    before = _crashed_reports()
    crash_record.write({"level": "quick", "pair": None, "created_utc": "2026-11-20T10:00:00Z", "message": message})
    manager = _manager()
    record = json.loads(start_check.record_path().read_text(encoding="utf-8"))
    assert record["results"] == [[message and message["package"], "fail", "crashed"]]
    assert start_check.start_check_needed() is False
    assert manager.start_released and not manager.start_required
    if message is CAMERA:
        report = _new_report(before)
        assert report["package"]["name"] == "skellycam" and report["checks"] == [
            {"name": "detect", "result": "fail", "reason": "crashed"}]
