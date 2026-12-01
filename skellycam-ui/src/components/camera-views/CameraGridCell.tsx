import React, { useState, useRef } from 'react';
import ReactDOM from 'react-dom';
import clsx from 'clsx';
import { useAppDispatch, useAppSelector } from '@/store';
import { selectCameraById } from '@/store/slices/cameras/cameras-selectors';
import { openCameraSettings, closeCameraSettings } from '@/store/slices/ui/ui-slice';
import { CameraView } from './CameraView';
import { CameraGridSettingsModal } from './CameraGridSettingsModal';
import IconButton from '@/components/ui-components/IconButton';

interface CameraGridCellProps {
    cameraId: string;
}

export const CameraGridCell: React.FC<CameraGridCellProps> = ({ cameraId }) => {
    const dispatch = useAppDispatch();
    const camera = useAppSelector(state => selectCameraById(state, cameraId));
    // one camera settings box at a time, from a row or a tile (camera-requests.md 1.8, preview-4b.md 5.6)
    const settingsOpen = useAppSelector(state => state.ui.openCameraSettingsId === cameraId && state.ui.openCameraSettingsFrom === 'tile');
    const [modalPos, setModalPos] = useState<{ top: number; left: number }>({ top: 80, left: 40 });
    const settingsBtnRef = useRef<HTMLButtonElement>(null);

    if (!camera) return <CameraView cameraId={cameraId} />;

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

    return (
        <div style={{ position: 'relative', width: '100%', height: '100%' }}>
            <CameraView cameraId={cameraId} />

            {/* Overlay header — fades in on hover; a camera is selected only in the camera list (preview-4b.md 5.6) */}
            <div className="camera-cell-overlay p-1">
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
