// Component tests of the tile in a bare page (no host code, no reader): T-PLAY-40 to T-PLAY-45
// (specs/player.md section 8). Real ImageDecoder and canvas in Electron 45.3.4.
import {expect} from '@playwright/test';
import {barcodeBits, barcodeJpeg, BARCODE_Y, CELL, insertDht, ONE, QUADRANTS, ycbcrToRgb, ZERO} from '../fixtures/jpeg.ts';
import type {JpegOptions} from '../fixtures/jpeg.ts';
import {near} from '../fixtures/barcode.ts';
import type {Rgb} from '../fixtures/barcode.ts';
import {planOf} from '../fixtures/takes.ts';
import {harnessTest, wire} from './harness.ts';
import type {Harness} from './harness.ts';

const test = harnessTest('harness');

const label = {frame: 7, frameDigits: 3, camera: 'a1b2c3', timeNs: 33_400_000, nominalFps: 30};

async function assertImage(h: Harness, id: string, camera: number, position: number) {
    const r = await h.page.evaluate(i => window.harness.readTile(i), id);
    expect(r.camera, 'barcode camera').toBe(camera);
    expect(r.position, 'barcode position').toBe(position);
    r.quadrants.forEach((q: Rgb, i: number) => expect(near(q, ycbcrToRgb(QUADRANTS[i])), `quadrant ${i}: ${q}`).toBe(true));
}

async function assertBlockColours(h: Harness, id: string, camera: number, position: number) {
    const bits = barcodeBits(camera, position);
    for (const [i, bit] of bits.entries()) {
        const px = await h.page.evaluate(([tid, x, y]) => window.harness.imagePixel(tid as string, x as number, y as number), [id, i * CELL + CELL / 2, BARCODE_Y + CELL / 2]);
        expect(near(px, ycbcrToRgb(bit ? ONE : ZERO)), `cell ${i}: ${px}`).toBe(true);
    }
}

test('T-PLAY-40 a bare page with only Tile: one barcode JPEG', async ({harness: h}) => {
    await h.page.evaluate(() => window.harness.makeTile('a'));
    const result = await h.page.evaluate(u => window.harness.updateTile('a', u), wire({jpeg: barcodeJpeg(1, 77)}));
    expect(result).toBe('drawn');
    await assertImage(h, 'a', 1, 77);
    await assertBlockColours(h, 'a', 1, 77);
});

test('T-PLAY-41 rotations: the quadrants at the upright corners', async ({harness: h}) => {
    await h.requireProduct();
    const built = h.build(planOf('rotations'));
    await h.page.evaluate(folder => window.harness.openPlayer(folder), built.dir);
    for (const [i, cam] of built.plan.cameras.entries()) {
        // the quadrants of the same reading as the barcode: a second read could come between a resize of the canvas,
        // which clears it, and the redraw of the tile. `black: false`: a tile not drawn yet is black, and black reads
        // as camera 0, position 0, the barcode of camera 0 (openPlayer returns before the first draw)
        let r = await h.page.evaluate(n => window.harness.readPlayerTile(n), i);
        await expect.poll(async () => (r = await h.page.evaluate(n => window.harness.readPlayerTile(n), i))).toMatchObject({camera: cam.index, position: 0, black: false});
        r.quadrants.forEach((q: Rgb, j: number) => expect(near(q, ycbcrToRgb(QUADRANTS[j])), `rotation ${cam.rotation} quadrant ${j}: ${q}`).toBe(true));
    }
    await h.page.evaluate(() => window.harness.closePlayer());
});

test('T-PLAY-42 jpeg_forms: no DHT, an inserted DHT, no APP0, bytes after the EOI', async ({harness: h}) => {
    const forms: [string, JpegOptions & {insertDht?: boolean}][] = [
        ['no DHT', {noDht: true}], ['inserted DHT', {noDht: true, insertDht: true}], ['no APP0', {}], ['bytes after the EOI', {trailingBytes: 1024}],
    ];
    for (const [i, [name, options]] of forms.entries()) {
        const id = `form${i}`;
        await h.page.evaluate(n => window.harness.makeTile(n), id);
        const plain = barcodeJpeg(i, 3, '422', options);
        const jpeg = options.insertDht ? insertDht(plain) : plain;
        const result = await h.page.evaluate(([n, u]) => window.harness.updateTile(n as string, u as never), [id, wire({jpeg})] as const);
        expect(result, name).toBe('drawn');
        await assertImage(h, id, i, 3);
        await assertBlockColours(h, id, i, 3);
    }
});

