// The harness page `camera-list` of the ui-browser tests T-REQ-101, T-REQ-102, T-REQ-105 to T-REQ-109, T-REQ-114, T-REQ-115, T-REQ-128 to T-REQ-130, T-REQ-142 to T-REQ-144, T-REQ-148, T-REQ-150, T-REQ-151, T-REQ-156 to T-REQ-159, T-REQ-172, T-REQ-174 to T-REQ-177, T-REQ-181, T-REQ-193 to T-REQ-198, T-REQ-205 to T-REQ-208, T-REQ-210 to T-REQ-212
// (specs/camera-requests.md 0, 1.8, 2.10, 3.9). It mounts the real CameraConfigSidebarPanel in the sidebar of the app (the same panel group, sizes and
// classes as BasePanelLayout.tsx), with fake detected cameras in the store of the app. It mounts no server
// connection: the provider never connects. The tests call `window['camera-list']`.
import '@skellycam/player/tests/harness/no-network.ts';   // first: no request leaves the page (ADR-8HHG)
import {createRef, useEffect, useState} from 'react';
import ReactDOM from 'react-dom/client';
import {flushSync} from 'react-dom';
import {Provider, useSelector} from 'react-redux';
import {Panel, PanelGroup, PanelResizeHandle} from 'react-resizable-panels';
import {HashRouter} from 'react-router-dom';
import type {ImperativePanelHandle} from 'react-resizable-panels';
import '@/index.css';
import i18n from '@/i18n/i18n';
import {camerasHost, store} from '@/store';
import {ServerContextProvider} from '@/services/server/ServerContextProvider';
import {serverUrls} from '@/services/server/server-helpers/server-urls';
import {RecordingGuardProvider} from '@/components/RecordingGuardProvider';
import {SidebarPanel} from '@/layout/SidebarPanel';
import {CollapsedToolbar} from '@/components/ui-components/LeftSidePanelContent';
import {PromptTooltip} from '@skellycam/style';
import {WelcomeModal} from '@/components/ui-components/WelcomeModal';
import {RecordingCompleteDialog} from '@/components/recording-info-panel/RecordingCompleteDialog';
import {RecordingPathTreeItem} from '@/components/recording-info-panel/RecordingPathTreeItem';
import {AutoUpdateProvider} from '@/hooks/AutoUpdateContext';
import {
    applyCameraSettings, areConfigsEqual, buildPersistedEntry, CameraConfigSidebarPanel, cameraDesiredConfigUpdated, CameraGridCell,
    CamerasHostProvider, createDefaultCameraConfig, detectCameras, loadPersistedCameraSettings, searchExposure, USER_DETECT,
} from '@skellycam/cameras';
import type {Camera, CameraConfig} from '@skellycam/cameras';
import {startRecording, stopRecording} from '@/store/slices/recording/recording-thunks';
import type {RecordingCompletionData} from '@/store/slices/recording/recording-types';
import {serverDisconnected, serverStateReceived} from '@/store/slices/connection/connection-slice';
import type {AppStateMessage} from '@/store/slices/connection/connection-types';

export interface StartOptions {
    cameras: number;      // fake cameras, `Camera 0` to `Camera n-1`
    can60: boolean;       // each camera has a 60 fps mode at its size: no reason text under the selector
    names?: Record<number, string>;  // T-REQ-129: the name of camera i in place of its default name
    indexes?: Record<number, number>;  // T-REQ-129: the index of camera i in place of i
    framerate?: number;   // T-REQ-160: the desired rate of each detected camera, as a saved config gives it
}

// no server: a server URL that a missed fake answer sends to reaches nothing (RFC 2606: .invalid never resolves; ADR-8HHG)
serverUrls.setHost('no-server.invalid');
serverUrls.setPort(9);

const NAMES = ['Logitech BRIO', 'Razer Kiyo Pro', 'HD Pro Webcam C920', 'USB Camera'];

