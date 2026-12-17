"""The shared check manager of `skellycam/certify_app/quick_check.py` with the check of one item.

The job runs in a real spawn child with a stand-in for the `certify` of the item. The tests cover the progress, the
result, the cancel, the heartbeat, a crash, an error, the shutdown and the busy rule both ways. The app is the fake
second app "CamApp" (`camapp_values.py`). `ItemCheckManager` stands for the manager of an app with a check of one item
(FreeMoCap: `QuickCheckManager`). The tests come from FreeMoCap `freemocap/tests/test_quick_check.py` at `0766df7b`.
"""
import multiprocessing
import threading
import time
from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from skellycam.certify_app.quick_check import CheckManager, StartRefused
from skellycam.certify_app.state import CertificationPair, PipelineHold
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.tests.certify import certify_app_quick_check_stand_ins as stand_ins
from skellycam.tests.certify.certify_app_quick_check_stand_ins import (
    DEVICE, EP, certify_crash, certify_fail, certify_pass, certify_raise, certify_until_cancelled,
)


@dataclass
class ItemCheckManager(CheckManager):
    """The shared check manager with a check of one item, as an app gives it."""
    last_result: object = None
    certify: object = None  # a module-level stand-in for the `certify` of the item

    def item_ended(self, pair: CertificationPair, result: tuple) -> None:
        self.last_result = SimpleNamespace(result=result[0], reason=result[1])

    def item_job(self, pair: CertificationPair, options: dict) -> tuple:
        return stand_ins.pair_job, {"execution_provider": pair.execution_provider, "device_key": pair.device_key,
                                    "detector_type": options["detector_type"], "certify": self.certify}


@pytest.fixture
def manager(camapp):
    registry = WorkerRegistry(global_kill_flag=multiprocessing.Value("b", False), worker_mode=WorkerMode.PROCESS)
    reads = []
    created = ItemCheckManager(global_kill_flag=multiprocessing.Value("b", False), worker_registry=registry,
                               read_status=lambda: reads.append(time.monotonic()) or ("host", (), None, ()))
    created.status_reads = reads
    yield created
    created.shutdown()


def _start(manager, certify, holds=()):
    manager.certify = certify
    return manager.start(pair=CertificationPair(EP, DEVICE), detector_type="rtmpose",
                         seconds_estimate=42, holds=holds if callable(holds) else lambda: holds)


def _until_ended(manager, timeout=60.0):
    runs = []
    deadline = time.monotonic() + timeout
    while manager.running and time.monotonic() < deadline:
        manager.refresh()
        runs.append(manager.run)
        time.sleep(0.5)  # the collector's period
    assert not manager.running, "the check did not end"
    return runs


def test_t_cert_492_a_passed_check_keeps_the_newest_progress_and_rereads_the_store_at_once(manager):
    run = _start(manager, certify_pass)
    assert (run.state, run.done, run.total, run.seconds_estimate) == ("starting", 0, None, 42)
    reads_before = len(manager.status_reads)
    runs = _until_ended(manager)
    seen = [r for r in runs if r is not None]
    assert all(r.done <= 5 and r.total in (None, 5) for r in seen)
    assert len({(r.state, r.done) for r in seen}) < 40  # the child sent 40 complete states; only the newest is kept
    assert manager.last_result.result == "pass" and manager.last_result.reason is None
    assert manager.run is None
    assert len(manager.status_reads) > reads_before  # the store is read again when the check ends


def test_t_cert_493_a_failed_check_reports_skellytrackers_reason(manager):
    _start(manager, certify_fail)
    _until_ended(manager)
    assert (manager.last_result.result, manager.last_result.reason) == ("fail", "probe-l3-failed")


def test_t_cert_494_cancel_stops_the_check_and_its_report_says_cancelled(manager):
    _start(manager, certify_until_cancelled)
    deadline = time.monotonic() + 60
    while manager.run.done == 0 and time.monotonic() < deadline:  # the child is running certify()
        manager.refresh()
        time.sleep(0.2)
    assert manager.cancel().items == (CertificationPair(EP, DEVICE),)
    _until_ended(manager, timeout=10)
    assert (manager.last_result.result, manager.last_result.reason) == ("not-run", "cancelled")


