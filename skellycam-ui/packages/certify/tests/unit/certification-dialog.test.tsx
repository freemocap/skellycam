// The footer of the Certification dialog (the owner's mockup and notes of 2026-12-10, ADR-D2XS): none while the app is
// locked; "Do not send + Continue" in grey and "Send reports + Continue" in teal while reports wait to be sent; else
// only "Continue" in teal. The sharing part has no invitation paragraph and no send or "Not sent" button; a grey
// "View reports" is under the list of pending reports, before the note. Its heading is white and bold, and the privacy
// line comes before the line of the kept characters.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {renderToStaticMarkup} from 'react-dom/server';
import {CertificationDialog} from '../../CertificationDialog.tsx';
import {certification as state, freemocapApp, inApp, skellycamApp} from './test-apps.tsx';

const render = (certification: object, required = false, app = freemocapApp) => renderToStaticMarkup(inApp(
    app(state({start_results: [], ...certification})), <CertificationDialog open onClose={() => undefined} required={required}/>));
const buttons = (html: string) => [...html.matchAll(/<button([^>]*)>(?:(?!<\/button>).)*?<p[^>]*>([^<]*)<\/p><\/button>/gs)]
    .map(match => ({text: match[2], attributes: match[1]}));
const button = (html: string, text: string) => buttons(html).find(item => item.text === text);
const PENDING = [{report_id: 'r0', has_failure: false}, {report_id: 'r1', has_failure: true}];

test('while the start check is required the dialog shows its new text and no footer', () => {
    const html = render({start_required: true}, true);
    assert.match(html, /Before FreeMoCap can start, we just need to verify a few things work on your system, as we have not seen some parts of it before\./);
    assert.equal(button(html, 'Continue'), undefined);
    assert.equal(button(html, 'Do not send + Continue'), undefined);
});

test('with nothing to send the footer is only a teal Continue', () => {
    const html = render({start_results: [{package: 'freemocap', result: 'pass'}]});
    assert.match(button(html, 'Continue')?.attributes ?? '', /primary accent/);
    for (const text of ['Do not send + Continue', 'View reports', 'Send reports + Continue', 'Close']) assert.equal(button(html, text), undefined, text);
});

test('with reports to send the footer has two buttons, and View reports is under the list of reports, before the note', () => {
    const html = render({pending_reports: PENDING});
    const footer = buttons(html).slice(-2);
    assert.deepEqual(footer.map(item => item.text), ['Do not send + Continue', 'Send reports + Continue']);
    assert.match(footer[0].attributes, /secondary/);
    assert.match(footer[1].attributes, /primary accent/);
    assert.ok(!footer[1].attributes.includes('disabled'), footer[1].attributes);
    assert.match(button(html, 'View reports')?.attributes ?? '', /secondary/);
    const view = html.indexOf('>View reports<');
    assert.ok(html.indexOf('</ul>') < view && view < html.indexOf('Anything you&#x27;d like to tell us'), 'under the list, before the note');
    for (const text of ['Not sent', 'View report', 'Submit report', 'Submit reports', 'Continue']) assert.equal(button(html, text), undefined, text);
    assert.match(html, /<p class="text-white [^"]*"><strong>Help FreeMoCap by sharing your \(anonymous\) results<\/strong><\/p>/);
    assert.ok(!html.includes('We&#x27;d love your help'), 'no invitation paragraph');
    assert.match(html, /Anything you&#x27;d like to tell us about your system or cameras\?/);
    assert.ok(html.indexOf('The note becomes part of the report') < html.indexOf('Letters, numbers and basic punctuation'), 'privacy first');
});

// T-PKG-13 (specs/shared-packages.md 5.4 "The reporting switch", ADR-H30H), for each app.
test('T-PKG-13 with reporting not on, the dialog has no reports section, no full benchmark and only Continue; the start check stays', () => {
    for (const app of [freemocapApp, skellycamApp]) {
        for (const reporting_enabled of [false, undefined]) {
            const html = render({pending_reports: PENDING, reporting_enabled, start_results: [{package: 'skellycam', result: 'pass'}]}, false, app);
            // The buttons of the start check, then the footer.
            assert.deepEqual(buttons(html).map(item => item.text), ['Run quick checks', 'Check all cameras again', 'Cancel checks', 'Continue'],
                String(reporting_enabled));
            for (const text of ['sharing your (anonymous) results', 'Share 2 reports', 'Anything you&#x27;d like to tell us', 'Run a full benchmark',
                'we&#x27;d really appreciate', 'Nothing to share', 'Your results appear here']) assert.ok(!html.includes(text), text);
        }
    }
    const on = render({pending_reports: PENDING, start_results: [{package: 'skellycam', result: 'pass'}]});
    for (const text of ['View reports', 'Do not send + Continue', 'Send reports + Continue', 'Run a full benchmark']) assert.ok(button(on, text), `on: ${text}`);
    assert.ok(on.includes('sharing your (anonymous) results'), 'on: the reports section');
});

test('a second app\'s dialog names that app and none other', () => {
    const html = render({start_required: true, pending_reports: PENDING}, true, skellycamApp);
    assert.match(html, /Certify SkellyCam on this system/);
    assert.match(html, /Before SkellyCam can start, we just need to verify/);
    assert.ok(!/FreeMoCap|freemocap/.test(html), 'no text of freemocap');
});
