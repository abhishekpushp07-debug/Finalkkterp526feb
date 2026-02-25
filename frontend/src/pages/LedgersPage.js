import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useSite } from '../context/SiteContext';
import { ledgerAPI, formatCurrency, formatDate } from '../services/api';
import {
  BookOpen, ArrowUpRight, ArrowDownRight, Loader2,
  FileSpreadsheet, FileText, Filter, CalendarDays, X, TrendingUp, TrendingDown,
  ChevronDown, ChevronUp, Heart, RotateCcw
} from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';
import { FloatCard, SectionLabel, PALETTE } from '../components/Theme.jsx';
import AttachmentViewer from '../components/AttachmentHeartBadge';
import { ServerSelect } from '../components/ServerSelect';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FF_THEME_LEDGERS_V1 } from '../utils/featureFlags';

// ── Theme tokens ──────────────────────────────────────────────────────────
const T = FF_THEME_LEDGERS_V1 ? {
  pageBg:      'var(--sp-page-bg)',
  cardBg:      'var(--sp-card-bg)',
  primary:     'var(--sp-color-primary)',
  textPrimary: 'var(--sp-text-primary)',
  textMuted:   'var(--sp-text-muted)',
} : {
  pageBg:      'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)',
  cardBg:      'linear-gradient(145deg,#ffffff,#f8fafc)',
  primary:     '#0d9488',
  textPrimary: '#0f172a',
  textMuted:   '#94a3b8',
};

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

// ── Date presets ──────────────────────────────────────────────────────────
const today = () => new Date().toISOString().slice(0, 10);
const pad = n => String(n).padStart(2, '0');
const fmtDate = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

const DATE_PRESETS = [
  {
    key: 'this_fy', label: 'This FY',
    get: () => {
      const now = new Date();
      const fyStart = now.getMonth() >= 3
        ? new Date(now.getFullYear(), 3, 1)
        : new Date(now.getFullYear() - 1, 3, 1);
      return { from: fmtDate(fyStart), to: today() };
    },
  },
  { key: 'this_cy',   label: 'This Year',    get: () => ({ from: `${new Date().getFullYear()}-01-01`, to: today() }) },
  { key: 'last_30d',  label: 'Last 30 Days', get: () => { const d=new Date(); d.setDate(d.getDate()-30); return { from: fmtDate(d), to: today() }; } },
  { key: 'last_2y',   label: 'Last 2 Years', get: () => { const d=new Date(); d.setFullYear(d.getFullYear()-2); return { from: fmtDate(d), to: today() }; } },
  { key: 'all',       label: 'All Time',     get: () => ({ from: '', to: '' }) },
  { key: 'custom',    label: 'Custom Range', get: () => null },
];

const PARTY_TYPES = [
  { value: '',                 label: 'All Types' },
  { value: 'supplier',         label: 'Suppliers' },
  { value: 'subcontractor',    label: 'Subcontractors' },
  { value: 'labour_contractor',label: 'Labour' },
  { value: 'staff',            label: 'Staff' },
  { value: 'lender',           label: 'Lenders' },
];

