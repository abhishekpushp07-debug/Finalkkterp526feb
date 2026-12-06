import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from '../services/managedAxios';
import { Building2, Users, AlertTriangle, TrendingUp, TrendingDown, BarChart3,
  ArrowRight, Loader2, RefreshCw, DollarSign, CheckCircle, Zap } from 'lucide-react';
import { formatCurrency } from '../services/api';
import { C } from '../components/CeoLayout';
import PageSkeleton from '../components/PageSkeleton';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

/* ── Shared KPI card ─────────────────────────────────────────────────────── */
const KCard = ({ label, value, sub, icon:Icon, accent, bold }) => (
  <div style={{ background:C.bgCard, borderRadius:12, padding:'18px 16px',
    border:`1px solid ${C.border}`, transition:'border-color 0.15s' }}
  onMouseEnter={e=>e.currentTarget.style.borderColor=C.borderHi}
  onMouseLeave={e=>e.currentTarget.style.borderColor=C.border}>
    {Icon && (
      <div style={{ width:30,height:30,borderRadius:8,marginBottom:14,
        background:`${accent}18`, display:'flex',alignItems:'center',justifyContent:'center' }}>
        <Icon style={{ width:14,height:14,color:accent }} />
      </div>
    )}
    <p style={{ fontSize:9,fontWeight:700,color:C.label,textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 6px' }}>
      {label}
    </p>
    <p style={{ fontSize: bold ? 30 : 24, fontWeight:900, color:C.text,
      margin:0, letterSpacing:'-0.03em', lineHeight:1 }}>
      {value}
    </p>
    {sub && <p style={{ fontSize:10,color:C.textMuted,margin:'6px 0 0',fontWeight:500 }}>{sub}</p>}
  </div>
);

const Divider = ({ title }) => (
  <div style={{ display:'flex',alignItems:'center',gap:10,margin:'28px 0 14px' }}>
    <span style={{ fontSize:10,fontWeight:700,color:C.label,letterSpacing:'0.12em',textTransform:'uppercase',whiteSpace:'nowrap' }}>
      {title}
    </span>
    <div style={{ flex:1,height:1,background:C.divider }}/>
  </div>
);

const CeoDashboardPage = () => {
  const navigate = useNavigate();
  const [data, setData]     = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [initialLoad, setInitialLoad] = useState(true);
  // C2: KPI filters
  const [fromDate, setFromDate] = useState('');
  const [toDate,   setToDate]   = useState('');
  const [segment,  setSegment]  = useState('all');

  const load = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ segment });
      if (fromDate) params.append('from_date', fromDate);
      if (toDate)   params.append('to_date', toDate);
      const [ov, al] = await Promise.all([
        api.get(`/api/ceo/overview?${params}`),
        api.get('/api/ceo/alerts?limit=5'),
      ]);
      setData(ov.data);
      setAlerts(al.data.alerts || []);
    } catch (e) { console.error(e); }
    finally { setLoading(false); setInitialLoad(false); }
  };
  useEffect(() => { load(); }, [segment, fromDate, toDate]);

  // ── INSTANT UI: Show skeleton immediately ──
  if (initialLoad) return <PageSkeleton type="dashboard" />;

  const k  = data?.kpis || {};
  const ma = data?.module_adoption || {};

  return (
    <div data-testid="ceo-dashboard-page" style={{ fontFamily:"'Manrope','Inter',sans-serif", maxWidth:1280 }}>

      {/* Header */}
      <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12,marginBottom:4 }}>
        <div>
          <div style={{ display:'flex',alignItems:'center',gap:7,marginBottom:4 }}>
            <div style={{ width:7,height:7,borderRadius:'50%',background:C.blue,
              boxShadow:`0 0 6px ${C.blue}` }}/>
            <span style={{ fontSize:9,fontWeight:700,color:C.blue,letterSpacing:'0.14em' }}>
              LIVE · ALL COMPANIES
            </span>
          </div>
          <h1 style={{ fontSize:28,fontWeight:900,color:C.text,margin:0,letterSpacing:'-0.03em' }}>
            Command Center
          </h1>
        </div>
        <button onClick={load} disabled={loading}
          style={{ display:'flex',alignItems:'center',gap:6,padding:'8px 14px',borderRadius:8,
            border:`1px solid ${C.border}`,background:'transparent',
            fontSize:11,fontWeight:600,color:C.textSub,cursor:'pointer',transition:'all 0.12s' }}
          onMouseEnter={e=>{e.currentTarget.style.background=C.bgHover;e.currentTarget.style.color=C.text;}}
          onMouseLeave={e=>{e.currentTarget.style.background='transparent';e.currentTarget.style.color=C.textSub;}}>
          <RefreshCw style={{ width:12,height:12,animation:loading?'spin 1s linear infinite':undefined }}/>
          Refresh
        </button>
      </div>

      {/* C2: KPI Filters — date range + segment */}
      <div style={{ display:'flex',flexWrap:'wrap',gap:10,marginBottom:4,
        padding:'12px 14px',background:C.bgCard,borderRadius:10,border:`1px solid ${C.border}` }}>
        {/* Date range */}
        <div style={{ display:'flex',flexWrap:'wrap',alignItems:'center',gap:6 }}>
          <span style={{ fontSize:9,fontWeight:700,color:C.label,textTransform:'uppercase',letterSpacing:'0.1em' }}>From</span>
          <input type="date" value={fromDate} onChange={e=>setFromDate(e.target.value)}
            style={{ height:30,padding:'0 8px',fontSize:11,background:'rgba(255,255,255,0.05)',
              border:`1px solid ${C.border}`,borderRadius:6,color:C.text,outline:'none' }}/>
          <span style={{ fontSize:9,fontWeight:700,color:C.label,textTransform:'uppercase',letterSpacing:'0.1em' }}>To</span>
          <input type="date" value={toDate} onChange={e=>setToDate(e.target.value)}
            style={{ height:30,padding:'0 8px',fontSize:11,background:'rgba(255,255,255,0.05)',
              border:`1px solid ${C.border}`,borderRadius:6,color:C.text,outline:'none' }}/>
        </div>
        {/* Segment */}
        <div style={{ display:'flex',gap:5,flexWrap:'wrap' }}>
          {[
            {k:'all',l:'All',c:C.text},
            {k:'healthy',l:'Healthy',c:'#30d158'},
            {k:'atrisk',l:'At Risk',c:'#ffd60a'},
            {k:'critical',l:'Critical',c:'#ff3b30'},
            {k:'inactive_7d',l:'7d Inactive',c:'#ff9f0a'},
          ].map(({k,l,c})=>(
            <button key={k} onClick={()=>setSegment(k)}
              style={{ padding:'4px 10px',borderRadius:20,cursor:'pointer',fontSize:10,fontWeight:700,
                background:segment===k?`${c}18`:'transparent',border:`1px solid ${segment===k?`${c}40`:C.border}`,
                color:segment===k?c:C.textSub,transition:'all 0.12s' }}>
              {l}
            </button>
          ))}
          {(fromDate||toDate||segment!=='all') && (
            <button onClick={()=>{setFromDate('');setToDate('');setSegment('all');}}
              style={{ padding:'4px 10px',borderRadius:20,cursor:'pointer',fontSize:10,fontWeight:700,
                background:'transparent',border:`1px solid ${C.border}`,color:C.textMuted }}>
              Clear ×
            </button>
          )}
        </div>
        {/* Active filter badge */}
        {data?.segment && data.segment !== 'all' && (
          <span style={{ fontSize:9,fontWeight:700,padding:'2px 8px',borderRadius:20,
            background:'rgba(10,132,255,0.12)',color:C.blue,marginLeft:'auto',alignSelf:'center' }}>
            Filtered: {data.segment} · {data.period?.from} → {data.period?.to}
          </span>
        )}
      </div>

      {loading ? (
        <div style={{ display:'flex',alignItems:'center',justifyContent:'center',padding:'100px 0',flexDirection:'column',gap:12 }}>
          <Loader2 style={{ width:28,height:28,color:C.blue,animation:'spin 1s linear infinite' }}/>
          <p style={{ fontSize:12,color:C.textMuted }}>Loading platform data…</p>
        </div>
      ) : (
        <>
          {/* Platform KPIs */}
          <Divider title="Platform" />
          <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(170px,1fr))',gap:10 }}>
            <KCard label="Total Companies" value={k.total_companies||0} icon={Building2}      accent={C.text} bold />
            <KCard label="Active 7 Days"   value={k.active_7d||0}      icon={Zap}            accent={C.blue}  />
            <KCard label="New Signups MTD" value={k.new_signups_mtd||0} icon={Users}          accent={C.green} />
            <KCard label="Churn Risk"      value={k.churn_risk_count||0} icon={AlertTriangle} accent={C.red}
              sub="Inactive >14 days" />
          </div>

          {/* Financial */}
          <Divider title="Financial MTD" />
          <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(190px,1fr))',gap:10 }}>
            <KCard label="Total GMV"      value={formatCurrency(k.total_gmv_mtd||0)}         icon={DollarSign}  accent={C.text}  />
            <KCard label="Collections"    value={formatCurrency(k.total_collections_mtd||0)}  icon={TrendingUp}  accent={C.blue}  />
            <KCard label="Total Expenses" value={formatCurrency(k.total_expenses_mtd||0)}     icon={BarChart3}   accent={C.textSub}/>
            <KCard label="Challans MTD"   value={k.challans_mtd||0}                           icon={CheckCircle} accent={C.green} />
          </div>

          {/* Module Adoption */}
          <Divider title="Module Adoption" />
          <div style={{ background:C.bgCard,borderRadius:12,padding:'18px 20px',border:`1px solid ${C.border}` }}>
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(140px,1fr))',gap:16 }}>
              {[
                { label:'Bills',         count:ma.bills||0,         color:C.text },
                { label:'Payments',      count:ma.payments||0,      color:C.blue },
                { label:'Challans',      count:ma.challans||0,      color:C.green },
                { label:'Govt Receipts', count:ma.govt_receipts||0, color:C.yellow },
                { label:'Salary',        count:ma.salary||0,        color:'#ff9f0a' },
                { label:'Ledger',        count:ma.ledger||0,        color:C.textSub },
              ].map(({label,count,color})=>{
                const total = Math.max(k.total_companies||1, 1);
                const pct   = Math.round((count/total)*100);
                return (
                  <div key={label}>
                    <div style={{ display:'flex',justifyContent:'space-between',marginBottom:6 }}>
                      <span style={{ fontSize:11,fontWeight:700,color:C.textSub }}>{label}</span>
                      <span style={{ fontSize:11,fontWeight:700,color }}>{count}</span>
                    </div>
                    <div style={{ height:3,background:'rgba(255,255,255,0.06)',borderRadius:2,overflow:'hidden' }}>
                      <div style={{ height:'100%',width:`${pct}%`,background:color,borderRadius:2,transition:'width 0.6s' }}/>
                    </div>
                    <p style={{ fontSize:8,color:C.textMuted,margin:'3px 0 0' }}>{pct}% adoption</p>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Risk Alerts */}
          {alerts.length > 0 && (
            <>
              <Divider title="Risk Alerts" />
              <div style={{ display:'flex',flexDirection:'column',gap:6 }}>
                {alerts.slice(0,4).map((a,i)=>{
                  const sc = a.severity==='high' ? C.red : a.severity==='medium' ? C.yellow : C.textSub;
                  return (
                    <div key={i} style={{ display:'flex',alignItems:'center',gap:12,
                      padding:'12px 14px',borderRadius:10,background:C.bgCard,border:`1px solid ${C.border}` }}>
                      <div style={{ width:6,height:6,borderRadius:'50%',background:sc,flexShrink:0,boxShadow:`0 0 5px ${sc}` }}/>
                      <div style={{ flex:1,minWidth:0 }}>
                        <p style={{ fontSize:12,fontWeight:700,color:C.text,margin:0,
                          overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}>{a.company_name}</p>
                        <p style={{ fontSize:10,color:C.textMuted,margin:'1px 0 0' }}>{a.message}</p>
                      </div>
                      <span style={{ fontSize:8,fontWeight:800,padding:'2px 8px',borderRadius:20,
                        background:`${sc}18`,color:sc,textTransform:'uppercase',flexShrink:0 }}>
                        {a.severity}
                      </span>
                    </div>
                  );
                })}
                <button onClick={() => navigate('/ceo/alerts')}
                  style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:6,
                    padding:'10px',borderRadius:9,border:`1px solid ${C.border}`,
                    background:'transparent',fontSize:11,fontWeight:600,color:C.textSub,cursor:'pointer',
                    transition:'all 0.12s' }}
                  onMouseEnter={e=>{e.currentTarget.style.background=C.bgHover;e.currentTarget.style.color=C.text;}}
                  onMouseLeave={e=>{e.currentTarget.style.background='transparent';e.currentTarget.style.color=C.textSub;}}>
                  View all alerts <ArrowRight style={{ width:12,height:12 }} />
                </button>
              </div>
            </>
          )}

          {/* Quick Nav */}
          <Divider title="Navigate" />
          <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(200px,1fr))',gap:10,paddingBottom:40 }}>
            {[
              { label:'All Companies', sub:`${k.total_companies||0} companies · health cards`, path:'/ceo/companies', accent:C.blue },
              { label:'Risk Alerts',   sub:`${alerts.length} active · churn + onboarding`,    path:'/ceo/alerts',    accent:C.red  },
            ].map(({label,sub,path,accent})=>(
              <button key={path} onClick={() => navigate(path)}
                style={{ borderRadius:10,padding:'16px',textAlign:'left',cursor:'pointer',
                  background:C.bgCard,border:`1px solid ${C.border}`,
                  transition:'all 0.12s' }}
                onMouseEnter={e=>{e.currentTarget.style.borderColor=accent;e.currentTarget.style.background=C.bgHover;}}
                onMouseLeave={e=>{e.currentTarget.style.borderColor=C.border;e.currentTarget.style.background=C.bgCard;}}>
                <p style={{ fontSize:14,fontWeight:800,color:C.text,margin:'0 0 4px' }}>{label}</p>
                <p style={{ fontSize:10,color:C.textMuted,margin:'0 0 12px' }}>{sub}</p>
                <ArrowRight style={{ width:13,height:13,color:accent }} />
              </button>
            ))}
          </div>
        </>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoDashboardPage;
