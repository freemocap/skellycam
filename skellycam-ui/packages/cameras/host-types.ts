// What a host app gives the camera module (specs/shared-packages.md 7). Types only: the node unit tests load the store
// files that import this file.
import type { Action, ThunkDispatch, UnknownAction } from '@reduxjs/toolkit';
import type { ReactNode } from 'react';
import type { Tile, TileTimings } from '@skellycam/player';
import type { CameraGroupState, CameraStatusReport } from './server-contract.ts';
import type { CamerasState, DetectCamerasRequest } from './store/cameras-types.ts';

/** The answer of a server call, as a fetch Response gives it. */
export interface CamerasResponse {
    ok: boolean;
    status: number;
    statusText: string;
    json(): Promise<any>;  // eslint-disable-line @typescript-eslint/no-explicit-any
}

/** The four camera routes of the server. */
export interface CamerasServer {
    /** `query` is the query text of POST /camera/detect; `request` is the request that the query came from. */
    detect(query: string, request: DetectCamerasRequest): Promise<CamerasResponse>;
    apply(body: object, signal?: AbortSignal): Promise<CamerasResponse>;
    searchExposure(cameraIds?: string[]): Promise<CamerasResponse>;
    closeAll(): Promise<CamerasResponse>;
}

/** A camera group of the server with only the fields that the module reads, so that a host passes its own group state
 * with no cast: it can have more fields, not fewer. */
export type CamerasGroup = Pick<CameraGroupState, 'configs' | 'recording_in_progress'> & {
    cameras: Record<string, { status: Pick<CameraStatusReport, 'state' | 'failure' | 'mode' | 'measured_fps' | 'warnings' | 'exposure_search' | 'controls'> }>;
};

/** The host state that the module reads, from the app_state message of the host. */
export interface CamerasLive {
    cameraGroups: CamerasGroup[];
    isRecording: boolean;
    serverPid: number | null;
    /** True while the server of the host refuses a detect (FreeMoCap: while a camera check runs). The automatic rescan and
     * the detect of a filter turn-off wait for its end, as for a recording. No field: never blocked. */
    detectBlocked?: boolean;
}

export interface CamerasPreview {
    /** The tile of a camera for the preview of the host, or null when it goes. */
    setTile(cameraId: string, tile: Tile | null, canvas: HTMLCanvasElement | null): void;
    tileTimings(): TileTimings;
    connectedCameraIds: string[];
    gridCameraIds: string[];
    isConnected: boolean;
}

export interface CamerasHost {
    server: CamerasServer;
    // A method, so that a host can declare its own root state type for the argument. `cameraGroups` must be the array
    // that the store of the host holds: the same reference until the next server state, and a new array for each
    // server state. groupGoneAfter compares it by reference, and the components select it with useAppSelector, so an
    // array built at each call would re-render them at each action.
    live(root: CamerasRoot): CamerasLive;
    /** A React hook: the values of the preview of the host. */
    usePreview(): CamerasPreview;
    /** A React hook: the recording guard of the host. */
    useGuard(): { requestGuardedAction: (label: string, action: () => void) => void };
    storageKeys: { settings: string; filterVirtual: string };
    /** The slot at the bottom left of the image of a preview tile, as a layer over it; none: no layer. Called in the
     * render of the tile, so a hook belongs in a component that it returns. */
    bottomLeft?(cameraId: string): ReactNode;
    /** The slot at the start of the settings line of a camera row, before the settings (FreeMoCap: its real-time
     * switch, as upstream); a click in it does not open the settings. None: nothing. Called in the render of the row,
     * as bottomLeft. */
    beforeSettings?(cameraId: string): ReactNode;
}

/** The state of the module: the host mounts its reducer under the key `cameras`. */
export interface CamerasRoot {
    cameras: CamerasState;
}

/** The `extraArgument` of the thunk middleware of the host. */
export interface CamerasExtra {
    cameras: CamerasHost;
}

export type CamerasDispatch = ThunkDispatch<CamerasRoot, CamerasExtra, UnknownAction>;

/** The three actions of the host that the reducer takes (specs/shared-packages.md 7, "Store"). */
export interface CamerasMatchers {
    isServerState: (action: Action) => action is Action & { payload: { state: CamerasAppState } };
    isServerGone: (action: Action) => boolean;
    isRecordingStopped: (action: Action) => boolean;
}

/** The part of the `state` of an app_state message that the reducer reads. A host with no rescan counts leaves them out. */
export interface CamerasAppState {
    camera_groups: Record<string, CamerasGroup>;
    device_changes?: number | null;
    detected_changes?: number | null;
}
