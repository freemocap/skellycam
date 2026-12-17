// ui-browser tests of the automatic rescan (specs/camera-requests.md 1.8 "Automatic rescan", windows-capture.md 7.6,
// Q1061, Q1062 of ADR-H6MG, choices of ADR-13D4): T-REQ-142 (one rescan for each new count, new cameras unticked while
// cameras are open, a gone ticked camera of the group kept), T-REQ-143 (no rescan during a recording, one after it), T-REQ-144 (the
// rescan waits for a Detect and an apply that run), T-REQ-145 (a dead camera that leaves and comes back opens again by one retry; after an untick a tick opens it when its device came back, Q1711, else it stays failed), T-REQ-232 (the renumber at an unplug and a replug goes before the reopen, with no 422), T-REQ-221 (the reopen waits for a recording, J3FH)
// T-REQ-146 (a change made while no UI was connected), T-REQ-148 (a rescan refused with 409 at the start of a
// recording runs after the stop), T-REQ-150, T-REQ-151 and T-REQ-153 (a hung camera, ADR-BFP7). The harness page `camera-list`: the live state carries
// `device_changes` and `detected_changes`; the detect and apply routes answer only when the test releases them.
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
const OPEN = ['cam0', 'cam1', 'cam2'];

test('T-REQ-142 one rescan for each new count: a new camera unticked while cameras are open, a gone ticked camera of the group kept', async () => {
    test.setTimeout(90_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0}), OPEN);
        await page.waitForTimeout(400);
        expect(await detects(page), 'the first live state only sets the count').toEqual([]);

        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        expect((await detects(page))[0]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {add: [{id: 'cam4', index: 4, name: 'New Camera', needsDetect: true}]}));
        await expect(page.locator('.camera-item-row')).toHaveCount(5);
        await expect(box(page, 4), 'Q1061: unticked while cameras are open').not.toBeChecked();
        await expect(row(page, 4), 'its modes were not read').toContainText('Click Detect new cameras to read its modes.');
        await page.waitForTimeout(400);
        expect(await sent(page), 'an arrival opens nothing').toEqual([]);
        expect((await detects(page)).length, 'one rescan for one count').toBe(1);

        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 2, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseDetect(1, {drop: ['cam1']}));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await page.waitForTimeout(400);
        expect(await sent(page), 'Q1708: the gone camera of the group is not closed').toEqual([]);
        await expect(page.locator('.camera-item-row')).toHaveCount(5);
        await expect(page.locator('.camera-item-row').filter({hasText: 'Cam 1'}).locator('input[type="checkbox"]'), 'Q1708: it stays ticked').toBeChecked();

        await page.evaluate(() => window['camera-list'].noGroup(3, 0));
        await expect.poll(async () => (await detects(page)).length).toBe(3);
        await page.evaluate(() => window['camera-list'].releaseDetect(2, {add: [{id: 'cam5', index: 5, name: 'Other Camera'}]}));
        await expect(page.locator('.camera-item-row')).toHaveCount(6);
        await expect(page.locator('.camera-item-row').filter({hasText: 'Other Camera'}).locator('input[type="checkbox"]'), 'Q1061: ticked with no camera open').toBeChecked();
        await page.waitForTimeout(400);
        expect((await sent(page)).length, 'with no group nothing opens until Connect').toBe(0);
    });
});

test('T-REQ-143 no rescan during a recording; one rescan after it ends', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0, recording: true}), OPEN);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0, recording: true}), OPEN);
        await page.waitForTimeout(400);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 2, detectedChanges: 0, recording: true}), OPEN);
        await page.waitForTimeout(400);
        expect(await detects(page), 'Q1062: the rescan waits during a recording').toEqual([]);

        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 2, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0));
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'one rescan for two notifications').toBe(1);
    });
});

test('T-REQ-144 the rescan waits for a Detect and for an apply that run, then runs once', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 3).click();  // no group: the untick only changes the list
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0}), OPEN);
        await page.getByRole('button', {name: 'Detect new cameras'}).click();
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'no second detection while Detect runs').toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0));
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        expect((await detects(page))[1]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(1));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);

        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0])).toEqual({cam3: true});
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 2, detectedChanges: 0}), OPEN);
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'no detection while the open runs').toBe(2);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await detects(page)).length).toBe(3);
        await page.evaluate(() => window['camera-list'].releaseDetect(2));
        await page.waitForTimeout(500);
        expect((await detects(page)).length).toBe(3);
    });
});

/** The live state and the first rescan of T-REQ-145 and T-REQ-221: cameras 0 to 2 in a group, camera 2 `dead` (device
 * removed); the rescan no longer finds it. */