test('T-PLAY-43 EXIF orientation 6 with rotation 0: drawn as stored', async ({harness: h}) => {
    await h.page.evaluate(() => window.harness.makeTile('exif'));
    await h.page.evaluate(u => window.harness.updateTile('exif', u), wire({jpeg: barcodeJpeg(2, 9, '422', {exifOrientation: 6})}));
    await assertImage(h, 'exif', 2, 9);
});

test('T-PLAY-44 the label on and off, seconds and timecode, the canvas title', async ({harness: h}) => {
    await h.page.evaluate(() => window.harness.makeTile('l'));
    await h.page.evaluate(u => window.harness.updateTile('l', u), wire({jpeg: barcodeJpeg(0, 1), label}));
    const overlay = () => h.page.evaluate(() => window.harness.overlay('l'));
    await expect.poll(overlay).toMatchObject({overlay: {frame: 'F007', camera: 'a1b2c3', time: '00:00:00:01'}, title: 'timestamp from recording'});
    await h.page.evaluate(() => window.harness.setTileOptions('l', {timeFormat: 'seconds'}));
    await expect.poll(overlay).toMatchObject({overlay: {time: '0.033s'}});
    await h.page.evaluate(() => window.harness.setTileOptions('l', {showLabel: false}));
    await expect.poll(overlay).toMatchObject({overlay: {frame: null, camera: null, time: null}});
    expect((await overlay()).title).not.toBe('timestamp from recording');
    await h.page.evaluate(() => window.harness.setTileOptions('l', {showLabel: true}));
    await h.page.evaluate(u => window.harness.updateTile('l', u), wire({jpeg: null, label: {...label, timeNs: null}}));
    await expect.poll(overlay).toMatchObject({overlay: {frame: 'F007', time: null}});
    expect((await overlay()).title).not.toBe('timestamp from recording');
    // specs/preview-4b.md 7.6 [Q1]: the label on and `frame` null (an overlay before the first frame): the kept
    // overlay has no frame text and has the camera text
    await h.page.evaluate(u => window.harness.updateTile('l', u), wire({jpeg: null, label: {...label, frame: null as unknown as number, timeNs: null}}));
    await expect.poll(overlay, {message: 'frame null: no frame text, the camera text stays'}).toMatchObject({overlay: {frame: null, camera: 'a1b2c3', time: null}});
});

test('T-PLAY-45 Tile alone: no new image, the nine states, a rate text, flagged, newest wins', async ({harness: h}) => {
    await h.page.evaluate(() => window.harness.makeTile('p'));
    await h.page.evaluate(u => window.harness.updateTile('p', u), wire({jpeg: barcodeJpeg(3, 40)}));
    await assertImage(h, 'p', 3, 40);
    // the shown texts start with a capital letter (the request of the owner of 2026-12-08)
    const states = {starting: 'Starting', waiting: 'Waiting', failed: 'Failed', checking: 'Checking', too_slow: 'Too slow',
        ready: 'Ready', recording: 'Recording', dead: 'Dead', adjusting: 'Setting exposure…'} as const;
    for (const [cameraState, text] of Object.entries(states) as [keyof typeof states, string][]) {
        const r = await h.page.evaluate(u => window.harness.updateTile('p', u), wire({jpeg: null, cameraState, rateText: '29.97 fps'}));
        expect(r).toBe('drawn');
        const o = await h.page.evaluate(() => window.harness.overlay('p'));
        expect(o.overlay).toMatchObject({state: text, rate: '29.97 fps'});
        await assertImage(h, 'p', 3, 40);
    }
    await h.page.evaluate(u => window.harness.updateTile('p', u), wire({jpeg: null, mark: {kind: 'flagged'}}));
    expect((await h.page.evaluate(() => window.harness.overlay('p'))).overlay.mark).toBe('Flagged frame');
    await assertImage(h, 'p', 3, 40);
    await h.page.evaluate(u => window.harness.updateTile('p', u), wire({jpeg: null}));
    expect((await h.page.evaluate(() => window.harness.overlay('p'))).overlay.mark).toBe(null);
    const both = await h.page.evaluate(([a, b]) => window.harness.updateTwice('p', a as never, b as never), [wire({jpeg: barcodeJpeg(3, 41)}), wire({jpeg: barcodeJpeg(3, 42)})] as const);
    expect(both).toEqual(['superseded', 'drawn']);
    await assertImage(h, 'p', 3, 42);
});

