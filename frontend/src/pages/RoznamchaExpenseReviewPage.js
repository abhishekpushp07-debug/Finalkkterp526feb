import React, { useState, useEffect } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  Loader2, Filter, CheckCircle, XCircle, AlertCircle, Search,
  ChevronLeft, ChevronRight
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const CATEGORIES = [
  "Supplier Payment", "Labour Payment", "Staff Payment", "Transport",
  "Food", "Fuel", "Tools", "Daily Expense", "Repair",
  "Rent", "Equipment Hire", "Vehicle Hire", "Insurance",
  "Govt Fee", "Miscellaneous", "Other"
];

const ExpenseReviewPage = () => {
  const { sites } = useSite();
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
      await api.post(`/api/roznamcha/expenses/${id}/check?status=${status}`);
      toast.success(`Expense ${status}`);
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const filtered = expenses.filter(e =>
    !search || e.paid_to?.toLowerCase().includes(search.toLowerCase()) || e.category?.toLowerCase().includes(search.toLowerCase()) || e.site_name?.toLowerCase().includes(search.toLowerCase())
  );

  const totalAmount = filtered.reduce((s, e) => s + (e.amount || 0), 0);

  return (
    <div className="space-y-5" data-testid="expense-review-page">
      <div className="flex items-center gap-3">
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600"><AlertCircle className="w-6 h-6 text-white" /></div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Expense Review</h1>
          <p className="text-sm text-slate-500">Verify and approve roznamcha expense entries</p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-xl p-4" data-testid="review-filters">
        <div>
          <label className="text-xs text-slate-500 block mb-1">Status</label>
          <Select value={filters.checked_status || 'all'} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === 'all_status' ? '' : v }))}>
            <SelectTrigger className="w-[140px] h-9" data-testid="filter-status"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all_status">All</SelectItem>
              <SelectItem value="unchecked">Unchecked</SelectItem>
              <SelectItem value="checked">Checked</SelectItem>
              <SelectItem value="rejected">Rejected</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">Site</label>
          <Select value={filters.site_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_id: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[160px] h-9" data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">Category</label>
          <Select value={filters.category || 'all'} onValueChange={v => setFilters(f => ({ ...f, category: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[160px] h-9" data-testid="filter-category"><SelectValue placeholder="All" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Categories</SelectItem>
              {CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
        <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
        <Button size="sm" className="h-9" onClick={() => { setPagination(p => ({ ...p, page: 1 })); load(); }} data-testid="apply-filter-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
        <Input className="pl-10" placeholder="Search paid to, category, site..." value={search} onChange={e => setSearch(e.target.value)} data-testid="search-expenses" />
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
                  <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">Status</th>
                  <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.length === 0 ? (
                  <tr><td colSpan={8} className="py-8 text-center text-slate-400">No expenses found</td></tr>
                ) : filtered.map((e, i) => (
                  <tr key={e.id} className={`border-b border-slate-100 hover:bg-slate-50 ${e.checked_status === 'unchecked' ? 'bg-amber-50/30' : ''}`} data-testid={`expense-row-${i}`}>
                    <td className="py-2.5 px-3 text-slate-600 whitespace-nowrap">{formatDate(e.expense_date)}</td>
                    <td className="py-2.5 px-3 text-slate-700 font-medium">{e.wallet_name}</td>
                    <td className="py-2.5 px-3 text-slate-600">{e.site_name}</td>
                    <td className="py-2.5 px-3 text-slate-700">{e.paid_to}</td>
                    <td className="py-2.5 px-3"><span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">{e.category}</span></td>
                    <td className="py-2.5 px-3 text-right font-semibold text-slate-900">{formatCurrency(e.amount)}</td>
                    <td className="py-2.5 px-3 text-center">
                      {e.checked_status === 'checked' && <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">Checked</span>}
                      {e.checked_status === 'unchecked' && <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-700">Unchecked</span>}
                      {e.checked_status === 'rejected' && <span className="text-xs px-2 py-0.5 rounded-full bg-red-100 text-red-700">Rejected</span>}
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      {e.checked_status === 'unchecked' && (
                        <div className="flex justify-center gap-1">
                          <Button size="sm" variant="ghost" onClick={() => checkExpense(e.id, 'checked')} className="text-emerald-600 hover:text-emerald-700 h-7 px-2" data-testid={`check-${i}`}><CheckCircle className="w-4 h-4" /></Button>
                          <Button size="sm" variant="ghost" onClick={() => checkExpense(e.id, 'rejected')} className="text-red-600 hover:text-red-700 h-7 px-2" data-testid={`reject-${i}`}><XCircle className="w-4 h-4" /></Button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filtered.length > 0 && (
            <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex justify-between">
              <span className="text-sm text-slate-600">{filtered.length} expenses</span>
              <span className="text-sm font-bold text-slate-700">Total: {formatCurrency(totalAmount)}</span>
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
    </div>
  );
};

export default ExpenseReviewPage;
