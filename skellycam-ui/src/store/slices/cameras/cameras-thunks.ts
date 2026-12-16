// cameras-thunks.ts
import { createAction, createAsyncThunk, miniSerializeError, type SerializedError } from '@reduxjs/toolkit';
import { RootState, type AppDispatch } from '../../types';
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
    areConfigsEqual,
} from './cameras-types';
import { selectIsLoading, selectSelectedCameraConfigs } from './cameras-selectors';
import { applyRequestBody } from './camera-number';
import { ApplyKind, closeAllAndConnect, detectQuery, pendingCameraChanges, reopenConfigs, resetConfig, selectedAfterDetect, settingsRequest, updateRequestConfigs } from './camera-updates';
import { serverStatusOf } from './exposure-row';
import { cameraStatesFromAppState, NOT_IN_GROUP } from './camera-state';
import { withControlRanges } from './control-row';
import { errorDetail } from '../error-detail';
import { CAMERA_UNCHECKED, CAMERA_UNCHECKED_EVENT, uncheckedEventDetail, uncheckedRefusal, withNotNow } from './unchecked-gate';
import type { UncheckedModel } from '@/certify-app/types';
import type { NotNowModel } from '@/certify-app/unchecked-camera';
import {
    loadPersistedCameraSettings,
    savePersistedCameraSettings,
    storedDesiredConfig,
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
                ?? (saved ? storedDesiredConfig(defaultConfig, saved.desiredConfig, saved.focusRule) : { ...defaultConfig });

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
            };
        });
    }
);

async function applyConfigs(configs: Record<string, CameraConfig>, cameras: Camera[], retry: string[] = [],
                            carry = false, notNowModels: NotNowModel[] = []): Promise<ConnectCamerasResponse> {
    // A stored config can hold the number of an earlier detection: the request never sends it (camera-requests.md 8.1)
    const request: CamerasConnectOrUpdateRequest = withNotNow(applyRequestBody(configs, cameras, retry), notNowModels);
    if (carry) request.carry_failures = true;  // windows-capture.md 11.3 [U Q1078]
    const response = await backendFetch(serverUrls.endpoints.camerasConnectOrUpdate, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
    });
    if (!response.ok) {
        const body = await response.json().catch(() => null);
        const models = uncheckedRefusal(response.status, body);
        // `code`: the HTTP status, which the rejected action keeps; a 409 of a tick goes again (camera-requests.md 1.8).
        // A refusal of the gate has its own code and its models: the pop-up answers it (certify.md 22.6).
        throw Object.assign(new Error(errorDetail(body, response.statusText)),
                            models ? { code: CAMERA_UNCHECKED, models } : { code: String(response.status) });
    }
    return response.json() as Promise<ConnectCamerasResponse>;
}

/** The rejected action keeps the models of a refusal of the gate, so that the slice puts back only the other ticks. */
type ThunkError = SerializedError & { models?: UncheckedModel[] };
const serializeRefusal = (error: unknown): ThunkError => {
    const models = (error as { models?: UncheckedModel[] } | null)?.models;
    return { ...miniSerializeError(error), ...(models ? { models } : {}) };
};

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
    // restore: the applied configs that a refusal or a lost server puts back (a settings request, camera-requests.md 1.8a)
    // notNowModels: the answer "Not now" of the pop-up of an unchecked camera model, for these models (certify.md 22.6)
    { configs?: Record<string, CameraConfig>; kind?: ApplyKind; retry?: string[]; restore?: Record<string, CameraConfig>;
      notNowModels?: NotNowModel[] } | undefined,
    { state: RootState; serializedErrorType: ThunkError }
