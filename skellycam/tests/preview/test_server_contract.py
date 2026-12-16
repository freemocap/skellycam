"""The server contract (specs/preview-4b.md 5.10): T-PRV-74 and T-PRV-75."""

import subprocess
import sys
from pathlib import Path

from skellycam.core.camera_group.camera_status import (
    FAILED_STATES,
    GATE_STATES,
    NO_CHANGE_STATES,
    SEARCHABLE_STATES,
    SETTLED_STATES,
    STATES,
)

ROOT = Path(__file__).resolve().parents[3]
TOOL = Path(__file__).with_name("write_server_messages_fixture.py")
FIXTURE = TOOL.with_name("server-messages.json")


def test_t_prv_74_each_server_message_is_the_recorded_text():
    """Each HTTP body, `app_state`, `capture_timings` and `/openapi.json` keeps each byte of the recorded fixture."""
    before = FIXTURE.read_bytes()
    run = subprocess.run([sys.executable, str(TOOL), "--check"], cwd=ROOT, capture_output=True, text=True)
    assert FIXTURE.read_bytes() == before, "--check wrote the tracked file"
    assert run.returncode == 0, run.stdout + run.stderr


def test_t_prv_75_the_order_of_the_states_is_the_order_of_the_shared_memory_index():
    """`CameraStatus.state_index` is an index into STATES in each process: a new order would change each stored state."""
    assert STATES == ("starting", "waiting", "failed", "checking", "too_slow", "ready", "recording", "dead",
                      "adjusting")


def test_t_prv_75_each_named_set_of_states_holds_only_states():
    """A misspelt state in a set would match no camera, and nothing else would fail."""
    for named in (FAILED_STATES, GATE_STATES, NO_CHANGE_STATES, SEARCHABLE_STATES, SETTLED_STATES):
        assert named and set(named) <= set(STATES), named

