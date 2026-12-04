// cameras-thunks.ts
import { createAsyncThunk } from '@reduxjs/toolkit';
import { RootState } from '../../types';
import { serverUrls } from '@/services';
import { backendFetch } from '@/services/electron-ipc/backend-fetch';
import {
    Camera,
    CameraConfig,
    DetectCamerasRequest,
    DetectCamerasResponse,
    CamerasConnectOrUpdateRequest,
    ConnectCamerasResponse,
    createDefaultCameraConfig,
} from './cameras-types';
import { selectSelectedCameraConfigs } from './cameras-selectors';
import { applyRequestBody } from './camera-number';
import { ApplyKind, closeAllAndConnect, detectQuery, reopenConfigs, selectedAfterDetect } from './camera-updates';
import { cameraStatesFromAppState, NOT_IN_GROUP } from './camera-state';
import { normalizeExposureMode } from './exposure-row';
import { normalizeFramerate } from './rate-choice';
import { errorDetail } from '../error-detail';
import {
    loadPersistedCameraSettings,
    savePersistedCameraSettings,
    PersistedCameraSettingsMap,
} from './camera-settings-storage';

export const detectCameras = createAsyncThunk<
    Camera[],
    DetectCamerasRequest | undefined,
    { state: RootState }
>(
    'cameras/detect',
    async (request = { filterVirtual: true }, { getState }) => {
        const state = getState();
        const existingCameras = state.cameras.cameras;

        // windows-capture.md 7.6 item 6: the automatic rescan reads the modes only of new cameras (Q1060)
        const url = serverUrls.endpoints.detectCameras + detectQuery(request);  // and 7.6 item 17 (user_act)
        const response = await backendFetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            throw new Error(`Failed to detect cameras: ${response.statusText}`);
        }

        const data: DetectCamerasResponse = await response.json();

        // Load persisted settings from localStorage
        let persisted: PersistedCameraSettingsMap = {};
        try {
            persisted = loadPersistedCameraSettings();
        } catch {
            // Storage was corrupted and has been cleared — proceed with defaults
        }

        const detectedIds = new Set(data.cameras.map(c => c.camera_id));
        // The live state of each camera comes from the last app state: a detection does not reset it (the server sends
        // the app state only when it changes).
        const live = cameraStatesFromAppState(getState().connection.cameraGroups);
        const groupOpen = Object.keys(live).length > 0;

        // Prune persisted entries for cameras that are no longer detected
        const prunedPersisted: PersistedCameraSettingsMap = {};
        for (const [id, settings] of Object.entries(persisted)) {
            if (detectedIds.has(id)) {
                prunedPersisted[id] = settings;
            }
        }
        savePersistedCameraSettings(prunedPersisted);

        return data.cameras.map((serverCamera): Camera => {
            const cameraId = serverCamera.camera_id;
            const existing = existingCameras.find(cam => cam.id === cameraId);
            const saved = prunedPersisted[cameraId];

            const defaultConfig = createDefaultCameraConfig(
                cameraId,
                serverCamera.index,
                serverCamera.name,
            );

            // Priority: existing in-memory state > persisted localStorage > defaults
            const desiredConfig: CameraConfig = existing?.desiredConfig
                ?? (saved ? { ...defaultConfig, ...normalizeFramerate(normalizeExposureMode(saved.desiredConfig)) } : { ...defaultConfig });

            // A virtual camera (e.g. NDI) is never ticked, also over a stored selection: the server refuses it.
            // While cameras are open, a new camera is listed unticked: a tick would open it (camera-requests.md 1.8, Q1061)
            const selected = selectedAfterDetect({
                virtual: Boolean(serverCamera.virtual), existingSelected: existing?.selected, savedSelected: saved?.selected,
                inGroup: Boolean(live[cameraId]?.inGroup), needsDetect: Boolean(serverCamera.needs_detect),
                hung: Boolean(serverCamera.hung),
            }, groupOpen);

            return {
                id: cameraId,
                name: serverCamera.name,
                index: serverCamera.index,
                actualConfig: existing?.actualConfig || defaultConfig,
                desiredConfig,
                hasConfigMismatch: existing?.hasConfigMismatch ?? false,
                ...(live[cameraId] ?? NOT_IN_GROUP),
                selected,
                deviceInfo: {
                    virtual: serverCamera.virtual,
                    usbLink: serverCamera.usb_link,
                    supportedModes: serverCamera.supported_modes,
                    vendorId: serverCamera.vendor_id,
                    productId: serverCamera.product_id,
                    needsDetect: Boolean(serverCamera.needs_detect),
                    hung: Boolean(serverCamera.hung),
                },
                metrics: existing?.metrics,
            };
        });
    }
);

