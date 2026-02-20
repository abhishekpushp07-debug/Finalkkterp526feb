import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { expenseAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Filter, Wallet, Eye, Edit, ChevronLeft, ChevronRight, Download, Calendar } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';

const EXPENSE_CATEGORIES = ['Fuel & Transport','Site Consumables','Office Supplies','Repairs & Maintenance','Food & Refreshments','Utilities','Travel','Miscellaneous','Labour Charges','Equipment Hire','Safety Equipment'];
const CAT_OPTS = EXPENSE_CATEGORIES.map(c => ({ value: c, label: c }));

const today = () => new Date().toISOString().slice(0, 10);
const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };
const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ from_date: fyStart(), to_date: today() }) },
  { label: 'This Month', get: () => ({ from_date: monthStart(), to_date: today() }) },
  { label: 'All Time',   get: () => ({ from_date: '', to_date: '' }) },
];

const ExpensesPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [expenses, setExpenses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useState({
    site_ids: [],
    categories: [],
    checked_status: '',
    from_date: '',
    to_date: '',
  });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadExpenses(); }, [filters, pagination.page]);

  const loadExpenses = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit };
      if (filters.site_ids?.length)       params.site_id  = filters.site_ids.join(',');
      if (filters.categories.length === 1) params.category = filters.categories[0];
      if (filters.checked_status)         params.checked_status = filters.checked_status;
      if (filters.from_date)              params.from_date = filters.from_date;
      if (filters.to_date)               params.to_date   = filters.to_date;
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const response = await expenseAPI.getExpenses(params);
      setExpenses(response.data.expenses || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load expenses'); }
    finally { setLoading(false); }
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], categories: [], checked_status: '', from_date: '', to_date: '' });
    setPagination(p => ({ ...p, page: 1 }));
  };

  const activeFilterCount = [
    filters.site_ids.length > 0,
    filters.categories.length > 0,
    !!filters.checked_status,
    !!(filters.from_date || filters.to_date),
  ].filter(Boolean).length;

  const handleCSV = () => {
    if (!expenses.length) return;
    const rows = [['Expense No','Date','Category','Site','Description','Mode','Amount','Status']];
    expenses.forEach(e => rows.push([e.expense_no, e.expense_date, e.category, e.site_name, e.description, e.is_cash?'Cash':'Bank', e.amount, e.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v||''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `expenses_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'expense_no', label: 'Expense No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.expense_no}</span> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <span className="font-semibold text-slate-900">{formatCurrency(r.amount)}</span> },
    { key: 'expense_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.expense_date)}</span> },
    { key: 'category', label: 'Category', priority: 2, render: r => <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-700">{r.category}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs">{r.site_name || '-'}</span> },
    { key: 'description', label: 'Description', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.description}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex gap-1">
        <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/expenses/${r.id}`); }}><Eye className="w-4 h-4" /></Button>
        {hasPermission('expense_create') && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/expenses/${r.id}/edit`); }} data-testid={`edit-expense-${r.id}`}><Edit className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="space-y-4 sm:space-y-6 animate-slide-in" data-testid="expenses-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-800" data-testid="expenses-title">Daily Kharch</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">Manage office and site expenses</p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={handleCSV} disabled={!expenses.length} data-testid="export-csv-btn"><Download className="w-4 h-4 mr-1" />CSV</Button>
          {hasPermission('expense_create') && <Button onClick={() => navigate('/expenses/new')} className="btn-glossy-accent" data-testid="new-expense-btn"><Plus className="w-4 h-4 mr-1" />New Expense</Button>}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 sm:gap-4 bg-white border border-slate-200 rounded-xl p-3 sm:p-4">
        <MultiSelectDropdown
          options={sites.map(s => ({ value: s.id, label: s.name }))}
          selected={filters.site_ids}
          onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
          placeholder="All Sites"
          allLabel="All Sites"
          data-testid="filter-site"
        />
        <Select value={filters.category || "all"} onValueChange={v => setFilters(f => ({ ...f, category: v === "all" ? "" : v }))}><SelectTrigger className="h-9" data-testid="filter-category"><SelectValue placeholder="All Categories" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem>{EXPENSE_CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}</SelectContent></Select>
        <Select value={filters.checked_status || "all"} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === "all" ? "" : v }))}><SelectTrigger className="h-9" data-testid="filter-checked"><SelectValue placeholder="Status" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem><SelectItem value="checked">Checked</SelectItem></SelectContent></Select>
        <div className="flex gap-1">
          <Button variant="outline" className="h-9 flex-1" onClick={loadExpenses}><Filter className="w-4 h-4 mr-1" />Apply</Button>
          <SavedFilters page="expenses" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page:1})); }} />
        </div>
      </div>

      {loading ? <SkeletonTable rows={8} cols={6} /> : (
        <ResponsiveTable columns={columns} data={expenses} testIdPrefix="expenses" emptyMessage="No expenses found"
          remarkKey="remarks"
          onRowClick={r => navigate(`/expenses/${r.id}`)}
          footer={pagination.total > 0 && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">Showing {(pagination.page-1)*pagination.limit+1}-{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
              <div className="flex items-center gap-2">
                <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => setPagination(p => ({...p, page: p.page-1}))}><ChevronLeft className="w-4 h-4" /></Button>
                <span className="text-slate-600 text-xs">Page {pagination.page}/{pagination.pages}</span>
                <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => setPagination(p => ({...p, page: p.page+1}))}><ChevronRight className="w-4 h-4" /></Button>
              </div>
            </div>
          )}
        />
      )}
    </div>
  );
};

export default ExpensesPage;
