// The harness page `certify` of T-PKG-14 (specs/shared-packages.md 5.4 "The reporting switch", 9): the Certification
// button, the dialog and the pop-up of an unchecked camera of @skellycam/certify in two hosts: the SkellyCam app (its
// SkellycamCertifyApp, its store and its UncheckedCameraPrompt, fed by a snapshot of its connection slice) and a host of
// the FreeMoCap form (three packages, startOptions, pairLabel, beforeStartCheck and extraSections). A fake fetch
// answers the /certify routes and keeps each request; any other route gets 404. The tests call `window['certify']`.
import '@skellycam/player/tests/harness/no-network.ts';   // first: no request leaves the page (ADR-8HHG)
import {useEffect, useState} from 'react';
import ReactDOM from 'react-dom/client';
import {flushSync} from 'react-dom';
import {Provider} from 'react-redux';
import '@/index.css';
import {store} from '@/store';
import {serverUrls} from '@/services/server/server-helpers/server-urls';
import {serverStateReceived, wsConnectionChanged} from '@/store/slices/connection/connection-slice';
import type {AppStateMessage} from '@/store/slices/connection/connection-types';
import {SkellycamCertifyApp} from '@/components/certification/certify-app-values';
import {UncheckedCameraPrompt} from '@/components/certification/UncheckedCameraPrompt';
import {CAMERA_UNCHECKED_EVENT} from '@skellycam/cameras';
import {CertificationButton, CertificationDialog, CertifyAppProvider, type CertifyAppValues, type CertifyState, UncheckedCameraDialog} from '@skellycam/certify';

export interface StartOptions {
    app: 'skellycam' | 'freemocap';
    reporting?: boolean;   // `reporting_enabled` of the state; no value: the state has no field
}

// no server: a server URL that a missed fake answer sends to reaches nothing (RFC 2606: .invalid never resolves; ADR-8HHG)
serverUrls.setHost('no-server.invalid');
serverUrls.setPort(9);

const MODEL = {device: '046d:085c', product: 'C922 Pro Stream Webcam', name: 'Logitech C922', camera_ids: ['cam0']};
const PLAN = {package: 'skellycam', seconds_estimate: 30, downloads: [], system_changes: [], checks: ['cameras'], total: 1, risks: []};

/** A state with two reports to file, a passed start check and one unchecked camera model. */
const certification = (reporting?: boolean): CertifyState => ({
    host: {name: 'h', os: 'o'}, gpu_held_by: [], start_required: false,
    pending_reports: [{report_id: 'r0', has_failure: false}, {report_id: 'r1', has_failure: true}],
    start_results: [{package: 'skellycam', result: 'pass'}],
    unchecked_cameras: [{device: MODEL.device, product: MODEL.product, name: MODEL.name, label: 'cam.media-foundation.046d-085c.0',
        camera_ids: MODEL.camera_ids, not_now: false}],
    ...(reporting === undefined ? {} : {reporting_enabled: reporting}),
});

const requests: {method: string; path: string; body?: unknown}[] = [];
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), {status, headers: {'Content-Type': 'application/json'}});

window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(input instanceof Request ? input.url : String(input), location.href);
    const method = init?.method ?? 'GET';
    requests.push({method, path: url.pathname + url.search, ...(init?.body ? {body: JSON.parse(String(init.body))} : {})});
    const route = url.pathname.replace(/^.*\/certify\//, '');
    if (route === 'start_check/plan' || route === 'full_benchmark/plan') return json({packages: [PLAN]});
    if (route === 'start_check' && method === 'POST') return json({}, 202);
    if (route === 'hand_in') return json({relay_enabled: true, reports: [], outbox: []});
    return json({detail: `no fake answer for ${method} ${url.pathname}`}, 404);
};

const openEvent = 'open-certification';
let setState: ((state: CertifyState) => void) | null = null;

function Screens({app}: {app: StartOptions['app']}) {
    const [open, setOpen] = useState(false);
    useEffect(() => {
        const onOpen = () => setOpen(true);
        window.addEventListener(openEvent, onOpen);
        return () => window.removeEventListener(openEvent, onOpen);
    }, []);
    return <>
        <CertificationButton/>
        <CertificationDialog open={open} onClose={() => setOpen(false)}/>
        {app === 'skellycam' && <UncheckedCameraPrompt/>}
    </>;
}

/** The FreeMoCap form of the host values (FreeMoCap `certify-app-values.tsx`), with its two slots. */
function FreemocapHost({initial}: {initial: CertifyState}) {
    const [state, set] = useState(initial);
    const [unchecked, setUnchecked] = useState(false);
    setState = set;
    useEffect(() => {
        const onUnchecked = () => setUnchecked(true);
        window.addEventListener(CAMERA_UNCHECKED_EVENT, onUnchecked);
        return () => window.removeEventListener(CAMERA_UNCHECKED_EVENT, onUnchecked);
    }, []);
    const values: CertifyAppValues = {
        appName: 'FreeMoCap', packages: ['skellycam', 'freemocap', 'skellytracker'], httpBase: 'http://server.invalid/freemocap',
        serverKey: 'http://server.invalid:1:true', connected: true, remote: false, certification: state,
        startOptions: {blenderExePath: null}, onOpen: () => window.dispatchEvent(new CustomEvent(openEvent)),
        pairLabel: pair => `${pair.execution_provider} on GPU ${pair.device_key ?? '?'}`,
        beforeStartCheck: <div className="modal-section"><p className="text sm text-white">Model files</p></div>,
        extraSections: <div className="modal-section"><p className="text sm text-white">GPU execution providers</p></div>,
    };
    return <CertifyAppProvider value={values}>
        <Screens app="freemocap"/>
        {unchecked && <UncheckedCameraDialog open models={[MODEL]} turnOn={() => setUnchecked(false)} onClose={() => setUnchecked(false)}/>}
    </CertifyAppProvider>;
}

const snapshot = (state: CertifyState) => store.dispatch(serverStateReceived(
    {message_type: 'app_state', server_pid: 1, state: {camera_groups: {}, certification: state}} as unknown as AppStateMessage));

const certify = {
    requests,
    /** Mount the host with the state of `reporting`. */
    start({app, reporting}: StartOptions): void {
        const root = ReactDOM.createRoot(document.getElementById('root')!);
        if (app === 'skellycam') {
            store.dispatch(wsConnectionChanged(true));
            snapshot(certification(reporting));
            setState = snapshot;
            flushSync(() => root.render(<Provider store={store}><SkellycamCertifyApp><Screens app="skellycam"/></SkellycamCertifyApp></Provider>));
        } else {
            flushSync(() => root.render(<FreemocapHost initial={certification(reporting)}/>));
        }
    },
    /** The host's own open of the dialog (FreeMoCap: its `open-certification` event), for a state with no button. */
    open(): void {
        window.dispatchEvent(new CustomEvent(openEvent));
    },
    /** A new snapshot with another value of the switch. */
    reporting(reporting?: boolean): void {
        flushSync(() => setState!(certification(reporting)));
    },
    /** The refusal of a camera turn-on with the 409 `camera-unchecked`: the host opens the pop-up. */
    refuseCamera(): void {
        window.dispatchEvent(new CustomEvent(CAMERA_UNCHECKED_EVENT, {detail: {models: [MODEL]}}));
    },
};

declare global {
    interface Window {
        certify: typeof certify;
    }
}
window.certify = certify;
