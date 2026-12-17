// T-PKG-14 of specs/shared-packages.md 9: the reporting switch of @skellycam/certify (5.4, ADR-H30H) in the SkellyCam
// app and in a host of the FreeMoCap form, on and off, on the harness page `certify`
// (src/components/certification/tests/harness/certify/page.tsx).
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';
import type {StartOptions} from '../harness/certify/page.tsx';

async function withPage(options: StartOptions, run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-certify-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'certify');
        app = launched.app;
        await launched.page.setViewportSize({width: 1280, height: 900});
        await launched.page.evaluate(o => window.certify.start(o), options);
        await runLogged('certify', launched.page, run);
    } finally {
        await app?.close();
        rmSync(root, {recursive: true, force: true});
    }
}

const requests = (page: Page) => page.evaluate(() => window.certify.requests);
const reportRoutes = async (page: Page) => (await requests(page)).filter(r => /\/certify\/(hand_in|full_benchmark)/.test(r.path)).map(r => `${r.method} ${r.path}`);
const dialog = (page: Page, app: string) => page.getByRole('dialog', {name: `Certify ${app} on this system`});
const HIDDEN = ['View reports', 'Do not send + Continue', 'Send reports + Continue', 'Run a full benchmark'];

for (const app of ['skellycam', 'freemocap'] as const) {
    const name = app === 'skellycam' ? 'SkellyCam' : 'FreeMoCap';
    // The SkellyCam glue names the host of a server that is not on this machine (the harness server is no-server.invalid).
    const at = app === 'skellycam' ? ' @ h' : '';

    for (const reporting of [false, undefined]) {
        test(`T-PKG-14 ${name}, reporting ${reporting ?? 'not in the state'}: no hand-in, no full benchmark and no count on the button; the start check and Check now work`, async () => {
            await withPage({app, reporting}, async page => {
                // ADR-P1MS: no relay address, no button (the host still opens the dialog by its own event).
                await expect(page.getByRole('button', {name: /^Certification/})).toHaveCount(0);
                await page.evaluate(() => window.certify.open());
                const shown = dialog(page, name);
                await expect(shown.getByRole('button', {name: 'Run quick checks'})).toBeVisible();
                await expect(shown.getByText('1 check, about 30 seconds')).toBeVisible();
                if (app === 'freemocap') {
                    await expect(shown.getByText('Model files'), 'beforeStartCheck').toBeVisible();
                    await expect(shown.getByText('GPU execution providers'), 'extraSections').toBeVisible();
                }
                for (const text of HIDDEN) await expect(page.getByRole('button', {name: text}), text).toHaveCount(0);
                await expect(page.getByText(`Help ${name} by sharing your (anonymous) results`)).toHaveCount(0);
                await expect(page.getByText(/we'd really appreciate/)).toHaveCount(0);
                // A route with no fake answer would show an error line (a 404 of the harness)
                await expect(shown.getByText(/no fake answer|Could not/)).toHaveCount(0);

                await shown.getByRole('button', {name: 'Run quick checks'}).click();
                await expect.poll(async () => (await requests(page)).filter(r => r.method === 'POST' && r.path.endsWith('/certify/start_check')))
                    .toHaveLength(1);
                await shown.getByRole('button', {name: 'Continue'}).click();
                await expect(shown).toHaveCount(0);

                await page.evaluate(() => window.certify.refuseCamera());
                await page.getByRole('dialog', {name: 'New camera model'}).getByRole('button', {name: 'Check now'}).click();
                await expect.poll(async () => (await requests(page)).filter(r => r.method === 'POST' && r.path.endsWith('/certify/start_check')).at(-1)?.body)
                    .toEqual({cameras: ['cam.media-foundation.046d-085c.0'], only_cameras: true});

                await page.waitForTimeout(300);  // a request of an effect would be sent by now
                expect(await reportRoutes(page), 'no request to a route that answers 409 reporting-off').toEqual([]);
            });
        });
    }

    test(`T-PKG-14 ${name}: the title of the dialog has the left edge of its text`, async () => {
        await withPage({app, reporting: true}, async page => {
            await page.getByRole('button', {name: /^Certification/}).click();
            const shown = dialog(page, name);
            await expect(shown).toBeVisible();
            const edges = await shown.evaluate(panel => {
                const left = (element: Element | null) => element!.getBoundingClientRect().left;
                return {title: left(panel.querySelector('.modal-header p')), body: left(panel.querySelector('.modal-body p'))};
            });
            expect(edges.title).toBe(edges.body);
        });
    });

    test(`T-PKG-14 ${name}, reporting on: the hand-in, the full benchmark and the count show, and a snapshot that turns it off hides them at once`, async () => {
        await withPage({app, reporting: true}, async page => {
            const button = page.getByRole('button', {name: /^Certification/});
            await expect(button).toHaveText(`Certification · 1 failure to file · camera not checked${at}`);
            await button.click();
            const shown = dialog(page, name);
            for (const text of HIDDEN) await expect(shown.getByRole('button', {name: text}), text).toBeVisible();
            await expect(shown.getByText(`Help ${name} by sharing your (anonymous) results`)).toBeVisible();
            await expect.poll(() => reportRoutes(page)).toEqual(expect.arrayContaining(['GET /' + (app === 'skellycam' ? 'skellycam' : 'freemocap') + '/certify/hand_in']));
            expect((await reportRoutes(page)).some(r => r.includes('/certify/full_benchmark/plan')), 'the plan of the full benchmark').toBe(true);

            await page.evaluate(() => window.certify.reporting(false));
            for (const text of HIDDEN) await expect(shown.getByRole('button', {name: text}), text).toHaveCount(0);
            await expect(shown.getByRole('button', {name: 'Continue'})).toBeVisible();
            await expect(button, 'certify off: no button').toHaveCount(0);
        });
    });
}