async function unplugged(page: Page): Promise<void> {
    await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
    await page.evaluate(() => window['camera-list'].holdApplies());
    await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 0, detectedChanges: 0}), OPEN);
    await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 1, detectedChanges: 0}), OPEN);
    await expect.poll(async () => (await detects(page)).length).toBe(1);
    await page.evaluate(() => window['camera-list'].releaseDetect(0, {drop: ['cam2']}));
    await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
}

const cam2 = (page: Page): Locator => page.locator('.camera-item-row').filter({hasText: 'Cam 2'});

test('T-REQ-145 a dead camera that leaves keeps its row and its tick; when it comes back it opens again by one retry', async () => {
    test.setTimeout(90_000);
    await withPage(async page => {
        await unplugged(page);
        await page.waitForTimeout(400);
        expect(await sent(page), 'Q1708: the rescan does not close the dead camera').toEqual([]);
        await expect(cam2(page).locator('input[type="checkbox"]'), 'it stays ticked').toBeChecked();
        await expect(cam2(page).getByRole('alert'), 'with its failure').toBeVisible();

        await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 2, detectedChanges: 1}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseDetect(1, {add: [{id: 'cam2', index: 2, name: 'Camera 2'}]}));
        await page.waitForTimeout(500);
        expect(await sent(page), 'the reopen waits about 1 s').toEqual([]);
        await expect.poll(async () => (await sent(page)).length, {timeout: 3000}).toBe(1);
        const [reopen] = await sent(page);
        expect(reopen.retry_camera_ids, 'Update Cameras of camera 2').toEqual(['cam2']);
        expect(opens(reopen), 'only camera 2, opened: no close').toEqual({cam2: true});
        await page.waitForTimeout(1500);
        expect((await sent(page)).length, 'one time').toBe(1);
    });
});

test('T-REQ-145 a dead camera that the user closed does not come back by itself; after its replug a tick opens it', async () => {
    test.setTimeout(90_000);
    await withPage(async page => {
        await unplugged(page);
        await cam2(page).locator('input[type="checkbox"]').click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0]), 'the untick closes it').toEqual({cam2: false});
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);

        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1'], {deviceChanges: 2, detectedChanges: 1}));
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseDetect(1, {add: [{id: 'cam2', index: 2, name: 'HD Pro Webcam C920'}]}));
        const back = page.locator('.camera-item-row').filter({hasText: 'HD Pro Webcam C920'});
        await expect(back).toHaveCount(1);
        await expect(back.locator('input[type="checkbox"]'), 'Q1705: unticked, it does not come back by itself').not.toBeChecked();
        await page.waitForTimeout(2000);
        expect((await sent(page)).length, 'no reopen after a close').toBe(1);

        await back.locator('input[type="checkbox"]').click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(opens((await sent(page))[1])).toEqual({cam2: true});
        expect((await sent(page))[1].retry_camera_ids, 'the UI sends a tick: the server decides').toEqual([]);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await expect(back.getByRole('alert'), 'Q1711: its device came back, so the tick opened it').toHaveCount(0);
        await expect(page.getByText('Update Cameras', {exact: true}), 'nothing to retry').toHaveCount(0);
    });
});

test('T-REQ-145 a dead camera that the user closed and that no detection saw come back: a tick keeps it failed; Update Cameras retries it', async () => {
    test.setTimeout(90_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 0, detectedChanges: 0}), OPEN);
        await cam2(page).locator('input[type="checkbox"]').click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);

        await cam2(page).locator('input[type="checkbox"]').click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect((await sent(page))[1].retry_camera_ids, 'a tick never retries').toEqual([]);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await expect(cam2(page).getByRole('alert'), 'the server keeps it failed: no replug (Q1078, Q1711)').toBeVisible();
        await expect(cam2(page), 'the row tells the way out').toContainText('Click Update Cameras to retry.');

        await page.getByText('Update Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(3);
        expect((await sent(page))[2].retry_camera_ids, 'only Update Cameras retries it').toEqual(['cam2']);
    });
});

