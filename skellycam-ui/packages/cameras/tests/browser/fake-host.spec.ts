// T-PKG-6, T-PKG-8, T-PKG-9, T-PKG-12 and the screen part of T-PKG-11 of specs/shared-packages.md 9 (and T-PRV-80, T-REQ-214, T-REQ-222): the screens of @skellycam/cameras in
// a host of the FreeMoCap form, the harness page `fake-host` (packages/cameras/tests/harness/fake-host/page.tsx).
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';
import type {StartOptions} from '../harness/fake-host/page.tsx';

async function withPage(options: StartOptions, run: (page: Page) => Promise<void>, before?: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-fake-host-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'fake-host');
        app = launched.app;
        await launched.page.setViewportSize({width: 1280, height: 900});
        await before?.(launched.page);
        await launched.page.evaluate(o => window['fake-host'].start(o), options);
        await runLogged('fake-host', launched.page, run);
    } finally {
        await app?.close();
        rmSync(root, {recursive: true, force: true});
    }
}

const idle = (page: Page) => expect.poll(() => page.evaluate(() => window['fake-host'].loading())).toBe(0);
const detects = (page: Page) => page.evaluate(() => window['fake-host'].calls.filter(call => call.route === 'detect'));
const cameras = (page: Page) => page.evaluate(() => window['fake-host'].cameras());

test('T-PKG-6 the screens run with a host of the FreeMoCap form: an SDK server, its own actions, storage key and i18n, and an app_state with no change counts', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2}, async page => {
        await expect(page.getByText('No cameras detected'), 'the texts of the namespace cameras').toBeVisible();

        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        expect(await detects(page)).toEqual([{route: 'detect', query: '?user_act=true', body: {filterVirtual: true, userAct: true}}]);
        expect((await cameras(page)).map(c => c.id)).toEqual(['cam0', 'cam1']);

        await page.getByRole('button', {name: 'Connect Cameras'}).click();
        await idle(page);
        const applies = await page.evaluate(() => window['fake-host'].calls.filter(call => call.route === 'apply'));
        expect(applies).toHaveLength(1);
        const sent = (applies[0].body as {camera_configs: Record<string, {use_this_camera: boolean}>}).camera_configs;
        expect(Object.fromEntries(Object.entries(sent).map(([id, config]) => [id, config.use_this_camera]))).toEqual({cam0: true, cam1: true});

        // absent device_changes and detected_changes: null, no automatic detect, no error (7 "Absent fields")
        await page.evaluate(() => window['fake-host'].liveState(['cam0', 'cam1']));
        expect((await cameras(page)).map(c => c.connectionStatus), 'the matcher of the app_state of the host').toEqual(['connected', 'connected']);
        expect(await page.evaluate(() => window['fake-host'].counts())).toEqual({deviceChanges: null, detectedChanges: null, seen: null});
        await page.waitForTimeout(500);
        expect(await detects(page)).toHaveLength(1);
        expect(await page.evaluate(() => window['fake-host'].error())).toBeNull();

        // with the counts, the same listeners detect: the absent fields above are what stopped it
        await page.evaluate(() => window['fake-host'].liveState(['cam0', 'cam1'], {device_changes: 1, detected_changes: 0}));
        await expect.poll(async () => (await detects(page)).map(call => call.query)).toEqual(['?user_act=true', '?new_only=true']);
        await idle(page);
        expect((await page.evaluate(() => window['fake-host'].counts())).seen).toBe(1);
        await page.evaluate(() => window['fake-host'].recordingStopped());
        expect((await page.evaluate(() => window['fake-host'].counts())).seen, 'the matcher of the end of a recording').toBeNull();

        await page.evaluate(() => window['fake-host'].lose());
        expect((await cameras(page)).map(c => c.connectionStatus), 'the matcher of the loss of the server').toEqual(['available', 'available']);
        expect(await page.evaluate(() => window['fake-host'].counts())).toEqual({deviceChanges: null, detectedChanges: null, seen: null});

        // setTile gets the canvas of each tile (7 "Preview and guard")
        const tiles = await page.evaluate(() => window['fake-host'].setTiles);
        for (const id of ['cam0', 'cam1']) expect(tiles).toContainEqual({cameraId: id, tile: true, canvas: true});
    });
});

