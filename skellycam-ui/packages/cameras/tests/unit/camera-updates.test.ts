// Run: node --experimental-strip-types --test packages/cameras/tests/unit/camera-updates.test.ts
import assert from 'node:assert/strict';
import test from 'node:test';
import { closeAllAndConnect, loadingEnded, loadingStarted, missingFromGroup, pendingCameraChanges, updateRequestConfigs } from '../../store/camera-updates.ts';

const cam = (id: string, over: object) => ({
    id, selected: true, inGroup: true, connectionStatus: 'connected', deviceInfo: {}, ...over,
});

test('each kind of difference, and none for an open unchanged camera', () => {
    assert.deepEqual(pendingCameraChanges([
        cam('open', {}),
        cam('fail', { connectionStatus: 'error', failure: 'open: device busy' }),
        cam('dead', { connectionStatus: 'error', failure: 'dead' }),
        cam('unticked', { selected: false }),
        cam('new', { inGroup: false, connectionStatus: 'available' }),
        cam('virt', { inGroup: false, connectionStatus: 'available', deviceInfo: { virtual: true } }),
        cam('idle', { selected: false, inGroup: false, connectionStatus: 'available' }),
        cam('failoff', { selected: false, connectionStatus: 'error', failure: 'dead' }),
    ]), { retry: ['fail', 'dead'], close: ['unticked', 'failoff'], add: ['new'], renumber: [] });
});

test('T1: a too_slow camera is not a failure: no retry, no remove and re-add (ruling 2)', () => {
    const changes = pendingCameraChanges([cam('slow', { connectionStatus: 'connected', state: 'too_slow' })]);
    assert.deepEqual(changes, { retry: [], close: [], add: [], renumber: [] });
});

test('T1: inGroup undefined (no server state yet) adds the ticked camera; an unticked virtual camera is never sent', () => {
    const changes = pendingCameraChanges([
        cam('fresh', { inGroup: undefined, connectionStatus: 'available' }),
        cam('virt', { selected: false, inGroup: undefined, connectionStatus: 'available', deviceInfo: { virtual: true } }),
    ]);
    assert.deepEqual(changes, { retry: [], close: [], add: ['fresh'], renumber: [] });
});

test('review item 4: a camera of the server group with no row (unplugged, then detected again) is closed', () => {
    const changes = pendingCameraChanges([cam('open', {})], ['open', 'gone']);
    assert.deepEqual(changes.close, ['gone']);
});

test('an open camera whose applied number or name differs from the detection is sent again (camera-requests.md 8.1)', () => {
    const applied = (camera_index: number, camera_name: string) => ({ actualConfig: { camera_index, camera_name } });
    const changes = pendingCameraChanges([
        cam('same', { index: 0, name: 'A', ...applied(0, 'A') }),
        cam('number', { index: 2, name: 'B', ...applied(1, 'B') }),
        cam('name', { index: 3, name: 'C new', ...applied(3, 'C') }),
        cam('unticked', { selected: false, index: 4, name: 'D', ...applied(9, 'D') }),
        cam('out', { inGroup: false, connectionStatus: 'available', index: 5, name: 'E', ...applied(9, 'E') }),
        cam('fail', { connectionStatus: 'error', failure: 'dead', index: 6, name: 'F', ...applied(9, 'F') }),
    ]);
    assert.deepEqual(changes.renumber, ['number', 'name']);
    assert.deepEqual(changes.retry, ['fail'], 'a failed camera is sent once, as a retry');
});

test('T5: the request of "Update Cameras": closes with use_this_camera false, the others with true, an orphan from the group config', () => {
    const config = (id: string, exposure: number) => ({ camera_id: id, use_this_camera: true, exposure });
    const cameras = [
        { id: 'a', desiredConfig: config('a', -7) },
        { id: 'b', desiredConfig: config('b', -6) },
        { id: 'c', desiredConfig: config('c', -5) },
        { id: 'd', desiredConfig: config('d', -4) },
        { id: 'quiet', desiredConfig: config('quiet', -3) },
    ];
    const body = updateRequestConfigs(cameras, { close: ['a', 'gone'], retry: ['b'], add: ['c'], renumber: ['d'] }, { gone: config('gone', -9) });
    assert.deepEqual(body, {
        a: { camera_id: 'a', use_this_camera: false, exposure: -7 },
        gone: { camera_id: 'gone', use_this_camera: false, exposure: -9 },
        b: { camera_id: 'b', use_this_camera: true, exposure: -6 },
        c: { camera_id: 'c', use_this_camera: true, exposure: -5 },
        d: { camera_id: 'd', use_this_camera: true, exposure: -4 },
    });
});

