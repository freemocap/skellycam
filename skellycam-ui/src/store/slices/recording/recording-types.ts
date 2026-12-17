import { z } from 'zod';
import type { EndedTakeNotice, GroupTakeState } from './ended-take';

// A statistic with no data is NaN in the server, which JSON gives as null (preview-4b.md 5.10); the dialog shows it blank.
const Statistic = z.number().nullable();

const StatsSummarySchema = z.object({
    median: Statistic,
    mean: Statistic,
    std: Statistic,
    min: Statistic,
    max: Statistic,
});

export type StatsSummary = z.infer<typeof StatsSummarySchema>;

export const StopRecordingResponseSchema = z.object({
    recording_name: z.string(),
    recording_path: z.string(),
    number_of_cameras: z.number(),
    number_of_frames: z.number(),
    total_duration_sec: Statistic,
    mean_framerate: Statistic,
    mean_inter_camera_sync_ms: Statistic,
    framerate_stats: StatsSummarySchema,
    frame_duration_stats: StatsSummarySchema,
    inter_camera_grab_range_ms_stats: StatsSummarySchema,
});

export type RecordingCompletionData = z.infer<typeof StopRecordingResponseSchema>;

export const RecordingInfoSchema = z.object({
    isRecording: z.boolean(),
    recordingDirectory: z.string(),
    recordingName: z.string().nullable(),
    startedAt: z.string().nullable(),
    duration: z.number().nullable(),
    completionData: StopRecordingResponseSchema.nullable(),
});

export type RecordingInfo = z.infer<typeof RecordingInfoSchema> & {
    takeStates: Record<string, GroupTakeState>;  // the take_state of each group in the last app state
    endedTake: EndedTakeNotice | null;           // a take that ended by itself with an error (camera-requests.md 8.4)
};
