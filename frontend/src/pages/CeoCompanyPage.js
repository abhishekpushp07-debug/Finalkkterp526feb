import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, Loader2, Building2, Users, Package, MapPin, Clock, TrendingUp } from 'lucide-react';
import { formatCurrency, formatDate } from '../services/api';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const Row = ({ label, value, color }) => (
  <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',
    padding:'9px 0',borderBottom:'1px solid rgba(255,255,255,0.04)' }}>
    <span style={{ fontSize:11,color:'rgba(255,255,255,0.35)',fontWeight:500 }}>{label}</span>
    <span style={{ fontSize:12,fontWeight:700,color: color||'rgba(255,255,255,0.7)' }}>{value}</span>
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
          api.get(`/api/ceo/company/${companyId}/activity?limit=15`),
        ]);
        setKpis(k.data);
        setActivity(a.data.activities || []);
      } catch {} finally { setLoading(false); }
    })();
  }, [companyId]);

  const f = kpis?.financials || {};
  const m = kpis?.masters    || {};

  return (
    <div style={{ fontFamily:"'Manrope','Inter',sans-serif" }}>
      {/* Back */}
      <button onClick={() => navigate('/ceo/companies')}
        style={{ display:'flex',alignItems:'center',gap:6,padding:'7px 12px',borderRadius:9,
          border:'1px solid rgba(255,255,255,0.08)',background:'rgba(255,255,255,0.03)',
          fontSize:11,fontWeight:600,color:'rgba(255,255,255,0.4)',cursor:'pointer',marginBottom:20 }}>
        <ArrowLeft style={{ width:13,height:13 }}/>Back to Companies
      </button>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'80px 0' }}>
          <Loader2 style={{ width:28,height:28,color:'#f59e0b',animation:'spin 1s linear infinite' }} />
        </div>
      ) : (
        <>
          {/* Header */}
          <div style={{ marginBottom:24,padding:'20px',borderRadius:16,
            background:'linear-gradient(145deg,rgba(245,158,11,0.08),rgba(217,119,6,0.04))',
            border:'1px solid rgba(245,158,11,0.15)' }}>
            <div style={{ display:'flex',alignItems:'center',gap:12 }}>
              <div style={{ width:46,height:46,borderRadius:13,flexShrink:0,
                background:'linear-gradient(135deg,#f59e0b,#d97706)',
                display:'flex',alignItems:'center',justifyContent:'center',
                fontSize:18,fontWeight:900,color:'#1a0c00',boxShadow:'0 6px 20px rgba(245,158,11,0.3)' }}>
                {(kpis?.company_name||'C')[0].toUpperCase()}
              </div>
              <div>
                <h1 style={{ fontSize:22,fontWeight:900,color:'#fff',margin:'0 0 3px',letterSpacing:'-0.02em' }}>
                  {kpis?.company_name || 'Company'}
                </h1>
                <p style={{ fontSize:10,color:'rgba(245,158,11,0.5)',margin:0,fontWeight:600 }}>
                  ID: {companyId?.slice(0,8)}… · {kpis?.period?.from} → {kpis?.period?.to}
                </p>
              </div>
            </div>
          </div>

          <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:16 }}>
            {/* Financials */}
            <div style={{ borderRadius:14,padding:'18px',
              background:'rgba(255,255,255,0.03)',border:'1px solid rgba(34,197,94,0.1)' }}>
              <p style={{ fontSize:10,fontWeight:800,color:'rgba(34,197,94,0.6)',margin:'0 0 12px',
                letterSpacing:'0.12em',textTransform:'uppercase' }}>Financial MTD</p>
              <Row label="Bills (count)"    value={f.bills_count}                    />
              <Row label="Bills Value"      value={formatCurrency(f.bills_value||0)} color="#f59e0b" />
              <Row label="Payments"         value={formatCurrency(f.payments_value||0)} color="#22c55e" />
              <Row label="Expenses"         value={formatCurrency(f.expenses_value||0)} color="#fb923c" />
              <Row label="Challans"         value={f.challans_count}                 />
              <Row label="Unchecked Bills"  value={f.bills_unchecked}               color={f.bills_unchecked>0?'#f87171':'#22c55e'} />
              <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',paddingTop:10,marginTop:4 }}>
                <span style={{ fontSize:12,fontWeight:800,color:'rgba(255,255,255,0.5)' }}>Outstanding</span>
                <span style={{ fontSize:15,fontWeight:900,color: f.outstanding>0?'#f87171':'#22c55e' }}>
                  {formatCurrency(Math.abs(f.outstanding||0))}
                  <span style={{ fontSize:8,marginLeft:4,color:'rgba(255,255,255,0.3)' }}>
                    {f.outstanding>0?'DR':'CR'}
                  </span>
                </span>
              </div>
            </div>

            {/* Masters + Sites */}
            <div style={{ display:'flex',flexDirection:'column',gap:12 }}>
              <div style={{ borderRadius:14,padding:'16px',
                background:'rgba(255,255,255,0.03)',border:'1px solid rgba(167,139,250,0.1)' }}>
                <p style={{ fontSize:10,fontWeight:800,color:'rgba(167,139,250,0.6)',margin:'0 0 12px',
                  letterSpacing:'0.12em',textTransform:'uppercase' }}>Platform Setup</p>
                {[
                  {icon:Building2, l:'Parties', v:m.parties},
                  {icon:Package,   l:'Items',   v:m.items},
                  {icon:MapPin,    l:'Sites',   v:m.sites},
                  {icon:Users,     l:'Users',   v:m.users},
                ].map(({icon:Icon,l,v})=>(
                  <div key={l} style={{ display:'flex',justifyContent:'space-between',alignItems:'center',
                    padding:'7px 0',borderBottom:'1px solid rgba(255,255,255,0.04)' }}>
                    <div style={{ display:'flex',alignItems:'center',gap:7 }}>
                      <Icon style={{ width:12,height:12,color:'rgba(167,139,250,0.5)' }} />
                      <span style={{ fontSize:11,color:'rgba(255,255,255,0.35)' }}>{l}</span>
                    </div>
                    <span style={{ fontSize:12,fontWeight:700,color:'rgba(255,255,255,0.7)' }}>{v||0}</span>
                  </div>
                ))}
              </div>

              {/* Top parties */}
              {kpis?.top_parties?.length > 0 && (
                <div style={{ borderRadius:14,padding:'16px',
                  background:'rgba(255,255,255,0.03)',border:'1px solid rgba(34,211,238,0.1)' }}>
                  <p style={{ fontSize:10,fontWeight:800,color:'rgba(34,211,238,0.6)',margin:'0 0 10px',
                    letterSpacing:'0.12em',textTransform:'uppercase' }}>Top Parties</p>
                  {kpis.top_parties.map((p,i)=>(
                    <div key={i} style={{ display:'flex',justifyContent:'space-between',
                      padding:'6px 0',borderBottom:'1px solid rgba(255,255,255,0.04)' }}>
                      <span style={{ fontSize:11,color:'rgba(255,255,255,0.4)',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:120 }}>{p.name||'Unknown'}</span>
                      <span style={{ fontSize:11,fontWeight:700,color:'#f59e0b',flexShrink:0 }}>{formatCurrency(p.total||0)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Activity Timeline */}
          {activity.length > 0 && (
            <div style={{ marginTop:16,borderRadius:14,padding:'18px',
              background:'rgba(255,255,255,0.03)',border:'1px solid rgba(255,255,255,0.06)' }}>
              <p style={{ fontSize:10,fontWeight:800,color:'rgba(255,255,255,0.3)',margin:'0 0 14px',
                letterSpacing:'0.12em',textTransform:'uppercase' }}>Recent Activity</p>
              <div style={{ display:'flex',flexDirection:'column',gap:0 }}>
                {activity.slice(0,10).map((a,i)=>{
                  const typeColor = a.type==='Bill'?'#f59e0b':a.type==='Payment'?'#22c55e':a.type==='Challan'?'#a78bfa':'#fb923c';
                  return (
                    <div key={i} style={{ display:'flex',alignItems:'center',gap:10,
                      padding:'8px 0',borderBottom: i<9 ? '1px solid rgba(255,255,255,0.04)' : 'none' }}>
                      <div style={{ width:6,height:6,borderRadius:'50%',background:typeColor,flexShrink:0 }}/>
                      <div style={{ flex:1,minWidth:0 }}>
                        <span style={{ fontSize:11,fontWeight:700,color:typeColor,marginRight:6 }}>{a.type}</span>
                        <span style={{ fontSize:11,color:'rgba(255,255,255,0.4)' }}>{a.ref}</span>
                        {a.party && <span style={{ fontSize:10,color:'rgba(255,255,255,0.2)',marginLeft:6 }}>· {a.party}</span>}
                      </div>
                      <span style={{ fontSize:11,fontWeight:700,color:'rgba(255,255,255,0.5)',flexShrink:0 }}>
                        {formatCurrency(a.amount||0)}
                      </span>
                      <span style={{ fontSize:9,color:'rgba(255,255,255,0.2)',flexShrink:0 }}>
                        {a.date?.slice(0,10)}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoCompanyPage;
