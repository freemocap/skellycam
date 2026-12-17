// Bundle with esbuild --bundle --platform=node --format=cjs, then node --test.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {CERTIFICATION_TEXT} from '@/certify-app/certification-hand-in';
import {quickCheckProgressText} from '@/services/server/execution-providers';
import {planLines, requestStartCheck, requestStartCheckPlan, startCheckRowStatus, startResultLines, cameraReasonText} from '@/certify-app/start-check';
import {CAMERA_INFO_CODES} from '@/certify-app/report-markdown';
import {certifyTexts} from '@/certify-app/texts';
const START_CHECK_PACKAGES = ['skellycam', 'freemocap', 'skellytracker'];

const TEXTS = certifyTexts('FreeMoCap');
const {startCheck: START_CHECK_TEXT, cameraReasons: CAMERA_REASON_TEXT} = TEXTS;

// The quick-check rows say "N checks, about T", T rounded to the nearest 30 s and at least 30 s (ADR-2CC2).
test('each package\'s plan is one line with its checks, estimate rounded to 30 seconds, downloads and changes', () => {
    const plan = (total: number, seconds_estimate: number) =>
        ({package: 'freemocap', seconds_estimate, total, risks: [], downloads: [], system_changes: [], checks: []});
    assert.deepEqual(planLines([
        plan(1, 10), plan(2, 44), plan(3, 45), plan(4, 75), plan(5, 120),
        {package: 'skellytracker', seconds_estimate: 75, total: 6, risks: [], downloads: [{name: 'x.whl', bytes: 1_500_000}], system_changes: ['Installs X.'], checks: ['ep@1']},
        {package: 'skellytracker', seconds_estimate: 0, total: 0, risks: [], downloads: [], system_changes: [], checks: []},
    ]), ['freemocap: 1 check, about 30 seconds', 'freemocap: 2 checks, about 30 seconds','freemocap: 3 checks, about 1 minute',
        'freemocap: 4 checks, about 1 minute 30 seconds', 'freemocap: 5 checks, about 2 minutes',
        'skellytracker: 6 checks, about 1 minute 30 seconds, downloads about 2 MB, Installs X.', 'skellytracker: nothing to check']);
});

test('how the start check ended uses the quick check\'s result texts, per package', () => {
    assert.deepEqual(startResultLines([
        {package: 'freemocap', result: 'pass'}, {package: 'skellytracker', result: 'fail', reason: 'dml@x-0'},
        {package: 'skellytracker', result: 'not-run', reason: 'cancelled'}, {package: 'skellytracker', result: 'not-run', reason: 'no-check'},
        {result: 'crashed', reason: 'exit-code-3'},
    ]), [{text: 'freemocap: Quick check passed', failed: false}, {text: 'skellytracker: Quick check failed: dml@x-0', failed: true},
        {text: 'skellytracker: Quick check cancelled', failed: false}, {text: 'skellytracker: nothing to check', failed: false},
        {text: 'The check: Quick check stopped unexpectedly', failed: false}]);
});

test('a start check\'s progress names this machine and the package that runs now', () => {
    assert.equal(quickCheckProgressText({level: 'quick', items: [], state: 'running', done: 2, total: 6, package: 'freemocap',
        seconds_estimate: 120}), 'Quick check of this system (freemocap): 2 of 6 checks done, up to about 120 seconds.');
    assert.ok(Object.values(START_CHECK_TEXT).every(text => !/\bPC\b|\bdevice\b/.test(text)), 'G1: machine, never PC or device');
});