test('T5: the fall back (close all, then connect the selected) runs only when a camera sent to open is not in the response', () => {
    const sent = { a: { use_this_camera: true }, b: { use_this_camera: false }, c: { use_this_camera: true } };
    assert.deepEqual(missingFromGroup(sent, { a: {}, c: {} }), []);
    assert.deepEqual(missingFromGroup(sent, { a: {} }), ['c']);
    assert.deepEqual(missingFromGroup({ b: { use_this_camera: false } }, {}), [], 'a close-only request (untick all) needs no fall back');
});

test('the close-all fall back runs only for a call meant to add cameras: "Update Cameras" and Connect with no group', () => {
    const sent = { a: { use_this_camera: true }, n: { use_this_camera: true } };
    const leftOut = { a: {} };   // the server left out the new camera n
    const allIn = { a: {}, n: {} };
    assert.equal(closeAllAndConnect('update-cameras', sent, leftOut), true);
    assert.equal(closeAllAndConnect('connect', sent, leftOut), true);
    assert.equal(closeAllAndConnect('settings', sent, leftOut), false, 'a settings apply stays a live change');
    for (const kind of ['update-cameras', 'connect', 'settings'] as const) {
        assert.equal(closeAllAndConnect(kind, sent, allIn), false, kind);
    }
});

test('T-REQ-95: a camera of the group whose desired rate differs from the rate of the group is sent again (camera-requests.md 2.8)', () => {
    const rated = (framerate: number) => ({ desiredConfig: { framerate } });
    const group = { slow: { framerate: 60 }, same: { framerate: 29.97 } };
    const changes = pendingCameraChanges([
        cam('slow', rated(30)),
        cam('same', rated(30)),
        cam('new', { inGroup: false, connectionStatus: 'available', ...rated(30) }),
    ], Object.keys(group), group);
    assert.deepEqual(changes, { retry: [], close: [], add: ['new'], renumber: ['slow'] });
});

// ---------- Selection while cameras are open (camera-requests.md 1.8; must 1, Q1052 to Q1055, Q1061 of ADR-H6MG) ----------

const cfg = (id: string, over: object = {}) => ({ camera_id: id, use_this_camera: true, framerate: 30, exposure: -7, ...over });
const row = (id: string, over: object = {}) => ({
    id, selected: true, inGroup: true, connectionStatus: 'connected', deviceInfo: {}, index: 0, name: id,
    actualConfig: { camera_index: 0, camera_name: id }, desiredConfig: cfg(id), ...over,
});

test('T-REQ-110: selectionRequest sends only the pending changes, as opens and closes', async () => {
    const { selectionRequest } = await import('../../store/camera-updates.ts');
    const group = { a: cfg('a', { exposure: -9 }), b: cfg('b', { exposure: -8 }) };
    const cameras = [
        row('a'), row('b'),
        row('new', { inGroup: false, connectionStatus: 'available', desiredConfig: cfg('new', { exposure: -6 }) }),
    ];
    assert.equal(selectionRequest(cameras, {}, ['new'], false), null, 'no group: a tick only changes the list');
    assert.equal(selectionRequest(cameras, group, ['new'], true), null, 'blocked: an apply runs, or a recording');
    assert.deepEqual(selectionRequest(cameras, group, ['new'], false), { new: cfg('new', { exposure: -6 }) });
    const unticked = [row('a'), row('b', { selected: false }), cameras[2]];
    assert.deepEqual(selectionRequest(unticked, group, ['b'], false), { b: cfg('b', { exposure: -8, use_this_camera: false }) });
    const backAgain = [row('a'), row('b'), row('new', { selected: false, inGroup: false, connectionStatus: 'available' })];
    assert.equal(selectionRequest(backAgain, group, ['new'], false), null, 'a tick then an untick of a camera not in the group');
    const virtual = [row('a'), row('v', { inGroup: false, connectionStatus: 'available', deviceInfo: { virtual: true } })];
    assert.equal(selectionRequest(virtual, group, ['v'], false), null);
    const failed = [row('a', { connectionStatus: 'error', failure: 'streaming: device removed' }), row('b')];
    assert.equal(selectionRequest(failed, group, ['a'], false), null, 'a tick never retries a failed camera');
    const renumbered = [row('a', { index: 3 }), row('b')];
    assert.deepEqual(selectionRequest(renumbered, group, ['a'], false), { a: cfg('a', { exposure: -9 }) },
        'the applied config; the number of the detection goes in with applyRequestBody (8.1)');
    assert.deepEqual(selectionRequest([row('a')], group, ['b'], false), { b: cfg('b', { exposure: -8, use_this_camera: false }) },
        'an ID of the group with no row is closed');
    assert.equal(selectionRequest(cameras, group, ['a'], false), null, 'no change for a pending open camera');
});

