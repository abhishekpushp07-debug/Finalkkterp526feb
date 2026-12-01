import React from 'react';
import { numberText } from './EntryChanges';

const show = (v, label = '') => (typeof v === 'boolean' ? (v ? 'Yes' : 'No') : typeof v === 'number' ? numberText(v, label.replace(/\s+/g, '_')) : String(v));
const LINE_KEYS = ['item_name', 'unit', 'quantity', 'physical_qty', 'variance_qty', 'rate', 'amount'];

// Full saved detail of a Step-4 entry type (P2, loans, FD, BG, stock, wallet...) inside the checker's window.
export const EntryFields = ({ detail }) => {
  const lines = detail.lines || [];
  const cols = LINE_KEYS.filter(k => lines.some(l => l[k] !== undefined && l[k] !== null && l[k] !== ''));
  return (
    <div className="space-y-3" data-testid="checking-entry-fields">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {(detail.fields || []).map(f => (
          <div key={f.label} className="rounded-lg bg-slate-50 px-3 py-2">
            <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">{f.label}</p>
            <p className="break-words text-xs font-semibold text-slate-900">{show(f.value, f.label)}</p>
          </div>
        ))}
      </div>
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