for (const [place, back] of [['the same place', {c1: 1, c2: 2}], ['another place', {c1: 2, c2: 1}]] as const) {
    test(`T-REQ-232 an unplug moves the number of the next camera, and the replug at ${place} reopens the camera with no 422`, async () => {
        test.setTimeout(90_000);
        await withPage(async page => {
            await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: true}));
            await page.evaluate(() => window['camera-list'].holdApplies());
            await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam1'], deviceChanges: 0, detectedChanges: 0}), OPEN);
            // the unplug: the device list moves cam2 to the number 1 of the dead cam1
            await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam1'], deviceChanges: 1, detectedChanges: 0}), OPEN);
            await expect.poll(async () => (await detects(page)).length).toBe(1);
            await page.evaluate(() => window['camera-list'].releaseDetect(0, {drop: ['cam1'], add: [{id: 'cam2', index: 1, name: 'HD Pro Webcam C920'}]}));
            await expect.poll(async () => (await sent(page)).length).toBe(1);
            const renumber = (await sent(page))[0];
            expect(renumber.retry_camera_ids).toEqual([]);
            expect((renumber.camera_configs as unknown as Record<string, {camera_index: number}>).cam2.camera_index, 'cam2 takes 1').toBe(1);
            await page.evaluate(() => window['camera-list'].releaseApply(0));
            await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
            await expect(page.getByRole('alert').filter({hasText: 'same camera number'}), '8.1: accepted').toHaveCount(0);

            // the replug
            await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam1'], deviceChanges: 2, detectedChanges: 1}), OPEN);
            await expect.poll(async () => (await detects(page)).length).toBe(2);
            await page.evaluate(b => window['camera-list'].releaseDetect(1, {add: [
                {id: 'cam1', index: b.c1, name: 'Razer Kiyo Pro'}, {id: 'cam2', index: b.c2, name: 'HD Pro Webcam C920'}]}), back);
            let renumbers = 0;
            for (let i = 1; ; i++) {  // each request in its order: the renumber of cam2 (when it moves), then the reopen
                await expect.poll(async () => (await sent(page)).length, {timeout: 4000}).toBeGreaterThan(i);
                const body = (await sent(page))[i];
                await page.evaluate(n => window['camera-list'].releaseApply(n), i);
                await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
                if (body.retry_camera_ids.includes('cam1')) {
                    expect((body.camera_configs as unknown as Record<string, {camera_index: number}>).cam1.camera_index).toBe(back.c1);
                    break;
                }
                expect(Object.keys(body.camera_configs), 'only the renumber goes before the reopen').toEqual(['cam2']);
                expect((body.camera_configs as unknown as Record<string, {camera_index: number}>).cam2.camera_index).toBe(back.c2);
                renumbers++;
            }
            expect(renumbers, 'cam2 moves back first only when the replug puts cam1 at its old place').toBe(back.c2 === 2 ? 1 : 0);
            await page.waitForTimeout(500);
            await expect(page.getByText(/same camera number/), 'no 422 reaches the user').toHaveCount(0);
            await expect(page.locator('.camera-item-row').filter({hasText: 'HD Pro Webcam C920'}).getByRole('alert'), 'cam2 streams').toHaveCount(0);
        });
    });
}

test('T-REQ-221 a reopen that falls in a recording waits for its end, then goes one time', async () => {
    test.setTimeout(90_000);
    await withPage(async page => {
        await unplugged(page);
        await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 2, detectedChanges: 1}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseDetect(1, {add: [{id: 'cam2', index: 2, name: 'Camera 2'}]}));
        await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 2, detectedChanges: 2, recording: true}), OPEN);
        await page.waitForTimeout(2000);
        expect(await sent(page), 'no reopen during the recording').toEqual([]);
        await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 2, detectedChanges: 2}), OPEN);
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect((await sent(page))[0].retry_camera_ids).toEqual(['cam2']);
        await page.waitForTimeout(1500);
        expect((await sent(page)).length, 'one time').toBe(1);
    });
});

test('T-REQ-146 a camera that came while no UI was connected, or during a lost connection, gives a rescan', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length, 'the first live state already shows a change').toBe(1);
        expect((await detects(page))[0]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);

        await page.evaluate(() => window['camera-list'].disconnect());
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 2, detectedChanges: 1}), OPEN);
        await expect.poll(async () => (await detects(page)).length, 'a change during the lost connection').toBe(2);
        expect((await detects(page))[1]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(1));
        await page.waitForTimeout(400);
        expect((await detects(page)).length).toBe(2);
    });
});

test('T-REQ-148 a rescan refused with 409 while a recording starts runs once after the stop, with no 409 loop', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0}), OPEN);
        // (A) the recording shows in the live state. The UI does not know yet that a start runs; the server refuses.
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        expect((await detects(page))[0]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {status: 409}));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'no 409 loop while the start runs').toBe(1);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0, recording: true}), OPEN);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0, recording: true}), OPEN);
        await page.waitForTimeout(400);
        expect((await detects(page)).length, 'Q1062: the rescan waits during the recording').toBe(1);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length, 'Q1062: the rescan runs after the stop').toBe(2);
        expect((await detects(page))[1]).toContain('new_only=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(1));
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'exactly one rescan after the stop').toBe(2);

        // (B) the recording is known only from the answers of the start and stop requests, with no live state.
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 2, detectedChanges: 1}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(3);
        await page.evaluate(() => window['camera-list'].releaseDetect(2, {status: 409}));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await page.evaluate(() => window['camera-list'].recordingAnswer(true));
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'no 409 loop; no rescan during the recording').toBe(3);
        await page.evaluate(() => window['camera-list'].recordingAnswer(false));
        await expect.poll(async () => (await detects(page)).length, 'the rescan runs after the stop answer').toBe(4);
        await page.evaluate(() => window['camera-list'].releaseDetect(3));
        await page.waitForTimeout(500);
        expect((await detects(page)).length, 'exactly one rescan after the stop').toBe(4);
    });
});

