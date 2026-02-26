import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Search, X, ChevronDown, Check } from 'lucide-react';

/**
 * SearchableSelect — Debounced type-to-search dropdown
 * Props:
 *   options: [{ value, label, subtitle? }] — full list for small datasets
 *   onSearch: async (query) => [{ value, label }] — for large datasets (server search)
 *   value: string | string[] — selected value(s)
 *   onChange: (value) => void
 *   placeholder: string
 *   multiple: boolean — multi-select mode
 *   disabled: boolean
 *   className: string
 *   testId: string
 */
export const SearchableSelect = ({
  options = null,
  onSearch = null,
  value,
  onChange,
  placeholder = 'Select...',
  multiple = false,
  disabled = false,
  className = '',
  testId = 'searchable-select',
}) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [filtered, setFiltered] = useState([]);
  const [loading, setLoading] = useState(false);
  const ref = useRef(null);
  const inputRef = useRef(null);
  const debounceRef = useRef(null);

  // Close on outside click
  useEffect(() => {
    const handler = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  // Filter/search
  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      if (onSearch && query.length >= 1) {
        setLoading(true);
        try {
          const results = await onSearch(query);
          setFiltered(results);
        } catch { setFiltered([]); }
        finally { setLoading(false); }
      } else if (options) {
        const q = query.toLowerCase();
        setFiltered(q ? options.filter(o =>
          o.label?.toLowerCase().includes(q) || o.subtitle?.toLowerCase().includes(q)
        ).slice(0, 100) : options.slice(0, 100));
      }
    }, onSearch ? 300 : 50);
    return () => { if (debounceRef.current) clearTimeout(debounceRef.current); };
  }, [query, options, onSearch]);

  // Init filtered list when options change
  useEffect(() => {
    if (options && !query) setFiltered(options.slice(0, 100));
  }, [options]);

  const getLabel = useCallback((val) => {
    if (!val) return '';
    const all = options || filtered;
    const found = all.find(o => o.value === val);
    return found?.label || val;
  }, [options, filtered]);

  const handleSelect = (val) => {
    if (multiple) {
      const arr = Array.isArray(value) ? value : [];
      onChange(arr.includes(val) ? arr.filter(v => v !== val) : [...arr, val]);
    } else {
      onChange(val);
      setOpen(false);
      setQuery('');
    }
  };

  const selectedLabels = multiple
    ? (Array.isArray(value) ? value : []).map(v => getLabel(v)).filter(Boolean)
    : [];

  return (
    <div ref={ref} className={`relative ${className}`} data-testid={testId}>
      {/* Trigger */}
      <button
        type="button"
        disabled={disabled}
        className={`flex items-center justify-between w-full h-9 px-3 border border-slate-200 rounded-md bg-white text-sm text-left hover:border-slate-300 focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-400 disabled:opacity-50 disabled:cursor-not-allowed ${open ? 'border-sky-400 ring-2 ring-sky-500/20' : ''}`}
        onClick={() => { if (!disabled) { setOpen(!open); setTimeout(() => inputRef.current?.focus(), 50); } }}
        data-testid={`${testId}-trigger`}
      >
        <span className="truncate text-slate-700">
          {multiple ? (selectedLabels.length ? `${selectedLabels.length} selected` : placeholder) : (value ? getLabel(value) : placeholder)}
        </span>
        <ChevronDown className={`w-4 h-4 text-slate-400 shrink-0 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>

      {/* Dropdown */}
      {open && (
        <div className="absolute z-50 mt-1 w-full bg-white border border-slate-200 rounded-lg shadow-lg max-h-60 overflow-hidden" data-testid={`${testId}-dropdown`}>
          {/* Search input */}
          <div className="p-2 border-b border-slate-100">
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
              <input
                ref={inputRef}
                type="text"
                className="w-full h-8 pl-8 pr-8 text-sm border border-slate-200 rounded-md focus:outline-none focus:border-sky-400"
                placeholder="Type to search..."
                value={query}
                onChange={e => setQuery(e.target.value)}
                data-testid={`${testId}-search`}
              />
              {query && (
                <button className="absolute right-2 top-1/2 -translate-y-1/2" onClick={() => setQuery('')}>
                  <X className="w-3.5 h-3.5 text-slate-400" />
                </button>
              )}
            </div>
          </div>

          {/* Options */}
          <div className="overflow-y-auto max-h-48">
            {loading ? (
              <div className="py-4 text-center text-sm text-slate-400">Searching...</div>
            ) : filtered.length === 0 ? (
              <div className="py-4 text-center text-sm text-slate-400">No results</div>
            ) : (
              filtered.map(opt => {
                const isSelected = multiple ? (Array.isArray(value) && value.includes(opt.value)) : value === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    className={`flex items-center w-full px-3 py-2 text-sm text-left hover:bg-slate-50 ${isSelected ? 'bg-sky-50 text-sky-700' : 'text-slate-700'}`}
                    onClick={() => handleSelect(opt.value)}
                    data-testid={`${testId}-option-${opt.value}`}
                  >
                    {multiple && (
                      <div className={`w-4 h-4 mr-2 rounded border shrink-0 flex items-center justify-center ${isSelected ? 'bg-sky-500 border-sky-500' : 'border-slate-300'}`}>
                        {isSelected && <Check className="w-3 h-3 text-white" />}
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <span className="block truncate">{opt.label}</span>
                      {opt.subtitle && <span className="block text-xs text-slate-400 truncate">{opt.subtitle}</span>}
                    </div>
                    {!multiple && isSelected && <Check className="w-4 h-4 text-sky-500 shrink-0" />}
                  </button>
                );
              })
            )}
          </div>

          {/* Clear */}
          {value && !multiple && (
            <div className="border-t border-slate-100 p-1.5">
              <button type="button" className="w-full text-xs text-slate-400 hover:text-red-500 py-1" onClick={() => { onChange(''); setOpen(false); }}>
                Clear selection
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default SearchableSelect;
