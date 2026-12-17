import {useCallback, useEffect, useRef, useState} from 'react';
import {ButtonSm, DangerCallout, Modal, SubactionHeader} from '@skellycam/style';
import {useCertifyApp} from './context.tsx';
import {certifyTexts} from './texts.ts';
import {useHandIn} from './useHandIn.ts';
import {useCheckWatch} from './useCheckWatch.ts';
import {
    certificationButtonSuffix, cleanNote, leftOutLines, reportFooterAction, reportingOn, reportsReady, submitText, handedIn, ISSUE_FORM_URL, issueFormProminent, issueLabel,
    outboxLine, pendingRows,
} from './certification-hand-in.ts';
import {CERTIFICATION_TEXT} from './text-tables.ts';
import {ReportMarkdown} from './ReportMarkdown.tsx';
import {StartCheckSection} from './StartCheckSection.tsx';
import './certification-sections.css';
import {FullBenchmarkSection} from './FullBenchmarkSection.tsx';

/** The button after the Streaming and Playback tabs, clear of the pages' toolbars at the right: a fixed label with a suffix from the server state (25). */
export function CertificationButton() {
    const {connected: isConnected, certification, remote, onOpen} = useCertifyApp();
    // With no relay address certify is off: no button, also before the first state arrives (no flash).
    if (!reportingOn(certification)) return null;
    const suffix = certificationButtonSuffix(certification, remote);
    // Dimmed to the inactive tab colour (5.8:1); the quaternary rule colours its label with --color-text-primary, so a class has no effect.
    return <div className={isConnected ? undefined : 'dim-working'}>
        <ButtonSm text={suffix ? `${CERTIFICATION_TEXT.button} ${suffix}` : CERTIFICATION_TEXT.button} buttonType="quaternary"
                  onClick={onOpen}/>
    </div>;
}

const link = (url: string, text: string) => <a href={url} target="_blank" rel="noreferrer">{text}</a>;

/**
 * The Certification dialog (decision 26, the SettingsModal pattern; the owner's notes of 2026-11-20): the title, the
 * start check's table with its run and cancel, and the reports to hand in: the list of pending reports, "View reports"
 * (the exact file) under it, the note, "Save file and open issue form", the hand-ins already made and the kept files, and
 * the full benchmark, offered once the start check is not required. With reporting off (ADR-H30H) the dialog has no
 * reports section, no full benchmark and no report pop-up, and its footer is only "Continue". Once the app is not locked, the footer has "Do not
 * send + Continue" and "Send reports + Continue" while reports wait to be sent, else only "Continue"; Continue closes the
 * dialog, which opens the app after a start check (the owner's mockup and notes of 2026-12-10, ADR-D2XS). Everything shown comes
 * from the current server state and the answers to this window's requests; no label changes with history and no working
 * button is greyed out. `required` (the server's `start_required`, decision 14, or a running full benchmark): the dialog
 * has no dismiss and no overlay; the layout locks the rest of the app (ADR-X7JD).
 * During a check the dialog shows what the user needs (ADR-X7JD, ADR-3YWF, ADR-X57J), from what this window observes now:
 * - running: the turning icon of the running row, while the run of the server state changes;
 * - hung: connected, and the run did not change for 180 s: no progress and no heartbeat (the server's "still running"
 *   signal every 30 s while the check's process is alive). A line says so, and the icon stops turning;
 * - failed: the row's result from the server;
 * - server stopped: the connection is lost, and the last state before the loss had a running check. A line says so,
 *   and no row turns, because the state clears at once (ADR-TPG7).
 * Each line tells the way out: restart the app and try again. Progress, a heartbeat or a new connection clears it;
 * no line gates a request.
 */
