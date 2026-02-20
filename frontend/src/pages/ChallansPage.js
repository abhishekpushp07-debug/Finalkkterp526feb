import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { challanAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Filter, FileText, Eye, Edit, CheckCircle, ArrowRightCircle, ChevronLeft, ChevronRight, Download, Calendar, X } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ServerSelect } from '../components/ServerSelect';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';
import { FloatCard } from '../components/Theme.jsx';

const CHALLAN_STATUSES = [
  { value: 'pending',      label: 'Pending' },
  { value: 'submitted',    label: 'Submitted' },
  { value: 'office_edited',label: 'Office Edited' },
  { value: 'approved',     label: 'Approved' },
  { value: 'converted',    label: 'Converted' },
  { value: 'rejected',     label: 'Rejected' },
];

const today = () => new Date().toISOString().slice(0, 10);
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
  const [filters, setFilters] = useState({
    site_ids: [],
    statuses: [],
    checked_status: '',
    party_id: '',
    from_date: '',
    to_date: '',
  });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadChallans(); }, [filters, pagination.page]);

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
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await challanAPI.getChallans(params);
      setChallans(response.data.challans || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load challans'); }
    finally { setLoading(false); }
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], statuses: [], checked_status: '', party_id: '', from_date: '', to_date: '' });
    setPagination(p => ({ ...p, page: 1 }));
  };

  const activeFilterCount = [
    filters.site_ids.length > 0,
    filters.statuses.length > 0,
    !!filters.checked_status,
    !!filters.party_id,
    !!(filters.from_date || filters.to_date),
  ].filter(Boolean).length;

  const handleConvert = async (id) => {
    try { await challanAPI.convertToBill(id); toast.success('Converted to bill!'); loadChallans(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed to convert'); }
  };

  const statusStyles = { draft: 'bg-slate-100 text-slate-700', submitted: 'bg-yellow-100 text-yellow-700', office_edited: 'bg-blue-100 text-blue-700', approved: 'bg-emerald-100 text-emerald-700', converted: 'bg-sky-100 text-sky-700', rejected: 'bg-red-100 text-red-700', pending: 'bg-amber-100 text-amber-700' };

  const handleCSV = () => {
    if (!challans.length) return;
    const rows = [['Challan No','Date','Status','Site','Party','Amount','Checked']];
    challans.forEach(c => rows.push([c.challan_no, c.challan_date, c.status, c.site_name, c.party_name, c.total_amount||c.grand_total, c.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `challans_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'challan_no', label: 'Challan No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.challan_no}</span> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <span className="font-semibold text-slate-900">{formatCurrency(r.total_amount || r.grand_total)}</span> },
    { key: 'challan_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.challan_date)}</span> },
    { key: 'status', label: 'Status', priority: 1, render: r => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusStyles[r.status] || 'bg-slate-100 text-slate-700'}`}>{r.status}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex items-center gap-1">
        <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}`); }}><Eye className="w-4 h-4" /></Button>
        {hasPermission('challan_edit') && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}/edit`); }}><Edit className="w-4 h-4" /></Button>}
        {hasPermission('challan_convert') && r.status === 'approved' && <Button size="sm" variant="ghost" className="text-sky-600" onClick={e => { e.stopPropagation(); handleConvert(r.id); }}><ArrowRightCircle className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="challans-page">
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
                  {activeFilterCount > 0 && <span style={{ color: '#2563eb', fontWeight: 700 }}> · {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</span>}
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={handleCSV} disabled={!challans.length} data-testid="export-csv-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 10, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', opacity: challans.length ? 1 : 0.5 }}>
                <Download style={{ width: 13, height: 13 }} />CSV
              </button>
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
              {/* Site multi-select */}
              <MultiSelectDropdown
                options={sites.map(s => ({ value: s.id, label: s.name }))}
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

        <SavedFilters page="challans" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page: 1})); }} />

        {loading ? <SkeletonTable rows={8} cols={6} /> : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#2563eb" shadow="37,99,235">
            <ResponsiveTable columns={columns} data={challans} testIdPrefix="challans" emptyMessage="No challans found"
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
      </div>
    </div>
  );
};

export default ChallansPage;

const ChallansPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [challans, setChallans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_ids: [], status: '', checked_status: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadChallans(); }, [filters, pagination.page]);

  const loadChallans = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
      if (filters.site_ids?.length) params.site_id = filters.site_ids.join(',');
      delete params.site_ids;
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await challanAPI.getChallans(params);
      setChallans(response.data.challans || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load challans'); }
    finally { setLoading(false); }
  };

  const handleConvert = async (id) => {
    try { await challanAPI.convertToBill(id); toast.success('Converted to bill!'); loadChallans(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed to convert'); }
  };

  const statusStyles = { draft: 'bg-slate-100 text-slate-700', submitted: 'bg-yellow-100 text-yellow-700', office_edited: 'bg-blue-100 text-blue-700', approved: 'bg-emerald-100 text-emerald-700', converted: 'bg-sky-100 text-sky-700', rejected: 'bg-red-100 text-red-700', pending: 'bg-amber-100 text-amber-700' };

  const handleCSV = () => {
    if (!challans.length) return;
    const rows = [['Challan No','Date','Status','Site','Party','Amount','Checked']];
    challans.forEach(c => rows.push([c.challan_no, c.challan_date, c.status, c.site_name, c.party_name, c.total_amount||c.grand_total, c.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `challans_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'challan_no', label: 'Challan No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.challan_no}</span> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <span className="font-semibold text-slate-900">{formatCurrency(r.total_amount || r.grand_total)}</span> },
    { key: 'challan_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.challan_date)}</span> },
    { key: 'status', label: 'Status', priority: 1, render: r => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusStyles[r.status] || 'bg-slate-100 text-slate-700'}`}>{r.status}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex items-center gap-1">
        <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}`); }}><Eye className="w-4 h-4" /></Button>
        {hasPermission('challan_edit') && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}/edit`); }}><Edit className="w-4 h-4" /></Button>}
        {hasPermission('challan_convert') && r.status === 'approved' && <Button size="sm" variant="ghost" className="text-sky-600" onClick={e => { e.stopPropagation(); handleConvert(r.id); }}><ArrowRightCircle className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="challans-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">
        <FloatCard bg="linear-gradient(145deg,#eff6ff,#dbeafe)" accent="#2563eb" shadow="37,99,235">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#2563eb,#1d4ed8)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(37,99,235,0.3)' }}>
                <FileText style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Challans</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>Manage delivery challans & convert to bills</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={handleCSV} disabled={!challans.length} data-testid="export-csv-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 10, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', opacity: challans.length ? 1 : 0.5 }}>
                <Download style={{ width: 13, height: 13 }} />CSV
              </button>
              {hasPermission('challan_create') && (
                <button onClick={() => navigate('/challans/new')} data-testid="new-challan-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#2563eb,#1d4ed8)', border: 'none', boxShadow: '0 4px 12px rgba(37,99,235,0.3)' }}>
                  <Plus style={{ width: 13, height: 13 }} />New Challan
                </button>
              )}
            </div>
          </div>
        </FloatCard>

        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
          style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px', display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
            <MultiSelectDropdown options={sites.map(s => ({ value: s.id, label: s.name }))} selected={filters.site_ids} onChange={v => setFilters(f => ({ ...f, site_ids: v }))} placeholder="All Sites" allLabel="All Sites" />
            <Select value={filters.status || "all"} onValueChange={v => setFilters(f => ({ ...f, status: v === "all" ? "" : v }))}>
              <SelectTrigger className="h-9"><SelectValue placeholder="All Status" /></SelectTrigger>
              <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="pending">Pending</SelectItem><SelectItem value="approved">Approved</SelectItem><SelectItem value="converted">Converted</SelectItem></SelectContent>
            </Select>
            <Select value={filters.checked_status || "all"} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === "all" ? "" : v }))}>
              <SelectTrigger className="h-9"><SelectValue placeholder="Check Status" /></SelectTrigger>
              <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem><SelectItem value="checked">Checked</SelectItem></SelectContent>
            </Select>
            <button onClick={loadChallans} style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#2563eb', borderRadius: 8, cursor: 'pointer', background: 'rgba(37,99,235,0.08)', border: '1px solid rgba(37,99,235,0.2)' }}>
              <Filter style={{ width: 13, height: 13 }} />Apply
            </button>
            <SavedFilters page="challans" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page: 1})); }} />
          </div>
        </FloatCard>

        {loading ? <SkeletonTable rows={8} cols={6} /> : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#2563eb" shadow="37,99,235">
            <ResponsiveTable columns={columns} data={challans} testIdPrefix="challans" emptyMessage="No challans found"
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
      </div>
    </div>
  );
};

export default ChallansPage;
