import {useCallback, useEffect, useState} from 'react';
import {useAppDispatch} from '@/store';
import {camerasConnectOrUpdate} from '@/store/slices/cameras/cameras-thunks';
import {
    CAMERA_UNCHECKED_EVENT, type CameraUncheckedDetail, promptAfterEvent, promptClosed, type PromptState, turnOnRequest,
} from '@/store/slices/cameras/unchecked-gate';
import {UncheckedCameraDialog} from '@/certify-app/UncheckedCameraDialog';
import type {NotNowModel} from '@/certify-app/unchecked-camera';

/**
 * SkellyCam's glue of the shared pop-up of an unchecked camera model (specs/certify.md 22.4 item 6): the event of a
 * refused camera turn-on opens it with the models of the 409, and `turnOn` sends a new Connect with the current
 * settings. Each refusal mounts a new pop-up.
 */
export function UncheckedCameraPrompt() {
    const dispatch = useAppDispatch();
    const [prompt, setPrompt] = useState<PromptState>(null);
    useEffect(() => {
        const onEvent = (event: Event) =>
            setPrompt(previous => promptAfterEvent(previous, (event as CustomEvent<CameraUncheckedDetail>).detail.models));
        window.addEventListener(CAMERA_UNCHECKED_EVENT, onEvent);
        return () => window.removeEventListener(CAMERA_UNCHECKED_EVENT, onEvent);
    }, []);
    const turnOn = useCallback((notNowModels: NotNowModel[]) => {
        void dispatch(camerasConnectOrUpdate(turnOnRequest(notNowModels)));
    }, [dispatch]);
    const close = useCallback(() => setPrompt(promptClosed), []);
    if (!prompt?.models.length) return null;
    return <UncheckedCameraDialog key={prompt.key} open models={prompt.models} turnOn={turnOn} onClose={close}/>;
}
