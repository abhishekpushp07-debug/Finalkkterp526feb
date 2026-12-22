import React, { useState, useEffect, useCallback } from 'react';
import { Link, useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatDate } from '../services/api';
import { formatLedgerMoney as formatCurrency } from '../components/ledger/ledgerFormat';
import { ArrowLeft, Loader2, Send, DollarSign, ChevronLeft, ChevronRight, Filter, Wallet, Lock } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { WalletExpenseForm, walletExpenseDraftKey } from '../components/wallet/WalletExpenseForm';
import { entryDraft } from '../components/masters/ItemIdentity';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { ReportModal } from '../components/ReportModal.jsx';
import { PALETTE } from '../components/Theme.jsx';
import { useAuth } from '../context/AuthContext';
import { ReverseKharchDialog, ReverseButton } from '../components/wallet/ReverseKharchDialog';
import { WalletSpendEditDialog } from '../components/wallet/WalletSpendEditDialog';
import { AdjustmentEditDialog } from '../components/wallet/AdjustmentEditDialog';
import { PayeeNarration } from '../components/wallet/PayeeNarration';
import { ExportButtons, exportLedger } from '../components/wallet/ledgerExport';
import { ScopedControl } from '../components/access/ScopedControl';
import { todayIST } from '../utils/istDate';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';
import { TransferPhotos, saveTransferPhotos } from '../components/wallet/TransferPhotos';
import { LedgerPhotos } from '../components/wallet/LedgerPhotos';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const TYPE_LABELS = { CASH_PAYMENT: 'Cash payment', CASH_PAYMENT_REVERSAL: 'Cash payment cancelled', WALLET_TRANSFER: 'Transfer out', P2_COLLECTION: 'P2 cash collection', EXPENSE_REVERSAL: 'Expense reversed', PC_PAYMENT: 'PC', PC_PAYMENT_REVERSAL: 'PC reversed' };
const TYPE_STYLES = { EXPENSE: 'bg-red-100 text-red-700', ADJUSTMENT: 'bg-amber-100 text-amber-700', CASH_PAYMENT: 'bg-orange-100 text-orange-800',
  CASH_PAYMENT_REVERSAL: 'bg-teal-100 text-teal-800', PC_PAYMENT: 'bg-stone-200 text-stone-800', PC_PAYMENT_REVERSAL: 'bg-teal-100 text-teal-800' };
const typeLabel = t => TYPE_LABELS[t] || (t || '').replace(/_/g, ' ').toLowerCase().replace(/^\w/, c => c.toUpperCase());
const sourceLink = e => e.source_payment_id ? `/payments/${e.source_payment_id}` : e.source_expense_id ? `/expenses/${e.source_expense_id}` : null;

