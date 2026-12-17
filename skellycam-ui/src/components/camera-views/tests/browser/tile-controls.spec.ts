// Component tests T-PRV-59, T-PRV-60 and T-PRV-61 of the step 4b preview (specs/preview-4b.md 5.6): the request of the
// owner of 2026-12-08. The search box "Auto setting exposure..." over the full image; the red error box of a failed
// camera with Retry and Close; the X at the top left of each tile. T-PRV-62 and T-PRV-64: the later requests of
// 2026-12-08: the X built as the settings button, the UI face of freemocap-ui and the spacing of the error box.
// T-PRV-67: the pause of the display (the request of the owner of 2026-12-08, ADR-G46F).
// Fake rings; the server scripts the states.
import {expect} from '@playwright/test';
import type {Locator, Page} from '@playwright/test';
import {describe, requirePreviewTiles, test, waitDrawn, watch} from './preview-kit.ts';
import type {PreviewKit} from './preview-kit.ts';

const A = {id: 'fa', number: 1, index: 3, name: 'Alpha cam'};
const B = {id: 'fb', number: 2, index: 8, name: 'Beta cam'};
const label = (c: typeof A) => `Camera ${c.index} · ${c.name}`;

const cell = (page: Page, id: string) => page.locator(`[data-tile="${id}"]`);

async function openTwo(preview: PreviewKit) {
    const cams = [A, B];
    const server = await preview.server({cameras: cams.map(c => ({id: c.id, number: c.number, index: 90 + c.number, name: c.name})), fps: 30});
    const win = await preview.open(server, cams.map(({id, index, name}) => ({id, index, name})));
    await requirePreviewTiles(win.page);
    await waitDrawn(win.page, cams.map(c => c.id));
    return {server, win, page: win.page};
}

/** The box of a locator, relative to the box of its tile cell. */
async function boxIn(item: Locator, tile: Locator) {
    const [b, t] = [await item.boundingBox(), await tile.boundingBox()];
    expect(b && t, 'both boxes').toBeTruthy();
    return {x: b!.x - t!.x, y: b!.y - t!.y, width: b!.width, height: b!.height, tileWidth: t!.width, tileHeight: t!.height};
}

test('T-PRV-59 the search box: "Auto setting exposure..." over the full image, only while that camera is adjusting', async ({preview}) => {
    const {server, win, page} = await openTwo(preview);
    // the screenshots are for the review only (UIPREV_SHOTS); the rate text at the bottom right is T-PRV-58
    await page.screenshot({path: process.env.UIPREV_SHOTS ? `${process.env.UIPREV_SHOTS}/item4_fps_bottom_right.png` : test.info().outputPath('live.png')});
    await server.command({cmd: 'set_state', camera: A.id, state: 'adjusting'});
    const box = cell(page, A.id).locator('.camera-tile-search');
    await expect(box).toHaveText('Auto setting exposure...');
    const overlayState = () => page.evaluate(i => window.preview.overlay(i)?.state ?? null, A.id);
    await expect.poll(overlayState, {message: 'the box is the one text: no state text (QT64)'}).toBe('');
    await page.screenshot({path: process.env.UIPREV_SHOTS ? `${process.env.UIPREV_SHOTS}/item1_search_box.png` : test.info().outputPath('search.png')});
    await expect(box).toHaveAttribute('role', 'status');
    await expect(cell(page, B.id).locator('.camera-tile-search'), 'only the searching camera').toHaveCount(0);
    const b = await boxIn(box, cell(page, A.id));
    expect(b.width * b.height, 'a text box, not a layer over the tile').toBeLessThan(b.tileWidth * b.tileHeight / 4);
    // nothing covers the image: the canvas is the top element at the barcode row and at the corners of the box
    const covered = await page.evaluate(id => {
        const c = document.querySelector<HTMLCanvasElement>(`canvas[data-camera-id="${id}"]`)!.getBoundingClientRect();
        const points = [[c.left + c.width * 0.3, c.top + c.height * 0.2], [c.left + c.width * 0.7, c.top + c.height * 0.8], [c.left + c.width / 2, c.top + c.height * 0.25]];
        return points.filter(([x, y]) => document.elementFromPoint(x, y)?.tagName !== 'CANVAS').length;
    }, A.id);
    expect(covered, 'no layer dims the image').toBe(0);
    const caps = await watch(win, [A.id], 1000);
    expect(caps.some(k => describe(k.tiles[A.id]).startsWith(`camera ${A.number} frame`)), 'the image of A shows during the search').toBe(true);
    await page.evaluate(() => window.preview.togglePause());
    await expect(cell(page, A.id).getByTestId('camera-tile-paused'), 'the pause is on').toBeVisible();
    await expect(box, 'the box stays while the display pauses').toHaveText('Auto setting exposure...');
    expect(await box.evaluate(e => {
        const r = e.getBoundingClientRect();
        (e as HTMLElement).style.pointerEvents = 'auto';   // elementFromPoint skips an element with no pointer events
        const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        (e as HTMLElement).style.pointerEvents = '';
        return e.contains(top);
    }), 'the box is over the pause icon').toBe(true);
    expect(await overlayState(), 'no "Paused" and no state text during the search').toBe('');
    await page.evaluate(() => window.preview.togglePause());
    await server.command({cmd: 'set_state', camera: A.id, state: 'checking'});
    await expect(box, 'the box goes when the search ends').toHaveCount(0);
});

