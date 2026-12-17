"""The start check of `skellycam/certify_app/` with the fake second app "CamApp" (specs/certify.md 22.1 item 4,
specs/shared-packages.md 5.5). The tests came from FreeMoCap `freemocap/tests/test_start_check.py` at `0766df7b`.

The tests cover the hand-in list of the app, the record of a finished start check and when the app needs the check,
the start check job of three stand-in packages in a real spawn child (`certify_app_start_check_stand_ins.py`), how the
dialog shows the cameras, the lock of the check manager, and the start check routes. No camera opens, and no test
calls the real `skellycam.certify`.
"""
import dataclasses
import json
import multiprocessing
import re
import time
import uuid
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry

from skellycam.certify_app import app as app_module
from skellycam.certify_app import report_store, start_check
from skellycam.certify_app.quick_check import CheckManager, StartRefused
from skellycam.certify_app.state import CertificationHost, CertificationRun, PipelineHold, StartCheckCamera
from skellycam.tests.certify import camapp_values
from skellycam.tests.certify.certify_app_start_check_stand_ins import (
    C922,
    CAMERA_FAIL,
    KIYO,
    camera_quick,
    camera_until_cancelled,
    camera_warned,
    own_fail,
    own_pass,
    own_until_cancelled,
    start_check_job,
    tracker_quick,
    tracker_until_cancelled,
    tracker_until_released,
)
from skellycam.tests.certify.certify_app_start_check_stand_ins import camera_report as _camera_report

SCHEMA = "skellycertify.report/1.13.0-alpha.2"


def _reviewed(monkeypatch, rows: tuple) -> None:
    """The reviewed rows of the app "this platform is certified for camapp" (`CertifyApp.reviewed_rows`)."""
    monkeypatch.setattr(app_module, "_app", dataclasses.replace(app_module.current(), reviewed_rows=rows))


def _values(monkeypatch, **changes):
    monkeypatch.setattr(app_module, "_app", dataclasses.replace(app_module.current(), **changes))


@pytest.fixture
def base(camapp):
    """The data folder of CamApp, also in a spawn child; the job of the start check is the stand-in job."""
    camapp.replace(jobs={"quick": start_check_job})
    return camapp.folder


@dataclasses.dataclass
class StandInCheckManager(CheckManager):
    """The shared check manager that gives the job a module-level stand-in for the `certify` of each package, as the
    check manager of FreeMoCap does."""
    certify: object = None
    own_certify: object = None
    camera_certify: object = None

    def job_options(self, level: str, options: dict) -> dict:
        return {**options, "own_certify": self.own_certify, "certify": self.certify,
                "camera_certify": self.camera_certify}


# - The hand-in list of the app -

ISSUE = "https://github.com/domisjustanumber/skellycertify/issues/7"


def _keep(created: str, results: dict, kind: str = "quick") -> str:
    """A report in the store of the app with these check results, as `keep_report()` keeps one."""
    report_id = str(uuid.uuid4())
    report_store.write_json(report_store.reports_dir() / f"{report_id}.json", {
        "schema": SCHEMA, "id": report_id, "kind": kind, "created_utc": created,
        "checks": [{"name": name, "result": result, "reason": None} for name, result in results.items()],
        "evidence": {"valid": False, "reasons": ["no-commit"]}})
    return report_id


def test_t_cert_504_own_reports_are_kept_with_the_hand_in_states_and_not_sent_makes_them_pending(base):
    failed = {**camapp_values.passes("quick", None, None, ()), "evidence": {"valid": False, "reasons": ["no-commit"]},
              "checks": [{"name": "spawn-child", "result": "fail", "reason": "ImportError"}]}
    assert report_store.keep_report(failed)
    [row] = report_store.pending_reports()
    assert row == {"report_id": failed["id"], "package": "camapp", "kind": "quick", "created_utc": failed["created_utc"], "has_failure": True,
                   "evidence_valid": failed["evidence"]["valid"], "state": "pending", "reference": None}
    assert report_store.read_report(failed["id"]) == failed
    report_store.mark_reports([failed["id"]], "covered", reference=ISSUE)
    assert report_store.pending_reports() == []
    [row] = report_store.pending_reports(include_handed_in=True)
    assert (row["state"], row["reference"]) == ("covered", ISSUE)
    report_store.mark_reports([failed["id"]], "opened")
    assert [(row["state"], row["reference"]) for row in report_store.pending_reports(True)] == [("opened", None)]
    report_store.mark_reports([failed["id"]], "pending")  # "Not sent", also from opened or covered
    assert [(row["state"], row["reference"]) for row in report_store.pending_reports()] == [("pending", None)]
    for ids, state, reference in (([failed["id"]], "sent", None), (["no-such-report"], "covered", None),
                                  ([failed["id"]], "pending", ISSUE), (failed["id"], "opened", None)):
        with pytest.raises(ValueError):
            report_store.mark_reports(ids, state, reference=reference)
    assert [row["state"] for row in report_store.pending_reports(True)] == ["pending"], "a refused mark changes nothing"
    with pytest.raises(ValueError):
        report_store.read_report("../start-check")
    cancelled = {**failed, "id": str(uuid.uuid4()), "evidence": {"valid": False, "reasons": ["cancelled"]},
                 "checks": [{"name": "spawn-child", "result": "not-run", "reason": "cancelled"}]}
    assert not report_store.keep_report(cancelled)
    assert len(list(report_store.reports_dir().glob("*.json"))) == 1, "a run with no pass or fail is not kept"


