// Run: node --experimental-strip-types --test src/store/slices/connection/tests/unit/certification.test.ts
// T-CERT-351 (specs/certify.md 22.4 item 2): the connection slice keeps `certification` only from the current snapshot.
import assert from 'node:assert/strict';
import test from 'node:test';
import { certificationAfter } from '../../certification.ts';

const running = { run: { level: 'quick', state: 'running', done: 1, total: 3 }, start_required: false };
const ended = { run: null, start_required: false };

test('T-CERT-351: a snapshot with `certification` gives its value', () => {
    assert.deepEqual(certificationAfter({ camera_groups: {}, certification: running }), running);
});

test('T-CERT-351: a new snapshot replaces the value; nothing of the old one stays', () => {
    certificationAfter({ camera_groups: {}, certification: running });
    assert.deepEqual(certificationAfter({ camera_groups: {}, certification: ended }), ended);
});

test('T-CERT-351: a snapshot with no field, or with null, gives null', () => {
    assert.equal(certificationAfter({ camera_groups: {} }), null);
    assert.equal(certificationAfter({ camera_groups: {}, certification: null }), null);
});

test('T-CERT-351: a disconnect (no snapshot) gives null', () => {
    assert.equal(certificationAfter(null), null);
});