for (const [key, other] of [['skellycam-camera-settings', 'freemocap-camera-settings'], ['freemocap-camera-settings', 'skellycam-camera-settings']]) {
    test(`T-PKG-8 the stored settings load under the storage key of the host: ${key}`, async () => {
        const otherValue = JSON.stringify({cam0: {selected: true, desiredConfig: {exposure_mode: 'MANUAL', exposure: -9, rotation: 2}}});
        await withPage({settingsKey: key, cameras: 2}, async page => {
            await page.evaluate(() => window['fake-host'].detect());
            await idle(page);
            const cam0 = (await cameras(page)).find(c => c.id === 'cam0')!;
            expect([cam0.selected, cam0.desired.exposure_mode, cam0.desired.exposure, cam0.desired.rotation]).toEqual([false, 'MANUAL', -5, 1]);
            const stored = await page.evaluate(k => JSON.parse(localStorage.getItem(k)!), key);
            expect([stored.cam0.selected, stored.cam0.desiredConfig.exposure, stored.cam0.desiredConfig.rotation], 'the same stored form').toEqual([false, -5, 1]);
            expect(await page.evaluate(k => localStorage.getItem(k), other), 'the key of the other host is not read or written').toBe(otherValue);
        }, page => page.evaluate(([k, o, v]) => {
            localStorage.setItem(k, JSON.stringify({cam0: {selected: false, desiredConfig: {exposure_mode: 'MANUAL', exposure: -5, rotation: 1}}}));
            localStorage.setItem(o, v);
        }, [key, other, otherValue]));
    });
}

test('T-PKG-9 the bottomLeft slot of the host is a layer over the image at the bottom left, and not on a camera with no row; the beforeSettings slot is first on the settings line of the row, and its click opens no settings', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2, gridIds: ['cam0', 'cam1', 'ghost'], slot: true, beforeSettings: true}, async page => {
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        for (const id of ['cam0', 'cam1']) {
            const slot = page.getByTestId(`slot-${id}`);
            await expect(slot).toBeVisible();
            const s = (await slot.boundingBox())!;
            const tile = (await page.locator(`[data-tile="${id}"]`).boundingBox())!;
            const image = (await page.locator(`canvas[data-camera-id="${id}"]`).boundingBox())!;
            expect(Math.abs(s.x - tile.x), `${id}: at the left edge`).toBeLessThan(1);
            expect(Math.abs(s.y + s.height - (tile.y + tile.height)), `${id}: at the bottom edge`).toBeLessThan(1);
            expect(s.x >= image.x && s.y >= image.y && s.x + s.width <= image.x + image.width && s.y + s.height <= image.y + image.height,
                `${id}: over the image`).toBe(true);
            const top = await page.evaluate(([x, y]) => document.elementFromPoint(x, y)?.closest('[data-testid]')?.getAttribute('data-testid'),
                [s.x + s.width / 2, s.y + s.height / 2]);
            expect(top, `${id}: the slot is over the canvas`).toBe(`slot-${id}`);
        }
        await expect(page.locator('canvas[data-camera-id="ghost"]')).toBeAttached();
        await expect(page.getByTestId('slot-ghost')).toHaveCount(0);
        expect(await page.evaluate(() => window['fake-host'].slotCalls)).not.toContain('ghost');

        for (const [i, id] of ['cam0', 'cam1'].entries()) {
            // first on the settings line, before the settings, as upstream (Dom, 2026-12-17; ADR-8Y9N)
            const row = page.locator('.camera-item-row').nth(i);
            const line = row.locator('.camera-settings-line');
            await expect(line.locator(':scope > .camera-row-slot > *'), `${id}: the slot of the host`).toHaveAttribute('data-testid', `row-end-${id}`);
            await expect(line.locator(':scope > :first-child'), `${id}: the first item of the line`).toHaveClass(/camera-row-slot/);
            const slotBox = (await line.locator('.camera-row-slot').boundingBox())!;
            const settings = (await line.locator('.camera-settings-row').boundingBox())!;
            const name = (await row.locator('.camera-row-label').boundingBox())!;
            expect(slotBox.x + slotBox.width, `${id}: left of the settings`).toBeLessThanOrEqual(settings.x + 1);
            expect(slotBox.y, `${id}: under the name line`).toBeGreaterThanOrEqual(name.y + name.height - 1);
            await row.getByTestId(`row-end-${id}`).click();
            await expect(row.locator('.selected-camera-settings'), `${id}: a click in the slot opens no settings`).toHaveCount(0);
        }
        expect(await page.evaluate(() => window['fake-host'].rowEndClicks), 'the slot got each click').toEqual(['cam0', 'cam1']);
    });
    // a host with no bottomLeft and no beforeSettings (SkellyCam): no layer, and the first line of a row ends with its camera button
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2}, async page => {
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        await expect(page.locator('[data-tile="cam0"]')).toBeVisible();
        await expect(page.locator('.camera-tile-bottom-left')).toHaveCount(0);
        await expect(page.locator('.camera-item-row').first().locator('.camera-row-group > :last-child')).toHaveClass(/camera-settings-button/);
        await expect(page.locator('[data-testid^="row-end-"]')).toHaveCount(0);
        await expect(page.locator('.camera-row-slot'), 'no slot box with no beforeSettings').toHaveCount(0);
    });
});

