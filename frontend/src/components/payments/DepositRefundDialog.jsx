import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { CalendarClock, Undo2 } from 'lucide-react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../ui/dialog';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { walletApi, errorText } from '../wallet/factoryCashApi';
import { todayIST } from '../../utils/istDate';
import { ForfeitForm, ForfeitList } from './DepositForfeitPanel';
import { DepositReturnDate } from './DepositReturnDate';

// Phase 2.1b: a Jama coming back is its own entry on the day it comes — minus kharcha that day, money into the bank.
export const canRefund = p => p.payment_purpose === 'deposit' && p.amount > 0 && p.source_module !== 'deposit_refund'
  && p.status !== 'reversed' && p.checked_status !== 'rejected';

const Position = ({ pos }) => (
  <div className="grid grid-cols-4 gap-2 rounded-xl bg-emerald-50 p-3 text-xs" data-testid="deposit-refund-position">
    <div><p className="text-slate-500">Jama diya</p><p className="font-bold text-slate-800" data-testid="deposit-refund-given">{formatLedgerMoney(pos.amount)}</p></div>
    <div><p className="text-slate-500">Wapas aaya</p><p className="font-bold text-slate-800" data-testid="deposit-refund-returned">{formatLedgerMoney(pos.returned)}</p></div>
    <div><p className="text-slate-500">Zabt</p><p className="font-bold text-amber-800" data-testid="deposit-refund-forfeited">{formatLedgerMoney(pos.forfeited || 0)}</p></div>
    <div><p className="text-slate-500">Baaki</p><p className="font-bold text-emerald-800" data-testid="deposit-refund-left">{formatLedgerMoney(pos.left)}</p></div>
  </div>
);

