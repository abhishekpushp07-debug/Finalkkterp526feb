import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Loader2, BarChart3, FileSpreadsheet } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { useSite } from '../context/SiteContext';
import { FloatCard, PageWrapperWide, PALETTE, SectionLabel } from '../components/Theme.jsx';
import { toast } from 'sonner';
import axios from 'axios';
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
      // For multi-site: call per site and merge, or use first site
      const params = siteIds.length > 0 ? `?site_id=${siteIds[0]}` : '';
      const r = await api.get(`/api/wp-reports${rpt.endpoint}${params}`);
      setReportData(r.data);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); setReportData(null); }
    finally { setLoading(false); }
  };

  const nonOffice = (sites || []).filter(s => !s.is_office);
  const fmt = v => typeof v === 'number' ? (v > 1000 ? formatCurrency(v) : v.toLocaleString()) : String(v);

  return (
    <div className="space-y-4 animate-slide-in" data-testid="wp-reports">
      <div className="flex items-center gap-3 page-header">
        <Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-xl font-bold text-slate-900">WP Reports</h1><p className="text-sm text-slate-500">15 reports across 5 categories</p></div>
        <div className="flex flex-wrap gap-2 ml-auto">
          {nonOffice.map(s => (
            <button key={s.id} onClick={() => toggleSite(s.id)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                selectedSites.includes(s.id) ? 'bg-violet-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}>
              {s.name}
            </button>
          ))}
          {selectedSites.length > 0 && (
            <button onClick={() => setSelectedSites([])} className="px-2 py-1.5 text-xs text-slate-400 hover:text-red-500">Clear</button>
          )}
        </div>
      </div>
      {!activeReport && catalog && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {catalog.sections.map(sec => (
            <div key={sec.id} className="glass-card p-4">
              <h3 className="font-bold text-slate-700 mb-3">{sec.name}</h3>
              <div className="space-y-2">
                {sec.reports.map(rpt => (
                  <button key={rpt.id} onClick={() => loadReport(rpt)} className="w-full text-left p-2 rounded-lg hover:bg-violet-50 text-sm text-slate-700 hover:text-violet-700 transition-colors flex items-center gap-2">
                    <BarChart3 className="w-4 h-4 text-violet-400 shrink-0" />{rpt.name}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
      {activeReport && (
        <div>
          <div className="flex items-center gap-3 mb-4">
            <Button variant="ghost" size="sm" onClick={() => { setActiveReport(null); setReportData(null); }}><ArrowLeft className="w-4 h-4" /></Button>
            <h2 className="font-bold text-slate-800">{activeReport.name}</h2>
          </div>
          {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : reportData && (
            <div className="glass-card overflow-hidden">
              {/* KPIs if present */}
              {reportData.kpis && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 p-4 border-b">
                  {Object.entries(reportData.kpis).map(([k, v]) => (
                    <div key={k} className="text-center"><p className="text-xs text-slate-500">{k.replace(/_/g, ' ')}</p><p className="font-bold text-lg">{fmt(v)}</p></div>
                  ))}
                </div>
              )}
              {/* Tiles */}
              {reportData.totals && typeof reportData.totals === 'object' && !Array.isArray(reportData.totals) && (
                <div className="grid grid-cols-3 gap-3 p-4 border-b">
                  {Object.entries(reportData.totals).map(([k, v]) => (
                    <div key={k} className="text-center"><p className="text-xs text-slate-500">{k.replace(/_/g, ' ')}</p><p className="font-bold">{fmt(v)}</p></div>
                  ))}
                </div>
              )}
              {/* Table data */}
              {(reportData.data || reportData.stages || reportData.delayed_stages || reportData.high_variance_items) && (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-slate-50">
                      <tr>{Object.keys((reportData.data || reportData.stages || reportData.delayed_stages || reportData.high_variance_items)?.[0] || {}).filter(k => !k.includes('id')).map(k => (
                        <th key={k} className="p-2 text-left text-xs">{k.replace(/_/g, ' ')}</th>
                      ))}</tr>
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
              {/* Current EVM */}
              {reportData.current && reportData.bac && (
                <div className="p-4 border-t bg-slate-50">
                  <p className="text-xs text-slate-500 mb-2">Current EVM Status (BAC: {formatCurrency(reportData.bac)})</p>
                  <div className="grid grid-cols-4 gap-3">
                    <div><p className="text-xs">SPI</p><p className={`font-bold text-lg ${reportData.current.spi >= 1 ? 'text-emerald-600' : 'text-red-600'}`}>{reportData.current.spi}</p></div>
                    <div><p className="text-xs">CPI</p><p className={`font-bold text-lg ${reportData.current.cpi >= 1 ? 'text-emerald-600' : 'text-red-600'}`}>{reportData.current.cpi}</p></div>
                    <div><p className="text-xs">EV</p><p className="font-bold">{formatCurrency(reportData.current.cum_ev)}</p></div>
                    <div><p className="text-xs">EAC</p><p className="font-bold">{formatCurrency(reportData.current.eac)}</p></div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
export default WP_ReportsPage;
