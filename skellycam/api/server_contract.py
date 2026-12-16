"""The JSON shapes that the server gives the UI (specs/preview-4b.md 5.10) [ADR-48PY].

These are types for the export and the tests only. No run-time model, dict or function annotation uses them: a typed
field of a run-time model would change `/openapi.json` and can drop a key or change a number in JSON. T-PRV-75 checks
them against the recorded messages of T-PRV-74. Each `TypedDict` forbids a key that it does not list.

`uv run python -m skellycam.api.server_contract` writes the schema. Then
`node src/services/server/server-contract-gen.ts`, run in `skellycam-ui/`, writes `server-contract.ts` from it.
"""

import json
from pathlib import Path
from typing import Annotated, Any, Literal, NotRequired, TypedDict

from pydantic import BaseModel, ConfigDict, Field, with_config
from pydantic.json_schema import GenerateJsonSchema

from skellycam.api.http.cameras.camera_router import (
    CaptureTimingsSwitch,
    DetectedCamerasResponse,
)
from skellycam.core.camera.config.camera_config import CameraConfig
from skellycam.core.camera_group.camera_status import CameraStateName

SCHEMA_PATH = (Path(__file__).resolve().parents[2] / "skellycam-ui" / "src" / "services" / "server"
               / "server-contract.schema.json")
CLOSED = ConfigDict(extra="forbid")

type WarningKind = Literal[
    "add_light", "auto_control", "camera_hung", "camera_not_retried", "cameras_left_out", "control_change_failed",
    "control_value_clamped", "exposure_clamped", "exposure_search_failed", "gain_search_failed", "mixed_rate",
    "no_manual_exposure", "rate_fallback", "ring_not_closed", "start_failure"]
type TakeStateName = Literal["none", "recording", "ended_with_error"]


@with_config(CLOSED)
class GroupWarning(TypedDict):
    """A warning item (windows-capture.md 11.3, camera-requests.md 1.5)."""
    kind: WarningKind
    camera_ids: list[str]
    control: NotRequired[str]
    text: str


@with_config(CLOSED)
class CameraFailure(TypedDict):
    """The failure object of windows-capture.md 12; only `rate-low` has the two rates."""
    camera_id: NotRequired[str]
    stage: str
    reason: str
    code: NotRequired[str | None]
    declared_fps: NotRequired[float]
    measured_fps: NotRequired[float]


@with_config(CLOSED)
class ModeReport(TypedDict):
    width: int
    height: int
    fps_num: int
    fps_den: int
    format: str


@with_config(CLOSED)
class ExposureSearchReport(TypedDict):
    """`exposure_search` of the status (camera-requests.md 1.5): the result of the search and its count."""
    state: Literal["running", "done", "failed"]
    chosen: int | None
    add_light: bool
    reason: str | None
    trials: list[Any]
    skipped: list[Any]
    gain: NotRequired[float | None]
    gain_trials: NotRequired[list[Any]]
    gain_reason: NotRequired[str | None]
    count: NotRequired[int]


@with_config(CLOSED)
class ControlReport(TypedDict):
    """One control of `controls` (windows-capture.md 8.4, 11.5.4)."""
    present: bool
    auto: bool | None
    value: float | None
    min: float | None
    max: float | None
    step: float | None
    default: float | None
    settable: NotRequired[bool]
    auto_supported: NotRequired[bool | None]


@with_config(CLOSED)
class CameraStatusReport(TypedDict):
    """`CameraStatus.serialize()` (windows-capture.md 8.4). The flags are 0 or 1: shared `b` values."""
    connected: int
    closed: int
    recording_in_progress: int
    is_paused: int
    error: int
    replaced_count: int
    state: CameraStateName | None
    failure: CameraFailure | None
    mode: ModeReport | None
    measured_fps: float | None
    jpeg_encoder: Literal["cv2"] | None
    warnings: list[GroupWarning]
    exposure_search: ExposureSearchReport | None
    controls: dict[str, ControlReport] | None
    diagnostics: dict[str, Any]


@with_config(CLOSED)
class CameraProcessState(TypedDict):
    """One camera of a group (`CameraState` of camera_worker.py)."""
    pid: int
    name: str
    alive: bool
    status: CameraStatusReport
    error: str | None


@with_config(CLOSED)
class EndedTakeSummary(TypedDict):
    """recorder.md 8.4. `summary` is the stop response as JSON, so a NaN statistic is null in it."""
    take_error: str | None
    camera_id: str | None
    summary: dict[str, Any]


@with_config(CLOSED)
class CameraGroupState(TypedDict):
    """`CameraGroupState` of camera_group.py."""
    id: str
    configs: dict[str, CameraConfig]
    cameras: dict[str, CameraProcessState]
    alive: bool
    recording_in_progress: bool
    take_state: TakeStateName
    ended_take_summary: EndedTakeSummary | None
    ring_generation: int


@with_config(CLOSED)
class AppState(TypedDict):
    """The body of `GET /camera/group/state` (`to_state_dict`)."""
    camera_groups: dict[str, CameraGroupState]
    device_changes: int
    detected_changes: int | None


