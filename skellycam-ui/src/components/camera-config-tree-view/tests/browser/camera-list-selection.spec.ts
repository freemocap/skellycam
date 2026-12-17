// ui-browser tests of the selection while cameras are open (specs/camera-requests.md 1.8, ADR-H6MG): T-REQ-114 (a tick
// opens and an untick closes at once, one request at a time, the checkboxes during a recording, "Update Cameras" only
// to retry), T-REQ-213 (an untick and a tick of one camera leave nothing) and T-REQ-115 (one camera settings box between a row and a tile; item 19 of ADR-B4CD). The harness page
// `camera-list` with fake cameras in the store; the apply route answers only when the test releases it.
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
        await expect(row(page, 3).getByRole('status'), 'the live region is mounted before its text').toHaveText('');

        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0])).toEqual({cam3: true});
        expect((await sent(page))[0].retry_camera_ids).toEqual([]);
        await expect(row(page, 3).getByRole('status')).toHaveText('Opening…');
        await expect(page.getByText('Update Cameras', {exact: true})).toHaveCount(0);

        await box(page, 1).click();
        await box(page, 1).click();
        await box(page, 2).click();
        await expect(row(page, 2).getByRole('status')).toHaveText('Closing…');
        await page.waitForTimeout(300);
        expect((await sent(page)).length, 'nothing while a request runs').toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(opens((await sent(page))[1]), 'the ticks join; an untick and a tick of camera 1 cancel').toEqual({cam2: false});
        await page.evaluate(() => window['camera-list'].releaseApply(1));

        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam3'], {recording: true}));
        for (let i = 0; i < 4; i++) {
            await expect(box(page, i)).toBeDisabled();
            const described = await box(page, i).getAttribute('aria-describedby');
            const reason = await page.evaluate(ids => (ids ?? '').split(' ').map(id => document.getElementById(id)?.textContent ?? '').join(' '), described);
            expect(reason, `camera ${i}: the checkbox names its reason`).toContain('Stop the recording first');
        }
        await row(page, 0).locator('.checkbox-group label').hover({position: {x: 2, y: 2}});
        await expect(page.locator('.tooltip-container:popover-open'), 'the reason shows in the tooltip layer').toHaveText('Stop the recording first');

        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam3'], {failed: ['cam3']}));
        const update = page.getByText('Update Cameras', {exact: true});
        await expect(update).toHaveCount(1);
        await update.click();
        await expect.poll(async () => (await sent(page)).length).toBe(3);
        expect(opens((await sent(page))[2])).toEqual({cam3: true});
        expect((await sent(page))[2].retry_camera_ids).toEqual(['cam3']);
    });
});

test('T-REQ-213 an untick and a tick of one camera while a request runs leave nothing waiting: a later live state sends no request', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await box(page, 1).click();
        await box(page, 1).click();
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await page.waitForTimeout(300);
        // the server leaves camera 1 out; a tick that still waited would open it now
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam2', 'cam3']));
        await page.waitForTimeout(300);
        expect(bodiesOf(await sent(page)), 'the untick and the tick of camera 1 cancel and leave nothing').toEqual([{cam3: true}]);
    });
});

const bodiesOf = (bodies: {camera_configs: Record<string, {use_this_camera: boolean}>}[]) => bodies.map(opens);

test('T-REQ-116 (A) an untick while the open of the camera is sent goes in the next request: the last tick wins', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await sent(page)).length, 'the untick goes after the answer, before a live state').toBe(2);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2', 'cam3']));
        await page.waitForTimeout(300);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await page.waitForTimeout(300);
        expect(bodiesOf(await sent(page))).toEqual([{cam3: true}, {cam3: false}]);
        await expect(box(page, 3)).not.toBeChecked();
    });
});

test('T-REQ-116 (B) a tick while the close of the camera is sent goes in the next request: the last tick wins', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await box(page, 2).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await box(page, 2).click();
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await sent(page)).length, 'the tick goes after the answer, before a live state').toBe(2);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));
        await page.waitForTimeout(300);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await page.waitForTimeout(300);
        expect(bodiesOf(await sent(page))).toEqual([{cam2: false}, {cam2: true}]);
        await expect(box(page, 2)).toBeChecked();
    });
});

