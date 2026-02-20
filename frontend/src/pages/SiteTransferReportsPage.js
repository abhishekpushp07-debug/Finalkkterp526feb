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
  const [filters, setFilters] = useState({ date_from: '', date_to: '', site_ids_arr: [] });

  useEffect(() => {
    api.get('/api/site-transfer-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load catalog'));
  }, []);

  const loadReport = useCallback(async (rpt) => {
    if (!rpt) return; setLoading(true); setReportData(null);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      if (filters.site_ids_arr.length) params.site_ids = filters.site_ids_arr.join(',');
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

  if (!catalog) return <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>;

  if (activeReport) {
    return (
      <PageWrapperWide data-testid="site-transfer-report-detail">
        <FloatCard bg="linear-gradient(145deg,#f0fdfa,#ccfbf1)" accent={PAL.accent} shadow={PAL.shadow}>
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <button onClick={goBack} style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }} data-testid="report-back-btn"><ArrowLeft style={{ width: 15, height: 15, color: '#64748b' }} /></button>
              <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${PAL.accent},rgba(${PAL.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><ArrowLeftRight style={{ width: 18, height: 18, color: '#fff' }} /></div>
              <div><h1 style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{activeReport.name}</h1><p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{activeReport.description}</p></div>
            </div>
            {reportData && (
              <div style={{ display: 'flex', gap: 8 }}>
                <button onClick={() => handleExport('excel')} data-testid="export-excel-btn" style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 10, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.25)' }}><FileSpreadsheet style={{ width: 13, height: 13 }} />Excel</button>
                <button onClick={() => handleExport('pdf')} data-testid="export-pdf-btn" style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 10, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.25)' }}><FileText style={{ width: 13, height: 13 }} />PDF</button>
              </div>
            )}
          </div>
        </FloatCard>
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139" style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }} data-testid="report-filters">
            <div style={{ minWidth: 160 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Site</label>
              <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={filters.site_ids_arr} onChange={v => setFilters(f => ({ ...f, site_ids_arr: v }))} placeholder="All Sites" allLabel="All Sites" data-testid="filter-site" />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>From</label>
              <input type="date" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>To</label>
              <input type="date" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
            <button onClick={() => loadReport(activeReport)} data-testid="apply-filters-btn" style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: PAL.accent, borderRadius: 8, cursor: 'pointer', background: `rgba(${PAL.shadow},0.08)`, border: `1px solid rgba(${PAL.shadow},0.2)`, marginTop: 20 }}>
              <Filter style={{ width: 13, height: 13 }} />Apply
            </button>
          </div>
        </FloatCard>
        <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(activeReport)}
          config={[{key:'checked_status',label:'Status',type:'select',options:[{value:'pending',label:'Pending'},{value:'dispatched',label:'Dispatched'},{value:'received',label:'Received'},{value:'closed',label:'Closed'}]},{key:'keyword',label:'Keyword',type:'text',placeholder:'Search transfer...'}]} />
        {loading ? <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>
          : reportData ? (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={PAL.accent} shadow={PAL.shadow}>
            <div style={{ padding: '16px' }} data-testid="report-content">
              {Object.entries(reportData).filter(([k]) => k !== 'report_name' && k !== 'note').map(([key, value]) => <Section key={key} title={key} data={value} />)}
              {reportData.note && <p style={{ fontSize: 10, color: '#94a3b8', fontStyle: 'italic', borderTop: '1px solid #f1f5f9', paddingTop: 8, marginTop: 8 }}>{reportData.note}</p>}
            </div>
          </FloatCard>
        ) : null}
      </PageWrapperWide>
    );
  }

  return (
    <PageWrapperWide data-testid="site-transfer-reports-home">
      <FloatCard bg="linear-gradient(145deg,#f0fdfa,#ccfbf1)" accent={PAL.accent} shadow={PAL.shadow}>
        <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ width: 44, height: 44, borderRadius: 12, background: `linear-gradient(135deg,${PAL.accent},rgba(${PAL.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><ArrowLeftRight style={{ width: 20, height: 20, color: '#fff' }} /></div>
          <div>
            <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Site-to-Site Reports</h1>
            <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{catalog.total_reports} reports for internal material movement</p>
          </div>
        </div>
      </FloatCard>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
        {catalog.reports.map((rpt, i) => {
          const pal = PALETTE[i % PALETTE.length];
          return (
            <FloatCard key={rpt.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow} onClick={() => selectReport(rpt)} data-testid={`st-report-card-${rpt.id}`}>
              <div style={{ padding: '14px 16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                  <span style={{ fontSize: 9, fontFamily: 'monospace', color: '#94a3b8' }}>#{rpt.id}</span>
                  <ChevronRight style={{ width: 14, height: 14, color: pal.accent }} />
                </div>
                <h3 style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: '0 0 4px' }}>{rpt.name}</h3>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: 0, lineHeight: 1.4 }}>{rpt.description}</p>
              </div>
            </FloatCard>
          );
        })}
      </div>
    </PageWrapperWide>
  );
};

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
