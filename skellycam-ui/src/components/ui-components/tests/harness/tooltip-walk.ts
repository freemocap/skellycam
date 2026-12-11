// The Playwright side of T-REQ-107 (specs/camera-requests.md 1.8): hover and focus each host of a hover tooltip of a
// page, and check that its tooltip shows in the one layer, inside the window, on top, and goes again.
import type {Page} from '@playwright/test';

// The hosts of a hover tooltip: the selectors of the hover rules of tooltips.css
export const HOSTS = '.icon-button, .button-sm-group, .tooltip-wrapper, .stats-th, .stats-source-cell';
const MARGIN = 8;

export interface Shown {
    count: number;           // tooltips shown in the layer
    text: string;
    expected: string;        // the text of the in-place tooltip of the host
    box: {left: number; top: number; right: number; bottom: number} | null;
    window: {width: number; height: number};
    onTop: boolean;          // elementFromPoint at the centre of the tooltip is inside it
    inPlaceShown: number;    // in-place tooltips that show (opacity above 0 and visible)
}

/** Mark each host that has its own hover tooltip with `data-tip-host=<n>`; return the count. */
export function markHosts(page: Page): Promise<number> {
    return page.evaluate(hosts => {
        let n = 0;
        for (const h of document.querySelectorAll(hosts)) {
            h.removeAttribute('data-tip-host');
            const own = [...h.querySelectorAll('.tooltip-container:not(.prompt-tooltip-container)')].some(t => t.closest(hosts) === h);
            const r = h.getBoundingClientRect();
            if (own && r.width > 0 && r.height > 0) h.setAttribute('data-tip-host', String(n++));
        }
        return n;
    }, HOSTS);
}

/** What shows now: the visible tooltips of the layer, and in-place tooltips that show. */
export function shown(page: Page, host: string): Promise<Shown> {
    return page.evaluate(([sel, hosts]) => {
        const h = document.querySelector(sel)!;
        const own = [...h.querySelectorAll('.tooltip-container:not(.prompt-tooltip-container)')].find(t => t.closest(hosts) === h);
        const layers = [...document.querySelectorAll<HTMLElement>('.tooltip-container:popover-open')].filter(l => !l.hidden && l.getBoundingClientRect().width > 0);
        const inPlaceShown = [...document.querySelectorAll('.tooltip-container:not(.prompt-tooltip-container):not(:popover-open)')].filter(t => {
            const s = getComputedStyle(t);
            return s.display !== 'none' && s.visibility === 'visible' && Number(s.opacity) > 0 && t.getBoundingClientRect().width > 0;
        }).length;
        const l = layers[0];
        let box = null, onTop = false;
        if (l) {
            const b = l.getBoundingClientRect();
            box = {left: b.left, top: b.top, right: b.right, bottom: b.bottom};
            const old = l.style.pointerEvents;
            l.style.pointerEvents = 'auto';  // the layer takes no pointer events; for this hit test only
            const hit = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2);
            l.style.pointerEvents = old;
            onTop = !!hit && l.contains(hit);
        }
        const clean = (s: string | null | undefined) => (s ?? '').replace(/\s+/g, ' ').trim();
        return {
            count: layers.length, text: clean(l?.textContent), expected: clean(own?.textContent), box,
            window: {width: document.documentElement.clientWidth, height: document.documentElement.clientHeight}, onTop, inPlaceShown,
        };
    }, [host, HOSTS] as const);
}

/** The faults of one shown tooltip. */
export function faultsOf(s: Shown, at: string): string[] {
    const f: string[] = [];
    if (s.count !== 1) f.push(`${at}: ${s.count} tooltips in the layer, not 1`);
    if (s.inPlaceShown > 0) f.push(`${at}: ${s.inPlaceShown} in-place tooltips show`);
    if (s.count === 1) {
        if (!s.expected || s.text !== s.expected) f.push(`${at}: the layer shows "${s.text}", the host has "${s.expected}"`);
        const b = s.box!;
        if (b.left < MARGIN - 0.5 || b.top < MARGIN - 0.5 || b.right > s.window.width - MARGIN + 0.5 || b.bottom > s.window.height - MARGIN + 0.5) {
            f.push(`${at}: the tooltip ${JSON.stringify(b)} is not ${MARGIN} px inside the window ${s.window.width} x ${s.window.height}`);
        }
        if (!s.onTop) f.push(`${at}: the tooltip is covered at its centre`);
    }
    return f;
}

/** Hover each marked host, then focus each one whose button can take the focus. Returns the faults. */
export async function walkTooltips(page: Page, at: string): Promise<{hosts: number; faults: string[]}> {
    const hosts = await markHosts(page);
    const faults: string[] = [];
    const away = async () => {
        await page.mouse.move(1, 1);
        await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
        await page.waitForTimeout(120);
    };
    for (let i = 0; i < hosts; i++) {
        const sel = `[data-tip-host="${i}"]`;
        const name = await page.evaluate(s => {
            const h = document.querySelector(s)!;
            return (h.querySelector('button')?.getAttribute('aria-label') ?? h.getAttribute('aria-label') ?? h.className).slice(0, 50);
        }, sel);
        await away();
        await page.locator(sel).scrollIntoViewIfNeeded();  // a user scrolls to a button before the pointer reaches it
        const box = await page.locator(sel).boundingBox();
        if (!box) { faults.push(`${at}, host ${name}: no box`); continue; }
        await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
        await page.waitForTimeout(250);
        faults.push(...faultsOf(await shown(page, sel), `${at}, hover of ${name}`));
        await away();
        const hidden = await shown(page, sel);
        if (hidden.count !== 0) faults.push(`${at}, hover of ${name}: the tooltip stays after the pointer leaves`);
        const focusable = await page.evaluate(s => {
            const h = document.querySelector(s)!;
            const b = (h.matches('button') ? h : h.querySelector('button')) as HTMLButtonElement | null;
            return !!b && !b.disabled;
        }, sel);
        if (!focusable) continue;
        await page.evaluate(s => {
            const h = document.querySelector(s)!;
            ((h.matches('button') ? h : h.querySelector('button')) as HTMLButtonElement).focus();
        }, sel);
        await page.waitForTimeout(250);
        faults.push(...faultsOf(await shown(page, sel), `${at}, focus of ${name}`));
        await away();
        if ((await shown(page, sel)).count !== 0) faults.push(`${at}, focus of ${name}: the tooltip stays after the focus goes`);
    }
    return {hosts, faults};
}
