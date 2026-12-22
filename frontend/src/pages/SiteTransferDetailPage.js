import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowLeftRight, Loader2, PackageCheck, RotateCcw } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import { siteTransferAPI, formatCurrency, formatDate } from '../services/api';
import api from '../services/managedAxios';
import { Button } from '../components/ui/button';
import { TransferMovementDialog } from '../components/TransferMovementDialog';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { TransferEditPanel } from '../components/transfers/TransferEditPanel';
import { ScopedControl } from '../components/access/ScopedControl';
import { CheckStatusBadge, RejectedNote } from '../components/checking/CheckStatusBadge';
import { TransferRate } from '../components/transfers/TransferRate';

export default function SiteTransferDetailPage() {
  const { id } = useParams();
  const { user, hasPermission } = useAuth();
  const [transfer, setTransfer] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [movement, setMovement] = useState(null);
  const [editing, setEditing] = useState(false);
  const load = useCallback(async () => {
    setLoading(true); setError('');
    try { setTransfer((await siteTransferAPI.get(id)).data.transfer); }
    catch (err) { setError(err.response?.data?.detail || 'Transfer could not be loaded'); }
    finally { setLoading(false); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  const act = async (action) => {
    setBusy(true);
    try { const { data } = await api.post(`/api/site-transfers/${id}/${action}`, {}); toast.success(data.message); await load(); }
    catch (err) { toast.error(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Action failed'); }
    finally { setBusy(false); }
  };
  if (loading && !transfer) return <p role="status" data-testid="transfer-loading">Loading transfer…</p>;
  if (!transfer) return <p role="alert" data-testid="transfer-load-error">{error}</p>;
  const siteAccess = site => user?.is_admin || user?.is_owner || !user?.assigned_site_ids?.length || user.assigned_site_ids.includes(site);
  const source = siteAccess(transfer.source_site_id);
  const destination = siteAccess(transfer.destination_site_id);
  const canMove = hasPermission('operations.site_transfer.create');
  const rejected = transfer.checked_status === 'rejected';
  const cargoOpen = !rejected && ['dispatched', 'partially_received'].includes(transfer.status);
  const phases = ['requested', 'approved', 'dispatched', 'received', 'closed'];
  const phase = transfer.status === 'partially_received' ? 2 : phases.indexOf(transfer.status);
  return <div className="mx-auto max-w-6xl space-y-7" data-testid="site-transfer-detail">
    {movement && <TransferMovementDialog transfer={transfer} returning={movement === 'return'} onClose={() => setMovement(null)} onSaved={load} />}
    <header className="flex flex-wrap items-center justify-between gap-4">
      <div className="flex min-w-0 items-center gap-3"><Link to="/site-transfers" aria-label="Back to transfers" data-testid="transfer-back-link"><ArrowLeft className="h-5 w-5" /></Link>
        <ArrowLeftRight className="h-6 w-6 shrink-0 text-teal-600" /><div className="min-w-0"><h1 className="break-words text-2xl font-bold" data-testid="transfer-number">{transfer.transfer_no}</h1><p className="text-sm text-slate-500" data-testid="transfer-date">{formatDate(transfer.transfer_date)} · <CheckStatusBadge status={transfer.checked_status} testId="transfer-check-status" /></p></div></div>
      <div className="flex flex-wrap gap-2">
        {source && !rejected && transfer.status === 'requested' && <Button disabled={busy} onClick={() => act('approve')} data-testid="transfer-approve-button">Approve</Button>}
        {source && canMove && !rejected && transfer.status === 'approved' && <Button disabled={busy} onClick={() => act('dispatch')} data-testid="transfer-dispatch-button">Dispatch</Button>}
        {destination && canMove && cargoOpen && <Button disabled={busy} onClick={() => setMovement('receive')} data-testid="transfer-receive-button"><PackageCheck className="mr-2 h-4 w-4" />Receive</Button>}
        {source && canMove && cargoOpen && <Button variant="outline" disabled={busy} onClick={() => setMovement('return')} data-testid="transfer-return-button"><RotateCcw className="mr-2 h-4 w-4" />Return to source</Button>}
        {!rejected && transfer.status === 'received' && <Button disabled={busy} onClick={() => act('close')} data-testid="transfer-close-button">Close transfer</Button>}
        {source && destination && !rejected && ['requested', 'approved'].includes(transfer.status) && <Button variant="outline" disabled={busy} data-testid="quick-complete-btn" onClick={() => { if (window.confirm('Confirm that you control both sites and all cargo is physically received. No company purchase or income will be created.')) act('quick-complete'); }}>Complete both sites</Button>}
        {source && canMove && (rejected || ['requested', 'approved'].includes(transfer.status) || (transfer.status === 'dispatched' && !transfer.line_items.some(l => l.received_quantity || l.returned_quantity))) &&
          <ScopedControl as={Button} policy={{ permission: 'operations.site_transfer.edit' }} variant="outline" disabled={busy} onClick={() => setEditing(true)} data-testid="transfer-edit-button">Edit</ScopedControl>}
        {busy && <Loader2 className="h-5 w-5 animate-spin" data-testid="transfer-saving" />}
      </div>
    </header>
    <RejectedNote status={transfer.checked_status} testId="transfer-rejected-note" fix="Edit karke (nayi request banegi, stock pehle hi source par wapas hai)" />
    {error && <p role="alert" data-testid="transfer-refresh-error" className="text-sm text-red-700">{error}</p>}
    {editing && <TransferEditPanel transfer={transfer} onClose={() => setEditing(false)} onSaved={async () => { setEditing(false); await load(); }} />}
    <ol className="grid grid-cols-5 gap-2 border-y border-slate-200 py-5" data-testid="status-timeline">
      {phases.map((step, i) => <li key={step} className={`min-w-0 break-words text-center text-xs capitalize ${i <= phase ? 'font-semibold text-teal-700' : 'text-slate-400'}`} data-testid={`transfer-phase-${step}`}><span className={`mx-auto mb-2 block h-2 w-2 rounded-full ${i <= phase ? 'bg-teal-600' : 'bg-slate-200'}`} />{step}</li>)}
    </ol>
    <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
      <div><p className="text-xs text-slate-500">Source</p><p className="break-words font-semibold" data-testid="source-site">{transfer.source_site_name}</p></div>
      <div><p className="text-xs text-slate-500">Destination</p><p className="break-words font-semibold" data-testid="dest-site">{transfer.destination_site_name}</p></div>
      <div><p className="text-xs text-slate-500">Dispatched carrying value</p><p className="font-semibold" data-testid="transfer-total">{formatCurrency(transfer.total_amount)}</p></div>
    </div>
    <p className="border-l-4 border-teal-500 bg-teal-50 p-3 text-sm text-teal-950" data-testid="transfer-accounting-policy">Internal material movement — not a new company purchase, payable or income.</p>
    <section data-testid="transfer-material-progress" className="divide-y divide-slate-200">
      {transfer.line_items.map((line, i) => <article key={i} className="py-5" data-testid={`transfer-material-${i}`}>
        <h2 className="break-words text-base font-semibold" data-testid={`transfer-material-name-${i}`}>{line.item_name} <span className="text-sm font-normal text-slate-500">({line.unit})</span></h2>
        <dl className="mt-3 grid grid-cols-3 gap-3 sm:grid-cols-7">
          {[[['requested', 'approved'].includes(transfer.status) ? 'Planned' : 'Sent', line.quantity], ["Accepted", line.received_quantity || 0], ["Returned", line.returned_quantity || 0], ["Pending", line.pending_quantity || 0], ["Disputed", line.disputed_quantity || 0], ["Rate", <TransferRate line={line} testId={`transfer-${i}-rate-value`} />], ["Value", formatCurrency(line.amount)]].map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-xs text-slate-500">{label}</dt><dd className="break-words text-sm font-semibold" data-testid={`transfer-${i}-${label.toLowerCase()}`}>{value}</dd></div>)}
        </dl>
      </article>)}
    </section>
    <div className="flex flex-wrap gap-4 border-t border-slate-200 pt-5">{transfer.challan_id && <Link className="text-sm font-medium text-teal-700 underline" to={`/challans/${transfer.challan_id}`} data-testid="transfer-source-challan-link">Dispatch challan</Link>}
      {transfer.bill_id && <Link className="text-sm font-medium text-teal-700 underline" to={`/bills/${transfer.bill_id}`} data-testid="transfer-legacy-voucher-link">Legacy internal voucher</Link>}
    </div>
    {[...(transfer.receipts || []), ...(transfer.returns || [])].length > 0 && <section className="space-y-3" data-testid="transfer-movement-history"><h2 className="text-lg font-semibold">Movement history</h2>
      {[...(transfer.receipts || []).map(x => ({ ...x, kind: 'Receipt' })), ...(transfer.returns || []).map(x => ({ ...x, kind: 'Source return' }))].sort((a, b) => a.date.localeCompare(b.date)).map(row => <div key={row.id} className="flex flex-wrap justify-between gap-2 border-b border-slate-100 py-2 text-sm" data-testid={`transfer-movement-${row.id}`}><span>{formatDate(row.date)} · {row.kind}</span><span>{formatCurrency(row.amount)}</span>{row.reason && <p className="w-full break-words text-xs text-slate-500">{row.reason}</p>}</div>)}
    </section>}
    <EntryDocuments module="site_transfers_v2" entityId={transfer.id} title="Transfer photos & documents" />
  </div>;
}