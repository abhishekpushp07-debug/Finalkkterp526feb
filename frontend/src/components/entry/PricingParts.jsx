import React from 'react';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { CHARGES, chargeGstOf, rupees } from '../ledger/billPricing';

// Transport, labour and other charge, each with its own optional GST %: an empty GST % box means no GST on that charge.
export const ChargeFields = ({ form, onChange, ids }) => (
  <div className="mb-3 grid grid-cols-1 gap-3 sm:grid-cols-3" data-testid="charge-fields">
    {CHARGES.map(({ key, label }) => (
      <div key={key} className="space-y-1">
        <Label className="text-xs">{label}</Label>
        <div className="grid grid-cols-[minmax(0,1fr)_6.5rem] gap-1">
          <Input type="number" min="0" step="0.01" className="h-8 text-xs" value={form[`${key}_charge`] || ''} onChange={e => onChange(`${key}_charge`, e.target.value)} placeholder="0" data-testid={ids[key]} />
          <Input type="number" min="0" step="0.01" className="h-8 text-xs" value={form[`${key}_gst_percent`] || ''} onChange={e => onChange(`${key}_gst_percent`, e.target.value)}
            placeholder="GST %" aria-label={`${label} GST %`} data-testid={`${ids[key]}-gst`} />
        </div>
      </div>
    ))}
    <p className="text-xs text-slate-500 sm:col-span-3" data-testid="charge-gst-hint">GST on a charge is optional. Leave its GST % box empty and that charge carries no GST.</p>
  </div>
);

const Line = ({ label, value, sign = '', tone = 'text-slate-500', testId }) => (
  <div className="flex justify-end gap-8"><span className={tone}>{label}</span><span className={sign === '-' ? 'text-red-600' : ''} data-testid={testId}>{sign}{rupees(value)}</span></div>
);

// On a saved entry, under its GST line: how much of that GST is on charges. Nothing when no charge carried GST.
export const ChargeGstNote = ({ doc, testId }) => {
  const { amount, label } = chargeGstOf(doc);
  return amount > 0 ? <div className="flex justify-between text-xs text-slate-500" data-testid={testId}><span>of which on charges ({label})</span><span>{rupees(amount)}</span></div> : null;
};

// Subtotal down to Grand Total, as priceBill worked them out; a line is shown only when it has an amount.
export const PricingSummary = ({ price, gstPercent, totalTestId, totalClass = 'text-slate-800' }) => (
  <div className="space-y-1 text-right text-sm" data-testid="pricing-summary">
    <div className="flex justify-end gap-8"><span className="text-slate-500">Subtotal</span><span className="font-medium" data-testid="pricing-subtotal">{rupees(price.subtotal)}</span></div>
    {price.lineTax > 0 && <Line label="Line Tax" value={price.lineTax} sign="+" />}
    {price.discountAmt > 0 && <Line label="Discount" value={price.discountAmt} sign="-" tone="text-red-500" testId="pricing-discount" />}
    {price.charges > 0 && <Line label="Charges" value={price.charges} sign="+" testId="pricing-charges" />}
    {price.materialGstAmt > 0 && <Line label={`GST on material (${Number(gstPercent) || 0}%)`} value={price.materialGstAmt} sign="+" testId="pricing-gst-material" />}
    {price.chargeGstAmt > 0 && <Line label="GST on charges" value={price.chargeGstAmt} sign="+" testId="pricing-gst-charges" />}
    <div className="flex justify-end gap-8 border-t pt-2"><span className="font-semibold text-slate-700">Grand Total</span><span className={`text-2xl font-bold ${totalClass}`} data-testid={totalTestId}>{rupees(price.grandTotal)}</span></div>
  </div>
);