/** Wait until each answer of the fake server has arrived and the store took it. */
const idle = (page: Page) => expect.poll(() => page.evaluate(() => window['camera-list'].loading()), 'the answers arrived').toBe(0);

test('T-REQ-119 with no spare place left, the reopen of all cameras never opens a dead camera', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies({leaveOut: ['cam3']}));
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2'], {dead: ['cam2']}));
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await sent(page)).length, 'the reopen of all after the close').toBe(2);
        const second = (await sent(page))[1];
        expect(Object.keys(second.camera_configs).sort(), 'each selected camera, the server carries the dead one').toEqual(['cam0', 'cam1', 'cam2', 'cam3']);
        expect(second.carry_failures, 'the server keeps camera 2 dead (Q1078)').toBe(true);
        expect(second.retry_camera_ids).toEqual([]);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await idle(page);
        await expect(box(page, 2)).toBeChecked();
        await expect(row(page, 2), 'the answer of the server carries the failure').toContainText('device removed');
        const note = page.locator('.camera-config-sidebar-panel p[role="status"]', {hasText: 'No spare camera place'});
        await expect(note).toContainText('Camera 2 · HD Pro Webcam C920 had failed: it stays closed. Update Cameras opens it again.');
    });
});

/** As T-REQ-119, up to the answer of the reopen; `staleOld`: then a live state of the old group comes late. */
async function carriedSetup(page: Page, staleOld: boolean): Promise<void> {
    await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
    await page.evaluate(() => window['camera-list'].holdApplies({leaveOut: ['cam3']}));
    await box(page, 3).click();
    await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2'], {dead: ['cam2']}));
    await box(page, 3).click();
    await expect.poll(async () => (await sent(page)).length).toBe(1);
    await page.evaluate(() => window['camera-list'].releaseApply(0));
    await expect.poll(async () => (await sent(page)).length).toBe(2);
    expect((await sent(page))[1].carry_failures, 'the reopen asks the server to carry the failed camera').toBe(true);
    await page.evaluate(() => window['camera-list'].releaseApply(1));
    await idle(page);
    if (staleOld) {  // a live state of the old group that was in flight
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2'], {dead: ['cam2']}));
    }
    await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2', 'cam3'], {dead: ['cam2']}));
    await expect(row(page, 2)).toContainText('device removed');
}

test('T-REQ-121 a camera that the reopen left closed stays failed; a tick never opens it; Update Cameras retries it (Q1078)', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await carriedSetup(page, false);
        await expect(box(page, 2)).toBeChecked();
        // a settings apply (a pick in the box, 1.8a) holds only camera 0 and no retry list (1.8b item 6)
        await row(page, 0).locator('button.camera-settings-toggle').dispatchEvent('click');
        await page.locator('.camera-settings-modal').getByRole('button', {name: '90°', exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(3);
        expect((await sent(page))[2].retry_camera_ids, 'no retry in a settings apply').toEqual([]);
        expect(Object.keys((await sent(page))[2].camera_configs), 'only camera 0').toEqual(['cam0']);
        await page.evaluate(() => window['camera-list'].releaseApply(2));
        await idle(page);
        const update = page.getByText('Update Cameras', {exact: true});
        await expect(update).toHaveCount(1);
        await update.click();
        await expect.poll(async () => (await sent(page)).length).toBe(4);
        const retry = (await sent(page))[3];
        expect(opens(retry)).toEqual({cam2: true});
        expect(retry.retry_camera_ids).toEqual(['cam2']);
    });
});

/** An untick and a tick of the carried camera send a close and an open of it, never with a retry list; the server then
 * brings it back `dead` with no process (8.3, T-CAP-186), so no tick reopens it (Q1078). */
