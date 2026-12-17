// Run: node --experimental-strip-types --test packages/cameras/tests/unit/filter-virtual.test.ts
// T-PKG-11 (specs/shared-packages.md 7 "Virtual-camera filter", 9), the store part: the real reducer, thunks and
// listeners on a fake host. The screen part is in packages/cameras/tests/browser/fake-host.spec.ts. Also the blocked
// detect of the host (7, "A blocked detect"), which delays the same two automatic detects.
import assert from 'node:assert/strict';
import test from 'node:test';
import { configureStore, createAction, createListenerMiddleware, createSlice } from '@reduxjs/toolkit';
import type { CamerasAppState, CamerasDispatch, CamerasHost, CamerasRoot } from '../../host-types.ts';
import { createCamerasReducer, filterVirtualCamerasToggled } from '../../store/cameras-slice.ts';
import { detectCameras } from '../../store/cameras-thunks.ts';
import { startCameraListeners, startCameraRequests } from '../../store/camera-listeners.ts';
import { AUTO_DETECT, detectQuery, USER_DETECT } from '../../store/camera-updates.ts';
import { selectFilterVirtualCameras } from '../../store/cameras-selectors.ts';
import { loadFilterVirtual } from '../../store/camera-settings-storage.ts';

const FREEMOCAP_KEY = 'freemocap:cameras.filterVirtualCameras';
const SKELLYCAM_KEY = 'skellycam-filter-virtual-cameras';

const storage = new Map<string, string>();
Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: {
        getItem: (key: string) => storage.get(key) ?? null,
        setItem: (key: string, value: string) => { storage.set(key, value); },
        removeItem: (key: string) => { storage.delete(key); },
    },
});

const appState = createAction<{ state: CamerasAppState }>('host/appState');
const recordingSet = createAction<boolean>('host/recordingSet');
const blockSet = createAction<boolean | undefined>('host/blockSet');
type HostState = { isRecording: boolean; detectBlocked?: boolean };
const recording = createSlice({
    name: 'rec', initialState: { isRecording: false } as HostState, reducers: {},
    extraReducers: builder => builder
        .addCase(recordingSet, (state, action) => { state.isRecording = action.payload; })
        .addCase(blockSet, (state, action) => { state.detectBlocked = action.payload; }),
});

const device = (id: string, virtual: boolean) =>
    ({ camera_id: id, index: 0, name: id, virtual, usb_link: virtual ? 'virtual' : 'USB 3', supported_modes: [] });
const answer = (json: unknown) => ({ ok: true, status: 200, statusText: 'OK', json: async () => json });
const settle = async () => { for (let i = 0; i < 10; i++) await new Promise(resolve => setImmediate(resolve)); };

/** A store of a host with the key `key`; its server lists `cam0` and, with the filter off, the virtual `obs`. */
function makeHost(key = FREEMOCAP_KEY) {
    const queries: string[] = [];
    let held: (() => void) | null = null;
    const host: CamerasHost = {
        server: {
            detect: async query => {
                queries.push(query);
                if (hold.next) { hold.next = false; await new Promise<void>(resolve => { held = resolve; }); }
                const virtualToo = query.includes('filter_virtual=false');
                return answer({ cameras: [device('cam0', false), ...(virtualToo ? [device('obs', true)] : [])] });
            },
            apply: async () => answer({ camera_configs: {}, camera_failures: {}, warnings: [] }),
            searchExposure: async () => answer({ camera_configs: {}, results: {}, warnings: [] }),
            closeAll: async () => answer({}),
        },
        // no detectBlocked field until a test sets it: SkellyCam gives none
        live: root => {
            const { isRecording, detectBlocked } = (root as CamerasRoot & { rec: HostState }).rec;
            return { cameraGroups: [], isRecording, serverPid: 1, ...(detectBlocked === undefined ? {} : { detectBlocked }) };
        },
        usePreview: () => { throw new Error('no screen'); },
        useGuard: () => ({ requestGuardedAction: (_label, action) => action() }),
        storageKeys: { settings: 'settings', filterVirtual: key },
    };
    const hold = { next: false };
    const listener = createListenerMiddleware();
    const store = configureStore({
        reducer: {
            cameras: createCamerasReducer({ isServerState: appState.match, isServerGone: () => false, isRecordingStopped: () => false }, host.storageKeys),
            rec: recording.reducer,
        },
        middleware: getDefault => getDefault({ thunk: { extraArgument: { cameras: host } } }).prepend(listener.middleware),
    });
    startCameraListeners(listener.startListening.withTypes<CamerasRoot, CamerasDispatch>());
    const dispatch = store.dispatch as CamerasDispatch;
    dispatch(startCameraRequests());
    const ids = () => store.getState().cameras.cameras.map(camera => camera.id);
    const release = () => { held?.(); held = null; };
    return { store, dispatch, queries, ids, hold, release };
}

