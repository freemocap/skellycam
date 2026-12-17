import React, { useState, useEffect } from "react";

interface SegmentedControlOption {
  label: string;
  value: string;
  iconClass?: string;
  /** The option shows but cannot be picked; dimmed by colour. */
  disabled?: boolean;
}

interface SegmentedControlProps {
  options: SegmentedControlOption[];
  defaultValue?: string;
  onChange?: (value: string) => void;
  className?: string;
  size?: "sm" | "md";
  value?: string;
  /** The id of the text that describes the control, for example why an option is disabled. */
  describedBy?: string;
}

const SegmentedControl: React.FC<SegmentedControlProps> = ({
  options,
  defaultValue,
  onChange,
  className = "",
  size = "md",
  value: controlledValue,
  describedBy,
}) => {
  const isControlled = controlledValue !== undefined;
  const [activeValue, setActiveValue] = useState(
    isControlled ? controlledValue : defaultValue || options[0]?.value
  );

  useEffect(() => {
    if (isControlled && controlledValue !== activeValue) {
      setActiveValue(controlledValue);
    }
  }, [controlledValue, isControlled, activeValue]);

  const handleClick = (value: string) => {
    if (!isControlled) {
      setActiveValue(value);
    }
    if (onChange) onChange(value);
  };

  const textSizeClass = size === "sm" ? "sm" : "md";

  return (
    <div
      className={`segmented-control-container br-1-1 gap-1 p-1 bg-middark flex flex-row main-segmented-control ${className}`}
      role="group"
      aria-describedby={describedBy}
    >
      {options.map((option) => (
        <button
          key={option.value}
          className={`segmented-control-button justify-center button pl-2 pr-2 gap-1 br-1 flex-inline items-center ${
            activeValue === option.value
              ? "active text-white bg-dark"
              : "idle text-gray"
          }${option.disabled ? " disabled" : ""}`}
          disabled={option.disabled}
          onClick={() => handleClick(option.value)}
        >
          {option.iconClass && <i className={option.iconClass} />}
          <p className={`${textSizeClass} text text-center p-1`}>
            {option.label}
          </p>
        </button>
      ))}
    </div>
  );
};

export default SegmentedControl;