async function untickTickSendsNoRetry(page: Page): Promise<void> {
    await box(page, 2).click();
    await expect.poll(async () => (await sent(page)).length).toBe(3);
    await page.evaluate(() => window['camera-list'].releaseApply(2));
    await idle(page);
    await box(page, 2).click();
    await expect.poll(async () => (await sent(page)).length, 'the tick goes').toBe(4);
    await page.evaluate(() => window['camera-list'].releaseApply(3));
    await idle(page);
    const later = (await sent(page)).slice(2);
    expect(later.map(opens)).toEqual([{cam2: false}, {cam2: true}]);
    expect(later.map(body => body.retry_camera_ids), 'no retry: the server keeps it dead').toEqual([[], []]);
    await expect(row(page, 2), 'the answer keeps it failed').toContainText('device removed');
}

test('T-REQ-126 (A) after the server is lost and found again, a tick never opens the carried camera (Q1078)', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await carriedSetup(page, false);
        await page.evaluate(() => window['camera-list'].disconnect());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2', 'cam3'], {dead: ['cam2']}));
        await expect(row(page, 2)).toContainText('device removed');
        await untickTickSendsNoRetry(page);
    });
});

test('T-REQ-126 (B) a late live state of the old group, then a tick never opens the carried camera (Q1078)', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await carriedSetup(page, true);
        await untickTickSendsNoRetry(page);
    });
});

test('T-REQ-127 the answer of the no-spare reopen counts: an untick after a late live state of the old group goes', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies({leaveOut: ['cam3']}));
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await page.waitForTimeout(200);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));  // older than the reopen answer
        await page.waitForTimeout(200);
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length, 'the untick goes').toBe(3);
        expect(opens((await sent(page))[2])).toEqual({cam3: false});
    });
});

test('T-REQ-123 an answer that comes after Close All changes nothing: a later tick still opens the camera', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.getByRole('button', {name: 'Close all cameras'}).click();
        await page.waitForTimeout(200);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await page.waitForTimeout(200);
        await page.evaluate(() => window['camera-list'].group([]));
        await page.waitForTimeout(200);
        await box(page, 3).click();
        await page.getByText('Connect Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(Object.keys((await sent(page))[1].camera_configs).sort()).toEqual(['cam0', 'cam1', 'cam2']);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await page.waitForTimeout(300);
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length, 'the tick of camera 3 sends an open').toBe(3);
        expect(opens((await sent(page))[2])).toEqual({cam3: true});
    });
});

test('T-REQ-124 a live state older than the answer does not replace it: the untick still goes', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));
        await page.waitForTimeout(200);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));  // older than the answer
        await page.waitForTimeout(200);
        await box(page, 3).click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        expect(opens((await sent(page))[1])).toEqual({cam3: false});
    });
});

test('T-REQ-125 no request while Detect runs; a tick made during it stays and goes after it', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await box(page, 3).click();
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        await page.getByRole('button', {name: 'Detect new cameras'}).click();
        await expect.poll(() => page.evaluate(() => window['camera-list'].detects.length)).toBe(1);
        await box(page, 3).click();
        await page.waitForTimeout(500);
        expect((await sent(page)).length, 'nothing while Detect runs').toBe(0);
        await page.evaluate(() => window['camera-list'].releaseDetect(0));
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        expect(opens((await sent(page))[0])).toEqual({cam3: true});
        await expect(box(page, 3)).toBeChecked();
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

test('T-REQ-156 an apply whose frame ring close failed shows the warning ring_not_closed in the warning line', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        const line = page.locator('.camera-config-sidebar-panel p[role="status"]').first();
        await expect(line, 'the live region is mounted before its text').toHaveText('');
        await box(page, 2).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 200, [{kind: 'ring_not_closed', camera_ids: ['cam2'],
            text: 'The frame ring of camera cam2 did not close: OSError: x'}]));
        await idle(page);
        await expect(line).toHaveText('Camera 2 · HD Pro Webcam C920: SkellyCam could not free the memory of its old frames. '
            + 'The camera is not affected. Restart SkellyCam to free that memory.');
        await box(page, 2).click();
        await expect.poll(async () => (await sent(page)).length).toBe(2);
        await page.evaluate(() => window['camera-list'].releaseApply(1));
        await idle(page);
        const two = 'Camera 2 · HD Pro Webcam C920: SkellyCam could not free the memory of its old frames. '
            + 'The camera is not affected. Restart SkellyCam to free that memory.';
        await expect(line, 'an answer with no warning does not clear it (Q1174)').toHaveText(two);
        await box(page, 1).click();
        await expect.poll(async () => (await sent(page)).length).toBe(3);
        await page.evaluate(() => window['camera-list'].releaseApply(2, 200, [{kind: 'ring_not_closed', camera_ids: ['cam1', 'cam2'], text: 'x'}]));
        await idle(page);
        await expect(line, 'a later answer adds its cameras, each one time').toHaveText(two + ' Camera 1 · Razer Kiyo Pro: SkellyCam could not '
            + 'free the memory of its old frames. The camera is not affected. Restart SkellyCam to free that memory.');
        await page.evaluate(() => window['camera-list'].disconnect());
        await expect(line, 'a lost server clears it').toHaveText('');
    });
});

