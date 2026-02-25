import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Search, ArrowRight, Loader2, Building2, RefreshCw, Filter } from 'lucide-react';
import { formatCurrency } from '../services/api';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const HealthBadge = ({ score, label }) => {
  const cfg = label==='green'
    ? {bg:'rgba(34,197,94,0.12)',color:'#22c55e',text:'Healthy'}
    : label==='amber'
    ? {bg:'rgba(251,146,60,0.12)',color:'#fb923c',text:'At Risk'}
    : {bg:'rgba(248,113,113,0.12)',color:'#f87171',text:'Critical'};
  return (
    <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,
      background:cfg.bg,color:cfg.color,display:'inline-flex',alignItems:'center',gap:4 }}>
      <div style={{ width:5,height:5,borderRadius:'50%',background:cfg.color,boxShadow:`0 0 6px ${cfg.color}` }}/>
      {cfg.text} {score}
    </span>
  );
};

const CompanyCard = ({ company, onClick }) => {
  const inactive = company.inactive_days > 99 ? '100+ days inactive' : company.inactive_days > 0 ? `${company.inactive_days}d inactive` : 'Active today';
  return (
    <div onClick={() => onClick(company.company_id)}
      style={{ borderRadius:16,padding:'18px 16px',cursor:'pointer',
        background:'rgba(255,255,255,0.03)',
        border:`1px solid rgba(${company.health_label==='green'?'34,197,94':company.health_label==='amber'?'251,146,60':'248,113,113'},0.12)`,
        transition:'all 0.15s' }}
      onMouseEnter={e=>{e.currentTarget.style.background='rgba(255,255,255,0.06)';e.currentTarget.style.transform='translateY(-2px)';}}
      onMouseLeave={e=>{e.currentTarget.style.background='rgba(255,255,255,0.03)';e.currentTarget.style.transform='translateY(0)';}}>

      {/* Header */}
      <div style={{ display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:12 }}>
        <div style={{ minWidth:0 }}>
          <div style={{ display:'flex',alignItems:'center',gap:7,flexWrap:'wrap',marginBottom:3 }}>
            <p style={{ fontSize:14,fontWeight:900,color:'#fff',margin:0,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:180 }}>
              {company.company_name}
            </p>
            <HealthBadge score={company.health_score} label={company.health_label} />
          </div>
          <p style={{ fontSize:10,color:'rgba(255,255,255,0.3)',margin:0 }}>
            Code: <span style={{ color:'rgba(245,158,11,0.6)',fontWeight:700 }}>{company.company_code||'—'}</span>
            {company.owner_phone && <> · {company.owner_phone}</>}
          </p>
        </div>
        <ArrowRight style={{ width:14,height:14,color:'rgba(255,255,255,0.2)',flexShrink:0,marginTop:4 }} />
      </div>

      {/* Financials */}
      <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr 1fr',gap:10,marginBottom:12 }}>
        {[
          {l:'Bills Value',   v:formatCurrency(company.bills_value||0),   c:'#f59e0b'},
          {l:'Paid',         v:formatCurrency(company.payments_value||0), c:'#22c55e'},
          {l:'Outstanding',  v:formatCurrency(Math.abs(company.outstanding||0)), c: company.outstanding>0?'#f87171':'#22c55e'},
        ].map(({l,v,c})=>(
          <div key={l}>
            <p style={{ fontSize:8,color:'rgba(255,255,255,0.25)',margin:'0 0 2px',fontWeight:700,textTransform:'uppercase',letterSpacing:'0.08em' }}>{l}</p>
            <p style={{ fontSize:12,fontWeight:900,color:c,margin:0 }}>{v}</p>
          </div>
        ))}
      </div>

      {/* Footer */}
      <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',
        borderTop:'1px solid rgba(255,255,255,0.05)',paddingTop:10 }}>
        <span style={{ fontSize:9,color:'rgba(255,255,255,0.2)' }}>{inactive}</span>
        <div style={{ display:'flex',gap:8 }}>
          {company.total_bills > 0 && <span style={{ fontSize:9,color:'rgba(245,158,11,0.5)',fontWeight:700 }}>{company.total_bills} bills</span>}
          {company.total_payments > 0 && <span style={{ fontSize:9,color:'rgba(34,197,94,0.5)',fontWeight:700 }}>{company.total_payments} payments</span>}
        </div>
      </div>
    </div>
  );
};

