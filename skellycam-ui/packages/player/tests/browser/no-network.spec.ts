// T-PLAY-107, T-PLAY-108 (specs/player.md 12.1, ADR-8HHG): a browser test sends no request outside its harness. The
// harness page rejects a server URL in fetch, the main process blocks each other http and ws request and keeps it,
// and the close of the app fails the test with the kept list. No listener on port 53117 is needed: nothing leaves.
import {expect} from '@playwright/test';
import type {Page} from '@playwright/test';
import {harnessTest, outsideRequests} from './harness.ts';

const test = harnessTest('harness');

const HTTP = ['http://localhost:53117/health', 'http://127.0.0.1:53117/health', 'http://[::1]:53117/health', 'http://no-server.invalid/health'];
const WS = ['ws://localhost:53117/skellycam/websocket/connect', 'ws://127.0.0.1:53117/skellycam/websocket/connect'];

/** An XMLHttpRequest, so the request goes past the fetch of the page to the main process. */
const xhr = (page: Page, url: string) => page.evaluate(u => new Promise<number>(resolve => {
    const r = new XMLHttpRequest();
    r.onloadend = () => resolve(r.status);
    r.open('GET', u);
    r.send();
}), url);

test('T-PLAY-107 (A) an http request to port 53117 or to another origin is blocked and reported', async ({harness: h}) => {
    const fetched = await h.page.evaluate(() => fetch('http://localhost:53117/health').then(() => 'answered', (e: Error) => e.message));
    expect(fetched, 'the fetch of the page').toContain('no fake answer for GET http://localhost:53117/health');
    await expect.poll(() => outsideRequests(h.app), 'the fetch of the page sends nothing, and the refusal is kept')
        .toEqual(['GET http://localhost:53117/health (refused by the fetch of the page)']);

    for (const url of HTTP) expect(await xhr(h.page, url), `${url}: no answer`).toBe(0);
    expect((await outsideRequests(h.app)).sort(), 'the blocked requests').toEqual(HTTP.map(u => `GET ${u}`).sort());
    const allow53117 = h.app.evaluate(() => (globalThis as never as {__harness: {allowServerPort(p: number): void}}).__harness.allowServerPort(53117));
    await expect(allow53117, 'the main hook refuses the port of the product server').rejects.toThrow(/never the port of the product server/);
});

test('T-PLAY-107 (B) a blocked request that the test does not take fails the test at the close of the app', async ({harness: h}) => {
    test.fail(true, 'the close of the app must fail this test with the blocked request');
    expect(await xhr(h.page, HTTP[0]), 'no answer').toBe(0);
});

test('T-PLAY-108 a WebSocket to port 53117 is blocked and reported', async ({harness: h}) => {
    for (const url of WS) {
        const events = await h.page.evaluate(u => new Promise<string[]>(resolve => {
            const seen: string[] = [];
            const ws = new WebSocket(u);
            ws.onopen = () => seen.push('open');
            ws.onerror = () => seen.push('error');
            ws.onclose = () => resolve([...seen, 'close']);
        }), url);
        expect(events, `${url}: never open`).toEqual(['error', 'close']);
    }
    expect((await outsideRequests(h.app)).sort(), 'the blocked WebSockets').toEqual(WS.map(u => `GET ${u}`).sort());
});
