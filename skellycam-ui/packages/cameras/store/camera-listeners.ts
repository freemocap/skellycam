import { addListener, type TypedStartListening, type UnsubscribeListener } from '@reduxjs/toolkit';
import { buildPersistedEntry, saveFilterVirtual, savePersistedCameraSettings } from './camera-settings-storage.ts';
import type { Camera, CameraConfig } from './cameras-types.ts';
import type { CamerasDispatch, CamerasExtra, CamerasHost, CamerasRoot } from '../host-types.ts';
import { selectIsLoading } from './cameras-selectors.ts';
import { filterVirtualCamerasToggled, selectionSettled } from './cameras-slice.ts';
import { camerasConnectOrUpdate, detectCameras, retryCameras } from './cameras-thunks.ts';
import { AUTO_DETECT, autoRescanDue, selectionRequest } from './camera-updates.ts';
import { emptyReopen, reopenAfterDetect, reopenAfterUserRetry, reopenStep } from './camera-reopen.ts';

/** True when a row was added or removed, or changed its tick or its desired config: the parts that are stored. */
const storedPartChanged = (now: Camera[], before: Camera[]) => now.length !== before.length
    || now.some((camera, i) => camera.id !== before[i].id || camera.selected !== before[i].selected || camera.desiredConfig !== before[i].desiredConfig);

/** Store the settings of the list under the key of the host. A thunk, because the host is the extra argument of the
 * thunks and not of the listener middleware. */
const saveCameraSettings = () => (_dispatch: CamerasDispatch, getState: () => CamerasRoot, { cameras: host }: CamerasExtra) =>
    savePersistedCameraSettings(host.storageKeys.settings, Object.fromEntries(
        getState().cameras.cameras.map(camera => [camera.id, buildPersistedEntry(camera.desiredConfig, camera.selected)])));

/** The listeners of the module on the listener middleware of the host (specs/shared-packages.md 7).
 *
 * The stored settings follow the list (camera-requests.md 1.8a). One writer for each change of the list, so that no
 * reducer can forget it; an unchanged list writes nothing, so an empty list before the first detection never wipes the
 * stored settings [ADR-32PN]. */
export function startCameraListeners(startListening: TypedStartListening<CamerasRoot, CamerasDispatch>): () => void {
    const stops = [
        startListening({
            predicate: (_action, current, previous) => storedPartChanged(current.cameras.cameras, previous.cameras.cameras),
            effect: (_action, api) => { api.dispatch(saveCameraSettings()); },
        }),
        // only the package writes the filter: the host reads it with selectFilterVirtualCameras
        startListening({ actionCreator: filterVirtualCamerasToggled, effect: (_action, api) => { api.dispatch(saveFilterVirtualSetting()); } }),
    ];
    return () => stops.forEach(stop => stop());
}

const saveFilterVirtualSetting = () => (_dispatch: CamerasDispatch, getState: () => CamerasRoot, { cameras: host }: CamerasExtra) =>
    saveFilterVirtual(host.storageKeys.filterVirtual, getState().cameras.filterVirtualCameras);

/** A tick opens and an untick closes at once while cameras are open: one request at a time, with the ticks that wait
 * (camera-requests.md 1.8, must 1 of ADR-H6MG) [ADR-6YX0]. Ticks are disabled during a recording (Q1054). */
function sendSelection(host: CamerasHost, state: CamerasRoot, dispatch: CamerasDispatch): void {
    const { cameras, selectionPending, selectionWaitsForState, selectionAnswered } = state.cameras;
    const { cameraGroups, isRecording } = host.live(state);
    const groupConfigs: Record<string, CameraConfig> = Object.assign({}, ...cameraGroups.map(group => group.configs));
    const blocked = selectIsLoading(state) || isRecording || selectionWaitsForState;
    const configs = selectionRequest(cameras, groupConfigs, selectionPending, blocked, selectionAnswered);
    if (configs) dispatch(camerasConnectOrUpdate({ configs, kind: 'select' }));  // the store keeps an error
    // nothing to send (a tick and an untick of one camera); with no live group yet, the ticks wait for it
    else if (!blocked && selectionPending.length > 0 && Object.keys(groupConfigs).length > 0) dispatch(selectionSettled());
}