test('T-PKG-11 detectQuery sends filter_virtual=false only when the filter is off, with each kind of detect', () => {
    assert.equal(detectQuery({ filterVirtual: true }), '', 'the server filters by default');
    assert.equal(detectQuery({ filterVirtual: false }), '?filter_virtual=false');
    assert.equal(detectQuery({ filterVirtual: false, userAct: true }), '?user_act=true&filter_virtual=false');
    assert.equal(detectQuery({ filterVirtual: false, newOnly: true }), '?new_only=true&filter_virtual=false');
    assert.equal(detectQuery({ filterVirtual: true, newOnly: true }), '?new_only=true');
    assert.ok(!('filterVirtual' in AUTO_DETECT) && !('filterVirtual' in USER_DETECT), 'no fixed value: the state gives it');
});

test('T-PKG-11 the setting loads under each storageKeys.filterVirtual, in the stored form of FreeMoCap', () => {
    storage.clear();
    assert.equal(loadFilterVirtual(FREEMOCAP_KEY), true, 'no stored value: on');
    assert.equal(selectFilterVirtualCameras(makeHost().store.getState()), true, 'the store with no stored value: on');
    for (const key of [FREEMOCAP_KEY, SKELLYCAM_KEY]) {
        storage.clear();
        storage.set(key, 'false');
        assert.equal(selectFilterVirtualCameras(makeHost(key).store.getState()), false, `${key}: the JSON false of FreeMoCap`);
        assert.equal(selectFilterVirtualCameras(makeHost(key === FREEMOCAP_KEY ? SKELLYCAM_KEY : FREEMOCAP_KEY).store.getState()), true,
            `${key}: the key of the other host is not read`);
    }
    for (const bad of ['"false"', '0', 'not json', 'null']) {
        storage.set(FREEMOCAP_KEY, bad);
        assert.equal(loadFilterVirtual(FREEMOCAP_KEY), true, `a bad value ${bad}: on`);
    }
});

test('T-PKG-11 a toggle stores a JSON boolean under the key of the host', async () => {
    storage.clear();
    const { dispatch } = makeHost(SKELLYCAM_KEY);
    dispatch(filterVirtualCamerasToggled());
    assert.equal(storage.get(SKELLYCAM_KEY), 'false');
    dispatch(filterVirtualCamerasToggled());
    assert.equal(storage.get(SKELLYCAM_KEY), 'true');
    await settle();
});

test('T-PKG-11 with the filter off, each of the four detect paths sends it, and the virtual cameras stay listed', async () => {
    storage.clear();
    storage.set(FREEMOCAP_KEY, 'false');
    const { dispatch, queries, ids } = makeHost();

    dispatch(detectCameras(AUTO_DETECT));   // the automatic detect of the preview overlay
    await settle();
    dispatch(detectCameras(USER_DETECT));   // the Detect button and the menu
    await settle();
    dispatch(appState({ state: { camera_groups: {}, device_changes: 1, detected_changes: 0 } }));   // a plug-in: the rescan
    await settle();
    assert.deepEqual(queries, ['?filter_virtual=false', '?user_act=true&filter_virtual=false', '?new_only=true&filter_virtual=false']);
    assert.deepEqual(ids(), ['cam0', 'obs'], 'the rescan keeps the virtual camera');

    dispatch(filterVirtualCamerasToggled());   // on
    dispatch(filterVirtualCamerasToggled());   // off: the fourth path
    await settle();
    assert.deepEqual(queries.slice(3), ['?filter_virtual=false'], 'the automatic form, no user_act');
});

