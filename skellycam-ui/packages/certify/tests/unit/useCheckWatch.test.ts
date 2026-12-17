import assert from 'node:assert/strict';
import {test} from 'node:test';
import {CheckWatch, HUNG_AFTER_MS, runKey} from '@/certify-app/useCheckWatch';

const watched = () => {
    let changes = 0;
    const watch = new CheckWatch(() => { changes += 1; });
    return {watch, changes: () => changes};
};

test('a check with no progress for 180 s is hung, and the next progress clears it', t => {
    t.mock.timers.enable({apis: ['setTimeout']});
    const {watch, changes} = watched();
    watch.observe('done 1', true);
    t.mock.timers.tick(HUNG_AFTER_MS - 1);
    assert.equal(watch.alarm(), null);
    t.mock.timers.tick(1);
    assert.equal(watch.alarm(), 'hung');
    assert.equal(changes(), 1, 'the hung state asks for a new render');
    watch.observe('done 1', true);  // the same run again is not progress
    assert.equal(watch.alarm(), 'hung');
    watch.observe('done 2', true);
    assert.equal(watch.alarm(), null);
    assert.equal(changes(), 2);
    t.mock.timers.tick(HUNG_AFTER_MS - 1);
    assert.equal(watch.alarm(), null, 'progress starts the 180 s again');
    t.mock.timers.tick(1);
    assert.equal(watch.alarm(), 'hung');
    watch.observe(null, true);
    assert.equal(watch.alarm(), null, 'a check that ended is not hung');
    t.mock.timers.tick(HUNG_AFTER_MS * 2);
    assert.equal(watch.alarm(), null);
});

test('a lost connection during a check is "server stopped" until a connection comes back', t => {
    t.mock.timers.enable({apis: ['setTimeout']});
    const {watch} = watched();
    watch.observe('done 1', true);
    watch.observe('done 1', false);  // wsConnectionChanged(false), then serverDisconnected clears the state
    watch.observe(null, false);
    assert.equal(watch.alarm(), 'server-stopped');
    t.mock.timers.tick(HUNG_AFTER_MS);
    assert.equal(watch.alarm(), 'server-stopped', 'no hung state without a connection');
    watch.observe(null, true);
    assert.equal(watch.alarm(), null, 'a new connection clears it');
    watch.observe('done 1', true);
    watch.observe(null, false);  // the two actions in one render
    assert.equal(watch.alarm(), 'server-stopped');
    watch.observe('done 3', true);  // the server comes back with the check still running
    assert.equal(watch.alarm(), null);
});

test('a lost connection with no running check, and the first start, show nothing', t => {
    t.mock.timers.enable({apis: ['setTimeout']});
    const {watch} = watched();
    watch.observe(null, false);
    assert.equal(watch.alarm(), null);
    watch.observe(null, true);
    watch.observe(null, false);
    assert.equal(watch.alarm(), null);
});

test('a stop and a new observation (a remount) start the 180 s again', t => {
    t.mock.timers.enable({apis: ['setTimeout']});
    const {watch} = watched();
    watch.observe('done 1', true);
    t.mock.timers.tick(HUNG_AFTER_MS);
    watch.stop();
    watch.observe('done 1', true);
    assert.equal(watch.alarm(), null);
    t.mock.timers.tick(HUNG_AFTER_MS);
    assert.equal(watch.alarm(), 'hung');
});

test('a heartbeat with no progress starts the 180 s again; no heartbeat and no progress for 180 s is hung (ADR-X57J)', t => {
    t.mock.timers.enable({apis: ['setTimeout']});
    const {watch} = watched();
    const run = (heartbeat: number) => runKey({level: 'full', items: [], state: 'running', done: 4, total: 9, heartbeat});
    watch.observe(run(0), true);
    for (let beat = 1; beat <= 20; beat += 1) {  // 10 minutes of one silent check: a beat each 30 s
        t.mock.timers.tick(30_000);
        watch.observe(run(beat), true);
        assert.equal(watch.alarm(), null);
    }
    t.mock.timers.tick(HUNG_AFTER_MS - 1);
    assert.equal(watch.alarm(), null);
    t.mock.timers.tick(1);
    assert.equal(watch.alarm(), 'hung', 'the beats stopped');
    watch.observe(run(21), true);
    assert.equal(watch.alarm(), null, 'a new beat clears it');
});
