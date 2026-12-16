import React, { useState } from 'react';
import { Loader2, RotateCcw } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { FIT_DIALOG, FIT_FOOTER } from './SalaryPayParts';
import { formatLedgerMoney as formatCurrency } from '../ledger/ledgerFormat';
import { todayIST } from '../../utils/istDate';

const today = () => todayIST();

export const SalaryPayoutReverseDialog = ({ api, payment, onClose, onDone }) => {
  const [form, setForm] = useState({ reversal_date: today(), reason: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const submit = async e => {
    e.preventDefault(); setSaving(true); setError('');
    try {
      const r = await api.post(`/api/salary-v2/payments/${payment.id}/reverse`, form);
      toast.success(r.data.message); onDone();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Reversal could not be recorded'); }
    finally { setSaving(false); }
  };
  return <Dialog open={!!payment} onOpenChange={open => !open && onClose()}>
    <DialogContent data-testid="salary-reverse-dialog" className={`max-w-md ${FIT_DIALOG}`} style={{ width: 'min(28rem, calc(100vw - 2rem))' }}>
      <DialogHeader><DialogTitle className="flex items-center gap-2"><RotateCcw className="w-5 h-5 text-rose-600" />Reverse salary payout</DialogTitle></DialogHeader>
      <form onSubmit={submit} className="space-y-4" data-testid="salary-reverse-form">
        <p className="text-sm text-slate-600 break-words" data-testid="salary-reverse-original">{payment?.pay_no} · {payment?.staff_name} · {formatCurrency(payment?.amount)} · paid {payment?.payment_date}</p>
        <p className="text-xs text-slate-500">A dated contra restores the salary payable and the paid cash once. The original payout and payroll cost stay unchanged.</p>
        <label className="block text-xs font-medium text-slate-700">Reversal date
          <Input data-testid="salary-reverse-date" type="date" entry min={payment?.payment_date} value={form.reversal_date} onChange={e => setForm(f => ({ ...f, reversal_date: e.target.value }))} required />
        </label>
        <label className="block text-xs font-medium text-slate-700">Reason
          <Input data-testid="salary-reverse-reason" minLength={5} value={form.reason} onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} placeholder="Why is this payout being reversed?" required />
        </label>
        {error && <p role="alert" className="text-sm text-red-700" data-testid="salary-reverse-error">{error}</p>}
        <DialogFooter className={FIT_FOOTER}>
          <Button type="button" variant="outline" data-testid="salary-reverse-cancel" onClick={onClose}>Cancel</Button>
          <Button type="submit" data-testid="salary-reverse-save" className="bg-rose-600 hover:bg-rose-700" disabled={saving}>
            {saving && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}Reverse payout
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  </Dialog>;
};
