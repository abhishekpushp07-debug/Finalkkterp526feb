import React, { useEffect, useState } from 'react';
import { receiptAPI, bankAPI } from '../services/api';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { LABEL, lastDate, num, rupee } from './receipts/receiptMath';

// Owner rule: money that comes back (retention / refund) is income on its date; an income-tax adjustment or write-off changes no profit.
const MODES = {
  retention: { title: 'Wapas mila (Retention / Time Extension rok)', note: 'Counts as income on this date. Part payment is fine — the rest stays pending for next time.', kind: 'collection', parts: ['retention', 'time_extension'] },
  refund: { title: 'Refund Received (TDS / GST / Other)', note: 'Counts as income on this date — the deduction was already kharcha on the receipt date.', kind: 'collection', parts: ['tds', 'gst', 'other'] },
  writeoff: { title: 'Adjusted in IT / Will not come', note: 'Closes the pending amount. Profit does not change: the deduction was already kharcha, retention / Time Extension rok was never income.', kind: 'writeoff', parts: ['tds', 'gst', 'other', 'retention', 'time_extension'] },
};

// Plan 10 Dec: money back on 'Other' — which part came back (asked only when 'Other' has more than one part).
const PART_LABEL = { labour_cess: 'Labour cess', royalty: 'Royalty', penalty: 'Penalty (Time Extension)', other: 'Baaki (other)' };
const otherParts = r => {
  if (r.other_parts) return Object.entries(r.other_parts).map(([k, v]) => [k, PART_LABEL[k] || k, v]);   // R-BUG-207: the server's own count
  const held = r.time_extension_basis === 'held' ? num(r.time_extension_charge) : 0;
  const named = [['labour_cess', 'Labour cess', num(r.labour_cess)], ['royalty', 'Royalty', num(r.seigniorage_fee)], ['penalty', 'Penalty (Time Extension)', held ? 0 : num(r.time_extension_charge)]];
  const rest = Math.round((num(r.other_deduction) - named.reduce((s, x) => s + x[2], 0) - held) * 100) / 100;
  return [...named, ['other', 'Baaki (other)', rest]].filter(x => x[2] > 0);
};

const EARNED_NOTE = 'Yeh retention pehle hi income me gin li gayi thi (Already earned): paisa bank me aayega, income dobara nahi judegi. Thodi rakam bhi chalegi, baaki Due rahegi.';

export const ReceiptAction = ({ receipt, action, asOf, events = [], pending = {}, onClose, onSaved }) => {
  const mode = MODES[action.mode];
  const parts = mode ? mode.parts.filter(k => num(pending[k]) > 0) : [];
  const first = parts.includes(action.component) ? action.component : parts[0] || 'retention';   // a tracker button picks its own deduction
  const minDate = lastDate(receipt, events);
  const [form, setForm] = useState({ date: asOf < minDate ? minDate : asOf, reason: '', reference: '', component: first, amount: mode ? String(pending[first] || '') : '', bank_account_id: receipt.bank_account_id || '', other_part: '' });
  const choices = mode?.kind === 'collection' && form.component === 'other' ? otherParts(receipt) : [];
  const [banks, setBanks] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (key, value) => setForm(p => ({ ...p, [key]: value }));
  useEffect(() => { bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => setError('Banks could not be loaded')); }, []);
  const left = Math.round((num(pending[form.component]) - num(form.amount)) * 100) / 100;
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    const dated = { date: form.date, reason: form.reason, reference: form.reference };
    try {
      if (mode) await receiptAPI.settle(receipt.id, { ...dated, component: form.component, kind: mode.kind, amount: Number(form.amount), bank_account_id: mode.kind === 'collection' ? form.bank_account_id : null, ...(choices.length > 1 ? { other_part: form.other_part } : {}) });
      else if (action.event) await receiptAPI.reverseEvent(receipt.id, action.event.id, dated);
      else await receiptAPI.reverse(receipt.id, dated);
      onSaved(form.date); onClose();
    } catch (e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Check the date, amount and reference.'); } finally { setBusy(false); }
  };
  const input = (key, title, type = 'text', extra = {}) => <label className="block space-y-1 text-sm" key={key}>{title}<Input data-testid={`receipt-action-${key}`} required value={form[key]} type={type} onChange={e => set(key, e.target.value)} {...extra} /></label>;
  return <Dialog open onOpenChange={open => !open && !busy && onClose()}><DialogContent className="max-h-[90dvh] overflow-y-auto" data-testid="receipt-action-dialog"><DialogHeader><DialogTitle data-testid="receipt-action-title">{mode ? mode.title : action.event ? 'Reverse this entry' : 'Reverse the whole receipt'}</DialogTitle></DialogHeader><form onSubmit={submit} data-access-permission={`finance.receipt.${mode ? 'create' : 'edit'}`} className="space-y-4">
    <p className="text-sm text-slate-600 rounded-lg bg-slate-50 border p-3" data-testid="receipt-action-note">{action.earned ? EARNED_NOTE : mode ? mode.note : 'A dated minus entry is added; the original stays in history.'}</p>
    {input('date', 'Date it happened', 'date', { min: minDate })}
    {mode && <>
      {parts.length > 1 && <label className="block text-sm">Which deduction<select className="w-full border rounded bg-white p-2" data-testid="receipt-action-component" value={form.component} onChange={e => { set('component', e.target.value); set('amount', String(pending[e.target.value] || '')); }}>{parts.map(k => <option key={k} value={k}>{LABEL[k]} · pending {rupee(pending[k])}</option>)}</select></label>}
      {choices.length > 1 && <label className="block text-sm">Kaunsa hissa wapas aaya<select className="w-full border rounded bg-white p-2" data-testid="receipt-action-other-part" required value={form.other_part} onChange={e => set('other_part', e.target.value)}><option value="">Chuniye</option>{choices.map(([k, label, v]) => <option key={k} value={k}>{label} · kata {rupee(v)}</option>)}</select></label>}
      {input('amount', `${LABEL[form.component]} amount (₹) — pending ${rupee(pending[form.component])}`, 'number', { min: 0.01, step: '0.01', max: pending[form.component] || undefined })}
      <p className={`text-xs ${left < 0 ? 'text-red-700' : 'text-slate-500'}`} data-testid="receipt-action-left">{left < 0 ? 'More than what is pending' : `Still pending after this: ${rupee(left)}`}</p>
      {mode.kind === 'collection' && <label className="block text-sm">Received in bank<select className="w-full min-w-0 border rounded bg-white p-2" data-testid="receipt-action-bank" required value={form.bank_account_id} onChange={e => set('bank_account_id', e.target.value)}><option value="">Select bank</option>{banks.map(b => <option key={b.id} value={b.id}>{b.bank_name} · {(b.account_no || '').slice(-4)}</option>)}</select></label>}
    </>}
    {input('reference', mode?.kind === 'collection' ? 'Bank / UTR reference' : 'Reference (order / ITR no.)')}{input('reason', 'Note', 'text', { minLength: 3 })}
    {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="receipt-action-error">{error}</p>}
    <div className="flex gap-2 justify-end"><Button variant="outline" type="button" onClick={onClose} disabled={busy} data-testid="receipt-action-cancel">Cancel</Button><Button type="submit" disabled={busy || left < 0} data-testid="receipt-action-save">{busy ? 'Saving…' : 'Save'}</Button></div>
  </form></DialogContent></Dialog>;
};
