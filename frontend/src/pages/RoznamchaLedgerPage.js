import React, { useState, useEffect, useCallback } from 'react';
import PreSubmitAttachments, { uploadQueuedFiles } from '../components/PreSubmitAttachments';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatDate } from '../services/api';
import { formatLedgerMoney as formatCurrency } from '../components/ledger/ledgerFormat';
import {
  ArrowLeft, Loader2, ArrowDownLeft, ArrowUpRight, Send, DollarSign,
  ChevronLeft, ChevronRight, Filter, Wallet
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ServerSelect } from '../components/ServerSelect';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { ReportModal, ReportModalBtn } from '../components/ReportModal.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const EXPENSE_CATEGORIES = [
  "Supplier Payment", "Labour Payment", "Staff Payment", "Transport",
  "Food", "Fuel", "Tools", "Daily Expense", "Repair",
  "Rent", "Equipment Hire", "Vehicle Hire", "Insurance",
  "Govt Fee", "Miscellaneous", "Other"
];

const TYPE_LABELS = { CASH_PAYMENT: 'Cash payment', CASH_PAYMENT_REVERSAL: 'Cash payment cancelled', WALLET_TRANSFER: 'Transfer out',
  P2_COLLECTION: 'P2 cash collection', EXPENSE_REVERSAL: 'Expense reversed' };
const TYPE_STYLES = { EXPENSE: 'bg-red-100 text-red-700', ADJUSTMENT: 'bg-amber-100 text-amber-700', CASH_PAYMENT: 'bg-orange-100 text-orange-800',
  CASH_PAYMENT_REVERSAL: 'bg-teal-100 text-teal-800' };
const typeLabel = t => TYPE_LABELS[t] || (t || '').replace(/_/g, ' ').toLowerCase().replace(/^\w/, c => c.toUpperCase());
const sourceLink = e => e.source_payment_id ? `/payments/${e.source_payment_id}` : e.source_expense_id ? `/expenses/${e.source_expense_id}` : null;

