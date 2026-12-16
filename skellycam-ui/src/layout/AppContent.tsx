import * as React from 'react';
import {HashRouter} from 'react-router-dom';
import {BasePanelLayout} from "@/layout/BasePanelLayout";
import {MainTabPanel} from "@/layout/MainTabPanel";
import {UpdateBanner} from "@/components/ui-components/UpdateBanner";
import {AutoUpdateProvider} from "@/hooks/AutoUpdateContext";
import {useTranslation} from "react-i18next";
import {getLocaleDirection} from "@/i18n";
import {WelcomeModal} from "@/components/ui-components/WelcomeModal";
import {RecordingGuardProvider} from "@/components/RecordingGuardProvider";
import {PlaybackContextProvider} from "@/contexts/PlaybackContext";
import {useAppSelector} from "@/store";
import {CertificationDialog} from "@/certify-app/CertificationDialog";
import {appLocked} from "@/certify-app/full-benchmark";
import {SkellycamCertifyApp} from "@/components/certification/certify-app-values";
import {UncheckedCameraPrompt} from "@/components/certification/UncheckedCameraPrompt";

export const AppContent = function () {
    const {i18n} = useTranslation();
    const direction = getLocaleDirection(i18n.language);
    const [welcomeOpen, setWelcomeOpen] = React.useState(true);
    // The Certification button fires this event (see openCertification).
    const [certificationOpen, setCertificationOpen] = React.useState(false);
    React.useEffect(() => {
        const openCertification = () => setCertificationOpen(true);
        window.addEventListener('open-certification', openCertification);
        return () => window.removeEventListener('open-certification', openCertification);
    }, []);
    const closeCertification = React.useCallback(() => setCertificationOpen(false), []);
    // specs/certify.md 22.5 item 2: a required start check or a running full benchmark locks the app.
    const locked = useAppSelector(state => appLocked(state.connection.certification));

    React.useEffect(() => {
        document.documentElement.dir = direction;
        document.documentElement.lang = i18n.language;
    }, [direction, i18n.language]);

    return (
        <SkellycamCertifyApp>
        <HashRouter>
            <AutoUpdateProvider>
                <RecordingGuardProvider>
                    {/* The lock blocks keyboard focus too: everything but the dialog is inert. */}
                    <div inert={locked}>
                    <PlaybackContextProvider>
                    <BasePanelLayout welcomeOpen={welcomeOpen} onOpenWelcome={() => setWelcomeOpen(true)}>
                        <MainTabPanel/>
                    </BasePanelLayout>
                    </PlaybackContextProvider>
                    <UpdateBanner/>
                    <WelcomeModal open={welcomeOpen && !certificationOpen && !locked} onClose={() => setWelcomeOpen(false)} />
                    </div>
                    <CertificationDialog open={certificationOpen || locked} onClose={closeCertification} required={locked} />
                    <UncheckedCameraPrompt/>
                </RecordingGuardProvider>
            </AutoUpdateProvider>
        </HashRouter>
        </SkellycamCertifyApp>
    );
}
