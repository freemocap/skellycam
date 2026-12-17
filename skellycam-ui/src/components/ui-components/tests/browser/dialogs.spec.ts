// Browser tests of the dialogs RecordingInterruptionModal, WelcomeModal and RecordingCompleteDialog on the shared dialog
// Modal (ADR-M8NG): their texts, each way to close them, the focus, the stacking and the width. The recording dialog protects a recording: each
// way out of it except its confirm button keeps the recording. The harness page `camera-list`, with no server.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Locator, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';

type Fakes = {closeResults: boolean[]; requestClose: () => void; stops: number};
const fakes = (page: Page) => page.evaluate(() => {
    const {closeResults, stops} = window as never as Fakes;
    return {closeResults, stops};
});

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-dialogs-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'camera-list');
        app = launched.app;
        await launched.page.setViewportSize({width: 1280, height: 900});
        await runLogged('camera-list', launched.page, run);
    } finally {
        await app?.close();
        rmSync(root, {recursive: true, force: true});
    }
}

/** The page with two cameras during a recording. The stop route of the fake server counts its requests. */
async function recording(page: Page): Promise<void> {
    await page.evaluate(async () => {
        const w = window as never as Fakes;
        w.stops = 0;
        const real = window.fetch;
        window.fetch = (input, init) => {
            if (!String(input).endsWith('/camera/group/all/record/stop')) return real(input, init);
            w.stops++;
            return Promise.resolve(new Response('[]', {status: 200, headers: {'Content-Type': 'application/json'}}));
        };
        await window['camera-list'].start({cameras: 2, can60: true});
        window['camera-list'].holdApplies();
        window['camera-list'].recordingAnswer(true);
    });
}

/** A fake of the Electron preload bridge with the close confirmation of the window. Call it before the page mounts. */
const fakeCloseBridge = (page: Page) => page.evaluate(() => {
    const w = window as never as Fakes;
    const on = () => () => {};
    w.closeResults = [];
    Object.assign(window, {electronAPI: {
        invoke: () => new Promise(() => {}), onUpdateAvailable: on, onDownloadProgress: on, onUpdateDownloaded: on, onUpdateError: on,
        onRequestCloseConfirmation: (callback: () => void) => { w.requestClose = callback; return () => {}; },
        sendCloseConfirmationResult: (confirmed: boolean) => { w.closeResults.push(confirmed); },
    }});
});
const requestClose = (page: Page) => page.evaluate(() => (window as never as Fakes).requestClose());

const guard = (page: Page): Locator => page.getByRole('dialog', {name: 'Recording in Progress'});
const welcome = (page: Page): Locator => page.getByRole('dialog', {name: 'Welcome to SkellyCam'});
/** What the pointer reaches at a point: the dialog with that name, its backdrop, or the page under it. */
const hit = (page: Page, x: number, y: number) => page.evaluate(([x, y]) => {
    const element = document.elementFromPoint(x, y);
    return element?.closest('[role="dialog"]')?.getAttribute('aria-label') ?? (element?.matches('.modal-backdrop') ? 'backdrop' : 'page');
}, [x, y]);

test('the recording dialog: Cancel, Escape, the backdrop and the close button keep the recording', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await recording(page);
        const connect = page.locator('.camera-header-buttons button', {hasText: 'Connect'});
        const ways: [string, () => Promise<void>][] = [
            ['Cancel', () => guard(page).getByRole('button', {name: 'Cancel'}).click()],
            ['Escape', () => page.keyboard.press('Escape')],
            ['the backdrop', () => page.mouse.click(5, 895)],
            ['the close button', () => guard(page).getByRole('button', {name: 'Close Recording in Progress'}).click()],
        ];
        for (const [way, close] of ways) {
            await connect.click();
            await expect(guard(page), way).toBeVisible();
            await expect(guard(page)).toHaveAttribute('aria-modal', 'true');
            await expect(guard(page)).toContainText('Recording "take" is in progress. This action will interrupt the session.');
            expect(await connect.evaluate(e => e === document.activeElement), `${way}: the focus stays on the button that asked`).toBe(true);
            await guard(page).getByText('is in progress').click();
            await expect(guard(page), 'a click in the dialog does not close it').toBeVisible();
            await close();
            await expect(guard(page), way).toHaveCount(0);
        }
        await page.waitForTimeout(200);
        expect(await page.evaluate(() => window['camera-list'].sentApplies()), 'no camera request').toEqual([]);
        expect((await fakes(page)).stops, 'no stop request').toBe(0);
    });
});

test('a dialog title has the left edge of the text under it (Modal header)', async () => {
    await withPage(async page => {
        await recording(page);
        await page.locator('.camera-header-buttons button', {hasText: 'Connect'}).click();
        await expect(guard(page)).toBeVisible();
        const edges = await guard(page).evaluate(panel => {
            const left = (element: Element | null) => element!.getBoundingClientRect().left;
            return {title: left(panel.querySelector('.modal-header p')), body: left(panel.querySelector('.modal-body p'))};
        });
        expect(edges.title).toBe(edges.body);
    });
});

