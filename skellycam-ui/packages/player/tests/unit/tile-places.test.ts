// T-PRV-58: the places of the overlay parts of the tile (specs/player.md 8.4, specs/preview-4b.md 5.4): each text clear
// of the buttons of a preview tile, also when they do not show (the X and the settings button: 28 px at 4 px from the
// top corners), and at least 4 px from each edge (the requests of the owner of 2026-12-08); the rate text in the
// bottom right corner with only the edge inset (the resize handle is not a button), above the time part when it shows. The fake canvas records the
// draw calls; no canvas is read back.
import assert from 'node:assert/strict';
import test from 'node:test';
import {fakeCanvas, product} from './helpers.ts';

const W = 640, H = 320, LINE = 20, PAD = 4;   // FONT_PX 12 + 2 PAD; devicePixelRatio 1 in node
const CHAR = 7;   // fakeCanvas: measureText gives 7 px for each character
const TOP = 4 + (28 - LINE) / 2;   // 8: the top line is centred on the 28 px buttons at 4 px
const SIDE = 4 + 28 + 4;           // 36: the top texts start and end beside the buttons
const BOTTOM = H - 4 - LINE;       // the bottom line is 4 px from the bottom edge
const RIGHT = W - 4;               // the bottom right texts: only the edge inset

/** The [x, y] of the fillText call of `text`. */
function at(calls: [string, unknown[]][], text: string): [number, number] {
    const call = calls.filter(c => c[0] === 'fillText' && c[1][0] === text).at(-1);
    assert.ok(call, `the tile draws "${text}"`);
    return [call[1][1] as number, call[1][2] as number];
}

/** The text x of a box whose right edge is `right`. */
const endsAt = (right: number, text: string) => right - (text.length * CHAR + 2 * PAD) + PAD;

test('T-PRV-58 each part is clear of the buttons and 4 px from the edges; the rate text is at the bottom right', async () => {
    const {Tile} = await product<typeof import('../../index.ts')>('index.ts');
    const {canvas, calls} = fakeCanvas(W, H);
    const tile = new Tile(canvas);
    const label = {frame: 12, frameDigits: 6, camera: 'Camera 1 · USB Camera', timeNs: null, nominalFps: 0};
    await tile.update({jpeg: null, rotationCwDeg: 0, label, rateText: '30.0 fps', cameraState: 'checking', mark: null});
    const rate = '30.0 fps';
    assert.deepEqual(at(calls, rate), [endsAt(RIGHT, rate), BOTTOM + LINE / 2], 'the rate text ends 4 px from the right edge, on the bottom line');
    assert.deepEqual(at(calls, label.camera), [4 + PAD, BOTTOM + LINE / 2], 'the camera part is 4 px from the left and the bottom edges');
    assert.deepEqual(at(calls, 'Checking'), [SIDE + PAD, TOP + LINE / 2], 'the state box starts right of the X, on the top line');
    assert.deepEqual(at(calls, 'F000012'), [endsAt(W - SIDE, 'F000012'), TOP + LINE / 2], 'the frame box ends left of the settings button');
    tile.close();
});

test('T-PRV-58 with a time part, the rate text is one line above it, at the right', async () => {
    const {Tile} = await product<typeof import('../../index.ts')>('index.ts');
    const {canvas, calls} = fakeCanvas(W, H);
    const tile = new Tile(canvas, {timeFormat: 'seconds'});
    const label = {frame: 12, frameDigits: 6, camera: 'Camera 1 · USB Camera', timeNs: 1_234_000_000, nominalFps: 30};
    await tile.update({jpeg: null, rotationCwDeg: 0, label, rateText: '29.9 fps', cameraState: null, mark: null});
    const time = '1.234s';
    assert.deepEqual(at(calls, time), [endsAt(RIGHT, time), BOTTOM + LINE / 2], 'the time part keeps the bottom right');
    assert.deepEqual(at(calls, '29.9 fps'), [endsAt(RIGHT, '29.9 fps'), BOTTOM - LINE / 2], 'the rate text is above the time part');
    tile.close();
});
