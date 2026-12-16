import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Loader2, RotateCcw } from 'lucide-react';
import { toast } from 'sonner';
import api from '../services/managedAxios';
import { formatCurrency, formatDate } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Textarea } from '../components/ui/textarea';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { todayIST } from '../utils/istDate';

export default function ConsumptionDetailPage() {
  const { id } = useParams();
  const { hasPermission } = useAuth();
  const [data, setData] = useState(null);
  const [quantities, setQuantities] = useState({});
  const [date, setDate] = useState(todayIST());
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    try { const res = await api.get(`/api/inventory/transactions/${id}`); setData(res.data); }
    catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Issue could not be loaded'); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  const submit = async event => {
    event.preventDefault(); if (busy) return;
    const items = Object.entries(quantities).filter(([, value]) => Number(value) > 0).map(([line_index, quantity]) => ({ line_index: Number(line_index), quantity: Number(quantity) }));
    if (!items.length) { setError('Enter a quantity to return.'); return; }
    setBusy(true); setError('');
    try { await api.post(`/api/inventory/consumptions/${id}/return`, { return_date: date, reason, items }); setQuantities({}); setReason(''); toast.success('Unused material returned at original issue cost'); await load(); }
    catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Return was not saved'); }
    finally { setBusy(false); }
  };
  if (!data) return <p role={error ? 'alert' : 'status'} data-testid="consumption-detail-status">{error || 'Loading material issue…'}</p>;
  const txn = data.transaction;
  return <div className="mx-auto max-w-4xl space-y-7" data-testid="consumption-detail-page">
    <header className="flex items-start gap-3"><Link to="/inventory" aria-label="Back to inventory" data-testid="consumption-back"><ArrowLeft className="mt-1 h-5 w-5" /></Link><div className="min-w-0"><h1 className="text-2xl font-bold" data-testid="consumption-number">{txn.txn_no}</h1><p className="text-sm text-slate-500" data-testid="consumption-date">Material issue · {formatDate(txn.txn_date)}</p></div></header>
    {error && <p role="alert" data-testid="consumption-return-error" className="text-sm text-red-700">{error}</p>}
    {(hasPermission('operations.inventory.edit') || hasPermission('challan_edit')) && !data.recent_returns.length && !txn.vehicle_id && <Link to={`/inventory/entries/${txn.id}/edit`} className="inline-block text-sm font-semibold text-teal-700 underline" data-testid="consumption-edit">Edit this issue</Link>}
    {txn.vehicle_id && <div className="text-sm" data-testid="consumption-vehicle-link"><Link className="text-teal-700 underline" data-testid="consumption-fuel-register" to="/inventory/vehicle-fuel">{txn.vehicle_no} · Vehicle fuel register</Link><p data-testid="consumption-fuel-reference">{txn.fuel_reference}{txn.meter_reading != null ? ` · ${txn.meter_reading} ${txn.meter_unit}` : ''}</p></div>}
    <div className="border-y border-slate-200 py-4"><p className="text-sm text-slate-500">Original issue cost</p><p className="text-xl font-semibold" data-testid="consumption-issue-value">{formatCurrency(txn.total_amount)}</p><p className="mt-2 text-sm text-slate-600" data-testid="consumption-work-description">{txn.work_description || txn.remarks}</p></div>
    <form onSubmit={submit} className="space-y-5" data-testid="consumption-return-form">
      <h2 className="text-lg font-semibold">Material quantities</h2>
      {txn.items.map((line, index) => <div key={index} className="grid min-w-0 grid-cols-[minmax(0,1fr)_100px] items-center gap-4 border-b border-slate-100 py-3">
        <div className="min-w-0"><p className="break-words font-medium" data-testid={`issue-item-${index}`}>{line.item_name}</p><p className="text-xs text-slate-500" data-testid={`issue-returnable-${index}`}>Issued {line.quantity} · Returnable {line.returnable_quantity} {line.unit}</p></div>
        {hasPermission('challan_create') && <Input aria-label={`Return quantity for ${line.item_name}`} data-testid={`issue-return-qty-${index}`} type="number" min="0" max={line.returnable_quantity} step="0.0001" value={quantities[index] || ''} disabled={busy || !line.returnable_quantity} onChange={e => setQuantities(values => ({ ...values, [index]: e.target.value }))} />}
      </div>)}
      {hasPermission('challan_create') && txn.items.some(line => line.returnable_quantity > 0) && <>
        <div><label htmlFor="return-date" className="mb-2 block text-sm">Return date</label><Input id="return-date" data-testid="consumption-return-date" type="date" entry required min={txn.txn_date} value={date} onChange={e => setDate(e.target.value)} disabled={busy} /></div>
        <div><label htmlFor="return-reason" className="mb-2 block text-sm">Unused material / correction reason</label><Textarea id="return-reason" data-testid="consumption-return-reason" required minLength={3} maxLength={500} value={reason} onChange={e => setReason(e.target.value)} disabled={busy} /></div>
        <Button type="submit" disabled={busy} data-testid="consumption-return-save">{busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <RotateCcw className="mr-2 h-4 w-4" />}Return unused material</Button>
      </>}
    </form>
    {data.recent_returns.length > 0 && <section className="space-y-3" data-testid="consumption-return-history"><h2 className="text-lg font-semibold">Recent returns</h2>{data.recent_returns.map(row => <div key={row.id} data-testid={`consumption-return-${row.id}`} className="flex flex-wrap justify-between gap-2 border-b border-slate-100 py-2 text-sm"><span>{formatDate(row.txn_date)} · {row.txn_no}</span><span>{formatCurrency(row.total_amount)}</span><p className="w-full break-words text-xs text-slate-500">{row.remarks}</p></div>)}</section>}
    <EntryDocuments module="stock_transactions" entityId={txn.id} title="Issue photos & documents" />
  </div>;
}