test('T-PRV-60 a failed camera: a red error box in the middle with its reason, Retry and Close', async ({preview}) => {
    const {server, page} = await openTwo(preview);
    await page.evaluate(() => window.preview.captureApplies());
    await server.command({cmd: 'set_state', camera: B.id, state: 'failed', failure: {stage: 'open', reason: 'the camera did not answer'}});
    const box = cell(page, B.id).locator('.camera-tile-error');
    await expect(box).toHaveAttribute('role', 'alert');
    const lines = (l: Locator) => l.evaluate(e => (e as HTMLElement).innerText);
    await expect.poll(() => lines(box.locator(':scope > p')), {message: 'the title line, then the reason'}).toBe('Failed open\nthe camera did not answer.');
    await expect(cell(page, A.id).locator('.camera-tile-error'), 'only the failed camera').toHaveCount(0);
    const b = await boxIn(box, cell(page, B.id));
    expect(Math.abs(b.x + b.width / 2 - b.tileWidth / 2), 'in the middle across').toBeLessThanOrEqual(b.tileWidth * 0.05);
    expect(Math.abs(b.y + b.height / 2 - b.tileHeight / 2), 'in the middle down').toBeLessThanOrEqual(b.tileHeight * 0.05);
    const [r, g, bl] = (await box.evaluate(e => getComputedStyle(e).backgroundColor)).match(/\d+/g)!.map(Number);
    expect(r - Math.max(g, bl), `a red box (${r}, ${g}, ${bl})`).toBeGreaterThan(60);
    await page.screenshot({path: process.env.UIPREV_SHOTS ? `${process.env.UIPREV_SHOTS}/item2_failed_box.png` : test.info().outputPath('failed.png')});

    const retry = box.getByRole('button', {name: `Retry ${label(B)}`});
    await retry.click();
    await expect.poll(() => page.evaluate(() => window.preview.applies.length), {message: 'Retry sends one apply request'}).toBe(1);
    const [apply] = await page.evaluate(() => window.preview.applies);
    expect(Object.keys(apply.camera_configs), 'the "Update Cameras" request for that one camera').toEqual([B.id]);
    expect(apply.camera_configs[B.id].use_this_camera).toBe(true);
    expect(apply.retry_camera_ids).toEqual([B.id]);
    // the retried camera waits for the live state (no box), and the next live state fails it again
    await server.command({cmd: 'set_state', camera: B.id, state: 'failed', failure: {stage: 'open', reason: 'no answer again'}});
    await expect.poll(() => lines(box.locator(':scope > p'))).toBe('Failed open\nno answer again.');

    // no failure object: one capital word (the review of round 3)
    await server.command({cmd: 'set_state', camera: B.id, state: 'failed', failure: null});
    await expect.poll(() => lines(box.locator(':scope > p')), {message: 'a failed camera with no failure object'}).toBe('Failed');
    await server.command({cmd: 'set_state', camera: B.id, state: 'dead', failure: null});
    await expect.poll(() => lines(box.locator(':scope > p')), {message: 'a dead camera with no failure object'}).toBe('Dead');

    await box.getByRole('button', {name: `Close ${label(B)}`}).click();
    await expect.poll(() => page.evaluate(id => window.preview.selection().find(c => c.id === id), B.id), {message: 'Close unticks B'})
        .toEqual({id: B.id, selected: false, pending: true});
    expect((await page.evaluate(id => window.preview.selection().find(c => c.id === id), A.id))?.selected, 'A stays ticked').toBe(true);
});

