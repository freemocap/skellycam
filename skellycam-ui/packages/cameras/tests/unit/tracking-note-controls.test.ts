// Run: node --experimental-strip-types --test packages/cameras/tests/unit/tracking-note-controls.test.ts
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

// No React render in the node unit tests: this test reads the resolution control as text.
const source = (path: string) => readFileSync(new URL(`../../../../${path}`, import.meta.url), 'utf8');

test('T-CAP-165: the resolution control shows the tracking note and points at it (windows-capture.md 22.2, Q888)', () => {
    for (const path of ['packages/cameras/camera-views/CameraGridSettingsModal.tsx']) {
        const text = source(path);
        assert.match(text, /<TrackingNote id=\{(\w+)\}/, `${path} has no TrackingNote`);
        const id = text.match(/<TrackingNote id=\{(\w+)\}/)![1];
        assert.match(text, new RegExp(String.raw`describedBy=\{[^}]*\b${id}\b`), `${path}: the control does not point at the note`);
    }
});

// The error line is an app text: its part is in src/store/slices/tests/unit/app-texts.test.ts (shared-packages.md 5.3).
test('T-CAP-165: the note text in the three languages of the docs copies, with the numbers of English (22.2, Q900)', () => {
    for (const file of ['es-espanol.json', 'zh-CN-zhongwen.json', 'ar-arabic.json']) {
        const texts: Record<string, string> = JSON.parse(source(`packages/cameras/locales/${file}`));
        assert.ok(texts.trackingLimitedByResolution?.includes('1280 × 720'), `${file}: the note`);
    }
});
