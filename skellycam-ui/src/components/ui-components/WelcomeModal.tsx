import React, { useEffect, useState, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useElectronIPC } from '@/services';
import { useServer } from '@/services/server/ServerContextProvider';
import { LanguageSwitcher } from '@/components/languages/LanguageSwitcher';
import { VersionChip } from '@/components/ui-components/VersionChip';
import { useAppDispatch } from '@/store';
import { camerasConnectOrUpdate } from '@/store/slices/cameras/cameras-thunks';
import { EXTERNAL_URLS } from '@/constants/external-urls';
import DesignerCheckbox from '@/components/ui-components/Checkbox';
import ButtonSm from '@/components/ui-components/ButtonSm';
import ButtonCard from '@/components/ui-components/ButtonCard';
import Modal from '@/components/ui-components/Modal';

interface WelcomeModalProps {
    open: boolean;
    onClose: () => void;
}

export const WelcomeModal: React.FC<WelcomeModalProps> = ({ open, onClose }) => {
    const { t } = useTranslation();
    const navigate = useNavigate();
    const dispatch = useAppDispatch();
    const [telemetryEnabled, setTelemetryEnabled] = useState<boolean>(true);
    const [telemetryLoaded, setTelemetryLoaded] = useState<boolean>(false);
    const { isElectron, api } = useElectronIPC();
    const { connectedCameraIds } = useServer();
    const prevCountRef = useRef(connectedCameraIds.length);

    // Close automatically when cameras first connect
    useEffect(() => {
        if (!open) return;
        const prevCount = prevCountRef.current;
        const currentCount = connectedCameraIds.length;
        if (prevCount === 0 && currentCount > 0) onClose();
        prevCountRef.current = currentCount;
    }, [connectedCameraIds, open, onClose]);

    useEffect(() => {
        const loadTelemetryPref = async (): Promise<void> => {
            try {
                if (isElectron && api) {
                    const enabled = await api.telemetry.getEnabled.query();
                    setTelemetryEnabled(enabled);
                }
            } catch (error) {
                console.error('Failed to load telemetry preference:', error);
            } finally {
                setTelemetryLoaded(true);
            }
        };
        loadTelemetryPref();
    }, [isElectron, api]);

    const handleTelemetryToggle = useCallback(async (checked: boolean) => {
        setTelemetryEnabled(checked);
        try {
            if (isElectron && api) {
                await api.telemetry.setEnabled.mutate({ enabled: checked });
            }
        } catch (error) {
            console.error('Failed to save telemetry preference:', error);
        }
    }, [isElectron, api]);

    const handleGoToCameras = useCallback(() => {
        navigate('/cameras');
        onClose();
        dispatch(camerasConnectOrUpdate());
    }, [navigate, onClose, dispatch]);

    const handleGoToPlayback = useCallback(() => {
        navigate('/playback');
        onClose();
    }, [navigate, onClose]);

    return (
        <Modal open={open} onClose={onClose} title={t('welcomeTitle')} bodyClassName="welcome-dialog-body pos-rel">
            {/* Left column: the art, with the language at the top and the version at the bottom */}
            <div className="splash-image-container flex-1"/>
            <div className="pos-abs top-0 left-0 fit-content">
                <LanguageSwitcher/>
            </div>
            <div className="pos-abs bottom-0 left-0 fit-content">
                <VersionChip variant="compact"/>
            </div>

            {/* Right column: the actions at the top, the links at the bottom */}
            <div className="flex-1 flex flex-col gap-1 p-1 justify-content-space-between">
                <div className="flex flex-col gap-1">
                    <p className="title text-gray">{t('welcomeSubtitle')}</p>
                    <div className="flex gap-2">
                        <ButtonCard
                            text={t('connectToCameras')}
                            iconClass="live-icon icon-size-42"
                            onClick={handleGoToCameras}
                        />
                        <ButtonCard
                            text={t('videoPlayback')}
                            iconClass="importVideos-icon icon-size-42"
                            onClick={handleGoToPlayback}
                        />
                    </div>
                    {telemetryLoaded && (
                        <DesignerCheckbox
                            label={t('sendAnonymousPings')}
                            checked={telemetryEnabled}
                            onChange={(e) => handleTelemetryToggle(e.target.checked)}
                            className="pl-0"
                        />
                    )}
                </div>
                <div className="flex flex-col gap-1">
                    <ButtonSm
                        iconClass="learn-icon"
                        text={t('documentation')}
                        rightSideIcon="externallink"
                        onClick={() => window.open(EXTERNAL_URLS.DOCS_INTRO, '_blank')}
                    />
                    <ButtonSm
                        iconClass="discord-icon"
                        text="Join community"
                        rightSideIcon="externallink"
                        onClick={() => window.open(EXTERNAL_URLS.DISCORD, '_blank')}
                    />
                    <ButtonSm
                        text={t('roadmap')}
                        rightSideIcon="externallink"
                        onClick={() => window.open(EXTERNAL_URLS.ROADMAP, '_blank')}
                    />
                </div>
            </div>
        </Modal>
    );
};
