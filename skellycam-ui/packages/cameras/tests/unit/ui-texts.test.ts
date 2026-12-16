// Run: node --experimental-strip-types --test src/store/slices/cameras/tests/unit/ui-texts.test.ts
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const en: Record<string, string> = JSON.parse(readFileSync(new URL('../../../../../i18n/locales/en-english.json', import.meta.url), 'utf8'));

test('the English texts that the user ruled, to the character (ADR-F2KY, camera-requests.md 1.5a and 1.8)', () => {
    assert.equal(en.cameraIsSlow, 'Camera is slow. Try adding more light');
    assert.equal(en.stopRecordingFirst, 'Stop the recording first');
    assert.equal(en.audioNotAvailableYet, 'Audio recording is not available yet.');
});

test('T-PRV-57 the texts of the tile controls; the search text is the text of the owner of 2026-12-08, to the character', () => {
    assert.equal(en.autoSettingExposure, 'Auto setting exposure...');
    assert.equal(en.retryCamera, 'Retry');
    assert.equal(en.closeCamera, 'Close');
    assert.equal(en.retryCameraLabel, 'Retry {{label}}');
    assert.equal(en.closeCameraLabel, 'Close {{label}}');
});
