// Run: node --experimental-strip-types --test packages/cameras/tests/unit/stored-settings.test.ts
// The stored camera settings under storageKeys.settings: a bad entry is skipped and the good ones load; a detect with a
// bad entry does not fail. A store that does not parse gives no settings.
import assert from 'node:assert/strict';
import test from 'node:test';
import { configureStore } from '@reduxjs/toolkit';
import type { CamerasDispatch, CamerasHost } from '../../host-types.ts';
import { createCamerasReducer } from '../../store/cameras-slice.ts';
import { detectCameras } from '../../store/cameras-thunks.ts';
import { selectCameras, selectError } from '../../store/cameras-selectors.ts';
import { USER_DETECT } from '../../store/camera-updates.ts';
import { loadPersistedCameraSettings } from '../../store/camera-settings-storage.ts';

const KEY = 'host-camera-settings';
const storage = new Map<string, string>();
Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: {
        getItem: (key: string) => storage.get(key) ?? null,
        setItem: (key: string, value: string) => { storage.set(key, value); },
        removeItem: (key: string) => { storage.delete(key); },
    },
});

const good = { selected: false, desiredConfig: { exposure_mode: 'MANUAL', exposure: -9 }, focusRule: 2 };

async function detect(ids: string[]) {
    const answer = (json: unknown) => ({ ok: true, status: 200, statusText: 'OK', json: async () => json });
    const host: CamerasHost = {
        server: {
            detect: async () => answer({ cameras: ids.map((id, index) => ({ camera_id: id, index, name: id, virtual: false, usb_link: 'USB 3', supported_modes: [] })) }),
            apply: async () => answer({}), searchExposure: async () => answer({}), closeAll: async () => answer({}),
        },
        live: () => ({ cameraGroups: [], isRecording: false, serverPid: 1 }),
        usePreview: () => { throw new Error('no screen'); },
        useGuard: () => ({ requestGuardedAction: (_label, action) => action() }),
        storageKeys: { settings: KEY, filterVirtual: 'filter' },
    };
    const store = configureStore({
        reducer: { cameras: createCamerasReducer({ isServerState: (_a): _a is never => false, isServerGone: () => false, isRecordingStopped: () => false }, host.storageKeys) },
        middleware: getDefault => getDefault({ thunk: { extraArgument: { cameras: host } } }),
    });
    const result = await (store.dispatch as CamerasDispatch)(detectCameras(USER_DETECT));
    return { result, state: store.getState() };
}

test('a stored entry with no desiredConfig is skipped: the good entry loads, and the store is not wiped', () => {
    storage.clear();
    storage.set(KEY, JSON.stringify({ cam0: good, cam1: { selected: true }, cam2: null, cam3: { selected: true, desiredConfig: 'x' } }));
    assert.deepEqual(loadPersistedCameraSettings(KEY), { cam0: good });
    assert.ok(storage.has(KEY), 'the store stays');
});

test('a detect with a bad stored entry does not fail; the good entry gives its settings', async () => {
    storage.clear();
    storage.set(KEY, JSON.stringify({ cam0: good, cam1: { selected: true } }));
    const { result, state } = await detect(['cam0', 'cam1']);
    assert.equal(result.type, detectCameras.fulfilled.type, String(selectError(state)));
    const cam0 = selectCameras(state).find(camera => camera.id === 'cam0')!;
    assert.deepEqual([cam0.selected, cam0.desiredConfig.exposure_mode, cam0.desiredConfig.exposure], [false, 'MANUAL', -9]);
    assert.ok(selectCameras(state).some(camera => camera.id === 'cam1'), 'the camera of the bad entry is listed with the defaults');
    assert.deepEqual(JSON.parse(storage.get(KEY)!).cam0, good, 'the good entry stays stored');
});

test('a store that does not parse gives no settings, as before: the loader clears it and throws, and the detect goes on', async () => {
    storage.clear();
    storage.set(KEY, '{not json');
    assert.throws(() => loadPersistedCameraSettings(KEY));
    assert.ok(!storage.has(KEY));
    storage.set(KEY, '{not json');
    const { result } = await detect(['cam0']);
    assert.equal(result.type, detectCameras.fulfilled.type);
});
