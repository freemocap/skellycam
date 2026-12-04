// The sidebar panel of the app. BasePanelLayout.tsx and the camera-list harness page both use it, so the tested panel
// is the shipped one. Its minimum is a width in pixels (Q1164; camera-requests.md 1.8). react-resizable-panels 3
// takes only percents, so the percent follows a resize of the panel group.
import React, {RefObject, useLayoutEffect, useRef, useState} from 'react';
import {getPanelElement, ImperativePanelHandle, Panel} from 'react-resizable-panels';

/** The checkbox, a whole "Cam nnn" and the settings button of a camera row: 106 px of row parts and 54 px of label (60YZ item 7). */
export const SIDEBAR_MIN_PX = 160;

/** The `minSize` (percent) that keeps the panel `panelId` at least `px` wide; `fallback` until the panel is laid out.
 * When a small window forced the panel to its minimum, a grow gives back the share of before (Q1167, Q1169). */
function useMinSizePx(panelId: string, panel: RefObject<ImperativePanelHandle | null>, px: number, fallback: number): number {
    const [percent, setPercent] = useState(fallback);
    const last = useRef(fallback);
    const before = useRef<number | null>(null);  // the share before a small window forced the panel to its minimum
    const pending = useRef<number | null>(null);  // a size to set after the Panel has the new minSize
    useLayoutEffect(() => {
        const element = getPanelElement(panelId);
        const group = element?.parentElement;
        if (!element || !group) return;
        const update = () => {
            const size = panel.current?.getSize();
            if (!size) return;
            // the width of a panel is its padding and border plus its percent of the free width of the group
            const s = getComputedStyle(element);
            const fixed = ['paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth']
                .reduce((sum, key) => sum + parseFloat(s[key as keyof CSSStyleDeclaration] as string), 0);
            const perPercent = (element.getBoundingClientRect().width - fixed) / size;
            if (perPercent <= 0) return;
            const next = Math.min(100, (px - fixed) / perPercent);
            // a size that is not the forced minimum (a drag, a collapse): that is the share now
            if (before.current !== null && Math.abs(size - last.current) > 0.05) before.current = null;
            // the share gives less than the minimum: the library pins the panel to the minimum; a collapsed panel stays
            // collapsed, and its collapsed share is not a share to give back
            if (next > size + 0.05) {
                if (!panel.current?.isCollapsed()) before.current ??= size;
            } else if (before.current !== null && next < last.current) {
                // the window grew: the share of before, or the minimum while that share is still too small;
                // without this the panel keeps the larger share of the minimum of the small window
                pending.current = Math.max(before.current, next);
                if (next <= before.current) before.current = null;
            }
            last.current = next;
            setPercent(next);
        };
        // no first call here: this effect runs before the group has a layout, and getSize() would throw; the observer
        // sends a first observation after the layout
        const observer = new ResizeObserver(update);
        observer.observe(group);
        return () => observer.disconnect();
    }, [panelId, panel, px]);
    useLayoutEffect(() => {
        // after the Panel has the new minSize, so that the resize is not clamped to the old one
        if (pending.current !== null) {
            const size = pending.current;
            pending.current = null;
            panel.current?.resize(size);
        }
    }, [panel, percent]);
    return percent;
}

export function SidebarPanel({panelRef, onCollapse, onExpand, children}: {
    panelRef: RefObject<ImperativePanelHandle | null>;
    onCollapse?: () => void;
    onExpand?: () => void;
    children: React.ReactNode;
}) {
    const minSize = useMinSizePx('sidebar', panelRef, SIDEBAR_MIN_PX, 10);
    return (
        <Panel
            id="sidebar"
            ref={panelRef}
            className="left-side-panel p-1 action-container bg-darkgray br-2 border-mid-black border-1"
            collapsible
            defaultSize={24}
            minSize={minSize}
            collapsedSize={3}
            onCollapse={onCollapse}
            onExpand={onExpand}
        >
            {children}
        </Panel>
    );
}