export function CertificationDialog({open, onClose, required = false}: {open: boolean; onClose: () => void; required?: boolean}) {
    const {appName, connected: isConnected, certification, httpBase, serverKey, beforeStartCheck, extraSections, startCheckOptional, dialogSize = 'md'} = useCertifyApp();
    const texts = certifyTexts(appName, startCheckOptional);
    const alarm = useCheckWatch(certification?.run, isConnected);
    const handIn = useHandIn(httpBase, serverKey, open, certification);
    const {list, view, message} = handIn;
    // The report pop-up: opened by "View reports", or by the send's issue-form fallback; closed for this file only.
    const [reportAsked, setReportAsked] = useState(false);
    const [closedView, setClosedView] = useState<typeof handIn.shownView>(null);
    const viewButton = useRef<HTMLSpanElement>(null);
    const shown = handIn.shownView;
    const reporting = reportingOn(certification);
    const showReport = Boolean(reporting && shown && shown !== closedView && (reportAsked || message?.offerIssueForm));
    const closeReport = useCallback(() => {
        setReportAsked(false);
        setClosedView(shown);
        viewButton.current?.querySelector('button')?.focus();
    }, [shown]);

    // "Sent!" shows for 1.5 s, then the pop-ups close so the app is in view; the timer goes with the dialog.
    const {phase, clearPhase} = handIn;
    useEffect(() => {
        if (phase !== 'sent') return;
        const timer = setTimeout(() => { clearPhase(); setReportAsked(false); setClosedView(shown); if (!required) onClose(); }, 1500);
        return () => clearTimeout(timer);
    }, [phase, clearPhase, shown, required, onClose]);

    useEffect(() => {
        if (!open || (required && !showReport)) return;
        const onKeyDown = (event: KeyboardEvent) => {
            if (event.key !== 'Escape') return;
            if (showReport) closeReport(); else onClose();
        };
        window.addEventListener('keydown', onKeyDown);
        return () => window.removeEventListener('keydown', onKeyDown);
    }, [open, onClose, required, showReport, closeReport]);

    // Required: focus starts inside the pop-up (the rest of the app is inert, so Tab cycles within it).
    const dialogRef = useRef<HTMLDivElement>(null);
    useEffect(() => { if (open && required) dialogRef.current?.focus(); }, [open, required]);

    if (!open) return null;
    const pending = certification?.pending_reports ?? [];
    const prominent = issueFormProminent(list, message, view);
    const ready = reportsReady(certification);
    const sharing = reporting && ready && pending.length > 0;
    // The send's "Sent!" stays in sight until the dialog closes, also once the server lists nothing pending.
    const offer = sharing || (reporting && phase !== 'idle');
    const footer = shown ? reportFooterAction(list, shown.file, message, pending.length) : null;

    return <>
        {/* Anchored at a fixed top, so the one step when the reports appear grows downward and nothing above moves.
            Required: no dismiss, and the layer takes each pointer event of the window (ADR-X7JD). */}
        <Modal open title={texts.certification.title} size={dialogSize} anchor="top" dismissible={!required} closeOnEscape={false}
               onClose={onClose} panelRef={dialogRef}
               footer={required ? undefined : offer ? <>
                   {/* "Do not send": the pending reports stay pending, and a kept file of theirs is deleted so nothing is retried. */}
                   {/* Not while a send is in flight: its answer would race the mark. */}
                   <ButtonSm text={CERTIFICATION_TEXT.doNotSendContinue} buttonType="secondary" disabled={phase === 'submitting'} onClick={() => {
                       if (pending.length) handIn.notSent(pending.map(report => report.report_id));
                       onClose();
                   }}/>
                   {/* Closes only after the send is accepted ("Sent!", then the timer above); a failure stays here with its message. */}
                   <SendButton phase={phase} text={submitText(phase, CERTIFICATION_TEXT.sendReportsContinue)} className={prominent ? '' : 'primary accent'}
                               buttonType={prominent ? 'secondary' : ''} onClick={() => { setClosedView(null); handIn.submit(); }}/>
               </> : <ButtonSm text={CERTIFICATION_TEXT.continue} textColor="text-white" className="primary accent" onClick={onClose}/>}>
            {/* Only the body scrolls, between the title and the footer. None in the footer while the app is locked (the start
                check is required, also after a cancel, or a full benchmark runs): the server does not release the app then. */}
            <p className="text sm text-white">{certification?.start_required ? texts.startCheck.required : texts.startCheck.optional}</p>
            {alarm && <DangerCallout>
                <p>{alarm === 'hung' ? texts.checkWatch.hung : texts.checkWatch.serverStopped}</p></DangerCallout>}

            {beforeStartCheck}
            <StartCheckSection frozen={alarm !== null}/>
            {extraSections}

            {reporting && <div className="modal-section">
                <SubactionHeader text={<strong>{texts.certification.reports}</strong>} className="text-white"/>
                {!ready && <p className="text sm text-gray">{CERTIFICATION_TEXT.resultsLater}</p>}
                {ready && !pending.length && <p className="text sm text-gray">{CERTIFICATION_TEXT.nothingPending}</p>}
                {sharing && <>
                    <p className="text sm text-white">{texts.pendingSummary(pending)}</p>
                    <ul className="text sm text-gray">
                        {pendingRows(pending, list).map(row => <li key={row.report_id}>{row.text}</li>)}
                    </ul>
                    <span ref={viewButton} className="flex flex-row">
                        <ButtonSm text={CERTIFICATION_TEXT.viewReports} buttonType="secondary" onClick={() => {
                            setReportAsked(true);
                            setClosedView(null);
                            handIn.viewReport();
                        }}/>
                    </span>
                    <label className="text sm text-gray flex flex-col gap-1">
                        {CERTIFICATION_TEXT.noteLabel}
                        <textarea className="certify-note-input" rows={3} maxLength={2000} value={handIn.note}
                                  onChange={event => handIn.setNote(event.target.value)}/>
                    </label>
                    {/* The field keeps what was typed (no caret jumps); the preview shows what the file will hold. */}
                    <p className="text sm text-darkgray">{CERTIFICATION_TEXT.privacy}</p>
                    <p className="text sm text-darkgray">{CERTIFICATION_TEXT.noteKept}</p>
                    {cleanNote(handIn.note) !== handIn.note && <p className="text sm text-gray pre-wrap-anywhere">
                        {CERTIFICATION_TEXT.noteCleaned}{cleanNote(handIn.note)}</p>}
                </>}
                {message && <p className={`text sm ${message.error ? 'text-error' : 'text-white'}`} role="status">
                    {message.text}{message.issueUrl && <>: {link(message.issueUrl, message.issueUrl)}</>}</p>}
                {shown && leftOutLines(shown.file).map(line => <p key={line} className="text sm text-error">{line}</p>)}
                {view && !showReport && message?.offerIssueForm && <div className="flex flex-row">
                    <ButtonSm text={CERTIFICATION_TEXT.issueForm} textColor="text-white" className="primary accent" onClick={handIn.issueForm}/>
                </div>}
                {list?.outbox.map(entry => <div key={entry.sha256} className="certify-note">
                    <span>{outboxLine(entry)}</span>
                </div>)}
                {handedIn(list).map(group => <div key={group.issueUrl ?? 'opened'} className="certify-note">
                    <span>{group.issueUrl ? <>Shared as {link(group.issueUrl, issueLabel(group.issueUrl))}</>
                        : <>{CERTIFICATION_TEXT.issueFormOpened} ({link(ISSUE_FORM_URL, CERTIFICATION_TEXT.openIssueFormAgain)})</>}
                        {' '}· {group.reportIds.length} report{group.reportIds.length === 1 ? '' : 's'}</span>
                </div>)}
            </div>}

            {/* Offered once the start check is not required; the server refuses a start until it passed. */}
            {reporting && certification && !certification.start_required && <FullBenchmarkSection frozen={alarm !== null}/>}
        </Modal>

        {/* Only the report body scrolls, between the header and the footer. */}
        <Modal open={Boolean(showReport && shown)} stack={1} size="lg" closeOnEscape={false} onClose={closeReport}
               title={shown ? `${shown.file.file_name} (${shown.file.size_bytes} bytes)` : ''} label={CERTIFICATION_TEXT.viewReports}
               footer={shown && <div className="flex flex-col gap-1 w-full">
                   {/* The answer line (reserved, so nothing jumps), then Close left and the action right. */}
                   {footer && <div>
                       <p className="text sm text-white"><strong>{texts.certification.reports}</strong></p>
                       <p className="text sm text-gray">{texts.footerActionText(footer, pending.length)}</p>
                   </div>}
                   {leftOutLines(shown.file).map(line => <p key={line} className="text sm text-error">{line}</p>)}
                   <p className={`text sm certify-answer-line ${message?.error ? 'text-error' : 'text-white'}`} role="status">
                       {message ? <>{message.text}{message.issueUrl && <>: {link(message.issueUrl, message.issueUrl)}</>}</>
                           : footer === 'issue-form' ? (list?.relay_enabled === false ? CERTIFICATION_TEXT.relayNotSetUp
                               : !shown.file.fits_relay ? CERTIFICATION_TEXT.tooLarge : '') : ''}</p>
                   <div className="flex flex-row gap-2 justify-content-space-between">
                       <ButtonSm text={texts.certification.doNotSend} buttonType="secondary" textColor="text-white" onClick={() => {
                           closeReport();
                           if (!required) onClose();
                       }}/>
                       {footer === 'submit' && <SendButton phase={phase} text={submitText(phase, texts.sendAndOpenLabel(pending.length))} className="primary accent"
                                                           buttonType="" onClick={handIn.submit}/>}
                       {footer === 'issue-form' && <ButtonSm text={CERTIFICATION_TEXT.issueForm} textColor="text-white"
                                                             className="primary accent" onClick={handIn.issueForm}/>}
                   </div>
               </div>}>
            {/* The exact file the server returned, read as Markdown; never rebuilt here. */}
            {shown && <ReportMarkdown text={shown.file.content}/>}
        </Modal>
    </>;
}

/** The single send action's button: grey (the secondary style), busy and not clickable with the turning icon while the
 * send is in flight, and grey on "Sent!"; teal only while it is clickable (ADR-2CC2). */
const SendButton = ({phase, text, className, buttonType, onClick}: {phase: string; text: string; className: string; buttonType: string;
                     onClick: () => void}) =>
    <span className="certify-busy" aria-busy={phase === 'submitting'}>
        <ButtonSm text={text} textColor="text-white" className={phase === 'idle' ? className : ''} buttonType={phase === 'idle' ? buttonType : 'secondary'}
                  disabled={phase !== 'idle'} iconClass={phase === 'submitting' ? 'loader-icon' : ''} onClick={onClick}/>
    </span>;
