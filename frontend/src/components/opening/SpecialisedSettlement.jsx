import React, { useEffect, useRef, useState } from 'react';
import axios from '../../services/managedAxios';
import { BACKEND_URL } from '../../services/backendUrl';
import { openingError } from '../../services/openingApi';
import { formatReportMoney } from '../../services/reportMoney';
import { ScopedControl } from '../access/ScopedControl';
import { OpeningSourcePicker } from './OpeningSourcePicker';
import { Input } from '../ui/input';
import { Button } from '../ui/button';

const actions = { supplier_retention: [['release', 'Release retention'], ['pay', 'Pay released amount']], supplier_tax: [['remit', 'Remit withholding']], salary_arrears: [['pay', 'Pay salary arrears']], loan_interest_due: [['pay', 'Pay prior interest']], loan_interest_credit: [['refund', 'Receive credit refund']] };
const labels = { retention_held: 'Retention held', payable_now: 'Payable now', withholding_due: 'Tax payable', remaining: 'Remaining', cash_paid: 'Cash paid', opening_interest_remaining: 'Prior interest payable', prepaid_interest: 'Prepaid interest', interest_accrued_total: 'New earned interest', new_salary_cost: 'New salary cost' };
export const SpecialisedSettlement = ({ entry, onRecorded }) => {
  const [form, setForm] = useState({ action: actions[entry.kind][0][0], date: new Date().toISOString().slice(0, 10), amount: '', reference: '', reason: '', bank_account_id: '' });
  const [position, setPosition] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const intent = useRef(crypto.randomUUID());
  const base = `${BACKEND_URL}/api/opening-balances/${entry.id}`;
  useEffect(() => {
    let live = true;
    axios.get(`${base}/position`, { params: { as_of: form.date || undefined } }).then(r => live && setPosition(r.data)).catch(e => live && setError(openingError(e)));
    return () => { live = false; };
  }, [base, form.date, entry.effective_date]);
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      await axios.post(`${base}/settlements`, { ...form, amount: Number(form.amount), bank_account_id: form.bank_account_id || null }, { headers: { 'Idempotency-Key': intent.current } });
      setPosition((await axios.get(`${base}/position`, { params: { as_of: form.date } })).data);
      intent.current = crypto.randomUUID(); setForm(f => ({ ...f, amount: '', reference: '', reason: '' }));
      await onRecorded?.();
    } catch (e) { setError(openingError(e)); if (e.response && e.response.status < 500) intent.current = crypto.randomUUID(); }
    finally { setBusy(false); }
  };
  return <section className="border-t pt-4 space-y-4" data-testid="specialised-opening-settlement"><h2 className="font-semibold">Source position & settlement</h2>
    <p className="text-xs text-slate-500" data-testid="opening-position-as-of">As of {form.date || new Date().toISOString().slice(0, 10)}</p>
    {position.effective === false && <p className="text-sm text-amber-700" data-testid="opening-position-not-effective">Not effective on this date</p>}
    <dl className="grid grid-cols-2 gap-3">{Object.keys(labels).filter(k => k in position).map(k => <div key={k}><dt className="text-xs text-slate-500">{labels[k]}</dt><dd className="text-sm font-semibold break-words" data-testid={`opening-position-${k.replaceAll('_', '-')}`}>{formatReportMoney(position[k])}</dd></div>)}</dl>
    <ScopedControl as="form" policy={{ permission: 'masters.opening_balance.edit' }} data-testid="specialised-settlement-form" onSubmit={submit} className="space-y-3">
      <ScopedControl as="select" policy={{ action: 'local' }} data-testid="opening-settlement-action" value={form.action} onChange={e => setForm(f => ({ ...f, action: e.target.value }))} className="w-full rounded-md border p-2 text-sm">
        {actions[entry.kind].map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </ScopedControl>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">{[['date','Effective date','date'], ['amount','Amount (₹)','number'], ['reference','Reference','text'], ['reason','Reason','text']].map(([key, label, type]) => <label key={key} className="text-sm space-y-1">{label}<ScopedControl as={Input} policy={{ action: 'local' }} data-testid={`opening-settlement-${key}`} type={type} required min={type === 'number' ? '.01' : undefined} step={type === 'number' ? '.01' : undefined} value={form[key]} onChange={e => setForm(f => ({ ...f, [key]: e.target.value }))} /></label>)}</div>
      {form.action !== 'release' && <OpeningSourcePicker kind="bank_reference" id="opening-settlement-bank" value={form.bank_account_id} onSourceSelect={bank => setForm(f => ({ ...f, bank_account_id: bank?.id || '' }))} />}
      <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.edit' }} data-testid="opening-settlement-submit" type="submit" disabled={busy || (form.action !== 'release' && !form.bank_account_id)}>{busy ? 'Recording…' : actions[entry.kind].find(a => a[0] === form.action)[1]}</ScopedControl>
    </ScopedControl>
    {error && <p role="alert" data-testid="opening-specialised-error" className="text-sm text-red-700 break-words">{error}</p>}
  </section>;
};