for (const key of ['freemocap:cameras.filterVirtualCameras', 'skellycam-filter-virtual-cameras']) {
    test(`T-PKG-11 the virtual-camera filter on the screen, stored off under ${key}: the virtual camera is listed with no tick and no settings; a turn-on removes its row with no request; a turn-off detects once with no user_act`, async () => {
        await withPage({settingsKey: 'freemocap-camera-settings', cameras: 1, virtual: true, filterKey: key}, async page => {
            expect(await page.evaluate(() => window['fake-host'].filterOn()), 'the stored form of FreeMoCap').toBe(false);
            await page.evaluate(() => window['fake-host'].detect());
            await idle(page);
            expect(await detects(page)).toEqual([{route: 'detect', query: '?user_act=true&filter_virtual=false', body: {filterVirtual: false, userAct: true}}]);
            const rows = page.locator('.camera-item-row');
            await expect(rows).toHaveCount(2);
            const obs = rows.filter({hasText: 'OBS Virtual Camera'});
            await expect(obs.getByRole('checkbox')).toBeDisabled();
            await expect(obs.getByRole('checkbox')).not.toBeChecked();
            await obs.locator('.camera-settings-button').click();
            await expect(obs.locator('.camera-settings-button'), 'no settings').not.toHaveClass(/selected-camera-settings/);

            await page.evaluate(() => window['fake-host'].toggleFilter());
            await expect(rows).toHaveCount(1);
            await expect(rows.filter({hasText: 'OBS Virtual Camera'})).toHaveCount(0);
            expect(await detects(page), 'no request').toHaveLength(1);
            expect(await page.evaluate(k => localStorage.getItem(k), key), 'a JSON boolean').toBe('true');

            await page.evaluate(() => window['fake-host'].toggleFilter());
            await expect(rows).toHaveCount(2);
            await idle(page);
            expect((await detects(page)).slice(1)).toEqual([{route: 'detect', query: '?filter_virtual=false', body: {filterVirtual: false}}]);
            expect(await page.evaluate(k => localStorage.getItem(k), key)).toBe('false');
        }, page => page.evaluate(k => localStorage.setItem(k, 'false'), key));
    });
}

type Box = {x: number; y: number; width: number; height: number};
const box = async (page: Page, selector: string): Promise<Box> => (await page.locator(selector).boundingBox())!;
const near = (a: Box, b: Box, what: string) => {
    for (const k of ['x', 'y', 'width', 'height'] as const) expect(Math.abs(a[k] - b[k]), `${what}: ${k}`).toBeLessThan(1);
};

