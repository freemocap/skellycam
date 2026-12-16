// cameras-selectors.ts
import {createSelector} from '@reduxjs/toolkit';
import {RootState} from '../../types';
import {CameraConfig} from './cameras-types';

// ========== Basic Selectors ==========
export const selectCameras = (state: RootState) => state.cameras.cameras;
export const selectIsPaused = (state: RootState) => state.cameras.isPaused;
// a detection or an apply request of this UI runs
export const selectIsLoading = (state: RootState) => state.cameras.loadingIds.length > 0;
export const selectError = (state: RootState) => state.cameras.error;

// ========== Derived Selectors ==========
export const selectCameraById = createSelector(
    [selectCameras, (_: RootState, cameraId: string) => cameraId],
    (cameras, cameraId) => cameras.find(cam => cam.id === cameraId)
);

export const selectSelectedCameras = createSelector(
    [selectCameras],
    (cameras) => cameras.filter(cam => cam.selected && !cam.deviceInfo.virtual)  // virtual: not supported yet
);

export const selectConnectedCameras = createSelector(
    [selectCameras],
    (cameras) => cameras
        .filter(cam => cam.connectionStatus === 'connected')
        .sort((a, b) => a.index - b.index)
);

// Get desired configs for selected cameras (for API calls)
export const selectSelectedCameraConfigs = createSelector(
    [selectSelectedCameras],
    (cameras): Record<string, CameraConfig> => {
        return cameras.reduce(
            (configs, camera) => ({
                ...configs,
                [camera.id]: camera.desiredConfig,  // Use desired config
            }),
            {} as Record<string, CameraConfig>
        );
    }
);