test('T-PLAY-105 the draw callback at devicePixelRatio 2: rotated and letterboxed, clipped, under the text boxes', async ({harness: h}) => {
    const MAGENTA: Rgb = [255, 0, 255];
    const tag = (data: unknown) => (data as {tag?: string} | undefined)?.tag;
    const seenTags = async () => (await h.page.evaluate(() => window.harness.drawSeen('d'))).map(s => tag(s.data));
    const update = (u: Parameters<typeof wire>[0]) => h.page.evaluate(w => window.harness.updateTile('d', w), wire({rotationCwDeg: 90, ...u}));
    await h.page.evaluate(() => window.harness.setDevicePixelRatio(2));
    // a 320 x 320 CSS canvas: 640 x 640 device pixels; the upright image is 128 x 256, shown 320 x 640 at x 160
    await h.page.evaluate(() => window.harness.makeDrawTile('d', 320, 320));

    // stored image point (100, 80) is upright point (128 - 80, 100) = (48, 100) for a rotation of 90
    expect(await update({jpeg: barcodeJpeg(1, 10), drawData: {tag: 'small', rects: [[45, 97, 6, 6]]}})).toBe('drawn');
    expect(await h.page.evaluate(() => window.harness.canvasSize('d'))).toEqual([640, 640]);
    expect((await h.page.evaluate(() => window.harness.drawSeen('d'))).at(-1)).toMatchObject({width: 128, height: 256, row: null});
    const at = (x: number, y: number) => h.page.evaluate(([px, py]) => window.harness.imagePixel('d', px, py), [x, y]);
    expect(near(await at(100, 80), MAGENTA), 'the rectangle of the host on its image point').toBe(true);
    expect(near(await at(110, 80), MAGENTA), 'an image point beside the rectangle').toBe(false);
    expect(near(await at(100, 70), MAGENTA), 'an image point above the rectangle').toBe(false);

    // a rectangle larger than the image: the letterbox stays black, the image is covered
    expect(await update({jpeg: barcodeJpeg(1, 11), drawData: {tag: 'big', rects: [[-100, -100, 400, 500]]}})).toBe('drawn');
    const pixel = (x: number, y: number) => h.page.evaluate(([px, py]) => window.harness.pixel('d', px, py), [x, y]);
    for (const [x, y] of [[80, 320], [158, 20], [482, 620], [600, 320]]) expect(await pixel(x, y), `letterbox ${x}, ${y}`).toEqual([0, 0, 0]);
    expect(near(await pixel(320, 100), MAGENTA), 'the image under the large rectangle').toBe(true);

    // a flagged frame keeps the image and its data; the mark box (in the middle) is on top of the overlay: a pixel of
    // its top padding is the box colour rgba(0, 0, 0, 0.75) over magenta
    expect(await update({jpeg: null, mark: {kind: 'flagged'}})).toBe('drawn');
    expect((await seenTags()).at(-1), 'the flagged frame draws the data of the kept image').toBe('big');
    expect(near(await pixel(320, 302), [64, 0, 64]), `the text box over the overlay: ${await pixel(320, 302)}`).toBe(true);

    // two updates with no wait: the data of the superseded update is never seen
    const both = await h.page.evaluate(([a, b]) => window.harness.updateTwice('d', a as never, b as never),
        [wire({jpeg: barcodeJpeg(1, 12), rotationCwDeg: 90, drawData: {tag: 'superseded'}}), wire({jpeg: barcodeJpeg(1, 13), rotationCwDeg: 90, drawData: {tag: 'newest'}})] as const);
    expect(both).toEqual(['superseded', 'drawn']);
    expect(await seenTags()).not.toContain('superseded');
    expect((await seenTags()).at(-1)).toBe('newest');

    // a resize draws again with the data of the kept image
    const count = (await seenTags()).length;
    expect(await h.page.evaluate(() => window.harness.resizeTile('d', 400))).toBe(800);
    expect((await seenTags()).length).toBeGreaterThan(count);
    expect((await seenTags()).at(-1)).toBe('newest');

    // a callback that throws, one that throws after its own save() and clip(), and one that returns with a save()
    // open: the image and the text boxes still draw, in that frame and the next. The state box is in the letterbox
    // (800 x 640 now: the image is at x 240 to 560); the mark box in the middle would cover the turned barcode.
    const stateBox = () => h.page.evaluate(() => window.harness.brightest('d', 72, 16, 160, 40));
    for (const mode of ['throw', 'throwAfterSave', 'extraSave'] as const) {
        await h.page.evaluate(m => window.harness.setDrawMode('d', m), mode);
        expect(await update({jpeg: barcodeJpeg(1, 14), drawData: {tag: 'thrown'}, cameraState: 'checking'})).toBe('drawn');
        await assertImage(h, 'd', 1, 14);
        // the tile sets its overlay texts in the draw of the text boxes, after the callback
        expect((await h.page.evaluate(() => window.harness.overlay('d'))).overlay.state, `${mode}: the text boxes draw`).toBe('Checking');
        expect(await stateBox(), `${mode}: the state box in the letterbox, not clipped`).toBeGreaterThan(150);
        // the next frame: no state, so the black fill must clear the letterbox; then a state again
        expect(await update({jpeg: barcodeJpeg(1, 15), cameraState: null})).toBe('drawn');
        expect(await stateBox(), `${mode}: the next frame clears the letterbox`).toBe(0);
        expect(await update({jpeg: barcodeJpeg(1, 16), cameraState: 'waiting'})).toBe('drawn');
        expect(await stateBox(), `${mode}: the state box of the next frame`).toBeGreaterThan(150);
        await assertImage(h, 'd', 1, 16);
    }
    await h.page.evaluate(() => window.harness.setDrawMode('d', 'draw'));
    expect(await update({jpeg: barcodeJpeg(1, 15), drawData: {tag: 'after', rects: [[45, 97, 6, 6]]}})).toBe('drawn');
    await assertImage(h, 'd', 1, 15);
    expect(near(await at(100, 80), MAGENTA), 'the callback draws again after the throw').toBe(true);
});

