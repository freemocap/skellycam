import React, { createContext, useContext } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import type { CamerasDispatch, CamerasHost, CamerasRoot } from './host-types.ts';

const CamerasHostContext = createContext<CamerasHost | null>(null);

/** The host of the camera components (specs/shared-packages.md 7). */
export const CamerasHostProvider: React.FC<{ host: CamerasHost; children: React.ReactNode }> = ({ host, children }) => (
    <CamerasHostContext.Provider value={host}>{children}</CamerasHostContext.Provider>
);

export function useCamerasHost(): CamerasHost {
    const host = useContext(CamerasHostContext);
    if (!host) throw new Error('useCamerasHost must be used within CamerasHostProvider');
    return host;
}

export const useCamerasDispatch = useDispatch.withTypes<CamerasDispatch>();
export const useCamerasSelector = useSelector.withTypes<CamerasRoot>();
