// Bundled by tools/test-sdk-integration.mjs, then node --test.
// The pop-up of an unchecked camera model (ADR-E9BT): its texts, "Not now", "Check now" and each end
// of the check, the close at a new server identity, the button mark and the cameras of "Run quick checks".
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {renderToStaticMarkup} from 'react-dom/server';
import {certificationButtonSuffix} from '@/certify-app/certification-hand-in';
import {requestStartCheck} from '@/certify-app/start-check';
import {StartCheckSection} from '@/certify-app/StartCheckSection';
import {certifyTexts} from '@/certify-app/texts';
import {UncheckedCameraDialog} from '@/certify-app/UncheckedCameraDialog';
import {CheckNowFlow, checkNowEnd, stillUnchecked, type NotNowModel} from '@/certify-app/unchecked-camera';
import type {UncheckedModel} from '@/certify-app/types';
import {certification, freemocapApp, inApp, skellycamApp} from './test-apps';

const LABEL = 'cam.media-foundation.046d-085c.0';
const C922: UncheckedModel = {device: '046d:085c', product: 'C922 Pro Stream Webcam', name: 'Logitech C922', camera_ids: ['a']};
const KIYO: UncheckedModel = {device: '1532:0e05', product: null, name: 'Razer Kiyo Pro', camera_ids: ['b']};
const unchecked = (models: UncheckedModel[] = [C922]) => models.map((model, index) =>
    ({device: model.device, product: model.product ?? undefined, name: model.name!, label: index ? `cam.x.${index}.0` : LABEL,
        camera_ids: model.camera_ids!, not_now: false}));
const state = (fields: object = {}) => certification({unchecked_cameras: unchecked(), ...fields});
const RUN = {level: 'quick', items: [], state: 'running', done: 1, total: 4, cameras_only: true};
const texts = certifyTexts('FreeMoCap');
const text = (html: string) => html.replace(/<[^>]+>/g, ' ').replace(/&quot;/g, '"').replace(/\s+/g, ' ');

/** A flow with a fake start request (it records its body) and the calls of `turnOn`. */
function flow(models: UncheckedModel[] = [C922], answer: {code?: string; text: string} | null = null) {
    const turnOns: NotNowModel[][] = [];
    const requests: {url: string; body: unknown}[] = [];
    const request = (async (url: string, init?: RequestInit) => {
        requests.push({url, body: init?.body ? JSON.parse(String(init.body)) : undefined});
        return answer ? new Response(JSON.stringify({detail: {code: answer.code, message: answer.text}}), {status: 409})
            : new Response('{}', {status: 202});
    }) as typeof fetch;
    const checkNow = new CheckNowFlow({serverKey: 'k1', models, texts, turnOn: models => turnOns.push(models),
        start: labels => requestStartCheck('http://server.invalid/freemocap', request, {}, {cameras: labels, onlyCameras: true})});
    return {checkNow, turnOns, requests};
}

/** A check that runs, then ends with `results` in the state. */
async function ended(results: object[], fields: object = {}, models?: UncheckedModel[]) {
    const run = flow(models);
    await run.checkNow.checkNow(state());
    run.checkNow.observe(state({run: RUN}), 'k1');
    assert.equal(run.turnOns.length, 0, 'nothing turns on while the check runs');
    run.checkNow.observe(state({camera_results: results, ...fields}), 'k1');
    return run;
}

test('the pop-up names the models and the app; "Not now" turns them on once', () => {
    const html = renderToStaticMarkup(inApp(freemocapApp(state()),
        <UncheckedCameraDialog open models={[C922, KIYO]} turnOn={() => undefined} onClose={() => undefined}/>));
    assert.match(text(html), /New camera model/);
    assert.match(text(html), /FreeMoCap has not checked Logitech C922 and Razer Kiyo Pro on this system yet\. The check takes about 30 seconds\. Then the cameras turn on\./);
    assert.match(text(html), /"Not now" turns the cameras on at once\. FreeMoCap does not ask about this model again until FreeMoCap restarts\./);
    assert.match(text(html), /Not now.*Check now/);
    const {checkNow, turnOns} = flow([C922, KIYO]);
    checkNow.notNow();
    checkNow.notNow();
    assert.deepEqual(turnOns, [[{device: '046d:085c', product: 'C922 Pro Stream Webcam'}, {device: '1532:0e05', product: null}]]);
    assert.equal(checkNow.phase.kind, 'closed');
});

