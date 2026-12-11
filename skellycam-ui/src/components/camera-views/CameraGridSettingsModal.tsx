import React, { useEffect, useId, useRef, useState } from 'react';
import { useAppDispatch, useAppSelector } from '@/store';
import { cameraDesiredConfigUpdated, configCopiedToAll } from '@/store/slices/cameras/cameras-slice';
import { applyCameraSettings, desiredConfigsSet, resetCameraSettings, searchExposure } from '@/store/slices/cameras/cameras-thunks';
import { settingsLock, settingsRequest } from '@/store/slices/cameras/camera-updates';
import { searchBlocked, serverStatusOf } from '@/store/slices/cameras/exposure-row';
import { useServer } from '@/services/server';
import { useTranslation } from 'react-i18next';
import { selectCameras } from '@/store/slices/cameras';
import ButtonSm from '@/components/ui-components/ButtonSm';
import IconButton from '@/components/ui-components/IconButton';
import { areConfigsEqual, Camera, CameraConfig, ExposureMode, RotationValue, ROTATION_OPTIONS, ROTATION_DEGREE_LABELS } from '@/store/slices/cameras/cameras-types';
import NameDropdownSelector from '@/components/ui-components/NameDropdownSelector';
import { TrackingNote } from '@/components/camera-config-panel/TrackingNote';
import { trackingLimited } from '@/store/slices/cameras/resolution-floor';
import SegmentedControl from '@/components/ui-components/SegmentedControl';
import ValueSelector from '@/components/ui-components/ValueSelector';
import SubactionHeader from '@/components/ui-components/SubactionHeader';
import { CameraConfigControl } from '@/components/camera-config-panel/CameraConfigControl';
import { controlRow, ControlName } from '@/store/slices/cameras/control-row';

interface CameraGridSettingsModalProps {
    camera: Camera;
    initialPos: { top: number; left: number };
    onClose: () => void;
}

const PRESET_RESOLUTIONS = [
    { width: 640, height: 480, label: '640 × 480' },
    { width: 1280, height: 720, label: '1280 × 720' },
    { width: 1920, height: 1080, label: '1920 × 1080' },
];

const EXPOSURE_MIN = -13;
const EXPOSURE_MAX = -5;

const resolutionLabel = (config: CameraConfig): string => {
    const preset = PRESET_RESOLUTIONS.find(
        p => p.width === config.resolution.width && p.height === config.resolution.height
    );
    return preset?.label ?? `${config.resolution.width} × ${config.resolution.height}`;
};

const Row:React.FC<{ label: string; indent?: boolean; children: React.ReactNode }> = ({
    label,
    indent,
    children,
}) => (
    <div
        className="text-input-container gap-1 p-1 br-1 flex justify-content-space-between items-center"
        // style={{ paddingLeft: indent ? '1.5rem' : undefined }}
    >
        <p
            className="settings-row-label text md text-gray text-nowrap flex items-center gap-1"
        >
            {indent && <span className="icon icon-size-20 subcat-icon"></span>}
            {label}
        </p>
        <div className="flex-1 flex justify-content-flex-end flex-end">
            {children}
        </div>
    </div>
);

/** The rows that the lock of camera-requests.md 1.8a disables: a disabled fieldset disables each control in it. */
const Lockable: React.FC<{ locked: boolean; children: React.ReactNode }> = ({ locked, children }) => (
    <fieldset disabled={locked} className="settings-lockable flex flex-col gap-1">
        {children}
    </fieldset>
);

