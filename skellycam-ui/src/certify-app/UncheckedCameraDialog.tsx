import {type ReactNode, useEffect, useMemo, useReducer} from 'react';
import ButtonSm from '@/components/ui-components/ButtonSm';
import Modal from '@/components/ui-components/Modal';
import Callout from '@/components/ui-components/Callout';
import {useCertifyApp} from './context';
import {requestQuickCheckCancel} from './http';
import {CERTIFICATION_TEXT} from './certification-hand-in';
import {requestStartCheck} from './start-check';
import {certifyTexts, quickCheckProgressText} from './texts';
import {CheckNowFlow, modelNames, type NotNowModel, stillUnchecked} from './unchecked-camera';
import {PAUSED, useCheckWatch} from './useCheckWatch';
import type {UncheckedModel} from './types';

/**
 * The pop-up of an unchecked camera model (ADR-E9BT): the shared `Modal` with "Check now" and "Not now".
 * The app opens it with the models of the server's 409 `camera-unchecked` and gives `turnOn(notNowModels)`, which sends
 * the same turn-on again with the current settings. Mount it again (a new `key`) for each 409. A check shows its progress
 * and "Cancel check"; its icon turns while the run in the server state changes, also while the run cleans up, and stops
 * only after the hung time of the dialog (`useCheckWatch`).
 */
export function UncheckedCameraDialog({open, models, turnOn, onClose}: {
    open: boolean;
    models: readonly UncheckedModel[];
    turnOn: (notNowModels: NotNowModel[]) => void;
    onClose: () => void;
}) {
    const {appName, connected, certification, httpBase, serverKey, pairLabel} = useCertifyApp();
    const texts = certifyTexts(appName);
    const words = texts.uncheckedCamera;
    const [, rerender] = useReducer((count: number) => count + 1, 0);
    // One flow for each pop-up; the server identity at the open is its own.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    const flow = useMemo(() => new CheckNowFlow({serverKey, models, texts, turnOn, changed: rerender,
        start: labels => requestStartCheck(httpBase, fetch, {}, {cameras: labels, onlyCameras: true})}), []);
    useEffect(() => flow.observe(certification, serverKey), [flow, certification, serverKey]);
    const phase = flow.phase;
    useEffect(() => { if (phase.kind === 'closed') onClose(); }, [phase.kind, onClose]);
    const run = certification?.run?.cameras_only ? certification.run : undefined;
    const alarm = useCheckWatch(run, connected);
    if (!open || phase.kind === 'closed') return null;

    const ask = <>
        <ButtonSm text={words.notNow} buttonType="secondary" onClick={() => flow.notNow()}/>
        <ButtonSm text={words.checkNow} textColor="text-white" className="primary accent" onClick={() => void flow.checkNow(certification)}/>
    </>;
    const close = <ButtonSm text={words.close} buttonType="secondary" onClick={() => flow.close()}/>;
    let body: ReactNode;
    let footer: ReactNode;
    if (phase.kind === 'ask' || phase.kind === 'starting') {
        body = <>
            <p className="text sm">{words.body(modelNames(models))}</p>
            <p className="text sm text-gray">{words.notNowNote}</p>
            {phase.kind === 'ask' && phase.refusal && <Callout tone="error">{phase.refusal}</Callout>}
        </>;
        footer = phase.kind === 'starting' ? <ButtonSm text={CERTIFICATION_TEXT.runningQuickChecks} buttonType="secondary" disabled/> : ask;
    } else if (phase.kind === 'running') {
        body = <p className="text sm flex flex-row items-center gap-1">
            <span className="icon loader-icon icon-size-20" role="img" aria-label="Running" style={alarm ? PAUSED : undefined}/>
            <span>{run ? quickCheckProgressText(run, pairLabel) : CERTIFICATION_TEXT.runningCheck}</span>
        </p>;
        footer = <ButtonSm text={CERTIFICATION_TEXT.cancelCheck} buttonType="secondary" onClick={() =>
            requestQuickCheckCancel(httpBase).catch(error => console.warn('Could not cancel the camera check:', error))}/>;
    } else {
        const {end} = phase;
        body = <p className="text sm" role="status">{end.kind === 'turn-on' ? '' : end.text}</p>;
        // A cancel can write a row, so the answers follow the server's unchecked list (ADR-E9BT).
        footer = end.kind !== 'cancelled' ? close : stillUnchecked(certification, models) ? ask
            : <>{close}<ButtonSm text={words.turnOnNow} textColor="text-white" className="primary accent" onClick={() => flow.turnOnNow()}/></>;
    }
    return <Modal open title={words.title} size="sm" onClose={() => flow.close()} footer={footer}>{body}</Modal>;
}
