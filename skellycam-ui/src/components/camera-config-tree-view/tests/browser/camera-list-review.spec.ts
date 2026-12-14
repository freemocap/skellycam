// ui-browser tests of the second UI review (specs/camera-requests.md 1.8, ADR-H6MG): T-REQ-105 (the header buttons
// inside the sidebar and right-justified; the auto-set exposure icon), T-REQ-107 (the tooltips of the camera list in
// the one layer, inside the window), T-REQ-108 (the drop-downs of the settings box), T-REQ-109 (the settings
// button) and T-REQ-157 (the bundled font: no request to a font host). The harness page `camera-list` with fake
// cameras in the store and no server.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Locator, Page} from '@playwright/test';
import {existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {HARNESS_MAIN, launch, runLogged} from '../../../../player/tests/browser/harness.ts';
import {walkTooltips} from '../../../ui-components/tests/harness/tooltip-walk.ts';

const AUTO_NAME = 'Auto-set exposure (all cameras)';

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

/** Four fake cameras; `openIds` are in a group and `ready`, except `failed`. A ticked failed camera shows "Update Cameras" (Q1052). */
async function seed(page: Page, openIds: string[], failed: string[] = []): Promise<void> {
    await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
    await page.evaluate(([ids, bad]) => window['camera-list'].group(ids, {failed: bad}), [openIds, failed]);
    await page.waitForTimeout(100);
}

test('T-REQ-105 the header buttons stay inside the sidebar and right-justified; the auto-set exposure button is an icon', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        const faults: string[] = [];
        for (const failed of [['cam3'], []]) {
            await seed(page, ['cam0', 'cam1', 'cam2', 'cam3'], failed);
            for (const width of [560, 800, 1280, 1600]) {
                await page.setViewportSize({width, height: 900});
                await page.waitForTimeout(150);
                const g = await page.evaluate(name => {
                    const panel = document.querySelector('.camera-config-sidebar-panel')!.getBoundingClientRect();
                    const header = document.querySelector('.camera-group-header')!;
                    const hs = getComputedStyle(header);
                    const innerRight = header.getBoundingClientRect().right - parseFloat(hs.paddingRight) - parseFloat(hs.borderRightWidth);
                    const buttons = [...document.querySelectorAll('.button-group > *')].map(e => {
                        const b = e.getBoundingClientRect();
                        const hit = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2);
                        const button = e.matches('button') ? e : e.querySelector('button');
                        return {
                            name: button?.getAttribute('aria-label') || (e as HTMLElement).innerText.trim() || e.className,
                            left: b.left, right: b.right, top: b.top, bottom: b.bottom, hit: !!hit && e.contains(hit),
                        };
                    });
                    const auto = [...document.querySelectorAll<HTMLElement>('.button-group button')].find(b => b.getAttribute('aria-label') === name);
                    return {
                        panel: {left: panel.left, right: panel.right, top: panel.top, bottom: panel.bottom}, innerRight, buttons,
                        auto: auto ? {text: auto.innerText.trim(), icon: !!auto.querySelector('.autoexposure-icon, .loader-icon')} : null,
                    };
                }, AUTO_NAME);
                const at = `${width} px, ${failed.length ? 'with' : 'no'} Update Cameras`;
                const p = g.panel;
                for (const b of g.buttons) {
                    if (b.left < p.left - 0.5 || b.right > p.right + 0.5 || b.top < p.top - 0.5 || b.bottom > p.bottom + 0.5) {
                        faults.push(`${at}: "${b.name}" (${b.left.toFixed(0)} to ${b.right.toFixed(0)}) is outside the sidebar (${p.left.toFixed(0)} to ${p.right.toFixed(0)})`);
                    }
                    if (!b.hit) faults.push(`${at}: "${b.name}" is covered at its centre`);
                }
                const lastRight = Math.max(...g.buttons.map(b => b.right));
                if (Math.abs(g.innerRight - lastRight) > 8) faults.push(`${at}: the last button ends at ${lastRight.toFixed(0)}, the header at ${g.innerRight.toFixed(0)}: not right-justified`);
                if (!g.auto) faults.push(`${at}: no button named "${AUTO_NAME}"`);
                else {
                    if (g.auto.text) faults.push(`${at}: the auto-set exposure button shows the text "${g.auto.text}"`);
                    if (!g.auto.icon) faults.push(`${at}: the auto-set exposure button has no icon autoexposure-icon`);
                }
                expect(failed.length ? g.buttons.length === 5 : g.buttons.length === 4, `${at}: the header buttons ${g.buttons.map(b => b.name).join(', ')}`).toBe(true);
            }
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

test('T-REQ-107 each tooltip of the camera list shows in the layer, inside the window, at a hover and at a focus', async () => {
    test.setTimeout(180_000);
    await withPage(async page => {
        const faults: string[] = [];
        await seed(page, ['cam0', 'cam1', 'cam2', 'cam3'], ['cam3']);
        for (const width of [560, 800, 1280]) {
            await page.setViewportSize({width, height: 900});
            await page.waitForTimeout(150);
            const r = await walkTooltips(page, `${width} px`);
            expect(r.hosts, `${width} px: the hosts with a tooltip (Detect, Update Cameras, auto-set exposure, pause, close)`).toBeGreaterThanOrEqual(5);
            faults.push(...r.faults);
        }
        expect(faults, faults.join('\n')).toEqual([]);

        // The interactive PromptTooltip near the left edge, on its left side: it moves into the window; its close works
        await page.setViewportSize({width: 800, height: 900});
        await page.evaluate(() => window['camera-list'].prompt(20));
        const prompt = page.locator('.prompt-tooltip-container');
        await expect(prompt).toBeVisible();
        await page.waitForTimeout(400);  // its reveal animation
        const b = (await prompt.boundingBox())!;
        const view = await page.evaluate(() => ({width: document.documentElement.clientWidth, height: document.documentElement.clientHeight}));
        expect(b.x >= 7.5 && b.y >= 7.5 && b.x + b.width <= view.width - 7.5 && b.y + b.height <= view.height - 7.5,
            `the prompt ${JSON.stringify(b)} is 8 px inside the window ${JSON.stringify(view)}`).toBe(true);
        await prompt.locator('.icon-button').first().click();
        await expect(prompt).toHaveCount(0);
    });
});

/** The settings button of a row (the gear), and a click on it as the user makes it (the row covers part of it). */
const gear = (page: Page, i: number): Locator => page.locator('.camera-item-row').nth(i).locator('button.icon-button');
const click = (l: Locator) => l.dispatchEvent('click');

test('T-REQ-108 the harness page waits for its web font before a test starts', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        // each FontFace of Inter is loaded, or failed with no network: none is still unloaded or loading
        const faces = await page.evaluate(() => [...document.fonts].filter(face => /inter/i.test(face.family)).map(face => face.status));
        expect(faces.filter(status => status === 'unloaded' || status === 'loading'), JSON.stringify(faces)).toEqual([]);
    });
});