test('T-PKG-11 a turn-on removes the virtual rows at once with no request; a turn-off sends one detect with no user_act', async () => {
    storage.clear();
    storage.set(FREEMOCAP_KEY, 'false');
    const { dispatch, queries, ids } = makeHost();
    dispatch(detectCameras(USER_DETECT));
    await settle();
    assert.deepEqual(ids(), ['cam0', 'obs']);

    dispatch(filterVirtualCamerasToggled());
    assert.deepEqual(ids(), ['cam0'], 'at once');
    await settle();
    assert.equal(queries.length, 1, 'no request');

    dispatch(filterVirtualCamerasToggled());
    await settle();
    assert.deepEqual(queries.slice(1), ['?filter_virtual=false']);
    assert.deepEqual(ids(), ['cam0', 'obs']);
    await settle();
    assert.equal(queries.length, 2, 'one detect only');
});

test('T-PKG-11 a recording and a running request delay the detect of a turn-off until they end', async () => {
    storage.clear();
    const { dispatch, queries, ids, hold, release } = makeHost();

    dispatch(recordingSet(true));
    dispatch(filterVirtualCamerasToggled());
    await settle();
    assert.deepEqual(queries, [], 'a recording delays it');
    dispatch(recordingSet(false));
    await settle();
    assert.deepEqual(queries, ['?filter_virtual=false'], 'sent when the recording ends');

    dispatch(filterVirtualCamerasToggled());   // on again
    hold.next = true;
    dispatch(detectCameras(USER_DETECT));
    await settle();
    dispatch(filterVirtualCamerasToggled());   // off while the detect runs
    await settle();
    assert.deepEqual(queries.slice(1), ['?user_act=true'], 'a running request delays it');
    release();
    await settle();
    assert.deepEqual(queries.slice(1), ['?user_act=true', '?filter_virtual=false'], 'sent when the request ends');
    assert.deepEqual(ids(), ['cam0', 'obs']);
});

test('a blocked detect of the host: no rescan and no filter detect while it holds, also after more app_states; one each when it ends', async () => {
    storage.clear();
    const { dispatch, queries, ids } = makeHost();
    dispatch(blockSet(true));
    dispatch(appState({ state: { camera_groups: {}, device_changes: 1, detected_changes: 0 } }));   // a plug-in
    dispatch(filterVirtualCamerasToggled());   // a turn-off of the filter
    for (let i = 0; i < 5; i++) dispatch(appState({ state: { camera_groups: {}, device_changes: 1, detected_changes: 0 } }));
    await settle();
    assert.deepEqual(queries, [], 'no request while blocked');

    dispatch(blockSet(false));
    await settle();
    assert.deepEqual(queries, ['?new_only=true&filter_virtual=false'], 'the end of the block sends the waiting rescan one time; it sends the filter too');
    for (let i = 0; i < 3; i++) dispatch(appState({ state: { camera_groups: {}, device_changes: 1, detected_changes: 0 } }));
    await settle();
    assert.equal(queries.length, 1, 'no second request');
    assert.deepEqual(ids(), ['cam0', 'obs']);

    dispatch(filterVirtualCamerasToggled());   // on
    dispatch(blockSet(true));
    dispatch(filterVirtualCamerasToggled());   // off while blocked
    dispatch(appState({ state: { camera_groups: {}, device_changes: 1, detected_changes: 1 } }));
    await settle();
    assert.equal(queries.length, 1, 'the filter detect waits for the block');
    dispatch(blockSet(false));
    await settle();
    assert.deepEqual(queries.slice(1), ['?filter_virtual=false'], 'one filter detect at the end of the block');
});

test('a host with no detectBlocked field: the rescan goes at once, as before', async () => {
    storage.clear();
    const { dispatch, queries } = makeHost();
    dispatch(appState({ state: { camera_groups: {}, device_changes: 1, detected_changes: 0 } }));
    await settle();
    assert.deepEqual(queries, ['?new_only=true']);
    dispatch(blockSet(false));   // a field that is false: as no field
    dispatch(appState({ state: { camera_groups: {}, device_changes: 2, detected_changes: 1 } }));
    await settle();
    assert.deepEqual(queries, ['?new_only=true', '?new_only=true']);
});
