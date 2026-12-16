import React from "react";
import Tooltip from './Tooltip.tsx';
import clsx from "clsx";
import type { TooltipPosition } from "./ui-component-types.ts";

interface IconButtonProps {
  icon: string;
  onClick?: (e: React.MouseEvent<HTMLButtonElement>) => void;
  onMouseDown?: (e: React.MouseEvent) => void;
  disabled?: boolean;
  title?: string;
  /** The accessible name. Without it, the title names the button, else the tooltip text. */
  ariaLabel?: string;
  /** For a button that opens a menu or a panel. */
  ariaExpanded?: boolean;
  className?: string;
  iconSize?: string;
  style?: React.CSSProperties;
  iconStyle?: React.CSSProperties;
  tooltip?: boolean;
  tooltipText?: string;
  tooltipPosition?: TooltipPosition;
  tooltipPortal?: boolean;
}

const IconButton = React.forwardRef<HTMLButtonElement, IconButtonProps>(({
  icon,
  onClick = () => {},
  onMouseDown,
  disabled = false,
  title,
  ariaLabel,
  ariaExpanded,
  className = "icon-size-25",
  iconSize = "icon-size-20",
  style,
  iconStyle,
  tooltip = false,
  tooltipText = "",
  tooltipPosition = "pos-bottom",
  tooltipPortal = false,
}, ref) => {
  // The name: ariaLabel; else the title names it; else the tooltip text.
  const name = ariaLabel ?? (title && !tooltipPortal ? undefined : tooltipText || title || undefined);
  const iconEl = <span className={clsx("icon", icon, iconSize)} style={iconStyle} />;

  const tooltipEl = tooltip && tooltipText && (
    <Tooltip text={tooltipText} position={tooltipPosition} />
  );

  if (disabled && tooltip && tooltipText) {
    return (
      <div
        className="tooltip-wrapper icon-button pos-rel flex-inline is-disabled"
        title={tooltipPortal ? undefined : title}
        tabIndex={0}
      >
        <button
          aria-label={name}
          ref={ref}
          disabled
          onMouseDown={onMouseDown}
          className={clsx("button icon-button icon-size-25 pos-rel br-1", className)}
          style={style}
        >
          {iconEl}
        </button>
        {tooltipEl}
      </div>
    );
  }

  return (
    <button
      aria-label={name}
      aria-expanded={ariaExpanded}
      ref={ref}
      onClick={onClick}
      onMouseDown={onMouseDown}
      disabled={disabled}
      title={tooltipPortal ? undefined : title}
      className={clsx("button icon-button pos-rel br-1", className)}
      style={style}
    >
      {iconEl}
      {tooltipEl}
    </button>
  );
});

IconButton.displayName = "IconButton";

export default IconButton;

