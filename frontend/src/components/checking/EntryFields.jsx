import React from 'react';
import { numberText } from './EntryChanges';

const show = (v, label = '') => (typeof v === 'boolean' ? (v ? 'Yes' : 'No') : typeof v === 'number' ? numberText(v, label.replace(/\s+/g, '_')) : String(v));
const LINE_KEYS = ['item_name', 'unit', 'quantity', 'physical_qty', 'variance_qty', 'rate', 'amount'];

const Field = ({ f }) => (
  <div className="rounded-lg bg-slate-50 px-3 py-2">
    <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">{f.label}</p>
    <p className="break-words text-xs font-semibold text-slate-900">{show(f.value, f.label)}</p>
  </div>
);

// Full saved detail of a Step-4 entry type (P2, loans, FD, BG, stock, wallet...) inside the checker's window.
// Internal fields (checked status, times, who-ids) come in "more" and stay in a click box.
export const EntryFields = ({ detail }) => {
  const lines = detail.lines || [];
  const more = detail.more || [];
  const cols = LINE_KEYS.filter(k => lines.some(l => l[k] !== undefined && l[k] !== null && l[k] !== ''));
  return (
    <div className="space-y-3" data-testid="checking-entry-fields">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {(detail.fields || []).map(f => <Field key={f.label} f={f} />)}
      </div>
      {more.length > 0 && (
        <details className="rounded-lg border border-slate-200 bg-white" data-testid="checking-entry-more">
          <summary className="cursor-pointer select-none px-3 py-2 text-xs font-bold text-teal-700" data-testid="checking-entry-more-toggle">More details ({more.length})</summary>
          <div className="grid grid-cols-1 gap-2 border-t border-slate-100 p-3 sm:grid-cols-2">{more.map(f => <Field key={f.label} f={f} />)}</div>
        </details>
      )}
      {cols.length > 0 && (
        <div className="overflow-x-auto" data-testid="checking-entry-lines">
          <table className="w-full text-xs">
            <thead><tr className="bg-slate-100">{cols.map(c => <th key={c} className="px-2 py-1.5 text-left font-bold capitalize text-slate-600">{c.replace(/_/g, ' ')}</th>)}</tr></thead>
            <tbody>{lines.map((l, i) => <tr key={l.id || i} className="border-b border-slate-100">{cols.map(c => <td key={c} className="px-2 py-1.5 text-slate-800">{l[c] == null || l[c] === '' ? '-' : typeof l[c] === 'number' ? numberText(l[c], c) : l[c]}</td>)}</tr>)}</tbody>
          </table>
        </div>
      )}
    </div>
  );
};