// T-TIM-25 and T-TIM-26: the decode and draw timing of the tile (specs/capture-timings.md 7, 10.2). The page has
// one TileTimings on a fake clock: each read moves it 0.25 ms, and the decode seam moves it 2.5 ms more.
type Summary = {source: string; camera_group_id: string | null; camera_id: string; clock: string; seq: number;
    window_end_ns: number; window_s: number; steps: Record<string, {n: number; p50_ms: number | null; max_ms: number | null}>;
    delays: Record<string, {n: number; p50_ms: number | null; max_ms: number | null}>};
const takeSummaries = (h: Harness) => h.page.evaluate(() => window.harness.takeSummaries()) as Promise<Summary[]>;
const counts = (s: Summary) => ({
    ui_jpeg_decode: s.steps.ui_jpeg_decode?.n, ui_draw: s.steps.ui_draw?.n, receive_to_draw: s.delays.receive_to_draw?.n,
});

test('T-TIM-25 tile timings off: no clock read; summaries with n 0; a tile with no handle works as today', async ({harness: h}) => {
    await h.page.evaluate(() => window.harness.makeTimedTile('off', 'cam1'));
    const before = await h.page.evaluate(() => window.harness.clockCalls());
    expect(await h.page.evaluate(u => window.harness.updateTile('off', u), wire({jpeg: barcodeJpeg(1, 5), receivedAtMs: 900}))).toBe('drawn');
    expect(await h.page.evaluate(u => window.harness.updateTileWithImage('off', u), wire({jpeg: barcodeJpeg(1, 6)}))).toBe('drawn');
    expect(await h.page.evaluate(u => window.harness.updateTile('off', u), wire({jpeg: null, cameraState: 'ready'}))).toBe('drawn');
    expect(await h.page.evaluate(() => window.harness.clockCalls()), 'no read of now() while off').toBe(before);
    const [summary, ...more] = await takeSummaries(h);
    expect(more, 'one summary for the one handle').toEqual([]);
    expect(summary).toMatchObject({source: 'ui', camera_id: 'cam1', camera_group_id: 'g1', clock: 'performance.now', seq: 0});
    expect(counts(summary)).toEqual({ui_jpeg_decode: 0, ui_draw: 0, receive_to_draw: 0});
    expect(summary.steps.ui_draw.p50_ms).toBe(null);

    await h.page.evaluate(() => window.harness.setTimingsOn(true));
    await h.page.evaluate(() => window.harness.makeTimedTile('plain', null));
    const calls = await h.page.evaluate(() => window.harness.clockCalls());
    expect(await h.page.evaluate(u => window.harness.updateTile('plain', u), wire({jpeg: barcodeJpeg(2, 7), label, receivedAtMs: 900}))).toBe('drawn');
    expect((await h.page.evaluate(() => window.harness.overlay('plain'))).overlay).toMatchObject({frame: 'F007', camera: 'a1b2c3'});
    expect(await h.page.evaluate(() => window.harness.clockCalls()), 'a tile with no handle reads no clock').toBe(calls);
    expect((await takeSummaries(h)).map(s => s.camera_id), 'no summary for a tile with no handle').toEqual(['cam1']);
});

