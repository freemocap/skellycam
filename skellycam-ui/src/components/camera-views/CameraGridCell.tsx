import React, { useState, useRef } from 'react';
import ReactDOM from 'react-dom';
import clsx from 'clsx';
import { useTranslation } from 'react-i18next';
import { useAppDispatch, useAppSelector } from '@/store';
import { selectCameraById, selectCameras } from '@/store/slices/cameras/cameras-selectors';
import { cameraSelectionToggled } from '@/store/slices/cameras/cameras-slice';
import { camerasConnectOrUpdate } from '@/store/slices/cameras/cameras-thunks';
import { tileControls } from '@/store/slices/cameras/camera-state';
import { updateRequestConfigs } from '@/store/slices/cameras/camera-updates';
import { cameraLabel, failureParts } from '@/store/slices/cameras/camera-labels';
import { openCameraSettings, closeCameraSettings } from '@/store/slices/ui/ui-slice';
import { CameraView } from './CameraView';
import { CameraGridSettingsModal } from './CameraGridSettingsModal';
import IconButton from '@/components/ui-components/IconButton';

interface CameraGridCellProps {
    cameraId: string;
}

const stop = (e: React.MouseEvent) => e.stopPropagation();  // a click on a control does not start a drag of the cell

export const CameraGridCell: React.FC<CameraGridCellProps> = ({ cameraId }) => {
    const dispatch = useAppDispatch();
    const { t } = useTranslation();
    const camera = useAppSelector(state => selectCameraById(state, cameraId));
    const cameras = useAppSelector(selectCameras);
    const groups = useAppSelector(state => state.connection.cameraGroups);
    const isRecording = useAppSelector(state => state.recording.isRecording);
    // one camera settings box at a time, from a row or a tile (camera-requests.md 1.8, preview-4b.md 5.6)
    const settingsOpen = useAppSelector(state => state.ui.openCameraSettingsId === cameraId && state.ui.openCameraSettingsFrom === 'tile');
    const [modalPos, setModalPos] = useState<{ top: number; left: number }>({ top: 80, left: 40 });
    const [retrying, setRetrying] = useState(false);
    const settingsBtnRef = useRef<HTMLButtonElement>(null);

    // shortcut: a camera with no row has no untick, so its tile has no X; it leaves at the next detection
    if (!camera) return <CameraView cameraId={cameraId} />;

    const { searching, failed, canClose, canRetry } = tileControls(camera, isRecording);
    const label = cameraLabel(camera);
    const closeName = t('closeCameraLabel', { label });
    const busyText = isRecording ? t('stopRecordingFirst') : undefined;
    const failure = camera.failure && failureParts(camera.failure, cameras);  // the words of the row

    const handleOpenSettings = () => {
        if (settingsOpen) {
            dispatch(closeCameraSettings());
            return;
        }
        if (settingsBtnRef.current) {
            const rect = settingsBtnRef.current.getBoundingClientRect();
            setModalPos({
                top: rect.bottom + 8,
                left: rect.left - 320 - 8,
            });
        }
        dispatch(openCameraSettings({ id: cameraId, from: 'tile' }));
    };

    // Close is an untick of the camera list: the panel sends it at once (camera-requests.md 1.8)
    const handleClose = () => {
        if (canClose) dispatch(cameraSelectionToggled(cameraId));
    };

    // Retry is the "Update Cameras" request for this one camera (handleUpdateCameras of CameraConfigSidebarPanel)
    const handleRetry = async () => {
        if (!canRetry || retrying) return;
        setRetrying(true);
        try {
            const groupConfigs = Object.assign({}, ...groups.map(group => group.configs));
            const configs = updateRequestConfigs(cameras, { retry: [cameraId], close: [], add: [], renumber: [] }, groupConfigs);
            await dispatch(camerasConnectOrUpdate({ configs, kind: 'update-cameras', retry: [cameraId] })).unwrap();
        } catch {
            // the store keeps the error; the error line of the camera list shows it
        } finally {
            setRetrying(false);
        }
    };

    return (
        <div data-tile={cameraId} style={{ position: 'relative', width: '100%', height: '100%' }}>
            <CameraView cameraId={cameraId} />

            {/* The search of this camera: a text box over the image, at full brightness */}
            {searching && (
                <div className="camera-tile-search text md" role="status">{t('autoSettingExposure')}</div>
            )}

            {/* A failed or dead camera: its reason, with Retry and Close, in the middle */}
            {failed && (
                <div className="camera-tile-error" role="alert" onMouseDown={stop}>
                    {/* "Failed <stage>" and its facts; a rate-low hint one blank line below (the words of 2026-12-08) */}
                    {!failure ? <p>{t(camera.state === 'dead' ? 'tileDead' : 'tileFailed')}</p> : (
                        <p>
                            {t('cameraFailedTitle', { stage: failure.stage })}<br />
                            {failure.rates ? <>
                                {t('declaredFps', { fps: failure.rates.declared })}<br />
                                {t('measuredFps', { fps: failure.rates.measured })}
                            </> : failure.reason}
                        </p>
                    )}
                    {failure?.rates && <p>{t('addLightOrRate', { fps: failure.rates.hintFps })}</p>}
                    <div className="camera-tile-error-buttons">
                        <button type="button" className="button sm br-1 secondary" aria-label={t('retryCameraLabel', { label })}
                                title={busyText} disabled={!canRetry || retrying} onClick={handleRetry}>
                            <p className="text md">{t('retryCamera')}</p>
                        </button>
                        <button type="button" className="button sm br-1 secondary" aria-ariaLabel={closeName}
                                title={busyText} disabled={!canClose} onClick={handleClose}>
                            <p className="text md">{t('closeCamera')}</p>
                        </button>
                    </div>
                </div>
            )}

            {/* Overlay header — fades in on hover or keyboard focus; a camera is selected only in the camera list
                (preview-4b.md 5.6). The X at the top left closes the camera, in each state; it shows with the settings
                button (2026-12-08). */}
            <div className="camera-cell-overlay p-1">
                <IconButton
                    icon="close-icon"
                    className="icon-size-28 camera-tile-close"
                    ariaLabel={closeName}
                    disabled={!canClose}
                    onClick={handleClose}
                    onMouseDown={stop}

                    tooltip={true}
                    tooltipText={busyText ?? closeName}
                    tooltipPosition="pos-right"
                />
                <div className="flex-1" />

                <IconButton
                    ref={settingsBtnRef}
                    icon="settings-icon"
                    onClick={handleOpenSettings}
                    className={clsx('icon-size-28 camera-settings-toggle', settingsOpen && 'activated')}
                    ariaExpanded={settingsOpen}

                    tooltip={true}
                    tooltipText="Camera settings"
                    tooltipPosition="pos-left"

                    onMouseDown={(e: React.MouseEvent) => e.stopPropagation()}
                />
            </div>

            {/* Portal — renders outside the transformed grid cell */}
            {settingsOpen && ReactDOM.createPortal(
                <CameraGridSettingsModal
                    camera={camera}
                    initialPos={modalPos}
                    onClose={() => dispatch(closeCameraSettings())}
                />,
                document.body
            )}
        </div>
    );
};
