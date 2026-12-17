// Bundle with esbuild --bundle --platform=node --format=cjs, then node --test.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {certifyTexts} from '@/certify-app/texts';

// Each text that names the app takes the app's name (C14): no text of one app shows in another.
test('every text of the certify screens names the app that gives its name, and no other', () => {
    // The texts; the functions are called below.
    const all = (value: unknown): string[] => typeof value === 'string' ? [value]
        : value && typeof value === 'object' ? Object.values(value).flatMap(all) : [];
    const skellycam = all(certifyTexts('SkellyCam')).join('\n');
    assert.ok(!/freemocap/i.test(skellycam), skellycam.match(/.*freemocap.*/i)?.[0]);
    assert.match(skellycam, /Certify SkellyCam on this system/);
    assert.match(skellycam, /Checks the cameras and runs SkellyCam's own checks/);
    assert.ok(!/execution provider/.test(skellycam), 'the default optional line names no GPU execution provider');
    assert.equal(certifyTexts('SkellyCam', 'Its own line.').startCheck.optional, 'Its own line.');
    const texts = certifyTexts('SkellyCam');
    assert.equal(texts.sendAndOpenLabel(2), 'Send reports and open SkellyCam');
    assert.equal(texts.cameraReasons['no-permission'], 'SkellyCam has no camera permission');
    assert.equal(texts.pendingSummary([{report_id: 'r', has_failure: true}]), 'Share 1 report with SkellyCam, 1 with a failure');
    assert.equal(texts.footerActionText('submit', 1), 'Send report and open SkellyCam sends this report to the SkellyCam team as a public issue on GitHub.');
    assert.equal(texts.checkWatch.serverStopped, 'The server stopped. Restart SkellyCam and try again.');
});
