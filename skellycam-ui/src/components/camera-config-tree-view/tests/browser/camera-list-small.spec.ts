// ui-browser tests of the camera list at small window sizes and of the boxes (specs/camera-requests.md 1.8, ADR-4SXX):
// T-REQ-128 (the list scrolls inside the sidebar; the header stays), T-REQ-129 (the settings button of each row stays
// visible at the right; the chips wrap) and T-REQ-130 (the boxes "Connecting..." and "Connect Cameras" keep their close,
// Q1092). The harness page `camera-list` with fake cameras in the store and no server.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch} from '../../../../player/tests/browser/harness.ts';

// twelve rows overflow the list of the harness page at 600 px high and less
const N = 12;
const IDS = Array.from({length: N}, (_, i) => `cam${i}`);

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-camera-list-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'camera-list');
        app = launched.app;
        await run(launched.page);
    } finally {
        await app?.close();
        rmSync(root, {recursive: true, force: true});
    }
}

/** Twelve fake cameras in a group, each `ready`; camera 1 has the warning chip "Add light". `names`: the name of
 * camera i in place of its default name. */
async function seed(page: Page, names: Record<number, string> = {}): Promise<void> {
    await page.evaluate(([n, names]) => window['camera-list'].start({cameras: n, can60: true, names}), [N, names] as const);
    await page.evaluate(ids => window['camera-list'].group(ids), IDS);
    await page.evaluate(() => window['camera-list'].addLight('cam1'));
    await expect(page.locator('.camera-config-chip', {hasText: 'Add light'})).toHaveCount(1);
}

interface Box {left: number; top: number; right: number; bottom: number}

const near = (a: Box, b: Box) => Math.max(Math.abs(a.left - b.left), Math.abs(a.top - b.top), Math.abs(a.right - b.right), Math.abs(a.bottom - b.bottom)) <= 0.5;
const fmt = (b: Box) => `${Math.round(b.left)},${Math.round(b.top)}..${Math.round(b.right)},${Math.round(b.bottom)}`;

/** The header, each of its buttons with the hit test at its centre, the list, and the hit test of the checkbox and
 * the settings button of row `i`. */
const listGeometry = (page: Page, i: number) => page.evaluate(i => {
    const box = (e: Element) => { const b = e.getBoundingClientRect(); return {left: b.left, top: b.top, right: b.right, bottom: b.bottom}; };
    const hits = (e: Element) => {
        const b = e.getBoundingClientRect();
        const hit = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2);
        return !!hit && e.contains(hit);
    };
    const row = document.querySelectorAll('.camera-item-row')[i];
    const checkbox = row.querySelector('input[type="checkbox"]')!;
    const gear = row.querySelector('button.icon-button')!;
    return {
        header: box(document.querySelector('.camera-group-header')!),
        buttons: [...document.querySelectorAll('.camera-group-header .button-group > *')].map(e => ({box: box(e), hit: hits(e)})),
        list: box(document.querySelector('.camera-list-container')!),
        view: innerHeight,
        panel: box(document.querySelector('.camera-config-sidebar-panel')!),
        rows: document.querySelectorAll('.camera-item-row').length,
        checkbox: {box: box(checkbox), hit: hits(checkbox) || hits(checkbox.parentElement!)},
        gear: {box: box(gear), hit: hits(gear)},
    };
}, i);

const inside = (a: Box, b: Box) => a.left >= b.left - 0.5 && a.right <= b.right + 0.5 && a.top >= b.top - 0.5 && a.bottom <= b.bottom + 0.5;

