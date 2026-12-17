// Component test T-PRV-55 of the step 4b preview (specs/preview-4b.md 5.6, ADR-H6MG): the overlay of a tile has no
// select checkbox; its settings button keeps its icon, has aria-expanded while its box is open, and one camera
// settings box is open at a time. Fake rings: cameras A and B stream.
import {expect} from '@playwright/test';
import type {Page} from '@playwright/test';
import {requirePreviewTiles, test, waitDrawn} from './preview-kit.ts';

/** The settings button of the overlay of the tile of a camera (the X shares the overlay since ADR-G46F). */
const tileButton = (page: Page, id: string) =>
    page.locator(`div:has(canvas[data-camera-id="${id}"]) > .camera-cell-overlay button.camera-settings-toggle`);

test('T-PRV-55 the overlay of a tile: no checkbox, the settings button keeps its icon, one box at a time', async ({preview}) => {
    const A = {id: 'fa', number: 1, index: 3, name: 'Alpha cam'};
    const B = {id: 'fb', number: 2, index: 8, name: 'Beta cam'};
    const cams = [A, B];
    const server = await preview.server({cameras: cams.map(c => ({id: c.id, number: c.number, index: 90 + c.number, name: c.name})), fps: 30});
    const win = await preview.open(server, cams.map(({id, index, name}) => ({id, index, name})));
    const page = win.page;
    await requirePreviewTiles(page);
    await waitDrawn(page, cams.map(c => c.id));

    const overlays = page.locator('.camera-cell-overlay');
    await expect(overlays).toHaveCount(2);
    expect(await overlays.locator('input[type="checkbox"]').count(), 'no checkbox in the overlay of a tile').toBe(0);

    const a = tileButton(page, A.id), b = tileButton(page, B.id);
    const icon = (l: typeof a) => l.locator('.icon').getAttribute('class');
    await expect(a).toHaveAttribute('aria-expanded', 'false');

    await a.hover();
    await a.click();
    await expect(page.locator('.camera-settings-modal')).toHaveCount(1);
    await expect(a).toHaveAttribute('aria-expanded', 'true');
    expect(await icon(a), 'the open button keeps the two sliders').toContain('settings-icon');
    expect(await icon(a)).not.toContain('close-icon');

    await b.hover();
    await b.dispatchEvent('click');
    await expect(page.locator('.camera-settings-modal'), 'one box at a time').toHaveCount(1);
    await expect(a).toHaveAttribute('aria-expanded', 'false');
    await expect(b).toHaveAttribute('aria-expanded', 'true');

    await b.dispatchEvent('click');
    await expect(page.locator('.camera-settings-modal')).toHaveCount(0);
    await expect(b).toHaveAttribute('aria-expanded', 'false');
});
