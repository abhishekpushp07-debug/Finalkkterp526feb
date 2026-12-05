import React, { useEffect, useState, useRef } from 'react';
import { Undo2, ExternalLink, Pencil } from 'lucide-react';
import { Link } from 'react-router-dom';
import { loanAPI } from '../../services/api';
import { Button } from '../ui/button';
import { loanError, loanMoney } from './LoanAction';
import { AttachmentHeartBadge } from '../AttachmentHeartBadge';
import { CheckStatusText } from '../checking/CheckStatusBadge';

const PHOTO_KIND = { payments: 'loan_payments_v2', drawdowns: 'loan_disbursements_v2' };

export const LoanHistory = ({ loan, revision, canManage, onReverse, onEdit }) => {
  const [kind, setKind] = useState('payments');
  const [rows, setRows] = useState([]);
  const [cursor, setCursor] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const requestId = useRef(0);
  const load = async (next = null) => {
    const current = ++requestId.current;
    setLoading(true); setError('');
    try { const r = await loanAPI.history(loan.id, { kind, ...(next || {}) }); if (current === requestId.current) { setRows(p => next ? [...p, ...r.data.entries] : r.data.entries); setCursor(r.data.next_cursor); } }
    catch (e) { if (current === requestId.current) setError(loanError(e)); } finally { if (current === requestId.current) setLoading(false); }
  };
  useEffect(() => { setRows([]); setCursor(null); load(); }, [loan.id, kind, revision]); // eslint-disable-line react-hooks/exhaustive-deps
  return <section className="space-y-3 min-w-0" data-testid="loan-history">
    <div className="flex gap-2 flex-wrap items-center justify-between"><h2 className="text-lg font-bold">Source history</h2><select value={kind} onChange={e => setKind(e.target.value)} className="rounded border p-2 text-sm" data-testid="loan-history-kind">{[['payments', 'Payments & refunds'], ['drawdowns', 'Drawdowns'], ['rates', 'Rate changes'], ['overrides', 'Interest corrections']].map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></div>
    {error && <p role="alert" data-testid="loan-history-error" className="text-red-700 text-sm">{error}</p>}
    {!loading && !rows.length && <p className="text-sm text-slate-500" data-testid="loan-history-empty">No source entries</p>}
    <div className="divide-y border-y border-slate-200">{rows.map(row => <div key={row.id} data-testid={`loan-event-${row.id}`} className="py-3 flex flex-wrap gap-3 justify-between">
      <div className="min-w-0 flex-1"><p className="font-semibold text-sm">{row.date || row.effective_date} · {row.event_type?.replaceAll('_', ' ') || kind} {PHOTO_KIND[kind] && <CheckStatusText status={row.checked_status} testId={`loan-event-check-${row.id}`} />}</p>{row.checked_status === 'rejected' && <p className="text-xs text-red-600" data-testid={`loan-event-rejected-${row.id}`}>Rejected: counts nowhere{row.event_type === 'payment' ? ' · Edit kariye' : kind === 'rates' ? ' · interest purane rate par; sahi rate nayi Rate change se bhariye' : ''}</p>}<p className="text-xs text-slate-500 break-words">{row.remarks || row.reason}</p>
        {kind === 'drawdowns' && <p className="text-xs text-slate-600" data-testid={`loan-event-mode-${row.id}`}>{row.is_cash ? 'Cash · Factory wallet' : 'Bank'}</p>}
        {kind === 'payments' && <p className="text-xs" data-testid={`loan-event-split-${row.id}`}>Principal {loanMoney(row.allocation_principal)} · Interest {loanMoney(row.allocation_interest)}</p>}
        {row.reversal && (row.reversal.checked_status === 'rejected'
          ? <p className="text-xs text-red-600" data-testid={`loan-event-reversal-rejected-${row.id}`}>Its reversal was Rejected: this repayment stands. Badlaav ke liye Edit kariye.</p>
          : <p className="text-xs text-amber-700" data-testid={`loan-event-reversed-${row.id}`}>Reversed on {row.reversal.date}</p>)}
        <p className="text-xs text-slate-400 break-all" data-testid={`loan-source-id-${row.id}`}>{row.id}</p>
      </div><div className="space-y-1 text-right"><p className="font-semibold text-sm" data-testid={`loan-event-amount-${row.id}`}>{kind === 'rates' ? `${row.interest_rate}% p.a.` : loanMoney(row.amount_total ?? row.amount)}</p>
        {PHOTO_KIND[kind] && <AttachmentHeartBadge entityType={PHOTO_KIND[kind]} entityId={row.id} count={row.attachments?.length || 0} title="Loan entry photos" />}
        {row.source_payment_id && <Link className="text-xs inline-flex items-center gap-1 text-teal-700" data-testid={`loan-main-payment-${row.id}`} to={`/payments/${row.source_payment_id}`}><ExternalLink size={12} />Payment</Link>}
        {canManage && loan.status === 'active' && row.event_type === 'payment' && !row.reversal && row.checked_status !== 'rejected' && <Button variant="ghost" size="sm" data-testid={`loan-reverse-${row.id}`} data-access-permission="finance.loan.edit" onClick={() => onReverse(row)}><Undo2 size={14} className="mr-1" />Reverse</Button>}
        {canManage && loan.status === 'active' && row.event_type === 'payment' && (!row.reversal || row.reversal.checked_status === 'rejected') && onEdit && <Button variant="ghost" size="sm" data-testid={`loan-edit-${row.id}`} data-access-permission="finance.loan.edit" onClick={() => onEdit(row)}><Pencil size={14} className="mr-1" />Edit</Button>}
      </div></div>)}</div>
    {cursor && <Button variant="outline" disabled={loading} onClick={() => load(cursor)} data-testid="loan-history-more">Load earlier entries</Button>}
    {loading && <p className="text-sm" data-testid="loan-history-loading">Loading…</p>}
  </section>;
};