>(
    'cameras/connect',
    async ({ configs: onlyConfigs, kind = 'settings', retry = [], notNowModels = [] } = {}, { getState, dispatch, requestId }) => {
        // The pop-up opens only for a current request: no close and no lost server since it was sent (certify.md 22.4)
        const current = (closeCount: number, closes: number, loadingIds: string[]) =>
            closeCount === closes && loadingIds.includes(requestId);
        const announce = (closes: number) => (error: unknown): never => {
            const now = getState().cameras;
            const detail = uncheckedEventDetail(error, current(now.closeCount, closes, now.loadingIds));
            if (detail) window.dispatchEvent(new CustomEvent(CAMERA_UNCHECKED_EVENT, { detail }));
            throw error;
        };
        // focus and gain fit the range of the live status before they go (camera-requests.md 1.8) [AP5N 15]
        const configs = withControlRanges(onlyConfigs ?? selectSelectedCameraConfigs(getState()), getState().connection.cameraGroups);
        if (Object.keys(configs).length === 0) {
            throw new Error('No cameras selected for connection');
        }
        const closesAtSend = getState().cameras.closeCount;
        const response = await applyConfigs(configs, getState().cameras.cameras, retry, false, notNowModels)
            .catch(announce(closesAtSend));
        if (!closeAllAndConnect(kind, configs, response.camera_configs)) {
            return { ...response, sentIds: Object.keys(configs), closesAtSend };
        }
        // The server left out a camera to open (a running group with no spare place left, windows-capture.md 11.3, or an
        // empty group): close all, connect the selected (Q1055), with carry_failures and no retry list: the server keeps
        // each failed or dead camera failed in the new group, from its own memory (windows-capture.md 11.3, Q1078).
        const { configs: all, failedIds } = reopenConfigs(withControlRanges(selectSelectedCameraConfigs(getState()), getState().connection.cameraGroups), getState().cameras.cameras);
        const stateAtClose = getState().connection.cameraGroups;  // each live state makes a new array
        try {
            await dispatch(closeCameras()).unwrap();
        } catch (error) {
            // 1.8 [U Q1174]: a group with a camera that did not close stays in the live state (host-api.md 6)
            if (!await groupGoneAfter(stateAtClose, getState)) throw error;
        }
        const reopenAtSend = getState().cameras.closeCount;  // after the own close: this answer counts
        return { ...(await applyConfigs(all, getState().cameras.cameras, [], true, notNowModels).catch(announce(reopenAtSend))),
                 sentIds: Object.keys(all), closesAtSend: reopenAtSend, reopenedAll: true, failedIds };
    },
    { serializeError: serializeRefusal }
);


/** "Update Cameras" (no `ids`: each ticked failed camera) and the Retry of a tile (`ids`: that camera): the request
 * opens only these cameras again; the server keeps each camera that it does not name, so open cameras are not closed
 * or reopened (windows-capture.md 8.3). The one sender of a retry list (ADR-Z7F3) [ADR-32PN]. */
export const retryCameras = (ids?: string[]) => (dispatch: AppDispatch, getState: () => RootState) => {
    const { cameras, connection } = getState();
    const groupConfigs: Record<string, CameraConfig> = Object.assign({}, ...connection.cameraGroups.map(group => group.configs));
    const retry = ids ?? pendingCameraChanges(cameras.cameras, Object.keys(groupConfigs), groupConfigs).retry;
    const configs = updateRequestConfigs(cameras.cameras, { retry, close: [], add: [], renumber: [] }, groupConfigs);
    return dispatch(camerasConnectOrUpdate({ configs, kind: 'update-cameras', retry }));
};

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

/** A reset, or the applied configs after a refused settings apply (camera-requests.md 1.8a): the desired config of each
 * named camera; the ticks stay, and the stored settings hold the configs of the list only. */
export const desiredConfigsSet = createAction<Record<string, CameraConfig>>('cameras/desiredConfigsSet');

/** Each setting applies at once (camera-requests.md 1.8a, 1.8b) [ADR-1P9T]: one settings apply with the cameras of
 * `ids` (no `ids`: "Update Settings" and "Reset all") that stream, take a change now and differ from their applied
 * config. A change that does not go stays in the desired config. A refused request puts the applied config back, and
 * nothing goes again by itself. */
export const applyCameraSettings = createAsyncThunk<void, string[] | undefined, { state: RootState }>(
    'cameras/applySettings',
    async (ids, { getState, dispatch }) => {
        const state = getState();
        if (state.recording.isRecording || selectIsLoading(state)) return;  // locked (1.8b item 1): no queue
        const applied: Record<string, CameraConfig> = Object.assign({}, ...state.connection.cameraGroups.map(group => group.configs));
        const configs = settingsRequest(state.cameras.cameras, applied, ids, (a, d) => !areConfigsEqual(a, d));
        if (!configs) return;
        // a refusal puts `restore` back (the rejected reducer); the error line shows the reason
        await dispatch(camerasConnectOrUpdate({ configs, restore: Object.fromEntries(Object.keys(configs).map(id => [id, applied[id]])) }));
    }
);

/** "Reset" of one camera (`ids`) or of all cameras (camera-requests.md 1.8a): the defaults, then ONE settings apply. */
export const resetCameraSettings = createAsyncThunk<void, string[] | undefined, { state: RootState }>(
    'cameras/resetSettings',
    async (ids, { getState, dispatch }) => {
        const { cameras, connection } = getState();
        dispatch(desiredConfigsSet(Object.fromEntries(cameras.cameras.filter(camera => !ids || ids.includes(camera.id))
            .map(camera => [camera.id, resetConfig(createDefaultCameraConfig(camera.id, camera.index, camera.name),
                camera.desiredConfig, serverStatusOf(connection.cameraGroups, camera.id)?.controls?.focus ?? undefined)]))));
        await dispatch(applyCameraSettings(ids));
    }
);
