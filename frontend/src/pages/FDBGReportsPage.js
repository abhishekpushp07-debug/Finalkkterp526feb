import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { Landmark, Shield, ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter, FileSpreadsheet, FileText } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { FloatCard, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const PAL = PALETTE[6]; // cyan for FD/BG

const Tile = ({ label, value, isCurrency = true }) => (
  <FloatCard bg={PAL.bg} accent={PAL.accent} shadow={PAL.shadow}>
    <div style={{ padding: '10px 12px' }}><p style={{ fontSize: 9, color: PAL.accent, textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 800, margin: '0 0 3px' }}>{label}</p><p style={{ fontSize: 15, fontWeight: 900, color: '#0f172a', margin: 0 }}>{isCurrency ? formatCurrency(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p></div>
  </FloatCard>
);
const DataTable = ({ data }) => {
  if (!data?.length) return <p className="text-sm text-slate-400 py-4">No data</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_') && k !== 'id');
  return (<div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="border-b">{keys.map(k => <th key={k} className="text-left py-2 px-3 text-xs font-semibold text-slate-500 uppercase whitespace-nowrap">{k.replace(/_/g, ' ')}</th>)}</tr></thead><tbody>{data.slice(0, 50).map((row, i) => (<tr key={i} className="border-b border-slate-100 hover:bg-slate-50">{keys.map(k => <td key={k} className="py-2 px-3 text-slate-700 whitespace-nowrap">{typeof row[k] === 'number' ? (k.includes('amount') || k.includes('principal') || k.includes('charge') || k.includes('total') || k.includes('cost') || k.includes('value') || k.includes('commission') || k.includes('receivable') || k.includes('received') || k.includes('pending') || k.includes('receipt') || k.includes('bill') || k.includes('in_close') || k.includes('out_create') || k.includes('created') || k.includes('closed') || k.includes('blocked') || k.includes('net') ? formatCurrency(row[k]) : row[k].toLocaleString('en-IN')) : String(row[k] ?? '')}</td>)}</tr>))}</tbody></table></div>);
};
const Section = ({ title, data }) => {
  const [open, setOpen] = useState(true);
  if (!data || (Array.isArray(data) && !data.length)) return null;
  return (<div className="mb-4"><button onClick={() => setOpen(!open)} className="flex items-center gap-2 w-full text-left py-2 px-1 hover:bg-slate-50 rounded">{open ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}<span className="text-sm font-semibold text-slate-700 uppercase tracking-wide">{title.replace(/_/g, ' ')}</span></button>{open && <div className="mt-1 pl-1">{Array.isArray(data) ? <DataTable data={data} /> : typeof data === 'object' ? <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">{Object.entries(data).map(([k, v]) => <Tile key={k} label={k.replace(/_/g, ' ')} value={v} isCurrency={typeof v === 'number'} />)}</div> : <p>{String(data)}</p>}</div>}</div>);
};

const FDBGReportsPage = () => {
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [active, setActive] = useState(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ date_from: '', date_to: '', site_ids: '' });

  useEffect(() => { api.get('/api/fd-bg-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed')); }, []);

  const loadReport = useCallback(async (rpt) => {
    setLoading(true); setData(null);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      if (filters.site_ids) params.site_ids = filters.site_ids;
      const r = await api.get(`/api/fd-bg-reports${rpt.endpoint}`, { params });
      setData(r.data);
    } catch { toast.error('Failed'); }
    finally { setLoading(false); }
  }, [filters]);

  const select = (rpt) => { setActive(rpt); loadReport(rpt); };
  const handleExport = async (format) => {
    if (!data || !active) return;
    try { const r = await api.post('/api/export/report', { report_name: active.name, data, format }, { responseType: 'blob' }); const url = window.URL.createObjectURL(new Blob([r.data])); const a = document.createElement('a'); a.href = url; a.download = `${active.name.replace(/\s+/g, '_')}.${format === 'excel' ? 'xlsx' : 'pdf'}`; a.click(); toast.success('Exported'); } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>;
  if (active) return (
    <div className="space-y-4" data-testid="fdbg-report-detail">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3"><button onClick={() => { setActive(null); setData(null); }} className="p-1.5 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button><div className="p-2 rounded-lg bg-gradient-to-br from-cyan-600 to-violet-700">{active.id <= 3 ? <Landmark className="w-5 h-5 text-white" /> : <Shield className="w-5 h-5 text-white" />}</div><div><h1 className="text-lg font-bold text-slate-900">{active.name}</h1><p className="text-xs text-slate-500">{active.description}</p></div></div>
        {data && <div className="flex gap-2"><Button size="sm" variant="outline" onClick={() => handleExport('excel')}><FileSpreadsheet className="w-4 h-4 mr-1" />Excel</Button><Button size="sm" variant="outline" onClick={() => handleExport('pdf')}><FileText className="w-4 h-4 mr-1" />PDF</Button></div>}
      </div>
      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-lg p-3">
        <div><label className="text-xs text-slate-500 block mb-1">Site</label><Select value={filters.site_ids || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_ids: v === 'all' ? '' : v }))}><SelectTrigger className="w-[160px] h-9"><SelectValue placeholder="All" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
        <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
        <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
        <Button size="sm" className="h-9" onClick={() => loadReport(active)}><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>
      {active && <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(active)}
        config={[{key:'amount_min',label:'Amount Min',type:'number',placeholder:'Min'},{key:'amount_max',label:'Amount Max',type:'number',placeholder:'Max'},{key:'keyword',label:'Keyword',type:'text',placeholder:'Search...'}]} />}
      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : data ? <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-4">{Object.entries(data).filter(([k]) => k !== 'report_name').map(([k, v]) => <Section key={k} title={k} data={v} />)}</div> : null}
    </div>
  );
  return (
    <div className="space-y-6" data-testid="fdbg-reports-home">
      <div><h1 className="text-2xl font-bold text-slate-900">FD & BG Reports</h1><p className="text-sm text-slate-500 mt-1">{catalog.total_reports} reports</p></div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">{catalog.reports.map(rpt => (
        <button key={rpt.id} onClick={() => select(rpt)} className={`text-left p-4 rounded-lg border hover:shadow-md transition-all group ${rpt.id <= 3 ? 'bg-cyan-50 border-cyan-200' : 'bg-violet-50 border-violet-200'}`} data-testid={`fdbg-report-card-${rpt.id}`}>
          <div className="flex items-center justify-between mb-2"><span className="text-xs font-mono text-slate-400">#{rpt.id}</span><ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" /></div>
          <h3 className="font-semibold text-slate-800 text-sm">{rpt.name}</h3><p className="text-xs text-slate-500 mt-1">{rpt.description}</p>
        </button>))}</div>
    </div>
  );
};
export default FDBGReportsPage;
