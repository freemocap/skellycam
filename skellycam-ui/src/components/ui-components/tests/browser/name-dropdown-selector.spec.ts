// Browser tests of NameDropdownSelector inside a real Modal with a scrolling body (the harness page `dropdown`): the keys of
// a native select, the focus after a choice, Escape that closes only the list, a list that no scrolling body cuts off,
// and a string option.
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';

type Probe = {chosen: string[]; closed: number};
const probe = (page: Page) => page.evaluate(() => (window as never as {dropdown: Probe}).dropdown);

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-dropdown-'));
    let app: ElectronApplication | null = null;
    try {
        const launched = await launch(path.join(root, 'recordings'), 'dropdown');
        app = launched.app;
        await launched.page.setViewportSize({width: 1280, height: 700});
        await runLogged('dropdown', launched.page, run);
    } finally {
        await app?.close();
        rmSync(root, {recursive: true, force: true});
    }
}

test('NameDropdownSelector: arrows and Enter choose a value, and the focus returns to the button', async () => {
    await withPage(async page => {
        const button = page.getByRole('button', {name: 'Model'});
        await button.focus();
        await page.keyboard.press('ArrowDown');
        await expect(page.getByRole('listbox', {name: 'Model'})).toBeVisible();
        await page.keyboard.press('ArrowDown');
        await page.keyboard.press('Enter');
        await expect(page.getByRole('listbox')).toHaveCount(0);
        expect((await probe(page)).chosen).toEqual(['cloud']);   // the value, not the label
        await expect(button).toBeFocused();
        await expect(button).toHaveText('Cloud model');
    });
});

test('NameDropdownSelector: Escape closes only the list, and the Modal stays open', async () => {
    await withPage(async page => {
        const button = page.getByRole('button', {name: 'Model'});
        await button.focus();
        await page.keyboard.press('ArrowDown');
        await expect(page.getByRole('listbox')).toBeVisible();
        await page.keyboard.press('Escape');
        await expect(page.getByRole('listbox')).toHaveCount(0);
        await expect(page.getByRole('dialog', {name: 'Dropdown harness'})).toBeVisible();
        expect((await probe(page)).closed).toBe(0);
        await expect(button).toBeFocused();
        await page.keyboard.press('Escape');   // with no list open the Modal takes it (the harness keeps it open)
        await expect.poll(async () => (await probe(page)).closed).toBe(1);
    });
});

test('NameDropdownSelector: the list is fully visible in a scrolled Modal body, and shows the icon with its accessible text', async () => {
    await withPage(async page => {
        const button = page.getByRole('button', {name: 'Plain'});
        await button.scrollIntoViewIfNeeded();
        await button.click();
        const list = page.getByRole('listbox', {name: 'Plain'});
        await expect(list).toBeVisible();
        const box = (await list.boundingBox())!;
        const view = page.viewportSize()!;
        expect(box.y).toBeGreaterThanOrEqual(0);
        expect(box.y + box.height).toBeLessThanOrEqual(view.height);
        for (const option of await list.getByRole('option').all()) {
            const inside = await option.boundingBox();
            expect(inside!.y + inside!.height).toBeLessThanOrEqual(box.y + box.height + 1);
        }
        // The list is the topmost element at the middle of its first option, so no dialog part covers it.
        const covered = await page.evaluate(() => {
            const option = document.querySelector('[role="option"]')!.getBoundingClientRect();
            return !document.elementFromPoint(option.x + option.width / 2, option.y + option.height / 2)?.closest('[role="listbox"]');
        });
        expect(covered).toBe(false);
        await page.keyboard.press('Escape');
        await page.getByRole('button', {name: 'Model'}).click();
        await expect(page.getByRole('img', {name: 'Downloaded from the cloud'})).toBeVisible();
    });
});

test('NameDropdownSelector: a string option works, by mouse and by its label as value', async () => {
    await withPage(async page => {
        const button = page.getByRole('button', {name: 'Plain'});
        await button.scrollIntoViewIfNeeded();
        await button.click();
        await page.getByRole('option', {name: 'beta'}).click();
        expect((await probe(page)).chosen).toEqual(['beta']);
        await expect(button).toHaveText('beta');
        await expect(button).toBeFocused();
    });
});
