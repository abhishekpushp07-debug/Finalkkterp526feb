// One changed field in a History window: a plain name ("Item categories"), plain Was / Now (ids as names, dates and money in
// words), and the stored values in an "Original values" click box.
import React from 'react';
import { changeText } from '../checking/EntryChanges';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const UPPER = /\b(tds|gst|gstin|ra|pan|ifsc|utr|bg|fd|hsn|pc|p2|ot|ip|id|upi|sms)\b/gi;
const plural = word => (/[^aeiou]y$/i.test(word) ? `${word.slice(0, -1)}ies` : /s$/i.test(word) ? word : `${word}s`);

export const fieldName = field => String(field).split('.').map(part => {
  const words = part.replace(/_ids?$/, '').replace(/_/g, ' ').trim() || part;
  return (/_ids$/.test(part) ? words.replace(/(\S+)$/, plural) : words).replace(UPPER, m => m.toUpperCase());
}).join(' › ').replace(/^[a-z]/, c => c.toUpperCase());

const one = (value, field, names) => {
  if (typeof value === 'string' && UUID.test(value)) return names[value] || 'Unknown';
  if (typeof value === 'string' && DAY.test(value)) return new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
  return changeText(value, field);
};

export const plainValue = (value, field, names = {}) => {
  if (Array.isArray(value) && value.length && value.every(v => v == null || typeof v !== 'object')) return value.map(v => one(v, field, names)).join(', ');
  return one(value, field, names);
};

const raw = value => (value == null ? '—' : typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value));
const BOX = 'whitespace-pre-wrap break-words rounded p-2 max-h-44 overflow-y-auto';

export const ChangeRow = ({ eventId, field, change, names }) => {
  const hidden = !change || typeof change !== 'object';
  const was = hidden ? 'Hidden' : plainValue(change.old, field, names);
  const now = hidden ? 'Hidden' : plainValue(change.new, field, names);
  return (
    <div className="space-y-1.5 border-l-2 pl-3 text-xs" data-testid={`audit-change-${eventId}-${field}`}>
      <p className="break-words font-semibold text-slate-700" data-testid={`audit-field-${eventId}-${field}`}>{fieldName(field)}</p>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <p className={`${BOX} bg-red-50 text-red-800`} data-testid={`audit-was-${eventId}-${field}`}><b className="mr-1 text-[10px] uppercase text-red-400">Was</b>{was}</p>
        <p className={`${BOX} bg-emerald-50 text-emerald-800`} data-testid={`audit-now-${eventId}-${field}`}><b className="mr-1 text-[10px] uppercase text-emerald-500">Now</b>{now}</p>
      </div>
      {!hidden && (
        <details>
          <summary className="cursor-pointer select-none text-[11px] text-slate-500 hover:text-slate-700" data-testid={`audit-raw-toggle-${eventId}-${field}`}>Original values · {field}</summary>
          <div className="mt-1 grid grid-cols-1 gap-2 sm:grid-cols-2">
            <pre className={`${BOX} break-all bg-slate-50 text-slate-600`} data-testid={`audit-old-${eventId}-${field}`}>{raw(change.old)}</pre>
            <pre className={`${BOX} break-all bg-slate-50 text-slate-600`} data-testid={`audit-new-${eventId}-${field}`}>{raw(change.new)}</pre>
          </div>
        </details>
      )}
    </div>
  );
};
