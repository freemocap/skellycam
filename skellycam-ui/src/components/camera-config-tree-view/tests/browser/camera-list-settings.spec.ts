// ui-browser tests of "each setting applies at once" (specs/camera-requests.md 1.8a, 1.8b): T-REQ-193 to T-REQ-204.
// The harness page `camera-list` with fake cameras in the store and a fake live state; the apply route answers only
// when the test releases it.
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

type Body = {camera_configs: Record<string, Record<string, unknown>>; retry_camera_ids: string[]};
const row = (page: Page, i: number): Locator => page.locator('.camera-item-row').nth(i);
const box = (page: Page, i: number): Locator => row(page, i).locator('input[type="checkbox"]');
const modal = (page: Page): Locator => page.locator('.camera-settings-modal');
const openBox = (page: Page, i: number) => row(page, i).locator('button.camera-settings-toggle').dispatchEvent('click');
const sent = (page: Page) => page.evaluate(() => window['camera-list'].sentApplies() as unknown as Body[]);
const camera = (page: Page, id: string) => page.evaluate(i => window['camera-list'].camera(i), id);
const idle = (page: Page) => expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
const lockLine = (page: Page): Locator => modal(page).locator('.settings-lock-line');
const segment = (page: Page, label: string): Locator => modal(page).getByRole('button', {name: label, exact: true});
const listButton = (page: Page, label: string): Locator =>
    modal(page).locator('.text-input-container', {hasText: label}).locator('button.dropdown');
const updateSettings = (page: Page): Locator => modal(page).getByRole('button', {name: 'Update Settings'});
const resetAll = (page: Page): Locator => modal(page).getByRole('button', {name: 'Reset all cameras to the default settings'});
const resetOne = (page: Page): Locator => modal(page).locator('.camera-settings-footer').getByRole('button', {name: 'Reset', exact: true});
const noMoreRequests = async (page: Page, count: number) => {
    await page.waitForTimeout(500);
    expect((await sent(page)).length, 'no other request').toBe(count);
};

const GAIN = {present: true, auto: false, value: 0, min: 0, max: 255, step: 1, default: 0};
const FOCUS = {present: true, auto: false, value: 30, min: 0, max: 250, step: 5, default: 0};

test('T-REQ-193 a slider sends one request at its release; the controls lock while it runs; the number sends at Enter', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].desire('cam0', {exposure_mode: 'MANUAL', exposure: -7}));
        await page.evaluate(s => window['camera-list'].liveStatus(s), {cam0: {controls: {focus: {present: false}, gain: GAIN}}, cam1: {controls: {focus: {present: false}, gain: GAIN}}});
        await openBox(page, 0);
        const gain = modal(page).getByRole('slider', {name: 'Gain'});
        await expect(gain).toBeEnabled();
        const area = (await gain.boundingBox())!;
        const y = area.y + area.height / 2;
        await page.mouse.move(area.x + 4, y);
        await page.mouse.down();
        for (const share of [0.2, 0.35, 0.5, 0.65, 0.8]) await page.mouse.move(area.x + area.width * share, y, {steps: 3});
        expect((await sent(page)).length, '(A) no request during the drag').toBe(0);
        const last = Number(await gain.inputValue());
        expect(last).toBeGreaterThan(0);
        await page.mouse.up();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        const first = (await sent(page))[0];
        expect(Object.keys(first.camera_configs), '(A) only camera 0').toEqual(['cam0']);
        expect(first.camera_configs.cam0.gain, '(A) the gain of the last position').toBe(last);
        expect(first.retry_camera_ids).toEqual([]);

        await expect(gain, '(B) locked while the request runs').toBeDisabled();
        await expect(segment(page, '90°')).toBeDisabled();
        await expect(lockLine(page)).toHaveText('Applying…');
        await expect(updateSettings(page)).toBeDisabled();
        await openBox(page, 1);
        await expect(lockLine(page)).toHaveText('Another camera change runs. Wait for it to end.');
        await expect(segment(page, '90°')).toBeDisabled();

        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await idle(page);
        await expect(segment(page, '90°'), '(C) enabled after the answer').toBeEnabled();
        await expect(lockLine(page)).toHaveText('');
        await noMoreRequests(page, 1);

        await openBox(page, 0);
        const number = modal(page).locator('.value-selector-container input[type="number"]');
        await number.fill('-9');
        await page.waitForTimeout(1000);
        expect((await sent(page)).length, '(D) a typed value sends nothing').toBe(1);
        await number.press('Enter');
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        const second = (await sent(page))[1];
        expect(Object.keys(second.camera_configs)).toEqual(['cam0']);
        expect(second.camera_configs.cam0.exposure, '(D) the value at Enter').toBe(-9);
    });
});

