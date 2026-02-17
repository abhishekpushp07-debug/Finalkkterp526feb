import React, { useState, useRef, useEffect } from 'react';
import { Check, ChevronsUpDown, Search, X } from 'lucide-react';

/**
 * MultiSelectDropdown — Reusable multi-select with "Select All", search, and chip display.
 *
 * Props:
 *   options: [{value: string, label: string}]
 *   selected: string[]  (array of selected values)
 *   onChange: (selectedValues: string[]) => void
 *   placeholder?: string
 *   label?: string
 *   allLabel?: string (default "All")
 *   className?: string
 *   searchable?: boolean (default true)
 *   maxDisplay?: number (max chips before "+N more", default 2)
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
  'data-testid': testId,
}) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const ref = useRef(null);

  // Close on outside click
  useEffect(() => {
    const handler = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const filtered = query
    ? options.filter(o => o.label.toLowerCase().includes(query.toLowerCase()))
    : options;

  const allSelected = selected.length === 0; // empty = "All"
  const isSelected = (val) => selected.includes(val);

  const toggleValue = (val) => {
    if (isSelected(val)) {
      onChange(selected.filter(v => v !== val));
    } else {
      onChange([...selected, val]);
    }
  };

  const selectAll = () => onChange([]);
  const clearAll = () => onChange([]);

  // Display text
  const displayText = () => {
    if (allSelected) return allLabel;
    const labels = selected.map(v => options.find(o => o.value === v)?.label || v);
    if (labels.length <= maxDisplay) return labels.join(', ');
    return `${labels.slice(0, maxDisplay).join(', ')} +${labels.length - maxDisplay} more`;
  };

  return (
    <div ref={ref} className={`relative ${className}`} data-testid={testId}>
      <button
        type="button"
        onClick={() => setOpen(!open)}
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

      {open && (
        <div className="absolute z-[9999] mt-1 w-full min-w-[200px] rounded-md border bg-white shadow-lg" style={{ zIndex: 9999 }}>
          {searchable && (
            <div className="p-2 border-b">
              <div className="relative">
                <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
                <input
                  type="text"
                  className="w-full h-7 pl-7 pr-2 text-xs border rounded-sm focus:outline-none focus:ring-1 focus:ring-ring"
                  placeholder="Search..."
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  autoFocus
                  onKeyDown={e => e.key === 'Escape' && setOpen(false)}
                />
              </div>
            </div>
          )}

          <div className="max-h-[220px] overflow-y-auto p-1">
            {/* Select All option */}
            <button
              type="button"
              className={`w-full text-left px-2 py-1.5 rounded-sm text-sm flex items-center gap-2 ${allSelected ? 'bg-teal-50 text-teal-800 font-medium' : 'hover:bg-accent'}`}
              onClick={selectAll}
            >
              <div className={`w-4 h-4 rounded border flex items-center justify-center shrink-0 ${allSelected ? 'bg-teal-600 border-teal-600' : 'border-slate-300'}`}>
                {allSelected && <Check className="w-3 h-3 text-white" />}
              </div>
              <span>{allLabel}</span>
            </button>

            {/* Individual options */}
            {filtered.map(opt => {
              const checked = isSelected(opt.value);
              return (
                <button
                  key={opt.value}
                  type="button"
                  className={`w-full text-left px-2 py-1.5 rounded-sm text-sm flex items-center gap-2 ${checked ? 'bg-blue-50 text-blue-800' : 'hover:bg-accent'}`}
                  onClick={() => toggleValue(opt.value)}
                >
                  <div className={`w-4 h-4 rounded border flex items-center justify-center shrink-0 ${checked ? 'bg-blue-600 border-blue-600' : 'border-slate-300'}`}>
                    {checked && <Check className="w-3 h-3 text-white" />}
                  </div>
                  <span className="truncate">{opt.label}</span>
                </button>
              );
            })}

            {filtered.length === 0 && (
              <p className="text-xs text-center text-muted-foreground py-3">No options found</p>
            )}
          </div>

          <div className="border-t p-1.5 flex justify-between items-center">
            <span className="text-[10px] text-slate-400">{selected.length ? `${selected.length} selected` : 'All selected'}</span>
            <button type="button" className="text-[10px] text-slate-500 hover:text-slate-800" onClick={() => setOpen(false)}>Done</button>
          </div>
        </div>
      )}
    </div>
  );
};

export default MultiSelectDropdown;
