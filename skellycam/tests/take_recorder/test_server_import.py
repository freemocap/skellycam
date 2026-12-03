"""The import of the server and the close name of FreeMoCap (specs/recorder.md 9.4, Q1099, Q1102 [ADR-3M79]).

The server imports and starts without PortAudio: only the microphone detection imports `sounddevice`, in its body.
`close_camera_groups` is the one name of the old imports of FreeMoCap that stays.
"""

import subprocess
import sys
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

# `None` in `sys.modules` makes each import of `sounddevice` raise ImportError, as when PortAudio is missing.
NO_PORTAUDIO_CHILD = """
import multiprocessing
import sys
sys.modules["sounddevice"] = None
import skellycam.__main__
from fastapi.testclient import TestClient
from skellylogs.configure_logging import _register_custom_levels
_register_custom_levels()  # `logger.api` of the route list, as the conftest fixture `logging_runtime` does
from skellycam.app import create_fastapi_app
from skellycam.core.ipc.process_management.managed_worker import WorkerMode
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
kill = multiprocessing.Value("b", False)
app = create_fastapi_app(global_kill_flag=kill,
                         worker_registry=WorkerRegistry(global_kill_flag=kill, worker_mode=WorkerMode.THREAD))
assert TestClient(app).get("/health").status_code == 200  # no `with`: no lifespan
print("STARTED")
"""


def test_the_server_imports_and_starts_without_portaudio():
    """9.4 item 1 [U Q1099]: with `sounddevice` unimportable, the server modules import and the app answers."""
    process = subprocess.run([sys.executable, "-c", NO_PORTAUDIO_CHILD], cwd=REPO_ROOT, capture_output=True,
                             text=True, timeout=120)
    assert process.returncode == 0, process.stderr[-3000:]
    assert "STARTED" in process.stdout


def test_the_microphone_detection_loads_sounddevice_on_demand(monkeypatch):
    """9.4 item 1 [U Q1099]: when `sounddevice` is present, the detection lists its real inputs, once per name."""
    from skellycam.core.device_detection.detect_microphone_devices import get_available_microphones

    devices = [dict(name="Speakers", max_input_channels=0), dict(name="USB Microphone", max_input_channels=1),
               dict(name="Stereo Mix", max_input_channels=2), dict(name="usb  microphone", max_input_channels=1)]
    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(query_devices=lambda: devices))
    assert get_available_microphones() == {1: "USB Microphone"}


def test_close_camera_groups_is_the_close_before_exit():
    """9.4 item 2 [U Q1102]: FreeMoCap's `close_camera_groups` is the same callable as our close before exit."""
    from skellycam.core.camera_group import camera_group_manager

    assert camera_group_manager.close_camera_groups is camera_group_manager.close_camera_groups_before_exit