const FONT_HOST = /fonts\.googleapis\.com|fonts\.gstatic\.com/;

test('T-REQ-157 the app bundles the font Inter: no built file and no request of the page names a font host', async () => {
    test.setTimeout(60_000);
    const built = path.dirname(path.dirname(HARNESS_MAIN));  // dist-player-harness, which the test run builds first
    const files = readdirSync(built, {recursive: true, encoding: 'utf8'}).map(f => path.join(built, f)).filter(f => statSync(f).isFile());
    expect(files.filter(f => FONT_HOST.test(readFileSync(f, 'latin1'))).map(f => path.relative(built, f)), 'built files that name a font host').toEqual([]);
    expect(files.filter(f => f.endsWith('.woff2')).length, 'the bundled font files').toBeGreaterThan(0);
    await withPage(async page => {
        const faces = await page.evaluate(() => [...document.fonts].filter(face => /inter/i.test(face.family)).map(face => face.status));
        expect(faces.length, 'the faces of Inter').toBeGreaterThan(0);
        expect(faces.filter(status => status !== 'loaded'), JSON.stringify(faces)).toEqual([]);
        const family = await page.evaluate(() => getComputedStyle(document.body).fontFamily);
        expect(family, 'the text uses the bundled family first').toMatch(/^"?Inter Variable"?,/);
        const requests = await page.evaluate(() => performance.getEntriesByType('resource').map(entry => entry.name));
        expect(requests.filter(url => FONT_HOST.test(url)), 'requests to a font host').toEqual([]);
    });
});

