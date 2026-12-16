import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../ui/dialog';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { walletApi, errorText } from './factoryCashApi';
import { todayIST } from '../../utils/istDate';

const localToday = todayIST;

export const CancelPaymentDialog = ({ payment, open, onClose, onDone }) => {
  const [form, setForm] = useState({ reversal_date: '', reason: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    if (open) { const t = localToday(); setForm({ reversal_date: t < payment.payment_date ? payment.payment_date : t, reason: '' }); setError(''); }
  }, [open, payment.payment_date]);

  const save = async () => {
    if (form.reason.trim().length < 5) { setError('Write a reason of at least 5 letters'); return; }
    setSaving(true); setError('');
    try {
      const r = await walletApi.post(`/api/payments/${payment.id}/reverse`, { reversal_date: form.reversal_date, reason: form.reason.trim() });
      toast.success(payment.is_cash ? 'Payment cancelled; cash returned to the wallet' : 'Payment cancelled');
      onDone(r.data.reversal);
    } catch (err) { setError(errorText(err, 'Could not cancel the payment')); }
    finally { setSaving(false); }
  };

  return (
    <Dialog open={open} onOpenChange={o => !o && !saving && onClose()}>
      <DialogContent className="max-w-md" data-testid="cancel-payment-dialog">
        <DialogHeader>
          <DialogTitle>Cancel payment {payment.payment_no}</DialogTitle>
          <DialogDescription>
            A dated contra entry of {formatLedgerMoney(-payment.amount)} is added; the original stays in history.
            {payment.payment_kind && payment.payment_kind !== 'payment' && <> Dono hisse saath ulte hote hain: {payment.payment_kind === 'payment_tds' && <>party {formatLedgerMoney(payment.amount - payment.tds_amount)} + </>}Individual TDS {formatLedgerMoney(payment.tds_amount)}.</>}
            {payment.is_cash && <> The cash goes back to <span className="font-semibold">{payment.cash_wallet_name || 'its cash wallet'}</span>.</>}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1"><Label>Cancel date</Label>
            <Input type="date" entry min={payment.payment_date} value={form.reversal_date} onChange={e => setForm(f => ({ ...f, reversal_date: e.target.value }))} data-testid="cancel-payment-date" />
          </div>
          <div className="space-y-1"><Label>Reason</Label>
            <Input value={form.reason} maxLength={300} placeholder="e.g. Entered twice by mistake" onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} data-testid="cancel-payment-reason" />
          </div>
          {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="cancel-payment-error">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" disabled={saving} onClick={onClose} data-testid="cancel-payment-close">Keep payment</Button>
          <Button onClick={save} data-access-permission="finance.payment.edit" disabled={saving} className="bg-red-600 hover:bg-red-700" data-testid="cancel-payment-confirm">
            {saving ? 'Cancelling…' : 'Cancel payment'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