const RoznamchaLedgerPage = () => {
  const { walletId } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { sites } = useSite();
  const { hasPermission, user } = useAuth();
  const canReverse = hasPermission('finance.roznamcha.edit');
  const [spendEditing, setSpendEditing] = useState(null);
  const [adjEditing, setAdjEditing] = useState(null);
  const [reversing, setReversing] = useState(null);
  const [wallet, setWallet] = useState(null);
  const [entries, setEntries] = useState([]);
  const [summary, setSummary] = useState({});
  const [balanceHidden, setBalanceHidden] = useState(false);
  const [loading, setLoading] = useState(true);
  const [pagination, setPagination] = useState({ page: 1, total: 0, pages: 0 });
  // ?entry=<roznamcha expense id>&date=<day> (from a report) shows that day and highlights the entry.
  const focus = searchParams.get('entry'), focusDate = searchParams.get('date') || '';
  const [filters, setFilters] = useState({ date_from: focusDate, date_to: focusDate });
  const [wallets, setWallets] = useState([]);
  const [newest, toggleNewest] = useRecentFirst('roznamcha_ledger');

  // Modal state
  const [showTransfer, setShowTransfer] = useState(false);
  const [photos, setPhotos] = useState([]);
  // Back from "Category jodo" in Parties Master: the half-filled expense opens again.
  const [showExpense, setShowExpense] = useState(() => Boolean(entryDraft(walletExpenseDraftKey(walletId))));
  const [transferForm, setTransferForm] = useState({ to_wallet_id: '', amount: '', entry_date: todayIST(), narration: '' });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: 50, ...(newest ? { newest_first: true } : {}) };
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const res = await api.get(`/api/roznamcha/ledger/${walletId}`, { params });
      setWallet(res.data.wallet);
      setEntries(res.data.entries || []);
      setSummary(res.data.summary || {});
      setBalanceHidden(Boolean(res.data.balance_hidden));
      setPagination(p => ({ ...p, total: res.data.total, pages: res.data.pages }));
    } catch (err) { toast.error(err.response?.status === 403 ? (err.response?.data?.detail || 'Yeh wallet aapko diya nahi gaya hai') : 'Failed to load ledger'); navigate('/roznamcha/wallets'); }
    finally { setLoading(false); }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [walletId, pagination.page, filters, newest]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (focus && entries.length) document.querySelector('[data-focus="true"]')?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [entries, focus]);

  useEffect(() => {
    api.get('/api/roznamcha/wallets').then(r => setWallets(r.data.wallets || [])).catch(() => {});
  }, []);

  useEffect(() => {
    const action = searchParams.get('action');
    if (action === 'transfer') setShowTransfer(true);
    else if (action === 'expense') setShowExpense(true);
  }, [searchParams]);

  const handleTransfer = async (e) => {
    e.preventDefault();
    if (!transferForm.to_wallet_id || !transferForm.amount) { toast.error('Fill required fields'); return; }
    try {
      const res = await api.post('/api/roznamcha/transfer', { from_wallet_id: walletId, to_wallet_id: transferForm.to_wallet_id, amount: parseFloat(transferForm.amount), entry_date: transferForm.entry_date, narration: transferForm.narration });
      toast.success(res.data.message);
      setShowTransfer(false); setPhotos([]);
      setTransferForm({ to_wallet_id: '', amount: '', entry_date: todayIST(), narration: '' });
      const sent = await saveTransferPhotos(res.data.entry_ids, photos);
      if (sent?.failed) toast.warning(`${sent.success} photo save hui, ${sent.failed} nahi — Edit se dobara jodiye`);
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Transfer failed'); }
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
        {wallet?.active === false ? <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900" data-testid="ledger-disabled-note">
          Disabled wallet: not in total, no new entries. Enable it in Wallet Setup first.</p> : <div className="flex gap-2">
          <Button onClick={() => setShowTransfer(true)} variant="outline" className="border-indigo-300 text-indigo-700 hover:bg-indigo-50" data-testid="transfer-btn">
            <Send className="w-4 h-4 mr-1.5" />Transfer
          </Button>
          <Button onClick={() => setShowExpense(true)} className="bg-red-600 hover:bg-red-700" data-testid="expense-btn">
            <DollarSign className="w-4 h-4 mr-1.5" />Wallet Spend
          </Button>
        </div>}
      </div>

      {/* Summary Tiles */}
      {balanceHidden && <p className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600" data-testid="ledger-balance-hidden">
        <Lock className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />Is wallet ka balance aapko nahi dikhta. Aap is se Transfer aur Wallet Spend kar sakte hain; neeche sirf aapki apni entries hain.
      </p>}
      {!balanceHidden && <div className="grid grid-cols-2 sm:grid-cols-5 gap-3" data-testid="ledger-summary">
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
      </div>}

      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-xl p-3">
        <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
        <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
        <Button size="sm" className="h-9" onClick={() => { setPagination(p => ({ ...p, page: 1 })); load(); }} data-testid="apply-filter-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
        <div className="ml-auto flex flex-wrap items-center gap-2"><ExportButtons onExport={f => exportLedger(f, walletId, filters).catch(() => toast.error('Download nahi hua, dobara try kijiye'))} disabled={!wallet} testId="ledger-export" /><RecentFirstButton on={newest} onToggle={() => { setPagination(p => ({ ...p, page: 1 })); toggleNewest(); }} testId="roznamcha-ledger-recent-first" /></div>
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
                {!balanceHidden && <th className="text-right py-3 px-3 text-xs font-semibold text-slate-500">Balance</th>}
              </tr>
            </thead>
            <tbody>
              {entries.length === 0 ? (
                <tr><td colSpan={7} className="py-8 text-center text-slate-400">No entries yet</td></tr>
              ) : entries.map((e, i) => (
                <tr key={e.id} data-focus={Boolean(focus && (e.expense_id === focus || e.id === focus))} className={`border-b border-slate-100 hover:bg-slate-50 ${focus && (e.expense_id === focus || e.id === focus) ? 'bg-amber-100 ring-2 ring-inset ring-amber-400' : e.is_expense ? 'bg-red-50/30' : ''}`} data-testid={`ledger-row-${i}`}>
                  <td className="py-2.5 px-3 text-slate-600 whitespace-nowrap">{formatDate(e.entry_date)}</td>
                  <td className="py-2.5 px-3 font-mono text-xs text-slate-500 whitespace-nowrap">{e.entry_no}<LedgerPhotos photos={e.photos} entryNo={e.entry_no} testId={`ledger-photos-${i}`} /></td>
                  <td className="py-2.5 px-3 text-slate-700 max-w-[280px]">
                    <PayeeNarration payee={e.payee} narration={e.remarks || e.narration} onOpen={sourceLink(e) && (() => navigate(sourceLink(e)))} openTestId={`ledger-source-link-${i}`} testId={`ledger-line-${i}`}>
                      {e.is_expense && e.entry_type === 'DEBIT' && <span className="ml-1.5 inline-flex px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-700">EXPENSE</span>}</PayeeNarration>
                  </td>
                  <td className="py-2.5 px-3">
                    <span className={`text-xs font-medium px-2 py-0.5 rounded-full whitespace-nowrap ${TYPE_STYLES[e.sub_type] || 'bg-slate-100 text-slate-600'}`} data-testid={`ledger-type-${i}`}>
                      {typeLabel(e.sub_type)}
                    </span>
                    {e.source_rejected && <span className="ml-1.5 inline-flex px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-700" data-testid={`ledger-rejected-${i}`}>Rejected: cash wapas</span>}
                    {e.is_expense && e.entry_type === 'DEBIT' && e.expense_id && e.reversed && <span className="ml-1.5 text-[10px] font-bold text-red-700" data-testid={`ledger-reversed-${i}`}>REVERSED</span>}
                    {canReverse && e.is_expense && e.entry_type === 'DEBIT' && e.expense_id && !e.reversed && !e.source_rejected && (
                      <span className="ml-1.5 inline-block align-middle"><ReverseButton compact testId={`ledger-reverse-${i}`}
                        onClick={() => setReversing({ id: e.expense_id, entry_no: e.entry_no, amount: e.amount, expense_date: e.entry_date, paid_to: e.narration, category: 'Wallet Spend', wallet_name: wallet?.name })} /></span>
                    )}
                    {canReverse && e.is_expense && e.entry_type === 'DEBIT' && e.expense_id && !e.reversed && <ScopedControl policy={{ permission: 'finance.roznamcha.edit' }} type="button"
                      onClick={() => setSpendEditing(e)} className="ml-1.5 text-[11px] font-semibold text-teal-700 underline" data-testid={`ledger-edit-spend-${i}`}>Edit</ScopedControl>}
                    {canReverse && user?.is_admin && e.sub_type === 'ADJUSTMENT' && !e.source_module && <ScopedControl policy={{ permission: 'finance.roznamcha.edit' }} type="button"
                      onClick={() => setAdjEditing(e)} className="ml-1.5 text-[11px] font-semibold text-teal-700 underline" data-testid={`ledger-edit-adjustment-${i}`}>Edit</ScopedControl>}
                    {canReverse && e.transfer_id && !e.source_module && <Link to={`/roznamcha/transfer?edit=${e.transfer_id}`} className="ml-1.5 text-[11px] font-semibold text-indigo-700 underline" data-testid={`ledger-edit-transfer-${i}`}>Edit</Link>}
                  </td>
                  <td className={`py-2.5 px-3 text-right font-semibold text-emerald-700 ${e.source_rejected ? 'line-through opacity-50' : ''}`}>{e.entry_type === 'CREDIT' ? formatCurrency(e.amount) : ''}</td>
                  <td className={`py-2.5 px-3 text-right font-semibold text-red-700 ${e.source_rejected ? 'line-through opacity-50' : ''}`}>{e.entry_type === 'DEBIT' ? formatCurrency(e.amount) : ''}</td>
                  {!balanceHidden && <td className={`py-2.5 px-3 text-right font-bold ${(e.running_balance || 0) >= 0 ? 'text-slate-900' : 'text-red-600'}`}>{formatCurrency(e.running_balance)}</td>}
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
                <div><label className="text-xs text-slate-500 block mb-1">Date *</label><Input type="date" entry value={transferForm.entry_date} onChange={e => setTransferForm(f => ({ ...f, entry_date: e.target.value }))} data-testid="transfer-date" /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Note</label><Input value={transferForm.narration} onChange={e => setTransferForm(f => ({ ...f, narration: e.target.value }))} placeholder="Optional note..." data-testid="transfer-note" /></div>
              <TransferPhotos files={photos} setFiles={setPhotos} />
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
        title="Wallet Spend"
        subtitle="Individual = party ka Payment · Category = company ka kharch"
        palette={PALETTE[4]}
        size="md"
        testId="expense-modal"
      >
            <WalletExpenseForm walletId={walletId} sites={sites} onCancel={() => setShowExpense(false)} onSaved={() => { setShowExpense(false); load(); }} />
      </ReportModal>
      {adjEditing && <AdjustmentEditDialog entry={adjEditing} onClose={() => setAdjEditing(null)} onDone={() => { setAdjEditing(null); load(); }} />}
      {spendEditing && <WalletSpendEditDialog entry={spendEditing} onClose={() => setSpendEditing(null)} onDone={() => { setSpendEditing(null); load(); }} />}
      <ReverseKharchDialog kind="wallet" entry={reversing} onClose={() => setReversing(null)} onDone={() => { setReversing(null); load(); }} />
    </div>
      </div>
  );
};

export default RoznamchaLedgerPage;
