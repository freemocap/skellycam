import type {ReactNode} from 'react';
import clsx from 'clsx';
import IconButton from './IconButton.tsx';

export type CalloutTone = 'error' | 'warning' | 'info';

interface CalloutProps {
    /** error: red, a thing failed or cannot run. warning: orange, the user can go on but should look.
     * info: light teal, a fact the user needs now. */
    tone?: CalloutTone;
    title?: ReactNode;
    children?: ReactNode;
    /** An action on the right, for example a ButtonSm. */
    action?: ReactNode;
    /** Shows a close button on the right. */
    onDismiss?: () => void;
    className?: string;
}

/** A message on a surface: an error, a warning or a note that needs the user now.
 * For a short error next to a field, use the class `text-error` on the text instead. */
export default function Callout({tone = 'error', title, children, action, onDismiss, className}: CalloutProps) {
    return (
        <div role={tone === 'info' ? 'status' : 'alert'} className={clsx('callout', `callout-${tone}`, className)}>
            <div className="callout-text">
                {title && <p className="callout-title">{title}</p>}
                {children}
            </div>
            {(action || onDismiss) && <div className="callout-actions">
                {action}
                {onDismiss && <IconButton icon="close-icon" ariaLabel="Dismiss" onClick={onDismiss}/>}
            </div>}
        </div>
    );
}

/** The danger callout (decision Q5): an error on a surface. */
export function DangerCallout(props: Omit<CalloutProps, 'tone'>) {
    return <Callout {...props} tone="error"/>;
}
