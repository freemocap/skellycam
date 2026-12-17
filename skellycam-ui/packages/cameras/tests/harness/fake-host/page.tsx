// The harness page `fake-host` of T-PKG-6, T-PKG-8, T-PKG-9, T-PKG-11 and T-PKG-12 (specs/shared-packages.md 7, 9): the screens of
// @skellycam/cameras in a host of the FreeMoCap form, with no file of the SkellyCam app. Its server is a client object
// (as the SDK of FreeMoCap), not fetch; its actions, its storage key and its i18n are its own; its app_state has no
// device_changes and no detected_changes. The tests call `window['fake-host']`.
import '@skellycam/player/tests/harness/no-network.ts';   // first: no request leaves the page (ADR-8HHG)
import {configureStore, createAction, createListenerMiddleware, createSlice} from '@reduxjs/toolkit';
import i18next from 'i18next';
import {initReactI18next} from 'react-i18next';
import ReactDOM from 'react-dom/client';
import {flushSync} from 'react-dom';
import {Provider} from 'react-redux';
import {TileTimings} from '@skellycam/player';
import type {Tile} from '@skellycam/player';
import '@skellycam/style/styles.css';
import '../../../camera.css';
import en from '../../../locales/en-english.json';
import {
    CameraConfigSidebarPanel, CameraViewsGrid, CamerasHostProvider, CamerasViewSettingsOverlay, createCamerasReducer, detectCameras, displayPauseToggled, filterVirtualCamerasToggled,
    selectError, selectFilterVirtualCameras, startCameraListeners, USER_DETECT,
} from '../../../index.ts';
import type {CameraStateName} from '../../../server-contract.ts';
import type {CamerasAppState, CamerasDispatch, CamerasGroup, CamerasHost, CamerasPreview, CamerasResponse, CamerasRoot} from '../../../index.ts';

export interface StartOptions {
    settingsKey: string;    // storageKeys.settings of the host
    cameras: number;        // the cameras that the fake server detects, `cam0` to `cam<n-1>`
    gridIds?: string[];     // the tiles of the preview; default: each detected camera
    slot?: boolean;         // the host gives bottomLeft
    beforeSettings?: boolean;  // the host gives beforeSettings
    filterKey?: string;     // storageKeys.filterVirtual of the host; default: the key of FreeMoCap
    virtual?: boolean;      // the fake server also has the virtual camera `obs`, listed as the server does: only with filter_virtual=false
    labelOff?: boolean;     // the host turns off the label of each tile in setTile, as FreeMoCap does (its label is in bottomLeft)
    overlay?: boolean;      // mount CamerasViewSettingsOverlay, which sends the first detect
    blocked?: boolean;      // the host starts with detectBlocked true; no value: the host gives no detectBlocked field
}

// The actions of the host: other names and other payloads than the actions of SkellyCam
const appState = createAction<{state: CamerasAppState}>('freemocap/websocket/appState');
const serverLost = createAction('freemocap/websocket/closed');
const recordingStopped = createAction('freemocap/recording/stopped');
const blockSet = createAction<boolean | undefined>('freemocap/check/blocked');

const hostState = createSlice({
    name: 'freemocap',
    initialState: {cameraGroups: [] as CamerasGroup[], detectBlocked: undefined as boolean | undefined},
    reducers: {},
    extraReducers: builder => builder
        .addCase(appState, (state, action) => { state.cameraGroups = Object.values(action.payload.state.camera_groups); })
        .addCase(serverLost, state => { state.cameraGroups = []; })
        .addCase(blockSet, (state, action) => { state.detectBlocked = action.payload; }),
});

type HostRoot = CamerasRoot & {freemocap: ReturnType<typeof hostState.reducer>};

const answer = (json: unknown): CamerasResponse => ({ok: true, status: 200, statusText: 'OK', json: async () => json});

const calls: {route: string; query?: string; body?: unknown}[] = [];
const setTiles: {cameraId: string; tile: boolean; canvas: boolean}[] = [];
const slotCalls: string[] = [];
const rowEndCalls: string[] = [];
const rowEndClicks: string[] = [];
let virtualDevice = false;
let detected: {camera_id: string; index: number; name: string; virtual: boolean; usb_link: string; supported_modes: unknown[]}[] = [];