test('T-REQ-110 (Q1053): a tick of a camera at 30 fps while the group runs at 60 sends each camera of the group at 30', async () => {
    const { selectionRequest } = await import('../../store/camera-updates.ts');
    const group = { a: cfg('a', { framerate: 60, exposure: -9 }), b: cfg('b', { framerate: 60, exposure: -8 }) };
    const cameras = [
        row('a', { desiredConfig: cfg('a', { exposure: -5 }) }), row('b'),
        row('slow', { inGroup: false, connectionStatus: 'available' }),
    ];
    assert.deepEqual(selectionRequest(cameras, group, ['slow'], false), {
        slow: cfg('slow'),
        a: cfg('a', { exposure: -9 }),
        b: cfg('b', { exposure: -8 }),
    }, 'the applied configs at 30 fps: an edit that the user did not apply does not go');
});

test('T-REQ-111: the tick of a camera after a detection, the changes sent at once, and a 409 that waits', async () => {
    const { selectedAfterDetect, pendingAfterDetect, pendingAfterReject } = await import('../../store/camera-updates.ts');
    assert.equal(selectedAfterDetect({ virtual: false, savedSelected: true, inGroup: false }, false), true, 'no group: as before');
    assert.equal(selectedAfterDetect({ virtual: false, inGroup: false }, false), true);
    assert.equal(selectedAfterDetect({ virtual: false, savedSelected: true, inGroup: false }, true), false, 'Q1061: unticked');
    assert.equal(selectedAfterDetect({ virtual: false, existingSelected: false, inGroup: true }, true), false, 'the tick of the list stays');
    assert.equal(selectedAfterDetect({ virtual: true, existingSelected: true, inGroup: false }, false), false);
    assert.equal(selectedAfterDetect({ virtual: false, inGroup: true }, true), true, 'a camera of the group');
    const cameras = [row('a', { index: 2 }), row('b'), row('c', { inGroup: false, connectionStatus: 'available', index: 5 })];
    assert.deepEqual(pendingAfterDetect(cameras, ['a', 'b', 'gone']), ['a', 'gone']);
    assert.deepEqual(pendingAfterDetect(cameras, []), [], 'no group: nothing to send');
    assert.deepEqual(pendingAfterReject(['c'], ['a', 'b'], '409'), ['c', 'a', 'b']);
    assert.deepEqual(pendingAfterReject(['c'], ['a', 'b'], '422'), ['c']);
    assert.deepEqual(pendingAfterReject([], ['a'], undefined), []);
});

test('T-REQ-112: the row texts "Opening…" and "Closing…"', async () => {
    const { selectionRowKey } = await import('../../store/camera-updates.ts');
    const at = (over: object) => ({ id: 'x', selected: true, inGroup: true, connectionStatus: 'available', state: undefined, ...over });
    assert.equal(selectionRowKey(at({ state: 'starting' }), true, false), 'cameraOpening');
    assert.equal(selectionRowKey(at({ state: 'waiting' }), true, false), 'cameraOpening');
    assert.equal(selectionRowKey(at({ inGroup: false }), true, true), 'cameraOpening');
    assert.equal(selectionRowKey(at({ inGroup: false }), true, false), null);
    assert.equal(selectionRowKey(at({ connectionStatus: 'error', state: 'failed' }), true, true), null);
    assert.equal(selectionRowKey(at({ selected: false, connectionStatus: 'connected', state: 'ready' }), true, true), 'cameraClosing');
    assert.equal(selectionRowKey(at({ selected: false, connectionStatus: 'connected', state: 'ready' }), true, false), null);
    assert.equal(selectionRowKey(at({ state: 'starting' }), false, true), null);
    const { readFileSync } = await import('node:fs');
    const en = JSON.parse(readFileSync(new URL('../../../../src/i18n/locales/en-english.json', import.meta.url), 'utf8'));
    assert.equal(en.cameraOpening, 'Opening…');
    assert.equal(en.cameraClosing, 'Closing…');
});

