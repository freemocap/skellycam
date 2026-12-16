import { startAppListening } from '../../listener';
import { buildPersistedEntry, savePersistedCameraSettings } from './camera-settings-storage';
import type { Camera, CameraConfig } from './cameras-types';
import type { AppDispatch, RootState } from '../../types';
import { selectIsLoading } from './cameras-selectors';
import { selectionSettled } from './cameras-slice';
import { camerasConnectOrUpdate, detectCameras } from './cameras-thunks';
import { autoRescanDue, selectionRequest } from './camera-updates';

/** True when a row was added or removed, or changed its tick or its desired config: the parts that are stored. */
const storedPartChanged = (now: Camera[], before: Camera[]) => now.length !== before.length
    || now.some((camera, i) => camera.id !== before[i].id || camera.selected !== before[i].selected || camera.desiredConfig !== before[i].desiredConfig);

/** The stored settings follow the list (camera-requests.md 1.8a). One writer for each change of the list, so that no
 * reducer can forget it; an unchanged list writes nothing, so an empty list before the first detection never wipes the
 * stored settings [ADR-32PN]. */
export function startPersistingCameraSettings(): () => void {
    return startAppListening({
        predicate: (_action, current, previous) => storedPartChanged(current.cameras.cameras, previous.cameras.cameras),
        effect: (_action, api) => savePersistedCameraSettings(Object.fromEntries(
            api.getState().cameras.cameras.map(camera => [camera.id, buildPersistedEntry(camera.desiredConfig, camera.selected)]))),
    });
}

/** A tick opens and an untick closes at once while cameras are open: one request at a time, with the ticks that wait
 * (camera-requests.md 1.8, must 1 of ADR-H6MG) [ADR-6YX0]. Ticks are disabled during a recording (Q1054). */
function sendSelection(state: RootState, dispatch: AppDispatch): void {
    const { cameras, selectionPending, selectionWaitsForState, selectionAnswered } = state.cameras;
    const groupConfigs: Record<string, CameraConfig> = Object.assign({}, ...state.connection.cameraGroups.map(group => group.configs));
    const blocked = selectIsLoading(state) || state.recording.isRecording || selectionWaitsForState;
    const configs = selectionRequest(cameras, groupConfigs, selectionPending, blocked, selectionAnswered);
    if (configs) dispatch(camerasConnectOrUpdate({ configs, kind: 'select' }));  // the store keeps an error
    // nothing to send (a tick and an untick of one camera); with no live group yet, the ticks wait for it
    else if (!blocked && selectionPending.length > 0 && Object.keys(groupConfigs).length > 0) dispatch(selectionSettled());
}

/** A camera was plugged in or out (windows-capture.md 7.6): the Detect path, with the modes of new cameras only. It
 * waits for a detection, an apply and a recording (Q1062). */
function sendRescan(state: RootState, dispatch: AppDispatch): void {
    const { deviceChanges, detectedChanges, deviceChangesSeen } = state.cameras;
    if (autoRescanDue(deviceChanges, detectedChanges, deviceChangesSeen, selectIsLoading(state) || state.recording.isRecording)) {
        dispatch(detectCameras({ filterVirtual: true, newOnly: true }));
    }
}

const rescanInputs = (state: RootState) =>
    [state.cameras.deviceChanges, state.cameras.detectedChanges, selectIsLoading(state), state.recording.isRecording];

/** The automatic requests of the camera list, while it is shown (the panel starts it at mount; the returned function
 * stops it): after each action, the selection request, then the rescan when one of its inputs changed. The selection
 * reads the state of the action; the rescan reads the store after it, so that an apply that the selection started
 * blocks it (camera-requests.md 1.8) [ADR-13D4] [ADR-32PN]. */
export const startCameraRequests = () => (dispatch: AppDispatch, getState: () => RootState): (() => void) => {
    // a new effect for each start: RTK merges a second listener with the same effect into the first (ADR-32PN)
    const stop = startAppListening({
        predicate: () => true,
        effect: (_action, api) => {
            const atAction = api.getState();
            sendSelection(atAction, api.dispatch);
            const before = rescanInputs(api.getOriginalState());
            if (rescanInputs(atAction).some((input, i) => input !== before[i])) sendRescan(api.getState(), api.dispatch);
        },
    });
    sendSelection(getState(), dispatch);
    sendRescan(getState(), dispatch);
    return stop;
};
