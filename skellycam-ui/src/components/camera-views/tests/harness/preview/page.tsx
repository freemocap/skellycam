// The harness page `preview` of the step 4b component tests and benchmarks (specs/preview-4b.md 7.2). It
// mounts the real ServerContextProvider and CameraViewsGrid with the store of the app, seeds the camera list
// with fake detected cameras, and points the provider at ui_server.py (127.0.0.1, never 53117). Only this page
// puts the PreviewTiles of the provider on `window.__previewTiles`. The page reads no canvas back: it gives
// the outside observer the place of each tile from getBoundingClientRect() and canvasPoint (layout). The
// tests call `window.preview`. With `requests` (T-REQ-209) it also mounts the overlay of the camera page and the
// camera list.
import {allowServerOrigin} from '../../../../../player/tests/harness/no-network.ts';   // first (ADR-8HHG)
import {useEffect, useState} from 'react';
import ReactDOM from 'react-dom/client';
import {Provider} from 'react-redux';
import '@/index.css';
import i18n from '@/i18n/i18n';
import {store} from '@/store';
import {ServerContextProvider, useServer} from '@/services/server/ServerContextProvider';
import {serverUrls} from '@/services/server/server-helpers/server-urls';
import {CameraViewsGrid} from '@/components/camera-views/CameraViewsGrid';
import {RecordingGuardProvider} from '@/components/RecordingGuardProvider';
import FramerateViewerPanel from '@/components/framerate-viewer/FrameRateViewer';
import {CamerasViewSettingsOverlay} from '@/components/camera-view-settings-overlay/CamerasViewSettingsOverlay';
import {CameraConfigSidebarPanel} from '@/components/camera-config-tree-view/CameraConfigSidebarPanel';
import {detectCameras} from '@/store/slices/cameras/cameras-thunks';
import {displayPauseToggled} from '@/store/slices/cameras/cameras-slice';
import {createDefaultCameraConfig} from '@/store/slices/cameras/cameras-types';
import type {Camera} from '@/store/slices/cameras/cameras-types';
import type {TileOverlay} from '@/player/index.ts';
import type {PreviewTiles} from '@/services/server/preview/preview-tiles';
import {canvasPoint} from '../../../../../player/tests/fixtures/barcode.ts';
import {BARCODE_Y, CELL} from '../../../../../player/tests/fixtures/jpeg.ts';

export interface SeedCamera {
    id: string;
    index: number;   // the camera list number
    name: string;
}

export type ViewerMode = 'full' | 'collapsed' | null;

export interface StartOptions {
    port: number;
    cameras: SeedCamera[];
    viewer?: ViewerMode;
    gridHeight?: number;
    requests?: boolean;   // T-REQ-209: also the overlay of the camera page and the camera list; Detect answers no camera
}

type Server = ReturnType<typeof useServer>;
// 4b names (specs/preview-4b.md 5.3, 5.5): the provider gives these two; today's provider does not
type Server4b = Server & {getPreviewTiles?: () => PreviewTiles; gridCameraIds?: string[]};

declare global {
    interface Window {
        preview: typeof preview;
        __previewTiles?: PreviewTiles;
        harnessIpc: {invoke(channel: string, ...args: unknown[]): Promise<unknown>; send(channel: string, ...args: unknown[]): void; productError(): Promise<string | null>};
    }
}

const HOST = '127.0.0.1';
const GRID_WIDTH = 1380;

let server: Server4b | null = null;
let mounted = false;   // the first commit ran its effects: the provider has its websocket connection
let setViewerMode: (mode: ViewerMode) => void = () => {};
let root: ReactDOM.Root | null = null;
const stateLog: {state: string; at: number}[] = [];
const notes: string[] = [];

function seedCamera({id, index, name}: SeedCamera): Camera {
    const config = createDefaultCameraConfig(id, index, name);
    return {
        id, index, name, actualConfig: config, desiredConfig: {...config}, hasConfigMismatch: false,
        connectionStatus: 'available', selected: true, deviceInfo: {usbLink: 'USB 3'},
    };
}

/** Gives the tests the provider value, the connection states with their times and the PreviewTiles. */
function Bridge() {
    const value = useServer() as Server4b;
    server = value;
    // `server` is set at the render, before the effects of the provider make its connection. A connect between the
    // two did nothing, and the page stayed disconnected. `start` reads this flag from a later task, and one commit
    // runs all its effects (also the effect of the provider) in one task. So when `start` sees the flag, the
    // connection exists.
    useEffect(() => {
        mounted = true;
    }, []);
    useEffect(() => {
        stateLog.push({state: String(value.connectionState), at: Date.now()});
    }, [value.connectionState]);
    useEffect(() => {
        if (typeof value.getPreviewTiles === 'function') window.__previewTiles = value.getPreviewTiles();
        else if (!notes.includes('no getPreviewTiles')) notes.push('no getPreviewTiles');
    }, [value]);
    return null;
}

