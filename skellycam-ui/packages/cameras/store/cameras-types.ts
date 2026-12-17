// cameras-types.ts
import { z } from 'zod';
import type { GroupWarning } from '../server-contract.ts';
import type { CameraFailure } from './camera-state.ts';

// ==================== Constants ====================
export const PIXEL_FORMATS = ['RGB', 'BGR', 'GRAY'] as const;
export const EXPOSURE_MODES = ['MANUAL', 'AUTO'] as const;  // a stored RECOMMEND loads as AUTO (normalizeExposureMode)
export const CONNECTION_STATUS = ['disconnected', 'connecting', 'connected', 'error'] as const;


export const ROTATION_DEGREE_LABELS: Record<RotationValue, string> = {
    [-1]: '0°',
    [0]: '90°',
    [1]: '180°',
    [2]: '270°',
};

/** The chips of a camera row: the size, the rotation and the capture format (camera-requests.md 1.8). */
export const getConfigSummary = (config: CameraConfig | undefined): string[] => {
    const summary: string[] = [];
    if (!config) return summary;
    if (config.resolution?.width && config.resolution?.height) {
        summary.push(`${config.resolution.width}×${config.resolution.height}`);
    }
    if (config.rotation != null) summary.push(ROTATION_DEGREE_LABELS[config.rotation]);  // 0 is 90°: a value, not a falsy none
    if (config.capture_fourcc) summary.push(config.capture_fourcc);
    return summary.filter(Boolean);
};

export const ROTATION_OPTIONS = [-1, 0, 1, 2] as const;
export const FOURCC_OPTIONS = ['MJPG', 'X264', 'YUYV', 'H264'] as const;

export type PixelFormat = typeof PIXEL_FORMATS[number];
export type ExposureMode = typeof EXPOSURE_MODES[number];
export type ConnectionStatus = typeof CONNECTION_STATUS[number];
export type RotationValue = typeof ROTATION_OPTIONS[number];
export type FourccOption = typeof FOURCC_OPTIONS[number];

// Helper to get rotation label for UI
export const ROTATION_LABELS: Record<RotationValue, string> = {
    [-1]: 'No Rotation',
    [0]: '90°',
    [1]: '180°',
    [2]: '270°',
};

// ==================== Camera Configuration ====================
export const CameraConfigSchema = z.object({
    // Identity
    camera_id: z.string(),
    camera_index: z.number(),
    camera_name: z.string(),
    use_this_camera: z.boolean(),

    // Video settings
    resolution: z.object({
        width: z.number().int(),
        height: z.number().int()
    }),
    framerate: z.number().min(-1).max(1000), // -1 for auto

    // Image settings
    color_channels: z.number().int().min(1).max(4),
    pixel_format: z.enum(PIXEL_FORMATS),
    rotation: z.union([z.literal(-1), z.literal(0), z.literal(1), z.literal(2)]),

    // Exposure settings
    exposure_mode: z.enum(EXPOSURE_MODES),
    exposure: z.number(),
    exposure_found_at_fps: z.number().nullable().optional(),  // camera-requests.md 1.3a: the rate of the found value
    // Focus and gain (windows-capture.md 11.5.4, 11.5.5): null leaves the camera's value; in AUTO `gain` is the held gain
    focus: z.union([z.number(), z.literal('auto')]).nullable().optional(),  // 'auto': a request value only (cap 11.5.4)
    gain: z.number().nullable().optional(),

    // Codec settings
    capture_fourcc: z.enum(FOURCC_OPTIONS),
    writer_fourcc: z.enum(FOURCC_OPTIONS),
});

export type CameraConfig = z.infer<typeof CameraConfigSchema>;

// ==================== Camera State ====================
export interface Camera {
    id: string;                    // Primary key (same as camera_id in config) - must be unique
    index: number;                 // Device index, e.g. the port number used in cv2.VideoCapture() - must be unique
    name: string;                  // Human-readable name, e.g. "Logitech C920" - not necessarily unique
    actualConfig: CameraConfig;     // Configuration extracted from camera stream
    desiredConfig: CameraConfig;    // User's desired configuration
    connectionStatus: 'available' | 'connected' | 'error';  // Connection state
    selected: boolean;              // UI selection state
    failure?: CameraFailure;        // The server failure object while connectionStatus is 'error' (camera-state.ts)
    inGroup?: boolean;              // The server's camera group has this camera (any state)
    state?: string;                 // The server state of the camera, e.g. 'too_slow' (camera-state.ts)

    // Device info (from detection)
    deviceInfo: {
        virtual?: boolean;
        usbLink?: string;           // 'USB 1' | 'USB 2' | 'USB 3' | 'unknown' (detect_cameras_devices.py sends it)
        supportedModes?: { width: number; height: number; framerates: number[] }[];  // the rate choice (rate-choice.ts)
        vendorId?: string;
        productId?: string;
        needsDetect?: boolean;      // the row says that Detect is needed to read its modes (camera-requests.md 1.8)
        hung?: boolean;             // its mode read hung: a replug or a restart is needed (camera-requests.md 1.8)
    };
}

