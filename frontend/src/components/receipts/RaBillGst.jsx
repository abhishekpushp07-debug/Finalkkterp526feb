import React from 'react';

const r2 = v => Math.round(v * 100) / 100;

// Owner 1M.1: GST inside the RA bill gross, only for the GST Return Sheet (income, kharcha and pending stay as they are).
export const RaBillGst = ({ gross, value, onChange, testId = 'receipt-ra-bill-gst' }) => {
  const g = Number(gross) || 0;
  const gst = value === '' || value === null || value === undefined ? null : Number(value);
  return (
    <div className="space-y-2" data-testid={`${testId}-box`}>
      <label className="text-sm font-medium text-slate-700" htmlFor={testId}>RA bill me GST (gross me shaamil)</label>
      <div className="flex flex-wrap items-center gap-2">
        <input id={testId} type="number" step="0.01" min="0" value={value ?? ''} onChange={e => onChange(e.target.value)} placeholder="Zaroori nahi"
          className="w-40 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums" data-testid={testId} />
        {[18, 12].map(rate => (
          <button key={rate} type="button" disabled={!g} onClick={() => onChange(String(r2((g * rate) / (100 + rate))))} data-testid={`${testId}-${rate}`}
            className="rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800 transition-colors hover:bg-emerald-100 disabled:opacity-40">{rate}%</button>))}
      </div>
      <p className="text-xs text-slate-500" data-testid={`${testId}-net`}>{gst === null ? 'Khaali = GST sheet me "RA bill GST nahi bhara" list me dikhega.' : `Bina GST ki rakam: ₹${r2(g - gst).toLocaleString('en-IN')}`}{gst !== null && gst > g ? ' · GST gross se zyada nahi ho sakta' : ''}</p>
    </div>
  );
};
