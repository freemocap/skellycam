import React, {useMemo} from 'react';
import {serverUrls} from '@/services/server/server-helpers/server-urls';
import {useAppSelector} from '@/store';
import {CertifyAppProvider, type CertifyAppValues, isLocalHost} from '@skellycam/certify';

/** SkellyCam's values of the certify screens (`@skellycam/certify`; specs/certify.md 22.4). */
const START_CHECK_PACKAGES = ['skellycam'] as const;

/** Opens the Certification dialog from anywhere (the button). */
export const openCertification = () => window.dispatchEvent(new CustomEvent('open-certification'));

export function SkellycamCertifyApp({children}: {children: React.ReactNode}) {
    const {isConnected, serverPid, certification} = useAppSelector(state => state.connection);
    const endpoint = serverUrls.getHttpUrl();
    const value = useMemo((): CertifyAppValues => ({
        appName: 'SkellyCam', packages: START_CHECK_PACKAGES, httpBase: `${endpoint}/skellycam`,
        serverKey: `${endpoint}:${serverPid}:${isConnected}`, connected: isConnected,
        remote: !isLocalHost(serverUrls.getHost()), certification, onOpen: openCertification,
    }), [endpoint, serverPid, isConnected, certification]);
    return <CertifyAppProvider value={value}>{children}</CertifyAppProvider>;
}
