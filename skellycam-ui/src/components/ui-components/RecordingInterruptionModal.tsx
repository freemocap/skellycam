import React from 'react';
import ButtonSm from '@/components/ui-components/ButtonSm';
import Modal from '@/components/ui-components/Modal';

interface RecordingInterruptionModalProps {
    open: boolean;
    message: string;
    confirmLabel: string;
    onConfirm: () => void;
    onCancel: () => void;
}

/** Each way to close it except the confirm button is a Cancel, so the recording goes on. */
export const RecordingInterruptionModal: React.FC<RecordingInterruptionModalProps> = ({
    open,
    message,
    confirmLabel,
    onConfirm,
    onCancel,
}) => (
    <Modal
        open={open}
        onClose={onCancel}
        title={<span className="flex items-center gap-1"><span className="icon warning-icon icon-size-20"/>Recording in Progress</span>}
        label="Recording in Progress"
        size="sm"
        stack={1}  // a close of the window can ask while another dialog is open
        footer={
            <div className="flex gap-1 w-full justify-content-space-between">
                <ButtonSm text="Cancel" buttonType="secondary" textColor="text-white" onClick={onCancel}/>
                <ButtonSm text={confirmLabel} textColor="text-white" onClick={onConfirm} className="btn-danger"/>
            </div>
        }
    >
        <p className="text sm text-gray">{message}</p>
    </Modal>
);