test('T-REQ-235 (ADR-8Y9N item 8): the list shows one message, by priority; the warning wins over the rate reason, which goes to the tooltip and keeps its id; no row moves', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        const line = page.locator('.camera-list-message p[role="status"]');
        const rows = () => page.locator('.camera-item-row').evaluateAll(all => all.map(r => r.getBoundingClientRect().top));
        await box(page, 2).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 200, [{kind: 'ring_not_closed', camera_ids: ['cam2'],
            text: 'The frame ring of camera cam2 did not close: OSError: x'}]));
        await idle(page);
        const warning = /^Camera 2 · HD Pro Webcam C920: SkellyCam could not free the memory/;
        await expect(line).toHaveText(warning);
        const before = await rows();   // this long warning wraps (ADR-8Y9N: wrap, do not cut); a second text must move nothing
        // a search gives the rate reason "Setting exposure…" (2.5): the warning stays, the reason is the tooltip
        await page.evaluate(() => window['camera-list'].liveStatus({cam0: {state: 'adjusting'}}));
        await expect(line, 'the rate reason is the tooltip').toHaveAttribute('title', 'Setting exposure…');
        await expect(line, 'only the warning shows').toHaveText(warning);
        await expect(line).toHaveClass(/text-warning/);
        await expect(page.locator('.camera-list-message p'), 'one text line').toHaveCount(1);
        const ids = (await page.locator('[aria-describedby]').evaluateAll(all => all.map(e => e.getAttribute('aria-describedby')!)))
            .flatMap(list => list.split(' ')).filter(Boolean);
        for (const id of ids) expect(await page.locator(`[id="${id}"]`).count(), `the element of ${id} exists`).toBe(1);
        expect(await rows(), 'a second message moves no row').toEqual(before);
    });
});

for (const status of [500, 200]) test(`T-REQ-156 (B) a Close All that answers ${status} leaves the warning ring_not_closed shown`, async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: true}));
        await page.evaluate(closeStatus => window['camera-list'].holdApplies({closeStatus}), status);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        const line = page.locator('.camera-config-sidebar-panel p[role="status"]').first();
        await box(page, 2).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0, 200, [{kind: 'ring_not_closed', camera_ids: ['cam2'], text: 'x'}]));
        await idle(page);
        const text = 'Camera 2 · HD Pro Webcam C920: SkellyCam could not free the memory of its old frames. '
            + 'The camera is not affected. Restart SkellyCam to free that memory.';
        await expect(line).toHaveText(text);
        await page.getByRole('button', {name: 'Close all cameras'}).click();
        await page.waitForTimeout(500);
        await expect(line, 'the memory is still held: the warning stays').toHaveText(text);
    });
});

/** T-REQ-158: three cameras open; an untick of camera 2 answered with `ring_not_closed`; a tick of camera 3 that the
 * server leaves out (no spare place), so the UI closes all cameras, and Close All answers 500. */
