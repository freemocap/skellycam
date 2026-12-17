// ui-browser tests of the camera list: T-REQ-101 (the 30/60 fps selector, specs/camera-requests.md 2.8), T-REQ-160
// (60 fps disabled since 2026-12-08, 2.5), T-REQ-102 (the classes of the row, 3.6) and the camera texts of the
// package (specs/shared-packages.md 8.1). The harness page `camera-list` mounts the real CameraConfigSidebarPanel
// in the sidebar of the app with fake cameras in the store, and no server. Each window size is set with
// setViewportSize, so the test does not depend on the size of the screen.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';
import type {StartOptions} from '../harness/camera-list/page.tsx';

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-camera-list-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'camera-list');
        app = launched.app;
        await runLogged('camera-list', launched.page, run);
    } finally {
        await app?.close();
        rmSync(root, {recursive: true, force: true});
    }
}

const start = (page: Page, options: StartOptions) => page.evaluate(o => window['camera-list'].start(o), options);

interface Box {
    what: string;
    left: number;
    top: number;
    right: number;
    bottom: number;
}

/** The selector, the items it must not cover, the sidebar panel, and the item at the centre of each option. */
const geometry = (page: Page) => page.evaluate(() => {
    const box = (e: Element, what: string) => {
        const b = e.getBoundingClientRect();
        return {what, left: b.left, top: b.top, right: b.right, bottom: b.bottom};
    };
    const text = (e: Element) => (e.textContent ?? '').replace(/\s+/g, ' ').trim().slice(0, 40);
    const header = document.querySelector('.camera-group-header')!;
    const selector = header.querySelector('[role="group"]')!;
    const others = [
        ...[...header.querySelectorAll(':scope > p, :scope > span')].filter(e => !e.contains(selector)),
        ...header.querySelectorAll('.button-group > *'),
        ...document.querySelectorAll('.camera-config-sidebar-panel > p'),
        ...document.querySelectorAll('.camera-item-row'),
    ].filter(e => e.getBoundingClientRect().width > 0).map(e => box(e, text(e)));
    const options = [...selector.querySelectorAll('button')].map(b => {
        const r = b.getBoundingClientRect();
        const hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
        // a disabled option takes no pointer events (`.disabled` of components.css): the hit is then the selector
        const hitIsOption = !!hit && (hit.closest('button') === b || (b.disabled && hit === selector));
        return {label: text(b), hitIsOption, hit: hit ? `${hit.tagName}.${hit.className}`.slice(0, 60) : 'nothing'};
    });
    return {selector: box(selector, 'selector'), panel: box(document.querySelector('.camera-config-sidebar-panel')!, 'panel'), others, options};
});

const overlap = (a: Box, b: Box) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5;

test('T-REQ-101 the 30/60 fps selector covers no other item and stays inside the sidebar at each window size', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        const faults: string[] = [];
        for (const can60 of [false, true]) {
            await start(page, {cameras: 4, can60});
            for (const width of [560, 800, 1280, 1600]) {
                for (const height of [500, 900]) {
                    await page.setViewportSize({width, height});
                    await page.waitForTimeout(100);
                    const g = await geometry(page);
                    const at = `${width}x${height}, ${can60 ? 'cameras with 60 fps' : 'cameras without 60 fps'}`;
                    const reasonShown = g.others.some(o => o.what.includes('has no 60 fps'));
                    // since 2026-12-08 the UI offers no 60 fps and shows no reason text (camera-requests.md 2.5)
                    expect(reasonShown, `${at}: no reason text`).toBe(false);
                    for (const o of g.others) if (overlap(g.selector, o)) faults.push(`${at}: the selector covers "${o.what}"`);
                    const s = g.selector, p = g.panel;
                    if (s.left < p.left - 0.5 || s.right > p.right + 0.5 || s.top < p.top - 0.5 || s.bottom > p.bottom + 0.5) {
                        faults.push(`${at}: the selector (${Math.round(s.left)}..${Math.round(s.right)}) is not inside the sidebar panel (${Math.round(p.left)}..${Math.round(p.right)})`);
                    }
                    for (const o of g.options) if (!o.hitIsOption) faults.push(`${at}: the centre of "${o.label}" hits ${o.hit}`);
                }
            }
        }
        expect(faults, 'the faults of the selector').toEqual([]);
    });
});