test('T-PRV-61 each tile has an X at the top left in each state; it shows as the settings button does; it unticks its camera, also from the keyboard', async ({preview}) => {
    const {server, page} = await openTwo(preview);
    const xOf = (c: typeof A) => cell(page, c.id).locator('button.camera-tile-close');
    const settingsOf = (c: typeof A) => cell(page, c.id).locator('button.camera-settings-toggle');
    /** The opacity that shows: the product of the opacities of the button and its parents. */
    const shown = (b: Locator) => b.evaluate(e => {
        let o = 1;
        for (let n: Element | null = e; n; n = n.parentElement) o *= Number(getComputedStyle(n).opacity);
        return o;
    });
    // the pointer parks on the other tile: surely off this tile at each window size
    const parkOn = (c: typeof A) => cell(page, c.id).hover();
    // the X and the settings button are in the one hover header, so they have the same rule and the same transition
    expect(await xOf(A).evaluate(e => e.closest('.camera-cell-overlay') !== null
        && e.closest('.camera-cell-overlay') === e.closest('[data-tile]')!.querySelector('.camera-settings-toggle')!.closest('.camera-cell-overlay')),
        'the X is in the header of the settings button').toBe(true);
    expect(await page.evaluate(() => matchMedia('(hover: hover)').matches), 'a pointer that can hover: the hover rule applies').toBe(true);
    for (const state of ['ready', 'checking', 'too_slow', 'adjusting', 'starting', 'failed']) {
        await server.command({cmd: 'set_state', camera: A.id, state});
        if (state === 'starting') await server.command({cmd: 'stop_writer', camera: A.id});
        const x = xOf(A);
        await expect(x, `the X of A in ${state}`).toHaveCount(1);
        await expect(x).toHaveAccessibleName(`Close ${label(A)}`);
        const b = await boxIn(x, cell(page, A.id));
        expect(b.x <= 8 && b.y <= 8, `the X is at the top left in ${state} (${b.x}, ${b.y})`).toBe(true);
        await parkOn(B);
        await expect.poll(() => shown(x), {message: `no hover in ${state}: the X does not show`}).toBe(0);
        expect(await shown(settingsOf(A)), 'nor the settings button').toBe(0);
        await cell(page, A.id).hover({position: {x: 60, y: 60}});
        await expect.poll(() => shown(x), {message: `a hover over the tile in ${state}: the X shows`}).toBe(1);
        expect(await shown(settingsOf(A)), 'and the settings button').toBe(1);
        const hit = await x.evaluate(e => {
            const r = e.getBoundingClientRect();
            const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return !!top && e.contains(top);
        });
        expect(hit, `the X is the top element at its centre in ${state}`).toBe(true);
    }
    await page.screenshot({path: process.env.UIPREV_SHOTS ? `${process.env.UIPREV_SHOTS}/item3_close_x.png` : test.info().outputPath('x.png')});
    // the keyboard: focus shows the X with no hover, and Enter unticks
    await parkOn(A);
    await page.keyboard.press('Shift');   // a key first: the focus that follows is a keyboard focus (:focus-visible)
    await xOf(B).focus();
    await expect.poll(() => shown(xOf(B)), {message: 'keyboard focus shows the X'}).toBe(1);
    await page.keyboard.press('Enter');
    await expect.poll(() => page.evaluate(id => window.preview.selection().find(c => c.id === id), B.id), {message: 'Enter on the X unticks B'})
        .toEqual({id: B.id, selected: false, pending: true});
    // a click on the X of A (failed): it unticks A as well
    await xOf(A).click();
    await expect.poll(() => page.evaluate(id => window.preview.selection().find(c => c.id === id)?.selected, A.id)).toBe(false);
});

