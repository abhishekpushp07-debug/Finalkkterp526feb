import React, { useEffect, useState } from 'react';
import { receiptAPI, bankAPI } from '../services/api';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { Input } from './ui/input';

export const ReceiptAction = ({ receipt, action, asOf, onClose, onSaved }) => {
  const [form, setForm] = useState({ date: asOf, reason: '', reference: '', component: 'retention', kind: 'collection', amount: '', bank_account_id: receipt.bank_account_id || '' });
  const [banks, setBanks] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (key, value) => setForm(p => ({ ...p, [key]: value }));
  useEffect(() => { bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => setError('Banks could not be loaded')); }, []);
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    const dated = { date: form.date, reason: form.reason, reference: form.reference };
    try {
      if (action.kind === 'settle') await receiptAPI.settle(receipt.id, { ...dated, component: form.component, kind: form.kind, amount: Number(form.amount), bank_account_id: form.kind === 'collection' ? form.bank_account_id : null });
      else if (action.event) await receiptAPI.reverseEvent(receipt.id, action.event.id, dated);
      else await receiptAPI.reverse(receipt.id, dated);
      onSaved(form.date); onClose();
    } catch (e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Check the date, amount and reference.'); } finally { setBusy(false); }
  };
  const input = (key, title, type = 'text', extra = {}) => <label className="block space-y-1 text-sm" key={key}>{title}<Input data-testid={`receipt-action-${key}`} required value={form[key]} type={type} onChange={e => set(key, e.target.value)} {...extra} /></label>;
  return <Dialog open onOpenChange={open => !open && !busy && onClose()}><DialogContent className="max-h-[90dvh] overflow-y-auto" data-testid="receipt-action-dialog"><DialogHeader><DialogTitle>{action.kind === 'settle' ? 'Settle a recoverable deduction' : 'Dated reversal'}</DialogTitle></DialogHeader><form onSubmit={submit} data-access-permission={`finance.receipt.${action.kind === 'settle' ? 'create' : 'edit'}`} className="space-y-4">
    {input('date', 'Effective date', 'date', { min: receipt.receipt_date })}
    {action.kind === 'settle' && <>
      <label className="block text-sm">Deduction<select className="w-full border rounded bg-white p-2" data-testid="receipt-action-component" value={form.component} onChange={e => set('component', e.target.value)}>{['retention', 'tds', 'gst', 'other'].map(k => <option key={k} value={k}>{k.toUpperCase()}</option>)}</select></label>
      <label className="block text-sm">Settlement<select className="w-full border rounded bg-white p-2" data-testid="receipt-action-kind" value={form.kind} onChange={e => set('kind', e.target.value)}><option value="collection">Bank collection / tax refund</option><option value="writeoff">Approved write-off</option></select></label>
      {input('amount', 'Amount (₹)', 'number', { min: 0.01, step: '0.01' })}
      {form.kind === 'collection' && <label className="block text-sm">Receiving bank<select className="w-full min-w-0 border rounded bg-white p-2" data-testid="receipt-action-bank" required value={form.bank_account_id} onChange={e => set('bank_account_id', e.target.value)}><option value="">Select bank</option>{banks.map(b => <option key={b.id} value={b.id}>{b.bank_name} · {(b.account_no || '').slice(-4)}</option>)}</select></label>}
    </>}
    {input('reference', 'Bank / approval reference')}{input('reason', 'Reason', 'text', { minLength: 3 })}
    {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="receipt-action-error">{error}</p>}
    <div className="flex gap-2 justify-end"><Button variant="outline" type="button" onClick={onClose} disabled={busy} data-testid="receipt-action-cancel">Cancel</Button><Button type="submit" disabled={busy} data-testid="receipt-action-save">{busy ? 'Saving…' : 'Save'}</Button></div>
  </form></DialogContent></Dialog>;
};