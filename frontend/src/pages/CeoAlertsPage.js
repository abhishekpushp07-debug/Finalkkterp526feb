import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { AlertTriangle, ArrowRight, Loader2, RefreshCw, Building2, Clock, Target } from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const SEVERITY_CFG = {
  critical: { color:'248,113,113', label:'Critical', priority:4 },
  high:     { color:'251,146,60',  label:'High',     priority:3 },
  medium:   { color:'251,191,36',  label:'Medium',   priority:2 },
  low:      { color:'167,139,250', label:'Low',      priority:1 },
};

const TYPE_CFG = {
  churn_risk:       { icon:Clock,         label:'Churn Risk',         color:'248,113,113' },
  onboarding_stuck: { icon:Target,        label:'Onboarding Stuck',   color:'251,146,60' },
  data_quality:     { icon:AlertTriangle, label:'Data Quality',       color:'251,191,36' },
};

const CeoAlertsPage = () => {
  const navigate = useNavigate();
  const [alerts,  setAlerts]  = useState([]);
  const [loading, setLoading] = useState(true);
  const [sevFilter, setSevFilter] = useState('all');

  const load = async () => {
    setLoading(true);
    try {
      const r = await api.get('/api/ceo/alerts?limit=100');
      setAlerts(r.data.alerts || []);
    } catch {} finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const visible = sevFilter === 'all'
    ? alerts
    : alerts.filter(a => a.severity === sevFilter);

  const counts = alerts.reduce((acc,a) => {
    acc[a.severity] = (acc[a.severity]||0)+1; return acc;
  }, {});

  return (
    <div style={{ fontFamily:"'Manrope','Inter',sans-serif" }}>
      {/* Header */}
      <div style={{ marginBottom:24,display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12 }}>
        <div>
          <h1 style={{ fontSize:24,fontWeight:900,color:'#fff',margin:'0 0 3px',letterSpacing:'-0.02em' }}>
            Risk Alerts
          </h1>
          <p style={{ fontSize:11,color:'rgba(255,255,255,0.3)',margin:0 }}>
            {alerts.length} total · {counts.high||0} high priority
          </p>
        </div>
        <button onClick={load}
          style={{ display:'flex',alignItems:'center',gap:6,padding:'8px 14px',borderRadius:10,
            border:'1px solid rgba(245,158,11,0.2)',background:'rgba(245,158,11,0.06)',
            fontSize:11,fontWeight:700,color:'rgba(245,158,11,0.7)',cursor:'pointer' }}>
          <RefreshCw style={{ width:12,height:12 }}/>Refresh
        </button>
      </div>

      {/* Severity filter */}
      <div style={{ display:'flex',gap:8,marginBottom:20,flexWrap:'wrap' }}>
        {[['all','255,255,255',alerts.length],
          ...Object.entries(SEVERITY_CFG).map(([k,v]) => [k,v.color,counts[k]||0])
        ].map(([k,c,n])=>(
          <button key={k} onClick={()=>setSevFilter(k)}
            style={{ padding:'6px 14px',borderRadius:20,cursor:'pointer',fontSize:10,fontWeight:800,
              textTransform:'uppercase',letterSpacing:'0.08em',transition:'all 0.15s',
              background: sevFilter===k?`rgba(${c},0.2)`:`rgba(${c},0.05)`,
              border:`1px solid rgba(${c},${sevFilter===k?'0.4':'0.1'})`,
              color:`rgb(${c})` }}>
            {k==='all'?'All':SEVERITY_CFG[k]?.label} ({n})
          </button>
        ))}
      </div>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'60px 0' }}>
          <Loader2 style={{ width:28,height:28,color:'#f59e0b',animation:'spin 1s linear infinite' }} />
        </div>
      ) : visible.length === 0 ? (
        <div style={{ textAlign:'center',padding:'60px 20px',borderRadius:16,
          background:'rgba(34,197,94,0.04)',border:'1px solid rgba(34,197,94,0.1)' }}>
          <div style={{ width:56,height:56,borderRadius:16,background:'rgba(34,197,94,0.1)',
            display:'flex',alignItems:'center',justifyContent:'center',margin:'0 auto 14px' }}>
            <AlertTriangle style={{ width:24,height:24,color:'rgba(34,197,94,0.5)' }} />
          </div>
          <p style={{ color:'rgba(255,255,255,0.4)',fontSize:14,fontWeight:700,margin:'0 0 4px' }}>No alerts!</p>
          <p style={{ color:'rgba(255,255,255,0.2)',fontSize:12 }}>
            {sevFilter==='all'?'All companies are healthy':'No alerts at this severity'}
          </p>
        </div>
      ) : (
        <div style={{ display:'flex',flexDirection:'column',gap:10 }}>
          {visible.map((a,i)=>{
            const sev = SEVERITY_CFG[a.severity] || SEVERITY_CFG.low;
            const typ = TYPE_CFG[a.type] || { icon:AlertTriangle, label:a.type, color:sev.color };
            const TypeIcon = typ.icon;
            return (
              <div key={i} style={{ borderRadius:14,padding:'16px',
                background:'rgba(255,255,255,0.03)',
                border:`1px solid rgba(${sev.color},0.15)`,
                transition:'all 0.15s' }}
                onMouseEnter={e=>e.currentTarget.style.background='rgba(255,255,255,0.05)'}
                onMouseLeave={e=>e.currentTarget.style.background='rgba(255,255,255,0.03)'}>
                <div style={{ display:'flex',alignItems:'flex-start',gap:12 }}>
                  <div style={{ width:34,height:34,borderRadius:10,flexShrink:0,
                    background:`rgba(${sev.color},0.12)`,
                    display:'flex',alignItems:'center',justifyContent:'center' }}>
                    <TypeIcon style={{ width:16,height:16,color:`rgb(${sev.color})` }} />
                  </div>
                  <div style={{ flex:1,minWidth:0 }}>
                    <div style={{ display:'flex',alignItems:'center',gap:7,flexWrap:'wrap',marginBottom:3 }}>
                      <span style={{ fontSize:13,fontWeight:800,color:'rgba(255,255,255,0.8)',
                        overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:200 }}>
                        {a.company_name}
                      </span>
                      <span style={{ fontSize:8,fontWeight:800,padding:'2px 7px',borderRadius:20,
                        background:`rgba(${sev.color},0.15)`,color:`rgb(${sev.color})`,flexShrink:0,textTransform:'uppercase' }}>
                        {sev.label}
                      </span>
                      <span style={{ fontSize:8,fontWeight:700,padding:'2px 7px',borderRadius:20,
                        background:'rgba(255,255,255,0.05)',color:'rgba(255,255,255,0.3)',flexShrink:0 }}>
                        {typ.label}
                      </span>
                    </div>
                    <p style={{ fontSize:12,color:'rgba(255,255,255,0.4)',margin:0 }}>{a.message}</p>
                  </div>
                  <button onClick={() => navigate(`/ceo/company/${a.company_id}`)}
                    style={{ padding:'6px 12px',borderRadius:8,cursor:'pointer',flexShrink:0,
                      border:`1px solid rgba(${sev.color},0.2)`,background:`rgba(${sev.color},0.06)`,
                      fontSize:10,fontWeight:700,color:`rgb(${sev.color})`,display:'flex',alignItems:'center',gap:4 }}>
                    View <ArrowRight style={{ width:10,height:10 }} />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoAlertsPage;
