import React, { useState, useEffect, useRef, useCallback } from 'react';
import ReactDOM from 'react-dom';
import { Search, X, ChevronDown, Check, Loader2 } from 'lucide-react';
import { cn } from '../lib/utils';
import axios from '../services/managedAxios';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

/**
 * ServerSelect — Drop-in replacement for Shadcn Select with server-side search.
 * Loads initial options from backend on mount. Debounced server-side search on type.
 * 
 * Props:
 *   endpoint: string — API path (e.g., '/api/masters/smart/parties')
 *   params: object — Extra query params (e.g., { party_type: 'supplier' })
 *   responseKey: string — Key in response to get options array (e.g., 'parties')
 *   labelKey: string — Field to display (default: 'name')
 *   valueKey: string — Field for value (default: 'id')
 *   subtitleKey: string — Optional field for subtitle (e.g., 'party_type')
 *   value: string — Current selected value
 *   onValueChange: (value: string) => void — Callback
 *   placeholder: string
 *   disabled: boolean
 *   testId: string
 *   className: string
 *   initialOptions: array — Pre-loaded options to avoid initial fetch
 */
export const ServerSelect = ({
  endpoint,
  params = {},
  responseKey = 'parties',
  labelKey = 'name',
  valueKey = 'id',
  subtitleKey,
  value,
  onValueChange,
  onSelect,
  placeholder = 'Select...',
  disabled = false,
  testId = 'server-select',
  className,
  initialOptions,
  initialLabel = '',   // Label to show immediately in edit mode before async resolve
}) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [options, setOptions] = useState(initialOptions || []);
  const [loading, setLoading] = useState(false);
  const [selectedLabel, setSelectedLabel] = useState(initialLabel || '');
  const ref = useRef(null);
  const inputRef = useRef(null);
  const debounceRef = useRef(null);
  const mountedRef = useRef(false);
  const requestVersion = useRef(0);

  const [dropdownPos, setDropdownPos] = useState({ top: 0, left: 0, width: 0 });
  const triggerRef = useRef(null);
  const [insideDialog, setInsideDialog] = useState(false);
  const labelsRef = useRef(new Map());

  // Close on outside click
  useEffect(() => {
    const handler = (e) => {
      if (ref.current && !ref.current.contains(e.target)) {
        // Also check if click is inside the portal dropdown
        const portal = document.getElementById('server-select-portal-' + testId);
        if (portal && portal.contains(e.target)) return;
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [testId]);

  // Load initial options on mount
  useEffect(() => {
    if (initialOptions) {
      setOptions(initialOptions);
      return;
    }
    loadOptions('');
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint, JSON.stringify(params)]);

  // Resolve selected label — use initialLabel immediately if provided, then refine from options
  useEffect(() => {
    // eslint-disable-next-line react-hooks/exhaustive-deps
    if (!value) { setSelectedLabel(''); return; }
    const found = options.find(o => o[valueKey] === value);
    if (found) { setSelectedLabel(found[labelKey]); return; }
    // Show initialLabel immediately while async resolve runs
    if (initialLabel && !selectedLabel) setSelectedLabel(initialLabel);
    // A selected item can leave the first server page. Do not refetch that same
    // page in an effect that depends on options: that creates an endless loop.
    setSelectedLabel(labelsRef.current.get(value) || initialLabel || value);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value, options]);

  const loadOptions = useCallback(async (searchStr) => {
    const version = ++requestVersion.current;
    setLoading(true);
    try {
      const qp = { ...params, limit: 30 };
      if (searchStr) qp.search = searchStr;
      // eslint-disable-next-line react-hooks/exhaustive-deps
      const res = await api.get(endpoint, { params: qp });
      if (version !== requestVersion.current) return [];
      // eslint-disable-next-line react-hooks/exhaustive-deps
      const items = res.data?.[responseKey] || [];
      items.forEach(item => labelsRef.current.set(item[valueKey], item[labelKey] || item[valueKey]));
      setOptions(items);
      return items;
    } catch {
      if (version === requestVersion.current) setOptions([]);
      return [];
    } finally {
      if (version === requestVersion.current) setLoading(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint, JSON.stringify(params), responseKey]);
 // eslint-disable-next-line react-hooks/exhaustive-deps

  // eslint-disable-next-line react-hooks/exhaustive-deps
  // Debounced search
  useEffect(() => {
    if (!mountedRef.current) { mountedRef.current = true; return; }
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      loadOptions(query);
    }, 200);
    return () => { if (debounceRef.current) clearTimeout(debounceRef.current); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query]);

  const handleSelect = (val) => {
    onValueChange(val);
    const found = options.find(o => o[valueKey] === val);
    if (found) { setSelectedLabel(found[labelKey]); onSelect?.(found); }
    setOpen(false);
    setQuery('');
  };

  const handleOpen = () => {
    if (disabled) return;
    // Calculate position from trigger
    if (triggerRef.current) {
      setInsideDialog(!!triggerRef.current.closest('[role="dialog"]'));
      const rect = triggerRef.current.getBoundingClientRect();
      setDropdownPos({ top: rect.bottom + 4, left: rect.left, width: rect.width });
    }
    setOpen(true);
    setQuery('');
    loadOptions('');
    setTimeout(() => inputRef.current?.focus(), 50);
  };

  // Recalculate position on scroll
  useEffect(() => {
    if (!open) return;
    const onScroll = () => {
      if (triggerRef.current) {
        const rect = triggerRef.current.getBoundingClientRect();
        setDropdownPos({ top: rect.bottom + 4, left: rect.left, width: rect.width });
      }
    };
    window.addEventListener('scroll', onScroll, true);
    return () => window.removeEventListener('scroll', onScroll, true);
  }, [open]);

  return (
    <div ref={ref} className={cn('relative', className)} data-testid={testId}>
      {/* Trigger — matches Shadcn SelectTrigger style */}
      <button
        ref={triggerRef}
        type="button"
        disabled={disabled}
        onClick={handleOpen}
        className={cn(
          'flex h-9 w-full items-center justify-between whitespace-nowrap rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm ring-offset-background focus:outline-none focus:ring-1 focus:ring-ring disabled:cursor-not-allowed disabled:opacity-50',
          !value && 'text-muted-foreground',
          open && 'ring-1 ring-ring',
        )}
        data-testid={`${testId}-trigger`}
      >
        <span className="line-clamp-1 text-left">
          {value ? selectedLabel || value : placeholder}
        </span>
        <ChevronDown className={cn('h-4 w-4 opacity-50 shrink-0 ml-2 transition-transform', open && 'rotate-180')} />
      </button>

      {/* Dropdown — rendered as Portal to escape stacking context */}
      {open && ReactDOM.createPortal(
        <div
          id={'server-select-portal-' + testId}
          style={{ position: insideDialog ? 'absolute' : 'fixed', top: insideDialog ? '100%' : dropdownPos.top, left: insideDialog ? 0 : dropdownPos.left, width: insideDialog ? '100%' : dropdownPos.width, zIndex: 9999, pointerEvents: 'auto' }}
          className="min-w-[8rem] rounded-md border bg-popover text-popover-foreground shadow-md"
          data-testid={`${testId}-dropdown`}
        >
          {/* Search */}
          <div className="px-2 pt-2 pb-1 border-b border-slate-100 sticky top-0 bg-popover z-10">
            <div className="relative">
              <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <input
                ref={inputRef}
                type="text"
                className="w-full h-7 pl-7 pr-7 text-xs border border-input rounded-sm bg-background focus:outline-none focus:ring-1 focus:ring-ring"
                placeholder="Search..."
                value={query}
                onChange={(e) => { requestVersion.current += 1; setOptions([]); setLoading(true); setQuery(e.target.value); }}
                onKeyDown={(e) => e.stopPropagation()}
                data-testid={`${testId}-search`}
              />
              {query && (
                <button type="button" data-testid={`${testId}-clear-search`} className="absolute right-2 top-1/2 -translate-y-1/2" onClick={() => setQuery('')}>
                  <X className="h-3 w-3 text-muted-foreground" />
                </button>
              )}
            </div>
          </div>

          {/* Options */}
          <div className="p-1 overflow-y-auto max-h-[200px]">
            {loading ? (
              <div className="flex items-center justify-center py-4">
                <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
              </div>
            ) : options.length === 0 ? (
              <div className="py-3 text-center text-xs text-muted-foreground">
                {query ? 'No results found' : 'No options available'}
              </div>
            ) : (
              options.map((opt) => {
                const isSelected = opt[valueKey] === value;
                const label = opt[labelKey] || opt[valueKey];
                const subtitle = subtitleKey ? opt[subtitleKey] : null;
                return (
                  <button
                    key={opt[valueKey]}
                    type="button"
                    className={cn(
                      'relative flex w-full cursor-default select-none items-center rounded-sm py-1.5 pl-2 pr-8 text-sm outline-none hover:bg-accent hover:text-accent-foreground',
                      isSelected && 'bg-accent'
                    )}
                    onClick={() => handleSelect(opt[valueKey])}
                    data-testid={`${testId}-option-${opt[valueKey]}`}
                  >
                    <div className="flex-1 min-w-0 text-left">
                      <span className="block truncate">{label}</span>
                      {subtitle && (
                        <span className="block text-xs text-muted-foreground truncate capitalize">
                          {String(subtitle).replace(/_/g, ' ')}
                        </span>
                      )}
                    </div>
                    {isSelected && (
                      <span className="absolute right-2 flex h-3.5 w-3.5 items-center justify-center">
                        <Check className="h-4 w-4" />
                      </span>
                    )}
                  </button>
                );
              })
            )}
          </div>

          {/* Clear */}
          {value && (
            <div className="border-t border-slate-100 p-1">
              <button
                type="button"
                className="w-full text-xs text-muted-foreground hover:text-destructive py-1 rounded-sm hover:bg-accent"
                onClick={() => { onValueChange(''); setOpen(false); }}
                data-testid={`${testId}-clear`}
              >
                Clear selection
              </button>
            </div>
          )}
        </div>,
        insideDialog ? ref.current : document.body
      )}
    </div>
  );
};

export default ServerSelect;