test('the start check\'s requests: the plan, an accepted start, and a refusal with the server\'s reason', async () => {
    const calls: string[] = [];
    const answer = (response: Response) => (async (input: RequestInfo | URL, init?: RequestInit) => {
        calls.push(`${init?.method ?? (input instanceof Request ? input.method : 'GET')} ${String(input instanceof Request ? input.url : input)}`);
        return response;
    }) as typeof fetch;
    assert.deepEqual(await requestStartCheckPlan('http://server.invalid/freemocap', undefined, answer(Response.json({packages: []}))), []);
    assert.equal(await requestStartCheck('http://server.invalid/freemocap', answer(Response.json({}, {status: 202}))), null);
    const sent: string[] = [];
    await requestStartCheck('http://server.invalid/freemocap', (async (input: RequestInfo | URL, init?: RequestInit) => {
        sent.push(String(init?.body ?? (input instanceof Request ? await input.text() : '')));
        return Response.json({}, {status: 202});
    }) as typeof fetch, {blenderExePath: 'C:/Blender/blender.exe'});
    assert.deepEqual(JSON.parse(sent[0]), {blenderExePath: 'C:/Blender/blender.exe'});
    assert.deepEqual(await requestStartCheck('http://server.invalid/freemocap', answer(Response.json({detail: {code: 'pipelines-running',
        message: 'A quick check cannot start while other work runs: cameras g1. Stop it first.'}}, {status: 409}))),
    {code: 'pipelines-running', text: 'A quick check cannot start while other work runs: cameras g1. Stop it first.'});
    assert.deepEqual(await requestStartCheck('http://server.invalid/freemocap', answer(new Response('oops', {status: 500}))), {code: undefined, text: 'Quick check could not start: HTTP 500'});
    assert.deepEqual(calls.map(call => call.replace(/^(GET|POST) /, '')), Array(4).fill(0).map((_, index) =>
        `http://server.invalid/freemocap/certify/start_check${index ? '' : '/plan'}`));
});

test("each package's status cell follows the current run, else how its part of the last start check ended", () => {
    const packages = ['freemocap', 'skellytracker'];
    const run = {level: 'quick', items: [], state: 'running', done: 1, total: 4};
    assert.deepEqual(startCheckRowStatus(packages, undefined, [], TEXTS).map(row => row.text), ['Waiting', 'Waiting']);
    assert.deepEqual(startCheckRowStatus(packages, undefined, [], TEXTS, false).map(row => row.text), ['Not run in this session', 'Not run in this session']);
    assert.deepEqual(startCheckRowStatus(packages, {...run, total: undefined}, [], TEXTS).map(row => row.text), ['Starting', 'Waiting']);
    assert.deepEqual(startCheckRowStatus(packages, {...run, package: 'skellytracker'}, [{package: 'freemocap', result: 'pass'}], TEXTS)
        .map(row => [row.kind, row.text]), [['done', 'Done'], ['running', 'Running, 1 of 4']]);
    assert.deepEqual(startCheckRowStatus(packages, undefined, [{package: 'freemocap', result: 'record-only'},
        {package: 'skellytracker', result: 'fail', reason: 'dml@x-0'}], TEXTS).map(row => [row.kind, row.text]),
    [['passed', 'Pass'], ['failed', 'Fail: dml@x-0']]);
    assert.deepEqual(startCheckRowStatus(packages, undefined, [{package: 'freemocap', result: 'not-run', reason: 'no-check'},
        {package: 'skellytracker', result: 'not-run', reason: 'cancelled'}], TEXTS).map(row => row.text), ['Nothing to check', 'Cancelled']);
    assert.deepEqual(startCheckRowStatus(packages, undefined, [{package: 'freemocap', result: 'not-run', reason: 'over-budget'},
        {package: 'skellytracker', result: 'not-run', reason: 'models-missing'}], TEXTS).map(row => row.text),
    ['Not run: The time limit of the run ended before this check.', 'Not run: a model file it needs is not on this system']);
    assert.deepEqual(startCheckRowStatus(packages, undefined, [{package: 'freemocap', result: 'fail', reason: 'timed-out'},
        {package: 'skellytracker', result: 'not-run', reason: 'not-built'}], TEXTS).map(row => row.text), ['Fail: The check took longer than its time limit.', 'Not run']);
    assert.deepEqual(startCheckRowStatus(packages, undefined, [{package: 'freemocap', result: 'fail', reason: 'posthoc-session'}], TEXTS)
        .map(row => row.text), ['Fail: a post-hoc processing session did not start and run on this system', 'Waiting']);
    assert.deepEqual(startCheckRowStatus(packages, undefined, [{package: 'freemocap', result: 'pass'}, {result: 'crashed', reason: 'exit-code-3'}], TEXTS)
        .map(row => row.kind), ['passed', 'failed']);
    // An EP pair's quick check (a run with items) is not the start check: the rows keep the last start check's results.
    assert.deepEqual(startCheckRowStatus(packages, {...run, items: [{execution_provider: 'dml'}]}, [], TEXTS).map(row => row.text), ['Waiting', 'Waiting']);
    assert.ok(Object.values(START_CHECK_TEXT).every(text => !/machine/.test(text)), 'this dialog says "system"');
});

