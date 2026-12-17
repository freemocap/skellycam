import React, {createContext, useContext} from 'react';
import type {PairLabel} from './texts.ts';
import type {CertifyState} from './types.ts';

/**
 * The values that an app gives to the certify screens. The folder reads no store, no server address and no build
 * identity of its own; each value comes from the app's current state, so the screens show only the server's facts.
 */
export interface CertifyAppValues {
    /** The app's name in the texts, for example "FreeMoCap". */
    appName: string;
    /** The start check's packages in run order: the table shows them before the server's plan arrives. */
    packages: readonly string[];
    /** The base of the `/certify` routes, for example `<server>/freemocap`. */
    httpBase: string;
    /** One server identity (`<endpoint>:<pid>:<connected>`): a plan, a refusal and an answer belong to one identity. */
    serverKey: string;
    connected: boolean;
    /** The server is not on this machine: the button names its host. */
    remote: boolean;
    /** The server's current `certification` object, as received; null until the server sent one. */
    certification: CertifyState | null;
    /** Extra fields of the start requests, also the query of the full benchmark's plan when not null
     * (freemocap: `{blenderExePath}`). */
    startOptions?: Readonly<Record<string, string | null>>;
    /** The width of the certify dialog (Modal sizes): `lg` while the app shows a wide section, for example downloads. Default `md`. */
    dialogSize?: 'md' | 'lg';
    /** Opens the certify dialog (freemocap: its `open-certification` window event). */
    onOpen: () => void;
    /** "<item> on <device>" of a run's item or a full benchmark row (freemocap: the EP and GPU names of its state). */
    pairLabel?: PairLabel;
    /** The dialog's line on what an optional start check checks on this system. Default: a sentence that names the cameras and the
     * app's own checks (freemocap adds its GPU execution providers). */
    startCheckOptional?: string;
    /** A section of the dialog before the start check, for example the model files that the app still needs. */
    beforeStartCheck?: React.ReactNode;
    /** More sections of the dialog after the start check, for example GPU or Blender rows. */
    extraSections?: React.ReactNode;
}

const CertifyAppContext = createContext<CertifyAppValues | null>(null);

export const CertifyAppProvider = ({value, children}: {value: CertifyAppValues; children: React.ReactNode}) =>
    <CertifyAppContext.Provider value={value}>{children}</CertifyAppContext.Provider>;

export function useCertifyApp(): CertifyAppValues {
    const values = useContext(CertifyAppContext);
    if (!values) throw new Error('The certify screens need a CertifyAppProvider');
    return values;
}
