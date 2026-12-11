import React, { useId, useRef, useState } from "react";
import ReactDOM from "react-dom";
import clsx from "clsx";
import { useTranslation } from "react-i18next";
import { CameraGridSettingsModal } from "@/components/camera-views/CameraGridSettingsModal";
import DesignerCheckbox from "@/components/ui-components/Checkbox";
import { ROTATION_DEGREE_LABELS, RotationValue, useAppDispatch, useAppSelector } from "@/store";
import { cameraSelectionToggled } from "@/store/slices/cameras/cameras-slice";
import { openCameraSettings, closeCameraSettings } from "@/store/slices/ui/ui-slice";
import { Camera } from "@/store/slices/cameras/cameras-types";
import { selectCameras } from "@/store/slices/cameras/cameras-selectors";
import { cameraLabel, failureParts, labelText, linkChip } from "@/store/slices/cameras/camera-labels";
import { useServer } from "@/services/server";
import { exposureRowText, serverModeRate, serverStatusOf } from "@/store/slices/cameras/exposure-row";
import { deviceRowNote, selectionRowKey } from "@/store/slices/cameras/camera-updates";
import { controlChips } from "@/store/slices/cameras/control-row";
import Tooltip from '@/components/ui-components/Tooltip';


// An empty live region stays mounted but out of the layout (1.8)
const EMPTY_LIVE_REGION: React.CSSProperties = { position: 'absolute', width: 1, height: 1, overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' };

interface CameraTreeItemProps {
    camera: Camera;
}

const getConfigSummary = (config: any): string[] => {
    const summary: string[] = [];
    if (!config) return summary;
    if (config.resolution?.width && config.resolution?.height) {
        summary.push(`${config.resolution.width}×${config.resolution.height}`);
    }
    if (config.rotation) summary.push(ROTATION_DEGREE_LABELS[config.rotation as RotationValue]);
    if (config.capture_fourcc) summary.push(config.capture_fourcc);
    return summary.filter(Boolean);
};

export const CameraTreeItem: React.FC<CameraTreeItemProps> = ({ camera }) => {
    const dispatch = useAppDispatch();
    const { t } = useTranslation();
    const { connectedCameraIds } = useServer();
    const [modalPos, setModalPos] = useState<{ top: number; left: number }>({ top: 80, left: 40 });
    const settingsBtnRef = useRef<HTMLButtonElement>(null);
    const rowId = useId();

    const openCameraSettingsId = useAppSelector(state => state.ui.openCameraSettingsId);
    const openCameraSettingsFrom = useAppSelector(state => state.ui.openCameraSettingsFrom);
    // this row's box: a box that a tile opened belongs to the tile (one box at a time, camera-requests.md 1.8)
    const settingsOpen = openCameraSettingsId === camera.id && openCameraSettingsFrom === 'row';
    const cameras = useAppSelector(selectCameras);
    const isRecording = useAppSelector(state => state.recording.isRecording);
    const groups = useAppSelector(state => state.connection.cameraGroups);
    // "Opening…" and "Closing…" while a tick waits or its request runs (camera-requests.md 1.8) [ADR-6YX0]
    const inTransit = useAppSelector(state => state.cameras.selectionPending.includes(camera.id)
        || state.cameras.selectionSending.includes(camera.id));

    const isStreaming = connectedCameraIds.includes(camera.id);
    const isVirtual = Boolean(camera.deviceInfo.virtual);
    const hung = Boolean(camera.deviceInfo.hung);  // no tick opens it (camera-requests.md 1.8)
    const note = deviceRowNote(camera.deviceInfo);
    const chip = linkChip(camera.deviceInfo);
    const failed = camera.connectionStatus === 'error';
    const showRetryHint = failed && camera.selected && !isRecording;  // Update Cameras is disabled during a recording
    // the failure in one line, in the words of the tile (preview-4b.md 5.6); no failure object: the server state
    const failure = camera.failure && failureParts(camera.failure, cameras);
    const failureLine = !failure ? t(camera.state === 'dead' ? 'tileDead' : 'tileFailed')
        : failure.rates ? `${t('cameraFailedRow', { stage: failure.stage, reason: t('rateFacts', failure.rates) })} ${t('addLightOrRate', { fps: failure.rates.hintFps })}`
        : t('cameraFailedRow', { stage: failure.stage, reason: failure.reason });

    const handleToggleSelection = (e: React.ChangeEvent<HTMLInputElement>): void => {
        e.stopPropagation();
        dispatch(cameraSelectionToggled(camera.id));
    };

    const handleOpenSettings = (e: React.MouseEvent): void => {
        e.stopPropagation();
        if (isVirtual) return;  // a virtual camera cannot be used, so its settings do not open (G9 of ADR-JK79)
        if (settingsOpen) {
            // Close if already open
            dispatch(closeCameraSettings());
        } else {
            // Close any other open modal and open this one
            dispatch(openCameraSettings({ id: camera.id, from: 'row' }));
            if (settingsBtnRef.current) {
                const rect = settingsBtnRef.current.getBoundingClientRect();
                setModalPos({ top: rect.bottom + 8, left: rect.right + 8 });
            }
        }
    };

    const handleModalClose = () => {
        dispatch(closeCameraSettings());
    };

    const server = serverStatusOf(groups, camera.id);
    const warnings = server?.warnings ?? [];
    const modeRate = serverModeRate(groups, camera.id, camera.desiredConfig.framerate);  // the rate-high text compares with it
    const exposureRow = exposureRowText(camera.desiredConfig, modeRate, camera.state, warnings,
                                        server?.measured_fps, server?.exposure_search);
    const selectionKey = selectionRowKey(camera, groups.some(group => Object.keys(group.configs).length > 0), inTransit);
    const configSummary = [...getConfigSummary(camera.desiredConfig), ...(exposureRow.chip ? [exposureRow.chip] : [])];
    // The chips "Add light" and "Exposure search failed" show the text of their warning as the tooltip (1.8)
    const warningOf: Record<string, string> = { addLight: 'add_light', exposureSearchFailed: 'exposure_search_failed' };
    const tooltipOf = (key: string): string | undefined => {
        const item = warnings.find(warning => warning.kind === warningOf[key]);
        return item?.text ? labelText(item.text, cameras) : undefined;
    };

    return (
        <div className="camera-item-row br-1 flex flex-col gap-1 m-1">
            {/* Row 1 — selection, name, settings */}
            <div className="camera-row-group flex flex-row gap-0 items-center">
                {/* Left group — checkbox (a disabled checkbox greys itself); no tick during a recording (1.8, Q1054) */}
                <div className={clsx("flex flex-row checkbox-group", isRecording && "tooltip-wrapper pos-rel")}>
                    <DesignerCheckbox
                        label=""
                        checked={camera.selected}
                        onChange={handleToggleSelection}
                        disabled={isVirtual || isRecording || hung}
                        inputClassName={isStreaming ? "streaming" : ""}
                        inputProps={{
                            "aria-label": t('useThisCamera', { label: cameraLabel(camera) }),
                            title: hung ? t('cameraHung') : undefined,  // camera-requests.md 1.8 [U Q1160]
                            "aria-describedby": [isRecording && `${rowId}-recording`, failed && `${rowId}-failure`,
                                                 showRetryHint && `${rowId}-hint`].filter(Boolean).join(' ') || undefined,
                        }}
                    />
                    {isRecording && (
                        <Tooltip id={`${rowId}-recording`} position="pos-right" text={t('stopRecordingFirst')} />
                    )}
                </div>

                {/* Right group — camera info and settings; greyed for a virtual camera */}
                <div
                    className={clsx("camera-settings-button button sm br-1 flex flex-col gap-1 flex-1 min-w-0 p-1", !isVirtual && "cursor-pointer", settingsOpen && "selected-camera-settings")}
                    style={isVirtual ? { opacity: 0.5 } : undefined}
                    onClick={handleOpenSettings}
                    onMouseDown={e => e.stopPropagation()}
                    title={isVirtual ? undefined : t('cameraSettings')}
                >
                    {/* Camera info row: the label "Cam <n> · <name>" (Q1157) */}
                    <div className="flex flex-row items-center gap-1">
                        {/* One line: "Cam <n>" always shows (at least 40 px, so the names line up); the name takes the room
                            left, with an ellipsis, and below 40 px it wraps to the hidden second line (1.8) [ADR-YK71, ADR-60YZ] */}
                        <div className="text md" style={{ display: 'flex', flexWrap: 'wrap', minWidth: 0, height: '1lh', overflow: 'hidden' }}>
                            <p className="text sm text-gray text-nowrap" style={{ flex: 'none', minWidth: 40, marginRight: 4 }}>Cam {camera.index}</p>
                            {/* a hover shows the full label */}
                            <p className="text md text-white text-nowrap" title={cameraLabel(camera)} style={{ flex: '1 1 0', minWidth: 40, maxWidth: 'max-content', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                · {camera.name}
                            </p>
                        </div>
                        {!isVirtual && (
                            <button
                                ref={settingsBtnRef}
                                className={clsx("button icon-button camera-settings-toggle", settingsOpen && "activated")}
                                aria-expanded={settingsOpen}
                                onClick={e => {
                                    e.stopPropagation();
                                    handleOpenSettings(e);
                                }}
                                onMouseDown={e => e.stopPropagation()}
                                title={t('cameraSettings')}
                                style={{ margin: '-2px 0 -2px auto' }}  // at the right end; the first line, and so the row, keeps its old height [ADR-60YZ]
                            >
                                {/* the two sliders also while open: an X looks like "delete the camera" (1.8, ADR-H6MG) */}
                                <span className="icon icon-size-20 settings-icon" />
                            </button>
                        )}
                    </div>

                    {/* Config chips: they wrap under the name, so none covers the settings button (1.8, Q1089) */}
                    {(chip || configSummary.length > 0) && (
                        <div className="flex flex-wrap gap-1">
                            {chip && (
                                <span className="camera-config-chip text sm text-gray text-nowrap" title={t(chip.tooltip)}>{t(chip.text)}</span>
                            )}
                            {configSummary.map(item => (
                                <span key={item} className="camera-config-chip text sm text-gray">{item}</span>
                            ))}
                        </div>
                    )}

                    {/* The exposure texts of 1.8; a slow camera is not a failure: it keeps streaming (Q10 of ADR-VYS7, G3) */}
                    {exposureRow.keys.map(key => key in warningOf ? (
                        <span key={key} className="camera-config-chip text-warning text-nowrap" title={tooltipOf(key)}>{t(key)}</span>
                    ) : (
                        <p key={key} className="text sm text-warning" style={{ whiteSpace: 'normal' }}>{t(key)}</p>
                    ))}

                    {/* The chips of the warnings of focus and gain, with the text as the tooltip (1.8, step 3c) */}
                    {controlChips(warnings).map(({ key, text }, i) => (
                        <span key={`${key}-${i}`} className="camera-config-chip text-warning text-nowrap" title={labelText(text, cameras)}>{t(key)}</span>
                    ))}

                    {/* a live region that stays mounted: only its text changes (1.8) */}
                    <p role="status" className="text sm text-gray" style={selectionKey ? undefined : EMPTY_LIVE_REGION}>
                        {selectionKey ? t(selectionKey) : ''}
                    </p>

                    {failed && (
                        <p id={`${rowId}-failure`} role="alert" className="text sm text-warning" style={{ whiteSpace: 'normal' }}>
                            {failureLine}
                        </p>
                    )}

                    {note && (  // windows-capture.md 7.6 items 13, 14, 16 (camera-requests.md 1.8)
                        <p className="text sm text-gray">{t(note)}</p>
                    )}

                    {showRetryHint && (
                        <p id={`${rowId}-hint`} className="text sm text-gray">{t('clickUpdateCamerasToRetry')}</p>
                    )}
                </div>
            </div>

            {settingsOpen && !isVirtual && ReactDOM.createPortal(
                <CameraGridSettingsModal
                    camera={camera}
                    initialPos={modalPos}
                    onClose={handleModalClose}
                />,
                document.body
            )}
        </div>
    );
};
