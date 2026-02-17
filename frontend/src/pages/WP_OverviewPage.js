import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { ClipboardList, ArrowRight, AlertTriangle, CheckCircle, Clock, Loader2, BarChart3 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const WP_OverviewPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [siteId, setSiteId] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const load = async (sid) => {
    if (!sid) return;
    setLoading(true);
    try {
      const [stagesRes, summaryRes, alertsRes] = await Promise.all([
        api.get(`/api/work-programme/sites/${sid}/stages`),
        api.get(`/api/work-programme/sites/${sid}/schedule-summary`),
        api.get(`/api/work-programme/sites/${sid}/alerts`).catch(() => ({ data: { alerts: [], unread: 0 } })),
      ]);
      setData({ stages: stagesRes.data, summary: summaryRes.data, alerts: alertsRes.data });
    } catch (Exception) { toast.error('Failed to load'); }
    finally { setLoading(false); }
  };

  useEffect(() => { if (siteId) load(siteId); }, [siteId]);

  const nonOffice = (sites || []).filter(s => !s.is_office);
  const summary = data?.summary;

  return (
    <div className="space-y-6 animate-slide-in" data-testid="wp-overview">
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
        <Select value={siteId} onValueChange={setSiteId}>
          <SelectTrigger className="w-64" data-testid="wp-site-select"><SelectValue placeholder="Select Site" /></SelectTrigger>
          <SelectContent>{nonOffice.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
        </Select>
      </div>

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
          {/* KPI Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Stages</p><p className="text-2xl font-bold text-slate-800 mt-1">{summary.total_stages}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Completed</p><p className="text-2xl font-bold text-emerald-600 mt-1">{summary.completed}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">In Progress</p><p className="text-2xl font-bold text-blue-600 mt-1">{summary.in_progress}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Delayed</p><p className="text-2xl font-bold text-red-600 mt-1">{summary.delayed}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500 uppercase">Not Started</p><p className="text-2xl font-bold text-slate-400 mt-1">{summary.not_started}</p></div>
            <div className="glass-card p-4 text-center border-2 border-violet-200"><p className="text-xs text-slate-500 uppercase">Overall</p><p className="text-2xl font-bold text-violet-600 mt-1">{summary.overall_percent}%</p></div>
          </div>

          {/* Action Buttons */}
          {siteId && summary && (
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" size="sm" onClick={async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/auto-progress`); toast.success(r.data.message); load(siteId); }} data-testid="wp-auto-progress">
                <CheckCircle className="w-4 h-4 mr-1" />Auto-Progress
              </Button>
              <Button variant="outline" size="sm" onClick={async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/cascade-check`); toast.success(`${r.data.delayed_stages} delayed, ${r.data.cascaded_stages.length} cascaded`); load(siteId); }} data-testid="wp-cascade">
                <AlertTriangle className="w-4 h-4 mr-1" />Cascade Check
              </Button>
              <Button variant="outline" size="sm" onClick={async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/run-alerts`); toast.success(`${r.data.alerts_generated} alerts generated`); load(siteId); }} data-testid="wp-run-alerts">
                <Clock className="w-4 h-4 mr-1" />Run Alerts
              </Button>
            </div>
          )}

          {/* Alert Badges */}
          {data?.alerts?.unread > 0 && (
            <div className="glass-card p-4 border-l-4 border-amber-400 bg-amber-50">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-amber-500" />
                <p className="font-medium text-amber-800">{data.alerts.unread} unread alert(s)</p>
              </div>
              <div className="mt-2 space-y-1">
                {data.alerts.alerts?.filter(a => !a.is_read).slice(0, 5).map(a => (
                  <p key={a.id} className="text-xs text-amber-700">{a.severity === 'critical' ? '🔴' : a.severity === 'high' ? '🟠' : '🟡'} {a.message}</p>
                ))}
              </div>
            </div>
          )}

          {/* Quick Actions */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <button onClick={() => navigate(`/work-programme/matrix/${siteId}`)} className="glass-card p-6 text-left hover:shadow-lg transition-shadow group" data-testid="wp-go-matrix">
              <BarChart3 className="w-8 h-8 text-violet-500 mb-3" />
              <h3 className="font-bold text-slate-800 group-hover:text-violet-600">Stage Matrix</h3>
              <p className="text-sm text-slate-500 mt-1">View & edit the monthly % grid</p>
              <ArrowRight className="w-4 h-4 text-slate-400 mt-2 group-hover:translate-x-1 transition-transform" />
            </button>
            <button onClick={() => navigate(`/work-programme/boq/${siteId}`)} className="glass-card p-6 text-left hover:shadow-lg transition-shadow group" data-testid="wp-go-boq">
              <ClipboardList className="w-8 h-8 text-amber-500 mb-3" />
              <h3 className="font-bold text-slate-800 group-hover:text-amber-600">Stage Materials</h3>
              <p className="text-sm text-slate-500 mt-1">Planned, Target & Executed per stage</p>
              <ArrowRight className="w-4 h-4 text-slate-400 mt-2 group-hover:translate-x-1 transition-transform" />
            </button>
            <button onClick={() => navigate(`/work-programme/materials/${siteId}`)} className="glass-card p-6 text-left hover:shadow-lg transition-shadow group" data-testid="wp-go-materials">
              <CheckCircle className="w-8 h-8 text-emerald-500 mb-3" />
              <h3 className="font-bold text-slate-800 group-hover:text-emerald-600">Material Planning</h3>
              <p className="text-sm text-slate-500 mt-1">Expected, Target & Achieved tracking</p>
              <ArrowRight className="w-4 h-4 text-slate-400 mt-2 group-hover:translate-x-1 transition-transform" />
            </button>
          </div>

          {/* Stage List */}
          {summary.stages?.length > 0 && (
            <div className="glass-card overflow-hidden">
              <div className="p-4 border-b"><h2 className="font-bold text-slate-800">Stages</h2></div>
              <div className="divide-y divide-slate-100">
                {summary.stages.map(s => (
                  <div key={s.id} className="flex items-center justify-between p-4 hover:bg-slate-50 cursor-pointer" onClick={() => navigate(`/work-programme/stage/${s.id}`)}>
                    <div className="flex items-center gap-3">
                      <span className="w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold text-white" style={{backgroundColor: s.status === 'completed' ? '#10b981' : s.status === 'in_progress' ? '#3b82f6' : s.status === 'blocked' ? '#ef4444' : '#94a3b8'}}>{s.sequence}</span>
                      <div>
                        <p className="font-medium text-slate-800">{s.name}</p>
                        <p className="text-xs text-slate-500 capitalize">{s.status.replace('_', ' ')}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="w-32 bg-slate-200 rounded-full h-2"><div className="h-2 rounded-full bg-violet-500 transition-all" style={{width: `${Math.min(100, s.percent)}%`}} /></div>
                      <span className="text-sm font-bold text-slate-700 w-12 text-right">{s.percent}%</span>
                      <ArrowRight className="w-4 h-4 text-slate-400" />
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
    </div>
  );
};

export default WP_OverviewPage;