test('T-REQ-194 (A) with no group a change waits for Connect', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await openBox(page, 0);
        await segment(page, '90°').click();
        await noMoreRequests(page, 0);
        expect((await camera(page, 'cam0'))?.desired.rotation).toBe(0);
        await page.getByText('Connect Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect((await sent(page))[0].camera_configs.cam0.rotation, 'Connect sends it').toBe(0);
    });
});

test('T-REQ-194 (B) a resolution pick reopens one camera; no second pick until it is ready', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await openBox(page, 0);
        await listButton(page, 'Resolution').click();
        // The list is a portal at the body (NameDropdownSelector), so it is not inside the modal element.
        await page.getByRole('option', {name: '640 × 480', exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        const body = (await sent(page))[0];
        expect(Object.keys(body.camera_configs)).toEqual(['cam0']);
        expect(body.camera_configs.cam0.resolution).toEqual({width: 640, height: 480});
        await expect(listButton(page, 'Resolution')).toBeDisabled();
        await expect(lockLine(page)).toHaveText('Applying…');
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await idle(page);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1'], {statuses: {cam0: {state: 'starting'}}}));
        await expect(listButton(page, 'Resolution'), 'locked while it opens').toBeDisabled();
        await expect(lockLine(page)).toHaveText('Opening…');
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await expect(listButton(page, 'Resolution')).toBeEnabled();
        await expect(listButton(page, 'Resolution').locator('p').first(), 'the shown item').toHaveText('640 × 480');
        await noMoreRequests(page, 1);
    });
});

test('T-REQ-194 (C) a change of a failed camera waits for Update Cameras', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1'], {failed: ['cam1']}));
        await openBox(page, 1);
        await segment(page, '90°').click();
        await noMoreRequests(page, 0);
        expect((await camera(page, 'cam1'))?.desired.rotation).toBe(0);
        await page.getByText('Update Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        const body = (await sent(page))[0];
        expect(body.retry_camera_ids).toEqual(['cam1']);
        expect(body.camera_configs.cam1.rotation).toBe(0);
    });
});

test('T-REQ-195 a refused request puts the applied config back; no request goes again', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await openBox(page, 0);
        await segment(page, '90°').click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 409));
        await idle(page);
        await expect(page.getByRole('alert')).toContainText('refused 409');
        expect((await camera(page, 'cam0'))?.desired.rotation, 'the applied rotation').toBe(-1);
        await expect(segment(page, '0°')).toHaveClass(/active/);
        await expect(segment(page, '90°')).toBeEnabled();
        await page.waitForTimeout(1500);
        expect((await sent(page)).length, 'no automatic retry').toBe(1);
    });
});

test('T-REQ-195 (B) a refused resolution pick shows the applied size again; no request goes again', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await openBox(page, 0);
        const shown = listButton(page, 'Resolution').locator('p').first();
        const applied = (await camera(page, 'cam0'))!.desired.resolution as {width: number; height: number};
        const before = await shown.innerText();
        expect(before, 'the pick is not the applied size').not.toBe('640 × 480');
        await listButton(page, 'Resolution').click();
        // The list is a portal at the body (NameDropdownSelector), so it is not inside the modal element.
        await page.getByRole('option', {name: '640 × 480', exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect((await sent(page))[0].camera_configs.cam0.resolution, 'the request carries the pick').toEqual({width: 640, height: 480});
        await expect(shown, 'the pick shows while the request is held').toHaveText('640 × 480');
        await page.evaluate(() => window['camera-list'].releaseApply(0, 409));
        await idle(page);
        await expect(page.getByRole('alert')).toContainText('refused 409');
        expect((await camera(page, 'cam0'))?.desired.resolution, 'the applied size').toEqual(applied);
        await expect(shown, 'the shown item').toHaveText(before);
        await expect(listButton(page, 'Resolution')).toBeEnabled();
        await page.waitForTimeout(1500);
        expect((await sent(page)).length, 'no automatic retry').toBe(1);
    });
});

