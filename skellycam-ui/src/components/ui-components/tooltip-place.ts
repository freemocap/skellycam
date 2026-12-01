// No imports: the node unit test loads this file directly.

/** A box in window coordinates (a DOMRect fits). */
export interface Box { left: number; top: number; right: number; bottom: number }
export type Side = 'top' | 'bottom' | 'left' | 'right';
export interface Placement { left: number; top: number; side: Side; arrow: number }

const GAP = 10;        // between the anchor and the tooltip, as `calc(100% + 10px)` of tooltips.css
export const MARGIN = 8;   // the least distance to each edge of the window (camera-requests.md 1.8)
const ARROW_END = 12;  // the arrow keeps this distance to each end of the tooltip
const OTHER: Record<Side, Side> = { top: 'bottom', bottom: 'top', left: 'right', right: 'left' };

const clamp = (v: number, low: number, high: number) => (high < low ? low : Math.min(Math.max(v, low), high));

/**
 * The place of a tooltip of `size` for an anchor (camera-requests.md 1.8): on the side that `position` (a
 * `pos-*` class of tooltips.css) names, else on the other side when only that one has more room; then moved along
 * the edge to at least `MARGIN` inside the window. `arrow` is the distance of the arrow from the left (top, bottom)
 * or top (left, right) edge of the tooltip: at the centre of the anchor, at least 12 px from each end.
 */
export function placeTooltip(anchor: Box, size: { width: number; height: number },
                             viewport: { width: number; height: number }, position: string): Placement {
    const m = /^pos-(top|bottom|left|right)(?:-(left|right))?$/.exec(position);
    let side: Side = (m?.[1] as Side | undefined) ?? 'bottom';
    const align = m?.[2] ?? 'center';
    const room: Record<Side, number> = {
        top: anchor.top - GAP - MARGIN, bottom: viewport.height - anchor.bottom - GAP - MARGIN,
        left: anchor.left - GAP - MARGIN, right: viewport.width - anchor.right - GAP - MARGIN,
    };
    const vertical = side === 'top' || side === 'bottom';
    if (room[side] < (vertical ? size.height : size.width) && room[OTHER[side]] > room[side]) side = OTHER[side];
    let left: number, top: number;
    if (vertical) {
        top = side === 'bottom' ? anchor.bottom + GAP : anchor.top - GAP - size.height;
        left = align === 'left' ? anchor.left : align === 'right' ? anchor.right - size.width
            : (anchor.left + anchor.right) / 2 - size.width / 2;
    } else {
        left = side === 'right' ? anchor.right + GAP : anchor.left - GAP - size.width;
        top = (anchor.top + anchor.bottom) / 2 - size.height / 2;
    }
    left = clamp(left, MARGIN, viewport.width - MARGIN - size.width);
    top = clamp(top, MARGIN, viewport.height - MARGIN - size.height);
    const length = vertical ? size.width : size.height;
    const centre = vertical ? (anchor.left + anchor.right) / 2 - left : (anchor.top + anchor.bottom) / 2 - top;
    return { left, top, side, arrow: clamp(centre, ARROW_END, length - ARROW_END) };
}

/** The move that brings a box at least `MARGIN` inside the window (the interactive PromptTooltip, 1.8). */
export function shiftInside(box: Box, viewport: { width: number; height: number }): { dx: number; dy: number } {
    const axis = (low: number, high: number, size: number) =>
        low < MARGIN || high - low > size - 2 * MARGIN ? MARGIN - low : high > size - MARGIN ? size - MARGIN - high : 0;
    return { dx: axis(box.left, box.right, viewport.width), dy: axis(box.top, box.bottom, viewport.height) };
}
