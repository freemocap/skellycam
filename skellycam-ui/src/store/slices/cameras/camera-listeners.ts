import { startAppListening } from '../../listener';
import { buildPersistedEntry, savePersistedCameraSettings } from './camera-settings-storage';
import type { Camera } from './cameras-types';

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