test('the app bundles the font JetBrains Mono for --font-mono, with its licence (ADR-M8NG)', async () => {
    test.setTimeout(60_000);
    const ui = path.resolve(path.dirname(HARNESS_MAIN), '../..');
    const licence = path.join(ui, 'public', 'licenses', 'JetBrainsMono-OFL.txt');
    expect(existsSync(licence), 'the licence file that each build copies').toBe(true);
    expect(readFileSync(licence, 'utf8')).toBe(readFileSync(path.join(ui, 'node_modules', '@fontsource-variable', 'jetbrains-mono', 'LICENSE'), 'utf8'));
    await withPage(async page => {
        const faces = await page.evaluate(() => [...document.fonts].filter(face => /jetbrains mono/i.test(face.family)).map(face => face.status));
        expect(faces.length, 'the faces of JetBrains Mono').toBeGreaterThan(0);
        expect(faces.filter(status => status !== 'loaded'), JSON.stringify(faces)).toEqual([]);
        const mono = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--font-mono').trim());
        expect(mono, 'the data text uses the bundled family first').toMatch(/^['"]JetBrains Mono Variable['"],/);
    });
});

test('a long recording folder shows in full in the sidebar of the default window', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        // 355 px: the inner width of the sidebar (24 %) in the default window of 1280 x 720
        await page.evaluate(() => window['camera-list'].recordingFolder('D:\\motion_capture_project\\skellycam_data\\recordings', 355));
        const folder = page.locator('#recording-folder .select-path .recording-path-preview');
        await expect(folder).toContainText('skellycam_data');
        const [content, box] = await page.locator('#recording-folder .select-path').locator('..').evaluate(e => [e.scrollWidth, e.clientWidth]);
        expect(content, 'the button "Add subfolder" stays inside the panel').toBeLessThanOrEqual(box);
        const [right, below] = await folder.evaluate(e => [e.scrollWidth - e.clientWidth, e.scrollHeight - e.clientHeight]);
        expect(right, 'px cut at the right').toBe(0);
        expect(below, 'px cut below; the face is 1 to 2 px higher than its line, with no ink there').toBeLessThanOrEqual(2);
    });
});

/** The fake answer (200) of each apply request that a selection sent: no request leaves the harness (ADR-8HHG). */
const answerApplies = (page: Page) => expect.poll(() => page.evaluate(() => {
    const list = window['camera-list'];
    for (const apply of list.applies.splice(0)) apply.release();
    return list.loading();
}), {message: 'each apply request answered'}).toBe(0);