function seedCamera(i: number, can60: boolean, names: Record<number, string> = {}, indexes: Record<number, number> = {}, framerate?: number): Camera {
    const id = `cam${i}`, name = names[i] ?? NAMES[i % NAMES.length], index = indexes[i] ?? i;
    const config = createDefaultCameraConfig(id, index, name);
    const {width, height} = config.resolution;
    return {
        id, index, name, actualConfig: config, desiredConfig: {...config, framerate: framerate ?? config.framerate},
        connectionStatus: 'available', selected: true,
        deviceInfo: {usbLink: i % 2 ? 'USB 2' : 'USB 3', supportedModes: can60 ? [{width, height, framerates: [30, 60]}] : []},
    };
}

let root: ReactDOM.Root | null = null;
const sidebarRef = createRef<ImperativePanelHandle>();
let boxesRoot: ReactDOM.Root | null = null;
let mounted = false;
let setListShown: ((shown: boolean) => void) | null = null;

function Mounted() {
    useEffect(() => {
        mounted = true;
    }, []);
    return null;
}

/** The sidebar of the app: SidebarPanel of BasePanelLayout.tsx (the same component), the main panel (size 60) and
 * LeftSidePanelContent.tsx (wrappers). */
function Page() {
    const [listShown, setShown] = useState(true);
    setListShown = setShown;
    return (
        <Provider store={store}>
            <ServerContextProvider>
                <CamerasHostProvider host={camerasHost}>
                <RecordingGuardProvider>
                    <Mounted/>
                    <div className="main-app-container" style={{display: 'flex', flexDirection: 'column', height: '100vh'}}>
                        <PanelGroup className="pos-rel app-container-sub pr-1 pl-1 pt-1 pb-0" direction="horizontal" style={{direction: 'ltr'}}>
                            <SidebarPanel panelRef={sidebarRef}>
                                <div className="side-action-main-container h-full flex flex-col gap-1 flex-1 overflow-hidden">
                                    <div className="flex-1 min-h-0 overflow-hidden">
                                        {listShown && <CameraConfigSidebarPanel/>}
                                    </div>
                                </div>
                            </SidebarPanel>
                            <PanelResizeHandle className="resizable-component" style={{width: '4px'}}/>
                            <Panel id="main" className="right-side-panel" defaultSize={72} minSize={10}>
                                <div id="main-area" style={{width: '100%', height: '100%'}}/>
                            </Panel>
                        </PanelGroup>
                    </div>
                </RecordingGuardProvider>
                </CamerasHostProvider>
            </ServerContextProvider>
        </Provider>
    );
}

/** T-REQ-208: the tool bar of the collapsed sidebar, with the recording of the store and a camera that streams. */
function Toolbar() {
    const isRecording = useSelector((state: ReturnType<typeof store.getState>) => state.recording.isRecording);
    return <CollapsedToolbar onToggleCollapse={() => {}} isRecording={isRecording} noCameras={false} onRecordClick={() => {}}/>;
}

/** The welcome dialog, opened and closed as AppContent.tsx does it. */
function Welcome() {
    const [open, setOpen] = useState(true);
    return <WelcomeModal open={open} onClose={() => setOpen(false)}/>;
}

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

/** The dialog RecordingCompleteDialog over the page; it shows the `completionData` of the store. */
function showCompleteDialog(): void {
    flushSync(() => ReactDOM.createRoot(document.body.appendChild(document.createElement('div'))).render(
        <Provider store={store}><HashRouter><RecordingCompleteDialog/></HashRouter></Provider>));
}

