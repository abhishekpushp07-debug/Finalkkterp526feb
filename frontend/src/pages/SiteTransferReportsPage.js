import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  ArrowLeftRight, ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter, FileSpreadsheet, FileText
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { FloatCard, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const PAL = PALETTE[0]; // teal for site transfers

const Tile = ({ label, value, isCurrency = true }) => (
  <FloatCard bg={PAL.bg} accent={PAL.accent} shadow={PAL.shadow}>
    <div style={{ padding: '10px 12px' }} data-testid={`tile-${label.toLowerCase().replace(/\s+/g, '-')}`}>
      <p style={{ fontSize: 9, color: PAL.accent, textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 800, margin: '0 0 3px' }}>{label}</p>
      <p style={{ fontSize: 15, fontWeight: 900, color: '#0f172a', margin: 0 }}>{isCurrency ? formatCurrency(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p>
    </div>
  </FloatCard>
);

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const Tile = ({ label, value, isCurrency = true }) => (
  <div className="bg-white border border-slate-200 rounded-lg p-4" data-testid={`tile-${label.toLowerCase().replace(/\s+/g, '-')}`}>
    <p className="text-xs text-slate-500 uppercase tracking-wide font-medium">{label}</p>
    <p className="text-lg font-bold text-slate-900 mt-1">{isCurrency ? formatCurrency(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p>
  </div>
);

const DataTable = ({ data, maxRows = 30 }) => {
  if (!data?.length) return <p className="text-sm text-slate-400 py-4">No data available</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_') && k !== 'party_id' && k !== 'site_id' && k !== 'transfer_id');
  const display = data.slice(0, maxRows);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="report-data-table">
        <thead><tr className="border-b border-slate-200">{keys.map(k => <th key={k} className="text-left py-2 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">{k.replace(/_/g, ' ')}</th>)}</tr></thead>
        <tbody>
          {display.map((row, i) => (
            <tr key={i} className="border-b border-slate-100 hover:bg-slate-50">
              {keys.map(k => <td key={k} className="py-2 px-3 text-slate-700 whitespace-nowrap">{typeof row[k] === 'number' ? (k.includes('amount') || k.includes('value') || k.includes('cost') || k.includes('total') || k.includes('income') || k.includes('expense') || k.includes('impact') ? formatCurrency(row[k]) : row[k].toLocaleString('en-IN')) : String(row[k] ?? '')}</td>)}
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
              {Object.entries(data).map(([k, v]) => <Tile key={k} label={k.replace(/_/g, ' ')} value={v} isCurrency={typeof v === 'number' && (k.includes('amount') || k.includes('value') || k.includes('cost') || k.includes('total') || k.includes('income') || k.includes('expense'))} />)}
            </div>
          ) : typeof data === 'number' ? (
            <p className="text-lg font-bold text-slate-900">{formatCurrency(data)}</p>
          ) : <p className="text-sm text-slate-600">{String(data)}</p>}
        </div>
      )}
    </div>
  );
};

const SiteTransferReportsPage = () => {
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ date_from: '', date_to: '' });

  useEffect(() => {
    api.get('/api/site-transfer-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load catalog'));
  }, []);

  const loadReport = useCallback(async (rpt) => {
    if (!rpt) return;
    setLoading(true);
    setReportData(null);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const res = await api.get(`/api/site-transfer-reports${rpt.endpoint}`, { params });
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
      a.download = `${activeReport.name.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click(); window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>;

  if (activeReport) {
    return (
      <div className="space-y-4" data-testid="site-transfer-report-detail">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={goBack} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="report-back-btn"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
            <div className="p-2 rounded-lg bg-gradient-to-br from-teal-600 to-cyan-700"><ArrowLeftRight className="w-5 h-5 text-white" /></div>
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

        <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-lg p-3" data-testid="report-filters">
          <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
          <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
          <Button size="sm" className="h-9" onClick={() => loadReport(activeReport)} data-testid="apply-filters-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
        </div>
        <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(activeReport)}
          config={[{key:'checked_status',label:'Status',type:'select',options:[{value:'pending',label:'Pending'},{value:'dispatched',label:'Dispatched'},{value:'received',label:'Received'},{value:'closed',label:'Closed'}]},{key:'keyword',label:'Keyword',type:'text',placeholder:'Search transfer...'}]} />

        {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div> : reportData ? (
          <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-4" data-testid="report-content">
            {Object.entries(reportData).filter(([k]) => k !== 'report_name' && k !== 'note').map(([key, value]) => <Section key={key} title={key} data={value} />)}
            {reportData.note && <p className="text-xs text-slate-400 italic border-t border-slate-200 pt-2">{reportData.note}</p>}
          </div>
        ) : null}
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="site-transfer-reports-home">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Site-to-Site Reports</h1>
        <p className="text-sm text-slate-500 mt-1">{catalog.total_reports} reports for internal material movement</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {catalog.reports.map(rpt => (
          <button key={rpt.id} onClick={() => selectReport(rpt)} className="text-left p-4 rounded-lg border bg-teal-50 border-teal-200 hover:shadow-md transition-all group" data-testid={`st-report-card-${rpt.id}`}>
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
  );
};

export default SiteTransferReportsPage;
