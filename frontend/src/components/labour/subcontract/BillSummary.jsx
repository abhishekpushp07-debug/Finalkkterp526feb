import React from 'react';
import { Loader2 } from 'lucide-react';
import { formatCurrency } from '../../../services/api';

const ROWS = [['entries', 'Entries (kaam + haazri)'], ['fixed', 'Fixed (milestone / kist)'], ['subtotal', 'Kul'], ['katauti_before', 'Katauti (GST se pehle)', '-'],
  ['taxable', 'GST se pehle ki rakam'], ['gst', 'GST', '+'], ['katauti_after', 'Katauti (GST ke baad)', '-'], ['grand_total', 'Bill ki rakam'],
  ['retention', 'Retention roka', '-'], ['payable', 'Abhi dena (payable)']];

// The server's own numbers for the bill as it stands (same code as the save).
export const BillSummary = ({ totals, error, busy }) => (
  <div className="rounded-xl border border-slate-200 bg-white p-3" data-testid="scb-summary">
    {busy && <Loader2 className="float-right h-4 w-4 animate-spin text-slate-400" />}
    {error ? <p className="text-sm font-semibold text-rose-700" data-testid="scb-summary-error">{error}</p>
      : !totals ? <p className="text-xs text-slate-500">Entries ya Fixed chuniye; hisaab yahan dikhega.</p>
      : ROWS.filter(([k]) => totals[k] || ['subtotal', 'grand_total', 'payable'].includes(k)).map(([k, label, sign]) => (
        <div key={k} className={`flex justify-between gap-3 py-0.5 text-sm ${['grand_total', 'payable'].includes(k) ? 'border-t border-slate-200 pt-1.5 font-black text-slate-900' : 'text-slate-700'}`} data-testid={`scb-total-${k}`}>
          <span>{label}</span><span className="tabular-nums">{sign || ''}{formatCurrency(totals[k])}</span>
        </div>))}
  </div>
);
