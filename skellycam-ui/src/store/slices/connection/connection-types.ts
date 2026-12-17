import type {
    AppStateMessage as WireAppStateMessage, CameraGroupState, CameraProcessState, WebsocketAppState,
} from '@/services/server/server-contract';
import type { CertifyState } from '@skellycam/certify';

// The server shapes come from the generated contract (specs/preview-4b.md 5.10, ADR-48PY). `certification` keeps the
// type of `@skellycam/certify`, which owns its shape.
export type CameraProcessSnapshot = CameraProcessState;
export type CameraGroupSnapshot = CameraGroupState;
export type AppStateSnapshot = Omit<WebsocketAppState, 'certification'> & { certification: CertifyState | null };
export type AppStateMessage = Omit<WireAppStateMessage, 'state'> & { state: AppStateSnapshot };

/** Connectedness + server identity, all derived from the websocket. */
export interface ConnectionState {
    isConnected: boolean;
    serverPid: number | null;
    cameraGroups: CameraGroupSnapshot[];
    certification: CertifyState | null;
}
