// ui-browser tests of the order of the requests of the camera list (specs/camera-requests.md 1.8): T-REQ-205 (the
// requests of the list pause while the list is not shown, and go when it shows again), T-REQ-206 (a waiting tick goes
// before a due rescan) and T-REQ-207 (a failed rescan does not go again at the stop answer; ADR-13D4 item 20). The
// harness page `camera-list`: `showList` unmounts and mounts the list; the detect and apply routes answer only when
// the test releases them.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Locator, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-camera-list-'));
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

const row = (page: Page, i: number): Locator => page.locator('.camera-item-row').nth(i);
const box = (page: Page, i: number): Locator => row(page, i).locator('input[type="checkbox"]');
const sent = (page: Page) => page.evaluate(() => window['camera-list'].sentApplies());
const detects = (page: Page) => page.evaluate(() => window['camera-list'].detectUrls);
const opens = (body: {camera_configs: Record<string, {use_this_camera: boolean}>}) =>
    Object.fromEntries(Object.entries(body.camera_configs).map(([id, config]) => [id, config.use_this_camera]));
const bodiesOf = (bodies: {camera_configs: Record<string, {use_this_camera: boolean}>}[]) => bodies.map(opens);
const OPEN = ['cam0', 'cam1', 'cam2'];
const show = (page: Page, shown: boolean) => page.evaluate(s => window['camera-list'].showList(s), shown);

/** Four cameras, camera 3 unticked, a group of cameras 0 to 2; no device change. */
async function openThree(page: Page): Promise<void> {
    await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
    await page.evaluate(() => window['camera-list'].holdApplies());
    await box(page, 3).click();  // no group: the untick only changes the list
    await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0}), OPEN);
}

test('T-REQ-205 (A) a tick that waits for a request goes when the list shows again, not while it is hidden', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await openThree(page);
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await box(page, 2).click();  // waits for the open of camera 3
        await show(page, false);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await page.waitForTimeout(400);
        expect(bodiesOf(await sent(page)), 'nothing while the list is hidden').toEqual([{cam3: true}]);
        await show(page, true);
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        await page.waitForTimeout(400);
        expect(bodiesOf(await sent(page)), 'the waiting untick goes once').toEqual([{cam3: true}, {cam2: false}]);
        expect(await detects(page)).toEqual([]);
    });
});

test('T-REQ-205 (B) a tick refused with 409 goes when the list shows again, not at a live state while it is hidden', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await openThree(page);
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 409));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await show(page, false);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0}), OPEN);
        await page.waitForTimeout(400);
        expect((await sent(page)).length, 'nothing while the list is hidden').toBe(1);
        await show(page, true);
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        await page.waitForTimeout(400);
        expect(bodiesOf(await sent(page))).toEqual([{cam3: true}, {cam3: true}]);
        expect(await detects(page)).toEqual([]);
    });
});

test('T-REQ-205 (C) a device change while the list is hidden gives one rescan when it shows again', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await openThree(page);
        await show(page, false);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 2, detectedChanges: 0}), OPEN);
        await page.waitForTimeout(400);
        expect(await detects(page), 'nothing while the list is hidden').toEqual([]);
        await show(page, true);
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        expect((await detects(page))[0]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(0));
        await page.waitForTimeout(400);
        expect((await detects(page)).length, 'one rescan for two changes').toBe(1);
        expect(await sent(page)).toEqual([]);
    });
});

test('T-REQ-205 (D) a server restart while the list is hidden gives one rescan when it shows again', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await openThree(page);
        await show(page, false);
        await page.evaluate(() => window['camera-list'].disconnect());
        // a new server: no detection yet
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: null}), OPEN);
        await page.waitForTimeout(400);
        expect(await detects(page), 'nothing while the list is hidden').toEqual([]);
        await show(page, true);
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        expect((await detects(page))[0]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(0));
        await page.waitForTimeout(400);
        expect((await detects(page)).length).toBe(1);
        expect(await sent(page)).toEqual([]);
    });
});

test('T-REQ-205 (E) a ticked group camera that a Detect no longer finds while the list is hidden stays when it shows again (J3FH)', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await openThree(page);
        await show(page, false);
        await page.evaluate(() => window['camera-list'].detect());  // the menu sends Detect also on the Playback page
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {drop: ['cam1']}));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await page.waitForTimeout(400);
        expect(await sent(page), 'nothing while the list is hidden').toEqual([]);
        await show(page, true);
        await page.waitForTimeout(800);
        expect(await sent(page), 'Q1708: no close of a ticked camera of the group').toEqual([]);
        await expect(page.locator('.camera-item-row').filter({hasText: 'Cam 1'}).locator('input[type="checkbox"]')).toBeChecked();
        expect((await detects(page)).length).toBe(1);
    });
});

test('T-REQ-206 a tick that waits for a request goes before a rescan that became due meanwhile', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await openThree(page);
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await box(page, 2).click();  // waits for the open of camera 3
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await page.waitForTimeout(400);
        expect(await detects(page), 'no rescan while the open runs').toEqual([]);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(opens((await sent(page))[1]), 'the waiting untick goes first').toEqual({cam2: false});
        await page.waitForTimeout(400);
        expect(await detects(page), 'no rescan while the close runs').toEqual([]);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        expect((await detects(page))[0]).toContain('new_only=true');
    });
});

test('T-REQ-207 a failed rescan after a recording does not go again at the stop answer', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0, recording: true}), OPEN);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0, recording: true}), OPEN);
        await page.waitForTimeout(400);
        expect(await detects(page), 'the rescan waits during the recording').toEqual([]);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length, 'the live state ends the recording').toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {status: 500}));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await page.evaluate(() => window['camera-list'].recordingAnswer(false));
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'the failed rescan is not sent again').toBe(1);
    });
});
