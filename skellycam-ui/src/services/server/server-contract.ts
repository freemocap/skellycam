/* eslint-disable */
// Generated from server-contract.schema.json by server-contract-gen.ts (specs/preview-4b.md 5.10). Do not edit:
// change skellycam/api/server_contract.py, run `uv run python -m skellycam.api.server_contract`, then
// `node src/services/server/server-contract-gen.ts` in skellycam-ui.

/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CameraStateName".
 */
export type CameraStateName =
  "starting" | "waiting" | "failed" | "checking" | "too_slow" | "ready" | "recording" | "dead" | "adjusting";
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "WarningKind".
 */
export type WarningKind =
  | "add_light"
  | "auto_control"
  | "camera_hung"
  | "camera_not_retried"
  | "cameras_left_out"
  | "control_change_failed"
  | "control_value_clamped"
  | "exposure_clamped"
  | "exposure_search_failed"
  | "gain_search_failed"
  | "mixed_rate"
  | "no_manual_exposure"
  | "rate_fallback"
  | "ring_not_closed"
  | "start_failure";
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "TakeStateName".
 */
export type TakeStateName = "none" | "recording" | "ended_with_error";

/**
 * Each shape of the contract: the export makes one schema of it, and each field type becomes a named type.
 */
export interface ServerContract {
  camera_state_name: CameraStateName;
  warning_kind: WarningKind;
  app_state_message: AppStateMessage;
  group_state_response: AppState;
  capture_timings_message: CaptureTimingsMessage;
  detect_response: DetectedCamerasResponse;
  create_camera_group_response: CreateCameraGroupResponse;
  exposure_search_response: ExposureSearchResponse;
  capture_timings_switch: CaptureTimingsSwitch;
  start_recording_response: StartRecordingResponse;
  stop_recording_response: StopRecordingResponse;
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "AppStateMessage".
 */
export interface AppStateMessage {
  message_type: "app_state";
  server_pid: number;
  state: WebsocketAppState;
}
/**
 * `state` of `app_state`: `to_state_dict` and the certify state (websocket_server.py, certify.md 22.3 item 6).
 * The certify copy of FreeMoCap owns the shape of `certification`.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "WebsocketAppState".
 */
export interface WebsocketAppState {
  camera_groups: {
    [k: string]: CameraGroupState;
  };
  device_changes: number;
  detected_changes: number | null;
  certification: {
    [k: string]: unknown;
  } | null;
}
/**
 * `CameraGroupState` of camera_group.py.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CameraGroupState".
 */
export interface CameraGroupState {
  id: string;
  configs: {
    [k: string]: CameraConfig;
  };
  cameras: {
    [k: string]: CameraProcessState;
  };
  alive: boolean;
  recording_in_progress: boolean;
  take_state: TakeStateName;
  ended_take_summary: EndedTakeSummary | null;
  ring_generation: number;
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CameraConfig".
 */
export interface CameraConfig {
  /**
   * The ID of the camera. May be used for display purposes, must be unique.
   */
  camera_id: string;
  /**
   * The index of the camera in the system. This is used to create the `cv2.VideoCapture` object.
   */
  camera_index: number;
  /**
   * The name of the camera, if known. May be used for display purposes, does not need to be unique.
   */
  camera_name: string;
  /**
   * Whether to use this camera in the camera group. If False, the be removed from the camera group when convient within the frame loop.
   */
  use_this_camera: boolean;
  resolution: ImageResolution;
  /**
   * The number of color channels in the image (3 for RGB, 1 for monochrome)
   */
  color_channels: number;
  /**
   * How to interpret the color channels
   */
  pixel_format: string;
  /**
   * MANUAL sets `exposure`. AUTO: skellycam finds a manual value with its exposure search at each open, at a rate change and on request, and holds it in `exposure` (specs/camera-requests.md 1.1). The camera's own auto exposure is never a mode. RECOMMEND is read as AUTO.
   */
  exposure_mode: string;
  /**
   * The exposure of the camera using the opencv convention (the number is the exposure time in ms, raised to the power of -2). https://www.kurokesu.com/main/2020/05/22/uvc-camera-exposure-timing-in-opencv/  (Hint! Set this as low as possible to avoid blur. Mocap likes BRIGHT environments and FAST/LOW exposure settings!)
   */
  exposure: number;
  /**
   * The mode rate at which an exposure search found the held value of AUTO; None: no search found a value yet (specs/camera-requests.md 1.3a).
   */
  exposure_found_at_fps: number | null;
  /**
   * The manual focus that the user or a host set. None: SkellyCam does not touch the focus, and the camera keeps its own state. "auto": a request value only; the camera turns its own auto focus on, and the config then holds None (specs/windows-capture.md 11.5.2, 11.5.4, ADR-GXE9).
   */
  focus: number | "auto" | null;
  /**
   * MANUAL: the gain to set; None leaves the gain as the camera reads it. AUTO: the held gain of the exposure search (specs/windows-capture.md 11.5.5). The config stores the read-back of each open.
   */
  gain: number | null;
  /**
   * The frame rate of the camera (in frames per second), default to `0` to use camera's default framerate and run frame loop as quick as it'll go.
   */
  framerate: number;
  /**
   * The rotation to apply to the images of this camera (after they are captured)
   */
  rotation: number;
  /**
   * The fourcc code to use for the video codec in the `cv2.VideoCapture` object
   */
  capture_fourcc: string;
  /**
   * The fourcc code to use for the video codec in the `cv2.VideoWriter` object
   */
  writer_fourcc: string;
  /**
   * Whether this camera also gets a BGR frame ring (specs/frame-ring.md, section 8.1)
   */
  bgr_ring: boolean;
  /**
   * The input range of a YUY2 or NV12 mode (specs/windows-capture.md, section 13.3)
   */
  input_range: "auto" | "limited" | "full";
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "ImageResolution".
 */
export interface ImageResolution {
  height: number;
  width: number;
}
/**
 * One camera of a group (`CameraState` of camera_worker.py).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CameraProcessState".
 */
export interface CameraProcessState {
  pid: number;
  name: string;
  alive: boolean;
  status: CameraStatusReport;
  error: string | null;
}
/**
 * `CameraStatus.serialize()` (windows-capture.md 8.4). The flags are 0 or 1: shared `b` values.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CameraStatusReport".
 */
export interface CameraStatusReport {
  connected: number;
  closed: number;
  recording_in_progress: number;
  is_paused: number;
  error: number;
  replaced_count: number;
  state: CameraStateName | null;
  failure: CameraFailure | null;
  mode: ModeReport | null;
  measured_fps: number | null;
  jpeg_encoder: "cv2" | null;
  warnings: GroupWarning[];
  exposure_search: ExposureSearchReport | null;
  controls: {
    [k: string]: ControlReport;
  } | null;
  diagnostics: {
    [k: string]: unknown;
  };
}
/**
 * The failure object of windows-capture.md 12; only `rate-low` has the two rates.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CameraFailure".
 */
export interface CameraFailure {
  camera_id?: string;
  stage: string;
  reason: string;
  code?: string | null;
  declared_fps?: number;
  measured_fps?: number;
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "ModeReport".
 */
export interface ModeReport {
  width: number;
  height: number;
  fps_num: number;
  fps_den: number;
  format: string;
}
/**
 * A warning item (windows-capture.md 11.3, camera-requests.md 1.5).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "GroupWarning".
 */
export interface GroupWarning {
  kind: WarningKind;
  camera_ids: string[];
  control?: string;
  text: string;
}
/**
 * `exposure_search` of the status (camera-requests.md 1.5): the result of the search and its count.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "ExposureSearchReport".
 */
export interface ExposureSearchReport {
  state: "running" | "done" | "failed";
  chosen: number | null;
  add_light: boolean;
  reason: string | null;
  trials: unknown[];
  skipped: unknown[];
  gain?: number | null;
  gain_trials?: unknown[];
  gain_reason?: string | null;
  count?: number;
}
/**
 * One control of `controls` (windows-capture.md 8.4, 11.5.4).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "ControlReport".
 */
export interface ControlReport {
  present: boolean;
  auto: boolean | null;
  value: number | null;
  min: number | null;
  max: number | null;
  step: number | null;
  default: number | null;
  settable?: boolean;
  auto_supported?: boolean | null;
}
/**
 * recorder.md 8.4. `summary` is the stop response as JSON, so a NaN statistic is null in it.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "EndedTakeSummary".
 */
export interface EndedTakeSummary {
  take_error: string | null;
  camera_id: string | null;
  summary: {
    [k: string]: unknown;
  };
}
/**
 * The body of `GET /camera/group/state` (`to_state_dict`).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "AppState".
 */
export interface AppState {
  camera_groups: {
    [k: string]: CameraGroupState;
  };
  device_changes: number;
  detected_changes: number | null;
}
/**
 * capture-timings.md 6.4.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CaptureTimingsMessage".
 */
export interface CaptureTimingsMessage {
  message_type: "capture_timings";
  version: number;
  log_capture_times: boolean;
  summaries: TimingSummary[];
}
/**
 * capture-timings.md 6.1.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "TimingSummary".
 */
export interface TimingSummary {
  source: string;
  camera_group_id: string | null;
  camera_id: string | null;
  clock: string;
  seq: number;
  window_end_ns: number;
  window_s: number;
  steps: {
    [k: string]: StepSummary;
  };
  delays: {
    [k: string]: DelaySummary;
  };
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "StepSummary".
 */
export interface StepSummary {
  n: number;
  p50_ms: number | null;
  p95_ms: number | null;
  max_ms: number | null;
  kind: "work" | "wait";
  cadence: "frame" | "second" | "event";
  where: string;
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "DelaySummary".
 */
export interface DelaySummary {
  n: number;
  p50_ms: number | null;
  p95_ms: number | null;
  max_ms: number | null;
  where: string;
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "DetectedCamerasResponse".
 */
export interface DetectedCamerasResponse {
  cameras: CameraDeviceInfo[];
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CameraDeviceInfo".
 */
export interface CameraDeviceInfo {
  index: number;
  name: string;
  vendor_id: number | null;
  product_id: number | null;
  path: string | null;
  backend_id: number | null;
  backend_name: string | null;
  supported_modes: CaptureMode[];
  capture_modes: CaptureModeEntry[];
  virtual: boolean;
  modes_read: boolean;
  needs_detect: boolean;
  hung: boolean;
  usb_link: string;
  backend: string | null;
  id_source: string | null;
  has_serial: boolean | null;
  evidence: string;
  checked: boolean;
  camera_id: string;
}
/**
 * One item of `CameraDeviceInfo.supported_modes` (7.3): one MJPG size and its rates.
 *
 * `detect_cameras_devices.py` imports it from here (ADR-HP7D item 3).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CaptureMode".
 */
export interface CaptureMode {
  width: number;
  height: number;
  framerates: number[];
}
/**
 * One item of `CameraDeviceInfo.capture_modes` (7.4, 22.2 [V1, 3WCA 1]), with the fields in the order of its JSON.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CaptureModeEntry".
 */
export interface CaptureModeEntry {
  width: number;
  height: number;
  fps_num: number;
  fps_den: number;
  framerate: number;
  format: string;
  uncompressed: boolean;
  selectable: boolean;
  reason: string | null;
}
/**
 * `POST /camera/group/apply` (`CreateCameraGroupResponse` of the router, with typed items).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CreateCameraGroupResponse".
 */
export interface CreateCameraGroupResponse {
  group_id: string;
  camera_configs: {
    [k: string]: CameraConfig;
  };
  camera_failures: {
    [k: string]: CameraFailure;
  };
  warnings: GroupWarning[];
}
/**
 * `POST /camera/group/exposure/auto` (camera-requests.md 1.5).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "ExposureSearchResponse".
 */
export interface ExposureSearchResponse {
  camera_configs: {
    [k: string]: CameraConfig;
  };
  results: {
    [k: string]: ExposureSearchReport;
  };
  camera_failures: {
    [k: string]: CameraFailure;
  };
  warnings: GroupWarning[];
  not_streaming: string[];
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "CaptureTimingsSwitch".
 */
export interface CaptureTimingsSwitch {
  log_capture_times: boolean;
}
/**
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "StartRecordingResponse".
 */
export interface StartRecordingResponse {
  started: boolean;
  warnings: GroupWarning[];
}
/**
 * `StopRecordingResponse` of the router (recorder.md 8.2), with null for a statistic with no data.
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "StopRecordingResponse".
 */
export interface StopRecordingResponse {
  recording_name: string;
  recording_path: string;
  number_of_cameras: number;
  number_of_frames: number;
  total_duration_sec: number | null;
  /**
   * The frame rate of the take: frames divided by the elapsed time (sum of the frames of the cameras over the sum of their times)
   */
  mean_framerate: number | null;
  mean_inter_camera_sync_ms: number | null;
  framerate_stats: StatsSummary;
  frame_duration_stats: StatsSummary;
  inter_camera_grab_range_ms_stats: StatsSummary;
}
/**
 * A statistic with no data is NaN in the router model, which JSON gives as null (preview-4b.md 5.10).
 *
 * This interface was referenced by `ServerContract`'s JSON-Schema
 * via the `definition` "StatsSummary".
 */
export interface StatsSummary {
  median: number | null;
  mean: number | null;
  std: number | null;
  min: number | null;
  max: number | null;
}
