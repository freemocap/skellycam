// Run: node --experimental-strip-types --test src/store/slices/tests/unit/unchecked-prompt.test.ts
// The app parts of T-CERT-378 and T-CERT-379 (specs/certify.md 22.4 item 6, 22.6): the gate is in @skellycam/cameras
// (packages/cameras/tests/unit/unchecked-gate.test.ts), the prompt and its mount are in the app (shared-packages.md 5.3).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const source = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');

test('T-CERT-378: AppContent mounts the prompt inside the certify provider and outside the inert part of the app', () => {
    const app = source('../../../../layout/AppContent.tsx');
    const at = app.indexOf('<UncheckedCameraPrompt/>');
    const inert = app.indexOf('<div inert={locked}>');
    assert.ok(at > 0, 'the prompt is mounted');
    assert.ok(at > app.indexOf('<SkellycamCertifyApp>') && at < app.indexOf('</SkellycamCertifyApp>'));
    assert.ok(inert > 0 && !(at > inert && at < app.indexOf('</div>', inert)), 'not in the inert div');
});

test('T-CERT-379: the prompt sends "Not now" with a new Connect, for each refusal', () => {
    const prompt = source('../../../../components/certification/UncheckedCameraPrompt.tsx');
    assert.match(prompt, /camerasConnectOrUpdate\(turnOnRequest\(notNowModels\)\)/);
    assert.match(prompt, /addEventListener\(CAMERA_UNCHECKED_EVENT/);
    assert.match(prompt, /key=\{prompt\.key\}/);
});