test('T-REQ-108 the drop-downs of the settings box are as wide as their widest option', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        await seed(page, ['cam0', 'cam1', 'cam2', 'cam3']);
        await page.evaluate(() => window['camera-list'].holdApplies());
        await page.setViewportSize({width: 1280, height: 900});
        await click(gear(page, 0));
        const modal = page.locator('.camera-settings-modal');
        await expect(modal).toBeVisible();
        const faults: string[] = [];
        const count = await modal.locator('.name-dropdown-selector').count();
        expect(count, 'the drop-downs Resolution and Exposure').toBe(2);
        for (let d = 0; d < count; d++) {
            const dropdown = modal.locator('.name-dropdown-selector').nth(d);
            const trigger = dropdown.locator(':scope > button');
            await trigger.click();
            const options = await dropdown.locator('.dropdown-container button').allInnerTexts();
            await trigger.click();
            const widths: number[] = [];
            for (const option of options) {
                await trigger.click();
                const list = await dropdown.evaluate(el => {
                    const box = el.querySelector('.dropdown-container')!.getBoundingClientRect();
                    return [...el.querySelectorAll('.dropdown-container button p')].map(p => {
                        const r = p.getBoundingClientRect();
                        return {text: (p.textContent ?? '').trim(), scroll: p.scrollWidth, client: p.clientWidth,
                                inside: r.left >= box.left - 0.5 && r.right <= box.right + 0.5};
                    });
                });
                for (const o of list) {
                    if (o.scroll > o.client + 0.5) faults.push(`drop-down ${d}, list open with "${option}" next: "${o.text}" is cut (${o.scroll} > ${o.client})`);
                    if (!o.inside) faults.push(`drop-down ${d}: "${o.text}" goes outside the list`);
                }
                await dropdown.locator('.dropdown-container button', {hasText: option}).first().click();
                await answerApplies(page);
                const t = await trigger.evaluate(b => ({width: b.getBoundingClientRect().width, text: b.querySelector('p')!.clientWidth}));
                widths.push(t.width);
                const widest = Math.max(...list.map(o => o.scroll));
                if (t.text < widest - 0.5) faults.push(`drop-down ${d} with "${option}" selected: the button text area ${t.text} px is narrower than the widest option ${widest} px`);
            }
            if (Math.max(...widths) - Math.min(...widths) > 0.5) faults.push(`drop-down ${d}: the button width changes with the selection: ${widths.join(', ')}`);
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

/** The relative luminance of the first background that is not transparent, from the element up. It waits for the colour
 *  transition of each element that it reads: a shade that fades out keeps its RGB until its alpha is 0. */
const luminance = (l: Locator) => l.evaluate(async el => {
    let e: Element | null = el;
    let rgb = [0, 0, 0];
    for (; e; e = e.parentElement) {
        await Promise.allSettled(e.getAnimations().filter(a => a instanceof CSSTransition).map(a => a.finished));
        const m = /rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)/.exec(getComputedStyle(e).backgroundColor);
        if (m && (m[4] === undefined || Number(m[4]) > 0)) { rgb = [Number(m[1]), Number(m[2]), Number(m[3])]; break; }
    }
    const lin = (c: number) => { const s = c / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
});

test('T-REQ-109 the settings button keeps its icon, has the pressed shade while open, and one box is open at a time', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        await seed(page, ['cam0', 'cam1', 'cam2', 'cam3']);
        await page.setViewportSize({width: 1280, height: 900});
        const g0 = gear(page, 0), g1 = gear(page, 1);
        const icon = (l: Locator) => l.locator('.icon').getAttribute('class');
        await expect(g0).toHaveAttribute('aria-expanded', 'false');
        expect(await icon(g0)).toContain('settings-icon');
        const closed = await luminance(g0);

        await click(g0);
        await expect(page.locator('.camera-settings-modal')).toHaveCount(1);
        await expect(g0).toHaveAttribute('aria-expanded', 'true');
        expect(await icon(g0), 'the open button keeps the two sliders').toContain('settings-icon');
        expect(await icon(g0), 'no X while the box is open').not.toContain('close-icon');
        const open = await luminance(g0);
        const contrast = (Math.max(open, closed) + 0.05) / (Math.min(open, closed) + 0.05);
        expect(contrast, `the pressed shade differs from the closed one (luminance ${closed.toFixed(4)} and ${open.toFixed(4)})`).toBeGreaterThanOrEqual(1.5);

        await click(g1);
        await expect(page.locator('.camera-settings-modal'), 'one box at a time').toHaveCount(1);
        await expect(g0).toHaveAttribute('aria-expanded', 'false');
        await expect(g1).toHaveAttribute('aria-expanded', 'true');

        await click(g1);
        await expect(page.locator('.camera-settings-modal')).toHaveCount(0);
        await expect(g1).toHaveAttribute('aria-expanded', 'false');
        expect(await luminance(g1), 'the shade goes when the box closes').toBeCloseTo(closed, 4);
    });
});
