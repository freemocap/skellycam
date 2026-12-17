// The component and electron tests of the player (specs/player.md section 12.1), the component tests of the
// step 4b preview (specs/preview-4b.md 7.4), the ui-browser tests of the camera list (specs/camera-requests.md 0),
// the tests of the shared components (ADR-M8NG) and the browser tests of the cameras and certify packages
// (specs/shared-packages.md 9). Run them with `npm run test:player:browser`, which builds the harness first.
import {defineConfig} from '@playwright/test';
import os from 'node:os';

export default defineConfig({
    testDir: '.',
    testMatch: ['packages/player/tests/browser/**/*.spec.ts', 'src/components/playback/tests/**/*.spec.ts', 'src/components/camera-views/tests/browser/**/*.spec.ts', 'src/components/camera-config-tree-view/tests/browser/**/*.spec.ts', 'src/components/ui-components/tests/browser/**/*.spec.ts', 'packages/cameras/tests/browser/**/*.spec.ts', 'src/components/certification/tests/browser/**/*.spec.ts'],
    timeout: 60_000,
    expect: {timeout: 10_000},
    // Each test launches its own Electron app with its own temporary folders, so tests run in parallel (276 s at 1 worker, 48 s at 8).
    fullyParallel: true,
    // CI: 1 on Linux, where all workers share one virtual display and a new window ends the hover of another test (Q1501);
    // 1 on macOS, where a preview test beside a second preview test on the other worker got too few frames (T-PRV-43:
    // 38 of 126, Q1658); else 2. Locally at most 8 and at most half the logical cores, so a small machine does not get
    // timing failures.
    workers: process.env.CI ? (['linux', 'darwin'].includes(process.platform) ? 1 : 2) : Math.max(1, Math.min(8, Math.floor(os.availableParallelism() / 2))),
    globalSetup: './playwright.global-setup.ts',  // the Electron download once, before the workers
    retries: 0,
    forbidOnly: !!process.env.CI,
    reporter: [['list']],
    outputDir: 'test-results/player',
});
