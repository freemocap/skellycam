// Bundle with esbuild --bundle --platform=node --format=cjs, then node --test.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {parseInline, parseReportMarkdown, resultTone, warnedCameras} from '@/certify-app/report-markdown';

const FILE = [
    '# Certify report', '',
    'Schema `skellycertify.report/1.1.0`, app freemocap 2.0.0, created 2026-11-20T03:32:53Z (UTC).', '',
    '**freemocap 2.0.0:** valid as evidence.',
    '**skellytracker 2.0.0:** not valid as evidence: cancelled.', '',
    '- OS: macOS 15.2', '- GPU: Apple M2 Pro', '',
    '| Module | Section | Result | Reason |', '|---|---|---|---|', '| skellycam | a \\| b | fail | |', '',
    '> <b>not html</b>', '',
    '## Data', '',
    '````json', '{"note": "```"}', '````', '',
].join('\n');

test('the report file reads as headings, lines, lists, tables, quotes and one fenced block', () => {
    assert.deepEqual(parseReportMarkdown(FILE), [
        {kind: 'heading', level: 1, text: 'Certify report'},
        {kind: 'paragraph', lines: ['Schema `skellycertify.report/1.1.0`, app freemocap 2.0.0, created 2026-11-20T03:32:53Z (UTC).']},
        {kind: 'paragraph', lines: ['**freemocap 2.0.0:** valid as evidence.', '**skellytracker 2.0.0:** not valid as evidence: cancelled.']},
        {kind: 'list', items: ['OS: macOS 15.2', 'GPU: Apple M2 Pro']},
        {kind: 'table', header: ['Module', 'Section', 'Result', 'Reason'], rows: [['skellycam', 'a | b', 'fail', '']]},
        {kind: 'quote', lines: ['<b>not html</b>']},
        {kind: 'heading', level: 2, text: 'Data'},
        {kind: 'code', language: 'json', text: '{"note": "```"}'},
    ]);
});

test('inline bold and code; anything else, HTML included, stays text', () => {
    assert.deepEqual(parseInline('**a b:** x `c` <i>y</i>'), [{kind: 'bold', text: 'a b:'}, {kind: 'text', text: ' x '},
        {kind: 'code', text: 'c'}, {kind: 'text', text: ' <i>y</i>'}]);
});

test('the component table of format 1.5.0 reads as a table of its own after the benchmark table', () => {
    const blocks = parseReportMarkdown(['| GPU | Module | Stage | ms/frame | FPS |', '|---|---|---|---|---|', '| - | CPU | tracking | 82.0 | 12.2 |', '',
        '| Module | Result |', '|---|---|', '| Data folder | pass |', '| Blender | record |', '', 'Cameras: not checked on this system.'].join('\n'));
    assert.deepEqual(blocks.slice(1), [{kind: 'table', header: ['Module', 'Result'], rows: [['Data folder', 'pass'], ['Blender', 'record']]},
        {kind: 'paragraph', lines: ['Cameras: not checked on this system.']}]);
});

// The pop-up colours the result cells only, its text stays the file's: pass green, fail red, the fail, partial or busy
// skip of a camera that the dialog shows as a warning yellow, and no colour for a note for the team (owner, Q306, Q312 to
// Q316; ADR-3BJ7). The warned cameras come from the JSON block; the table of checks that did not pass of format 1.12.0
// has no Result column, so it has no colour (ADR-XBM5).
test('result cells are coloured and a failed camera beside a passed one is a warning', () => {
    type Check = [module: string, result: string, reason: string];
    const file = (cameras: Array<[string, string]>, checks: Check[]) => {
        const summary = cameras.map(([name, result]) => result === 'skipped (busy)'
            ? {group: 'camera', name, result: 'skipped', reason: 'busy'} : {group: 'camera', name, result});
        const data = {modules: [{package: {name: 'skellycam'}, summary,
            checks: checks.map(([module, result, reason]) => ({name: 'x', ...(module ? {module} : {}), result, reason}))}]};
        return parseReportMarkdown(['| Module | Result |', '|---|---|', '| Data folder | pass |', '',
            '| Camera | Result |', '|---|---|', ...cameras.map(([name, result]) => `| ${name} | ${result} |`), '',
            'Checks that did not pass:', '', '| Package | Module | Reason |', '|---|---|---|',
            ...checks.map(([module]) => `| skellycam | ${module} | did not pass a check |`), '',
            '## Data', '', '```json', JSON.stringify(data), '```'].join('\n'));
    };
    const tones = (blocks: ReturnType<typeof parseReportMarkdown>) => {
        const warned = warnedCameras(blocks);
        return blocks.flatMap(block => block.kind === 'table' ? [block.rows.map(row => row.map((_, index) => resultTone(block, row, index, warned) ?? '-').join(' '))] : []);
    };
    const c922: Check = ['Logitech C922', 'fail', 'no-mjpg-mode'];
    const usb: Check = ['USB Camera', 'not-run', 'prior-check-failed'];
    assert.deepEqual(tones(file([['Logitech C922', 'fail'], ['Razer Kiyo Pro', 'pass'], ['USB Camera', 'partial']], [c922, usb])), [
        ['- pass'], ['- warning', '- pass', '- warning'], ['- - -', '- - -']]);
    assert.deepEqual(tones(file([['Logitech C922', 'fail'], ['Razer Kiyo Pro', 'skipped (busy)']], [c922])), [
        ['- pass'], ['- fail', '- -'], ['- - -']], 'no camera passed: a fail');
    assert.deepEqual(tones(file([['USB Camera', 'partial'], ['Razer Kiyo Pro', 'skipped (busy)']], [usb])), [
        ['- pass'], ['- warning', '- warning'], ['- - -']], 'no failed check: a warning (Q316)');
    assert.deepEqual(tones(file([['Logitech C922', 'partial'], ['Razer Kiyo Pro', 'fail']],
        [['Logitech C922', 'fail', 'no-native-jpeg'], ['Razer Kiyo Pro', 'fail', 'rate-low']])),
    [['- pass'], ['- -', '- warning'], ['- - -', '- - -']], 'a camera with only a note for the team passed (Q314)');
    assert.deepEqual(tones(file([['Logitech C922', 'fail'], ['Razer Kiyo Pro', 'pass']], [c922, ['', 'fail', 'take-error']])),
        [['- pass'], ['- fail', '- pass'], ['- - -', '- - -']], 'a failed check of no camera keeps the fail');
    const old = parseReportMarkdown(['| Package | Module | Test | Result | Reason |', '|---|---|---|---|---|',
        '| skellycam | | group:take | fail | take-error |', '| skellycam | | cam.0:jpeg | fail | no-native-jpeg |'].join('\n'));
    assert.deepEqual(tones(old), [['- - - fail -', '- - - - -']], 'the table of format 1.11.0 keeps its colours');
});
