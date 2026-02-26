import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from '../services/managedAxios';
import { AlertTriangle, ArrowRight, Loader2, RefreshCw, Clock, Target, CheckCircle } from 'lucide-react';
import { C } from '../components/CeoLayout';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const SEV = {
  critical: { color:C.red,    label:'Critical' },
  high:     { color:C.red,    label:'High' },
  medium:   { color:C.yellow, label:'Medium' },
  low:      { color:C.textSub,label:'Low' },
};
const TYPE = {
  churn_risk:       { icon:Clock,          label:'Churn Risk' },
  onboarding_stuck: { icon:Target,         label:'Onboarding' },
  data_quality:     { icon:AlertTriangle,  label:'Data' },
};

const CeoAlertsPage = () => {
  const navigate = useNavigate();
  const [alerts,     setAlerts]     = useState([]);
  const [loading,    setLoading]    = useState(true);
  const [sevFilter,  setSevFilter]  = useState('all');

  const load = async () => {
    setLoading(true);
    try { const r = await api.get('/api/ceo/alerts?limit=100'); setAlerts(r.data.alerts||[]); }
    catch {} finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const visible = sevFilter==='all' ? alerts : alerts.filter(a=>a.severity===sevFilter);
  const counts  = alerts.reduce((acc,a) => { acc[a.severity]=(acc[a.severity]||0)+1; return acc; }, {});

  return (
    <div style={{ fontFamily:"'Manrope','Inter',sans-serif", maxWidth:900 }}>
      {/* Header */}
      <div style={{ marginBottom:20,display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12 }}>
        <div>
          <h1 style={{ fontSize:26,fontWeight:900,color:C.text,margin:'0 0 2px',letterSpacing:'-0.03em' }}>Risk Alerts</h1>
          <p style={{ fontSize:11,color:C.textMuted,margin:0 }}>
            {alerts.length} alerts · {counts.high||0} high priority
          </p>
        </div>
        <button onClick={load}
          style={{ display:'flex',alignItems:'center',gap:6,padding:'7px 12px',borderRadius:8,
            border:`1px solid ${C.border}`,background:'transparent',
            fontSize:11,fontWeight:600,color:C.textSub,cursor:'pointer',transition:'all 0.12s' }}
          onMouseEnter={e=>{e.currentTarget.style.background=C.bgHover;e.currentTarget.style.color=C.text;}}
          onMouseLeave={e=>{e.currentTarget.style.background='transparent';e.currentTarget.style.color=C.textSub;}}>
          <RefreshCw style={{ width:12,height:12 }}/>Refresh
        </button>
      </div>

      {/* Severity filter pills */}
      <div style={{ display:'flex',gap:6,marginBottom:18,flexWrap:'wrap' }}>
        {[['all',C.text,alerts.length], ['high',C.red,counts.high||0],
          ['medium',C.yellow,counts.medium||0], ['low',C.textSub,counts.low||0]].map(([k,c,n])=>(
          <button key={k} onClick={()=>setSevFilter(k)}
            style={{ padding:'5px 12px',borderRadius:20,cursor:'pointer',fontSize:10,fontWeight:700,
              textTransform:'uppercase',letterSpacing:'0.08em',transition:'all 0.12s',
              background: sevFilter===k ? `${c}18` : 'transparent',
              border: `1px solid ${sevFilter===k ? `${c}40` : C.border}`,
              color: sevFilter===k ? c : C.textMuted }}>
            {k==='all'?'All':k} ({n})
          </button>
        ))}
      </div>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'80px 0' }}>
          <Loader2 style={{ width:24,height:24,color:C.blue,animation:'spin 1s linear infinite' }}/>
        </div>
      ) : visible.length === 0 ? (
        <div style={{ textAlign:'center',padding:'60px',background:C.bgCard,
          borderRadius:12,border:`1px solid ${C.border}` }}>
          <CheckCircle style={{ width:32,height:32,color:C.green,margin:'0 auto 10px' }}/>
          <p style={{ color:C.textSub,fontSize:14,fontWeight:700,margin:'0 0 4px' }}>No alerts</p>
          <p style={{ color:C.textMuted,fontSize:12,margin:0 }}>
            {sevFilter==='all'?'All companies healthy':'No alerts at this severity'}
          </p>
        </div>
      ) : (
        <div style={{ display:'flex',flexDirection:'column',gap:6,paddingBottom:40 }}>
          {visible.map((a,i)=>{
            const sev = SEV[a.severity] || SEV.low;
            const typ = TYPE[a.type]   || { icon:AlertTriangle, label:a.type };
            const Icon = typ.icon;
            return (
              <div key={i} style={{ display:'flex',alignItems:'flex-start',gap:12,
                padding:'14px',borderRadius:10,background:C.bgCard,
                border:`1px solid ${C.border}`,transition:'all 0.12s' }}
                onMouseEnter={e=>e.currentTarget.style.borderColor=C.borderHi}
                onMouseLeave={e=>e.currentTarget.style.borderColor=C.border}>
                <div style={{ width:30,height:30,borderRadius:7,flexShrink:0,
                  background:`${sev.color}12`,display:'flex',alignItems:'center',justifyContent:'center' }}>
                  <Icon style={{ width:14,height:14,color:sev.color }}/>
                </div>
                <div style={{ flex:1,minWidth:0 }}>
                  <div style={{ display:'flex',alignItems:'center',gap:7,flexWrap:'wrap',marginBottom:3 }}>
                    <span style={{ fontSize:13,fontWeight:700,color:C.text,
                      overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:220 }}>
                      {a.company_name}
                    </span>
                    <span style={{ fontSize:8,fontWeight:800,padding:'2px 7px',borderRadius:20,
                      background:`${sev.color}12`,color:sev.color,textTransform:'uppercase',flexShrink:0 }}>
                      {sev.label}
                    </span>
                    <span style={{ fontSize:8,fontWeight:600,padding:'2px 7px',borderRadius:20,
                      background:'rgba(255,255,255,0.04)',color:C.textMuted,flexShrink:0 }}>
                      {typ.label}
                    </span>
                  </div>
                  <p style={{ fontSize:11,color:C.textMuted,margin:0 }}>{a.message}</p>
                </div>
                <button onClick={() => navigate(`/ceo/company/${a.company_id}`)}
                  style={{ display:'flex',alignItems:'center',gap:4,padding:'6px 10px',
                    borderRadius:7,cursor:'pointer',flexShrink:0,
                    border:`1px solid ${C.border}`,background:'transparent',
                    fontSize:10,fontWeight:600,color:C.textSub,transition:'all 0.12s' }}
                  onMouseEnter={e=>{e.currentTarget.style.color=C.text;e.currentTarget.style.borderColor=C.borderHi;}}
                  onMouseLeave={e=>{e.currentTarget.style.color=C.textSub;e.currentTarget.style.borderColor=C.border;}}>
                  View <ArrowRight style={{ width:10,height:10 }}/>
                </button>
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
