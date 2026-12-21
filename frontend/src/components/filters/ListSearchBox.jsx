// A list's search box: the list follows half a second after the last key (Enter: at once); clearing the box shows everything again.
import React, { useEffect, useRef, useState } from 'react';

export const ListSearchBox = ({ value = '', onSearch, placeholder, label, testId }) => {
  const [text, setText] = useState(value);
  const send = useRef(onSearch);
  send.current = onSearch;
  useEffect(() => { setText(value); }, [value]);
  useEffect(() => {
    if (text.trim() === value) return undefined;
    const wait = setTimeout(() => send.current(text.trim()), 500);
    return () => clearTimeout(wait);
  }, [text, value]);
  return <input type="search" value={text} placeholder={placeholder} aria-label={label} data-testid={testId}
    onChange={e => setText(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') send.current(text.trim()); }}
    style={{ height: 36, padding: '0 10px', fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, background: '#fff', color: '#334155', outline: 'none', minWidth: 0, width: '100%' }} />;
};
