import { CameraConfig } from '@/store/slices/cameras/cameras-types';
import type { GroupTakeState } from '@/store/slices/recording/ended-take';
import type { CameraFailure } from '@/store/slices/cameras/camera-state';
import type { ControlStatus } from '@/store/slices/cameras/control-row';
import type { CertifyState } from '@/certify-app/types';

/** One camera process in a group snapshot (server CameraState; `status` is CameraStatus.serialize()). */
export interface CameraProcessSnapshot {
    alive: boolean;
    status?: {
        state?: string;
        failure?: CameraFailure | null;  // windows-capture.md 12
        warnings?: { kind: string; camera_ids: string[]; text: string; control?: string | null }[];  // 8.4, camera-requests.md 1.5
        measured_fps?: number | null;
        mode?: { fps_num: number; fps_den: number } | null;
        exposure_search?: { state: string; count?: number } | null;  // camera-requests.md 1.5
        controls?: Record<string, ControlStatus> | null;  // windows-capture.md 8.4, 11.5.4: focus and gain with their ranges
    };
}

/** One camera group as reported in the server's pushed APP_STATE snapshot (take_state: recorder.md 8.4, optional). */
export interface CameraGroupSnapshot extends GroupTakeState {
    id: string;
    configs: Record<string, CameraConfig>;
    cameras: Record<string, CameraProcessSnapshot>;
    alive: boolean;
    recording_in_progress: boolean;
}

/** The `state` payload of an APP_STATE message. */
export interface AppStateSnapshot {
    camera_groups: Record<string, CameraGroupSnapshot>;
    device_changes?: number;  // windows-capture.md 7.6: device notifications so far (absent on an older server)
    detected_changes?: number | null;  // device_changes at the start of the last detection; null before the first
    certification?: CertifyState | null;  // specs/certify.md 22.3 item 6; null before the first status read
}

/** Full APP_STATE websocket message: the server's authoritative observed state,
 * pushed on connect and whenever it changes. */
export interface AppStateMessage {
    message_type: 'app_state';
    server_pid: number;
    state: AppStateSnapshot;
}

/** Connectedness + server identity, all derived from the websocket. */
export interface ConnectionState {
    isConnected: boolean;
    serverPid: number | null;
    cameraGroups: CameraGroupSnapshot[];
    certification: CertifyState | null;
}