const CeoCompaniesPage = () => {
  const navigate = useNavigate();
  const [companies, setCompanies] = useState([]);
  const [loading,   setLoading]   = useState(true);
  const [search,    setSearch]    = useState('');
  const [filter,    setFilter]    = useState('all'); // all|healthy|atrisk|critical|inactive

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (search) params.search = search;
      if (filter === 'inactive') params.inactive_days = 14;
      const r = await api.get('/api/ceo/companies', { params });
      let data = r.data.companies || [];
      if (filter === 'healthy')  data = data.filter(c=>c.health_label==='green');
      if (filter === 'atrisk')   data = data.filter(c=>c.health_label==='amber');
      if (filter === 'critical') data = data.filter(c=>c.health_label==='red');
      setCompanies(data);
    } catch {} finally { setLoading(false); }
  }, [search, filter]);

  useEffect(() => { const t=setTimeout(load,300); return()=>clearTimeout(t); }, [search, filter, load]);

  const stats = {
    total:    companies.length,
    healthy:  companies.filter(c=>c.health_label==='green').length,
    atrisk:   companies.filter(c=>c.health_label==='amber').length,
    critical: companies.filter(c=>c.health_label==='red').length,
  };

  return (
    <div style={{ fontFamily:"'Manrope','Inter',sans-serif" }}>
      {/* Header */}
      <div style={{ marginBottom:24 }}>
        <h1 style={{ fontSize:24,fontWeight:900,color:'#fff',margin:'0 0 4px',letterSpacing:'-0.02em' }}>Companies</h1>
        <p style={{ fontSize:11,color:'rgba(255,255,255,0.3)',margin:0 }}>All {stats.total} customer companies</p>
      </div>

      {/* Stats row */}
      <div style={{ display:'grid',gridTemplateColumns:'repeat(4,1fr)',gap:10,marginBottom:20 }}>
        {[
          {l:'Total',    v:stats.total,    c:'245,158,11',  k:'all'},
          {l:'Healthy',  v:stats.healthy,  c:'34,197,94',   k:'healthy'},
          {l:'At Risk',  v:stats.atrisk,   c:'251,146,60',  k:'atrisk'},
          {l:'Critical', v:stats.critical, c:'248,113,113', k:'critical'},
        ].map(({l,v,c,k})=>(
          <button key={k} onClick={() => setFilter(k)}
            style={{ borderRadius:12,padding:'12px 14px',textAlign:'left',cursor:'pointer',
              background:filter===k?`rgba(${c},0.15)`:`rgba(${c},0.04)`,
              border:`1px solid rgba(${c},${filter===k?'0.35':'0.1'})`,
              transition:'all 0.15s' }}>
            <p style={{ fontSize:8,color:`rgba(${c},0.6)`,margin:'0 0 4px',fontWeight:800,textTransform:'uppercase',letterSpacing:'0.1em' }}>{l}</p>
            <p style={{ fontSize:22,fontWeight:900,color:`rgb(${c})`,margin:0 }}>{v}</p>
          </button>
        ))}
      </div>

      {/* Search + Filter */}
      <div style={{ display:'flex',gap:10,marginBottom:20,flexWrap:'wrap' }}>
        <div style={{ position:'relative',flex:'1 1 220px' }}>
          <Search style={{ position:'absolute',left:11,top:'50%',transform:'translateY(-50%)',width:14,height:14,color:'rgba(255,255,255,0.2)' }}/>
          <input value={search} onChange={e=>setSearch(e.target.value)}
            placeholder="Search company name or code…"
            style={{ width:'100%',height:38,paddingLeft:34,fontSize:12,
              background:'rgba(255,255,255,0.05)',border:'1px solid rgba(255,255,255,0.1)',
              borderRadius:10,color:'#fff',outline:'none',boxSizing:'border-box' }}
            onFocus={e=>e.target.style.borderColor='rgba(245,158,11,0.4)'}
            onBlur={e=>e.target.style.borderColor='rgba(255,255,255,0.1)'}
          />
        </div>
        <button onClick={load}
          style={{ display:'flex',alignItems:'center',gap:6,padding:'0 14px',height:38,
            borderRadius:10,border:'1px solid rgba(245,158,11,0.2)',
            background:'rgba(245,158,11,0.06)',fontSize:11,fontWeight:700,
            color:'rgba(245,158,11,0.7)',cursor:'pointer' }}>
          <RefreshCw style={{ width:12,height:12 }}/>Refresh
        </button>
      </div>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'60px 0' }}>
          <Loader2 style={{ width:28,height:28,color:'#f59e0b',animation:'spin 1s linear infinite' }} />
        </div>
      ) : companies.length === 0 ? (
        <div style={{ textAlign:'center',padding:'60px 20px' }}>
          <Building2 style={{ width:48,height:48,color:'rgba(255,255,255,0.1)',margin:'0 auto 12px' }} />
          <p style={{ color:'rgba(255,255,255,0.3)',fontSize:13 }}>No companies found</p>
        </div>
      ) : (
        <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(280px,1fr))',gap:12 }}>
          {companies.map(co => (
            <CompanyCard key={co.company_id} company={co}
              onClick={id => navigate(`/ceo/company/${id}`)} />
          ))}
        </div>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoCompaniesPage;