test('a second app names itself in the pop-up', () => {
    const html = renderToStaticMarkup(inApp(skellycamApp(state()),
        <UncheckedCameraDialog open models={[C922]} turnOn={() => undefined} onClose={() => undefined}/>));
    assert.match(text(html), /SkellyCam has not checked Logitech C922/);
    assert.ok(!/FreeMoCap/.test(html));
});

test('"Check now" starts the camera part for the labels of the state, with no plan request, and turns on once at a pass or a fail', async () => {
    for (const result of ['pass', 'fail']) {
        const {checkNow, turnOns, requests} = flow();
        await checkNow.checkNow(state());
        assert.deepEqual(requests, [{url: 'http://server.invalid/freemocap/certify/start_check', body: {cameras: [LABEL], only_cameras: true}}]);
        assert.equal(checkNow.phase.kind, 'running');
        checkNow.observe(state({run: RUN}), 'k1');
        checkNow.observe(state({run: {...RUN, state: 'cleaning-up'}}), 'k1');
        assert.equal(checkNow.phase.kind, 'running', 'a run that cleans up still runs');
        checkNow.observe(state({camera_results: [{package: 'skellycam', result}]}), 'k1');
        checkNow.observe(state({camera_results: [{package: 'skellycam', result}]}), 'k1');
        assert.deepEqual(turnOns, [[]]);
        assert.equal(checkNow.phase.kind, 'closed');
    }
});

test('a cancel, a crash, an error and a refusal turn nothing on', async () => {
    const cancelled = await ended([{package: 'skellycam', result: 'not-run', reason: 'cancelled'}]);
    assert.deepEqual(cancelled.turnOns, []);
    assert.deepEqual(cancelled.checkNow.phase, {kind: 'ended', end: {kind: 'cancelled', text: 'The check was cancelled. The cameras are still off.'}});
    for (const results of [[{result: 'crashed', reason: 'exit-code-1'}], [{package: 'skellycam', result: 'error', reason: 'OSError'}]]) {
        const run = await ended(results, {}, [C922, KIYO]);
        assert.deepEqual(run.turnOns, []);
        assert.deepEqual(run.checkNow.phase, {kind: 'ended', end: {kind: 'stopped-badly', text:
            'The check stopped before it ended. FreeMoCap keeps the Logitech C922 and Razer Kiyo Pro cameras off. Unplug them and plug them in again, then turn them on.'}});
    }
    const refused = flow([C922], {code: 'pipelines-running', text: 'The quick check cannot start while other work runs: the open cameras (press Close to turn them off). Stop it first.'});
    await refused.checkNow.checkNow(state());
    assert.deepEqual(refused.checkNow.phase, {kind: 'ask', refusal: 'The quick check cannot start while other work runs: the open cameras (press Close to turn them off). Stop it first.'});
    assert.deepEqual(refused.turnOns, []);
});

test('after a cancel the answers follow the unchecked list of the server', () => {
    assert.equal(stillUnchecked(state(), [C922]), true, 'still unchecked: "Check now" and "Not now"');
    assert.equal(stillUnchecked(state({unchecked_cameras: []}), [C922]), false, 'the cancel wrote a row: "Turn cameras on" and "Close"');
    assert.equal(stillUnchecked(state(), [KIYO]), false);
});

