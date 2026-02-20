import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  ArrowLeftRight, ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter,
  ClipboardList, Building2, Package, TrendingUp, TrendingDown, Percent, Clock, PieChart,
  FileSpreadsheet, FileText, X, RefreshCw
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const ICON_MAP = {
  'clipboard-list': ClipboardList,
  'building-2': Building2,
  'package': Package,
  'trending-up': TrendingUp,
  'trending-down': TrendingDown,
  'percent': Percent,
  'clock': Clock,
  'pie-chart': PieChart,
};

const KPI_COLORS = [
  { bg: 'bg-blue-50', border: 'border-blue-200', icon: 'bg-blue-600', text: 'text-blue-700', accent: 'text-blue-900' },
  { bg: 'bg-emerald-50', border: 'border-emerald-200', icon: 'bg-emerald-600', text: 'text-emerald-700', accent: 'text-emerald-900' },
  { bg: 'bg-amber-50', border: 'border-amber-200', icon: 'bg-amber-600', text: 'text-amber-700', accent: 'text-amber-900' },
  { bg: 'bg-green-50', border: 'border-green-200', icon: 'bg-green-600', text: 'text-green-700', accent: 'text-green-900' },
  { bg: 'bg-red-50', border: 'border-red-200', icon: 'bg-red-600', text: 'text-red-700', accent: 'text-red-900' },
  { bg: 'bg-purple-50', border: 'border-purple-200', icon: 'bg-purple-600', text: 'text-purple-700', accent: 'text-purple-900' },
  { bg: 'bg-orange-50', border: 'border-orange-200', icon: 'bg-orange-600', text: 'text-orange-700', accent: 'text-orange-900' },
  { bg: 'bg-teal-50', border: 'border-teal-200', icon: 'bg-teal-600', text: 'text-teal-700', accent: 'text-teal-900' },
];

const formatVal = (key, val) => {
  if (val === null || val === undefined) return '-';
  if (typeof val === 'number') {
    const moneyKeys = ['value', 'amount', 'income', 'cost', 'impact', 'base_value', 'final_value', 'transferred_value', 'total_value', 'total_income', 'total_cost', 'total_pending_value', 'net_valuation_impact', 'depreciation_impact', 'appreciation_impact', 'avg_transfer_value', 'total_base_value', 'total_final_value', 'net_value', 'sent_value', 'received_value'];
    if (moneyKeys.some(mk => key.includes(mk))) return formatCurrency(val);
    if (key.includes('pct') || key.includes('percent')) return `${val}%`;
    return val.toLocaleString('en-IN');
  }
  return String(val);
};

