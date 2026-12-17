import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from '@/store/hooks';
import { recordingCompletionDismissed } from '@/store/slices/recording/recording-slice';
import { useElectronIPC } from '@/services/electron-ipc/electron-ipc';
import type { RecordingCompletionData, StatsSummary } from '@/store/slices/recording/recording-types';
import {ButtonSm, SubactionHeader, Modal} from '@skellycam/style';

// null: no data for the statistic (preview-4b.md 5.10); it shows blank, never as 0
function formatStat(value: number | null, precision = 3): string {
    return value === null ? '' : value.toFixed(precision);
}

interface TimingRow { label: string; stats: StatsSummary; }

function TimingStatsTable({ data }: { data: RecordingCompletionData }) {
    const rows: TimingRow[] = [
        { label: 'Framerate / FPS (Hz)', stats: data.framerate_stats },
        { label: 'Frame Duration (ms)', stats: data.frame_duration_stats },
        { label: 'Inter-Camera Grab Sync (ms)', stats: data.inter_camera_grab_range_ms_stats },
    ];

    return (
        <div className="stats-table-wrapper">
            <table className="stats-table">
                <thead>
                    <tr>
                        <th className="stats-th text-left">Metric</th>
                        <th className="stats-th">Median</th>
                        <th className="stats-th">Mean</th>
                        <th className="stats-th">Std</th>
                        <th className="stats-th">Min</th>
                        <th className="stats-th">Max</th>
                    </tr>
                    <tr className="stats-divider"><td colSpan={6} /></tr>
                </thead>
                <tbody>
                    {rows.map((row) => (
                        <tr key={row.label}>
                            <td className="stats-td text-left">{row.label}</td>
                            <td className="stats-td">{formatStat(row.stats.median)}</td>
                            <td className="stats-td">{formatStat(row.stats.mean)}</td>
                            <td className="stats-td">{formatStat(row.stats.std)}</td>
                            <td className="stats-td">{formatStat(row.stats.min)}</td>
                            <td className="stats-td">{formatStat(row.stats.max)}</td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}

export const RecordingCompleteDialog: React.FC = () => {
    const dispatch = useAppDispatch();
    const navigate = useNavigate();
    const { api } = useElectronIPC();
    const completionData = useAppSelector((state) => state.recording.completionData);

    if (!completionData) return null;

    const handleClose = () => dispatch(recordingCompletionDismissed());

    const handleCopyPath = () => {
        navigator.clipboard.writeText(completionData.recording_path);
    };

    const handleOpenFolder = async () => {
        try {
            await api?.fileSystem.openFolder.mutate({ path: completionData.recording_path });
        } catch (err) {
            console.error('Failed to open recording folder:', err);
        }
    };

    const handleOpenInPlayback = () => {
        dispatch(recordingCompletionDismissed());
        navigate('/playback', { state: { loadRecordingPath: completionData.recording_path } });
    };

    // The shared dialog closes on Escape, on its close button and on a click on the backdrop.
    return (
        <Modal
            open
            onClose={handleClose}
            title="Recording Complete!"
            size="md"
            className="recording-complete-modal"
            footer={
                <div className="flex gap-1 justify-content-space-between w-full">
                    <ButtonSm
                        text="Open in Playback"
                        iconClass="subfolder-icon"
                        buttonType="secondary"
                        textColor="text-white"
                        onClick={handleOpenInPlayback}
                    />
                    <ButtonSm
                        text="Close"
                        textColor="text-gray"
                        onClick={handleClose}
                    />
                </div>
            }
        >
            {/* Path row */}
            <div className="flex items-center gap-1 bg-middark br-1 p-1">
                <p className="text sm text-gray flex-1 text-nowrap overflow-hidden font-mono">
                    {completionData.recording_path}
                </p>
                <ButtonSm text="" iconClass="minus-icon" textColor="text-gray" onClick={handleCopyPath} title="Copy path" />
                <ButtonSm text="" iconClass="import-icon" textColor="text-gray" onClick={handleOpenFolder} title="Open folder" />
            </div>

            {/* Summary */}
            <p className="text sm text-gray">
                {[
                    `${completionData.number_of_cameras} camera${completionData.number_of_cameras !== 1 ? 's' : ''}`,
                    `${completionData.number_of_frames} frames`,
                    completionData.total_duration_sec !== null && `${completionData.total_duration_sec}s`,
                    completionData.mean_framerate !== null && `${completionData.mean_framerate} Hz avg`,
                ].filter(Boolean).join(' · ')}
            </p>

            {/* Stats */}
            <div className="flex flex-col gap-1 bg-middark br-1 p-1">
                <SubactionHeader text="Frame Timing Statistics" />
                <TimingStatsTable data={completionData} />
            </div>
        </Modal>
    );
};
