// A minimum width in pixels for a panel of react-resizable-panels 3, which takes only percents (Q1164;
// camera-requests.md 1.8). The percent follows a resize of the panel group.
import {RefObject, useLayoutEffect, useState} from 'react';
import {getPanelElement, ImperativePanelHandle} from 'react-resizable-panels';

/** The checkbox, a whole "Cam nnn" and the settings button of a camera row: 106 px of row parts and 50 px of label (60YZ item 7). */
export const SIDEBAR_MIN_PX = 156;

/** The `minSize` (percent) that keeps the panel `panelId` at least `px` wide; `fallback` until the panel is laid out. */
export function useMinSizePx(panelId: string, panel: RefObject<ImperativePanelHandle | null>, px: number, fallback: number): number {
    const [percent, setPercent] = useState(fallback);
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
            if (perPercent > 0) setPercent(Math.min(100, (px - fixed) / perPercent));
        };
        update();
        const observer = new ResizeObserver(update);
        observer.observe(group);
        return () => observer.disconnect();
    }, [panelId, panel, px]);
    return percent;
}
