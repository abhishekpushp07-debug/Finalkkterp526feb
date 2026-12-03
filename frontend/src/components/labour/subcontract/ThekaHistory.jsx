import React from 'react';
import { formatCurrency, formatDate } from '../../../services/api';
import { OVER_LABEL } from './scKit';

const WORDS = { start_date: 'Kab se', note: 'Note', over_plan: 'Plan se zyada naap', fixed: 'Fixed', status: 'Haal', rates_moved: 'Nayi shuruaat par aaye rate' };
const fixedText = f => (f ? `${formatCurrency(f.amount)}${f.milestones?.length ? ` (${f.milestones.map(m => `${m.name} ${m.percent}%`).join(', ')})` : ''}` : '—');
const value = (key, v) => {
  if (key === 'fixed') return fixedText(v);
  if (v == null || v === '') return key === 'over_plan' ? 'Work ka niyam' : '—';
  if (key === 'over_plan') return OVER_LABEL[v] || v;
  if (key === 'status') return v === 'active' ? 'Chalu' : v === 'closed' ? 'Band' : v;
  if (key === 'start_date') return formatDate(v);
  return String(v);
};
const changeText = changes => Object.entries(changes || {}).map(([k, v]) => (k === 'rates_moved' ? `${WORDS[k]}: ${v?.to}` : `${WORDS[k] || k}: ${value(k, v?.from)} → ${value(k, v?.to)}`)).join(' · ');

export const ThekaHistory = ({ theka }) => (
  <ol className="space-y-2 border-l-2 border-amber-200 pl-3" data-testid={`sc-history-${theka.id}`}>
    {[...(theka.history || [])].reverse().map((h, i) => (
      <li key={`${h.at}-${i}`} className="text-xs" data-testid={`sc-history-row-${theka.id}-${i}`}>
        <p className="font-bold text-slate-800">{h.action}{h.line_name ? ` · ${h.line_name}` : ''}</p>
        <p className="text-slate-500">{new Date(h.at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })} · {h.by_name || '—'}{h.reason ? ` · Wajah: ${h.reason}` : ''}</p>
        {Object.keys(h.changes || {}).length > 0 && <p className="text-slate-600">{changeText(h.changes)}</p>}
      </li>
    ))}
  </ol>
);