def test_t_cert_505_a_new_quick_pass_prunes_older_passes_not_handed_in(base):
    old = _keep("2026-11-19T10:00:00Z", {"spawn-child": "pass", "data-folder": "pass"})
    smaller = _keep("2026-11-19T10:30:00Z", {"spawn-child": "pass"})
    handed_in = _keep("2026-11-19T11:00:00Z", {"spawn-child": "pass", "data-folder": "pass"})
    failure = _keep("2026-11-19T12:00:00Z", {"spawn-child": "pass", "data-folder": "fail"})
    full = _keep("2026-11-19T09:00:00Z", {"spawn-child": "pass", "data-folder": "pass"}, kind="full")
    other = _keep("2026-11-19T09:30:00Z", {"blender": "pass"})  # a pass that no newer report repeats
    newest = _keep("2026-11-19T13:00:00Z", {"spawn-child": "pass", "data-folder": "pass"})
    report_store.mark_reports([handed_in], "opened")
    report_store._prune_reports()
    kept = {path.stem for path in report_store.reports_dir().glob("*.json")}
    assert kept == {handed_in, failure, full, other, newest} and not kept & {old, smaller}


# - Whether the start check is needed -

OTHER = "ubuntu-26.04-arm64"  # a platform that is not the platform of CamApp
FINISHED = [("skellycam", "pass", None), ("camapp", "fail", "data-folder"), ("skellytracker", "pass", None)]


def test_t_cert_506_a_finished_start_check_on_this_platform_stops_the_start_check_for_each_version(base, monkeypatch):
    """ADR-KW7P: the record of a finished check, pass or fail, counts for its platform; the versions are a fact only.
    ADR-QF5F: the key of `platform_key()` equals `host.os.key` of the host block of the app."""
    assert start_check.start_check_needed()
    start_check.record_finished(FINISHED)
    assert not start_check.start_check_needed()
    record = json.loads((base / "certify" / "start-check.json").read_text(encoding="utf-8"))
    assert record["format"] == 2 and record["platform"] == start_check.platform_key() == app_module.current().host_block()["os"]["key"]
    assert record["results"] == [list(row) for row in FINISHED] and record["versions"] == start_check.version_set()
    versions = start_check.version_set()
    monkeypatch.setattr(start_check, "version_set", lambda: {**versions, "skellytracker": "9.9.9", "camapp": "9.9.9"})
    assert not start_check.start_check_needed(), "a new version does not lock"
    monkeypatch.setattr(start_check, "platform_key", lambda: OTHER)
    assert start_check.start_check_needed(), "another platform locks"


def test_t_cert_507_the_full_benchmark_needs_a_finished_check_on_this_platform_whose_freemocap_row_passed(base, monkeypatch):
    """Owner, Q79 and ADR-KW7P: a finished check releases the app, but only one whose row of the app passed, of any
    version, admits the full benchmark; so do a reviewed row and "nothing to check"."""
    start_check.record_finished(FINISHED)
    assert not start_check.start_check_needed() and start_check.start_check_needed(full=True)
    start_check.record_finished([("skellycam", "fail", "x"), ("camapp", "pass", None), ("skellytracker", "fail", "y")])
    assert not start_check.start_check_needed(full=True)
    versions = start_check.version_set()
    monkeypatch.setattr(start_check, "version_set", lambda: {**versions, "camapp": "9.9.9"})
    assert not start_check.start_check_needed(full=True), "any version"
    start_check.record_finished([("skellytracker", "fail", "crashed")])  # a crash of the check child (crash_record)
    assert not start_check.start_check_needed() and start_check.start_check_needed(full=True)
    _reviewed(monkeypatch, ({"platform": start_check.platform_key(), "kind": "full"},))
    assert not start_check.start_check_needed(full=True), "a reviewed row still admits the full benchmark"
    _reviewed(monkeypatch, ())
    monkeypatch.setattr(start_check, "_has_checks", lambda: False)
    assert not start_check.start_check_needed(full=True), "so does nothing to check"


def test_t_cert_508_a_record_with_malformed_rows_is_read_without_an_error(base):
    """A hand-edited record must not stop the status refresh, which would keep the app "still starting"."""
    start_check.record_path().parent.mkdir(parents=True)
    for results in ([{"camapp": "pass"}, "camapp", 7], {"camapp": "pass"}, None):
        start_check.record_path().write_text(json.dumps({"format": 2, "platform": "x", "results": results}), encoding="utf-8")
        assert start_check.stored_record() == ("x", False)


