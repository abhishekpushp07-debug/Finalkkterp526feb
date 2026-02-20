import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  Package, ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter, FileSpreadsheet, FileText
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import axios from 'axios';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const MultiSelect = ({ label, options, value, onChange, placeholder = "All" }) => {
  const [search, setSearch] = useState('');
  const [open, setOpen] = useState(false);
  const filtered = options.filter(o => o.label.toLowerCase().includes(search.toLowerCase()));
  const selected = value || [];
  const toggle = (id) => {
    const next = selected.includes(id) ? selected.filter(v => v !== id) : [...selected, id];
    onChange(next);
  };
  return (
    <div className="relative">
      <label className="text-xs text-slate-500 block mb-1">{label}</label>
      <button type="button" onClick={() => setOpen(!open)} className="w-full h-9 px-3 text-left text-sm border rounded-md bg-white flex items-center justify-between" data-testid={`filter-${label.toLowerCase().replace(/\s+/g,'-')}`}>
        <span className="truncate text-slate-700">{selected.length === 0 ? placeholder : `${selected.length} selected`}</span>
        <ChevronRight className={`w-3 h-3 text-slate-400 transition-transform ${open ? 'rotate-90' : ''}`} />
      </button>
      {open && (
        <div className="absolute z-50 mt-1 w-full bg-white border rounded-lg shadow-lg max-h-56 overflow-hidden">
          <div className="p-2 border-b"><Input className="h-7 text-xs" placeholder="Search..." value={search} onChange={e => setSearch(e.target.value)} /></div>
          <div className="overflow-y-auto max-h-44 p-1">
            {selected.length > 0 && <button onClick={() => onChange([])} className="text-xs text-sky-600 px-2 py-1 hover:bg-sky-50 w-full text-left rounded">Clear all</button>}
            {filtered.map(o => (
              <label key={o.value} className="flex items-center gap-2 px-2 py-1.5 hover:bg-slate-50 rounded cursor-pointer text-sm">
                <input type="checkbox" checked={selected.includes(o.value)} onChange={() => toggle(o.value)} className="rounded border-slate-300" />
                <span className="truncate">{o.label}</span>
              </label>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

const Tile = ({ label, value, isCurrency = true }) => (
  <div className="bg-white border border-slate-200 rounded-lg p-4" data-testid={`tile-${label.toLowerCase().replace(/\s+/g, '-')}`}>
    <p className="text-xs text-slate-500 uppercase tracking-wide font-medium">{label}</p>
    <p className="text-lg font-bold text-slate-900 mt-1">{isCurrency ? formatCurrency(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p>
  </div>
);

const DataTable = ({ data, maxRows = 30 }) => {
  if (!data?.length) return <p className="text-sm text-slate-400 py-4">No data available</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_') && k !== 'party_id' && k !== 'site_id' && k !== 'item_id');
  const display = data.slice(0, maxRows);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="report-data-table">
        <thead><tr className="border-b border-slate-200">{keys.map(k => <th key={k} className="text-left py-2 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">{k.replace(/_/g, ' ')}</th>)}</tr></thead>
        <tbody>
          {display.map((row, i) => (
            <tr key={i} className="border-b border-slate-100 hover:bg-slate-50">
              {keys.map(k => <td key={k} className="py-2 px-3 text-slate-700 whitespace-nowrap">{typeof row[k] === 'number' ? (k.includes('amount') || k.includes('value') || k.includes('cost') || k.includes('total') || k.includes('rate') || k.includes('avg') ? formatCurrency(row[k]) : row[k].toLocaleString('en-IN')) : String(row[k] ?? '')}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
      {data.length > maxRows && <p className="text-xs text-slate-400 mt-2 px-3">Showing {maxRows} of {data.length} rows</p>}
    </div>
  );
};

const Section = ({ title, data }) => {
  const [open, setOpen] = useState(true);
  if (!data || (Array.isArray(data) && data.length === 0)) return null;
  if (typeof data === 'object' && !Array.isArray(data) && Object.keys(data).length === 0) return null;
  return (
    <div className="mb-4">
      <button onClick={() => setOpen(!open)} className="flex items-center gap-2 w-full text-left py-2 px-1 hover:bg-slate-50 rounded">
        {open ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}
        <span className="text-sm font-semibold text-slate-700 uppercase tracking-wide">{title.replace(/_/g, ' ')}</span>
      </button>
      {open && (
        <div className="mt-1 pl-1">
          {Array.isArray(data) ? <DataTable data={data} /> : typeof data === 'object' ? (
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
              {Object.entries(data).map(([k, v]) => <Tile key={k} label={k.replace(/_/g, ' ')} value={v} isCurrency={typeof v === 'number' && (k.includes('amount') || k.includes('value') || k.includes('cost') || k.includes('total'))} />)}
            </div>
          ) : typeof data === 'number' ? (
            <p className="text-lg font-bold text-slate-900">{title.toLowerCase().includes('count') || title.toLowerCase().includes('items') || title.toLowerCase().includes('sites') ? data.toLocaleString('en-IN') : formatCurrency(data)}</p>
          ) : <p className="text-sm text-slate-600">{String(data)}</p>}
        </div>
      )}
    </div>
  );
};

const InventoryReportsNewPage = () => {
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ sites: [], items: [], parties: [], date_from: '', date_to: '' });
  const [items, setItems] = useState([]);
  const [parties, setParties] = useState([]);

  useEffect(() => {
    api.get('/api/inventory-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load'));
    api.get('/api/items').then(r => setItems(r.data?.items || [])).catch(() => {});
    api.get('/api/parties', { params: { party_type: 'supplier' } }).then(r => setParties(r.data?.parties || [])).catch(() => {});
  }, []);

  const loadReport = useCallback(async (rpt) => {
    if (!rpt) return;
    setLoading(true);
    setReportData(null);
    try {
      const params = {};
      if (filters.sites.length) params.sites = filters.sites.join(',');
      if (filters.items.length) params.items = filters.items.join(',');
      if (filters.parties.length) params.parties = filters.parties.join(',');
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const res = await api.get(`/api/inventory-reports${rpt.endpoint}`, { params });
      setReportData(res.data);
    } catch { toast.error('Failed to load report'); }
    finally { setLoading(false); }
  }, [filters]);

  const selectReport = (rpt) => { setActiveReport(rpt); loadReport(rpt); };
  const goBack = () => { setActiveReport(null); setReportData(null); };

  const handleExport = async (format) => {
    if (!reportData || !activeReport) return;
    try {
      const res = await api.post('/api/export/report', { report_name: activeReport.name, data: reportData, format }, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a'); a.href = url;
      a.download = `${activeReport.name.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0,10)}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click(); window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>;

  if (activeReport) {
    return (
      <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }} data-testid="inventory-report-detail">
        <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={goBack} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="report-back-btn"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
            <div className="p-2 rounded-lg bg-gradient-to-br from-emerald-600 to-emerald-800"><Package className="w-5 h-5 text-white" /></div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">{activeReport.name}</h1>
              <p className="text-xs text-slate-500">{activeReport.description}</p>
            </div>
          </div>
          {reportData && (
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => handleExport('excel')} data-testid="export-excel-btn"><FileSpreadsheet className="w-4 h-4 mr-1" />Excel</Button>
              <Button size="sm" variant="outline" onClick={() => handleExport('pdf')} data-testid="export-pdf-btn"><FileText className="w-4 h-4 mr-1" />PDF</Button>
            </div>
          )}
        </div>

        <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-lg p-3" data-testid="inventory-filters">
          <MultiSelect label="Sites" options={(sites || []).map(s => ({ value: s.id, label: s.name }))} value={filters.sites} onChange={v => setFilters(f => ({ ...f, sites: v }))} />
          <MultiSelect label="Items" options={items.map(i => ({ value: i.id, label: i.name }))} value={filters.items} onChange={v => setFilters(f => ({ ...f, items: v }))} />
          <MultiSelect label="Suppliers" options={parties.map(p => ({ value: p.id, label: p.name }))} value={filters.parties} onChange={v => setFilters(f => ({ ...f, parties: v }))} />
          <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
          <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
          <Button size="sm" className="h-9" onClick={() => loadReport(activeReport)} data-testid="apply-filters-btn"><Filter className="w-4 h-4 mr-1" /> Apply</Button>
        </div>
        <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(activeReport)}
          config={[{key:'amount_min',label:'Value Min',type:'number',placeholder:'Min'},{key:'amount_max',label:'Value Max',type:'number',placeholder:'Max'},{key:'keyword',label:'Item / Keyword',type:'text',placeholder:'Search item...'}]} />

        {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div> : reportData ? (
          <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-4" data-testid="report-content">
            {Object.entries(reportData).filter(([k]) => k !== 'report_name').map(([key, value]) => <Section key={key} title={key} data={value} />)}
          </div>
        ) : null}
      </div>
    </div>
    );
  }

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }} data-testid="inventory-reports-home">
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Inventory Reports</h1>
        <p className="text-sm text-slate-500 mt-1">10 dynamic, filterable inventory reports</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {catalog.reports.map(rpt => (
          <button key={rpt.id} onClick={() => selectReport(rpt)} className="text-left p-4 rounded-lg border bg-emerald-50 border-emerald-200 hover:shadow-md transition-all group" data-testid={`inventory-report-card-${rpt.id}`}>
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-mono text-slate-400">#{rpt.id}</span>
              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
            </div>
            <h3 className="font-semibold text-slate-800 text-sm">{rpt.name}</h3>
            <p className="text-xs text-slate-500 mt-1">{rpt.description}</p>
          </button>
        ))}
      </div>
      </div>
    </div>
  );
};

export default InventoryReportsNewPage;
