import {certifyRequest, describeError} from './http.ts';
import {type CertifyTexts, keyPairLabel, type PairLabel, reasonText, withReason} from './texts.ts';
import {cameraStatus, STATUS_TEXT} from './start-check.ts';
import type {CertificationRun, CertifyState, FullRunRow, PackagePlan, StartCheckResult} from './types.ts';

export type {FullRunRow} from './types.ts';

/** Every text of the full benchmark (fifth grilling, "Full benchmark"), in one place; "system" for the computer. */
export const FULL_BENCHMARK_TEXT = {
    button: 'Run a full benchmark',
    crashed: 'Full benchmark',
    invitationStart: "If you have the time",
    invitationEnd: ", we'd really appreciate the results from a full benchmark run on your system.",
    downloadsHeading: 'Downloads',
    nothingDownloaded: 'Nothing is downloaded.',
    estimatesHeading: 'Time estimate',
    removeData: 'Remove benchmark data after a successful run',
    removeDataHelp: 'The report, the bundled test images and files that were there before are kept. After a failed or '
        + 'cancelled run nothing is removed.',
    start: 'Start',
    cancel: 'Cancel',
    couldNotStart: 'Full benchmark could not start: ',
    couldNotReadPlan: 'Could not read what the full benchmark runs: ',
    loadingPlan: 'Reading what the full benchmark runs…',
    sourceNotGiven: 'not given',
    total: 'Total',
} as const;

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? '' : 's'}`;

/** A one-off estimate in words: seconds under a minute, else whole minutes rounded up. */
export const durationText = (seconds: number): string => seconds < 60 ? plural(seconds, 'second') : plural(Math.ceil(seconds / 60), 'minute');

/** The invitation with the total of the plans' estimates once they arrived. */
export const invitationText = (plans?: readonly PackagePlan[]): string => FULL_BENCHMARK_TEXT.invitationStart
    + (plans ? ` (about ${durationText(plans.reduce((sum, plan) => sum + plan.seconds_estimate, 0))})` : '')
    + FULL_BENCHMARK_TEXT.invitationEnd;

/** A size in MB with one decimal; 1 MB = 1,000,000 bytes. */
export const megabytes = (bytes: number) => `${(bytes / 1e6).toFixed(1)} MB`;
const host = (source: unknown): string => {
    if (typeof source !== 'string' || !source) return FULL_BENCHMARK_TEXT.sourceNotGiven;
    try { return new URL(source).host || source; } catch { return source; }
};

/** The consent step's downloads table: name, source host and size of each package's download, then the total; no rows
 * when nothing is downloaded. */
export function downloadRows(plans: readonly PackagePlan[]): {rows: {name: string; source: string; size: string}[]; total: string} {
    const downloads = plans.flatMap(plan => plan.downloads);
    const rows = downloads.map(download => ({name: String(download.name ?? ''), source: host(download.source),
        size: megabytes(Number(download.bytes) || 0)}));
    return {rows, total: megabytes(downloads.reduce((sum, download) => sum + (Number(download.bytes) || 0), 0))};
}

/** Each package's line of the consent step: its count of checks and its time estimate. */
export const estimateLine = (plan: PackagePlan): string =>
    `${plan.package}: ${plan.total ? `${plural(plan.total, 'check')}, about ${durationText(plan.seconds_estimate)}` : 'nothing to check'}`;

/** freemocap's own full benchmark checks in words, where the rows and the result lines print them; the report file
 * keeps the names. Its `posthoc:<label>` checks read "post-hoc processing on <pair>". */
const CHECK_TEXT: Readonly<Record<string, string>> = {
    'data-folder': 'data folder write access',
    'recording': 'sample recording download and preparation',
    'blender': 'Blender export',
};
const POSTHOC = 'posthoc:';

/** A check's name, or a reason code, in words: a freemocap pair by its progress row when the server still has it. */
export function checkText(name: string, pairLabel: PairLabel = keyPairLabel, rows: readonly FullRunRow[] = []): string | null {
    if (!name.startsWith(POSTHOC)) return CHECK_TEXT[name] ?? reasonText(name);
    const row = rows.find(row => row.package === 'freemocap' && row.name === name && row.execution_provider);
    const label = name.slice(POSTHOC.length);
    return `post-hoc processing on ${row ? fullRowName(row, pairLabel) : label === 'cpu' ? 'CPU' : label}`;
}

/** A progress row's name: the EP on its GPU by the server's item names, the CPU, or freemocap's check in words, else its name. */
export function fullRowName(row: FullRunRow, pairLabel: PairLabel = keyPairLabel): string {
    if (row.execution_provider === 'cpu') return 'CPU';
    if (row.execution_provider) return pairLabel({execution_provider: row.execution_provider, device_key: row.device_key});
    const text = CHECK_TEXT[row.name];
    return text ? text[0].toUpperCase() + text.slice(1) : row.name;
}

/** A progress row's status: waiting, running (with the turning icon), partly done (some checks ended, the rest come later
 * in the run, as the CPU's timings after the pairs), or how it ended: "Pass", "Fail", or for skellycam's row the Pass,
 * Warning or Fail of its cameras from its package's `result` (owner, Q317; ADR-3BJ7); a check that a cancel stopped reads
 * "Cancelled", and one not run because its program is not installed (Blender) reads "Skipped" (owner, Q69). */
export function fullRowStatus(row: FullRunRow, texts: CertifyTexts, result?: StartCheckResult): {kind: 'waiting' | 'running' | 'passed' | 'warning' | 'failed' | 'done'; text: string} {
    if (row.state === 'running') return {kind: 'running', text: 'Running'};
    if (row.state === 'partly-done') return {kind: 'waiting', text: 'Partly done'};
    if (row.state !== 'done') return {kind: 'waiting', text: 'Waiting'};
    const cameras = result && cameraStatus(result, texts);
    if (cameras) return cameras as {kind: 'passed' | 'warning' | 'failed'; text: string};
    if (row.result === 'pass') return {kind: 'passed', text: STATUS_TEXT.pass};
    if (row.result === 'fail') return {kind: 'failed', text: STATUS_TEXT.fail};
    return {kind: 'done', text: row.result !== 'not-run' ? 'Done' : row.reason === 'cancelled' ? 'Cancelled'
        : row.reason === 'not-installed' ? 'Skipped' : 'Not run'};
}

/** The count of finished checks; no percentage and no time remaining. */
export const finishedText = (run: CertificationRun): string => `${plural(run.done, 'check')} finished`;

/** The failed checks that the server lists as reported only (owner, Q62: JPEG checks and timings), in words: one part
 * per kind and pair, the pair by the run's rows when the server still has them, else by its label. */
export function reportedOnlyText(names: readonly string[], pairLabel: PairLabel = keyPairLabel,
    rows: readonly FullRunRow[] = []): string {
    const parts = names.map(name => {
        const [label, kind] = name.split(':');
        const row = rows.find(row => row.name === label && row.execution_provider);
        return `${kind === 'jpeg' ? 'JPEG checks' : 'timings'} on ${row ? fullRowName(row, pairLabel) : label === 'cpu' ? 'CPU' : label}`;
    });
    return `Reported only: ${[...new Set(parts)].join(', ')}: they did not pass, and they do not change the result.`;
}

/** How each package's part of the last full benchmark ended (a crash of the whole run names no package); a failed
 * check is named in words, by the server's items and the run's rows. Failed checks that the server lists as reported
 * only follow their package's line. */
export function fullResultLines(results: readonly StartCheckResult[], texts: CertifyTexts, pairLabel: PairLabel = keyPairLabel,
    rows: readonly FullRunRow[] = []): {text: string; failed: boolean}[] {
    return results.flatMap(row => {
        const {package: name, result, reason, reported_only: reported} = row;
        const cameras = cameraStatus(row, texts);  // skellycam's cameras (owner, Q317, Q318)
        if (cameras) return [{text: `${name}: ${cameras.text}`, failed: cameras.kind === 'failed'}];
        const why = checkText(reason ?? result, pairLabel, rows);
        const ended = result === 'crashed' || reason === 'crashed' ? 'stopped unexpectedly'
            : result === 'pass' || result === 'record-only' ? 'finished'
                : result === 'fail' ? withReason('finished with failed checks: ', why)
                    : result === 'not-run' ? (reason === 'cancelled' ? 'cancelled' : withReason('not run: ', why)) : withReason('could not run: ', why);
        return [{text: `${name ?? FULL_BENCHMARK_TEXT.crashed}: ${ended}`, failed: result !== 'pass' && result !== 'record-only' && result !== 'not-run'},
            ...(reported?.length ? [{text: reportedOnlyText(reported, pairLabel, rows), failed: false}] : [])];
    });
}

/** The app is locked while a full benchmark runs, as during the required start check; a cancel unlocks it at once. */
export const fullBenchmarkLocks = (certification: CertifyState | null): boolean =>
    certification?.run?.level === 'full' && certification.run.state !== 'cancelling';

/** The app's lock from the current server state: the required start check or a running full benchmark. The dialog
 * stays usable; everything else, keyboard shortcuts and the native menu's actions included, waits. */
export const appLocked = (certification: CertifyState | null): boolean =>
    certification?.start_required === true || fullBenchmarkLocks(certification);

/** The app's extra fields that are not empty, as the query of a plan (freemocap: the Blender path chosen in settings). */
const given = (options: Readonly<Record<string, string | null>>): Record<string, string> =>
    Object.fromEntries(Object.entries(options).filter((entry): entry is [string, string] => Boolean(entry[1])));

/** What the full benchmark runs on this system, per package in the run order, with the app's extra fields. */
export async function requestFullBenchmarkPlan(baseUrl: string, signal?: AbortSignal, request: typeof fetch = fetch,
    options: Readonly<Record<string, string | null>> = {}): Promise<PackagePlan[]> {
    const response = await certifyRequest(baseUrl, 'full_benchmark/plan', request, {query: given(options), signal});
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!Array.isArray(data.packages)) throw new Error('Invalid full benchmark plan');
    return data.packages;
}

/** The plan that the consent step may show: only one read at this opening of the step and in this full-run state. An
 * older read can list the wrong downloads (an archive that a run kept or removed since), so until the new read arrives
 * the step shows that it is reading. Each opening, each refused Start and each start and end of a full run read again. */
export const planReadKey = (opened: number, certification: CertifyState | null): string =>
    `${opened}:${certification?.run?.level === 'full'}`;

export function consentPlan(read: {plans?: PackagePlan[]; planError?: string; readFor?: string}, key: string):
    {plans?: PackagePlan[]; planError?: string} {
    return read.readFor === key ? {plans: read.plans, planError: read.planError} : {};
}

/** Start the full benchmark with the clean-up choice, the app's extra fields (freemocap: the Blender path chosen in
 * settings, null: the server's best guess) and the plans the consent step showed, whose downloads the server compares
 * with what it would download now. Null when accepted, else the server's one sentence. */
export async function requestFullBenchmark(baseUrl: string, removeData: boolean, request: typeof fetch = fetch,
    options: Readonly<Record<string, string | null>> = {}, consented: readonly PackagePlan[] = []): Promise<string | null> {
    const downloads = consented.flatMap(plan => plan.downloads.map(download => String(download.name ?? '')));
    const response = await certifyRequest(baseUrl, 'full_benchmark', request,
        {method: 'POST', body: {remove_data: removeData, ...options, downloads}});
    if (response.ok) return null;
    const body: unknown = await response.json().catch(() => null);
    return describeError(body) || `${FULL_BENCHMARK_TEXT.couldNotStart}HTTP ${response.status}`;
}
