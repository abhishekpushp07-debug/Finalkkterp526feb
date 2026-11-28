import React from 'react';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { rupees } from './TdsChip';

export const round2 = value => Math.round((Number(value) || 0) * 100) / 100;
export const kindTotal = form => form.payment_kind === 'payment_tds' ? round2(Number(form.party_part || 0) + Number(form.tds_amount || 0))
  : form.payment_kind === 'tds_only' ? round2(form.tds_amount) : Number(form.amount) || 0;

const Money = ({ label, value, onChange, testId }) => (
  <div className="space-y-2 min-w-0">
    <Label>{label}</Label>
    <div className="relative"><span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 font-medium">₹</span>
      <Input type="number" step="0.01" min="0" value={value} onChange={e => onChange(e.target.value)} className="input-glossy !pl-8 text-lg h-12 font-semibold" data-testid={testId} />
    </div>
  </div>
);

// Amount part of the two TDS kinds: Payment + TDS = party share + TDS (total credited to the party); Only TDS = the TDS.
// billDue: what the linked bill(s) still need; the total settles the bill, so typing TDS keeps Paid to party = due - TDS.
export const TdsAmountFields = ({ form, setForm, billDue = 0 }) => {
  const set = field => value => setForm(prev => ({ ...prev, [field]: value,
    ...(field === 'tds_amount' && billDue > 0 && prev.payment_kind === 'payment_tds' ? { party_part: String(Math.max(round2(billDue - (Number(value) || 0)), 0) || '') } : {}) }));
  const total = kindTotal(form);
  const withParty = form.payment_kind === 'payment_tds';
  const over = billDue > 0 && total > billDue;
  const share = total > 0 ? round2((Number(form.tds_amount) || 0) * 100 / total).toFixed(1) : null;
  return (
    <div data-testid="tds-amount-fields">
      <div className={`grid grid-cols-1 gap-4 ${withParty ? 'sm:grid-cols-3' : 'sm:grid-cols-2'}`}>
        {withParty && <Money label="Paid to party *" value={form.party_part} onChange={set('party_part')} testId="tds-party-part" />}
        <Money label="Individual TDS to Govt *" value={form.tds_amount} onChange={set('tds_amount')} testId="tds-amount" />
        {withParty ? (
          <div className="space-y-2 min-w-0">
            <Label>Total credited to party</Label>
            <div className="flex h-12 items-center rounded-md border-2 border-emerald-300 bg-emerald-50 px-3 text-xl font-black text-emerald-800" data-testid="tds-total">{rupees(total)}</div>
          </div>
        ) : (
          <div className="space-y-2 min-w-0">
            <Label>Individual TDS challan no. *</Label>
            <Input value={form.tds_challan_no} maxLength={60} onChange={e => set('tds_challan_no')(e.target.value)} placeholder="e.g. 0510308 / 28112026 / 00042" className="input-glossy h-12" data-testid="tds-challan-no" />
          </div>
        )}
      </div>
      {withParty && (
        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="space-y-2 sm:col-span-1 min-w-0">
            <Label>Individual TDS challan no. *</Label>
            <Input value={form.tds_challan_no} maxLength={60} onChange={e => set('tds_challan_no')(e.target.value)} placeholder="e.g. 0510308 / 28112026 / 00042" className="input-glossy" data-testid="tds-challan-no" />
          </div>
          <p className="sm:col-span-2 self-end text-xs text-slate-500" data-testid="tds-percent-line">{share !== null ? `Individual TDS = ${share}% of total` : 'Individual TDS = — of total'} · Individual TDS usi din, isi bank se Govt ko jaata hai.</p>
        </div>
      )}
      {withParty && billDue > 0 && <p className={`mt-3 text-xs ${over ? 'font-semibold text-amber-700' : 'text-slate-500'}`} data-testid="tds-bill-due-line">
        Bill ka baaki {rupees(billDue)}. Bill Kul rakam (party + Individual TDS) se chukta hota hai{over ? ': Kul baaki se zyada hai, aise save nahi hoga.' : '.'}</p>}
      {!withParty && <p className="mt-3 text-xs text-slate-500" data-testid="tds-only-line">Yeh rakam bank se Govt ko gayi; party ke khate me payment ki tarah judti hai.</p>}
    </div>
  );
};
