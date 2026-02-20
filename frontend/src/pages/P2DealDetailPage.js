import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formatCurrency, formatDate } from '../services/api';
import {
  ArrowLeft, FileText, Loader2, Plus, X, DollarSign, CheckCircle2, XCircle, Ban
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';
import { ReportModal, ReportModalBtn } from '../components/ReportModal.jsx';
import { PALETTE } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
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
    receipt_date: new Date().toISOString().slice(0, 10),
    amount_received: '', mode: 'bank', bank_account_id: '', reference_no: '', remarks: ''
  });
  const [banks, setBanks] = useState([]);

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
    api.get('/api/bank-accounts').then(r => setBanks(r.data?.accounts || r.data?.bank_accounts || [])).catch(() => {});
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dealId]);

  const addReceipt = async (e) => {
    e.preventDefault();
    if (!receiptForm.amount_received || parseFloat(receiptForm.amount_received) <= 0) { toast.error('Amount required'); return; }
    try {
      await api.post('/api/p2/receipts', {
        p2_deal_id: dealId,
        receipt_date: receiptForm.receipt_date,
        amount_received: parseFloat(receiptForm.amount_received),
        mode: receiptForm.mode,
        bank_account_id: receiptForm.bank_account_id || null,
        reference_no: receiptForm.reference_no,
        remarks: receiptForm.remarks,
      });
      toast.success('Receipt recorded');
      setShowReceipt(false);
      setReceiptForm({ receipt_date: new Date().toISOString().slice(0, 10), amount_received: '', mode: 'bank', bank_account_id: '', reference_no: '', remarks: '' });
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed to add receipt'); }
  };

  const cancelDeal = async () => {
    if (!window.confirm('Cancel this P2 deal? Commission expense will be removed.')) return;
    try {
      await api.post(`/api/p2/deals/${dealId}/cancel`);
      toast.success('Deal cancelled');
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-rose-500" /></div>;
  if (!deal) return null;

  const progressPct = deal.net_receivable_amount > 0 ? Math.min(100, Math.round((deal.received_total / deal.net_receivable_amount) * 100)) : 0;

  return (
    <div className="max-w-3xl mx-auto space-y-6" data-testid="p2-deal-detail">
      <div className="flex items-center justify-between page-header">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/p2')} className="p-2 hover:bg-slate-100 rounded-lg" data-testid="back-btn"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-rose-600 to-pink-700"><FileText className="w-5 h-5 text-white" /></div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">{deal.deal_no}</h1>
            <p className="text-sm text-slate-500">{deal.counterparty_name} &middot; {formatDate(deal.deal_date)}</p>
          </div>
        </div>
        <div className="flex gap-2">
          {deal.status === 'OPEN' && (
            <>
              <Button variant="outline" onClick={cancelDeal} className="text-red-600 border-red-200 hover:bg-red-50" data-testid="cancel-deal-btn"><Ban className="w-4 h-4 mr-1" />Cancel</Button>
              <Button onClick={() => setShowReceipt(true)} className="bg-emerald-600 hover:bg-emerald-700" data-testid="add-receipt-btn"><Plus className="w-4 h-4 mr-1" />Add Receipt</Button>
            </>
          )}
          <span className={`inline-flex items-center px-3 py-1.5 rounded-full text-sm font-medium ${deal.status === 'OPEN' ? 'bg-amber-100 text-amber-700' : deal.status === 'CLOSED' ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-600'}`}>{deal.status}</span>
        </div>
      </div>

      {/* Amount Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4" data-testid="deal-amounts">
        <div className="bg-white border border-slate-200 rounded-lg p-4"><p className="text-xs text-slate-500">Bill Amount</p><p className="text-xl font-bold text-slate-900">{formatCurrency(deal.bill_amount)}</p></div>
        <div className="bg-white border border-rose-200 rounded-lg p-4"><p className="text-xs text-rose-500">Commission ({deal.commission_type === 'PERCENT' ? `${deal.commission_rate_or_amount}%` : 'Flat'})</p><p className="text-xl font-bold text-rose-700">{formatCurrency(deal.commission_amount)}</p></div>
        <div className="bg-white border border-emerald-200 rounded-lg p-4"><p className="text-xs text-emerald-500">Received</p><p className="text-xl font-bold text-emerald-700">{formatCurrency(deal.received_total)}</p></div>
        <div className="bg-white border border-amber-200 rounded-lg p-4"><p className="text-xs text-amber-500">Pending</p><p className="text-xl font-bold text-amber-700">{formatCurrency(deal.pending_amount)}</p></div>
      </div>

      {/* Progress */}
      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <div className="flex justify-between text-sm mb-2">
          <span className="text-slate-600">Collection Progress</span>
          <span className="font-semibold text-slate-900">{progressPct}%</span>
        </div>
        <div className="w-full bg-slate-100 rounded-full h-3"><div className="bg-emerald-500 h-3 rounded-full transition-all" style={{ width: `${progressPct}%` }} /></div>
        <p className="text-xs text-slate-400 mt-2">Net Receivable: {formatCurrency(deal.net_receivable_amount)} | Site: {deal.office_site_name}</p>
      </div>

      {/* Receipts */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
        <div className="p-4 border-b border-slate-200 flex justify-between">
          <h3 className="font-semibold text-slate-700">Receipts ({receipts.length})</h3>
          <p className="text-sm text-emerald-700 font-medium">Total: {formatCurrency(receipts.reduce((s, r) => s + (r.amount_received || 0), 0))}</p>
        </div>
        {receipts.length === 0 ? (
          <div className="p-8 text-center text-slate-400">No receipts yet</div>
        ) : (
          <table className="w-full text-sm" data-testid="receipts-table">
            <thead><tr className="border-b border-slate-200 bg-slate-50">
              <th className="text-left py-2.5 px-4 text-xs font-semibold text-slate-500">#</th>
              <th className="text-left py-2.5 px-4 text-xs font-semibold text-slate-500">Date</th>
              <th className="text-right py-2.5 px-4 text-xs font-semibold text-slate-500">Amount</th>
              <th className="text-left py-2.5 px-4 text-xs font-semibold text-slate-500">Mode</th>
              <th className="text-left py-2.5 px-4 text-xs font-semibold text-slate-500">Reference</th>
            </tr></thead>
            <tbody>
              {receipts.map((r, i) => (
                <tr key={r.id} className="border-b border-slate-100" data-testid={`receipt-row-${i}`}>
                  <td className="py-2.5 px-4 font-mono text-xs text-slate-500">{r.receipt_no}</td>
                  <td className="py-2.5 px-4 text-slate-600">{formatDate(r.receipt_date)}</td>
                  <td className="py-2.5 px-4 text-right font-semibold text-emerald-700">{formatCurrency(r.amount_received)}</td>
                  <td className="py-2.5 px-4 text-slate-600 capitalize">{r.mode}</td>
                  <td className="py-2.5 px-4 text-slate-500">{r.reference_no || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Add Receipt Modal */}
      {showReceipt && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="receipt-modal">
          <div className="bg-white rounded-xl border shadow-xl w-full max-w-md mx-4 p-6">
            <div className="flex justify-between mb-4">
              <h2 className="text-lg font-bold text-slate-900">Add Receipt</h2>
              <button onClick={() => setShowReceipt(false)} className="p-1 hover:bg-slate-100 rounded"><X className="w-5 h-5 text-slate-500" /></button>
            </div>
            <p className="text-xs text-slate-500 mb-3">Pending: {formatCurrency(deal.pending_amount)}</p>
            <form onSubmit={addReceipt} className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Amount *</label><Input type="number" value={receiptForm.amount_received} onChange={e => setReceiptForm(f => ({ ...f, amount_received: e.target.value }))} data-testid="receipt-amount" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Date *</label><Input type="date" value={receiptForm.receipt_date} onChange={e => setReceiptForm(f => ({ ...f, receipt_date: e.target.value }))} data-testid="receipt-date" /></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Mode</label>
                  <Select value={receiptForm.mode} onValueChange={v => setReceiptForm(f => ({ ...f, mode: v }))}>
                    <SelectTrigger data-testid="receipt-mode"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="bank">Bank</SelectItem>
                      <SelectItem value="upi">UPI</SelectItem>
                      <SelectItem value="cash">Cash</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div><label className="text-xs text-slate-500 block mb-1">Reference No.</label><Input value={receiptForm.reference_no} onChange={e => setReceiptForm(f => ({ ...f, reference_no: e.target.value }))} placeholder="Txn/UTR no." data-testid="receipt-ref" /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Remarks</label><Input value={receiptForm.remarks} onChange={e => setReceiptForm(f => ({ ...f, remarks: e.target.value }))} /></div>
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setShowReceipt(false)}>Cancel</Button>
                <Button type="submit" className="bg-emerald-600 hover:bg-emerald-700" data-testid="submit-receipt-btn">Record Receipt</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default P2DealDetailPage;
