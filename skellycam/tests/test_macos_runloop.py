"""Tests for the macOS main CFRunLoop drain helper used for camera hotplug."""
import sys
import threading
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from skellycam.core.device_detection import macos_runloop
from skellycam.core.device_detection.macos_runloop import drain_macos_main_run_loop


@pytest.mark.parametrize("platform_name", ["win32", "linux"])
def test_drain_noop_off_macos(monkeypatch, platform_name):
    loader = MagicMock()
    monkeypatch.setattr(macos_runloop.sys, "platform", platform_name)
    monkeypatch.setattr(macos_runloop, "_load_core_foundation", loader)

    assert drain_macos_main_run_loop() == 0
    loader.assert_not_called()


def test_drain_noop_on_worker_thread(monkeypatch):
    loader = MagicMock()
    monkeypatch.setattr(macos_runloop.sys, "platform", "darwin")
    monkeypatch.setattr(macos_runloop, "_load_core_foundation", loader)

    results: list[int] = []
    worker = threading.Thread(target=lambda: results.append(drain_macos_main_run_loop()))
    worker.start()
    worker.join()

    assert results == [0]
    loader.assert_not_called()


def test_drain_processes_ready_sources_until_idle(monkeypatch):
    fake_mode = object()
    cf = SimpleNamespace(CFRunLoopRunInMode=MagicMock(side_effect=[4, 4, 3]))
    monkeypatch.setattr(macos_runloop.sys, "platform", "darwin")
    monkeypatch.setattr(macos_runloop, "_load_core_foundation", lambda: (cf, fake_mode))

    assert drain_macos_main_run_loop() == 2
    assert cf.CFRunLoopRunInMode.call_count == 3
    for call in cf.CFRunLoopRunInMode.call_args_list:
        assert call.args == (fake_mode, 0.0, True)


def test_drain_respects_max_iterations_cap(monkeypatch):
    fake_mode = object()
    cf = SimpleNamespace(CFRunLoopRunInMode=MagicMock(return_value=4))
    monkeypatch.setattr(macos_runloop.sys, "platform", "darwin")
    monkeypatch.setattr(macos_runloop, "_load_core_foundation", lambda: (cf, fake_mode))

    assert drain_macos_main_run_loop(max_iterations=5) == 5
    assert cf.CFRunLoopRunInMode.call_count == 5


def test_drain_swallows_corefoundation_errors(monkeypatch):
    fake_mode = object()
    cf = SimpleNamespace(CFRunLoopRunInMode=MagicMock(side_effect=OSError("boom")))
    monkeypatch.setattr(macos_runloop.sys, "platform", "darwin")
    monkeypatch.setattr(macos_runloop, "_load_core_foundation", lambda: (cf, fake_mode))

    assert drain_macos_main_run_loop() == 0


@pytest.mark.skipif(sys.platform != "darwin", reason="CoreFoundation is macOS-only")
def test_drain_runs_real_corefoundation_on_macos_main_thread():
    assert drain_macos_main_run_loop() >= 0
