import React, { useState, useEffect, useCallback } from 'react';
import { formatCurrency } from '../services/api';
import { FileText, ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter, FileSpreadsheet } from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { AdvancedFilters } from '../components/AdvancedFilters';
import { ServerSelect } from '../components/ServerSelect';
import { FloatCard, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const PAL = PALETTE[4]; // rose for P2

const Tile = ({ label, value, isCurrency = true }) => (
  <FloatCard bg={PAL.bg} accent={PAL.accent} shadow={PAL.shadow}>
    <div style={{ padding: '10px 12px' }}><p style={{ fontSize: 9, color: PAL.accent, textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>{label}</p><p style={{ fontSize: 15, fontWeight: 900, color: '#0f172a', margin: 0 }}>{isCurrency ? formatCurrency(value || 0) : String(value ?? 0)}</p></div>
  </FloatCard>
);
const DataTable = ({ data }) => {
  if (!data?.length) return <p className="text-sm text-slate-400 py-4">No data</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_') && k !== 'id');
  return (<div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="border-b">{keys.map(k => <th key={k} className="text-left py-2 px-3 text-xs font-semibold text-slate-500 uppercase whitespace-nowrap">{k.replace(/_/g, ' ')}</th>)}</tr></thead><tbody>{data.slice(0, 50).map((row, i) => (<tr key={i} className="border-b border-slate-100 hover:bg-slate-50">{keys.map(k => <td key={k} className="py-2 px-3 text-slate-700 whitespace-nowrap">{typeof row[k] === 'number' ? (k.includes('amount') || k.includes('commission') || k.includes('bill') || k.includes('receivable') || k.includes('received') || k.includes('pending') || k.includes('receipt') || k.includes('net') || k.includes('running') || k.includes('cost') || k.includes('total') ? formatCurrency(row[k]) : row[k].toLocaleString('en-IN')) : String(row[k] ?? '')}</td>)}</tr>))}</tbody></table></div>);
};
const Section = ({ title, data }) => {
  const [open, setOpen] = useState(true);
  if (!data || (Array.isArray(data) && !data.length)) return null;
  return (<div className="mb-4"><button onClick={() => setOpen(!open)} className="flex items-center gap-2 w-full text-left py-2 px-1 hover:bg-slate-50 rounded">{open ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}<span className="text-sm font-semibold text-slate-700 uppercase tracking-wide">{title.replace(/_/g, ' ')}</span></button>{open && <div className="mt-1 pl-1">{Array.isArray(data) ? <DataTable data={data} /> : typeof data === 'object' ? <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">{Object.entries(data).map(([k, v]) => <Tile key={k} label={k.replace(/_/g, ' ')} value={v} isCurrency={typeof v === 'number' && !k.includes('rate') && !k.includes('pct')} />)}</div> : <p>{String(data)}</p>}</div>}</div>);
};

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
    } catch { toast.error('Failed'); }
    finally { setLoading(false); }
  }, [filters]);

  const select = (rpt) => { setActive(rpt); loadReport(rpt); };
  const handleExport = async (format) => {
    if (!data || !active) return;
    try { const r = await api.post('/api/export/report', { report_name: active.name, data, format }, { responseType: 'blob' }); const url = window.URL.createObjectURL(new Blob([r.data])); const a = document.createElement('a'); a.href = url; a.download = `${active.name.replace(/\s+/g, '_')}.${format === 'excel' ? 'xlsx' : 'pdf'}`; a.click(); toast.success('Exported'); } catch { toast.error('Export failed'); }
  };

  if (!catalog) return <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>;
  if (active) return (
    <ReportShell title="..." palette={PALETTE[4]} breadcrumbs={['Reports', 'P2 Reports']} testId="p2-report-detail" icon={FileText}>
      <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent={PAL.accent} shadow={PAL.shadow}>
        <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button onClick={() => { setActive(null); setData(null); }} style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }}><ArrowLeft style={{ width: 15, height: 15, color: '#64748b' }} /></button>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${PAL.accent},rgba(${PAL.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><FileText style={{ width: 18, height: 18, color: '#fff' }} /></div>
            <div><h1 style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{active.name}</h1><p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{active.description}</p></div>
          </div>
          {data && (
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={() => handleExport('excel')} style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 10, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.25)' }}><FileSpreadsheet style={{ width: 13, height: 13 }} />Excel</button>
              <button onClick={() => handleExport('pdf')} style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 10, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.25)' }}><FileText style={{ width: 13, height: 13 }} />PDF</button>
            </div>
          )}
        </div>
      </FloatCard>
      <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139" style={{ overflow: 'visible' }}>
        <div style={{ padding: '14px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }}>
          <div style={{ minWidth: 200 }}>
            <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Party</label>
            <ServerSelect endpoint="/api/masters/smart/parties" params={{ party_type: 'supplier' }} responseKey="parties" subtitleKey="party_type" value={filters.party_id || filters.party_ids || ''} onValueChange={v => setFilters(f => ({ ...f, party_ids: v, party_id: v }))} placeholder="All Parties" testId="filter-party" />
          </div>
          <div>
            <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>From</label>
            <input type="date" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
          </div>
          <div>
            <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>To</label>
            <input type="date" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
          </div>
          <button onClick={() => loadReport(active)} style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: PAL.accent, borderRadius: 8, cursor: 'pointer', background: `rgba(${PAL.shadow},0.08)`, border: `1px solid rgba(${PAL.shadow},0.2)`, marginTop: 20 }}>
            <Filter style={{ width: 13, height: 13 }} />Apply
          </button>
        </div>
      </FloatCard>
      {active && <AdvancedFilters filters={filters} onChange={(k,v) => setFilters(f => ({...f,[k]:v}))} onApply={() => loadReport(active)}
        config={[{key:'amount_min',label:'Amount Min',type:'number',placeholder:'Min'},{key:'amount_max',label:'Amount Max',type:'number',placeholder:'Max'},{key:'keyword',label:'Keyword',type:'text',placeholder:'Search...'}]} />}
      <ReportFilterPanel
        sites={[]}
        showParty={true}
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
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={PAL.accent} shadow={PAL.shadow}>
          <div style={{ padding: '16px' }}>{Object.entries(data).filter(([k]) => k !== 'report_name' && k !== 'note').map(([k, v]) => <Section key={k} title={k} data={v} />)}{data.note && <p style={{ fontSize: 10, color: '#94a3b8', fontStyle: 'italic' }}>{data.note}</p>}</div>
        </FloatCard>
      ) : null}
    </ReportShell>
  );
  return (
    <ReportShell title="P2 Reports" subtitle="Commission deal reports" palette={PALETTE[4]} breadcrumbs={['Reports', 'P2 Reports']} testId="p2-reports-home" icon={FileText}>
      <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent={PAL.accent} shadow={PAL.shadow}>
        <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ width: 44, height: 44, borderRadius: 12, background: `linear-gradient(135deg,${PAL.accent},rgba(${PAL.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><FileText style={{ width: 20, height: 20, color: '#fff' }} /></div>
          <div><h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>P2 Reports</h1><p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{catalog.total_reports} reports for commission deals</p></div>
        </div>
      </FloatCard>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
        {catalog.reports.map((rpt, i) => {
          const pal = PALETTE[i % PALETTE.length];
          return (
            <FloatCard key={rpt.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow} onClick={() => select(rpt)} data-testid={`p2-report-card-${rpt.id}`}>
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
    </ReportShell>
  );
};
export default P2ReportsPage;
