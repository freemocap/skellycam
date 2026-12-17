import {certifyRequest, describeError} from './http.ts';
import {type CertifyTexts, QUICK_CHECK_TEXT, quickCheckResultText, reasonText, withReason} from './texts.ts';
import type {CertificationRun, PackagePlan, StartCheckResult} from './types.ts';

export type {PackagePlan, StartCheckResult} from './types.ts';

/** The texts of the start check (decisions 13 to 17) that name no app; "system" for the computer in this dialog.
 * `certifyTexts(appName)` adds the others. */
export const START_CHECK_TEXT = {
    heading: 'Quick system checks to run:',
    cameras: 'The camera check opens each connected camera, records a 3-second test clip and then deletes it. Close other camera apps (for example LogiTune, Razer Synapse, Teams, browser tabs) first.',
    loadingPlan: 'Reading what the check runs…',
    couldNotReadPlan: 'Could not read what the check runs: ',
    progressName: 'this system',
    crashed: 'The check',
} as const;

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? '' : 's'}`;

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

/** A plain sentence for each reason code of skellycam (its REASON_CODES.md) that a person sees, said of one camera after
 * its name ("Logitech C922 — does not send MJPG video at 30 fps or more"; owner, Q311, Q314, ADR-3BJ7). The codes that are
 * notes for the team only (`INFO_CODES` of the server) have no text: the server never sends them. Any other code, an
 * exception class or none, shows as a check that did not pass. The two codes that name the app are in `certifyTexts`. */
export const CAMERA_REASON_TEXT: Readonly<Record<string, string>> = {
    'timed-out': 'its check took longer than the time limit',
    'crashed': 'its camera process stopped unexpectedly',
    'bad-output': 'its check gave a result that could not be read',
    'hung-at-exit': 'its check did not close at the end',
    'cancelled': 'the check was cancelled',
    'no-version': 'the SkellyCam version is not known',
    'no-commit': 'the SkellyCam build is not known',
    'modified-tree': 'SkellyCam has local changes',
    'tree-not-checked': 'SkellyCam was not checked for local changes',
    'cameras-busy': 'another camera window or camera check was open',
    'over-budget': 'the quick check ran out of time before this camera',
    'backend-missing': 'the camera system of this computer is missing',
    'no-camera': 'no camera was found',
    'ring-lapped': 'frames were lost before they could be compared',
    'no-mjpg-mode': 'does not send MJPG video at 30 fps or more',
    'camera-in-use': 'another program is using the camera',
    'hung': 'stopped responding',
    'rate-low': 'sends fewer frames per second than it should; try more light',
    'rate-high': 'sends more frames per second than it should',
    'too-dark': 'the image was too dark to check',
    'too-bright': 'the image was too bright to check',
    'no-frame': 'no frames from the camera',
    'readback-differs': 'does not keep a setting that was set',
    'setting-reverted': 'changed a setting back by itself',
    'no-image-effect': 'a setting did not change the image',
    'jpeg-damaged': 'sends damaged JPEG frames',
    'jpeg-size-differs': 'sends frames of the wrong size',
    'mode-not-granted': 'did not give the video format that was asked for',
    'take-not-finished': 'the test recording did not finish',
    'take-error': 'the test recording had an error',
    'rows-differ': 'the timing data of the test recording does not match its frames',
    'missing-rows': 'frames are missing from the test recording',
    'gaps-unexplained': 'the test recording has gaps that cannot be explained',
    'group-rate-off': 'the frame rate of the test recording is wrong',
    'too-few-frames': 'the test recording has too few frames',
    'frame-not-decodable': 'the test recording has frames that cannot be read',
    'fat-disk': 'the recording folder is on a FAT disk that cannot store files over 2 GB',
    'disk-stall': 'writing the test recording stalled',
    'write-error': 'writing the test recording failed',
    'clock-base-differs': 'its frame times use a different clock',
    'clock-unknown': 'the clock of its frame times is not known',
    'sample-after-arrival': 'its frame times are later than the arrival times',
    'sample-too-early': 'its frame times are too far from the arrival times',
    'sequence-unreliable': 'its frame numbers do not show the dropped frames',
    'has-sequence': 'sends frame numbers',
    'frame-gaps': 'dropped frames during the test recording',
    'gate-check-failed': 'a required check failed',
    'gate-check-not-run': 'a required check did not run',
    'no-manual-exposure': 'has no manual exposure',
    'prior-failure': 'failed earlier in the check, so it was not opened again',
    'prior-check-failed': 'an earlier check of this camera did not pass',
    'camera-wedged': 'stopped responding; unplug it and plug it in again',
    'camera-not-restored': 'a setting was not put back after the check',
    'not-deleted': 'the test files could not be deleted',
    'no-jpeg': 'Intel Quick Sync gave no JPEG',
    'frames-late': 'Intel Quick Sync encoding was too slow',
    'not-found': 'was not found when it was opened',
    'usb-bandwidth': 'the USB port does not have enough bandwidth; try another USB port',
    'no-mode': 'does not have the video mode that was asked for',
    'below-floor': 'has no mode of 30 fps or more at 640 × 360 or larger',
    'open-failed': 'could not be opened',
    'first-frame-timeout': 'sent no image within 5 seconds',
    'not-ready': 'was not ready within 15 seconds',
    'control-failed': 'a camera setting could not be changed',
    'device-removed': 'was unplugged during the check',
    'stalled': 'stopped sending images',
    'previous-process-alive': 'an earlier camera process still holds the camera',
    'not-killed': 'an earlier camera process could not be stopped; restart the computer',
    'camera-close-cut': 'the camera process could not be closed; restart the computer',
    'start-method-fork': 'the camera process could not start',
    'stream-error': 'the video stream gave an error',
    'format-changed': 'the video format changed during the check',
    'auto-not-off': 'auto focus could not be turned off',
    'control-absent': 'does not have this control',
    'focus-not-settable': 'focus cannot be set',
    'no-focus-value': 'gave no focus value',
    'too-little-detail': 'the image has too little detail to check focus',
    'focus-step-stopped': 'the focus check stopped at an earlier camera',
};
export const cameraReasonText = (texts: CertifyTexts, reason?: string): string => (reason && texts.cameraReasons[reason]) || 'did not pass a check';

/** The words of a check status: "Pass" (green), "Warning: <reason>" (yellow), "Fail: <reason>" (red) (owner, Q306, Q317). */
export const STATUS_TEXT = {pass: 'Pass', warning: 'Warning', fail: 'Fail'} as const;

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
