import React from 'react';
import { CalendarDays, CheckCircle2 } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { shortMonth } from './lenderFormat';

export const LenderMonthBar = ({ months, month, onChange }) => {
  const chips = months.slice(0, 6);
  return (
    <div className="flex flex-wrap items-center gap-2" data-testid="lender-month-bar">
      {chips.map(m => (
        <button key={m.month} type="button" onClick={() => onChange(m.month)} data-testid={`lender-month-chip-${m.month}`}
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-bold transition-colors duration-150 ${m.month === month ? 'border-teal-700 bg-teal-700 text-white shadow-[0_4px_12px_rgba(13,148,136,0.3)]' : 'border-slate-200 bg-white text-slate-700 hover:border-teal-300 hover:bg-teal-50'}`}>
          {m.in_progress && <span className={`h-1.5 w-1.5 rounded-full ${m.month === month ? 'bg-white' : 'bg-amber-500'} animate-pulse`} />}
          {shortMonth(m.month)}
          {m.saved && <CheckCircle2 className="h-3 w-3" />}
        </button>
      ))}
      {months.length > 6 && (
        <Select value={month} onValueChange={onChange}>
          <SelectTrigger className="h-8 w-44 rounded-full bg-white text-xs" data-testid="lender-month-select"><CalendarDays className="mr-1 h-3.5 w-3.5 text-teal-700" /><SelectValue placeholder="Any month" /></SelectTrigger>
          <SelectContent className="max-h-72">{months.map(m => <SelectItem key={m.month} value={m.month}>{m.label}{m.in_progress ? ' · running' : ''}</SelectItem>)}</SelectContent>
        </Select>
      )}
    </div>
  );
};
