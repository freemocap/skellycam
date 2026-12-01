// Component tests of the host view with today's PlaybackControls, from the second UI review (ADR-H6MG):
// T-PLAY-98 ("Rec: fps" with at most 2 decimals, specs/player.md 8.4) and the playback part of T-REQ-107 (each
// tooltip of the controls in the one layer, inside the window, at a hover and at a focus; specs/camera-requests.md
// 1.8). The host view hides the sync info (`hideSyncInfo`), so it has 7 controls with a tooltip and no prompt: the
// camera-list part of T-REQ-107 checks the PromptTooltip.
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
    await mount(h, 'rate_three_decimals', [25033, 1000]);  // the reader keeps 25.033 (3 decimals, 8.4)
    await expect(h.page.locator('.playback-timeline-frame-counter')).toContainText('Rec: 25.03 fps');
    await h.page.evaluate(() => window.host.unmount());
    await mount(h, 'rate_30', [30, 1]);
    await expect(h.page.locator('.playback-timeline-frame-counter')).toContainText('Rec: 30 fps');
});

test('T-REQ-107 each tooltip of the playback controls shows in the layer, inside the window, at a hover and at a focus', async ({harness: h}) => {
    test.setTimeout(180_000);
    await mount(h, 'tooltips', [30, 1]);
    const page = h.page;
    const faults: string[] = [];
    for (const width of [800, 1280]) {
        await page.setViewportSize({width, height: 800});
        await page.waitForTimeout(200);
        const r = await walkTooltips(page, `${width} px`);
        expect(r.hosts, `${width} px: the controls with a tooltip (loop, start, back, play, next, end, settings)`).toBeGreaterThanOrEqual(7);
        faults.push(...r.faults);
    }
    expect(faults, faults.join('\n')).toEqual([]);
});
