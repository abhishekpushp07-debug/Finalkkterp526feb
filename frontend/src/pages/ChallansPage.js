import React, { useState, useEffect, useDeferredValue } from 'react';
import { StableBlock } from '../components/StableBlock';
import { formatReportMoney } from '../services/reportMoney';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { challanAPI, formatDate } from '../services/api';
import { Plus, Filter, FileText, Edit, ArrowRightCircle, ChevronLeft, ChevronRight, Download, Calendar, X, Layers } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ServerSelect } from '../components/ServerSelect';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';
import { RejectedBadge, rejectedFromUrl } from '../components/RejectedBadge';
import { FloatCard } from '../components/Theme.jsx';
import PageSkeleton from '../components/PageSkeleton';
import { ChallanConversionDialog } from '../components/ChallanConversionDialog';
import { SupplierInvoiceDialog } from '../components/bills/SupplierInvoiceDialog';
import { CheckHere } from '../components/checking/CheckHere';
import { useListState } from '../hooks/useListState';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';
import { todayIST } from '../utils/istDate';

const CHALLAN_STATUSES = [
  { value: 'pending',      label: 'Pending' },
  { value: 'submitted',    label: 'Submitted' },
  { value: 'office_edited',label: 'Office Edited' },
  { value: 'approved',     label: 'Approved' },
  { value: 'converted',    label: 'Converted' },
  { value: 'rejected',     label: 'Rejected' },
];

const today = () => todayIST();
const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };
const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ from_date: fyStart(), to_date: today() }) },
  { label: 'This Month', get: () => ({ from_date: monthStart(), to_date: today() }) },
  { label: 'All Time',   get: () => ({ from_date: '', to_date: '' }) },
];

const ChallansPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [challans, setChallans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useListState('challans', () => ({
    site_ids: [],
    statuses: [],
    checked_status: '',
    party_id: '',
    from_date: '',
    to_date: '',
    search: '',
    ...rejectedFromUrl(),
  }));
  const [searchText, setSearchText] = useState(filters.search || '');
  const [pagination, setPagination] = useListState('challans-page', () => ({ page: 1, limit: 100, total: 0, pages: 0 }));
  const [initialLoad, setInitialLoad] = useState(true);
  const [conversionTarget, setConversionTarget] = useState(null);
  const [conversionLoadingId, setConversionLoadingId] = useState(null);
  const [invoiceOpen, setInvoiceOpen] = useState(false);

  const openConversion = async (row) => {
    setConversionLoadingId(row.id);
    try {
      const { data } = await challanAPI.getChallan(row.id);
      setConversionTarget(data.challan);
    } catch { toast.error('Receipt details could not be loaded'); }
    finally { setConversionLoadingId(null); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  // Challans already open newest first (server pages); Recent First off = the same pages from the oldest.
  const [newest, toggleNewest] = useRecentFirst('challans', true);
  useEffect(() => { loadChallans(); }, [filters, pagination.page, newest]);
  const turnOrder = () => { setPagination(p => ({ ...p, page: 1 })); toggleNewest(); };

  const loadChallans = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit };
      if (filters.site_ids?.length)    params.site_id      = filters.site_ids.join(',');
      if (filters.statuses.length === 1) params.status     = filters.statuses[0];
      if (filters.checked_status)      params.checked_status = filters.checked_status;
      if (filters.party_id)            params.party_id     = filters.party_id;
      if (filters.from_date)           params.from_date    = filters.from_date;
      if (filters.to_date)             params.to_date      = filters.to_date;
      if ((filters.search || '').trim()) params.search    = filters.search.trim();
      if (!newest)                     params.oldest_first = true;
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await challanAPI.getChallans(params);
      setChallans(response.data.challans || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load challans'); }
    finally { setLoading(false); setInitialLoad(false); }
  };

  // The list follows filter taps a moment later, so chips and boxes answer at once.
  const listLoading = useDeferredValue(loading);
  const listRows = useDeferredValue(challans);

  // ── INSTANT UI: Show skeleton immediately ──
  if (initialLoad) return <PageSkeleton type="list" title="Challans" />;

  const showRejected = (from, to) => {
    setFilters(f => ({ ...f, checked_status: 'rejected', from_date: from, to_date: to }));
    setPagination(p => ({ ...p, page: 1 }));
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], statuses: [], checked_status: '', party_id: '', from_date: '', to_date: '', search: '' });
    setSearchText(''); setPagination(p => ({ ...p, page: 1 }));
  };

  const activeFilterCount = [
    filters.site_ids.length > 0,
    filters.statuses.length > 0,
    !!filters.checked_status,
    !!filters.party_id,
    !!(filters.from_date || filters.to_date),
    !!(filters.search || '').trim(),
  ].filter(Boolean).length;
  const applySearch = () => { if (searchText.trim() !== (filters.search || '')) { setFilters(f => ({ ...f, search: searchText.trim() })); setPagination(p => ({ ...p, page: 1 })); } };

  const statusStyles = { draft: 'bg-slate-100 text-slate-700', submitted: 'bg-yellow-100 text-yellow-700', office_edited: 'bg-blue-100 text-blue-700', approved: 'bg-emerald-100 text-emerald-700', converted: 'bg-sky-100 text-sky-700', rejected: 'bg-red-100 text-red-700', pending: 'bg-amber-100 text-amber-700' };

  const handleCSV = () => {
    if (!challans.length) return;
    const rows = [['Company Challan No','System Challan No','Vehicle No','Date','Status','Site','Party','Amount','Checked']];
    (newest ? challans : [...challans].reverse()).forEach(c => rows.push([c.company_challan_no, c.challan_no, c.vehicle_no, c.challan_date, c.status, c.site_name, c.party_name, c.grand_total ?? c.total_amount ?? 0, c.checked_status]));
    const csv = rows.map(r => r.map(v => `"${String(v ?? '').replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `challans_${todayIST()}.csv`; a.click();
    toast.success('Current page exported');
  };

  const columns = [
    { key: 'company_challan_no', label: 'Company Challan No', priority: 1, render: r => <span data-testid={`challan-company-no-${r.id}`} className="inline-block min-w-[5.5rem] max-w-[12rem] break-words font-semibold text-slate-800"><span className="mr-1 text-[10px] font-normal uppercase text-slate-400 md:hidden">Company No</span>{r.company_challan_no || '—'}</span> },
    { key: 'challan_no', label: 'System Challan No', priority: 1, render: r => <span data-testid={`challan-system-no-${r.id}`} className="whitespace-nowrap font-medium text-slate-600 font-mono text-xs"><span className="mr-1 font-sans text-[10px] font-normal uppercase text-slate-400 md:hidden">System No</span>{r.challan_no}</span> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <span data-testid={`challan-amount-${r.id}`} className="break-words font-semibold text-slate-900">{formatReportMoney(r.grand_total ?? r.total_amount ?? 0)}</span> },
    { key: 'challan_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.challan_date)}</span> },
    { key: 'status', label: 'Status', priority: 1, render: r => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusStyles[r.status] || 'bg-slate-100 text-slate-700'}`}>{r.status}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'vehicle_no', label: 'Vehicle No', priority: 3, render: r => <span data-testid={`challan-vehicle-no-${r.id}`} className="inline-block min-w-[5rem] max-w-[10rem] break-words text-slate-600 text-xs">{r.vehicle_no || '—'}</span> },
    { key: 'checked_status', label: 'Check', priority: 1, render: r => <CheckHere module="challans" entry={r} rows={challans} more={pagination.page < pagination.pages && (() => setPagination(p => ({...p, page: p.page+1})))} testId={`challan-check-col-${r.id}`} onDone={loadChallans} /> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex flex-wrap items-center justify-end gap-1">
        <AttachmentHeartBadge entityType="challan" entityId={r.id} count={(r.attachments || []).length} />
        <Button size="sm" variant="ghost" title="View challan" data-testid={`view-challan-${r.id}`} onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}`); }}><FileText className="w-4 h-4" /></Button>
        {hasPermission('challan_edit') && <Button size="sm" variant="ghost" title="Edit challan" data-testid={`edit-challan-${r.id}`} onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}/edit`); }}><Edit className="w-4 h-4" /></Button>}
        {hasPermission('challan_convert') && ['approved', 'partially_invoiced'].includes(r.status) && r.checked_status !== 'rejected' && <Button size="sm" variant="ghost" title="Convert to bill" data-testid={`convert-challan-${r.id}`} disabled={conversionLoadingId === r.id} className="text-sky-600" onClick={e => { e.stopPropagation(); openConversion(r); }}><ArrowRightCircle className="w-4 h-4" /></Button>}
      </div>
    )},
  ];
  const byKey = Object.fromEntries(columns.map(c => [c.key, c]));
  // Laptop / desktop: every column at once, two lines per cell, no sideways scroll. Phone keeps the cards above.
  const desktopColumns = [
    { key: 'challan_nos', label: 'Company No / System No', width: '22%', render: r => (
      <div className="min-w-0 space-y-0.5">
        <p data-testid={`challan-company-no-${r.id}`} className="break-words font-semibold text-slate-800">{r.company_challan_no || '—'}</p>
        <p data-testid={`challan-system-no-${r.id}`} className="break-all font-mono text-[11px] text-slate-500">{r.challan_no}</p>
        <p data-testid={`challan-vehicle-no-${r.id}`} className="break-words text-[11px] text-slate-500"><span className="text-[10px] uppercase text-slate-400">Vehicle </span>{r.vehicle_no || '—'}</p>
      </div>) },
    { key: 'challan_date', label: 'Date', width: '11%', render: byKey.challan_date.render },
    { key: 'party_site', label: 'Party / Site', width: '25%', render: r => (
      <div className="min-w-0 space-y-0.5">
        <p data-testid={`challan-party-${r.id}`} className="break-words text-slate-700">{r.party_name || '-'}</p>
        <p data-testid={`challan-site-${r.id}`} className="break-words text-xs text-slate-500">{r.site_name || '-'}</p>
      </div>) },
    { key: 'amount', label: 'Amount', width: '14%', align: 'right', render: byKey.amount.render },
    { key: 'status_check', label: 'Status / Check', width: '12%', render: r => (
      <div className="min-w-0 space-y-1">
        <span data-testid={`challan-status-${r.id}`} className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${statusStyles[r.status] || 'bg-slate-100 text-slate-700'}`}>{r.status}</span>
        <p><CheckHere module="challans" entry={r} rows={challans} more={pagination.page < pagination.pages && (() => setPagination(p => ({...p, page: p.page+1})))} testId={`challan-check-${r.id}`} onDone={loadChallans} /></p>
      </div>) },
    { key: 'actions', label: '', width: '16%', render: byKey.actions.render },
  ];

  return (
    <div className="-m-3 lg:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="challans-page">
      {conversionTarget && <ChallanConversionDialog challan={conversionTarget} onClose={() => setConversionTarget(null)} onConverted={loadChallans} />}
      <SupplierInvoiceDialog open={invoiceOpen} onClose={() => setInvoiceOpen(false)} onDone={loadChallans} />
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#eff6ff,#dbeafe)" accent="#2563eb" shadow="37,99,235">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#2563eb,#1d4ed8)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(37,99,235,0.3)' }}>
                <FileText style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Challans</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>
                  {pagination.total > 0 ? `${pagination.total} challans` : 'Manage delivery challans & convert to bills'}
                  <RejectedBadge module="challans" onShow={showRejected} />
                  {activeFilterCount > 0 && <span style={{ color: '#2563eb', fontWeight: 700 }}> · {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</span>}
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={handleCSV} disabled={!challans.length} data-testid="export-csv-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 10, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', opacity: challans.length ? 1 : 0.5 }}>
                <Download style={{ width: 13, height: 13 }} />CSV (page)
              </button>
              {hasPermission('challan_convert') && (
                <button onClick={() => setInvoiceOpen(true)} data-testid="supplier-invoice-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0369a1', borderRadius: 10, cursor: 'pointer', background: 'rgba(3,105,161,0.08)', border: '1px solid rgba(3,105,161,0.25)' }}>
                  <Layers style={{ width: 13, height: 13 }} />Kai challan, ek invoice
                </button>
              )}
              {hasPermission('challan_create') && (
                <button onClick={() => navigate('/challans/new')} data-testid="new-challan-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#2563eb,#1d4ed8)', border: 'none', boxShadow: '0 4px 12px rgba(37,99,235,0.3)' }}>
                  <Plus style={{ width: 13, height: 13 }} />New Challan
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
              <input type="search" value={searchText} placeholder="Challan No / Vehicle No" aria-label="Company Challan No, System Challan No ya Vehicle No se dhoondho" data-testid="filter-search"
                onChange={e => setSearchText(e.target.value)} onBlur={applySearch} onKeyDown={e => { if (e.key === 'Enter') applySearch(); }}
                style={{ height: 36, padding: '0 10px', fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, background: '#fff', color: '#334155', outline: 'none', minWidth: 0, width: '100%' }} />
              {/* Site multi-select */}
              <MultiSelectDropdown
                options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))}
                selected={filters.site_ids}
                onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-site"
              />
              {/* Challan Status multi-select */}
              <MultiSelectDropdown
                options={CHALLAN_STATUSES}
                selected={filters.statuses}
                onChange={v => setFilters(f => ({ ...f, statuses: v }))}
                placeholder="All Status" allLabel="All Status"
                data-testid="filter-status"
              />
              {/* Party search */}
              <div className="relative">
                <ServerSelect
                  endpoint="/api/masters/smart/parties"
                  params={{ limit: 80 }}
                  responseKey="parties"
                  value={filters.party_id}
                  onValueChange={v => setFilters(f => ({ ...f, party_id: v }))}
                  placeholder="All Parties"
                  testId="filter-party"
                />
                {filters.party_id && (
                  <button onClick={() => setFilters(f => ({ ...f, party_id: '' }))}
                    className="absolute right-8 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    data-testid="filter-party-clear">
                    <X style={{ width: 12, height: 12 }} />
                  </button>
                )}
              </div>
              {/* Checked Status */}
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
              {/* Date toggle */}
              <button onClick={() => setFiltersExpanded(e => !e)} data-testid="toggle-advanced-filters"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: filtersExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)' }}>
                <Calendar style={{ width: 12, height: 12 }} />Date {filtersExpanded ? '▲' : '▼'}
              </button>
              <button onClick={() => { loadChallans(); setPagination(p => ({ ...p, page: 1 })); }} data-testid="apply-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#2563eb', borderRadius: 8, cursor: 'pointer', background: 'rgba(37,99,235,0.08)', border: '1px solid rgba(37,99,235,0.2)' }}>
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
                    style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'rgba(37,99,235,0.08)', color: '#2563eb', border: 'none' }}>
                    Reset All
                  </button>
                )}
              </div>
            )}
            {filters.statuses.length > 1 && (
              <p style={{ fontSize: 9, color: '#f59e0b', marginTop: 6, fontWeight: 600 }}>
                Multiple statuses selected — showing all challans (select one status to filter)
              </p>
            )}
          </div>
        </FloatCard>

        <SavedFilters page="challans" currentFilters={filters} onApply={f => { setFilters(f); setSearchText(f.search || ''); setPagination(p => ({...p, page: 1})); }} />

        <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={turnOrder} testId="challans-recent-first" /></div>

        <StableBlock deps={[listLoading, listRows, pagination.page, pagination.pages, pagination.total, pagination.limit, conversionLoadingId]}>
        {listLoading ? <SkeletonTable rows={8} cols={6} /> : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#2563eb" shadow="37,99,235">
            <ResponsiveTable columns={columns} desktopColumns={desktopColumns} data={listRows} testIdPrefix="challans" emptyMessage="No challans found"
              remarkKey="remarks"
              onRowClick={r => navigate(`/challans/${r.id}`)}
              footer={pagination.total > 0 && (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', fontSize: 11, color: '#64748b' }}>
                  <span>Showing {(pagination.page-1)*pagination.limit+1}–{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => setPagination(p => ({...p, page: p.page-1}))}><ChevronLeft className="w-4 h-4" /></Button>
                    <span style={{ fontWeight: 700 }}>Page {pagination.page}/{pagination.pages}</span>
                    <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => setPagination(p => ({...p, page: p.page+1}))}><ChevronRight className="w-4 h-4" /></Button>
                  </div>
                </div>
              )}
            />
          </FloatCard>
        )}
        </StableBlock>
      </div>
    </div>
  );
};

export default ChallansPage;
