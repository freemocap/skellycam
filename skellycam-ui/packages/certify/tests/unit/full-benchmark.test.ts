// Bundle with esbuild --bundle --platform=node --format=cjs, then node --test.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import type {Certification} from '@freemocap/client';
import {
    appLocked, checkText, consentPlan, downloadRows, durationText, estimateLine, finishedText, FULL_BENCHMARK_TEXT, fullBenchmarkLocks, fullResultLines, fullRowName,
    fullRowStatus, invitationText, planReadKey, requestFullBenchmark, requestFullBenchmarkPlan,
} from '@/certify-app/full-benchmark';
import type {PackagePlan} from '@/certify-app/start-check';
import {certifyTexts, type PairLabel} from '@/certify-app/texts';
import {pairLabel, type CertificationItem} from '@/services/server/execution-providers';

const TEXTS = certifyTexts('FreeMoCap');
// freemocap's pair names: the EP and GPU names of its server state.
const label = (items: readonly CertificationItem[]): PairLabel => pair => pairLabel(pair, items);

const TRACKER: PackagePlan = {package: 'skellytracker', seconds_estimate: 333, total: 38, risks: [], system_changes: [], checks: ['dml@1-0'],
    downloads: [{name: 'test-video.mp4', bytes: 12_340_000, source: 'https://media.example.org/v/test-video.mp4', sha256: 'ab'},
        {name: 'frames.zip', bytes: 660_000}]};
const OWN: PackagePlan = {package: 'freemocap', seconds_estimate: 0, total: 0, risks: [], downloads: [], system_changes: [], checks: []};

test('the consent step shows each download with its source host and size, the total, and each package\'s estimate', () => {
    assert.deepEqual(downloadRows([TRACKER, OWN]), {rows: [
        {name: 'test-video.mp4', source: 'media.example.org', size: '12.3 MB'},
        {name: 'frames.zip', source: FULL_BENCHMARK_TEXT.sourceNotGiven, size: '0.7 MB'}], total: '13.0 MB'});
    assert.deepEqual(downloadRows([{...TRACKER, downloads: []}, OWN]).rows, [], 'no rows: the step says "Nothing is downloaded."');
    assert.deepEqual([TRACKER, OWN].map(estimateLine), ['skellytracker: 38 checks, about 6 minutes', 'freemocap: nothing to check']);
    assert.equal(durationText(45), '45 seconds');
});

test('the invitation names the total of the plans\' estimates, not a fixed span', () => {
    assert.equal(invitationText([TRACKER, OWN]),
        "If you have the time (about 6 minutes), we'd really appreciate the results from a full benchmark run on your system.");
    assert.equal(invitationText(), "If you have the time, we'd really appreciate the results from a full benchmark run on your system.");
    assert.ok(Object.values(FULL_BENCHMARK_TEXT).every(text => !/machine/i.test(text)), '"system", never "machine"');
});

