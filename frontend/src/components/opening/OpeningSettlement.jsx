import React, { useEffect, useRef, useState } from 'react';
import axios from '../../services/managedAxios';
import { BACKEND_URL } from '../../services/backendUrl';
import { openingError } from '../../services/openingApi';
import { formatReportMoney } from '../../services/reportMoney';
import { ScopedControl } from '../access/ScopedControl';
import { OpeningSourcePicker } from './OpeningSourcePicker';
import { Input } from '../ui/input';
import { Button } from '../ui/button';

export const OpeningSettlement = ({ entry }) => {
  const [position, setPosition] = useState(null);
  const [form, setForm] = useState({ date: '', amount: '', reference: '', reason: '', bank_account_id: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const key = useRef(crypto.randomUUID());
  const base = `${BACKEND_URL}/api/govt-receipts/${entry.id}`;
  useEffect(() => { axios.get(`${base}/position`).then(r => setPosition(r.data)).catch(e => setError(openingError(e))); }, [base]);
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      await axios.post(`${base}/settlements`, { ...form, amount: Number(form.amount), kind: 'collection', component: entry.component }, { headers: { 'Idempotency-Key': key.current } });
      const r = await axios.get(`${base}/position`, { params: { as_of: form.date } }); setPosition(r.data); key.current = crypto.randomUUID();
      setForm(f => ({ ...f, amount: '', reference: '', reason: '' }));
    } catch (e) { setError(openingError(e)); if (e.response?.headers?.['x-business-command-state'] === 'rolled_back') key.current = crypto.randomUUID(); }
    finally { setBusy(false); }
  };
  return <section className="border-t pt-4 space-y-3"><h2 className="font-semibold">Recoverable balance</h2>
    <p data-testid="opening-recovery-balance">{position ? formatReportMoney(position.balances[entry.component]) : 'Loading…'}</p>
    {entry.checked_status === 'checked' && <ScopedControl as="form" policy={{ permission: 'finance.receipt.create' }} data-testid="opening-recovery-form" onSubmit={submit} className="space-y-3">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">{[['date', 'Collection date', 'date'], ['amount', 'Collected (₹)', 'number'], ['reference', 'Bank reference', 'text'], ['reason', 'Collection note', 'text']].map(([field, label, type]) => <label key={field} className="text-sm space-y-1">{label}<ScopedControl as={Input} policy={{ action: 'local' }} data-testid={`opening-recovery-${field}`} type={type} required value={form[field]} step={field === 'amount' ? '.01' : undefined} min={field === 'amount' ? '.01' : undefined} onChange={e => setForm(f => ({ ...f, [field]: e.target.value }))} /></label>)}</div>
      <OpeningSourcePicker kind="bank_reference" id="opening-recovery-bank" value={form.bank_account_id} onSourceSelect={b => setForm(f => ({ ...f, bank_account_id: b?.id || '' }))} />
      <ScopedControl as={Button} policy={{ permission: 'finance.receipt.create' }} data-testid="opening-recovery-submit" type="submit" disabled={busy || !form.bank_account_id}>{busy ? 'Recording…' : 'Record actual collection'}</ScopedControl>
    </ScopedControl>}
    {error && <p role="alert" data-testid="opening-recovery-error" className="text-sm text-red-700 break-words">{error}</p>}
    {position?.events.map(e => <p key={e.id} data-testid={`opening-recovery-event-${e.id}`} className="text-sm border-t pt-2">{e.date} · {e.kind} · {formatReportMoney(e.amount)} · {e.reference}</p>)}
  </section>;
};