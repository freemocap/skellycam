// Run: node --experimental-strip-types --test packages/cameras/tests/unit/camera-number.test.ts
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { applyRequestBody, withDetectionNumbers } from '../../store/camera-number.ts';

const stored = { camera_id: 'a1b2', camera_index: 0, camera_name: 'Old name', exposure: -7, use_this_camera: true };

test('T-REQ-60: the request config gets the number and the name of the current detection', () => {
    const cameras = [{ id: 'a1b2', index: 2, name: 'Logitech C922' }];
    assert.deepEqual(withDetectionNumbers({ a1b2: stored }, cameras), {
        a1b2: { ...stored, camera_index: 2, camera_name: 'Logitech C922' },
    });
    assert.equal(stored.camera_index, 0, 'the stored config does not change');
});

test('a camera that is not in the current detection keeps its number and name', () => {
    assert.deepEqual(withDetectionNumbers({ a1b2: stored }, [{ id: 'ffff', index: 2, name: 'Other' }]), { a1b2: stored });
});

test('the apply request body holds the numbers and the names of the current detection', () => {
    assert.deepEqual(applyRequestBody({ a1b2: stored }, [{ id: 'a1b2', index: 2, name: 'Logitech C922' }]), {
        camera_configs: { a1b2: { ...stored, camera_index: 2, camera_name: 'Logitech C922' } },
        retry_camera_ids: [],
    });
});

test('windows-capture.md 8.3 (ADR-Z7F3): only "Update Cameras" names failed cameras to open again', () => {
    assert.deepEqual(applyRequestBody({ a1b2: stored }, [], ['a1b2']).retry_camera_ids, ['a1b2']);
    const thunks = readFileSync(new URL('../../store/cameras-thunks.ts', import.meta.url), 'utf8');
    assert.match(thunks, /kind = 'settings', retry = \[\], notNowModels = \[\] \}/, 'an apply with no retry list restarts no camera');
    assert.match(thunks, /applyConfigs\(host, configs, getState\(\)\.cameras\.cameras, retry, false, notNowModels\)/);
    assert.match(thunks, /applyConfigs\(host, all, getState\(\)\.cameras\.cameras, \[\], true, notNowModels\)/, 'the close-all fall back makes a new group: no retry');
    // the one sender of a retry list is retryCameras: "Update Cameras" of the panel, Retry of a tile and the reopen after
    // an unplug (camera-reopen.ts, ADR-J3FH) call it [ADR-32PN]
    assert.match(thunks, /camerasConnectOrUpdate\(\{ configs, kind: 'update-cameras', retry, auto \}\)/);
    assert.match(thunks, /const retry = ids \?\? pendingCameraChanges\(/, 'with no ids: the ticked failed cameras');
    assert.equal((thunks.match(/camerasConnectOrUpdate\(\{[^)]*retry/g) ?? []).length, 1, 'no other apply of the thunks sends a retry list');
    const panel = readFileSync(new URL('../../camera-config-tree-view/CameraConfigSidebarPanel.tsx', import.meta.url), 'utf8');
    const tile = readFileSync(new URL('../../camera-views/CameraGridCell.tsx', import.meta.url), 'utf8');
    assert.match(panel, /dispatch\(retryCameras\(\)\)/);
    assert.match(tile, /dispatch\(retryCameras\(\[cameraId\]\)\)/);
    for (const source of [panel, tile]) assert.equal((source.match(/retry:/g) ?? []).length, 0, 'no apply of the panel or a tile sends a retry list');
});

test('the Auto choice goes on the wire as AUTO (the exposure search of the server, camera-requests.md 1.5); MANUAL is unchanged', () => {
    const cameras = [{ id: 'a', index: 0, name: 'A' }, { id: 'm', index: 1, name: 'M' }];
    const auto = { camera_id: 'a', camera_index: 0, camera_name: 'A', exposure_mode: 'AUTO', exposure: -7 };
    const manual = { camera_id: 'm', camera_index: 1, camera_name: 'M', exposure_mode: 'MANUAL', exposure: -6 };
    const body = applyRequestBody({ a: auto, m: manual }, cameras);
    assert.deepEqual(body.camera_configs.a, auto);
    assert.deepEqual(body.camera_configs.m, manual);
    assert.doesNotMatch(readFileSync(new URL('../../store/camera-number.ts', import.meta.url), 'utf8'), /RECOMMEND|shortcut:/);
});

test('the apply thunk sends the body of applyRequestBody', () => {
    const thunks = readFileSync(new URL('../../store/cameras-thunks.ts', import.meta.url), 'utf8');
    // certify.md 22.6: the body of applyRequestBody, with the "Not now" fields of the pop-up when it has models
    assert.match(thunks, /const request(: \w+)? = withNotNow\(applyRequestBody\(configs, cameras, retry\), notNowModels\);/);
    assert.match(thunks, /applyConfigs\(host, configs, getState\(\)\.cameras\.cameras, retry, false, notNowModels\)/);
    assert.match(thunks, /applyConfigs\(host, all, getState\(\)\.cameras\.cameras, \[\], true, notNowModels\)/, 'the fall back sends the detection numbers too');
    assert.match(thunks, /host\.server\.apply\(request\)/);
});
