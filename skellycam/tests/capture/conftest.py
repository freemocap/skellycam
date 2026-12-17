"""Run rules of the capture tests (specs/windows-capture.md, section 16.1).

- `camera_hardware`: skipped unless `SKELLYCAM_HARDWARE=1`. The user gives the word. Also skipped after the first
  wedge or failed restore of the run (ADR-JHK0 rule 8, `STOPPED` of `capture_hardware.py`). Each item of the Kiyo Pro
  comes after each other item of the run, also with `--lf` or `--ff`. After a bounded call that did not return in this
  process, the session ends hard, as the camera process does.
- `capture_local`: the Windows development machine only; the CI jobs leave it out (section 15).

The markers are registered in `pyproject.toml`.
"""

import os
import sys

import pytest

HARDWARE = os.environ.get("SKELLYCAM_HARDWARE", "") == "1"


@pytest.fixture(autouse=True)
def no_camera_auto_exposure(monkeypatch):
    """T-REQ-15 (specs/camera-requests.md 1.1, 1.3 item 7), for each test of this folder: a spy on `set_controls` of
    each fake in this process. No exposure set has `auto=True`, except the restore at the close (unix-capture.md
    4.7) [K4]."""
    import threading

    from skellycam.tests.capture.fake_source import FakeSource

    seen, in_close = [], threading.local()
    set_controls, close = FakeSource.set_controls, FakeSource.close

    def spy_set(source, changes):
        setting = changes.get("exposure")
        if setting is not None and setting.auto and not getattr(in_close, "on", False):
            seen.append((source.camera_id, setting))
        return set_controls(source, changes)

    def spy_close(source, restore=True, keep=()):
        in_close.on = True
        try:
            return close(source, restore, keep)
        finally:
            in_close.on = False

    monkeypatch.setattr(FakeSource, "set_controls", spy_set)
    monkeypatch.setattr(FakeSource, "close", spy_close)
    yield seen
    assert not seen, f"an exposure set with auto=True outside the close restore: {seen}"


def pytest_runtest_setup(item):
    """ADR-JHK0 rule 8: after the first wedge or failed restore of the run, each later hardware test is skipped."""
    if "camera_hardware" in item.keywords:
        from skellycam.tests.capture.capture_hardware import STOPPED

        if STOPPED:
            pytest.skip(f"the hardware tests of this run stopped (ADR-JHK0 rule 8): {STOPPED[0]}")


def kiyo_pro_item(item) -> bool:
    """A hardware item whose `label` parameter is the Kiyo Pro."""
    callspec = getattr(item, "callspec", None)
    return "camera_hardware" in item.keywords and callspec is not None and callspec.params.get("label") == "Kiyo Pro"


def pytest_collection_modifyitems(config, items):
    if HARDWARE:
        return
    skip = pytest.mark.skip(reason="hardware test: runs only with SKELLYCAM_HARDWARE=1 (spec 16.1)")
    for item in items:
        if "camera_hardware" in item.keywords:
            item.add_marker(skip)


@pytest.hookimpl(tryfirst=True)
def pytest_collection_finish(session):
    """ADR-JHK0 rule 8 (the Kiyo Pro last): a stable sort that puts each Kiyo Pro item after each other item of the
    run. This hook comes after each `pytest_collection_modifyitems`, so the sort also wins over the order of `--lf` and
    `--ff` (a wrapper of the cacheprovider), and it comes before the list of `--collect-only`."""
    session.items[:] = sorted(session.items, key=kiyo_pro_item)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_sessionfinish(session, exitstatus):
    """M1: after a bounded call that did not return in this process (a hung call of an in-process source), the
    stuck thread and its COM pointers can block the exit with the camera held. After each other end step (the
    summary too), flush the output and end the process with the exit status, as the camera process does (6.6). Only
    in a hardware run: the fake hang tests of the quick set abandon calls on purpose, and their run ends as usual."""
    result = yield
    bounded = sys.modules.get("skellycam.core.camera.capture.bounded")  # the counter of each bounded call, no COM
    if HARDWARE and bounded is not None and bounded.abandoned() > 0:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(int(session.exitstatus))
    return result
