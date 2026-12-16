// Run: node --experimental-strip-types --test src/store/slices/cameras/tests/unit/unchecked-gate.test.ts
// T-CERT-376 to T-CERT-379: the glue of the pop-up of an unchecked camera model (specs/certify.md 22.4 item 6, 22.6;
// camera-requests.md 1.8).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const source = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');
const MODEL = { device: 'feed:0001', product: null, name: 'Cam', camera_ids: ['c1', 'c2'] };
const NOT_NOW = { device: 'feed:0001', product: null };

test('T-CERT-376: the models of a 409 camera-unchecked, and the "Not now" fields of a request', async () => {
    const { uncheckedRefusal, withNotNow } = await import('../../unchecked-gate.ts');
    const detail = { code: 'camera-unchecked', models: [MODEL], message: 'Certify did not check these camera models' };
    assert.deepEqual(uncheckedRefusal(409, { detail }), [MODEL]);
    assert.equal(uncheckedRefusal(409, { detail: { code: 'quick-check-running', message: 'x' } }), null);
    assert.equal(uncheckedRefusal(422, { detail }), null);
    assert.equal(uncheckedRefusal(409, null), null);
    assert.equal(uncheckedRefusal(409, { detail: { ...detail, models: [] } }), null);
    const body = { camera_configs: {}, retry_camera_ids: [] };
    assert.deepEqual(withNotNow(body, []), body);
    assert.deepEqual(withNotNow(body, [NOT_NOW]), { ...body, unchecked: 'not-now', not_now_models: [NOT_NOW] });
});

test('T-CERT-377: a gate refusal of a tick puts back each other sent camera; the error line shows the sentence', async () => {
    const { pendingAfterReject } = await import('../../camera-updates.ts');
    const { errorDetail } = await import('../../../error-detail.ts');
    assert.deepEqual(pendingAfterReject(['d'], ['a', 'c1', 'b'], 'camera-unchecked', [MODEL]), ['d', 'a', 'b']);
    assert.deepEqual(pendingAfterReject([], ['c1'], 'camera-unchecked', [MODEL]), [], 'the refused tick is not sent again');
    assert.deepEqual(pendingAfterReject(['c'], ['a', 'b'], '409'), ['c', 'a', 'b'], 'another 409 goes again as before');
    assert.deepEqual(pendingAfterReject(['c'], ['a'], '422'), ['c']);
    assert.equal(errorDetail({ detail: { code: 'camera-unchecked', message: 'Check them, or select Not now.', models: [] } },
                             'Conflict'), 'Check them, or select Not now.');
});

test('T-CERT-378: one pop-up for each refusal of a current request, its close, and its turn-on', async () => {
    const { promptAfterEvent, promptClosed, turnOnRequest, uncheckedEventDetail } = await import('../../unchecked-gate.ts');
    const first = promptAfterEvent(null, [MODEL]);
    const second = promptAfterEvent(first, [MODEL]);
    assert.deepEqual(first.models, [MODEL]);
    assert.notEqual(first.key, second.key, 'each refusal mounts a new pop-up');
    assert.deepEqual(promptClosed(second), { ...second, models: [] });
    assert.equal(promptClosed(null), null);
    assert.deepEqual(turnOnRequest([NOT_NOW]), { kind: 'connect', notNowModels: [NOT_NOW] },
                     'a fresh Connect of each selected camera with the current settings, never a saved body');
    assert.deepEqual(turnOnRequest([]), { kind: 'connect', notNowModels: [] });
    assert.deepEqual(uncheckedEventDetail(Object.assign(new Error('x'), { models: [MODEL] }), true), { models: [MODEL] });
    assert.equal(uncheckedEventDetail(Object.assign(new Error('x'), { models: [MODEL] }), false), null,
                 'the late answer of an obsolete request opens no pop-up');
    assert.equal(uncheckedEventDetail(new Error('x'), true), null);

    // AppContent mounts the prompt inside the certify provider and outside the inert part of the app
    const app = source('../../../../../layout/AppContent.tsx');
    const at = app.indexOf('<UncheckedCameraPrompt/>');
    const inert = app.indexOf('<div inert={locked}>');
    assert.ok(at > 0, 'the prompt is mounted');
    assert.ok(at > app.indexOf('<SkellycamCertifyApp>') && at < app.indexOf('</SkellycamCertifyApp>'));
    assert.ok(inert > 0 && !(at > inert && at < app.indexOf('</div>', inert)), 'not in the inert div');
});

test('T-CERT-379: the apply thunk announces a refusal of the gate, keeps its models and sends "Not now"', () => {
    const thunks = source('../../cameras-thunks.ts');
    assert.match(thunks, /withNotNow\(applyRequestBody\(configs, cameras, retry\), notNowModels\)/);
    assert.match(thunks, /uncheckedRefusal\(response\.status, body\)/);
    assert.match(thunks, /models \? \{ code: CAMERA_UNCHECKED, models \} : \{ code: String\(response\.status\) \}/);
    assert.match(thunks, /applyConfigs\(configs, getState\(\)\.cameras\.cameras, retry, false, notNowModels\)/);
    assert.match(thunks, /applyConfigs\(all, getState\(\)\.cameras\.cameras, \[\], true, notNowModels\)/);
    assert.match(thunks, /new CustomEvent\(CAMERA_UNCHECKED_EVENT/);
    assert.match(thunks, /uncheckedEventDetail\(error, current\(/);
    assert.match(thunks, /serializeError: serializeRefusal/);
    const slice = source('../../cameras-slice.ts');
    assert.match(slice, /pendingAfterReject\(state\.selectionPending, state\.selectionSending, action\.error\.code, action\.error\.models\)/);
    const prompt = source('../../../../../components/certification/UncheckedCameraPrompt.tsx');
    assert.match(prompt, /camerasConnectOrUpdate\(turnOnRequest\(notNowModels\)\)/);
    assert.match(prompt, /addEventListener\(CAMERA_UNCHECKED_EVENT/);
    assert.match(prompt, /key=\{prompt\.key\}/);
});