def test_t_cert_509_a_reviewed_row_for_this_platform_stops_the_start_check(base, monkeypatch):
    key = start_check.platform_key()
    _reviewed(monkeypatch, ({"platform": key, "kind": "quick"},))
    assert start_check.start_check_needed(), "only a full report gives a reviewed row"
    _reviewed(monkeypatch, ({"platform": OTHER, "kind": "full"},))
    assert start_check.start_check_needed(), "a row of another platform"
    _reviewed(monkeypatch, ({"platform": key, "kind": "full", "issue": 1, "reviewed": "2026-11-19"},))
    assert not start_check.start_check_needed()
    monkeypatch.setattr(start_check, "platform_key", lambda: None)
    _reviewed(monkeypatch, ({"platform": None, "kind": "full"},))
    assert start_check.start_check_needed(), "a null platform matches no reviewed row"


def test_t_cert_510_a_null_platform_is_recorded_as_null_and_does_not_lock_at_each_start(base, monkeypatch):
    """Owner, C23: the writer cannot read a part of the platform (format 3.10)."""
    monkeypatch.setattr(start_check, "platform_key", lambda: None)
    assert start_check.start_check_needed()
    start_check.record_finished(FINISHED)
    assert json.loads(start_check.record_path().read_text(encoding="utf-8"))["platform"] is None
    assert not start_check.start_check_needed()
    monkeypatch.setattr(start_check, "platform_key", lambda: OTHER)
    assert start_check.start_check_needed(), "a known platform is not the null one"


@pytest.mark.parametrize(("os", "key"), [
    ({"os_name": "Windows", "os_release": "11", "os_arch": "amd64", "build_family": "26300"}, "windows-11-x86_64"),
    ({"os_name": "Windows", "os_release": "10", "os_arch": "amd64", "build_family": "22000"}, "windows-11-x86_64"),
    ({"os_name": "Windows", "os_release": "10", "os_arch": "amd64", "build_family": "19045"}, "windows-10-x86_64"),
    ({"os_name": "Windows", "os_release": "11", "os_arch": "arm64", "build_family": "26100"}, "windows-11-arm64"),
    ({"os_name": "Darwin", "os_release": "24.1.0", "os_arch": "arm64", "build_family": "15"}, "macos-15-arm64"),
    ({"os_name": "Linux", "os_release": "6.8.0-45-generic", "os_arch": "x86_64", "build_family": "ubuntu-24.04"},
     "ubuntu-24.04-x86_64"),
    ({"os_name": "Linux", "os_release": "6.8.0", "os_arch": "aarch64", "build_family": "arch-"}, "arch-rolling-arm64"),
    ({"os_name": "Linux", "os_release": "6.8.0", "os_arch": "x86_64", "build_family": "opensuse-tumbleweed-20261201"},
     "opensuse-tumbleweed-20261201-x86_64"),
    ({"os_name": "Linux", "os_release": "6.8.0", "os_arch": "riscv64", "build_family": "debian-13"}, None),
    ({"os_name": "Windows", "os_release": "11", "os_arch": "amd64", "build_family": "None"}, None),
])
@pytest.mark.parametrize("entry", [{"report": {"checks": []}}, {"crashed": "posthoc-session"}], ids=["pass", "marker"])
def test_t_cert_511_an_old_record_counts_for_the_same_platform(base, monkeypatch, os, key, entry):
    """ADR-KW7P (owner, C3): a record written before format 2 (`versions`, `os`, and `report` or `crashed`) counts for
    its platform, of any version; only its `report` (a pass of the app) admits the full benchmark. A Windows feature
    update or a Linux kernel update keeps the platform. The old record is a record of FreeMoCap, as FreeMoCap wrote it."""
    old = {"versions": {"freemocap": "0.0.1", "skellycam": None, "skellytracker": "0.0.1"},
           "os": {**os, "freemocap": "0.0"}, **entry}
    start_check.record_path().parent.mkdir(parents=True)
    start_check.record_path().write_text(json.dumps(old), encoding="utf-8")
    assert start_check.stored_record() == (key, "report" in entry)
    monkeypatch.setattr(start_check, "platform_key", lambda: key)
    assert not start_check.start_check_needed()
    assert start_check.start_check_needed(full=True) is ("crashed" in entry)
    monkeypatch.setattr(start_check, "platform_key", lambda: OTHER)
    assert start_check.start_check_needed()


# - The job, in a real spawn child (the stand-ins are in a module that the child can import) -

def _manager(own, needed=True):
    flag = multiprocessing.Value("b", False)
    return StandInCheckManager(global_kill_flag=flag, worker_registry=WorkerRegistry(global_kill_flag=flag, worker_mode=WorkerMode.PROCESS),
                               read_status=lambda: (CertificationHost(), (), None, ()), read_start_needed=lambda: needed,
                               own_certify=own, certify=tracker_quick, camera_certify=camera_quick)


