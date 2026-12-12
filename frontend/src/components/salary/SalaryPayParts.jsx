import React, { useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { PartyBankSelect } from '../parties/PartyBankAccounts';

const UPI = /^[A-Za-z0-9._-]{2,256}@[A-Za-z0-9]{2,64}$/;
export const upiError = v => (v && !UPI.test(v.trim()) ? 'UPI ID sahi nahi hai (jaise naam@okhdfc)' : '');

// Salary pocket 1: a salary payment popup never grows past the screen; its Save row stays in view at the bottom.
export const FIT_DIALOG = 'max-h-[90dvh] overflow-y-auto';
export const FIT_FOOTER = 'sticky -bottom-6 z-[2] -mx-6 -mb-6 flex-row gap-2 border-t border-slate-200 bg-white px-6 py-3 [&>*]:flex-1 sm:[&>*]:flex-none';

// The staff member's own account (Parties Master, main first) the salary goes to; cash needs none. `who` = a slip or a staff record.
export const StaffPayeeBank = ({ who, mode, value, onChange, testId }) => {
  const partyId = who && (who.party_id || who.masters_party_id);
  if (mode === 'cash' || !partyId) return null;
  const upi = who.bank_details && who.bank_details.upi;
  return (
    <div className="space-y-1">
      <PartyBankSelect partyId={partyId} partyName={who.staff_name || who.name} value={value} onChange={onChange} autoMain
        label="Staff ka bank account (paisa yahan jaana hai)" testId={testId} />
      {upi && <p className="break-all text-xs text-slate-600" data-testid={`${testId}-upi`}>UPI: {upi}</p>}
    </div>
  );
};

export const hasRows = list => Boolean(list && list.length);
// No unpaid slip for the chosen staff: Save stays off and the help box says what to do instead.
export const saveOff = (saving, staffId, slips) => saving || (Boolean(staffId) && Array.isArray(slips) && slips.length === 0);

// The staff's unpaid slips: still looking, or none at all (then the two ways forward).
export const SlipsState = ({ staffId, slips, navigate }) => {
  if (!staffId) return null;
  if (slips === null) return <p className="text-xs text-slate-500" data-testid="native-salary-slips-loading">Baaki slips dekh rahe hain…</p>;
  return slips.length ? null : <NoSlipHelp onSlip={() => navigate(`/salary/payroll?staff=${staffId}&back=pay`)} onAdvance={() => navigate('/advances')} />;
};

// Staff Master: the staff member's own accounts live on his Individual (Parties Master); "Naya" adds one there when the staff is saved.
export const StaffBankMaster = ({ partyId, name, upi, onUpi, newBank, onNewBank }) => {
  const [shown, setShown] = useState('');
  return (
    <div className="space-y-3 border-t pt-3">
      {partyId
        ? <PartyBankSelect partyId={partyId} partyName={name} value={shown} onChange={setShown} autoMain holdNew={onNewBank}
            label="Bank account (Main wala salary payment me apne aap aata hai)" testId="staff-bank" />
        : <p className="text-xs text-slate-500" data-testid="staff-bank-later">Bank account: staff save hone ke baad Edit me jodiye.</p>}
      {newBank && <p className="text-xs font-medium text-amber-700" data-testid="staff-bank-pending">
        Naya account {newBank.bank_name} ····{String(newBank.account_no).slice(-4)}: staff Save dabane par judega.</p>}
      <div><label className="text-xs text-slate-500">UPI ID (optional)</label>
        <Input value={upi} onChange={e => onUpi(e.target.value)} placeholder="jaise naam@okhdfc" maxLength={100} data-testid="staff-upi" /></div>
    </div>
  );
};

// A staff member with nothing left to pay: say so, and offer the two ways forward.
export const NoSlipHelp = ({ onSlip, onAdvance }) => (
  <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900" data-testid="salary-no-slip-help" role="status">
    <p className="flex items-start gap-2 font-semibold"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />Is staff ki koi baaki salary slip nahi hai.</p>
    <p className="mt-1 text-xs text-amber-800">Salary dene ke liye pehle us mahine ki slip banaiye. Mahine se pehle paisa dena ho to Advance dijiye.</p>
    <div className="mt-3 flex flex-wrap gap-2">
      <Button type="button" size="sm" onClick={onSlip} className="bg-emerald-600 hover:bg-emerald-700" data-testid="salary-no-slip-make">Slip banaiye</Button>
      <Button type="button" size="sm" variant="outline" onClick={onAdvance} data-testid="salary-no-slip-advance">Advance dijiye</Button>
    </div>
  </div>
);

// Which box is missing, in plain words (instead of "fill required fields").
export const missingPayBox = ({ staff_id: staff, slip_id: slip, amount, payment_mode: mode, bank_account_id: bank }, hasSlips) => {
  if (!staff) return 'Staff chuniye';
  if (!hasSlips) return 'Is staff ki koi baaki salary slip nahi: pehle slip banaiye ya Advance dijiye';
  if (!slip) return 'Salary slip chuniye (kis mahine ki salary de rahe hain)';
  if (!(parseFloat(amount) > 0)) return 'Amount likhiye';
  if (mode !== 'cash' && !bank) return 'Company ka bank chuniye (paisa kis bank se gaya)';
  return '';
};
