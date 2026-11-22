import React, { useMemo, useState } from 'react';
import { Check, ChevronsUpDown, Search } from 'lucide-react';
import { Popover, PopoverContent, PopoverTrigger } from '../ui/popover';

// One searchable list for the PC form (site, officer). options: [{ id, label, sub }]
export const SearchPick = ({ value, options, onChange, placeholder, searchHint = 'Naam likh kar khojiye...', emptyText = 'Kuch nahi mila', testId, footer, disabled }) => {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState('');
  const chosen = options.find(o => o.id === value);
  const shown = useMemo(() => {
    const word = q.trim().toLowerCase();
    return (word ? options.filter(o => `${o.label} ${o.sub || ''}`.toLowerCase().includes(word)) : options).slice(0, 200);
  }, [options, q]);
  const pick = id => { onChange(id); setOpen(false); setQ(''); };
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button type="button" disabled={disabled} data-testid={testId}
          className="flex h-11 w-full items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-left text-sm transition-colors hover:border-teal-500 disabled:opacity-60">
          <span className={`min-w-0 truncate ${chosen ? 'font-semibold text-slate-900' : 'text-slate-400'}`}>{chosen ? chosen.label : placeholder}</span>
          <ChevronsUpDown className="h-4 w-4 shrink-0 text-slate-400" />
        </button>
      </PopoverTrigger>
      <PopoverContent align="start" className="w-[min(92vw,380px)] p-0">
        <div className="flex items-center gap-2 border-b border-slate-200 px-3">
          <Search className="h-4 w-4 text-slate-400" />
          <input autoFocus value={q} onChange={e => setQ(e.target.value)} placeholder={searchHint} data-testid={`${testId}-search`}
            className="h-10 w-full bg-transparent text-sm outline-none" />
        </div>
        <div className="max-h-64 overflow-y-auto py-1" data-testid={`${testId}-list`}>
          {shown.map(o => (
            <button key={o.id} type="button" onClick={() => pick(o.id)} data-testid={`${testId}-option-${o.id}`}
              className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-sm hover:bg-teal-50">
              <span className="min-w-0"><span className="block truncate font-semibold text-slate-800">{o.label}</span>
                {o.sub && <span className="block truncate text-xs text-slate-500">{o.sub}</span>}</span>
              {o.id === value && <Check className="h-4 w-4 shrink-0 text-teal-600" />}
            </button>
          ))}
          {!shown.length && <p className="px-3 py-4 text-center text-sm text-slate-500" data-testid={`${testId}-empty`}>{emptyText}</p>}
        </div>
        {footer && <div className="border-t border-slate-200 p-2">{footer({ query: q.trim(), close: () => { setOpen(false); setQ(''); } })}</div>}
      </PopoverContent>
    </Popover>
  );
};
