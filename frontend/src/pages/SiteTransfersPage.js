import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { siteTransferAPI, formatCurrency, formatDate } from '../services/api';
import {
  Plus, ArrowLeftRight, Eye, Loader2, Calendar,
  ChevronLeft, ChevronRight, Truck, CheckCircle2, Package, Clock, BarChart3, Filter
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';

const statusConfig = {
  requested: { label: 'Requested', bg: 'bg-amber-100 text-amber-700', icon: Clock },
  approved: { label: 'Approved', bg: 'bg-blue-100 text-blue-700', icon: CheckCircle2 },
  dispatched: { label: 'Dispatched', bg: 'bg-orange-100 text-orange-700', icon: Truck },
  received: { label: 'Received', bg: 'bg-emerald-100 text-emerald-700', icon: Package },
  closed: { label: 'Closed', bg: 'bg-slate-100 text-slate-600', icon: CheckCircle2 },
};

const STATUS_OPTS = Object.entries(statusConfig).map(([k, v]) => ({ value: k, label: v.label }));

const today = () => new Date().toISOString().slice(0, 10);
const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };
const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ date_from: fyStart(), date_to: today() }) },
  { label: 'This Month', get: () => ({ date_from: monthStart(), date_to: today() }) },
  { label: 'All Time',   get: () => ({ date_from: '', date_to: '' }) },
];

const SiteTransfersPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [transfers, setTransfers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useState({
    statuses: [],
    source_site_ids: [],
    destination_site_ids: [],
    date_from: '',
    date_to: '',
  });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadTransfers(); }, [filters.statuses, filters.source_site_ids, filters.destination_site_ids, pagination.page]);

  const loadTransfers = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit };
      if (filters.statuses.length === 1)             params.status               = filters.statuses[0];
      if (filters.source_site_ids.length === 1)      params.source_site_id       = filters.source_site_ids[0];
      if (filters.destination_site_ids.length === 1) params.destination_site_id  = filters.destination_site_ids[0];
      if (filters.date_from)                         params.date_from            = filters.date_from;
      if (filters.date_to)                           params.date_to              = filters.date_to;
      const res = await siteTransferAPI.list(params);
      setTransfers(res.data.transfers || []);
      setPagination(p => ({ ...p, total: res.data.total, pages: res.data.pages }));
    } catch { toast.error('Failed to load transfers'); }
    finally { setLoading(false); }
  };

  const applyFilters = () => { loadTransfers(); setPagination(p => ({ ...p, page: 1 })); };
  const resetFilters = () => setFilters({ statuses: [], source_site_ids: [], destination_site_ids: [], date_from: '', date_to: '' });
  const activeFilterCount = [filters.statuses.length > 0, filters.source_site_ids.length > 0, filters.destination_site_ids.length > 0, !!(filters.date_from || filters.date_to)].filter(Boolean).length;

  const StatusBadge = ({ status }) => {
    const cfg = statusConfig[status] || statusConfig.requested;
    const Icon = cfg.icon;
    return (
      <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium ${cfg.bg}`}>
        <Icon className="w-3 h-3" />{cfg.label}
      </span>
    );
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#e0f2fe 50%,#f0f9ff 100%)' }} data-testid="site-transfers-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#f0fdfa,#ccfbf1)" accent="#0d9488" shadow="13,148,136">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#0d9488,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(13,148,136,0.3)' }}>
                <ArrowLeftRight style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Site Transfers</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>
                  {pagination.total > 0 ? `${pagination.total} transfers` : 'Manage material transfers between sites'}
                  {activeFilterCount > 0 && <span style={{ color: '#0d9488', fontWeight: 700 }}> · {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</span>}
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <Button variant="outline" onClick={() => navigate('/site-transfers/kpi')} data-testid="kpi-dashboard-btn"
                style={{ fontSize: 11, fontWeight: 700 }}>
                <BarChart3 className="w-4 h-4 mr-1" />KPI Dashboard
              </Button>
              <button onClick={() => navigate('/site-transfers/new')} data-testid="new-transfer-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#0d9488,#0891b2)', border: 'none', boxShadow: '0 4px 12px rgba(13,148,136,0.3)' }}>
                <Plus style={{ width: 13, height: 13 }} />New Transfer
              </button>
            </div>
          </div>
        </FloatCard>

        {/* Filters */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
          style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
              <MultiSelectDropdown
                options={STATUS_OPTS} selected={filters.statuses}
                onChange={v => setFilters(f => ({ ...f, statuses: v }))}
                placeholder="All Status" allLabel="All Status"
                data-testid="filter-status"
              />
              <MultiSelectDropdown
                options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
                selected={filters.source_site_ids}
                onChange={v => setFilters(f => ({ ...f, source_site_ids: v }))}
                placeholder="From Site" allLabel="All Sites"
                data-testid="filter-source"
              />
              <MultiSelectDropdown
                options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
                selected={filters.destination_site_ids}
                onChange={v => setFilters(f => ({ ...f, destination_site_ids: v }))}
                placeholder="To Site" allLabel="All Sites"
                data-testid="filter-dest"
              />
              <button onClick={() => setFiltersExpanded(e => !e)} data-testid="toggle-advanced-filters"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: filtersExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)' }}>
                <Calendar style={{ width: 12, height: 12 }} />Date {filtersExpanded ? '▲' : '▼'}
              </button>
              <button onClick={applyFilters} data-testid="apply-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>
            {filtersExpanded && (
              <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f1f5f9', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
                <div style={{ display: 'flex', gap: 6 }}>
                  {DATE_PRESETS.map(p => {
                    const preset = p.get();
                    const active = filters.date_from === preset.date_from && filters.date_to === preset.date_to;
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
                  <input type="date" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))}
                    data-testid="filter-from-date"
                    style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                  <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>To</label>
                  <input type="date" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))}
                    data-testid="filter-to-date"
                    style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                </div>
                {activeFilterCount > 0 && (
                  <button onClick={resetFilters} data-testid="reset-filters-btn"
                    style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', color: '#0d9488', border: 'none' }}>
                    Reset All
                  </button>
                )}
              </div>
            )}
            {(filters.statuses.length > 1 || filters.source_site_ids.length > 1 || filters.destination_site_ids.length > 1) && (
              <p style={{ fontSize: 9, color: '#f59e0b', marginTop: 6, fontWeight: 600 }}>
                Multi-filter: select one value per filter for precise filtering
              </p>
            )}
          </div>
        </FloatCard>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>
      ) : transfers.length === 0 ? (
        <div className="text-center py-16 bg-white border border-slate-200 rounded-xl">
          <ArrowLeftRight className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <p className="text-slate-500 font-medium">No transfers found</p>
          <p className="text-sm text-slate-400 mt-1">Create your first site-to-site transfer</p>
        </div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="transfers-table">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Transfer #</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Date</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">From</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">To</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Items</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Amount</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Status</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Action</th>
                </tr>
              </thead>
              <tbody>
                {transfers.map(t => (
                  <tr key={t.id} className="border-b border-slate-100 hover:bg-slate-50 cursor-pointer" onClick={() => navigate(`/site-transfers/${t.id}`)} data-testid={`transfer-row-${t.id}`}>
                    <td className="py-3 px-4 font-mono text-teal-700 font-medium">{t.transfer_no}</td>
                    <td className="py-3 px-4 text-slate-600">{formatDate(t.transfer_date)}</td>
                    <td className="py-3 px-4 text-slate-700 font-medium">{t.source_site_name}</td>
                    <td className="py-3 px-4 text-slate-700 font-medium">{t.destination_site_name}</td>
                    <td className="py-3 px-4 text-slate-600">{(t.line_items || []).length} items</td>
                    <td className="py-3 px-4 text-right font-semibold text-slate-900">{formatCurrency(t.total_amount)}</td>
                    <td className="py-3 px-4 text-center"><StatusBadge status={t.status} /></td>
                    <td className="py-3 px-4 text-center">
                      <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/site-transfers/${t.id}`); }} data-testid={`view-transfer-${t.id}`}>
                        <Eye className="w-4 h-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {pagination.pages > 1 && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200">
              <span className="text-sm text-slate-500">Page {pagination.page} of {pagination.pages} ({pagination.total} total)</span>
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

export default SiteTransfersPage;
