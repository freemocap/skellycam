// cameras-slice.ts
import { createSlice, type ActionReducerMapBuilder, type PayloadAction } from '@reduxjs/toolkit';
import {
    type CamerasState,
    type CameraConfig, extractConfigSettings,
} from './cameras-types.ts';
import {
    detectCameras,
    camerasConnectOrUpdate,
    closeCameras,
    searchExposure,
    desiredConfigsSet,
} from './cameras-thunks.ts';
import { copyHeldValues, serverStatusOf } from './exposure-row.ts';
import { clampControls, keepControls } from './control-row.ts';
import type { CamerasHost, CamerasMatchers } from '../host-types.ts';
import { loadFilterVirtual } from './camera-settings-storage.ts';
import { cameraStatesFromAppState, NOT_IN_GROUP, statusesAfterApply } from './camera-state.ts';
import {
    BUSY_STATES, chosenRate, nextRateChecking, offeredRate, rateCheckingAtResponse, rateChoice, rateFallbackText, replacesDesired,
    withChosenRate,
} from './rate-choice.ts';
import { labelText } from './camera-labels.ts';
import { keptAfterDetect } from './camera-reopen.ts';
import { keepTicks, loadingEnded, loadingStarted, pendingAfterDetect, pendingAfterReject, ringNotClosedIds } from './camera-updates.ts';

/** One rate for each camera (camera-requests.md 2.2, 2.8): the desired config of each camera gets it. */
const anyBusy = (state: CamerasState) => state.cameras.some(camera => BUSY_STATES.includes(camera.state ?? ''));

function setRate(state: CamerasState, rate: number): void {
    state.cameras.forEach(camera => {
        camera.desiredConfig.framerate = offeredRate(rate);  // a stored or picked 60 ends at 30 while OFFER_60 is off
    });
}

/** Copy the held value of each camera whose search is done into its desired config (camera-requests.md 1.3a, 1.8). */
function adoptHeldValues(state: CamerasState, groups: Parameters<typeof copyHeldValues>[1]): void {
    const desired = Object.fromEntries(state.cameras.map(camera => [camera.id, camera.desiredConfig]));
    const copied = copyHeldValues(desired, groups);
    if (copied === desired) return;
    state.cameras.forEach(camera => { camera.desiredConfig = copied[camera.id]; });
}

/** Clamp the desired focus and gain of each camera to the ranges of its live status (camera-requests.md 1.8). */
function fitDesiredToRanges(state: CamerasState, groups: Parameters<typeof serverStatusOf>[0]): void {
    state.cameras.forEach(camera => {
        const fitted = clampControls(camera.desiredConfig, serverStatusOf(groups, camera.id)?.controls);
        if (fitted === camera.desiredConfig) return;
        camera.desiredConfig = fitted;
    });
}

const initialState: CamerasState = {
    cameras: [],
    isPaused: false,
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
    applyingIds: [],
    applyRestore: null,
    closeCount: 0,
    applyCloseCount: 0,
    deviceChanges: null,
    detectedChanges: null,
    deviceChangesSeen: null,
    openCameraSettingsId: null,
    openCameraSettingsFrom: null,
    filterVirtualCameras: true,
    filterDetectDue: false,
};

/** The desired config of each named camera; the stored settings follow (camera-requests.md 1.8a, camera-listeners.ts). */
function setDesiredConfigs(state: CamerasState, configs: Record<string, CameraConfig>): void {
    state.cameras.forEach(camera => {
        const config = configs[camera.id];
        if (!config) return;
        camera.desiredConfig = config;
    });
}

/** An apply request or a detection starts or ends: nothing goes while one runs (camera-requests.md 1.8). */
function setLoading(state: CamerasState, ids: string[]): void {
    state.loadingIds = ids;
}

/** The UI no longer has a camera group (a close of all cameras, a lost server): no row is live, and no selection
 * change waits or runs. */
