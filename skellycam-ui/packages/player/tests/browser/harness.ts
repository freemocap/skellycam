// The Playwright side of the test Electron app: launch, temporary folders, close. Each test gets a new
// recordings folder, and the app is closed after the test.
import {_electron, expect, test as base} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {writeTake} from '../fixtures/take.ts';
import type {BuiltTake, TakePlan} from '../fixtures/take.ts';
import {planOf} from '../fixtures/takes.ts';
import type {TileUpdate} from '../../index.ts';

const UI = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
export const HARNESS_MAIN = path.join(UI, 'dist-player-harness', 'main', 'main.js');

export interface Harness {
    app: ElectronApplication;
    page: Page;
    root: string;              // the temporary folder of the test
    recordings: string;        // the test recordingsFolder
    userData: string;          // the Electron userData folder of the harness
    build(plan: TakePlan | string): BuiltTake;
    relaunch(): Promise<void>;
    /** Fail with the product error when the product is missing. */
    requireProduct(): Promise<void>;
}

/** The Electron userData folder of a harness, beside its recordings folder (player.md 12.1). */
export const userDataOf = (recordings: string) => path.join(path.dirname(recordings), 'harness-user-data');

export async function launch(recordings: string, pageName: 'harness' | 'host' | 'preview' | 'camera-list' | 'fake-host' | 'certify' | 'dropdown',
                             extraEnv: Record<string, string> = {}): Promise<{app: ElectronApplication; page: Page}> {
    const env: Record<string, string> = {};
    for (const [k, v] of Object.entries(process.env)) if (v !== undefined && k !== 'ELECTRON_RUN_AS_NODE') env[k] = v;
    Object.assign(env, {PLAYER_HARNESS_RECORDINGS: recordings, PLAYER_HARNESS_USER_DATA: userDataOf(recordings), PLAYER_HARNESS_PAGE: pageName}, extraEnv);
    const app = await _electron.launch({args: [HARNESS_MAIN, '--no-sandbox'], env});
    // The main process blocks each request outside the harness (main.ts): each close of the app fails the test with
    // the blocked or refused requests, as a soft expect, so it hides no earlier error. The expect runs before the
    // close, so a close that rejects or hangs, or whose error the caller ignores, still reports the list.
    const close = app.close.bind(app);
    app.close = async () => {
        const blocked = await outsideRequests(app).catch(() => []);
        expect.soft(blocked, 'requests outside the harness, blocked or refused: a browser test sends no request outside its harness').toEqual([]);
        await close();
    };
    const page = await app.firstWindow();
    await page.waitForFunction(name => name in window, pageName);
    // The bundled fonts Inter and JetBrains Mono (styles/font.css) before a test measures text: each face loaded
    // (T-REQ-157; T-REQ-108 measured 94.6 px with the fallback font and 100.1 px with Inter).
    await page.evaluate(async () => {
        await Promise.all([...document.fonts].filter(face => /inter|jetbrains/i.test(face.family)).map(face => face.load().catch(() => null)));
        await document.fonts.ready;
    });
    // The rate costs 0.5 s per launch: logged only on request (HARNESS_RAF_LOG=1), and at the end of a failed test.
    if (process.env.HARNESS_RAF_LOG === '1') {
        const inner = await page.evaluate(() => [innerWidth, innerHeight]);
        console.log(`harness ${pageName} window at start: requestAnimationFrame ${await rafRate(page)}/s, inner size ${inner.join(' x ')}`);
    }
    return {app, page};
}

type Hooks = {__harness: {takeOutside(): string[]}};

/** The requests outside the harness that the main process blocked since the last call ("<method> <url>"). */
export const outsideRequests = (app: ElectronApplication) => app.evaluate(() => (globalThis as never as Hooks).__harness.takeOutside());

/** The display refreshes per second of the page over 0.5 s (at most 2 s): a slow window makes clicks time out. */
export const rafRate = (page: Page) => page.evaluate(() => new Promise<number>(resolve => {
    let n = 0;
    const t0 = performance.now();
    const rate = () => resolve(Math.round(n / ((performance.now() - t0) / 1000)));
    const step = () => (performance.now() - t0 < 500 ? (n++, requestAnimationFrame(step)) : rate());
    setTimeout(rate, 2000);
    requestAnimationFrame(step);
})).catch(() => -1);

/** The rate line at the end of a test: only when the test failed, or on request (HARNESS_RAF_LOG=1). */
export async function logEndRate(pageName: string, page: Page, failed: boolean) {
    if (!failed && process.env.HARNESS_RAF_LOG !== '1') return;
    // A frozen renderer never answers page.evaluate (its own 2 s timer cannot fire): give up after 3 s with -1.
    let timer: NodeJS.Timeout | undefined;
    const rate = await Promise.race([rafRate(page), new Promise<number>(r => (timer = setTimeout(r, 3000, -1)))]);
    clearTimeout(timer);
    console.log(`harness ${pageName} window at the end: requestAnimationFrame ${rate}/s`);
}

/** `run(page)` for a test that calls launch() directly, with the rate line of logEndRate when `run` throws. */
export async function runLogged(pageName: string, page: Page, run: (page: Page) => Promise<void>) {
    let failed = true;
    try {
        await run(page);
        failed = false;
    } finally {
        await logEndRate(pageName, page, failed);
    }
}

export function harnessTest(pageName: 'harness' | 'host') {
    return base.extend<{harness: Harness}>({
        harness: async ({}, use, testInfo) => {
            const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-player-e2e-'));
            const recordings = path.join(root, 'skellycam_data', 'recordings');
            let {app, page} = await launch(recordings, pageName);
            const h: Harness = {
                get app() {
                    return app;
                },
                get page() {
                    return page;
                },
                root, recordings, userData: userDataOf(recordings),
                build: plan => writeTake(recordings, typeof plan === 'string' ? planOf(plan) : plan),
                relaunch: async () => {
                    await app.close();
                    ({app, page} = await launch(recordings, pageName));
                },
                requireProduct: async () => {
                    const error = await page.evaluate(() => window.harnessIpc.productError());
                    if (error) throw new Error(error);
                },
            };
            try {
                await use(h);
            } finally {
                await logEndRate(pageName, page, testInfo.status !== testInfo.expectedStatus);
                await app.close();
                rmSync(root, {recursive: true, force: true});
            }
        },
    });
}

export const toBase64 = (b: Uint8Array) => Buffer.from(b).toString('base64');

/** A TileUpdate for the wire: the JPEG as base64. */
export function wire(u: Partial<TileUpdate> & {jpeg: Uint8Array | null}) {
    return {rotationCwDeg: 0 as const, label: null, rateText: null, cameraState: null, mark: null, ...u, jpeg: u.jpeg ? toBase64(u.jpeg) : null};
}
