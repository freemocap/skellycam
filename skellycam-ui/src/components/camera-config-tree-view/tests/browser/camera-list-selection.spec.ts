// ui-browser tests of the selection while cameras are open (specs/camera-requests.md 1.8, ADR-H6MG): T-REQ-114 (a tick
// opens and an untick closes at once, one request at a time, the checkboxes during a recording, "Update Cameras" only
// to retry) and T-REQ-115 (one camera settings box between a row and a tile; item 19 of ADR-B4CD). The harness page
// `camera-list` with fake cameras in the store; the apply route answers only when the test releases it.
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
const opens = (body: {camera_configs: Record<string, {use_this_camera: boolean}>}) =>
    Object.fromEntries(Object.entries(body.camera_configs).map(([id, config]) => [id, config.use_this_camera]));

test('T-REQ-114 a tick opens and an untick closes at once; one request at a time; no tick during a recording; Update Cameras only retries', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 3).click();  // no group: the tick only changes the list
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await page.waitForTimeout(200);
        expect(await sent(page), 'no request with no group, and none for a live state').toEqual([]);

        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0])).toEqual({cam3: true});
        expect((await sent(page))[0].retry_camera_ids).toEqual([]);
        await expect(row(page, 3)).toContainText('Opening…');
        await expect(page.getByText('Update Cameras', {exact: true})).toHaveCount(0);

        await box(page, 1).click();
        await box(page, 1).click();
        await box(page, 2).click();
        await expect(row(page, 2)).toContainText('Closing…');
        await page.waitForTimeout(300);
        expect((await sent(page)).length, 'nothing while a request runs').toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(opens((await sent(page))[1]), 'the ticks join; an untick and a tick of camera 1 cancel').toEqual({cam2: false});
        await page.evaluate(() => window['camera-list'].releaseApply(1));

        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam3'], {recording: true}));
        for (let i = 0; i < 4; i++) {
            await expect(box(page, i)).toBeDisabled();
            await expect(row(page, i).locator('.checkbox-group')).toHaveAttribute('title', 'Stop the recording first');
        }

        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam3'], {failed: ['cam3']}));
        const update = page.getByText('Update Cameras', {exact: true});
        await expect(update).toHaveCount(1);
        await update.click();
        await expect.poll(async () => (await sent(page)).length).toBe(3);
        expect(opens((await sent(page))[2])).toEqual({cam3: true});
        expect((await sent(page))[2].retry_camera_ids).toEqual(['cam3']);
    });
});

test('T-REQ-115 one camera settings box at a time, between the row and the tile of a camera', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: true}));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await page.evaluate(() => window['camera-list'].tile('cam0'));
        const rowGear = row(page, 0).locator('button.camera-settings-toggle');
        const tileGear = page.locator('.camera-cell-overlay button.camera-settings-toggle');
        const boxes = page.locator('.camera-settings-modal');
        const click = (l: Locator) => l.dispatchEvent('click');

        await click(rowGear);
        await expect(boxes).toHaveCount(1);
        await expect(rowGear).toHaveAttribute('aria-expanded', 'true');
        await expect(tileGear).toHaveAttribute('aria-expanded', 'false');

        await click(tileGear);
        await expect(boxes, 'the tile closes the box of the row').toHaveCount(1);
        await expect(rowGear).toHaveAttribute('aria-expanded', 'false');
        await expect(rowGear).not.toHaveClass(/activated/);
        await expect(tileGear).toHaveAttribute('aria-expanded', 'true');
        await expect(tileGear).toHaveClass(/activated/);

        await click(rowGear);
        await expect(boxes, 'the row closes the box of the tile').toHaveCount(1);
        await expect(rowGear).toHaveAttribute('aria-expanded', 'true');
        await expect(tileGear).toHaveAttribute('aria-expanded', 'false');
        await expect(tileGear).not.toHaveClass(/activated/);
    });
});