test('T-REQ-196 during a recording each control of the box is locked; no setting stops the recording', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1'], {recording: true}));
        await openBox(page, 0);
        await expect(lockLine(page)).toHaveText('Stop the recording to change camera settings');
        for (const control of [segment(page, '90°'), listButton(page, 'Resolution'), listButton(page, 'Exposure'),
                               modal(page).getByRole('button', {name: 'Copy to 1 other'}), updateSettings(page), resetOne(page), resetAll(page)]) {
            await expect(control).toBeDisabled();
        }
        await expect(modal(page).getByRole('button', {name: 'Search', exact: true}), 'its own rule').toHaveClass(/disabled/);
        await segment(page, '90°').click({force: true});
        await noMoreRequests(page, 0);
        await expect(page.getByText('Recording in Progress')).toHaveCount(0);
    });
});

test('T-REQ-197 Reset of one camera asks nothing; Reset all asks one question and sends one request', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 2).click();  // no group: only the list changes
        await page.evaluate(() => window['camera-list'].desire('cam0', {rotation: 1, focus: 120}));
        await page.evaluate(() => window['camera-list'].desire('cam1', {rotation: 1}));
        await page.evaluate(() => window['camera-list'].desire('cam2', {rotation: 1}));
        const manualFocus = {cam0: {controls: {focus: {...FOCUS, value: 120, auto: false, auto_supported: true}}}};
        await page.evaluate(s => window['camera-list'].group(['cam0', 'cam1'], {statuses: s}), manualFocus);
        const others = async () => [(await camera(page, 'cam1'))?.desired, (await camera(page, 'cam2'))?.desired];
        const othersBefore = await others();
        await openBox(page, 0);
        await resetOne(page).click();
        await expect(modal(page).getByText('Reset all cameras to the default settings?')).toHaveCount(0);
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        const one = (await sent(page))[0];
        expect(Object.keys(one.camera_configs), '(A) only camera 0').toEqual(['cam0']);
        const reset = one.camera_configs.cam0;
        expect([reset.rotation, reset.resolution, reset.exposure_mode, reset.focus, reset.framerate])
            .toEqual([-1, {width: 1280, height: 720}, 'AUTO', 'auto', 30]);
        expect(await others(), '(A) the desired configs of the other cameras do not change').toEqual(othersBefore);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await idle(page);
        const autoFocus = {cam0: {controls: {focus: {...FOCUS, auto: true, auto_supported: true}}}};
        await page.evaluate(s => window['camera-list'].group(['cam0', 'cam1'], {statuses: s}), autoFocus);

        await resetAll(page).click();
        await expect(modal(page).getByText('Reset all cameras to the default settings?', {exact: true})).toHaveCount(1);
        await modal(page).locator('.reset-all-question').getByRole('button', {name: 'Cancel'}).click();
        await noMoreRequests(page, 1);
        await resetAll(page).click();
        await modal(page).locator('.reset-all-question').getByRole('button', {name: 'Reset', exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        const all = (await sent(page))[1];
        expect(Object.keys(all.camera_configs), '(C) one request: only camera 1 differs and streams').toEqual(['cam1']);
        expect(all.camera_configs.cam1.rotation).toBe(-1);
        expect((await camera(page, 'cam2'))?.desired.rotation).toBe(-1);
        await expect(box(page, 2), 'the ticks stay').not.toBeChecked();
        await expect(box(page, 0)).toBeChecked();
        await expect(box(page, 1)).toBeChecked();
        const stored = await page.evaluate(() => JSON.parse(localStorage.getItem('skellycam-camera-settings') ?? '{}'));
        expect(Object.values(stored).map(entry => (entry as {desiredConfig: {rotation: number}}).desiredConfig.rotation)).toEqual([-1, -1, -1]);
        await noMoreRequests(page, 2);
    });
});

