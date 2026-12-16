// The benchmark T-PLAY-106 (specs/player.md 11.3, 12.3; ADR-ASB7): 8 tiles at 1080p30 and 1080p60, with no callback
// and with the FreeMoCap skeleton callback and its drawData for each frame (tests/bench/freemocap/). It runs by hand
// on the Windows test machine (playwright.player-bench.config.ts), not in CI and not in a test tier:
// `npx vite build -c vite.player-harness.config.ts`, then
// `npx playwright test -c playwright.player-bench.config.ts packages/player/tests/bench/tile-overlay.bench.ts`.
// It writes its result as JSON to PLAYER_BENCH_OUT. A missed limit is a soft failure: it goes to the user.
//
// The tiles alone: no server and no websocket, so Playwright stays attached (the overflow of Q869 came from the
// websocket frames). The main-thread share is TaskDuration of the page through CDP, as B-3 of preview-4b.md 6.3,
// with its limit 0.5 (ADR-0ZKW). The callback time is measured in the page around the callback: the tile timings
// have no step of their own for it (capture-timings.md 7).
import {expect} from '@playwright/test';
import {mkdirSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {harnessTest} from '../browser/harness.ts';

const test = harnessTest('harness');
const UI = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const OUT = process.env.PLAYER_BENCH_OUT ?? path.join(UI, 'test-results', 'player-bench', 'results');
const RUNS = 3;
const WARMUP_MS = 2_000;
const MEASURE_MS = 60_000;
const LIMIT = 0.5;

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));
const median = (values: number[]) => {
    const s = [...values].sort((a, b) => a - b);
    return s.length ? (s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2) : NaN;
};

test('T-PLAY-106 8 tiles at 1080p30 and 1080p60 with the FreeMoCap skeleton callback and its drawData for each frame', async ({harness: h}) => {
    test.setTimeout(60 * 60_000);
    await h.requireProduct();
    await h.app.evaluate(({BrowserWindow}) => BrowserWindow.getAllWindows()[0].setContentSize(2100, 560));
    const setup = await h.page.evaluate(() => window.bench.overlaySetup(8, 1920, 1080));
    const refresh = await h.app.evaluate(({screen}) => screen.getPrimaryDisplay().displayFrequency);
    const cdp = await h.page.context().newCDPSession(h.page);
    await cdp.send('Performance.enable');
    const taskDuration = async () => (await cdp.send('Performance.getMetrics')).metrics.find(m => m.name === 'TaskDuration')?.value ?? NaN;

    const cases: Record<string, unknown> = {};
    const summary: Record<string, {taskDurationShare: number; callbackP95: number | null; callbackShare: number | null; minDrawnPerSecond: number}> = {};
    for (const fps of [30, 60]) {
        for (const withCallback of [false, true]) {
            const runs = [];
            for (let i = 0; i < RUNS; i++) {
                await h.page.evaluate(([f, c]) => window.bench.overlayStart(f, c), [fps, withCallback] as const);
                await sleep(WARMUP_MS);
                const t0 = await taskDuration();
                await h.page.evaluate(() => window.bench.measureStart());
                await sleep(MEASURE_MS);
                const r = await h.page.evaluate(() => window.bench.overlayStop());
                const t1 = await taskDuration();
                runs.push({...r, taskDurationShare: (t1 - t0) / r.seconds, minDrawnPerSecond: Math.min(...r.drawn) / r.seconds});
                await sleep(500);   // the last updates end
            }
            const id = `${fps}fps_${withCallback ? 'callback' : 'none'}`;
            cases[id] = runs;
            summary[id] = {
                taskDurationShare: median(runs.map(r => r.taskDurationShare)),
                callbackP95: withCallback ? median(runs.map(r => r.callback?.p95 ?? NaN)) : null,
                callbackShare: withCallback ? median(runs.map(r => r.callback?.share ?? NaN)) : null,
                minDrawnPerSecond: median(runs.map(r => r.minDrawnPerSecond)),
            };
        }
    }
    mkdirSync(OUT, {recursive: true});
    writeFileSync(path.join(OUT, 'T-PLAY-106.json'), JSON.stringify({id: 'T-PLAY-106', at: new Date().toISOString(), platform: process.platform,
        result: {refresh, setup, summary, cases}}, null, 2));
    for (const fps of [30, 60]) {
        expect.soft(summary[`${fps}fps_callback`].taskDurationShare, `TaskDuration share at ${fps} fps with the callback at most ${LIMIT} (CDP)`).toBeLessThanOrEqual(LIMIT);
    }
});
