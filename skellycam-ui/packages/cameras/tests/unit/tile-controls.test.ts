// T-PRV-56: what the tile of a camera shows over its image and whether its buttons act (specs/preview-4b.md 5.6;
// the request of the owner of 2026-12-08).
// Run: node --experimental-strip-types --test src/store/slices/cameras/tests/unit/tile-controls.test.ts
import assert from 'node:assert/strict';
import test from 'node:test';
import { tileControls } from '../../camera-state.ts';

const cam = (over: Record<string, unknown> = {}) =>
    ({ selected: true, connectionStatus: 'connected' as const, state: 'ready', deviceInfo: {}, ...over });

test('T-PRV-56 the search box shows only in adjusting; the image is never dimmed (no state gives a dim)', () => {
    assert.equal(tileControls(cam({ state: 'adjusting' }), false).searching, true);
    for (const state of ['starting', 'waiting', 'checking', 'too_slow', 'ready', 'recording', 'failed', 'dead', undefined]) {
        assert.equal(tileControls(cam({ state }), false).searching, false, String(state));
    }
    assert.equal(tileControls(undefined, false).searching, false, 'a camera with no row');
});

test('T-PRV-56 the error box shows for a failed or dead camera; Retry acts as the "Update Cameras" retry does', () => {
    const failed = cam({ state: 'failed', connectionStatus: 'error' });
    assert.deepEqual(tileControls(failed, false), { searching: false, failed: true, canClose: true, canRetry: true });
    assert.equal(tileControls(cam({ state: 'dead', connectionStatus: 'error' }), false).failed, true);
    assert.equal(tileControls(failed, true).canRetry, false, 'Update Cameras is disabled during a recording');
    assert.equal(tileControls({ ...failed, selected: false }, false).canRetry, false, 'Update Cameras retries only a ticked camera');
    assert.equal(tileControls(cam({ state: 'too_slow' }), false).failed, false, 'a too_slow camera is not a failure (Q10)');
});

test('T-PRV-56 the X closes as an untick does: each state, not during a recording, not for a hung or unticked camera', () => {
    for (const state of ['starting', 'waiting', 'adjusting', 'checking', 'too_slow', 'ready', 'failed', 'dead']) {
        assert.equal(tileControls(cam({ state }), false).canClose, true, state);
    }
    assert.equal(tileControls(cam(), true).canClose, false, 'no untick during a recording (Q1054)');
    assert.equal(tileControls(cam({ deviceInfo: { hung: true } }), false).canClose, false, 'the tick box of a hung camera is disabled');
    assert.equal(tileControls(cam({ selected: false }), false).canClose, false, 'already unticked: its close runs');
    assert.equal(tileControls(undefined, false).canClose, false, 'a camera with no row has no untick');
});
