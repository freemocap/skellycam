// Browser tests of the shared controls in a dialog (the harness page `dropdown`): the small buttons of a footer have one
// height, so a footer that swaps a button does not move; a disabled Checkbox is dimmed by colour, not by opacity
// (skellycam-ui/AGENTS.md "Disabled").
import {expect, test} from '@playwright/test';
import type {ElectronApplication, Page} from '@playwright/test';
import {mkdtempSync, rmSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {launch, runLogged} from '@skellycam/player/tests/browser/harness.ts';

async function withPage(run: (page: Page) => Promise<void>): Promise<void> {
    const root = mkdtempSync(path.join(os.tmpdir(), 'skellycam-style-'));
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

test('the secondary, primary and plain small buttons have one height', async () => {
    await withPage(async page => {
        const heights = await page.evaluate(() => ['.probe-secondary', '.probe-accent', '.probe-plain']
            .map(selector => document.querySelector(selector)!.getBoundingClientRect().height));
        expect(new Set(heights).size, `heights ${heights.join(', ')}`).toBe(1);
    });
});

test('a disabled Checkbox is dimmed by colour: no opacity, its box, mark and label take the disabled text colour', async () => {
    await withPage(async page => {
        const styles = await page.evaluate(() => {
            const probe = document.createElement('span');
            probe.style.color = 'var(--color-text-disabled)';
            document.body.append(probe);
            const disabledColor = getComputedStyle(probe).color;
            probe.remove();
            const of = (label: Element) => {
                const input = label.querySelector('input')!;
                return {labelOpacity: getComputedStyle(label).opacity, inputOpacity: getComputedStyle(input).opacity,
                        text: getComputedStyle(label.querySelector('p')!).color,
                        border: getComputedStyle(input, '::after').borderTopColor,
                        mark: getComputedStyle(input, '::before').backgroundColor};
            };
            const [enabled, disabled] = [...document.querySelectorAll('label.checkbox')].map(of);
            return {disabledColor, enabled, disabled};
        });
        expect(styles.disabled.labelOpacity).toBe('1');
        expect(styles.disabled.inputOpacity).toBe('1');
        expect(styles.disabled.text).toBe(styles.disabledColor);
        expect(styles.disabled.border).toBe(styles.disabledColor);
        expect(styles.disabled.mark).toBe(styles.disabledColor);
        expect(styles.enabled.text, 'an enabled box keeps its colour').not.toBe(styles.disabledColor);
    });
});