test('T-REQ-128 the camera list scrolls inside the sidebar; the header and its buttons stay fixed', async () => {
    test.setTimeout(180_000);
    await withPage(async page => {
        await seed(page);
        const faults: string[] = [];
        for (const [width, height] of [[1280, 900], [1280, 700], [1280, 600], [1280, 500], [800, 600], [800, 500]]) {
            const at = `${width}x${height}`;
            await page.setViewportSize({width, height});
            await page.waitForTimeout(150);
            await page.mouse.move(width - 5, height - 5);
            const first = await listGeometry(page, 0);
            expect(first.rows, 'twelve rows').toBe(N);
            for (const b of first.buttons) {
                if (!inside(b.box, first.panel) || !b.hit) faults.push(`${at}: a header button (${fmt(b.box)}) is not visible and clickable`);
            }
            // each row in turn: the mouse wheel over the list until the row is in it
            for (let i = 0; i < N; i++) {
                let g = await listGeometry(page, i);
                for (let n = 0; n < 40 && !(inside(g.gear.box, g.list) && inside(g.checkbox.box, g.list)); n++) {
                    const up = g.gear.box.top < g.list.top;
                    await page.mouse.move((g.list.left + g.list.right) / 2, Math.max(g.list.top + 5, Math.min((g.list.top + g.list.bottom) / 2, height - 5)));
                    await page.mouse.wheel(0, up ? -60 : 60);
                    await page.waitForTimeout(30);
                    g = await listGeometry(page, i);
                }
                await page.mouse.move(width - 5, height - 5);
                g = await listGeometry(page, i);
                // the list itself must be inside the window, or a row "in the list" can still be below the window
                if (!inside(g.gear.box, g.list) || !inside(g.checkbox.box, g.list) || !inside(g.list, g.panel) || g.list.bottom > g.view + 0.5) {
                    faults.push(`${at}: row ${i} cannot be scrolled into view (checkbox ${fmt(g.checkbox.box)}, gear ${fmt(g.gear.box)}, list ${fmt(g.list)}, panel ${fmt(g.panel)}, window height ${g.view})`);
                } else if (!g.gear.hit || !g.checkbox.hit) {
                    faults.push(`${at}: row ${i} is in view, but its checkbox or settings button cannot be clicked`);
                }
                if (!near(g.header, first.header)) faults.push(`${at}: the header moved (${fmt(first.header)} to ${fmt(g.header)}) with row ${i} in view`);
                g.buttons.forEach((b, k) => {
                    if (!near(b.box, first.buttons[k].box) || !b.hit) faults.push(`${at}: header button ${k} moved or is covered with row ${i} in view`);
                });
            }
            // a keyboard focus on the first row, with the list at its end, scrolls the row into view; the header stays
            await page.locator('.camera-item-row').first().locator('input[type="checkbox"]').focus();
            await page.waitForTimeout(50);
            const f = await listGeometry(page, 0);
            if (!inside(f.checkbox.box, f.list)) faults.push(`${at}: the focused checkbox of row 0 (${fmt(f.checkbox.box)}) is not in the list (${fmt(f.list)})`);
            if (!near(f.header, first.header)) faults.push(`${at}: the header moved at the focus of row 0`);
            await page.locator('.camera-item-row').last().locator('button.icon-button').focus();
            await page.waitForTimeout(50);
            const l = await listGeometry(page, N - 1);
            if (!inside(l.gear.box, l.list) || l.list.bottom > l.view + 0.5) faults.push(`${at}: the focused settings button of the last row (${fmt(l.gear.box)}) is not in the list (${fmt(l.list)})`);
            if (!near(l.header, first.header)) faults.push(`${at}: the header moved at the focus of the last row`);
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

/** Each row, scrolled into view in turn: its box, the settings button and the hit test at its centre, the name, and
 * each chip. */
const rowGeometry = (page: Page) => page.evaluate(() => {
    const box = (e: Element) => { const b = e.getBoundingClientRect(); return {left: b.left, top: b.top, right: b.right, bottom: b.bottom}; };
    return {
        panel: box(document.querySelector('.camera-config-sidebar-panel')!),
        rows: [...document.querySelectorAll('.camera-item-row')].map(row => {
            row.scrollIntoView({block: 'nearest'});
            const gear = row.querySelector('button.icon-button')!;
            const g = gear.getBoundingClientRect();
            const hit = document.elementFromPoint((g.left + g.right) / 2, (g.top + g.bottom) / 2);
            const name = row.querySelector('.camera-settings-button > div:first-child p:nth-child(2)')!;
            return {
                row: box(row), checkbox: box(row.querySelector('input[type="checkbox"]')!), gear: box(gear), gearHit: !!hit && hit.closest('button') === gear,
                gearHitWhat: hit ? `${hit.tagName}.${hit.className}`.slice(0, 60) : 'nothing',
                name: {...box(name), text: (name.textContent ?? '').trim()},
                chips: [...row.querySelectorAll('.camera-config-chip')].map(c => ({...box(c), text: (c.textContent ?? '').trim(),
                                                                                  cut: c.scrollWidth > c.clientWidth + 0.5})),
            };
        }),
    };
});

const overlap = (a: Box, b: Box) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5;

test('T-REQ-129 the settings button of each row stays visible at the right of the row; the chips wrap', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        await seed(page);
        const faults: string[] = [];
        for (const width of [1280, 1024, 800]) {
            const height = 900;
            await page.setViewportSize({width, height});
            await page.waitForTimeout(150);
            await page.mouse.move(width - 5, height - 5);
            const g = await rowGeometry(page);
            expect(g.rows.length, 'twelve rows').toBe(N);
            g.rows.forEach((r, i) => {
                const at = `${width} px, row ${i}`;
                if (!inside(r.gear, g.panel) || !inside(r.gear, r.row)) faults.push(`${at}: the settings button (${fmt(r.gear)}) is not inside the row (${fmt(r.row)}) and the sidebar (${fmt(g.panel)})`);
                if (!r.gearHit) faults.push(`${at}: the centre of the settings button hits ${r.gearHitWhat}`);
                if (r.row.right - r.gear.right > 12) faults.push(`${at}: the settings button (${fmt(r.gear)}) is not at the right of the row (${fmt(r.row)})`);
                for (const c of r.chips) {
                    if (overlap(c, r.gear)) faults.push(`${at}: the chip "${c.text}" covers the settings button`);
                    if (!inside(c, r.row) || !inside(c, g.panel) || c.cut) faults.push(`${at}: the chip "${c.text}" (${fmt(c)}) overflows or is cut`);
                    if (overlap(c, r.name)) faults.push(`${at}: the chip "${c.text}" covers the name`);
                }
                // the name stays readable: at least 48 px of it shows (about six characters), and the button covers none of it
                if (r.name.right - r.name.left < 48) faults.push(`${at}: the name "${r.name.text}" shows only ${Math.round(r.name.right - r.name.left)} px`);
                if (overlap(r.name, r.gear) || !inside(r.name, r.row)) faults.push(`${at}: the name "${r.name.text}" is covered by the settings button or leaves the row`);
            });
            // at normal widths the names line up in a column, as in the row the user approved (the number has a basis of 72 px)
            if (width === 1280) {
                const lefts = g.rows.map(r => r.name.left);
                if (Math.max(...lefts) - Math.min(...lefts) > 0.5) faults.push(`1280 px: the names do not start at one x: ${lefts.map(Math.round).join(', ')}`);
            }
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

test('T-REQ-129 with the sidebar at its minimum, the settings button and the checkbox of each row stay inside the sidebar', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        await seed(page);
        const faults: string[] = [];
        // 1280 px only: at 800 px the minimum sidebar is 78 px, and its row has no room for the button beside the
        // checkbox (60YZ item 7)
        for (const width of [1280]) {
            const height = 900;
            await page.setViewportSize({width, height});
            await page.evaluate(() => window['camera-list'].sidebar(10));   // the minimum size of the sidebar panel (10 %)
            await page.waitForTimeout(150);
            await page.mouse.move(width - 5, height - 5);
            const g = await rowGeometry(page);
            g.rows.forEach((r, i) => {
                const at = `${width} px, sidebar at 10 % (${Math.round(g.panel.right - g.panel.left)} px), row ${i}`;
                if (!inside(r.gear, g.panel) || !inside(r.gear, r.row)) faults.push(`${at}: the settings button (${fmt(r.gear)}) is not inside the row (${fmt(r.row)}) and the sidebar (${fmt(g.panel)})`);
                if (!r.gearHit) faults.push(`${at}: the centre of the settings button hits ${r.gearHitWhat}`);
                if (!inside(r.checkbox, g.panel)) faults.push(`${at}: the checkbox (${fmt(r.checkbox)}) is not inside the sidebar (${fmt(g.panel)})`);
            });
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

test('T-REQ-130 the boxes "Connecting...", "Service Unavailable" and "Connect Cameras" have a close; a click hides the box until the connection state hides and shows it again', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.setViewportSize({width: 1280, height: 800});
        await page.evaluate(() => window['camera-list'].start({cameras: 4, can60: true}));
        const boxes = (state: 'connecting' | 'failed' | 'connect' | 'none') => page.evaluate(s => window['camera-list'].boxes(s), state);
        for (const [state, title] of [['connecting', 'Connecting...'], ['failed', 'Service Unavailable'], ['connect', 'Connect Cameras']] as const) {
            await boxes(state);
            const box = page.locator('.prompt-tooltip-container', {hasText: title});
            await expect(box, `the box "${title}" shows`).toHaveCount(1);
            await expect(box.locator('.close-icon'), `the box "${title}" has a close button`).toHaveCount(1);
            await box.locator('.icon-button').click();
            await expect(box, `a click on the close of "${title}" hides it`).toHaveCount(0);
            await boxes(state);   // the same state again: the box stays hidden
            await page.waitForTimeout(300);
            await expect(box, `"${title}" stays hidden while the state does not change`).toHaveCount(0);
            await boxes('none');  // connected with cameras: no box
            await boxes(state);
            await expect(box, `"${title}" shows again after the state hid it and shows it again`).toHaveCount(1);
            await boxes('none');
        }
    });
});

/** What of the number and the name of rows 0 to 3 shows: the characters before the ellipsis, inside the sidebar. */
const shownTexts = (page: Page) => page.evaluate(() => {
    const panel = document.querySelector('.camera-config-sidebar-panel')!.getBoundingClientRect();
    const ctx = document.createElement('canvas').getContext('2d')!;
    const shown = (el: Element) => {
        const text = (el.textContent ?? '').trim();
        const c = getComputedStyle(el);
        ctx.font = `${c.fontWeight} ${c.fontSize} ${c.fontFamily}`;
        const r = el.getBoundingClientRect();
        const w = Math.min(r.right, panel.right) - r.left;
        let chars = text.length;
        if (ctx.measureText(text).width > w + 0.5) {
            chars = 0;
            while (chars < text.length && ctx.measureText(text.slice(0, chars + 1) + '…').width <= w + 0.5) chars++;
        }
        return {text, chars, width: w, left: r.left, cut: el.scrollWidth > el.clientWidth, title: el.getAttribute('title')};
    };
    return [...document.querySelectorAll('.camera-item-row')].slice(0, 4).map(row => {
        const [number, name] = [...row.querySelectorAll('.camera-settings-button > div:first-child p')].map(shown);
        return {number, name};
    });
});

// The characters of the name ("· " and the name) that showed with the sidebar at 24 % at 800 x 600 at 045dc9c67
const BASE_800 = [8, 8, 8, 7];

test('T-REQ-129 at the default sidebar (24 %) the name wins over the number; its full text is its tooltip', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await seed(page);
        const faults: string[] = [];
        for (const [width, height] of [[1280, 900], [800, 600]]) {
            await page.setViewportSize({width, height});
            await page.evaluate(() => window['camera-list'].sidebar(24));
            await page.waitForTimeout(150);
            const rows = await shownTexts(page);
            rows.forEach((r, i) => {
                const at = `${width}x${height}, sidebar 24 %, row ${i} "${r.name.text}"`;
                // the full name, after the number: a hover shows the number also when the row hides it
                if (r.name.title !== `Camera ${i} · ${r.name.text.replace(/^·\s*/, '')}`) faults.push(`${at}: the name has the title ${JSON.stringify(r.name.title)}, not "Camera ${i} · " and the full name`);
                if (width === 1280 && r.name.cut) faults.push(`${at}: the name is cut`);
                if (width === 800) {
                    if (r.name.chars < BASE_800[i]) faults.push(`${at}: ${r.name.chars} characters of the name show, fewer than ${BASE_800[i]} at the base`);
                    if (!(r.name.width > r.number.width)) faults.push(`${at}: the number shows ${Math.round(r.number.width)} px, the name only ${Math.round(r.name.width)} px`);
                }
            });
            if (width === 1280) {
                const lefts = rows.map(r => r.name.left);
                if (Math.max(...lefts) - Math.min(...lefts) > 0.5) faults.push(`1280 px, sidebar 24 %: the names do not start at one x: ${lefts.join(', ')}`);
            }
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

/** Each row, scrolled into view in turn: the number "Camera <n>" (its text, the width of its text inside each box
 * that clips it, and whether the text is cut in its own box) and the name (its text, title and the top of its text). */
const numberShown = (page: Page) => page.evaluate(() => [...document.querySelectorAll('.camera-item-row')].map(row => {
    row.scrollIntoView({block: 'nearest'});
    const number = row.querySelector('.camera-settings-button > div:first-child p.text-gray')!;
    const name = row.querySelector('.camera-settings-button > div:first-child p.text-white')!;
    const range = document.createRange();
    range.selectNodeContents(number);
    const text = range.getBoundingClientRect();
    let [left, top, right, bottom] = [text.left, text.top, text.right, text.bottom];
    for (let e: Element | null = number; e; e = e.parentElement) {
        const c = getComputedStyle(e);
        if (c.overflowX === 'visible' && c.overflowY === 'visible') continue;
        const b = e.getBoundingClientRect();
        [left, top, right, bottom] = [Math.max(left, b.left), Math.max(top, b.top), Math.min(right, b.right), Math.min(bottom, b.bottom)];
    }
    range.selectNodeContents(name);
    const nameTextTop = range.getBoundingClientRect().top;
    return {
        text: (number.textContent ?? '').trim(), textWidth: text.width, textTop: text.top, nameTextTop,
        visible: right - left > 0.5 && bottom - top > 0.5 ? right - left : 0, cut: number.scrollWidth > number.clientWidth,
        name: (name.textContent ?? '').trim().replace(/^·\s*/, ''), nameLeft: name.getBoundingClientRect().left,
        title: name.getAttribute('title'),
    };
}));

// about 30 characters with "· ": at 1280 px and the sidebar at 24 % the row has no room for the whole number
const LONG = 'Logitech HD Webcam C930e Pro';

test('T-REQ-129 the number of each row shows in full or not at all; the title of the name has the number and the name', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await seed(page, {4: LONG});
        const faults: string[] = [];
        for (const [width, height] of [[1024, 900], [1280, 900]]) {
            await page.setViewportSize({width, height});
            await page.evaluate(() => window['camera-list'].sidebar(24));
            await page.waitForTimeout(150);
            const rows = await numberShown(page);
            expect(rows.length, 'twelve rows').toBe(N);
            console.log(`${width}x${height}: ${rows.map((r, i) => `${i}:${r.visible > 0 ? `number(dy ${(r.textTop - r.nameTextTop).toFixed(1)})` : 'none'}@${r.nameLeft.toFixed(1)}`).join(' ')}`);
            rows.forEach((r, i) => {
                const at = `${width}x${height}, sidebar 24 %, row ${i} "${r.name}"`;
                const full = r.text === `Camera ${i}` && !r.cut && Math.abs(r.visible - r.textWidth) <= 0.5;
                if (r.visible > 0 && !full) faults.push(`${at}: ${r.visible.toFixed(1)} px of the number "${r.text}" (${r.textWidth.toFixed(1)} px) shows${r.cut ? ', cut' : ''}`);
                // a number that shows is on the line of the name, not on a line under it (spec 1.8)
                if (r.visible > 0 && Math.abs(r.textTop - r.nameTextTop) > 1.5) faults.push(`${at}: the number shows ${(r.textTop - r.nameTextTop).toFixed(1)} px below the top of the name, not on its line`);
                // at 1280 px each row has room for its number, except the row of the long name
                if (width === 1280 && i !== 4 && !(r.visible > 0 && full)) faults.push(`${at}: the number does not show in full`);
                if (r.title !== `Camera ${i} · ${r.name}`) faults.push(`${at}: the name has the title ${JSON.stringify(r.title)}, not "Camera ${i} · ${r.name}"`);
            });
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});
