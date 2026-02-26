import React, { useState, useEffect, useCallback, useRef } from 'react';
import ReactDOM from 'react-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import axios from '../services/managedAxios';
import {
  TrendingUp, TrendingDown, Minus, Search, Filter,
  ChevronDown, BarChart3, Package, MapPin, User,
  RefreshCw, Calendar, ChevronLeft, ChevronRight
} from 'lucide-react';
import { toast } from 'sonner';
import { FloatCard } from '../components/Theme.jsx';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

// ── Trend badge ───────────────────────────────────────────────────────────
const TrendBadge = ({ trend, prev, current }) => {
  if (trend === 'new')  return <span style={{ fontSize:9,fontWeight:800,padding:'2px 7px',borderRadius:20,background:'rgba(79,70,229,0.1)',color:'#4f46e5' }}>NEW</span>;
  if (trend === 'same') return <span style={{ fontSize:9,fontWeight:800,padding:'2px 7px',borderRadius:20,background:'rgba(100,116,139,0.1)',color:'#64748b' }}>SAME</span>;
  if (trend === 'up') {
    const pct = prev ? Math.round(((current - prev) / prev) * 100) : 0;
    return (
      <span style={{ display:'inline-flex',alignItems:'center',gap:3,fontSize:9,fontWeight:800,padding:'2px 7px',borderRadius:20,background:'rgba(225,29,72,0.08)',color:'#e11d48' }}>
        <TrendingUp style={{width:9,height:9}}/>+{pct}%
      </span>
    );
  }
  const pct = prev ? Math.round(((prev - current) / prev) * 100) : 0;
  return (
    <span style={{ display:'inline-flex',alignItems:'center',gap:3,fontSize:9,fontWeight:800,padding:'2px 7px',borderRadius:20,background:'rgba(5,150,105,0.08)',color:'#059669' }}>
      <TrendingDown style={{width:9,height:9}}/>-{pct}%
    </span>
  );
};