function Root({options}: {options: StartOptions}) {
    const [viewer, setViewer] = useState<ViewerMode>(options.viewer ?? null);
    setViewerMode = setViewer;
    // the grid fits the window: on a small screen (a CI runner) the harness window is smaller than 1400 x 1000
    const gridWidth = Math.min(GRID_WIDTH, window.innerWidth - 4);
    const gridHeight = Math.min(options.gridHeight ?? (viewer ? 600 : 980), window.innerHeight - (viewer ? 384 : 4));
    return (
        <Provider store={store}>
            <ServerContextProvider>
                <RecordingGuardProvider>
                    <Bridge/>
                    <div id="grid" style={{width: gridWidth, height: gridHeight, position: 'relative', overflow: 'hidden'}}>
                        <CameraViewsGrid manualColumns={null} resetKey={0}/>
                    </div>
                    {options.requests && <CamerasViewSettingsOverlay onSettingsChange={() => {}} onResetLayout={() => {}}/>}
                    {options.requests && <div id="camera-list" style={{width: 360, height: 400}}><CameraConfigSidebarPanel/></div>}
                    {viewer && (
                        <div id="viewer" style={{width: gridWidth, height: 380}}>
                            <FramerateViewerPanel isCollapsed={viewer === 'collapsed'}/>
                        </div>
                    )}
                </RecordingGuardProvider>
            </ServerContextProvider>
        </Provider>
    );
}

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

function tileCanvas(id: string): HTMLCanvasElement | null {
    return document.querySelector<HTMLCanvasElement>(`#grid canvas[data-camera-id="${CSS.escape(id)}"]`);
}

const text = (e: Element | null | undefined) => (e?.textContent ?? '').replace(/\s+/g, ' ').trim();