test('T-REQ-160 the 60 fps option is disabled for each camera set; 30 fps is the choice; no reason text', async () => {
    await withPage(async page => {
        for (const can60 of [true, false]) {
            // a saved config at 60 fps: the store loads it at 30 fps, the rate that the next request sends
            await start(page, {cameras: 4, can60, framerate: 60});
            expect(await page.evaluate(() => window['camera-list'].desiredRates()), 'a stored 60 ends at 30').toEqual([30, 30, 30, 30]);
            const selector = page.locator('.camera-group-header [role="group"]');
            const [thirty, sixty] = [selector.getByRole('button', {name: '30 fps'}), selector.getByRole('button', {name: '60 fps'})];
            const at = can60 ? 'each camera has a 60 fps mode' : 'no camera has a 60 fps mode';
            await expect(sixty, `${at}: 60 fps is disabled`).toBeDisabled();
            await expect(thirty, `${at}: 30 fps is the choice`).toHaveClass(/\bactive\b/);
            await sixty.dispatchEvent('click');
            await expect(thirty, `${at}: a click on 60 fps leaves 30 fps`).toHaveClass(/\bactive\b/);
            const texts = await page.evaluate(() => [
                ...[...document.querySelectorAll('.camera-config-sidebar-panel p')].map(p => p.textContent ?? ''),
                ...[...document.querySelectorAll('.camera-group-header [title]')].map(e => e.getAttribute('title') ?? ''),
            ]);
            expect(texts.filter(t => /60 fps mode|59\.94/.test(t)), `${at}: no reason text and no tooltip about 60 fps`).toEqual([]);
            expect(await selector.getAttribute('aria-describedby'), `${at}: the selector has no description`).toBeNull();
        }
    });
});

