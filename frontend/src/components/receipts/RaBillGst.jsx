import React, { useEffect, useState } from 'react';

export const RATES = [18, 12, 5];
export const r2 = v => Math.round(v * 100) / 100;
const okRate = v => v !== '' && Number(v) > 0 && Number(v) <= 100;
const pill = on => `rounded-full border px-3 py-1 text-xs font-bold transition-colors duration-150 disabled:opacity-40 ${on ? 'border-emerald-600 bg-emerald-600 text-white' : 'border-emerald-300 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'}`;

// 18 / 12 / 5 pills and an "apna %" box; every pick hands back the chosen rate.
export const RatePills = ({ rate, onPick, disabled, testId }) => {
  const [own, setOwn] = useState(rate && !RATES.includes(Number(rate)) ? String(rate) : '');
  useEffect(() => {   // a saved custom % shows in its box when the form reopens
    if (rate && !RATES.includes(Number(rate)) && Number(own) !== Number(rate)) setOwn(String(rate));
  }, [rate]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="flex flex-wrap items-center gap-2">
      {RATES.map(r => (
        <button key={r} type="button" disabled={disabled} aria-pressed={Number(rate) === r} onClick={() => { setOwn(''); onPick(r); }} data-testid={`${testId}-${r}`} className={pill(Number(rate) === r)}>{r}%</button>))}
      <input type="number" step="0.01" min="0" max="100" value={own} disabled={disabled} placeholder="apna %" aria-label="Apna GST %"
        onChange={e => { setOwn(e.target.value); if (okRate(e.target.value)) onPick(Number(e.target.value)); }} data-testid={`${testId}-custom`}
        className="w-24 rounded-full border border-slate-300 bg-white px-3 py-1 text-xs tabular-nums disabled:opacity-40" />
    </div>
  );
};

// Owner 1M.1: GST inside the RA bill gross, only for the GST Return Sheet (income, kharcha and pending stay as they are).
export const RaBillGst = ({ gross, value, onChange, rate = null, testId = 'receipt-ra-bill-gst' }) => {
  const g = Number(gross) || 0;
  const gst = value === '' || value === null || value === undefined ? null : Number(value);
  const fits = r => r && gst !== null && r2((g * r) / (100 + r)) === gst;
  const picked = fits(rate) ? rate : RATES.find(fits);
  return (
    <div className="space-y-2" data-testid={`${testId}-box`}>
      <label className="text-sm font-medium text-slate-700" htmlFor={testId}>RA bill me GST (gross me shaamil)</label>
      <div className="flex flex-wrap items-center gap-2">
        <input id={testId} type="number" step="0.01" min="0" value={value ?? ''} onChange={e => onChange(e.target.value)} placeholder="Zaroori nahi"
          className="w-40 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums" data-testid={testId} />
        <RatePills rate={picked} disabled={!g} testId={testId} onPick={rate => onChange(String(r2((g * rate) / (100 + rate))), rate)} />
      </div>
      <p className="text-xs text-slate-500" data-testid={`${testId}-net`}>{gst === null ? 'Khaali = GST sheet me "RA bill GST nahi bhara" list me dikhega.' : `Bina GST ki rakam: ₹${r2(g - gst).toLocaleString('en-IN')}`}{gst !== null && gst > g ? ' · GST gross se zyada nahi ho sakta' : ''}</p>
    </div>
  );
};