test('a hung camera is named; two held cameras of one model name the model', () => {
    const one = checkNowEnd([{package: 'skellycam', result: 'fail', camera_outcome: 'warning',
        cameras: [{name: 'Logitech C922', reason: 'camera-wedged', label: LABEL}, {name: 'Razer Kiyo Pro', reason: 'rate-low'}]}], [C922], texts);
    assert.deepEqual(one, {kind: 'hung', text: 'Camera Logitech C922 stopped responding in the check. Unplug it and plug it in again, then turn it on. The other cameras are on.'});
    const two = checkNowEnd([{package: 'skellycam', result: 'fail', cameras: [{name: 'Logitech C922', reason: 'camera-wedged', label: LABEL},
        {name: 'Logitech C922', reason: 'camera-wedged', label: 'cam.media-foundation.046d-085c.1'}]}], [C922], texts);
    assert.deepEqual(two, {kind: 'hung', text: 'A Logitech C922 camera stopped responding in the check. FreeMoCap keeps each Logitech C922 camera off. Unplug them and plug them in again, then turn them on.'});
});

test('a hung camera turns the other cameras on once and keeps the pop-up with its text', async () => {
    const run = await ended([{package: 'skellycam', result: 'pass', cameras: [{name: 'Logitech C922', reason: 'camera-wedged', label: LABEL}]}]);
    assert.deepEqual(run.turnOns, [[]]);
    assert.equal(run.checkNow.phase.kind, 'ended');
});

test('a new server identity closes the pop-up, and a late end of the old run turns nothing on', async () => {
    const {checkNow, turnOns} = flow();
    await checkNow.checkNow(state());
    checkNow.observe(state({run: RUN}), 'k1');
    checkNow.observe(certification({}), 'k2');
    assert.equal(checkNow.phase.kind, 'closed');
    checkNow.observe(state({camera_results: [{package: 'skellycam', result: 'pass'}]}), 'k1');
    checkNow.notNow();
    assert.deepEqual(turnOns, []);
});

test('the button mark follows the unchecked list of the server only, also after "Not now"', () => {
    assert.equal(certificationButtonSuffix(state(), false), '· camera not checked');
    assert.equal(certificationButtonSuffix(state({unchecked_cameras: [{...unchecked()[0], not_now: true}]}), false), '· camera not checked');
    assert.equal(certificationButtonSuffix(state({unchecked_cameras: []}), false), '');
    assert.equal(certificationButtonSuffix(state({pending_reports: [{report_id: 'r', has_failure: true}]}), false), '· 1 failure to file · camera not checked');
    assert.equal(texts.uncheckedCamera.buttonMark, '· camera not checked');
});

test('"Run quick checks" sends the unchecked labels of the plan; "Check all cameras again" sends no cameras', async () => {
    const bodies: unknown[] = [];
    const request = (async (_: string, init?: RequestInit) => {
        bodies.push(JSON.parse(String(init?.body)));
        return new Response('{}', {status: 202});
    }) as typeof fetch;
    await requestStartCheck('http://server.invalid/freemocap', request, {blenderExePath: null}, {cameras: [LABEL]});
    await requestStartCheck('http://server.invalid/freemocap', request, {blenderExePath: null}, {cameras: []});
    await requestStartCheck('http://server.invalid/freemocap', request, {blenderExePath: null});
    assert.deepEqual(bodies, [{blenderExePath: null, cameras: [LABEL]}, {blenderExePath: null, cameras: []}, {blenderExePath: null}]);
    const html = renderToStaticMarkup(inApp(freemocapApp(state()), <StartCheckSection/>));
    assert.match(html, /quaternary[^>]*>(?:(?!<\/button>).)*Check all cameras again/s);
});

test('a camera-only run shows in the camera row only; the other rows keep their result', () => {
    const html = renderToStaticMarkup(inApp(freemocapApp(certification({run: {...RUN, package: 'skellycam'},
        start_results: [{package: 'skellycam', result: 'pass'}, {package: 'freemocap', result: 'pass'}, {package: 'skellytracker', result: 'fail', reason: 'x'}]})),
    <StartCheckSection/>));
    assert.match(text(html), /skellycam .* Running, 1 of 4 .*freemocap .* Pass .*skellytracker .* Fail: x/);
});

