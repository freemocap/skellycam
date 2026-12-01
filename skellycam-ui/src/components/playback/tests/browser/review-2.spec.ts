// Component tests of the host view with today's PlaybackControls, from the second UI review (ADR-H6MG):
// T-PLAY-98 ("Rec: fps" with at most 2 decimals, specs/player.md 8.4) and the playback part of T-REQ-107 (each
// tooltip of the controls in the one layer, inside the window, at a hover and at a focus; the interactive
// PromptTooltip still opens inside the window and closes; specs/camera-requests.md 1.8).
import {expect} from '@playwright/test';
import {defaultTake} from '../../../../player/tests/fixtures/take.ts';
import {harnessTest} from '../../../../player/tests/browser/harness.ts';
import type {Harness} from '../../../../player/tests/browser/harness.ts';
import {walkTooltips} from '../../../ui-components/tests/harness/tooltip-walk.ts';

const test = harnessTest('host');

async function mount(h: Harness, name: string, rate: [number, number]) {
    await h.requireProduct();
    const plan = defaultTake(name, 2, 120);
    for (const cam of plan.cameras) cam.rate = rate;
    const built = h.build(plan);
    await h.page.evaluate(f => window.host.mount(f), built.dir);
    await expect(h.page.getByText(/Frame \d+ \/ 120/)).toBeVisible();
}

test('T-PLAY-98 "Rec: fps" shows at most 2 decimals and no trailing zero', async ({harness: h}) => {
    await mount(h, 'rate_ntsc', [30000, 1001]);
    await expect(h.page.locator('.playback-timeline-frame-counter')).toContainText('Rec: 29.97 fps');
    await h.page.evaluate(() => window.host.unmount());
    await mount(h, 'rate_30', [30, 1]);
    await expect(h.page.locator('.playback-timeline-frame-counter')).toContainText('Rec: 30 fps');
});

test('T-REQ-107 each tooltip of the playback controls shows in the layer, inside the window; the prompt still works', async ({harness: h}) => {
    test.setTimeout(180_000);
    await mount(h, 'tooltips', [30, 1]);
    const page = h.page;
    const faults: string[] = [];
    for (const width of [800, 1280]) {
        await page.setViewportSize({width, height: 800});
        await page.waitForTimeout(200);
        const r = await walkTooltips(page, `${width} px`);
        expect(r.hosts, `${width} px: the controls with a tooltip`).toBeGreaterThanOrEqual(8);
        faults.push(...r.faults);
    }
    expect(faults, faults.join('\n')).toEqual([]);

    // The interactive prompt of the sync info: it opens inside the window, and its close button closes it
    await page.getByTitle('Sync info').click();
    const prompt = page.locator('.prompt-tooltip-container');
    await expect(prompt).toBeVisible();
    const b = (await prompt.boundingBox())!;
    const view = await page.evaluate(() => ({width: document.documentElement.clientWidth, height: document.documentElement.clientHeight}));
    expect(b.x >= 7.5 && b.y >= 7.5 && b.x + b.width <= view.width - 7.5 && b.y + b.height <= view.height - 7.5,
        `the prompt ${JSON.stringify(b)} is inside the window ${JSON.stringify(view)}`).toBe(true);
    await prompt.locator('.icon-button').first().click();
    await expect(prompt).toHaveCount(0);
});
