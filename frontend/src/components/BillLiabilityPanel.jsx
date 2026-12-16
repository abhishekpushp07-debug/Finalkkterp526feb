import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, RotateCcw, Landmark, RefreshCw, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import api from '../services/managedAxios';
import { useAuth } from '../context/AuthContext';
import { formatDate } from '../services/api';
import { formatLedgerMoney as formatCurrency } from './ledger/ledgerFormat';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { todayIST } from '../utils/istDate';
import { CheckStatusText } from './checking/CheckStatusBadge';
import { RemittanceCancel } from './RemittanceCancel';

const API = process.env.REACT_APP_BACKEND_URL;
const explainError = error => typeof error.response?.data?.detail === 'string' ? error.response.data.detail : 'Settlement could not be saved';

export const BillLiabilityPanel = ({ bill, onUpdated }) => {
  const { hasPermission } = useAuth();
  const [data, setData] = useState(null);
  const [asOf, setAsOf] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [action, setAction] = useState(null);
  const [banks, setBanks] = useState([]);
  const [form, setForm] = useState({});
  const root = `${API}/api/supplier-settlements/bills/${bill.id}`;
  const load = useCallback(async () => {
    setError('');
    try { setData((await api.get(`${API}/api/supplier-settlements/bills/${bill.id}/position`, { params: { as_of: asOf || undefined } })).data); }
    catch (e) { setError(explainError(e)); }
  }, [bill.id, asOf]);
  useEffect(() => { load(); }, [load, bill.checked_status, bill.updated_at]);
  const open = async (kind, event) => {
    setError(''); setAction({ kind, event });
    // An Individual TDS deposit is its own entry: Edit keeps its values (never dated after today) and sends it to Checking again.
    setForm(kind === 'remit-edit' ? { effective_date: event.remittance_date, amount: event.amount, reason: '', reference: event.reference || '', bank_account_id: event.bank_account_id || '' }
      : { effective_date: [todayIST(), bill.bill_date, event?.effective_date || ''].sort().at(-1),
      amount: event?.amount || (kind === 'remit' ? data?.position.withholding_due : data?.position.retention_held),
      reason: '', reference: '', bank_account_id: '' });
    if (kind.startsWith('remit')) {
      try { setBanks((await api.get(`${API}/api/bank-accounts`)).data.accounts || []); }
      catch (e) { setError(explainError(e)); }
    }
  };
  const save = async event => {
    event.preventDefault(); if (busy) return;
    setBusy(true); setError('');
    try {
      const path = action.kind === 'remit' ? '/withholding-remittances' : action.kind === 'remit-edit' ? `/withholding-remittances/${action.event.id}`
        : action.kind === 'reverse' ? `/retention/${action.event.id}/reverse` : '/retention';
      await (action.kind === 'remit-edit' ? api.put : api.post)(root + path, { ...form, amount: Number(form.amount) });
      toast.success(action.kind === 'remit' ? 'Individual TDS deposit recorded' : action.kind === 'remit-edit' ? 'Individual TDS deposit changed; Checking again' : 'Retention updated');
      setAction(null); await load(); onUpdated?.();
    } catch (e) { setError(explainError(e)); }
    finally { setBusy(false); }
  };
  const p = data?.position;
  const checked = data?.checked_status === 'checked';
  const reversed = new Set((data?.retention_events || []).map(e => e.reverses_event_id).filter(Boolean));
  return <section className="min-w-0 space-y-5 border-y py-6" data-testid="bill-liability-panel">
    <header className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-semibold">Invoice settlement</h2><div className="flex flex-wrap items-center gap-2"><Label htmlFor="bill-position-as-of">As of</Label><Input data-testid="bill-position-as-of" id="bill-position-as-of" type="date" className="w-40" value={asOf} onChange={e => setAsOf(e.target.value)} /><Button data-testid="bill-position-refresh" variant="outline" size="icon" title="Refresh position" onClick={load}><RefreshCw className="w-4 h-4" /></Button></div></header>
    <p className="text-xs text-slate-500" data-testid="bill-position-scope">{asOf ? `Effective through ${formatDate(asOf)}` : 'All posted effective dates'} · {checked ? 'Checked' : 'Awaiting invoice check'}</p>
    {p && <>
      <dl className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[['Gross invoice', 'invoice_amount'], ['Allocated cash', 'allocated_amount'], ['Released payable', 'payable_now'], ['Retention held', 'retention_held'], ['Party liability', 'outstanding_amount'], ['Individual TDS withheld', 'withholding_amount'], ['Individual TDS deposited', 'withholding_remitted'], ['Individual TDS still to deposit', 'withholding_due']].map(([label, field]) => <div key={field} className="min-w-0"><dt className="text-xs text-slate-500">{label}</dt><dd data-testid={`bill-position-${field.replaceAll('_', '-')}`} className="font-semibold text-lg break-words">{formatCurrency(p[field])}</dd></div>)}
      </dl>
      <div className="flex flex-wrap gap-2">
        {hasPermission('bill_edit') && p.retention_held > 0 && <Button data-testid="bill-release-retention" variant="outline" disabled={!checked || !!asOf} onClick={() => open('release')}><ArrowUpRight className="w-4 h-4 mr-2" />Release retention</Button>}
        {hasPermission('payment_create') && p.withholding_due > 0 && <Button data-testid="bill-remit-withholding" variant="outline" disabled={!checked || !!asOf} onClick={() => open('remit')}><Landmark className="w-4 h-4 mr-2" />Deposit Individual TDS</Button>}
        {hasPermission('payment_create') && p.payable_now > 0 && !asOf && <Button asChild><Link data-testid="bill-pay-released" to={`/payments/new?bill_id=${bill.id}`}>Pay {formatCurrency(p.payable_now)}</Link></Button>}
        {p.closed && <span data-testid="bill-settlement-closed" className="text-sm font-semibold text-teal-700 py-2">Fully settled</span>}
      </div>
    </>}
    {error && !action && <p role="alert" data-testid="bill-position-error" className="text-sm text-red-700 break-words">{error}</p>}
    {!!data?.retention_events?.length && <div className="divide-y" data-testid="bill-retention-history">{data.retention_events.map(e => <div key={e.id} className="py-3 flex flex-wrap items-center justify-between gap-3" data-testid={`retention-event-${e.id}`}><div className="min-w-0"><p className="font-medium text-sm">{e.event_type === 'release' ? 'Retention released' : 'Release reversed'} · {formatCurrency(e.amount)}</p><p className="text-xs text-slate-500 break-words">{formatDate(e.effective_date)} · {e.reason}</p></div>{e.amount > 0 && !reversed.has(e.id) && hasPermission('bill_edit') && !asOf && <Button data-testid={`reverse-retention-${e.id}`} title="Reverse unused release" variant="ghost" size="sm" disabled={p?.payable_now < e.amount} onClick={() => open('reverse', e)}><RotateCcw className="w-4 h-4 mr-1" />Reverse</Button>}</div>)}</div>}
    {!!data?.remittances?.length && <div className="divide-y" data-testid="bill-remittance-history">{data.remittances.map(e => <div key={e.id} data-testid={`withholding-remittance-${e.id}`} className="py-3 min-w-0"><p className="font-medium text-sm">Individual TDS deposited · {formatCurrency(e.amount)}</p><p className="text-xs text-slate-500 break-words">{formatDate(e.remittance_date)} · {e.reference} · {e.status === 'cancelled' ? <span data-testid={`withholding-remittance-cancelled-${e.id}`} className="font-semibold text-red-700">Cancelled · {e.cancel_reason}</span> : <CheckStatusText status={e.checked_status} testId={`withholding-remittance-status-${e.id}`} />}</p>{e.status !== 'cancelled' && hasPermission('payment_edit') && !asOf && <div className="flex flex-wrap gap-2"><Button data-testid={`withholding-remittance-edit-${e.id}`} variant="outline" size="sm" className="mt-2" onClick={() => open('remit-edit', e)}><Pencil className="w-3.5 h-3.5 mr-1" />Edit</Button><RemittanceCancel root={root} remittance={e} onDone={() => { load(); onUpdated?.(); }} /></div>}</div>)}</div>}
    {(data?.more_retention_events || data?.more_remittances) && <p data-testid="bill-history-more" className="text-xs text-slate-500">Latest25 source events shown; totals include all events.</p>}
    <Dialog open={!!action} onOpenChange={v => !v && !busy && setAction(null)}><DialogContent data-testid="bill-settlement-dialog" style={{ width: 'min(28rem, calc(100vw - 2rem))', transform: 'translate(-50%, -50%)' }} className="max-h-[90dvh] overflow-y-auto"><DialogHeader><DialogTitle>{action?.kind === 'remit' ? 'Deposit Individual TDS (withheld on this bill)' : action?.kind === 'remit-edit' ? 'Individual TDS deposit badlo' : action?.kind === 'reverse' ? 'Reverse retention release' : 'Release retention'}</DialogTitle></DialogHeader>
      <form data-testid="bill-settlement-event-form" onSubmit={save} data-access-permission={`operations.supplier_settlements.${action?.kind === 'reverse' ? 'edit' : 'create'}`} className="space-y-4">
        <div className="space-y-1"><Label htmlFor="settlement-effective-date">Effective date</Label><Input data-testid="settlement-effective-date" id="settlement-effective-date" type="date" entry required max={action?.kind?.startsWith('remit') ? todayIST() : undefined} value={form.effective_date || ''} onChange={e => setForm({ ...form, effective_date: e.target.value })} /></div>
        <div className="space-y-1"><Label htmlFor="settlement-event-amount">Amount</Label><Input data-testid="settlement-event-amount" id="settlement-event-amount" type="number" min="0.01" step="0.01" required readOnly={action?.kind === 'reverse'} value={form.amount ?? ''} onChange={e => setForm({ ...form, amount: e.target.value })} /></div>
        {action?.kind?.startsWith('remit') && <><div className="space-y-1"><Label htmlFor="settlement-remittance-bank">Bank</Label><select data-testid="settlement-remittance-bank" id="settlement-remittance-bank" required className="h-10 w-full min-w-0 rounded-md border px-2 bg-white" value={form.bank_account_id} onChange={e => setForm({ ...form, bank_account_id: e.target.value })}><option value="">Select bank</option>{banks.map(b => <option key={b.id} value={b.id}>{b.bank_name} · {(b.account_no || '').slice(-4)}</option>)}</select></div><div className="space-y-1"><Label htmlFor="settlement-remittance-reference">Individual TDS challan / bank reference</Label><Input id="settlement-remittance-reference" data-testid="settlement-remittance-reference" required minLength={3} maxLength={150} value={form.reference} onChange={e => setForm({ ...form, reference: e.target.value })} /></div></>}
        <div className="space-y-1"><Label htmlFor="settlement-event-reason">Reason / approval reference</Label><Input data-testid="settlement-event-reason" id="settlement-event-reason" required minLength={5} maxLength={500} value={form.reason || ''} onChange={e => setForm({ ...form, reason: e.target.value })} /></div>
        {error && <p data-testid="settlement-event-error" role="alert" className="text-sm text-red-700 break-words">{error}</p>}
        <div className="flex justify-end gap-3"><Button data-testid="settlement-event-cancel" variant="outline" type="button" disabled={busy} onClick={() => setAction(null)}>Cancel</Button><Button data-testid="settlement-event-save" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save'}</Button></div>
      </form>
    </DialogContent></Dialog>
  </section>;
};