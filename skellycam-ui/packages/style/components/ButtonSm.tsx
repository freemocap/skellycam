import React from "react";
import clsx from "clsx";
import Tooltip from './Tooltip.tsx';
import type { TooltipPosition } from "./ui-component-types.ts";

interface ButtonSmProps {
  iconClass?: string;
  buttonType?: string;
  text?: string;
  /** Content in place of the icon and the text, for example a flag and a name. */
  children?: React.ReactNode;
  onClick?: () => void;
  rightSideIcon?: string;
  textColor?: string;
  title?: string;
  /** The accessible name, when the text alone does not say what the button does. */
  ariaLabel?: string;
  disabled?: boolean;
  className?: string;
  textClass?: string;
  tooltip?: boolean;
  tooltipText?: string;
  tooltipPosition?: TooltipPosition;
  /** false: the layout sets the width, for example a full-width row; true: at most the width of the content. */
  fitContent?: boolean;
}

const ButtonSm: React.FC<ButtonSmProps> = ({
  iconClass = "",
  buttonType = "",
  text = "",
  children,
  onClick = () => {},
  rightSideIcon = "",
  textColor = "text-gray",
  title,
  ariaLabel,
  disabled = false,
  className = "",
  textClass = "",
  tooltip = false,
  tooltipText = "",
  tooltipPosition = "pos-bottom",
  fitContent = true,
}) => {
  const innerContent = children ?? (
    <>
      {iconClass && <span className={clsx("icon icon-size-20", iconClass)} />}
      <p className={clsx(textColor, "text-nowrap text bg text-align-left", textClass)}>
        {text}
      </p>
      {rightSideIcon === 'dropdown' && <svg aria-hidden="true" className="text-white button-sm-caret" width="14" height="14" viewBox="0 0 16 16">
        <path d="M3 6L8 11L13 6" fill="none" stroke="currentColor" strokeWidth="2"/>
      </svg>}
    </>
  );

  const tooltipEl = tooltip && tooltipText && (
    <Tooltip text={tooltipText} position={tooltipPosition} size="bg" />
  );

  if (disabled && tooltip && tooltipText) {
    return (
      <div
        className={clsx("button-sm-group pos-rel flex-inline is-disabled", fitContent && "fit-content")}
        tabIndex={0}
      >
        <button
          disabled
          title={title}
          aria-label={ariaLabel}
          className={clsx("gap-1 br-1 button items-center sm flex-inline text-left items-center text-black", fitContent && "fit-content", buttonType, rightSideIcon === 'dropdown' ? '' : rightSideIcon, className)}
        >
          {innerContent}
        </button>
        {tooltipEl}
      </div>
    );
  }

  return (
    <button
      onClick={onClick}
      title={title}
      aria-label={ariaLabel}
      disabled={disabled}
      className={clsx("button-sm-group gap-1 br-1 button items-center sm flex-inline text-left items-center text-black", fitContent && "fit-content", buttonType, rightSideIcon === 'dropdown' ? '' : rightSideIcon, className)}
    >
      {innerContent}
      {tooltipEl}
    </button>
  );
};

export default ButtonSm;
