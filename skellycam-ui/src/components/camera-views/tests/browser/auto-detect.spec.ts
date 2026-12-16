// Component test T-REQ-209 (specs/camera-requests.md 1.8, CR17 of the user, ADR-32PN): at a connect with an empty
// camera list, the UI sends one automatic Detect (the effect of the overlay of the camera page), not one more from the
// camera list; later live states send none. The harness page `preview` with `requests`: the real provider connects to
// ui_server.py; the page answers each Detect with no camera.
import {expect} from '@playwright/test';
import {sleep, test} from './preview-kit.ts';

test('T-REQ-209 one automatic Detect at a connect with an empty list; none at the later live states', async ({preview}) => {
    const server = await preview.server({cameras: []});
    const {page} = await preview.open(server, [], {requests: true});
    await expect.poll(() => page.evaluate(() => window.preview.detectUrls.length), {timeout: 15_000}).toBeGreaterThan(0);
    await sleep(1500);   // the live states of the server go on
    const urls = await page.evaluate(() => window.preview.detectUrls);
    expect(urls.length, 'one automatic Detect, not one from the overlay and one from the camera list').toBe(1);
    expect(urls[0], 'an automatic Detect does not say that the user started it').not.toContain('user_act');
});
