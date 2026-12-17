// Unit tests of the image queue of the clock when a tile attaches late (specs/player.md section 9).
import assert from 'node:assert/strict';
import test from 'node:test';
import {defaultTake} from '../fixtures/take.ts';
import {writeTake} from '../fixtures/take.ts';
import {nodeTakeFiles} from '../fixtures/node-take-files.ts';
import {fakeCanvas, FakeLoop, player, settle, spyFiles, tempRoot, testDecoder} from './helpers.ts';

for (const playedFirst of [false, true]) test(`a new tile gets its image after the queue was full, played first=${playedFirst}`, async t => {
    const {openTake, Tile} = await player();
    const built = writeTake(tempRoot(t), defaultTake('reattach' + playedFirst));
    const files = spyFiles(await nodeTakeFiles(built.dir));
    const loop = new FakeLoop();
    const decoder = testDecoder(built);
    const p = await openTake(files, {frameLoop: loop.frameLoop, decode: decoder.decode});
    t.after(() => p.close());
    const a = fakeCanvas();
    const ta = new Tile(a.canvas, {}, {decode: decoder.decode});
    const detach = p.attachTile(0, ta);
    await settle(files);
    p.seekFrame(10);
    await settle(files);
    if (playedFirst) {
        p.play();
        for (let i = 0; i < 5; i++) {
            loop.refresh(1000 / 60);
            await new Promise(r => setTimeout(r, 5));
        }
        p.pause();
        await settle(files);
    }
    detach();
    ta.close();
    const limit = Math.min(8, Math.max(2, Math.floor(64 / p.state.cameras.length)));
    assert.ok(decoder.open() <= limit * p.state.cameras.length + 1, 'the queues never hold more than their limit');
    const b = fakeCanvas();
    const tb = new Tile(b.canvas, {}, {decode: decoder.decode});
    p.attachTile(0, tb);
    await settle(files);
    await new Promise(r => setTimeout(r, 100));
    assert.ok(b.drawn().length > 0, 'the new tile draws an image');
    assert.ok(decoder.open() <= limit * p.state.cameras.length + 1, 'the queues never hold more than their limit');
    tb.close();
    await p.close();
    assert.equal(decoder.open(), 0, 'each image is closed');
});
