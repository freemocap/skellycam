"""Write the fixture of the server messages (specs/preview-4b.md 5.10, T-PRV-74).

The file `skellycam/tests/preview/server-messages.json` holds the exact text of each JSON message that the server
gives the UI: the HTTP bodies of the camera router through the real router and FastAPI (`TestClient`, a stub
manager), the `app_state` message from real `CameraStatus` objects through the encoder of the websocket, a
`capture_timings` summary, and `/openapi.json`. A change of one byte of a message changes the file.

- `uv run python skellycam/tests/preview/write_server_messages_fixture.py` writes the file.
- `uv run python skellycam/tests/preview/write_server_messages_fixture.py --check` compares the tracked file with a
  new output, writes nothing, and ends with exit code 1 when they differ.

The cases with `odd` in their name hold values that the types of the contract do not describe (an int in a float
field, an extra key, keys out of order): they show that the server sends them as it gets them. T-PRV-75 validates
each other case with the types of `skellycam/api/server_contract.py`.

It imports `skellycam`, so it is here and not in `tools/` (Q964).
"""

import argparse
import asyncio
import json
import logging
import math
import sys
import warnings
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import msgspec
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = Path(__file__).with_name("server-messages.json")
MANAGER = "skellycam.api.http.cameras.camera_router.get_or_create_camera_group_manager"
# The `result` of a finished search, as exposure_search.py makes it
SEARCH_DONE = {"state": "done", "chosen": -7, "add_light": True, "reason": None, "trials": [[-6, 24.5], [-7, 29.9]],
               "skipped": [], "gain": 64, "gain_trials": [], "gain_reason": None}


def _status(state, *, recording=False, flags=True, **info):
    """A real `CameraStatus` in the main process, filled as the camera process and the group fill it."""
    from skellycam.core.camera_group.camera_status import CameraStatus

    status = CameraStatus()
    if state is not None:
        status.set_state(state)
    for flag in (status.connected, status.is_paused) if flags else ():
        flag.value = True
    status.recording_in_progress.value = recording
    status.replaced_count.value = 3
    status.search_count.value = 2
    if info:
        status.update_info(**info)
    return status


def _app_state() -> dict:
    """The `state` of `app_state` (the body of `to_state_dict`), with each camera state, `recording` and no state."""
    from skellycam.core.camera.camera_worker import CameraState
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera_group.camera_group import CameraGroupState
    from skellycam.core.camera_group.camera_status import STATES

    failure = {"declared_fps": 30.0, "measured_fps": 25.76, "camera_id": "c2", "stage": "rate check",
               "reason": "declared 30.00 fps, measured 25.76 fps. Caméra lente", "code": "rate-low"}
    statuses = {}
    for number, state in enumerate((*[s for s in STATES if s != "recording"], None)):
        statuses[f"c{number}"] = _status(state, flags=number % 2 == 0)
    statuses["c2"].update_info(failure=failure)
    statuses["c3"].update_info(
        mode={"width": 1280, "height": 720, "fps_num": 30000, "fps_den": 1001, "format": "MJPG"},
        measured_fps=29.97, jpeg_encoder="cv2",
        exposure_search=SEARCH_DONE,
        controls={"focus": {"present": True, "auto": False, "value": 30, "min": 0, "max": 255, "step": 5,
                            "default": 0, "settable": True, "auto_supported": True},
                  "gain": {"present": False, "auto": None, "value": None, "min": None, "max": None, "step": None,
                           "default": None, "settable": True}})
    statuses["c3"].set_warning_items([{"kind": "auto_control", "camera_ids": ["c3"], "control": "exposure",
                                       "text": "Camera c3: exposure is in auto mode"}])
    statuses["c3"].set_warning_items([{"kind": "add_light", "camera_ids": ["c3"], "control": "exposure",
                                       "text": "Add light"}], "camera_warnings")
    statuses["c3"].set_warning_items([{"kind": "rate_fallback", "camera_ids": ["c3"], "text": "30 fps, not 60"}],
                                     "group_warnings")
    statuses["c3"].diagnostics = {"frames": 120, "late": 0}
    statuses["rec"] = _status("ready", recording=True)
    cameras = {camera_id: CameraState(pid=100 + number, name=f"camera {camera_id}", alive=number % 3 != 0,
                                      status=status.serialize())
               for number, (camera_id, status) in enumerate(statuses.items())}
    configs = {camera_id: CameraConfig(camera_id=camera_id, camera_index=number, camera_name=f"Camera {number}")
               for number, camera_id in enumerate(statuses)}
    stop = {"recording_name": "take", "number_of_frames": 9, "mean_framerate": None}
    groups = {
        "g1": CameraGroupState(id="g1", configs=configs, cameras=cameras, alive=True, recording_in_progress=True,
                               take_state="recording", ring_generation=4),
        "g2": CameraGroupState(id="g2", configs={}, cameras={}, alive=False, recording_in_progress=False,
                               take_state="ended_with_error",
                               ended_take_summary={"take_error": "disk stall", "camera_id": "c1", "summary": stop}),
    }
    return {"camera_groups": {group_id: group.model_dump() for group_id, group in groups.items()},
            "device_changes": 3, "detected_changes": None}