def test_t_cert_495_the_heartbeat_counts_up_while_the_check_process_lives_with_no_progress_and_stops_at_its_end(manager):
    """ADR-X57J: `run.heartbeat` is the "still running" signal; with no new progress the run still changes."""
    manager.heartbeat_seconds = 0.3
    _start(manager, certify_until_cancelled)
    assert manager.run.heartbeat == 0
    deadline = time.monotonic() + 60
    while manager.run.done == 0 and time.monotonic() < deadline:  # its one progress message came
        manager.refresh()
        time.sleep(0.1)
    beats = manager.run.heartbeat
    for _ in range(8):
        time.sleep(0.1)
        manager.refresh()
    assert manager.run.done == 1 and manager.run.heartbeat >= beats + 2
    before = manager.run.heartbeat
    manager.refresh()
    manager.refresh()
    assert manager.run.heartbeat <= before + 1, "one beat each period, not one each refresh"
    manager.cancel()
    _until_ended(manager, timeout=10)
    assert manager.run is None and manager.job is None


def test_t_cert_496_a_child_that_dies_is_a_crash_and_frees_the_slot(manager):
    _start(manager, certify_crash)
    _until_ended(manager)
    assert manager.last_result.result == "crashed" and manager.last_result.reason == "exit-code-3"
    _start(manager, certify_fail)  # the slot is free again
    _until_ended(manager)


def test_t_cert_497_an_error_in_certify_sends_only_its_class_name(manager):
    _start(manager, certify_raise)
    _until_ended(manager)
    assert (manager.last_result.result, manager.last_result.reason) == ("error", "RuntimeError")


def test_t_cert_498_one_check_at_a_time(manager):
    _start(manager, certify_until_cancelled)
    with pytest.raises(StartRefused) as again:
        _start(manager, certify_fail)
    assert again.value.detail["code"] == "quick-check-running"


def test_t_cert_499_backend_shutdown_ends_the_check_and_its_process(manager):
    _start(manager, certify_until_cancelled)
    worker = manager.job.worker
    manager.shutdown()
    assert not worker.is_alive() and not manager.running and manager.run is None


def test_t_cert_500_the_run_refuses_new_work_until_the_exit_has_ended_the_check(manager, monkeypatch):
    """The child can hold the cameras until `job.end()` returns (up to its grace), so the run stays set until then."""
    _start(manager, certify_until_cancelled)
    job, seen = manager.job, []
    end = job.end

    def end_and_look():
        seen.append(manager.run is not None)
        with pytest.raises(StartRefused):
            manager.refuse_pipeline_start("cameras")
        end()
    monkeypatch.setattr(job, "end", end_and_look)
    manager.shutdown()
    assert seen == [True] and manager.run is None


# - The busy rule: no check while other work runs, and every start of work is refused while a check runs -

def test_t_cert_501_a_check_is_refused_while_a_pipeline_runs_and_names_it(manager):
    with pytest.raises(StartRefused) as refused:
        _start(manager, certify_fail, holds=(PipelineHold("posthoc", "abc123"),))
    assert refused.value.status == 409 and refused.value.detail["code"] == "pipelines-running"
    assert refused.value.detail["gpu_held_by"] == [{"kind": "posthoc", "id": "abc123"}]
    assert not manager.running


def test_t_cert_502_an_admitted_start_refuses_a_check_until_it_returns(manager):
    with manager.admit("sync"):
        with pytest.raises(StartRefused) as refused:
            _start(manager, certify_fail, holds=lambda: tuple(manager.claims))
        assert refused.value.detail["gpu_held_by"] == [{"kind": "sync", "id": "starting"}]
    assert manager.claims == []
    _start(manager, certify_fail, holds=lambda: tuple(manager.claims))
    _until_ended(manager)


def test_t_cert_503_a_start_and_a_check_admitted_at_once_cannot_both_get_through(manager):
    """H2: the check has read what runs (nothing) and not yet registered when a start asks. Without the shared
    admission lock the start is admitted at once and both run."""
    read, proceed, outcomes = threading.Event(), threading.Event(), {}

    def holds():
        snapshot = tuple(manager.claims)
        read.set()
        proceed.wait(10)
        return snapshot

    def outcome(name, attempt):
        try:
            attempt()
            outcomes[name] = "admitted"
        except StartRefused as error:
            outcomes[name] = error.detail["code"]

    check = threading.Thread(target=outcome, args=("check", lambda: _start(manager, certify_until_cancelled, holds)))
    check.start()
    assert read.wait(10)
    work = threading.Thread(target=outcome, args=("sync", lambda: manager.claim("sync")))
    work.start()
    work.join(0.5)
    proceed.set()
    check.join(60)
    work.join(10)
    assert outcomes == {"check": "admitted", "sync": "quick-check-running"}
    assert manager.claims == []
