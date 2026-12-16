import { createSlice, PayloadAction } from '@reduxjs/toolkit';
import { AppStateMessage, ConnectionState } from './connection-types';
import { certificationAfter } from './certification';

const initialState: ConnectionState = {
    isConnected: false,
    serverPid: null,
    cameraGroups: [],
    certification: null,
};

export const connectionSlice = createSlice({
    name: 'connection',
    initialState,
    reducers: {
        // WebSocket open/closed — the single source of truth for "connected".
        wsConnectionChanged: (state, action: PayloadAction<boolean>) => {
            state.isConnected = action.payload;
        },
        // Authoritative server-state snapshot, pushed on connect and on change.
        // Other slices (cameras, recording) also listen for this to reconcile.
        serverStateReceived: (state, action: PayloadAction<AppStateMessage>) => {
            state.serverPid = action.payload.server_pid;
            state.cameraGroups = Object.values(action.payload.state.camera_groups);
            state.certification = certificationAfter(action.payload.state);
        },
        // WebSocket dropped — clear server-derived state so nothing goes stale.
        serverDisconnected: (state) => {
            state.isConnected = false;
            state.serverPid = null;
            state.cameraGroups = [];
            state.certification = certificationAfter(null);
        },
    },
});

export const { wsConnectionChanged, serverStateReceived, serverDisconnected } = connectionSlice.actions;
