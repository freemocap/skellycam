// T-PRV-71 and T-PRV-72: the label of the tile shows the group frame, not the ring frame number (specs/preview-4b.md
// 5.4, ADR-AV1N). A manual `tick` and fake tiles, as preview-tiles.test.ts.
import assert from 'node:assert/strict';
import test from 'node:test';
import {FakeTile, fakes, flush, message, previewTiles} from './helpers.ts';

const A = 'a1b2';
const B = 'c3d4';

async function setUp(...cameras: string[]) {
    const {PreviewTiles} = await previewTiles();
    const f = fakes();
    const tiles = new PreviewTiles(f.sendReady, f.onDrawn, f.now);
    const fake: Record<string, FakeTile> = {};
    for (const id of cameras) {
        fake[id] = new FakeTile('drawn');
        tiles.setTile(id, fake[id]);
    }
    const step = async () => {
        tiles.tick();
        await flush();
    };
    return {tiles, fake, step};
}

test('T-PRV-71 the label shows the group frame; -1 shows no frame part', async () => {
    const {tiles, fake, step} = await setUp(A);
    tiles.receive(message({camera: A, frame: 3, group: 1003}));
    await step();
    tiles.receive(message({camera: A, frame: 4, group: 1004, flags: 0x04}));
    await step();
    assert.deepEqual(fake[A].last!.mark, {kind: 'flagged'});
    tiles.setOverlay(A, {cameraState: 'ready'});
    await step();
    assert.equal(fake[A].last!.jpeg, null, 'an overlay update');
    tiles.receive(message({camera: A, frame: 5, group: -1}));
    await step();
    tiles.setOverlay(A, {cameraState: 'checking'});
    await step();
    assert.deepEqual(fake[A].frames(), [1003, 1004, 1004, null, null], 'the group frame, never the ring frame number or -1');
});

test('T-PRV-72 two cameras with different ring counts show the same number for the same group frame', async () => {
    const {tiles, fake, step} = await setUp(A, B);
    tiles.receive(message({camera: A, frame: 12, group: 500 + 12}));   // first_group_frame 500
    tiles.receive(message({camera: B, frame: 2, group: 510 + 2}));     // first_group_frame 510
    await step();
    tiles.receive(message({camera: A, frame: 13, group: 513}));
    tiles.receive(message({camera: B, frame: 3, group: 513}));
    await step();
    assert.deepEqual(fake[A].frames(), [512, 513]);
    assert.deepEqual(fake[B].frames(), fake[A].frames(), 'the same label numbers for the same group frames');
});
