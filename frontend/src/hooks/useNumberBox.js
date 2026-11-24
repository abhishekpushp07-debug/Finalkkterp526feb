import { useState } from 'react';

// A number box holding 0 opens empty when it is tapped and stays empty when the user clears it,
// so typed digits never join a leftover 0 (0 + 10000 was read as 1,00,000).
export const useNumberBox = (type, { value, placeholder, readOnly, onFocus, onBlur, onChange }) => {
  const [blank, setBlank] = useState(false);
  if (type !== 'number' || value === undefined) return null;
  const zero = value !== '' && value !== null && Number(value) === 0;
  const hide = blank && zero;
  return {
    value: hide ? '' : value,
    placeholder: hide ? placeholder ?? '0' : placeholder,
    onFocus: (e) => { if (zero && !readOnly) setBlank(true); onFocus?.(e); },
    onChange: (e) => { setBlank(e.target.value === ''); onChange?.(e); },
    // Text the box cannot read as a number counts as nothing, so it is not left on screen either.
    onBlur: (e) => { setBlank(false); if (e.target.validity?.badInput) e.target.value = ''; onBlur?.(e); },
  };
};