async function reopenAfterRingSetup(page: Page, closeLeaves: boolean): Promise<void> {
    await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
    await page.evaluate(leaves => window['camera-list'].holdApplies({leaveOut: ['cam3'], closeStatus: 500, closeLeaves: leaves}), closeLeaves);
    await box(page, 3).click();
    await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
    await box(page, 2).click();
    await expect.poll(async () => (await sent(page)).length).toBe(1);
    await page.evaluate(() => window['camera-list'].releaseApply(0, 200, [{kind: 'ring_not_closed', camera_ids: ['cam2'], text: 'x'}]));
    await idle(page);
    await box(page, 3).click();
    await expect.poll(async () => (await sent(page)).length).toBe(2);
    await page.evaluate(() => window['camera-list'].releaseApply(1));
}

test('T-REQ-158 (A) the close of a reopen answers 500 and a live state shows no group: the reopen goes on', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await reopenAfterRingSetup(page, true);
        await expect.poll(async () => (await sent(page)).length, 'the reopen of all after the close').toBe(3);
        const third = (await sent(page))[2];
        expect(Object.keys(third.camera_configs).sort()).toEqual(['cam0', 'cam1', 'cam3']);
        expect(third.carry_failures).toBe(true);
        await page.evaluate(() => window['camera-list'].releaseApply(2));
        await idle(page);
        await expect(page.locator('.camera-config-sidebar-panel p[role="alert"]'), 'the close error shows')
            .toContainText("rings did not close: {'cam2': 'OSError: x'}");
        await expect(page.locator('.camera-config-sidebar-panel p[role="status"]').first()).toContainText('Camera 2 · HD Pro Webcam C920: SkellyCam could not free');
    });
});

test('T-REQ-158 (B) the close of a reopen answers 500 and the group stays: nothing opens, the close error shows', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await reopenAfterRingSetup(page, false);
        await page.waitForTimeout(300);
        expect((await sent(page)).length, 'no reopen before a live state').toBe(2);
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1']));  // a live state after the close: a camera is still open
        await page.waitForTimeout(500);
        expect((await sent(page)).length, 'no reopen after the live state with a group').toBe(2);
        await idle(page);
        await page.waitForTimeout(500);
        expect((await sent(page)).length, 'no reopen').toBe(2);
        await expect(page.locator('.camera-config-sidebar-panel p[role="alert"]'))
            .toContainText('cam1: the camera process still runs after a kill');
    });
});

test('T-REQ-158 (C) the live state before the close already shows no group and no live state comes after it: nothing opens', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies({leaveOut: ['cam3'], closeStatus: 500}));
        await page.evaluate(() => window['camera-list'].noGroup(0, 0));  // the only live state: no group, before the close
        await page.getByText('Connect Cameras', {exact: true}).click();
        await expect.poll(async () => (await sent(page)).length).toBe(1);
        await page.evaluate(() => window['camera-list'].releaseApply(0));  // cam3 left out: close all, answered 500
        await page.waitForTimeout(3500);  // longer than the 3 s wait of the reopen
        expect((await sent(page)).length, 'no reopen: the live state from before the close does not count').toBe(1);
        await expect(page.locator('.camera-config-sidebar-panel p[role="alert"]'), 'the close error shows')
            .toContainText('cam1: the camera process still runs after a kill');
        await idle(page);
    });
});

test('T-REQ-159 a Close All that answers 500 leaves the button usable and shows the close error', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 3, can60: true}));
        await page.evaluate(() => window['camera-list'].holdApplies({closeStatus: 500}));
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1', 'cam2']));
        const button = page.getByRole('button', {name: 'Close all cameras'});
        await button.click();
        await idle(page);
        await page.waitForTimeout(300);
        await expect(button, 'the close ended: the button can close again').toBeEnabled();
        await expect(page.locator('.camera-config-sidebar-panel p[role="alert"]'))
            .toContainText('cam1: the camera process still runs after a kill');
    });
});