export const CameraGridSettingsModal: React.FC<CameraGridSettingsModalProps> = ({ camera, initialPos, onClose }) => {
    const dispatch = useAppDispatch();
    const allCameras = useAppSelector(selectCameras);
    const groups = useAppSelector(state => state.connection.cameraGroups);
    const isRecording = useAppSelector(state => state.recording.isRecording);
    const { connectedCameraIds } = useServer();
    const { t } = useTranslation();
    const isLoading = useAppSelector(state => state.cameras.isLoading);
    const applyingIds = useAppSelector(state => state.cameras.applyingIds);
    const [askResetAll, setAskResetAll] = useState(false);
    const [exposureDraft, setExposureDraft] = useState<number | null>(null);  // a typed value before Enter or blur
    const exposureEdited = useRef(false);  // 1.8a: a blur or an Enter with no edit sends nothing
    // 1.8a [U Q1457]: the other desired configs from before the first copy; the close puts them back if not sent
    const beforeCopy = useRef<Record<string, CameraConfig> | null>(null);
    const otherCamerasCount = allCameras.length - 1;
    const [pos, setPos] = useState(initialPos);
    const dragRef = useRef<{ startX: number; startY: number; startTop: number; startLeft: number } | null>(null);
    const modalRef = useRef<HTMLDivElement>(null);
    const trackingNoteId = useId();

    useEffect(() => () => {
        if (beforeCopy.current) dispatch(desiredConfigsSet(beforeCopy.current));  // no request at the close
    }, [dispatch]);

    useEffect(() => {
        const handleKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
        window.addEventListener('keydown', handleKey);
        return () => window.removeEventListener('keydown', handleKey);
    }, [onClose]);

    useEffect(() => {
        const handleClickOutside = (e: MouseEvent) => {
            if (modalRef.current && !modalRef.current.contains(e.target as Node)) onClose();
        };
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, [onClose]);

    // camera-requests.md 1.8a [U Q1433]: each change goes to this camera at once (or waits when it cannot go now)
    const handleConfigChange = (patch: Partial<CameraConfig>) => {
        dispatch(cameraDesiredConfigUpdated({ cameraId: camera.id, config: { ...camera.desiredConfig, ...patch } }));
        void dispatch(applyCameraSettings([camera.id]));
    };

    const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
        if ((e.target as HTMLElement).closest('button, input, select')) return;
        e.currentTarget.setPointerCapture(e.pointerId);
        dragRef.current = { startX: e.clientX, startY: e.clientY, startTop: pos.top, startLeft: pos.left };
        e.currentTarget.style.cursor = 'grabbing';
    };

    const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
        if (!dragRef.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return;
        const dx = e.clientX - dragRef.current.startX;
        const dy = e.clientY - dragRef.current.startY;
        setPos({ top: dragRef.current.startTop + dy, left: dragRef.current.startLeft + dx });
    };

    const handlePointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
        if (dragRef.current) {
            e.currentTarget.releasePointerCapture(e.pointerId);
            e.currentTarget.style.cursor = 'grab';
            dragRef.current = null;
        }
    };

    const config = camera.desiredConfig;
    const isManual = config.exposure_mode === 'MANUAL';
    const hasHeldValue = config.exposure_found_at_fps != null;
    const server = serverStatusOf(groups, camera.id);
    const noManualExposure = (server?.warnings ?? []).some(item => item.kind === 'no_manual_exposure');
    // the focus and gain rows (camera-requests.md 1.8): the range of the live status; gain follows the exposure mode
    const applied = groups.find(group => camera.id in group.configs)?.configs[camera.id];
    const controlRowOf = (name: ControlName) => controlRow(name, server?.controls?.[name] ?? undefined, config,
                                                           camera.connectionStatus === 'connected', isRecording, applied);
    const controlRows = (['focus', 'gain'] as const).map(name => ({ name, row: controlRowOf(name) }));
    // the link is off with no stream, in a take, and while a camera starts, waits or searches (1.5: else 409)
    const canSearch = connectedCameraIds.includes(camera.id) && !isRecording && !searchBlocked(groups);
    // 1.8a, 1.8b: the lock of this camera; "Update Settings" and "Reset all" need no recording and no request in work
    const lock = settingsLock(camera, isRecording, isLoading, applyingIds);
    const groupLocked = isRecording || isLoading;
    const appliedConfigs = Object.assign({}, ...groups.map(group => group.configs)) as Record<string, CameraConfig>;
    const canUpdate = !groupLocked && settingsRequest(allCameras, appliedConfigs, undefined, (a, d) => !areConfigsEqual(a, d)) !== null;
    const exposureShown = exposureDraft ?? Math.max(EXPOSURE_MIN, Math.min(EXPOSURE_MAX, config.exposure ?? -7));

    return (
   
    <div
          className="camera-settings-container fit-content reveal slide-down camera-settings-modal modal draggable border-1 border-black elevated-sharp flex flex-col p-1 bg-dark br-2 reveal fadeIn gap-1 pos-fixed cursor-grab"
          ref={modalRef}
          style={{ top: pos.top, left: pos.left }}  // the place where it opened, then where the user drags it
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onClick={(e) => e.stopPropagation()}
        >
        <div className='fit-content flex flex-col right-0 p-2 gap-1 bg-middark br-1 z-1'>
          {/* Header */}
          <div
            className="subaction-header-container justify-content-space-between gap-1 br-1 flex justify-between items-center h-25 p-1"
            // style={{ borderBottom: "1px solid var(--color-text-muted)" }}
          >
            <p className="text-nowrap text-left bg-md text-darkgray">Camera settings</p>
            <div className='flex flex-row gap-1'>
              <ButtonSm
                  text={
                otherCamerasCount > 0
                  ? `Copy to ${otherCamerasCount} other${otherCamerasCount > 1 ? "s" : ""}`
                  : "No other cameras"
              }
              iconClass="copyover-icon"
              buttonType={otherCamerasCount === 0 ? "disabled" : ""}
              disabled={lock !== null}
              onClick={() => {
                if (otherCamerasCount === 0) return;
                beforeCopy.current ??= Object.fromEntries(allCameras.filter(c => c.id !== camera.id).map(c => [c.id, c.desiredConfig]));
                dispatch(configCopiedToAll(camera.id));
              }}
            />
       
            </div>
          </div>
          {/* why the controls are locked (camera-requests.md 1.8a); a live region that stays mounted */}
          <p role="status" className="settings-lock-line text sm text-gray text-wrap">{lock ? t(lock) : ''}</p>

          <Lockable locked={lock !== null}>

          {/* Rotate */}
          <Row label="Rotate">
            <SegmentedControl
              options={ROTATION_OPTIONS.map((o: RotationValue) => ({
                label: ROTATION_DEGREE_LABELS[o],
                value: String(o),
              }))}
              value={String(config.rotation ?? -1)}
              onChange={(v) =>
                handleConfigChange({ rotation: Number(v) as RotationValue })
              }
              size="sm"
              className="segmented-control-sm bg-darkgray"
            />
          </Row>

          {/* Resolution; the note below 1280x720 of windows-capture.md 22.2 (Q888) */}
          <Row label="Resolution">
            <NameDropdownSelector
              fitWidest
              options={PRESET_RESOLUTIONS.map((p) => p.label)}
              initialValue={resolutionLabel(config)}
              describedBy={trackingLimited(config.resolution.width, config.resolution.height) ? trackingNoteId : undefined}
              onChange={(label) => {
                const preset = PRESET_RESOLUTIONS.find(
                  (p) => p.label === label,
                );
                if (preset)
                  handleConfigChange({
                    resolution: { width: preset.width, height: preset.height },
                  });
              }}
            />
          </Row>
          <TrackingNote id={trackingNoteId} width={config.resolution.width} height={config.resolution.height} />

          {/* Exposure mode; a camera with no manual exposure has no mode choice (1.9) */}
          <Row label="Exposure">
            {noManualExposure ? (
              <p className="text sm text-gray">{t('noManualExposure')}</p>
            ) : (
            <NameDropdownSelector
              fitWidest
              options={["Manual", "Auto"]}
              initialValue={
                config.exposure_mode === "MANUAL" ? "Manual" : "Auto"
              }
              onChange={(v) =>
                handleConfigChange({
                  exposure_mode: (v === "Manual"
                    ? "MANUAL"
                    : "AUTO") as ExposureMode,
                })
              }
            />
            )}
          </Row>
          </Lockable>

          {/* Auto: the held value and the search for this camera only (camera-requests.md 1.8) [Q2, B9] */}
          {!isManual && !noManualExposure && (
            <Row label={hasHeldValue ? t('exposureAutoValue', { value: config.exposure }) : t('exposureAutoNoValue')} indent>
              <ButtonSm
                text={hasHeldValue ? t('searchExposureAgain') : t('searchExposure')}
                buttonType={canSearch ? "" : "disabled"}
                onClick={() => { if (canSearch) dispatch(searchExposure([camera.id])); }}
              />
            </Row>
          )}

          <Lockable locked={lock !== null}>
          {/* Exposure value — only when manual; it sends at a click of minus or plus, Enter or blur (1.8a) */}
          {isManual && (
            
            <Row label="Change exposure" indent>
              <ValueSelector
                value={exposureShown}
                min={EXPOSURE_MIN}
                max={EXPOSURE_MAX}
                unit=""
                onChange={(v) => { exposureEdited.current = true; setExposureDraft(v); }}
                onCommit={(v) => {
                  setExposureDraft(null);
                  if (exposureEdited.current && v !== config.exposure) handleConfigChange({ exposure: v });
                  exposureEdited.current = false;
                }}
              />
            </Row>
          )}
          
          {/* Focus and gain, after the exposure rows; no auto focus of the app (camera-requests.md 1.8) */}
          {controlRows.map(({ name, row }) => row.kind !== 'hidden' && (
            <Row key={name} label={t(name)}>
              <CameraConfigControl label={t(name)} row={row} onCommit={(v) => handleConfigChange({ [name]: v })}
                                   onBackToAuto={() => handleConfigChange({ focus: 'auto' })} />
            </Row>
          ))}
          </Lockable>

          {/* Footer: "Update Settings" sends the cameras that "Copy to N others" prepared; Reset of this camera and of
              all cameras (camera-requests.md 1.8a) [U Q1433, Q1436] */}
          <div className="camera-settings-footer flex flex-row gap-1 pt-1">
            <ButtonSm
              text="Update Settings"
              buttonType="accent"
              className="flex-1"
              disabled={!canUpdate}
              onClick={() => { beforeCopy.current = null; void dispatch(applyCameraSettings()); }}
              title={t('updateSettingsTooltip')}
            />
            <ButtonSm
              text={t('resetCamera')}
              title={t('resetCameraTooltip')}
              disabled={lock !== null}
              onClick={() => void dispatch(resetCameraSettings([camera.id]))}
            />
            <IconButton
              icon="clear-icon"
              disabled={groupLocked}
              onClick={() => setAskResetAll(true)}
              title={t('resetAllCameraSettings')}
              ariaLabel={t('resetAllCameraSettings')}
            />
          </div>
          {askResetAll && (
            <div className="reset-all-question flex flex-row flex-wrap items-center gap-1 p-1">
              <p className="text sm text-gray flex-1 text-wrap">{t('resetAllQuestion')}</p>
              <ButtonSm text={t('cancel')} onClick={() => setAskResetAll(false)} />
              <ButtonSm text={t('resetCamera')} disabled={groupLocked} className="btn-danger"
                        onClick={() => { setAskResetAll(false); beforeCopy.current = null; void dispatch(resetCameraSettings()); }} />
            </div>
          )}
          </div>
        </div>
    
    );
};
