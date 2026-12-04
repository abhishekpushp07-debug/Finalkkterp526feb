import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { RefreshCw } from 'lucide-react';
import { toast } from 'sonner';
import api from '../services/managedAxios';
import { formatDate } from '../services/api';
import { formatLedgerMoney as formatCurrency } from './ledger/ledgerFormat';
import { useAuth } from '../context/AuthContext';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { ScopedControl } from './access/ScopedControl';

export const SupplierSettlementPanel = ({ partyId, siteId, payment, onUpdated }) => {
  const { hasPermission } = useAuth();
  const [data, setData] = useState(null);
  const [rows, setRows] = useState([]);
  const [values, setValues] = useState({});
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const allowed = hasPermission('ledger_view');
  const editable = payment && !payment.reversal_id && !payment.source_module && payment.amount > 0 && payment.checked_status !== 'rejected' && hasPermission('operations.supplier_settlements.edit');
  const load = useCallback(async (cursor) => {
    if (!allowed || !partyId) return;
    setBusy(true); setError('');
    try {
      const res = await api.get(`${process.env.REACT_APP_BACKEND_URL}/api/supplier-settlements/${partyId}`, { params: { site_id: siteId, limit: 25, ...cursor } });
      setData(res.data);
      setRows(previous => cursor ? [...previous, ...res.data.bills] : res.data.bills);
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Supplier position could not be loaded.'); }
    finally { setBusy(false); }
  }, [allowed, partyId, siteId]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { setValues(Object.fromEntries((payment?.allocations || []).map(a => [a.bill_id, a.amount]))); }, [payment]);
  const save = async event => {
    event.preventDefault(); if (busy) return;
    setBusy(true); setError('');
    try {
      const allocations = Object.entries(values).filter(([, value]) => Number(value) > 0).map(([bill_id, amount]) => ({ bill_id, amount: Number(amount) }));
      await api.put(`${process.env.REACT_APP_BACKEND_URL}/api/supplier-settlements/payments/${payment.id}/allocations`, { allocations, reason });
      toast.success('Allocation saved; payment needs rechecking');
      setReason(''); await load(); onUpdated?.();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Allocation was not saved.'); }
    finally { setBusy(false); }
  };
  if (!allowed || !partyId) return null;
  const allocated = Object.values(values).reduce((sum, value) => sum + Number(value || 0), 0);
  return <section className="min-w-0 border-y border-slate-200 bg-white/80 p-4 sm:p-6" data-testid="supplier-settlement-panel">
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-semibold">Party settlement</h2>
      <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => load()} data-testid="settlement-refresh"><RefreshCw className="mr-2 h-4 w-4" />Refresh</Button></div>
    {error && <p role="alert" data-testid="settlement-error" className="mb-4 text-sm text-red-700">{error}</p>}
    {data && <dl className="mb-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
      {[["Opening", data.summary.opening, "opening"], ["Invoiced", data.summary.invoiced, "invoiced"], ["Withheld", data.summary.withheld, "withheld"], ["Cash paid", data.summary.paid, "cash-paid"], ["Not linked to a bill", data.summary.unallocated, "unallocated"], ["Net due", data.summary.net_due, "net-due"]].map(([label, value, key]) => <div key={key} className="min-w-0"><dt className="text-xs text-slate-500">{label}</dt><dd className="break-words font-semibold" data-testid={`settlement-${key}`}>{formatCurrency(value)}</dd></div>)}
    </dl>}
    <div className="space-y-4" data-testid="settlement-read-rows">
      <div className="divide-y divide-slate-200">
        {rows.map(bill => <div key={bill.id} className="grid min-w-0 grid-cols-[minmax(0,1fr)_110px] gap-3 py-3 sm:grid-cols-[minmax(0,1fr)_120px_120px]" data-testid={`settlement-bill-${bill.id}`}>
          <div className="min-w-0"><Link to={bill.source_opening_balance_id ? `/settings/opening-balances?source_id=${bill.id}` : `/bills/${bill.id}`} className="break-words text-sm font-semibold text-teal-700 underline" data-testid={`settlement-bill-link-${bill.id}`}>{bill.bill_no}</Link><p className="text-xs text-slate-500">{formatDate(bill.bill_date)} · {bill.checked_status}</p><p className="text-xs text-slate-500 sm:hidden">Outstanding {formatCurrency(bill.outstanding_amount)}</p></div>
          <p className="hidden text-right text-sm sm:block" data-testid={`settlement-outstanding-${bill.id}`}>{formatCurrency(bill.outstanding_amount)}</p>
          {editable ? <Input form={`allocation-form-${payment.id}`} aria-label={`Allocation for ${bill.bill_no}`} data-testid={`settlement-allocate-${bill.id}`} type="number" min="0" step="0.01" max={(bill.payable_now ?? bill.outstanding_amount) + Number(payment.allocations?.find(a => a.bill_id === bill.id)?.amount || 0)} disabled={busy} value={values[bill.id] ?? 0} onChange={e => setValues(previous => ({ ...previous, [bill.id]: e.target.value }))} /> : <p className="text-right text-xs text-slate-500" data-testid={`settlement-allocated-${bill.id}`}>Paid {formatCurrency(bill.allocated_amount)} · held {formatCurrency(bill.retention_held || 0)}</p>}
        </div>)}
      </div>
      {!busy && rows.length === 0 && <p data-testid="settlement-empty" className="text-sm text-slate-500">No external invoices in this scope.</p>}
      {data?.has_more && <Button type="button" variant="outline" onClick={() => load(data.next_cursor)} disabled={busy} data-testid="settlement-load-more">More invoices</Button>}
      {editable && <ScopedControl as="form" policy={{ action: 'edit', permission: 'operations.supplier_settlements.edit' }} id={`allocation-form-${payment.id}`} onSubmit={save} data-testid="settlement-form" className="space-y-3 border-t border-slate-200 pt-4">
        <p className="text-sm" data-testid="payment-allocation-remainder">This payment: {formatCurrency(payment.amount)} · Remaining: {formatCurrency(payment.amount - allocated)}</p>
        <label className="block text-sm" htmlFor="allocation-reason">Allocation / correction reason</label>
        <Input id="allocation-reason" data-testid="allocation-reason" required minLength={3} maxLength={500} disabled={busy} value={reason} onChange={e => setReason(e.target.value)} />
        <ScopedControl as={Button} policy={{ action: 'edit', permission: 'operations.supplier_settlements.edit' }} type="submit" disabled={busy || allocated > payment.amount} data-testid="settlement-save-button">{busy ? 'Saving…' : 'Save allocation'}</ScopedControl>
      </ScopedControl>}
    </div>
    {data && <p className="mt-4 text-xs text-slate-500" data-testid="settlement-provisional-notice">{data.summary.unchecked_documents} unchecked documents · Posted values are provisional until checked.</p>}
  </section>;
};