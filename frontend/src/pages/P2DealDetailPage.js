import React, { useState, useEffect } from 'react';
import { UnresolvedP2Source, P2BankField } from '../components/access/SourceFields';
import { P2CashField } from '../components/access/P2CashField';
import { CollectionCancel } from '../components/p2/CollectionCancel';
import { P2DealEditDialog } from '../components/p2/P2DealEditDialog';
import { P2ReceiptEditButton } from '../components/p2/P2ReceiptEditDialog';
import { ScopedControl } from '../components/access/ScopedControl';
import { CheckStatusBadge, CheckStatusText } from '../components/checking/CheckStatusBadge';
import { useFinancialSave, financialError } from '../hooks/useFinancialSave';
import { ResponsiveTable } from '../components/ResponsiveTable';
import { loadBankOptions } from '../services/bankOptions';
import { useParams, useNavigate } from 'react-router-dom';
import { formatDate } from '../services/api';
import { formatReportMoney as formatCurrency } from '../services/reportMoney';
import {
  ArrowLeft, FileText, Loader2, Plus, X, DollarSign, CheckCircle2, XCircle, Ban, Pencil
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { ReportModal, ReportModalBtn } from '../components/ReportModal.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { todayIST } from '../utils/istDate';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const P2DealDetailPage = () => {
  const { dealId } = useParams();
  const navigate = useNavigate();
  const [deal, setDeal] = useState(null);
  const [receipts, setReceipts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showReceipt, setShowReceipt] = useState(false);
  const [receiptForm, setReceiptForm] = useState({
    receipt_date: todayIST(),
    amount_received: '', mode: 'bank', bank_account_id: '', cash_wallet_id: '', reference_no: '', remarks: ''
  });
  const [banks, setBanks] = useState([]);
  const [saving, setSaving] = useState(false);
  const [editing, setEditing] = useState(false);
  const save = useFinancialSave();
  const receiptPhotos = useFormPhotos();

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get(`/api/p2/deals/${dealId}`);
      setDeal(res.data.deal);
      setReceipts(res.data.receipts || []);
    } catch { toast.error('Failed to load deal'); navigate('/p2'); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    load();
    loadBankOptions().then(setBanks).catch(err => { if (err?.response?.status !== 403) toast.error('Receiving accounts could not be loaded'); });   // a view-only person has no bank list and needs none
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dealId]);

  const addReceipt = async (e) => {
    e.preventDefault();
    if (!receiptForm.amount_received || parseFloat(receiptForm.amount_received) <= 0) { toast.error('Amount required'); return; }
    if (saving) return;
    if (receiptForm.mode !== 'cash' && !receiptForm.bank_account_id) { toast.error('Select the receiving bank account'); return; }
    if (receiptForm.mode === 'cash' && !receiptForm.cash_wallet_id) { toast.error('Select the actual receiving cash custody'); return; }
    setSaving(true);
    try {
      const saved = await save('/api/p2/receipts', {
        p2_deal_id: dealId,
        receipt_date: receiptForm.receipt_date,
        amount_received: parseFloat(receiptForm.amount_received),
        mode: receiptForm.mode,
        bank_account_id: receiptForm.mode === 'cash' ? null : receiptForm.bank_account_id,
        cash_wallet_id: receiptForm.mode === 'cash' ? receiptForm.cash_wallet_id : null,
        reference_no: receiptForm.reference_no,
        remarks: receiptForm.remarks,
      });
      toast.success('Receipt recorded');
      await receiptPhotos.saveTo('p2_receipts', saved?.data?.receipt?.id);
      setShowReceipt(false);
      setReceiptForm({ receipt_date: todayIST(), amount_received: '', mode: 'bank', bank_account_id: '', cash_wallet_id: '', reference_no: '', remarks: '' });
      load();
    } catch (err) { toast.error(financialError(err, 'Failed to add receipt')); }
    finally { setSaving(false); }
  };

  const cancelDeal = async () => {
    const effectiveDate = [todayIST(), deal.deal_date].sort().at(-1);
    if (!window.confirm(`Cancel this uncollected deal on ${effectiveDate}? Original posting stays in history with a linked contra; no collected cash is erased.`)) return;
    try {
      await save(`/api/p2/deals/${dealId}/cancel`, { action: 'cancel_recorded_posting', date: effectiveDate, reason: 'Operator confirmed cancellation of uncollected deal' });
      toast.success('Deal cancelled');
      load();
    } catch (err) { toast.error(financialError(err, 'Cancellation could not be completed')); }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-rose-500" /></div>;
  if (!deal) return null;

  const rejected = deal.checked_status === 'rejected';   // a Rejected deal: no entitlement, no commission (its collections still count)
  const progressPct = !rejected && deal.net_receivable_amount > 0 ? Math.min(100, Math.round((deal.received_total / deal.net_receivable_amount) * 100)) : 0;

  return (
    <div className="min-h-screen w-full min-w-0 max-w-full" style={{ background: 'linear-gradient(160deg,#fff1f2 0%,#ffe4e6 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="p2-deal-detail">
      <div className="flex flex-wrap items-center justify-between gap-3 page-header">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/p2')} className="p-2 hover:bg-slate-100 rounded-lg" data-testid="back-btn"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-rose-600 to-pink-700"><FileText className="w-5 h-5 text-white" /></div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">{deal.deal_no}</h1>
            <p className="text-sm text-slate-500">{deal.counterparty_name} &middot; {formatDate(deal.deal_date)}</p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {deal.status !== 'CANCELLED' && deal.checked_status !== 'rejected' && !deal.received_total && (
              <Button variant="outline" onClick={cancelDeal} className="text-red-600 border-red-200 hover:bg-red-50" data-testid="cancel-deal-btn"><Ban className="w-4 h-4 mr-1" />Cancel</Button>
          )}
          {deal.status !== 'CANCELLED' && (
            <ScopedControl as={Button} policy={{ permission: 'finance.p2.edit' }} variant="outline" onClick={() => setEditing(true)} data-testid="p2-deal-edit-btn"><Pencil className="w-4 h-4 mr-1" />Edit</ScopedControl>
          )}
          {deal.status === 'OPEN' && deal.checked_status !== 'rejected' && deal.pending_amount > 0 && (
              <Button onClick={() => setShowReceipt(true)} className="bg-emerald-600 hover:bg-emerald-700" data-testid="add-receipt-btn"><Plus className="w-4 h-4 mr-1" />Add Receipt</Button>
          )}
          <span data-testid="p2-financial-status" className={`inline-flex items-center px-3 py-1.5 rounded-full text-sm font-medium ${deal.status === 'OPEN' ? 'bg-amber-100 text-amber-700' : deal.status === 'CLOSED' ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-600'}`}>{deal.status}</span>
          <CheckStatusBadge status={deal.checked_status} testId="p2-deal-check-status" />
        </div>
      </div>
      {deal.checked_status === 'rejected' && (
        <div className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" data-testid="p2-deal-rejected-note">
          Rejected: is deal ki rakam aur commission kisi total, report ya baaki mein nahi judti. Iski collections paisa aaya hai, woh ginti mein rehti hain. Sudhaar ke liye Edit karke dobara Checking mein bhejiye.
        </div>
      )}
      {(deal.rejected_cancels || []).length > 0 && deal.status !== 'CANCELLED' && (
        <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900" data-testid="p2-deal-cancel-rejected-note">
          Is deal ka cancel Reject hua tha ({formatDate(deal.rejected_cancels.at(-1).date)}), isliye deal phir khadi hai. Cancel sahi tha to deal ko dobara cancel kariye.
        </p>
      )}
      {editing && <P2DealEditDialog deal={deal} onClose={() => setEditing(false)} onDone={() => { setEditing(false); load(); }} />}

      {/* Amount Cards */}
      <UnresolvedP2Source />
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4" data-testid="deal-amounts">
        <div className="bg-white border border-slate-200 rounded-lg p-4"><p className="text-xs text-slate-500">Bill Amount</p><p className="text-xl font-bold text-slate-900">{formatCurrency(deal.bill_amount)}</p></div>
        <div className="bg-white border border-rose-200 rounded-lg p-4"><p className="text-xs text-rose-500">{deal.status === 'CANCELLED' || rejected ? 'Declared commission' : 'Commission'} ({deal.commission_type === 'PERCENT' ? `${deal.commission_rate_or_amount}%` : 'Flat'})</p><p className="text-xl font-bold text-rose-700">{formatCurrency(deal.commission_amount)}</p>{deal.status === 'CANCELLED' && <p className="text-xs text-slate-500 mt-1" data-testid="p2-commission-reversed">Reversed on {formatDate(deal.cancellation_date)}; cost now ₹0</p>}</div>
        <div className="bg-white border border-emerald-200 rounded-lg p-4"><p className="text-xs text-emerald-500">Received</p><p className="text-xl font-bold text-emerald-700">{formatCurrency(deal.received_total)}</p></div>
        <div className="bg-white border border-amber-200 rounded-lg p-4"><p className="text-xs text-amber-500">Pending</p><p className="text-xl font-bold text-amber-700" data-testid="p2-deal-pending">{formatCurrency(rejected ? 0 : deal.pending_amount)}</p>{rejected && <p className="text-xs text-red-600 mt-1" data-testid="p2-deal-pending-rejected">Rejected: counts nowhere</p>}</div>
      </div>

      {/* Progress */}
      {deal.over_received_amount > 0 && <p role="status" className="text-sm text-amber-900 bg-amber-50 p-3" data-testid="p2-excess-collection">Excess collection: {formatCurrency(deal.over_received_amount)} · source discrepancy requiring review</p>}
      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <div className="flex justify-between text-sm mb-2">
          <span className="text-slate-600">Collection Progress</span>
          <span className="font-semibold text-slate-900">{progressPct}%</span>
        </div>
        <div className="w-full bg-slate-100 rounded-full h-3"><div className="bg-emerald-500 h-3 rounded-full transition-all" style={{ width: `${progressPct}%` }} /></div>
        <p className="text-xs text-slate-400 mt-2" data-testid="p2-net-receivable">{rejected ? `Net Receivable: ${formatCurrency(0)} · Rejected deal counts nowhere (declared ${formatCurrency(deal.net_receivable_amount)})` : deal.status === 'CANCELLED' ? `Declared net receivable: ${formatCurrency(deal.net_receivable_amount)} · cancelled on ${formatDate(deal.cancellation_date)}, nothing receivable` : `Net Receivable: ${formatCurrency(deal.net_receivable_amount)}`} | Site: {deal.office_site_name}</p>
      </div>

      {/* Receipts */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex justify-between">
          <h3 className="font-semibold text-slate-700">Receipts ({receipts.length})</h3>
          <p className="text-sm text-emerald-700 font-medium" data-testid="p2-receipts-total">Total: {formatCurrency(receipts.reduce((s, r) => s + (r.checked_status === 'rejected' ? 0 : (r.amount_received || 0)), 0))}</p>
        </div>
        {receipts.length === 0 ? (
          <div className="p-8 text-center text-slate-400">No receipts yet</div>
        ) : (
          <ResponsiveTable data={receipts} testIdPrefix="p2-receipts" columns={[
            { key: 'receipt_no', label: 'Receipt', priority: 1 },
            { key: 'receipt_date', label: 'Date', priority: 1, render: r => formatDate(r.receipt_date) },
            { key: 'amount_received', label: 'Amount', priority: 1, render: r => <span data-testid={`p2-receipt-amount-${r.id}`} className={`whitespace-nowrap ${r.amount_received < 0 ? 'font-semibold text-red-700' : ''}`}>{formatCurrency(r.amount_received)}</span> },
            { key: 'mode', label: 'Mode', priority: 2 },
            { key: 'receiving_account_name', label: 'Received into', priority: 1, render: r => <span data-testid={`p2-receipt-custody-${r.id}`} className="break-words">{r.receiving_account_name || r.cash_custody_name || 'Historical custody unresolved'}{r.receiving_account_last4 ? ` · ${r.receiving_account_last4}` : ''}</span> },
            { key: 'reference_no', label: 'Reference', priority: 2, render: r => <span className="break-words">{r.reference_no || '-'}</span> },
            { key: 'photos', label: 'Photos', priority: 1, render: r => <AttachmentHeartBadge entityType="p2_receipts" entityId={r.id} count={r.attachments?.length || 0} title="P2 receipt photos" /> },
            { key: 'checked_status', label: 'Checking', priority: 1, render: r => <CheckStatusText status={r.checked_status} testId={`p2-receipt-status-${r.id}`} /> },
            { key: 'cancel', label: 'Cancel', priority: 1, render: r => <CollectionCancel receipt={r} onDone={load}
              cancelRejected={receipts.some(x => x.reverses_receipt_id === r.id && x.checked_status === 'rejected')} /> },
            { key: 'edit', label: 'Edit', priority: 1, render: r => <P2ReceiptEditButton receipt={r} receipts={receipts} deal={deal} banks={banks} onDone={load} /> },
          ]} />
        )}
      </div>

      <div className="mt-6"><EntryDocuments module="p2_deals" entityId={deal.id} title="Deal photos & documents" /></div>

      {/* Add Receipt Modal — ReportModal wrapper only, form unchanged */}
      <ReportModal
        open={showReceipt}
        onClose={() => setShowReceipt(false)}
        title="Add Receipt"
        subtitle={`Pending: ${deal ? formatCurrency(deal.pending_amount) : ''}`}
        palette={PALETTE[3]}
        size="sm"
        testId="receipt-modal"
      >
            <form onSubmit={addReceipt} className="space-y-4" data-testid="p2-receipt-form">
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Amount *</label><Input required type="number" step="0.01" min="0.01" max={deal.pending_amount} value={receiptForm.amount_received} onChange={e => setReceiptForm(f => ({ ...f, amount_received: e.target.value }))} data-testid="receipt-amount" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Date *</label><Input type="date" value={receiptForm.receipt_date} onChange={e => setReceiptForm(f => ({ ...f, receipt_date: e.target.value }))} data-testid="receipt-date" /></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Mode</label>
                  <select value={receiptForm.mode} disabled={saving} onChange={e => setReceiptForm(f => ({ ...f, mode: e.target.value, bank_account_id: '', cash_wallet_id: '' }))} className="w-full min-w-0 border rounded p-2 bg-white" data-testid="receipt-mode">
                    <option value="bank" data-testid="receipt-mode-bank">Bank</option>
                    <option value="upi" data-testid="receipt-mode-upi">UPI</option>
                    <option value="cash" data-testid="receipt-mode-cash">Cash</option>
                  </select>
                </div>
                <div><label className="text-xs text-slate-500 block mb-1">Reference No.</label><Input value={receiptForm.reference_no} onChange={e => setReceiptForm(f => ({ ...f, reference_no: e.target.value }))} placeholder="Txn/UTR no." data-testid="receipt-ref" /></div>
              </div>
              {receiptForm.mode !== 'cash' && <P2BankField banks={banks} value={receiptForm.bank_account_id} onBankChange={value => setReceiptForm(f => ({ ...f, bank_account_id: value }))} />}
              {receiptForm.mode === 'cash' && <P2CashField value={receiptForm.cash_wallet_id} disabled={saving} onChange={value => setReceiptForm(f => ({ ...f, cash_wallet_id: value }))} />}
              <div><label className="text-xs text-slate-500 block mb-1">Remarks</label><Input value={receiptForm.remarks} onChange={e => setReceiptForm(f => ({ ...f, remarks: e.target.value }))} data-testid="p2-receipt-remarks" /></div>
              <FormPhotos photos={receiptPhotos} siteId={deal.office_site_id} />
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" disabled={saving} onClick={() => setShowReceipt(false)} data-testid="p2-receipt-dismiss">Cancel</Button>
                <Button type="submit" disabled={saving} className="bg-emerald-600 hover:bg-emerald-700" data-testid="submit-receipt-btn">{saving ? 'Saving…' : 'Record Receipt'}</Button>
              </div>
            </form>
      </ReportModal>
      </div>
    </div>
  );
};

export default P2DealDetailPage;