test('T-TIM-26 tile timings on: the decode, the draw and receive_to_draw with their values', async ({harness: h}) => {
    // the clock: 1000 at handle(); each read +0.25; the decode +2.5
    await h.page.evaluate(() => window.harness.makeTimedTile('on', 'cam1'));
    await h.page.evaluate(() => window.harness.setTimingsOn(true));
    expect(await h.page.evaluate(u => window.harness.updateTile('on', u), wire({jpeg: barcodeJpeg(1, 5), receivedAtMs: 900}))).toBe('drawn');
    // decode 1000.25 to 1003.0; draw 1003.25 to 1003.5; receive_to_draw 1003.5 - 900; the window ends at 1003.75
    const [first] = await takeSummaries(h);
    expect(first).toEqual({
        source: 'ui', camera_group_id: 'g1', camera_id: 'cam1', clock: 'performance.now', seq: 0,
        window_end_ns: 1_003_750_000, window_s: 0.004,
        steps: {
            ui_jpeg_decode: {kind: 'work', cadence: 'frame', where: 'ui_tile', n: 1, p50_ms: 2.75, p95_ms: 2.75, max_ms: 2.75},
            ui_draw: {kind: 'work', cadence: 'frame', where: 'ui_tile', n: 1, p50_ms: 0.25, p95_ms: 0.25, max_ms: 0.25},
        },
        delays: {receive_to_draw: {where: 'ui_tile', n: 1, p50_ms: 103.5, p95_ms: 103.5, max_ms: 103.5}},
    });

    // an update with an image: a draw and no decode; a resize redraw and an overlay-only update: no draw
    expect(await h.page.evaluate(u => window.harness.updateTileWithImage('on', u), wire({jpeg: barcodeJpeg(1, 6)}))).toBe('drawn');
    expect(await h.page.evaluate(() => window.harness.resizeTile('on', 480)), 'the resize redrew the tile').toBe(480);
    expect(await h.page.evaluate(u => window.harness.updateTile('on', u), wire({jpeg: null, cameraState: 'ready'}))).toBe('drawn');
    const [second] = await takeSummaries(h);
    expect(second.seq).toBe(1);
    expect(counts(second)).toEqual({ui_jpeg_decode: 0, ui_draw: 1, receive_to_draw: 0});

    // three updates with no wait: the first decodes and is superseded, the second is replaced before its decode
    // (no sample), the third is drawn; receive_to_draw is that of the third
    const results = await h.page.evaluate(us => window.harness.updateMany('on', us as never), [
        wire({jpeg: barcodeJpeg(1, 7), receivedAtMs: 0}), wire({jpeg: barcodeJpeg(1, 8), receivedAtMs: 0}),
        wire({jpeg: barcodeJpeg(1, 9), receivedAtMs: 1000}),
    ]);
    expect(results).toEqual(['superseded', 'superseded', 'drawn']);
    const [third] = await takeSummaries(h);
    expect(counts(third)).toEqual({ui_jpeg_decode: 2, ui_draw: 1, receive_to_draw: 1});
    expect(third.delays.receive_to_draw.max_ms, 'the stamp of the drawn update').toBeLessThan(100);

    // a second takeSummaries() with no new step
    const [fourth] = await takeSummaries(h);
    expect(fourth.seq).toBe(third.seq + 1);
    expect(counts(fourth)).toEqual({ui_jpeg_decode: 0, ui_draw: 0, receive_to_draw: 0});
});