/** A camera was plugged in or out (windows-capture.md 7.6): the Detect path, with the modes of new cameras only. It
 * waits for a detection, an apply and a recording (Q1062), and for a blocked detect of the host (specs/shared-packages.md
 * 7). Only a change of `rescanInputs` runs it, so an app_state during a block sends nothing, and its end sends once. */
function sendRescan(host: CamerasHost, state: CamerasRoot, dispatch: CamerasDispatch): void {
    const { deviceChanges, detectedChanges, deviceChangesSeen, filterDetectDue } = state.cameras;
    const { isRecording, detectBlocked } = host.live(state);
    const blocked = selectIsLoading(state) || isRecording || !!detectBlocked;
    if (autoRescanDue(deviceChanges, detectedChanges, deviceChangesSeen, blocked)) dispatch(detectCameras({ newOnly: true }));
    // a turn-off of the virtual-camera filter: one detect in the automatic form, with the locks of the rescan
    // (specs/shared-packages.md 7); a rescan also sends the setting, so it covers it
    else if (filterDetectDue && !blocked) dispatch(detectCameras(AUTO_DETECT));
}

const rescanInputs = (host: CamerasHost, state: CamerasRoot) =>
    [state.cameras.deviceChanges, state.cameras.detectedChanges, state.cameras.filterDetectDue, selectIsLoading(state),
     host.live(state).isRecording, !!host.live(state).detectBlocked];

/** The automatic requests of the camera list, while it is shown (the panel starts it at mount; the returned function
 * stops it): after each action, the selection request, then the rescan when one of its inputs changed, then the reopen
 * after an unplug (camera-reopen.ts). The selection
 * reads the state of the action; the rescan reads the store after it, so that an apply that the selection started
 * blocks it (camera-requests.md 1.8) [ADR-13D4] [ADR-32PN]. */
export const startCameraRequests = () => (dispatch: CamerasDispatch, getState: () => CamerasRoot, { cameras: host }: CamerasExtra): (() => void) => {
    // the reopen after an unplug (camera-reopen.ts) [ADR-J3FH]: its book, and the wake-up at the end of its wait
    let book = emptyReopen();
    let wake: ReturnType<typeof setTimeout> | undefined;
    const sendReopen = () => {
        const state = getState(), { isRecording } = host.live(state);
        const blocked = selectIsLoading(state) || isRecording || state.cameras.selectionWaitsForState;
        const step = reopenStep(book, state.cameras.cameras, Date.now(), blocked);
        book = step.book;
        clearTimeout(wake);
        if (step.wakeIn !== null) wake = setTimeout(sendReopen, step.wakeIn);
        step.send.forEach(id => { void dispatch(retryCameras([id], true)); });  // the store keeps an error
    };
    // a new effect for each start: RTK merges a second listener with the same effect into the first (ADR-32PN)
    // The listener middleware of the store answers addListener with the stop function; ThunkDispatch does not type it.
    const stop = dispatch(addListener.withTypes<CamerasRoot, CamerasDispatch>()({
        predicate: () => true,
        effect: (action, api) => {
            const atAction = api.getState();
            sendSelection(host, atAction, api.dispatch);
            const before = rescanInputs(host, api.getOriginalState());
            if (rescanInputs(host, atAction).some((input, i) => input !== before[i])) sendRescan(host, api.getState(), api.dispatch);
            if (detectCameras.fulfilled.match(action)) {
                book = reopenAfterDetect(book, api.getOriginalState().cameras.cameras, action.payload, Date.now());
            } else if (camerasConnectOrUpdate.pending.match(action) && action.meta.arg?.kind === 'update-cameras' && !action.meta.arg.auto) {
                book = reopenAfterUserRetry(book, action.meta.arg.retry ?? []);
            }
            sendReopen();
        },
    })) as unknown as UnsubscribeListener;
    sendSelection(host, getState(), dispatch);
    sendRescan(host, getState(), dispatch);
    return () => { clearTimeout(wake); stop(); };
};
