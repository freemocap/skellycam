import {certifyRequest, describeError} from './http.ts';
import type {CertifyState, HandInList, PendingReport, RelayError, ReportFile, SendOutcome} from './types.ts';

export type {HandInList, HandInReport, PendingReport, ReportFile} from './types.ts';

/** skellycertify's issue form (its README, "Send a report in 3 steps"); the permanent fallback for a hand-in. */
export const ISSUE_FORM_URL = 'https://github.com/domisjustanumber/skellycertify/issues/new?template=certify-report.yml';
const ISSUE_URL = /^https:\/\/github\.com\/domisjustanumber\/skellycertify\/issues\/[1-9][0-9]*$/;

/** The texts of the Certification button and dialog that name no app ("system" for the computer in this dialog);
 * `certifyTexts(appName)` adds the others. */
export const CERTIFICATION_TEXT = {
    button: 'Certification',
    nothingPending: 'Nothing to share right now.',
    noteLabel: "Anything you'd like to tell us about your system or cameras?",
    noteKept: 'Letters, numbers and basic punctuation are kept; links and other symbols are removed.',
    noteCleaned: 'Your note will read: ',
    privacy: 'The note becomes part of the report, which is public. Do not write your name, contact details or other '
        + 'personal details. Paths and this system\'s user and host names are removed.',
    viewReports: 'View reports',
    resultsLater: 'Your results appear here when the checks are done.',
    runQuickChecks: 'Run quick checks',
    runningQuickChecks: 'Running...',
    issueForm: 'Save file and open issue form',
    issueFormHelp: 'Attach the saved file to the issue form. If GitHub does not accept the .md file, rename it to .txt.',
    relayNotSetUp: 'Sending is not set up in this build; use the issue form.',
    tooLarge: 'The report is too large to send; use the issue form.',
    relayOff: 'The relay is off. Use the issue form.',
    fileChanged: 'The report changed after you viewed it. View it again.',
    couldNotView: 'Could not build the report: ',
    leftOut: 'Left out of this report file: ',
    couldNotSend: 'Could not send: ',
    couldNotMark: 'Could not record that the report was shared: ',
    issueFormOpened: 'Issue form opened',
    openIssueFormAgain: 'Open the issue form again',
    runningCheck: 'Running check',
    cancelCheck: 'Cancel check',
    cancelChecks: 'Cancel checks',
    fileReport: 'File report',
    recordWaits: 'A recording can start once the quick check ends. ',
    recordWaitsFull: 'A recording can start once the full benchmark ends. ',
    continue: 'Continue',
    doNotSendContinue: 'Do not send + Continue',
    sendReportsContinue: 'Send reports + Continue',
} as const;