test('T-PRV-62 the X is built as the settings button of the tile: the same component, size, icon size and look', async ({preview}) => {
    const {page} = await openTwo(preview);
    const tile = cell(page, A.id);
    const [x, settings] = [tile.locator('button.camera-tile-close'), tile.locator('button.camera-settings-toggle')];
    const look = (b: Locator) => b.evaluate(e => {
        const [s, icon] = [getComputedStyle(e), e.querySelector('.icon')!];
        const i = getComputedStyle(icon);
        const [r, ir] = [e.getBoundingClientRect(), icon.getBoundingClientRect()];
        return {classes: [...e.classList].filter(c => !['camera-tile-close', 'camera-settings-toggle'].includes(c)).sort(),
            size: [r.width, r.height], radius: s.borderRadius, background: s.backgroundColor, padding: s.padding,
            icon: [ir.width, ir.height], iconClasses: [...icon.classList].filter(c => !c.endsWith('-icon')).sort(),
            iconFit: i.backgroundSize, filter: i.filter, mask: i.maskImage === 'none' ? 'none' : 'mask'};
    });
    const xLook = await look(x);
    expect(xLook, 'the X has the classes and the look of the settings button').toEqual(await look(settings));
    expect([xLook.size, xLook.icon, xLook.mask], 'a 28 px button with a 20 px icon drawn as a mask (icons.css)').toEqual([[28, 28], [20, 20], 'mask']);
    await expect(x.locator('.icon'), 'the close icon').toHaveClass(/\bclose-icon\b/);
    const hoverBackground = async (b: Locator) => (await b.hover(), b.evaluate(e => getComputedStyle(e).backgroundColor));
    expect(await hoverBackground(x), 'the hover shade of the settings button').toBe(await hoverBackground(settings));
    await page.mouse.move(0, 0);
    await page.screenshot({path: process.env.UIPREV_SHOTS ? `${process.env.UIPREV_SHOTS}/item5_x_as_settings.png` : test.info().outputPath('x-look.png')});
});

test('T-PRV-64 the tile texts take the UI face of freemocap-ui; the error box has white text, 18 px lines, a blank line before the hint and the buttons', async ({preview}) => {
    const {server, page} = await openTwo(preview);
    const sans = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--font-sans').trim());
    expect(sans, 'the font variable of freemocap-ui').toBe(`'Inter Variable', sans-serif`);
    const style = (l: Locator) => l.evaluate(e => {
        const s = getComputedStyle(e);
        return {family: s.fontFamily, size: s.fontSize, weight: s.fontWeight, color: s.color, lineHeight: s.lineHeight};
    });
    const ui = {family: '"Inter Variable", sans-serif', size: '12px', weight: '500', color: 'rgb(255, 255, 255)'};
    await server.command({cmd: 'set_state', camera: A.id, state: 'adjusting'});
    const search = cell(page, A.id).locator('.camera-tile-search');
    await expect(search).toBeVisible();
    expect(await style(search), 'the search box: the UI text of freemocap-ui, white').toMatchObject(ui);
    expect(await search.evaluate(e => getComputedStyle(e).backgroundColor)).toBe('rgba(0, 0, 0, 0.75)');
    await expect.poll(() => page.evaluate(() => [...document.fonts].some(f => f.family === 'Inter Variable' && f.status === 'loaded')),
        {message: 'the bundled face is loaded'}).toBe(true);
    const canvas = await page.evaluate(id => {
        const c = document.querySelector<HTMLCanvasElement>(`canvas[data-camera-id="${id}"]`)!;
        const ctx = c.getContext('2d')!;
        return {font: ctx.font, dpr: devicePixelRatio, digits: [...'0123456789'].map(d => ctx.measureText(d).width)};
    }, A.id);
    expect(canvas.font, 'the canvas text: the same face and weight').toBe(`500 ${12 * canvas.dpr}px "Inter Variable", sans-serif`);
    expect(new Set(canvas.digits).size, `tabular digits: one width (${canvas.digits.join(', ')})`).toBe(1);

    // a rate-low failure with its two rates (windows-capture.md 12): the box of the owner of 2026-12-08
    await server.command({cmd: 'set_state', camera: B.id, state: 'failed', failure: {stage: 'rate check', code: 'rate-low',
        reason: 'the camera gives 25.86 fps, below 30.00 fps', declared_fps: 30.0, measured_fps: 25.86}});
    const box = cell(page, B.id).locator('.camera-tile-error');
    const [facts, hint] = [box.locator(':scope > p').first(), box.locator(':scope > p').nth(1)];
    await expect.poll(() => facts.evaluate(e => (e as HTMLElement).innerText), {message: 'the title line and the two facts'})
        .toBe('Failed rate check\nDeclared: 30.00 fps\nMeasured: 25.86 fps');
    await expect(hint).toHaveText('Adding more light may help, else this camera may not support 30 fps.');
    await expect(box.locator(':scope > p'), 'two text blocks').toHaveCount(2);
    expect(await style(facts), 'white UI text, 18 px lines').toEqual({...ui, lineHeight: '18px'});
    const [f, h, buttons] = [await facts.boundingBox(), await hint.boundingBox(), await box.locator('.camera-tile-error-buttons').boundingBox()];
    expect(f!.height, 'three lines with no blank line between them').toBeLessThanOrEqual(3 * 18 + 1);
    expect(h!.y - (f!.y + f!.height), 'one blank line before the hint').toBeGreaterThanOrEqual(18);
    expect(buttons!.y - (h!.y + h!.height), 'the buttons below the hint, a blank line apart').toBeGreaterThanOrEqual(18);
    // a short tile: the box keeps 4 px from the top and the bottom edges and scrolls, so Close stays reachable
    const tileB = cell(page, B.id);
    await tileB.evaluate(e => { e.style.height = '120px'; });
    const short = await boxIn(box, tileB);
    expect(short.y >= 4 - 0.5 && short.y + short.height <= short.tileHeight - 4 + 0.5, `the box inside the short tile (${short.y}, ${short.height})`).toBe(true);
    const close = box.getByRole('button', {name: `Close ${label(B)}`});
    await close.scrollIntoViewIfNeeded();
    expect(await close.evaluate(e => {
        const r = e.getBoundingClientRect();
        const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return !!top && e.contains(top);
    }), 'Close can be reached in the short tile').toBe(true);
    await tileB.evaluate(e => { e.style.height = '100%'; });
    for (const button of await box.getByRole('button').all()) {
        await expect(button, 'a secondary button sm').toHaveClass(/\bbutton\b.*\bsm\b.*\bsecondary\b/);
        expect(await style(button.locator('p')), 'its text: text md').toMatchObject({size: '12px', weight: '500'});
    }
    await page.screenshot({path: process.env.UIPREV_SHOTS ? `${process.env.UIPREV_SHOTS}/item6_text_styles.png` : test.info().outputPath('text-styles.png')});
});

