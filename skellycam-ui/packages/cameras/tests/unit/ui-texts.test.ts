// Run: node --experimental-strip-types --test packages/cameras/tests/unit/ui-texts.test.ts
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const en: Record<string, string> = JSON.parse(readFileSync(new URL('../../locales/en-english.json', import.meta.url), 'utf8'));

// The audio text is an app text: its part is in src/store/slices/tests/unit/app-texts.test.ts (shared-packages.md 5.3).
test('the English texts that the user ruled, to the character (ADR-F2KY, camera-requests.md 1.5a and 1.8)', () => {
    assert.equal(en.cameraIsSlow, 'Camera is slow. Try adding more light');
    assert.equal(en.stopRecordingFirst, 'Stop the recording first');
});

test('T-PRV-57 the texts of the tile controls; the search text is the text of the owner of 2026-12-08, to the character', () => {
    assert.equal(en.autoSettingExposure, 'Auto setting exposure...');
    assert.equal(en.retryCamera, 'Retry');
    assert.equal(en.closeCamera, 'Close');
    assert.equal(en.retryCameraLabel, 'Retry {{label}}');
    assert.equal(en.closeCameraLabel, 'Close {{label}}');
});

test('T-PRV-79 the text of the start box is the text of the owner of 2026-12-16, to the character', () => {
    assert.equal(en.cameraStarting, 'Camera starting...');
});