test('T-PKG-12 zoom and pan of the image: the wheel zooms at the cursor, a drag pans while zoomed and does not move the tile, a double click resets, a drag at zoom 1 moves the tile; the controls keep their place and size', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2, slot: true}, async page => {
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        // cam0 searches and cam1 failed: the search box and the error text show; the pause icon shows on each tile
        await page.evaluate(() => window['fake-host'].liveState(['cam0', 'cam1'], null, {cam0: 'adjusting', cam1: 'failed'}));
        await page.evaluate(() => window['fake-host'].pause());
        const controls = (id: string) => [`[data-tile="${id}"] .camera-tile-close`, `[data-tile="${id}"] .camera-settings-toggle`,
            `[data-tile="${id}"] [data-testid="camera-tile-paused"]`, `[data-testid="slot-${id}"]`,
            id === 'cam0' ? '[data-tile="cam0"] .camera-tile-search' : '[data-tile="cam1"] .camera-tile-error'];
        const canvas = (id: string) => `canvas[data-camera-id="${id}"]`;
        for (const id of ['cam0', 'cam1']) for (const c of controls(id)) await expect(page.locator(c), c).toBeVisible();
        const tile0 = await box(page, '[data-tile="cam0"]');
        const tile1 = await box(page, '[data-tile="cam1"]');
        const before: Record<string, Box> = {};
        for (const id of ['cam0', 'cam1']) for (const c of [canvas(id), ...controls(id)]) before[c] = await box(page, c);

        for (const id of ['cam0', 'cam1']) {
            const c0 = before[canvas(id)];
            const at = {x: c0.x + 0.75 * c0.width, y: c0.y + 0.35 * c0.height};
            expect(await page.evaluate(([x, y]) => document.elementFromPoint(x, y)?.tagName, [at.x, at.y]), `${id}: the cursor is on the image`).toBe('CANVAS');
            await page.mouse.move(at.x, at.y);
            await page.mouse.wheel(0, -400);
            await expect.poll(async () => (await box(page, canvas(id))).width / c0.width, `${id}: zoomed`).toBeGreaterThan(1.5);
            const c1 = await box(page, canvas(id));
            expect(Math.abs((at.x - c1.x) / c1.width - 0.75), `${id}: the point under the cursor stays (x)`).toBeLessThan(0.01);
            expect(Math.abs((at.y - c1.y) / c1.height - 0.35), `${id}: the point under the cursor stays (y)`).toBeLessThan(0.01);
            for (const c of controls(id)) near(await box(page, c), before[c], `${id}: ${c} while zoomed`);
        }

        // a drag while zoomed pans the image and does not move the tile
        const c0 = await box(page, canvas('cam0'));
        const from = {x: before[canvas('cam0')].x + 0.75 * before[canvas('cam0')].width, y: before[canvas('cam0')].y + 0.35 * before[canvas('cam0')].height};
        const dx = (tile1.x - tile0.x) || 100;
        const dy = (tile1.y - tile0.y) || 0;
        await page.mouse.move(from.x, from.y);
        await page.mouse.down();
        await page.mouse.move(from.x + dx / 2, from.y + dy / 2, {steps: 5});
        await page.mouse.move(from.x + dx, from.y + dy, {steps: 5});
        await page.mouse.up();
        const panned = await box(page, canvas('cam0'));
        expect(Math.abs(panned.x - c0.x - dx), 'the image moved with the drag (x)').toBeLessThan(2);
        expect(Math.abs(panned.y - c0.y - dy), 'the image moved with the drag (y)').toBeLessThan(2);
        near(await box(page, '[data-tile="cam0"]'), tile0, 'cam0: the tile did not move');
        near(await box(page, '[data-tile="cam1"]'), tile1, 'cam1: the tile did not move');
        for (const c of controls('cam0')) near(await box(page, c), before[c], `cam0: ${c} after the pan`);

        // a double click resets
        for (const id of ['cam0', 'cam1']) {
            const c = before[canvas(id)];
            await page.mouse.dblclick(c.x + 0.75 * c.width, c.y + 0.35 * c.height);
            await expect.poll(async () => (await box(page, canvas(id))).width, `${id}: reset`).toBeCloseTo(c.width, 0);
            near(await box(page, canvas(id)), c, `${id}: the image after the reset`);
        }

        // a drag at zoom 1 moves the tile: onto the other tile, the two swap
        await page.mouse.move(from.x, from.y);
        await page.mouse.down();
        await page.mouse.move(from.x + dx / 2, from.y + dy / 2, {steps: 5});
        await page.mouse.move(from.x + dx, from.y + dy, {steps: 5});
        await page.mouse.up();
        await expect.poll(async () => Math.round((await box(page, '[data-tile="cam0"]')).x), 'cam0: in the place of cam1').toBe(Math.round(tile1.x));
        // the grid puts cam0 at the drop at once; the swap moves cam1 one render later, with the transition of the grid
        await expect.poll(async () => Math.round((await box(page, '[data-tile="cam1"]')).x), 'cam1: in the place of cam0').toBe(Math.round(tile0.x));
        near(await box(page, '[data-tile="cam0"]'), tile1, 'cam0 after the drag');
        near(await box(page, '[data-tile="cam1"]'), tile0, 'cam1 after the drag');
    });
});