const HUNG = 'This camera stopped responding. Unplug it and plug it in again, or restart SkellyCam.';
const NOT_READ = 'Click Detect new cameras to read its modes.';

test('T-REQ-150 a rescan with a hung camera answers the other new cameras; the hung row cannot be ticked', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 0, detectedChanges: 0}), OPEN);
        await page.evaluate(open => window['camera-list'].group(open, {deviceChanges: 1, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {add: [
            {id: 'cam3', index: 3, name: 'Hung Camera', needsDetect: true, hung: true},
            {id: 'cam4', index: 4, name: 'Other Camera'}]}));
        await expect(page.locator('.camera-item-row')).toHaveCount(5);
        await expect(page.getByRole('alert'), 'Q1155: no error line').toHaveCount(0);
        await expect(row(page, 3)).toContainText(HUNG);
        await expect(row(page, 3), 'Q1159: a Detect does not read it').not.toContainText(NOT_READ);
        await expect(box(page, 3)).toBeDisabled();
        await expect(box(page, 3)).not.toBeChecked();
        await expect(box(page, 3)).toHaveAttribute('title', HUNG);
        await box(page, 3).click({force: true});
        await page.waitForTimeout(400);
        expect(await sent(page), 'Q1160: a click sends nothing').toEqual([]);
        await box(page, 4).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0])).toEqual({cam4: true});
    });
});

test('T-REQ-151 with no group, a hung camera is not connected, and it comes back unticked as a row that needs Detect', async () => {
    test.setTimeout(90_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].noGroup(0, 0));
        await page.evaluate(() => {  // the stored settings tick camera 3
            const stored = JSON.parse(localStorage.getItem('skellycam-camera-settings') ?? '{}');
            localStorage.setItem('skellycam-camera-settings', JSON.stringify({...stored, cam2: {selected: true, desiredConfig: {}}}));
        });
        await page.getByRole('button', {name: 'Detect new cameras'}).click();
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {add: [{id: 'cam2', index: 2, name: 'HD Pro Webcam C920', hung: true}]}));
        await expect(page.locator('.camera-item-row')).toHaveCount(3);
        await expect(box(page, 0)).toBeChecked();
        await expect(box(page, 1)).toBeChecked();
        await expect(box(page, 2), 'Q1160: unticked over the stored tick').not.toBeChecked();
        await expect(box(page, 2)).toBeDisabled();
        await expect(row(page, 2)).toContainText(HUNG);
        await page.getByText('Connect Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0]).cam2, 'Connect does not select camera 3').not.toBe(true);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 500));  // no group, so Connect stays
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);

        await page.evaluate(() => window['camera-list'].noGroup(1, 0));
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseDetect(1, {drop: ['cam2']}));
        await expect(page.locator('.camera-item-row')).toHaveCount(2);
        await page.evaluate(() => window['camera-list'].noGroup(2, 1));
        await expect.poll(async () => (await detects(page)).length).toBe(3);
        await page.evaluate(() => window['camera-list'].releaseDetect(2, {add: [{id: 'cam2', index: 2, name: 'HD Pro Webcam C920', needsDetect: true}]}));
        await expect(page.locator('.camera-item-row')).toHaveCount(3);
        await expect(row(page, 2)).toContainText(NOT_READ);
        await expect(row(page, 2), 'Q1161: an ordinary row after it came back').not.toContainText(HUNG);
        await expect(box(page, 2)).toBeEnabled();
        await expect(box(page, 2), 'K9S3 8: no default tick for a row whose modes were not read').not.toBeChecked();
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await page.getByText('Connect Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(opens((await sent(page))[1]).cam2, 'a second Connect does not select camera 3').not.toBe(true);
    });
});

test('T-REQ-153 the Detect button says that the user started it; the rescan does not', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].noGroup(0, 0));
        await page.getByRole('button', {name: 'Detect new cameras'}).click();
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        expect((await detects(page))[0], 'a click reads a released camera (7.6 item 17)').toContain('user_act=true');
        await page.evaluate(() => window['camera-list'].releaseDetect(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);
        await page.evaluate(() => window['camera-list'].noGroup(1, 0));
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        expect((await detects(page))[1]).toContain('new_only=true');
        expect((await detects(page))[1], 'the rescan is automatic').not.toContain('user_act');
        await page.evaluate(() => window['camera-list'].releaseDetect(1));
    });
});
