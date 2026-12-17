import { USER_DETECT } from "../store/camera-updates.ts";
import React, { useEffect, useCallback, useId, useState } from 'react';
import { useCamerasDispatch as useAppDispatch, useCamerasHost, useCamerasSelector as useAppSelector } from '../host.tsx';
import type { CamerasRoot } from '../host-types.ts';
import { camerasConnectOrUpdate, closeCameras, detectCameras, retryCameras, searchExposure } from '../store/cameras-thunks.ts';
import { displayPauseToggled, cameraErrorCleared, frameRateChosen } from '../store/cameras-slice.ts';
import { startCameraRequests } from '../store/camera-listeners.ts';
import { selectCameras, selectConnectedCameras, selectError, selectIsLoading, selectIsPaused } from '../store/cameras-selectors.ts';
import { CameraTreeItem } from './CameraTreeItem.tsx';
import { NoCamerasPlaceholder } from './NoCamerasPlaceholder.tsx';
import { useTranslation } from 'react-i18next';
import {ButtonSm, IconButton, SegmentedControl} from '@skellycam/style';
import { pendingCameraChanges } from '../store/camera-updates.ts';
import { cameraLabel, labelText } from '../store/camera-labels.ts';
import { searchBlocked } from '../store/exposure-row.ts';
import { chosenRate, groupRate, OFFER_60, offeredRate, rateChoice, rateRequestConfigs } from '../store/rate-choice.ts';
import { useStore } from 'react-redux';


// An empty live region stays mounted but out of the layout (1.8)