async function applyConfigs(configs: Record<string, CameraConfig>, cameras: Camera[], retry: string[] = [],
                            carry = false): Promise<ConnectCamerasResponse> {
    // A stored config can hold the number of an earlier detection: the request never sends it (camera-requests.md 8.1)
    const request: CamerasConnectOrUpdateRequest = applyRequestBody(configs, cameras, retry);
    if (carry) request.carry_failures = true;  // windows-capture.md 11.3 [U Q1078]
    const response = await backendFetch(serverUrls.endpoints.camerasConnectOrUpdate, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
    });
    if (!response.ok) {
        // `code`: the HTTP status, which the rejected action keeps; a 409 of a tick goes again (camera-requests.md 1.8)
        throw Object.assign(new Error(errorDetail(await response.json().catch(() => null), response.statusText)),
                            { code: String(response.status) });
    }
    return response.json() as Promise<ConnectCamerasResponse>;
}

/** The response, the ids of the cameras that the last request sent (only their status and desired config change), and
 * whether the thunk closed each camera and connected the selected ones (a group with no spare place, Q1055). */
export type ConnectResult = ConnectCamerasResponse & {
    // closesAtSend: the close count when the answered request went: an answer from before a close changes nothing
    sentIds: string[]; closesAtSend: number; reopenedAll?: boolean; failedIds?: string[];
};

export const camerasConnectOrUpdate = createAsyncThunk<
    ConnectResult,
    // configs: only these cameras ("Update Cameras"), else each selected camera; kind: see closeAllAndConnect;
    // retry: the failed cameras that "Update Cameras" opens again (no other apply restarts a camera, ADR-Z7F3)
    { configs?: Record<string, CameraConfig>; kind?: ApplyKind; retry?: string[] } | undefined,
    { state: RootState }
>(
    'cameras/connect',
    async ({ configs: onlyConfigs, kind = 'settings', retry = [] } = {}, { getState, dispatch }) => {
        const configs = onlyConfigs ?? selectSelectedCameraConfigs(getState());
        if (Object.keys(configs).length === 0) {
            throw new Error('No cameras selected for connection');
        }
        const closesAtSend = getState().cameras.closeCount;
        const response = await applyConfigs(configs, getState().cameras.cameras, retry);
        if (!closeAllAndConnect(kind, configs, response.camera_configs)) {
            return { ...response, sentIds: Object.keys(configs), closesAtSend };
        }
        // The server left out a camera to open (a running group with no spare place left, windows-capture.md 11.3, or an
        // empty group): close all, connect the selected (Q1055), with carry_failures and no retry list: the server keeps
        // each failed or dead camera failed in the new group, from its own memory (windows-capture.md 11.3, Q1078).
        const { configs: all, failedIds } = reopenConfigs(selectSelectedCameraConfigs(getState()), getState().cameras.cameras);
        const stateAtClose = getState().connection.cameraGroups;  // each live state makes a new array
        try {
            await dispatch(closeCameras()).unwrap();
        } catch (error) {
            // 1.8 [U Q1174]: a group with a camera that did not close stays in the live state (host-api.md 6)
            if (!await groupGoneAfter(stateAtClose, getState)) throw error;
        }
        const reopenAtSend = getState().cameras.closeCount;  // after the own close: this answer counts
        return { ...(await applyConfigs(all, getState().cameras.cameras, [], true)), sentIds: Object.keys(all),
                 closesAtSend: reopenAtSend, reopenedAll: true, failedIds };
    }
);


/** The response of POST /camera/group/exposure/auto (camera-requests.md 1.5). */
export interface ExposureSearchResponse {
    camera_configs: Record<string, CameraConfig>;
    results: Record<string, { state: string }>;
    warnings: { kind: string; camera_ids: string[]; text: string }[];
}

/** The button "Auto-set exposure (all cameras)" (no ids) and "Search again" (one id). The live state shows the rest. */
export const searchExposure = createAsyncThunk<ExposureSearchResponse, string[] | undefined, { state: RootState }>(
    'cameras/searchExposure',
    async (cameraIds) => {
        const response = await backendFetch(serverUrls.endpoints.exposureAuto, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(cameraIds ? { camera_ids: cameraIds } : null),
        });
        if (!response.ok) {
            throw new Error(errorDetail(await response.json().catch(() => null), response.statusText));
        }
        return response.json() as Promise<ExposureSearchResponse>;
    }
);

export const closeCameras = createAsyncThunk<void, void, { state: RootState }>(
    'cameras/close',
    async () => {
        const response = await backendFetch(serverUrls.endpoints.closeAll, {
            method: 'DELETE',
        });

        if (!response.ok) {
            throw new Error(`Failed to close cameras: ${errorDetail(await response.json().catch(() => null), response.statusText)}`);
        }
    }
);

/** True when a live state that came after `before` shows no camera group, within 3 s (camera-requests.md 1.8). */
async function groupGoneAfter(before: unknown[], getState: () => RootState): Promise<boolean> {
    for (const end = Date.now() + 3000; Date.now() < end; await new Promise(resolve => setTimeout(resolve, 100))) {
        const { cameraGroups, serverPid } = getState().connection;
        if (cameraGroups !== before && serverPid !== null && cameraGroups.length === 0) return true;
    }
    return false;
}
