// Run: node --experimental-strip-types --test packages/cameras/tests/unit/camera-reopen.test.ts
// T-REQ-218 to T-REQ-220: the reopen after an unplug (specs/camera-requests.md 1.8) [U Q1708] [ADR-J3FH].
import assert from 'node:assert/strict';
import test from 'node:test';
import { emptyReopen, keptAfterDetect, reopenAfterDetect, reopenAfterUserRetry, reopenStep, REOPEN_WAIT_MS } from '../../store/camera-reopen.ts';
import type { ReopenRow } from '../../store/camera-reopen.ts';
import { pendingAfterDetect } from '../../store/camera-updates.ts';

const row = (id: string, over: Partial<ReopenRow> = {}): ReopenRow => ({
    id, selected: true, inGroup: true, connectionStatus: 'error', deviceInfo: { vendorId: '046d', productId: '085c' }, ...over,
});
const up = (r: ReopenRow): ReopenRow => ({ ...r, connectionStatus: 'connected' });

/** The book after a detection that does not list `gone` at time 0, then one that lists it again at `back`. */
function returned(cam: ReopenRow, back = 0, listed: ReopenRow = cam) {
    let book = reopenAfterDetect(emptyReopen(), [cam], [], 0);
    book = reopenAfterDetect(book, [cam], [listed], back);
    return book;
}

test('T-REQ-218: a detection keeps each ticked camera of the group that it no longer lists, and closes none of them', () => {
    const dead = row('dead'), ready = row('ready', { connectionStatus: 'connected' });
    const unticked = row('off', { selected: false }), outside = row('out', { inGroup: false, connectionStatus: 'available' });
    const kept = keptAfterDetect([dead, ready, unticked, outside], new Set());
    assert.deepEqual(kept.map(cam => cam.id), ['dead', 'ready'], 'Q1708: the ticked cameras of the group stay');
    assert.deepEqual(pendingAfterDetect(kept, ['dead', 'ready', 'off']), ['off'], 'no close of a kept camera; the unticked one closes');
    assert.deepEqual(keptAfterDetect([dead], new Set(['dead'])), [], 'a listed camera is the row of the detection');
});

test('T-REQ-219: one reopen, 1 s after the detection that lists the camera again', () => {
    let book = returned(row('c'), 5000);
    let step = reopenStep(book, [row('c')], 5000 + REOPEN_WAIT_MS - 1, false);
    assert.deepEqual(step.send, [], 'not before 1 s');
    assert.equal(step.wakeIn, 1, 'a wake-up at the end of the wait');
    step = reopenStep(step.book, [row('c')], 5000 + REOPEN_WAIT_MS, false);
    assert.deepEqual(step.send, ['c'], 'Update Cameras for this camera');
    assert.equal(step.wakeIn, null);
    step = reopenStep(step.book, [row('c')], 9000, false);
    assert.deepEqual(step.send, [], 'one time');
    book = step.book;
    assert.ok(book);
});

test('T-REQ-219: the same device by camera_id, and vendor_id and product_id when both rows have them', () => {
    const cam = row('c');
    for (const other of [{ vendorId: '1532' }, { productId: '0843' }]) {
        const book = returned(cam, 0, row('c', { deviceInfo: { ...cam.deviceInfo, ...other } }));
        assert.deepEqual(reopenStep(book, [cam], REOPEN_WAIT_MS, false).send, [], `another device: ${JSON.stringify(other)}`);
    }
    const bare = row('c', { deviceInfo: {} });
    assert.deepEqual(reopenStep(returned(bare), [bare], REOPEN_WAIT_MS, false).send, ['c'], 'no serial and no ids: camera_id is enough');
});

test('T-REQ-220: a block (a recording) postpones the reopen; it goes one time when the block ends', () => {
    let step = reopenStep(returned(row('c')), [row('c')], REOPEN_WAIT_MS, true);
    assert.deepEqual(step.send, [], 'no reopen during a recording');
    step = reopenStep(step.book, [row('c')], 30_000, true);
    assert.deepEqual(step.send, []);
    step = reopenStep(step.book, [row('c')], 31_000, false);
    assert.deepEqual(step.send, ['c'], 'after the take');
    assert.deepEqual(reopenStep(step.book, [row('c')], 32_000, false).send, [], 'one time');
});

test('T-REQ-220: an untick, a stream of another client, and a new loss end a reopen that waits', () => {
    const book = returned(row('c'));
    for (const [what, rows] of [['untick', [row('c', { selected: false })]], ['stream', [up(row('c'))]], ['row gone', []]] as const) {
        const ended = reopenStep(book, [...rows], 500, false).book;
        assert.deepEqual(reopenStep(ended, [row('c')], REOPEN_WAIT_MS, false).send, [], what);
    }
    const lostAgain = reopenAfterDetect(book, [row('c')], [], 500);
    assert.deepEqual(reopenStep(lostAgain, [row('c')], REOPEN_WAIT_MS, false).send, [], 'not listed by the last detection');
});

/** An automatic reopen at 1 s, the camera streams at 3 s, is lost at `lostAt` and is listed again 1 s later. */
function afterAutoReopen(lostAt: number | null) {
    let step = reopenStep(returned(row('c')), [row('c')], REOPEN_WAIT_MS, false);
    assert.deepEqual(step.send, ['c']);
    let book = step.book;
    if (lostAt !== null) {
        book = reopenStep(book, [up(row('c'))], 3000, false).book;
        book = reopenStep(book, [row('c')], lostAt, false).book;
    } else {
        book = reopenStep(book, [row('c')], 3000, false).book;  // the reopen failed: it never streams
    }
    const at = (lostAt ?? 3000) + 1000;
    book = reopenAfterDetect(book, [row('c')], [], at);
    return reopenAfterDetect(book, [row('c')], [row('c')], at + 1);
}

test('T-REQ-220: after an automatic reopen, a loss within 60 s or a failed reopen stops the automatic reopen', () => {
    const send = (book: ReturnType<typeof afterAutoReopen>, at: number) => reopenStep(book, [row('c')], at, false).send;
    assert.deepEqual(send(afterAutoReopen(30_000), 40_000), [], 'lost 29 s after the reopen');
    assert.deepEqual(send(afterAutoReopen(null), 40_000), [], 'a reopen that never streamed');
    assert.deepEqual(send(afterAutoReopen(61_000), 70_000), ['c'], 'lost 60 s after the reopen');
});

test('T-REQ-220: a Retry of the user, or an untick and a tick, allows the automatic reopen again', () => {
    const retried = reopenAfterUserRetry(afterAutoReopen(30_000), ['c']);
    // the Retry itself ended the loss; the camera is lost and listed again later
    let book = reopenAfterDetect(retried, [row('c')], [], 50_000);
    book = reopenAfterDetect(book, [row('c')], [row('c')], 51_000);
    assert.deepEqual(reopenStep(book, [row('c')], 52_000, false).send, ['c'], 'after a Retry');

    book = reopenStep(afterAutoReopen(30_000), [row('c', { selected: false })], 32_000, false).book;
    book = reopenStep(book, [row('c')], 33_000, false).book;
    book = reopenAfterDetect(book, [row('c')], [], 50_000);
    book = reopenAfterDetect(book, [row('c')], [row('c')], 51_000);
    assert.deepEqual(reopenStep(book, [row('c')], 52_000, false).send, ['c'], 'after an untick and a tick');
});
