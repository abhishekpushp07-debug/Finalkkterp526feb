import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Loader2, BarChart3, FileSpreadsheet } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { useSite } from '../context/SiteContext';
import { FloatCard, PageWrapperWide, PALETTE, SectionLabel } from '../components/Theme.jsx';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const PAL = PALETTE[1]; // violet for WP

const WP_ReportsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [siteId, setSiteId] = useState('');
  const [activeReport, setActiveReport] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => { api.get('/api/wp-reports/catalog').then(r => setCatalog(r.data)).catch(() => {}); }, []);

  const [selectedSites, setSelectedSites] = useState([]);
  const [wpDateFrom, setWpDateFrom] = useState('');
  const [wpDateTo, setWpDateTo] = useState('');

  const toggleSite = (id) => {
    setSelectedSites(prev => prev.includes(id) ? prev.filter(s => s !== id) : [...prev, id]);
  };

  const loadReport = async (rpt) => {
    const siteIds = selectedSites.length > 0 ? selectedSites : (siteId ? [siteId] : []);
    if (siteIds.length === 0 && !['multi-site-portfolio','supplier-performance','kpi-dashboard'].includes(rpt.id)) {
      toast.error('Select at least one site'); return;
    }
    setActiveReport(rpt); setLoading(true);
    try {
      const paramParts = [];
      if (siteIds.length > 0) paramParts.push(`site_id=${siteIds[0]}`);
      if (wpDateFrom) paramParts.push(`date_from=${wpDateFrom}`);
      if (wpDateTo) paramParts.push(`date_to=${wpDateTo}`);
      const params = paramParts.length > 0 ? `?${paramParts.join('&')}` : '';
      const r = await api.get(`/api/wp-reports${rpt.endpoint}${params}`);
      setReportData(r.data);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); setReportData(null); }
    finally { setLoading(false); }
  };

  const nonOffice = (sites || []).filter(s => !s.is_office);
  const fmt = v => typeof v === 'number' ? (v > 1000 ? formatCurrency(v) : v.toLocaleString()) : String(v);

  return (
    <PageWrapperWide data-testid="wp-reports">
      <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent={PAL.accent} shadow={PAL.shadow}>
        <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button onClick={() => navigate('/work-programme')} style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }}><ArrowLeft style={{ width: 15, height: 15, color: '#64748b' }} /></button>
            <div style={{ width: 42, height: 42, borderRadius: 12, background: `linear-gradient(135deg,${PAL.accent},rgba(${PAL.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><BarChart3 style={{ width: 18, height: 18, color: '#fff' }} /></div>
            <div>
              <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>WP Reports</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>15 reports across 5 categories</p>
            </div>
          </div>
          {/* Site pills */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {nonOffice.map(s => (
              <button key={s.id} onClick={() => toggleSite(s.id)}
                style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: selectedSites.includes(s.id) ? PAL.accent : 'rgba(124,58,237,0.08)', color: selectedSites.includes(s.id) ? '#fff' : PAL.accent, border: 'none', transition: 'all 0.15s' }}>
                {s.name}
              </button>
            ))}
            {selectedSites.length > 0 && (
              <button onClick={() => setSelectedSites([])} style={{ padding: '4px 8px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'transparent', color: '#94a3b8', border: 'none' }}>Clear</button>
            )}
          </div>
        </div>
      </FloatCard>

      {/* ReportFilterPanel — Site multi-select + Date range */}
      <ReportFilterPanel
        sites={nonOffice}
        selectedSites={selectedSites}
        onSitesChange={setSelectedSites}
        showParty={false}
        showDate={true}
        dateFrom={wpDateFrom}
        dateTo={wpDateTo}
        onDateFromChange={setWpDateFrom}
        onDateToChange={setWpDateTo}
        onApply={() => activeReport && loadReport(activeReport)}
        palette={PAL}
        testId="wp-report-filter-panel"
      />
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
          {catalog.sections.map((sec, si) => {
            const pal = PALETTE[si % PALETTE.length];
            return (
              <FloatCard key={sec.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
                <div style={{ padding: '14px 16px' }}>
                  <p style={{ fontSize: 10, fontWeight: 800, color: pal.accent, textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 10px' }}>{sec.name}</p>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    {sec.reports.map(rpt => (
                      <button key={rpt.id} onClick={() => loadReport(rpt)}
                        style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 10px', borderRadius: 10, cursor: 'pointer', background: 'rgba(255,255,255,0.6)', border: `1px solid rgba(${pal.shadow},0.1)`, textAlign: 'left', transition: 'all 0.12s' }}
                        onMouseEnter={e => e.currentTarget.style.background = `rgba(${pal.shadow},0.08)`}
                        onMouseLeave={e => e.currentTarget.style.background = 'rgba(255,255,255,0.6)'}>
                        <BarChart3 style={{ width: 12, height: 12, color: pal.accent, flexShrink: 0 }} />
                        <span style={{ fontSize: 11, fontWeight: 600, color: '#334155' }}>{rpt.name}</span>
                      </button>
                    ))}
                  </div>
                </div>
              </FloatCard>
            );
          })}
        </div>
      )}

      {activeReport && (
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={PAL.accent} shadow={PAL.shadow}>
          <div style={{ padding: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 14 }}>
              <button onClick={() => { setActiveReport(null); setReportData(null); }} style={{ padding: 6, borderRadius: 8, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }}><ArrowLeft style={{ width: 13, height: 13, color: '#64748b' }} /></button>
              <h2 style={{ fontSize: 14, fontWeight: 800, color: '#0f172a', margin: 0 }}>{activeReport.name}</h2>
            </div>
            {loading ? <div style={{ display: 'flex', justifyContent: 'center', padding: '32px 0' }}><Loader2 style={{ width: 24, height: 24, color: PAL.accent, animation: 'spin 1s linear infinite' }} /></div>
              : reportData && (
              <div>
                {reportData.kpis && (
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))', gap: 10, marginBottom: 14 }}>
                    {Object.entries(reportData.kpis).map(([k, v]) => (
                      <div key={k} style={{ padding: '10px 12px', borderRadius: 10, background: `rgba(${PAL.shadow},0.06)`, border: `1px solid rgba(${PAL.shadow},0.12)` }}>
                        <p style={{ fontSize: 9, color: PAL.accent, textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 800 }}>{k.replace(/_/g, ' ')}</p>
                        <p style={{ fontSize: 14, fontWeight: 900, color: '#0f172a', margin: 0 }}>{fmt(v)}</p>
                      </div>
                    ))}
                  </div>
                )}
                {(reportData.data || reportData.stages || reportData.delayed_stages || reportData.high_variance_items) && (
                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ background: `rgba(${PAL.shadow},0.06)` }}>
                          {Object.keys((reportData.data || reportData.stages || reportData.delayed_stages || reportData.high_variance_items)?.[0] || {}).filter(k => !k.includes('id')).map(k => (
                            <th key={k} style={{ padding: '8px 12px', fontSize: 9, fontWeight: 800, color: PAL.accent, textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: 'left', borderBottom: `2px solid rgba(${PAL.shadow},0.1)` }}>{k.replace(/_/g, ' ')}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {(reportData.data || reportData.stages || reportData.delayed_stages || reportData.high_variance_items || []).map((row, i) => (
                        <tr key={i} className="border-b border-slate-50">
                          {Object.entries(row).filter(([k]) => !k.includes('id')).map(([k, v]) => (
                            <td key={k} className="p-2">{fmt(v)}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {reportData.current && reportData.bac && (
                <div style={{ padding: '12px', borderTop: '1px solid #f1f5f9', marginTop: 12 }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', margin: '0 0 8px' }}>EVM Status (BAC: {formatCurrency(reportData.bac)})</p>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10 }}>
                    <div><p style={{ fontSize: 9, color: '#94a3b8' }}>SPI</p><p style={{ fontSize: 14, fontWeight: 900, color: reportData.current.spi >= 1 ? '#059669' : '#e11d48' }}>{reportData.current.spi}</p></div>
                    <div><p style={{ fontSize: 9, color: '#94a3b8' }}>CPI</p><p style={{ fontSize: 14, fontWeight: 900, color: reportData.current.cpi >= 1 ? '#059669' : '#e11d48' }}>{reportData.current.cpi}</p></div>
                    <div><p style={{ fontSize: 9, color: '#94a3b8' }}>EV</p><p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a' }}>{formatCurrency(reportData.current.cum_ev)}</p></div>
                    <div><p style={{ fontSize: 9, color: '#94a3b8' }}>EAC</p><p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a' }}>{formatCurrency(reportData.current.eac)}</p></div>
                  </div>
                </div>
              )}
            </div>
            )}
          </div>
        </FloatCard>
      )}
    </PageWrapperWide>
  );
};
export default WP_ReportsPage;