test('the progress has one row per EP and GPU with its state, and a count of finished checks with no percentage', () => {
    const items = [{execution_provider: 'dml', label: 'DirectML', device_key: 'gpu:1:2:0', device_name: 'GPU A', certified: false, usable: true}];
    assert.equal(fullRowName({name: 'dml@1-2-0', package: 'skellytracker', execution_provider: 'dml', device_key: 'gpu:1:2:0', state: 'running'}, label(items)),
        'DirectML on GPU A');
    assert.equal(fullRowName({name: 'cpu', package: 'skellytracker', execution_provider: 'cpu', state: 'waiting'}), 'CPU');
    assert.equal(fullRowName({name: 'freemocap', package: 'freemocap', state: 'waiting'}), 'freemocap');
    assert.deepEqual(['waiting', 'running'].map(state => fullRowStatus({name: 'x', package: 'p', state}, TEXTS).kind), ['waiting', 'running']);
    assert.deepEqual(fullRowStatus({name: 'cpu', package: 'p', state: 'partly-done'}, TEXTS), {kind: 'waiting', text: 'Partly done'});
    assert.deepEqual(['pass', 'fail', 'not-run'].map(result => fullRowStatus({name: 'x', package: 'p', state: 'done', result}, TEXTS).text),
        ['Pass', 'Fail', 'Not run']);
    // skellycam's row after the run: the Pass, Warning or Fail of its cameras (owner, Q317, Q318; ADR-3BJ7).
    const skellycam = {name: 'skellycam', package: 'skellycam', state: 'done', result: 'fail'};
    const cameras = {package: 'skellycam', result: 'fail', camera_outcome: 'warning', cameras: [{name: 'Logitech C922', reason: 'rate-low'}]};
    assert.deepEqual(fullRowStatus(skellycam, TEXTS, cameras), {kind: 'warning',
        text: 'Warning: Logitech C922 — sends fewer frames per second than it should; try more light'});
    assert.deepEqual(fullRowStatus(skellycam, TEXTS, {package: 'skellycam', result: 'fail'}), {kind: 'failed', text: 'Fail'});
    assert.deepEqual(fullResultLines([cameras], TEXTS), [{text: 'skellycam: Warning: Logitech C922 — sends fewer frames per second than '
        + 'it should; try more light', failed: false}]);
    assert.equal(fullRowStatus({name: 'x', package: 'p', state: 'done', result: 'not-run', reason: 'cancelled'}, TEXTS).text, 'Cancelled',
        'a check that a cancel stopped');
    assert.equal(fullRowStatus({name: 'blender', package: 'freemocap', state: 'done', result: 'not-run', reason: 'not-installed'}, TEXTS).text,
        'Skipped', 'Blender not installed (owner, Q69)');
    assert.equal(finishedText({level: 'full', items: [], state: 'running', done: 1, rows: []}), '1 check finished');
});

test('a running full benchmark locks the app until a cancel is asked; how it ended is one line per package', () => {
    const base = {host: {name: 'h', os: 'o'}, items: [], gpu_held_by: [], pending_reports: []} as Certification;
    const run = {level: 'full', items: [], state: 'running', done: 0};
    assert.equal(fullBenchmarkLocks({...base, run}), true);
    assert.equal(fullBenchmarkLocks({...base, run: {...run, state: 'cancelling'}}), false);
    assert.equal(fullBenchmarkLocks({...base, run: {...run, level: 'quick'}}), false);
    assert.equal(fullBenchmarkLocks(null), false);
    // The one gate of the inert layer, the keyboard shortcuts and the native menu's actions (Shift+Space, Connect).
    assert.deepEqual([{...base, run}, {...base, start_required: true}, {...base, run: {...run, state: 'cancelling'}}, {...base}, null]
        .map(appLocked), [true, true, false, false, false]);
    assert.deepEqual(fullResultLines([{package: 'skellytracker', result: 'pass'}, {package: 'skellytracker', result: 'not-run', reason: 'cancelled'},
        {package: 'skellytracker', result: 'fail', reason: 'crashed'}, {result: 'crashed', reason: 'exit-code-3'}], TEXTS).map(line => line.text),
    ['skellytracker: finished', 'skellytracker: cancelled', 'skellytracker: stopped unexpectedly', 'Full benchmark: stopped unexpectedly']);  // FULL_BENCHMARK_TEXT.crashed, not the button text
});

test('the required start check locks the app through skellytracker\'s part by the server\'s start_required alone', () => {
    // freemocap's part has passed and its record is written; skellytracker's part runs (ADR-YZC3, decision 5).
    const base = {host: {name: 'h', os: 'o'}, items: [], gpu_held_by: [], pending_reports: []} as Certification;
    const run = {level: 'quick', items: [], state: 'running', done: 2, total: 11, package: 'skellytracker'};
    assert.equal(appLocked({...base, run, start_required: true}), true);
    // After a cancel the server reports start_required false at once; the client keeps no lock of its own.
    assert.equal(appLocked({...base, run: {...run, state: 'cancelling'}, start_required: false}), false);
    assert.equal(appLocked({...base, run, start_required: false}), false, 'a quick run alone is not the lock');
});

