import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { receiptAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Filter, Landmark, ChevronLeft, ChevronRight, Download, Calendar } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { toast } from 'sonner';
import { FloatCard } from '../components/Theme.jsx';

const today = () => new Date().toISOString().slice(0, 10);
const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };
const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ from_date: fyStart(), to_date: today() }) },
  { label: 'This Month', get: () => ({ from_date: monthStart(), to_date: today() }) },
  { label: 'All Time',   get: () => ({ from_date: '', to_date: '' }) },
];

const ReceiptsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [receipts, setReceipts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useState({
    site_ids: [],
    checked_status: '',
    from_date: '',
    to_date: '',
  });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadReceipts(); }, [filters, pagination.page]);

  const loadReceipts = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit };
      if (filters.site_ids.length) params.site_id = filters.site_ids.join(',');
      if (filters.checked_status)  params.checked_status = filters.checked_status;
      if (filters.from_date)       params.from_date = filters.from_date;
      if (filters.to_date)         params.to_date   = filters.to_date;
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const response = await receiptAPI.getReceipts(params);
      setReceipts(response.data.receipts || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load receipts'); }
    finally { setLoading(false); }
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], checked_status: '', from_date: '', to_date: '' });
    setPagination(p => ({ ...p, page: 1 }));
  };

  const activeFilterCount = [
    filters.site_ids.length > 0,
    !!filters.checked_status,
    !!(filters.from_date || filters.to_date),
  ].filter(Boolean).length;

  const handleCSV = () => {
    if (!receipts.length) return;
    const rows = [['Receipt No','Date','Site','RA Bill','Gross','TDS','GST','Net','Status']];
    receipts.forEach(r => rows.push([r.receipt_no, r.receipt_date, r.site_name, r.ra_bill_no, r.gross_amount, r.tds_deduction, r.gst_deduction, r.net_amount, r.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v||''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `govt_receipts_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'receipt_no', label: 'Receipt No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.receipt_no}</span> },
    { key: 'net_amount', label: 'Net Amount', priority: 1, align: 'right', render: r => <span className="font-bold text-emerald-700">{formatCurrency(r.net_amount)}</span> },
    { key: 'receipt_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.receipt_date)}</span> },
    { key: 'site_name', label: 'Site', priority: 2, render: r => <span className="text-slate-700">{r.site_name || '-'}</span> },
    { key: 'ra_bill_no', label: 'RA Bill', priority: 3, render: r => <span className="text-slate-600 text-xs">{r.ra_bill_no || '-'}</span> },
    { key: 'gross_amount', label: 'Gross', priority: 2, align: 'right', render: r => <span className="text-slate-700">{formatCurrency(r.gross_amount)}</span> },
    { key: 'tds', label: 'TDS', priority: 3, align: 'right', render: r => <span className="text-red-600 text-xs">{formatCurrency(r.tds_deduction)}</span> },
    { key: 'gst', label: 'GST Ded.', priority: 3, align: 'right', render: r => <span className="text-red-600 text-xs">{formatCurrency(r.gst_deduction)}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="receipts-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#ecfdf5,#d1fae5)" accent="#059669" shadow="5,150,105">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(5,150,105,0.3)' }}>
                <Landmark style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="receipts-title">Government Receipts</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>
                  {pagination.total > 0 ? `${pagination.total} receipts` : 'Track RA bill payments and deductions'}
                  {activeFilterCount > 0 && <span style={{ color: '#059669', fontWeight: 700 }}> · {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</span>}
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <Button size="sm" variant="outline" onClick={handleCSV} disabled={!receipts.length} data-testid="export-csv-btn">
                <Download className="w-4 h-4 mr-1" />CSV
              </Button>
              {hasPermission('receipt_create') && (
                <button onClick={() => navigate('/receipts/new')} data-testid="new-receipt-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#059669,#16a34a)', border: 'none', boxShadow: '0 4px 12px rgba(5,150,105,0.3)' }}>
                  <Plus style={{ width: 13, height: 13 }} />New Receipt
                </button>
              )}
            </div>
          </div>
        </FloatCard>

        {/* Filters */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
          style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
              {/* Site multi-select */}
              <MultiSelectDropdown
                options={sites.map(s => ({ value: s.id, label: s.name }))}
                selected={filters.site_ids}
                onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-site"
              />
              {/* Checked status */}
              <select
                value={filters.checked_status || 'all'}
                onChange={e => setFilters(f => ({ ...f, checked_status: e.target.value === 'all' ? '' : e.target.value }))}
                data-testid="filter-checked"
                style={{ height: 36, paddingLeft: 10, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, background: '#fff', color: '#334155', outline: 'none' }}
              >
                <option value="all">All Status</option>
                <option value="unchecked">Unchecked</option>
                <option value="checked">Checked</option>
              </select>
              {/* Date toggle */}
              <button onClick={() => setFiltersExpanded(e => !e)} data-testid="toggle-advanced-filters"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: filtersExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)' }}>
                <Calendar style={{ width: 12, height: 12 }} />Date {filtersExpanded ? '▲' : '▼'}
              </button>
              <button onClick={() => { loadReceipts(); setPagination(p => ({ ...p, page: 1 })); }} data-testid="apply-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 8, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>
            {/* Date range */}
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
                    style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', color: '#059669', border: 'none' }}>
                    Reset All
                  </button>
                )}
              </div>
            )}
          </div>
        </FloatCard>

        {loading ? <SkeletonTable rows={8} cols={5} /> : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#059669" shadow="5,150,105">
            <ResponsiveTable columns={columns} data={receipts} testIdPrefix="receipts" emptyMessage="No receipts found"
              footer={pagination.total > 0 && (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', fontSize: 11, color: '#64748b' }}>
                  <span>{(pagination.page-1)*pagination.limit+1}-{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => setPagination(p => ({...p, page: p.page-1}))}><ChevronLeft className="w-4 h-4" /></Button>
                    <span style={{ fontWeight: 700, fontSize: 10 }}>Page {pagination.page}/{pagination.pages}</span>
                    <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => setPagination(p => ({...p, page: p.page+1}))}><ChevronRight className="w-4 h-4" /></Button>
                  </div>
                </div>
              )}
            />
          </FloatCard>
        )}
      </div>
    </div>
  );
};

export default ReceiptsPage;
