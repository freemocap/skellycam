// Type imports only: the node unit test loads this file directly.
import type { CameraFailure, CameraStateName } from '../server-contract.ts';

// The failure object of the server (windows-capture.md 12); only `rate-low` has the two rates.
export type { CameraFailure };

/** The states in which a camera streams: it keeps its tile and counts in "N Streaming" (ruling 2 of ADR-F2KY, Q10 of ADR-VYS7). */
const CONNECTED_STATES: readonly string[] = ['checking', 'adjusting', 'too_slow', 'ready', 'recording'] satisfies CameraStateName[];
const FAILED_STATES: readonly string[] = ['failed', 'dead'] satisfies CameraStateName[];

export interface LiveCameraStatus {
    inGroup: boolean;
    connectionStatus: 'available' | 'connected' | 'error';
    failure: CameraFailure | undefined;  // the failure object of a failed or dead camera, as the server gives it
    state: string | undefined;           // the server state of the camera
}

export const NOT_IN_GROUP: LiveCameraStatus = { inGroup: false, connectionStatus: 'available', failure: undefined, state: undefined };

interface GroupForStatus {
    configs: Record<string, unknown>;
    cameras?: Record<string, { status?: { state?: string | null; failure?: CameraFailure | null } }>;
}

/** The live status of each camera of the server's camera groups, judged by its own state: an unknown state is not connected. */
export function cameraStatesFromAppState(groups: GroupForStatus[]): Record<string, LiveCameraStatus> {
    const result: Record<string, LiveCameraStatus> = {};
    for (const group of groups) {
        for (const cameraId of Object.keys(group.configs)) {
            const status = group.cameras?.[cameraId]?.status;
            const state = status?.state ?? undefined;
            const failed = state !== undefined && FAILED_STATES.includes(state);
            result[cameraId] = {
                inGroup: true,
                connectionStatus: failed ? 'error' : state !== undefined && CONNECTED_STATES.includes(state) ? 'connected' : 'available',
                failure: (failed && status?.failure) || undefined,
                state,
            };
        }
    }
    return result;
}

/**
 * What the tile of a camera shows over its image, and whether its buttons act (preview-4b.md 5.6, the requests of the
 * owner of 2026-12-08 and 2026-12-16). The X is an untick, so it follows the tick box of the row (disabled during a
 * recording, Q1054, and for a hung camera); Retry is "Update Cameras" for this camera, so it follows the retry hint of
 * the row. A camera in the group with no state yet is one that an apply answer opened, before the first live state.
 */
export function tileControls(
    camera: { selected: boolean; inGroup?: boolean; connectionStatus: string; state?: string; deviceInfo?: { hung?: boolean; virtual?: boolean } } | undefined,
    isRecording: boolean,
): { searching: boolean; starting: boolean; failed: boolean; canClose: boolean; canRetry: boolean } {
    const failed = camera?.connectionStatus === 'error';
    return {
        searching: camera?.state === 'adjusting',
        starting: !!camera?.selected && !!camera.inGroup && !failed
            && (camera.state === undefined || ['starting', 'waiting'].includes(camera.state)),
        failed,
        canClose: !!camera?.selected && !isRecording && !camera.deviceInfo?.hung && !camera.deviceInfo?.virtual,
        canRetry: failed && !!camera?.selected && !isRecording,
    };
}

const RESTARTING: LiveCameraStatus = { inGroup: true, connectionStatus: 'available', failure: undefined, state: undefined };

/**
 * The live status of each camera after an apply response, and whether the request sent it (only a sent camera takes
 * the response as its desired config). A response never claims that a camera streams: a new or retried camera waits
 * for the app state; a sent open camera keeps its status (a live change); a failure replaces the state.
 */
export function statusesAfterApply(
    cameras: { id: string; inGroup?: boolean; connectionStatus: LiveCameraStatus['connectionStatus']; failure?: CameraFailure; state?: string }[],
    responseConfigs: Record<string, unknown>,
    failures: Record<string, CameraFailure> | undefined,
    sentIds: string[],
): Record<string, { status: LiveCameraStatus; sent: boolean }> {
    return Object.fromEntries(cameras.map(camera => {
        const sent = sentIds.includes(camera.id);
        const failure = failures?.[camera.id];
        const kept: LiveCameraStatus = { inGroup: true, connectionStatus: camera.connectionStatus, failure: camera.failure, state: camera.state };
        const status: LiveCameraStatus = !(camera.id in responseConfigs) ? NOT_IN_GROUP
            : !sent ? kept
            : failure ? { inGroup: true, connectionStatus: 'error', failure, state: 'failed' }
            : camera.inGroup && camera.connectionStatus !== 'error' ? kept
            : RESTARTING;
        return [camera.id, { status, sent }];
    }));
}