// ==================== Store State ====================
export interface CamerasState {
    cameras: Camera[];
    isPaused: boolean;
    error: string | null;
    rateNote: string | null;        // the text under the rate selector: a fall back to 30 fps, or why 60 fps went (2.4, 2.5)
    rateFallbackSeen: string | null;  // the rate_fallback text of the last live state: only a new one changes the rate
    rateChecking: boolean;          // "Checking 60 fps…" (rate-choice.ts nextRateChecking)
    // camera-requests.md 1.8 [ADR-6YX0]: the ticks while cameras are open that wait to be sent, the cameras of the
    // selection request that runs, a 409 that waits for the next live state, and the line of a group with no spare place
    selectionPending: string[];
    selectionSending: string[];
    selectionWaitsForState: boolean;
    selectionAnswered: Record<string, boolean>;  // the last answer for each camera, until a live state agrees
    noSpareNote: string[] | null;  // the line of a reopen of all cameras, with the failed cameras it left closed
    ringNote: string[] | null;  // the cameras of each warning ring_not_closed since the server was found [ADR-W5TP]
    loadingIds: string[];  // the request ids of the apply requests and detections that run (loadingStarted, loadingEnded)
    applyingIds: string[];  // the cameras of the apply request that runs: their box shows "Applying…" (1.8a)
    // the applied configs of the settings request that runs: a refusal or a lost server puts them back (1.8a)
    applyRestore: { requestId: string; configs: Record<string, CameraConfig> } | null;
    closeCount: number;  // one more at each close of all cameras
    applyCloseCount: number;  // closeCount when the last apply request started: an older answer changes nothing
    // camera-requests.md 1.8 automatic rescan: the two counts of the last live state, and `deviceChanges` at the start
    // of the last detection of this UI
    deviceChanges: number | null;
    detectedChanges: number | null;
    deviceChangesSeen: number | null;
    openCameraSettingsId: string | null;
    // the virtual-camera filter of the user (shared-packages.md 7): each detect sends it; a turn-off makes one detect due,
    // which waits for a recording and a running request, as the rescan does
    filterVirtualCameras: boolean;
    filterDetectDue: boolean;
    // the button that opened the box: one camera settings box is open at a time, from a row or a tile (camera-requests.md 1.8)
    openCameraSettingsFrom: 'row' | 'tile' | null;
}

// ==================== API Types ====================
export interface DetectCamerasRequest {
    filterVirtual?: boolean;  // detectCameras sets it from the state: a caller's value is not read
    newOnly?: boolean;  // the automatic rescan: the server reads the modes only of new cameras (windows-capture.md 7.6)
    userAct?: boolean;  // a click started it: only then does the server read a held camera (7.6 item 17)
}

export interface DetectCamerasResponse {
    cameras: Array<{
        camera_id: string;
        index: number;
        name: string;
        vendor_id?: string;
        product_id?: string;
        virtual?: boolean;
        usb_link?: string;          // the server sends it for each camera; optional only for an older server
        supported_modes?: { width: number; height: number; framerates: number[] }[];
        needs_detect?: boolean;     // windows-capture.md 7.6 items 13, 14: a rescan did not read its modes
        hung?: boolean;             // windows-capture.md 7.6 item 16: its mode read hung in this server process
    }>;
}

export interface CamerasConnectOrUpdateRequest {
    camera_configs: Record<string, CameraConfig>;
    retry_camera_ids: string[];  // the failed or dead cameras that this request opens again (windows-capture.md 8.3)
    carry_failures?: boolean;  // the reopen of all cameras: the server keeps the failed cameras failed (11.3, Q1078)
}

export interface ConnectCamerasResponse {
    camera_configs: Record<string, CameraConfig>;
    camera_failures?: Record<string, CameraFailure>;
    warnings?: GroupWarning[];  // windows-capture.md 11.3, host-api.md 6
}

// ==================== Helper Functions ====================
export function createDefaultCameraConfig(
    id: string,
    index: number,
    name: string,
): CameraConfig {
    return {
        camera_id: id,
        camera_index: index,
        camera_name: name,
        use_this_camera: true,
        resolution: { width: 1280, height: 720 },
        framerate: 30,  // the default UI frame rate (camera-requests.md 2.8)
        color_channels: 3,
        pixel_format: 'RGB',
        rotation: -1,
        exposure_mode: 'AUTO',  // camera-requests.md 1.8 [G1]: a new camera starts in Auto
        exposure: -7,
        exposure_found_at_fps: null,
        focus: null,
        gain: null,
        capture_fourcc: 'MJPG',
        writer_fourcc: 'X264',
    };
}

export function areConfigsEqual(
    config1: CameraConfig,
    config2: CameraConfig
): boolean {
    return (
        config1.resolution.width === config2.resolution.width &&
        config1.resolution.height === config2.resolution.height &&
        config1.framerate === config2.framerate &&
        config1.exposure_mode === config2.exposure_mode &&
        config1.exposure === config2.exposure &&
        // a desired (config2) focus or gain of null is each actual value; AUTO does not compare the gain (1.8); an
        // actual config with no such key (an older server) does not know the value
        // (ADR-GXE9) a desired focus 'auto' never equals an actual value
        (config2.focus == null || config2.focus !== 'auto' && (config1.focus === undefined || config1.focus === config2.focus)) &&
        (config2.exposure_mode === 'AUTO' || config2.gain == null || config1.gain === undefined || config1.gain === config2.gain) &&
        config1.rotation === config2.rotation &&
        config1.pixel_format === config2.pixel_format &&
        config1.capture_fourcc === config2.capture_fourcc &&
        config1.writer_fourcc === config2.writer_fourcc
    );
}

export function extractConfigSettings(
    config: CameraConfig
): Partial<CameraConfig> {
    // Extract copyable settings (exclude identity fields); focus and gain belong to one camera and its range (1.8)
    return {
        resolution: { ...config.resolution },
        framerate: config.framerate,
        color_channels: config.color_channels,
        pixel_format: config.pixel_format,
        rotation: config.rotation,
        exposure_mode: config.exposure_mode,
        exposure: config.exposure,
        exposure_found_at_fps: config.exposure_found_at_fps ?? null,  // the held value is kept (1.3a)
        capture_fourcc: config.capture_fourcc,
        writer_fourcc: config.writer_fourcc,
    };
}