const RoznamchaLedgerPage = () => {
  const { walletId } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { sites } = useSite();
  const [wallet, setWallet] = useState(null);
  const [entries, setEntries] = useState([]);
  const [summary, setSummary] = useState({});
  const [loading, setLoading] = useState(true);
  const [pagination, setPagination] = useState({ page: 1, total: 0, pages: 0 });
  // ?entry=<roznamcha expense id>&date=<day> (from a report) shows that day and highlights the entry.
  const focus = searchParams.get('entry'), focusDate = searchParams.get('date') || '';
  const [filters, setFilters] = useState({ date_from: focusDate, date_to: focusDate });
  const [wallets, setWallets] = useState([]);

  // Modal state
  const [showTransfer, setShowTransfer] = useState(false);
  const [showExpense, setShowExpense] = useState(false);
  const [transferForm, setTransferForm] = useState({ to_wallet_id: '', amount: '', entry_date: new Date().toISOString().slice(0, 10), narration: '' });
  const [expensePhotos, setExpensePhotos] = useState([]);
  const [expenseForm, setExpenseForm] = useState({
    amount: '', entry_date: new Date().toISOString().slice(0, 10), site_id: '',
    paid_to_name: '', linked_party_id: '', linked_party_type: '', category: '',
    purpose: '', payment_mode: 'cash', remarks: '', bill_ref: '', challan_ref: ''
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: 50 };
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const res = await api.get(`/api/roznamcha/ledger/${walletId}`, { params });
      setWallet(res.data.wallet);
      setEntries(res.data.entries || []);
      setSummary(res.data.summary || {});
      setPagination(p => ({ ...p, total: res.data.total, pages: res.data.pages }));
    } catch { toast.error('Failed to load ledger'); navigate('/roznamcha/wallets'); }
    finally { setLoading(false); }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [walletId, pagination.page, filters]);
 // eslint-disable-next-line react-hooks/exhaustive-deps

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (focus && entries.length) document.querySelector('[data-focus="true"]')?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [entries, focus]);

  useEffect(() => {
    api.get('/api/roznamcha/wallets').then(r => setWallets(r.data.wallets || [])).catch(() => {});
  }, []);

  // Auto-open modal from query params (quick actions from wallet page)
  useEffect(() => {
    const action = searchParams.get('action');
    if (action === 'transfer') setShowTransfer(true);
    else if (action === 'expense') setShowExpense(true);
  }, [searchParams]);

  const handleTransfer = async (e) => {
    e.preventDefault();
    if (!transferForm.to_wallet_id || !transferForm.amount) { toast.error('Fill required fields'); return; }
    try {
      const res = await api.post('/api/roznamcha/transfer', {
        from_wallet_id: walletId, to_wallet_id: transferForm.to_wallet_id,
        amount: parseFloat(transferForm.amount), entry_date: transferForm.entry_date,
        narration: transferForm.narration,
      });
      toast.success(res.data.message);
      setShowTransfer(false);
      setTransferForm({ to_wallet_id: '', amount: '', entry_date: new Date().toISOString().slice(0, 10), narration: '' });
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Transfer failed'); }
  };

  const handleExpense = async (e) => {
    e.preventDefault();
    if (!expenseForm.amount || !expenseForm.site_id || !expenseForm.paid_to_name || !expenseForm.category) {
      toast.error('Fill all required fields'); return;
    }
    try {
      const res = await api.post('/api/roznamcha/expense', {
        wallet_id: walletId, amount: parseFloat(expenseForm.amount),
        entry_date: expenseForm.entry_date, site_id: expenseForm.site_id,
        paid_to_name: expenseForm.paid_to_name, linked_party_id: expenseForm.linked_party_id || null,
        linked_party_type: expenseForm.linked_party_type || null, category: expenseForm.category,
        purpose: expenseForm.purpose, payment_mode: expenseForm.payment_mode,
        remarks: expenseForm.remarks, bill_ref: expenseForm.bill_ref, challan_ref: expenseForm.challan_ref,
      });
      toast.success(res.data.message);
      if (expensePhotos.length && res.data.expense_id) {
        const sent = await uploadQueuedFiles('roznamcha_expenses', res.data.expense_id, expensePhotos);
        if (sent.failed) toast.warning(`${sent.success} photos saved, ${sent.failed} failed — add them again from Expense Review`);
        else toast.success(`${sent.success} photo${sent.success === 1 ? '' : 's'} attached`);
      }
      setExpensePhotos([]);
      setShowExpense(false);
      setExpenseForm({ amount: '', entry_date: new Date().toISOString().slice(0, 10), site_id: '', paid_to_name: '', linked_party_id: '', linked_party_type: '', category: '', purpose: '', payment_mode: 'cash', remarks: '', bill_ref: '', challan_ref: '' });
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Expense failed'); }
  };

  if (loading && !wallet) return <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-indigo-500" /></div>;

  const otherWallets = wallets.filter(w => w.id !== walletId && w.active);

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="roznamcha-ledger-page">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/roznamcha/wallets')} className="p-2 hover:bg-slate-100 rounded-lg" data-testid="back-btn"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600"><Wallet className="w-5 h-5 text-white" /></div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">{wallet?.name || 'Ledger'}</h1>
            <p className="text-sm text-slate-500">{wallet?.wallet_type} Roznamcha</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => setShowTransfer(true)} variant="outline" className="border-indigo-300 text-indigo-700 hover:bg-indigo-50" data-testid="transfer-btn">
            <Send className="w-4 h-4 mr-1.5" />Transfer
          </Button>
          <Button onClick={() => setShowExpense(true)} className="bg-red-600 hover:bg-red-700" data-testid="expense-btn">
            <DollarSign className="w-4 h-4 mr-1.5" />Spend (Expense)
          </Button>
        </div>
      </div>

      {/* Summary Tiles */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3" data-testid="ledger-summary">
        <div className="bg-white border border-slate-200 rounded-lg p-3">
          <p className="text-xs text-slate-500">Opening</p>
          <p className="text-lg font-bold text-slate-900">{formatCurrency(summary.opening_balance)}</p>
        </div>
        <div className="bg-white border border-emerald-200 rounded-lg p-3">
          <p className="text-xs text-emerald-600">Total Credit</p>
          <p className="text-lg font-bold text-emerald-700">{formatCurrency(summary.total_credit)}</p>
        </div>
        <div className="bg-white border border-red-200 rounded-lg p-3">
          <p className="text-xs text-red-600">Total Debit</p>
          <p className="text-lg font-bold text-red-700">{formatCurrency(summary.total_debit)}</p>
        </div>
        <div className="bg-white border border-amber-200 rounded-lg p-3">
          <p className="text-xs text-amber-600">Expenses</p>
          <p className="text-lg font-bold text-amber-700">{formatCurrency(summary.total_expenses)}</p>
        </div>
        <div className={`border rounded-lg p-3 ${(summary.current_balance || 0) >= 0 ? 'bg-indigo-50 border-indigo-200' : 'bg-red-50 border-red-200'}`}>
          <p className="text-xs text-indigo-600">Balance</p>
          <p className="text-xl font-bold text-indigo-800">{formatCurrency(summary.current_balance)}</p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-xl p-3">
        <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
        <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
        <Button size="sm" className="h-9" onClick={() => { setPagination(p => ({ ...p, page: 1 })); load(); }} data-testid="apply-filter-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>

      {focus && <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm text-amber-900" data-testid="ledger-focus-banner">
        <span>Highlighted: the entry opened from the report{focusDate ? ` (${formatDate(focusDate)})` : ''}.</span>
        {(filters.date_from || filters.date_to) && <button type="button" onClick={() => { setPagination(p => ({ ...p, page: 1 })); setFilters({ date_from: '', date_to: '' }); }} className="font-semibold text-amber-800 underline hover:text-amber-950" data-testid="ledger-focus-show-all">Show all dates</button>}
      </div>}

      {/* Ledger Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm" data-testid="ledger-table">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50">
                <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Date</th>
                <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Entry #</th>
                <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Narration</th>
                <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Type</th>
                <th className="text-right py-3 px-3 text-xs font-semibold text-emerald-600">CREDIT (+)</th>
                <th className="text-right py-3 px-3 text-xs font-semibold text-red-600">DEBIT (-)</th>
                <th className="text-right py-3 px-3 text-xs font-semibold text-slate-500">Balance</th>
              </tr>
            </thead>
            <tbody>
              {entries.length === 0 ? (
                <tr><td colSpan={7} className="py-8 text-center text-slate-400">No entries yet</td></tr>
              ) : entries.map((e, i) => (
                <tr key={e.id} data-focus={Boolean(focus && (e.expense_id === focus || e.id === focus))} className={`border-b border-slate-100 hover:bg-slate-50 ${focus && (e.expense_id === focus || e.id === focus) ? 'bg-amber-100 ring-2 ring-inset ring-amber-400' : e.is_expense ? 'bg-red-50/30' : ''}`} data-testid={`ledger-row-${i}`}>
                  <td className="py-2.5 px-3 text-slate-600 whitespace-nowrap">{formatDate(e.entry_date)}</td>
                  <td className="py-2.5 px-3 font-mono text-xs text-slate-500">{e.entry_no}</td>
                  <td className="py-2.5 px-3 text-slate-700 max-w-[280px] truncate">
                    {sourceLink(e) ? <button type="button" onClick={() => navigate(sourceLink(e))} className="text-teal-700 underline hover:text-teal-900" data-testid={`ledger-source-link-${i}`}>{e.narration}</button> : e.narration}
                    {e.is_expense && <span className="ml-1.5 inline-flex px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-700">EXPENSE</span>}
                  </td>
                  <td className="py-2.5 px-3">
                    <span className={`text-xs font-medium px-2 py-0.5 rounded-full whitespace-nowrap ${TYPE_STYLES[e.sub_type] || 'bg-slate-100 text-slate-600'}`} data-testid={`ledger-type-${i}`}>
                      {typeLabel(e.sub_type)}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right font-semibold text-emerald-700">{e.entry_type === 'CREDIT' ? formatCurrency(e.amount) : ''}</td>
                  <td className="py-2.5 px-3 text-right font-semibold text-red-700">{e.entry_type === 'DEBIT' ? formatCurrency(e.amount) : ''}</td>
                  <td className={`py-2.5 px-3 text-right font-bold ${(e.running_balance || 0) >= 0 ? 'text-slate-900' : 'text-red-600'}`}>{formatCurrency(e.running_balance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {pagination.pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200">
            <span className="text-sm text-slate-500">Page {pagination.page} of {pagination.pages}</span>
            <div className="flex gap-2">
              <Button size="sm" variant="outline" disabled={pagination.page <= 1} onClick={() => setPagination(p => ({ ...p, page: p.page - 1 }))}><ChevronLeft className="w-4 h-4" /></Button>
              <Button size="sm" variant="outline" disabled={pagination.page >= pagination.pages} onClick={() => setPagination(p => ({ ...p, page: p.page + 1 }))}><ChevronRight className="w-4 h-4" /></Button>
            </div>
          </div>
        )}
      </div>

      {/* Wallet Transfer Modal — ReportModal wrapper only, form unchanged */}
      <ReportModal
        open={showTransfer}
        onClose={() => setShowTransfer(false)}
        title="Wallet Transfer"
        subtitle="NOT a company expense — cash moves between wallets"
        palette={PALETTE[1]}
        size="sm"
        testId="transfer-modal"
      >
            <form onSubmit={handleTransfer} className="space-y-4">
              <div>
                <label className="text-xs text-slate-500 block mb-1">To Wallet *</label>
                <Select value={transferForm.to_wallet_id} onValueChange={v => setTransferForm(f => ({ ...f, to_wallet_id: v }))}>
                  <SelectTrigger data-testid="transfer-to-wallet"><SelectValue placeholder="Select destination..." /></SelectTrigger>
                  <SelectContent>
                    {otherWallets.map(w => <SelectItem key={w.id} value={w.id}>{w.name} ({w.wallet_type})</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Amount *</label><Input type="number" value={transferForm.amount} onChange={e => setTransferForm(f => ({ ...f, amount: e.target.value }))} data-testid="transfer-amount" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Date *</label><Input type="date" value={transferForm.entry_date} onChange={e => setTransferForm(f => ({ ...f, entry_date: e.target.value }))} data-testid="transfer-date" /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Note</label><Input value={transferForm.narration} onChange={e => setTransferForm(f => ({ ...f, narration: e.target.value }))} placeholder="Optional note..." data-testid="transfer-note" /></div>
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setShowTransfer(false)}>Cancel</Button>
                <Button type="submit" className="bg-indigo-600 hover:bg-indigo-700" data-testid="submit-transfer-btn">Transfer</Button>
              </div>
            </form>
      </ReportModal>

      {/* Record Expense Modal — ReportModal wrapper only, form unchanged */}
      <ReportModal
        open={showExpense}
        onClose={() => setShowExpense(false)}
        title="Record Expense"
        subtitle="This IS a company expense — counts in profit reports"
        palette={PALETTE[4]}
        size="md"
        testId="expense-modal"
      >
            <form onSubmit={handleExpense} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Amount *</label><Input type="number" value={expenseForm.amount} onChange={e => setExpenseForm(f => ({ ...f, amount: e.target.value }))} data-testid="expense-amount" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Date *</label><Input type="date" value={expenseForm.entry_date} onChange={e => setExpenseForm(f => ({ ...f, entry_date: e.target.value }))} data-testid="expense-date" /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Paid To *</label><Input value={expenseForm.paid_to_name} onChange={e => setExpenseForm(f => ({ ...f, paid_to_name: e.target.value }))} placeholder="Name of person/shop..." data-testid="expense-paid-to" /></div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Category *</label>
                  <Select value={expenseForm.category} onValueChange={v => setExpenseForm(f => ({ ...f, category: v }))}>
                    <SelectTrigger data-testid="expense-category"><SelectValue placeholder="Select..." /></SelectTrigger>
                    <SelectContent>{EXPENSE_CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}</SelectContent>
                  </Select>
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Allocate to Site *</label>
                  <Select value={expenseForm.site_id} onValueChange={v => setExpenseForm(f => ({ ...f, site_id: v }))}>
                    <SelectTrigger data-testid="expense-site"><SelectValue placeholder="Select site..." /></SelectTrigger>
                    <SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
                  </Select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Linked Party</label>
                  <ServerSelect
                    endpoint="/api/masters/smart/parties"
                    responseKey="parties"
                    subtitleKey="party_type"
                    value={expenseForm.linked_party_id}
                    onValueChange={v => setExpenseForm(f => ({ ...f, linked_party_id: v, linked_party_type: '' }))}
                    placeholder="Optional..."
                    testId="expense-party"
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Payment Mode</label>
                  <Select value={expenseForm.payment_mode} onValueChange={v => setExpenseForm(f => ({ ...f, payment_mode: v }))}>
                    <SelectTrigger data-testid="expense-mode"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="cash">Cash</SelectItem>
                      <SelectItem value="upi">UPI</SelectItem>
                      <SelectItem value="bank">Bank Transfer</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Purpose / Remarks</label><Input value={expenseForm.remarks} onChange={e => setExpenseForm(f => ({ ...f, remarks: e.target.value }))} placeholder="Details..." data-testid="expense-remarks" /></div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Bill Ref</label><Input value={expenseForm.bill_ref} onChange={e => setExpenseForm(f => ({ ...f, bill_ref: e.target.value }))} placeholder="Optional" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Challan Ref</label><Input value={expenseForm.challan_ref} onChange={e => setExpenseForm(f => ({ ...f, challan_ref: e.target.value }))} placeholder="Optional" /></div>
              </div>
              <PreSubmitAttachments files={expensePhotos} setFiles={setExpensePhotos} siteId={expenseForm.site_id} />
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setShowExpense(false)}>Cancel</Button>
                <Button type="submit" className="bg-red-600 hover:bg-red-700" data-testid="submit-expense-btn">Record Expense</Button>
              </div>
            </form>
      </ReportModal>
    </div>
      </div>
  );
};

export default RoznamchaLedgerPage;
