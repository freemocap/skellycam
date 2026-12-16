import React, { useState, useEffect, useRef } from "react";

interface NameDropdownSelectorProps {
  options?: string[];
  initialValue?: string;
  onChange?: (value: string) => void;
  className?: string;
  DropdownclassName?: string;
  /** Open the list above the button, for a control near the bottom of the window. */
  dropUp?: boolean;
  /** The id of an element that describes the choice (aria-describedby). */
  describedBy?: string;
  /** Size the button to the widest option, whatever option is selected. */
  fitWidest?: boolean;
}

const NameDropdownSelector: React.FC<NameDropdownSelectorProps> = ({
  options = [],
  initialValue = "",
  onChange,
  className = "",
  DropdownclassName = "",
  dropUp = false,
  describedBy,
  fitWidest = false,
}) => {
  const [selected, setSelected] = useState(initialValue);
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  // A new value from the parent (a reset, or a change that the server refused) shows with no remount.
  useEffect(() => setSelected(initialValue), [initialValue]);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelect = (option: string) => {
    setSelected(option);
    onChange?.(option);
    setOpen(false);
  };

  return (
    <div ref={containerRef} className={`name-dropdown-selector min-w-0 w-inherit pos-rel inline-block ${className}`}>
      <button
        className="flex flex-1 min-w-full flex-1 gap-1 br-1 button sm flex-inline text-left items-center dropdown border-1 border-mid-black"
        onClick={() => setOpen((prev) => !prev)}
        aria-describedby={describedBy}
      >
        {fitWidest ? (
          // One grid cell holds each option, the others hidden, so the button is as wide as the widest option.
          <span className="name-dropdown-fit">
            {[selected || "Select...", ...options].map((text, index) => (
              <p key={index} className="text-gray text md text-align-left text-nowrap" aria-hidden={index === 0 ? undefined : true}>
                {text}
              </p>
            ))}
          </span>
        ) : (
          <p className="text-gray text md text-align-left text-nowrap">
            {selected || "Select..."}
          </p>
        )}
      </button>

      {open && (
        <div className={`dropdown-container ${dropUp ? "drop-up slide-up mb-1" : "top-30 slide-down"} ${fitWidest ? "fit-widest" : ""} border-1 min-w-full border-black elevated-sharp pos-abs flex flex-col right-0 p-1 bg-dark br-2 z-1 reveal ${DropdownclassName}`}>
          <div className="w-full flex flex-col right-0 p-1 gap-2 bg-middark br-1 z-1">
            {options.map((option, index) => (
              <button
                key={index}
                className={`w-full gap-1 br-1 button sm fit-content flex-inline text-left items-center full-width ${selected === option ? "selected" : ""}`}
                onClick={() => handleSelect(option)}
              >
                <p className="text-gray text md text-align-left text-nowrap">{option}</p>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default NameDropdownSelector;