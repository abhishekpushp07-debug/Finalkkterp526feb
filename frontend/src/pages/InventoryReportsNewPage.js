import React, { useState, useEffect, useCallback } from 'react';
import { SourcePositionReport } from '../components/reports/SourcePositionReport';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  Package, ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter, FileSpreadsheet, FileText
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { searchItemOptions } from '../components/masters/masterSearch';
import axios from '../services/managedAxios';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { todayIST } from '../utils/istDate';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const PAL = PALETTE[3]; // green for inventory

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
    api.get('/api/items', { params: { limit: 200 } }).then(r => setItems(r.data?.data || r.data?.items || [])).catch(() => {});
    api.get('/api/parties', { params: { party_type: 'supplier', limit: 200 } }).then(r => setParties(r.data?.data || r.data?.parties || [])).catch(() => {});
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
      ['amount_min', 'amount_max', 'keyword'].forEach(key => {
        if (filters[key] !== '' && filters[key] != null) params[key] = filters[key];
      });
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
      const res = await api.post('/api/export/report', { report_name: activeReport.name, data: reportData, format, readable: true }, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a'); a.href = url;
      a.download = `${activeReport.name.replace(/\s+/g, '_')}_${todayIST()}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click(); window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>;

  if (activeReport) {
    return (
      <ReportShell
        inset
        title={activeReport.name}
        subtitle={activeReport.description}
        icon={Package}
        palette={PAL}
        breadcrumbs={['Reports', 'Inventory Reports', activeReport.name]}
        onBack={goBack}
        actions={reportData ? (
          <>
            <ReportExportBtn format="excel" onClick={() => handleExport('excel')} />
            <ReportExportBtn format="pdf" onClick={() => handleExport('pdf')} />
          </>
        ) : null}
        testId="inventory-report-detail"
      >
        {/* ReportFilterPanel — Site + Items (multi) + Date */}
        <ReportFilterPanel
          sites={sites || []}
          selectedSites={filters.sites}
          onSitesChange={v => setFilters(f => ({ ...f, sites: v }))}
          showParty={false}
          showDate={true}
          dateFrom={filters.date_from}
          dateTo={filters.date_to}
          onDateFromChange={v => setFilters(f => ({ ...f, date_from: v }))}
          onDateToChange={v => setFilters(f => ({ ...f, date_to: v }))}
          onApply={() => loadReport(activeReport)}
          palette={PAL}
          testId="inventory-report-filters"
          extraFilters={
            <div style={{ minWidth: 200 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Items</label>
              <MultiSelectDropdown options={items.map(i => ({ value: i.id, label: i.name }))} onSearch={searchItemOptions} selected={filters.items} onChange={v => setFilters(f => ({ ...f, items: v }))} placeholder="All Items" allLabel="All Items" data-testid="filter-items" />
            </div>
          }
        />

        <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(activeReport)}
          config={[{key:'amount_min',label:'Closing Value Min',type:'number',placeholder:'Min'},{key:'amount_max',label:'Closing Value Max',type:'number',placeholder:'Max'},{key:'keyword',label:'Item / Keyword',type:'text',placeholder:'Search item...'}]} />

        {loading ? <ReportLoadingState palette={PAL} />
          : reportData ? (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={PAL.accent} shadow={PAL.shadow}>
            <div style={{ padding: '16px' }} data-testid="report-content">
              {reportData.report_contract === 'source-positions-v165' ? <SourcePositionReport key={JSON.stringify(reportData.period) + activeReport.id} data={reportData} tableToggle /> : Object.entries(reportData).filter(([k]) => k !== 'report_name').map(([key, value]) => <Section key={key} title={key} data={value} />)}
            </div>
          </FloatCard>
        ) : null}
      </ReportShell>
    );
  }

  return (
    <ReportShell
      inset
      title="Inventory Reports"
      subtitle={`${catalog.reports.length} dynamic inventory reports`}
      icon={Package}
      palette={PAL}
      breadcrumbs={['Reports', 'Inventory Reports']}
      testId="inventory-reports-home"
    >
      <ReportHomeGrid reports={catalog.reports} onSelect={selectReport} testIdPrefix="inventory-report" />
    </ReportShell>
  );
};

export default InventoryReportsNewPage;
