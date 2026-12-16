import React, { useState } from 'react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { walletApi, errorText } from '../wallet/factoryCashApi';

// Pocket 6 (owner 9 Dec): the department kept the jama. Kharcha does not change (it was kharcha the day it was given); only its baaki goes down.
export const ForfeitForm = ({ payment, form, setForm }) => (
  <div className="space-y-3" data-testid="deposit-forfeit-form">
    <p className="rounded-lg bg-amber-50 p-2 text-xs text-amber-900" data-testid="deposit-forfeit-note">Paisa wapas nahi aayega. Kharcha nahi badlega; sirf jama ka baaki kam hoga. CA ki Tally me 'EMD / Security Forfeited'.</p>
    <div className="grid grid-cols-2 gap-3">
      <div className="space-y-1"><Label>Zabt ki tareekh</Label>
        <Input type="date" entry min={payment.payment_date} value={form.forfeit_date} onChange={e => setForm(f => ({ ...f, forfeit_date: e.target.value }))} data-testid="deposit-forfeit-date" />
      </div>
      <div className="space-y-1"><Label>Kitna zabt hua</Label>
        <Input type="number" min="0" step="0.01" value={form.amount} onChange={e => setForm(f => ({ ...f, amount: e.target.value }))} data-testid="deposit-forfeit-amount" />
      </div>
    </div>
    <div className="space-y-1"><Label>Kaaran</Label>
      <Input value={form.reason} maxLength={300} placeholder="e.g. Kaam time par poora nahi hua, EMD zabt" onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} data-testid="deposit-forfeit-reason" />
    </div>
  </div>
);

const ForfeitLine = ({ payment, row, onDone }) => {
  const [reason, setReason] = useState('');
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const undo = async () => {
    if (!reason.trim()) { toast.error('Zabt hatane ka kaaran likhiye'); return; }
    setBusy(true);
    try {
      await walletApi.post(`/api/payments/${payment.id}/deposit-forfeit/${row.id}/undo`, { reason: reason.trim() });
      toast.success('Zabt hata diya; jama phir se baaki mein');
      onDone();
    } catch (err) { toast.error(errorText(err, 'Zabt nahi hata')); }
    finally { setBusy(false); }
  };
  return (
    <li className="rounded-lg border border-slate-200 p-2 text-xs" data-testid={`deposit-forfeit-line-${row.id}`}>
      <div className="flex items-center justify-between gap-2">
        <span className={row.undone_at ? 'text-slate-400 line-through' : 'text-slate-800'}>{row.forfeit_date} · Zabt {formatLedgerMoney(row.amount)} · {row.reason}</span>
        {row.undone_at ? <span className="text-slate-500" data-testid={`deposit-forfeit-undone-${row.id}`}>hataya: {row.undo_reason}</span>
          : <Button size="sm" variant="ghost" onClick={() => setOpen(o => !o)} data-testid={`deposit-forfeit-undo-open-${row.id}`}>Hatayein</Button>}
      </div>
      {open && !row.undone_at && (
        <div className="mt-2 flex gap-2">
          <Input value={reason} maxLength={300} placeholder="Kyun hata rahe hain" onChange={e => setReason(e.target.value)} data-testid={`deposit-forfeit-undo-reason-${row.id}`} />
          <Button size="sm" disabled={busy} onClick={undo} data-access-permission="finance.payment.create" data-testid={`deposit-forfeit-undo-${row.id}`}>{busy ? '…' : 'Zabt hatayein'}</Button>
        </div>)}
    </li>
  );
};

export const ForfeitList = ({ payment, rows, onDone }) => (rows?.length ? (
  <ul className="space-y-1" data-testid="deposit-forfeit-list">{rows.map(r => <ForfeitLine key={r.id} payment={payment} row={r} onDone={onDone} />)}</ul>
) : null);