def _run_to_end(manager, cancel_when_running=False):
    packages = []
    manager.refresh()
    manager.start(pair=None, seconds_estimate=120, holds=lambda: ())
    deadline = time.monotonic() + 60
    while manager.running and time.monotonic() < deadline:
        if cancel_when_running:
            manager.cancel()
        time.sleep(0.3)
        manager.refresh()
        packages.append(manager.run and manager.run.package)
    assert not manager.running
    return packages


def test_t_cert_512_the_start_check_runs_each_package_records_freemocaps_pass_and_releases_the_ui(base):
    manager = _manager(own_pass)
    try:
        manager.refresh()
        assert manager.shared_state(()).start_required
        _run_to_end(manager)
        assert [(row.package, row.result, row.reason) for row in manager.start_results] == [
            ("skellycam", "fail", CAMERA_FAIL), ("camapp", "pass", None), ("skellytracker", "fail", "dml@x-0:video")]
        assert not manager.shared_state(()).start_required, "a finished check releases the UI, pass or fail"
        assert json.loads((base / "certify" / "start-check.json").read_text(encoding="utf-8"))["results"] == [
            ["skellycam", "fail", CAMERA_FAIL], ["camapp", "pass", None], ["skellytracker", "fail", "dml@x-0:video"]], \
            "one record at the end, with each package's row (ADR-KW7P)"
        # skellycam keeps no reports: its report joins the hand-in list of the app, unchanged, under a new file name
        (row,) = [row for row in report_store.pending_reports() if row["package"] == "skellycam"]
        assert row["has_failure"] and report_store.read_report(row["report_id"]) == camera_quick("quick", lambda m: None,
            None, test_media_dir=None, recording_folder=None, abandon=None)
    finally:
        manager.shutdown()


@pytest.mark.parametrize("own", [own_pass, own_fail])
def test_t_cert_513_the_lock_and_the_refusal_hold_until_the_last_package_of_the_required_start_check_ends(base, own):
    """The record is written only when the whole run ends (ADR-KW7P), so the end of the part of the app releases
    nothing."""
    record = base / "certify" / "start-check.json"
    manager = _manager(own)
    manager.read_start_needed = lambda: not record.exists()  # the store, as `start_check_needed` reads it
    manager.certify = tracker_until_released
    try:
        manager.refresh()
        manager.start(pair=None, seconds_estimate=60, holds=lambda: ())
        deadline = time.monotonic() + 60
        while not (manager.run and manager.run.package == "skellytracker"):
            assert time.monotonic() < deadline and manager.running
            time.sleep(0.1)
            manager.refresh()
        manager.status_changed()
        manager.refresh()
        assert manager.running and not record.exists(), "the part of the app ended, the run did not"
        assert manager.shared_state(()).start_required, "skellytracker's part still runs"
        for kind in ("cameras", "realtime", "posthoc"):
            with pytest.raises(StartRefused) as refused:
                manager.claim(kind)
            assert refused.value.detail["code"] == "start-check-required"
        (base / "release").touch()
        while manager.running:
            assert time.monotonic() < deadline
            time.sleep(0.1)
            manager.refresh()
        assert record.exists() and not manager.shared_state(()).start_required, "the whole start check ended"
        manager.release(manager.claim("cameras"))
    finally:
        manager.shutdown()


def test_t_cert_514_a_cancel_in_the_last_package_writes_no_record_and_keeps_the_lock_also_when_freemocaps_part_passed(base):
    """ADR-KW7P (owner, C4): only a run with no `cancelled` row counts."""
    record = base / "certify" / "start-check.json"
    manager = _manager(own_pass)
    manager.read_start_needed = lambda: not record.exists()
    manager.certify = tracker_until_cancelled
    try:
        manager.refresh()
        manager.start(pair=None, seconds_estimate=60, holds=lambda: ())
        deadline = time.monotonic() + 60
        while not (manager.run and manager.run.package == "skellytracker"):
            assert time.monotonic() < deadline and manager.running
            time.sleep(0.1)
            manager.refresh()
        manager.cancel()
        assert manager.running and manager.shared_state(()).start_required
        while manager.running:
            assert time.monotonic() < deadline
            time.sleep(0.1)
            manager.refresh()
        assert [(row.package, row.result, row.reason) for row in manager.start_results][1:] == [
            ("camapp", "pass", None), ("skellytracker", "not-run", "cancelled")]
        assert manager.shared_state(()).start_required and not record.exists()
    finally:
        manager.shutdown()


def test_t_cert_515_a_failed_freemocap_check_releases_the_ui_and_skips_the_start_check_on_this_platform(base):
    manager = _manager(own_fail)
    try:
        _run_to_end(manager)
        assert (manager.start_results[1].package, manager.start_results[1].result, manager.start_results[1].reason) == (
            "camapp", "fail", "data-folder")
        assert not manager.shared_state(()).start_required
        # a finished check, not a pass: not asked again at the next launch, but no gate of the full benchmark
        record = json.loads((base / "certify" / "start-check.json").read_text(encoding="utf-8"))
        assert record["results"][1] == ["camapp", "fail", "data-folder"]
        assert not start_check.start_check_needed() and start_check.start_check_needed(full=True)
    finally:
        manager.shutdown()


