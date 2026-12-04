import React, { useEffect, useState } from 'react';
import { Check, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { CashWalletPicker } from '../wallet/CashWalletPicker';
import { loanAPI, bankAPI } from '../../services/api';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { Input } from '../ui/input';
import { Button } from '../ui/button';

export const loanError = e => typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Save could not complete. Check the amounts and dates.';
export const loanMoney = n => Number(n || 0).toLocaleString('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2 });
export const loanActionPermission = kind => `finance.loan.${['drawdown', 'payment', 'refund'].includes(kind) ? 'create' : 'edit'}`;
const CASH = '__cash__';
const titles = { payment: 'Record payment', drawdown: 'Record drawdown', refund: 'Refund prepaid interest', rate: 'Change interest rate', reverse: 'Reverse payment', 'edit-payment': 'Edit repayment', close: 'Close loan', override: 'Correct period interest' };

export const LoanAction = ({ action, loan, position, onClose, onSaved }) => {
  const src = action.kind === 'edit-payment' ? action.source : null;   // Edit of a repayment starts from its saved values
  const [form, setForm] = useState({ date: src?.date || position.as_of, amount: '', principal: src ? String(src.allocation_principal ?? 0) : '0', interest: src ? String(src.allocation_interest ?? '') : '',
    interest_rate: '', bank_account_id: src?.bank_account_id || '', pay_from_wallet_id: '', linked_schedule_id: src?.linked_schedule_id || '', reason: '' });
  const [banks, setBanks] = useState([]);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const set = (field, value) => setForm(p => ({ ...p, [field]: value }));
  const kind = action.kind;
  const cash = ['drawdown', 'payment', 'refund', 'edit-payment'].includes(kind);
  const repayment = ['payment', 'edit-payment'].includes(kind);
  useEffect(() => {
    if (cash) bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => setError('Bank accounts could not be loaded.'));
  }, [cash]);
  const submit = async e => {
    e.preventDefault(); setSaving(true); setError('');
    const dated = { date: form.date, reason: form.reason };
    const viaCash = kind === 'drawdown' && form.bank_account_id === CASH;
    const bank = { bank_account_id: viaCash ? null : (form.bank_account_id || null) };
    try {
      let res;
      if (kind === 'payment') res = await loanAPI.addPayment(loan.id, { date: form.date, ...bank, pay_from_wallet_id: form.bank_account_id ? null : (form.pay_from_wallet_id || null), amount_total: Math.round((Number(form.principal) + Number(form.interest)) * 100) / 100, allocation_principal: Number(form.principal), allocation_interest: Number(form.interest), linked_schedule_id: form.linked_schedule_id || null, remarks: form.reason });
      if (kind === 'drawdown') res = await loanAPI.addDisbursement(loan.id, { date: form.date, ...bank, is_cash: viaCash, amount: Number(form.amount), remarks: form.reason });
      if (kind === 'refund') res = await loanAPI.refund(loan.id, { ...dated, ...bank, amount: Number(form.amount), linked_schedule_id: form.linked_schedule_id || null });
      if (kind === 'rate') await loanAPI.changeRate(loan.id, { ...dated, interest_rate: Number(form.interest_rate) });
      if (kind === 'reverse') await loanAPI.reverse(loan.id, action.source.id, dated);
      if (kind === 'edit-payment') res = await loanAPI.editPayment(loan.id, src.id, { date: form.date, ...bank, amount_total: Math.round((Number(form.principal) + Number(form.interest)) * 100) / 100,
        allocation_principal: Number(form.principal), allocation_interest: Number(form.interest), linked_schedule_id: form.linked_schedule_id || null, remarks: src.remarks || null, correction_reason: form.reason });
      if (kind === 'close') await loanAPI.close(loan.id, dated);
      if (kind === 'override') await loanAPI.overrideInterest(loan.id, form.linked_schedule_id, { effective_date: form.date, reason: form.reason, interest_due_override: Number(form.amount) });
      if (res?.data?.message) toast.success(res.data.message);
      await onSaved(form.date); onClose();
    } catch (e) { setError(loanError(e)); } finally { setSaving(false); }
  };
  const input = (name, label, type = 'text', extra = {}) => <label className="min-w-0 space-y-1 text-sm" key={name}>{label}<Input data-testid={`loan-action-${name.replaceAll('_', '-')}`} type={type} value={form[name]} onChange={e => set(name, e.target.value)} required {...extra} /></label>;
  return <Dialog open onOpenChange={open => !open && !saving && onClose()}>
    <DialogContent className="max-w-lg max-h-[90dvh] overflow-y-auto" data-testid="loan-action-dialog">
      <DialogHeader><DialogTitle>{titles[kind]}</DialogTitle></DialogHeader>
      <form className="space-y-4 min-w-0" onSubmit={submit} data-access-permission={loanActionPermission(kind)} data-testid="loan-action-form">
        {input('date', 'Effective date', 'date', { min: loan.start_date })}
        {repayment && <div className="grid grid-cols-2 gap-3">{input('principal', 'Principal (₹)', 'number', { min: 0, step: '0.01' })}{input('interest', 'Interest (₹)', 'number', { min: 0, step: '0.01' })}<p className="col-span-2 font-semibold" data-testid="loan-action-total">Total: {loanMoney(Number(form.principal) + Number(form.interest))}</p></div>}
        {['drawdown', 'refund', 'override'].includes(kind) && input('amount', kind === 'override' ? 'Agreed period interest (₹)' : 'Amount (₹)', 'number', { min: kind === 'override' ? 0 : 0.01, step: '0.01' })}
        {kind === 'rate' && input('interest_rate', 'Annual interest rate (%)', 'number', { min: 0, step: '0.0001' })}
        {['payment', 'edit-payment', 'refund', 'override'].includes(kind) && <label className="block text-sm space-y-1">Interest allocation<select data-testid="loan-action-pool" className="w-full min-w-0 rounded border p-2 bg-white" value={form.linked_schedule_id} onChange={e => set('linked_schedule_id', e.target.value)} required={kind === 'override'}>
          <option value="">{kind === 'override' ? 'Select period' : 'Unrestricted interest pool'}</option>
          {position.schedule.filter(s => s.is_materialized).map(s => <option key={s.id} value={s.id} data-testid={`loan-pool-${s.id}`}>{s.period_start_date} → {s.period_end_date}</option>)}
        </select></label>}
        {cash && <label className="block text-sm space-y-1">{kind === 'refund' ? 'Refund received into' : 'Bank / cash'}<select data-testid="loan-action-bank" className="w-full min-w-0 rounded border p-2 bg-white" value={form.bank_account_id} onChange={e => set('bank_account_id', e.target.value)} required={kind === 'drawdown'}>
          <option value="">{kind === 'drawdown' ? 'Select receiving bank or cash' : 'Cash'}</option>
          {kind === 'drawdown' && <option value={CASH} data-testid="loan-bank-cash">Cash — Factory wallet me jama</option>}
          {banks.filter(b => b.status !== 'inactive').map(b => <option data-testid={`loan-bank-${b.id}`} key={b.id} value={b.id}>{b.bank_name || b.name} {b.account_no || b.account_number || ''}</option>)}
        </select></label>}
        {kind === 'payment' && !form.bank_account_id && <CashWalletPicker value={form.pay_from_wallet_id} onChange={v => set('pay_from_wallet_id', v)} amount={Number(form.principal) + Number(form.interest)} testId="loan-action-wallet" />}
        {kind === 'reverse' && <p className="text-sm break-words" data-testid="loan-reversal-source">{action.source.date} · {loanMoney(action.source.amount_total)} · {action.source.id}</p>}
        {kind === 'edit-payment' && <p className="text-xs text-slate-500" data-testid="loan-edit-note">Payment line bhi saath badlegi aur dobara Checking mein jayegi.</p>}
        {input('reason', kind === 'edit-payment' ? 'Correction reason' : cash && kind !== 'refund' ? 'Reference / remarks' : 'Reason', 'text', { required: !['payment', 'drawdown'].includes(kind), minLength: ['payment', 'drawdown'].includes(kind) ? 0 : 3, maxLength: 1000 })}
        {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="loan-action-error">{error}{error.includes('Factory Cash Wallet') && <> <Link to="/roznamcha/wallets" className="underline font-semibold" data-testid="loan-action-wallet-setup">Wallet Setup kholiye</Link></>}</p>}
        <div className="flex gap-2 justify-end"><Button type="button" variant="outline" disabled={saving} onClick={onClose} data-testid="loan-action-cancel">Cancel</Button><Button disabled={saving} type="submit" data-testid="loan-action-save" data-access-permission={loanActionPermission(kind)}>{saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Check className="w-4 h-4 mr-2" />}Save</Button></div>
      </form>
    </DialogContent>
  </Dialog>;
};