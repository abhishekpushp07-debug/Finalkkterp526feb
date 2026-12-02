import React from 'react';
import { formatCurrency } from '../../../services/api';
import { fieldClass } from '../lrKit';

export const blankRetention = () => ({ percent: '', amount: '', on: 'before_gst', release_on: '' });
export const fromRetention = r => (r ? { percent: r.percent ? String(r.percent) : '', amount: r.amount ? String(r.amount) : '', on: r.on, release_on: r.release_on || '' } : blankRetention());
export const retentionBody = r => (Number(r.percent) || Number(r.amount)
  ? { percent: Number(r.percent) || 0, amount: Number(r.amount) || 0, on: r.on, release_on: r.release_on || null } : null);

const Field = ({ label, children }) => <label className="block text-xs font-bold text-slate-600">{label}{children}</label>;

// Optional retention: % and/or Rs (dono bhi), on the amount before GST or on the full bill; optional release date.
export const BillRetentionFields = ({ value, onChange, held }) => {
  const set = patch => onChange({ ...value, ...patch });
  return (
    <div className="space-y-2 rounded-lg border border-violet-100 bg-violet-50/40 p-3" data-testid="scb-retention">
      <div className="grid gap-2 sm:grid-cols-4">
        <Field label="Retention %"><input className={fieldClass} inputMode="decimal" placeholder="0" value={value.percent} onChange={e => set({ percent: e.target.value })} data-testid="scb-retention-percent" /></Field>
        <Field label="Aur / ya rakam ₹"><input className={fieldClass} inputMode="decimal" placeholder="0" value={value.amount} onChange={e => set({ amount: e.target.value })} data-testid="scb-retention-amount" /></Field>
        <Field label="% kis par"><select className={fieldClass} value={value.on} onChange={e => set({ on: e.target.value })} data-testid="scb-retention-on">
          <option value="before_gst">GST se pehle ki rakam</option><option value="after_gst">Poora bill (GST ke saath)</option></select></Field>
        <Field label="Chhootne ki tareekh (optional)"><input type="date" className={fieldClass} value={value.release_on} onChange={e => set({ release_on: e.target.value })} data-testid="scb-retention-release-on" /></Field>
      </div>
      <p className="text-xs text-violet-900" data-testid="scb-retention-held">Retention roka: <b>{formatCurrency(held || 0)}</b> · yeh bill me dikhta hai par payment me nahi aata, jab tak "Retention chhodo" na ho.</p>
    </div>
  );
};
