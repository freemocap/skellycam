import {type ReactNode, type Ref, useEffect, useRef} from 'react';
import {createPortal} from 'react-dom';
import clsx from 'clsx';
import IconButton from './IconButton.tsx';
import SubactionHeader from './SubactionHeader.tsx';
import ModalWindowControls from './ModalWindowControls.tsx';

export interface ModalProps {
    open: boolean;
    /** Called on the close button, on Escape and on a click on the backdrop. */
    onClose?: () => void;
    /** The title in the header and the accessible name of the dialog. */
    title: ReactNode;
    /** Text for aria-label when the title is not plain text. */
    label?: string;
    /** sm 460px, md 560px (default), lg 800px, xl 1100px. The dialog never passes the window. */
    size?: 'sm' | 'md' | 'lg' | 'xl';
    /** `top` anchors the dialog at 10vh, so a dialog that grows grows downward and nothing above it moves. */
    anchor?: 'center' | 'top';
    /** false: no close button, no Escape, and the layer takes each pointer event of the window
     * (a step that the user must finish). */
    dismissible?: boolean;
    /** false when the owner handles Escape itself, for example to close a dialog on top first. */
    closeOnEscape?: boolean;
    /** Opt-in move, resize and maximize (MODAL-CONTRACT.md). Replaces the plain header. */
    windowControls?: boolean;
    /** 1 for a dialog that opens on top of another dialog. */
    stack?: 0 | 1;
    /** The actions. They stay in sight below the body, which scrolls. */
    footer?: ReactNode;
    /** A ref to the dialog element, for example to move the focus into it. */
    panelRef?: Ref<HTMLDivElement>;
    className?: string;
    bodyClassName?: string;
    children?: ReactNode;
}

/** The one dialog shell of the app: backdrop, panel, header, a body that scrolls and a footer.
 * The panel is centred by a flex layer, not by translate(-50%, -50%), so its text never sits on
 * half pixels. Use it for each dialog. Do not make an overlay in a screen. */
export default function Modal({open, onClose, title, label, size = 'md', anchor = 'center', dismissible = true, closeOnEscape = true,
                               windowControls = false, stack = 0, footer, panelRef, className, bodyClassName, children}: ModalProps) {
    const close = useRef(onClose);
    close.current = onClose;

    useEffect(() => {
        if (!open || !dismissible || !closeOnEscape) return;
        const onKeyDown = (event: KeyboardEvent) => {
            if (event.key === 'Escape') close.current?.();
        };
        window.addEventListener('keydown', onKeyDown);
        return () => window.removeEventListener('keydown', onKeyDown);
    }, [open, dismissible, closeOnEscape]);

    if (!open) return null;
    const name = label ?? (typeof title === 'string' ? title : undefined);

    const content = <>
        {dismissible && <div className={clsx('modal-backdrop', stack && 'modal-stack-1')} onClick={() => close.current?.()}/>}
        <div className={clsx('modal-layer', anchor === 'top' && 'modal-layer-top', !dismissible && 'modal-layer-blocking', stack && 'modal-stack-1')}>
            <div ref={panelRef} role="dialog" aria-modal="true" aria-label={name} tabIndex={-1}
                 className={clsx('modal-panel', `modal-${size}`, className)}>
                {/* The window controls need the panel as their parent. */}
                {windowControls && <ModalWindowControls title={name ?? ''} onClose={dismissible ? onClose : undefined}/>}
                <div className="modal-inner">
                    {!windowControls && <div className="modal-header">
                        <SubactionHeader text={title}/>
                        {dismissible && onClose && <IconButton icon="close-icon" ariaLabel={name ? `Close ${name}` : "Close"} onClick={onClose}/>}
                    </div>}
                    <div className={clsx('modal-body modal-window-body', bodyClassName)}>{children}</div>
                    {footer && <div className="modal-footer">{footer}</div>}
                </div>
            </div>
        </div>
    </>;
    // A portal puts the dialog outside each stacking context. The server renderer of the tests has no document.
    return typeof document === 'undefined' ? content : createPortal(content, document.body);
}