def _stop_response(**changes) -> dict:
    def stats(mean):
        return {"median": mean, "mean": mean, "std": 1e-7, "min": mean - 2.0, "max": mean + 2.0}

    return {"recording_name": "take é", "recording_path": "recordings/take é", "number_of_cameras": 2,
            "number_of_frames": 100, "total_duration_sec": 10.5, "mean_framerate": 29.97,
            "mean_inter_camera_sync_ms": 2.0, "framerate_stats": stats(30.0), "frame_duration_stats": stats(33.3),
            "inter_camera_grab_range_ms_stats": stats(2.0), **changes}


def _http_cases(state: dict) -> list:
    from skellycam.api.routers import SKELLYCAM_ROUTERS
    from skellycam.app import _customize_openapi
    from skellycam.core.camera.config.camera_config import CameraConfig
    from skellycam.core.camera_group.camera_group import RequestRefused
    from skellycam.core.device_detection.detect_cameras_devices import CameraDeviceInfo
    from skellycam.core.take_recorder import TakeSummary

    manager = MagicMock()
    manager.detect_lock = asyncio.Lock()
    manager.recording = MagicMock(return_value=False)
    manager.held_camera_ids = MagicMock(return_value=set())
    manager.detected_cameras = {}
    camera = CameraDeviceInfo(index=0, name="Caméra USB", vendor_id=1133, product_id=2085, backend_id=1400,
                              backend_name="MSMF", usb_link="USB 2")
    manager.detect_cameras = AsyncMock(return_value=[camera])
    manager.to_state_dict = MagicMock(return_value=state)
    manager.log_capture_times = True
    failures = {"c2": {"declared_fps": 30.0, "measured_fps": 25.76, "camera_id": "c2", "stage": "rate check",
                       "reason": "declared 30.00 fps, measured 25.76 fps", "code": "rate-low"},
                "c5": {"camera_id": "c5", "stage": "open", "reason": "in use", "code": None}}
    warnings_ = [{"kind": "exposure_clamped", "camera_ids": ["c1"], "control": "exposure", "text": "clamped é"},
                 {"kind": "start_failure", "camera_ids": ["c2", "c5"], "text": "Could not start 2 of 3"}]
    odd_failures = {"c2": {"declared_fps": 30, "measured_fps": 25, "camera_id": "c2", "stage": "rate check",
                           "reason": "r", "extra_fact": [1, 2]}}
    odd_warnings = [{"text": "out of order", "camera_ids": ["c1"], "kind": "mixed_rate", "extra": 1}]
    group = MagicMock(id="g1", configs={"c1": CameraConfig(camera_id="c1", camera_name="Caméra 1")})
    search = {"camera_configs": {"c1": CameraConfig(camera_id="c1").model_dump(mode="json")},
              "results": {"c1": {**SEARCH_DONE, "count": 1}}, "camera_failures": {},
              "warnings": [{"kind": "add_light", "camera_ids": ["c1"], "control": "exposure", "text": "Add light"}],
              "not_streaming": ["c2"]}
    apply_body = {"camera_configs": {"c1": CameraConfig(camera_id="c1").model_dump(mode="json")}}
    cases = []

    app = FastAPI()
    prefix = "/skellycam"
    for router in SKELLYCAM_ROUTERS:
        app.include_router(router, prefix=prefix)
    _customize_openapi(app)

    def call(name, method, path, body=None, **mocks):
        for attribute, value in mocks.items():
            setattr(manager, attribute, value)
        response = client.request(method, prefix + path, json=body)
        cases.append({"name": name, "request": f"{method} {path}", "status": response.status_code,
                      "body": response.content.decode("utf-8")})

    with patch(MANAGER, return_value=manager), TestClient(app, raise_server_exceptions=False) as client:
        call("detect", "POST", "/camera/detect")
        call("apply", "POST", "/camera/group/apply", apply_body,
             create_or_update_camera_group=AsyncMock(return_value=(group, failures, warnings_)))
        call("apply-empty", "POST", "/camera/group/apply", apply_body,
             create_or_update_camera_group=AsyncMock(return_value=(group, {}, [])))
        call("apply-odd", "POST", "/camera/group/apply", apply_body,
             create_or_update_camera_group=AsyncMock(return_value=(group, odd_failures, odd_warnings)))
        call("apply-409-text", "POST", "/camera/group/apply", apply_body,
             create_or_update_camera_group=AsyncMock(side_effect=RequestRefused(409, "camera c1 is adjusting é")))
        call("apply-409-detail", "POST", "/camera/group/apply", apply_body,
             create_or_update_camera_group=AsyncMock(side_effect=RequestRefused(
                 409, {"code": "camera-unchecked", "models": [{"device": "046d:0825", "product": None,
                                                               "name": "Caméra", "camera_ids": ["c1"]}],
                       "message": "unchecked"})))
        call("apply-500", "POST", "/camera/group/apply", apply_body,
             create_or_update_camera_group=AsyncMock(side_effect=RuntimeError("broken é")))
        call("exposure-auto", "POST", "/camera/group/exposure/auto", None,
             search_exposure=AsyncMock(return_value=search))
        call("state", "GET", "/camera/group/state")
        call("timings", "POST", "/camera/timings", {"log_capture_times": True})
        call("record-start", "POST", "/camera/group/all/record/start",
             {"recording_name": "take é", "recording_directory": "recordings", "mic_device_index": -1},
             start_recording_all_groups=AsyncMock(return_value=warnings_))
        call("record-stop", "POST", "/camera/group/all/record/stop", None,
             stop_recording_all_groups=AsyncMock(return_value=[
                 TakeSummary(stop_response=_stop_response(), results=[], warnings=[])]))
        call("record-stop-odd", "POST", "/camera/group/all/record/stop", None,
             stop_recording_all_groups=AsyncMock(return_value=[TakeSummary(
                 stop_response=_stop_response(total_duration_sec=10, mean_framerate=30, extra_key="dropped",
                                             mean_inter_camera_sync_ms=math.nan),
                 results=[], warnings=[])]))
        call("close", "DELETE", "/camera/group/close/all", None, close_all_camera_groups=AsyncMock())
    openapi = app.openapi()
    # The example of the record start is built at import from the clock and the home folder of the user
    example = openapi["paths"]["/skellycam/camera/group/all/record/start"]["post"]["requestBody"]["content"][
        "application/json"]["schema"]["examples"][0]
    example.update(recording_name="<the time of the import>", recording_directory="<the recordings folder>")
    cases.append({"name": "openapi", "request": "GET /openapi.json", "status": 200,
                  "body": json.dumps(openapi, ensure_ascii=False, indent=1)})
    return cases


