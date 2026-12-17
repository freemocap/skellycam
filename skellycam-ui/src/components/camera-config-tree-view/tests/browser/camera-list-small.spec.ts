// ui-browser tests of the camera list at small window sizes and of the boxes (specs/camera-requests.md 1.8, ADR-4SXX):
// T-REQ-128 (the list scrolls inside the sidebar; the header stays), T-REQ-129 (the settings button of each row stays
// visible at the right; the chips wrap) and T-REQ-130 (the boxes "Connecting..." and "Connect Cameras" keep their close,
// Q1092). The harness page `camera-list` with fake cameras in the store and no server.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';

// twelve rows overflow the list of the harness page at 600 px high and less
const N = 12;
const IDS = Array.from({length: N}, (_, i) => `cam${i}`);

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

/** Twelve fake cameras in a group, each `ready`; camera 1 has the message "Add light". `names` and `indexes`: the
 * name and the index of camera i in place of its default name and of i. */
async function seed(page: Page, names: Record<number, string> = {}, indexes: Record<number, number> = {}): Promise<void> {
    await page.evaluate(([n, names, indexes]) => window['camera-list'].start({cameras: n, can60: true, names, indexes}), [N, names, indexes] as const);
    await page.evaluate(ids => window['camera-list'].group(ids), IDS);
    await page.evaluate(() => window['camera-list'].addLight('cam1'));
    await expect(page.locator('.camera-message', {hasText: 'Add light'})).toHaveCount(1);   // plain text in the message slot (ADR-8Y9N)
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

/** Each row, scrolled into view in turn: its box, the settings button and the hit test at its centre, the name (with
 * the width of it that shows: its box inside each box that clips it), and each chip. */
const rowGeometry = (page: Page) => page.evaluate(() => {
    const box = (e: Element) => { const b = e.getBoundingClientRect(); return {left: b.left, top: b.top, right: b.right, bottom: b.bottom}; };
    const shownWidth = (el: Element) => {
        let {left, top, right, bottom} = box(el);
        for (let e = el.parentElement; e; e = e.parentElement) {
            const c = getComputedStyle(e);
            if (c.overflowX === 'visible' && c.overflowY === 'visible') continue;
            const b = e.getBoundingClientRect();
            [left, top, right, bottom] = [Math.max(left, b.left), Math.max(top, b.top), Math.min(right, b.right), Math.min(bottom, b.bottom)];
        }
        return right - left > 0.5 && bottom - top > 0.5 ? right - left : 0;
    };
    return {
        panel: box(document.querySelector('.camera-config-sidebar-panel')!),
        rows: [...document.querySelectorAll('.camera-item-row')].map(row => {
            row.scrollIntoView({block: 'nearest'});
            const gear = row.querySelector('button.icon-button')!;
            const g = gear.getBoundingClientRect();
            const hit = document.elementFromPoint((g.left + g.right) / 2, (g.top + g.bottom) / 2);
            const name = row.querySelector('.camera-settings-button > div:first-child p.camera-row-name')!;
            return {
                row: box(row), checkbox: box(row.querySelector('input[type="checkbox"]')!), gear: box(gear), gearHit: !!hit && hit.closest('button') === gear,
                gearHitWhat: hit ? `${hit.tagName}.${hit.className}`.slice(0, 60) : 'nothing',
                name: {...box(name), text: (name.textContent ?? '').trim(), shown: shownWidth(name)},
                group: box(row.querySelector('.camera-row-name-group')!),
                chips: [...row.querySelectorAll('.camera-config-chip, .info-chip')].map(c => ({...box(c), text: (c.textContent ?? '').trim(),
                                                                                  link: c.classList.contains('info-chip'),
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
                    // the link chip on the line of the name: its whole box, the bottom border too, is in that one-line box
                    if (c.link && c.top < r.group.bottom && !inside(c, r.group)) faults.push(`${at}: the link chip "${c.text}" (${fmt(c)}) is cut by the line of the name (${fmt(r.group)})`);
                }
                // the name stays readable at these widths: at least 40 px of it shows to the user (about four characters;
                // the number "Cam <n>" keeps its room, Q1157), and the button covers none of it
                if (r.name.shown < 40) faults.push(`${at}: the name "${r.name.text}" shows only ${r.name.shown.toFixed(1)} px`);
                if (overlap(r.name, r.gear) || !inside(r.name, r.row)) faults.push(`${at}: the name "${r.name.text}" is covered by the settings button or leaves the row`);
            });
            // at normal widths the names line up in a column, as in the row the user approved (the number "Cam <n>" is at least 40 px wide)
            if (width === 1280) {
                const lefts = g.rows.map(r => r.name.left);
                if (Math.max(...lefts) - Math.min(...lefts) > 0.5) faults.push(`1280 px: the names do not start at one x: ${lefts.map(Math.round).join(', ')}`);
            }
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

// numbers with wide digits (the digits of Inter differ in width): the minimum sidebar must hold the widest; "Cam 400"
// is the widest measured (48.5 px, 60YZ item 7)
const WIDE = [88, 99, 80, 66, 90, 68, 86, 96, 60, 69, 98, 89];
const WIDE3 = [100, 111, 200, 300, 400, 500, 600, 700, 800, 900, 888, 999];

for (const [digits, numbers] of [['two', WIDE], ['three', WIDE3]] as const) test(`T-REQ-129 with the sidebar dragged to its minimum (a width in pixels), each row shows a whole "Cam <n>" (${digits} digits), its checkbox, and a settings button that a click opens`, async () => {
    test.setTimeout(120_000);
    const WIDE_ROWS = [...numbers].sort((a, b) => a - b);  // the list shows the cameras in the order of their numbers
    await withPage(async page => {
        await seed(page, {}, Object.fromEntries(numbers.map((n, i) => [i, n])));
        const faults: string[] = [];
        const panels: number[] = [];
        for (const [width, height] of [[1280, 900], [1024, 900], [800, 600]]) {
            await page.setViewportSize({width, height});
            await page.waitForTimeout(150);
            // a drag of the handle of the sidebar to x = 130: below the minimum, above the halfway point to the collapse (Q1164)
            await dragHandle(page, 130);
            await page.mouse.move(width - 5, height - 5);
            const g = await rowGeometry(page);
            const labels = await labelShown(page);
            panels.push(g.panel.right - g.panel.left);
            g.rows.forEach((r, i) => {
                const at = `${width}x${height}, sidebar at its minimum (${(g.panel.right - g.panel.left).toFixed(1)} px), row ${i}`;
                if (!inside(r.gear, g.panel) || !inside(r.gear, r.row)) faults.push(`${at}: the settings button (${fmt(r.gear)}) is not inside the row (${fmt(r.row)}) and the sidebar (${fmt(g.panel)})`);
                if (!r.gearHit) faults.push(`${at}: the centre of the settings button hits ${r.gearHitWhat}`);
                if (!inside(r.checkbox, g.panel)) faults.push(`${at}: the checkbox (${fmt(r.checkbox)}) is not inside the sidebar (${fmt(g.panel)})`);
                const n = labels[i].number;
                if (n.text !== `Cam ${WIDE_ROWS[i]}` || n.cut || Math.abs(n.visible - n.width) > 0.5) faults.push(`${at}: the number "${n.text}" shows ${n.visible.toFixed(1)} of ${n.width.toFixed(1)} px, not "Cam ${WIDE_ROWS[i]}" in full`);
            });
            // a real click on the settings button of the last row opens its settings box; a second click closes it
            const gear = page.locator('.camera-item-row').last().locator('button.icon-button');
            await gear.scrollIntoViewIfNeeded();
            await gear.click({timeout: 5_000});
            await expect(page.locator('.camera-settings-modal'), `${width}x${height}: a click on the settings button opens the box`).toHaveCount(1);
            await gear.click({timeout: 5_000});
            await expect(page.locator('.camera-settings-modal'), `${width}x${height}: a second click closes it`).toHaveCount(0);
        }
        console.log(`minimum sidebar: ${panels.map(p => p.toFixed(1)).join(', ')} px`);
        // a width in pixels, not a share of the window: the same at each window size
        if (Math.max(...panels) - Math.min(...panels) > 1) faults.push(`the minimum sidebar is ${panels.map(p => p.toFixed(1)).join(', ')} px at 1280, 1024 and 800 px, not one width`);
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

const SIDEBAR_MIN = 160;  // SIDEBAR_MIN_PX of SidebarPanel.tsx: the width of `.left-side-panel` at its minimum

test('T-REQ-129 a small window forces the sidebar to its minimum; when the window grows, the sidebar goes back to its share of before, never wider; a sidebar at its minimum stays there; a collapsed sidebar stays collapsed', async () => {
    test.setTimeout(120_000);
    await withPage(async page => {
        await seed(page);
        const faults: string[] = [];
        const width = () => page.evaluate(() => document.querySelector('.left-side-panel')!.getBoundingClientRect().width);
        const size = async (w: number, h: number) => { await page.setViewportSize({width: w, height: h}); await page.waitForTimeout(150); return width(); };
        await size(1280, 900);
        // the window: 1280 px -> 400 px (the share gives less than the minimum) -> 500 px (still less) -> 1280 px
        const shrinkAndGrow = async (what: string, expected: (before: number) => number) => {
            const before = await width();
            const at400 = await size(400, 600), at500 = await size(500, 600), after = await size(1280, 900);
            console.log(`${what}: ${before.toFixed(1)} -> 400 px: ${at400.toFixed(1)} -> 500 px: ${at500.toFixed(1)} -> 1280 px: ${after.toFixed(1)} px`);
            if (what !== 'collapsed') {
                if (Math.abs(at400 - SIDEBAR_MIN) > 1) faults.push(`${what}: at 400 px the sidebar is ${at400.toFixed(1)} px, not its minimum ${SIDEBAR_MIN} px`);
                // not the share that the minimum gave at 400 px (about 200 px at 500 px)
                if (Math.abs(at500 - SIDEBAR_MIN) > 1) faults.push(`${what}: at 500 px the sidebar is ${at500.toFixed(1)} px, not its minimum ${SIDEBAR_MIN} px`);
            }
            if (Math.abs(after - expected(before)) > 2) faults.push(`${what}: back at 1280 px the sidebar is ${after.toFixed(1)} px, not ${expected(before).toFixed(1)} px`);
        };
        await shrinkAndGrow('default', before => before);
        await page.evaluate(() => window['camera-list'].sidebar(20));
        await page.waitForTimeout(150);
        await shrinkAndGrow('dragged to 20 %', before => before);
        // a drag while the window forces the minimum sets the share: the grow keeps the new share, not the share of before
        const atStart = await width();
        await size(400, 600);
        await dragHandle(page, 300);
        const dragged = await width(), grown = await size(1280, 900);
        console.log(`dragged at 400 px: ${atStart.toFixed(1)} -> 400 px, dragged to ${dragged.toFixed(1)} -> 1280 px: ${grown.toFixed(1)} px`);
        if (grown < 2 * atStart) faults.push(`a drag at 400 px to ${dragged.toFixed(1)} px, then 1280 px: the sidebar is ${grown.toFixed(1)} px, not the dragged share (more than ${(2 * atStart).toFixed(1)} px)`);
        await dragHandle(page, 130);  // below the minimum, above the halfway point to the collapse
        await shrinkAndGrow('dragged to the minimum', () => SIDEBAR_MIN);
        await dragHandle(page, 1);  // a drag to the left edge collapses the sidebar
        const collapsed = await width();
        if (collapsed >= SIDEBAR_MIN / 2) faults.push(`a drag to the left edge leaves the sidebar ${collapsed.toFixed(1)} px wide, not collapsed`);
        await shrinkAndGrow('collapsed', before => before);
        // the window changes while the sidebar is collapsed, then the button expands it (to the minimum, 160 px at
        // 1024 px): a shrink and a grow to a wider window give back that share (about 198 px), not the collapsed share
        await size(1024, 900);
        await page.evaluate(() => window['camera-list'].expand());
        await page.waitForTimeout(150);
        const expanded = await width(), e400 = await size(400, 600), e1280 = await size(1280, 900);
        console.log(`expanded at 1024 px after a window change while collapsed: ${expanded.toFixed(1)} -> 400 px: ${e400.toFixed(1)} -> 1280 px: ${e1280.toFixed(1)} px`);
        if (Math.abs(e400 - SIDEBAR_MIN) > 1) faults.push(`expanded at 1024 px: at 400 px the sidebar is ${e400.toFixed(1)} px, not its minimum ${SIDEBAR_MIN} px`);
        if (e1280 < 1.15 * expanded) faults.push(`expanded at 1024 px to ${expanded.toFixed(1)} px, then 400 px and 1280 px: the sidebar is ${e1280.toFixed(1)} px, not the share of the expand (more than ${(1.15 * expanded).toFixed(1)} px)`);
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

/** A real mouse drag of the handle of the sidebar to the window x `x`. */
async function dragHandle(page: Page, x: number): Promise<void> {
    const handle = (await page.locator('.resizable-component').first().boundingBox())!;
    await page.mouse.move(handle.x + handle.width / 2, handle.y + handle.height / 2);
    await page.mouse.down();
    await page.mouse.move(x, handle.y + handle.height / 2, {steps: 8});
    await page.mouse.up();
    await page.waitForTimeout(150);
}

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

/** The number and the name of rows 0 to 3: the text, left edge, title, whether it is cut, and the width of it that
 * shows (its box inside each box that clips it). */
const shownTexts = (page: Page) => page.evaluate(() => [...document.querySelectorAll('.camera-item-row')].slice(0, 4).map(row => {
    const shown = (el: Element) => {
        let {left, top, right, bottom} = el.getBoundingClientRect();
        for (let e = el.parentElement; e; e = e.parentElement) {
            const c = getComputedStyle(e);
            if (c.overflowX === 'visible' && c.overflowY === 'visible') continue;
            const b = e.getBoundingClientRect();
            [left, top, right, bottom] = [Math.max(left, b.left), Math.max(top, b.top), Math.min(right, b.right), Math.min(bottom, b.bottom)];
        }
        return {text: (el.textContent ?? '').trim(), left: el.getBoundingClientRect().left, cut: el.scrollWidth > el.clientWidth,
                title: el.getAttribute('title'), width: right - left > 0.5 && bottom - top > 0.5 ? right - left : 0};
    };
    return {number: shown(row.querySelector('.camera-settings-button > div:first-child p.text-gray')!),
            name: shown(row.querySelector('.camera-settings-button > div:first-child p.text-white')!)};
}));

test('T-REQ-129 at the default sidebar (28 %) the names line up at 1280 px and are not cut; the title has the full label', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await seed(page);
        const faults: string[] = [];
        for (const [width, height] of [[1280, 900], [800, 600]]) {
            await page.setViewportSize({width, height});
            await page.evaluate(() => window['camera-list'].sidebar(28));
            await page.waitForTimeout(150);
            const rows = await shownTexts(page);
            rows.forEach((r, i) => {
                const at = `${width}x${height}, sidebar 28 %, row ${i} "${r.name.text}"`;
                // the full label: a hover shows the whole name also when the row cuts or drops it
                if (r.name.title !== `Camera ${i} · ${r.name.text.replace(/^·\s*/, '')}`) faults.push(`${at}: the name has the title ${JSON.stringify(r.name.title)}, not "Camera ${i} · " and the full name`);
                if (width === 1280 && r.name.cut) faults.push(`${at}: the name is cut`);
                if (width === 800 && !(r.name.width > r.number.width)) faults.push(`${at}: the number shows ${Math.round(r.number.width)} px, the name only ${Math.round(r.name.width)} px`);
            });
            if (width === 1280) {
                const lefts = rows.map(r => r.name.left);
                if (Math.max(...lefts) - Math.min(...lefts) > 0.5) faults.push(`1280 px, sidebar 28 %: the names do not start at one x: ${lefts.join(', ')}`);
            }
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

/** Each row, scrolled into view in turn: for the number "Cam <n>" and for the name, the text, the box of the text, the
 * width of the text inside each box that clips it, and whether the text is cut in its own box; the title of the name. */
const labelShown = (page: Page) => page.evaluate(() => [...document.querySelectorAll('.camera-item-row')].map(row => {
    row.scrollIntoView({block: 'nearest'});
    const part = (el: Element) => {
        const range = document.createRange();
        range.selectNodeContents(el);
        const text = range.getBoundingClientRect();
        let [left, top, right, bottom] = [text.left, text.top, text.right, text.bottom];
        for (let e: Element | null = el; e; e = e.parentElement) {
            const c = getComputedStyle(e);
            if (c.overflowX === 'visible' && c.overflowY === 'visible') continue;
            const b = e.getBoundingClientRect();
            [left, top, right, bottom] = [Math.max(left, b.left), Math.max(top, b.top), Math.min(right, b.right), Math.min(bottom, b.bottom)];
        }
        return {text: (el.textContent ?? '').trim(), width: text.width, middle: (text.top + text.bottom) / 2, left: text.left,
                visible: right - left > 0.5 && bottom - top > 0.5 ? right - left : 0, cut: el.scrollWidth > el.clientWidth};
    };
    const name = row.querySelector('.camera-settings-button > div:first-child p.text-white')!;
    return {number: part(row.querySelector('.camera-settings-button > div:first-child p.text-gray')!), name: part(name),
            title: name.getAttribute('title')};
}));

// 28 characters, 30 with "· "
const LONG = 'Logitech HD Webcam C930e Pro';
// the least of the name that shows; less is a part that tells nothing, and the row drops the name (60YZ item 5)
const NAME_MIN = 40;

test('T-REQ-129 the number "Cam <n>" of each row always shows in full; the name gives way, then goes whole; the title has the full label', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        // rows 0 and 8 are both "Logitech BRIO", rows 1, 5 and 9 "Razer Kiyo Pro"; row 4 has the long name
        await seed(page, {4: LONG});
        const faults: string[] = [];
        // the sidebar at 28 % (its default), then at 20 % at 800 px: about 60 px for the label, too narrow for the name
        for (const [width, height, size] of [[1280, 900, 28], [1024, 900, 28], [800, 600, 28], [800, 600, 20]]) {
            await page.setViewportSize({width, height});
            await page.evaluate(s => window['camera-list'].sidebar(s), size);
            await page.waitForTimeout(150);
            const rows = await labelShown(page);
            expect(rows.length, 'twelve rows').toBe(N);
            console.log(`${width}x${height}@${size}: ${rows.map((r, i) => `${i}:${r.number.visible.toFixed(1)}+${r.name.visible.toFixed(1)}@${r.name.left.toFixed(1)}`).join(' ')}`);
            rows.forEach((r, i) => {
                const name = r.name.text.replace(/^·\s*/, '');
                const at = `${width}x${height}, sidebar ${size} %, row ${i} "${name}"`;
                // at the default sidebar each name shows; at 20 % no name shows, and "Cam <n>" stays
                if (size === 28 && r.name.visible === 0) faults.push(`${at}: the name does not show`);
                if (size === 20 && r.name.visible > 0) faults.push(`${at}: ${r.name.visible.toFixed(1)} px of the name show; the row has no room for ${NAME_MIN} px`);
                // the number always shows, whole: "Cam <n>" at each width (Q1157)
                if (r.number.text !== `Cam ${i}` || r.number.cut || Math.abs(r.number.visible - r.number.width) > 0.5) faults.push(`${at}: the number "${r.number.text}" shows ${r.number.visible.toFixed(1)} of ${r.number.width.toFixed(1)} px${r.number.cut ? ', cut' : ''}, not "Cam ${i}" in full`);
                // the name shows at least NAME_MIN px (an ellipsis ends a cut name), or nothing of it shows
                if (r.name.visible > 0 && r.name.visible < NAME_MIN - 0.5) faults.push(`${at}: only ${r.name.visible.toFixed(1)} px of the name show`);
                // what shows is on one line: the middles of the two texts (the font sizes differ, the middles do not;
                // 0.5 px measured on one line, 13.5 px on a second line)
                if (r.name.visible > 0 && Math.abs(r.name.middle - r.number.middle) > 1.5) faults.push(`${at}: the name is ${(r.name.middle - r.number.middle).toFixed(1)} px below the number, not on its line`);
                if (r.title !== `Camera ${i} · ${name}`) faults.push(`${at}: the name has the title ${JSON.stringify(r.title)}, not "Camera ${i} · ${name}"`);
                if (width === 1280 && i !== 4 && (r.name.cut || r.name.visible === 0)) faults.push(`${at}: the name does not show in full`);
            });
            // two cameras of one model: what their rows show differs at each width
            const shown = rows.map(r => r.number.visible > 0 ? r.number.text : '');
            rows.forEach((r, i) => rows.forEach((s, j) => {
                if (i < j && r.name.text === s.name.text && shown[i] === shown[j]) faults.push(`${width}x${height}@${size}: rows ${i} and ${j} ("${r.name.text}") show the same number "${shown[i]}"`);
            }));
        }
        expect(faults, faults.join('\n')).toEqual([]);
    });
});

test('T-REQ-215 at the default sidebar of a 1280 px window the link chip shows for the three test cameras, and their names are whole (Q1709)', async () => {
    await withPage(async page => {
        await page.setViewportSize({width: 1280, height: 900});
        const names = {0: 'Logitech Webcam C930e', 1: 'c922 Pro Stream Webcam', 2: 'Razer Kiyo Pro'};
        // no resize: the sidebar keeps the default size of SidebarPanel
        await page.evaluate(n => window['camera-list'].start({cameras: 3, can60: true, names: n}), names);
        await page.waitForTimeout(150);
        const rows = await page.evaluate(() => [...document.querySelectorAll('.camera-item-row')].map(row => {
            const name = row.querySelector('.camera-row-name')!, chip = row.querySelector('.camera-row-chip')!;
            const g = row.querySelector('.camera-row-name-group')!.getBoundingClientRect(), c = chip.getBoundingClientRect();
            return {name: (name.textContent ?? '').trim(), cut: name.scrollWidth > name.clientWidth,
                    chip: c.left >= g.left - 0.5 && c.right <= g.right + 0.5 && c.top >= g.top - 0.5 && c.bottom <= g.bottom + 0.5};
        }));
        expect(rows).toEqual(Object.values(names).map(n => ({name: `· ${n}`, cut: false, chip: true})));
    });
});