const preview = {
    productError: async () => (await window.harnessIpc.productError()) ?? null,

    /** Seed the camera list, mount, set the server host and port, then connect. */
    async start(options: StartOptions): Promise<void> {
        if (options.port === 53117) throw new Error('never the port of the product server');
        allowServerOrigin(`http://${HOST}:${options.port}`);
        serverUrls.setHost(HOST);
        serverUrls.setPort(options.port);
        await i18n.changeLanguage('en');
        if (options.requests) {
            const real = window.fetch.bind(window);
            window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
                if (!String(input).split('?')[0].endsWith('/skellycam/camera/detect')) return real(input, init);
                preview.detectUrls.push(String(input));
                return Promise.resolve(new Response(JSON.stringify({cameras: []}), {status: 200, headers: {'Content-Type': 'application/json'}}));
            };
        }
        store.dispatch(detectCameras.fulfilled(options.cameras.map(seedCamera), 'preview-harness-seed', undefined));
        root ??= ReactDOM.createRoot(document.getElementById('root')!);
        root.render(<Root options={options}/>);
        for (let i = 0; i < 200 && !(server && mounted); i++) await sleep(10);
        if (!server || !mounted) throw new Error('the provider did not mount');
        server.updateServerConnection(HOST, options.port);
        server.connect();
    },

    connect: () => server?.connect(),
    /** T-REQ-209: the detect requests of the page (with `requests`), in order. */
    detectUrls: [] as string[],
    notes: () => notes.slice(),
    connectionState: () => (server ? String(server.connectionState) : null),
    stateLog: () => stateLog.slice(),
    connectedCameraIds: () => server?.connectedCameraIds ?? null,
    gridCameraIds: () => server?.gridCameraIds ?? null,
    visibility: () => document.visibilityState,

    /** The camera ids of the tiles of `window.__previewTiles`, or null when it is not set. */
    tileIds: () => (window.__previewTiles ? [...window.__previewTiles.tiles.keys()] : null),

    /** The kept overlay of the tile of a camera (`Tile.overlay`), or null. Product state, not a pixel read. */
    overlay: (id: string): TileOverlay | null =>
        (window.__previewTiles?.tiles.get(id) as {overlay?: TileOverlay} | undefined)?.overlay ?? null,

    /** The draw count of the product (a claim of the product about itself, 6.1). */
    drawnCount: (): Record<string, number> | null => (window.__previewTiles ? Object.fromEntries(window.__previewTiles.drawnCount) : null),

    /** The tile canvases of the grid in DOM order, with their places. */
    cells: () => [...document.querySelectorAll<HTMLCanvasElement>('#grid canvas[data-camera-id]')].map(c => {
        const b = c.getBoundingClientRect();
        return {id: c.dataset.cameraId!, top: Math.round(b.top), left: Math.round(b.left), width: c.width, height: c.height};
    }),

    emptyState: () => document.querySelector('#grid .camera-grid-empty-state-container') !== null,

    /** The window points of the 16 barcode cells of each tile (rotation 0), for the observer. A camera with no
     * tile canvas (or a canvas with no size yet) is in `missing` and has no points. */
    layout(ids: string[], imageSize: [number, number]) {
        const missing: string[] = [];
        const tiles = ids.map(id => {
            const c = tileCanvas(id);
            if (!c || !c.width || !c.height) {
                missing.push(id);
                return [];
            }
            const b = c.getBoundingClientRect();
            return Array.from({length: 16}, (_, i) => {
                const [x, y] = canvasPoint(c.width, c.height, 0, i * CELL + CELL / 2, BARCODE_Y + CELL / 2, imageSize);
                return [b.left + (x * b.width) / c.width, b.top + (y * b.height) / c.height];
            });
        });
        return {tiles, missing, innerWidth};
    },

    setViewer: (mode: ViewerMode) => setViewerMode(mode),

    /** The pause button of the display (Q495): the store action only; this page has no MainTabPanel (T-PRV-67). */
    togglePause: () => void store.dispatch(displayPauseToggled()),

    /** The tick and the pending tick of each camera of the store (T-PRV-60, T-PRV-61). */
    selection: () => store.getState().cameras.cameras.map(c => ({
        id: c.id, selected: c.selected, pending: store.getState().cameras.selectionPending.includes(c.id),
    })),

    /** The apply requests of the page, answered here with the sent configs, so no server route is needed (T-PRV-60). */
    applies: [] as {camera_configs: Record<string, {use_this_camera: boolean}>; retry_camera_ids: string[]}[],
    captureApplies(): void {
        const real = window.fetch.bind(window);
        window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
            if (!String(input).endsWith('/skellycam/camera/group/apply')) return real(input, init);
            const body = JSON.parse(String(init?.body));
            preview.applies.push(body);
            return Promise.resolve(new Response(JSON.stringify({camera_configs: body.camera_configs}), {status: 200, headers: {'Content-Type': 'application/json'}}));
        };
    },

    /** The DOM and SVG of the frame rate viewer (specs/preview-4b.md 5.8). No tile. */
    viewer() {
        const box = document.getElementById('viewer');
        const full = box?.querySelector('.framerate-viewer');
        const collapsed = box?.querySelector('.framerate-collapsed-summary');
        const table = full?.querySelector('table');
        const headers = table ? [...table.querySelectorAll('thead th')].map(th => text(th)) : [];
        const rows = table ? [...table.querySelectorAll('tbody tr')]
            .map(tr => [...tr.querySelectorAll('td')].map(td => text(td.querySelector('.stats-cell-primary') ?? td)))
            .filter(cells => cells.length > 1) : [];
        const svgTexts = full ? [...full.querySelectorAll('svg text')].map(t => text(t)).filter(Boolean) : [];
        // an HTML legend: the text of the full view outside the table and the SVG
        const rest = full?.cloneNode(true) as Element | undefined;
        rest?.querySelectorAll('table, svg').forEach(e => e.remove());
        const legendText = rest ? text(rest) : '';
        const painted = (v: string) => !!v && v !== 'none' && v !== 'rgba(0, 0, 0, 0)';
        const series = full ? [...full.querySelectorAll('svg [data-series]')].map(e => {
            const style = getComputedStyle(e);
            // a bar (rect) shows its fill; a line shows its stroke
            const order = e.tagName.toLowerCase() === 'rect' ? [style.fill, style.stroke] : [style.stroke, style.fill];
            return {camera: e.getAttribute('data-camera-id'), series: e.getAttribute('data-series'),
                colour: order.find(painted) ?? '', dash: style.strokeDasharray};
        }) : [];
        return {full: !!full, collapsed: collapsed ? text(collapsed) : null, headers, rows, svgTexts, legendText, series};
    },
};

export type PreviewApi = typeof preview;
window.preview = preview;