function resetLive(state: CamerasState): void {
    state.selectionPending = [];
    state.selectionSending = [];
    state.selectionWaitsForState = false;
    state.selectionAnswered = {};
    state.noSpareNote = null;
    state.cameras.forEach(camera => {
        Object.assign(camera, NOT_IN_GROUP);
    });
    state.isPaused = false;
}

const reducers = {
        // Q495: pause freezes the display only; the cameras and a recording go on. Un-pause shows the current frame.
        displayPauseToggled(state: CamerasState) {
            state.isPaused = !state.isPaused;
        },
        // The camera list shows `error`; a new selection, Detect or Close makes it stale
        cameraErrorCleared(state: CamerasState) {
            state.error = null;
        },
        // On: the virtual rows go at once, with no request (they have no tick and no settings). Off: one detect lists them.
        filterVirtualCamerasToggled(state: CamerasState) {
            state.filterVirtualCameras = !state.filterVirtualCameras;
            if (state.filterVirtualCameras) state.cameras = state.cameras.filter(camera => !camera.deviceInfo.virtual);
            state.filterDetectDue = !state.filterVirtualCameras;
        },
        // ========== Selection ==========
        cameraSelectionToggled: (state: CamerasState, action: PayloadAction<string>) => {
            const camera = state.cameras.find(cam => cam.id === action.payload);
            if (camera && !camera.deviceInfo.virtual) {  // virtual cameras are not supported yet
                camera.selected = !camera.selected;
                camera.desiredConfig.use_this_camera = camera.selected;
                const choice = rateChoice(state.cameras);
                if (camera.selected && chosenRate(state.cameras) === 60 && !choice.can60) {  // camera-requests.md 2.5
                    setRate(state, 30);
                    state.rateNote = choice.reasons.join(' ');
                }
                // 1.8: while cameras are open, the request listener sends the tick at once (selectionRequest) [ADR-6YX0]
                if (state.cameras.some(cam => cam.inGroup) && !state.selectionPending.includes(camera.id)) {
                    state.selectionPending.push(camera.id);
                }
                state.noSpareNote = null;
            }
        },
        // The pending ticks give no request (a tick and an untick of one camera): nothing waits
        selectionSettled(state: CamerasState) {
            state.selectionPending = [];
        },

        // ========== Frame rate (camera-requests.md 2.8) ==========
        // A pick of the one rate selector; the panel sends it at once while cameras stream (`check`: a sent pick of 60)
        frameRateChosen: (state: CamerasState, action: PayloadAction<{ rate: number; check: boolean }>) => {
            setRate(state, action.payload.rate);
            state.rateNote = null;
            state.rateChecking = action.payload.check;
        },

        // ========== Configuration ==========
        // User updates desired config
        cameraDesiredConfigUpdated: (
            state: CamerasState,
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
            }
        },


        configCopiedToAll: (state: CamerasState, action: PayloadAction<string>) => {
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
                }
            });
        },

        openCameraSettings: (state: CamerasState, action: PayloadAction<{ id: string; from: 'row' | 'tile' }>) => {
            state.openCameraSettingsId = action.payload.id;
            state.openCameraSettingsFrom = action.payload.from;
        },
        closeCameraSettings: (state: CamerasState) => {
            state.openCameraSettingsId = null;
            state.openCameraSettingsFrom = null;
        },
};

// The action creators; createCamerasReducer makes a slice with the same name and reducers, so the types are equal.
const cameraActions = createSlice({ name: 'cameras', initialState, reducers });

