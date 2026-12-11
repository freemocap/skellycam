import React from 'react';
import useDraggableTooltips from '@/hooks/useDraggableTooltips';
import Modal from '@/components/ui-components/Modal';
import { RecordingPathTreeItem } from './RecordingPathTreeItem';

interface RecordingPathModalProps {
    open: boolean;
    onClose: () => void;
    recordingDirectory: string;
    recordingName: string;
    subfolder?: string;
    countdown: number | null;
    recordingTag: string;
    useDelayStart: boolean;
    delaySeconds: number;
    useTimestamp: boolean;
    baseName: string;
    useIncrement: boolean;
    currentIncrement: number;
    createSubfolder: boolean;
    customSubfolderName: string;
    isRecording: boolean;
    onDelayToggle: (value: boolean) => void;
    onDelayChange: (value: number) => void;
    onTagChange: (value: string) => void;
    onNameChange: (value: string) => void;
    onUseTimestampChange: (value: boolean) => void;
    onBaseNameChange: (value: string) => void;
    onUseIncrementChange: (value: boolean) => void;
    onIncrementChange: (value: number) => void;
    onCreateSubfolderChange: (value: boolean) => void;
    onCustomSubfolderNameChange: (value: string) => void;
}

export const RecordingPathModal: React.FC<RecordingPathModalProps> = ({ open, onClose, ...itemProps }) => {
    // Still mounted while the dialog is closed: it keeps each `.draggable` element of the app movable.
    useDraggableTooltips();

    // The shared dialog closes on Escape, on its close button and on a click on the backdrop.
    return (
        <Modal open={open} onClose={onClose} title="Recording Path & Settings" size="sm" className="recording-path-modal">
            <RecordingPathTreeItem {...itemProps} />
        </Modal>
    );
};