test('skellycam runs first: its row runs before the others wait, and a failed row names the raw check', () => {
    const run = {level: 'quick', items: [], state: 'running', done: 0, total: 3, package: 'skellycam'};
    assert.deepEqual(startCheckRowStatus(START_CHECK_PACKAGES, run, [], TEXTS).map(row => row.kind), ['running', 'waiting', 'waiting']);
    assert.deepEqual(startCheckRowStatus(START_CHECK_PACKAGES, {...run, package: 'freemocap'}, [], TEXTS).map(row => row.kind),
        ['done', 'running', 'waiting']);
    assert.deepEqual(startCheckRowStatus(START_CHECK_PACKAGES, undefined, [
        {package: 'skellycam', result: 'fail', reason: 'cam.media-foundation.046d-085c.0:rate'},
        {package: 'freemocap', result: 'pass'}, {package: 'skellytracker', result: 'pass'}], TEXTS).map(row => row.text),
    ['Fail: cam.media-foundation.046d-085c.0:rate', 'Pass', 'Pass']);
});

// skellycam's row shows its cameras as the server sends them: "Pass", a yellow "Warning: <camera> — <text>" or a red
// "Fail: <camera> — <text>", "; " between cameras; with no `camera_outcome` the result as before (owner, Q306, Q311 to
// Q318; ADR-3BJ7). The codes that are notes for the FreeMoCap team have no text.
test('skellycam shows Pass, Warning or Fail with each camera that is not usable and its reason text', () => {
    const cameras = [{name: 'Logitech C922', reason: 'no-mjpg-mode'}, {name: 'Razer Kiyo Pro', reason: 'camera-in-use'}, {name: 'USB Camera'}];
    const show = (camera_outcome?: string, list = cameras) => startCheckRowStatus(['skellycam'], undefined,
        [{package: 'skellycam', result: 'fail', reason: 'cam.0:rate', camera_outcome, cameras: list}], TEXTS).map(row => [row.kind, row.text]);
    assert.deepEqual(show('warning'), [['warning', 'Warning: Logitech C922 — does not send MJPG video at 30 fps or more; '
        + 'Razer Kiyo Pro — another program is using the camera; USB Camera — did not pass a check']]);
    assert.deepEqual(show('fail', cameras.slice(0, 1)), [['failed', 'Fail: Logitech C922 — does not send MJPG video at 30 fps or more']]);
    assert.deepEqual(show('pass', []), [['passed', 'Pass']], 'only notes for the FreeMoCap team failed');
    assert.deepEqual(show(undefined, []), [['failed', 'Fail: cam.0:rate']], 'no camera outcome: the result as before');
    assert.equal(cameraReasonText(TEXTS, 'ValueError'), 'did not pass a check', 'an exception class or a new code is a check that did not pass');
    assert.equal(cameraReasonText(TEXTS, 'fat-disk'), 'the recording folder is on a FAT disk that cannot store files over 2 GB');
    assert.equal(cameraReasonText(TEXTS, 'no-frame'), 'no frames from the camera');
    assert.equal(CAMERA_INFO_CODES.size, 8);
    for (const code of CAMERA_INFO_CODES) assert.equal(CAMERA_REASON_TEXT[code], undefined, code);
    assert.ok(Object.values(CAMERA_REASON_TEXT).every(text => text && text === text.trim() && !/[.]$/.test(text)));
});

test('a running full benchmark is named as such in its progress and the record line; the quick wording stays', () => {
    const run = {level: 'full', items: [], state: 'running', done: 2, total: 22, package: 'skellytracker', seconds_estimate: 192};
    assert.equal(CERTIFICATION_TEXT.recordWaitsFull + quickCheckProgressText(run), 'A recording can start once the full benchmark '
        + 'ends. Full benchmark of this system (skellytracker): 2 of 22 checks done, up to about 192 seconds.');
    assert.equal(CERTIFICATION_TEXT.recordWaits + quickCheckProgressText({...run, level: 'quick'}), 'A recording can start once the '
        + 'quick check ends. Quick check of this system (skellytracker): 2 of 22 checks done, up to about 192 seconds.');
});
