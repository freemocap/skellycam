"""The server contract (specs/preview-4b.md 5.10): T-PRV-74 and T-PRV-75."""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, TypedDict, get_args

import pytest
from pydantic import TypeAdapter

from skellycam.api import server_contract as contract
from skellycam.core.camera.capture.camera_loop import SEARCH_WARNINGS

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


def test_t_prv_75_set_state_gives_back_each_state_and_no_state():
    """A camera with no state yet must not read as `starting` in another process."""
    from skellycam.core.camera_group.camera_status import CameraStatus

    status = CameraStatus()
    assert status.state is None
    for state in (*STATES, None):
        status.set_state(state)
        assert status.state == state


def test_t_prv_75_each_named_set_of_states_holds_only_states():
    """A misspelt state in a set would match no camera, and nothing else would fail."""
    for named in (FAILED_STATES, GATE_STATES, NO_CHANGE_STATES, SEARCHABLE_STATES, SETTLED_STATES):
        assert named and set(named) <= set(STATES), named


class _ErrorBody(TypedDict):
    """The body of an HTTP error of FastAPI: the UI shows `detail` (a text, or the dict of a refusal)."""
    detail: str | dict[str, Any]


TYPE_OF_CASE = {
    "app_state": contract.AppStateMessage, "capture_timings": contract.CaptureTimingsMessage,
    "detect": contract.DetectedCamerasResponse, "apply": contract.CreateCameraGroupResponse,
    "apply-empty": contract.CreateCameraGroupResponse, "apply-409-text": _ErrorBody,
    "apply-409-detail": _ErrorBody, "apply-500": _ErrorBody, "exposure-auto": contract.ExposureSearchResponse,
    "state": contract.AppState, "timings": contract.CaptureTimingsSwitch,
    "record-start": contract.StartRecordingResponse, "record-stop": list[contract.StopRecordingResponse],
    "close": bool, "openapi": dict[str, Any],
}
CASES = [case for case in json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"] if "odd" not in case["name"]]


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_t_prv_75_each_recorded_message_has_its_contract_type(case):
    """A closed `TypedDict` refuses a key that it does not list, so a new server key fails here until the type has it."""
    TypeAdapter(TYPE_OF_CASE[case["name"]]).validate_json(case["body"])


def test_t_prv_75_a_stop_response_with_no_frame_timing_has_its_contract_type():
    """preview-4b.md 5.10: a statistic with no data is NaN, which JSON gives as null; the UI types come from the contract."""
    from skellycam.api.http.cameras.camera_router import StopRecordingResponse
    from skellycam.core.take_recorder.stop_stats import stop_response_fields

    fields = stop_response_fields([None, None], recording_name="take", recording_path="recordings/take", frame_count=12)
    body = json.loads(StopRecordingResponse(**fields).model_dump_json())
    nulls = {key for key, value in body.items() if value is None}
    nulls |= {f"{key}.{name}" for key, value in body.items() if isinstance(value, dict)
              for name, item in value.items() if item is None}
    stats = [f"{key}.{name}" for key in ("framerate_stats", "frame_duration_stats", "inter_camera_grab_range_ms_stats")
             for name in ("median", "mean", "std", "min", "max")]
    assert nulls == {"total_duration_sec", "mean_framerate", "mean_inter_camera_sync_ms", *stats}
    TypeAdapter(list[contract.StopRecordingResponse]).validate_python([body])


def test_t_prv_75_the_tracked_schema_is_the_export():
    """The UI types are generated from the tracked schema; T-PRV-76 checks that step."""
    assert contract.SCHEMA_PATH.read_text(encoding="utf-8") == contract.schema_text()


def test_t_prv_75_each_warning_kind_of_the_source_is_a_warning_kind():
    """A warning kind is a literal at the place that makes the warning; certify makes no group warning."""
    written = set(SEARCH_WARNINGS)
    for folder in ("core", "api"):
        for path in (ROOT / "skellycam" / folder).rglob("*.py"):
            if "certify" not in path.parts:
                written |= set(re.findall(r'\bkind="([a-z_]+)"', path.read_text(encoding="utf-8")))
    assert len(written) > 10, written
    assert written <= set(get_args(contract.WarningKind.__value__)), written - set(get_args(contract.WarningKind.__value__))