test('T-PKG-12 a tile with showLabel: false draws no label (the label of a FreeMoCap tile is in bottomLeft)', async () => {
    for (const labelOff of [false, true]) {
        await withPage({settingsKey: 'freemocap-camera-settings', cameras: 1, labelOff}, async page => {
            await page.evaluate(() => window['fake-host'].detect());
            await idle(page);
            await expect.poll(() => page.evaluate(() => window['fake-host'].setTiles.some(s => s.cameraId === 'cam0' && s.tile))).toBe(true);
            const overlay = await page.evaluate(() => window['fake-host'].label('cam0'));
            expect([overlay.camera, overlay.frame], `labelOff ${labelOff}`).toEqual(labelOff ? [null, null] : ['cam0', 'F007']);
        });
    }
});

test('the stream icon of the primary Connect Cameras button is a mask in the on-primary colour, with no image painted behind it (ADR-B56B)', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 1}, async page => {
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        const icon = page.locator('.primary > .stream-icon');
        await expect(icon).toHaveCount(1);
        const style = await icon.evaluate(el => {
            const s = getComputedStyle(el);
            const probe = document.createElement('span');
            probe.style.color = 'var(--color-on-primary)';
            document.body.append(probe);
            const onPrimary = getComputedStyle(probe).color;
            probe.remove();
            return {image: s.backgroundImage, mask: s.maskImage || s.webkitMaskImage, colour: s.backgroundColor, onPrimary};
        });
        expect(style.image, 'no image under the mask: the colour fills only the shape').toBe('none');
        expect(style.mask, 'the icon is a mask (the build inlines the SVG)').toMatch(/^url\(/);
        expect(style.colour).toBe(style.onPrimary);
    });
});

test('the first detect of the overlay waits while the host blocks a detect, and goes one time when the block ends; a host with no detectBlocked field detects at once', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 1, overlay: true, blocked: true}, async page => {
        await page.waitForTimeout(500);
        expect(await detects(page), 'no detect while blocked').toEqual([]);
        await page.evaluate(() => window['fake-host'].block(false));
        await expect.poll(async () => (await detects(page)).map(call => call.query)).toEqual(['']);
        await idle(page);
        await page.evaluate(() => window['fake-host'].block(true));
        await page.evaluate(() => window['fake-host'].block(false));
        await page.waitForTimeout(500);
        expect(await detects(page), 'one time: the list is no longer empty').toHaveLength(1);
    });
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 1, overlay: true}, async page => {
        await expect.poll(async () => (await detects(page)).map(call => call.query), 'no field: as before').toEqual(['']);
    });
});

