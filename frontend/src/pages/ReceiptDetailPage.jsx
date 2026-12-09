import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle, Pencil, Undo2 } from 'lucide-react';
import { receiptAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ReceiptAction } from '../components/ReceiptAction';
import { ReceiptBreakdown } from '../components/receipts/ReceiptBreakdown';
import { RetentionTracker } from '../components/receipts/RetentionTracker';
import { TimeExtensionTracker } from '../components/receipts/TimeExtensionTracker';
import { RaBillGstCard } from '../components/receipts/RaBillGstCard';
import { DeductionTracker } from '../components/receipts/DeductionTracker';
import { ReceiptEvents } from '../components/receipts/ReceiptEvents';
import { pendingOf, rupee } from '../components/receipts/receiptMath';
import { VerifyPopup } from './CheckingPage';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { todayIST } from '../utils/istDate';
import { RejectedNote } from '../components/checking/CheckStatusBadge';

const Position = ({ position }) => (
  <div className="grid grid-cols-1 sm:grid-cols-3 gap-5 border-y py-5" data-testid="receipt-position">
    {[['cash', 'Cash in bank (to date)', position.cash_received], ['revenue', 'Income counted (to date)', position.revenue_recognized], ['expense', 'Kharcha counted (TDS / GST / other)', position.expense_recognized]].map(([key, name, value]) =>
      <div className="min-w-0" key={key}><p className="text-xs text-slate-500">{name}</p><p className="font-bold text-lg tabular-nums break-words" data-testid={`receipt-balance-${key}`}>{rupee(value)}</p></div>)}
  </div>
);

export default function ReceiptDetailPage() {
  const { id } = useParams();
  const { hasPermission } = useAuth();
  const [receipt, setReceipt] = useState(null);
  const [position, setPosition] = useState(null);
  const [asOf, setAsOf] = useState(todayIST());
  const [error, setError] = useState('');
  const [action, setAction] = useState(null);
  const [review, setReview] = useState(false);
  const [revision, setRevision] = useState(0);
  const sequence = useRef(0);
  const pageSession = useRef(crypto.randomUUID());
  const load = useCallback(async () => {
    if (!asOf) return;
    const seq = ++sequence.current; setError('');
    try {
      const r = (await receiptAPI.getReceipt(id)).data.receipt;
      const p = r.receipt_contract_version === 2 && r.record_type === 'original' ? (await receiptAPI.position(id, { as_of: asOf })).data : null;
      if (seq === sequence.current) { setReceipt(r); setPosition(p); }
    } catch (e) { if (seq === sequence.current) setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Receipt could not be loaded'); }
  }, [id, asOf]);
  useEffect(() => { load(); }, [load, revision]);
  if (!receipt) return <p role="status" data-testid="receipt-detail-status">{error || 'Loading receipt…'}</p>;
  const checked = receipt.checked_status === 'checked';
  const live = position && position.status !== 'reversed' && position.status !== 'not_yet_effective';
  const canAct = hasPermission('receipt_create') && live && checked;
  const open = position && Object.values(pendingOf(position)).some(v => v > 0);
  return <div className="max-w-5xl mx-auto space-y-6 min-w-0 px-1" data-testid="receipt-detail-page">
    <header className="flex gap-3 items-start"><Link to="/receipts" aria-label="Back to receipts" data-testid="receipt-detail-back"><ArrowLeft size={20} /></Link><div className="min-w-0"><h1 className="text-2xl font-bold break-words" data-testid="receipt-detail-number">{receipt.receipt_no}</h1><p className="text-sm text-slate-500 break-words" data-testid="receipt-detail-source">{[receipt.site_name, receipt.receipt_date, receipt.ra_bill_no, receipt.checked_status].filter(Boolean).join(' · ')}</p></div></header>
    <RejectedNote status={receipt.checked_status} testId="receipt-rejected-note" fix="nayi sahi entry banakar" />
    {error && <p role="alert" className="text-red-700 text-sm" data-testid="receipt-detail-error">{error}</p>}
    {receipt.source_receipt_id && <Link data-testid="receipt-original-source" className="text-sm underline text-teal-700" to={`/receipts/${receipt.source_receipt_id}`}>Original receipt</Link>}
    {!position && !receipt.source_receipt_id && <p className="text-amber-700 text-sm" data-testid="receipt-legacy-basis">Historical receipt · original classification retained</p>}
    {receipt.record_type === 'original' || !receipt.record_type ? <ReceiptBreakdown source={receipt} /> : <p className="text-sm" data-testid="receipt-mirror-amount">Bank movement {rupee(receipt.net_amount)}</p>}
    {position && <>
      <div className="flex gap-3 flex-wrap items-end"><label className="text-sm space-y-1">Position as of<Input data-testid="receipt-as-of" type="date" value={asOf} onChange={e => setAsOf(e.target.value)} /></label><p className="text-sm font-semibold capitalize" data-testid="receipt-position-status">{position.status.replaceAll('_', ' ')}</p></div>
      <Position position={position} />
      {live && !checked && <p className="text-sm rounded-xl border border-amber-200 bg-amber-50 p-3 text-amber-900" data-testid="receipt-verify-first">Verify this receipt first — then you can record {open ? 'retention / refund received or ' : ''}a reversal.</p>}
      {receipt.gross_amount > 0 && <RaBillGstCard receipt={receipt} onSaved={() => setRevision(r => r + 1)} />}
      <RetentionTracker receipt={receipt} position={position} canAct={canAct} onAction={setAction} />
      <TimeExtensionTracker receipt={receipt} position={position} canAct={canAct} onAction={setAction} />
      <DeductionTracker position={position} canAct={canAct} onAction={setAction} />
      <div className="flex flex-wrap gap-2">
        {hasPermission('checking_verify') && !checked && <Button variant="outline" onClick={() => setReview(true)} data-testid="receipt-review"><CheckCircle size={15} className="mr-1" />Review original</Button>}
        {canAct && <Button variant="outline" onClick={() => setAction({ kind: 'reverse' })} data-testid="receipt-open-reversal"><Undo2 size={15} className="mr-1" />Reverse original</Button>}
        {(hasPermission('finance.receipt.edit') || hasPermission('receipt_edit')) && !position.events?.length && <Button asChild variant="outline"><Link to={`/receipts/${id}/edit`} data-testid="receipt-edit"><Pencil size={15} className="mr-1" />Edit receipt</Link></Button>}
      </div>
      <section className="space-y-3"><h2 className="text-base md:text-lg font-semibold">History</h2><ReceiptEvents events={position.events} canReverse={canAct} onReverse={e => setAction({ kind: 'reverse', event: e })} /></section>
    </>}
    {(receipt.record_type === 'original' || !receipt.record_type) && <EntryDocuments module="govt_receipts" entityId={receipt.id} title="Receipt photos & documents" />}
    {action && <ReceiptAction receipt={receipt} action={action} asOf={asOf} events={position?.events} pending={pendingOf(position)} onClose={() => setAction(null)} onSaved={when => { setAsOf(when); setRevision(r => r + 1); }} />}
    {review && <VerifyPopup entry={{ ...receipt, _module: 'govt_receipts' }} pageSessionId={pageSession.current} onClose={() => setReview(false)} onVerified={() => { setReview(false); setRevision(r => r + 1); }} />}
  </div>;
}
