import React, { useState, useEffect, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { SourcePositionReport } from '../components/reports/SourcePositionReport';
import { useSite } from '../context/SiteContext';
import { formatReportMoney as formatCurrency } from '../services/reportMoney';
import {
  ArrowLeftRight, ChevronRight, ChevronDown, Loader2, FileSpreadsheet, FileText
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { FloatCard, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import axios from '../services/managedAxios';
import { todayIST } from '../utils/istDate';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const PAL = PALETTE[0]; // teal for site transfers
const TRANSFER_STATUSES = [
  { value: 'pending', label: 'Requested / Approved' },
  { value: 'in_transit', label: 'In Transit' },
  { value: 'received', label: 'Received' },
  { value: 'cancelled', label: 'Cancelled' },
];

const Tile = ({ label, value, isCurrency = true }) => (
  <FloatCard bg={PAL.bg} accent={PAL.accent} shadow={PAL.shadow}>
    <div style={{ padding: '10px 12px' }} data-testid={`tile-${label.toLowerCase().replace(/\s+/g, '-')}`}>
      <p style={{ fontSize: 9, color: PAL.accent, textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 800, margin: '0 0 3px' }}>{label}</p>
      <p style={{ fontSize: 15, fontWeight: 900, color: '#0f172a', margin: 0 }}>{isCurrency ? formatCurrency(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p>
    </div>
  </FloatCard>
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
  const [filters, setFilters] = useState({ date_from: '', date_to: '', site_ids_arr: [], checked_status: '', keyword: '', source_sites: '', dest_sites: '' });
  const [searchParams, setSearchParams] = useSearchParams();
  const [linked, setLinked] = useState(null);   // opened from a Current Status site-transfer line

  useEffect(() => {
    api.get('/api/site-transfer-reports/catalog').then(r => {
      setCatalog(r.data);
      const rpt = r.data.reports.find(x => x.endpoint === `/${searchParams.get('report')}`);
      if (!rpt) return;
      setFilters(f => ({ ...f, date_from: searchParams.get('date_from') || '', date_to: searchParams.get('date_to') || '',
        source_sites: searchParams.get('source_sites') || '', dest_sites: searchParams.get('dest_sites') || '' }));
      setLinked(rpt);
    }).catch(() => toast.error('Failed to load catalog'));
  }, [searchParams]);

  const loadReport = useCallback(async (rpt, f = filters) => {
    if (!rpt) return; setLoading(true); setReportData(null);
    try {
      const params = {};
      if (f.date_from) params.date_from = f.date_from;
      if (f.date_to) params.date_to = f.date_to;
      if (f.site_ids_arr.length) params.site_ids = f.site_ids_arr.join(',');
      if (f.checked_status && f.checked_status !== 'all') params.checked_status = f.checked_status;
      if (f.keyword?.trim()) params.keyword = f.keyword.trim();
      if (f.source_sites) params.source_sites = f.source_sites;
      if (f.dest_sites) params.dest_sites = f.dest_sites;
      const res = await api.get(`/api/site-transfer-reports${rpt.endpoint}`, { params });
      setReportData(res.data);
    } catch { toast.error('Failed to load report'); }
    finally { setLoading(false); }
  }, [filters]);

  const selectReport = useCallback((rpt) => { setActiveReport(rpt); loadReport(rpt); }, [loadReport]);
  useEffect(() => { if (linked) { selectReport(linked); setLinked(null); } }, [linked, selectReport]);
  const pairNames = [...new Set(`${filters.source_sites || ''},${filters.dest_sites || ''}`.split(',').filter(Boolean))].map(id => (sites || []).find(x => x.id === id)?.name || 'Site');
  const clearPair = () => {
    const next = { ...filters, source_sites: '', dest_sites: '' };
    setFilters(next);
    const kept = new URLSearchParams(searchParams);   // keep the report and dates; a refresh / Back does not bring the pair back
    kept.delete('source_sites');
    kept.delete('dest_sites');
    setSearchParams(kept, { replace: true });
    loadReport(activeReport, next);
  };
  const goBack = () => { setActiveReport(null); setReportData(null); };

  const handleExport = async (format) => {
    if (!reportData || !activeReport) return;
    try {
      const res = await api.post('/api/export/report', { report_name: activeReport.name, data: reportData, format, readable: true }, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a'); a.href = url;
      a.download = `${activeReport.name.replace(/\s+/g, '_')}_${todayIST()}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click(); window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>;

  if (activeReport) {
    return (
      <ReportShell inset title={activeReport.name} subtitle={activeReport.description} palette={PALETTE[0]} breadcrumbs={['Reports', 'Site Transfer Reports']} testId="site-transfer-report-detail" icon={ArrowLeftRight} onBack={goBack}
        actions={reportData && <>
          <button onClick={() => handleExport('excel')} data-testid="export-excel-btn" style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 10, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.25)' }}><FileSpreadsheet style={{ width: 13, height: 13 }} />Excel</button>
          <button onClick={() => handleExport('pdf')} data-testid="export-pdf-btn" style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 10, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.25)' }}><FileText style={{ width: 13, height: 13 }} />PDF</button>
        </>}>
        {/* ReportFilterPanel — Site + Date only (site transfers are internal, no party) */}
        <ReportFilterPanel
          sites={(sites || [])}
          selectedSites={filters.site_ids_arr}
          onSitesChange={v => setFilters(f => ({...f, site_ids_arr: v}))}
          showParty={false}
          showDate={true}
          dateFrom={filters.date_from}
          dateTo={filters.date_to}
          onDateFromChange={v => setFilters(f => ({...f, date_from: v}))}
          onDateToChange={v => setFilters(f => ({...f, date_to: v}))}
          onApply={() => loadReport(activeReport)}
          palette={PALETTE[0]}
          testId="st-report-filter-panel"
        />
        {filters.source_sites && (
          <div data-testid="st-pair-filter" style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', margin: '0 0 10px', padding: '8px 12px', borderRadius: 10, background: 'rgba(13,148,136,0.07)', border: '1px solid rgba(13,148,136,0.2)' }}>
            <ArrowLeftRight style={{ width: 13, height: 13, color: PAL.accent }} />
            <span style={{ fontSize: 11, fontWeight: 700, color: '#0f172a' }}>Sirf in do sites ke beech: {pairNames.join(' ↔ ')}</span>
            <button type="button" onClick={clearPair} data-testid="st-pair-filter-clear" style={{ marginLeft: 'auto', fontSize: 10, fontWeight: 700, color: PAL.accent, background: 'transparent', border: 'none', cursor: 'pointer' }}>Hatao (sab transfer)</button>
          </div>
        )}
        <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(activeReport)}
          config={[{key:'checked_status',label:'Status',type:'select',options:TRANSFER_STATUSES},{key:'keyword',label:'Keyword',type:'text',placeholder:'Transfer no or site...'}]} />
        {loading ? <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>
          : reportData ? (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={PAL.accent} shadow={PAL.shadow}>
            <div style={{ padding: '16px' }} data-testid="report-content">
              {reportData.report_contract === 'source-positions-v165' ? <SourcePositionReport key={JSON.stringify(reportData.period) + activeReport.id} data={reportData} /> : Object.entries(reportData).filter(([k]) => k !== 'report_name' && k !== 'note').map(([key, value]) => <Section key={key} title={key} data={value} />)}
              {reportData.note && <p style={{ fontSize: 10, color: '#94a3b8', fontStyle: 'italic', borderTop: '1px solid #f1f5f9', paddingTop: 8, marginTop: 8 }}>{reportData.note}</p>}
            </div>
          </FloatCard>
        ) : null}
      </ReportShell>
    );
  }

  return (
    <ReportShell inset title="Site-to-Site Reports" subtitle="Internal material movement" palette={PALETTE[0]} breadcrumbs={['Reports', 'Site Transfer Reports']} testId="site-transfer-reports-home" icon={ArrowLeftRight}>
      <ReportHomeGrid reports={catalog.reports} onSelect={selectReport} testIdPrefix="st-report" />
    </ReportShell>
  );
};

export default SiteTransferReportsPage;