test('failed checks that the server lists as reported only follow a finished package\'s line, in words (owner, Q62)', () => {
    const items = [{execution_provider: 'dml', label: 'DirectML', device_key: 'gpu:1:2:0', device_name: 'GPU A', certified: false, usable: true}];
    const rows = [{name: 'dml@1-2-0', package: 'skellytracker', execution_provider: 'dml', device_key: 'gpu:1:2:0', state: 'done', result: 'pass'},
        {name: 'cpu', package: 'skellytracker', execution_provider: 'cpu', state: 'done', result: 'pass'}];
    const reported = ['dml@1-2-0:jpeg', 'dml@1-2-0:jpeg:gpu_decode.baseline_420', 'cpu:pipeline-6'];
    assert.deepEqual(fullResultLines([{package: 'skellytracker', result: 'pass', reported_only: reported},
        {package: 'freemocap', result: 'pass', reported_only: []}], TEXTS, label(items), rows), [
        {text: 'skellytracker: finished', failed: false},
        {text: 'Reported only: JPEG checks on DirectML on GPU A, timings on CPU: they did not pass, and they do not change the result.',
            failed: false},
        {text: 'freemocap: finished', failed: false}]);
    assert.equal(fullResultLines([{package: 'skellytracker', result: 'pass', reported_only: ['dml@1-2-0:pipeline-1']}], TEXTS)[1].text,
        'Reported only: timings on dml@1-2-0: they did not pass, and they do not change the result.', 'after a restart the server has no rows');
});

test('the full benchmark\'s requests: the plan, a start with the clean-up choice, and the server\'s one-sentence refusal', async () => {
    // freemocap's values: its routes are under /freemocap, and it always sends the Blender path (null: none chosen).
    const BASE = 'http://server.invalid/freemocap', NO_PATH = {blenderExePath: null};
    const sent: unknown[] = [];
    const answer = (response: Response) => (async (input: RequestInfo | URL, init?: RequestInit) => {
        const request = input instanceof Request ? input : new Request(String(input), init);
        sent.push(`${request.method} ${new URL(request.url).pathname}${new URL(request.url).search}`,
            request.method === 'POST' ? await request.json() : null);
        return response;
    }) as typeof fetch;
    assert.deepEqual(await requestFullBenchmarkPlan(BASE, undefined, answer(Response.json({packages: [OWN]})), NO_PATH), [OWN]);
    assert.equal(await requestFullBenchmark(BASE, true, answer(Response.json({}, {status: 202})), NO_PATH), null);
    // the Blender path chosen in settings reaches the plan's estimate and the run
    await requestFullBenchmarkPlan(BASE, undefined, answer(Response.json({packages: [OWN]})), {blenderExePath: 'C:/b/blender.exe'});
    await requestFullBenchmark(BASE, true, answer(Response.json({}, {status: 202})), {blenderExePath: 'C:/b/blender.exe'}, [TRACKER, OWN]);
    const sentence = 'The full benchmark can start once the start check has passed on this system.';
    assert.equal(await requestFullBenchmark(BASE, false,
        answer(Response.json({detail: {code: 'start-check-not-passed', message: sentence}}, {status: 409})), NO_PATH), sentence);
    assert.deepEqual(sent, ['GET /freemocap/certify/full_benchmark/plan', null,
        'POST /freemocap/certify/full_benchmark', {remove_data: true, blenderExePath: null, downloads: []},
        'GET /freemocap/certify/full_benchmark/plan?blenderExePath=C%3A%2Fb%2Fblender.exe', null,
        'POST /freemocap/certify/full_benchmark', {remove_data: true, blenderExePath: 'C:/b/blender.exe',
            downloads: ['test-video.mp4', 'frames.zip']},  // what the consent step listed, for the server to compare
        'POST /freemocap/certify/full_benchmark', {remove_data: false, blenderExePath: null, downloads: []}]);
});

test('the consent step shows only the plan read at its opening in the current full-run state, never an older one', () => {
    const idle = {host: {name: 'h', os: 'o'}, items: [], gpu_held_by: [], pending_reports: []} as Certification;
    const running = {...idle, run: {level: 'full', items: [], state: 'running', done: 0}};
    const read = {plans: [TRACKER], readFor: planReadKey(1, idle)};
    assert.deepEqual(consentPlan(read, planReadKey(1, idle)).plans, [TRACKER]);
    assert.deepEqual(consentPlan(read, planReadKey(2, idle)), {}, 'opened again (or a Start refused): "Reading..." until the new read');
    assert.deepEqual(consentPlan(read, planReadKey(1, running)), {}, 'a full run started since');
    assert.deepEqual(consentPlan({plans: [TRACKER], readFor: planReadKey(1, running)}, planReadKey(1, idle)), {}, 'a full run ended since');
    assert.equal(planReadKey(1, {...idle, run: {...running.run, level: 'quick'}}), planReadKey(1, idle), 'a quick check changes no download');
    assert.deepEqual(consentPlan({planError: 'HTTP 500', readFor: planReadKey(3, idle)}, planReadKey(3, idle)), {plans: undefined, planError: 'HTTP 500'});
});