export const CameraConfigSidebarPanel: React.FC = () => {
    const [isStoppingCameras, setIsStoppingCameras] = useState(false);
    const [isUpdating, setIsUpdating] = useState(false);
    const [isSearching, setIsSearching] = useState(false);
    // The error of each apply (Update Cameras, Connect, the menu, the settings) and of Detect: the store keeps it
    const cameraError = useAppSelector(selectError);
    const dispatch = useAppDispatch();
    const host = useCamerasHost();
    const { connectedCameraIds } = host.usePreview();
    const { t } = useTranslation('cameras');
    const { requestGuardedAction } = host.useGuard();
    const cameras = useAppSelector(selectCameras);
    const connectedCameras = useAppSelector(selectConnectedCameras);
    const isLoading = useAppSelector(selectIsLoading);
    const isPaused = useAppSelector(selectIsPaused);
    const isRecording = useAppSelector((state) => host.live(state).isRecording);
    const groups = useAppSelector((state) => host.live(state).cameraGroups);
    // the server of the host refuses a detect now (specs/shared-packages.md 7): the button waits, as during a recording
    const detectBlocked = useAppSelector((state) => !!host.live(state).detectBlocked);
    const groupConfigs = Object.assign({}, ...groups.map(group => group.configs));
    // The group buttons show while the server has a camera group, also when each camera of it failed
    const hasGroup = cameras.some(cam => cam.inGroup) || Object.keys(groupConfigs).length > 0;
    // An error line is about the selection it was sent with: a new selection clears it
    const selectionKey = cameras.map(cam => `${cam.id}:${cam.selected}`).join();
    useEffect(() => { dispatch(cameraErrorCleared()); }, [selectionKey, dispatch]);

    useEffect(() => {
        if (isStoppingCameras && !hasGroup) {
            setIsStoppingCameras(false);
        }
    }, [isStoppingCameras, hasGroup]);

    // Connect shows only with no group: it may close all and connect the selected (the empty group of an untick-all)
    const handleUpdate = useCallback(() => {
        requestGuardedAction('Stop Recording & Update Camera Config', () => dispatch(camerasConnectOrUpdate({ kind: 'connect' })));
    }, [dispatch, requestGuardedAction]);

    // "Update Cameras" only retries a ticked failed camera while cameras are open (camera-requests.md 1.8, Q1052)
    const changes = pendingCameraChanges(cameras, Object.keys(groupConfigs), groupConfigs);
    const hasChanges = changes.retry.length > 0;

    const noSpareNote = useAppSelector((state) => state.cameras.noSpareNote);
    const ringNote = useAppSelector((state) => state.cameras.ringNote);
    // the tick requests and the rescan go while the list is shown (camera-requests.md 1.8)
    useEffect(() => dispatch(startCameraRequests()), [dispatch]);
    const store = useStore<CamerasRoot>();

    // Disabled during a recording (ADR-F2KY), so no recording guard
    const handleUpdateCameras = async () => {
        setIsUpdating(true);
        try {
            await dispatch(retryCameras()).unwrap();
        } catch {
            // the store keeps the error; the error line shows it
        } finally {
            setIsUpdating(false);
        }
    };

    // The button "Auto-set exposure (all cameras)" (camera-requests.md 1.2 (c), 1.8): each selected camera that
    // streams searches; disabled during a recording and with no streaming camera.
    const searchDisabledText = isRecording ? t('stopRecordingFirst') : connectedCameras.length === 0 ? t('connectCamerasFirst')
        : searchBlocked(groups) ? t('settingExposure') : undefined;  // 1.5: a camera starts, waits or searches
    const handleSearchExposure = async () => {
        setIsSearching(true);
        try {
            await dispatch(searchExposure()).unwrap();
        } catch {
            // the store keeps the error; the error line shows it
        } finally {
            setIsSearching(false);
        }
    };

    // The one frame rate of the group (camera-requests.md 2.1, 2.5, 2.7, 2.8)
    const rateNote = useAppSelector((state) => state.cameras.rateNote);
    const rateChecking = useAppSelector((state) => state.cameras.rateChecking);
    const rateReasonId = useId();
    const rate = offeredRate(chosenRate(cameras));
    // 2.5: while OFFER_60 is off, 60 fps is disabled for each camera set, with no reason text (2026-12-08)
    const { can60, reasons } = OFFER_60 ? rateChoice(cameras) : { can60: false, reasons: [] };
    const rateDisabledText = isRecording ? t('stopRecordingFirst') : searchBlocked(groups) ? t('settingExposure') : undefined;
    const rateReason = rateDisabledText ?? (can60 ? undefined : reasons.join(' '));
    // The list's own texts, by priority: a warning of the last apply (no spare place, a frame ring not closed: host-api.md 6,
    // ADR-VV21; a camera with no row shows its ID), then the rate reason, then the rate note (2.4)
    const listWarning = [...(noSpareNote ? [t('noSparePlaceReopened'), ...cameras.filter(cam => noSpareNote.includes(cam.id))
        .map(cam => t('failedCameraLeftClosed', { label: cameraLabel(cam) }))] : []),
        ...(ringNote ?? []).map(id => {
            const cam = cameras.find(row => row.id === id);
            return t('ringNotClosed', { label: cam ? cameraLabel(cam) : id });
        })].join(' ');
    const listMessages = [listWarning, rateReason, rateChecking ? t('checkingSixtyFps') : rateNote]
        .filter((text): text is string => Boolean(text));
    const handleRate = async (value: string) => {
        const picked = Number(value);
        if (picked === rate || rateDisabledText || (picked === 60 && !can60)) return;
        const send = connectedCameras.length > 0;  // no camera streams: the next connect sends the choice (2.4)
        dispatch(frameRateChosen({ rate: picked, check: send && picked === 60 }));
        if (!send) return;
        try {
            await dispatch(camerasConnectOrUpdate({ configs: rateRequestConfigs(groupConfigs, picked), kind: 'rate' })).unwrap();
        } catch {
            // the server keeps its rate (read now: a fall back can have come meanwhile); the error line shows why
            const live = Object.assign({}, ...host.live(store.getState()).cameraGroups.map(group => group.configs));
            dispatch(frameRateChosen({ rate: groupRate(live, rate), check: false }));
        }
    };

    const handleDetect = useCallback(() => {
        requestGuardedAction('Stop Recording & Detect Cameras', () => dispatch(detectCameras(USER_DETECT)));
    }, [dispatch, requestGuardedAction]);

    const handleStop = useCallback(() => {
        dispatch(cameraErrorCleared());
        requestGuardedAction('Stop Recording & Close Cameras', () => {
            setIsStoppingCameras(true);
            // an error ends the close: the button can try again; the error line shows why (1.8) [U Q1174]
            dispatch(closeCameras()).unwrap().catch(() => setIsStoppingCameras(false));
        });
    }, [dispatch, requestGuardedAction]);

    return (
        <div className="camera-config-sidebar-panel flex flex-col flex-1 h-full bg-middark br-2 p-1 min-h-0">
            {/* Header */}
            <div className="camera-group-header flex flex-row flex-wrap items-center gap-1 p-1 pos-rel z-2">
                {/* Row 1 — actions */}
              
               
                    
                     
                                                <p className="flex flex-row text md text-gray">{t('cameraListCount', { count: cameras.length })}</p>
                            {connectedCameraIds.length > 0 && (  // preview-4b.md 5.6: the cameras that stream [Q10]
                                <span className="text md text-success flex-inline items-center gap-1">
                                    {/* <span className="icon icon-size-20 streaming-icon" /> */}
                                    {t('streamingCount', { count: connectedCameraIds.length })}
                                </span>
                            )}
                    <div className="flex-1" />
                    <span title={rateReason}>
                        <SegmentedControl
                            options={[
                                { label: '30 fps', value: '30', disabled: !!rateDisabledText },
                                { label: '60 fps', value: '60', disabled: !!rateDisabledText || !can60 },
                            ]}
                            value={String(rate)}
                            onChange={handleRate}
                            size="sm"
                            className="segmented-control-sm"
                            describedBy={rateReason ? rateReasonId : undefined}
                        />
                    </span>
                    {/* Buttons: Detect + Connect OR Pause/Stop (when connected) */}
                    {/* Right-justified; it wraps inside the header, so no button leaves the sidebar (camera-requests.md 1.8) */}
                    <div data-onboarding="connect-cameras" className="button-group flex items-center gap-1 pos-rel ml-auto flex-wrap flex-end camera-header-buttons">
                           
                           
                        
                     
                     <IconButton
                        icon="scan-icon"
                        onClick={handleDetect}
                        tooltip={true}
                        tooltipText={isRecording ? t('stopRecordingFirst') : detectBlocked ? t('detectBlocked') : t('detectNewCameras')}
                        tooltipPosition="pos-bottom"
                        disabled={isRecording || detectBlocked}
                    />
                        {!hasGroup ? (
                            <ButtonSm
                              text={isLoading ? t('connectingCameras') : t('connectCamerasButton')}
                              iconClass={isLoading ? 'loader-icon' : 'stream-icon'}
                              onClick={handleUpdate}
                              textColor = "text-black"
                              className={isLoading ? 'disabled primary' : 'primary'}
                              
                            tooltip={true}
                            tooltipText={t('connectToCamerasTooltip')}
                            tooltipPosition="pos-bottom-right"

                            />
                        ) : (
                            <>
                                {hasChanges && (
                                    <ButtonSm
                                        text={isUpdating ? t('updatingCameras') : t('updateCameras')}
                                        iconClass={isUpdating ? 'loader-icon' : 'stream-icon'}
                                        onClick={handleUpdateCameras}
                                        textColor="text-black"
                                        className={isUpdating ? 'disabled primary' : 'primary'}
                                        disabled={isUpdating || isRecording}
                                        tooltip={true}
                                        tooltipText={isRecording ? t('stopRecordingFirst') : t('updateCamerasTooltip')}
                                        tooltipPosition="pos-bottom-right"
                                    />
                                )}
                                {/* An icon: its text is the tooltip and the name (1.8, Q1048 of ADR-H6MG) */}
                                <IconButton
                                    icon={isSearching ? 'loader-icon' : 'autoexposure-icon'}
                                    ariaLabel={t('autoSetExposureAll')}
                                    onClick={handleSearchExposure}
                                    disabled={isSearching || searchDisabledText !== undefined}
                                    tooltip={true}
                                    tooltipText={searchDisabledText ?? (isSearching ? t('settingExposure') : t('autoSetExposureAll'))}
                                    tooltipPosition="pos-bottom-right"
                                />
                                <IconButton
                                    icon={isPaused ? 'play-icon' : 'pause-icon'}
                                    onClick={() => dispatch(displayPauseToggled())}
                                    tooltip={true}
                                    tooltipText={isPaused ? t('resumeStreaming') : t('pauseStreaming')}
                                    tooltipPosition="pos-bottom-right"
                                />
                                <IconButton
                                    icon={isStoppingCameras ? 'loader-icon' : 'stopstreaming-icon'}
                                    onClick={handleStop}
                                    tooltip={true}
                                    tooltipText={isRecording ? t('stopRecordingFirst') : t('closeAllCameras')}
                                    tooltipPosition="pos-bottom-right"
                                    disabled={isRecording || isStoppingCameras}
                                />
                            </>
                        )}
                    </div>

            </div>
            {/* The list shows one message, by priority, in one line that always stays, so the list does not jump; the other
                texts are its tooltip (ADR-8Y9N). The rate reason keeps its id for the rate selector, also when it is not shown. */}
            <div className="camera-list-message text sm">
                <p role="status" title={listMessages.slice(1).join(' ') || undefined}
                   className={`text sm p-1 text-wrap ${listWarning ? "text-warning" : "text-gray"}`}>
                    {listMessages[0] === rateReason && rateReason ? <span id={rateReasonId}>{rateReason}</span> : listMessages[0]}
                </p>
                {rateReason && listMessages[0] !== rateReason && <span id={rateReasonId} className="live-region-empty">{rateReason}</span>}
            </div>
            {cameraError && (
                <p role="alert" className="text sm text-error p-1 text-wrap">{labelText(cameraError, cameras)}</p>
            )}

            {/* Camera list: only it scrolls (a scroll box shrinks in the panel of fixed height); the header and the lines
                above stay (camera-requests.md 1.8, Q1088) */}
            <div className="camera-list-container flex flex-col overflow-y z-1 pos-rel">
                {cameras.length === 0 ? (
                    <NoCamerasPlaceholder />
                ) : (
                    cameras
                        .slice()
                        .sort((a, b) => a.index - b.index)
                        .map(camera => (
                            <CameraTreeItem key={camera.id} camera={camera} />
                        ))
                )}
            </div>
        </div>
    );
};