// ── Rate card ─────────────────────────────────────────────────────────────
const ItemRateCard = ({ item }) => {
  const [expanded, setExpanded] = useState(false);
  const latest = item.latest_rate || {};
  const prev   = item.prev_rate   || {};

  return (
    <div
      style={{ background:'#fff', borderRadius:16, border:'1px solid #e2e8f0',
        boxShadow:'0 2px 8px rgba(0,0,0,0.04)', transition:'all 0.2s',
        borderLeft: `4px solid ${item.trend==='up'?'#e11d48':item.trend==='down'?'#059669':'#4f46e5'}`,
        overflow:'hidden' }}
      onMouseEnter={e => e.currentTarget.style.boxShadow='0 8px 24px rgba(0,0,0,0.1)'}
      onMouseLeave={e => e.currentTarget.style.boxShadow='0 2px 8px rgba(0,0,0,0.04)'}
      data-testid={`item-card-${item.item_id}`}
    >
      {/* Card header */}
      <div style={{ padding:'14px 16px' }}>
        <div style={{ display:'flex',alignItems:'flex-start',justifyContent:'space-between',gap:8 }}>
          <div style={{ minWidth:0 }}>
            <div style={{ display:'flex',alignItems:'center',gap:7,marginBottom:3 }}>
              <div style={{ width:32,height:32,borderRadius:9,background:'linear-gradient(135deg,#f1f5f9,#e2e8f0)',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
                <Package style={{width:15,height:15,color:'#64748b'}}/>
              </div>
              <div style={{ minWidth:0 }}>
                <h3 style={{ fontSize:14,fontWeight:800,color:'#0f172a',margin:0,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}
                  data-testid={`item-name-${item.item_id}`}>{item.item_name}</h3>
                <span style={{ fontSize:10,color:'#94a3b8',fontWeight:600 }}>{item.unit} · {item.total_entries} purchase{item.total_entries!==1?'s':''}</span>
              </div>
            </div>
          </div>
          <div style={{ textAlign:'right',flexShrink:0 }}>
            <p style={{ fontSize:18,fontWeight:900,color:'#0f172a',margin:0,letterSpacing:'-0.02em' }}>
              {latest.rate ? formatCurrency(latest.rate) : '—'}
            </p>
            <div style={{ display:'flex',alignItems:'center',gap:5,justifyContent:'flex-end',marginTop:2 }}>
              <span style={{ fontSize:9,color:'#94a3b8',fontWeight:600 }}>per {item.unit}</span>
              <TrendBadge trend={item.trend} prev={prev.rate} current={latest.rate} />
            </div>
          </div>
        </div>

        {/* Latest rate meta */}
        {latest.date && (
          <div style={{ display:'flex',gap:10,flexWrap:'wrap',marginTop:8,paddingTop:8,borderTop:'1px solid #f1f5f9' }}>
            <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:10,color:'#64748b' }}>
              <User style={{width:10,height:10}}/>{latest.supplier_name || '—'}
            </div>
            <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:10,color:'#64748b' }}>
              <MapPin style={{width:10,height:10}}/>{latest.site_name || '—'}
            </div>
            <div style={{ display:'flex',alignItems:'center',gap:4,fontSize:10,color:'#94a3b8' }}>
              <Calendar style={{width:10,height:10}}/>{formatDate(latest.date)}
            </div>
            <div style={{ fontSize:10,color:'#94a3b8' }}>Qty: {latest.quantity} {item.unit}</div>
          </div>
        )}
      </div>

      {/* Rate history rows */}
      {item.rates?.length > 0 && (
        <>
          <button
            onClick={() => setExpanded(v=>!v)}
            style={{ width:'100%',padding:'8px 16px',background:'#fafafa',border:'none',borderTop:'1px solid #f1f5f9',
              cursor:'pointer',fontSize:11,fontWeight:700,color:'#64748b',display:'flex',alignItems:'center',justifyContent:'center',gap:4 }}>
            <BarChart3 style={{width:12,height:12}}/>{expanded ? 'Hide' : 'Show'} rate history ({item.rates.length})
            <ChevronDown style={{width:11,height:11,transform:expanded?'rotate(180deg)':'none',transition:'transform 0.15s'}}/>
          </button>

          {expanded && (
            <div style={{ padding:'0 16px 12px' }}>
              <div style={{ display:'grid',gridTemplateColumns:'auto 1fr 1fr auto auto',gap:'4px 12px',
                fontSize:10,fontWeight:700,color:'#94a3b8',padding:'8px 0 4px',
                textTransform:'uppercase',letterSpacing:'0.08em',borderBottom:'1px solid #f1f5f9' }}>
                <span>#</span><span>Supplier</span><span>Site</span><span>Rate</span><span>Qty</span>
              </div>
              {item.rates.map((r, i) => (
                <div key={i} style={{ display:'grid',gridTemplateColumns:'auto 1fr 1fr auto auto',gap:'4px 12px',
                  padding:'7px 0',borderBottom: i < item.rates.length-1 ? '1px solid #f8fafc' : 'none',
                  alignItems:'center', background: i===0 ? 'rgba(79,70,229,0.02)' : 'transparent' }}>
                  <span style={{ fontSize:10,fontWeight:800,color:'#94a3b8',width:16,textAlign:'center',
                    background: i===0?'rgba(79,70,229,0.1)':'rgba(100,116,139,0.06)',
                    borderRadius:4,padding:'1px 4px' }}>{i+1}</span>
                  <div>
                    <p style={{ fontSize:11,fontWeight:700,color:'#1e293b',margin:0 }}>{r.supplier_name}</p>
                    <p style={{ fontSize:9,color:'#94a3b8',margin:0 }}>{formatDate(r.date)} · {r.bill_no}</p>
                  </div>
                  <span style={{ fontSize:11,color:'#64748b',display:'flex',alignItems:'center',gap:3 }}>
                    <MapPin style={{width:9,height:9}}/>{r.site_name}
                  </span>
                  <span style={{ fontSize:12,fontWeight:{0:900,1:700,2:600}[i]||600,
                    color: i===0?'#0f172a':'#64748b', fontFamily:'monospace' }}>
                    {formatCurrency(r.rate)}
                  </span>
                  <span style={{ fontSize:10,color:'#94a3b8' }}>{r.quantity} {item.unit}</span>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
};

// ── Sort dropdown ─────────────────────────────────────────────────────────
const SortDropdown = ({ value, onChange }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const opts = [
    { v:'name',              l:'Item Name (A–Z)' },
    { v:'latest_rate_desc',  l:'Rate: High → Low' },
    { v:'latest_rate_asc',   l:'Rate: Low → High' },
  ];
  useEffect(() => {
    const h = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, []);
  const label = opts.find(o=>o.v===value)?.l || 'Sort';
  return (
    <div ref={ref} style={{ position:'relative' }}>
      <button onClick={() => setOpen(v=>!v)} data-testid="sort-btn"
        style={{ display:'flex',alignItems:'center',gap:6,height:36,padding:'0 12px',fontSize:11,fontWeight:700,
          color:'#4f46e5',borderRadius:8,cursor:'pointer',whiteSpace:'nowrap',
          background:'rgba(79,70,229,0.06)',border:'1.5px solid rgba(79,70,229,0.2)' }}>
        <Filter style={{width:12,height:12}}/>{label}<ChevronDown style={{width:11,height:11}}/>
      </button>
      {open && ReactDOM.createPortal(
        <div style={{ position:'fixed',top:0,left:0,zIndex:99999 }} onClick={() => setOpen(false)}>
          <div style={{ position:'absolute',background:'#fff',borderRadius:10,
            boxShadow:'0 8px 30px rgba(0,0,0,0.12)',border:'1px solid #e2e8f0',padding:6,minWidth:180 }}
            onClick={e=>e.stopPropagation()}
            ref={el => {
              if (el && ref.current) {
                const r = ref.current.getBoundingClientRect();
                el.parentElement.style.top = r.bottom + 6 + 'px';
                el.parentElement.style.left = r.left + 'px';
              }
            }}>
            {opts.map(o => (
              <button key={o.v} onClick={() => { onChange(o.v); setOpen(false); }}
                style={{ display:'block',width:'100%',textAlign:'left',padding:'8px 12px',borderRadius:8,border:'none',cursor:'pointer',
                  fontSize:12,fontWeight:value===o.v?800:500,color:value===o.v?'#4f46e5':'#475569',
                  background:value===o.v?'rgba(79,70,229,0.08)':'transparent' }}>{o.l}</button>
            ))}
          </div>
        </div>,
        document.body
      )}
    </div>
  );
};

// ═══════════════════════════════════════════════════════════════════════════
const MarketRatesPage = () => {
  const { sites } = useSite();
  const [items,       setItems]       = useState([]);
  const [loading,     setLoading]     = useState(true);
  const [total,       setTotal]       = useState(0);
  const [page,        setPage]        = useState(1);
  const [pages,       setPages]       = useState(1);

  // Filters
  const [search,      setSearch]      = useState('');
  const [sortBy,      setSortBy]      = useState('name');
  const [siteFilter,  setSiteFilter]  = useState([]);
  const [fromDate,    setFromDate]    = useState('');
  const [toDate,      setToDate]      = useState('');
  const [showAdv,     setShowAdv]     = useState(false);

  const searchRef = useRef(null);

  const load = useCallback(async (pg = 1) => {
    setLoading(true);
    try {
      const params = { sort_by: sortBy, page: pg, limit: 24 };
      if (search.trim())        params.item_search = search.trim();
      if (siteFilter.length===1) params.site_id = siteFilter[0];
      if (fromDate)             params.from_date  = fromDate;
      if (toDate)               params.to_date    = toDate;

      const r = await api.get('/api/market/item-rates', { params });
      setItems(r.data.items || []);
      setTotal(r.data.total || 0);
      setPages(r.data.pages || 1);
      setPage(pg);
    } catch { toast.error('Failed to load rate intelligence'); }
    finally { setLoading(false); }
  }, [search, sortBy, siteFilter, fromDate, toDate]);

  useEffect(() => { load(1); }, [sortBy, siteFilter, fromDate, toDate]);

  // Debounced search
  useEffect(() => {
    const t = setTimeout(() => load(1), 400);
    return () => clearTimeout(t);
  }, [search]); // eslint-disable-line

  return (
    <div className="-m-4 sm:-m-6 min-h-screen"
      style={{ background:'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 60%,#e2e8f0 100%)' }}
      data-testid="market-rates-page">

      <div className="max-w-7xl mx-auto px-4 py-5 space-y-4">

        {/* ── Header ── */}
        <FloatCard bg="linear-gradient(145deg,#fafafa,#f1f5f9)" accent="#4f46e5" shadow="79,70,229">
          <div style={{ padding:'16px 20px',display:'flex',alignItems:'center',justifyContent:'space-between',flexWrap:'wrap',gap:12 }}>
            <div style={{ display:'flex',alignItems:'center',gap:12 }}>
              <div style={{ width:44,height:44,borderRadius:12,background:'linear-gradient(135deg,#4f46e5,#7c3aed)',
                display:'flex',alignItems:'center',justifyContent:'center',boxShadow:'0 4px 16px rgba(79,70,229,0.3)' }}>
                <BarChart3 style={{width:22,height:22,color:'#fff'}}/>
              </div>
              <div>
                <h1 style={{ fontSize:20,fontWeight:900,color:'#0f172a',margin:0,letterSpacing:'-0.02em' }}>
                  Rate Intelligence
                </h1>
                <p style={{ fontSize:10,color:'#94a3b8',margin:'2px 0 0',fontWeight:600 }}>
                  Latest 3 purchase rates per item · Supplier + Site breakdown
                </p>
              </div>
            </div>
            <div style={{ display:'flex',alignItems:'center',gap:10 }}>
              <span style={{ fontSize:11,fontWeight:700,color:'#4f46e5',padding:'4px 12px',borderRadius:20,background:'rgba(79,70,229,0.08)' }}>
                {total} item{total!==1?'s':''}
              </span>
              <button onClick={() => load(page)}
                style={{ display:'flex',alignItems:'center',gap:5,height:34,padding:'0 12px',borderRadius:8,
                  border:'1.5px solid rgba(79,70,229,0.2)',background:'rgba(79,70,229,0.05)',
                  fontSize:11,fontWeight:700,color:'#4f46e5',cursor:'pointer' }}>
                <RefreshCw style={{width:12,height:12}}/>Refresh
              </button>
            </div>
          </div>
        </FloatCard>

        {/* ── Filter bar ── */}
        <div style={{ background:'#fff',borderRadius:14,border:'1px solid #e2e8f0',padding:'12px 16px',boxShadow:'0 2px 8px rgba(0,0,0,0.04)' }}>
          <div style={{ display:'flex',flexWrap:'wrap',alignItems:'center',gap:10 }}>
            {/* Search */}
            <div style={{ position:'relative',flex:'1 1 220px',minWidth:180 }}>
              <Search style={{ position:'absolute',left:10,top:'50%',transform:'translateY(-50%)',width:14,height:14,color:'#94a3b8' }} />
              <input ref={searchRef} value={search} onChange={e => setSearch(e.target.value)}
                placeholder="Search item (Iron, Cement, Sand…)"
                data-testid="search-items"
                style={{ width:'100%',height:36,paddingLeft:34,paddingRight:10,fontSize:12,
                  border:'1.5px solid #e2e8f0',borderRadius:8,outline:'none',color:'#334155',
                  background:'#fff',boxSizing:'border-box' }}
                onFocus={e => e.target.style.borderColor='#4f46e5'}
                onBlur={e => e.target.style.borderColor='#e2e8f0'}
              />
            </div>

            {/* Sites multi-select */}
            <div style={{ flex:'0 0 160px' }}>
              <MultiSelectDropdown
                options={(sites||[]).map(s=>({value:s.id,label:s.name}))}
                selected={siteFilter} onChange={setSiteFilter}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-sites"
              />
            </div>

            {/* Sort */}
            <SortDropdown value={sortBy} onChange={setSortBy} />

            {/* Advanced toggle */}
            <button onClick={() => setShowAdv(v=>!v)} data-testid="adv-toggle"
              style={{ display:'flex',alignItems:'center',gap:5,height:36,padding:'0 12px',
                borderRadius:8,border:'1.5px solid #e2e8f0',background:showAdv?'#f8f7ff':'#fff',
                fontSize:11,fontWeight:700,color:'#64748b',cursor:'pointer' }}>
              <Filter style={{width:12,height:12}}/>Advanced
            </button>
          </div>

          {/* Advanced filters */}
          {showAdv && (
            <div style={{ marginTop:12,paddingTop:12,borderTop:'1px solid #f1f5f9',display:'flex',gap:12,flexWrap:'wrap',alignItems:'flex-end' }}>
              <div>
                <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 4px',textTransform:'uppercase' }}>From Date</p>
                <input type="date" value={fromDate} onChange={e=>setFromDate(e.target.value)} data-testid="from-date"
                  style={{ height:34,padding:'0 8px',fontSize:11,border:'1.5px solid #e2e8f0',borderRadius:8,outline:'none',color:'#334155' }} />
              </div>
              <div>
                <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 4px',textTransform:'uppercase' }}>To Date</p>
                <input type="date" value={toDate} onChange={e=>setToDate(e.target.value)} data-testid="to-date"
                  style={{ height:34,padding:'0 8px',fontSize:11,border:'1.5px solid #e2e8f0',borderRadius:8,outline:'none',color:'#334155' }} />
              </div>
              <button onClick={() => { setFromDate(''); setToDate(''); setSiteFilter([]); setSearch(''); setSortBy('name'); }}
                style={{ height:34,padding:'0 14px',borderRadius:8,border:'1.5px solid #e2e8f0',background:'#fff',fontSize:11,fontWeight:700,color:'#64748b',cursor:'pointer' }}>
                Clear All
              </button>
            </div>
          )}

          {/* Active filters chip */}
          {(fromDate || toDate || siteFilter.length > 0) && (
            <div style={{ marginTop:8,display:'flex',gap:6,flexWrap:'wrap' }}>
              {siteFilter.length > 0 && <span style={{ fontSize:9,fontWeight:700,padding:'2px 8px',borderRadius:20,background:'rgba(79,70,229,0.08)',color:'#4f46e5' }}>{siteFilter.length} site{siteFilter.length>1?'s':''} filtered</span>}
              {fromDate && <span style={{ fontSize:9,fontWeight:700,padding:'2px 8px',borderRadius:20,background:'rgba(79,70,229,0.08)',color:'#4f46e5' }}>From: {fromDate}</span>}
              {toDate   && <span style={{ fontSize:9,fontWeight:700,padding:'2px 8px',borderRadius:20,background:'rgba(79,70,229,0.08)',color:'#4f46e5' }}>To: {toDate}</span>}
            </div>
          )}
        </div>

        {/* ── Cards grid ── */}
        {loading ? (
          <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(320px,1fr))',gap:14 }}>
            {Array(6).fill(0).map((_,i) => (
              <div key={i} style={{ height:120,borderRadius:16,background:'linear-gradient(90deg,#f1f5f9 25%,#e2e8f0 50%,#f1f5f9 75%)',
                backgroundSize:'200% 100%',animation:'shimmer 1.5s infinite',border:'1px solid #e2e8f0' }} />
            ))}
          </div>
        ) : items.length === 0 ? (
          <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
            <div style={{ padding:'60px 20px',textAlign:'center' }}>
              <BarChart3 style={{ width:56,height:56,color:'#7c3aed',margin:'0 auto 14px' }} />
              <h2 style={{ fontSize:15,fontWeight:900,color:'#0f172a',margin:'0 0 6px' }}>No Rate Data Found</h2>
              <p style={{ fontSize:13,color:'#94a3b8',margin:0 }}>
                {search ? `No items matching "${search}"` : 'Create bills with line items to see purchase rates here.'}
              </p>
            </div>
          </FloatCard>
        ) : (
          <>
            <div style={{ display:'grid',gridTemplateColumns:'repeat(auto-fill,minmax(320px,1fr))',gap:14 }}>
              {items.map(item => <ItemRateCard key={item.item_id || item.item_name} item={item} />)}
            </div>

            {/* Pagination */}
            {pages > 1 && (
              <div style={{ display:'flex',justifyContent:'center',alignItems:'center',gap:10,paddingTop:4 }}>
                <button disabled={page<=1} onClick={() => load(page-1)}
                  style={{ display:'flex',alignItems:'center',gap:4,height:34,padding:'0 12px',borderRadius:8,border:'1.5px solid #e2e8f0',
                    background: page<=1?'#f8fafc':'#fff',color: page<=1?'#cbd5e1':'#475569',
                    fontSize:11,fontWeight:700,cursor:page<=1?'not-allowed':'pointer' }}>
                  <ChevronLeft style={{width:14,height:14}}/>Prev
                </button>
                <span style={{ fontSize:12,fontWeight:700,color:'#64748b' }}>
                  Page {page} of {pages} · {total} items
                </span>
                <button disabled={page>=pages} onClick={() => load(page+1)}
                  style={{ display:'flex',alignItems:'center',gap:4,height:34,padding:'0 12px',borderRadius:8,border:'1.5px solid #e2e8f0',
                    background: page>=pages?'#f8fafc':'#fff',color: page>=pages?'#cbd5e1':'#475569',
                    fontSize:11,fontWeight:700,cursor:page>=pages?'not-allowed':'pointer' }}>
                  Next<ChevronRight style={{width:14,height:14}}/>
                </button>
              </div>
            )}
          </>
        )}
      </div>
      <style>{`@keyframes shimmer{0%{background-position:-200% 0}100%{background-position:200% 0}}`}</style>
    </div>
  );
};

export default MarketRatesPage;
