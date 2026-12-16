// cameras-slice.ts
import { createSlice, PayloadAction } from '@reduxjs/toolkit';
import {
    CamerasState,
    CameraConfig, extractConfigSettings, areConfigsEqual,
} from './cameras-types';
import {
    detectCameras,
    camerasConnectOrUpdate,
    closeCameras,
    searchExposure,
    desiredConfigsSet,
} from './cameras-thunks';
import { copyHeldValues, serverStatusOf } from './exposure-row';
import { clampControls, keepControls } from './control-row';
import { serverStateReceived, serverDisconnected } from '../connection/connection-slice';
import { stopRecording } from '../recording/recording-thunks';
import {
    savePersistedCameraSettings,
    buildPersistedEntry,
    PersistedCameraSettingsMap,
} from './camera-settings-storage';
import { cameraStatesFromAppState, NOT_IN_GROUP, statusesAfterApply } from './camera-state';
import {
    BUSY_STATES, chosenRate, nextRateChecking, offeredRate, rateCheckingAtResponse, rateChoice, rateFallbackText, replacesDesired,
    withChosenRate,
} from './rate-choice';
import { labelText } from './camera-labels';
import { keepTicks, loadingEnded, loadingStarted, pendingAfterDetect, pendingAfterReject, ringNotClosedIds } from './camera-updates';

/** One rate for each camera (camera-requests.md 2.2, 2.8): the desired config of each camera gets it. */
const anyBusy = (state: CamerasState) => state.cameras.some(camera => BUSY_STATES.includes(camera.state ?? ''));

function setRate(state: CamerasState, rate: number): void {
    state.cameras.forEach(camera => {
        camera.desiredConfig.framerate = offeredRate(rate);  // a stored or picked 60 ends at 30 while OFFER_60 is off
        camera.hasConfigMismatch = !areConfigsEqual(camera.actualConfig, camera.desiredConfig);
    });
}

/** Copy the held value of each camera whose search is done into its desired config (camera-requests.md 1.3a, 1.8). */
function adoptHeldValues(state: CamerasState, groups: Parameters<typeof copyHeldValues>[1]): void {
    const desired = Object.fromEntries(state.cameras.map(camera => [camera.id, camera.desiredConfig]));
    const copied = copyHeldValues(desired, groups);
    if (copied === desired) return;
    state.cameras.forEach(camera => { camera.desiredConfig = copied[camera.id]; });
    persistAllCameraSettings(state);
}

/** Clamp the desired focus and gain of each camera to the ranges of its live status (camera-requests.md 1.8). */
function fitDesiredToRanges(state: CamerasState, groups: Parameters<typeof serverStatusOf>[0]): void {
    let changed = false;
    state.cameras.forEach(camera => {
        const fitted = clampControls(camera.desiredConfig, serverStatusOf(groups, camera.id)?.controls);
        if (fitted === camera.desiredConfig) return;
        camera.desiredConfig = fitted;
        camera.hasConfigMismatch = !areConfigsEqual(camera.actualConfig, camera.desiredConfig);
        changed = true;
    });
    if (changed) persistAllCameraSettings(state);
}

// Persist all current camera desired configs + selection to localStorage
function persistAllCameraSettings(state: CamerasState): void {
    const settingsMap: PersistedCameraSettingsMap = {};
    for (const camera of state.cameras) {
        settingsMap[camera.id] = buildPersistedEntry(camera.desiredConfig, camera.selected);
    }
    savePersistedCameraSettings(settingsMap);
}

const initialState: CamerasState = {
    cameras: [],
    isPaused: false,
    isLoading: false,
    error: null,
    rateNote: null,
    rateFallbackSeen: null,
    rateChecking: false,
    selectionPending: [],
    selectionSending: [],
    selectionWaitsForState: false,
    selectionAnswered: {},
    noSpareNote: null,
    ringNote: null,
    loadingIds: [],
    loading: 0,
    applyingIds: [],
    applyRestore: null,
    closeCount: 0,
    applyCloseCount: 0,
    deviceChanges: null,
    detectedChanges: null,
    deviceChangesSeen: null,
};

