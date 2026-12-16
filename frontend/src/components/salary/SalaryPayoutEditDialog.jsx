import React, { useEffect, useState } from 'react';
import { Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import { ScopedControl } from '../access/ScopedControl';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { FIT_DIALOG, FIT_FOOTER } from './SalaryPayParts';
import { formatLedgerMoney as formatCurrency } from '../ledger/ledgerFormat';

// Edit of a salary payout: amount / date / mode / bank / remarks; the payment line and the slip balance follow; back to Checking.
export const SalaryPayoutEditDialog = ({ api, payment, onClose, onDone }) => {
  const [form, setForm] = useState({ amount: payment.amount, payment_date: payment.payment_date, payment_mode: payment.payment_mode || 'bank',
    bank_account_id: payment.bank_account_id || '', remarks: payment.remarks || '', correction_reason: '' });
  const [banks, setBanks] = useState([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  useEffect(() => { api.get('/api/bank-accounts', { params: { limit: 200 } }).then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => setError('Bank list could not be loaded')); }, [api]);
  const cash = form.payment_mode === 'cash';
  const submit = async e => {
    e.preventDefault(); setSaving(true); setError('');
    try {
      const r = await api.put(`/api/salary-v2/payments/${payment.id}`, { ...form, amount: Number(form.amount), bank_account_id: cash ? null : form.bank_account_id || null });
      toast.success(r.data.message); onDone();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Payout could not be updated'); }
    finally { setSaving(false); }
  };
  return <Dialog open onOpenChange={open => !open && !saving && onClose()}>
    <DialogContent data-testid="salary-edit-dialog" className={`max-w-md ${FIT_DIALOG}`} style={{ width: 'min(28rem, calc(100vw - 2rem))' }}>
      <DialogHeader><DialogTitle className="flex items-center gap-2"><Pencil className="w-5 h-5 text-teal-700" />Edit salary payout {payment.pay_no}</DialogTitle></DialogHeader>
      <ScopedControl as="form" policy={{ permission: 'finance.salary.edit' }} onSubmit={submit} className="space-y-3" data-testid="salary-edit-form">
        <p className="text-sm text-slate-600 break-words" data-testid="salary-edit-original">{payment.staff_name} · {payment.month} · was {formatCurrency(payment.amount)}</p>
        <div className="grid grid-cols-2 gap-3">
          <label className="block text-xs font-medium text-slate-700">Amount<ScopedControl as={Input} policy={{ action: 'local' }} type="number" step="0.01" min="0.01" required value={form.amount} onChange={e => set('amount', e.target.value)} data-testid="salary-edit-amount" /></label>
          <label className="block text-xs font-medium text-slate-700">Date<ScopedControl as={Input} policy={{ action: 'local' }} type="date" entry required value={form.payment_date} onChange={e => set('payment_date', e.target.value)} data-testid="salary-edit-date" /></label>
        </div>
        <label className="block text-xs font-medium text-slate-700">Mode
          <ScopedControl as="select" policy={{ action: 'local' }} className="w-full rounded border p-2 bg-white text-sm" value={form.payment_mode} onChange={e => set('payment_mode', e.target.value)} data-testid="salary-edit-mode">
            {['bank', 'upi', 'cheque', 'cash'].map(m => <option key={m} value={m}>{m.toUpperCase()}</option>)}
          </ScopedControl></label>
        {!cash && <label className="block text-xs font-medium text-slate-700">Bank account
          <ScopedControl as="select" policy={{ action: 'local' }} className="w-full rounded border p-2 bg-white text-sm" required value={form.bank_account_id} onChange={e => set('bank_account_id', e.target.value)} data-testid="salary-edit-bank">
            <option value="">Choose bank</option>{form.bank_account_id && !banks.some(b => b.id === form.bank_account_id) && <option value={form.bank_account_id}>Current bank of this payout</option>}{banks.filter(b => b.status !== 'inactive').map(b => <option key={b.id} value={b.id}>{b.bank_name || b.name} {(b.account_no || '').slice(-4)}</option>)}
          </ScopedControl></label>}
        <label className="block text-xs font-medium text-slate-700">Remarks<ScopedControl as={Input} policy={{ action: 'local' }} value={form.remarks} onChange={e => set('remarks', e.target.value)} data-testid="salary-edit-remarks" /></label>
        <label className="block text-xs font-medium text-slate-700">Correction reason<ScopedControl as={Input} policy={{ action: 'local' }} value={form.correction_reason} onChange={e => set('correction_reason', e.target.value)} placeholder="Kya badla aur kyon" data-testid="salary-edit-reason" /></label>
        <p className="text-xs text-slate-500">Payment line aur slip ka balance saath badlenge; dono dobara Checking mein jayenge. Bank payout cash nahi banta (Reverse + naya cash payout).</p>
        {error && <p role="alert" className="text-sm text-red-700" data-testid="salary-edit-error">{error}</p>}
        <DialogFooter className={FIT_FOOTER}>
          <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" data-testid="salary-edit-cancel" onClick={onClose}>Cancel</ScopedControl>
          <ScopedControl as={Button} policy={{ permission: 'finance.salary.edit' }} type="submit" data-testid="salary-edit-save" disabled={saving}>{saving && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}Save changes</ScopedControl>
        </DialogFooter>
      </ScopedControl>
    </DialogContent>
  </Dialog>;
};