def _tracker_pass(level, progress, cancel, **options):
    return {"checks": [{"name": "cpu:video", "result": "pass"}], "evidence": {"reasons": []}}


def _camera_pass(level, progress, cancel, **options):
    return {"checks": [{"name": "detect", "result": "pass"}]}


def _own_raises(level, progress, cancel, **options):
    raise PermissionError("C:/private")


def _own_no_check(level, progress, cancel, **options):
    return {"checks": [], "evidence": {"reasons": []}}


@pytest.mark.parametrize(("own", "row"), [(_own_raises, ("camapp", "error", "PermissionError")),
                                          (_own_no_check, ("camapp", "not-run", "no-check"))])
def test_t_cert_516_a_run_whose_freemocap_part_raises_or_has_no_check_is_a_finished_run(base, own, row):
    """ADR-KW7P: any result counts when no row is `cancelled`; this closes the owner question Q80."""
    rows = (("skellycam", "pass", None), row, ("skellytracker", "pass", None))
    assert start_check_job(lambda message: None, multiprocessing.Event(), ui_remote=False, own_certify=own,
                           certify=_tracker_pass, camera_certify=_camera_pass)[:2] == ("start", rows)
    assert json.loads(start_check.record_path().read_text(encoding="utf-8"))["results"] == [list(row) for row in rows]
    assert not start_check.start_check_needed() and start_check.start_check_needed(full=True)


def test_t_cert_517_a_run_with_a_cancelled_row_writes_no_record(base):
    cancel = multiprocessing.Event()
    cancel.set()
    assert start_check_job(lambda message: None, cancel, ui_remote=False, own_certify=own_pass,
                           certify=_tracker_pass, camera_certify=_camera_pass)[:2] == ("start", (
        ("skellycam", "pass", None), ("camapp", "not-run", "cancelled"), ("skellytracker", "not-run", "cancelled")))
    assert not start_check.record_path().exists() and start_check.start_check_needed()


@pytest.mark.parametrize(("camera", "own", "first"), [(camera_quick, own_until_cancelled, ("skellycam", "fail", CAMERA_FAIL)),
                                                      (camera_until_cancelled, own_pass, ("skellycam", "not-run", "cancelled"))])
def test_t_cert_518_a_cancelled_start_check_keeps_the_ui_grey_and_skips_the_later_packages(base, camera, own, first):
    """A cancel in the part of skellycam (it runs first) skips the later parts; the lock stays."""
    manager = _manager(own)
    manager.camera_certify = camera
    try:
        _run_to_end(manager, cancel_when_running=True)
        assert [(row.package, row.result, row.reason) for row in manager.start_results] == [
            first, ("camapp", "not-run", "cancelled"), ("skellytracker", "not-run", "cancelled")]
        assert manager.shared_state(()).start_required
        assert not (base / "certify" / "start-check.json").exists()
    finally:
        manager.shutdown()


def test_t_cert_519_skellycam_that_raises_is_an_error_row_and_the_other_packages_still_run(base):
    def camera_raises(level, progress, cancel, **options):
        raise OSError("C:/private")

    def tracker(level, progress, cancel, **options):
        return {"checks": [{"name": "cpu:video", "result": "pass"}], "evidence": {"reasons": []}}
    assert start_check_job(lambda message: None, multiprocessing.Event(), ui_remote=False, own_certify=own_pass,
                           certify=tracker, camera_certify=camera_raises)[:2] == ("start", (
        ("skellycam", "error", "OSError"), ("camapp", "pass", None), ("skellytracker", "pass", None)))
    assert json.loads(start_check.record_path().read_text(encoding="utf-8"))["results"][0] == ["skellycam", "error", "OSError"]


