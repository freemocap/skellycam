// The public surface of @skellycam/cameras (specs/shared-packages.md 5.3, 7). A name that this file does not export is
// not public. `./labels` is the label file alone, for a host file that the Node test runner loads (no .tsx).
// The screens
export {CameraConfigSidebarPanel} from './camera-config-tree-view/CameraConfigSidebarPanel.tsx';
export {CameraViewsGrid} from './camera-views/CameraViewsGrid.tsx';
export {CameraGridCell} from './camera-views/CameraGridCell.tsx';
export {CamerasViewSettingsOverlay} from './camera-view-settings-overlay/CamerasViewSettingsOverlay.tsx';
// The store and the host
export {createCamerasReducer, displayPauseToggled, cameraErrorCleared, cameraDesiredConfigUpdated, filterVirtualCamerasToggled} from './store/cameras-slice.ts';
export {startCameraListeners, startCameraRequests} from './store/camera-listeners.ts';
export {CamerasHostProvider} from './host.tsx';
export type {CamerasAppState, CamerasDispatch, CamerasGroup, CamerasExtra, CamerasHost, CamerasLive, CamerasMatchers, CamerasPreview, CamerasResponse, CamerasRoot, CamerasServer} from './host-types.ts';
export type {Camera, CameraConfig, CamerasState} from './store/cameras-types.ts';
export {areConfigsEqual, createDefaultCameraConfig} from './store/cameras-types.ts';
export {applyCameraSettings, camerasConnectOrUpdate, closeCameras, detectCameras, resetCameraSettings, searchExposure} from './store/cameras-thunks.ts';
export {AUTO_DETECT, USER_DETECT} from './store/camera-updates.ts';
export {buildPersistedEntry, loadPersistedCameraSettings} from './store/camera-settings-storage.ts';
// The selectors
export {selectCameras, selectConnectedCameras, selectError, selectFilterVirtualCameras, selectIsLoading, selectIsPaused, selectSelectedCameraConfigs} from './store/cameras-selectors.ts';
export {anyAdjusting} from './store/exposure-row.ts';
// The labels
export {cameraLabel, labelText, shortCameraLabel} from './store/camera-labels.ts';
// The gate of an unchecked camera model
export {CAMERA_UNCHECKED_EVENT, promptAfterEvent, promptClosed, turnOnRequest} from './store/unchecked-gate.ts';
export type {CameraUncheckedDetail, NotNowModel, PromptState, UncheckedModel} from './store/unchecked-gate.ts';
// The helpers
export {previewStateTexts} from './camera-views/preview-state-texts.ts';
export {useZoomTransform} from './camera-views/useZoomTransform.ts';
export {errorDetail} from './error-detail.ts';
export {autoLayout, computeTiling, dropTile, GRID_COLS, rowHeightFor} from './tile-grid.ts';
export type {Tiling} from './tile-grid.ts';
// The texts (8.1)
export {CAMERAS_LOCALES} from './locales.ts';
