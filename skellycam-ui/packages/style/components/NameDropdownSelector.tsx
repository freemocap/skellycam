import React, { useState, useEffect, useId, useRef, useLayoutEffect } from "react";
import { createPortal } from "react-dom";

/** An option as a plain string, or a value with its own label and an optional icon at the right of the label. */
export type NameDropdownOption = string | { value: string; label: string; iconClass?: string; iconLabel?: string };

interface NameDropdownSelectorProps {
  options?: NameDropdownOption[];
  /** Matched on the option's `value`. */
  initialValue?: string;
  /** Gets the option's `value`. */
  onChange?: (value: string) => void;
  className?: string;
  DropdownclassName?: string;
  /** Open the list above the button, for a control near the bottom of the window. */
  dropUp?: boolean;
  /** The id of an element that describes the choice (aria-describedby). */
  describedBy?: string;
  /** The accessible name of the choice. */
  ariaLabel?: string;
  /** Size the button to the widest option, whatever option is selected. */
  fitWidest?: boolean;
}

const asObject = (option: NameDropdownOption) => (typeof option === "string" ? { value: option, label: option } : option);

const NameDropdownSelector: React.FC<NameDropdownSelectorProps> = ({
  options = [],
  initialValue = "",
  onChange,
  className = "",
  DropdownclassName = "",
  dropUp = false,
  describedBy,
  ariaLabel,
  fitWidest = false,
}) => {
  const items = options.map(asObject);
  const [selected, setSelected] = useState(initialValue);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [box, setBox] = useState<{ left: number; width: number; top?: number; bottom?: number; maxHeight: number } | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const listId = useId();
  // A new value from the parent (a reset, or a change that the server refused) shows with no remount.
  useEffect(() => setSelected(initialValue), [initialValue]);

  const selectedItem = items.find((item) => item.value === selected);
  const selectedLabel = selectedItem?.label ?? selected;

  const openList = () => {
    setActive(Math.max(0, items.findIndex((item) => item.value === selected)));
    setOpen(true);
  };

  // The list is a portal with fixed coordinates, so a scrolling dialog body cannot cut it off.
  useLayoutEffect(() => {
    if (!open || !buttonRef.current) return;
    const rect = buttonRef.current.getBoundingClientRect();
    const margin = 8;
    setBox(dropUp
      ? { left: rect.left, width: rect.width, bottom: window.innerHeight - rect.top, maxHeight: rect.top - margin }
      : { left: rect.left, width: rect.width, top: rect.bottom, maxHeight: window.innerHeight - rect.bottom - margin });
  }, [open, dropUp]);

  useEffect(() => {
    if (!open) return;
    const handleClickOutside = (e: MouseEvent) => {
      const target = e.target as Node;
      if (!containerRef.current?.contains(target) && !listRef.current?.contains(target)) setOpen(false);
    };
    // A scroll of the page or of a dialog body moves the button away from the fixed list.
    const close = (e: Event) => { if (!listRef.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", handleClickOutside);
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
    };
  }, [open]);

  useEffect(() => {
    if (open) listRef.current?.querySelector(`[data-index="${active}"]`)?.scrollIntoView?.({ block: "nearest" });
  }, [open, active]);

  const handleSelect = (value: string) => {
    setSelected(value);
    onChange?.(value);
    setOpen(false);
    buttonRef.current?.focus();
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    const last = items.length - 1;
    switch (e.key) {
      case "Escape":
        // Only the list closes: the dialog around it must stay.
        if (!open) return;
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
        return;
      case "ArrowDown":
      case "ArrowUp": {
        e.preventDefault();
        if (!open) { openList(); return; }
        setActive((index) => Math.min(last, Math.max(0, index + (e.key === "ArrowDown" ? 1 : -1))));
        return;
      }
      case "Home":
      case "End":
        if (!open) return;
        e.preventDefault();
        setActive(e.key === "Home" ? 0 : last);
        return;
      case "Enter":
      case " ":
        e.preventDefault();
        if (!open) openList();
        else if (items[active]) handleSelect(items[active].value);
        return;
      case "Tab":
        setOpen(false);
        return;
    }
  };

  const labels = [selectedLabel || "Select...", ...items.map((item) => item.label)];

  return (
    <div ref={containerRef} className={`name-dropdown-selector min-w-0 w-inherit pos-rel inline-block ${className}`}>
      <button
        ref={buttonRef}
        type="button"
        className="flex flex-1 min-w-full flex-1 gap-1 br-1 button sm flex-inline text-left items-center dropdown border-1 border-mid-black"
        onClick={() => (open ? setOpen(false) : openList())}
        onKeyDown={handleKeyDown}
        aria-describedby={describedBy}
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? listId : undefined}
        aria-activedescendant={open ? `${listId}-${active}` : undefined}
      >
        {fitWidest ? (
          // One grid cell holds each option, the others hidden, so the button is as wide as the widest option.
          <span className="name-dropdown-fit">
            {labels.map((text, index) => (
              <p key={index} className="text-gray text md text-align-left text-nowrap" aria-hidden={index === 0 ? undefined : true}>
                {text}
              </p>
            ))}
          </span>
        ) : (
          <p className="text-gray text md text-align-left text-nowrap">
            {selectedLabel || "Select..."}
          </p>
        )}
      </button>

      {open && box && createPortal(
        <div
          ref={listRef}
          id={listId}
          role="listbox"
          aria-label={ariaLabel}
          // The focus stays on the button, so a click does not blur it. The list is outside its dialog in the DOM, so
          // the stop keeps a dialog's click-outside handler (a document listener) from closing the dialog on a pick, and
          // a React ancestor's pointer handler (the settings modal's drag) from taking the press: portal events bubble
          // through the React tree.
          onMouseDown={(e) => { e.preventDefault(); e.stopPropagation(); }}
          onPointerDown={(e) => e.stopPropagation()}
          style={{ left: box.left, top: box.top, bottom: box.bottom, minWidth: box.width, maxHeight: box.maxHeight }}
          className={`name-dropdown-list ${fitWidest ? "fit-widest" : ""} border-1 border-black elevated-sharp flex flex-col p-1 bg-dark br-2 ${DropdownclassName}`}
        >
          <div className="w-full flex flex-col p-1 gap-2 bg-middark br-1">
            {items.map((item, index) => (
              <div
                key={item.value}
                id={`${listId}-${index}`}
                data-index={index}
                role="option"
                aria-selected={item.value === selected}
                onMouseEnter={() => setActive(index)}
                onClick={() => handleSelect(item.value)}
                className={`w-full gap-1 br-1 button sm fit-content flex-inline text-left items-center full-width ${item.value === selected ? "selected" : ""} ${index === active ? "active" : ""}`}
              >
                <p className="text-gray text md text-align-left text-nowrap">{item.label}</p>
                {item.iconClass && (
                  <span className={`icon icon-size-20 ${item.iconClass}`} role="img" aria-label={item.iconLabel} aria-hidden={item.iconLabel ? undefined : true} />
                )}
              </div>
            ))}
          </div>
        </div>,
        document.body,
      )}
    </div>
  );
};

export default NameDropdownSelector;
