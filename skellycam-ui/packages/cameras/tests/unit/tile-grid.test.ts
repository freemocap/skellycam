// T-PLAY-109 (specs/player.md F1, F2, ADR-B07E): the tile layout of the three camera grids (tile-grid.ts): the tiling,
// the first layout, a drop onto a tile (a swap) or into free space (a move inside the grid), and the row height.
// Run: node --experimental-strip-types --test src/components/playback/tests/unit/tile-grid.test.ts
import assert from 'node:assert/strict';
import test from 'node:test';
import type { LayoutItem } from 'react-grid-layout';
import { autoLayout, computeTiling, dropTile, GRID_COLS, rowHeightFor } from '../../tile-grid.ts';

const tile = (i: string, x: number, y: number, w = 6): LayoutItem => ({ i, x, y, w, h: 1, minW: 1, minH: 1 });

test('T-PLAY-109 (A) auto tiling: the largest tile area, no tile under 80 x 60 pixels', () => {
    assert.deepEqual(computeTiling(0, 800, 600, [4, 4], null), { cols: 1, rows: 1 });
    assert.deepEqual(computeTiling(1, 800, 600, [4, 4], null), { cols: 1, rows: 1 });
    assert.deepEqual(computeTiling(4, 800, 600, [4, 4], null), { cols: 2, rows: 2 });
    assert.deepEqual(computeTiling(4, 1600, 300, [2, 2], null), { cols: 4, rows: 1 });
    assert.deepEqual(computeTiling(4, 200, 100, [4, 4], null), { cols: 1, rows: 4 }, 'no count fits: one column');
});

test('T-PLAY-109 (B) manual columns: clamped to 1 to n', () => {
    assert.deepEqual(computeTiling(5, 800, 600, [4, 4], 3), { cols: 3, rows: 2 });
    assert.deepEqual(computeTiling(5, 800, 600, [4, 4], 9), { cols: 5, rows: 1 });
    assert.deepEqual(computeTiling(5, 800, 600, [4, 4], 0), { cols: 1, rows: 5 });
    assert.deepEqual(computeTiling(0, 800, 600, [4, 4], 2), { cols: 1, rows: 1 });
});

test('T-PLAY-109 (C) the first layout: one tile for each id, row by row', () => {
    assert.deepEqual(autoLayout(['a', 'b', 'c'], { cols: 2, rows: 2 }), [tile('a', 0, 0), tile('b', 6, 0), tile('c', 0, 1)]);
    assert.deepEqual(autoLayout(['a', 'b'], { cols: 5, rows: 1 }), [tile('a', 0, 0, 2), tile('b', 2, 0, 2)]);
    assert.deepEqual(autoLayout([], { cols: 1, rows: 1 }), []);
});

test('T-PLAY-109 (D) a drop onto a tile swaps the two; a drop into free space moves the tile inside the grid', () => {
    const before = [tile('a', 0, 0), tile('b', 6, 0), tile('c', 0, 1)];
    assert.deepEqual(dropTile(before, tile('a', 7, 0), 2), [tile('a', 6, 0), tile('b', 0, 0), tile('c', 0, 1)]);
    assert.deepEqual(dropTile(before, tile('c', 10, 3), 2), [tile('a', 0, 0), tile('b', 6, 0), tile('c', GRID_COLS - 6, 1)]);
    assert.deepEqual(dropTile(before, tile('c', -2, -1), 2)?.[2], tile('c', 0, 0));
    assert.equal(dropTile(before, tile('x', 0, 0), 2), null);
    assert.deepEqual(before, [tile('a', 0, 0), tile('b', 6, 0), tile('c', 0, 1)], 'the layout before the drag stays');
});

test('T-PLAY-109 (E) the row height fills the height, at least 30 pixels', () => {
    assert.equal(rowHeightFor(600, 2, [4, 4]), 298);
    assert.equal(rowHeightFor(50, 3, [2, 2]), 30);
});
