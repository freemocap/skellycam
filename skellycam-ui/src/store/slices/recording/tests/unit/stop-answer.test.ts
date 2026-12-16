// T-PRV-77 (specs/preview-4b.md 5.10): a statistic with no data is NaN in the server and null in JSON; the UI takes it.
// Run: node --experimental-strip-types --test src/store/slices/recording/tests/unit/stop-answer.test.ts
import assert from 'node:assert/strict';
import test from 'node:test';
import { StopRecordingResponseSchema } from '../../recording-types.ts';
import { recordingAfterAppState } from '../../ended-take.ts';

const blank = { median: null, mean: null, std: null, min: null, max: null };
// the body of the router for a take whose sidecars could not be read (stop_stats.py)
const noTiming = {
    recording_name: 'take', recording_path: 'recordings/take', number_of_cameras: 2, number_of_frames: 12,
    total_duration_sec: null, mean_framerate: null, mean_inter_camera_sync_ms: null,
    framerate_stats: blank, frame_duration_stats: blank, inter_camera_grab_range_ms_stats: blank,
};

test('T-PRV-77 the stop response with null statistics parses; a missing field or a wrong type is refused', () => {
    assert.deepEqual(StopRecordingResponseSchema.parse(noTiming), noTiming);
    const { mean_framerate: _gone, ...missing } = noTiming;
    assert.equal(StopRecordingResponseSchema.safeParse(missing).success, false, 'a missing statistic');
    assert.equal(StopRecordingResponseSchema.safeParse({ ...noTiming, total_duration_sec: '1.5' }).success, false, 'a text');
    assert.equal(StopRecordingResponseSchema.safeParse({ ...noTiming, framerate_stats: { ...blank, max: 'NaN' } }).success, false);
    assert.equal(StopRecordingResponseSchema.safeParse({ ...noTiming, number_of_frames: null }).success, false,
        'only a statistic can be null');
});

test('T-PRV-77 a take that ended with an error and has null statistics gives its summary to the dialog', () => {
    const parse = (summary: unknown) => {
        const parsed = StopRecordingResponseSchema.safeParse(summary);   // as recording-slice.ts does
        return parsed.success ? parsed.data : null;
    };
    const groups = { g: { recording_in_progress: false, take_state: 'ended_with_error',
        ended_take_summary: { take_error: 'disk full', camera_id: null, summary: noTiming } } };
    const next = recordingAfterAppState({ takeStates: { g: { take_state: 'recording' } }, endedTake: null }, groups as never, parse);
    assert.deepEqual(next.completionData, noTiming);
});