let labelOff = false;
const tiles = new Map<string, Tile>();

// stable functions: CameraView starts its tile again when they change
const setTile = (cameraId: string, tile: Tile | null, canvas: HTMLCanvasElement | null) => {
    setTiles.push({cameraId, tile: tile !== null, canvas: canvas !== null});
    if (tile === null) { tiles.delete(cameraId); return; }
    tiles.set(cameraId, tile);
    if (labelOff) tile.setOptions({showLabel: false});
};
const timings = new TileTimings();
const tileTimings = () => timings;

let store: ReturnType<typeof makeStore> | null = null;

function makeStore(host: CamerasHost) {
    const listener = createListenerMiddleware();
    const made = configureStore({
        reducer: {
            cameras: createCamerasReducer({isServerState: appState.match, isServerGone: serverLost.match, isRecordingStopped: recordingStopped.match}, host.storageKeys),
            freemocap: hostState.reducer,
        },
        middleware: getDefault => getDefault({thunk: {extraArgument: {cameras: host}}}).prepend(listener.middleware),
    });
    startCameraListeners(listener.startListening.withTypes<CamerasRoot, CamerasDispatch>());
    return made;
}

const state = () => store!.getState();
const dispatch = (action: Parameters<CamerasDispatch>[0]) => (store!.dispatch as CamerasDispatch)(action);

