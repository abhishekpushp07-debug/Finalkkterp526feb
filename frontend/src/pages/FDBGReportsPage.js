import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { Landmark, Shield, ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter, FileSpreadsheet, FileText } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { FloatCard, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import axios from '../services/managedAxios';
import { SourcePositionReport } from '../components/reports/SourcePositionReport';
import { SectionReportView } from '../components/reports/SectionReportView';
import { registerView } from '../components/reports/registerReportConfig';
import { useOpenParam } from '../hooks/useOpenParam';
import { IntentBar } from '../components/fdbg/BreakIntent';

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
  const [filters, setFilters] = useState({ date_from: '', date_to: '', site_ids: '', purpose_ids: '' });
  const [purposes, setPurposes] = useState([]);
  const isBgReport = rpt => Number(rpt?.id) >= 4;

  useEffect(() => { api.get('/api/fd-bg-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed')); }, []);
  useEffect(() => { api.get('/api/fd-bg/purposes').then(r => setPurposes(r.data.purposes || [])).catch(() => setPurposes([])); }, []);

  const loadReport = useCallback(async (rpt) => {
    setLoading(true); setData(null);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      if (filters.site_ids) params.site_ids = filters.site_ids;
      ['amount_min', 'amount_max', 'keyword'].forEach(key => { if (filters[key] !== '' && filters[key] != null) params[key] = filters[key]; });
      if (isBgReport(rpt) && filters.purpose_ids) params.purpose_ids = filters.purpose_ids;
      const r = await api.get(`/api/fd-bg-reports${rpt.endpoint}`, { params });
      setData(r.data);
    } catch (error) { toast.error(error.response?.data?.detail || 'Failed to load report'); }
    finally { setLoading(false); }
  }, [filters]);

  const select = (rpt) => { setActive(rpt); loadReport(rpt); };
  useOpenParam(catalog, id => { const rpt = catalog.reports.find(r => String(r.id) === id); if (rpt) select(rpt); });
  const handleExport = async (format) => {
    if (!data || !active) return;
    try { const r = await api.post('/api/export/report', { report_name: active.name, data, format }, { responseType: 'blob' }); const url = window.URL.createObjectURL(new Blob([r.data])); const a = document.createElement('a'); a.href = url; a.download = `${active.name.replace(/\s+/g, '_')}.${format === 'excel' ? 'xlsx' : 'pdf'}`; a.click(); toast.success('Exported'); } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>;

  if (active) return (
    <ReportShell inset wide={Boolean(registerView(data))} title="FD & BG Reports" palette={PALETTE[6]} breadcrumbs={['Reports', 'FD & BG Reports']} testId="fdbg-report-detail" icon={Landmark}>
      <FloatCard bg="linear-gradient(145deg,#f0f9ff,#e0f2fe)" accent={PAL.accent} shadow={PAL.shadow}>
        <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button onClick={() => { setActive(null); setData(null); }} style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }}>
              <ArrowLeft style={{ width: 15, height: 15, color: '#64748b' }} />
            </button>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${active.id <= 3 ? '#0891b2' : '#7c3aed'},rgba(${PAL.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              {active.id <= 3 ? <Landmark style={{ width: 18, height: 18, color: '#fff' }} /> : <Shield style={{ width: 18, height: 18, color: '#fff' }} />}
            </div>
            <div>
              <h1 style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{active.name}</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{active.description}</p>
            </div>
          </div>
          {data && (
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={() => handleExport('excel')} style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 10, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.25)' }}>
                <FileSpreadsheet style={{ width: 13, height: 13 }} />Excel
              </button>
              <button onClick={() => handleExport('pdf')} style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 10, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.25)' }}>
                <FileText style={{ width: 13, height: 13 }} />PDF
              </button>
            </div>
          )}
        </div>
      </FloatCard>

        {/* ReportFilterPanel — Site + Date only (FD/BG are bank instruments, no party filter) */}
        <ReportFilterPanel
          sites={(sites || [])}
          selectedSites={filters.site_ids ? filters.site_ids.split(',').filter(Boolean) : []}
          onSitesChange={v => setFilters(f => ({...f, site_ids: v.join(',')}))}
          showParty={false}
          showDate={true}
          dateFrom={filters.date_from}
          dateTo={filters.date_to}
          onDateFromChange={v => setFilters(f => ({...f, date_from: v}))}
          onDateToChange={v => setFilters(f => ({...f, date_to: v}))}
          onApply={() => loadReport(active)}
          palette={PALETTE[6]}
          testId="fdbg-report-filter-panel"
        />

      {isBgReport(active) && purposes.length > 0 && <div className="flex flex-wrap items-end gap-3" data-testid="fdbg-purpose-filter">
        <div style={{ minWidth: 220 }}>
          <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>BG Purpose</label>
          <MultiSelectDropdown options={[...purposes.map(p => ({ value: p.id, label: p.name })), { value: 'none', label: 'No purpose (old BG)' }]}
            selected={filters.purpose_ids ? filters.purpose_ids.split(',').filter(Boolean) : []} onChange={v => setFilters(f => ({ ...f, purpose_ids: v.join(',') }))}
            placeholder="All purposes" allLabel="All purposes" data-testid="fdbg-purpose-select" />
        </div>
        <Button size="sm" variant="outline" onClick={() => loadReport(active)} data-testid="fdbg-purpose-apply"><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>}

      {active && <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(active)}
        config={[{key:'amount_min',label:'Amount Min',type:'number',placeholder:'Min'},{key:'amount_max',label:'Amount Max',type:'number',placeholder:'Max'},{key:'keyword',label:'Keyword',type:'text',placeholder:'Search...'}]} />}

      {loading ? <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>
        : registerView(data) ? <SectionReportView key={JSON.stringify(data.period) + active.id} view={registerView(data)} data={data} prefix="fdbg" showExport={false} />
        : data?.report_contract === 'source-positions-v165' ? <SourcePositionReport data={data} /> : data ? (
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={PAL.accent} shadow={PAL.shadow}>
          <div style={{ padding: '16px' }}>{Object.entries(data).filter(([k]) => k !== 'report_name').map(([k, v]) => <Section key={k} title={k} data={v} />)}</div>
        </FloatCard>
      ) : null}
    </ReportShell>
  );

  return (
    <ReportShell inset title="FD & BG Reports" subtitle="Fixed Deposit & Bank Guarantee Reports" palette={PALETTE[6]} breadcrumbs={['Reports', 'FD & BG Reports']} testId="fdbg-reports-home" icon={Landmark}>
      <div className="mb-4"><IntentBar /></div>
      <ReportHomeGrid reports={catalog.reports} onSelect={select} testIdPrefix="fdbg-report" />
    </ReportShell>
  );
};
export default FDBGReportsPage;
