// T-PRV-63: the face of the overlay text of the tile (specs/player.md 8.4): the UI face of the app (--font-sans), with
// the generic sans-serif after it, with tabular digits; the tile draws again when the face has loaded, and a closed
// tile does not.
import assert from 'node:assert/strict';
import test from 'node:test';
import {fakeCanvas, product} from './helpers.ts';

const FONT = '500 12px "Inter Variable", sans-serif';   // devicePixelRatio 1 in node

test('T-PRV-63 the overlay text uses the UI face of the app with tabular digits; the tile draws again when the face has loaded', async () => {
    const {Tile} = await product<typeof import('../../index.ts')>('index.ts');
    const g = globalThis as {document?: unknown};
    const before = g.document;
    const asked: string[] = [];
    const loads: (() => void)[] = [];
    g.document = {fonts: {load: (f: string) => (asked.push(f), new Promise<void>(r => loads.push(r)))}};
    try {
        const {canvas, calls} = fakeCanvas();
        const tile = new Tile(canvas);
        await tile.update({jpeg: null, rotationCwDeg: 0, label: null, rateText: null, cameraState: 'ready', mark: null});
        assert.equal(canvas.getContext('2d')!.font, FONT, 'the canvas text uses the face of --font-sans');
        assert.equal(canvas.style.fontVariantNumeric, 'tabular-nums', 'the digits of the canvas text are tabular');
        assert.deepEqual(asked, [FONT], 'the tile asks for the face once');
        const draws = () => calls.filter(c => c[0] === 'fillText' && c[1][0] === 'Ready').length;
        const n = draws();
        loads[0]();
        await new Promise(r => setTimeout(r, 0));
        assert.equal(draws(), n + 1, 'one draw more when the face has loaded');

        const closed = fakeCanvas();
        new Tile(closed.canvas).close();
        const m = closed.calls.length;
        loads[1]();
        await new Promise(r => setTimeout(r, 0));
        assert.equal(closed.calls.length, m, 'a closed tile does not draw');
        tile.close();
    } finally {
        g.document = before;
    }
});
