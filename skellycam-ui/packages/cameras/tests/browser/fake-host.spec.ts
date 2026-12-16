// T-PKG-6, T-PKG-8, T-PKG-9 and the screen part of T-PKG-11 of specs/shared-packages.md 9: the screens of @skellycam/cameras in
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

test('T-PKG-9 the bottomLeft slot of the host is a layer over the image at the bottom left, and not on a camera with no row; the rowEnd slot is at the end of the row', async () => {
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2, gridIds: ['cam0', 'cam1', 'ghost'], slot: true, rowEnd: true}, async page => {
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
            const line = page.locator('.camera-item-row').nth(i).locator('.camera-row-group');
            await expect(line.locator(':scope > :last-child'), `${id}: the last item of the first line of its row`).toHaveAttribute('data-testid', `row-end-${id}`);
            const end = (await line.getByTestId(`row-end-${id}`).boundingBox())!;
            const settings = (await line.locator('.camera-settings-button').boundingBox())!;
            expect(end.x, `${id}: right of the camera button`).toBeGreaterThanOrEqual(settings.x + settings.width - 1);
        }
    });
    // a host with no bottomLeft and no rowEnd (SkellyCam): no layer, and the first line of a row ends with its camera button
    await withPage({settingsKey: 'freemocap-camera-settings', cameras: 2}, async page => {
        await page.evaluate(() => window['fake-host'].detect());
        await idle(page);
        await expect(page.locator('[data-tile="cam0"]')).toBeVisible();
        await expect(page.locator('.camera-tile-bottom-left')).toHaveCount(0);
        await expect(page.locator('.camera-item-row').first().locator('.camera-row-group > :last-child')).toHaveClass(/camera-settings-button/);
        await expect(page.locator('[data-testid^="row-end-"]')).toHaveCount(0);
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
