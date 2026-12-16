import React from 'react';
import { siteLabel } from '../context/SiteContext';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Switch } from './ui/switch';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { SmartPartySelector } from './SmartSelectors';
import { Loader2, Save } from 'lucide-react';
import { CashWalletPicker } from './wallet/CashWalletPicker';
import { FormPhotos } from './documents/FormPhotos';

const BankField = ({ value, onChange, banks, prefix }) => (
  <div className="space-y-2"><Label htmlFor={`${prefix}-bank`}>Bank account</Label>
    <select id={`${prefix}-bank`} data-testid={`${prefix}-bank`} className="w-full h-10 rounded-md border bg-white px-2 min-w-0" required value={value || ''} onChange={e => onChange(e.target.value)}>
      <option value="">Select bank</option>{banks.map(b => <option key={b.id} value={b.id}>{b.bank_name} · {(b.account_no || '').slice(-4)}</option>)}
    </select>
  </div>
);

export const AdvanceDialogs = ({ mode, onClose, form, setForm, advance, sites, banks, slips, saving, error, onSubmit, photos }) => {
  const create = mode === 'create';
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const chooseSlip = id => {
    const slip = slips.find(s => s.id === id);
    const month = slip?.month;
    const end = month ? new Date(Number(month.slice(0, 4)), Number(month.slice(5, 7)), 0).getDate() : null;
    setForm(f => ({ ...f, salary_slip_id: id, settlement_date: slip?.salary_date || (end ? `${month}-${end}` : f.settlement_date) }));
  };
  return <Dialog open={!!mode} onOpenChange={open => !open && !saving && onClose()}>
    <DialogContent data-testid="advance-action-dialog" style={{ transform: 'translate(-50%, -50%)', width: 'min(32rem, calc(100vw - 2rem))' }} className="max-w-lg max-h-[90dvh] overflow-y-auto">
      <DialogHeader><DialogTitle>{create ? 'New staff advance' : `Settle ${advance?.advance_no || 'advance'}`}</DialogTitle></DialogHeader>
      <form onSubmit={onSubmit} className="space-y-4" data-testid="advance-action-form">
        {!create && <div data-testid="advance-available-balance" className="text-sm font-semibold">Remaining ₹{Number(advance?.remaining_amount || 0).toFixed(2)}</div>}
        {create ? <>
          <div className="space-y-2"><Label>Staff</Label><SmartPartySelector partyType="staff" value={form.staff_party_id} onChange={v => set('staff_party_id', v || '')} testId="advance-staff" placeholder="Search staff" /></div>
          <div className="space-y-2"><Label htmlFor="advance-site">Site</Label><select id="advance-site" data-testid="advance-site" required className="w-full h-10 rounded-md border bg-white px-2" value={form.site_id || ''} onChange={e => set('site_id', e.target.value)}><option value="">Select site</option>{sites.map(s => <option key={s.id} value={s.id}>{siteLabel(s)}</option>)}</select></div>
        </> : <div className="space-y-2"><Label htmlFor="advance-settlement-type">Settlement</Label><select id="advance-settlement-type" data-testid="advance-settlement-type" className="w-full h-10 rounded-md border bg-white px-2" value={form.settlement_type} onChange={e => setForm(f => ({ ...f, settlement_type: e.target.value, salary_slip_id: '', bank_account_id: '' }))}>
          <option value="bank_refund">Refund to bank</option><option value="cash_refund">Cash refund</option><option value="salary_recovery">Recover from salary</option>
        </select></div>}
        {!create && form.settlement_type === 'salary_recovery' && <div className="space-y-2"><Label htmlFor="advance-salary-slip">Salary slip</Label><select id="advance-salary-slip" data-testid="advance-salary-slip" required className="w-full h-10 rounded-md border bg-white px-2" value={form.salary_slip_id || ''} onChange={e => chooseSlip(e.target.value)}><option value="">Select unpaid salary</option>{slips.map(s => <option key={s.id} value={s.id}>{s.month} · ₹{s.balance} unpaid</option>)}</select></div>}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="space-y-2"><Label htmlFor="advance-effective-date">Effective date</Label><Input id="advance-effective-date" data-testid="advance-effective-date" required type="date" entry readOnly={!create && form.settlement_type === 'salary_recovery'} value={create ? form.advance_date : form.settlement_date} onChange={e => set(create ? 'advance_date' : 'settlement_date', e.target.value)} /></div>
          <div className="space-y-2"><Label htmlFor="advance-amount">Amount</Label><Input id="advance-amount" data-testid="advance-amount" required type="number" min="0.01" step="0.01" max={create ? undefined : advance?.remaining_amount} value={form.amount} onChange={e => set('amount', e.target.value)} /></div>
        </div>
        {create && <div className="flex gap-3 items-center"><Switch id="advance-cash" data-testid="advance-cash" checked={form.is_cash} onCheckedChange={v => setForm(f => ({ ...f, is_cash: v, bank_account_id: '' }))} /><Label htmlFor="advance-cash">Cash payment</Label></div>}
        {create && form.is_cash && <CashWalletPicker value={form.pay_from_wallet_id} onChange={v => set('pay_from_wallet_id', v)} amount={form.amount} testId="advance-wallet" />}
        {(create ? !form.is_cash : form.settlement_type === 'bank_refund') && <BankField prefix="advance" banks={banks} value={form.bank_account_id} onChange={v => set('bank_account_id', v)} />}
        <div className="space-y-2"><Label htmlFor="advance-remarks">{create ? 'Purpose / reference' : 'Settlement reason'}</Label><Input id="advance-remarks" data-testid="advance-remarks" required minLength={3} maxLength={500} value={form.remarks || ''} onChange={e => set('remarks', e.target.value)} /></div>
        {create && photos && <FormPhotos photos={photos} siteId={form.site_id} />}
        {error && <p role="alert" data-testid="advance-action-error" className="text-sm text-red-700 break-words">{error}</p>}
        <div className="flex justify-end gap-3"><Button data-testid="advance-cancel" type="button" variant="outline" disabled={saving} onClick={onClose}>Cancel</Button><Button data-testid="advance-save" type="submit" disabled={saving}>{saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}Save</Button></div>
      </form>
    </DialogContent>
  </Dialog>;
};