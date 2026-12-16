// T-PRV-66: the state texts that the preview gives each tile (specs/preview-4b.md 5.4).
import assert from 'node:assert/strict';
import test from 'node:test';
import {previewStateTexts} from '../../camera-views/preview-state-texts.ts';

test('T-PRV-66 the state texts of the preview: no label for ready and adjusting; "Paused" while paused, except for a problem state, recording and adjusting (G46F, QT64)', async () => {
    const words = {paused: 'Paused', starting: 'Starting', waiting: 'Waiting', checking: 'Checking'};
    assert.deepEqual(previewStateTexts(false, words), {ready: '', starting: 'Starting', waiting: 'Waiting', checking: 'Checking', adjusting: ''});
    assert.deepEqual(previewStateTexts(true, words), {ready: 'Paused', starting: 'Paused', waiting: 'Paused', checking: 'Paused', adjusting: ''},
        'failed, too_slow, dead and recording keep the texts of the tile; the search box of the tile is the one text of adjusting');
    const {Tile} = await import('@skellycam/player');
    const {fakeCanvas} = await import('@skellycam/player/tests/unit/helpers.ts');
    const texts = (paused: boolean) => previewStateTexts(paused, words) as never;
    const drawn = async (state: 'ready' | 'too_slow' | 'recording' | 'adjusting', paused: boolean) => {
        const {canvas, calls} = fakeCanvas(640, 320);
        const tile = new Tile(canvas, {texts: texts(false)});
        await tile.update({jpeg: null, rotationCwDeg: 0, label: null, rateText: null, cameraState: state, mark: null});
        if (paused) tile.setOptions({texts: texts(true)});
        const last = calls.filter(c => c[0] === 'fillText').at(-1)?.[1][0] ?? null;
        const state_ = tile.overlay.state;
        tile.close();
        return [state_, last];
    };
    assert.deepEqual(await drawn('ready', false), ['', null], 'a ready camera: no box and no text');
    assert.deepEqual(await drawn('ready', true), ['Paused', 'Paused'], 'paused: "Paused" at the state place, drawn at once');
    assert.deepEqual(await drawn('too_slow', true), ['Too slow', 'Too slow'], 'a problem state wins over the pause');
    assert.deepEqual(await drawn('recording', true), ['Recording', 'Recording'], 'recording goes on while the display pauses');
    assert.deepEqual(await drawn('adjusting', false), ['', null], 'the search: no state text, the box of CameraGridCell shows');
    assert.deepEqual(await drawn('adjusting', true), ['', null], 'and no "Paused": the search goes on while the display pauses');
});