test('T-REQ-198 Copy to N others prepares; Update Settings sends one request with the cameras that stream', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].desire('cam0', {rotation: 1}));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2'], {failed: ['cam2']}));
        await openBox(page, 0);
        await expect(updateSettings(page), 'nothing to send').toBeDisabled();
        await modal(page).getByRole('button', {name: 'Copy to 2 others'}).click();
        await noMoreRequests(page, 0);
        await expect(updateSettings(page)).toBeEnabled();
        await updateSettings(page).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        const body = (await sent(page))[0];
        expect(Object.keys(body.camera_configs), 'camera 0 has no difference; camera 2 does not stream').toEqual(['cam1']);
        expect(body.camera_configs.cam1.rotation).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await idle(page);
        expect((await camera(page, 'cam2'))?.desired.rotation, 'the failed camera keeps the copy').toBe(1);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2'], {failed: ['cam2']}));  // the next live state
        await expect(updateSettings(page)).toBeDisabled();
    });
});

test('T-REQ-199 a blur or an Enter with no edit of the exposure number sends nothing', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].desire('cam0', {exposure_mode: 'MANUAL', exposure: -3}));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await openBox(page, 0);
        const number = modal(page).locator('.value-selector-container input[type="number"]');
        await expect(number, 'the shown value is in the range').toHaveValue('-5');
        await number.focus();
        await number.press('Enter');
        await noMoreRequests(page, 0);
        await number.focus();
        await number.blur();
        await noMoreRequests(page, 0);
    });
});

test('T-REQ-200 the settings thunk sends nothing during a recording or while a request runs', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1'], {recording: true}));
        await page.evaluate(() => window['camera-list'].desire('cam0', {rotation: 0}));
        await page.evaluate(() => window['camera-list'].applySettings(['cam0']));
        await page.evaluate(() => window['camera-list'].applySettings());
        await noMoreRequests(page, 0);

        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await page.evaluate(() => window['camera-list'].desire('cam0', {rotation: 1}));
        await page.evaluate(() => window['camera-list'].applySettings(['cam0']));
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].desire('cam1', {rotation: 1}));
        await page.evaluate(() => window['camera-list'].applySettings(['cam1']));
        await page.evaluate(() => window['camera-list'].applySettings());
        await noMoreRequests(page, 1);
        expect(Object.keys((await sent(page))[0].camera_configs)).toEqual(['cam0']);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await idle(page);
        await noMoreRequests(page, 1);
    });
});

test('T-REQ-201 the loss of the server ends the lock and puts the applied config back; a late answer changes nothing', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await openBox(page, 0);
        await segment(page, '90°').click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await expect(lockLine(page)).toHaveText('Applying…');
        await page.evaluate(() => window['camera-list'].disconnect());
        await idle(page);
        await expect(lockLine(page)).toHaveText('');
        expect((await camera(page, 'cam0'))?.desired.rotation, 'the applied rotation').toBe(-1);
        await segment(page, '90°').click();
        await noMoreRequests(page, 1);
        expect((await camera(page, 'cam0'))?.desired.rotation, 'kept for the connect').toBe(0);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 409));
        await page.waitForTimeout(500);
        expect((await camera(page, 'cam0'))?.desired.rotation, 'the late 409 does not put it back').toBe(0);
        await noMoreRequests(page, 1);
    });
});

for (const oldStatus of [200, 409]) {
    test(`T-REQ-204 an old request that ends ${oldStatus} after a lost server leaves the lock and the line of the new request`, async () => {
        test.setTimeout(60_000);
        await withPage(async page => {
            const loading = () => page.evaluate(() => window['camera-list'].loading());
            await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
            await page.evaluate(() => window['camera-list'].holdApplies());
            await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
            await openBox(page, 0);
            await segment(page, '90°').click();
            await expect.poll(async () => (await sent(page)).length).toBe(1);
            await page.evaluate(() => window['camera-list'].disconnect());
            await idle(page);
            await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
            if (!(await modal(page).isVisible())) await openBox(page, 0);
            await segment(page, '180°').click();
            await expect.poll(async () => (await sent(page)).length).toBe(2);
            await expect(lockLine(page)).toHaveText('Applying…');
            expect(await loading()).toBe(1);
            await page.evaluate(status => window['camera-list'].releaseApply(0, status), oldStatus);
            await page.waitForTimeout(500);
            expect(await loading(), 'the new request still locks').toBe(1);
            await expect(lockLine(page), 'the new request still shows Applying').toHaveText('Applying…');
            await expect(segment(page, '180°')).toBeDisabled();
            await expect(page.getByRole('alert'), 'no text of the old answer').toHaveCount(0);
            await page.evaluate(() => window['camera-list'].releaseApply(1, 200));
            await idle(page);
        });
    });
}

