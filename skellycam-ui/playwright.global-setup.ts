// Electron downloads its binary at the first require('electron') when node_modules/electron/dist is missing (after an
// npm ci). Playwright requires it in each worker, so 8 workers extracted it into one folder at once, and a launch could
// start a half-written app. This setup runs once before the workers and does the download alone.
import {createRequire} from 'node:module';

export default function globalSetup(): void {
    createRequire(import.meta.url)('electron');
}