const NOTE_DROP = /[^\p{L}\p{M}\p{N} \n.,:;_+=()'%/?·-]/gu;
const NOTE_LINK = /:\/\/|www\./gi;
const IPV4_PART = '(?:25[0-5]|2[0-4]\\d|1\\d\\d|[1-9]?\\d)';
const IPV4 = new RegExp(`\\b(?:${IPV4_PART}\\.){3}${IPV4_PART}\\b`, 'g');

/** The note as the report file will hold it (rules 18 and 20 of skellycertify's privacy rules): the mirror of the
 * server's `clean_note()`, checked against the same cases (`clean-note-cases.json`). Paths and this host's names are
 * removed only by the server, so "View reports" shows the exact file. */
export function cleanNote(note: string): string {
    let text = note.replace(NOTE_DROP, ' ');
    while (text.search(NOTE_LINK) >= 0) text = text.replace(NOTE_LINK, '');
    let spaced: string;
    while ((spaced = text.replace(IPV4, match => match.replaceAll('.', ' '))) !== text) text = spaced;
    return text;
}

export type SendPhase = 'idle' | 'submitting' | 'sent';

/** A send button's label: "Sending..." while this window's send is in flight, "Sent!" just after it was accepted, else
 * its own label. */
export const submitText = (phase: SendPhase, idle: string) => phase === 'submitting' ? 'Sending...' : phase === 'sent' ? 'Sent!' : idle;

/** The reports to share show once no check runs and the start check, when required, has ended (passed, failed or
 * cancelled), from the server's current state. */
export const reportsReady = (certification: CertifyState | null): boolean =>
    Boolean(certification && !certification.run && (!certification.start_required || certification.start_results?.length));

/** The report pop-up's right-hand button: Submit while the relay can take this file, else the issue form; a send answer
 * that offers the issue form (the relay refused, or gave up) switches to it too. None when nothing is pending. */
export function reportFooterAction(list: HandInList | null, file: ReportFile, message: HandInMessage | null, pendingCount: number):
    'submit' | 'issue-form' | null {
    if (!pendingCount) return null;
    return list?.relay_enabled === false || !file.fits_relay || message?.offerIssueForm ? 'issue-form' : 'submit';
}

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? '' : 's'}`;

/** The button mark while a detected camera model is not checked (`certifyTexts(appName).uncheckedCamera.buttonMark`). */
export const CAMERA_NOT_CHECKED = '· camera not checked';

/** Whether the backend runs on this machine; a remote one is named on the button (decision 25). */
export const isLocalHost = (host: string) => ['localhost', '127.0.0.1', '::1', '[::1]'].includes(host.toLowerCase());

/**
 * The button's suffix from the current server state only (decisions 25, F10): the running check's progress, else
 * the reports to file (failures named first), and `@ <host>` for a remote backend. Empty while nothing is known.
 */
export function certificationButtonSuffix(certification: CertifyState | null, remote: boolean): string {
    if (!certification) return '';
    const {run, pending_reports: pending, host} = certification;
    const failures = pending.filter(report => report.has_failure).length;
    const parts = [run ? `· ${run.level === 'full' ? 'full benchmark' : 'quick check'}${run.total === undefined ? '' : ` ${run.done} of ${run.total}`}`
        : failures ? `· ${plural(failures, 'failure')} to file` : pending.length ? `· ${pending.length} to file` : '',
        // The mark of an unchecked camera model; it stays after "Not now" (ADR-E9BT).
        certification.unchecked_cameras?.length ? CAMERA_NOT_CHECKED : ''];
    if (remote) parts.push(`@ ${host.name}`);
    return parts.filter(Boolean).join(' ');
}

/** The pending reports, failures first, each with the facts the hand-in list gives (package, time, kind, "incomplete" for
 * a run that did not end) when it has them. */
export function pendingRows(pending: readonly PendingReport[], list: HandInList | null): (PendingReport & {text: string})[] {
    const facts = new Map(list?.reports.map(report => [report.report_id, report]));
    return [...pending].sort((a, b) => Number(b.has_failure) - Number(a.has_failure)).map(report => {
        const row = facts.get(report.report_id);
        return {...report, text: [row?.package, row?.created_utc ?? report.report_id, row?.kind, row?.incomplete && 'incomplete',
            report.has_failure ? 'with a failure' : 'no failure']
            .filter(Boolean).join(' · ')};
    });
}

/** The hand-ins already made, one per issue (covered) or one for every report handed in through the issue form. */
export function handedIn(list: HandInList | null): {issueUrl: string | null; reportIds: string[]}[] {
    const groups = new Map<string, string[]>();
    for (const report of list?.reports ?? []) {
        if (report.state === 'pending') continue;
        const key = report.state === 'covered' && report.reference ? report.reference : '';
        groups.set(key, [...groups.get(key) ?? [], report.report_id]);
    }
    return [...groups].map(([url, reportIds]) => ({issueUrl: safeIssueUrl(url), reportIds}));
}

/** The address only when it is an issue of skellycertify on github.com; a link is never made from anything else. */
export const safeIssueUrl = (url: string | null | undefined) => url && ISSUE_URL.test(url) ? url : null;

const issueNumber = (url: string) => url.slice(url.lastIndexOf('/') + 1);
export const issueLabel = (url: string) => `issue #${issueNumber(url)}`;

const relayErrorText = (error: RelayError | null) => !error ? 'unknown error'
    : error.error === 'privacy-rule' ? `privacy rule ${error.detail ?? '?'}`
        : `${error.error}${error.detail ? ` (${error.detail})` : ''}`;

/** A kept file's line (F20): waiting to be sent again (after a network failure with the issue form offered too,
 * ADR-5BZG), or given up with the issue form offered. */
export function outboxLine(entry: HandInList['outbox'][number]): string {
    const error = relayErrorText(entry.last_error);
    return entry.offer_issue_form && !entry.retry_pending ? `Not shared: ${entry.file_name} (${error}). Use the issue form.`
        : `Waiting to be sent again at the next backend start: ${entry.file_name} (${plural(entry.failed_attempts, 'failed attempt')}; last: ${error}).`
            + (entry.offer_issue_form ? ' You can also use the issue form.' : '');
}

/** The answer to one request of this window, shown until the next view, a new server or a closed dialog. */
export interface HandInMessage {text: string; issueUrl?: string; error: boolean; offerIssueForm: boolean; viewAgain?: boolean}

