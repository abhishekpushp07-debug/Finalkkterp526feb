import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  Loader2, Filter, CheckCircle, XCircle, AlertCircle, Search,
  ChevronLeft, ChevronRight
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { RejectedBadges } from '../components/RejectedBadge';
import { useAuth } from '../context/AuthContext';
import { useWalletKharchCategories } from '../components/wallet/KharchCategoryPicker';
import { ReverseKharchDialog, ReverseButton } from '../components/wallet/ReverseKharchDialog';
import { isMyEntry, MAKER_NOTE, FIRST_NOTE, isFirstChecker, firstOpinionText } from '../services/makerChecker';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const ExpenseReviewPage = () => {
  const { sites } = useSite();
  const { user, hasPermission } = useAuth();
  const { categories: kharchCategories } = useWalletKharchCategories();
  const [reversing, setReversing] = useState(null);
  const canReverse = hasPermission('finance.roznamcha.edit');
  const [expenses, setExpenses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [pagination, setPagination] = useState({ page: 1, total: 0, pages: 0 });
  const [filters, setFilters] = useState({ site_id: '', category: '', checked_status: 'unchecked', date_from: '', date_to: '' });

  const load = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: 30 };
      if (filters.site_id) params.site_id = filters.site_id;
      if (filters.category) params.category = filters.category;
      if (filters.checked_status) params.checked_status = filters.checked_status;
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const res = await api.get('/api/roznamcha/expenses', { params });
      setExpenses(res.data.expenses || []);
      setPagination(p => ({ ...p, total: res.data.total, pages: res.data.pages }));
    } catch { toast.error('Failed to load expenses'); }
    finally { setLoading(false); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [pagination.page]);

  const checkExpense = async (id, status) => {
    try {
      const res = await api.post(`/api/roznamcha/expenses/${id}/check?status=${status}`);
      toast.success(res.data?.message || `Expense ${status}`);
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const filtered = expenses.filter(e =>
    !search || e.paid_to?.toLowerCase().includes(search.toLowerCase()) || e.category?.toLowerCase().includes(search.toLowerCase()) || e.site_name?.toLowerCase().includes(search.toLowerCase())
  );

  const totalAmount = filtered.reduce((s, e) => s + (e.checked_status === 'rejected' ? 0 : (e.amount || 0)), 0);   // a Rejected spend counts in no total

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#ccfbf1 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="expense-review-page">
      <div className="flex items-center gap-3">
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600"><AlertCircle className="w-6 h-6 text-white" /></div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Expense Review<RejectedBadges modules={['roznamcha_expenses']} /></h1>
          <p className="text-sm text-slate-500">Verify and approve roznamcha expense entries</p>
        </div>
      </div>

      {/* Filters */}
      <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 16, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '3px solid rgba(100,116,139,0.1)', boxShadow: '0 2px 4px rgba(100,116,139,0.06)', padding: '14px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }} data-testid="review-filters">
        <div>
          <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Status</label>
          <Select value={filters.checked_status || 'all_status'} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === 'all_status' ? '' : v }))}>
            <SelectTrigger className="w-[140px] h-9" data-testid="filter-status"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all_status">All</SelectItem>
              <SelectItem value="unchecked">Unchecked</SelectItem>
              <SelectItem value="flagged">2nd Opinion</SelectItem>
              <SelectItem value="checked">Checked</SelectItem>
              <SelectItem value="rejected">Rejected</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div style={{ minWidth: 160 }}>
          <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Site</label>
          <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={filters.site_id ? [filters.site_id] : []} onChange={v => setFilters(f => ({ ...f, site_id: v.length === 1 ? v[0] : '' }))} placeholder="All Sites" allLabel="All Sites" data-testid="filter-site" />
        </div>
        <div style={{ minWidth: 160 }}>
          <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Category</label>
          <MultiSelectDropdown options={kharchCategories.map(c => ({ value: c.name, label: c.name }))} selected={filters.category ? [filters.category] : []} onChange={v => setFilters(f => ({ ...f, category: v.length === 1 ? v[0] : '' }))} placeholder="All Categories" allLabel="All" data-testid="filter-category" />
        </div>
        <div>
          <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>From</label>
          <input type="date" style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} />
        </div>
        <div>
          <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>To</label>
          <input type="date" style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} />
        </div>
        <button style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)', marginTop: 20 }} onClick={() => { setPagination(p => ({ ...p, page: 1 })); load(); }} data-testid="apply-filter-btn"><Filter style={{ width: 13, height: 13 }} />Apply</button>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
        <Input className="pl-10" placeholder="Naam, category, site dhoondhiye..." value={search} onChange={e => setSearch(e.target.value)} data-testid="search-expenses" />
      </div>

      {/* Table */}
      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-amber-500" /></div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="expenses-table">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Date</th>
                  <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Wallet</th>
                  <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Site</th>
                  <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Paid To</th>
                  <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Category</th>
                  <th className="text-right py-3 px-3 text-xs font-semibold text-slate-500">Amount</th>
                  <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">Photos</th>
                  <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">Status</th>
                  <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.length === 0 ? (
                  <tr><td colSpan={9} className="py-8 text-center text-slate-400">No expenses found</td></tr>
                ) : filtered.map((e, i) => (
                  <tr key={e.id} className={`border-b border-slate-100 hover:bg-slate-50 ${e.checked_status === 'unchecked' ? 'bg-amber-50/30' : ''}`} data-testid={`expense-row-${i}`}>
                    <td className="py-2.5 px-3 text-slate-600 whitespace-nowrap">{formatDate(e.expense_date)}</td>
                    <td className="py-2.5 px-3 text-slate-700 font-medium">{e.wallet_name}</td>
                    <td className="py-2.5 px-3 text-slate-600">{e.site_name}</td>
                    <td className="py-2.5 px-3 text-slate-700">
                      {e.paid_to}
                      {e.party_id && <span className="ml-1.5 inline-flex rounded px-1.5 py-0.5 text-[10px] font-bold bg-indigo-100 text-indigo-700" data-testid={`individual-chip-${i}`}>INDIVIDUAL</span>}
                      {e.wallet_payment_id && e.amount > 0 && <Link to={`/payments/${e.wallet_payment_id}`} className="tap-32 ml-1.5 text-[11px] font-semibold text-teal-700 underline" data-testid={`payment-link-${i}`}>Payment</Link>}
                      {e.reverses_expense_id && <span className="ml-1.5 inline-flex rounded px-1.5 py-0.5 text-[10px] font-bold bg-teal-100 text-teal-800">REVERSE</span>}
                      {e.reversal_id && <span className="ml-1.5 inline-flex rounded px-1.5 py-0.5 text-[10px] font-bold bg-red-100 text-red-700" data-testid={`reversed-chip-${i}`}>REVERSED</span>}
                    </td>
                    <td className="py-2.5 px-3"><span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">{e.category}</span></td>
                    <td className="py-2.5 px-3 text-right font-semibold text-slate-900 whitespace-nowrap">{formatCurrency(e.amount)}</td>
                    <td className="py-2.5 px-3 text-center"><AttachmentHeartBadge entityType="roznamcha_expense" entityId={e.id} count={(e.attachments || []).length} /></td>
                    <td className="py-2.5 px-3 text-center">
                      {e.checked_status === 'checked' && <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">Checked</span>}
                      {e.checked_status === 'unchecked' && <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-700">Unchecked</span>}
                      {e.checked_status === 'rejected' && <span className="text-xs px-2 py-0.5 rounded-full bg-red-100 text-red-700" title="Kisi total mein nahi; paisa wallet mein wapas" data-testid={`rejected-chip-${i}`}>Rejected · paisa wapas</span>}
                      {e.checked_status === 'flagged' && <span className="inline-flex flex-col items-center gap-0.5" data-testid={`second-opinion-${i}`}>
                        <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">2nd Opinion</span>
                        <span className="text-[10px] font-semibold text-amber-700" data-testid={`first-opinion-${i}`}>1st: {firstOpinionText(e)}</span>
                      </span>}
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      <div className="flex flex-wrap items-center justify-center gap-1">
                      {e.checked_status === 'unchecked' && isMyEntry(e, user) && <span className="text-[10px] font-semibold text-slate-500" data-testid={`maker-note-${i}`}>{MAKER_NOTE}</span>}
                      {e.checked_status === 'flagged' && !isMyEntry(e, user) && isFirstChecker(e, user) && <span className="text-[10px] font-semibold text-amber-700" data-testid={`first-note-${i}`}>{FIRST_NOTE}</span>}
                      {e.checked_status === 'flagged' && isMyEntry(e, user) && <span className="text-[10px] font-semibold text-slate-500" data-testid={`maker-note-${i}`}>{MAKER_NOTE}</span>}
                      {(e.checked_status === 'unchecked' || (e.checked_status === 'flagged' && !isFirstChecker(e, user))) && !isMyEntry(e, user) && (
                        <div className="flex justify-center gap-1">
                          <Button size="sm" variant="ghost" onClick={() => checkExpense(e.id, 'checked')} className="text-emerald-600 hover:text-emerald-700 h-7 px-2" data-testid={`check-${i}`}><CheckCircle className="w-4 h-4" /></Button>
                          <Button size="sm" variant="ghost" onClick={() => checkExpense(e.id, 'rejected')} className="text-red-600 hover:text-red-700 h-7 px-2" data-testid={`reject-${i}`}><XCircle className="w-4 h-4" /></Button>
                        </div>
                      )}
                      {canReverse && e.amount > 0 && !e.reversal_id && !e.reverses_expense_id && e.checked_status !== 'rejected' && <ReverseButton compact onClick={() => setReversing(e)} testId={`reverse-${i}`} />}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filtered.length > 0 && (
            <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex justify-between">
              <span className="text-sm text-slate-600">{filtered.length} expenses</span>
              <span className="text-sm font-bold text-slate-700" data-testid="expenses-total">Total: {formatCurrency(totalAmount)}{filtered.some(e => e.checked_status === 'rejected') ? ' (Rejected ke bina)' : ''}</span>
            </div>
          )}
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
      )}
      <ReverseKharchDialog kind="wallet" entry={reversing} onClose={() => setReversing(null)} onDone={() => { setReversing(null); load(); }} />
    </div>
    </div>
  );
};

export default ExpenseReviewPage;