@pytest.mark.parametrize(("cameras", "other_fail", "expected"), [
    ([(C922, "fail", "no-mjpg-mode"), (KIYO, "pass", None)], False, ("warning", ((C922, "no-mjpg-mode"),))),
    ([(C922, "partial", "camera-in-use"), (KIYO, "pass", None)], False, ("warning", ((C922, "camera-in-use"),))),  # Q313
    ([(C922, "fail", "no-mjpg-mode"), (KIYO, "fail", "rate-low")], False,  # Q312, Q318: no camera passed
     ("fail", ((C922, "no-mjpg-mode"), (KIYO, "rate-low")))),
    ([(C922, "fail", "no-mjpg-mode"), (KIYO, "skipped", "busy")], False,  # a busy camera did not pass
     ("fail", ((C922, "no-mjpg-mode"), (KIYO, "camera-in-use")))),
    ([(C922, "fail", "no-mjpg-mode"), (KIYO, "skipped", "reviewed")], False, ("warning", ((C922, "no-mjpg-mode"),))),
    ([(C922, "partial", "prior-check-failed"), (KIYO, "skipped", "busy")], False,  # Q316: no failed check
     ("warning", ((C922, "prior-check-failed"), (KIYO, "camera-in-use")))),
    ([(C922, "partial", "no-native-jpeg"), (KIYO, "pass", None)], False, ("pass", ())),  # Q314: a note for the team only
    ([(C922, "partial", "no-native-jpeg"), (KIYO, "fail", "rate-low")], False,  # the noted camera counts as passed
     ("warning", ((KIYO, "rate-low"),))),
    ([(C922, "fail", "no-mjpg-mode"), (KIYO, "pass", None)], True, ()),  # a failed check of no camera keeps the result
    ([(KIYO, "pass", None)], False, ()),
    ([], False, ()),  # no camera: as before
])
def test_t_cert_520_the_dialog_shows_each_camera_that_is_not_usable_as_a_warning_or_a_fail(cameras, other_fail, expected):
    """A failed, partial or busy camera is a warning when another camera passed or no camera has a failed check, and a
    fail when no camera passed; a camera with only codes that are notes for the team passed; a failed check of no
    camera keeps the result (owner, Q312 to Q316, Q318; ADR-3BJ7)."""
    shown = start_check.camera_presentation(_camera_report(*cameras, other_fail=other_fail))
    assert shown == ((expected[0], tuple(StartCheckCamera(*camera) for camera in expected[1])) if expected else ())


def test_t_cert_521_the_codes_that_are_notes_for_the_team_are_the_same_in_the_ui():
    """The report pop-up reads the same codes (`CAMERA_INFO_CODES` of `report-markdown.ts`; owner, Q314)."""
    from pathlib import Path
    ui = Path(__file__).parents[3] / "skellycam-ui"
    # The folder of the app, or the package `@skellycam/certify` after step 4 of specs/shared-packages.md.
    (found, *_) = [*ui.glob("packages/certify/**/report-markdown.ts"), *ui.glob("src/certify-app/report-markdown.ts")]
    text = found.read_text(encoding="utf-8")
    listed = re.search(r"CAMERA_INFO_CODES: ReadonlySet<string> = new Set\(\[([^\]]*)\]", text).group(1)
    assert set(re.findall(r"'([a-z-]+)'", listed)) == start_check.INFO_CODES


def test_t_cert_522_the_skellycam_row_carries_how_the_dialog_shows_its_cameras_and_keeps_its_result(base):
    cameras = (StartCheckCamera(C922, "no-mjpg-mode"),)
    assert start_check_job(lambda message: None, multiprocessing.Event(), ui_remote=False, own_certify=own_pass,
                           certify=tracker_quick, camera_certify=camera_warned)[1][0] == (
        "skellycam", "fail", "cam.0:rate", (), "warning", cameras)
    manager = _manager(own_pass)
    manager.camera_certify = camera_warned
    try:
        _run_to_end(manager)
        assert (manager.start_results[0].camera_outcome, manager.start_results[0].cameras) == ("warning", cameras)
        assert manager.start_results[0].result == "fail", "the report's result stays; only the dialog shows a warning"
        assert not manager.shared_state(()).start_required
    finally:
        manager.shutdown()


def test_t_cert_523_keep_report_keeps_a_report_with_a_pass_or_fail_unchanged_and_no_other(base):
    report = camera_quick("quick", lambda message: None, None, test_media_dir=None, recording_folder=None, abandon=None)
    report_store.keep_report(report)
    report_store.keep_report({**report, "checks": [{"name": "detect", "result": "not-run", "reason": "cancelled"}]})
    (path,) = report_store.reports_dir().glob("*.json")
    assert report_store.REPORT_ID.match(path.stem) and json.loads(path.read_text(encoding="utf-8")) == report
    assert "id" not in report, "the report is not changed"
    own = {**report, "id": "a-report-id", "package": {"name": "camapp"}}
    report_store.keep_report(own)
    assert report_store.read_report("a-report-id") == own


def test_t_cert_524_every_start_is_refused_while_the_start_check_runs_and_it_is_refused_while_work_runs(base):
    manager = _manager(own_until_cancelled)
    try:
        with pytest.raises(StartRefused) as refused:
            manager.start(pair=None, seconds_estimate=1,
                          holds=lambda: (PipelineHold("cameras", "g1"),))
        assert refused.value.detail["code"] == "pipelines-running"
        manager.start(pair=None, seconds_estimate=1, holds=lambda: ())
        with pytest.raises(StartRefused) as refused:
            manager.claim("recording")
        assert refused.value.detail["code"] == "quick-check-running"
        assert refused.value.detail["message"].startswith("The start check is running")
        assert refused.value.detail["run"]["execution_provider"] is None
    finally:
        manager.shutdown()


