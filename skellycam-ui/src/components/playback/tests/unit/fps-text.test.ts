// T-LEG-81 (specs/player-legacy.md 6.4 "Rec: fps", ADR-H6MG Q1057, Q1058): the fps text of an old recording, in
// "Rec: fps" and in the list of recordings, has at most 2 decimals and no trailing zero.
// Run: node --experimental-strip-types --test src/components/playback/tests/unit/fps-text.test.ts
import assert from 'node:assert/strict';
import test from 'node:test';
import { fpsText } from '../../fps-text.ts';

test('T-LEG-81 the rates of an old recording: at most 2 decimals, no trailing zero', () => {
    assert.equal(fpsText(29.97002997), '29.97 fps');   // a time map
    assert.equal(fpsText(30.5), '30.5 fps');           // header rates of T-LEG-04
    assert.equal(fpsText(29.97), '29.97 fps');
    assert.equal(fpsText(25), '25 fps');
    assert.equal(fpsText(59.94005994), '59.94 fps');
    assert.equal(fpsText(29.973812), '29.97 fps');     // (frames - 1) / duration of read_recording_statistics
    assert.equal(fpsText(30), '30 fps');
});
