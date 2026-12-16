// The values of the text messages for the preview (specs/preview-4b.md 5.4, 5.5): pure functions, so that the Node
// unit tests load them. The provider calls them and stores the results.
import type {CameraStateName, TileTexts} from '../../../player/index.ts';
import {cameraLabel, shortCameraLabel} from '../../../store/slices/cameras/camera-labels.ts';

export interface ListedCamera {
    id: string;
    index: number;
    name: string;
}

export interface CameraOverlay {
    label: string | null;      // the tile label, "Cam <n> · <name>" (Q1368 of ADR-WAD0)
    fullLabel: string | null;  // "Camera <n> · <name>", for the legend of the frame rate viewer
    cameraState: CameraStateName | null;
}

export interface AppStateValues {
    overlays: Record<string, CameraOverlay>;
    gridCameraIds: string[];
    connectedCameraIds: string[];
    streamingCameraIds: string[];
}

interface GroupState {
    cameras?: Record<string, {status?: {state?: unknown; replaced_count?: number} | null} | null>;
    configs?: Record<string, {camera_index?: number; camera_name?: string} | null>;
}

export interface AppStateLike {
    state?: {camera_groups?: Record<string, GroupState | null>};
}

export interface FramerateUpdate {
    message_type: 'framerate_update';
    camera_group_id: string;
    cameras: Record<string, {
        delivered_framerate: {mean_frames_per_second: number} | null;
        not_shown_count: number;
        ring_skipped_count: number;
        oversize_count: number;
    }>;
}

const STATES: ReadonlySet<string> = new Set(['starting', 'waiting', 'failed', 'checking', 'too_slow', 'ready', 'recording', 'dead', 'adjusting']);
const STREAMING: ReadonlySet<string> = new Set(['checking', 'too_slow', 'ready', 'recording']);   // [Q7, Q10]

/** The camera state of a status: one of the nine states, else null [A4]. */
export function cameraStateOf(status: {state?: unknown} | null | undefined): CameraStateName | null {
    const state = status?.state;
    return typeof state === 'string' && STATES.has(state) ? (state as CameraStateName) : null;
}

/** Each camera of `cameras` of each group, with no filter on `alive` (4.5) [Q7]: its overlay values, the grid in the
 * order of the camera list (list number, then id) [Q5], and the cameras that stream. */
export function appStateValues(message: AppStateLike, cameraList: ListedCamera[]): AppStateValues {
    const overlays: Record<string, CameraOverlay> = {};
    const order: [number, string][] = [];
    const states: Record<string, unknown> = {};   // the state as the server gives it
    for (const group of Object.values(message.state?.camera_groups ?? {})) {
        for (const [id, camera] of Object.entries(group?.cameras ?? {})) {
            const listed = cameraList.find(c => c.id === id);
            const config = group?.configs?.[id];
            const index = listed?.index ?? config?.camera_index;
            const name = listed?.name ?? config?.camera_name;
            const cameraState = cameraStateOf(camera?.status);
            const known = index === undefined || name === undefined ? null : {id, index, name};
            overlays[id] = {label: known && shortCameraLabel(known), fullLabel: known && cameraLabel(known), cameraState};
            states[id] = camera?.status?.state;
            order.push([index ?? Number.MAX_SAFE_INTEGER, id]);
        }
    }
    order.sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0));
    const gridCameraIds = order.map(([, id]) => id);
    return {
        overlays, gridCameraIds, connectedCameraIds: gridCameraIds.filter(id => STREAMING.has(states[id] as string)),
        streamingCameraIds: gridCameraIds.filter(id => STREAMING.has(states[id] as string) || states[id] === 'adjusting'),
    };
}

/** The state texts that the preview gives each tile (5.4): no label for `ready`; while the display is paused, "Paused"
 * in place of `ready`, `starting`, `waiting` and `checking`. A problem state, `recording` and `adjusting` keep their
 * text: the server goes on with them while the display pauses
 * ([ADR-G46F](../../../../../decisions/entries/G46F-choices-of-the-tile-style-lane.md),
 * [ADR-48PY](../../../../../decisions/entries/48PY-choices-of-the-server-contract-lane.md)). */
export function previewStateTexts(paused: boolean, words: {paused: string; starting: string; waiting: string; checking: string; adjusting: string}): Partial<TileTexts> {
    const p = paused ? words.paused : null;
    return {ready: p ?? '', starting: p ?? words.starting, waiting: p ?? words.waiting, checking: p ?? words.checking, adjusting: words.adjusting};
}

/** The guard of the `capture_timings` message (capture-timings.md 6.4): its switch sets `on` of the tile timings (7). */
export function isCaptureTimings(data: unknown): data is {message_type: 'capture_timings'; log_capture_times: boolean} {
    const d = data as {message_type?: unknown; log_capture_times?: unknown} | null;
    return !!d && typeof d === 'object' && d.message_type === 'capture_timings' && typeof d.log_capture_times === 'boolean';
}

/** The new shape of `framerate_update` [4a 6.2]: `message_type` and an object `cameras`. */
export function isFramerateUpdate(data: unknown): data is FramerateUpdate {
    const d = data as {message_type?: unknown; cameras?: unknown} | null;
    return !!d && typeof d === 'object' && d.message_type === 'framerate_update'
        && !!d.cameras && typeof d.cameras === 'object' && !Array.isArray(d.cameras);
}

/** The rate text of each camera: the Captured rate to 1 decimal and " fps"; null when it is null [A3]. */
export function rateTexts(message: FramerateUpdate): Record<string, string | null> {
    const out: Record<string, string | null> = {};
    for (const [id, camera] of Object.entries(message.cameras)) {
        const fps = camera?.delivered_framerate?.mean_frames_per_second;
        out[id] = typeof fps === 'number' ? `${fps.toFixed(1)} fps` : null;
    }
    return out;
}
