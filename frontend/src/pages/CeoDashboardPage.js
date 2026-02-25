import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import {
  Building2, TrendingUp, TrendingDown, Users, DollarSign,
  AlertTriangle, CheckCircle, BarChart3, Zap, Shield,
  ArrowRight, Loader2, RefreshCw
} from 'lucide-react';
import { formatCurrency } from '../services/api';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

// ── Shared card ────────────────────────────────────────────────────────────
const KCard = ({ label, value, sub, icon:Icon, color, bg, trend, size='normal' }) => (
  <div style={{ borderRadius:16,padding:'18px 16px',
    background: bg || `linear-gradient(145deg,rgba(${color},0.08),rgba(${color},0.04))`,
    border:`1px solid rgba(${color},0.15)`,
    boxShadow:`0 4px 20px rgba(${color},0.08)`,
    transition:'transform 0.15s',
  }}
  onMouseEnter={e=>e.currentTarget.style.transform='translateY(-2px)'}
  onMouseLeave={e=>e.currentTarget.style.transform='translateY(0)'}>
    {Icon && <div style={{ width:34,height:34,borderRadius:10,marginBottom:12,
      background:`rgba(${color},0.15)`,display:'flex',alignItems:'center',justifyContent:'center' }}>
      <Icon style={{ width:16,height:16,color:`rgb(${color})` }} />
    </div>}
    <p style={{ fontSize:9,fontWeight:800,color:'rgba(255,255,255,0.35)',
      textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 6px' }}>{label}</p>
    <p style={{ fontSize: size==='large'?28:22, fontWeight:900,
      color:`rgb(${color})`, margin:0, letterSpacing:'-0.02em', lineHeight:1,
      textShadow:`0 0 20px rgba(${color},0.3)` }}>{value}</p>
    {sub && <p style={{ fontSize:10,color:'rgba(255,255,255,0.25)',margin:'5px 0 0',fontWeight:500 }}>{sub}</p>}
    {trend != null && (
      <div style={{ display:'flex',alignItems:'center',gap:4,marginTop:6 }}>
        {trend >= 0
          ? <TrendingUp style={{ width:10,height:10,color:'#22d3ee' }} />
          : <TrendingDown style={{ width:10,height:10,color:'#f87171' }} />}
        <span style={{ fontSize:9,color: trend>=0?'#22d3ee':'#f87171',fontWeight:700 }}>
          {Math.abs(trend)}% vs last month
        </span>
      </div>
    )}
  </div>
);

const Section = ({ title, children }) => (
  <div style={{ marginBottom:28 }}>
    <div style={{ display:'flex',alignItems:'center',gap:8,marginBottom:14 }}>
      <div style={{ height:1,width:16,background:'linear-gradient(to right,transparent,rgba(245,158,11,0.5))' }}/>
      <span style={{ fontSize:10,fontWeight:800,color:'rgba(245,158,11,0.6)',letterSpacing:'0.14em',textTransform:'uppercase' }}>{title}</span>
      <div style={{ height:1,flex:1,background:'linear-gradient(to right,rgba(245,158,11,0.3),transparent)' }}/>
    </div>
    {children}
  </div>
);

const CeoDashboardPage = () => {
  const navigate = useNavigate();
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [alerts,  setAlerts]  = useState([]);

  const load = async () => {
    setLoading(true);
    try {
      const [ov, al] = await Promise.all([
        api.get('/api/ceo/overview'),
        api.get('/api/ceo/alerts?limit=5'),
      ]);
      setData(ov.data);
      setAlerts(al.data.alerts || []);
    } catch (e) {
      console.error(e);
    } finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const k = data?.kpis || {};
  const ma = data?.module_adoption || {};
  const now = new Date().toLocaleDateString('en-IN',{month:'short',year:'numeric'});

  return (
    <div style={{ minHeight:'100vh', fontFamily:"'Manrope','Inter',sans-serif" }}>
      {/* Header */}
      <div style={{ marginBottom:28, display:'flex', alignItems:'center', justifyContent:'space-between', flexWrap:'wrap', gap:12 }}>
        <div>
          <div style={{ display:'flex',alignItems:'center',gap:8,marginBottom:4 }}>
            <div style={{ width:8,height:8,borderRadius:'50%',background:'#22d3ee',boxShadow:'0 0 8px #22d3ee' }}/>
            <span style={{ fontSize:10,fontWeight:800,color:'rgba(34,211,238,0.7)',letterSpacing:'0.15em' }}>
              LIVE PLATFORM DATA
            </span>
          </div>
          <h1 style={{ fontSize:26,fontWeight:900,color:'#fff',margin:0,letterSpacing:'-0.02em' }}>
            Command Center
          </h1>
          <p style={{ fontSize:11,color:'rgba(255,255,255,0.35)',margin:'4px 0 0' }}>
            {now} · All Companies Aggregated
          </p>
        </div>
        <button onClick={load} disabled={loading}
          style={{ display:'flex',alignItems:'center',gap:6,padding:'8px 16px',borderRadius:10,
            border:'1px solid rgba(245,158,11,0.2)',background:'rgba(245,158,11,0.06)',
            fontSize:11,fontWeight:700,color:'rgba(245,158,11,0.8)',cursor:'pointer' }}>
          <RefreshCw style={{ width:12,height:12,animation:loading?'spin 1s linear infinite':undefined }} />
          Refresh
        </button>
      </div>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'80px 0' }}>
          <div style={{ textAlign:'center' }}>
            <Loader2 style={{ width:32,height:32,color:'#f59e0b',animation:'spin 1s linear infinite',margin:'0 auto 12px' }} />
            <p style={{ color:'rgba(255,255,255,0.3)',fontSize:12 }}>Loading platform data…</p>
          </div>
        </div>
      ) : (
        <>
          {/* Row 1: Core KPIs */}
          <Section title="Platform KPIs">
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(160px,1fr))',gap:12 }}>
              <KCard label="Total Companies" value={k.total_companies||0}   icon={Building2}   color="245,158,11" size="large" />
              <KCard label="Active (7 days)"  value={k.active_7d||0}         icon={Zap}         color="34,211,238" />
              <KCard label="New Signups MTD"  value={k.new_signups_mtd||0}   icon={Users}       color="167,139,250" />
              <KCard label="Churn Risk"       value={k.churn_risk_count||0}  icon={AlertTriangle} color="248,113,113"
                sub="Inactive >14 days" />
            </div>
          </Section>

          {/* Row 2: Financial */}
          <Section title="Financial Overview (MTD)">
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(190px,1fr))',gap:12 }}>
              <KCard label="Total GMV"        value={formatCurrency(k.total_gmv_mtd||0)}        icon={DollarSign}   color="34,197,94"   />
              <KCard label="Collections"      value={formatCurrency(k.total_collections_mtd||0)} icon={TrendingUp}  color="34,211,238"  />
              <KCard label="Total Expenses"   value={formatCurrency(k.total_expenses_mtd||0)}    icon={BarChart3}    color="251,146,60"  />
              <KCard label="Challans MTD"     value={k.challans_mtd||0}                          icon={CheckCircle} color="167,139,250" />
            </div>
          </Section>

          {/* Module Adoption */}
          <Section title="Module Adoption">
            <div style={{ background:'rgba(255,255,255,0.03)',borderRadius:16,padding:'20px',border:'1px solid rgba(245,158,11,0.08)' }}>
              <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(140px,1fr))',gap:14 }}>
                {[
                  { label:'Bills',      count: ma.bills||0,    color:'#f59e0b',  of: k.total_companies||1 },
                  { label:'Payments',   count: ma.payments||0, color:'#22d3ee',  of: k.total_companies||1 },
                  { label:'Challans',   count: ma.challans||0, color:'#a78bfa',  of: k.total_companies||1 },
                ].map(({label,count,color,of})=>{
                  const pct = Math.round((count/Math.max(of,1))*100);
                  return (
                    <div key={label}>
                      <div style={{ display:'flex',justifyContent:'space-between',marginBottom:5 }}>
                        <span style={{ fontSize:11,fontWeight:700,color:'rgba(255,255,255,0.5)' }}>{label}</span>
                        <span style={{ fontSize:11,fontWeight:800,color }}>{count} co.</span>
                      </div>
                      <div style={{ height:5,background:'rgba(255,255,255,0.06)',borderRadius:3,overflow:'hidden' }}>
                        <div style={{ height:'100%',width:`${pct}%`,background:color,borderRadius:3,
                          boxShadow:`0 0 8px ${color}60`,transition:'width 0.5s' }}/>
                      </div>
                      <p style={{ fontSize:9,color:'rgba(255,255,255,0.2)',margin:'3px 0 0' }}>{pct}% adoption</p>
                    </div>
                  );
                })}
              </div>
            </div>
          </Section>

          {/* Recent Alerts */}
          {alerts.length > 0 && (
            <Section title="Risk Alerts">
              <div style={{ display:'flex',flexDirection:'column',gap:8 }}>
                {alerts.slice(0,4).map((a,i)=>(
                  <div key={i} style={{ display:'flex',alignItems:'center',gap:12,padding:'12px 14px',
                    borderRadius:12,background:'rgba(255,255,255,0.03)',
                    border:`1px solid rgba(${a.severity==='high'?'248,113,113':a.severity==='medium'?'251,146,60':'245,158,11'},0.15)` }}>
                    <div style={{ width:28,height:28,borderRadius:8,flexShrink:0,
                      background:`rgba(${a.severity==='high'?'248,113,113':a.severity==='medium'?'251,146,60':'245,158,11'},0.12)`,
                      display:'flex',alignItems:'center',justifyContent:'center' }}>
                      <AlertTriangle style={{ width:13,height:13,
                        color:`rgb(${a.severity==='high'?'248,113,113':a.severity==='medium'?'251,146,60':'245,158,11'})` }} />
                    </div>
                    <div style={{ flex:1,minWidth:0 }}>
                      <p style={{ fontSize:12,fontWeight:700,color:'rgba(255,255,255,0.7)',margin:0,
                        overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}>
                        {a.company_name}
                      </p>
                      <p style={{ fontSize:10,color:'rgba(255,255,255,0.3)',margin:'1px 0 0' }}>{a.message}</p>
                    </div>
                    <span style={{ fontSize:8,fontWeight:800,padding:'2px 8px',borderRadius:20,flexShrink:0,
                      background:`rgba(${a.severity==='high'?'248,113,113':a.severity==='medium'?'251,146,60':'245,158,11'},0.15)`,
                      color:`rgb(${a.severity==='high'?'248,113,113':a.severity==='medium'?'251,146,60':'245,158,11'})`,
                      textTransform:'uppercase' }}>{a.severity}</span>
                  </div>
                ))}
                <button onClick={() => navigate('/ceo/alerts')}
                  style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:6,
                    padding:'10px',borderRadius:10,border:'1px solid rgba(245,158,11,0.15)',
                    background:'transparent',fontSize:11,fontWeight:700,color:'rgba(245,158,11,0.5)',
                    cursor:'pointer',marginTop:2 }}>
                  View all alerts <ArrowRight style={{ width:12,height:12 }} />
                </button>
              </div>
            </Section>
          )}

          {/* Quick nav */}
          <Section title="Quick Actions">
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(180px,1fr))',gap:10 }}>
              {[
                { label:'All Companies', desc:'Cards + health scores', path:'/ceo/companies', color:'245,158,11' },
                { label:'Risk Alerts',   desc:'Churn + stuck onboarding', path:'/ceo/alerts', color:'248,113,113' },
              ].map(({label,desc,path,color})=>(
                <button key={path} onClick={()=>navigate(path)}
                  style={{ borderRadius:14,padding:'16px',textAlign:'left',cursor:'pointer',
                    background:`rgba(${color},0.05)`,border:`1px solid rgba(${color},0.15)`,
                    transition:'all 0.15s' }}
                  onMouseEnter={e=>{e.currentTarget.style.background=`rgba(${color},0.1)`;e.currentTarget.style.transform='translateY(-2px)';}}
                  onMouseLeave={e=>{e.currentTarget.style.background=`rgba(${color},0.05)`;e.currentTarget.style.transform='translateY(0)';}}>
                  <p style={{ fontSize:13,fontWeight:800,color:`rgb(${color})`,margin:'0 0 4px' }}>{label}</p>
                  <p style={{ fontSize:10,color:'rgba(255,255,255,0.3)',margin:0 }}>{desc}</p>
                  <ArrowRight style={{ width:12,height:12,color:`rgba(${color},0.5)`,marginTop:8 }} />
                </button>
              ))}
            </div>
          </Section>
        </>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoDashboardPage;
