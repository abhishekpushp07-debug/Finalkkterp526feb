import React, { useState, useEffect, useCallback } from 'react';
import { FileText, Loader2, FileSpreadsheet } from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { ServerSelect } from '../components/ServerSelect';
import { FloatCard, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import axios from '../services/managedAxios';
import { P2ReportResult } from '../components/reports/P2ReportResult';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const PAL = PALETTE[4]; // rose for P2

const P2ReportsPage = () => {
  const [catalog, setCatalog] = useState(null);
  const [active, setActive] = useState(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ date_from: '', date_to: '', party_ids: '', party_id: '' });

  useEffect(() => { api.get('/api/p2-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed')); }, []);

  const loadReport = useCallback(async (rpt) => {
    setLoading(true); setData(null);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      if (filters.party_ids) params.party_ids = filters.party_ids;
      if (filters.party_id) params.party_id = filters.party_id;
      const r = await api.get(`/api/p2-reports${rpt.endpoint}`, { params });
      setData(r.data);
    } catch (error) { toast.error(error.response?.data?.detail || 'Report could not be loaded'); }
    finally { setLoading(false); }
  }, [filters]);

  const select = (rpt) => { setActive(rpt); loadReport(rpt); };
  const handleExport = async (format) => {
    if (!data || !active) return;
    try { const r = await api.post('/api/export/report', { report_name: active.name, data, format, readable: true }, { responseType: 'blob' }); const url = window.URL.createObjectURL(new Blob([r.data])); const a = document.createElement('a'); a.href = url; a.download = `${active.name.replace(/\s+/g, '_')}.${format === 'excel' ? 'xlsx' : 'pdf'}`; a.click(); toast.success('Exported'); } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>;
  if (active) return (
    <ReportShell inset title={active.name} subtitle={active.description} palette={PALETTE[4]} breadcrumbs={['Reports', 'P2 Reports']} testId="p2-report-detail" icon={FileText}
      onBack={() => { setActive(null); setData(null); }}
      actions={data && <>
        <button data-testid="p2-report-export-excel" onClick={() => handleExport('excel')} style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 10, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.25)' }}><FileSpreadsheet style={{ width: 13, height: 13 }} />Excel</button>
        <button data-testid="p2-report-export-pdf" onClick={() => handleExport('pdf')} style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#be123c', borderRadius: 10, cursor: 'pointer', background: '#fff1f2', border: '1px solid #fecdd3' }}><FileText style={{ width: 13, height: 13 }} />PDF</button>
      </>}>
      {/* ReportFilterPanel — Party + Date (P2 = commission deals, party is key filter; no site needed) */}
      <ReportFilterPanel
        sites={[]}
        showParty={true}
        partyEndpoint="/api/masters/smart/parties"
        partyParams={{ party_type: 'supplier', limit: 80 }}
        partyLabel="Supplier / Party"
        selectedParty={filters.party_id || filters.party_ids || ''}
        onPartyChange={v => setFilters(f => ({ ...f, party_id: v, party_ids: v }))}
        showDate={true}
        dateFrom={filters.date_from}
        dateTo={filters.date_to}
        onDateFromChange={v => setFilters(f => ({ ...f, date_from: v }))}
        onDateToChange={v => setFilters(f => ({ ...f, date_to: v }))}
        onApply={() => loadReport(active)}
        palette={PAL}
        testId="p2-report-filter-panel"
      />
      {loading ? <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>
        : data ? (
        <P2ReportResult key={active.id} result={data} />
      ) : null}
    </ReportShell>
  );
  return (
    <ReportShell inset title="P2 Reports" subtitle="Commission deal reports" palette={PALETTE[4]} breadcrumbs={['Reports', 'P2 Reports']} testId="p2-reports-home" icon={FileText}>
      <ReportHomeGrid reports={catalog.reports} onSelect={select} testIdPrefix="p2-report" />
    </ReportShell>
  );
};
export default P2ReportsPage;