test('the recording dialog: its confirm button stops the recording, then does the action', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await recording(page);
        await page.locator('.camera-header-buttons button', {hasText: 'Connect'}).click();
        await guard(page).getByRole('button', {name: 'Stop Recording & Update Camera Config'}).click();
        await expect(guard(page)).toHaveCount(0);
        await expect.poll(() => page.evaluate(() => window['camera-list'].sentApplies().length)).toBe(1);
        expect((await fakes(page)).stops).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
    });
});

test('the recording dialog at a close of the window: it is over an open dialog, and only its confirm button lets the window close', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await fakeCloseBridge(page);
        await recording(page);
        await page.evaluate(() => window['camera-list'].welcome());
        const under = (await welcome(page).boundingBox())!;
        await requestClose(page);
        await expect(guard(page)).toContainText('Recording "take" is in progress. Closing will stop the recording.');
        const box = (await guard(page).boundingBox())!;
        expect(box.height, 'the welcome dialog is higher, so it shows above the recording dialog').toBeLessThan(under.height - 20);
        expect(await hit(page, 640, box.y + box.height / 2)).toBe('Recording in Progress');
        expect(await hit(page, 640, under.y + 8), 'the backdrop covers the dialog below').toBe('backdrop');
        expect(await hit(page, 5, 5), 'and the page').toBe('backdrop');
        await page.mouse.click(640, under.y + 8);
        await expect(guard(page)).toHaveCount(0);
        await expect(welcome(page), 'the click closes the recording dialog only').toBeVisible();
        expect((await fakes(page)).closeResults).toEqual([false]);

        await requestClose(page);
        await expect(guard(page)).toBeVisible();
        await page.keyboard.press('Escape');
        await expect(guard(page)).toHaveCount(0);
        await expect(welcome(page), 'Escape closes each open dialog').toHaveCount(0);
        expect((await fakes(page)).closeResults).toEqual([false, false]);

        await requestClose(page);
        await guard(page).getByRole('button', {name: 'Stop Recording & Quit'}).click();
        await expect(guard(page)).toHaveCount(0);
        expect((await fakes(page)).closeResults).toEqual([false, false, true]);
    });
});

test('the welcome dialog: Escape, the backdrop, the close button and the two cards close it', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        const card = (text: string) => welcome(page).locator('.button.card', {hasText: text});
        const ways: [string, () => Promise<void>, string][] = [
            ['Escape', () => page.keyboard.press('Escape'), ''],
            ['the backdrop', () => page.mouse.click(5, 895), ''],
            ['the close button', () => welcome(page).getByRole('button', {name: 'Close Welcome to SkellyCam'}).click(), ''],
            ['Playback', () => card('Playback').click(), '#/playback'],
            ['Capture', () => card('Capture').click(), '#/cameras'],
        ];
        for (const [way, close, hash] of ways) {
            await page.evaluate(() => { location.hash = ''; window['camera-list'].welcome(); });
            await expect(welcome(page), way).toBeVisible();
            await expect(welcome(page)).toContainText('Capture & View Synced Videos');
            expect(await hit(page, 5, 895), 'the backdrop covers the page').toBe('backdrop');
            await welcome(page).getByText('Capture & View Synced Videos').click();
            await expect(welcome(page), 'a click in the dialog does not close it').toBeVisible();
            await close();
            await expect(welcome(page), way).toHaveCount(0);
            if (hash) expect(await page.evaluate(() => location.hash), way).toBe(hash);
        }
        await expect.poll(() => page.evaluate(() => window['camera-list'].sentApplies().length), {message: 'only the card Capture sends a camera request'}).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
    });
});

test('the welcome dialog: the language list is in sight, and the box "Service Unavailable" stays over the dialog', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 0, can60: true}));
        await page.evaluate(() => window['camera-list'].welcome());
        await welcome(page).locator('.language-dropdown-container > button').click();
        const list = welcome(page).locator('.language-dropdown-panel');
        await page.waitForTimeout(300);   // the slide (--speed-2)
        const cut = await list.evaluate(e => {
            const b = e.getBoundingClientRect();
            return [[b.left + 3, b.top + 3], [b.right - 20, b.top + 3], [b.left + 3, b.bottom - 3], [b.right - 20, b.bottom - 3]]
                .filter(([x, y]) => !e.contains(document.elementFromPoint(x, y)));
        });
        expect(cut, 'corners of the list that something cuts or covers').toEqual([]);
        await list.locator('button', {hasText: 'Español'}).click();
        await expect(page.getByRole('dialog', {name: 'Bienvenido a SkellyCam'})).toBeVisible();

        await page.evaluate(() => window['camera-list'].boxes('failed'));
        const prompt = page.getByText('Make sure you have the service running');
        await expect(prompt).toBeVisible();
        expect(await prompt.evaluate(e => {
            const b = e.getBoundingClientRect();
            return e.contains(document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2));
        }), 'the box is not behind the backdrop').toBe(true);
    });
});

