import React, { useState, useRef, useEffect } from 'react';
import ReactDOM from 'react-dom';
import { Check, ChevronsUpDown, Search } from 'lucide-react';

/**
 * MultiSelectDropdown — Reusable multi-select with "Select All", search, and chip display.
 * Uses React Portal for the dropdown so it NEVER gets clipped by parent overflow:hidden.
 *
 * Props:
 *   options: [{value: string, label: string}]
 *   selected: string[]  (array of selected values)
 *   onChange: (selectedValues: string[]) => void
 *   placeholder?: string
 *   allLabel?: string (default "All")
 *   className?: string
 *   searchable?: boolean (default true)
 *   maxDisplay?: number (max chips before "+N more", default 2)
 *   onSearch?: async (query) => [{value,label}] — typing searches the whole master list on the server
 *   data-testid?: string
 */
export const MultiSelectDropdown = ({
  options = [],
  selected = [],
  onChange,
  placeholder = 'Select...',
  allLabel = 'All',
  className = '',
  searchable = true,
  maxDisplay = 2,
  onSearch,
  'data-testid': testId,
}) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [remote, setRemote] = useState(null);
  const [searching, setSearching] = useState(false);
  const labels = useRef(new Map());
  options.forEach(o => labels.current.set(o.value, o.label));
  const [dropdownPos, setDropdownPos] = useState({ top: 0, left: 0, width: 0 });
  const triggerRef = useRef(null);
  const dropdownRef = useRef(null);

  // Calculate position and open
  const handleOpen = () => {
    if (!open && triggerRef.current) {
      const rect = triggerRef.current.getBoundingClientRect();
      setDropdownPos({
        top: rect.bottom + window.scrollY + 2,
        left: rect.left + window.scrollX,
        width: Math.max(rect.width, 200),
      });
    }
    setOpen(prev => !prev);
  };

  // Close on outside click
  useEffect(() => {
    if (!open) return;
    const handler = (e) => {
      if (
        triggerRef.current && !triggerRef.current.contains(e.target) &&
        dropdownRef.current && !dropdownRef.current.contains(e.target)
      ) {
        setOpen(false);
        setQuery('');
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, [open]);

  // Recalculate on scroll/resize while open
  useEffect(() => {
    if (!open) return;
    const update = () => {
      if (triggerRef.current) {
        const rect = triggerRef.current.getBoundingClientRect();
        setDropdownPos({
          top: rect.bottom + window.scrollY + 2,
          left: rect.left + window.scrollX,
          width: Math.max(rect.width, 200),
        });
      }
    };
    window.addEventListener('scroll', update, true);
    window.addEventListener('resize', update);
    return () => {
      window.removeEventListener('scroll', update, true);
      window.removeEventListener('resize', update);
    };
  }, [open]);

  // Server search: the first page of the list shows at once, typing finds anything in the master.
  useEffect(() => {
    const q = query.trim();
    if (!onSearch || !open || !q) { setRemote(null); setSearching(false); return undefined; }
    let live = true;
    setSearching(true);
    const t = setTimeout(() => {
      onSearch(q).then(rows => { if (!live) return; rows.forEach(o => labels.current.set(o.value, o.label)); setRemote(rows); })
        .catch(() => live && setRemote([])).finally(() => live && setSearching(false));
    }, 250);
    return () => { live = false; clearTimeout(t); };
  }, [query, open, onSearch]);

  const chosenElsewhere = selected.filter(v => !options.some(o => o.value === v)).map(v => ({ value: v, label: labels.current.get(v) || v }));
  const filtered = remote ?? (query
    ? options.filter(o => o.label.toLowerCase().includes(query.toLowerCase()))
    : [...chosenElsewhere, ...options]);

  const allSelected = selected.length === 0;
  const isSelected = (val) => selected.includes(val);

  const toggleValue = (val) => {
    onChange(isSelected(val) ? selected.filter(v => v !== val) : [...selected, val]);
  };

  const selectAll = () => { onChange([]); };
  const clearAll = () => { onChange([]); };

  const displayText = () => {
    if (allSelected) return allLabel;
    const names = selected.map(v => labels.current.get(v) || v);
    if (names.length <= maxDisplay) return names.join(', ');
    return `${names.slice(0, maxDisplay).join(', ')} +${names.length - maxDisplay} more`;
  };

  const dropdown = open ? (
    <div
      ref={dropdownRef}
      style={{
        position: 'absolute',
        top: dropdownPos.top,
        left: dropdownPos.left,
        width: dropdownPos.width,
        zIndex: 99999,
        background: '#fff',
        border: '1px solid #e2e8f0',
        borderRadius: 8,
        boxShadow: '0 8px 32px rgba(0,0,0,0.14), 0 2px 8px rgba(0,0,0,0.08)',
        overflow: 'hidden',
      }}
    >
      {searchable && (
        <div style={{ padding: '8px', borderBottom: '1px solid #f1f5f9' }}>
          <div style={{ position: 'relative' }}>
            <Search style={{ position: 'absolute', left: 8, top: '50%', transform: 'translateY(-50%)', width: 12, height: 12, color: '#94a3b8' }} />
            <input
              type="text"
              style={{ width: '100%', height: 28, paddingLeft: 26, paddingRight: 8, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 6, outline: 'none', boxSizing: 'border-box', background: '#f8fafc' }}
              placeholder={onSearch ? 'Naam likhkar khojiye...' : 'Search...'}
              data-testid={testId ? `${testId}-search` : undefined}
              value={query}
              onChange={e => setQuery(e.target.value)}
              autoFocus
              onKeyDown={e => { if (e.key === 'Escape') { setOpen(false); setQuery(''); } }}
            />
          </div>
        </div>
      )}

      <div style={{ maxHeight: 220, overflowY: 'auto', padding: '4px' }}>
        {/* Select All */}
        <button
          type="button"
          onClick={selectAll}
          style={{
            width: '100%', textAlign: 'left', padding: '6px 8px',
            borderRadius: 6, border: 'none', cursor: 'pointer',
            display: 'flex', alignItems: 'center', gap: 8, fontSize: 13,
            background: allSelected ? 'rgba(13,148,136,0.08)' : 'transparent',
            color: allSelected ? '#0d9488' : '#334155',
            fontWeight: allSelected ? 700 : 400,
          }}
        >
          <div style={{
            width: 14, height: 14, borderRadius: 4, border: `1.5px solid ${allSelected ? '#0d9488' : '#cbd5e1'}`,
            display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
            background: allSelected ? '#0d9488' : '#fff',
          }}>
            {allSelected && <Check style={{ width: 9, height: 9, color: '#fff' }} />}
          </div>
          <span>{allLabel}</span>
        </button>

        {/* Options */}
        {filtered.map(opt => {
          const checked = isSelected(opt.value);
          return (
            <button
              key={opt.value}
              type="button"
              data-testid={testId ? `${testId}-option-${opt.value}` : undefined}
              onClick={() => toggleValue(opt.value)}
              style={{
                width: '100%', textAlign: 'left', padding: '6px 8px',
                borderRadius: 6, border: 'none', cursor: 'pointer',
                display: 'flex', alignItems: 'center', gap: 8, fontSize: 13,
                background: checked ? 'rgba(37,99,235,0.06)' : 'transparent',
                color: checked ? '#1d4ed8' : '#334155',
                fontWeight: checked ? 600 : 400,
              }}
              onMouseEnter={e => { if (!checked) e.currentTarget.style.background = '#f8fafc'; }}
              onMouseLeave={e => { if (!checked) e.currentTarget.style.background = 'transparent'; }}
            >
              <div style={{
                width: 14, height: 14, borderRadius: 4, border: `1.5px solid ${checked ? '#2563eb' : '#cbd5e1'}`,
                display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
                background: checked ? '#2563eb' : '#fff',
              }}>
                {checked && <Check style={{ width: 9, height: 9, color: '#fff' }} />}
              </div>
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{opt.label}</span>
            </button>
          );
        })}

        {searching && (
          <p style={{ fontSize: 12, color: '#94a3b8', textAlign: 'center', padding: '12px 0', margin: 0 }} data-testid={testId ? `${testId}-searching` : undefined}>Khoj rahe hain...</p>
        )}
        {!searching && filtered.length === 0 && (
          <p style={{ fontSize: 12, color: '#94a3b8', textAlign: 'center', padding: '12px 0', margin: 0 }}>Kuch nahi mila</p>
        )}
      </div>

      {/* Footer */}
      <div style={{ borderTop: '1px solid #f1f5f9', padding: '6px 10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: 10, color: '#94a3b8' }}>
          {selected.length ? `${selected.length} selected` : 'All selected'}
        </span>
        <button
          type="button"
          onClick={() => { setOpen(false); setQuery(''); }}
          style={{ fontSize: 10, color: '#64748b', background: 'none', border: 'none', cursor: 'pointer', fontWeight: 600, padding: '2px 6px', borderRadius: 4 }}
        >
          Done
        </button>
      </div>
    </div>
  ) : null;

  return (
    <div ref={triggerRef} className={`relative ${className}`} data-testid={testId}>
      <button
        type="button"
        onClick={handleOpen}
        className="flex h-9 w-full items-center justify-between rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-1 focus:ring-ring"
      >
        <span className={`truncate text-left ${allSelected ? 'text-muted-foreground' : 'text-slate-800'}`}>
          {displayText()}
        </span>
        <div className="flex items-center gap-1 shrink-0 ml-1">
          {selected.length > 0 && (
            <span
              className="flex items-center justify-center w-4 h-4 rounded-full bg-teal-100 text-teal-700 text-[10px] font-bold cursor-pointer hover:bg-red-100 hover:text-red-700"
              onClick={(e) => { e.stopPropagation(); clearAll(); }}
              title="Clear selection"
            >
              {selected.length}
            </span>
          )}
          <ChevronsUpDown className="h-3.5 w-3.5 text-muted-foreground" />
        </div>
      </button>

      {/* Dropdown rendered via portal — completely outside parent DOM, bypasses overflow:hidden */}
      {open && ReactDOM.createPortal(dropdown, document.body)}
    </div>
  );
};

export default MultiSelectDropdown;
