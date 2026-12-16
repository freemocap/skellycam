// ui-browser tests of the stored camera settings (specs/camera-requests.md 1.8a "the stored settings follow"; CR16 of
// the user, ADR-32PN): T-REQ-210 (a fall back to 30 fps before the first detection keeps the stored settings),
// T-REQ-211 (the AUTO of an exposure search is stored) and T-REQ-212 (after each kind of change, also the tick of a
// camera that was stored unticked, the stored settings equal the rows of the list). The harness page `camera-list`; the detect and apply routes answer only when the test
// releases them.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Locator, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '../../../../player/tests/browser/harness.ts';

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
const idle = (page: Page) => expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
const follows = (page: Page, what: string) =>
    expect.poll(() => page.evaluate(() => window['camera-list'].storedFollowsList()), `the stored settings follow the list: ${what}`).toBe(true);
const stored = (page: Page) => page.evaluate(() => window['camera-list'].stored());

test('T-REQ-210 a fall back to 30 fps before the first detection keeps the stored settings', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => localStorage.setItem('skellycam-camera-settings', JSON.stringify({
            cam0: {selected: true, desiredConfig: {exposure_mode: 'MANUAL', exposure: -5, rotation: 1}, focusRule: 2},
        })));
        await page.evaluate(() => window['camera-list'].start({cameras: 0, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].fallbackState(['cam0']));
        await page.evaluate(() => window['camera-list'].detect());
        await expect.poll(async () => (await page.evaluate(() => window['camera-list'].detectUrls)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {add: [{id: 'cam0', index: 0, name: 'Logitech BRIO'}]}));
        await idle(page);
        const desired = (await page.evaluate(() => window['camera-list'].camera('cam0')))!.desired;
        expect([desired.exposure_mode, desired.exposure, desired.rotation], 'the stored settings load').toEqual(['MANUAL', -5, 1]);
        const saved = (await stored(page)).cam0.desiredConfig;
        expect([saved.exposure_mode, saved.exposure, saved.rotation]).toEqual(['MANUAL', -5, 1]);
    });
});

test('T-REQ-211 the AUTO of an exposure search is stored, also when the held value does not change', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].desire('cam0', {exposure_mode: 'MANUAL'}));
        expect((await stored(page)).cam0.desiredConfig.exposure_mode).toBe('MANUAL');
        await page.evaluate(() => window['camera-list'].searchDone(['cam0']));
        expect((await page.evaluate(() => window['camera-list'].camera('cam0')))!.desired.exposure_mode).toBe('AUTO');
        await expect.poll(async () => (await stored(page)).cam0.desiredConfig.exposure_mode).toBe('AUTO');
        await follows(page, 'a search');
    });
});

test('T-REQ-212 after a tick, a setting, a refused apply, a detection and a clamp of focus, the stored settings equal the list', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await follows(page, 'the first detection');

        await box(page, 2).click();  // camera 2 is not in the group: the untick sends nothing
        await follows(page, 'an untick');
        expect((await stored(page)).cam2.selected).toBe(false);

        await page.evaluate(() => window['camera-list'].desire('cam0', {rotation: 1}));
        await follows(page, 'a setting');
        await page.evaluate(() => window['camera-list'].applySettings(['cam0']));
        await expect.poll(() => page.evaluate(() => window['camera-list'].sentApplies().length)).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 409));
        await idle(page);
        await follows(page, 'a refused apply puts the applied config back');
        expect((await stored(page)).cam0.desiredConfig.rotation, 'the applied rotation').toBe(-1);

        await page.evaluate(() => window['camera-list'].detect());
        await expect.poll(async () => (await page.evaluate(() => window['camera-list'].detectUrls)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {drop: ['cam2']}));
        await idle(page);
        await follows(page, 'a detection');
        expect(Object.keys(await stored(page)).sort(), 'a camera that is gone has no stored settings').toEqual(['cam0', 'cam1']);

        await page.evaluate(() => window['camera-list'].desire('cam1', {focus: 300}));
        const FOCUS = {present: true, auto: false, value: 30, min: 0, max: 250, step: 5, default: 0};
        await page.evaluate(focus => window['camera-list'].liveStatus({cam1: {controls: {focus}}}), FOCUS);
        await expect.poll(async () => (await stored(page)).cam1.desiredConfig.focus, 'the clamped focus').toBe(250);
        await follows(page, 'a clamp');
    });
    // A camera stored unticked loads with `use_this_camera` true (not a stored field): its tick changes only `selected`
    await withPage(async page => {
        await page.evaluate(() => localStorage.setItem('skellycam-camera-settings', JSON.stringify({
            cam0: {selected: false, desiredConfig: {exposure_mode: 'MANUAL', exposure: -5}, focusRule: 2},
        })));
        await page.evaluate(() => window['camera-list'].start({cameras: 0, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].detect());
        await expect.poll(async () => (await page.evaluate(() => window['camera-list'].detectUrls)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {add: [{id: 'cam0', index: 0, name: 'Logitech BRIO'}]}));
        await idle(page);
        await expect(box(page, 0)).not.toBeChecked();
        await box(page, 0).click();
        await follows(page, 'a tick of a camera that was stored unticked');
        expect((await stored(page)).cam0.selected, 'the tick is stored').toBe(true);
    });
});