/** The message for the backend's answer to "send" (R1, R2, relay off): accepted with its link, kept, refused, or not sent. */
export function sendAnswerMessage(status: number, body: unknown): HandInMessage {
    if (status === 200 && body !== null && typeof body === 'object') {
        const outcome = body as SendOutcome;
        const url = safeIssueUrl(outcome.issue_url);
        if (outcome.state === 'covered') {
            const text = `${outcome.duplicate ? 'Already shared' : 'Shared'}${url ? ` as ${issueLabel(url)}` : ''}`;
            return {text, issueUrl: url ?? undefined, error: false, offerIssueForm: false};
        }
        const error = relayErrorText(outcome.error);
        if (outcome.state === 'refused') {
            return {text: `The relay refused the report: ${error}. Use the issue form.`, error: true, offerIssueForm: true};
        }
        return outcome.offer_issue_form
            ? {text: `Not shared: ${error}. Use the issue form.`, error: true, offerIssueForm: true}
            : {text: `Not shared yet: ${error}. The file is kept and sent again at the next backend start.`, error: true,
                offerIssueForm: false};
    }
    const code = (body as {detail?: {code?: unknown}} | null)?.detail?.code;
    if (code === 'relay-off') return {text: CERTIFICATION_TEXT.relayOff, error: true, offerIssueForm: true};
    if (code === 'file-changed') return {text: CERTIFICATION_TEXT.fileChanged, error: true, offerIssueForm: false, viewAgain: true};
    return {text: CERTIFICATION_TEXT.couldNotSend + (describeError(body) || `HTTP ${status}`), error: true, offerIssueForm: false};
}

/** One line for each report the server left out of this file (ADR-4ZPY): the server's sentence names the report, the
 * place and the kind, never the value. The report stays pending. */
export const leftOutLines = (file: ReportFile): string[] => file.left_out.map(row => CERTIFICATION_TEXT.leftOut + row.detail);

/** The file the person viewed, for these reports and this note; a send or the issue form uses only this file (R1). */
export interface ViewedReport {reportIds: string[]; note: string; file: ReportFile}

/** Whether the viewed file is still everything pending with the current note; otherwise it must be viewed again. */
export const viewIsCurrent = (view: ViewedReport | null, pending: readonly PendingReport[], note: string): view is ViewedReport =>
    view !== null && view.note === note && view.reportIds.join('\n') === pending.map(report => report.report_id).join('\n');

/** The issue form is the main choice when the relay cannot take this file (R1, R5, decision 26). */
export function issueFormProminent(list: HandInList | null, message: HandInMessage | null, view: ViewedReport | null): boolean {
    return Boolean(message?.offerIssueForm || list?.relay_enabled === false || (view && !view.file.fits_relay)
        || list?.outbox.some(entry => entry.offer_issue_form));
}

async function json<T>(response: Response): Promise<T> {
    const body: unknown = await response.json().catch(() => null);
    if (!response.ok) throw new Error(describeError(body) || `HTTP ${response.status}`);
    return body as T;
}

export const requestHandIn = async (baseUrl: string, signal?: AbortSignal, request: typeof fetch = fetch) =>
    json<HandInList>(await certifyRequest(baseUrl, 'hand_in', request, {signal}));

const noteOrNull = (note: string) => note.trim() ? note : null;

export const requestReportFile = async (baseUrl: string, reportIds: string[], note: string, request: typeof fetch = fetch) =>
    json<ReportFile>(await certifyRequest(baseUrl, 'hand_in/file', request, {method: 'POST', body: {report_ids: reportIds, note: noteOrNull(note)}}));

const accepted = ({reportIds, note, file}: ViewedReport) => ({report_ids: reportIds, note: noteOrNull(note), sha256: file.sha256});

export async function requestSend(baseUrl: string, view: ViewedReport, request: typeof fetch = fetch): Promise<HandInMessage> {
    const response = await certifyRequest(baseUrl, 'hand_in/send', request, {method: 'POST', body: accepted(view)});
    return sendAnswerMessage(response.status, await response.json().catch(() => null));
}

export const requestOpened = async (baseUrl: string, view: ViewedReport, request: typeof fetch = fetch) =>
    json<HandInList>(await certifyRequest(baseUrl, 'hand_in/opened', request, {method: 'POST', body: accepted(view)}));

export const requestNotSent = async (baseUrl: string, reportIds: string[], request: typeof fetch = fetch) =>
    json<HandInList>(await certifyRequest(baseUrl, 'hand_in/not_sent', request, {method: 'POST', body: {report_ids: reportIds}}));
