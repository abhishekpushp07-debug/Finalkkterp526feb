import React from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '../../ui/button';
import { fieldClass } from '../lrKit';

export const KATAUTI = { material: 'Material', penalty: 'Penalty', other: 'Other' };
export const WHEN = { before_gst: 'GST se pehle', after_gst: 'GST ke baad' };
export const blankKatauti = kind => ({ kind, name: '', byQty: kind === 'material', quantity: '', unit: '', rate: '', amount: '', when: 'before_gst', note: '' });
export const katautiBody = k => ({ ...(k.id ? { id: k.id } : {}), kind: k.kind, name: k.name.trim(), note: k.note.trim(), when: k.when, unit: k.unit,
  ...(k.byQty ? { quantity: Number(k.quantity), rate: Number(k.rate) } : { amount: Number(k.amount) }) });
export const fromKatauti = k => ({ id: k.id, kind: k.kind, name: k.name || '', byQty: k.quantity != null && k.rate != null, quantity: k.quantity != null ? String(k.quantity) : '',
  unit: k.unit || '', rate: k.rate != null ? String(k.rate) : '', amount: String(k.amount ?? ''), when: k.when, note: k.note || '' });

// Optional katauti rows: Material (matra × rate ya rakam), Penalty (wajah zaroori), Other; each before or after GST.
export const BillKatautiFields = ({ rows, onChange }) => {
  const set = (i, patch) => onChange(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  return (
    <div className="space-y-2" data-testid="scb-katauti">
      {rows.map((k, i) => (
        <div key={k.id || i} className="space-y-2 rounded-lg border border-rose-100 bg-rose-50/40 p-2" data-testid={`scb-katauti-${i}`}>
          <div className="grid gap-2 sm:grid-cols-[120px_1fr_140px_auto]">
            <select className={fieldClass} value={k.kind} onChange={e => set(i, { kind: e.target.value })} data-testid={`scb-katauti-kind-${i}`}>
              {Object.entries(KATAUTI).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
            <input className={fieldClass} maxLength={80} placeholder={k.kind === 'material' ? 'Jaise Cement' : k.kind === 'penalty' ? 'Penalty kis baat ki' : 'Naam'} value={k.name} onChange={e => set(i, { name: e.target.value })} data-testid={`scb-katauti-name-${i}`} />
            <select className={fieldClass} value={k.when} onChange={e => set(i, { when: e.target.value })} data-testid={`scb-katauti-when-${i}`}>
              {Object.entries(WHEN).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
            <button type="button" aria-label="Katauti hatao" className="justify-self-end text-slate-400 transition-colors hover:text-rose-600" onClick={() => onChange(rows.filter((_, j) => j !== i))} data-testid={`scb-katauti-remove-${i}`}><Trash2 className="h-4 w-4" /></button>
          </div>
          <div className="grid gap-2 sm:grid-cols-[auto_1fr_1fr_1fr]">
            <label className="flex items-center gap-1.5 text-xs text-slate-600"><input type="checkbox" className="h-4 w-4 accent-rose-600" checked={k.byQty} onChange={e => set(i, { byQty: e.target.checked })} data-testid={`scb-katauti-byqty-${i}`} />Matra × rate</label>
            {k.byQty ? <>
              <input className={fieldClass} inputMode="decimal" placeholder="Matra" value={k.quantity} onChange={e => set(i, { quantity: e.target.value })} data-testid={`scb-katauti-qty-${i}`} />
              <input className={fieldClass} maxLength={20} placeholder="Unit" value={k.unit} onChange={e => set(i, { unit: e.target.value })} data-testid={`scb-katauti-unit-${i}`} />
              <input className={fieldClass} inputMode="decimal" placeholder="Rate ₹" value={k.rate} onChange={e => set(i, { rate: e.target.value })} data-testid={`scb-katauti-rate-${i}`} />
            </> : <input className={`${fieldClass} sm:col-span-3`} inputMode="decimal" placeholder="Rakam ₹" value={k.amount} onChange={e => set(i, { amount: e.target.value })} data-testid={`scb-katauti-amount-${i}`} />}
          </div>
          <input className={fieldClass} maxLength={200} placeholder={k.kind === 'penalty' ? 'Wajah (zaroori)' : 'Note (optional)'} value={k.note} onChange={e => set(i, { note: e.target.value })} data-testid={`scb-katauti-note-${i}`} />
        </div>
      ))}
      <div className="flex flex-wrap gap-2">
        {Object.entries(KATAUTI).map(([v, l]) => <Button key={v} type="button" variant="outline" size="sm" onClick={() => onChange([...rows, blankKatauti(v)])} data-testid={`scb-katauti-add-${v}`}><Plus className="mr-1 h-3.5 w-3.5" />{l} katauti</Button>)}
      </div>
    </div>
  );
};