test('T-REQ-110: the close-all fall back also runs for a tick that the server left out (no spare place, Q1055)', () => {
    assert.equal(closeAllAndConnect('select' as never, { n: { use_this_camera: true } }, {}), true);
    assert.equal(closeAllAndConnect('select' as never, { n: { use_this_camera: true } }, { n: {} }), false);
});

test('T-REQ-117: the last answer of an apply request decides the membership until a live state agrees; Q1053 with a failed camera', async () => {
    const { selectionRequest } = await import('../../store/camera-updates.ts');
    const group = { a: cfg('a', { exposure: -9 }), b: cfg('b', { exposure: -8 }) };
    // B: the user unticked b, the close was answered, the live state still holds b; the user ticked b again
    assert.deepEqual(selectionRequest([row('a'), row('b')], group, ['b'], false, { b: false }),
        { b: cfg('b') }, 'an open with the desired config');
    // A: the user ticked n, the open was answered, the live state lacks n; the user unticked n again
    const unticked = [row('a'), row('b'), row('n', { selected: false, inGroup: false, connectionStatus: 'available' })];
    assert.deepEqual(selectionRequest(unticked, group, ['n'], false, { n: true }), { n: cfg('n', { use_this_camera: false }) });
    // Q1053: the group at 60 holds a failed camera; it goes at 30 too (the server leaves it closed)
    const at60 = { a: cfg('a', { framerate: 60 }), d: cfg('d', { framerate: 60, exposure: -6 }) };
    const cameras = [row('a'), row('d', { connectionStatus: 'error', failure: 'streaming: device removed' }),
        row('slow', { inGroup: false, connectionStatus: 'available' })];
    assert.deepEqual(selectionRequest(cameras, at60, ['slow'], false), {
        slow: cfg('slow'), a: cfg('a'), d: cfg('d', { exposure: -6 }),
    });
});

test('T-REQ-120: the reopen of all cameras (no spare place) sends each selected camera; the failed ones go to the warning line', async () => {
    const { reopenConfigs } = await import('../../store/camera-updates.ts');
    const selected = { a: cfg('a'), f: cfg('f'), d: cfg('d') };
    const cameras = [row('a'), row('f', { connectionStatus: 'error', state: 'failed' }), row('d', { connectionStatus: 'error', state: 'dead' })];
    assert.deepEqual(reopenConfigs(selected, cameras), { configs: selected, failedIds: ['f', 'd'] });
});


test('T-REQ-122: a failed camera that is not in the group is never opened by a tick', async () => {
    const { selectionRequest } = await import('../../store/camera-updates.ts');
    const group = { a: cfg('a') };
    const left = row('d', { inGroup: false, connectionStatus: 'error', failure: 'streaming: device removed' });
    assert.equal(selectionRequest([row('a'), left], group, ['d'], false), null);
});

test('T-REQ-125: the ticks of the current list stay over the ticks of a detection that started before them', async () => {
    const { keepTicks } = await import('../../store/camera-updates.ts');
    const detected = [row('a'), row('b', { selected: false, desiredConfig: cfg('b', { use_this_camera: false }) }), row('n')];
    const current = [row('a', { selected: false }), row('b')];
    const kept = keepTicks(detected, current);
    assert.deepEqual(kept.map(cam => [cam.id, cam.selected, cam.desiredConfig.use_this_camera]),
        [['a', false, false], ['b', true, true], ['n', true, true]]);
});

test('T-REQ-140: a rescan runs while the live state shows a change since the last detection, once for each UI', async () => {
    const { autoRescanDue } = await import('../../store/camera-updates.ts');
    assert.equal(autoRescanDue(null, null, null, false), false, 'no live state yet');
    assert.equal(autoRescanDue(2, 2, null, false), false, 'no change since the last detection (also of another UI)');
    assert.equal(autoRescanDue(3, 2, null, false), true, 'a change, also in the first live state of a connection');
    assert.equal(autoRescanDue(3, 2, 3, false), false, 'this UI already rescanned for 3');
    assert.equal(autoRescanDue(3, 2, null, true), false, 'a detection, an apply or a recording runs: it waits (Q1062)');
    assert.equal(autoRescanDue(3, null, null, false), true, 'no detection yet on this server');
    assert.equal(autoRescanDue(null, 2, null, false), false, 'an older server with no count');
});

