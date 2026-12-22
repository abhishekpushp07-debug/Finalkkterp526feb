import * as React from "react"

const FIELDS = 'input:not([type="hidden"]), textarea, select, [contenteditable="true"], [role="combobox"], [role="checkbox"], [role="switch"], [role="radio"]'

// A popup with fields to fill closes only by its X / Cancel / Close: an outside click or Esc never loses a half-filled entry.
export const useCloseGuard = (ref, { lockClose, onInteractOutside, onEscapeKeyDown }) => {
  const own = React.useRef(null)
  const setRef = React.useCallback(node => {
    own.current = node
    if (typeof ref === "function") ref(node)
    else if (ref) ref.current = node
  }, [ref])
  const held = () => lockClose || !!own.current?.querySelector(FIELDS) || !!document.querySelector("[data-keep-dialog]")   // a photo opened over the popup keeps it
  return {
    ref: setRef,
    onInteractOutside: event => { onInteractOutside?.(event); if (held()) event.preventDefault() },
    onEscapeKeyDown: event => { onEscapeKeyDown?.(event); if (held()) event.preventDefault() },
  }
}
