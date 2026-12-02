// skellycam-ui/src/layout/ConnectionPrompts.tsx
// The boxes "Connecting..." ("Service Unavailable") and "Connect Cameras" of BasePanelLayout.tsx. They give no
// onClose, so they have no close button (camera-requests.md 1.8, Q1087 of ADR-4SXX).
import React from "react";
import {FloatingOnboarding} from "@/hooks/floatingOnboarding";
import PromptTooltip from "@/components/ui-components/promptTooltip";

export const ConnectionPrompts = ({showServiceUI, isFailed, showConnectCameras}: { showServiceUI: boolean; isFailed: boolean; showConnectCameras: boolean }) => (
    <>
        <FloatingOnboarding target='[data-warning="service-unavailable"]' className="z-110i">
            <PromptTooltip
                show={showServiceUI}
                title={isFailed ? "Service Unavailable" : "Connecting..."}
                text={isFailed
                    ? "Make sure you have the service running"
                    : "Websocket connecting, app functions will be available once connection is made"}
                button={isFailed}
                buttonText="Learn how to set up"
                onButtonClick={() => window.open("https://github.com/freemocap/freemocap", "_blank")}
                position="pos-bottom"
                variant={isFailed ? "warning" : "default"}
                className={isFailed ? "" : "loading"}
            />
        </FloatingOnboarding>
        <FloatingOnboarding target='[data-onboarding="connect-cameras"]'>
            <PromptTooltip
                show={showConnectCameras}
                title="Connect Cameras"
                text="Make sure you have at least one camera plugged in, then hit Connect to start streaming."
                position="pos-right"
                variant="boarding"
            />
        </FloatingOnboarding>
    </>
);
