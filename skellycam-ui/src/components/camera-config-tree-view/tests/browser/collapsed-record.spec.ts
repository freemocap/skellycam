// ui-browser test T-REQ-208 (specs/camera-requests.md 1.8 [G2, B14]): the record button of the collapsed sidebar is
// disabled while a camera is `adjusting`, as the record button of the recording panel, and it stays enabled during a
// recording, so that a stop is always possible. The harness page `camera-list`: the tool bar in a root of its own,
// with a camera that streams; the live state comes from the test.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '../../../../player/tests/browser/harness.ts';

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-camera-list-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'camera-list');
        app = launched.app;
        await launched.page.setViewportSize({width: 1280, height: 900});
        await runLogged('camera-list', launched.page, run);
    } finally {
        await app?.close();
        rmSync(root, {recursive: true, force: true});
    }
}

test('T-REQ-208 the record button of the collapsed sidebar is disabled while a camera searches its exposure, except during a recording', async () => {
    test.setTimeout(60_000);
    await withPage(async page => {
        await page.evaluate(() => window['camera-list'].start({cameras: 2, can60: true}));
        await page.evaluate(() => window['camera-list'].collapsedToolbar());
        const record = page.locator('#collapsed-toolbar button.collapsed-start-recording-btn');
        await page.evaluate(() => window['camera-list'].liveStatus({}));
        await expect(record).toBeEnabled();
        await page.evaluate(() => window['camera-list'].liveStatus({cam1: {state: 'adjusting'}}));
        await expect(record, 'a camera searches its exposure').toBeDisabled();
        await page.evaluate(() => window['camera-list'].liveStatus({cam1: {state: 'adjusting'}}, {recording: true}));
        await expect(record, 'a stop is always possible').toBeEnabled();
        await page.evaluate(() => window['camera-list'].liveStatus({}));
        await expect(record).toBeEnabled();
    });
});
