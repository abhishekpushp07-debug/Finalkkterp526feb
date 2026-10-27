import React, { useRef, useState } from 'react';
import { ScopedControl } from '../access/ScopedControl';
import { Input } from '../ui/input';
import { Button } from '../ui/button';
import { OpeningSourcePicker } from './OpeningSourcePicker';
import { openingAPI, openingError } from '../../services/openingApi';

export const OpeningForm = ({ kinds, onSaved }) => {
  const [form, setForm] = useState({ kind: kinds.some(k => k.key === 'bank') ? 'bank' : kinds[0]?.key, entity_id: '', site_id: '', effective_date: '', amount: '', direction: 'credit', reference: '', notes: '', component: 'other', retention_basis: 'earned' });
  const [unit, setUnit] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const intent = useRef(crypto.randomUUID());
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const r = await openingAPI.create({ ...form, amount: Number(form.amount), quantity: form.kind === 'stock' ? Number(form.quantity) : null, site_id: form.site_id || null }, intent.current);
      onSaved(r.data.entry);
    } catch (e) {
      setError(openingError(e));
      if (e.response?.headers?.['x-business-command-state'] === 'rolled_back' || e.response?.status === 422) intent.current = crypto.randomUUID();
    } finally { setBusy(false); }
  };
  const field = (key, label, type = 'text', props = {}) => <label className="space-y-1 text-sm min-w-0" key={key}>{label}
    <ScopedControl as={Input} policy={{ action: 'local' }} data-testid={`opening-${key.replaceAll('_', '-')}`} type={type} value={form[key] || ''} required onChange={e => set(key, e.target.value)} {...props} />
  </label>;
  const select = (key, label, options) => <label className="space-y-1 text-sm min-w-0">{label}
    <ScopedControl as="select" policy={{ action: 'local' }} data-testid={`opening-${key}`} value={form[key]} className="w-full min-w-0 rounded-md border p-2 bg-white" onChange={e => set(key, e.target.value)}>
      {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </ScopedControl>
  </label>;
  return <ScopedControl as="form" policy={{ permission: 'masters.opening_balance.create' }} data-testid="opening-create-form" onSubmit={submit} className="space-y-5">
    <fieldset disabled={busy} className="grid grid-cols-1 sm:grid-cols-2 gap-4 min-w-0">
      <label className="sm:col-span-2 text-sm space-y-1">Balance type
        <ScopedControl as="select" policy={{ action: 'local' }} data-testid="opening-kind" value={form.kind} className="w-full min-w-0 rounded-md border p-2 bg-white"
          onChange={e => { setForm(f => ({ ...f, kind: e.target.value, entity_id: '', site_id: '', direction: 'credit' })); setError(''); }}>
          {kinds.map(k => <option key={k.key} value={k.key}>{k.label}</option>)}
        </ScopedControl>
      </label>
      <div className="sm:col-span-2"><p className="text-sm mb-1">Original source</p><OpeningSourcePicker key={form.kind} kind={form.kind} value={form.entity_id} onSourceSelect={s => { setForm(f => ({ ...f, entity_id: s?.id || '', site_id: s?.site_id || '' })); setUnit(s?.unit || ''); }} /></div>
      {['party', 'stock', 'staff_advance', 'supplier_retention', 'supplier_tax', 'salary_arrears'].includes(form.kind) && <div className="sm:col-span-2"><p className="text-sm mb-1">Site</p><OpeningSourcePicker kind="site" id="opening-site" value={form.site_id} onSourceSelect={s => set('site_id', s?.id || '')} /></div>}
      {field('effective_date', 'Effective date', 'date')}{field('amount', form.kind === 'stock' ? 'Carrying value (₹)' : 'Amount (₹)', 'number', { min: '0.01', step: '0.01' })}
      {form.kind === 'stock' && field('quantity', `Quantity (${unit || 'base unit'})`, 'number', { min: '0.0001', step: '0.0001' })}
      {form.kind === 'party' && select('direction', 'Opening side', [['credit', 'Payable (credit)'], ['debit', 'Advance / receivable (debit)']])}
      {form.kind === 'bank' && select('direction', 'Bank position', [['credit', 'Available balance'], ['debit', 'Overdraft (negative balance)']])}
      {form.kind === 'government' && select('component', 'Balance component', [['other', 'Other recoverable'], ['retention', 'Retention'], ['tds', 'Recoverable TDS'], ['gst', 'Recoverable GST']])}
      {form.kind === 'government' && form.component === 'retention' && select('retention_basis', 'Retention basis', [['earned', 'Already earned'], ['deferred', 'Deferred until collected']])}
      {field('reference', 'Source reference', 'text', { maxLength: 200 })}{field('notes', 'Notes', 'text', { required: false, maxLength: 1000 })}
    </fieldset>
    {error && <p role="alert" data-testid="opening-save-error" className="text-red-700 text-sm break-words">{error}</p>}
    <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.create' }} data-testid="opening-save-draft" type="submit" disabled={busy || !form.entity_id}>{busy ? 'Saving…' : 'Save draft'}</ScopedControl>
  </ScopedControl>;
};