test('T-REQ-202 minus and plus of the exposure number send one request for each click, none while locked', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].desire('cam0', {exposure_mode: 'MANUAL', exposure: -7}));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await openBox(page, 0);
        const minus = modal(page).locator('.value-selector-container button').first();
        const plus = modal(page).locator('.value-selector-container button').last();
        await plus.click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect((await sent(page))[0].camera_configs.cam0.exposure).toBe(-6);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await idle(page);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));  // the next live state
        await minus.click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect((await sent(page))[1].camera_configs.cam0.exposure).toBe(-7);
        await expect(plus, 'locked while the request runs').toBeDisabled();
        await plus.click({force: true});
        await noMoreRequests(page, 2);
    });
});

test('T-REQ-203 the close of the box drops a copy that Update Settings did not send', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: false}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].desire('cam0', {exposure_mode: 'MANUAL', exposure: -7, resolution: {width: 640, height: 480}}));
        await page.evaluate(() => window['camera-list'].desire('cam1', {exposure_mode: 'MANUAL', exposure: -7}));
        const controls = {controls: {focus: {present: false}, gain: GAIN}};
        await page.evaluate(s => window['camera-list'].group(['cam0', 'cam1'], {statuses: s}), {cam0: controls, cam1: controls});
        await openBox(page, 0);
        await modal(page).getByRole('button', {name: 'Copy to 1 other'}).click();
        expect((await camera(page, 'cam1'))?.desired.resolution, 'the copy').toEqual({width: 640, height: 480});
        await page.keyboard.press('Escape');
        await expect(modal(page)).toHaveCount(0);
        await noMoreRequests(page, 0);
        expect((await camera(page, 'cam1'))?.desired.resolution, '(A) the copy is dropped').toEqual({width: 1280, height: 720});
        const stored = await page.evaluate(() => JSON.parse(localStorage.getItem('skellycam-camera-settings') ?? '{}'));
        expect(stored.cam1.desiredConfig.resolution, '(A) also stored').toEqual({width: 1280, height: 720});

        await openBox(page, 1);
        const gain = modal(page).getByRole('slider', {name: 'Gain'});
        await gain.focus();
        await gain.press('ArrowRight');
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        const change = (await sent(page))[0];
        expect(Object.keys(change.camera_configs), '(B) only camera 1').toEqual(['cam1']);
        expect([change.camera_configs.cam1.resolution, change.camera_configs.cam1.gain], '(B) only the gain changes').toEqual([{width: 1280, height: 720}, 1]);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await idle(page);
        await page.evaluate(s => window['camera-list'].group(['cam0', 'cam1'], {statuses: s}), {cam0: controls, cam1: controls});
        await page.keyboard.press('Escape');
        await expect(modal(page)).toHaveCount(0);

        await openBox(page, 0);
        await modal(page).getByRole('button', {name: 'Copy to 1 other'}).click();
        await updateSettings(page).click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        const update = (await sent(page))[1];
        expect(Object.keys(update.camera_configs), '(C) only camera 1').toEqual(['cam1']);
        expect(update.camera_configs.cam1.resolution).toEqual({width: 640, height: 480});
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await idle(page);
        await page.keyboard.press('Escape');
        await expect(modal(page)).toHaveCount(0);
        expect((await camera(page, 'cam1'))?.desired.resolution, '(C) a sent copy stays').toEqual({width: 640, height: 480});
        await noMoreRequests(page, 2);
    });
});
