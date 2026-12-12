import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from '../services/managedAxios';
import { Search, ArrowRight, Loader2, Building2, RefreshCw, Filter, ChevronDown, X } from 'lucide-react';
import { formatCurrency } from '../services/api';
import { C } from '../components/CeoLayout';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const HealthDot = ({ label, score }) => {
  const color = label==='green' ? C.green : label==='amber' ? C.yellow : C.red;
  return (
    <div style={{ display:'inline-flex',alignItems:'center',gap:5,padding:'2px 9px',borderRadius:20,
      background:`${color}12`,border:`1px solid ${color}25` }}>
      <div style={{ width:5,height:5,borderRadius:'50%',background:color,boxShadow:`0 0 4px ${color}` }}/>
      <span style={{ fontSize:9,fontWeight:800,color,letterSpacing:'0.05em' }}>
        {label==='green'?'HEALTHY':label==='amber'?'AT RISK':'CRITICAL'} {score}
      </span>
    </div>
  );
};

// Owner rule (Phase 2): a company whose figures are hidden shows its name and code only.
const NameOnlyCard = ({ company }) => (
  <div data-testid={`company-card-${company.company_id}`} style={{ borderRadius:10,padding:'16px',background:C.bgCard,border:`1px solid ${C.border}` }}>
    <p style={{ fontSize:14,fontWeight:800,color:C.text,margin:'0 0 5px',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}>{company.company_name}</p>
    <p style={{ fontSize:10,color:C.textMuted,margin:0,fontFamily:'monospace' }}>{company.company_code ? `#${company.company_code}` : '—'}</p>
    <p data-testid={`company-card-hidden-${company.company_id}`} style={{ fontSize:10,color:C.textMuted,margin:'12px 0 0' }}>Figures abhi nahi dikhte</p>
  </div>
);

const CompanyCard = ({ company, onClick }) => {
  const outstanding = company.outstanding || 0;
  if (company.figures_hidden) return <NameOnlyCard company={company} />;
  return (
    <div onClick={() => onClick(company.company_id)}
      data-testid={`company-card-${company.company_id}`}
      style={{ borderRadius:10,padding:'16px',cursor:'pointer',
        background:C.bgCard,border:`1px solid ${C.border}`,
        transition:'all 0.12s' }}
      onMouseEnter={e=>{e.currentTarget.style.borderColor=C.borderHi;e.currentTarget.style.background=C.bgHover;}}
      onMouseLeave={e=>{e.currentTarget.style.borderColor=C.border;e.currentTarget.style.background=C.bgCard;}}>

      {/* Top */}
      <div style={{ display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:12 }}>
        <div style={{ minWidth:0,flex:1,marginRight:10 }}>
          <p style={{ fontSize:14,fontWeight:800,color:C.text,margin:'0 0 5px',
            overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}>
            {company.company_name}
          </p>
          <HealthDot label={company.health_label} score={company.health_score} />
        </div>
        <ArrowRight style={{ width:14,height:14,color:C.textMuted,flexShrink:0,marginTop:3 }}/>
      </div>

      {/* Code + phone */}
      <p style={{ fontSize:10,color:C.textMuted,margin:'0 0 12px',fontFamily:'monospace' }}>
        {company.company_code ? `#${company.company_code}` : '—'}
        {company.owner_phone && ` · ${company.owner_phone}`}
      </p>

      {/* Financials */}
      <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr 1fr',gap:8,marginBottom:10 }}>
        <div>
          <p style={{ fontSize:8,fontWeight:700,color:C.label,margin:'0 0 2px',textTransform:'uppercase' }}>Bills</p>
          <p style={{ fontSize:12,fontWeight:700,color:C.text,margin:0 }}>{formatCurrency(company.bills_value||0)}</p>
        </div>
        <div>
          <p style={{ fontSize:8,fontWeight:700,color:C.label,margin:'0 0 2px',textTransform:'uppercase' }}>Paid</p>
          <p style={{ fontSize:12,fontWeight:700,color:C.green,margin:0 }}>{formatCurrency(company.payments_value||0)}</p>
        </div>
        <div>
          <p style={{ fontSize:8,fontWeight:700,color:C.label,margin:'0 0 2px',textTransform:'uppercase' }}>Due</p>
          <p style={{ fontSize:12,fontWeight:700,color: outstanding>0?C.red:C.green,margin:0 }}>
            {formatCurrency(Math.abs(outstanding))}
          </p>
        </div>
      </div>

      {/* Footer */}
      <div style={{ display:'flex',justifyContent:'space-between',paddingTop:10,borderTop:`1px solid ${C.divider}` }}>
        <span style={{ fontSize:9,color:C.textMuted }}>
          {company.inactive_days > 99 ? '100+ days' : company.inactive_days > 0 ? `${company.inactive_days}d inactive` : 'Active today'}
        </span>
        <div style={{ display:'flex',gap:8 }}>
          {company.total_bills>0 && <span style={{ fontSize:9,color:C.textSub }}>{company.total_bills}b</span>}
          {company.total_payments>0 && <span style={{ fontSize:9,color:C.textSub }}>{company.total_payments}p</span>}
        </div>
      </div>
    </div>
  );
};

const CeoCompaniesPage = () => {
  const navigate   = useNavigate();
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [search,  setSearch]      = useState('');
  const [filter,  setFilter]      = useState('active'); // C1: active|disabled|archived|all
  const [showFilters, setShowFilters] = useState(false);
  
  // Advanced filters
  const [healthMin, setHealthMin] = useState('');
  const [healthMax, setHealthMax] = useState('');
  const [activeWithin, setActiveWithin] = useState('');
  const [inactiveDays, setInactiveDays] = useState('');
  const [outstandingMin, setOutstandingMin] = useState('');
  const [outstandingMax, setOutstandingMax] = useState('');
  const [moduleFilter, setModuleFilter] = useState('');
  const [sortBy, setSortBy] = useState('health_score');
  const [sortOrder, setSortOrder] = useState('desc');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = { status_filter: filter==='all'?undefined:filter };
      if (search) params.search = search;
      if (healthMin) params.health_min = parseInt(healthMin);
      if (healthMax) params.health_max = parseInt(healthMax);
      if (activeWithin) params.active_within_days = parseInt(activeWithin);
      if (inactiveDays) params.inactive_days = parseInt(inactiveDays);
      if (outstandingMin) params.outstanding_min = parseFloat(outstandingMin);
      if (outstandingMax) params.outstanding_max = parseFloat(outstandingMax);
      if (moduleFilter) params.module_filter = moduleFilter;
      if (sortBy) params.sort_by = sortBy;
      if (sortOrder) params.sort_order = sortOrder;
      
      const r = await api.get('/api/ceo/companies', { params });
      setCompanies(r.data.companies || []);
    } catch {} finally { setLoading(false); }
  }, [search, filter, healthMin, healthMax, activeWithin, inactiveDays, outstandingMin, outstandingMax, moduleFilter, sortBy, sortOrder]);

  useEffect(() => { const t=setTimeout(load,300); return()=>clearTimeout(t); }, [load]);

  const clearFilters = () => {
    setHealthMin(''); setHealthMax('');
    setActiveWithin(''); setInactiveDays('');
    setOutstandingMin(''); setOutstandingMax('');
    setModuleFilter(''); setSortBy('health_score'); setSortOrder('desc');
  };

  const hasActiveFilters = healthMin || healthMax || activeWithin || inactiveDays || outstandingMin || outstandingMax || moduleFilter;

  const all      = companies.length;

  // C1: status filters (active/disabled/archived + health)
  const FILTERS = [
    { k:'active',   label:'Active',   n:filter==='active'  ?all:undefined, color:C.text },
    { k:'disabled', label:'Disabled', n:filter==='disabled'?all:undefined, color:C.yellow },
    { k:'archived', label:'Archived', n:filter==='archived'?all:undefined, color:C.textSub },
    { k:'all',      label:'All',      n:filter==='all'     ?all:undefined, color:C.textMuted },
  ];

  return (
    <div style={{ fontFamily:"'Manrope','Inter',sans-serif", maxWidth:1280 }}>
      {/* Header */}
      <div style={{ marginBottom:20, display:'flex', justifyContent:'space-between', alignItems:'flex-start' }}>
        <div>
          <h1 style={{ fontSize:26,fontWeight:900,color:C.text,margin:'0 0 2px',letterSpacing:'-0.03em' }}>Companies</h1>
          <p style={{ fontSize:11,color:C.textMuted,margin:0 }}>All {all} customer companies</p>
        </div>
        <button onClick={() => setShowFilters(!showFilters)}
          data-testid="toggle-advanced-filters"
          style={{ display:'flex',alignItems:'center',gap:6,padding:'8px 14px',borderRadius:8,
            border:`1px solid ${hasActiveFilters ? C.blue : C.border}`,
            background: hasActiveFilters ? 'rgba(10,132,255,0.1)' : 'transparent',
            fontSize:11,fontWeight:600,color: hasActiveFilters ? C.blue : C.textSub,cursor:'pointer' }}>
          <Filter style={{ width:12,height:12 }}/>
          Advanced Filters {hasActiveFilters && `(${[healthMin,healthMax,activeWithin,inactiveDays,outstandingMin,outstandingMax,moduleFilter].filter(Boolean).length})`}
          <ChevronDown style={{ width:10,height:10,transition:'transform 0.2s',transform: showFilters ? 'rotate(180deg)' : 'rotate(0)' }}/>
        </button>
      </div>

      {/* Advanced Filters Panel */}
      {showFilters && (
        <div style={{ background:C.bgCard,borderRadius:12,padding:'16px 20px',border:`1px solid ${C.border}`,marginBottom:16 }}>
          <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:14 }}>
            <p style={{ fontSize:11,fontWeight:700,color:C.label,margin:0,textTransform:'uppercase' }}>Advanced Filters</p>
            {hasActiveFilters && (
              <button onClick={clearFilters}
                style={{ display:'flex',alignItems:'center',gap:4,padding:'4px 10px',borderRadius:6,
                  border:'none',background:'rgba(255,59,48,0.1)',fontSize:10,fontWeight:600,color:C.red,cursor:'pointer' }}>
                <X style={{ width:10,height:10 }}/>Clear All
              </button>
            )}
          </div>
          
          <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(180px,1fr))',gap:12 }}>
            {/* Health Score Range */}
            <div>
              <label style={{ fontSize:9,fontWeight:600,color:C.textMuted,display:'block',marginBottom:4 }}>Health Score</label>
              <div style={{ display:'flex',gap:4 }}>
                <input type="number" placeholder="Min" value={healthMin} onChange={e=>setHealthMin(e.target.value)}
                  style={{ flex:1,height:32,padding:'0 10px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}/>
                <input type="number" placeholder="Max" value={healthMax} onChange={e=>setHealthMax(e.target.value)}
                  style={{ flex:1,height:32,padding:'0 10px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}/>
              </div>
            </div>
            
            {/* Activity Days */}
            <div>
              <label style={{ fontSize:9,fontWeight:600,color:C.textMuted,display:'block',marginBottom:4 }}>Activity</label>
              <div style={{ display:'flex',gap:4 }}>
                <input type="number" placeholder="Active in X days" value={activeWithin} onChange={e=>setActiveWithin(e.target.value)}
                  style={{ flex:1,height:32,padding:'0 10px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}/>
                <input type="number" placeholder="Inactive > X days" value={inactiveDays} onChange={e=>setInactiveDays(e.target.value)}
                  style={{ flex:1,height:32,padding:'0 10px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}/>
              </div>
            </div>
            
            {/* Outstanding Range */}
            <div>
              <label style={{ fontSize:9,fontWeight:600,color:C.textMuted,display:'block',marginBottom:4 }}>Outstanding (₹)</label>
              <div style={{ display:'flex',gap:4 }}>
                <input type="number" placeholder="Min" value={outstandingMin} onChange={e=>setOutstandingMin(e.target.value)}
                  style={{ flex:1,height:32,padding:'0 10px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}/>
                <input type="number" placeholder="Max" value={outstandingMax} onChange={e=>setOutstandingMax(e.target.value)}
                  style={{ flex:1,height:32,padding:'0 10px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}/>
              </div>
            </div>
            
            {/* Module Filter */}
            <div>
              <label style={{ fontSize:9,fontWeight:600,color:C.textMuted,display:'block',marginBottom:4 }}>Using Module</label>
              <select value={moduleFilter} onChange={e=>setModuleFilter(e.target.value)}
                style={{ width:'100%',height:32,padding:'0 10px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                  borderRadius:6,color:C.text,outline:'none' }}>
                <option value="">All</option>
                <option value="bills">Has Bills</option>
                <option value="payments">Has Payments</option>
                <option value="challans">Has Challans</option>
                <option value="bills,payments">Bills + Payments</option>
              </select>
            </div>
            
            {/* Sort */}
            <div>
              <label style={{ fontSize:9,fontWeight:600,color:C.textMuted,display:'block',marginBottom:4 }}>Sort By</label>
              <div style={{ display:'flex',gap:4 }}>
                <select value={sortBy} onChange={e=>setSortBy(e.target.value)}
                  style={{ flex:1,height:32,padding:'0 8px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}>
                  <option value="health_score">Health Score</option>
                  <option value="outstanding">Outstanding</option>
                  <option value="bills">Bills Value</option>
                  <option value="payments">Payments Value</option>
                  <option value="last_activity">Last Activity</option>
                  <option value="created_at">Created Date</option>
                </select>
                <select value={sortOrder} onChange={e=>setSortOrder(e.target.value)}
                  style={{ width:70,height:32,padding:'0 8px',fontSize:11,background:C.bg,border:`1px solid ${C.border}`,
                    borderRadius:6,color:C.text,outline:'none' }}>
                  <option value="desc">Desc</option>
                  <option value="asc">Asc</option>
                </select>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Stats tabs */}
      <div style={{ display:'flex',gap:6,marginBottom:16,flexWrap:'wrap' }}>
        {FILTERS.map(({k,label,n,color})=>(
          <button key={k} onClick={()=>setFilter(k)}
            style={{ padding:'6px 14px',borderRadius:20,cursor:'pointer',fontSize:11,fontWeight:700,
              transition:'all 0.12s',
              background: filter===k ? `${color}18` : 'transparent',
              border:`1px solid ${filter===k ? `${color}40` : C.border}`,
              color: filter===k ? color : C.textSub }}>
            {label}{n !== undefined ? ` (${n})` : ''}
          </button>
        ))}
        <button onClick={load} style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',
          borderRadius:20,border:`1px solid ${C.border}`,background:'transparent',
          fontSize:11,fontWeight:600,color:C.textSub,cursor:'pointer',marginLeft:'auto' }}>
          <RefreshCw style={{ width:11,height:11 }}/>Refresh
        </button>
      </div>

      {/* Search */}
      <div style={{ position:'relative',marginBottom:20 }}>
        <Search style={{ position:'absolute',left:12,top:'50%',transform:'translateY(-50%)',width:14,height:14,color:C.textMuted }}/>
        <input value={search} onChange={e=>setSearch(e.target.value)}
          placeholder="Search company name or code…"
          style={{ width:'100%',height:40,paddingLeft:36,fontSize:12,boxSizing:'border-box',
            background:C.bgCard,border:`1px solid ${C.border}`,
            borderRadius:8,color:C.text,outline:'none',fontFamily:'inherit' }}
          onFocus={e=>e.target.style.borderColor=C.borderHi}
          onBlur={e=>e.target.style.borderColor=C.border}
        />
      </div>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'80px 0' }}>
          <Loader2 style={{ width:24,height:24,color:C.blue,animation:'spin 1s linear infinite' }}/>
        </div>
      ) : companies.length === 0 ? (
        <div style={{ textAlign:'center',padding:'60px',background:C.bgCard,borderRadius:12,border:`1px solid ${C.border}` }}>
          <Building2 style={{ width:36,height:36,color:C.textMuted,margin:'0 auto 10px' }}/>
          <p style={{ color:C.textSub,fontSize:13,margin:0 }}>No companies found</p>
        </div>
      ) : (
        <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(260px,1fr))',gap:10,paddingBottom:40 }}>
          {companies.map(co=>(
            <CompanyCard key={co.company_id} company={co}
              onClick={id=>navigate(`/ceo/company/${id}`)} />
          ))}
        </div>
      )}
      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoCompaniesPage;
