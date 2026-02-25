import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { ClipboardList, ArrowRight, AlertTriangle, CheckCircle, Clock, Loader2, BarChart3, Settings } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// Persist site selection in localStorage
const getSavedSite = () => localStorage.getItem('wp_selected_site') || '';
const saveSiteChoice = (id) => { localStorage.setItem('wp_selected_site', id); };

const WP_OverviewPage = () => {
  const navigate = useNavigate();
  const { sites, selectedSite } = useSite();  // ← use global site too
  // Auto-select: try localStorage first, then global selectedSite, then first non-office
  const [siteId, setSiteId] = useState(() => {
    const saved = getSavedSite();
    if (saved) return saved;
    return '';  // will be set in useEffect once sites load
  });
  const [data, setData] = useState(null);
  const [kpiAll, setKpiAll] = useState(null);
  const [loading, setLoading] = useState(false);
  const [configMonths, setConfigMonths] = useState(18);
  const [showConfig, setShowConfig] = useState(false);

  const handleSiteChange = (id) => {
    setSiteId(id);
    saveSiteChoice(id);
  };

  // Load site-specific data
  const loadSite = async (sid) => {
    if (!sid) return;
    setLoading(true);
    try {
      const [stagesRes, summaryRes, alertsRes, configRes] = await Promise.all([
        api.get(`/api/work-programme/sites/${sid}/stages`),
        api.get(`/api/work-programme/sites/${sid}/schedule-summary`),
        api.get(`/api/work-programme/sites/${sid}/alerts`).catch(() => ({ data: { alerts: [], unread: 0 } })),
        api.get(`/api/work-programme/site-config?site_id=${sid}`).catch(() => ({ data: { config: null } })),
      ]);
      setData({ stages: stagesRes.data, summary: summaryRes.data, alerts: alertsRes.data });
      if (configRes.data?.config?.total_months) setConfigMonths(configRes.data.config.total_months);
    } catch { toast.error('Failed to load'); }
    finally { setLoading(false); }
  };

  // Load ALL-SITES KPI dashboard — PARALLEL (not sequential N+1)
  const loadAllSitesKPI = async () => {
    try {
      const nonOffice = (sites || []).filter(s => !s.is_office);
      if (!nonOffice.length) return;

      // ✅ All site requests in parallel — was sequential for-loop (N+1)
      const results = await Promise.all(
        nonOffice.map(site => Promise.all([
          api.get(`/api/work-programme/sites/${site.id}/schedule-summary`).catch(() => ({ data: { total_stages: 0 } })),
          api.get(`/api/work-programme/sites/${site.id}/inventory-match`).catch(() => ({ data: { total: 0, short_count: 0 } })),
        ]))
      );

      let totalStages = 0, completed = 0, inProgress = 0, delayed = 0, totalPlanned = 0, totalMaterials = 0, shortItems = 0;
      results.forEach(([sumRes, matchRes]) => {
        const sm = sumRes.data;
        totalStages   += sm.total_stages || 0;
        completed     += sm.completed    || 0;
        inProgress    += sm.in_progress  || 0;
        delayed       += sm.delayed      || 0;
        totalPlanned  += sm.overall_percent || 0;
        totalMaterials += matchRes.data.total       || 0;
        shortItems     += matchRes.data.short_count || 0;
      });

      setKpiAll({
        sites: nonOffice.length, totalStages, completed, inProgress, delayed,
        avgProgress: Math.round(totalPlanned / nonOffice.length),
        totalMaterials, shortItems,
      });
    } catch {}
  };

  useEffect(() => { if (siteId) loadSite(siteId); }, [siteId]);
  useEffect(() => { loadAllSitesKPI(); }, [sites]);

  // Auto-select site: global selectedSite → first non-office (if nothing saved)
  useEffect(() => {
    if (siteId || !sites?.length) return;
    const candidate = selectedSite?.id
      || sites.find(s => !s.is_office)?.id
      || '';
    if (candidate) { setSiteId(candidate); saveSiteChoice(candidate); }
  }, [sites, selectedSite, siteId]);

  const saveConfig = async () => {
    if (!siteId) return;
    try {
      await api.put('/api/work-programme/site-config', { site_id: siteId, total_months: configMonths });
      toast.success(`Project duration set to ${configMonths} months`);
      setShowConfig(false);
      loadSite(siteId);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const nonOffice = (sites || []).filter(s => !s.is_office);
  const summary = data?.summary;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }} data-testid="wp-overview">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-violet-500 to-purple-600">
            <ClipboardList className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900" data-testid="wp-title">Work Programme</h1>
            <p className="text-sm text-slate-500">Stage planning, materials & progress tracking</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Select value={siteId} onValueChange={handleSiteChange}>
            <SelectTrigger className="w-64" data-testid="wp-site-select"><SelectValue placeholder="Select Site" /></SelectTrigger>
            <SelectContent>{nonOffice.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
          </Select>
          {siteId && (
            <Button variant="outline" size="sm" onClick={() => setShowConfig(true)} title="Project Settings">
              <Settings className="w-4 h-4" />
            </Button>
          )}
        </div>
      </div>

      {/* ALL-SITES KPI Dashboard (Issue 4) */}
      {kpiAll && (
        <div className="glass-card p-4">
          <h3 className="text-sm font-bold text-violet-700 mb-3">All Sites Overview</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-2">
            <div className="text-center p-2 bg-violet-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">Sites</p><p className="text-lg font-bold text-violet-700">{kpiAll.sites}</p></div>
            <div className="text-center p-2 bg-slate-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">Total Stages</p><p className="text-lg font-bold">{kpiAll.totalStages}</p></div>
            <div className="text-center p-2 bg-emerald-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">Completed</p><p className="text-lg font-bold text-emerald-600">{kpiAll.completed}</p></div>
            <div className="text-center p-2 bg-blue-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">In Progress</p><p className="text-lg font-bold text-blue-600">{kpiAll.inProgress}</p></div>
            <div className="text-center p-2 bg-red-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">Delayed</p><p className="text-lg font-bold text-red-600">{kpiAll.delayed}</p></div>
            <div className="text-center p-2 bg-amber-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">Avg Progress</p><p className="text-lg font-bold text-amber-600">{kpiAll.avgProgress}%</p></div>
            <div className="text-center p-2 bg-sky-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">Materials</p><p className="text-lg font-bold text-sky-600">{kpiAll.totalMaterials}</p></div>
            <div className="text-center p-2 bg-rose-50 rounded-lg"><p className="text-[10px] text-slate-500 uppercase">Short Items</p><p className="text-lg font-bold text-rose-600">{kpiAll.shortItems}</p></div>
          </div>
        </div>
      )}

      {!siteId && (
        <div className="glass-card p-16 text-center">
          <ClipboardList className="w-20 h-20 mx-auto text-slate-300 mb-4" />
          <h2 className="text-xl font-bold text-slate-800 mb-2">Select a Site</h2>
          <p className="text-slate-500">Choose a construction site to view or create its work programme</p>
        </div>
      )}

      {loading && <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-slate-400" /></div>}

      {siteId && !loading && summary && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Stages</p><p className="text-2xl font-bold text-slate-800 mt-1">{summary.total_stages}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Completed</p><p className="text-2xl font-bold text-emerald-600 mt-1">{summary.completed}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">In Progress</p><p className="text-2xl font-bold text-blue-600 mt-1">{summary.in_progress}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Delayed</p><p className="text-2xl font-bold text-red-600 mt-1">{summary.delayed}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Not Started</p><p className="text-2xl font-bold text-slate-400 mt-1">{summary.not_started}</p></div>
            <div className="glass-card p-4 text-center border-2 border-violet-200"><p className="text-xs text-slate-500 uppercase">Overall</p><p className="text-2xl font-bold text-violet-600 mt-1">{summary.overall_percent}%</p></div>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/auto-progress`); toast.success(r.data.message); loadSite(siteId); }}>
              <CheckCircle className="w-4 h-4 mr-1" />Auto-Progress
            </Button>
            <Button variant="outline" size="sm" onClick={async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/cascade-check`); toast.success(`${r.data.delayed_stages} delayed`); loadSite(siteId); }}>
              <AlertTriangle className="w-4 h-4 mr-1" />Cascade Check
            </Button>
            <Button variant="outline" size="sm" onClick={async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/run-alerts`); toast.success(`${r.data.alerts_generated} alerts`); loadSite(siteId); }}>
              <Clock className="w-4 h-4 mr-1" />Run Alerts
            </Button>
          </div>

          {data?.alerts?.unread > 0 && (
            <div className="glass-card p-4 border-l-4 border-amber-400 bg-amber-50">
              <p className="font-medium text-amber-800">{data.alerts.unread} unread alert(s)</p>
              <div className="mt-2 space-y-1">
                {data.alerts.alerts?.filter(a => !a.is_read).slice(0, 5).map(a => (
                  <p key={a.id} className="text-xs text-amber-700">{a.severity === 'critical' ? '🔴' : a.severity === 'high' ? '🟠' : '🟡'} {a.message}</p>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <button onClick={() => navigate(`/work-programme/matrix/${siteId}`)} className="glass-card p-6 text-left hover:shadow-lg transition-shadow group">
              <BarChart3 className="w-8 h-8 text-violet-500 mb-3" />
              <h3 className="font-bold text-slate-800 group-hover:text-violet-600">Stage Matrix</h3>
              <p className="text-sm text-slate-500 mt-1">View & edit the monthly % grid</p>
              <ArrowRight className="w-4 h-4 text-slate-400 mt-2 group-hover:translate-x-1 transition-transform" />
            </button>
            <button onClick={() => navigate(`/work-programme/materials/${siteId}`)} className="glass-card p-6 text-left hover:shadow-lg transition-shadow group">
              <ClipboardList className="w-8 h-8 text-amber-500 mb-3" />
              <h3 className="font-bold text-slate-800 group-hover:text-amber-600">Stage Materials</h3>
              <p className="text-sm text-slate-500 mt-1">Expected, Target & Achieved tracking</p>
              <ArrowRight className="w-4 h-4 text-slate-400 mt-2 group-hover:translate-x-1 transition-transform" />
            </button>
            <button onClick={() => navigate(`/work-programme/reports`)} className="glass-card p-6 text-left hover:shadow-lg transition-shadow group">
              <CheckCircle className="w-8 h-8 text-emerald-500 mb-3" />
              <h3 className="font-bold text-slate-800 group-hover:text-emerald-600">Reports & Analytics</h3>
              <p className="text-sm text-slate-500 mt-1">10 reports: Stock, Execution, Consumption</p>
              <ArrowRight className="w-4 h-4 text-slate-400 mt-2 group-hover:translate-x-1 transition-transform" />
            </button>
          </div>

          {summary.stages?.length > 0 && (
            <div className="glass-card overflow-hidden">
              <div className="p-4 border-b"><h2 className="font-bold text-slate-800">Stages</h2></div>
              <div className="divide-y divide-slate-100">
                {summary.stages.map(s => (
                  <div key={s.id} className="flex items-center justify-between p-4 hover:bg-slate-50 cursor-pointer" onClick={() => navigate(`/work-programme/stage/${s.id}`)}>
                    <div className="flex items-center gap-3">
                      <span className="w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold text-white" style={{backgroundColor: s.status === 'completed' ? '#10b981' : s.status === 'in_progress' ? '#3b82f6' : '#94a3b8'}}>{s.sequence}</span>
                      <div><p className="font-medium text-slate-800">{s.name}</p><p className="text-xs text-slate-500 capitalize">{(s.status || 'pending').replace('_', ' ')}</p></div>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="w-32 bg-slate-200 rounded-full h-2"><div className="h-2 rounded-full bg-violet-500 transition-all" style={{width: `${Math.min(100, s.percent)}%`}} /></div>
                      <span className="text-sm font-bold text-slate-700 w-12 text-right">{s.percent}%</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {summary.total_stages === 0 && (
            <div className="glass-card p-12 text-center">
              <Clock className="w-16 h-16 mx-auto text-slate-300 mb-4" />
              <h2 className="text-lg font-bold text-slate-800 mb-2">No stages yet</h2>
              <p className="text-slate-500 mb-4">Create stages in the Stage Matrix to get started</p>
              <Button onClick={() => navigate(`/work-programme/matrix/${siteId}`)} className="bg-violet-600 hover:bg-violet-700">Open Stage Matrix</Button>
            </div>
          )}
        </>
      )}

      {/* Config Dialog (Issue 2: custom months) */}
      {showConfig && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center" onClick={() => setShowConfig(false)}>
          <div className="bg-white rounded-xl p-6 w-full max-w-sm mx-4" onClick={e => e.stopPropagation()}>
            <h3 className="text-lg font-bold text-slate-800 mb-4">Project Settings</h3>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium text-slate-700">Total Project Duration (months)</label>
                <Input type="number" value={configMonths} onChange={e => setConfigMonths(Math.max(1, Math.min(60, parseInt(e.target.value) || 18)))} min={1} max={60} className="mt-1" />
                <p className="text-xs text-slate-400 mt-1">Set 1-60 months for this project</p>
              </div>
            </div>
            <div className="flex gap-2 mt-6">
              <Button variant="outline" onClick={() => setShowConfig(false)} className="flex-1">Cancel</Button>
              <Button onClick={saveConfig} className="flex-1 bg-violet-600 hover:bg-violet-700">Save</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default WP_OverviewPage;