const fakeHost = {
    calls, setTiles, slotCalls, rowEndCalls, rowEndClicks,

    /** Make the store and the host, and mount the camera list and the grid (once). */
    async start(options: StartOptions): Promise<void> {
        await i18next.use(initReactI18next).init({lng: 'en', fallbackLng: 'en', resources: {en: {cameras: en}}, interpolation: {escapeValue: false}});
        detected = Array.from({length: options.cameras}, (_, i) => ({
            camera_id: `cam${i}`, index: i, name: `Camera ${i}`, virtual: false, usb_link: 'USB 3', supported_modes: [],
        }));
        virtualDevice = options.virtual ?? false;
        labelOff = options.labelOff ?? false;
        const preview: CamerasPreview = {
            setTile, tileTimings, connectedCameraIds: [], gridCameraIds: options.gridIds ?? detected.map(c => c.camera_id), isConnected: true,
        };
        const host: CamerasHost = {
            server: {
                detect: async (query, request) => {
                    calls.push({route: 'detect', query, body: request});
                    const obs = {camera_id: 'obs', index: detected.length, name: 'OBS Virtual Camera', virtual: true, usb_link: '', supported_modes: []};
                    return answer({cameras: virtualDevice && query.includes('filter_virtual=false') ? [...detected, obs] : detected});
                },
                apply: async body => {
                    calls.push({route: 'apply', body});
                    const configs = Object.fromEntries(Object.entries((body as {camera_configs: Record<string, {use_this_camera: boolean}>}).camera_configs)
                        .filter(([, config]) => config.use_this_camera));
                    return answer({camera_configs: configs, camera_failures: {}, warnings: []});
                },
                searchExposure: async cameraIds => { calls.push({route: 'exposure', body: cameraIds}); return answer({camera_configs: {}, results: {}, warnings: []}); },
                closeAll: async () => { calls.push({route: 'closeAll'}); return answer({}); },
            },
            live: root => {
                const {cameraGroups, detectBlocked} = (root as HostRoot).freemocap;
                return {cameraGroups, isRecording: false, serverPid: 7, ...(detectBlocked === undefined ? {} : {detectBlocked})};
            },
            usePreview: () => preview,
            useGuard: () => ({requestGuardedAction: (_label, action) => action()}),
            storageKeys: {settings: options.settingsKey, filterVirtual: options.filterKey ?? 'freemocap:cameras.filterVirtualCameras'},
            ...(options.slot ? {bottomLeft: (cameraId: string) => {
                slotCalls.push(cameraId);
                return <span className="text sm" data-testid={`slot-${cameraId}`}>{cameraId}</span>;
            }} : {}),
            ...(options.beforeSettings ? {beforeSettings: (cameraId: string) => {
                rowEndCalls.push(cameraId);
                return <button className="text sm" data-testid={`row-end-${cameraId}`} onClick={() => rowEndClicks.push(cameraId)}>{cameraId}</button>;
            }} : {}),
        };
        store = makeStore(host);
        if (options.blocked !== undefined) store.dispatch(blockSet(options.blocked));
        flushSync(() => ReactDOM.createRoot(document.getElementById('root')!).render(
            <Provider store={store!}>
                <CamerasHostProvider host={host}>
                    <div style={{display: 'flex', height: '100vh'}}>
                        <div id="list" style={{width: 420, height: '100%', overflow: 'hidden'}}>
                            <CameraConfigSidebarPanel/>
                        </div>
                        <div id="grid" style={{width: 800, height: 600}}>
                            {options.overlay && <CamerasViewSettingsOverlay onSettingsChange={() => {}} onResetLayout={() => {}}/>}
                            <CameraViewsGrid manualColumns={null} resetKey={0}/>
                        </div>
                    </div>
                </CamerasHostProvider>
            </Provider>));
    },

    /** A Detect of the user through the real thunk. */
    detect: () => { void dispatch(detectCameras(USER_DETECT)); },

    /** An app_state of the host with one group of the cameras `ids`, each `ready` or its state in `states`. `counts`:
     * device_changes and detected_changes, which the app_state of FreeMoCap does not have. */
    liveState(ids: string[], counts: {device_changes: number; detected_changes: number} | null = null, states: Record<string, string> = {}): void {
        const cams = state().cameras.cameras.filter(c => ids.includes(c.id));
        // the desired configs of the package stand for the server configs, which have a few wire fields more
        const configs = Object.fromEntries(cams.map(c => [c.id, c.desiredConfig])) as unknown as CamerasGroup['configs'];
        // only the fields that the package reads (specs/shared-packages.md 7)
        const cameras = Object.fromEntries(cams.map(c => [c.id, {status: {
            state: (states[c.id] ?? 'ready') as CameraStateName, mode: null, measured_fps: null, warnings: [], exposure_search: null, controls: null,
            // T-REQ-222: a `dead` camera has the failure of an unplug (windows-capture.md 6.7)
            failure: states[c.id] === 'dead' ? {stage: 'streaming', reason: 'device removed', code: 'device_removed'} : null,
        }}]));
        const group: CamerasGroup = {configs, cameras, recording_in_progress: false};
        store!.dispatch(appState({state: {camera_groups: {g: group}, ...(counts ?? {})}}));
    },
    /** T-REQ-222: the fake server no longer detects `cameraId` (an unplug), or detects it again (a plug-in). */
    unplug: (cameraId: string) => { detected = detected.filter(c => c.camera_id !== cameraId); },
    plug: (cameraId: string) => {
        const index = Number(cameraId.replace('cam', ''));
        detected = [...detected, {camera_id: cameraId, index, name: `Camera ${index}`, virtual: false, usb_link: 'USB 3', supported_modes: []}]
            .sort((a, b) => a.index - b.index);
    },
    pause: () => { dispatch(displayPauseToggled()); },
    /** One update of the tile of `cameraId` with a label and no image; gives the overlay that the tile drew. */
    async label(cameraId: string) {
        const tile = tiles.get(cameraId)!;
        await tile.update({jpeg: null, rotationCwDeg: 0, label: {frame: 7, frameDigits: 3, camera: cameraId, timeNs: null, nominalFps: 30},
            rateText: null, cameraState: null, mark: null});
        return tile.overlay;
    },
    block: (on: boolean) => { store!.dispatch(blockSet(on)); },
    toggleFilter: () => { dispatch(filterVirtualCamerasToggled()); },
    filterOn: () => selectFilterVirtualCameras(state()),
    lose: () => { store!.dispatch(serverLost()); },
    recordingStopped: () => { store!.dispatch(recordingStopped()); },

    cameras: () => state().cameras.cameras.map(c => ({id: c.id, selected: c.selected, connectionStatus: c.connectionStatus, desired: c.desiredConfig})),
    counts: () => ({deviceChanges: state().cameras.deviceChanges, detectedChanges: state().cameras.detectedChanges, seen: state().cameras.deviceChangesSeen}),
    loading: () => state().cameras.loadingIds.length,
    error: () => selectError(state()),
};

declare global {
    interface Window {
        'fake-host': typeof fakeHost;
    }
}

window['fake-host'] = fakeHost;