/** The WCAG relative luminance of a CSS rgb() or rgba() colour (alpha ignored: each colour here is opaque). */
function luminance(css: string): number {
    const m = /rgba?\((\d+), (\d+), (\d+)/.exec(css);
    if (!m) throw new Error(`not an rgb colour: ${css}`);
    const [r, g, b] = [m[1], m[2], m[3]].map(v => {
        const c = Number(v) / 255;
        return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

const contrast = (a: string, b: string) => {
    const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p);
    return (x + 0.05) / (y + 0.05);
};

/** The texts of each row: the number, the name and the chips, with their size and colour. */
const rowStyles = (page: Page) => page.evaluate(() => {
    const style = (e: Element) => {
        const c = getComputedStyle(e);
        return {text: (e.textContent ?? '').trim(), size: parseFloat(c.fontSize), color: c.color};
    };
    const probe = document.createElement('span');
    probe.style.color = 'var(--color-warning)';
    document.body.appendChild(probe);
    const warning = getComputedStyle(probe).color;
    probe.remove();
    const rows = [...document.querySelectorAll('.camera-item-row')].map(row => {
        const [number, name] = [...row.querySelectorAll('.camera-settings-button > div:first-child p')].map(style);
        return {
            number, name,
            chips: [...row.querySelectorAll('.camera-config-chip')].map(style),
            background: getComputedStyle(row).backgroundColor,
            strip: getComputedStyle(row.querySelector('.camera-settings-row')!).backgroundColor,
        };
    });
    return {rows, warning};
});

test('T-REQ-102 the camera name is the most prominent text of the row; the number and the chips are quieter and readable', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.setViewportSize({width: 1280, height: 800});
        await start(page, {cameras: 4, can60: false});
        await page.evaluate(() => window['camera-list'].addLight('cam1'));
        await expect(page.locator('.camera-message', {hasText: 'Add light'})).toHaveCount(1);   // plain text in the message slot (ADR-8Y9N)
        await page.mouse.move(1270, 790);   // no row is hovered
        const {rows, warning} = await rowStyles(page);
        expect(rows.length, 'four rows').toBe(4);

        // Dom, 2026-12-17 (ADR-8Y9N): a hover highlights only the button under the pointer, not the whole row
        const group = page.locator('.camera-item-row .camera-settings-button').first();
        await group.locator('.camera-row-name').hover();
        await page.waitForTimeout(400);   // the background transition (--speed-1)
        expect(await group.evaluate(e => getComputedStyle(e).backgroundColor), 'no highlight of the row').toBe('rgba(0, 0, 0, 0)');
        const gear = page.locator('.camera-item-row .camera-row-gear').first();
        await gear.hover();
        await page.waitForTimeout(400);
        const hover = await gear.evaluate(e => getComputedStyle(e).backgroundColor);
        expect(hover, 'the gear under the pointer has its own opaque highlight').toMatch(/^rgb\(/);
        expect(await group.evaluate(e => getComputedStyle(e).backgroundColor), 'still no highlight of the row').toBe('rgba(0, 0, 0, 0)');

        const faults: string[] = [];
        for (const row of rows) {
            const at = `row "${row.number.text} ${row.name.text}"`;
            const quiet = [row.number, ...row.chips];
            expect(row.chips.length, `${at}: the row has chips`).toBeGreaterThan(2);
            for (const t of quiet) {   // the warning chips do not change (Q1038)
                if (!(row.name.size > t.size)) faults.push(`${at}: the name (${row.name.size} px) is not larger than "${t.text}" (${t.size} px)`);
            }
            for (const t of quiet) {
                if (!(luminance(row.name.color) > luminance(t.color))) faults.push(`${at}: the name (${row.name.color}) is not brighter than "${t.text}" (${t.color})`);
            }
            for (const t of quiet) {
                for (const [bg, where] of [[row.background, 'the row'], [hover, 'the hover background'], [row.strip, 'the settings strip']]) {
                    const ratio = contrast(t.color, bg);
                    if (ratio < 4.5) faults.push(`${at}: "${t.text}" has a contrast of ${ratio.toFixed(2)}:1 against ${where}`);
                }
            }
        }
        expect(faults, 'the faults of the row styles').toEqual([]);
        // A problem message is plain text in the warning colour, not in a box (ADR-8Y9N, Dom 2026-12-17).
        const message = await page.locator('.camera-message', {hasText: 'Add light'}).evaluate(e => ({color: getComputedStyle(e).color, border: getComputedStyle(e).borderTopWidth}));
        expect(message.color, 'a problem is orange').toBe(warning);
        expect(message.border, 'the message has no box').toBe('0px');
    });
});

test('T-REQ-234 (ADR-8Y9N): a message of a camera or of the list comes and goes and no row moves; a thin line is between two rows; the settings are a shaded strip of plain values and the link chip keeps its box', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.setViewportSize({width: 1280, height: 800});
        await start(page, {cameras: 2, can60: false});
        const rows = page.locator('.camera-item-row');
        // the top and the bottom of each row, and the top of each checkbox
        const places = () => rows.evaluateAll(all => all.flatMap(row => {
            const b = row.getBoundingClientRect();
            return [b.top, b.bottom, row.querySelector('input[type="checkbox"]')!.getBoundingClientRect().top];
        }));
        await page.evaluate(() => window['camera-list'].liveStatus({}));
        const before = await places();
        await page.evaluate(() => window['camera-list'].addLight('cam1'));
        await expect(page.locator('.camera-message', {hasText: 'Add light'})).toHaveCount(1);
        expect(await places(), 'a message of a camera moves no row').toEqual(before);
        // a focus warning and a tick and untick share the one line (Dom, 2026-12-17: rows bounced at a tick)
        await page.evaluate(() => window['camera-list'].liveStatus({cam0: {warnings: [{kind: 'control_change_failed', control: 'focus', camera_ids: ['cam0'], text: 'x'}]}}));
        await expect(rows.nth(0).locator('.camera-message', {hasText: 'Focus not set'})).toHaveCount(1);
        expect(await places(), 'a focus warning moves no row').toEqual(before);
        await page.evaluate(() => window['camera-list'].liveStatus({}));
        await page.evaluate(() => window['camera-list'].holdApplies());   // the ticks wait, so "Opening…" and "Closing…" show
        for (const i of [1, 1, 0, 0]) {
            await rows.nth(i).locator('input[type="checkbox"]').click();
            await page.waitForTimeout(100);
            expect(await places(), 'a tick or an untick moves no row').toEqual(before);
        }
        await page.evaluate(() => window['camera-list'].addLight('cam1'));
        // a search: the list shows "Setting exposure…" at its top and in the row, both in the same gray
        await page.evaluate(() => window['camera-list'].liveStatus({cam0: {state: 'adjusting'}}));
        const texts = page.locator('.camera-list-message p, p.camera-message', {hasText: 'Setting exposure…'});
        await expect(texts).toHaveCount(2);
        expect(await places(), 'a message of the list moves no row').toEqual(before);
        const colors = await texts.evaluateAll(all => all.map(p => getComputedStyle(p).color));
        expect(colors[0], 'the two texts have one colour').toBe(colors[1]);
        expect(colors[0], 'no text is orange').not.toBe((await rowStyles(page)).warning);

        const style = (e: Element) => { const c = getComputedStyle(e); return {border: c.borderTopWidth, background: c.backgroundColor}; };
        expect((await rows.nth(0).evaluate(style)).border, 'no line above the first row').toBe('0px');
        expect((await rows.nth(1).evaluate(style)).border, 'a thin line between two rows').toBe('1px');
        const row = await rows.nth(0).evaluate(style), strip = await rows.nth(0).locator('.camera-settings-row').evaluate(style);
        expect(strip.background, 'the settings strip has its own shade').not.toBe(row.background);
        expect((await rows.nth(0).locator('.camera-config-chip').first().evaluate(style)).border, 'a setting has no box').toBe('0px');
        expect((await rows.nth(0).locator('.info-chip').evaluate(style)).border, 'the link chip keeps its box').toBe('1px');

        // a failed camera: its failure is the one message, in the line of the message, directly below the settings
        await page.evaluate(() => window['camera-list'].group(['cam0', 'cam1'], {failed: ['cam0']}));
        await expect(rows.nth(0).locator('.camera-message [role="alert"]')).toHaveCount(1);
        const gap = await rows.nth(0).evaluate(r => r.querySelector('[role="alert"]')!.getBoundingClientRect().top - r.querySelector('.camera-settings-row')!.getBoundingClientRect().bottom);
        expect(gap, 'the failure line is directly below the settings').toBeLessThan(8);
    });
});

test('the camera texts come from the namespace cameras: a language shows its own texts and English for the others, and the app reads settingExposure there (shared-packages.md 8.1)', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await start(page, {cameras: 0, can60: false});
        await page.evaluate(() => window['camera-list'].language('es'));
        await expect(page.getByText('No se detectaron cámaras'), 'a text that es translates').toBeVisible();
        await expect(page.getByText('0 Cameras'), 'a text that es does not translate').toBeVisible();
        await expect(page.getByRole('button', {name: 'Connect Cameras'})).toBeVisible();
    });
    await withPage(async page => {
        await start(page, {cameras: 2, can60: false});
        await page.evaluate(() => window['camera-list'].collapsedToolbar());
        await page.evaluate(() => window['camera-list'].liveStatus({cam1: {state: 'adjusting'}}));
        await expect(page.locator('#collapsed-toolbar').getByText('Setting exposure…'), 'LeftSidePanelContent.tsx').toBeAttached();
    });
});
