// Bundled by tools/test-sdk-integration.mjs, then node --test.
// The start button reads "Run quick checks", teal. While the server reports a quick-level run it reads "Running..." and
// is disabled and grey (the secondary style). With no run it reads "Run quick checks" and is enabled: teal while the
// server sends no start result (or a cancelled one), else grey (ADR-2CC2). Its cancel reads "Cancel checks" (ADR-D2XS).
// The double click is in e2e/certification-check-watch.spec.ts.
// The Status column reads Pass in green, Warning in yellow and Fail in red (ADR-3BJ7).
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {renderToStaticMarkup} from 'react-dom/server';
import {StartCheckSection} from '@/certify-app/StartCheckSection';
import {certification, freemocapApp, inApp, skellycamApp} from './test-apps';

const render = (run?: object, start_results: object[] = [], app = freemocapApp) =>
    renderToStaticMarkup(inApp(app(certification({start_results, run})), <StartCheckSection/>));
const startButton = (html: string) => html.match(/<button[^>]*>(?:(?!<\/button>).)*(?:Run quick checks|Running\.\.\.)<\/p><\/button>/s)?.[0] ?? '';

test('the start button reads Running... and is disabled and grey only while the server reports a quick-level run', () => {
    const idle = startButton(render());
    assert.match(idle, />Run quick checks<\/p>/);
    assert.match(idle, /primary accent/, 'teal while clickable');
    assert.ok(!/disabled/.test(idle), idle);
    const running = startButton(render({level: 'quick', items: [], state: 'running', done: 1, total: 5, package: 'freemocap', rows: []}));
    assert.match(running, />Running\.\.\.<\/p>/);
    assert.match(running, /disabled=""/);
    assert.match(running, /secondary/, 'grey while it runs');
    assert.ok(!/accent/.test(running), running);
    assert.match(render({level: 'quick', items: [], state: 'running', done: 1, total: 5, package: 'freemocap', rows: []}), />Cancel checks<\/p>/);
    const full = startButton(render({level: 'full', items: [], state: 'running', done: 1, package: 'skellytracker', rows: []}));
    assert.match(full, />Run quick checks<\/p>/, 'a full benchmark has its own section; the server refuses a quick start then');
});

test('once a quick check ended in this server session the start button is grey and still clickable; a cancelled one keeps it teal', () => {
    const again = startButton(render(undefined, [{package: 'freemocap', result: 'pass'}, {package: 'skellytracker', result: 'fail', reason: 'x'}]));
    assert.match(again, />Run quick checks<\/p>/);
    assert.match(again, /secondary/);
    assert.ok(!/accent|disabled/.test(again), again);
    const cancelled = startButton(render(undefined, [{package: 'freemocap', result: 'pass'}, {package: 'skellytracker', result: 'not-run', reason: 'cancelled'}]));
    assert.match(cancelled, /primary accent/);
});

test('the status reads Pass in green, Warning in yellow and Fail in red', () => {
    const html = render(undefined, [{package: 'skellycam', result: 'fail', reason: 'cam.0:rate', camera_outcome: 'warning',
        cameras: [{name: 'Logitech C922', reason: 'no-mjpg-mode'}]},
        {package: 'freemocap', result: 'pass'}, {package: 'skellytracker', result: 'fail', reason: 'dml@x-0:video'}]);
    assert.match(html, /<span style="color:var\(--color-warning-text\)">Warning: Logitech C922 — does not send MJPG video at 30 fps or more<\/span>/);
    assert.match(html, /<span class="text-success">Pass<\/span>/);
    assert.match(html, /<span class="text-error">Fail: dml@x-0:video<\/span>/);
});

test('a second app shows its own packages and the same rules', () => {
    const html = render(undefined, [{package: 'skellycam', result: 'pass'}], skellycamApp);
    const text = html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
    assert.match(text, /skellycam Reading what the check runs… Pass/);
    assert.ok(!/freemocap|skellytracker|FreeMoCap/.test(html), 'only the packages that the app gives');
    assert.match(startButton(html), /secondary/, 'a check ended in this server session');
});
