import React, { useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { ControlRowView } from '@/store/slices/cameras/control-row';
import Tooltip from '@/components/ui-components/Tooltip';


interface CameraConfigControlProps {
    label: string;          // the name of the control: the accessible name of the slider
    row: ControlRowView;    // controlRow() of control-row.ts
    onCommit: (value: number) => void;  // the value at the release (pointer up, key up, blur); a move sends nothing (1.8a)
    onBackToAuto?: () => void;  // focus: the button "Auto" puts `focus: 'auto'` into the desired config (ADR-GXE9)
    showLabel?: boolean;    // the panel shows the name above; the settings box shows it in its row
}

/**
 * One focus or gain control (camera-requests.md 1.8): a range input with the min, the max and the step of the camera,
 * the ends and the value under it, or the text of a control that cannot be set.
 */
export const CameraConfigControl: React.FC<CameraConfigControlProps> = ({ label, row, onCommit, onBackToAuto, showLabel = false }) => {
    const { t } = useTranslation();
    const reasonId = useId();
    const [draft, setDraft] = useState<number | null>(null);  // the value of a move that is not released yet
    if (row.kind === 'hidden') return null;
    const commit = () => {
        if (draft !== null && row.kind === 'slider' && draft !== row.value) onCommit(draft);
        setDraft(null);
    };

    return (
        <div className="flex flex-col gap-1">
            {showLabel && <p className="text sm text-gray text-nowrap">{label}</p>}
            {row.kind === 'text' ? (
                <p className="text sm text-gray">
                    {t(row.key, { value: row.value })}{row.value != null && row.key !== 'gainAutoValue' ? `: ${row.value}` : ''}
                </p>
            ) : (
                <div className="camera-control tooltip-wrapper pos-rel flex flex-col gap-1" style={{ minWidth: 160 }}>
                    <input
                        type="range"
                        className="range-input"
                        aria-label={label}
                        aria-describedby={row.disabledReason ? reasonId : undefined}
                        min={row.min}
                        max={row.max}
                        step={row.step}
                        value={draft ?? row.value}
                        disabled={row.disabledReason !== null}
                        onChange={(e) => setDraft(Number(e.target.value))}
                        onPointerUp={commit}
                        onKeyUp={commit}
                        onBlur={commit}
                    />
                    <div className="flex justify-content-space-between">
                        <p className="text sm text-darkgray">{row.min}</p>
                        <p className="text sm text-gray">{draft ?? row.value}</p>
                        <p className="text sm text-darkgray">{row.max}</p>
                    </div>
                    {row.note && <p className="camera-control-note text sm text-gray">{t(row.note)}</p>}
                    {row.backToAuto && onBackToAuto && (
                        <button type="button" className="camera-control-auto text sm" title={t('focusBackToAutoTooltip')}
                                disabled={row.disabledReason !== null} onClick={onBackToAuto}>
                            {t('focusBackToAuto')}
                        </button>
                    )}
                    {row.disabledReason && (
                        <Tooltip id={reasonId} position="pos-top" text={t(row.disabledReason)} />
                    )}
                </div>
            )}
        </div>
    );
};