test('T-PRV-67 the pause of the display: no dimming, the pause icon, "Paused" at the state place; a problem state keeps its text', async ({preview}) => {
    const {server, page} = await openTwo(preview);
    const overlayState = (id: string) => page.evaluate(i => window.preview.overlay(i)?.state ?? null, id);
    await server.command({cmd: 'set_state', camera: A.id, state: 'ready'});
    await server.command({cmd: 'set_state', camera: B.id, state: 'too_slow'});
    await expect.poll(() => overlayState(A.id), {message: 'a ready camera shows no state label'}).toBe('');
    await expect.poll(() => overlayState(B.id)).toBe('Too slow');
    await page.evaluate(() => window.preview.togglePause());
    await expect.poll(() => overlayState(A.id), {message: '"Paused" in the state place'}).toBe('Paused');
    expect(await overlayState(B.id), 'the problem state wins').toBe('Too slow');
    for (const c of [A, B]) {
        const icon = cell(page, c.id).getByTestId('camera-tile-paused');
        await expect(icon, `the pause icon of ${c.name}`).toBeVisible();
        await expect(icon).toHaveClass(/\bpause-icon\b/);
        const b = await boxIn(icon, cell(page, c.id));
        expect([b.width, b.height], 'a 40 px icon').toEqual([40, 40]);
        expect(Math.abs(b.x + 20 - b.tileWidth / 2) <= 2 && Math.abs(b.y + 20 - b.tileHeight / 2) <= 2, 'in the middle').toBe(true);
    }
    // no layer over the image: the canvas is the top element away from the icon
    const covered = await page.evaluate(id => {
        const c = document.querySelector<HTMLCanvasElement>(`canvas[data-camera-id="${id}"]`)!.getBoundingClientRect();
        const points = [[c.left + c.width * 0.3, c.top + c.height * 0.3], [c.left + c.width * 0.7, c.top + c.height * 0.7]];
        return points.filter(([x, y]) => document.elementFromPoint(x, y)?.tagName !== 'CANVAS').length;
    }, A.id);
    expect(covered, 'no layer dims the image').toBe(0);
    await expect(page.getByText('PAUSED', {exact: true}), 'the old PAUSED box is gone').toHaveCount(0);
    await page.screenshot({path: process.env.UIPREV_SHOTS ? `${process.env.UIPREV_SHOTS}/item7_paused.png` : test.info().outputPath('paused.png')});
    await page.evaluate(() => window.preview.togglePause());
    await expect.poll(() => overlayState(A.id), {message: 'no label again after the pause'}).toBe('');
    await expect(cell(page, A.id).getByTestId('camera-tile-paused')).toHaveCount(0);
});