const DataTable = ({ data, maxRows = 50 }) => {
  if (!data?.length) return <p className="text-sm text-slate-400 py-4 text-center">No data</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_') && k !== 'site_id');
  const display = data.slice(0, maxRows);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="kpi-data-table">
        <thead>
          <tr className="bg-slate-800 text-white">
            {keys.map(k => (
              <th key={k} className="text-left py-2 px-3 text-xs font-semibold uppercase tracking-wider whitespace-nowrap">
                {k.replace(/_/g, ' ')}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {display.map((row, i) => (
            <tr key={i} className="border-b border-slate-100 hover:bg-slate-50/70">
              {keys.map(k => (
                <td key={k} className="py-2 px-3 text-slate-700 whitespace-nowrap text-xs">
                  {formatVal(k, row[k])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {data.length > maxRows && <p className="text-xs text-slate-400 mt-2 px-3">Showing {maxRows} of {data.length}</p>}
    </div>
  );
};

const TileGrid = ({ tiles }) => {
  if (!tiles || typeof tiles !== 'object') return null;
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
      {Object.entries(tiles).map(([k, v]) => (
        <div key={k} className="bg-white border border-slate-200 rounded-lg p-3" data-testid={`kpi-tile-${k}`}>
          <p className="text-[10px] text-slate-500 uppercase tracking-wide font-medium">{k.replace(/_/g, ' ')}</p>
          <p className="text-base font-bold text-slate-900 mt-0.5">{formatVal(k, v)}</p>
        </div>
      ))}
    </div>
  );
};

const SiteTransferKPIPage = () => {
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [filterOpts, setFilterOpts] = useState({ sites: [], items: [], statuses: [] });
  const [activeKPI, setActiveKPI] = useState(null);
  const [kpiData, setKpiData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const [filters, setFilters] = useState({
    date_from: '', date_to: '', source_site_id: '', dest_site_id: '', item_name: '', status: '',
  });

  useEffect(() => {
    api.get('/api/site-transfer-kpi/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load KPI catalog'));
    api.get('/api/site-transfer-kpi/filter-options').then(r => setFilterOpts(r.data)).catch(() => {});
  }, []);

  const loadKPI = useCallback(async (kpi) => {
    if (!kpi) return;
    setLoading(true);
    setKpiData(null);
    try {
      const params = {};
      Object.entries(filters).forEach(([k, v]) => { if (v) params[k] = v; });
      const res = await api.get(`/api/site-transfer-kpi${kpi.endpoint}`, { params });
      setKpiData(res.data);
    } catch { toast.error('Failed to load KPI'); }
    finally { setLoading(false); }
  }, [filters]);

  const selectKPI = (kpi) => { setActiveKPI(kpi); loadKPI(kpi); };
  const goBack = () => { setActiveKPI(null); setKpiData(null); };
  const clearFilters = () => setFilters({ date_from: '', date_to: '', source_site_id: '', dest_site_id: '', item_name: '', status: '' });
  const activeFilterCount = Object.values(filters).filter(v => v).length;

  const handleExport = async (format) => {
    if (!kpiData || !activeKPI) return;
    try {
      const res = await api.post('/api/export/report', { report_name: activeKPI.name, data: kpiData, format }, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a'); a.href = url;
      a.download = `${activeKPI.name.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click(); window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>;

  // ── ADVANCED FILTERS BAR ──
  const FiltersBar = () => (
    <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
      <button
        type="button"
        style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%', padding: '10px 16px', background: 'none', border: 'none', cursor: 'pointer', fontSize: 13 }}
        onClick={() => setShowFilters(!showFilters)}
        data-testid="kpi-filters-toggle"
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Filter style={{ width: 14, height: 14, color: '#94a3b8' }} />
          <span style={{ fontWeight: 700, color: '#334155' }}>Advanced Filters</span>
          {activeFilterCount > 0 && (
            <span style={{ padding: '2px 8px', borderRadius: 20, background: 'rgba(13,148,136,0.1)', color: '#0d9488', fontSize: 10, fontWeight: 700 }}>{activeFilterCount}</span>
          )}
        </div>
        {showFilters ? <ChevronDown style={{ width: 14, height: 14, color: '#94a3b8' }} /> : <ChevronRight style={{ width: 14, height: 14, color: '#94a3b8' }} />}
      </button>
      {showFilters && (
        <div style={{ padding: '0 16px 16px', borderTop: '1px solid #f1f5f9' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, marginTop: 12 }}>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Date From</label>
              <input type="date" style={{ width: '100%', height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} data-testid="filter-date-from" />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Date To</label>
              <input type="date" style={{ width: '100%', height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} data-testid="filter-date-to" />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Source Site</label>
              <MultiSelectDropdown options={filterOpts.sites} selected={filters.source_site_id ? [filters.source_site_id] : []} onChange={v => setFilters(f => ({ ...f, source_site_id: v.length === 1 ? v[0] : '' }))} placeholder="All Sites" allLabel="All Sites" data-testid="filter-source-site" />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Destination Site</label>
              <MultiSelectDropdown options={filterOpts.sites} selected={filters.dest_site_id ? [filters.dest_site_id] : []} onChange={v => setFilters(f => ({ ...f, dest_site_id: v.length === 1 ? v[0] : '' }))} placeholder="All Sites" allLabel="All Sites" data-testid="filter-dest-site" />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Item</label>
              <MultiSelectDropdown options={filterOpts.items} selected={filters.item_name ? [filters.item_name] : []} onChange={v => setFilters(f => ({ ...f, item_name: v.length === 1 ? v[0] : '' }))} placeholder="All Items" allLabel="All Items" data-testid="filter-item" />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Status</label>
              <MultiSelectDropdown options={filterOpts.statuses} selected={filters.status ? [filters.status] : []} onChange={v => setFilters(f => ({ ...f, status: v.length === 1 ? v[0] : '' }))} placeholder="All Statuses" allLabel="All" data-testid="filter-status" />
              <Input type="date" className="h-8 text-xs" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} data-testid="filter-date-to" />
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Source Site</label>
              <Select value={filters.source_site_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, source_site_id: v === 'all' ? '' : v }))}>
                <SelectTrigger className="h-8 text-xs" data-testid="filter-source-site"><SelectValue placeholder="All" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Sites</SelectItem>
                  {filterOpts.sites.map(s => <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Destination Site</label>
              <Select value={filters.dest_site_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, dest_site_id: v === 'all' ? '' : v }))}>
                <SelectTrigger className="h-8 text-xs" data-testid="filter-dest-site"><SelectValue placeholder="All" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Sites</SelectItem>
                  {filterOpts.sites.map(s => <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Item</label>
              <Select value={filters.item_name || 'all'} onValueChange={v => setFilters(f => ({ ...f, item_name: v === 'all' ? '' : v }))}>
                <SelectTrigger className="h-8 text-xs" data-testid="filter-item"><SelectValue placeholder="All Items" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Items</SelectItem>
                  {filterOpts.items.map(i => <SelectItem key={i.value} value={i.value}>{i.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Status</label>
              <Select value={filters.status || 'all'} onValueChange={v => setFilters(f => ({ ...f, status: v === 'all' ? '' : v }))}>
                <SelectTrigger className="h-8 text-xs" data-testid="filter-status"><SelectValue placeholder="All" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Statuses</SelectItem>
                  {filterOpts.statuses.map(s => <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button size="sm" variant="ghost" className="h-7 text-xs" onClick={clearFilters} data-testid="clear-filters-btn">
              <X className="w-3 h-3 mr-1" />Clear All
            </Button>
            {activeKPI && (
              <Button size="sm" className="h-7 text-xs bg-teal-600 hover:bg-teal-700" onClick={() => loadKPI(activeKPI)} data-testid="apply-filters-btn">
                <RefreshCw className="w-3 h-3 mr-1" />Apply & Refresh
              </Button>
            )}
          </div>
        </div>
      )}
    </div>
  );

  // ── KPI DETAIL VIEW ──
  if (activeKPI) {
    const color = KPI_COLORS[(activeKPI.id - 1) % KPI_COLORS.length];
    return (
      <div className="space-y-4" data-testid="kpi-detail-view">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={goBack} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="kpi-back-btn">
              <ArrowLeft className="w-5 h-5 text-slate-600" />
            </button>
            <div className={`p-2 rounded-lg ${color.icon}`}>
              {React.createElement(ICON_MAP[activeKPI.icon] || ClipboardList, { className: "w-5 h-5 text-white" })}
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">{activeKPI.name}</h1>
              <p className="text-xs text-slate-500">{activeKPI.description}</p>
            </div>
          </div>
          {kpiData && (
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => handleExport('excel')} data-testid="kpi-export-excel">
                <FileSpreadsheet className="w-4 h-4 mr-1" />Excel
              </Button>
              <Button size="sm" variant="outline" onClick={() => handleExport('pdf')} data-testid="kpi-export-pdf">
                <FileText className="w-4 h-4 mr-1" />PDF
              </Button>
            </div>
          )}
        </div>

        <FiltersBar />

        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>
        ) : kpiData ? (
          <div className="space-y-4">
            {/* Tiles */}
            {kpiData.tiles && <TileGrid tiles={kpiData.tiles} />}

            {/* Data sections */}
            {Object.entries(kpiData).filter(([k]) => !['kpi_name', 'tiles', 'note'].includes(k)).map(([key, value]) => {
              if (!value || (Array.isArray(value) && value.length === 0)) return null;
              return (
                <div key={key} className="bg-white border border-slate-200 rounded-xl overflow-hidden">
                  <div className="px-4 py-3 border-b border-slate-100 bg-slate-50">
                    <h3 className="text-sm font-semibold text-slate-700 uppercase tracking-wide">
                      {key.replace(/_/g, ' ')}
                      {Array.isArray(value) && <span className="ml-2 text-xs font-normal text-slate-400">({value.length} rows)</span>}
                    </h3>
                  </div>
                  <div className="p-2">
                    {Array.isArray(value) ? <DataTable data={value} /> : typeof value === 'object' ? <TileGrid tiles={value} /> : (
                      <p className="text-sm text-slate-600 px-3 py-2">{String(value)}</p>
                    )}
                  </div>
                </div>
              );
            })}

            {kpiData.note && (
              <p className="text-xs text-slate-400 italic border-t border-slate-200 pt-2 px-1">{kpiData.note}</p>
            )}
          </div>
        ) : null}
      </div>
    );
  }

  // ── KPI GRID HOME ──
  return (
    <div className="space-y-5" data-testid="kpi-home">
      <div>
        <div className="flex items-center gap-3 mb-1">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600">
            <ArrowLeftRight className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Transfer KPI Dashboard</h1>
            <p className="text-sm text-slate-500">8 key performance indicators for site-to-site transfers</p>
          </div>
        </div>
      </div>

      <FiltersBar />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {catalog.kpis.map((kpi, idx) => {
          const color = KPI_COLORS[idx % KPI_COLORS.length];
          const IconComp = ICON_MAP[kpi.icon] || ClipboardList;
          return (
            <button
              key={kpi.id}
              onClick={() => selectKPI(kpi)}
              className={`text-left p-4 rounded-xl border ${color.bg} ${color.border} hover:shadow-lg transition-all group cursor-pointer`}
              data-testid={`kpi-card-${kpi.id}`}
            >
              <div className="flex items-center justify-between mb-3">
                <div className={`p-2 rounded-lg ${color.icon}`}>
                  <IconComp className="w-4 h-4 text-white" />
                </div>
                <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
              </div>
              <h3 className={`font-bold text-sm ${color.accent}`}>{kpi.name}</h3>
              <p className="text-xs text-slate-500 mt-1 leading-relaxed">{kpi.description}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
};

export default SiteTransferKPIPage;