test('T-REQ-141: a rescan while cameras are open opens nothing: the new camera unticked, no open of a failed camera', async () => {
    const { selectedAfterDetect, pendingAfterDetect, selectionRequest } = await import('../../store/camera-updates.ts');
    const fresh = selectedAfterDetect({ virtual: false, savedSelected: true, inGroup: false }, true);
    assert.equal(fresh, false, 'Q1061: a new camera is listed unticked while cameras are open');
    const group = { a: cfg('a'), f: cfg('f') };
    const cameras = [
        row('a', { index: 1 }),
        row('f', { index: 2, connectionStatus: 'error', failure: 'streaming: device removed' }),
        row('n', { selected: fresh, inGroup: false, connectionStatus: 'available', index: 0 }),
    ];
    const pending = pendingAfterDetect(cameras, ['a', 'f']);
    const request = selectionRequest(cameras, group, pending, false);
    assert.deepEqual(Object.keys(request ?? {}), ['a'], 'only the ready camera, as a live change (Q1078: not the failed one)');
    assert.equal(request?.a.camera_id, 'a');
    assert.ok(Object.values(request ?? {}).every(config => config.use_this_camera), 'no close of a camera that is still found');
    assert.ok(!('n' in (request ?? {})), 'the new camera does not open');
});

test('T-REQ-149: the row note of a hung camera, and no default tick for a row whose modes were not read', async () => {
    const { deviceRowNote, selectedAfterDetect } = await import('../../store/camera-updates.ts');
    assert.equal(deviceRowNote({ hung: true, needsDetect: true }), 'cameraHung', 'Q1159: a Detect does not read it');
    assert.equal(deviceRowNote({ hung: true }), 'cameraHung');
    assert.equal(deviceRowNote({ needsDetect: true }), 'modesNotRead');
    assert.equal(deviceRowNote({}), null);
    const camera = { virtual: false, inGroup: false };
    assert.equal(selectedAfterDetect({ ...camera, needsDetect: true }, false), false, 'K9S3 8: no default tick');
    assert.equal(selectedAfterDetect({ ...camera, needsDetect: true, savedSelected: true }, false), false, 'no stored tick');
    assert.equal(selectedAfterDetect({ ...camera, needsDetect: true, existingSelected: true }, false), true, 'the tick of the list');
    assert.equal(selectedAfterDetect({ ...camera, hung: true, existingSelected: true }, false), false, 'a hung camera never');
    assert.equal(selectedAfterDetect(camera, false), true, 'as before');
});

test('T-REQ-152: only a Detect that the user started says so; each other detection holds each held camera', async () => {
    const { detectQuery, AUTO_DETECT, USER_DETECT } = await import('../../store/camera-updates.ts');
    assert.equal(detectQuery(AUTO_DETECT), '', 'the effect of an empty list: the automatic default (7.6 item 17)');
    assert.equal(detectQuery({}), '', 'a request with no flag is automatic');
    assert.equal(detectQuery(USER_DETECT), '?user_act=true', 'the Detect button and the menu');
    assert.equal(detectQuery({ newOnly: true }), '?new_only=true', 'the rescan');
});

test('T-REQ-155: the cameras of the warning ring_not_closed of an apply answer go to the warning line', async () => {
    const { ringNotClosedIds } = await import('../../store/camera-updates.ts');
    assert.equal(ringNotClosedIds(undefined), null, 'an answer with no warnings list (an older server)');
    assert.equal(ringNotClosedIds([{ kind: 'camera_not_retried', camera_ids: ['a'] }]), null);
    assert.deepEqual(ringNotClosedIds([
        { kind: 'cameras_left_out', camera_ids: ['c'] },
        { kind: 'ring_not_closed', camera_ids: ['b'] },
        { kind: 'ring_not_closed', camera_ids: ['a', 'b'] },
    ]), ['b', 'a']);
});

test('loading after a lost server: a request that ends late does not end the lock of the next request (1.8a)', () => {
    let ids = loadingStarted([], 'old');
    ids = [];  // serverDisconnected clears the list
    ids = loadingStarted(ids, 'new');  // the next request, after the reconnect
    ids = loadingEnded(ids, 'old');  // the old request ends late: a counter went to 0 here and unlocked the box early
    assert.deepEqual(ids, ['new']);
    assert.deepEqual(loadingEnded(ids, 'new'), []);
    assert.deepEqual(loadingEnded([], 'old'), [], 'an unknown end changes nothing, no count below zero');
});
