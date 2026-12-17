// The two apps that the tests of the certify screens run with: freemocap's values, and a second app with other values
// (SkellyCam's: its own package list, no extra start fields, no pair names), so no text or rule of one app hides in the folder.
import React from 'react';
import {CertifyAppProvider, type CertifyAppValues} from '../../context.tsx';
import type {CertifyState} from '../../types.ts';
import type {Certification} from './freemocap-values.ts';
import {pairLabel} from './freemocap-values.ts';

// Reporting is on unless a test says otherwise: the tests from FreeMoCap test the parts that it shows.
export const certification = (fields: object = {}): CertifyState =>
    ({host: {name: 'h', os: 'o'}, items: [], gpu_held_by: [], pending_reports: [], reporting_enabled: true, ...fields}) as CertifyState;

export const freemocapApp = (state: CertifyState | null): CertifyAppValues => ({
    appName: 'FreeMoCap', packages: ['skellycam', 'freemocap', 'skellytracker'], httpBase: 'http://server.invalid/freemocap',
    serverKey: 'http://server.invalid:1:false', connected: false, remote: false, certification: state,
    startOptions: {blenderExePath: null}, onOpen: () => undefined,
    pairLabel: pair => pairLabel(pair, (state as Certification | null)?.items),
});

export const skellycamApp = (state: CertifyState | null): CertifyAppValues => ({
    appName: 'SkellyCam', packages: ['skellycam'], httpBase: 'http://server.invalid/skellycam',
    serverKey: 'http://server.invalid:2:false', connected: false, remote: false, certification: state, onOpen: () => undefined,
});

export const inApp = (values: CertifyAppValues, children: React.ReactNode) =>
    <CertifyAppProvider value={values}>{children}</CertifyAppProvider>;
