import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle, Undo2, Plus } from 'lucide-react';
import { receiptAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ReceiptAction } from '../components/ReceiptAction';
import { VerifyPopup } from './CheckingPage';

const currency = value => Number(value || 0).toLocaleString('en-IN', { style: 'currency', currency: 'INR' });
export default function ReceiptDetailPage() {
  const { id } = useParams();
  const { hasPermission } = useAuth();
  const [receipt, setReceipt] = useState(null);
  const [position, setPosition] = useState(null);
  const [asOf, setAsOf] = useState(new Date().toISOString().slice(0, 10));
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
  const reversals = new Set(position?.events.map(e => e.reverses_event_id) || []);
  const metrics = position ? [['cash', 'Cash received', position.cash_received], ['revenue', 'Revenue recognised', position.revenue_recognized], ['expense', 'Deduction expense', position.expense_recognized], ...Object.entries(position.balances).map(([k, v]) => [k, `${k.toUpperCase()} receivable`, v])] : [['gross', 'Gross', receipt.gross_amount], ['net', 'Net bank movement', receipt.net_amount]];
  return <div className="max-w-5xl mx-auto space-y-6 min-w-0" data-testid="receipt-detail-page">
    <header className="flex gap-3 items-start"><Link to="/receipts" aria-label="Back to receipts" data-testid="receipt-detail-back"><ArrowLeft size={20} /></Link><div className="min-w-0"><h1 className="text-2xl font-bold break-words" data-testid="receipt-detail-number">{receipt.receipt_no}</h1><p className="text-sm text-slate-500 break-words" data-testid="receipt-detail-source">{receipt.site_name} · {receipt.receipt_date} · {receipt.ra_bill_no} · {receipt.checked_status}</p></div></header>
    {error && <p role="alert" className="text-red-700 text-sm" data-testid="receipt-detail-error">{error}</p>}
    {receipt.source_receipt_id && <Link data-testid="receipt-original-source" className="text-sm underline text-teal-700" to={`/receipts/${receipt.source_receipt_id}`}>Original receipt</Link>}
    {!position && !receipt.source_receipt_id && <p className="text-amber-700 text-sm" data-testid="receipt-legacy-basis">Historical receipt · original classification retained</p>}
    {position && <div className="flex gap-3 flex-wrap items-end"><label className="text-sm space-y-1">Position as of<Input data-testid="receipt-as-of" type="date" value={asOf} onChange={e => setAsOf(e.target.value)} /></label><p className="text-sm font-semibold" data-testid="receipt-position-status">{position.status.replaceAll('_', ' ')}</p></div>}
    <div className="grid grid-cols-2 md:grid-cols-3 gap-5 border-y py-5">{metrics.map(([key, name, value]) => <div className="min-w-0" key={key}><p className="text-xs text-slate-500">{name}</p><p className="font-bold text-lg break-words" data-testid={`receipt-balance-${key}`}>{currency(value)}</p></div>)}</div>
    {position && <><div className="flex flex-wrap gap-2">
      {hasPermission('checking_verify') && receipt.checked_status !== 'checked' && <Button variant="outline" onClick={() => setReview(true)} data-testid="receipt-review"><CheckCircle size={15} className="mr-1" />Review original</Button>}
      {hasPermission('receipt_create') && position.status !== 'reversed' && <><Button variant="outline" onClick={() => setAction({ kind: 'settle' })} data-testid="receipt-open-settlement"><Plus size={15} className="mr-1" />Settle deduction</Button><Button variant="outline" onClick={() => setAction({ kind: 'reverse' })} data-testid="receipt-open-reversal"><Undo2 size={15} className="mr-1" />Reverse original</Button></>}
    </div><section className="space-y-3"><h2 className="text-lg font-semibold">Source events</h2>{position.events.map(e => <div className="border-b py-3 flex flex-wrap justify-between gap-2 text-sm" key={e.id} data-testid={`receipt-event-${e.id}`}><div className="min-w-0"><p>{e.date} · {e.kind.replaceAll('_', ' ')} · {e.component}</p><p className="text-xs text-slate-500 break-words">{e.reason} · {e.reference}</p><Link className="text-teal-700 underline text-xs" data-testid={`receipt-event-source-${e.id}`} to={`/receipts/${e.mirror_receipt_id}`}>Cash / accounting source</Link></div><div><p data-testid={`receipt-event-amount-${e.id}`}>{currency(e.amount)}</p>{hasPermission('receipt_create') && ['collection', 'writeoff'].includes(e.kind) && !reversals.has(e.id) && <Button size="sm" variant="ghost" data-testid={`receipt-reverse-event-${e.id}`} onClick={() => setAction({ kind: 'reverse', event: e })}>Reverse</Button>}</div></div>)}</section></>}
    {action && <ReceiptAction receipt={receipt} action={action} asOf={asOf} onClose={() => setAction(null)} onSaved={when => { setAsOf(when); setRevision(r => r + 1); }} />}
    {review && <VerifyPopup entry={{ ...receipt, _module: 'govt_receipts' }} pageSessionId={pageSession.current} onClose={() => setReview(false)} onVerified={() => { setReview(false); setRevision(r => r + 1); }} />}
  </div>;
}