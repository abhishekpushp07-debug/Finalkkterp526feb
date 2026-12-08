import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Undo2 } from 'lucide-react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../ui/dialog';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { walletApi, errorText } from '../wallet/factoryCashApi';
import { todayIST } from '../../utils/istDate';

// Phase 2.1b: a Jama coming back is its own entry on the day it comes — minus kharcha that day, money into the bank.
export const canRefund = p => p.payment_purpose === 'deposit' && p.amount > 0 && p.source_module !== 'deposit_refund'
  && p.status !== 'reversed' && p.checked_status !== 'rejected';

const RefundForm = ({ payment, pos, banks, form, setForm }) => (
  <div className="space-y-3">
    <div className="grid grid-cols-3 gap-2 rounded-xl bg-emerald-50 p-3 text-xs" data-testid="deposit-refund-position">
      <div><p className="text-slate-500">Jama diya</p><p className="font-bold text-slate-800" data-testid="deposit-refund-given">{formatLedgerMoney(pos.amount)}</p></div>
      <div><p className="text-slate-500">Wapas aaya</p><p className="font-bold text-slate-800" data-testid="deposit-refund-returned">{formatLedgerMoney(pos.returned)}</p></div>
      <div><p className="text-slate-500">Baaki</p><p className="font-bold text-emerald-800" data-testid="deposit-refund-left">{formatLedgerMoney(pos.left)}</p></div>
    </div>
    <div className="grid grid-cols-2 gap-3">
      <div className="space-y-1"><Label>Wapsi ki tareekh</Label>
        <Input type="date" min={payment.payment_date} value={form.refund_date} onChange={e => setForm(f => ({ ...f, refund_date: e.target.value }))} data-testid="deposit-refund-date" />
      </div>
      <div className="space-y-1"><Label>Kitna wapas aaya</Label>
        <Input type="number" min="0" step="0.01" value={form.amount} onChange={e => setForm(f => ({ ...f, amount: e.target.value }))} data-testid="deposit-refund-amount" />
      </div>
    </div>
    <div className="space-y-1"><Label>Kis bank mein aaya</Label>
      <Select value={form.bank_account_id} onValueChange={v => setForm(f => ({ ...f, bank_account_id: v }))}>
        <SelectTrigger data-testid="deposit-refund-bank"><SelectValue placeholder="Bank chuniye..." /></SelectTrigger>
        <SelectContent>{banks.map(b => <SelectItem key={b.id} value={b.id} data-testid={`deposit-refund-bank-option-${b.id}`}>{b.bank_name}{b.account_no ? ` · ${String(b.account_no).slice(-4)}` : ''}</SelectItem>)}</SelectContent>
      </Select>
    </div>
    <div className="space-y-1"><Label>Remarks</Label>
      <Input value={form.remarks} maxLength={300} placeholder="e.g. Security wapas, kaam poora" onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))} data-testid="deposit-refund-remarks" />
    </div>
  </div>
);

export const DepositRefundDialog = ({ payment, open, onClose, onDone }) => {
  const [pos, setPos] = useState(null);
  const [banks, setBanks] = useState([]);
  const [form, setForm] = useState({ refund_date: '', amount: '', bank_account_id: '', remarks: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    if (!open) return;
    const t = todayIST();
    setPos(null); setError('');
    Promise.all([walletApi.get(`/api/payments/${payment.id}/deposit-position`), walletApi.get('/api/bank-accounts')]).then(([p, b]) => {
      const list = b.data.bank_accounts || b.data.accounts || [];
      setPos(p.data); setBanks(list);
      setForm({ refund_date: t < payment.payment_date ? payment.payment_date : t, amount: String(p.data.left || ''), bank_account_id: payment.bank_account_id || list[0]?.id || '', remarks: '' });
    }).catch(err => setError(errorText(err, 'Jama ki jaankari nahi mili')));
  }, [open, payment.id, payment.payment_date, payment.bank_account_id]);

  const save = async () => {
    const amount = Number(form.amount);
    if (!(amount > 0) || amount > pos.left) { setError(`Amount 0 se zyada aur baaki (${formatLedgerMoney(pos.left)}) tak hona chahiye`); return; }
    if (!form.bank_account_id) { setError('Bank chuniye'); return; }
    setSaving(true); setError('');
    try {
      await walletApi.post(`/api/payments/${payment.id}/deposit-refund`, { ...form, amount, remarks: form.remarks.trim() });
      toast.success('Jama wapas likh diya; usi din kharcha mein minus');
      onDone();
    } catch (err) { setError(errorText(err, 'Jama wapas save nahi hua')); }
    finally { setSaving(false); }
  };

  return (
    <Dialog open={open} onOpenChange={o => !o && !saving && onClose()}>
      <DialogContent className="max-w-md" data-testid="deposit-refund-dialog">
        <DialogHeader>
          <DialogTitle>Jama wapas aaya · {payment.payment_no}</DialogTitle>
          <DialogDescription>Wapsi ki nayi entry banegi: usi din kharcha mein minus, paisa bank mein. Jama ki entry nahi badalti.</DialogDescription>
        </DialogHeader>
        {pos ? <RefundForm payment={payment} pos={pos} banks={banks} form={form} setForm={setForm} /> : !error && <p className="text-sm text-slate-500" data-testid="deposit-refund-loading">Loading…</p>}
        {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="deposit-refund-error">{error}</p>}
        <DialogFooter>
          <Button variant="outline" disabled={saving} onClick={onClose} data-testid="deposit-refund-close">Band karein</Button>
          <Button onClick={save} data-access-permission="finance.payment.create" disabled={saving || !pos || pos.left <= 0} className="bg-emerald-700 hover:bg-emerald-800" data-testid="deposit-refund-save">
            {saving ? 'Saving…' : 'Wapsi save karein'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

export const DepositRefundButton = ({ payment, onDone }) => {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button size="sm" variant="ghost" title="Jama wapas aaya" onClick={e => { e.stopPropagation(); setOpen(true); }} data-testid={`deposit-refund-btn-${payment.id}`}>
        <Undo2 className="w-4 h-4 text-emerald-700" />
      </Button>
      {/* the dialog sits inside a clickable table row: its clicks must not open the row */}
      {open && <span onClick={e => e.stopPropagation()} onKeyDown={e => e.stopPropagation()}><DepositRefundDialog payment={payment} open={open} onClose={() => setOpen(false)} onDone={() => { setOpen(false); onDone(); }} /></span>}
    </>
  );
};
