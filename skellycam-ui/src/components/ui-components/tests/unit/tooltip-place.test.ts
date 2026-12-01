// T-REQ-106 (specs/camera-requests.md 1.8, ADR-H6MG): `placeTooltip` keeps each tooltip at least 8 px inside the
// window, on the named side when it has room, and points its arrow at the anchor.
// Run: node --experimental-strip-types --test src/components/ui-components/tests/unit/tooltip-place.test.ts
import assert from 'node:assert/strict';
import test from 'node:test';
import { placeTooltip } from '../../tooltip-place.ts';

const VIEW = { width: 800, height: 600 };
const box = (left: number, top: number, width: number, height: number) => ({ left, top, right: left + width, bottom: top + height });
const SIZE = { width: 140, height: 30 };

function inside(p: { left: number; top: number }, size = SIZE, view = VIEW) {
    assert.ok(p.left >= 8 && p.top >= 8 && p.left + size.width <= view.width - 8 && p.top + size.height <= view.height - 8,
        `box ${JSON.stringify(p)} of ${size.width} x ${size.height} is 8 px inside ${view.width} x ${view.height}`);
}

function arrowAtAnchor(p: { left: number; top: number; side: string; arrow: number }, anchor: ReturnType<typeof box>, size = SIZE) {
    const vertical = p.side === 'top' || p.side === 'bottom';
    const length = vertical ? size.width : size.height;
    assert.ok(p.arrow >= 12 && p.arrow <= length - 12, `the arrow ${p.arrow} is 12 px from each end of ${length}`);
    const centre = vertical ? (anchor.left + anchor.right) / 2 - p.left : (anchor.top + anchor.bottom) / 2 - p.top;
    if (centre >= 12 && centre <= length - 12) assert.equal(p.arrow, centre, 'the arrow points at the centre of the anchor');
}

test('each position with room: the named side, centred or aligned as tooltips.css', () => {
    const anchor = box(380, 280, 28, 28);
    const cases: [string, string, (p: { left: number; top: number }) => void][] = [
        ['pos-bottom', 'bottom', p => { assert.equal(p.top, anchor.bottom + 10); assert.equal(p.left, 394 - 70); }],
        ['pos-top', 'top', p => { assert.equal(p.top, anchor.top - 10 - 30); assert.equal(p.left, 394 - 70); }],
        ['pos-bottom-left', 'bottom', p => assert.equal(p.left, anchor.left)],
        ['pos-bottom-right', 'bottom', p => assert.equal(p.left, anchor.right - 140)],
        ['pos-left', 'left', p => { assert.equal(p.left, anchor.left - 10 - 140); assert.equal(p.top, 294 - 15); }],
        ['pos-right', 'right', p => { assert.equal(p.left, anchor.right + 10); assert.equal(p.top, 294 - 15); }],
    ];
    for (const [position, side, check] of cases) {
        const p = placeTooltip(anchor, SIZE, VIEW, position);
        assert.equal(p.side, side, position);
        check(p);
        inside(p);
        arrowAtAnchor(p, anchor);
    }
});

test('the Detect case: an anchor at the left edge with pos-bottom moves into the window', () => {
    const anchor = box(17, 51, 28, 28);
    const p = placeTooltip(anchor, SIZE, VIEW, 'pos-bottom');
    assert.equal(p.side, 'bottom');
    assert.equal(p.left, 8);
    inside(p);
    arrowAtAnchor(p, anchor);
    assert.equal(p.arrow, 31 - 8);
});

test('an anchor at the right edge with pos-bottom-left moves into the window', () => {
    const anchor = box(770, 100, 28, 28);
    const p = placeTooltip(anchor, SIZE, VIEW, 'pos-bottom-left');
    assert.equal(p.left, 800 - 8 - 140);
    inside(p);
    arrowAtAnchor(p, anchor);
});

test('pos-top at the top edge, pos-bottom at the bottom edge and pos-left at the left edge take the other side', () => {
    const top = box(300, 4, 28, 28);
    const a = placeTooltip(top, SIZE, VIEW, 'pos-top');
    assert.equal(a.side, 'bottom');
    inside(a);
    const bottom = box(300, 570, 28, 28);
    const b = placeTooltip(bottom, SIZE, VIEW, 'pos-bottom');
    assert.equal(b.side, 'top');
    inside(b);
    const left = box(10, 300, 28, 28);
    const c = placeTooltip(left, SIZE, VIEW, 'pos-left');
    assert.equal(c.side, 'right');
    inside(c);
    arrowAtAnchor(c, left);
});

test('a tooltip wider than the window starts 8 px from the left edge', () => {
    const p = placeTooltip(box(300, 100, 28, 28), { width: 900, height: 30 }, VIEW, 'pos-bottom');
    assert.equal(p.left, 8);
    assert.ok(p.top >= 8);
});
