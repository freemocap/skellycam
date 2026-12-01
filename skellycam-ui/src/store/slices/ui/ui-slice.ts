import { createSlice, PayloadAction } from '@reduxjs/toolkit';
import { UIState } from './ui-types';

const initialState: UIState = {
    openCameraSettingsId: null,
    openCameraSettingsFrom: null,
};

export const uiSlice = createSlice({
    name: 'ui',
    initialState,
    reducers: {
        openCameraSettings: (state, action: PayloadAction<{ id: string; from: 'row' | 'tile' }>) => {
            state.openCameraSettingsId = action.payload.id;
            state.openCameraSettingsFrom = action.payload.from;
        },
        closeCameraSettings: (state) => {
            state.openCameraSettingsId = null;
            state.openCameraSettingsFrom = null;
        },
    },
});

export const {
    openCameraSettings,
    closeCameraSettings,
} = uiSlice.actions;
