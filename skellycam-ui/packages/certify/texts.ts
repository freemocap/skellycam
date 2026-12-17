/**
 * The texts of the certify screens, English only. `certifyTexts(appName)` is the one object of every text, with the
 * app's name where a text names the app. The tables that name no app are in `text-tables.ts`.
 */
import {
    CAMERA_NOT_CHECKED, CAMERA_REASON_TEXT, CERTIFICATION_TEXT, FULL_BENCHMARK_TEXT, plural, QUICK_CHECK_TEXT, REASON_TEXT, START_CHECK_TEXT, STATUS_TEXT,
} from './text-tables.ts';
import type {CertificationPair, CertificationRun, PendingReport} from './types.ts';

export function certifyTexts(appName: string, startCheckOptional?: string) {
    const sendAndOpenLabel = (pendingCount: number) => `Send report${pendingCount > 1 ? 's' : ''} and open ${appName}`;
    return {
        certification: {
            ...CERTIFICATION_TEXT,
            title: `Certify ${appName} on this system`,
            reports: `Help ${appName} by sharing your (anonymous) results`,
            doNotSend: `Do not send and open ${appName}`,
        },
        startCheck: {
            ...START_CHECK_TEXT,
            required: `Before ${appName} can start, we just need to verify a few things work on your system, as we have not seen some parts of it before.`,
            optional: startCheckOptional ?? `Checks the cameras and runs ${appName}'s own checks that have no reviewed result on this system.`,
        },
        fullBenchmark: FULL_BENCHMARK_TEXT,
        quickCheck: QUICK_CHECK_TEXT,
        status: STATUS_TEXT,
        checkWatch: {
            hung: `The check hung: no progress for 3 minutes. Restart ${appName} and try again.`,
            serverStopped: `The server stopped. Restart ${appName} and try again.`,
        },
        cameraReasons: {
            ...CAMERA_REASON_TEXT,
            'no-access': `${appName} has no access to the camera`,
            'no-permission': `${appName} has no camera permission`,
        } as Readonly<Record<string, string>>,
        /** The report pop-up's send button (plural while the server lists more than one pending report). */
        sendAndOpenLabel,
        /** What the report pop-up's right-hand button does, in one sentence. */
        footerActionText: (action: 'submit' | 'issue-form', pendingCount: number) => action === 'submit'
            ? `${sendAndOpenLabel(pendingCount)} sends this report to the ${appName} team as a public issue on GitHub.`
            : `${CERTIFICATION_TEXT.issueForm} saves this report and opens the GitHub form to attach it to.`,
        /** The pop-up of an unchecked camera model (ADR-E9BT). */
        uncheckedCamera: {
            title: 'New camera model',
            body: (names: string) => `${appName} has not checked ${names} on this system yet. The check takes about 30 seconds. Then the cameras turn on.`,
            checkNow: 'Check now',
            notNow: 'Not now',
            notNowNote: `"Not now" turns the cameras on at once. ${appName} does not ask about this model again until ${appName} restarts.`,
            hung: (name: string) => `Camera ${name} stopped responding in the check. Unplug it and plug it in again, then turn it on. The other cameras are on.`,
            hungModel: (model: string) => `A ${model} camera stopped responding in the check. ${appName} keeps each ${model} camera off. Unplug them and plug them in again, then turn them on.`,
            stoppedBadly: (models: string) => `The check stopped before it ended. ${appName} keeps the ${models} cameras off. Unplug them and plug them in again, then turn them on.`,
            cancelled: 'The check was cancelled. The cameras are still off.',
            turnOnNow: 'Turn cameras on',
            close: 'Close',
            buttonMark: CAMERA_NOT_CHECKED,
            checkAllAgain: 'Check all cameras again',
        },
        /** "Share N reports with <app>, F with a failure". */
        pendingSummary: (pending: readonly PendingReport[]) => {
            const failures = pending.filter(report => report.has_failure).length;
            return `Share ${plural(pending.length, 'report')} with ${appName}${failures ? `, ${failures} with a failure` : ''}`;
        },
    };
}

export type CertifyTexts = ReturnType<typeof certifyTexts>;

/** "<item> on <device>" of a run's item. The app gives its own (freemocap: the EP and GPU names of its state). */
export type PairLabel = (pair: CertificationPair) => string;
export const keyPairLabel: PairLabel = pair => `${pair.execution_provider} on ${pair.device_key ?? 'its device'}`;

export const reasonText = (reason: string): string | null => REASON_TEXT[reason] === undefined ? reason : REASON_TEXT[reason];

/** A text that ends in ": " with its reason, or without the ": " when the reason is a note for the team. */
export const withReason = (text: string, why: string | null): string => why === null ? text.replace(/: $/, '') : text + why;

/**
 * How a check ended, from its result and reason. A cancel is `not-run` with the reason `cancelled`; `error` (certify()
 * raised; the reason is the exception class) and any new result say it could not start.
 */
export function quickCheckResultText({result, reason}: {result: string; reason?: string}): string {
    if (result === 'pass') return QUICK_CHECK_TEXT.passed;
    if (result === 'fail') return withReason(QUICK_CHECK_TEXT.failed, reasonText(reason ?? result));
    if (result === 'not-run') return reason === 'cancelled' ? QUICK_CHECK_TEXT.cancelled : withReason(QUICK_CHECK_TEXT.notRun, reasonText(reason ?? result));
    if (result === 'crashed') return QUICK_CHECK_TEXT.crashed;
    return withReason(QUICK_CHECK_TEXT.couldNotStart, reasonText(reason ?? result));
}

/** The running check as F10 words it: checks done of total, and the plan's one-off estimate; no countdown. A full
 * benchmark is named as such. */
export function quickCheckProgressText(run: CertificationRun, pairLabel: PairLabel = keyPairLabel, machine = 'this system'): string {
    const done = run.total === undefined ? 'starting' : `${run.done} of ${run.total} checks done`;
    const estimate = run.seconds_estimate === undefined ? '' : `, up to about ${run.seconds_estimate} seconds`;
    // A start check has no items: it checks this machine, one package after the other.
    const what = run.items[0] ? pairLabel(run.items[0]) : `${machine}${run.package ? ` (${run.package})` : ''}`;
    return `${run.level === 'full' ? 'Full benchmark' : 'Quick check'} of ${what}: ${done}${estimate}.`;
}
