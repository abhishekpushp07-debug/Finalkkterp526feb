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
import { RejectedBadges } from '../components/RejectedBadge';
import { toast } from 'sonner';
import { todayIST } from '../utils/istDate';
import { CheckStatusText } from '../components/checking/CheckStatusBadge';

const statusConfig = {
  requested: { label: 'Requested', bg: 'bg-amber-100 text-amber-700', icon: Clock },
  approved: { label: 'Approved', bg: 'bg-blue-100 text-blue-700', icon: CheckCircle2 },
  dispatched: { label: 'Dispatched', bg: 'bg-orange-100 text-orange-700', icon: Truck },
  received: { label: 'Received', bg: 'bg-emerald-100 text-emerald-700', icon: Package },
  closed: { label: 'Closed', bg: 'bg-slate-100 text-slate-600', icon: CheckCircle2 },
};

const STATUS_OPTS = Object.entries(statusConfig).map(([k, v]) => ({ value: k, label: v.label }));

const today = () => todayIST();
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
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Site Transfers<RejectedBadges modules={['site_transfers_v2']} /></h1>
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
          <div style={{ display: 'flex', justifyContent: 'center', padding: '60px 0' }}>
            <Loader2 style={{ width: 32, height: 32, color: '#0d9488', animation: 'spin 1s linear infinite' }} />
          </div>
        ) : transfers.length === 0 ? (
          <FloatCard bg="linear-gradient(145deg,#f0fdfa,#e0f2fe)" accent="#0d9488" shadow="13,148,136">
            <div style={{ padding: '60px 20px', textAlign: 'center' }}>
              <ArrowLeftRight style={{ width: 48, height: 48, color: 'rgba(13,148,136,0.3)', margin: '0 auto 12px' }} />
              <p style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', margin: '0 0 4px' }}>No transfers found</p>
              <p style={{ fontSize: 11, color: '#94a3b8' }}>Create your first site-to-site material transfer</p>
            </div>
          </FloatCard>
        ) : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }} data-testid="transfers-table">
                <thead>
                  <tr style={{ background: 'rgba(13,148,136,0.06)' }}>
                    {['Transfer #','Date','From','To','Items','Amount','Status','Action'].map((h, i) => (
                      <th key={i} style={{ padding: '10px 14px', fontSize: 9, fontWeight: 800, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: i > 4 ? (i === 5 ? 'right' : 'center') : 'left', borderBottom: '2px solid rgba(13,148,136,0.1)', whiteSpace: 'nowrap' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {transfers.map(t => (
                    <tr key={t.id} style={{ borderBottom: '1px solid rgba(13,148,136,0.06)', cursor: 'pointer' }}
                      onClick={() => navigate(`/site-transfers/${t.id}`)} data-testid={`transfer-row-${t.id}`}
                      onMouseEnter={e => e.currentTarget.style.background = 'rgba(13,148,136,0.03)'}
                      onMouseLeave={e => e.currentTarget.style.background = ''}>
                      <td style={{ padding: '10px 14px', fontFamily: 'monospace', color: '#0d9488', fontWeight: 700 }}>{t.transfer_no}</td>
                      <td style={{ padding: '10px 14px', color: '#64748b' }}>{formatDate(t.transfer_date)}</td>
                      <td style={{ padding: '10px 14px', color: '#334155', fontWeight: 600 }}>{t.source_site_name}</td>
                      <td style={{ padding: '10px 14px', color: '#334155', fontWeight: 600 }}>{t.destination_site_name}</td>
                      <td style={{ padding: '10px 14px', color: '#64748b' }}>{(t.line_items || []).length} item{(t.line_items || []).length === 1 ? '' : 's'}</td>
                      <td style={{ padding: '10px 14px', textAlign: 'right', fontWeight: 700, color: '#0f172a' }}>{formatCurrency(t.total_amount)}</td>
                      <td style={{ padding: '10px 14px', textAlign: 'center' }}><StatusBadge status={t.status} />{t.checked_status === 'rejected' && <div><CheckStatusText status="rejected" testId={`transfer-rejected-${t.id}`} /></div>}</td>
                      <td style={{ padding: '10px 14px', textAlign: 'center' }}>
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
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 16px', borderTop: '1px solid rgba(13,148,136,0.08)', fontSize: 11, color: '#64748b' }}>
                <span>Page {pagination.page} of {pagination.pages} ({pagination.total} total)</span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <Button size="sm" variant="outline" disabled={pagination.page <= 1} onClick={() => setPagination(p => ({ ...p, page: p.page - 1 }))}><ChevronLeft className="w-4 h-4" /></Button>
                  <Button size="sm" variant="outline" disabled={pagination.page >= pagination.pages} onClick={() => setPagination(p => ({ ...p, page: p.page + 1 }))}><ChevronRight className="w-4 h-4" /></Button>
                </div>
              </div>
            )}
          </FloatCard>
        )}
      </div>
    </div>
  );
};

export default SiteTransfersPage;