test('the dialog of a finished recording: no column is cut, also with the widest values', async () => {
    test.setTimeout(60_000);
    const summary = (median: number, mean: number, std: number, min: number, max: number) => ({median, mean, std, min, max});
    const usual = {
        recording_name: 'take', recording_path: 'recordings/take', number_of_cameras: 2, number_of_frames: 900, total_duration_sec: 30.02,
        mean_framerate: 29.98, mean_inter_camera_sync_ms: 4.21,
        framerate_stats: summary(30.001, 29.982, 0.412, 27.114, 33.405),
        frame_duration_stats: summary(33.332, 33.354, 0.458, 29.936, 36.881),
        inter_camera_grab_range_ms_stats: summary(4.183, 4.21, 1.027, 0.312, 9.874),
    };
    const name = '2026-12-14T16_24_36_gmt-5_a_long_name_of_a_recording_session_with_a_tag';
    const widest = {   // 60 fps with a gap of 12.8 s: a short frame pair after it gives a rate of 4 digits
        ...usual, recording_name: name, recording_path: `recordings/a_long_folder_name/${name}`, number_of_cameras: 12, number_of_frames: 216000,
        mean_framerate: 59.94, framerate_stats: summary(60.002, 59.941, 102.417, 0.078, 3205.128),
        frame_duration_stats: summary(16.667, 116.683, 483.514, 0.312, 12850.117),
        inter_camera_grab_range_ms_stats: summary(104.183, 114.21, 421.027, 0.312, 12873.874),
    };
    for (const [values, data] of [['usual values at 30 fps', usual], ['the widest values', widest]] as const) {
        await withPage(async page => {
            await page.evaluate(async data => {
                await window['camera-list'].start({cameras: 2, can60: true});
                window['camera-list'].recordingComplete(data);
            }, data);
            const dialog = page.getByRole('dialog', {name: 'Recording Complete!'});
            await expect(dialog).toBeVisible();
            const [content, box] = await dialog.locator('.modal-body').evaluate(e => [e.scrollWidth, e.clientWidth]);
            expect(content, `${values}: the dialog scrolls sideways`).toBeLessThanOrEqual(box);
            const max = (await dialog.locator('.stats-td').last().boundingBox())!, panel = (await dialog.boundingBox())!;
            expect(max.x + max.width, `${values}: the right edge of the column Max`).toBeLessThanOrEqual(panel.x + panel.width);
        });
    }
});

test('T-PRV-78 a stop response with null statistics: the dialog with the values blank; a failed stop stays an error', async () => {
    test.setTimeout(60_000);
    const blank = {median: null, mean: null, std: null, min: null, max: null};
    const noTiming = {   // the body of the router for a take whose sidecars could not be read (preview-4b.md 5.10)
        recording_name: 'take', recording_path: 'recordings/take', number_of_cameras: 2, number_of_frames: 12,
        total_duration_sec: null, mean_framerate: null, mean_inter_camera_sync_ms: null,
        framerate_stats: blank, frame_duration_stats: blank, inter_camera_grab_range_ms_stats: blank,
    };
    for (const status of [200, 500]) {
        await withPage(async page => {
            const error = await page.evaluate(async ({status, body}) => {
                const real = window.fetch;
                window.fetch = (input, init) => !String(input).endsWith('/camera/group/all/record/stop') ? real(input, init)
                    : Promise.resolve(new Response(JSON.stringify(body), {status, statusText: status === 200 ? 'OK' : 'Internal Server Error',
                        headers: {'Content-Type': 'application/json'}}));
                await window['camera-list'].start({cameras: 2, can60: true});
                return window['camera-list'].stopRequest();
            }, {status, body: status === 200 ? [noTiming] : {detail: 'the stop failed'}});
            const dialog = page.getByRole('dialog', {name: 'Recording Complete!'});
            if (status === 500) {
                expect(error, 'a real stop error').toContain('Failed to stop recording');
                await expect(dialog, 'no dialog after a failed stop').toHaveCount(0);
                return;
            }
            expect(error, 'the stop worked').toBeNull();
            await expect(dialog).toBeVisible();
            await expect(dialog.getByText('recordings/take')).toBeVisible();
            const cells = await dialog.locator('tbody tr').evaluateAll(rows => rows.map(row => [...row.querySelectorAll('td')].slice(1).map(td => td.textContent)));
            expect(cells, 'each value of the table blank').toEqual([0, 1, 2].map(() => ['', '', '', '', '']));
            await expect(dialog.locator('p', {hasText: 'frames'}), 'no duration and no rate in the summary line').toHaveText('2 cameras · 12 frames');
            expect(await dialog.innerText(), 'no NaN and no null').not.toMatch(/NaN|null/);
        });
    }
});
