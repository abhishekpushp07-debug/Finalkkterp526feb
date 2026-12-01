import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { ClipboardList, ArrowRight, AlertTriangle, CheckCircle, Clock, Loader2, BarChart3, Settings, Building2, Package } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { FullscreenToggle } from '../components/ui/fullscreen-toggle';

const API = '';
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
  const siteName = nonOffice.find(s => s.id === siteId)?.name || 'Site';

  const KPICard = ({ label, value, color, bg, icon: Icon, suffix='' }) => (
    <div style={{ background: bg, borderRadius:14, padding:'16px 14px',
      border:`1px solid ${color}22`,
      boxShadow:`0 4px 14px ${color}15, 0 1px 3px rgba(0,0,0,0.06)`,
      textAlign:'center', transition:'transform 0.15s',
    }}
    onMouseEnter={e=>e.currentTarget.style.transform='translateY(-2px)'}
    onMouseLeave={e=>e.currentTarget.style.transform='translateY(0)'}>
      {Icon && <div style={{ width:32,height:32,borderRadius:9,background:`${color}18`,
        display:'flex',alignItems:'center',justifyContent:'center',margin:'0 auto 8px' }}>
        <Icon style={{ width:15,height:15,color }} />
      </div>}
      <p style={{ fontSize:8,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 4px' }}>{label}</p>
      <p style={{ fontSize:22,fontWeight:900,color,margin:0,letterSpacing:'-0.02em',lineHeight:1 }}>
        {value}{suffix}
      </p>
    </div>
  );

  return (
    <div className="-m-4 sm:-m-6 min-h-screen"
      style={{ background:'linear-gradient(160deg,#f5f3ff 0%,#fdf4ff 35%,#f8fafc 100%)' }}
      data-testid="wp-overview">
      <div style={{ maxWidth:1400, margin:'0 auto', padding:'24px 24px' }}>

        {/* ── Header ── */}
        <div style={{ background:'linear-gradient(145deg,rgba(124,58,237,0.08),rgba(79,70,229,0.05))',
          borderRadius:20, padding:'20px 24px', marginBottom:20,
          border:'1px solid rgba(124,58,237,0.12)',
          boxShadow:'0 4px 20px rgba(124,58,237,0.06)',
          display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:14 }}>
          <div style={{ display:'flex',alignItems:'center',gap:14 }}>
            <div style={{ width:46,height:46,borderRadius:13,
              background:'linear-gradient(135deg,#7c3aed,#4f46e5)',
              display:'flex',alignItems:'center',justifyContent:'center',
              boxShadow:'0 6px 18px rgba(124,58,237,0.3)' }}>
              <ClipboardList style={{ width:22,height:22,color:'#fff' }} />
            </div>
            <div>
              <h1 style={{ fontSize:20,fontWeight:900,color:'#0f172a',margin:0,letterSpacing:'-0.02em' }}
                data-testid="wp-title">Work Programme</h1>
              <p style={{ fontSize:11,color:'#94a3b8',margin:'2px 0 0',fontWeight:500 }}>
                Stage planning · Materials · Progress tracking
              </p>
            </div>
          </div>
          <div style={{ display:'flex',alignItems:'center',gap:8 }}>
            <Select value={siteId} onValueChange={handleSiteChange}>
              <SelectTrigger style={{ width:200,height:38,borderRadius:10,
                border:'1.5px solid rgba(124,58,237,0.2)',background:'rgba(255,255,255,0.8)',
                fontSize:13,fontWeight:700 }} data-testid="wp-site-select">
                <SelectValue placeholder="Select Site" />
              </SelectTrigger>
              <SelectContent>
                {nonOffice.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
              </SelectContent>
            </Select>
            {siteId && (
              <Button variant="outline" size="sm" onClick={() => setShowConfig(true)}
                style={{ height:38,borderRadius:10,border:'1.5px solid rgba(124,58,237,0.2)' }}>
                <Settings style={{ width:14,height:14 }} />
              </Button>
            )}
          </div>
        </div>

        {/* ── ALL-SITES OVERVIEW KPIs ── */}
        {kpiAll && (
          <div style={{ marginBottom:20 }}>
            <div style={{ display:'flex',alignItems:'center',gap:8,marginBottom:12 }}>
              <div style={{ height:1,width:16,background:'linear-gradient(to right,transparent,rgba(124,58,237,0.4))' }}/>
              <span style={{ fontSize:10,fontWeight:800,color:'rgba(124,58,237,0.6)',letterSpacing:'0.12em',textTransform:'uppercase' }}>All Sites Overview</span>
              <div style={{ height:1,flex:1,background:'linear-gradient(to right,rgba(124,58,237,0.2),transparent)' }}/>
            </div>
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(120px,1fr))',gap:10 }}>
              <KPICard label="Sites"        value={kpiAll.sites}          color="#7c3aed" bg="linear-gradient(145deg,#faf5ff,#f5f3ff)" icon={Building2} />
              <KPICard label="Total Stages" value={kpiAll.totalStages}    color="#475569" bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" icon={ClipboardList} />
              <KPICard label="Completed"    value={kpiAll.completed}      color="#059669" bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" icon={CheckCircle} />
              <KPICard label="In Progress"  value={kpiAll.inProgress}     color="#0284c7" bg="linear-gradient(145deg,#f0f9ff,#e0f2fe)" icon={Clock} />
              <KPICard label="Delayed"      value={kpiAll.delayed}        color="#e11d48" bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" icon={AlertTriangle} />
              <KPICard label="Avg Progress" value={kpiAll.avgProgress}    color="#d97706" bg="linear-gradient(145deg,#fffbeb,#fef3c7)" icon={BarChart3} suffix="%" />
              <KPICard label="Materials"    value={kpiAll.totalMaterials} color="#0891b2" bg="linear-gradient(145deg,#ecfeff,#cffafe)" icon={Package} />
              <KPICard label="Short Items"  value={kpiAll.shortItems}     color="#e11d48" bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" icon={AlertTriangle} />
            </div>
          </div>
        )}

        {/* ── Empty state ── */}
        {!siteId && (
          <div style={{ borderRadius:20,padding:'64px 20px',textAlign:'center',
            background:'linear-gradient(145deg,rgba(124,58,237,0.04),rgba(79,70,229,0.03))',
            border:'1px dashed rgba(124,58,237,0.15)' }}>
            <div style={{ width:72,height:72,borderRadius:20,margin:'0 auto 18px',
              background:'linear-gradient(135deg,rgba(124,58,237,0.1),rgba(79,70,229,0.08))',
              display:'flex',alignItems:'center',justifyContent:'center' }}>
              <ClipboardList style={{ width:32,height:32,color:'#7c3aed',opacity:0.5 }} />
            </div>
            <h2 style={{ fontSize:16,fontWeight:900,color:'#0f172a',margin:'0 0 6px' }}>Select a Site</h2>
            <p style={{ fontSize:13,color:'#94a3b8' }}>Choose a construction site to view its work programme</p>
          </div>
        )}

        {/* ── Loading ── */}
        {loading && (
          <div style={{ display:'flex',flexDirection:'column',alignItems:'center',padding:'60px 0',gap:12 }}>
            <Loader2 style={{ width:28,height:28,color:'#7c3aed',animation:'spin 1s linear infinite' }} />
            <p style={{ fontSize:12,color:'#94a3b8' }}>Loading {siteName}…</p>
          </div>
        )}

        {/* ── SINGLE-SITE KPIs ── */}
        {siteId && !loading && summary && (
          <>
            <div style={{ display:'flex',alignItems:'center',gap:8,marginBottom:12 }}>
              <div style={{ height:1,width:16,background:'linear-gradient(to right,transparent,rgba(124,58,237,0.4))' }}/>
              <span style={{ fontSize:10,fontWeight:800,color:'rgba(124,58,237,0.6)',letterSpacing:'0.12em',textTransform:'uppercase' }}>
                {siteName} · Stage Summary
              </span>
              <div style={{ height:1,flex:1,background:'linear-gradient(to right,rgba(124,58,237,0.2),transparent)' }}/>
            </div>
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(130px,1fr))',gap:12,marginBottom:20 }}>
              <KPICard label="Total Stages" value={summary.total_stages}    color="#475569" bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" icon={ClipboardList} />
              <KPICard label="Completed"    value={summary.completed}       color="#059669" bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" icon={CheckCircle} />
              <KPICard label="In Progress"  value={summary.in_progress}     color="#0284c7" bg="linear-gradient(145deg,#f0f9ff,#e0f2fe)" icon={Clock} />
              <KPICard label="Delayed"      value={summary.delayed}         color="#e11d48" bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" icon={AlertTriangle} />
              <KPICard label="Not Started"  value={summary.not_started}     color="#94a3b8" bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" icon={ClipboardList} />
              <div style={{ background:'linear-gradient(145deg,#faf5ff,#f3e8ff)',borderRadius:14,padding:'16px 14px',
                border:'1.5px solid rgba(124,58,237,0.2)',textAlign:'center',
                boxShadow:'0 6px 20px rgba(124,58,237,0.12)',
                transition:'transform 0.15s',
              }}
              onMouseEnter={e=>e.currentTarget.style.transform='translateY(-2px)'}
              onMouseLeave={e=>e.currentTarget.style.transform='translateY(0)'}>
                <div style={{ width:32,height:32,borderRadius:9,background:'rgba(124,58,237,0.15)',
                  display:'flex',alignItems:'center',justifyContent:'center',margin:'0 auto 8px' }}>
                  <BarChart3 style={{ width:15,height:15,color:'#7c3aed' }} />
                </div>
                <p style={{ fontSize:8,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 4px' }}>Overall</p>
                <p style={{ fontSize:22,fontWeight:900,color:'#7c3aed',margin:0,letterSpacing:'-0.02em' }}>{summary.overall_percent}%</p>
                {/* Mini progress bar */}
                <div style={{ height:3,background:'rgba(124,58,237,0.1)',borderRadius:2,marginTop:6,overflow:'hidden' }}>
                  <div style={{ height:'100%',width:`${summary.overall_percent}%`,
                    background:'linear-gradient(90deg,#7c3aed,#a855f7)',borderRadius:2,transition:'width 0.5s' }}/>
                </div>
              </div>
            </div>

            {/* ── Action buttons ── */}
            <div style={{ display:'flex',flexWrap:'wrap',gap:8,marginBottom:20 }}>
              {[
                { label:'Auto-Progress', icon:CheckCircle, color:'#059669',
                  action: async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/auto-progress`); toast.success(r.data.message); loadSite(siteId); }},
                { label:'Cascade Check', icon:AlertTriangle, color:'#d97706',
                  action: async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/cascade-check`); toast.success(`${r.data.delayed_stages} delayed`); loadSite(siteId); }},
                { label:'Run Alerts', icon:Clock, color:'#0284c7',
                  action: async () => { const r = await api.post(`/api/work-programme/sites/${siteId}/run-alerts`); toast.success(`${r.data.alerts_generated} alerts`); loadSite(siteId); }},
              ].map(({label,icon:Icon,color,action},i)=>(
                <button key={i} onClick={action}
                  style={{ display:'flex',alignItems:'center',gap:6,padding:'7px 14px',borderRadius:9,
                    border:`1.5px solid ${color}30`,background:`${color}08`,
                    fontSize:11,fontWeight:700,color,cursor:'pointer',transition:'all 0.15s' }}
                  onMouseEnter={e=>{e.currentTarget.style.background=`${color}15`;e.currentTarget.style.transform='translateY(-1px)';}}
                  onMouseLeave={e=>{e.currentTarget.style.background=`${color}08`;e.currentTarget.style.transform='translateY(0)';}}>
                  <Icon style={{ width:13,height:13 }}/>{label}
                </button>
              ))}
            </div>

            {/* ── Alerts ── */}
            {data?.alerts?.unread > 0 && (
              <div style={{ borderRadius:14,padding:'14px 16px',
                background:'linear-gradient(135deg,#fffbeb,#fef3c7)',
                border:'1px solid rgba(217,119,6,0.2)',marginBottom:20,
                display:'flex',gap:10,alignItems:'flex-start' }}>
                <AlertTriangle style={{ width:16,height:16,color:'#d97706',flexShrink:0,marginTop:1 }} />
                <div>
                  <p style={{ fontSize:12,fontWeight:700,color:'#92400e',margin:'0 0 4px' }}>{data.alerts.unread} alert(s) require attention</p>
                  {data.alerts.alerts?.filter(a=>!a.is_read).slice(0,3).map(a=>(
                    <p key={a.id} style={{ fontSize:10,color:'#a16207',margin:'2px 0' }}>
                      {a.severity==='critical'?'🔴':a.severity==='high'?'🟠':'🟡'} {a.message}
                    </p>
                  ))}
                </div>
              </div>
            )}

            {/* Navigation cards */}
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(200px,1fr))',gap:12,marginBottom:20 }}>
              {[
                { label:'Stage Matrix', desc:'View & edit monthly % grid', icon:BarChart3, color:'#7c3aed', path:`/work-programme/matrix/${siteId}` },
                { label:'Stage Materials', desc:'Expected, Target & Achieved', icon:ClipboardList, color:'#d97706', path:`/work-programme/materials/${siteId}` },
                { label:'Reports', desc:'10 reports: Stock, Execution', icon:CheckCircle, color:'#059669', path:`/work-programme/reports` },
              ].map(({label,desc,icon:Icon,color,path},i)=>(
                <button key={i} onClick={() => navigate(path)}
                  style={{ borderRadius:14,padding:'16px',textAlign:'left',cursor:'pointer',
                    background:'rgba(255,255,255,0.8)',border:`1px solid ${color}18`,
                    boxShadow:`0 4px 14px ${color}10`,transition:'all 0.15s',
                    backdropFilter:'blur(8px)' }}
                  onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-2px)';e.currentTarget.style.boxShadow=`0 8px 24px ${color}20`;}}
                  onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow=`0 4px 14px ${color}10`;}}>
                  <div style={{ width:36,height:36,borderRadius:10,background:`${color}12`,
                    display:'flex',alignItems:'center',justifyContent:'center',marginBottom:10 }}>
                    <Icon style={{ width:18,height:18,color }} />
                  </div>
                  <p style={{ fontSize:13,fontWeight:800,color:'#0f172a',margin:'0 0 3px' }}>{label}</p>
                  <p style={{ fontSize:10,color:'#94a3b8',margin:'0 0 10px' }}>{desc}</p>
                  <ArrowRight style={{ width:13,height:13,color }} />
                </button>
              ))}
            </div>

            {/* Stages list */}
            {summary.stages?.length > 0 && (
              <div style={{ borderRadius:16,overflow:'hidden',border:'1px solid rgba(124,58,237,0.1)',
                background:'rgba(255,255,255,0.8)',backdropFilter:'blur(12px)',boxShadow:'0 4px 16px rgba(124,58,237,0.06)' }}>
                <div style={{ padding:'14px 20px',borderBottom:'1px solid rgba(124,58,237,0.08)',
                  background:'linear-gradient(135deg,rgba(124,58,237,0.04),rgba(79,70,229,0.02))' }}>
                  <h2 style={{ fontSize:13,fontWeight:800,color:'#0f172a',margin:0 }}>Stages</h2>
                </div>
                <div>
                  {summary.stages.map((s,idx) => {
                    const statusColor = s.status==='completed'?'#059669':s.status==='in_progress'?'#0284c7':s.status==='delayed'?'#e11d48':'#94a3b8';
                    return (
                      <div key={s.id}
                        style={{ display:'flex',alignItems:'center',justifyContent:'space-between',
                          padding:'12px 20px',cursor:'pointer',transition:'background 0.1s',
                          borderBottom: idx < summary.stages.length-1 ? '1px solid rgba(124,58,237,0.05)' : 'none' }}
                        onClick={() => navigate(`/work-programme/stage/${s.id}`)}
                        onMouseEnter={e=>e.currentTarget.style.background='rgba(124,58,237,0.03)'}
                        onMouseLeave={e=>e.currentTarget.style.background='transparent'}>
                        <div style={{ display:'flex',alignItems:'center',gap:12 }}>
                          <div style={{ width:32,height:32,borderRadius:9,flexShrink:0,
                            background:statusColor,display:'flex',alignItems:'center',justifyContent:'center',
                            fontSize:11,fontWeight:900,color:'#fff' }}>{s.sequence}</div>
                          <div>
                            <p style={{ fontSize:13,fontWeight:700,color:'#0f172a',margin:0 }}>{s.name}</p>
                            <p style={{ fontSize:10,color:'#94a3b8',margin:'1px 0 0',textTransform:'capitalize' }}>
                              {(s.status||'pending').replace('_',' ')}
                            </p>
                          </div>
                        </div>
                        <div style={{ display:'flex',alignItems:'center',gap:12,flexShrink:0 }}>
                          <div style={{ width:100,height:4,background:'rgba(124,58,237,0.1)',borderRadius:3,overflow:'hidden' }}>
                            <div style={{ height:'100%',width:`${Math.min(100,s.percent)}%`,
                              background:`linear-gradient(90deg,${statusColor},${statusColor}99)`,
                              borderRadius:3,transition:'width 0.5s' }}/>
                          </div>
                          <span style={{ fontSize:12,fontWeight:800,color:statusColor,width:36,textAlign:'right' }}>
                            {s.percent}%
                          </span>
                          <ArrowRight style={{ width:13,height:13,color:'#cbd5e1' }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

          {summary.total_stages === 0 && (
            <div style={{ borderRadius:16,padding:'48px 20px',textAlign:'center',
              background:'rgba(255,255,255,0.6)',border:'1px dashed rgba(124,58,237,0.15)' }}>
              <Clock style={{ width:48,height:48,color:'rgba(124,58,237,0.3)',margin:'0 auto 14px' }} />
              <h2 style={{ fontSize:15,fontWeight:800,color:'#0f172a',margin:'0 0 6px' }}>No stages yet</h2>
              <p style={{ fontSize:12,color:'#94a3b8',marginBottom:16 }}>Create stages in the Stage Matrix to get started</p>
              <button onClick={() => navigate(`/work-programme/matrix/${siteId}`)}
                style={{ padding:'9px 20px',borderRadius:10,border:'none',
                  background:'linear-gradient(135deg,#7c3aed,#4f46e5)',color:'#fff',fontSize:13,fontWeight:700,cursor:'pointer',
                  boxShadow:'0 4px 14px rgba(124,58,237,0.3)' }}>
                Open Stage Matrix
              </button>
            </div>
          )}
        </>
      )}

      {/* Config Dialog */}
      {showConfig && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center" data-testid="wp-config-overlay">
          <div data-fs-panel="" className="relative bg-white rounded-xl p-6 w-full max-w-sm mx-4" onClick={e => e.stopPropagation()}>
            <FullscreenToggle className="absolute right-3 top-3" testId="wp-config-fullscreen" />
            <h3 className="text-lg font-bold text-slate-800 mb-4">Project Settings</h3>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium text-slate-700">Total Project Duration (months)</label>
                <Input type="number" value={configMonths} onChange={e => setConfigMonths(Math.max(1, Math.min(60, parseInt(e.target.value) || 18)))} min={1} max={60} className="mt-1" />
                <p className="text-xs text-slate-400 mt-1">Set 1-60 months for this project</p>
              </div>
            </div>
            <div className="flex gap-2 mt-6">
              <Button variant="outline" onClick={() => setShowConfig(false)} className="flex-1" data-testid="wp-config-cancel">Cancel</Button>
              <Button onClick={saveConfig} className="flex-1 bg-violet-600 hover:bg-violet-700">Save</Button>
            </div>
          </div>
        </div>
      )}
      </div>
    </div>
  );
};

export default WP_OverviewPage;
