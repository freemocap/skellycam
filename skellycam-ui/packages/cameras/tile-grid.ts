// The tile layout of the three camera grids: the live view, the canvas player and the video player (specs/player.md
// F1, F2). Pure functions on a react-grid-layout grid of GRID_COLS columns; each host keeps its own size measure,
// layout state and draw path.
import type { LayoutItem } from 'react-grid-layout';

export const GRID_COLS = 12;

export interface Tiling { cols: number; rows: number; }

/** F1: `manualColumns` (clamped to 1..n), else the column count with the largest tile area, with a smallest tile of
 * 80 × 60 pixels. */
export function computeTiling(n: number, width: number, height: number, margin: readonly [number, number], manualColumns: number | null): Tiling {
    if (manualColumns !== null) {
        const cols = Math.max(1, Math.min(manualColumns, n || 1));
        return { cols, rows: Math.ceil((n || 1) / cols) };
    }
    if (n <= 1) return { cols: 1, rows: 1 };
    let bestCols = 1, bestArea = 0;
    for (let cols = 1; cols <= n; cols++) {
        const rows = Math.ceil(n / cols);
        const cellW = (width - margin[0] * (cols - 1)) / cols;
        const cellH = (height - margin[1] * (rows - 1)) / rows;
        if (cellW < 80 || cellH < 60) continue;
        if (n * cellW * cellH > bestArea) { bestArea = n * cellW * cellH; bestCols = cols; }
    }
    return { cols: bestCols, rows: Math.ceil(n / bestCols) };
}

/** One tile for each id, in order, row by row. */
export function autoLayout(ids: string[], tiling: Tiling): LayoutItem[] {
    const colSpan = Math.floor(GRID_COLS / tiling.cols);
    return ids.map((id, i) => ({ i: id, x: (i % tiling.cols) * colSpan, y: Math.floor(i / tiling.cols), w: colSpan, h: 1, minW: 1, minH: 1 }));
}

/** F2: the layout after `item` is dropped. A drop onto another tile of the layout before the drag (`before`) swaps the
 * two; else the tile moves, kept inside the grid of `rows` rows. Null when `item` is not in `before`. */
export function dropTile(before: LayoutItem[], item: LayoutItem, rows: number): LayoutItem[] | null {
    const dragged = before.find(l => l.i === item.i);
    if (!dragged) return null;
    const target = before.find(l => l.i !== item.i && item.x < l.x + l.w && item.x + item.w > l.x && item.y < l.y + l.h && item.y + item.h > l.y);
    return before.map(l => {
        if (target && l.i === item.i) return { ...l, x: target.x, y: target.y };
        if (target && l.i === target.i) return { ...l, x: dragged.x, y: dragged.y };
        if (!target && l.i === item.i) return { ...l, x: Math.max(0, Math.min(item.x, GRID_COLS - item.w)), y: Math.max(0, Math.min(item.y, rows - item.h)) };
        return l;
    });
}

/** The row height that fills `height` with `rows` rows, at least 30 pixels. */
export function rowHeightFor(height: number, rows: number, margin: readonly [number, number]): number {
    return Math.max(30, (height - (rows - 1) * margin[1]) / rows);
}
