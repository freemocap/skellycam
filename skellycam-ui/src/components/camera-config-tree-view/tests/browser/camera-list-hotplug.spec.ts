// ui-browser tests of the automatic rescan (specs/camera-requests.md 1.8 "Automatic rescan", windows-capture.md 7.6,
// Q1061, Q1062 of ADR-H6MG, choices of ADR-13D4): T-REQ-142 (one rescan for each new count, new cameras unticked while
// cameras are open, a gone camera closed), T-REQ-143 (no rescan during a recording, one after it), T-REQ-144 (the
// rescan waits for a Detect and an apply that run), T-REQ-145 (a dead camera that comes back stays failed at a tick)
// T-REQ-146 (a change made while no UI was connected) and T-REQ-148 (a rescan refused with 409 at the start of a
// recording runs after the stop). The harness page `camera-list`: the live state carries
// `device_changes` and `detected_changes`; the detect and apply routes answer only when the test releases them.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Locator, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch} from '../../../../player/tests/browser/harness.ts';

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-camera-list-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'camera-list');
        app = launched.app;
        await launched.page.setViewportSize({width: 1280, height: 900});
        await run(launched.page);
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

test('T-REQ-142 one rescan for each new count: a new camera unticked while cameras are open, a gone camera closed', async () => {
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
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0]), 'Q1079: the gone camera closes, nothing opens').toEqual({cam1: false});
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);

        await page.evaluate(() => window['camera-list'].noGroup(3, 0));
        await expect.poll(async () => (await detects(page)).length).toBe(3);
        await page.evaluate(() => window['camera-list'].releaseDetect(2, {add: [{id: 'cam5', index: 5, name: 'Other Camera'}]}));
        await expect(page.locator('.camera-item-row')).toHaveCount(5);
        await expect(box(page, 4), 'Q1061: ticked with no camera open').toBeChecked();
        await page.waitForTimeout(400);
        expect((await sent(page)).length, 'with no group nothing opens until Connect').toBe(1);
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

test('T-REQ-145 a dead camera that leaves and comes back is a new row; a tick keeps it failed; Update Cameras retries it', async () => {
    test.setTimeout(90_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 0, detectedChanges: 0}), OPEN);
        await page.evaluate(open => window['camera-list'].group(open, {dead: ['cam2'], deviceChanges: 1, detectedChanges: 0}), OPEN);
        await expect.poll(async () => (await detects(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseDetect(0, {drop: ['cam2']}));
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0]), 'Q1079: the gone dead camera closes').toEqual({cam2: false});
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(() => page.evaluate(() => window['camera-list'].loading())).toBe(0);

        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1'], {deviceChanges: 2, detectedChanges: 1}));
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseDetect(1, {add: [{id: 'cam2', index: 2, name: 'HD Pro Webcam C920'}]}));
        const back = page.locator('.camera-item-row').filter({hasText: 'HD Pro Webcam C920'});
        await expect(back).toHaveCount(1);
        await expect(back.locator('input[type="checkbox"]'), 'a new row, unticked while cameras are open').not.toBeChecked();

        await back.locator('input[type="checkbox"]').click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(opens((await sent(page))[1])).toEqual({cam2: true});
        expect((await sent(page))[1].retry_camera_ids, 'a tick never retries').toEqual([]);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await expect(back.getByRole('alert'), 'the server keeps it failed (removed_failed)').toBeVisible();

        await page.getByText('Update Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(3);
        expect((await sent(page))[2].retry_camera_ids, 'only Update Cameras retries it').toEqual(['cam2']);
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