// ── LedgerEntryHeart (lazy attachment resolve) ────────────────────────────
const LedgerEntryHeart = ({ entry }) => {
  const [resolvedId, setResolvedId] = useState(null);
  const [fetching,   setFetching]   = useState(false);
  const [open,       setOpen]       = useState(false);

  const resolve = async (e) => {
    e.stopPropagation();
    if (resolvedId) { setOpen(true); return; }
    if (!entry.ref_no || !entry.type) return;
    setFetching(true);
    try {
      const mod      = entry.type === 'bill' ? 'bills' : 'payments';
      const paramKey = entry.type === 'bill' ? 'bill_no' : 'payment_no';
      const r = await api.get(`/api/${mod}`, { params: { [paramKey]: entry.ref_no, limit: 1 } });
      const items = r.data?.[mod] || [];
      const id = items[0]?.id;
      if (id) { setResolvedId(id); setOpen(true); }
    } catch { /* non-critical */ }
    finally { setFetching(false); }
  };

  return (
    <>
      <button type="button" onClick={resolve} disabled={fetching} title="View attachments"
        data-testid={`ledger-heart-${entry.ref_no}`}
        style={{ width:28,height:28,borderRadius:8,border:'none',cursor:fetching?'wait':'pointer',
          background:'rgba(37,99,235,0.08)',display:'inline-flex',alignItems:'center',justifyContent:'center',
          transition:'background 0.15s,transform 0.15s',flexShrink:0 }}
        onMouseEnter={e=>{ if(!fetching){e.currentTarget.style.background='rgba(37,99,235,0.18)';e.currentTarget.style.transform='scale(1.1)';} }}
        onMouseLeave={e=>{ e.currentTarget.style.background='rgba(37,99,235,0.08)';e.currentTarget.style.transform='scale(1)'; }}
      >
        {fetching
          ? <Loader2 style={{width:12,height:12,color:'#2563eb',animation:'spin 1s linear infinite'}} />
          : <Heart   style={{width:12,height:12,color:'#2563eb'}} />}
      </button>
      {open && resolvedId && (
        <AttachmentViewer entityType={entry.type} entityId={resolvedId} onClose={() => setOpen(false)} />
      )}
    </>
  );
};

// ── TypeBadge ─────────────────────────────────────────────────────────────
const TypeBadge = ({ type }) => {
  const c = type === 'bill'
    ? { bg:'rgba(225,29,72,0.1)',   color:'#e11d48' }
    : { bg:'rgba(5,150,105,0.1)',   color:'#059669' };
  return (
    <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,
      background:c.bg,color:c.color,display:'inline-flex',alignItems:'center',gap:3}}>
      {type==='bill' ? <ArrowUpRight style={{width:9,height:9}}/> : <ArrowDownRight style={{width:9,height:9}}/>}
      {type==='bill' ? 'Bill' : 'Payment'}
    </span>
  );
};

