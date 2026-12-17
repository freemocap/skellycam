/**
 * The plain text tables of the certify screens and the one `plural`, in a leaf file: it imports no other file of the
 * package, so the files that use the tables form no import cycle (specs/shared-packages.md 5.4). `certifyTexts(appName)`
 * of `texts.ts` adds the texts that name the app.
 */

export const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? '' : 's'}`;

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

/** The button mark while a detected camera model is not checked (`certifyTexts(appName).uncheckedCamera.buttonMark`). */
export const CAMERA_NOT_CHECKED = '· camera not checked';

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

/** The words of a check status: "Pass" (green), "Warning: <reason>" (yellow), "Fail: <reason>" (red) (owner, Q306, Q317). */
export const STATUS_TEXT = {pass: 'Pass', warning: 'Warning', fail: 'Fail'} as const;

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

/** The six lines saying how a quick check ended (user-confirmed wording, 2026-11-19), in one place. */
export const QUICK_CHECK_TEXT = {
    passed: 'Quick check passed',
    failed: 'Quick check failed: ',
    notRun: 'Quick check did not run: ',
    crashed: 'Quick check stopped unexpectedly',
    couldNotStart: 'Quick check could not start: ',
    cancelled: 'Quick check cancelled',
} as const;

/** The texts for the person of the common reason codes, word for word as `COMMON_TEXTS` of the server's
 * `report_file.py` (report format 5.3; a test compares the two). `null`: a note for the team, never shown as a reason. */
export const COMMON_REASON_TEXT: Readonly<Record<string, string | null>> = {
    'timed-out': 'The check took longer than its time limit.',
    'crashed': 'The check stopped with an error.',
    'bad-output': 'The check gave a result that cannot be read.',
    'hung-at-exit': 'The check did not close after it finished.',
    'cancelled': 'The run was cancelled before this check ended.',
    'gpu-busy': 'Another task used the GPU.',
    'cameras-busy': 'Another app used the cameras.',
    'interrupted': 'The run stopped before it ended.',
    'not-selected': 'This check was not selected for the run.',
    'not-built': null,
    'over-budget': 'The time limit of the run ended before this check.',
    'raised': 'The check stopped with an unexpected error.',
};

/** The common codes, then plain sentences for the reason codes of the packages' checks (skellytracker's REASON_CODES.md
 * and freemocap's checks: a failed freemocap module names its failed check); any other code shows as sent. A code that
 * an app never gets never shows. */
export const REASON_TEXT: Readonly<Record<string, string | null>> = {
    ...COMMON_REASON_TEXT,
    'models-missing': 'a model file it needs is not on this system',
    'test-media-missing': 'its test images are missing or damaged',
    'video-not-passed': 'the video check did not pass',
    'cpu-reference-missing': 'the CPU reference check did not pass',
    'posthoc-session': 'a post-hoc processing session did not start and run on this system',
    'realtime-session': 'a real-time processing session did not start and run on this system',
    'bad-hash': 'the sample recording is not the expected file, so it was not used',
    'recording-missing': 'the sample recording was not ready, so it did not run',
    'ep-not-passed': 'its GPU provider did not pass its own check in this run',
    'not-installed': 'it is not installed on this system',
    'reason-lost': 'its result was kept, but its reason was lost when the run stopped',
};
