import React, { useState, useEffect, useRef } from "react";

/**
 * Reusable NameDropdownSelector
 * Props:
 * - options: array of strings for the buttons inside dropdown
 * - initialValue: initial selected string
 * - onChange: callback when selection changes
 * - className: additional classes for container
 * - describedBy: the id of a note that describes the choice (`aria-describedby` of the trigger)
 * - fitWidest: the button and the list are as wide as the widest option (the camera settings box, camera-requests.md 1.8)
 */
interface NameDropdownSelectorProps {
  options?: string[];
  initialValue?: string;
  onChange?: (value: string) => void;
  className?: string;
  dropUp?: boolean;
  describedBy?: string;
  fitWidest?: boolean;
}

const NameDropdownSelector: React.FC<NameDropdownSelectorProps> = ({
  options = [],
  initialValue = "",
  onChange,
  className = "",
  dropUp = false,
  describedBy,
  fitWidest = false,
}) => {
  const [selected, setSelected] = useState(initialValue);
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelect = (option: string) => {
    setSelected(option);
    if (onChange) onChange(option);
    setOpen(false);
  };

  return (
    <div
      ref={containerRef}
      className={`name-dropdown-selector pos-rel inline-block ${className}`}
    >
      {/* Trigger button */}
      <button
        className="gap-1 br-1 button sm fit-content flex-inline text-left items-center full-width dropdown border-1 border-mid-black"
        onClick={() => setOpen((prev) => !prev)}
        aria-describedby={describedBy}
      >
        {/* fitWidest: one grid cell holds each option, the others hidden, so the button is as wide as the widest
            option whatever option is selected (camera-requests.md 1.8, ADR-H6MG) */}
        <span style={{ display: "inline-grid" }}>
          {[selected || "Select...", ...(fitWidest ? options : [])].map((text, index) => (
            <p
              key={index}
              className="text-gray text md text-align-left text-nowrap"
              style={index === 0 ? { gridArea: "1 / 1" } : { gridArea: "1 / 1", visibility: "hidden" }}
              aria-hidden={index === 0 ? undefined : true}
            >
              {text}
            </p>
          ))}
        </span>
      </button>

      {/* Dropdown */}
      {open && (
        <div
          className={`left-0 dropdown-container border-1 border-black elevated-sharp pos-abs flex flex-col right-0 p-1 bg-dark br-2 z-1 reveal ${dropUp ? "slide-up mb-1" : "slide-down mt-1"}`}
          style={{ ...(fitWidest ? { minWidth: "max-content" } : {}), ...(dropUp ? { bottom: "100%" } : {}) }}
        >
          <div className="flex flex-col right-0 p-1 gap-2 bg-middark br-1 z-1">
            {options.map((option, index) => (
              <button
                key={index}
                className={`gap-1 br-1 button sm fit-content flex-inline text-left items-center full-width ${
                  selected === option ? "selected" : ""
                }`}
                onClick={() => handleSelect(option)}
              >
                <p className="text-gray text md text-align-left text-nowrap">
                  {option}
                </p>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default NameDropdownSelector;