function addCases(builder: ActionReducerMapBuilder<CamerasState>, host: CamerasMatchers): void {
        builder
            // ========== Detect Cameras ==========
            .addCase(detectCameras.pending, (state, action) => {
                setLoading(state, loadingStarted(state.loadingIds, action.meta.requestId));
                state.error = null;
                state.deviceChangesSeen = state.deviceChanges;  // each detection covers the changes so far (1.8)
                state.filterDetectDue = false;  // each detection sends the setting of the filter
            })
            .addCase(detectCameras.fulfilled, (state, action) => {
                setLoading(state, loadingEnded(state.loadingIds, action.meta.requestId));
                // a detection sent with the filter off that ends after a turn-on lists no virtual camera
                const detected = state.filterVirtualCameras ? action.payload.filter(cam => !cam.deviceInfo.virtual) : action.payload;
                // 1.8 [U Q1708]: a ticked camera of the group that the detection no longer lists keeps its row (the reopen
                // after an unplug)
                const kept = keptAfterDetect(state.cameras, new Set(detected.map(cam => cam.id)));
                // 1.8: while cameras are open, a new number or name, and a camera that is gone, go at once [B4CD 18]
                const groupIds = [...state.cameras, ...detected].filter(cam => cam.inGroup).map(cam => cam.id);
                const sendNow = pendingAfterDetect([...detected, ...kept], [...new Set(groupIds)]);
                state.selectionPending = [...new Set([...state.selectionPending, ...sendNow])];
                state.noSpareNote = null;
                // one rate also for a new camera (2.8); a tick made while the detection ran stays (1.8)
                state.cameras = withChosenRate(state.cameras, [...keepTicks(detected, state.cameras), ...kept]);
                setRate(state, chosenRate(state.cameras));  // a saved 60 loads as 30 while the UI offers no 60 fps (2.5)
                state.rateNote = null;  // a detection clears the note under the rate selector (2.4)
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
                });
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
            .addCase(closeCameras.pending, (state) => {
                state.closeCount += 1;
            })
            .addCase(closeCameras.rejected, (state, action) => {
                state.error = action.error.message || 'Failed to close cameras';  // 1.8 [U Q1174]
            })
            .addCase(closeCameras.fulfilled, (state) => {
                resetLive(state);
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

            // ========== The actions of the host (specs/shared-packages.md 7): matchers come after the cases ==========
            .addMatcher(host.isRecordingStopped, (state) => {
                state.deviceChangesSeen = null;  // also a recording that no live state showed [13D4 20]
            })

            // ========== Server state snapshot (authoritative) ==========
            // Reconcile the observed connection state from the pushed snapshot.
            .addMatcher(host.isServerState, (state, action) => {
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
                state.rateChecking = nextRateChecking(state.rateChecking, anyBusy(state), state.loadingIds.length > 0, newFallback);
                if (fallback && newFallback) {
                    setRate(state, 30);
                    state.rateNote = labelText(fallback, state.cameras);
                }
                state.rateFallbackSeen = fallback;
            })

            // On websocket disconnect, reset to "not connected" so nothing goes stale.
            .addMatcher(host.isServerGone, (state) => {
                // 1.8a: the lock ends with the connection; the request that runs did not change what the UI knows
                if (state.applyRestore) setDesiredConfigs(state, state.applyRestore.configs);
                state.applyRestore = null;
                state.applyingIds = [];
                setLoading(state, []);
                resetLive(state);
                state.ringNote = null;  // not at a Close All: the memory is still held (1.8) [ADR-VV21]
                state.deviceChanges = null;
                state.detectedChanges = null;
                state.deviceChangesSeen = null;
            });
}

/** The reducer of the module, for the key `cameras` of the store of the host. `host` gives the three actions of the host
 * that it takes in the same dispatch: the app_state message, the loss of the server and the end of a recording.
 * `storageKeys`: those of the host. The stored filter loads when the store is made, so the first render shows it. */
export function createCamerasReducer(host: CamerasMatchers, storageKeys: Pick<CamerasHost['storageKeys'], 'filterVirtual'>) {
    const initial = (): CamerasState => ({ ...initialState, filterVirtualCameras: loadFilterVirtual(storageKeys.filterVirtual) });
    return createSlice({ name: 'cameras', initialState: initial, reducers, extraReducers: builder => addCases(builder, host) }).reducer;
}

export const {
    displayPauseToggled,
    cameraErrorCleared,
    filterVirtualCamerasToggled,
    cameraSelectionToggled,
    selectionSettled,
    frameRateChosen,
    cameraDesiredConfigUpdated,
    configCopiedToAll,
    openCameraSettings,
    closeCameraSettings,
} = cameraActions.actions;