@with_config(CLOSED)
class WebsocketAppState(AppState):
    """`state` of `app_state`: `to_state_dict` and the certify state (websocket_server.py, certify.md 22.3 item 6).
    The certify copy of FreeMoCap owns the shape of `certification`."""
    certification: dict[str, Any] | None


@with_config(CLOSED)
class AppStateMessage(TypedDict):
    message_type: Literal["app_state"]
    server_pid: int
    state: WebsocketAppState


@with_config(CLOSED)
class TimingStats(TypedDict):
    """capture-timings.md 5.2."""
    n: int
    p50_ms: float | None
    p95_ms: float | None
    max_ms: float | None


@with_config(CLOSED)
class StepSummary(TimingStats):
    kind: Literal["work", "wait"]
    cadence: Literal["frame", "second", "event"]
    where: str


@with_config(CLOSED)
class DelaySummary(TimingStats):
    where: str


@with_config(CLOSED)
class TimingSummary(TypedDict):
    """capture-timings.md 6.1."""
    source: str
    camera_group_id: str | None
    camera_id: str | None
    clock: str
    seq: int
    window_end_ns: int
    window_s: float
    steps: dict[str, StepSummary]
    delays: dict[str, DelaySummary]


@with_config(CLOSED)
class CaptureTimingsMessage(TypedDict):
    """capture-timings.md 6.4."""
    message_type: Literal["capture_timings"]
    version: int
    log_capture_times: bool
    summaries: list[TimingSummary]


@with_config(CLOSED)
class CreateCameraGroupResponse(TypedDict):
    """`POST /camera/group/apply` (`CreateCameraGroupResponse` of the router, with typed items)."""
    group_id: str
    camera_configs: dict[str, CameraConfig]
    camera_failures: dict[str, CameraFailure]
    warnings: list[GroupWarning]


@with_config(CLOSED)
class StartRecordingResponse(TypedDict):
    started: bool
    warnings: list[GroupWarning]


@with_config(CLOSED)
class StatsSummary(TypedDict):
    """A statistic with no data is NaN in the router model, which JSON gives as null (preview-4b.md 5.10)."""
    median: float | None
    mean: float | None
    std: float | None
    min: float | None
    max: float | None


@with_config(CLOSED)
class StopRecordingResponse(TypedDict):
    """`StopRecordingResponse` of the router (recorder.md 8.2), with null for a statistic with no data."""
    recording_name: str
    recording_path: str
    number_of_cameras: int
    number_of_frames: int
    total_duration_sec: float | None
    mean_framerate: Annotated[float | None, Field(description="The frame rate of the take: frames divided by the elapsed time "
                                                          "(sum of the frames of the cameras over the sum of their times)")]
    mean_inter_camera_sync_ms: float | None
    framerate_stats: StatsSummary
    frame_duration_stats: StatsSummary
    inter_camera_grab_range_ms_stats: StatsSummary


@with_config(CLOSED)
class ExposureSearchResponse(TypedDict):
    """`POST /camera/group/exposure/auto` (camera-requests.md 1.5)."""
    camera_configs: dict[str, CameraConfig]
    results: dict[str, ExposureSearchReport]
    camera_failures: dict[str, CameraFailure]
    warnings: list[GroupWarning]
    not_streaming: list[str]


class ServerContract(BaseModel):
    """Each shape of the contract: the export makes one schema of it, and each field type becomes a named type."""
    camera_state_name: CameraStateName
    warning_kind: WarningKind
    app_state_message: AppStateMessage
    group_state_response: AppState
    capture_timings_message: CaptureTimingsMessage
    detect_response: DetectedCamerasResponse
    create_camera_group_response: CreateCameraGroupResponse
    exposure_search_response: ExposureSearchResponse
    capture_timings_switch: CaptureTimingsSwitch
    start_recording_response: StartRecordingResponse
    stop_recording_response: StopRecordingResponse


class _NoFieldTitles(GenerateJsonSchema):
    """A field title would become a TypeScript type of its own (`Stage = string`)."""

    def field_title_should_be_set(self, schema) -> bool:
        return False

    def field_is_required(self, field, total) -> bool:
        """A model field with a default is still in each body that the server sends (no route excludes a field), so
        the UI type must not make it optional."""
        if field["type"] == "typed-dict-field":
            return super().field_is_required(field, total)
        return field.get("serialization_exclude_if") is None


def _for_json2ts(node):
    """json-schema-to-typescript 16 makes a second type (`StatsSummary1`) for a `$ref` with a description or a default
    beside it, so those keys go."""
    if isinstance(node, dict):
        if "$ref" in node:
            for key in [key for key in node if key != "$ref"]:
                del node[key]
        for value in node.values():
            _for_json2ts(value)
    elif isinstance(node, list):
        for value in node:
            _for_json2ts(value)
    return node


def schema_text() -> str:
    schema = ServerContract.model_json_schema(mode="serialization", schema_generator=_NoFieldTitles)
    return json.dumps(_for_json2ts(schema), indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    SCHEMA_PATH.write_bytes(schema_text().encode("utf-8"))


if __name__ == "__main__":
    main()
