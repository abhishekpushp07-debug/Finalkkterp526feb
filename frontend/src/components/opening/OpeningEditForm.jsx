// Edit of an opening: a draft changes amount / date / reference / notes; a posted one keeps its date, changes reference / notes,
// and changes its amount (and Dr / Cr) only for bank, wallet and party openings. A posted opening is verified again after an edit.
import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { openingAPI, openingError } from '../../services/openingApi';
import { ScopedControl } from '../access/ScopedControl';
import { Button } from '../ui/button';
import { Input } from '../ui/input';

const MASTER = ['bank', 'wallet', 'party'];

export const OpeningEditForm = ({ entry, onSaved, onCancel }) => {
  const draft = entry.status === 'draft';
  const repost = entry.status === 'posted' && entry.checked_status === 'rejected';   // final Rejected: posted again with the corrected figures
  const amountOpen = draft || repost || MASTER.includes(entry.kind);
  const [form, setForm] = useState({ amount: entry.amount, quantity: entry.quantity ?? '', direction: entry.direction || 'credit', effective_date: entry.effective_date,
    reference: entry.reference || '', notes: entry.notes || '', correction_reason: '' });
  const [saving, setSaving] = useState(false);
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const save = async e => {
    e.preventDefault(); setSaving(true);
    const keep = ['site_id', 'wp_stage_id', 'unit', 'component', 'retention_basis'];
    try {
      const r = await openingAPI.edit(entry.id, { ...Object.fromEntries(keep.map(k => [k, entry[k] ?? undefined])), ...form, amount: Number(form.amount), quantity: form.quantity === '' ? undefined : Number(form.quantity) });
      toast.success(draft ? 'Draft updated' : 'Opening updated · verify it again');
      onSaved(r.data.entry);
    } catch (err) { toast.error(openingError(err)); } finally { setSaving(false); }
  };
  return <ScopedControl as="form" policy={{ permission: 'masters.opening_balance.edit' }} onSubmit={save} className="space-y-3 rounded-xl border border-slate-200 p-4" data-testid="opening-edit-form">
    <div className="grid grid-cols-2 gap-3">
      <label className="text-sm space-y-1">Amount<ScopedControl as={Input} policy={{ action: 'local' }} type="number" step="0.01" min="0.01" required disabled={!amountOpen} value={form.amount} onChange={e => set('amount', e.target.value)} data-testid="opening-edit-amount" /></label>
      <label className="text-sm space-y-1">Date<ScopedControl as={Input} policy={{ action: 'local' }} type="date" required disabled={!draft} value={form.effective_date} onChange={e => set('effective_date', e.target.value)} data-testid="opening-edit-date" /></label>
    </div>
    {entry.kind === 'stock' && <label className="block text-sm space-y-1">Quantity<ScopedControl as={Input} policy={{ action: 'local' }} type="number" step="0.0001" min="0.0001" required disabled={!amountOpen} value={form.quantity} onChange={e => set('quantity', e.target.value)} data-testid="opening-edit-quantity" /></label>}
    {['party', 'bank'].includes(entry.kind) && amountOpen && <label className="block text-sm space-y-1">Dr / Cr
      <ScopedControl as="select" policy={{ action: 'local' }} className="w-full rounded border p-2 bg-white" value={form.direction} onChange={e => set('direction', e.target.value)} data-testid="opening-edit-direction">
        <option value="credit">Credit</option><option value="debit">Debit</option>
      </ScopedControl></label>}
    <label className="block text-sm space-y-1">Reference<ScopedControl as={Input} policy={{ action: 'local' }} required value={form.reference} onChange={e => set('reference', e.target.value)} data-testid="opening-edit-reference" /></label>
    <label className="block text-sm space-y-1">Notes<ScopedControl as={Input} policy={{ action: 'local' }} value={form.notes} onChange={e => set('notes', e.target.value)} data-testid="opening-edit-notes" /></label>
    {!draft && <label className="block text-sm space-y-1">Correction reason{entry.checked_status === 'checked' ? ' *' : ''}<ScopedControl as={Input} policy={{ action: 'local' }} value={form.correction_reason} onChange={e => set('correction_reason', e.target.value)} placeholder="Kya badla aur kyon" data-testid="opening-edit-reason" /></label>}
    {!draft && <p className="text-xs text-slate-500" data-testid="opening-edit-note">{repost ? 'Rejected opening: sahi rakam ke saath dobara post hoga (date wahi rahegi) aur phir Checking mein jayega.' : amountOpen ? 'Posted opening ki date nahi badalti. Amount badlega to master bhi badlega aur dobara verify hoga.' : 'Is posted opening ka amount / date uske module mein theek hota hai; yahan reference aur notes badlenge.'}</p>}
    <div className="flex justify-end gap-2">
      <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" disabled={saving} onClick={onCancel} data-testid="opening-edit-cancel">Cancel</ScopedControl>
      <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.edit' }} type="submit" disabled={saving} data-testid="opening-edit-save">{saving && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Save changes</ScopedControl>
    </div>
  </ScopedControl>;
};
