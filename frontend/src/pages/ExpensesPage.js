import React, { useState, useEffect } from 'react';
import axios from '../services/managedAxios';
import { formatReportMoney } from '../services/reportMoney';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { expenseAPI, formatDate } from '../services/api';
import { Plus, Filter, Wallet, Eye, Edit, ChevronLeft, ChevronRight, Download, Calendar } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';
import { RejectedBadge, rejectedFromUrl } from '../components/RejectedBadge';
import { todayIST } from '../utils/istDate';
import { CheckHere } from '../components/checking/CheckHere';
import { useListState } from '../hooks/useListState';
import { ListSearchBox } from '../components/filters/ListSearchBox';

const today = () => todayIST();
const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };
const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ from_date: fyStart(), to_date: today() }) },
  { label: 'This Month', get: () => ({ from_date: monthStart(), to_date: today() }) },
  { label: 'All Time',   get: () => ({ from_date: '', to_date: '' }) },
];

const ExpensesPage = () => {
  const [kharchCategories, setKharchCategories] = useState([]);
  const CAT_OPTS = kharchCategories.map(c => ({ value: c.name, label: c.name }));
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [expenses, setExpenses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useListState('expenses', () => ({
    site_ids: [],
    categories: [],
    checked_status: '',
    from_date: '',
    to_date: '', search: '',
    ...rejectedFromUrl(),
  }));
  const [pagination, setPagination] = useListState('expenses-page', () => ({ page: 1, limit: 100, total: 0, pages: 0 }));

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadExpenses(); }, [filters, pagination.page]);
  useEffect(() => { axios.get('/api/daily-kharch/options').then(r => setKharchCategories(r.data.categories || [])).catch(() => {}); }, []);

  const loadExpenses = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit };
      if (filters.site_ids?.length)       params.site_id  = filters.site_ids.join(',');
      if (filters.categories.length === 1) params.category = filters.categories[0];
      if (filters.checked_status)         params.checked_status = filters.checked_status;
      if (filters.from_date)              params.from_date = filters.from_date;
      if (filters.to_date)               params.to_date   = filters.to_date;
      if (filters.search)                params.search    = filters.search;
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const response = await expenseAPI.getExpenses(params);
      setExpenses(response.data.expenses || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load expenses'); }
    finally { setLoading(false); }
  };

  const showRejected = (from, to) => {
    setFilters(f => ({ ...f, checked_status: 'rejected', from_date: from, to_date: to }));
    setPagination(p => ({ ...p, page: 1 }));
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], categories: [], checked_status: '', from_date: '', to_date: '', search: '' });
    setPagination(p => ({ ...p, page: 1 }));
  };

  const activeFilterCount = [
    filters.site_ids.length > 0,
    filters.categories.length > 0,
    !!filters.checked_status, !!filters.search,
    !!(filters.from_date || filters.to_date),
  ].filter(Boolean).length;

  const handleCSV = () => {
    if (!expenses.length) return;
    const rows = [['Expense No','Date','Wallet','Naam','Category','Site','Remarks','Mode','Amount','Status']];
    expenses.forEach(e => rows.push([e.expense_no, e.expense_date, e.wallet_name, e.paid_to || e.description, e.category, e.site_name, e.remarks, e.wallet_kharch ? 'Wallet' : e.is_cash ? 'Cash' : 'Bank', e.amount, e.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v||''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `expenses_${todayIST()}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'expense_no', label: 'Expense No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.expense_no}</span> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <span className="font-semibold text-slate-900">{formatReportMoney(r.amount)}</span> },
    { key: 'expense_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.expense_date)}</span> },
    { key: 'category', label: 'Category', priority: 2, render: r => <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-700">{r.category}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs">{r.site_name || '-'}</span> },
    { key: 'paid_to', label: 'Naam', priority: 2, render: r => <span className="text-slate-700 text-xs truncate max-w-[160px] block">{r.paid_to || r.description}{r.reverses_expense_id && <span className="ml-1 rounded bg-teal-100 px-1 text-[10px] font-bold text-teal-800">REVERSE</span>}{r.reversal_id && <span className="ml-1 rounded bg-red-100 px-1 text-[10px] font-bold text-red-700">REVERSED</span>}</span> },
    { key: 'wallet_name', label: 'Wallet', priority: 3, render: r => <span className="text-slate-600 text-xs">{r.wallet_name || (r.is_cash ? 'Cash' : 'Bank')}</span> },
    { key: 'checked_status', label: 'Check', priority: 1, render: r => <CheckHere module="expenses" entry={r} rows={expenses} more={pagination.page < pagination.pages && (() => setPagination(p => ({...p, page: p.page+1})))} testId={`expense-check-${r.id}`} onDone={loadExpenses} /> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex gap-1">
        <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/expenses/${r.id}`); }}><Eye className="w-4 h-4" /></Button>
        {hasPermission('expense_create') && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/expenses/${r.id}/edit`); }} data-testid={`edit-expense-${r.id}`}><Edit className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="expenses-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <div style={{ background: 'linear-gradient(145deg,#fefce8,#fef9c3)', borderRadius: 16, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '3px solid rgba(202,138,4,0.2)', boxShadow: '0 2px 4px rgba(202,138,4,0.08),0 8px 20px rgba(202,138,4,0.10)', padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#ca8a04,#b45309)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(202,138,4,0.3)' }}>
              <Wallet style={{ width: 18, height: 18, color: '#fff' }} />
            </div>
            <div>
              <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="expenses-title">Daily Kharch</h1>
              <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>
                {pagination.total > 0 ? `${pagination.total} expenses` : 'Manage office and site expenses'}
                <RejectedBadge module="expenses" onShow={showRejected} />
                {activeFilterCount > 0 && <span style={{ color: '#ca8a04', fontWeight: 700 }}> · {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</span>}
              </p>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            <Button size="sm" variant="outline" onClick={handleCSV} disabled={!expenses.length} data-testid="export-csv-btn">
              <Download className="w-4 h-4 mr-1" />CSV
            </Button>
            {hasPermission('expense_create') && (
              <button onClick={() => navigate('/expenses/new')} data-testid="new-expense-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#ca8a04,#b45309)', border: 'none', boxShadow: '0 4px 12px rgba(202,138,4,0.3)' }}>
                <Plus style={{ width: 13, height: 13 }} />Nayi Daily Kharch
              </button>
            )}
          </div>
        </div>

        {/* Filters */}
        <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 16, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '3px solid rgba(100,116,139,0.12)', boxShadow: '0 2px 4px rgba(100,116,139,0.08),0 8px 20px rgba(100,116,139,0.10)', overflow: 'visible', padding: '14px 16px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
            <ListSearchBox value={filters.search} onSearch={search => { setFilters(f => ({ ...f, search })); setPagination(p => ({ ...p, page: 1 })); }}
              placeholder="Kharch No / naam / category / remarks" label="Kharch No, naam, category, wallet ya remarks se dhoondho" testId="filter-search" />
            <MultiSelectDropdown
              options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))}
              selected={filters.site_ids}
              onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
              placeholder="All Sites" allLabel="All Sites"
              data-testid="filter-site"
            />
            <MultiSelectDropdown
              options={CAT_OPTS}
              selected={filters.categories}
              onChange={v => setFilters(f => ({ ...f, categories: v }))}
              placeholder="All Categories" allLabel="All Categories"
              data-testid="filter-category"
            />
            <select
              value={filters.checked_status || 'all'}
              onChange={e => setFilters(f => ({ ...f, checked_status: e.target.value === 'all' ? '' : e.target.value }))}
              data-testid="filter-checked"
              style={{ height: 36, paddingLeft: 10, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, background: '#fff', color: '#334155', outline: 'none' }}
            >
              <option value="all">All Status</option>
              <option value="unchecked">Unchecked</option>
              <option value="checked">Checked</option>
              <option value="flagged">2nd Opinion</option>
              <option value="rejected">Rejected</option>
            </select>
            <button onClick={() => setFiltersExpanded(e => !e)} data-testid="toggle-advanced-filters"
              style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: filtersExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)' }}>
              <Calendar style={{ width: 12, height: 12 }} />Date {filtersExpanded ? '▲' : '▼'}
            </button>
            <div style={{ display: 'flex', gap: 6 }}>
              <button onClick={() => { loadExpenses(); setPagination(p => ({ ...p, page: 1 })); }} data-testid="apply-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#ca8a04', borderRadius: 8, cursor: 'pointer', background: 'rgba(202,138,4,0.08)', border: '1px solid rgba(202,138,4,0.2)', flex: 1 }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
              <SavedFilters page="expenses" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page:1})); }} />
            </div>
          </div>
          {filtersExpanded && (
            <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f1f5f9', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
              <div style={{ display: 'flex', gap: 6 }}>
                {DATE_PRESETS.map(p => {
                  const preset = p.get();
                  const active = filters.from_date === preset.from_date && filters.to_date === preset.to_date;
                  return (
                    <button key={p.label} onClick={() => setFilters(f => ({ ...f, ...preset }))}
                      data-testid={`date-preset-${p.label.replace(' ', '-').toLowerCase()}`}
                      style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: active ? '#7c3aed' : '#f1f5f9', color: active ? '#fff' : '#64748b', border: 'none' }}>
                      {p.label}
                    </button>
                  );
                })}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>From</label>
                <input type="date" value={filters.from_date} onChange={e => setFilters(f => ({ ...f, from_date: e.target.value }))}
                  data-testid="filter-from-date"
                  style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>To</label>
                <input type="date" value={filters.to_date} onChange={e => setFilters(f => ({ ...f, to_date: e.target.value }))}
                  data-testid="filter-to-date"
                  style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
              </div>
              {activeFilterCount > 0 && (
                <button onClick={resetFilters} data-testid="reset-filters-btn"
                  style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'rgba(202,138,4,0.08)', color: '#ca8a04', border: 'none' }}>
                  Reset All
                </button>
              )}
            </div>
          )}
          {filters.categories.length > 1 && (
            <p style={{ fontSize: 9, color: '#f59e0b', marginTop: 6, fontWeight: 600 }}>
              Multiple categories selected — showing all (select one to filter)
            </p>
          )}
        </div>

        {loading ? <SkeletonTable rows={8} cols={6} /> : (
          <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 16, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '3px solid rgba(202,138,4,0.12)', boxShadow: '0 2px 4px rgba(202,138,4,0.08),0 8px 20px rgba(202,138,4,0.10)', overflow: 'hidden' }}>
            <ResponsiveTable columns={columns} data={expenses} testIdPrefix="expenses" emptyMessage="No expenses found"
              remarkKey="remarks"
              onRowClick={r => navigate(`/expenses/${r.id}`)}
              footer={pagination.total > 0 && (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', fontSize: 11, color: '#64748b' }}>
                  <span>Showing {(pagination.page-1)*pagination.limit+1}-{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => setPagination(p => ({...p, page: p.page-1}))}><ChevronLeft className="w-4 h-4" /></Button>
                    <span style={{ fontWeight: 700, fontSize: 10 }}>Page {pagination.page}/{pagination.pages}</span>
                    <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => setPagination(p => ({...p, page: p.page+1}))}><ChevronRight className="w-4 h-4" /></Button>
                  </div>
                </div>
              )}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default ExpensesPage;
