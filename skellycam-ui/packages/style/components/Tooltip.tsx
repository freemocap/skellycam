import type {CSSProperties, ReactNode} from 'react';
import clsx from 'clsx';
import TooltipSurface from './TooltipSurface.tsx';
import type {TooltipPosition} from './ui-component-types.ts';

interface TooltipProps {
    /** One line of text. Give `children` instead for rich content. */
    text?: ReactNode;
    children?: ReactNode;
    /** The side that the tooltip prefers. It flips when there is no space. */
    position?: TooltipPosition;
    /** `md` (12px) is the default; `bg` is 12px semibold. */
    size?: 'md' | 'bg';
    /** `mono` shows the text in --font-mono, for paths and numbers. */
    mono?: boolean;
    /** Wide tooltips for long text, such as a path. */
    wide?: boolean;
    /** For aria-describedby on the anchor, when the tooltip explains a disabled control. */
    id?: string;
    className?: string;
    style?: CSSProperties;
}

/** The one tooltip of the app. Put it inside its anchor element: it opens when the
 * pointer is on its parent or the parent has focus, in the browser top layer, with
 * Pooya's arrow and a short fade and slide. Do not copy the tooltip markup. */
export default function Tooltip({text, children, position = 'pos-bottom', size = 'md', mono = false, wide = false, id, className, style}: TooltipProps) {
    return (
        <TooltipSurface id={id} className={clsx('tooltip-container elevated-sharp p-01 br-2 bg-dark', position, wide && 'tooltip-wide', className)} style={style}>
            <div className="tooltip-inner br-1 pl-2 pr-2 pt-1 pb-1 border-1 border-mid-black border-solid">
                {text !== undefined
                    ? <p className={clsx('text-white text', size, mono && 'font-mono tooltip-break')}>{text}</p>
                    : children}
            </div>
        </TooltipSurface>
    );
}
