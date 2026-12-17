import {certifyRequest, describeError} from './http.ts';
import {type CertifyTexts, quickCheckResultText, reasonText, withReason} from './texts.ts';
import {plural, QUICK_CHECK_TEXT, START_CHECK_TEXT, STATUS_TEXT} from './text-tables.ts';
import type {CertificationRun, PackagePlan, StartCheckResult} from './types.ts';

export type {PackagePlan, StartCheckResult} from './types.ts';

/** An estimate rounded to the nearest 30 s, at least 30 s: "30 seconds", "1 minute", "1 minute 30 seconds" (ADR-2CC2). */
function roughDuration(seconds: number): string {
    const halves = Math.max(1, Math.round(seconds / 30));
    return [halves >= 2 ? plural(Math.floor(halves / 2), 'minute') : '', halves % 2 ? '30 seconds' : ''].filter(Boolean).join(' ');
}

/** A package's count of checks (its plan's `total`, the M of the run's "N of M") with its one-off estimate ("6 checks,
 * about 1 minute"), and any download or system change it would make. */
export function planDetail(plan: PackagePlan): string {
    const megabytes = plan.downloads.reduce((sum, download) => sum + (Number(download.bytes) || 0), 0) / 1e6;
    return [plan.total ? `${plural(plan.total, 'check')}, about ${roughDuration(plan.seconds_estimate)}` : 'nothing to check',
        megabytes ? `downloads about ${Math.ceil(megabytes)} MB` : '', ...plan.system_changes].filter(Boolean).join(', ');
}

/** One line per package: its name and its plan detail. */
export const planLines = (plans: readonly PackagePlan[]): string[] => plans.map(plan => `${plan.package}: ${planDetail(plan)}`);

export type RowStatus = {kind: 'waiting' | 'running' | 'done' | 'passed' | 'warning' | 'failed' | 'cancelled' | 'not-run'; text: string};

export const cameraReasonText = (texts: CertifyTexts, reason?: string): string => (reason && texts.cameraReasons[reason]) || 'did not pass a check';

/** The colour of a status: Pass green, Warning yellow (the warning words colour), Fail red, any other `other` (owner,
 * Q306, Q317). The props of its text span. */
export const statusColour = (kind: string, other = 'text-gray'): {className?: string; style?: {color: string}} =>
    kind === 'passed' ? {className: 'text-success'} : kind === 'warning' ? {style: {color: 'var(--color-warning-text)'}}
        : {className: kind === 'failed' ? 'text-error' : other};

/** skellycam's status from how the server shows its cameras: "Pass", or "Warning: " or "Fail: " with each camera that is
 * not usable and its reason text, "; " between them (owner, Q312, Q316, Q318). None: the row shows its result. */
export function cameraStatus({camera_outcome: outcome, cameras = []}: StartCheckResult, texts: CertifyTexts): RowStatus | undefined {
    if (!outcome) return undefined;
    if (outcome === 'pass') return {kind: 'passed', text: STATUS_TEXT.pass};
    const list = cameras.map(camera => `${camera.name} — ${cameraReasonText(texts, camera.reason)}`).join('; ');
    return outcome === 'warning' ? {kind: 'warning', text: `${STATUS_TEXT.warning}: ${list}`} : {kind: 'failed', text: `${STATUS_TEXT.fail}: ${list}`};
}

/**
 * Each package's status cell from the current server state only. While a start check runs (a run without items),
 * packages before the running one are done, it runs with "N of M", later ones wait; the server sends only
 * package-level progress. Otherwise each package shows how its part of the last start check ended (a crash of the
 * whole check, which names no package, stands for every package without its own result), or waits while the
 * check is required. skellycam's row shows its cameras when the server sends how to show them (`cameraStatus`).
 */
