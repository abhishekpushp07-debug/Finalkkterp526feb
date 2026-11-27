import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Loader2, BarChart3, FileSpreadsheet, Truck } from 'lucide-react';
import { useSite } from '../context/SiteContext';
import { FloatCard, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { toast } from 'sonner';
import { ScopedControl } from '../components/access/ScopedControl';
import { WPReportTable } from '../components/reports/WPReportTable';
import { SectionReportView } from '../components/reports/SectionReportView';
import { registerView } from '../components/reports/registerReportConfig';
import { useOpenParam } from '../hooks/useOpenParam';
import { PartyPurchases } from '../components/reports/PartyPurchases';
import axios from '../services/managedAxios';
import { todayIST } from '../utils/istDate';
const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const PAL = PALETTE[1]; // violet for WP
// Batch14 reports take all selected sites in one request; R1–R3 (stage inventory) still run one site at a time.
const DATE_KIND = { S1: 'as_of', S3: 'as_of', S5: 'as_of', T1: 'as_of', T2: 'as_of', M1: 'as_of', M2: 'as_of', S2: 'start', S4: 'range', M3: 'range' };
const DATE_LABEL = { as_of: 'As of', start: 'Need from' };

const DateBox = ({ kind, value, onChange }) => <label className="flex items-center gap-2 text-xs font-semibold text-slate-600" data-testid="wp-date-box">
  {DATE_LABEL[kind]}<input type="date" value={value} onChange={e => onChange(e.target.value)} className="border border-slate-200 rounded-lg px-2 py-1 text-sm bg-white" data-testid={`wp-${kind}-input`} />
</label>;

const WP_ReportsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const requestSequence = useRef(0);
  const [exporting, setExporting] = useState(false);
  const [selectedSites, setSelectedSites] = useState([]);
  const [wpDateFrom, setWpDateFrom] = useState('');
  const [wpDateTo, setWpDateTo] = useState('');
  const [pointDate, setPointDate] = useState(todayIST());
  const [purchases, setPurchases] = useState(null); // applied filters of the party-wise purchases panel

  useEffect(() => { api.get('/api/wp-reports/catalog').then(r => setCatalog(r.data)).catch(() => {}); }, []);
  const toggleSite = id => setSelectedSites(prev => prev.includes(id) ? prev.filter(s => s !== id) : [...prev, id]);

  const fetchOne = async (rpt, siteParam) => {
    const kind = DATE_KIND[rpt.id], params = siteParam ? { site_id: siteParam } : {};
    if (kind === 'range') { if (wpDateFrom) params.date_from = wpDateFrom; if (wpDateTo) params.date_to = wpDateTo; }
    else if (kind && pointDate) params[kind] = pointDate;
    return (await api.get(`/api/wp-reports${rpt.endpoint}`, { params })).data;
  };
  const loadReport = async rpt => {
    const legacy = !DATE_KIND[rpt.id];
    if (legacy && !selectedSites.length) { toast.error('Select at least one site'); return; }
    const sequence = ++requestSequence.current;
    setPurchases(null); setActiveReport(rpt); setLoading(true); setReportData(null);
    try {
      const data = legacy
        ? await Promise.all(selectedSites.map(async id => ({ id, ...(await fetchOne(rpt, id)) }))).then(results => ({ ...results[0],
          data: results.flatMap(r => (r.data || []).map(row => ({ site_name: sites.find(s => s.id === r.id)?.name || r.id, ...row }))) }))
        : await fetchOne(rpt, selectedSites.join(','));
      if (sequence === requestSequence.current) setReportData(data);
    } catch (e) { if (sequence === requestSequence.current) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Report could not be loaded'); } }
    finally { if (sequence === requestSequence.current) setLoading(false); }
  };
  useOpenParam(catalog, id => { const rpt = (catalog.sections || []).flatMap(s => s.reports).find(r => r.id === id); if (rpt) loadReport(rpt); });

  const handleExport = async format => {
    if (!reportData || exporting) return;
    setExporting(true);
    try {
      const response = await api.post('/api/export/report', { report_name: activeReport.name, data: reportData, format }, { responseType: 'blob' });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement('a');
      link.href = url; link.download = `WP-${activeReport.id}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      document.body.appendChild(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch { toast.error('Report export failed'); }
    finally { setExporting(false); }
  };

  const openPurchases = () => { ++requestSequence.current; setActiveReport(null); setReportData(null); setLoading(false); setPurchases({ siteIds: selectedSites, dateFrom: wpDateFrom, dateTo: wpDateTo }); };
  const nonOffice = (sites || []).filter(s => !s.is_office);
  const kind = DATE_KIND[activeReport?.id];
  const elite = reportData && registerView(reportData);

  return (
    <PageWrapperWide inset data-testid="wp-reports">
      <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent={PAL.accent} shadow={PAL.shadow}>
        <div className="px-5 py-4 flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <button data-testid="wp-reports-back" aria-label="Back to work programme" onClick={() => navigate('/work-programme')} className="p-2 rounded-xl bg-slate-100 border border-slate-200"><ArrowLeft size={15} className="text-slate-500" /></button>
            <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: `linear-gradient(135deg,${PAL.accent},rgba(${PAL.shadow},0.7))` }}><BarChart3 size={18} className="text-white" /></div>
            <div>
              <h1 data-testid="wp-reports-heading" className="text-lg font-black text-slate-900 m-0">WP Reports</h1>
              <p data-testid="wp-reports-count" className="text-[10px] text-slate-400 m-0">{catalog?.sections?.reduce((n, s) => n + s.reports.length, 0) || 0} reports · no site selected = all your sites with a programme</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {nonOffice.map(s => <button key={s.id} data-testid={`wp-site-${s.id}`} aria-pressed={selectedSites.includes(s.id)} onClick={() => toggleSite(s.id)}
              className="px-3 py-1 rounded-full text-[10px] font-bold transition-colors" style={{ background: selectedSites.includes(s.id) ? PAL.accent : 'rgba(124,58,237,0.08)', color: selectedSites.includes(s.id) ? '#fff' : PAL.accent }}>{s.name}</button>)}
            {selectedSites.length > 0 && <button data-testid="wp-sites-clear" onClick={() => setSelectedSites([])} className="px-2 py-1 text-[10px] font-bold text-slate-400">Clear</button>}
          </div>
        </div>
      </FloatCard>

      <ReportFilterPanel sites={nonOffice} selectedSites={selectedSites} onSitesChange={setSelectedSites} showParty={false} showDate={kind === 'range' || !!purchases}
        dateFrom={wpDateFrom} dateTo={wpDateTo} onDateFromChange={setWpDateFrom} onDateToChange={setWpDateTo}
        onApply={() => (purchases ? openPurchases() : activeReport && loadReport(activeReport))} palette={PAL} testId="wp-report-filter-panel" />
      {kind && kind !== 'range' && <div className="flex items-center gap-3 flex-wrap"><DateBox kind={kind} value={pointDate} onChange={setPointDate} />
        <button onClick={() => loadReport(activeReport)} className="text-xs font-semibold px-3 py-1.5 rounded-lg text-white" style={{ background: PAL.accent }} data-testid="wp-date-apply">Apply</button></div>}

      <div className="grid gap-3.5 grid-cols-[repeat(auto-fill,minmax(280px,1fr))]">
        {(catalog?.sections || []).map((sec, si) => { const pal = PALETTE[si % PALETTE.length]; return (
          <FloatCard key={sec.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
            <div className="px-4 py-3.5">
              <p className="text-[10px] font-extrabold uppercase tracking-widest mb-2.5" style={{ color: pal.accent }}>{sec.name}</p>
              <div className="flex flex-col gap-1">{sec.reports.map(rpt => <button key={rpt.id} data-testid={`wp-open-${rpt.id}`} onClick={() => loadReport(rpt)}
                className={`flex items-center gap-2 px-2.5 py-2 rounded-xl text-left border transition-colors hover:bg-white ${activeReport?.id === rpt.id ? 'bg-white border-violet-300' : 'bg-white/60 border-transparent'}`}>
                <BarChart3 size={12} style={{ color: pal.accent }} className="shrink-0" /><span className="text-[11px] font-semibold text-slate-700">{rpt.name}</span></button>)}</div>
            </div>
          </FloatCard>); })}
        <FloatCard bg="linear-gradient(145deg,#f0fdfa,#ccfbf1)" accent="#0d9488" shadow="13,148,136">
          <div className="px-4 py-3.5">
            <p className="text-[10px] font-extrabold uppercase tracking-widest mb-2.5 text-teal-700">Purchases</p>
            <button data-testid="wp-open-party-purchases" aria-pressed={!!purchases} onClick={openPurchases}
              className={`w-full flex items-center gap-2 px-2.5 py-2 rounded-xl text-left border transition-colors hover:bg-white ${purchases ? 'bg-white border-teal-300' : 'bg-white/60 border-transparent'}`}>
              <Truck size={12} className="shrink-0 text-teal-700" /><span className="text-[11px] font-semibold text-slate-700">Party-wise Purchased Material</span></button>
          </div>
        </FloatCard>
      </div>

      {purchases && <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
        <div className="p-4 min-w-0" data-testid="wp-party-purchases-panel">
          <div className="flex items-center gap-2.5 mb-3.5">
            <button data-testid="wp-party-purchases-close" aria-label="Close party-wise purchases" onClick={() => setPurchases(null)} className="p-1.5 rounded-lg bg-slate-100"><ArrowLeft size={13} className="text-slate-500" /></button>
            <p className="text-[11px] text-slate-500 m-0">Site ya date badal kar <b>Apply</b> dabaiye.</p>
          </div>
          <PartyPurchases siteIds={purchases.siteIds} dateFrom={purchases.dateFrom} dateTo={purchases.dateTo} />
        </div>
      </FloatCard>}

      {activeReport && <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={PAL.accent} shadow={PAL.shadow}>
        <div className="p-4 min-w-0">
          <div className="flex items-center gap-2.5 mb-3.5">
            <button data-testid="wp-report-close" aria-label="Close report" onClick={() => { setActiveReport(null); setReportData(null); }} className="p-1.5 rounded-lg bg-slate-100"><ArrowLeft size={13} className="text-slate-500" /></button>
            <h2 data-testid="wp-report-title" className="text-sm font-extrabold text-slate-900 m-0">{activeReport.name}</h2>
          </div>
          {!elite && <div className="flex flex-wrap gap-2 mb-3">{['excel', 'pdf'].map(format => <ScopedControl key={format} policy={{ permission: 'reports.export.export' }} data-testid={`wp-export-${format}`} onClick={() => handleExport(format)} disabled={!reportData || loading || exporting} className="inline-flex items-center gap-2 px-3 py-2 text-xs border rounded disabled:opacity-40"><FileSpreadsheet size={14} />{format === 'excel' ? 'Excel' : 'PDF'}</ScopedControl>)}</div>}
          {loading ? <div data-testid="wp-report-loading" role="status" className="flex justify-center py-8"><Loader2 size={24} className="animate-spin" style={{ color: PAL.accent }} /></div>
            : elite ? <SectionReportView key={JSON.stringify(reportData.period) + activeReport.id} view={elite} data={reportData} prefix="wp" />
            : reportData && <div>
              {reportData.basis && <p data-testid="wp-report-basis" className="text-xs text-slate-500 mb-3">{reportData.basis}</p>}
              <WPReportTable rows={reportData.data || []} />
            </div>}
        </div>
      </FloatCard>}
    </PageWrapperWide>
  );
};
export default WP_ReportsPage;
