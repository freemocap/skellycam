// cameras-selectors.ts
import {createSelector} from '@reduxjs/toolkit';
import type {CamerasRoot} from '../host-types.ts';
import type {CameraConfig} from './cameras-types.ts';

// ========== Basic Selectors ==========
export const selectCameras = (state: CamerasRoot) => state.cameras.cameras;
export const selectIsPaused = (state: CamerasRoot) => state.cameras.isPaused;
// a detection or an apply request of this UI runs
export const selectIsLoading = (state: CamerasRoot) => state.cameras.loadingIds.length > 0;
export const selectError = (state: CamerasRoot) => state.cameras.error;
export const selectFilterVirtualCameras = (state: CamerasRoot) => state.cameras.filterVirtualCameras;

// ========== Derived Selectors ==========
export const selectCameraById = createSelector(
    [selectCameras, (_: CamerasRoot, cameraId: string) => cameraId],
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