const Modes = ({ mode, setMode }) => (
  <div className="flex gap-2" role="tablist" data-testid="deposit-mode">
    {[['refund', 'Paisa wapas aaya'], ['zabt', 'Zabt hua (wapas nahi aayega)']].map(([k, label]) => (
      <button key={k} type="button" role="tab" aria-selected={mode === k} onClick={() => setMode(k)} data-testid={`deposit-mode-${k}`}
        className={`rounded-full border px-3 py-1 text-xs font-bold transition-colors duration-150 ${mode === k ? 'border-emerald-700 bg-emerald-700 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}>{label}</button>))}
  </div>
);

const RefundForm = ({ payment, banks, form, setForm }) => (
  <div className="space-y-3">
    <div className="grid grid-cols-2 gap-3">
      <div className="space-y-1"><Label>Wapsi ki tareekh</Label>
        <Input type="date" entry min={payment.payment_date} value={form.refund_date} onChange={e => setForm(f => ({ ...f, refund_date: e.target.value }))} data-testid="deposit-refund-date" />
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

export const DepositRefundDialog = ({ payment, open, onClose, onDone, canMove = true }) => {
  const [pos, setPos] = useState(null);
  const [banks, setBanks] = useState([]);
  const [form, setForm] = useState({ refund_date: '', amount: '', bank_account_id: '', remarks: '' });
  const [zabt, setZabt] = useState({ forfeit_date: '', amount: '', reason: '' });
  const [mode, setMode] = useState('refund');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!open) return;
    const t = todayIST();
    const day = t < payment.payment_date ? payment.payment_date : t;
    setPos(null); setError('');
    Promise.all([walletApi.get(`/api/payments/${payment.id}/deposit-position`), walletApi.get('/api/bank-accounts')]).then(([p, b]) => {
      const list = b.data.bank_accounts || b.data.accounts || [];
      setPos(p.data); setBanks(list);
      setForm({ refund_date: day, amount: String(p.data.left || ''), bank_account_id: payment.bank_account_id || list[0]?.id || '', remarks: '' });
      setZabt({ forfeit_date: day, amount: String(p.data.left || ''), reason: '' });
    }).catch(err => setError(errorText(err, 'Jama ki jaankari nahi mili')));
  }, [open, tick, payment.id, payment.payment_date, payment.bank_account_id]);

  const save = async () => {
    const amount = Number(mode === 'zabt' ? zabt.amount : form.amount);
    if (!(amount > 0) || amount > pos.left) { setError(`Amount 0 se zyada aur baaki (${formatLedgerMoney(pos.left)}) tak hona chahiye`); return; }
    if (mode === 'refund' && !form.bank_account_id) { setError('Bank chuniye'); return; }
    if (mode === 'zabt' && !zabt.reason.trim()) { setError('Zabt hone ka kaaran likhiye'); return; }
    setSaving(true); setError('');
    try {
      if (mode === 'zabt') {
        await walletApi.post(`/api/payments/${payment.id}/deposit-forfeit`, { ...zabt, amount, reason: zabt.reason.trim() });
        toast.success('Jama zabt likh diya; kharcha nahi badla');
      } else {
        await walletApi.post(`/api/payments/${payment.id}/deposit-refund`, { ...form, amount, remarks: form.remarks.trim() });
        toast.success('Jama wapas likh diya; usi din kharcha mein minus');
      }
      onDone();
    } catch (err) { setError(errorText(err, mode === 'zabt' ? 'Zabt save nahi hua' : 'Jama wapas save nahi hua')); }
    finally { setSaving(false); }
  };

  return (
    <Dialog open={open} onOpenChange={o => !o && !saving && onClose()}>
      <DialogContent className="max-w-md" data-testid="deposit-refund-dialog">
        <DialogHeader>
          <DialogTitle>Jama wapas / zabt · {payment.payment_no}</DialogTitle>
          <DialogDescription>Wapsi: nayi entry, usi din kharcha mein minus, paisa bank mein. Zabt: kharcha nahi badalta, sirf baaki kam. Jama ki entry nahi badalti.</DialogDescription>
        </DialogHeader>
        {pos ? (
          <div className="space-y-3">
            <Position pos={pos} />
            <DepositReturnDate payment={payment} pos={pos} onSaved={() => setTick(n => n + 1)} />
            {canMove && <Modes mode={mode} setMode={m => { setMode(m); setError(''); }} />}
            {canMove && (mode === 'zabt' ? <ForfeitForm payment={payment} form={zabt} setForm={setZabt} /> : <RefundForm payment={payment} banks={banks} form={form} setForm={setForm} />)}
            <ForfeitList payment={payment} rows={pos.forfeits} onDone={() => setTick(n => n + 1)} />
          </div>
        ) : !error && <p className="text-sm text-slate-500" data-testid="deposit-refund-loading">Loading…</p>}
        {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="deposit-refund-error">{error}</p>}
        <DialogFooter>
          <Button variant="outline" disabled={saving} onClick={onClose} data-testid="deposit-refund-close">Band karein</Button>
          {canMove && <Button onClick={save} data-access-permission="finance.payment.create" disabled={saving || !pos || pos.left <= 0} className="bg-emerald-700 hover:bg-emerald-800" data-testid="deposit-refund-save">
            {saving ? 'Saving…' : mode === 'zabt' ? 'Zabt save karein' : 'Wapsi save karein'}
          </Button>}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// R-BUG-181: a payment editor without the create right still opens the jama to see / change its return date (no refund or zabt there).
export const DepositDateButton = ({ payment, onDone }) => {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button size="sm" variant="ghost" title="Wapsi ki tareekh" onClick={e => { e.stopPropagation(); setOpen(true); }} data-testid={`deposit-date-btn-${payment.id}`}>
        <CalendarClock className="w-4 h-4 text-slate-600" />
      </Button>
      {open && <span onClick={e => e.stopPropagation()} onKeyDown={e => e.stopPropagation()}><DepositRefundDialog payment={payment} open={open} canMove={false} onClose={() => setOpen(false)} onDone={() => { setOpen(false); onDone(); }} /></span>}
    </>
  );
};

export const DepositRefundButton = ({ payment, onDone }) => {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button size="sm" variant="ghost" title="Jama wapas aaya / zabt hua" onClick={e => { e.stopPropagation(); setOpen(true); }} data-testid={`deposit-refund-btn-${payment.id}`}>
        <Undo2 className="w-4 h-4 text-emerald-700" />
      </Button>
      {/* the dialog sits inside a clickable table row: its clicks must not open the row */}
      {open && <span onClick={e => e.stopPropagation()} onKeyDown={e => e.stopPropagation()}><DepositRefundDialog payment={payment} open={open} onClose={() => setOpen(false)} onDone={() => { setOpen(false); onDone(); }} /></span>}
    </>
  );
};