export function startCheckRowStatus(packages: readonly string[], run: CertificationRun | undefined,
                                    results: readonly StartCheckResult[], texts: CertifyTexts, required = true): RowStatus[] {
    if (run && !run.items.length) {
        const running = Math.max(0, run.package ? packages.indexOf(run.package) : 0);
        const runningStatus: RowStatus = {kind: 'running', text: run.total === undefined ? 'Starting' : `Running, ${run.done} of ${run.total}`};
        // A camera-only run ("Check now") shows in the camera row only; the other rows keep their result.
        if (run.cameras_only) return endedRowStatus(packages, results, texts, required).map((status, index) => index === running ? runningStatus : status);
        return packages.map((_, index) => index < running ? {kind: 'done', text: 'Done'}
            : index > running ? {kind: 'waiting', text: 'Waiting'} : runningStatus);
    }
    return endedRowStatus(packages, results, texts, required);
}

function endedRowStatus(packages: readonly string[], results: readonly StartCheckResult[], texts: CertifyTexts, required: boolean): RowStatus[] {
    return packages.map(name => {
        const ended = results.find(result => result.package === name) ?? results.find(result => result.package === undefined);
        // Results last only for the server session; a check passed before a restart is not shown as waiting.
        if (!ended) return required ? {kind: 'waiting', text: 'Waiting'} : {kind: 'not-run', text: 'Not run in this session'};
        const {result, reason} = ended;
        const cameras = cameraStatus(ended, texts);
        if (cameras) return cameras;
        if (result === 'pass' || result === 'record-only') return {kind: 'passed', text: STATUS_TEXT.pass};
        if (result === 'fail') return {kind: 'failed', text: withReason(`${STATUS_TEXT.fail}: `, reasonText(reason ?? result))};
        if (result === 'not-run') return reason === 'cancelled' ? {kind: 'cancelled', text: 'Cancelled'}
            : {kind: 'not-run', text: reason === 'no-check' ? 'Nothing to check' : withReason('Not run: ', reasonText(reason ?? result))};
        return {kind: 'failed', text: quickCheckResultText({result, reason})};
    });
}

/** How each package's part of the last start check ended, with the six result texts of the EP quick check (H3). */
export function startResultLines(results: readonly StartCheckResult[]): {text: string; failed: boolean}[] {
    return results.map(({package: name, result, reason}) => ({
        text: `${name ?? START_CHECK_TEXT.crashed}: ${result === 'record-only' ? QUICK_CHECK_TEXT.passed
            : result === 'not-run' && reason === 'no-check' ? 'nothing to check' : quickCheckResultText({result, reason})}`,
        failed: result === 'fail',
    }));
}

/** What the start check runs on this machine, per package. */
export async function requestStartCheckPlan(baseUrl: string, signal?: AbortSignal, request: typeof fetch = fetch): Promise<PackagePlan[]> {
    const response = await certifyRequest(baseUrl, 'start_check/plan', request, {signal});
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!Array.isArray(data.packages)) throw new Error('Invalid start check plan');
    return data.packages;
}

/** Start the start check, with the app's extra fields (freemocap: the Blender path chosen in Blender settings, null:
 * the server's best guess). `cameras`: the certify labels of the cameras to check (absent: each camera); `onlyCameras`:
 * only the camera part runs ("Check now"). Null when accepted, else the server's reason (other work runs, a check runs)
 * with its code (`quick-check-running`: a check or the full benchmark runs). */
export async function requestStartCheck(baseUrl: string, request: typeof fetch = fetch, options: Readonly<Record<string, string | null>> = {},
                                        {cameras, onlyCameras = false}: {cameras?: readonly string[]; onlyCameras?: boolean} = {}):
    Promise<{code?: string; text: string} | null> {
    const response = await certifyRequest(baseUrl, 'start_check', request, {method: 'POST',
        body: {...options, ...(cameras ? {cameras} : {}), ...(onlyCameras ? {only_cameras: true} : {})}});
    if (response.ok) return null;
    const body: unknown = await response.json().catch(() => null);
    const code = (body as {detail?: {code?: unknown}} | null)?.detail?.code;
    return {code: typeof code === 'string' ? code : undefined, text: describeError(body) || `${QUICK_CHECK_TEXT.couldNotStart}HTTP ${response.status}`};
}