const cameraList = {
    /** Seed the camera list and mount the page (once). With `cameras: 0` it only mounts the page. */
    async start(options: StartOptions): Promise<void> {
        await i18n.changeLanguage('en');
        const cameras = Array.from({length: options.cameras}, (_, i) => seedCamera(i, options.can60, options.names, options.indexes, options.framerate));
        // no seed with 0 cameras: a seed saves the empty list over the stored settings, which a reload must keep (T-REQ-177)
        if (cameras.length > 0) store.dispatch(detectCameras.fulfilled(cameras, 'camera-list-harness-seed', undefined));
        root ??= ReactDOM.createRoot(document.getElementById('root')!);
        root.render(<Page/>);
        for (let i = 0; i < 200 && !mounted; i++) await sleep(10);
        if (!mounted) throw new Error('the page did not mount');
    },

    /** A change of the language, as the language menu makes it: the i18n loader of the app loads its texts. */
    async language(code: string): Promise<void> {
        await i18n.changeLanguage(code);
    },

    /** T-REQ-205: unmount (`false`) or mount (`true`) the camera list, as the move to and from the Playback page
     * does (LeftSidePanelContent.tsx). Committed before the call returns. */
    showList(shown: boolean): void {
        flushSync(() => setListShown!(shown));
    },

    /** The desired rate of each camera of the store: the rate that the next request sends (T-REQ-160). */
    desiredRates: () => store.getState().cameras.cameras.map(c => c.desiredConfig.framerate),

    /** A live state with one group of all cameras, each `ready`; the camera `warnId` has an `add_light` warning. */
    addLight(warnId: string): void {
        const cams = store.getState().cameras.cameras;
        const configs = Object.fromEntries(cams.map(c => [c.id, c.desiredConfig]));
        const cameras = Object.fromEntries(cams.map(c => [c.id, {
            status: {state: 'ready', warnings: c.id === warnId ? [{kind: 'add_light', text: 'Add light'}] : []},
        }]));
        const message = {message_type: 'app_state', server_pid: 1, state: {camera_groups: {g: {id: 'g', configs, cameras, alive: true, recording_in_progress: false}}}};
        store.dispatch(serverStateReceived(message as unknown as AppStateMessage));
    },

    /** T-REQ-105, T-REQ-107, T-REQ-114, T-REQ-116, T-REQ-119: a live state with one group of the cameras `openIds`, each
     * `ready`, except each camera of `failed` (`failed`) and of `dead` (`dead`, device removed); a ticked failed camera
     * shows "Update Cameras" (Q1052). `recording`: a take runs. `deviceChanges`: `device_changes` of the live state
     * (windows-capture.md 7.6; T-REQ-142 to T-REQ-144). `statuses`: status fields of a camera over it (`state`,
     * `controls`; T-REQ-194, T-REQ-197). */
    group(openIds: string[], options: {failed?: string[]; dead?: string[]; recording?: boolean; deviceChanges?: number; detectedChanges?: number | null;
                                       statuses?: Record<string, Record<string, unknown>>} = {}): void {
        const cams = store.getState().cameras.cameras.filter(c => openIds.includes(c.id));
        const configs = Object.fromEntries(cams.map(c => [c.id, c.desiredConfig]));
        const failed = options.failed ?? [], dead = options.dead ?? [];
        const cameras = Object.fromEntries(cams.map(c => [c.id, {status: failed.includes(c.id)
            ? {state: 'failed', failure: {stage: 'open', reason: 'in use by another program'}, warnings: []}
            : dead.includes(c.id) ? {state: 'dead', failure: {stage: 'streaming', reason: 'device removed'}, warnings: []}
            : {state: 'ready', warnings: [], ...options.statuses?.[c.id]}}]));
        const group = {id: 'g', configs, cameras, alive: true, recording_in_progress: Boolean(options.recording)};
        const message = {message_type: 'app_state', server_pid: 1, state: {camera_groups: {g: group}, device_changes: options.deviceChanges, detected_changes: options.detectedChanges ?? null}};
        store.dispatch(serverStateReceived(message as unknown as AppStateMessage));
        // the group of the fake server is the group of this live state
        cameraList.server = {configs: {...configs}, failures: Object.fromEntries(Object.entries(cameras)
            .filter(([, camera]) => 'failure' in camera.status).map(([id, camera]) => [id, (camera.status as {failure: unknown}).failure]))};
    },

    /** T-REQ-174 to T-REQ-176: a live state with one group of all cameras, each `ready`, with the status fields of
     * `statuses[id]` over it (`controls`, `warnings`, `state`). `recording`: a take runs. */
    liveStatus(statuses: Record<string, Record<string, unknown>>, options: {recording?: boolean} = {}): void {
        const cams = store.getState().cameras.cameras;
        const configs = Object.fromEntries(cams.map(c => [c.id, c.desiredConfig]));
        const cameras = Object.fromEntries(cams.map(c => [c.id, {status: {state: 'ready', warnings: [], ...statuses[c.id]}}]));
        const group = {id: 'g', configs, cameras, alive: true, recording_in_progress: Boolean(options.recording)};
        store.dispatch(serverStateReceived({message_type: 'app_state', server_pid: 1, state: {camera_groups: {g: group}}} as unknown as AppStateMessage));
        cameraList.server = {configs: {...configs}, failures: {}};
    },

    /** T-REQ-175: a change of the desired config of a camera, as the settings box makes it. */
    desire(cameraId: string, config: Partial<CameraConfig>): void {
        store.dispatch(cameraDesiredConfigUpdated({cameraId, config}));
    },

    /** T-REQ-172, T-REQ-177: the desired config, the actual config and their mismatch (camera-requests.md 1.8a) of a
     * camera of the store. */
    camera(cameraId: string): {desired: CameraConfig; actual: CameraConfig; mismatch: boolean} | null {
        const camera = store.getState().cameras.cameras.find(c => c.id === cameraId);
        return camera ? {desired: camera.desiredConfig, actual: camera.actualConfig, mismatch: !areConfigsEqual(camera.actualConfig, camera.desiredConfig)} : null;
    },

    /** T-REQ-200: the settings thunk dispatched directly, with no control (its own guard, camera-requests.md 1.8b item 1). */
    applySettings(ids?: string[]): void {
        void store.dispatch(applyCameraSettings(ids));
    },

    /** T-REQ-177: a Detect of the user through the real thunk (it loads the stored settings); `holdApplies` answers it. */
    detect(): void {
        void store.dispatch(detectCameras(USER_DETECT));
    },

    /** T-REQ-210: a live state with one group of the cameras `ids` (default configs), each `ready` with a fall back to
     * 30 fps (`rate_fallback`), before any detection. */
    fallbackState(ids: string[]): void {
        const configs = Object.fromEntries(ids.map((id, i) => [id, createDefaultCameraConfig(id, i, NAMES[i % NAMES.length])]));
        const cameras = Object.fromEntries(ids.map(id => [id, {status: {state: 'ready', warnings: [{kind: 'rate_fallback', text: 'The cameras fell back to 30 fps.'}]}}]));
        const group = {id: 'g', configs, cameras, alive: true, recording_in_progress: false};
        store.dispatch(serverStateReceived({message_type: 'app_state', server_pid: 1, state: {camera_groups: {g: group}}} as unknown as AppStateMessage));
    },

    /** T-REQ-211: the answer of the exposure search (camera-requests.md 1.5): `done` for each camera of `ids`, with the
     * configs of the answer equal to the desired configs, in `AUTO`. */
    searchDone(ids: string[]): void {
        const cams = store.getState().cameras.cameras.filter(c => ids.includes(c.id));
        const payload = {camera_configs: Object.fromEntries(cams.map(c => [c.id, {...c.desiredConfig, exposure_mode: 'AUTO'}])),
                         results: Object.fromEntries(cams.map(c => [c.id, {state: 'done'}])), warnings: []};
        store.dispatch(searchExposure.fulfilled(payload as never, 'camera-list-search', ids));
    },

    /** T-REQ-210 to T-REQ-212: the stored settings (localStorage) of each camera. */
    stored: () => loadPersistedCameraSettings(camerasHost.storageKeys.settings),

    /** T-REQ-212: the stored settings equal the entries of the rows of the list. */
    storedFollowsList(): boolean {
        const rows = Object.fromEntries(store.getState().cameras.cameras.map(c => [c.id, buildPersistedEntry(c.desiredConfig, c.selected)]));
        return JSON.stringify(rows) === JSON.stringify(loadPersistedCameraSettings(camerasHost.storageKeys.settings));
    },

    /** T-REQ-142: a live state with no camera group and `device_changes` set. */
    noGroup(deviceChanges: number, detectedChanges: number): void {
        const message = {message_type: 'app_state', server_pid: 1, state: {camera_groups: {}, device_changes: deviceChanges, detected_changes: detectedChanges}};
        store.dispatch(serverStateReceived(message as unknown as AppStateMessage));
        cameraList.server = {configs: {}, failures: {}};
    },

    /** The apply requests and detections that run (the store's count): 0 when each answer has arrived. */
    loading(): number {
        return store.getState().cameras.loadingIds.length;
    },

    /** T-REQ-114, T-REQ-116, T-REQ-119: the apply route answers only when the test releases it. Each request body is
     * kept, in order. `leaveOut`: cameras that the answer leaves out (a group with no spare place) until the first
     * close of all cameras. The answers follow the rules of the server (windows-capture.md 8.3, 11.3): the group of the
     * last live state or answer, each failed camera with its failure while no retry names it, an unselected failed camera
     * failed again at a select, and the failed cameras of a closed group carried by `carry_failures`. */
    applies: [] as {body: {camera_configs: Record<string, {use_this_camera: boolean}>; retry_camera_ids: string[]; carry_failures?: boolean}; release: (status?: number, warnings?: unknown[]) => void}[],
    closedAll: false,
    server: null as {configs: Record<string, unknown>; failures: Record<string, unknown>} | null,
    unselectedFailures: {} as Record<string, unknown>,
    closedFailures: {} as Record<string, unknown>,
    // camera-requests.md 1.8 [U Q1711]: the server's marks of a device that left (`gone`), and left and came back
    // (`replugged`), since the last open attempt of the camera
    gone: new Set<string>(),
    replugged: new Set<string>(),
    detects: [] as ((change?: {add?: {id: string; index: number; name: string; needsDetect?: boolean; hung?: boolean}[]; drop?: string[]; status?: number}) => void)[],
    detectUrls: [] as string[],
    /** T-REQ-125, T-REQ-142: answer detection i with the cameras of the list, plus `add`, less `drop`; T-REQ-150: `hung`; T-REQ-148: `status`
     * other than 200 refuses it (409: a recording runs on the server). */
    releaseDetect(i: number, change: {add?: {id: string; index: number; name: string; needsDetect?: boolean; hung?: boolean}[]; drop?: string[]; status?: number} = {}): void {
        cameraList.detects[i](change);
    },
    /** `closeStatus` 500: Close All answers 500 and the group stays, as after a camera that did not close (host-api.md 6);
     * with `closeLeaves` the group goes first and a live state with no group comes before the answer, as after a close
     * whose only failure is a ring (T-REQ-158).
     * `dropControls`: the answer configs have no `focus` and no `gain` key, as from a server before step 3c (T-REQ-177). */
    holdApplies(options: {leaveOut?: string[]; closeStatus?: number; closeLeaves?: boolean; dropControls?: boolean} = {}): void {
        const real = window.fetch.bind(window);
        window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
            if (String(input).split('?')[0].endsWith('/skellycam/camera/detect')) {
                // T-REQ-125, T-REQ-142: Detect answers when the test releases it, with the cameras of the list
                cameraList.detectUrls.push(String(input));
                return new Promise<Response>(resolve => cameraList.detects.push(({add = [], drop = [], status = 200} = {}) => {
                    if (status !== 200) return resolve(new Response(JSON.stringify({detail: `refused ${status}`}), {status, headers: {'Content-Type': 'application/json'}}));
                    drop.forEach(id => cameraList.gone.add(id));  // [U Q1711]: a detection that completed does not list it
                    add.filter(c => cameraList.gone.delete(c.id)).forEach(c => cameraList.replugged.add(c.id));
                    const cameras = [...store.getState().cameras.cameras.filter(c => !drop.includes(c.id) && !add.some(a => a.id === c.id)).map(c => ({
                        camera_id: c.id, index: c.index, name: c.name, virtual: false,
                        usb_link: c.deviceInfo.usbLink, supported_modes: c.deviceInfo.supportedModes,
                    })), ...add.map(c => ({camera_id: c.id, index: c.index, name: c.name, virtual: false, usb_link: 'USB 3', supported_modes: [], needs_detect: Boolean(c.needsDetect), hung: Boolean(c.hung)}))];
                    resolve(new Response(JSON.stringify({cameras}), {status: 200, headers: {'Content-Type': 'application/json'}}));
                }));
            }
            if (String(input).endsWith('/skellycam/camera/group/close/all')) {
                // T-REQ-156 (B), T-REQ-158, T-REQ-159: 500 with the text of the server; nothing closes, except with closeLeaves
                if (options.closeStatus === 500 && !options.closeLeaves) {
                    const detail = 'camera group g: Camera group g: cam1: the camera process still runs after a kill';
                    return Promise.resolve(new Response(JSON.stringify({detail}), {status: 500, headers: {'Content-Type': 'application/json'}}));
                }
                cameraList.closedAll = true;
                cameraList.closedFailures = {...(cameraList.server?.failures ?? {}), ...cameraList.unselectedFailures};
                cameraList.server = {configs: {}, failures: {}};
                cameraList.unselectedFailures = {};
                if (options.closeLeaves) {
                    store.dispatch(serverStateReceived({message_type: 'app_state', server_pid: 1, state: {camera_groups: {}}} as unknown as AppStateMessage));
                    const detail = "camera group g: rings did not close: {'cam2': 'OSError: x'}";
                    return Promise.resolve(new Response(JSON.stringify({detail}), {status: 500, headers: {'Content-Type': 'application/json'}}));
                }
                return Promise.resolve(new Response('{}', {status: 200, headers: {'Content-Type': 'application/json'}}));
            }
            if (!String(input).endsWith('/skellycam/camera/group/apply')) return real(input, init);
            const body = JSON.parse(String(init?.body));
            return new Promise<Response>(resolve => cameraList.applies.push({body, release: (status = 200, warnings: unknown[] = []) => {
                // The server answers with the configs of its group after the request: the group, the opened cameras
                // in, the closed ones out, and the failure of each failed camera that the request names
                const now = cameraList.server ?? {configs: Object.assign({}, ...store.getState().connection.cameraGroups.map(g => g.configs)), failures: {}};
                const configs: Record<string, unknown> = {...now.configs};
                const failures: Record<string, unknown> = {...now.failures};
                const made = Object.keys(now.configs).length === 0;  // this request makes the group
                const selects = Object.entries(body.camera_configs as Record<string, {use_this_camera: boolean}>)
                    .filter(([id, config]) => config.use_this_camera && !(id in now.configs)).map(([id]) => id);
                // [U Q1711]: a tick of a replugged camera that is not in the running group retries it
                const retry: string[] = [...(body.retry_camera_ids ?? []),
                                         ...(made ? [] : selects.filter(id => cameraList.replugged.has(id) && !(body.retry_camera_ids ?? []).includes(id)))];
                for (const [id, config] of Object.entries(body.camera_configs as Record<string, {use_this_camera: boolean}>)) {
                    if (config.use_this_camera && !(cameraList.closedAll ? [] : options.leaveOut ?? []).includes(id)) {
                        // the server never stores the request value "auto" of focus (windows-capture.md 11.5.4)
                        configs[id] = (config as {focus?: unknown}).focus === 'auto' ? {...config, focus: null} : config;
                        if (id in cameraList.unselectedFailures && !retry.includes(id)) failures[id] = cameraList.unselectedFailures[id];
                        if (made && body.carry_failures && id in cameraList.closedFailures && !retry.includes(id)) failures[id] = cameraList.closedFailures[id];
                        delete cameraList.unselectedFailures[id];
                    } else {
                        if (id in failures) cameraList.unselectedFailures[id] = failures[id];
                        delete configs[id];
                        delete failures[id];
                    }
                }
                retry.forEach(id => { delete failures[id]; });
                // 8.1 [ADR-9SG6]: camera_index is unique among the cameras that can stream after the request
                const numbers = Object.entries(configs).filter(([id]) => !(id in failures))
                    .map(([id, config]) => [id, (config as {camera_index: number}).camera_index] as const);
                const twice = numbers.filter(([id, n]) => numbers.some(([other, m]) => other !== id && m === n));
                if (status === 200 && twice.length > 0) {
                    resolve(new Response(JSON.stringify({detail: `${twice.map(([id]) => `camera ${id}`).join(' and ')} have the same camera number ${twice[0][1]}`}),
                                         {status: 422, headers: {'Content-Type': 'application/json'}}));
                    return;
                }
                if (status === 200) [...retry, ...selects].forEach(id => { cameraList.gone.delete(id); cameraList.replugged.delete(id); });
                if (status === 200) {
                    if (made && body.carry_failures) {  // a camera of the memory that the request does not select stays failed
                        for (const [id, failure] of Object.entries(cameraList.closedFailures)) {
                            if (!(id in configs) && !retry.includes(id)) cameraList.unselectedFailures[id] = failure;
                        }
                    }
                    if (made) cameraList.closedFailures = {};  // only a group that is made clears it, as on the server
                    cameraList.server = {configs, failures};
                }
                const named = Object.fromEntries(Object.entries(failures).filter(([id]) => id in body.camera_configs));
                const answered = options.dropControls ? Object.fromEntries(Object.entries(configs).map(([id, config]) => {
                    const {focus: _focus, gain: _gain, ...rest} = config as Record<string, unknown>;
                    return [id, rest];
                })) : configs;
                const json = status === 200 ? {camera_configs: answered, camera_failures: named, warnings} : {detail: `refused ${status}`};
                resolve(new Response(JSON.stringify(json), {status, headers: {'Content-Type': 'application/json'}}));
            }}));
        };
    },
    /** T-REQ-148: the answer of a start (`running` true) or of a stop request of a recording, with no live state. */
    recordingAnswer(running: boolean): void {
        store.dispatch(running ? startRecording.fulfilled(undefined, 'camera-list-start', {recordingName: 'take', recordingDirectory: 'recordings'})
            : stopRecording.fulfilled(null, 'camera-list-stop', undefined));
    },
    /** T-REQ-126: the websocket to the server is lost (serverDisconnected), as at a reload or a server restart. */
    disconnect(): void {
        store.dispatch(serverDisconnected());
    },
    sentApplies(): {camera_configs: Record<string, {use_this_camera: boolean}>; retry_camera_ids: string[]; carry_failures?: boolean}[] {
        return cameraList.applies.map(apply => apply.body);
    },
    /** T-REQ-156: `warnings`, the warning items of the answer (`ring_not_closed`). */
    releaseApply(i: number, status = 200, warnings: unknown[] = []): void {
        cameraList.applies[i].release(status, warnings);
    },

    /** T-REQ-115: the tile of `cameraId` (its settings button) at the top right, beside the camera list. */
    tile(cameraId: string): void {
        const host = document.createElement('div');
        host.style.cssText = 'position: fixed; right: 16px; top: 16px; width: 480px; height: 270px;';
        document.body.appendChild(host);
        ReactDOM.createRoot(host).render(
            <Provider store={store}><ServerContextProvider><CamerasHostProvider host={camerasHost}><RecordingGuardProvider><CameraGridCell cameraId={cameraId}/></RecordingGuardProvider></CamerasHostProvider></ServerContextProvider></Provider>);
    },

    /** T-REQ-208: the tool bar of the collapsed sidebar (LeftSidePanelContent.tsx) at the top right, in a root of its own. */
    collapsedToolbar(): void {
        const host = document.createElement('div');
        host.id = 'collapsed-toolbar';
        host.style.cssText = 'position: fixed; right: 16px; top: 16px; width: 48px; height: 240px;';
        document.body.appendChild(host);
        flushSync(() => ReactDOM.createRoot(host).render(
            <Provider store={store}><ServerContextProvider><RecordingGuardProvider><Toolbar/></RecordingGuardProvider></ServerContextProvider></Provider>));
    },

    /** T-REQ-129: the sidebar at `size` percent of the window, as a drag of the handle leaves it (the minimum of SidebarPanel applies). */
    sidebar(size: number): void {
        sidebarRef.current!.resize(size);
    },

    /** T-REQ-129: what the collapse button of LeftSidePanelContent does for a collapsed sidebar (`expand()`). */
    expand(): void {
        sidebarRef.current!.expand();
    },

    /** T-REQ-107: the interactive PromptTooltip at `left` px from the left edge, on its left side (as the prompts of
     * BasePanelLayout.tsx near the sidebar), in a root of its own. The close button removes it. */
    prompt(left: number): void {
        const host = document.createElement('div');
        host.style.cssText = `position: fixed; left: ${left}px; top: 300px; width: 28px; height: 28px;`;
        document.body.appendChild(host);
        const promptRoot = ReactDOM.createRoot(host);
        promptRoot.render(<PromptTooltip show title="A prompt" text="The prompt of the harness page." position="pos-left"
                                         onClose={() => setTimeout(() => { promptRoot.unmount(); host.remove(); })}/>);
    },

    /** T-REQ-130: the boxes of BasePanelLayout.tsx (`ConnectionPrompts`) in the state `state` of the server connection
     * (`none`: connected with cameras, no box), in a root of their own. "Connect Cameras" points at the button group of
     * the list; "Connecting..." points at a stand-in for the connection status of the sidebar header. */
    async boxes(state: 'connecting' | 'failed' | 'connect' | 'none'): Promise<void> {
        // relative, so that the harness build turns a missing module into a module that throws (vite.player-harness.config.ts)
        const {ConnectionPrompts} = await import('../../../../../layout/ConnectionPrompts');
        if (!boxesRoot) {
            const status = document.createElement('div');
            status.dataset.warning = 'service-unavailable';
            status.style.cssText = 'position: fixed; left: 16px; top: 8px; width: 160px; height: 24px;';
            document.body.appendChild(status);
            const host = document.createElement('div');
            document.body.appendChild(host);
            boxesRoot = ReactDOM.createRoot(host);
        }
        // committed before the call returns, so a test needs no sleep between two states
        const r = boxesRoot;
        flushSync(() => r.render(<ConnectionPrompts showServiceUI={state === 'connecting' || state === 'failed'} isFailed={state === 'failed'}
                                            showConnectCameras={state === 'connect'}/>));
    },

    /** dialogs.spec.ts: the welcome dialog, open, in a root of its own with the providers of AppContent.tsx. */
    welcome(): void {
        const host = document.createElement('div');
        document.body.appendChild(host);
        flushSync(() => ReactDOM.createRoot(host).render(
            <Provider store={store}><ServerContextProvider><HashRouter><AutoUpdateProvider><Welcome/></AutoUpdateProvider></HashRouter></ServerContextProvider></Provider>));
    },
    /** The recording folder in `#recording-folder`, a box of `width` px over the page. */
    recordingFolder(recordingDirectory: string, width: number): void {
        const host = document.body.appendChild(document.createElement('div'));
        host.id = 'recording-folder';
        Object.assign(host.style, {position: 'fixed', inset: '0 auto auto 0', zIndex: '2000', width: `${width}px`});
        const ignore = () => {};
        flushSync(() => ReactDOM.createRoot(host).render(
            <Provider store={store}>
                <RecordingPathTreeItem recordingDirectory={recordingDirectory} recordingName="take" countdown={null} recordingTag=""
                                       useDelayStart={false} delaySeconds={3} useTimestamp baseName="recording" useIncrement={false} currentIncrement={1}
                                       createSubfolder={false} customSubfolderName="" isRecording onDelayToggle={ignore} onDelayChange={ignore}
                                       onTagChange={ignore} onNameChange={ignore} onUseTimestampChange={ignore} onBaseNameChange={ignore}
                                       onUseIncrementChange={ignore} onIncrementChange={ignore} onCreateSubfolderChange={ignore}
                                       onCustomSubfolderNameChange={ignore}/>
            </Provider>));
    },
    /** The dialog RecordingCompleteDialog over the page, with the stop answer `data`. */
    recordingComplete(data: RecordingCompletionData): void {
        store.dispatch(stopRecording.fulfilled(data, 'camera-list-stop', undefined));
        showCompleteDialog();
    },
    /** T-PRV-78: the real stop request (the test fakes its route), then the dialog. The error text of a refusal, else null. */
    async stopRequest(): Promise<string | null> {
        const result = await store.dispatch(stopRecording());
        showCompleteDialog();
        return stopRecording.rejected.match(result) ? result.error.message ?? '' : null;
    },
};

declare global {
    interface Window {
        'camera-list': typeof cameraList;
    }
}

window['camera-list'] = cameraList;