def build() -> str:
    from skellycam.api import certify_checks
    from skellycam.api.websocket.websocket_message_types import WebsocketMessageType
    from skellycam.core import capture_timings

    logging.disable(logging.CRITICAL)  # the 500 case logs its traceback; the body is the subject here
    with warnings.catch_warnings():
        warnings.filterwarnings("error", message="Pydantic serializer warnings")  # a sign of a changed message
        state = _app_state()
        encoder = msgspec.json.Encoder()  # the encoder of websocket_server.py
        # as websocket_server.py builds it; `certification` is null with no certify manager
        message = {"message_type": WebsocketMessageType.APP_STATE, "server_pid": 4321,
                   "state": {**state, "certification": certify_checks.certification_state()}}
        summary = capture_timings.build_summary(
            source="camera", camera_group_id="g1", camera_id="c1", clock="perf_counter_ns", seq=7,
            window_end_ns=5_000_000_000, window_ns=1_000_400_000, step_ids=list(capture_timings.STEPS)[:2],
            windows={list(capture_timings.STEPS)[0]: (3, [1_000_000, 2_000_499, 3_000_500])})
        timings = {"message_type": WebsocketMessageType.CAPTURE_TIMINGS, "version": capture_timings.VERSION,
                   "log_capture_times": True, "summaries": [summary]}
        cases = [{"name": "app_state", "request": "websocket", "status": None,
                  "body": encoder.encode(message).decode("utf-8")},
                 {"name": "capture_timings", "request": "websocket", "status": None,
                  "body": encoder.encode(timings).decode("utf-8")}]
        cases += _http_cases(state)
    return json.dumps({"source": "skellycam/tests/preview/write_server_messages_fixture.py", "cases": cases},
                      ensure_ascii=False, indent=1) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with the tracked file; write nothing")
    args = parser.parse_args(argv)
    text = build()
    if args.check:
        if not FIXTURE.exists() or FIXTURE.read_bytes() != text.encode("utf-8"):
            print(f"{FIXTURE.relative_to(ROOT).as_posix()} is not the output of this tool; run it without --check")
            return 1
        return 0
    FIXTURE.write_bytes(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
