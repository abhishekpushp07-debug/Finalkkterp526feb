import React, { useState } from 'react';
import { ChevronDown, ChevronUp, SlidersHorizontal } from 'lucide-react';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Button } from '../components/ui/button';

/**
 * AdvancedFilters — Collapsible optional filter section for reports & ledgers.
 * Props:
 *   filters: object — current filter state
 *   onChange: (key, value) => void
 *   config: array of filter definitions:
 *     { key, label, type: 'select'|'date'|'text'|'number', options?: [{value,label}], placeholder? }
 *   onApply: () => void — callback when Apply is clicked
 */
export const AdvancedFilters = ({ filters, onChange, config = [], onApply }) => {
  const [open, setOpen] = useState(false);

  if (!config.length) return null;

  const activeCount = config.filter(c => filters[c.key] && filters[c.key] !== '' && filters[c.key] !== 'all').length;

  return (
    <div className="bg-white border border-slate-200 rounded-xl overflow-hidden" data-testid="advanced-filters">
      <button
        type="button"
        className="flex items-center justify-between w-full px-4 py-2.5 text-sm hover:bg-slate-50 transition-colors"
        onClick={() => setOpen(!open)}
        data-testid="advanced-filters-toggle"
      >
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="w-4 h-4 text-slate-400" />
          <span className="font-medium text-slate-700">Advanced Filters</span>
          {activeCount > 0 && (
            <span className="px-1.5 py-0.5 rounded-full bg-sky-100 text-sky-700 text-xs font-medium">{activeCount}</span>
          )}
        </div>
        {open ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
      </button>

      {open && (
        <div className="px-4 pb-4 pt-1 border-t border-slate-100">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
            {config.map(c => (
              <div key={c.key}>
                <label className="text-xs text-slate-500 block mb-1">{c.label}</label>
                {c.type === 'select' ? (
                  <Select value={filters[c.key] || 'all'} onValueChange={v => onChange(c.key, v === 'all' ? '' : v)}>
                    <SelectTrigger className="h-8 text-xs"><SelectValue placeholder={c.placeholder || 'All'} /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All</SelectItem>
                      {(c.options || []).map(o => <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}
                    </SelectContent>
                  </Select>
                ) : c.type === 'date' ? (
                  <Input type="date" className="h-8 text-xs" value={filters[c.key] || ''} onChange={e => onChange(c.key, e.target.value)} />
                ) : c.type === 'number' ? (
                  <Input type="number" className="h-8 text-xs" placeholder={c.placeholder} value={filters[c.key] || ''} onChange={e => onChange(c.key, e.target.value)} />
                ) : (
                  <Input className="h-8 text-xs" placeholder={c.placeholder || 'Search...'} value={filters[c.key] || ''} onChange={e => onChange(c.key, e.target.value)} />
                )}
              </div>
            ))}
          </div>
          <div className="flex justify-end gap-2 mt-3">
            <Button size="sm" variant="ghost" className="h-7 text-xs" onClick={() => {
              config.forEach(c => onChange(c.key, ''));
            }}>Clear All</Button>
            {onApply && <Button size="sm" className="h-7 text-xs" onClick={onApply}>Apply Filters</Button>}
          </div>
        </div>
      )}
    </div>
  );
};

export default AdvancedFilters;
