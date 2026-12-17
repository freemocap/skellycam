// Run: node --experimental-strip-types --test src/store/slices/tests/unit/app-texts.test.ts
// The app parts of two tests of @skellycam/cameras that read app locale texts (shared-packages.md 5.3, 8.1): the texts
// of the camera module are in packages/cameras/locales/, these stay in the app locale files.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const locale = (file: string): Record<string, string> =>
    JSON.parse(readFileSync(new URL(`../../../../i18n/locales/${file}`, import.meta.url), 'utf8'));

test('the English texts that the user ruled, to the character (ADR-F2KY, camera-requests.md 1.5a and 1.8)', () => {
    assert.equal(locale('en-english.json').audioNotAvailableYet, 'Audio recording is not available yet.');
});

test('T-CAP-165: the error line text in the three languages of the docs copies, with the numbers of English (22.2, Q900)', () => {
    for (const file of ['es-espanol.json', 'zh-CN-zhongwen.json', 'ar-arabic.json']) {
        assert.ok(locale(file).smallestSizeIs640x360?.includes('640 × 360'), `${file}: the error line`);
    }
});
