// Run: node --experimental-strip-types --test src/store/slices/cameras/tests/unit/settings-apply.test.ts
// Each setting applies at once (specs/camera-requests.md 1.8a, 1.8b): T-REQ-189 to T-REQ-192. The store and request
// parts are in camera-list-settings.spec.ts (T-REQ-193 to T-REQ-198).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { resetConfig, settingsLock, settingsRequest } from '../../camera-updates.ts';
import { areConfigsEqual, createDefaultCameraConfig } from '../../cameras-types.ts';
import type { CameraConfig } from '../../cameras-types.ts';

const cfg = (id: string, patch: Partial<CameraConfig> = {}): CameraConfig => ({ ...createDefaultCameraConfig(id, 0, id), ...patch });
const differs = (applied: CameraConfig, desired: CameraConfig) => !areConfigsEqual(applied, desired);
const cam = (id: string, state: string | undefined, desired: CameraConfig, connectionStatus = 'connected') =>
    ({ id, state, connectionStatus, desiredConfig: desired });

test('T-REQ-189 settingsRequest: only a camera that streams, has no lock and differs from its applied config', () => {
    const applied = { a: cfg('a') };
    const turned = cfg('a', { rotation: 1 });
    assert.deepEqual(settingsRequest([cam('a', 'ready', turned)], applied, ['a'], differs), { a: turned }, '(a)');
    assert.equal(settingsRequest([cam('a', 'ready', cfg('a'))], applied, ['a'], differs), null, '(b) no difference');
    assert.equal(settingsRequest([cam('a', 'failed', turned, 'error')], applied, ['a'], differs), null, '(c) failed');
    assert.equal(settingsRequest([cam('a', 'dead', turned, 'error')], applied, ['a'], differs), null, '(c) dead');
    assert.equal(settingsRequest([cam('a', undefined, turned, 'available')], {}, ['a'], differs), null, '(c) not in the group');
    assert.equal(settingsRequest([cam('a', undefined, turned, 'available')], applied, ['a'], differs), null, '(c) available');
    for (const state of ['starting', 'waiting', 'adjusting']) {
        assert.equal(settingsRequest([cam('a', state, turned, state === 'adjusting' ? 'connected' : 'available')], applied, ['a'], differs),
                     null, `(d) ${state}: the server answers 409`);
    }
    for (const state of ['checking', 'too_slow', 'recording']) {
        assert.deepEqual(settingsRequest([cam('a', state, turned)], applied, ['a'], differs), { a: turned }, `(e) ${state}`);
    }
    const four = { a: cfg('a'), b: cfg('b'), c: cfg('c'), d: cfg('d') };
    const cameras = [cam('a', 'ready', turned), cam('b', 'ready', cfg('b')), cam('c', 'failed', cfg('c', { rotation: 1 }), 'error'),
                     cam('d', 'adjusting', cfg('d', { rotation: 1 }))];
    assert.deepEqual(settingsRequest(cameras, four, undefined, differs), { a: turned }, '(f) one object for one request');
    assert.equal(settingsRequest(cameras, four, ['b'], differs), null, 'ids: only the named cameras');
});

test('T-REQ-190 settingsLock: the first row that applies gives the text; the English texts', () => {
    const ready = { id: 'a', state: 'ready' };
    assert.equal(settingsLock(ready, true, true, ['a']), 'stopRecordingToChangeSettings', 'the recording wins');
    assert.equal(settingsLock({ id: 'a', state: 'adjusting' }, true, false, []), 'stopRecordingToChangeSettings');
    assert.equal(settingsLock(ready, false, true, ['a']), 'applyingSettings');
    assert.equal(settingsLock({ id: 'a', state: 'starting' }, false, true, ['a']), 'applyingSettings', 'the request before the state');
    assert.equal(settingsLock(ready, false, true, ['b']), 'otherCameraChangeRuns');
    assert.equal(settingsLock(ready, false, true, []), 'otherCameraChangeRuns', 'a detection');
    assert.equal(settingsLock({ id: 'a', state: 'starting' }, false, false, []), 'cameraOpening');
    assert.equal(settingsLock({ id: 'a', state: 'waiting' }, false, false, []), 'cameraOpening');
    assert.equal(settingsLock({ id: 'a', state: 'adjusting' }, false, false, []), 'settingExposure');
    for (const state of ['ready', 'checking', 'too_slow', undefined]) {
        assert.equal(settingsLock({ id: 'a', state }, false, false, []), null, String(state));
    }
    const en: Record<string, string> = JSON.parse(readFileSync(new URL('../../../../../i18n/locales/en-english.json', import.meta.url), 'utf8'));
    assert.equal(en.stopRecordingToChangeSettings, 'Stop the recording to change camera settings');
    assert.equal(en.applyingSettings, 'Applying…');
    assert.equal(en.otherCameraChangeRuns, 'Another camera change runs. Wait for it to end.');
    assert.equal(en.resetCamera, 'Reset');
    assert.equal(en.resetCameraTooltip, 'Reset this camera to the default settings');
    assert.equal(en.resetAllCameraSettings, 'Reset all cameras to the default settings');
    assert.equal(en.resetAllQuestion, 'Reset all cameras to the default settings?');
    assert.equal(en.clearCameraSettings, undefined, 'Clear becomes Reset');
});

test('T-REQ-191 resetConfig: the defaults with the rate and the tick of the camera; focus "auto" only to undo a manual focus', () => {
    const defaults = createDefaultCameraConfig('a', 0, 'a');
    const current = cfg('a', { framerate: 60, use_this_camera: false, rotation: 1, resolution: { width: 640, height: 480 },
                              exposure_mode: 'MANUAL', exposure: -9, focus: 120, gain: 8 });
    const reset = resetConfig(defaults, current, { auto: false, auto_supported: true });
    assert.deepEqual(reset, { ...defaults, framerate: 60, use_this_camera: false, focus: 'auto' });
    assert.deepEqual([reset.rotation, reset.resolution, reset.exposure_mode, reset.exposure, reset.exposure_found_at_fps, reset.gain],
                     [-1, { width: 1280, height: 720 }, 'AUTO', -7, null, null]);
    assert.equal(resetConfig(defaults, current, { auto: false }).focus, null, 'no auto focus on this camera');
    assert.equal(resetConfig(defaults, current, { auto: true, auto_supported: true }).focus, null, 'auto focus is on already');
    assert.equal(resetConfig(defaults, current, undefined).focus, null, 'no status');
});

test('T-REQ-192 the settings box never stops a recording and sends only through the thunks of 1.8a', () => {
    const box = readFileSync(new URL('../../../../../components/camera-views/CameraGridSettingsModal.tsx', import.meta.url), 'utf8');
    assert.doesNotMatch(box, /requestGuardedAction|RecordingGuardProvider/);
    assert.doesNotMatch(box, /\bClear\b/);
    assert.doesNotMatch(box, /camerasConnectOrUpdate/);
});
