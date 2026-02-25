import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, Loader2, Building2, Users, Package, MapPin } from 'lucide-react';
import { formatCurrency } from '../services/api';
import { C } from '../components/CeoLayout';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const Row = ({ label, value, color }) => (
  <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',
    padding:'8px 0',borderBottom:`1px solid ${C.divider}` }}>
    <span style={{ fontSize:11,color:C.textMuted }}>{label}</span>
    <span style={{ fontSize:12,fontWeight:700,color:color||C.text }}>{value}</span>
  </div>
);

const Box = ({ title, color, children }) => (
  <div style={{ borderRadius:10,padding:'16px',background:C.bgCard,
    border:`1px solid ${color||C.border}22`, borderTop:`1px solid ${color||C.borderHi}` }}>
    <p style={{ fontSize:9,fontWeight:700,color:color||C.label,textTransform:'uppercase',
      letterSpacing:'0.12em',margin:'0 0 12px' }}>{title}</p>
    {children}
  </div>
);

const CeoCompanyPage = () => {
  const { companyId } = useParams();
  const navigate      = useNavigate();
  const [kpis,     setKpis]     = useState(null);
  const [activity, setActivity] = useState([]);
  const [loading,  setLoading]  = useState(true);

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const [k, a] = await Promise.all([
          api.get(`/api/ceo/company/${companyId}/kpis`),
          api.get(`/api/ceo/company/${companyId}/activity?limit=12`),
        ]);
        setKpis(k.data);
        setActivity(a.data.activities || []);
      } catch {} finally { setLoading(false); }
    })();
  }, [companyId]);

  const f = kpis?.financials || {};
  const m = kpis?.masters    || {};

  return (
    <div style={{ fontFamily:"'Manrope','Inter',sans-serif", maxWidth:1000 }}>
      <button onClick={() => navigate('/ceo/companies')}
        style={{ display:'flex',alignItems:'center',gap:6,padding:'6px 12px',borderRadius:7,
          border:`1px solid ${C.border}`,background:'transparent',
          fontSize:11,fontWeight:600,color:C.textSub,cursor:'pointer',marginBottom:22,transition:'all 0.12s' }}
        onMouseEnter={e=>{e.currentTarget.style.background=C.bgHover;e.currentTarget.style.color=C.text;}}
        onMouseLeave={e=>{e.currentTarget.style.background='transparent';e.currentTarget.style.color=C.textSub;}}>
        <ArrowLeft style={{ width:12,height:12 }}/>Companies
      </button>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'80px 0' }}>
          <Loader2 style={{ width:24,height:24,color:C.blue,animation:'spin 1s linear infinite' }}/>
        </div>
      ) : (
        <>
          {/* Header */}
          <div style={{ marginBottom:22 }}>
            <div style={{ display:'flex',alignItems:'center',gap:12 }}>
              <div style={{ width:40,height:40,borderRadius:9,background:'rgba(255,255,255,0.08)',
                border:`1px solid ${C.border}`,display:'flex',alignItems:'center',justifyContent:'center',
                fontSize:18,fontWeight:900,color:C.text,flexShrink:0 }}>
                {(kpis?.company_name||'C')[0].toUpperCase()}
              </div>
              <div>
                <h1 style={{ fontSize:22,fontWeight:900,color:C.text,margin:0,letterSpacing:'-0.02em' }}>
                  {kpis?.company_name || 'Company'}
                </h1>
                <p style={{ fontSize:10,color:C.textMuted,margin:'2px 0 0',fontFamily:'monospace' }}>
                  {companyId?.slice(0,8)}… · {kpis?.period?.from} → {kpis?.period?.to}
                </p>
              </div>
            </div>
          </div>

          <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:14,marginBottom:14 }}>
            {/* Financials */}
            <Box title="Financial MTD" color={C.blue}>
              <Row label="Bills"             value={`${f.bills_count||0} items`}  />
              <Row label="Bills Value"       value={formatCurrency(f.bills_value||0)}     color={C.text} />
              <Row label="Payments"          value={formatCurrency(f.payments_value||0)}  color={C.green}/>
              <Row label="Expenses"          value={formatCurrency(f.expenses_value||0)}  />
              <Row label="Challans"          value={f.challans_count||0}                  />
              <Row label="Unchecked"         value={f.bills_unchecked||0}
                color={f.bills_unchecked>0?C.yellow:C.green} />
              <div style={{ display:'flex',justifyContent:'space-between',paddingTop:12,marginTop:4 }}>
                <span style={{ fontSize:12,fontWeight:700,color:C.textSub }}>Outstanding</span>
                <span style={{ fontSize:16,fontWeight:900,color:f.outstanding>0?C.red:C.green }}>
                  {formatCurrency(Math.abs(f.outstanding||0))}
                  <span style={{ fontSize:8,color:C.textMuted,marginLeft:4 }}>{f.outstanding>0?'DR':'CR'}</span>
                </span>
              </div>
            </Box>

            {/* Masters + Top Parties */}
            <div style={{ display:'flex',flexDirection:'column',gap:12 }}>
              <Box title="Platform Setup" color={C.textSub}>
                {[
                  {icon:Building2, l:'Parties', v:m.parties},
                  {icon:Package,   l:'Items',   v:m.items},
                  {icon:MapPin,    l:'Sites',   v:m.sites},
                  {icon:Users,     l:'Users',   v:m.users},
                ].map(({icon:Icon,l,v})=>(
                  <div key={l} style={{ display:'flex',justifyContent:'space-between',alignItems:'center',
                    padding:'7px 0',borderBottom:`1px solid ${C.divider}` }}>
                    <div style={{ display:'flex',alignItems:'center',gap:7 }}>
                      <Icon style={{ width:11,height:11,color:C.textMuted }}/>
                      <span style={{ fontSize:11,color:C.textMuted }}>{l}</span>
                    </div>
                    <span style={{ fontSize:12,fontWeight:700,color:C.text }}>{v||0}</span>
                  </div>
                ))}
              </Box>

              {kpis?.top_parties?.length > 0 && (
                <Box title="Top Parties" color={C.textSub}>
                  {kpis.top_parties.map((p,i)=>(
                    <div key={i} style={{ display:'flex',justifyContent:'space-between',
                      padding:'7px 0',borderBottom:`1px solid ${C.divider}` }}>
                      <span style={{ fontSize:11,color:C.textSub,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:130 }}>
                        {p.name||'Unknown'}
                      </span>
                      <span style={{ fontSize:11,fontWeight:700,color:C.text,flexShrink:0 }}>{formatCurrency(p.total||0)}</span>
                    </div>
                  ))}
                </Box>
              )}
            </div>
          </div>

          {/* Activity */}
          {activity.length > 0 && (
            <Box title="Recent Activity" color={C.textSub}>
              {activity.slice(0,10).map((a,i)=>{
                const tc = a.type==='Bill'?C.text:a.type==='Payment'?C.green:a.type==='Challan'?C.blue:C.yellow;
                return (
                  <div key={i} style={{ display:'flex',alignItems:'center',gap:10,
                    padding:'8px 0',borderBottom:i<9?`1px solid ${C.divider}`:'none' }}>
                    <div style={{ width:5,height:5,borderRadius:'50%',background:tc,flexShrink:0 }}/>
                    <div style={{ flex:1,minWidth:0 }}>
                      <span style={{ fontSize:11,fontWeight:700,color:tc,marginRight:6 }}>{a.type}</span>
                      <span style={{ fontSize:11,color:C.textSub }}>{a.ref}</span>
                      {a.party && <span style={{ fontSize:10,color:C.textMuted,marginLeft:5 }}>· {a.party}</span>}
                    </div>
                    <span style={{ fontSize:11,fontWeight:700,color:C.text,flexShrink:0 }}>{formatCurrency(a.amount||0)}</span>
                    <span style={{ fontSize:9,color:C.textMuted,flexShrink:0 }}>{a.date?.slice(0,10)}</span>
                  </div>
                );
              })}
            </Box>
          )}
          <div style={{ paddingBottom:40 }}/>
        </>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoCompanyPage;