test('the Detect button is disabled while the host blocks a detect, and its tooltip says why; with the block cleared, and on a host with no detectBlocked field, it is enabled', async () => {
    const REASON = 'Detect is not available while a camera check runs';
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 1, blocked: true}, async page => {
        const blocked = page.getByRole('button', {name: REASON});
        await expect(blocked).toBeDisabled();
        await page.locator('.tooltip-wrapper', {has: blocked}).hover();
        await expect(page.locator('.tooltip-wrapper', {has: blocked}).getByText(REASON), 'the tooltip').toBeVisible();
        await page.evaluate(() => window['fake-host'].block(false));
        await expect(page.getByRole('button', {name: 'Detect new cameras'})).toBeEnabled();
        await expect(page.getByRole('button', {name: REASON})).toHaveCount(0);
    });
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 1}, async page => {
        await expect(page.getByRole('button', {name: 'Detect new cameras'}), 'no field').toBeEnabled();
    });
});

test('T-PRV-80 the start box: "Camera starting..." in the middle of the tile of a camera that starts, after Connect and in starting and waiting; it goes when the camera streams or fails', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2}, async page => {
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        const box = (id: string) => page.locator(`[data-tile="${id}"]`).getByRole('status').filter({hasText: 'Camera starting...'});
        await expect(box('cam0'), 'before Connect: no camera starts').toHaveCount(0);
        await page.getByRole('button', {name: 'Connect Cameras'}).click();
        await idle(page);
        for (const id of ['cam0', 'cam1']) await expect(box(id), `${id}: the apply answer, before the first live state`).toBeVisible();

        await page.evaluate(() => window['fake-host'].liveState(['cam0', 'cam1'], null, {cam0: 'starting', cam1: 'waiting'}));
        for (const id of ['cam0', 'cam1']) await expect(box(id), `${id}: starting and waiting`).toBeVisible();
        const b = (await box('cam0').boundingBox())!;
        const tile = (await page.locator('[data-tile="cam0"]').boundingBox())!;
        expect(Math.abs(b.x + b.width / 2 - (tile.x + tile.width / 2)), 'in the middle, across').toBeLessThan(2);
        expect(Math.abs(b.y + b.height / 2 - (tile.y + tile.height / 2)), 'in the middle, down').toBeLessThan(2);
        expect(await box('cam0').evaluate(el => getComputedStyle(el).backgroundColor), 'the text box of the search box')
            .toBe(await page.evaluate(() => { const probe = document.createElement('span'); probe.style.color = 'var(--color-video-text-box)';
                document.body.append(probe); const colour = getComputedStyle(probe).color; probe.remove(); return colour; }));

        await page.evaluate(() => window['fake-host'].liveState(['cam0', 'cam1'], null, {cam0: 'ready', cam1: 'dead'}));
        for (const id of ['cam0', 'cam1']) await expect(box(id), `${id}: ready, dead`).toHaveCount(0);
        await expect(page.locator('[data-tile="cam1"]').getByRole('alert'), 'a failed camera keeps its error box').toBeVisible();
    });
});