// ── SummaryCard ───────────────────────────────────────────────────────────
const SummaryCard = ({ label, value, sub, pal, testId }) => (
  <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
    <div style={{ padding:'14px 16px' }} data-testid={testId}>
      <p style={{fontSize:9,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 4px',fontWeight:700}}>{label}</p>
      <p style={{fontSize:18,fontWeight:900,color:pal.accent,margin:0,letterSpacing:'-0.02em'}}>{formatCurrency(Math.abs(value||0))}</p>
      {sub && <p style={{fontSize:9,color:'#94a3b8',margin:'3px 0 0',fontWeight:600}}>{sub}</p>}
    </div>
  </FloatCard>
);

// ── Date preset dropdown ──────────────────────────────────────────────────
const DateDropdown = ({ preset, onSelect }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const label = DATE_PRESETS.find(p => p.key === preset)?.label || 'Date';
  useEffect(() => {
    const h = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, []);
  return (
    <div ref={ref} style={{ position:'relative' }}>
      <button onClick={() => setOpen(v=>!v)} data-testid="ledger-date-btn"
        style={{ display:'flex',alignItems:'center',gap:6,height:36,padding:'0 12px',fontSize:11,fontWeight:700,
          color:'#0d9488',borderRadius:8,cursor:'pointer',whiteSpace:'nowrap',
          background:'rgba(13,148,136,0.06)',border:'1.5px solid rgba(13,148,136,0.25)' }}>
        <CalendarDays style={{width:13,height:13}} />
        {label}
        {open ? <ChevronUp style={{width:11,height:11}}/> : <ChevronDown style={{width:11,height:11}}/>}
      </button>
      {open && (
        <div style={{ position:'absolute',top:'calc(100% + 6px)',left:0,zIndex:200,
          background:'#fff',borderRadius:10,boxShadow:'0 8px 30px rgba(0,0,0,0.12)',
          border:'1px solid #e2e8f0',padding:6,minWidth:160 }}>
          {DATE_PRESETS.map(p => (
            <button key={p.key}
              onClick={() => { onSelect(p.key); if (p.key !== 'custom') setOpen(false); }}
              style={{ display:'block',width:'100%',textAlign:'left',padding:'8px 12px',borderRadius:8,border:'none',cursor:'pointer',
                fontSize:12,fontWeight: preset===p.key ? 800 : 500,
                color: preset===p.key ? '#0d9488' : '#475569',
                background: preset===p.key ? 'rgba(13,148,136,0.08)' : 'transparent' }}>
              {p.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

// ═══════════════════════════════════════════════════════════════════════════
const LedgersPage = () => {
  const { sites } = useSite();

  // ── Filter state ─────────────────────────────────────────────────────
  const [partyType,       setPartyType]       = useState('');          // '' = all types
  const [selectedPartyId, setSelectedPartyId] = useState('');
  const [selectedSiteIds, setSelectedSiteIds] = useState([]);
  const [preset,          setPreset]          = useState('this_fy');
  const [dateRange,       setDateRange]       = useState(() => DATE_PRESETS[0].get());
  const [customFrom,      setCustomFrom]      = useState('');
  const [customTo,        setCustomTo]        = useState('');
  const [advancedOpen,    setAdvancedOpen]    = useState(false);

  // ── Ledger state ──────────────────────────────────────────────────────
  const [ledger,    setLedger]    = useState(null);
  const [loading,   setLoading]   = useState(false);
  const [loadError, setLoadError] = useState(null);
  const [exporting, setExporting] = useState(false);

  // ── When partyType changes, clear party selection ─────────────────────
  useEffect(() => {
    setSelectedPartyId('');
    setLedger(null);
    setLoadError(null);
  }, [partyType]);

  // ── Effective date range ──────────────────────────────────────────────
  const selectPreset = (key) => {
    setPreset(key);
    const p = DATE_PRESETS.find(d => d.key === key);
    if (key !== 'custom' && p) setDateRange(p.get());
  };
  const effectiveDateRange = preset === 'custom'
    ? { from: customFrom, to: customTo }
    : dateRange;

  // ── Refs for stale-closure-free loadLedger ────────────────────────────
  const dateRangeRef = useRef(effectiveDateRange);
  const siteIdsRef   = useRef(selectedSiteIds);
  useEffect(() => { dateRangeRef.current = effectiveDateRange; });
  useEffect(() => { siteIdsRef.current   = selectedSiteIds; });

  // ── Load ledger ───────────────────────────────────────────────────────
  const loadLedger = useCallback(async (partyId) => {
    if (!partyId) return;
    setLoading(true);
    setLoadError(null);
    setSelectedPartyId(partyId);
    try {
      const dr   = dateRangeRef.current;
      const sids = siteIdsRef.current;
      const params = {};
      if (dr?.from)     params.from_date = dr.from;
      if (dr?.to)       params.to_date   = dr.to;
      if (sids?.length) params.site_ids  = sids.join(',');
      const r = await ledgerAPI.getPartyLedger(partyId, params);
      setLedger(r.data);
    } catch (e) {
      const msg = e?.response?.data?.detail || 'Failed to load ledger';
      setLoadError(msg);
      toast.error(msg);
    } finally { setLoading(false); }
  }, []);

  const refresh = () => { if (selectedPartyId) loadLedger(selectedPartyId); };

  const resetFilters = () => {
    setSelectedPartyId('');
    setSelectedSiteIds([]);
    setPartyType('');
    setPreset('this_fy');
    setDateRange(DATE_PRESETS[0].get());
    setCustomFrom('');
    setCustomTo('');
    setLedger(null);
    setLoadError(null);
  };

  // ── Export ────────────────────────────────────────────────────────────
  const handleExport = async (fmt) => {
    if (!selectedPartyId) return;
    setExporting(true);
    try {
      const params = {};
      if (effectiveDateRange.from) params.from_date = effectiveDateRange.from;
      if (effectiveDateRange.to)   params.to_date   = effectiveDateRange.to;
      if (selectedSiteIds.length)  params.site_ids  = selectedSiteIds.join(',');
      const res = fmt === 'excel'
        ? await ledgerAPI.exportExcel(selectedPartyId, params)
        : await ledgerAPI.exportPdf(selectedPartyId, params);
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `Ledger_${ledger?.party?.name?.replace(/\s+/g,'_')||'export'}.${fmt==='excel'?'xlsx':'pdf'}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${fmt.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
    finally { setExporting(false); }
  };

  const summary  = ledger?.summary || {};
  const closing  = summary.closing_balance || 0;
  const closingPos = closing >= 0;

  // ── Shared input styles ───────────────────────────────────────────────
  const selectStyle = {
    height:36, paddingLeft:10, paddingRight:10, fontSize:12,
    border:'1.5px solid #e2e8f0', borderRadius:8, background:'#fff',
    color:'#334155', outline:'none', cursor:'pointer', flexShrink:0,
  };
  const btnStyle = (color='#0d9488', bg='rgba(13,148,136,0.07)') => ({
    display:'flex', alignItems:'center', gap:5, height:36, padding:'0 14px',
    fontSize:11, fontWeight:700, color, borderRadius:8, cursor:'pointer',
    background:bg, border:`1.5px solid ${color}33`, whiteSpace:'nowrap', flexShrink:0,
  });

  // ════════════════════════════════════════════════════════════════════════
  return (
    <div className="-m-4 sm:-m-6 min-h-screen" data-testid="ledgers-page"
      style={{ background: T.pageBg }}>
      <div className="max-w-7xl mx-auto px-4 py-4 space-y-3">

        {/* ══ PAGE HEADER ════════════════════════════════════════════════ */}
        <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
          <div style={{ padding:'14px 18px', display:'flex', alignItems:'center', justifyContent:'space-between' }}>
            <div style={{ display:'flex', alignItems:'center', gap:12 }}>
              <div style={{ width:38,height:38,borderRadius:10,background:'linear-gradient(135deg,#4f46e5,#7c3aed)',
                display:'flex',alignItems:'center',justifyContent:'center',boxShadow:'0 4px 12px rgba(79,70,229,0.3)' }}>
                <BookOpen style={{ width:18, height:18, color:'#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize:18,fontWeight:900,color:T.textPrimary,margin:0,letterSpacing:'-0.02em' }}
                  data-testid="ledgers-title">Ledgers</h1>
                <p style={{ fontSize:9,color:T.textMuted,margin:'2px 0 0' }}>
                  Party-wise · Bills, payments & running balance
                </p>
              </div>
            </div>
            {/* Export buttons — only when ledger loaded */}
            {ledger && (
              <div style={{ display:'flex', gap:7 }}>
                <button onClick={() => handleExport('excel')} disabled={exporting}
                  data-testid="export-excel-btn"
                  style={{ ...btnStyle('#059669','rgba(5,150,105,0.07)'), opacity:exporting?0.6:1 }}>
                  <FileSpreadsheet style={{width:13,height:13}}/>Excel
                </button>
                <button onClick={() => handleExport('pdf')} disabled={exporting}
                  data-testid="export-pdf-btn"
                  style={{ ...btnStyle('#7c3aed','rgba(124,58,237,0.07)'), opacity:exporting?0.6:1 }}>
                  <FileText style={{width:13,height:13}}/>PDF
                </button>
              </div>
            )}
          </div>
        </FloatCard>

        {/* ══ FILTER BAR ════════════════════════════════════════════════ */}
        <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
          <div style={{ padding:'12px 16px' }}>

            {/* Row 1 — Main filters, single line on desktop */}
            <div style={{ display:'flex', alignItems:'center', gap:10, flexWrap:'wrap' }}>

              {/* Party typeahead — takes available space */}
              <div style={{ flex:'1 1 200px', minWidth:170 }}>
                <ServerSelect
                  key={partyType}
                  endpoint="/api/masters/smart/parties"
                  params={{ party_type: partyType || undefined, limit: 100 }}
                  responseKey="parties"
                  value={selectedPartyId}
                  onValueChange={(id) => { setSelectedPartyId(id); if (id) loadLedger(id); }}
                  placeholder="Search party…"
                  testId="ledger-party-select"
                />
              </div>

              {/* Sites multi-select */}
              <div style={{ flex:'0 0 160px' }}>
                <MultiSelectDropdown
                  options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
                  selected={selectedSiteIds}
                  onChange={setSelectedSiteIds}
                  placeholder="All Sites"
                  allLabel="All Sites"
                  data-testid="ledger-sites"
                />
              </div>

              {/* Date dropdown */}
              <DateDropdown preset={preset} onSelect={selectPreset} />

              {/* Custom date inputs — only when custom selected */}
              {preset === 'custom' && (
                <>
                  <input type="date" value={customFrom} onChange={e => setCustomFrom(e.target.value)}
                    data-testid="ledger-date-from"
                    style={{ height:36,padding:'0 8px',fontSize:11,border:'1.5px solid rgba(13,148,136,0.3)',borderRadius:8,outline:'none',color:'#334155' }} />
                  <span style={{ color:'#94a3b8',fontSize:11,fontWeight:700 }}>→</span>
                  <input type="date" value={customTo} onChange={e => setCustomTo(e.target.value)}
                    data-testid="ledger-date-to"
                    style={{ height:36,padding:'0 8px',fontSize:11,border:'1.5px solid rgba(13,148,136,0.3)',borderRadius:8,outline:'none',color:'#334155' }} />
                </>
              )}

              {/* Apply */}
              <button onClick={refresh} disabled={!selectedPartyId} data-testid="ledger-apply-btn"
                style={{ ...btnStyle('#fff','#0d9488'), border:'none', opacity:selectedPartyId?1:0.45 }}>
                <Filter style={{width:12,height:12}}/>Apply
              </button>

              {/* Reset */}
              <button onClick={resetFilters} data-testid="ledger-reset-btn" style={btnStyle('#64748b','rgba(100,116,139,0.07)')}>
                <RotateCcw style={{width:11,height:11}}/>Reset
              </button>

              {/* Advanced toggle */}
              <button onClick={() => setAdvancedOpen(v => !v)} data-testid="ledger-advanced-toggle"
                style={{ ...btnStyle('#7c3aed','rgba(124,58,237,0.07)'),
                  background: advancedOpen ? 'rgba(124,58,237,0.12)' : 'rgba(124,58,237,0.07)' }}>
                Advanced {advancedOpen ? <ChevronUp style={{width:11,height:11}}/> : <ChevronDown style={{width:11,height:11}}/>}
              </button>
            </div>

            {/* Row 2 — Advanced (collapsed by default) */}
            {advancedOpen && (
              <div style={{ marginTop:10, paddingTop:10,
                borderTop:'1px solid rgba(79,70,229,0.1)',
                display:'flex', gap:10, flexWrap:'wrap', alignItems:'center' }}>
                <span style={{ fontSize:9,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',marginRight:4 }}>
                  Advanced:
                </span>

                {/* Party Type */}
                <div>
                  <p style={{ fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 3px' }}>Party Type</p>
                  <select value={partyType} onChange={e => setPartyType(e.target.value)}
                    data-testid="ledger-party-type" style={selectStyle}>
                    {PARTY_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
                  </select>
                </div>
              </div>
            )}

            {/* Active date range chip */}
            {(effectiveDateRange.from || effectiveDateRange.to) && (
              <div style={{ marginTop:8, display:'flex', alignItems:'center', gap:6 }}>
                <span style={{ fontSize:9,fontWeight:700,color:'#0d9488',
                  padding:'2px 10px',borderRadius:20,background:'rgba(13,148,136,0.08)' }}>
                  {effectiveDateRange.from || '—'} → {effectiveDateRange.to || 'Today'}
                </span>
                {selectedPartyId && ledger && (
                  <span style={{ fontSize:9,color:'#64748b',fontWeight:600 }}>
                    · {ledger.entries?.length || 0} transactions
                  </span>
                )}
              </div>
            )}
          </div>
        </FloatCard>

        {/* ══ STATES ═════════════════════════════════════════════════════ */}

        {/* Empty — no party selected */}
        {!ledger && !loading && !loadError && (
          <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
            <div style={{ padding:'48px 20px', textAlign:'center' }}>
              <div style={{ width:56,height:56,borderRadius:16,background:'linear-gradient(135deg,#7c3aed,#6d28d9)',
                display:'flex',alignItems:'center',justifyContent:'center',margin:'0 auto 14px',
                boxShadow:'0 6px 20px rgba(124,58,237,0.3)' }}>
                <BookOpen style={{ width:24, height:24, color:'#fff' }} />
              </div>
              <h2 style={{ fontSize:15,fontWeight:900,color:'#0f172a',margin:'0 0 6px' }}>Select a Party</h2>
              <p style={{ fontSize:12,color:'#94a3b8',margin:0 }}>
                Search and select a party above to view their ledger
              </p>
            </div>
          </FloatCard>
        )}

        {/* Loading */}
        {loading && (
          <FloatCard bg={T.cardBg} accent="#0d9488" shadow="13,148,136">
            <div style={{ padding:'48px 20px', display:'flex', flexDirection:'column', alignItems:'center', gap:12 }}>
              <Loader2 style={{ width:30, height:30, color:'#0d9488', animation:'spin 1s linear infinite' }} />
              <p style={{ fontSize:12, color:'#94a3b8', margin:0 }}>Loading ledger…</p>
            </div>
          </FloatCard>
        )}

        {/* Error */}
        {loadError && !loading && (
          <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
            <div style={{ padding:'36px 20px', textAlign:'center' }}>
              <p style={{ fontSize:13,fontWeight:700,color:'#e11d48',margin:'0 0 6px' }}>Failed to load</p>
              <p style={{ fontSize:11,color:'#64748b',margin:'0 0 16px' }}>{loadError}</p>
              <button onClick={refresh}
                style={{ padding:'8px 20px',borderRadius:8,background:'#e11d48',color:'#fff',border:'none',cursor:'pointer',fontSize:12,fontWeight:700 }}>
                Retry
              </button>
            </div>
          </FloatCard>
        )}

        {/* ══ LEDGER CONTENT ════════════════════════════════════════════ */}
        {ledger && !loading && (
          <>
            {/* Party header */}
            <FloatCard bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" accent="#059669" shadow="5,150,105">
              <div style={{ padding:'14px 18px', display:'flex', alignItems:'center', gap:12 }}>
                <div style={{ width:36,height:36,borderRadius:10,background:'linear-gradient(135deg,#059669,#047857)',
                  display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
                  <BookOpen style={{ width:16, height:16, color:'#fff' }} />
                </div>
                <div>
                  <h2 style={{ fontSize:16,fontWeight:900,color:'#0f172a',margin:0 }} data-testid="ledger-party-name">
                    {ledger.party.name}
                  </h2>
                  <div style={{ display:'flex',alignItems:'center',gap:8,marginTop:3 }}>
                    <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,
                      background:'rgba(5,150,105,0.12)',color:'#059669',textTransform:'capitalize' }}>
                      {ledger.party.party_type.replace(/_/g,' ')}
                    </span>
                    {selectedSiteIds.length > 0 && (
                      <span style={{ fontSize:9,fontWeight:600,color:'#64748b' }}>· {selectedSiteIds.length} site(s) filtered</span>
                    )}
                  </div>
                </div>
              </div>
            </FloatCard>

            {/* KPI cards */}
            <SectionLabel text="Account Summary" />
            <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(150px,1fr))', gap:10 }}>
              <SummaryCard label="Opening Balance" value={summary.opening_balance}
                sub={summary.opening_balance >= 0 ? 'Dr — We Owe' : 'Cr — They Owe'}
                pal={PALETTE[6]} />
              <SummaryCard label="Total Bills (Dr)" value={summary.total_debit}
                sub="Purchases / services" pal={PALETTE[4]} />
              <SummaryCard label="Total Paid (Cr)" value={summary.total_credit}
                sub="Payments made" pal={PALETTE[3]} />
              <FloatCard
                bg={closingPos ? 'linear-gradient(145deg,#f0fdf4,#dcfce7)' : 'linear-gradient(145deg,#fff1f2,#ffe4e6)'}
                accent={closingPos ? '#059669' : '#e11d48'}
                shadow={closingPos ? '5,150,105' : '225,29,72'}>
                <div style={{ padding:'14px 16px' }} data-testid="closing-balance">
                  <p style={{fontSize:9,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 4px',fontWeight:700}}>Closing Balance</p>
                  <p style={{fontSize:18,fontWeight:900,color:closingPos?'#059669':'#e11d48',margin:0,letterSpacing:'-0.02em'}}>
                    {formatCurrency(Math.abs(closing))}
                  </p>
                  <div style={{display:'flex',alignItems:'center',gap:4,marginTop:3}}>
                    {closingPos
                      ? <TrendingDown style={{width:10,height:10,color:'#e11d48'}}/>
                      : <TrendingUp   style={{width:10,height:10,color:'#059669'}}/>}
                    <p style={{fontSize:9,color:'#94a3b8',margin:0,fontWeight:600}}>
                      {closing >= 0 ? 'Dr — We Owe Them' : 'Cr — They Owe Us'}
                    </p>
                  </div>
                </div>
              </FloatCard>
            </div>

            {/* Transaction table — full width */}
            <SectionLabel text={`Transactions (${ledger.entries?.length || 0})`} />
            <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
              {!ledger.entries?.length ? (
                <div style={{padding:'36px 20px',textAlign:'center'}}>
                  <p style={{fontSize:13,color:'#94a3b8'}}>No transactions for this period</p>
                </div>
              ) : (
                <div style={{ overflowX:'auto' }}>
                  <table style={{ width:'100%', borderCollapse:'collapse', fontSize:12 }}>
                    <thead>
                      <tr style={{ background:'linear-gradient(90deg,rgba(79,70,229,0.07),rgba(79,70,229,0.03))' }}>
                        {['Date','Type','Ref No','','Site','Description','Debit (Bills)','Credit (Paid)','Balance'].map((h,i) => (
                          <th key={i} style={{
                            padding:'10px 12px', fontSize:9, fontWeight:800, color:'#4f46e5',
                            textTransform:'uppercase', letterSpacing:'0.12em',
                            textAlign: i >= 6 ? 'right' : 'left',
                            borderBottom:'2px solid rgba(79,70,229,0.1)',
                            whiteSpace:'nowrap', position:'sticky', top:0,
                            background:'rgba(238,242,255,0.98)',
                          }}>{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {/* Opening row */}
                      <tr style={{ background:'rgba(79,70,229,0.04)', borderBottom:'1px solid rgba(79,70,229,0.08)' }}>
                        <td colSpan={6} style={{padding:'9px 12px',fontSize:11,fontWeight:700,color:'#4f46e5'}}>
                          Opening Balance
                        </td>
                        <td style={{padding:'9px 12px',textAlign:'right',fontSize:11,fontWeight:700,color:'#e11d48'}}>
                          {summary.opening_balance > 0 ? formatCurrency(summary.opening_balance) : '—'}
                        </td>
                        <td style={{padding:'9px 12px',textAlign:'right',fontSize:11,fontWeight:700,color:'#059669'}}>
                          {summary.opening_balance < 0 ? formatCurrency(Math.abs(summary.opening_balance)) : '—'}
                        </td>
                        <td style={{padding:'9px 12px',textAlign:'right',fontSize:11,fontWeight:800,color:'#0f172a'}}>
                          {formatCurrency(Math.abs(summary.opening_balance))}
                        </td>
                      </tr>

                      {/* Entries */}
                      {ledger.entries.map((entry, idx) => {
                        const rowBg = idx % 2 === 0 ? '#fff' : 'rgba(79,70,229,0.015)';
                        return (
                          <React.Fragment key={idx}>
                            <tr
                              style={{ background:rowBg, borderBottom: entry.remarks ? 'none' : '1px solid rgba(79,70,229,0.05)', transition:'background 0.1s' }}
                              onMouseEnter={e => { e.currentTarget.style.background='rgba(79,70,229,0.04)'; const n=e.currentTarget.nextElementSibling; if(n&&n.tagName==='TR') n.style.background='rgba(79,70,229,0.04)'; }}
                              onMouseLeave={e => { e.currentTarget.style.background=rowBg; const n=e.currentTarget.nextElementSibling; if(n&&n.tagName==='TR') n.style.background=rowBg; }}
                            >
                              <td style={{padding:'9px 12px',whiteSpace:'nowrap',color:'#475569',fontSize:11}}>{formatDate(entry.date)}</td>
                              <td style={{padding:'9px 12px'}}><TypeBadge type={entry.type}/></td>
                              <td style={{padding:'9px 12px',fontWeight:700,color:'#0f172a',fontSize:11,whiteSpace:'nowrap'}}>{entry.ref_no}</td>
                              <td style={{padding:'6px 12px'}}><LedgerEntryHeart entry={entry}/></td>
                              <td style={{padding:'9px 12px',fontSize:10,color:'#64748b',whiteSpace:'nowrap'}}>{entry.site_name||'—'}</td>
                              <td style={{padding:'9px 12px',maxWidth:200}}>
                                <p style={{fontSize:11,color:'#1e293b',margin:0,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{entry.description}</p>
                              </td>
                              <td style={{padding:'9px 12px',textAlign:'right',fontWeight:700,color:'#e11d48',fontFamily:'monospace',fontSize:12}}>
                                {entry.debit>0 ? formatCurrency(entry.debit) : '—'}
                              </td>
                              <td style={{padding:'9px 12px',textAlign:'right',fontWeight:700,color:'#059669',fontFamily:'monospace',fontSize:12}}>
                                {entry.credit>0 ? formatCurrency(entry.credit) : '—'}
                              </td>
                              <td style={{padding:'9px 12px',textAlign:'right',fontWeight:800,color:'#0f172a',fontFamily:'monospace',fontSize:12}}>
                                {formatCurrency(Math.abs(entry.balance))}
                              </td>
                            </tr>
                            {/* Full-width remark sub-row */}
                            {entry.remarks && (
                              <tr style={{ background:rowBg, borderBottom:'1px solid rgba(79,70,229,0.05)' }}>
                                <td colSpan={9} style={{ padding:'0 12px 8px 12px' }}>
                                  <div style={{ display:'flex', alignItems:'flex-start', gap:5 }}>
                                    <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{flexShrink:0,marginTop:2}}><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                                    <span style={{ fontSize:10, color:'#64748b', lineHeight:1.5, wordBreak:'break-word' }}>{entry.remarks}</span>
                                  </div>
                                </td>
                              </tr>
                            )}
                          </React.Fragment>
                        );
                      })}

                      {/* Closing row */}
                      <tr style={{ background:'linear-gradient(135deg,#1e1b4b,#312e81)', borderTop:'2px solid rgba(255,255,255,0.1)' }}>
                        <td colSpan={6} style={{padding:'10px 12px',fontSize:11,fontWeight:900,color:'rgba(255,255,255,0.7)',letterSpacing:'0.05em'}}>
                          CLOSING BALANCE
                        </td>
                        <td style={{padding:'10px 12px',textAlign:'right',fontFamily:'monospace',fontWeight:900,fontSize:12,color:'#fca5a5'}}>
                          {formatCurrency(summary.total_debit)}
                        </td>
                        <td style={{padding:'10px 12px',textAlign:'right',fontFamily:'monospace',fontWeight:900,fontSize:12,color:'#6ee7b7'}}>
                          {formatCurrency(summary.total_credit)}
                        </td>
                        <td style={{padding:'10px 12px',textAlign:'right',fontWeight:900,fontSize:13}}>
                          <span style={{color:closingPos?'#fca5a5':'#6ee7b7'}}>
                            {formatCurrency(Math.abs(closing))}
                          </span>
                          <span style={{fontSize:8,color:'rgba(255,255,255,0.4)',display:'block',letterSpacing:'0.06em'}}>
                            {closing>=0 ? 'DR (WE OWE)' : 'CR (THEY OWE)'}
                          </span>
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              )}
            </FloatCard>
          </>
        )}
      </div>
    </div>
  );
};

export default LedgersPage;
