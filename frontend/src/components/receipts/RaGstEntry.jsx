import React from 'react';
import { RatePills, r2 } from './RaBillGst';

const MEMO = 'ra_gst_mode:';
const inr = v => `₹${(Number(v) || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// Each site remembers its last choice on this device: { mode: 'inside' | 'added', rate }.
export const readSiteGst = siteId => {
  try { return { mode: 'inside', rate: null, ...JSON.parse(localStorage.getItem(MEMO + siteId) || '{}') }; } catch { return { mode: 'inside', rate: null }; }
};
export const rememberSiteGst = (siteId, memo) => { if (siteId) localStorage.setItem(MEMO + siteId, JSON.stringify(memo)); };

// "GST alag se jodo": bina GST rakam + % gives the final gross; the final gross is what gets saved.
export const addedValues = (base, rate) => {
  const b = Number(base) || 0, gst = rate ? r2((b * rate) / 100) : null;
  return { base, rate, gross: b ? String(r2(b + (gst || 0))) : '', gst: gst === null || !b ? '' : String(gst) };
};

const MODES = [['inside', 'GST gross ke andar hai'], ['added', 'GST alag se jodo']];

export const RaGstMode = ({ mode, onMode }) => (
  <div role="radiogroup" aria-label="RA bill GST" className="grid grid-cols-2 gap-2" data-testid="receipt-ra-mode">
    {MODES.map(([key, label]) => (
      <button key={key} type="button" role="radio" aria-checked={mode === key} onClick={() => onMode(key)} data-testid={`receipt-ra-mode-${key}`}
        className={`rounded-full border px-3 py-2 text-xs font-bold transition-colors duration-150 ${mode === key ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'}`}>{label}</button>))}
  </div>
);

export const RaGstAdded = ({ base, rate, gross, gst, onChange }) => (
  <div className="space-y-2" data-testid="receipt-ra-added-box">
    <label className="block text-sm font-medium text-slate-700" htmlFor="receipt-ra-base">Bina GST rakam</label>
    <input id="receipt-ra-base" type="number" step="0.01" min="0" value={base} onChange={e => onChange(addedValues(e.target.value, rate))} placeholder="0"
      className="w-40 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums" data-testid="receipt-ra-base" />
    <RatePills rate={rate} testId="receipt-ra-added" onPick={r => onChange(addedValues(base, r))} />
    <p className="text-xs text-slate-600" data-testid="receipt-ra-added-result">
      {gst === '' || gst === null ? 'GST % nahi chuna: final gross = bina GST rakam.' : `GST ${inr(gst)}`} · Final gross <b>{inr(gross)}</b> (yahi save hoga)
    </p>
  </div>
);