def test_t_cert_525_gated_starts_are_refused_until_the_first_status_read_and_the_check_can_start(base):
    manager = _manager(own_until_cancelled, needed=False)
    try:
        for kind in ("cameras", "realtime", "posthoc"):
            with pytest.raises(StartRefused) as refused:
                manager.claim(kind)
            assert refused.value.detail == {"code": "start-check-required",
                                            "message": "CamApp is still starting; try again in a moment."}
        manager.release(manager.claim("recording"))  # only the gated kinds wait for the first read
        manager.refresh()
        manager.release(manager.claim("cameras"))  # this machine needs no start check
    finally:
        manager.shutdown()
    unread = _manager(own_until_cancelled)
    try:
        unread.start(pair=None, seconds_estimate=1, holds=lambda: ())
        assert unread.running, "the start check stays startable before the first read"
    finally:
        unread.shutdown()


def test_t_cert_526_camera_and_pipeline_starts_are_admitted_once_the_start_check_is_not_required(base):
    for manager in (_manager(own_pass, needed=False), _manager(own_pass)):
        manager.refresh()
        manager.start_released = manager.start_released or manager.start_required  # a start check ended other than by a cancel
        assert not manager.shared_state(()).start_required
        for kind in ("cameras", "realtime", "posthoc"):
            manager.release(manager.claim(kind))


def test_t_cert_527_the_camera_connect_route_is_refused_while_the_start_check_is_required_and_detect_stays_open(base, monkeypatch):
    from fastapi import APIRouter
    from skellycam.certify_app.quick_check_router import camera_starts_admitted
    manager = _manager(own_pass)
    manager.refresh()
    _values(monkeypatch, manager=lambda: manager)
    cameras = APIRouter(prefix="/camera")  # stand-ins at the paths of skellycam, gated as an app gates its camera router
    for path in ("/group/apply", "/detect"):
        cameras.add_api_route(path, lambda: "ran", methods=["POST"])
    app = FastAPI()
    app.include_router(cameras, prefix="/skellycam", dependencies=[camera_starts_admitted])
    client = TestClient(app)
    refused = client.post("/skellycam/camera/group/apply")
    assert refused.status_code == 409 and refused.json()["detail"]["message"] == (
        "CamApp must finish its system checks before cameras can start.")
    assert client.post("/skellycam/camera/detect").json() == "ran"
    manager.start_released = True
    assert client.post("/skellycam/camera/group/apply").json() == "ran"
    assert manager.claims == []


def test_t_cert_528_a_camera_detect_is_refused_only_while_a_check_that_opens_the_cameras_runs(base, monkeypatch):
    from fastapi import APIRouter
    from skellycam.certify_app.quick_check_router import camera_starts_admitted
    from skellycam.certify_app.state import CertificationPair
    manager = _manager(own_pass, needed=False)
    manager.refresh()
    _values(monkeypatch, manager=lambda: manager)
    cameras = APIRouter(prefix="/camera")  # a stand-in at the path of skellycam, gated as an app gates its camera router
    cameras.add_api_route("/detect", lambda: "ran", methods=["POST"])
    app = FastAPI()
    app.include_router(cameras, prefix="/skellycam", dependencies=[camera_starts_admitted])
    client = TestClient(app)
    for run in (CertificationRun(), CertificationRun(level="full")):  # the start check, the full benchmark
        manager.run = run
        refused = client.post("/skellycam/camera/detect")
        assert refused.status_code == 409 and refused.json()["detail"]["code"] == "quick-check-running"
    manager.run = CertificationRun(items=(CertificationPair("dml", "x-0"),))  # a pair check opens no camera
    assert client.post("/skellycam/camera/detect").json() == "ran"
    manager.run = None  # the check ended: the refusal answered one request and left no gate
    assert client.post("/skellycam/camera/detect").json() == "ran"
    assert manager.claims == []


# - Routes -