/** The desired config of each named camera; the stored settings follow (camera-requests.md 1.8a). */
function setDesiredConfigs(state: CamerasState, configs: Record<string, CameraConfig>): void {
    state.cameras.forEach(camera => {
        const config = configs[camera.id];
        if (!config) return;
        camera.desiredConfig = config;
        camera.hasConfigMismatch = !areConfigsEqual(camera.actualConfig, camera.desiredConfig);
    });
    persistAllCameraSettings(state);
}

/** An apply request or a detection starts or ends: nothing goes while one runs (camera-requests.md 1.8). */
function setLoading(state: CamerasState, ids: string[]): void {
    state.loadingIds = ids;
    state.loading = ids.length;
    state.isLoading = state.loading > 0;
}

/** No selection change waits or runs (a close, a lost server). */
function clearSelection(state: CamerasState): void {
    state.selectionPending = [];
    state.selectionSending = [];
    state.selectionWaitsForState = false;
    state.selectionAnswered = {};
    state.noSpareNote = null;
}

export const cameraSlice = createSlice({
    name: 'cameras',
    initialState,
    reducers: {
        // Q495: pause freezes the display only; the cameras and a recording go on. Un-pause shows the current frame.
        displayPauseToggled(state) {
            state.isPaused = !state.isPaused;
        },
        // The camera list shows `error`; a new selection, Detect or Close makes it stale
        cameraErrorCleared(state) {
            state.error = null;
        },
        // ========== Selection ==========
        cameraSelectionToggled: (state, action: PayloadAction<string>) => {
            const camera = state.cameras.find(cam => cam.id === action.payload);
            if (camera && !camera.deviceInfo.virtual) {  // virtual cameras are not supported yet
                camera.selected = !camera.selected;
                camera.desiredConfig.use_this_camera = camera.selected;
                const choice = rateChoice(state.cameras);
                if (camera.selected && chosenRate(state.cameras) === 60 && !choice.can60) {  // camera-requests.md 2.5
                    setRate(state, 30);
                    state.rateNote = choice.reasons.join(' ');
                }
                // 1.8: while cameras are open, the panel sends the tick at once (selectionRequest) [ADR-6YX0]
                if (state.cameras.some(cam => cam.inGroup) && !state.selectionPending.includes(camera.id)) {
                    state.selectionPending.push(camera.id);
                }
                state.noSpareNote = null;
            }
            persistAllCameraSettings(state);
        },
        // The pending ticks give no request (a tick and an untick of one camera): nothing waits
        selectionSettled(state) {
            state.selectionPending = [];
        },

        // ========== Frame rate (camera-requests.md 2.8) ==========
        // A pick of the one rate selector; the panel sends it at once while cameras stream (`check`: a sent pick of 60)
        frameRateChosen: (state, action: PayloadAction<{ rate: number; check: boolean }>) => {
            setRate(state, action.payload.rate);
            state.rateNote = null;
            state.rateChecking = action.payload.check;
            persistAllCameraSettings(state);
        },

        // ========== Configuration ==========
        // User updates desired config
        cameraDesiredConfigUpdated: (
            state,
            action: PayloadAction<{
                cameraId: string;
                config: Partial<CameraConfig>
            }>
        ) => {
            const camera = state.cameras.find(
                cam => cam.id === action.payload.cameraId
            );
            if (camera) {
                camera.desiredConfig = { ...camera.desiredConfig, ...action.payload.config };
                // Check if there's now a mismatch
                camera.hasConfigMismatch = !areConfigsEqual(camera.actualConfig, camera.desiredConfig);
            }
            persistAllCameraSettings(state);
        },


        configCopiedToAll: (state, action: PayloadAction<string>) => {
            const sourceCamera = state.cameras.find(cam => cam.id === action.payload);
            if (!sourceCamera) return;

            // Extract copyable settings (exclude identity fields)
            const settings = extractConfigSettings(sourceCamera.desiredConfig);

            state.cameras.forEach(camera => {
                if (camera.id !== action.payload) {
                    camera.desiredConfig = {
                        ...camera.desiredConfig,
                        ...settings
                    };
                    camera.hasConfigMismatch = !areConfigsEqual(camera.actualConfig, camera.desiredConfig);
                }
            });
            persistAllCameraSettings(state);
        },



    },

    extraReducers: (builder) => {
        builder
            // ========== Detect Cameras ==========
            .addCase(detectCameras.pending, (state, action) => {
                setLoading(state, loadingStarted(state.loadingIds, action.meta.requestId));
                state.error = null;
                state.deviceChangesSeen = state.deviceChanges;  // each detection covers the changes so far (1.8)
            })
            .addCase(detectCameras.fulfilled, (state, action) => {
                setLoading(state, loadingEnded(state.loadingIds, action.meta.requestId));
                // 1.8: while cameras are open, a new number or name, and a camera that is gone, go at once [B4CD 18]
                const groupIds = [...state.cameras, ...action.payload].filter(cam => cam.inGroup).map(cam => cam.id);
                const sendNow = pendingAfterDetect(action.payload, [...new Set(groupIds)]);
                state.selectionPending = [...new Set([...state.selectionPending, ...sendNow])];
                state.noSpareNote = null;
                // one rate also for a new camera (2.8); a tick made while the detection ran stays (1.8)
                state.cameras = withChosenRate(state.cameras, keepTicks(action.payload, state.cameras));
                setRate(state, chosenRate(state.cameras));  // a saved 60 loads as 30 while the UI offers no 60 fps (2.5)
                state.rateNote = null;  // a detection clears the note under the rate selector (2.4)
                persistAllCameraSettings(state);
            })
            .addCase(detectCameras.rejected, (state, action) => {
                const running = state.loadingIds.includes(action.meta.requestId);  // else it ended after a lost server (T-REQ-204)
                setLoading(state, loadingEnded(state.loadingIds, action.meta.requestId));
                if (running) state.error = action.error.message || 'Failed to detect cameras';
            })

            // ========== Connect Cameras ==========
            .addCase(camerasConnectOrUpdate.pending, (state, action) => {
                setLoading(state, loadingStarted(state.loadingIds, action.meta.requestId));
                // 1.8a: the cameras of this request show "Applying…" (with no configs: each selected camera)
                state.applyingIds = action.meta.arg?.configs ? Object.keys(action.meta.arg.configs)
                    : state.cameras.filter(camera => camera.selected).map(camera => camera.id);
                state.applyCloseCount = state.closeCount;
                const restore = action.meta.arg?.restore;
                state.applyRestore = restore ? { requestId: action.meta.requestId, configs: restore } : null;
                state.error = null;
                if (action.meta.arg?.kind === 'select') {  // the request holds each pending tick (selectionRequest)
                    state.selectionSending = Object.keys(action.meta.arg.configs ?? {});
                    state.selectionPending = [];
                }
            })
            .addCase(camerasConnectOrUpdate.fulfilled, (state, action) => {
                const running = state.loadingIds.includes(action.meta.requestId);  // else it ended after a lost server (T-REQ-204)
                setLoading(state, loadingEnded(state.loadingIds, action.meta.requestId));
                if (running) state.applyingIds = [];
                if (state.applyRestore?.requestId === action.meta.requestId) state.applyRestore = null;
                const { camera_configs: configs, camera_failures: failures, sentIds } = action.payload;
                const kind = action.meta.arg?.kind ?? 'settings';
                if (kind === 'select' && running) state.selectionSending = [];
                // An answer to a request that went before the last close of all cameras changes nothing (1.8)
                if (state.closeCount !== action.payload.closesAtSend) return;
                // The answer is newer than the live state: it decides the membership until a live state agrees (1.8)
                sentIds.forEach(id => { state.selectionAnswered[id] = id in configs; });
                // Q1055: no spare place, each camera reopened; the server keeps the failed ones failed (Q1078)
                if (kind === 'select') state.noSpareNote = action.payload.reopenedAll ? action.payload.failedIds ?? [] : null;
                // 1.8: an answer adds its cameras; none clears them (only a lost server) [U Q1174] [ADR-W5TP]
                const ring = ringNotClosedIds(action.payload.warnings);
                if (ring) state.ringNote = [...new Set([...(state.ringNote ?? []), ...ring])];
                const autoSent = sentIds.some(id => (configs[id] as CameraConfig | undefined)?.exposure_mode === 'AUTO');
                state.rateChecking = rateCheckingAtResponse(state.rateChecking, autoSent, anyBusy(state));
                const after = statusesAfterApply(state.cameras, configs, failures, sentIds);
                state.cameras.forEach(camera => {
                    const { status, sent } = after[camera.id];
                    Object.assign(camera, status);
                    const config = configs[camera.id] as CameraConfig | undefined;
                    if (!config) return;
                    camera.actualConfig = config;
                    // a camera not in the request, and each camera of a pick, keeps its unsaved edits (camera-requests.md 2.8)
                    if (replacesDesired(kind, sent, Boolean(failures?.[camera.id]))) camera.desiredConfig = keepControls(config, camera.desiredConfig);
                    camera.hasConfigMismatch = !areConfigsEqual(camera.actualConfig, camera.desiredConfig);
                });
                persistAllCameraSettings(state);
            })
            .addCase(camerasConnectOrUpdate.rejected, (state, action) => {
                const running = state.loadingIds.includes(action.meta.requestId);  // else it ended after a lost server (T-REQ-204)
                setLoading(state, loadingEnded(state.loadingIds, action.meta.requestId));
                if (running) state.applyingIds = [];
                // 1.8a: a refused settings request puts the applied configs back; not after a lost server did it
                if (state.applyRestore?.requestId === action.meta.requestId) {
                    setDesiredConfigs(state, state.applyRestore.configs);
                    state.applyRestore = null;
                }
                if (running) state.error = action.error.message || 'Failed to connect to cameras';
                state.rateChecking = false;
                if (action.meta.arg?.kind !== 'select') return;
                if (state.closeCount === state.applyCloseCount) {  // a 409 goes again at the next live state; else not again
                    state.selectionPending = pendingAfterReject(state.selectionPending, state.selectionSending, action.error.code, action.error.models);
                    state.selectionWaitsForState = action.error.code === '409';
                }
                if (running) state.selectionSending = [];  // also when the request failed after a close: no "Opening…" stays
            })


            // A reset, or the applied configs after a refused settings apply (camera-requests.md 1.8a)
            .addCase(desiredConfigsSet, (state, action) => setDesiredConfigs(state, action.payload))

            // ========== Close Cameras ==========
            .addCase(stopRecording.fulfilled, (state) => {
                state.deviceChangesSeen = null;  // also a recording that no live state showed [13D4 20]
            })
            .addCase(closeCameras.pending, (state) => {
                state.closeCount += 1;
            })
            .addCase(closeCameras.rejected, (state, action) => {
                state.error = action.error.message || 'Failed to close cameras';  // 1.8 [U Q1174]
            })
            .addCase(closeCameras.fulfilled, (state) => {
                clearSelection(state);
                state.cameras.forEach(camera => {
                    Object.assign(camera, NOT_IN_GROUP);
                    camera.metrics = undefined;
                    camera.hasConfigMismatch = false;
                });
                state.isPaused = false;
            })

            // ========== Server state snapshot (authoritative) ==========
            // Reconcile the observed connection state from the pushed snapshot.
            .addCase(serverStateReceived, (state, action) => {
                const live = cameraStatesFromAppState(Object.values(action.payload.state.camera_groups));
                state.cameras.forEach(camera => Object.assign(camera, live[camera.id] ?? NOT_IN_GROUP));
                state.selectionWaitsForState = false;  // a request that got 409 goes now (1.8)
                // 1.8 automatic rescan: the two counts of the server [ADR-13D4]
                state.deviceChanges = action.payload.state.device_changes ?? null;
                state.detectedChanges = action.payload.state.detected_changes ?? null;
                // Q1062: a rescan that a recording refused (409) runs after it; the recording blocks it meanwhile [13D4 20]
                if (Object.values(action.payload.state.camera_groups).some(group => group.recording_in_progress)) state.deviceChangesSeen = null;
                const liveIds = new Set(Object.values(action.payload.state.camera_groups).flatMap(group => Object.keys(group.configs)));
                for (const [id, inGroup] of Object.entries(state.selectionAnswered)) {
                    if (liveIds.has(id) === inGroup) delete state.selectionAnswered[id];  // the live state agrees
                }
                adoptHeldValues(state, action.payload.state);  // a search at an open: no response carries it [B14]
                fitDesiredToRanges(state, Object.values(action.payload.state.camera_groups));
                // 2.4: a new fall back to 30 fps. An item seen before (a state from before a pick or a detection) is old.
                const fallback = rateFallbackText(Object.values(action.payload.state.camera_groups));
                const newFallback = fallback !== null && fallback !== state.rateFallbackSeen;
                state.rateChecking = nextRateChecking(state.rateChecking, anyBusy(state), state.isLoading, newFallback);
                if (fallback && newFallback) {
                    setRate(state, 30);
                    state.rateNote = labelText(fallback, state.cameras);
                    persistAllCameraSettings(state);
                }
                state.rateFallbackSeen = fallback;
            })

            .addCase(searchExposure.rejected, (state, action) => {
                state.error = action.error.message || 'The exposure search failed';
            })

            // ========== Exposure search on request (camera-requests.md 1.5) ==========
            // The server set each searched camera to Auto; its response carries the held values [A6].
            .addCase(searchExposure.fulfilled, (state, action) => {
                const { camera_configs: configs, results } = action.payload;
                state.cameras.forEach(camera => {
                    if (results[camera.id]?.state === 'done') camera.desiredConfig = { ...camera.desiredConfig, exposure_mode: 'AUTO' };
                });
                const cameras = Object.fromEntries(Object.entries(results).map(([id, result]) => [id, { status: { exposure_search: result } }]));
                adoptHeldValues(state, { camera_groups: { response: { configs, cameras } } });
            })

            // On websocket disconnect, reset to "not connected" so nothing goes stale.
            .addCase(serverDisconnected, (state) => {
                // 1.8a: the lock ends with the connection; the request that runs did not change what the UI knows
                if (state.applyRestore) setDesiredConfigs(state, state.applyRestore.configs);
                state.applyRestore = null;
                state.applyingIds = [];
                setLoading(state, []);
                clearSelection(state);
                state.ringNote = null;  // not at a Close All: the memory is still held (1.8) [ADR-VV21]
                state.deviceChanges = null;
                state.detectedChanges = null;
                state.deviceChangesSeen = null;
                state.cameras.forEach(camera => {
                    Object.assign(camera, NOT_IN_GROUP);
                    camera.metrics = undefined;
                    camera.hasConfigMismatch = false;
                });
                state.isPaused = false;
            });
    },
});

export const {
    displayPauseToggled,
    cameraErrorCleared,
    cameraSelectionToggled,
    selectionSettled,
    frameRateChosen,
    cameraDesiredConfigUpdated,
    configCopiedToAll,
} = cameraSlice.actions;