test('T-REQ-222 an unplugged camera keeps its tile with the reason; when it comes back, one retry opens it and the tile streams again', async () => {
    test.setTimeout(60_000);
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 3}, async page => {
        const ids = ['cam0', 'cam1', 'cam2'];
        const applies = () => page.evaluate(() => window['fake-host'].calls.filter(call => call.route === 'apply')
            .map(call => call.body as {camera_configs: Record<string, {use_this_camera: boolean}>; retry_camera_ids?: string[]}));
        const tile = page.locator('[data-tile="cam1"]');
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        await page.getByRole('button', {name: 'Connect Cameras'}).click();
        await idle(page);
        await page.evaluate(i => window['fake-host'].liveState(i, {device_changes: 0, detected_changes: 0}), ids);
        const before = (await applies()).length;

        await page.evaluate(() => window['fake-host'].unplug('cam1'));
        await page.evaluate(i => window['fake-host'].liveState(i, {device_changes: 1, detected_changes: 0}, {cam1: 'dead'}), ids);
        await expect.poll(async () => (await detects(page)).length).toBe(2);
        await idle(page);
        await page.waitForTimeout(500);
        await expect(tile.getByRole('alert'), 'the tile stays with its error').toContainText('device removed');
        await expect(tile.getByRole('button', {name: /Retry/})).toBeVisible();
        expect((await cameras(page)).find(c => c.id === 'cam1')?.selected, 'its row stays ticked').toBe(true);
        expect((await applies()).length, 'no close').toBe(before);

        await page.evaluate(() => window['fake-host'].plug('cam1'));
        await page.evaluate(i => window['fake-host'].liveState(i, {device_changes: 2, detected_changes: 1}, {cam1: 'dead'}), ids);
        await expect.poll(async () => (await detects(page)).length).toBe(3);
        await expect.poll(async () => (await applies()).length, {timeout: 3000}).toBe(before + 1);
        const reopen = (await applies())[before];
        expect(reopen.retry_camera_ids, 'Update Cameras of camera 1').toEqual(['cam1']);
        expect(Object.entries(reopen.camera_configs).map(([id, c]) => [id, c.use_this_camera]), 'no close, no other open').toEqual([['cam1', true]]);
        await page.evaluate(i => window['fake-host'].liveState(i, {device_changes: 2, detected_changes: 2}, {cam1: 'starting'}), ids);
        await expect(tile.getByRole('status').filter({hasText: 'Camera starting...'})).toBeVisible();
        await page.evaluate(i => window['fake-host'].liveState(i, {device_changes: 2, detected_changes: 2}), ids);
        await expect(tile.getByRole('alert')).toHaveCount(0);
        await expect(tile.getByRole('status').filter({hasText: 'Camera starting...'})).toHaveCount(0);
        await page.waitForTimeout(1500);
        expect((await applies()).length, 'one change of the camera set: one request').toBe(before + 1);
    });
});

test('T-REQ-214 the USB link chip is next to the camera name, in the shared chip style; the line under the name holds only the settings', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2}, async page => {
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        const row = page.locator('.camera-item-row').first();
        const chip = row.getByText('USB 3', {exact: true});
        await expect(chip).toHaveAttribute('title', 'Connected at USB 3 speed (5 Gbit/s or more)');
        await expect(chip).toHaveClass(/\binfo-chip\b/);
        const name = (await row.locator('.camera-row-name').boundingBox())!;
        const gear = (await row.locator('.camera-row-gear').boundingBox())!;
        const c = (await chip.boundingBox())!;
        expect(Math.abs(c.y + c.height / 2 - (name.y + name.height / 2)), 'on the line of the name').toBeLessThan(3);
        expect(c.x, 'right of the name').toBeGreaterThanOrEqual(name.x + name.width - 1);
        expect(c.x + c.width, 'left of the settings button').toBeLessThanOrEqual(gear.x + 1);
        // the whole chip, its bottom border too, is inside the one-line box of the name, which clips it
        const group = (await row.locator('.camera-row-name-group').boundingBox())!;
        expect([c.y >= group.y - 0.5, c.y + c.height <= group.y + group.height + 0.5, c.x >= group.x - 0.5, c.x + c.width <= group.x + group.width + 0.5],
            `the chip ${JSON.stringify(c)} is inside its group ${JSON.stringify(group)} (top, bottom, left, right)`).toEqual([true, true, true, true]);
        const style = await chip.evaluate(el => { const s = getComputedStyle(el); return [s.borderTopWidth, s.borderTopStyle, s.borderTopLeftRadius, s.whiteSpace]; });
        expect(style, 'the chip of the old FreeMoCap camera row').toEqual(['1px', 'solid', '4px', 'nowrap']);
        const values = row.locator('.camera-config-chip');
        expect(await values.count(), 'the settings').toBeGreaterThan(0);
        await expect(values.filter({hasText: 'USB 3'}), 'no link chip among the settings').toHaveCount(0);

        // a narrow list: the chip gives way, and the whole name stays (T-REQ-129)
        await page.locator('#list').evaluate(el => { el.style.width = '200px'; });
        const name2 = row.locator('.camera-row-name');
        expect(await name2.evaluate(el => el.scrollWidth <= el.clientWidth), 'the name is not cut').toBe(true);
        const hidden = await chip.evaluate(el => { const r = el.getBoundingClientRect();
            return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) !== el; });
        expect(hidden, 'the chip is on the hidden second line').toBe(true);
    });
});