def test_t_cert_529_the_start_check_routes_give_each_packages_plan_and_start_or_refuse(camapp, monkeypatch):
    """The values of CamApp are stand-ins: the plan of each package, the hung cameras and the wedged cameras
    `{camera_id: (name, code)}`. The routes only read them."""
    from skellycam.certify_app import quick_check_router as module
    camera_plan = {  # a stand-in: the real plan lists the cameras
        "package": "skellycam", "kind": "quick", "seconds_estimate": 30, "total": 4, "risks": [], "downloads": [],
        "system_changes": [], "questions": [], "details": {"checks": ["detect", CAMERA_FAIL]}}
    tracker_plan = {
        "package": "skellytracker", "kind": "quick", "seconds_estimate": 90, "total": 6, "downloads": [], "system_changes": [],
        "questions": [], "details": {"execution_providers": ["dml"], "checks": ["dml@x-0"], "not_run": {}}}
    started = []

    def start(**kwargs):
        if kwargs["holds"]():
            raise StartRefused(409, {"code": "pipelines-running", "message": "busy", "gpu_held_by": []})
        started.append(kwargs)
        return CertificationRun(seconds_estimate=kwargs["seconds_estimate"])

    application, hung, failures = SimpleNamespace(holds=()), set(), {}
    _values(monkeypatch, plans=lambda level, **options: (camera_plan, camapp_values.PLAN, tracker_plan),
            manager=lambda: SimpleNamespace(start=start), holds=lambda: application.holds,
            hung_cameras=lambda: hung, wedged_cameras=lambda: failures)
    app = FastAPI()
    app.include_router(module.quick_check_router)
    client = TestClient(app)
    plan = client.get("/certify/start_check/plan").json()
    assert [(row["package"], row["checks"], row["total"], row["risks"]) for row in plan["packages"]] == [
        ("skellycam", ["detect", CAMERA_FAIL], 4, []),
        ("camapp", camapp_values.PLAN["details"]["checks"], camapp_values.PLAN["total"], []),
        ("skellytracker", ["dml@x-0"], 6, [])]  # the plan's total, not its count of pairs
    application.holds = (PipelineHold("realtime", "rt1"),)
    assert client.post("/certify/start_check").status_code == 409
    application.holds = ()
    hung.add(2)
    refused = client.post("/certify/start_check")
    assert (refused.status_code, refused.json()["detail"]) == (409, {"code": "camera-not-responding", "camera_ids": ["2"],
        "message": "The quick check cannot start: a camera stopped responding (2). Replug it. If the quick check is still "
        "refused, start CamApp again."})
    assert hung == {2}, "read only: the app owns the set"
    hung.clear()
    failures["cam-1"] = ("Kiyo Pro", "stalled")  # a camera stalled, then the person pressed Close
    wedged = client.post("/certify/start_check")
    assert (wedged.status_code, wedged.json()["detail"]) == (409, {"code": "camera-wedged", "camera_ids": ["cam-1"],
        "message": "The quick check cannot start: camera Kiyo Pro (stalled) stopped sending images. Replug it, turn it on "
        "again, then start the quick check again."})
    assert failures == {"cam-1": ("Kiyo Pro", "stalled")}, "read only: the app owns the failures"
    failures["cam-1"] = ("", "stalled")  # a camera that no open group showed: no name, and never its id
    assert client.post("/certify/start_check").json()["detail"]["message"] == (
        "The quick check cannot start: a camera (stalled) stopped sending images. Replug it, turn it on again, then start "
        "the quick check again.")
    del failures["cam-1"]
    failures["cam-3"] = ("", "hung")
    failures["cam-2"] = ("Kiyo Pro", "stalled")  # a failed camera of the open group "g"
    application.holds = (PipelineHold("cameras", "g"),)
    both = client.post("/certify/start_check").json()["detail"]
    assert (both["code"], both["camera_ids"], both["message"]) == ("camera-wedged", ["cam-2", "cam-3"],
        "The quick check cannot start: camera Kiyo Pro (stalled) and a camera (hung) stopped sending images. Replug "
        "them, turn them on again, then start the quick check again."), "the open group's camera is named, not only pipelines-running"
    failures["cam-4"] = ("C930e", "not-killed")  # its process could not be killed: only a restart helps
    cut = client.post("/certify/start_check").json()["detail"]
    assert (cut["code"], cut["camera_ids"], cut["message"]) == ("camera-wedged", ["cam-2", "cam-3", "cam-4"],
        "The quick check cannot start: camera C930e (not-killed) could not be closed. Restart the computer, then start "
        "the quick check again."), "a restart frees each camera, so the answer names only the one that needs it"
    del failures["cam-4"]
    assert started == []
    failures.clear()  # a replug and a new apply clear the failures
    application.holds = ()
    accepted = client.post("/certify/start_check")
    assert accepted.status_code == 202 and accepted.json()["items"] == []
    assert accepted.json()["seconds_estimate"] == 30 + camapp_values.PLAN["seconds_estimate"] + 90  # the plans' estimates
    assert started[0]["pair"] is None and started[0]["ui_remote"] is True  # the test client's host is not loopback
    assert client.post("/certify/start_check", json={"blenderExePath": "C:/Blender/blender.exe"}).status_code == 202
    assert started[0]["blender_exe_path"] is None and started[1]["blender_exe_path"] == "C:/Blender/blender.exe"


def test_t_cert_530_the_start_route_answers_reporting_off_with_no_relay_address(camapp, monkeypatch):
    """ADR-P1MS: with no relay address certify is off, so the start route refuses (409 `reporting-off`) and starts
    nothing; with one it starts (T-CERT-529)."""
    from skellycam.certify_app import quick_check_router as module
    started = []
    _values(monkeypatch, plans=lambda level, **options: (camapp_values.PLAN,),
            manager=lambda: SimpleNamespace(start=lambda **kwargs: started.append(kwargs) or CertificationRun(
                seconds_estimate=kwargs["seconds_estimate"])),
            holds=lambda: (), hung_cameras=lambda: set(), wedged_cameras=lambda: {})
    app = FastAPI()
    app.include_router(module.quick_check_router)
    client = TestClient(app)
    assert client.post("/certify/start_check").status_code == 202 and len(started) == 1
    monkeypatch.delenv("CAMAPP_CERTIFY_RELAY_URL")
    refused = client.post("/certify/start_check")
    assert refused.status_code == 409 and refused.json()["detail"]["code"] == "reporting-off" and len(started) == 1
