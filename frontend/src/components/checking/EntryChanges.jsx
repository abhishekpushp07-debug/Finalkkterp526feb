import React, { useEffect, useState } from 'react';
import { History } from 'lucide-react';
import api from '../../services/managedAxios';
import { formatCurrency, formatQty, formatRate } from '../../services/api';

// A money field shows to the paisa, a rate / quantity every decimal that was typed.
export const MONEY_FIELD = /(amount|total|paid|due|balance|charge|principal|tds|gst_amt|tax_amount|advance|commission|interest_earned|received|discount_amount|lien|net|gross|value|salary|fee|outstanding)/i;
const RATE_FIELD = /(^|_)(rate|price)$/i;
export const numberText = (v, field = '') => (RATE_FIELD.test(field) && !/(interest|tax|gst|tds|discount)_rate$/i.test(field) ? formatRate(v) : MONEY_FIELD.test(field) && !/percent|pct|_no$|count|qty|quantity/i.test(field) ? formatCurrency(v) : formatQty(v));

const label = f => f.replace(/\./g, ' › ').replace(/_/g, ' ').replace(/\b(tds|gst|ra|pan|ifsc|utr|bg|fd)\b/gi, m => m.toUpperCase());
const plain = o => Object.entries(o).filter(([k, v]) => v != null && v !== '' && typeof v !== 'object' && !/(^id|_id)$/.test(k))
  .map(([k, v]) => `${k.replace(/_/g, ' ')}: ${v}`).join(', ');
const line = o => (o.item_name
  ? [o.item_name, o.quantity != null && `${o.quantity}${o.unit ? ` ${o.unit}` : ''}`, o.rate != null && `@ ${formatRate(o.rate)}`, o.amount != null && `= ${formatCurrency(o.amount)}`].filter(Boolean).join(' ')
  : plain(o));

export const changeText = (v, field = '') => {
  if (v == null || v === '') return '—';
  if (typeof v === 'boolean') return v ? 'Yes' : 'No';
  if (typeof v === 'number') return numberText(v, field.split('.').pop());
  if (Array.isArray(v)) return v.length ? v.map(x => (x && typeof x === 'object' ? line(x) : String(x))).join(' · ') : '—';
  if (typeof v === 'object') return plain(v) || '—';
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(v)) return new Date(v).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
  return String(v);
};

const Field = ({ editId, f }) => (
  <div className="grid grid-cols-1 gap-1 text-xs sm:grid-cols-[minmax(0,8rem)_1fr_1fr]" data-testid={`entry-change-${editId}-${f.field}`}>
    <span className="break-words font-semibold capitalize text-slate-600">{label(f.field)}</span>
    <span className="break-words rounded bg-rose-50 px-2 py-1 text-rose-800"><b className="mr-1 text-[10px] uppercase text-rose-400">Was</b>{changeText(f.old, f.field)}</span>
    <span className="break-words rounded bg-emerald-50 px-2 py-1 text-emerald-800"><b className="mr-1 text-[10px] uppercase text-emerald-500">Now</b>{changeText(f.new, f.field)}</span>
  </div>
);

// Who changed what in this entry after it was saved, so the person verifying sees every edit before passing it.
export const EntryChanges = ({ module, entryId }) => {
  const [edits, setEdits] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    api.get(`/api/checking/${module}/${entryId}/changes`)
      .then(r => { if (live) setEdits(r.data?.edits || []); })
      .catch(() => { if (live) setFailed(true); });
    return () => { live = false; };
  }, [module, entryId]);
  if (failed) return <p className="text-[11px] text-slate-500" data-testid="entry-changes-error">Edit history could not be loaded — close and reopen to retry.</p>;
  const shown = (edits || []).map(e => ({ ...e, fields: e.fields.filter(f => changeText(f.old) !== changeText(f.new)) })).filter(e => e.fields.length);
  if (!shown.length) return null;
  return (
    <section className="space-y-3 rounded-xl border border-amber-200 bg-amber-50/60 p-3" data-testid="entry-changes">
      <p className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wider text-amber-800"><History className="h-3.5 w-3.5" />Changes after entry ({shown.length})</p>
      {shown.map(e => (
        <div key={e.id} className="space-y-1.5" data-testid={`entry-change-${e.id}`}>
          <p className="text-xs font-bold text-slate-800">{e.by} <span className="font-medium text-slate-500">· {changeText(e.at)}</span></p>
          {e.fields.map(f => <Field key={f.field} editId={e.id} f={f} />)}
        </div>
      ))}
    </section>
  );
};