test('freemocap\'s check names and the reason codes of its benchmark read as words; other names show as sent', () => {
    const items = [{execution_provider: 'dml', label: 'DirectML', device_key: 'gpu:1:2:0', device_name: 'GPU A', certified: false, usable: true}];
    const rows = [{name: 'posthoc:dml@1-2-0', package: 'freemocap', execution_provider: 'dml', device_key: 'gpu:1:2:0', state: 'done', result: 'fail'}];
    assert.deepEqual(['recording', 'data-folder', 'blender', 'posthoc:cpu', 'posthoc:dml@1-2-0'].map(name => checkText(name, label(items), rows)), [
        'sample recording download and preparation', 'data folder write access', 'Blender export', 'post-hoc processing on CPU',
        'post-hoc processing on DirectML on GPU A']);
    assert.equal(checkText('posthoc:dml@1-2-0'), 'post-hoc processing on dml@1-2-0', 'after a restart the server has no rows');
    assert.deepEqual(['bad-hash', 'recording-missing', 'ep-not-passed', 'not-installed', 'cancelled', 'interrupted', 'reason-lost',
        'dml@1-2-0:video'].map(code => checkText(code)), [
        'the sample recording is not the expected file, so it was not used', 'the sample recording was not ready, so it did not run',
        'its GPU provider did not pass its own check in this run', 'it is not installed on this system',
        'The run was cancelled before this check ended.', 'The run stopped before it ended.',
        'its result was kept, but its reason was lost when the run stopped', 'dml@1-2-0:video']);
    assert.deepEqual([{name: 'recording', package: 'freemocap', state: 'done'}, {name: 'blender', package: 'freemocap', state: 'waiting'},
        ...rows].map(row => fullRowName(row, label(items))), ['Sample recording download and preparation', 'Blender export', 'DirectML on GPU A']);
    assert.deepEqual(fullResultLines([{package: 'freemocap', result: 'fail', reason: 'posthoc:dml@1-2-0'},
        {package: 'freemocap', result: 'fail', reason: 'recording'}], TEXTS, label(items), rows).map(line => line.text), [
        'freemocap: finished with failed checks: post-hoc processing on DirectML on GPU A',
        'freemocap: finished with failed checks: sample recording download and preparation']);
    assert.deepEqual(fullResultLines([{package: 'freemocap', result: 'fail', reason: 'bad-output'}, {package: 'freemocap', result: 'not-run', reason: 'not-built'}], TEXTS)
        .map(line => line.text), ['freemocap: finished with failed checks: The check gave a result that cannot be read.', 'freemocap: not run']);
});

test('freemocap\'s sample recording joins the downloads, the total and the invitation\'s minutes', () => {
    const own: PackagePlan = {package: 'freemocap', seconds_estimate: 165, total: 6, risks: [], system_changes: [], checks: [],
        downloads: [{name: 'freemocap_sample_data.zip', bytes: 166_958_457, sha256: 'c2',
            source: 'https://github.com/freemocap/skellysamples/releases/download/sample_data_v06_12_25/freemocap_sample_data.zip'}]};
    assert.deepEqual(downloadRows([{...TRACKER, downloads: []}, own]), {rows: [
        {name: 'freemocap_sample_data.zip', source: 'github.com', size: '167.0 MB'}], total: '167.0 MB'});
    assert.equal(downloadRows([TRACKER, own]).total, '180.0 MB');
    assert.match(invitationText([TRACKER, own]), /\(about 9 minutes\)/);  // 333 s + 165 s
    assert.equal(estimateLine(own), 'freemocap: 6 checks, about 3 minutes');
});
