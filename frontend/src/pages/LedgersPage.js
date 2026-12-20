import React, { useState, useEffect, useCallback, useRef } from 'react';
import ReactDOM from 'react-dom';
import { useSite } from '../context/SiteContext';
import { ledgerAPI, formatDate, formatRate } from '../services/api';
import { formatLedgerMoney as formatCurrency } from '../components/ledger/ledgerFormat';
import { usePartyTypes } from '../hooks/useMasterTypes';
import { BookOpen, ArrowUpRight, ArrowDownRight, Loader2, FileSpreadsheet, FileText, Filter, CalendarDays, TrendingUp, TrendingDown, ChevronDown, ChevronUp, ChevronRight, RotateCcw, AlertCircle } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, SectionLabel, PALETTE } from '../components/Theme.jsx';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { ServerSelect } from '../components/ServerSelect';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FF_THEME_LEDGERS_V1 } from '../utils/featureFlags';
import { LedgerEntries, typeLabel } from '../components/ledger/LedgerEntries';
import { PrintSheet } from '../components/print/PrintSheet';
import { exportScreenExcel, money } from '../utils/screenExcel';
import { ScopedControl } from '../components/access/ScopedControl';
import { todayIST } from '../utils/istDate';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';
import { PartyJamaOverdue } from '../components/home/JamaOverdueCard';

// ── Theme ─────────────────────────────────────────────────────────────────
const T = FF_THEME_LEDGERS_V1 ? {
  pageBg: 'var(--sp-page-bg)', cardBg: 'var(--sp-card-bg)',
  primary: 'var(--sp-color-primary)', textPrimary: 'var(--sp-text-primary)', textMuted: 'var(--sp-text-muted)',
} : {
  pageBg: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)',
  cardBg: 'linear-gradient(145deg,#ffffff,#f8fafc)',
  primary: '#0d9488', textPrimary: '#0f172a', textMuted: '#94a3b8',
};

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

// ── Date presets ──────────────────────────────────────────────────────────
const today = () => todayIST();
const pad = n => String(n).padStart(2, '0');
const fmtDate = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

const DATE_PRESETS = [
  { key: 'this_fy',   label: 'This FY',      get: () => { const n=new Date(); const s=n.getMonth()>=3?new Date(n.getFullYear(),3,1):new Date(n.getFullYear()-1,3,1); return { from:fmtDate(s), to:today() }; } },
  { key: 'this_month',label: 'This Month',   get: () => { const n=new Date(); return { from:`${n.getFullYear()}-${pad(n.getMonth()+1)}-01`, to:today() }; } },
  { key: 'last_30d',  label: 'Last 30 Days', get: () => { const d=new Date(); d.setDate(d.getDate()-30); return { from:fmtDate(d), to:today() }; } },
  { key: 'last_2y',   label: 'Last 2 Years', get: () => { const d=new Date(); d.setFullYear(d.getFullYear()-2); return { from:fmtDate(d), to:today() }; } },
  { key: 'all',       label: 'All Time',     get: () => ({ from:'', to:'' }) },
  { key: 'custom',    label: 'Custom Range', get: () => null },
];

const balanceSide = value => Math.abs(Number(value) || 0) < 0.005 ? 'Settled' : value > 0 ? 'Dr — We Owe' : 'Cr — They Owe';

const POSITION_CARDS = [
  ['salary_payable', 'Salary payable', 'Entitlement − recovery − paid', 4], ['advance_outstanding', 'Advance outstanding', 'Staff owes · asset', 3],
  ['salary_entitled', 'Salary entitlement', 'This period', 6], ['salary_recovered_net', 'Recovered from salary', 'Advance recovery · noncash', 6],
  ['salary_paid_net', 'Salary paid', 'Net of reversals', 3],
  // Kharcha Pocket 5 lender block: Mool liya · Mool wapas · Mool baaki · Byaaj bana · Byaaj diya (= kharcha) · Byaaj baaki
  ['principal_received', 'Mool liya', 'Loan principal received · kharcha nahi', 6], ['principal_repaid_net', 'Mool wapas', 'Principal repaid · kharcha nahi', 3],
  ['principal_outstanding', 'Mool baaki', 'Loan principal owed', 4], ['interest_accrued', 'Byaaj bana', 'This period', 6],
  ['interest_paid_net', 'Byaaj diya (= kharcha)', 'Net of refunds/reversals', 3], ['interest_accrued_unpaid', 'Byaaj baaki', 'Bana, abhi diya nahi', 4],
  ['prepaid_interest', 'Prepaid interest', 'Interest paid ahead · asset', 3],
];

// ── TypeBadge ─────────────────────────────────────────────────────────────
const TypeBadge = ({ type }) => {
  const c = type==='bill' ? { bg:'rgba(225,29,72,0.1)', color:'#e11d48' } : { bg:'rgba(5,150,105,0.1)', color:'#059669' };
  return (
    <span style={{ fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:c.bg,color:c.color,display:'inline-flex',alignItems:'center',gap:3,whiteSpace:'nowrap' }}>
      {type==='bill' ? <ArrowUpRight style={{width:9,height:9}}/> : <ArrowDownRight style={{width:9,height:9}}/>}
      {type==='bill' ? 'Bill' : 'Payment'}
    </span>
  );
};

// ── SummaryCard ───────────────────────────────────────────────────────────
const SummaryCard = ({ label, value, sub, pal, testId }) => (
  <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
    <div style={{ padding:'12px 14px' }} data-testid={testId}>
      <p style={{fontSize:11,color:'#475569',textTransform:'uppercase',letterSpacing:0,margin:'0 0 3px',fontWeight:700}}>{label}</p>
      <p style={{fontSize:16,fontWeight:900,color:pal.accent,margin:0,letterSpacing:0}}>{formatCurrency(value)}</p>
      {sub && <p style={{fontSize:11,color:'#475569',margin:'2px 0 0',fontWeight:600}}>{sub}</p>}
    </div>
  </FloatCard>
);

// ── Portal DateDropdown (FIX-2: never hidden behind table) ────────────────
const DateDropdown = ({ preset, onSelect, customFrom, setCustomFrom, customTo, setCustomTo }) => {
  const [open, setOpen]     = useState(false);
  const [rect, setRect]     = useState(null);
  const btnRef              = useRef(null);
  const menuRef = useRef(null);
  const label = DATE_PRESETS.find(p => p.key === preset)?.label || 'Date';

  useEffect(() => {
    const h = e => { if (open && !btnRef.current?.contains(e.target) && !menuRef.current?.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, [open]);

  const handleOpen = () => {
    if (!open && btnRef.current) setRect(btnRef.current.getBoundingClientRect());
    setOpen(v => !v);
  };

  // Portal dropdown — rendered in document.body to escape any overflow container
  const dropdown = open && rect && ReactDOM.createPortal(
    <div ref={menuRef} data-testid="ledger-date-menu" style={{ position:'fixed', top: rect.bottom + 6, left: Math.max(12, Math.min(rect.left, window.innerWidth - 236)), zIndex:99999, width:224, maxWidth:'calc(100vw - 24px)', maxHeight:`calc(100dvh - ${rect.bottom + 18}px)`, overflowY:'auto',
      background:'#fff', borderRadius:12, boxShadow:'0 8px 32px rgba(0,0,0,0.15)',
      border:'1px solid #e2e8f0', padding:6, minWidth:180 }}>
      {DATE_PRESETS.map(p => (
        <ScopedControl policy={{ action: 'local' }} key={p.key} data-testid={`ledger-date-preset-${p.key}`}
          onClick={() => { onSelect(p.key); if (p.key !== 'custom') setOpen(false); }}
          style={{ display:'block',width:'100%',textAlign:'left',padding:'9px 12px',borderRadius:8,border:'none',cursor:'pointer',
            fontSize:12, fontWeight: preset===p.key ? 800 : 500,
            color: preset===p.key ? '#0d9488' : '#475569',
            background: preset===p.key ? 'rgba(13,148,136,0.08)' : 'transparent' }}>
          {p.label}
        </ScopedControl>
      ))}
      {preset === 'custom' && (
        <div style={{ padding:'8px 6px 4px', borderTop:'1px solid #f1f5f9', display:'flex', flexDirection:'column', gap:6 }}>
          <div>
            <p style={{fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 3px',textTransform:'uppercase'}}>From</p>
            <input type="date" value={customFrom} onChange={e => setCustomFrom(e.target.value)} data-testid="ledger-date-from"
              style={{width:'100%',height:32,padding:'0 8px',fontSize:11,border:'1.5px solid rgba(13,148,136,0.3)',borderRadius:7,outline:'none',color:'#334155',boxSizing:'border-box'}} />
          </div>
          <div>
            <p style={{fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 3px',textTransform:'uppercase'}}>To</p>
            <input type="date" value={customTo} onChange={e => setCustomTo(e.target.value)} data-testid="ledger-date-to"
              style={{width:'100%',height:32,padding:'0 8px',fontSize:11,border:'1.5px solid rgba(13,148,136,0.3)',borderRadius:7,outline:'none',color:'#334155',boxSizing:'border-box'}} />
          </div>
        </div>
      )}
    </div>,
    document.body
  );

  return (
    <div ref={btnRef} style={{ position:'relative', flexShrink:0 }}>
      <button onClick={handleOpen} data-testid="ledger-date-btn"
        style={{ display:'flex',alignItems:'center',gap:6,height:36,padding:'0 12px',fontSize:11,fontWeight:700,
          color:'#0d9488',borderRadius:8,cursor:'pointer',whiteSpace:'nowrap',
          background:'rgba(13,148,136,0.06)',border:'1.5px solid rgba(13,148,136,0.25)' }}>
        <CalendarDays style={{width:13,height:13}}/>
        {label}
        {open ? <ChevronUp style={{width:11,height:11}}/> : <ChevronDown style={{width:11,height:11}}/>}
      </button>
      {dropdown}
    </div>
  );
};

// ── Inline Detail Card (FIX-6) ────────────────────────────────────────────
const InlineDetailCard = ({ entry, onClose }) => {
  const [detail,  setDetail]  = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState(null);

  const moduleMap = { bill:'bills', payment:'payments', challan:'challans' };

  useEffect(() => {
    if (!entry.entity_id || !entry.entity_type) { setLoading(false); return; }
    setLoading(true); setError(null);
    const mod = moduleMap[entry.entity_type];
    if (!mod) { setLoading(false); return; }
    api.get(`/api/${mod}/${entry.entity_id}`)
      .then(r => setDetail(r.data?.[entry.entity_type] || r.data))
      .catch(e => setError(e?.response?.data?.detail || 'Failed to load details'))
      .finally(() => setLoading(false));
  }, [entry.entity_id, entry.entity_type]);

  const bgCard = 'rgba(79,70,229,0.03)';

  return (
    <tr data-testid={`detail-card-${entry.ref_no}`}>
      <td colSpan={8} style={{ padding:0, borderBottom:'2px solid rgba(79,70,229,0.12)' }}>
        <div style={{ background: bgCard, padding:'12px 16px', borderTop:'1px solid rgba(79,70,229,0.08)' }}>
          {loading && (
            <div style={{ display:'flex',alignItems:'center',gap:8,padding:'16px 0' }}>
              <Loader2 style={{width:16,height:16,color:'#4f46e5',animation:'spin 1s linear infinite'}}/>
              <span style={{fontSize:12,color:'#94a3b8'}}>Loading details…</span>
            </div>
          )}
          {error && (
            <div style={{ display:'flex',alignItems:'center',gap:8,padding:'12px 0',color:'#e11d48' }}>
              <AlertCircle style={{width:14,height:14}}/>
              <span style={{fontSize:12}}>{error}</span>
            </div>
          )}
          {!loading && !error && !detail && (
            <p style={{fontSize:12,color:'#94a3b8',padding:'8px 0'}}>No detail available — entity_id not linked.</p>
          )}
          {detail && (
            <div>
              {/* Header row */}
              <div style={{ display:'flex',alignItems:'center',gap:12,marginBottom:10,flexWrap:'wrap' }}>
                <span style={{fontSize:13,fontWeight:900,color:'#1e293b'}}>{detail.bill_no||detail.payment_no||detail.challan_no||entry.ref_no}</span>
                {(detail.company_challan_no || detail.company_challan_nos) && <span data-testid="ledger-detail-company-challan" style={{fontSize:10,fontWeight:700,color:'#475569'}}>Company Challan No: {detail.company_challan_no || detail.company_challan_nos}{detail.system_challan_nos ? ` · System Challan No: ${detail.system_challan_nos}` : ''}{(detail.vehicle_no || detail.vehicle_nos) ? ` · Vehicle No: ${detail.vehicle_no || detail.vehicle_nos}` : ''}</span>}
                {detail.bill_type && <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'rgba(225,29,72,0.1)',color:'#e11d48',textTransform:'capitalize'}}>{detail.bill_type.replace(/_/g,' ')}</span>}
                {detail.checked_status && <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:detail.checked_status==='checked'?'rgba(5,150,105,0.1)':'rgba(245,158,11,0.1)',color:detail.checked_status==='checked'?'#059669':'#d97706'}}>{detail.checked_status}</span>}
                {detail.is_cash!==undefined && <span style={{fontSize:9,fontWeight:700,padding:'2px 8px',borderRadius:20,background:'rgba(79,70,229,0.08)',color:'#4f46e5'}}>{detail.is_cash?'Cash':'Bank'}</span>}
              </div>
              {/* Line items */}
              {(detail.line_items||[]).length > 0 && (
                <div style={{ overflowX:'auto',marginBottom:8 }}>
                  <table style={{ width:'100%',borderCollapse:'collapse',fontSize:11 }}>
                    <thead>
                      <tr style={{ background:'rgba(79,70,229,0.06)' }}>
                        {['Item','Unit','Qty','Rate','Amount'].map((h,i)=>(
                          <th key={i} style={{padding:'6px 10px',fontSize:8,fontWeight:800,color:'#4f46e5',textTransform:'uppercase',letterSpacing:'0.1em',textAlign:i>=2?'right':'left',whiteSpace:'nowrap'}}>{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {detail.line_items.map((item,i)=>(
                        <tr key={i} style={{borderBottom:'1px solid rgba(79,70,229,0.06)'}}>
                          <td style={{padding:'6px 10px',fontWeight:600,color:'#1e293b'}}>{item.item_name}</td>
                          <td style={{padding:'6px 10px',color:'#64748b'}}>{item.unit||'-'}</td>
                          <td style={{padding:'6px 10px',textAlign:'right',color:'#1e293b'}}>{item.quantity}</td>
                          <td style={{padding:'6px 10px',textAlign:'right',color:'#1e293b'}}>{formatRate(item.rate)}</td>
                          <td style={{padding:'6px 10px',textAlign:'right',fontWeight:700,color:'#1e293b'}}>{formatCurrency(item.amount)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {/* Totals row */}
              <div style={{ display:'flex',justifyContent:'flex-end',gap:16,paddingTop:6,borderTop:'1px solid rgba(79,70,229,0.08)',flexWrap:'wrap' }}>
                {detail.total_amount>0 && <span style={{fontSize:11,color:'#64748b'}}>Subtotal: <b>{formatCurrency(detail.total_amount)}</b></span>}
                {detail.gst_amount>0   && <span style={{fontSize:11,color:'#64748b'}}>GST: <b>{formatCurrency(detail.gst_amount)}</b></span>}
                <span style={{fontSize:13,fontWeight:900,color:'#4f46e5'}}>Total: {formatCurrency(detail.grand_total||detail.amount||detail.total_amount)}</span>
              </div>
              {/* Remarks */}
              {detail.remarks && <p style={{fontSize:10,color:'#64748b',marginTop:6,fontStyle:'italic'}}>Note: {detail.remarks}</p>}
            </div>
          )}
        </div>
      </td>
    </tr>
  );
};

// ═══════════════════════════════════════════════════════════════════════════
const LedgersPage = () => {
  const { sites } = useSite();
  // FIX CM-C002: Dynamic party types from API
  const { partyTypes: dynPT } = usePartyTypes();
  const PARTY_TYPES = [{ value: '', label: 'All Types' }, ...dynPT.map(pt => ({ value: pt.code, label: pt.label }))];

  // ── Filter state ──────────────────────────────────────────────────────
  const [partyType,       setPartyType]       = useState('');
  const [selectedPartyId, setSelectedPartyId] = useState('');
  const [selectedSiteIds, setSelectedSiteIds] = useState([]);
  const [preset,          setPreset]          = useState('this_fy');
  const [dateRange,       setDateRange]       = useState(() => DATE_PRESETS[0].get());
  const [customFrom,      setCustomFrom]      = useState('');
  const [customTo,        setCustomTo]        = useState('');
  const [advancedOpen,    setAdvancedOpen]    = useState(false);

  // ── Ledger state ──────────────────────────────────────────────────────
  const [ledger,       setLedger]       = useState(null);
  const [appliedFilters, setAppliedFilters] = useState(null);
  const requestSequence = useRef(0);
  const [loading,      setLoading]      = useState(false);
  const [loadError,    setLoadError]    = useState(null);
  const [exporting,    setExporting]    = useState(false);
  const [expandedRow,  setExpandedRow]  = useState(null); // ref_no of expanded detail card
  const [printRows,    setPrintRows]    = useState(null); // every entry of the applied filter, while the print page is open

  // ── Clear party when party type changes ───────────────────────────────
  useEffect(() => {
    ++requestSequence.current;
    setAppliedFilters(null);
    setSelectedPartyId('');
    setLedger(null);
    setLoadError(null);
    setExpandedRow(null);
  }, [partyType]);

  // ── Date helpers ──────────────────────────────────────────────────────
  const selectPreset = (key) => {
    setPreset(key);
    const p = DATE_PRESETS.find(d => d.key === key);
    if (key !== 'custom' && p) setDateRange(p.get());
  };
  const effectiveDateRange = preset === 'custom' ? { from: customFrom, to: customTo } : dateRange;

  // ── Stale-closure-free refs ───────────────────────────────────────────
  const dateRangeRef = useRef(effectiveDateRange);
  const siteIdsRef   = useRef(selectedSiteIds);
  const [newest, toggleNewest] = useRecentFirst('ledgers');
  const newestRef    = useRef(newest);
  useEffect(() => { dateRangeRef.current = effectiveDateRange; });
  useEffect(() => { siteIdsRef.current   = selectedSiteIds; });

  // ── Load ledger — includes include_links=true for entity_id ──────────
  const loadLedger = useCallback(async (partyId, page = 1, frozenParams = null) => {
    if (!partyId) return;
    const sequence = ++requestSequence.current;
    setLoading(true);
    setLoadError(null);
    setLedger(null);
    setSelectedPartyId(partyId);
    setExpandedRow(null);
    setPrintRows(null);
    try {
      const dr   = dateRangeRef.current;
      const sids = siteIdsRef.current;
      const params = frozenParams ? { ...frozenParams } : { include_links: true, paid_from: true };
      if (!frozenParams) {
        if (dr?.from) params.from_date = dr.from;
        if (dr?.to) params.to_date = dr.to;
        if (sids?.length) params.site_ids = sids.join(',');
      }
      params.page = page;
      // Nayi pehle: the server turns the whole period over (page 1 = newest); balances stay; export / print keep the old order.
      const r = await ledgerAPI.getPartyLedger(partyId, newestRef.current ? { ...params, newest_first: true } : params);
      if (sequence !== requestSequence.current) return;
      setLedger(r.data);
      setAppliedFilters({ partyId, params });
    } catch (e) {
      if (sequence !== requestSequence.current) return;
      const msg = e?.response?.data?.detail || 'Failed to load ledger';
      setLoadError(msg);
      toast.error(msg);
      setAppliedFilters(null);
    } finally { if (sequence === requestSequence.current) setLoading(false); }
  }, []);

  const refresh = () => { if (selectedPartyId) loadLedger(selectedPartyId); };
  const turnOrder = () => {
    newestRef.current = !newest;
    toggleNewest();
    if (appliedFilters) loadLedger(appliedFilters.partyId, 1, appliedFilters.params);
  };

  // Opened from the Dues & Advance Book (?party=&name=&site=&from=&to=): that party's ledger for that site and those dates.
  const [linkedName] = useState(() => new URLSearchParams(window.location.search).get('name') || '');
  useEffect(() => {
    const query = new URLSearchParams(window.location.search), party = query.get('party');
    if (!party) return;
    const site = query.get('site'), from = query.get('from') || '', to = query.get('to') || '';
    if (site) setSelectedSiteIds(site.split(','));   // one site, or Home's several (comma list)
    setPreset('custom'); setCustomFrom(from); setCustomTo(to);
    loadLedger(party, 1, { include_links: true, paid_from: true, ...(from ? { from_date: from } : {}), ...(to ? { to_date: to } : {}), ...(site ? { site_ids: site } : {}) });
  }, [loadLedger]);

  const resetFilters = () => {
    ++requestSequence.current;
    setAppliedFilters(null);
    setLoading(false);
    setSelectedPartyId('');
    setSelectedSiteIds([]);
    setPartyType('');
    setPreset('this_fy');
    setDateRange(DATE_PRESETS[0].get());
    setCustomFrom('');
    setCustomTo('');
    setLedger(null);
    setLoadError(null);
    setExpandedRow(null);
  };

  // ── Export: the screen's own cards and rows. PDF = print page, Excel = same order. ──
  const exportRows = async () => {
    const total = ledger.total_entries ?? ledger.entries?.length ?? 0;
    if (!newestRef.current && total <= (ledger.entries?.length || 0)) return ledger.entries || [];
    const rows = [];
    for (let page = 1; rows.length < total; page += 1) {
      const r = await ledgerAPI.getPartyLedger(appliedFilters.partyId, { ...appliedFilters.params, page, page_size: 10000 });
      rows.push(...(r.data.entries || []));
      if (!r.data.has_more) break;
    }
    return rows;
  };

  const ledgerExcel = rows => {
    const { from_date, to_date, site_ids } = appliedFilters.params;
    const siteNames = site_ids ? site_ids.split(',').map(id => (sites || []).find(site => site.id === id)?.name || id).join(', ') : 'All sites';
    const cards = [['Opening Balance', summary.opening_balance, balanceSide(summary.opening_balance)], ['Debits (Dr)', summary.total_debit, 'Liability increases / contras'],
      ['Credits (Cr)', summary.total_credit, 'Payments / noncash reductions'],
      ...[['cash_paid_net', 'Net cash paid', 'Payments minus refunds'], ['held_retention', 'Held retention', 'Not a second expense'], ['withholding_due', 'Tax payable', 'Separate from supplier cash'],
        ...POSITION_CARDS].filter(([key]) => summary[key] != null).map(([key, label, sub]) => [label, summary[key], sub]),
      ['Closing Balance', Math.abs(closing), balanceSide(closing)]];
    return exportScreenExcel(`Ledger_${ledger.party.name}`, [{ name: 'Ledger', rows: [
      ['Ledger', ledger.party.name], ['Party type', String(ledger.party.party_type || '').replace(/_/g, ' ')],
      ['Period', `${from_date || 'All dates'} to ${to_date || 'All dates'}`], ['Sites', siteNames],
      [settleStat === 'DUE' ? 'Amount Due' : settleStat === 'ADVANCE' ? 'Advance Paid' : 'Status', money(settleStat === 'DUE' ? dueAmount : settleStat === 'ADVANCE' ? advAmount : 0),
        settleStat === 'DUE' ? 'We owe them' : settleStat === 'ADVANCE' ? 'They owe us' : 'Net balance zero'], [],
      ['Account Summary'], ['Card', 'Amount', 'Note'], ...cards.map(([label, value, note]) => [label, money(value), note]), [],
      [`Transactions (${rows.length})`], ['Date', 'Reference', 'Type', 'Site', 'Source / event', 'Debit', 'Credit', 'Balance', 'Dr / Cr', 'Remarks', 'Kis bank se'],
      ...rows.map(entry => [formatDate(entry.date), entry.ref_no || '', typeLabel(entry.type) || '', entry.site_name || '',
        `${entry.description || ''}${entry.effect_amount != null ? ` · ${formatCurrency(entry.effect_amount)}` : ''}`,
        entry.debit ? money(entry.debit) : '', entry.credit ? money(entry.credit) : '', money(Math.abs(entry.balance || 0)),
        entry.balance > 0 ? 'Dr' : entry.balance < 0 ? 'Cr' : '', entry.remarks || '', entry.paid_from || '']),
    ] }]);
  };

  const handleExport = async (fmt) => {
    if (!ledger || !appliedFilters || loading || exporting) return;
    setExporting(true);
    try {
      const rows = await exportRows();
      if (fmt === 'excel') { await ledgerExcel(rows); toast.success('Excel download ho gayi'); }
      else setPrintRows(rows);
    } catch { toast.error('Export nahi bana. Dobara dabaiye.'); }
    finally { setExporting(false); }
  };

  const summary      = ledger?.summary || {};
  const closing      = summary.closing_balance || 0;
  const closingPos   = closing >= 0;
  const dueAmount    = summary.due_amount    ?? Math.max(closing, 0);
  const advAmount    = summary.advance_amount ?? Math.max(-closing, 0);
  const settleStat   = summary.settlement_status ?? (closing > 0 ? 'DUE' : closing < 0 ? 'ADVANCE' : 'SETTLED');

  // ── Ref row toggle (FIX-6) ────────────────────────────────────────────
  const toggleRow = (refNo) => setExpandedRow(prev => prev === refNo ? null : refNo);

  // ── Shared button styles ──────────────────────────────────────────────
  const btnStyle = (color='#0d9488', bg='rgba(13,148,136,0.07)') => ({
    display:'flex', alignItems:'center', gap:5, height:36, padding:'0 14px',
    fontSize:11, fontWeight:700, color, borderRadius:8, cursor:'pointer',
    background:bg, border:`1.5px solid ${color}33`, whiteSpace:'nowrap', flexShrink:0,
  });

  // ── Settlement badge ──────────────────────────────────────────────────
  const SettleBadge = () => {
    if (!ledger) return null;
    const cfg = settleStat === 'DUE'     ? { label:`Due: ${formatCurrency(dueAmount)}`,     bg:'rgba(225,29,72,0.1)',   color:'#e11d48' }
              : settleStat === 'ADVANCE' ? { label:`Advance: ${formatCurrency(advAmount)}`, bg:'rgba(5,150,105,0.1)',   color:'#059669' }
              :                           { label:`Settled ${formatCurrency(0)}`,             bg:'rgba(79,70,229,0.08)', color:'#4f46e5' };
    return (
      <span style={{ fontSize:11,fontWeight:800,padding:'4px 12px',borderRadius:20,
        background:cfg.bg, color:cfg.color, display:'inline-flex', alignItems:'center', gap:4 }}
        data-testid="ledger-settlement-badge">
        {settleStat==='DUE' ? <TrendingUp style={{width:12,height:12}}/> : settleStat==='ADVANCE' ? <TrendingDown style={{width:12,height:12}}/> : null}
        {cfg.label}
      </span>
    );
  };

  // ── Table sticky column style ─────────────────────────────────────────
  const stickyRight = (bg='#fff', extra={}) => ({
    position:'sticky', right:0, zIndex:3, background:bg,
    borderLeft:'2px solid rgba(79,70,229,0.12)',
    boxShadow:'-3px 0 8px rgba(79,70,229,0.06)',
    ...extra,
  });

  // The same blocks are drawn on the screen and on the print page, so the PDF can never show a different card or number.
  const headerCard = (
        <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
          <div style={{ padding:'13px 18px', display:'flex', alignItems:'center', justifyContent:'space-between', flexWrap:'wrap', gap:10 }}>
            <div style={{ display:'flex', alignItems:'center', gap:12 }}>
              <div style={{ width:38,height:38,borderRadius:10,background:'linear-gradient(135deg,#4f46e5,#7c3aed)',
                display:'flex',alignItems:'center',justifyContent:'center',boxShadow:'0 4px 12px rgba(79,70,229,0.3)',flexShrink:0 }}>
                <BookOpen style={{ width:18, height:18, color:'#fff' }} />
              </div>
              <div>
                <div style={{ display:'flex', alignItems:'center', gap:10, flexWrap:'wrap' }}>
                  <h1 style={{ fontSize:17,fontWeight:900,color:T.textPrimary,margin:0,letterSpacing:'-0.02em' }} data-testid="ledgers-title">
                    Ledgers
                  </h1>
                  <SettleBadge />
                  {ledger && <span style={{fontSize:9,color:'#94a3b8',fontWeight:600}}>· {ledger.entries?.length||0} transactions</span>}
                </div>
                <p style={{ fontSize:9,color:T.textMuted,margin:'2px 0 0' }}>Party-wise · Bills, payments & running balance</p>
              </div>
            </div>
            {ledger && (
              <div style={{ display:'flex', gap:7, flexShrink:0 }}>
                <button onClick={() => handleExport('excel')} disabled={exporting} data-testid="export-excel-btn"
                  style={{ ...btnStyle('#059669','rgba(5,150,105,0.07)'), opacity:exporting?0.6:1 }}>
                  <FileSpreadsheet style={{width:13,height:13}}/>Excel
                </button>
                <button onClick={() => handleExport('pdf')} disabled={exporting} data-testid="export-pdf-btn"
                  style={{ ...btnStyle('#7c3aed','rgba(124,58,237,0.07)'), opacity:exporting?0.6:1 }}>
                  <FileText style={{width:13,height:13}}/>PDF
                </button>
              </div>
            )}
          </div>
        </FloatCard>
  );
  const ledgerTop = ledger && (
          <>
            {/* Party header with Due/Advance (FIX-3) */}
            <FloatCard bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" accent="#059669" shadow="5,150,105">
              <div style={{ padding:'13px 18px', display:'flex', alignItems:'center', justifyContent:'space-between', flexWrap:'wrap', gap:10 }}>
                <div style={{ display:'flex', alignItems:'center', gap:12 }}>
                  <div style={{ width:36,height:36,borderRadius:10,background:'linear-gradient(135deg,#059669,#047857)',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
                    <BookOpen style={{ width:16, height:16, color:'#fff' }} />
                  </div>
                  <div>
                    <h2 style={{fontSize:16,fontWeight:900,color:'#0f172a',margin:0}} data-testid="ledger-party-name">{ledger.party.name}</h2>
                    <div style={{display:'flex',alignItems:'center',gap:8,marginTop:3,flexWrap:'wrap'}}>
                      <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'rgba(5,150,105,0.12)',color:'#059669',textTransform:'capitalize'}}>
                        {ledger.party.party_type.replace(/_/g,' ')}
                      </span>
                      {selectedSiteIds.length > 0 && <span style={{fontSize:9,color:'#64748b',fontWeight:600}}>· {selectedSiteIds.length} site(s)</span>}
                    </div>
                  </div>
                </div>
                {/* FIX-3: Due/Advance badge in party header */}
                <div style={{ textAlign:'right' }}>
                  <p style={{fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 2px',textTransform:'uppercase'}}>
                    {settleStat === 'DUE' ? 'Amount Due' : settleStat === 'ADVANCE' ? 'Advance Paid' : 'Status'}
                  </p>
                  <p style={{fontSize:20,fontWeight:900,margin:0,letterSpacing:'-0.03em',
                    color: settleStat==='DUE' ? '#e11d48' : settleStat==='ADVANCE' ? '#059669' : '#4f46e5' }}
                    data-testid="ledger-due-advance-amount">
                    {settleStat==='DUE' ? formatCurrency(dueAmount) : settleStat==='ADVANCE' ? formatCurrency(advAmount) : formatCurrency(0)}
                  </p>
                  <p style={{fontSize:9,fontWeight:700,color: settleStat==='DUE'?'#e11d48':settleStat==='ADVANCE'?'#059669':'#4f46e5',margin:'1px 0 0'}}>
                    {settleStat==='DUE' ? '▲ We owe them' : settleStat==='ADVANCE' ? '▼ They owe us' : 'Net balance zero'}
                  </p>
                </div>
              </div>
            </FloatCard>

            {/* KPI cards */}
            <SectionLabel text="Account Summary" />
            {ledger.party?.party_type === 'lender' && <p data-testid="ledger-lender-kharcha-note" className="text-xs font-semibold text-rose-800 mb-2">
              Lender: mool lena ya lautana kabhi kharcha nahi. Kharcha sirf "Byaaj diya".</p>}
            <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(140px,1fr))', gap:10 }}>
              <SummaryCard testId="ledger-opening-balance" label="Opening Balance" value={summary.opening_balance}
                sub={balanceSide(summary.opening_balance)} pal={PALETTE[6]} />
              <SummaryCard testId="ledger-total-debit" label="Debits (Dr)" value={summary.total_debit} sub="Liability increases / contras" pal={PALETTE[4]} />
              <SummaryCard testId="ledger-total-credit" label="Credits (Cr)" value={summary.total_credit} sub="Payments / noncash reductions" pal={PALETTE[3]} />
              {summary.cash_paid_net != null && <SummaryCard testId="ledger-cash-paid" label="Net cash paid" value={summary.cash_paid_net} sub="Payments minus refunds" pal={PALETTE[3]} />}
              {summary.held_retention != null && <SummaryCard testId="ledger-retention" label="Held retention" value={summary.held_retention} sub="Not a second expense" pal={PALETTE[4]} />}
              {summary.withholding_due != null && <SummaryCard testId="ledger-withholding" label="Tax payable" value={summary.withholding_due} sub="Separate from supplier cash" pal={PALETTE[4]} />}
              {POSITION_CARDS.filter(([key]) => summary[key] != null).map(([key, label, sub, tone]) =>
                <SummaryCard key={key} testId={`ledger-${key.replace(/_/g, '-')}`} label={label} value={summary[key]} sub={sub} pal={PALETTE[tone]} />)}
              <FloatCard bg={closingPos?'linear-gradient(145deg,#fff1f2,#ffe4e6)':'linear-gradient(145deg,#f0fdf4,#dcfce7)'}
                accent={closingPos?'#e11d48':'#059669'} shadow={closingPos?'225,29,72':'5,150,105'}>
                <div style={{padding:'12px 14px'}} data-testid="closing-balance">
                  <p style={{fontSize:10,color:'#64748b',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 3px',fontWeight:700}}>Closing Balance</p>
                  <p style={{fontSize:16,fontWeight:900,color:closingPos?'#e11d48':'#059669',margin:0,letterSpacing:'-0.02em'}}>{formatCurrency(Math.abs(closing))}</p>
                  <p style={{fontSize:10,color:'#64748b',margin:'2px 0 0',fontWeight:600}} data-testid="closing-balance-side">{balanceSide(closing)}</p>
                </div>
              </FloatCard>
            </div>

            {/* Transaction table (FIX-4: no Description; FIX-5: sticky Balance) */}
            {ledger.basis && <p data-testid="ledger-basis" className="text-xs text-slate-500">{ledger.basis}</p>}
            <p data-testid="ledger-applied-period" className="text-xs text-slate-600">Displayed: {appliedFilters?.params.from_date || 'All dates'} → {appliedFilters?.params.to_date || 'All dates'} · {appliedFilters?.params.site_ids ? `${appliedFilters.params.site_ids.split(',').length} selected site(s)` : 'All accessible sites'}</p>
            {ledger.reconciliation && <p data-testid="ledger-balance-proof" className="text-sm text-teal-800">{formatCurrency(summary.opening_balance)} + {formatCurrency(summary.total_debit)} − {formatCurrency(summary.total_credit)} = {formatCurrency(summary.closing_balance)} · {ledger.reconciliation.status}</p>}
            {summary.interest_accrued_to && <p data-testid="ledger-interest-as-of" className="text-xs text-slate-600">Interest accrued to {formatDate(summary.interest_accrued_to)}</p>}
            {(summary.loan_positions || []).map(loan => <p key={loan.loan_id} data-testid={`ledger-loan-check-${loan.loan_id}`} className="text-xs text-slate-600 break-words">
              {loan.loan_no}: principal {formatCurrency(loan.principal_outstanding)} + interest {formatCurrency(loan.interest_accrued_unpaid)} − prepaid {formatCurrency(loan.prepaid_interest)} = {formatCurrency(loan.engine_balance)} · ledger {formatCurrency(loan.ledger_balance)}{loan.difference ? ` · difference ${formatCurrency(loan.difference)}` : ' · matched'}
            </p>)}
            {(ledger.missing_history || []).map((warning, index) => <p key={index} role="alert" data-testid={`ledger-history-warning-${index}`} className="text-sm text-amber-800">{warning.reason}</p>)}
          </>
  );

  // ════════════════════════════════════════════════════════════════════════
  return (
    <div className="min-w-0 min-h-screen" data-testid="ledgers-page"
      style={{ background: T.pageBg }}>
      <div className="max-w-7xl mx-auto px-4 py-4 space-y-3">

        {/* ══ HEADER ════════════════════════════════════════════════════ */}
        {headerCard}

        {/* ══ FILTER BAR ════════════════════════════════════════════════ */}
        <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
          <div style={{ padding:'12px 16px' }}>
            {/* Row 1 — main filters */}
            <div style={{ display:'flex', alignItems:'center', gap:8, flexWrap:'wrap' }}>
              {/* Party typeahead */}
              <div style={{ flex:'1 1 200px', minWidth:180 }}>
                <ServerSelect
                  key={partyType}
                  endpoint="/api/masters/smart/parties"
                  params={{ party_type: partyType || undefined, limit: 100 }}
                  responseKey="parties"
                  value={selectedPartyId}
                  onValueChange={(id) => { setSelectedPartyId(id); if (id) loadLedger(id); }}
                  placeholder="Search party…"
                  initialLabel={linkedName}
                  testId="ledger-party-select"
                />
              </div>
              {/* Sites */}
              <div style={{ flex:'0 0 155px' }}>
                <MultiSelectDropdown
                  options={(sites||[]).map(s => ({ value:s.id, label:s.name }))}
                  selected={selectedSiteIds}
                  onChange={setSelectedSiteIds}
                  placeholder="All Sites"
                  allLabel="All Sites"
                  data-testid="ledger-sites"
                />
              </div>
              {/* Date dropdown (portal-based) */}
              <DateDropdown
                preset={preset}
                onSelect={selectPreset}
                customFrom={customFrom}
                setCustomFrom={setCustomFrom}
                customTo={customTo}
                setCustomTo={setCustomTo}
              />
              {/* Apply */}
              <button onClick={refresh} disabled={!selectedPartyId} data-testid="ledger-apply-btn"
                style={{ ...btnStyle('#fff','#0d9488'), border:'none', opacity:selectedPartyId?1:0.45 }}>
                <Filter style={{width:12,height:12}}/>Apply
              </button>
              {/* Reset */}
              <button onClick={resetFilters} data-testid="ledger-reset-btn" style={btnStyle('#64748b','rgba(100,116,139,0.07)')}>
                <RotateCcw style={{width:11,height:11}}/>Reset
              </button>
              {/* Advanced */}
              <button onClick={() => setAdvancedOpen(v => !v)} data-testid="ledger-advanced-toggle"
                style={{ ...btnStyle('#7c3aed','rgba(124,58,237,0.07)'), background:advancedOpen?'rgba(124,58,237,0.12)':'rgba(124,58,237,0.07)' }}>
                Advanced {advancedOpen ? <ChevronUp style={{width:11,height:11}}/> : <ChevronDown style={{width:11,height:11}}/>}
              </button>
            </div>

            {/* Row 2 — Advanced drawer (FIX-1: Party Type) */}
            {advancedOpen && (
              <div style={{ marginTop:10, paddingTop:10, borderTop:'1px solid rgba(79,70,229,0.1)',
                display:'flex', gap:10, flexWrap:'wrap', alignItems:'flex-end' }}>
                <span style={{fontSize:9,fontWeight:800,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.1em',alignSelf:'center'}}>Advanced:</span>
                <div>
                  <p style={{fontSize:9,fontWeight:700,color:'#94a3b8',margin:'0 0 3px',textTransform:'uppercase'}}>Party Type</p>
                  <select value={partyType} onChange={e => setPartyType(e.target.value)}
                    data-testid="ledger-party-type"
                    style={{height:36,paddingLeft:10,paddingRight:10,fontSize:12,border:'1.5px solid #e2e8f0',borderRadius:8,background:'#fff',color:'#334155',outline:'none',cursor:'pointer'}}>
                    {PARTY_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
                  </select>
                </div>
              </div>
            )}

            {/* Active date range chip */}
            {(effectiveDateRange.from || effectiveDateRange.to) && (
              <div style={{ marginTop:8, display:'flex', alignItems:'center', gap:6 }}>
                <span style={{ fontSize:9,fontWeight:700,color:'#0d9488',padding:'2px 10px',borderRadius:20,background:'rgba(13,148,136,0.08)' }}>
                  {effectiveDateRange.from||'—'} → {effectiveDateRange.to||'Today'}
                </span>
              </div>
            )}
          </div>
        </FloatCard>

        {/* ══ STATES ════════════════════════════════════════════════════ */}
        {!ledger && !loading && !loadError && (
          <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
            <div style={{ padding:'48px 20px', textAlign:'center' }}>
              <div style={{ width:56,height:56,borderRadius:16,background:'linear-gradient(135deg,#7c3aed,#6d28d9)',display:'flex',alignItems:'center',justifyContent:'center',margin:'0 auto 14px',boxShadow:'0 6px 20px rgba(124,58,237,0.3)' }}>
                <BookOpen style={{ width:24, height:24, color:'#fff' }} />
              </div>
              <h2 style={{fontSize:15,fontWeight:900,color:'#0f172a',margin:'0 0 6px'}}>Select a Party</h2>
              <p style={{fontSize:12,color:'#94a3b8',margin:0}}>Search and select a party above to view their ledger</p>
            </div>
          </FloatCard>
        )}

        {loading && (
          <FloatCard bg={T.cardBg} accent="#0d9488" shadow="13,148,136">
            <div style={{padding:'48px 20px',display:'flex',flexDirection:'column',alignItems:'center',gap:12}}>
              <Loader2 style={{width:30,height:30,color:'#0d9488',animation:'spin 1s linear infinite'}}/>
              <p style={{fontSize:12,color:'#94a3b8',margin:0}}>Loading ledger…</p>
            </div>
          </FloatCard>
        )}

        {loadError && !loading && (
          <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
            <div style={{padding:'36px 20px',textAlign:'center'}}>
              <p style={{fontSize:13,fontWeight:700,color:'#e11d48',margin:'0 0 6px'}}>Failed to load</p>
              <p style={{fontSize:11,color:'#64748b',margin:'0 0 16px'}}>{loadError}</p>
              <button onClick={refresh} style={{padding:'8px 20px',borderRadius:8,background:'#e11d48',color:'#fff',border:'none',cursor:'pointer',fontSize:12,fontWeight:700}}>Retry</button>
            </div>
          </FloatCard>
        )}

        {/* ══ LEDGER CONTENT ════════════════════════════════════════════ */}
        {ledger && !loading && (
          <>
            {ledgerTop}
            <PartyJamaOverdue partyId={appliedFilters?.partyId} />
            <div className="flex items-center justify-between gap-3">
              <SectionLabel text={`Transactions (${ledger.total_entries ?? ledger.entries?.length ?? 0})`} />
              <RecentFirstButton on={newest} onToggle={turnOrder} testId="ledger-recent-first" />
            </div>
            <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
              {!ledger.entries?.length ? (
                <div style={{padding:'36px 20px',textAlign:'center'}}>
                  <p style={{fontSize:13,color:'#94a3b8'}}>No transactions for this period</p>
                </div>
              ) : ledger.entries.every(entry => entry.row_id) ? (
                <LedgerEntries key={`${appliedFilters?.partyId}-${ledger.page || 1}`} entries={ledger.entries} />
              ) : (
                <div style={{ overflowX:'auto' }}>
                  <table style={{ width:'100%', borderCollapse:'collapse', fontSize:12 }}>
                    <thead>
                      <tr style={{ background:'linear-gradient(90deg,rgba(79,70,229,0.07),rgba(79,70,229,0.03))' }}>
                        {/* FIX-4: Description removed; FIX-5: Balance sticky */}
                        {['Date','Type','Ref No','','Site','Debit (Bills)','Credit (Paid)'].map((h,i)=>(
                          <th key={i} style={{
                            padding:'10px 12px', fontSize:9, fontWeight:800, color:'#4f46e5',
                            textTransform:'uppercase', letterSpacing:'0.12em',
                            textAlign: i>=5 ? 'right' : 'left',
                            borderBottom:'2px solid rgba(79,70,229,0.1)',
                            whiteSpace:'nowrap', position:'sticky', top:0,
                            background:'rgba(238,242,255,0.98)', zIndex:4,
                          }}>{h}</th>
                        ))}
                        {/* Sticky Balance column header */}
                        <th style={{
                          padding:'10px 12px', fontSize:9, fontWeight:800, color:'#4f46e5',
                          textTransform:'uppercase', letterSpacing:'0.12em', textAlign:'right',
                          borderBottom:'2px solid rgba(79,70,229,0.1)', whiteSpace:'nowrap',
                          ...stickyRight('rgba(238,242,255,0.98)', { top:0, zIndex:6 }),
                        }}>Balance</th>
                      </tr>
                    </thead>
                    <tbody>
                      {/* Opening row */}
                      <tr style={{ background:'rgba(79,70,229,0.04)', borderBottom:'1px solid rgba(79,70,229,0.08)' }}>
                        <td colSpan={6} style={{padding:'9px 12px',fontSize:11,fontWeight:700,color:'#4f46e5'}}>Opening Balance</td>
                        <td style={{padding:'9px 12px',textAlign:'right',fontSize:11,fontWeight:700,color:'#059669'}}>
                          {summary.opening_balance < 0 ? formatCurrency(Math.abs(summary.opening_balance)) : '—'}
                        </td>
                        <td style={{padding:'9px 12px',textAlign:'right',fontSize:11,fontWeight:800,color:'#0f172a',...stickyRight('rgba(245,246,254,0.98)')}}>
                          {formatCurrency(Math.abs(summary.opening_balance))}
                        </td>
                      </tr>

                      {/* Entries */}
                      {ledger.entries.map((entry, idx) => {
                        const rowBg    = idx % 2 === 0 ? '#fff' : 'rgba(79,70,229,0.015)';
                        const isExpanded = expandedRow === entry.ref_no;
                        return (
                          <React.Fragment key={idx}>
                            <tr
                              style={{ background:rowBg, borderBottom: entry.remarks && !isExpanded ? 'none' : '1px solid rgba(79,70,229,0.05)', transition:'background 0.1s' }}
                              onMouseEnter={e => e.currentTarget.style.background='rgba(79,70,229,0.04)'}
                              onMouseLeave={e => e.currentTarget.style.background=rowBg}
                            >
                              <td style={{padding:'9px 12px',whiteSpace:'nowrap',color:'#475569',fontSize:11}}>{formatDate(entry.date)}</td>
                              <td style={{padding:'9px 12px'}}><TypeBadge type={entry.type}/></td>
                              {/* FIX-6: Ref No clickable */}
                              <td style={{padding:'9px 12px'}}>
                                <button
                                  type="button"
                                  onClick={() => toggleRow(entry.ref_no)}
                                  data-testid={`ref-btn-${entry.ref_no}`}
                                  style={{ display:'inline-flex',alignItems:'center',gap:4,background:'none',border:'none',cursor:'pointer',padding:0 }}
                                >
                                  <span style={{fontWeight:700,color:'#4f46e5',fontSize:11,textDecoration:'underline',textUnderlineOffset:2}}>{entry.ref_no}</span>
                                  {isExpanded
                                    ? <ChevronUp style={{width:11,height:11,color:'#4f46e5'}}/>
                                    : <ChevronRight style={{width:11,height:11,color:'#94a3b8'}}/>
                                  }
                                </button>
                              </td>
                              {/* FIX-7: Heart uses entity_id directly (no lazy fetch) */}
                              <td style={{padding:'6px 12px'}}>
                                {entry.entity_id
                                  ? <AttachmentHeartBadge entityType={entry.entity_type} entityId={entry.entity_id} count={0} size="sm" />
                                  : <span style={{width:28,height:28,display:'inline-block'}}/>
                                }
                              </td>
                              <td style={{padding:'9px 12px',fontSize:10,color:'#64748b',whiteSpace:'nowrap'}}>{entry.site_name||'—'}</td>
                              <td style={{padding:'9px 12px',textAlign:'right',fontWeight:700,color:'#e11d48',fontFamily:'monospace',fontSize:12}}>
                                {entry.debit > 0 ? formatCurrency(entry.debit) : '—'}
                              </td>
                              <td style={{padding:'9px 12px',textAlign:'right',fontWeight:700,color:'#059669',fontFamily:'monospace',fontSize:12}}>
                                {entry.credit > 0 ? formatCurrency(entry.credit) : '—'}
                              </td>
                              {/* Sticky Balance column (FIX-5) */}
                              <td style={{padding:'9px 12px',textAlign:'right',fontWeight:800,color:'#0f172a',fontFamily:'monospace',fontSize:12,...stickyRight(rowBg)}}>
                                {formatCurrency(Math.abs(entry.balance))}
                              </td>
                            </tr>

                            {/* Full-width remark sub-row (FIX-4: starts from col 1) */}
                            {entry.remarks && !isExpanded && (
                              <tr style={{ background:rowBg, borderBottom:'1px solid rgba(79,70,229,0.05)' }}>
                                <td colSpan={8} style={{padding:'0 12px 8px 12px'}}>
                                  <div style={{display:'flex',alignItems:'flex-start',gap:5}}>
                                    <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{flexShrink:0,marginTop:2}}><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                                    <span style={{fontSize:10,color:'#64748b',lineHeight:1.5,wordBreak:'break-word'}}>{entry.remarks}</span>
                                  </div>
                                </td>
                              </tr>
                            )}

                            {/* Inline detail accordion (FIX-6) */}
                            {isExpanded && <InlineDetailCard entry={entry} onClose={() => setExpandedRow(null)} />}
                          </React.Fragment>
                        );
                      })}

                      {/* Closing row */}
                      <tr style={{ background:'linear-gradient(135deg,#1e1b4b,#312e81)', borderTop:'2px solid rgba(255,255,255,0.1)' }}>
                        <td colSpan={5} style={{padding:'10px 12px',fontSize:11,fontWeight:900,color:'rgba(255,255,255,0.7)',letterSpacing:'0.05em'}}>CLOSING BALANCE</td>
                        <td style={{padding:'10px 12px',textAlign:'right',fontFamily:'monospace',fontWeight:900,fontSize:12,color:'#fca5a5'}}>{formatCurrency(summary.total_debit)}</td>
                        <td style={{padding:'10px 12px',textAlign:'right',fontFamily:'monospace',fontWeight:900,fontSize:12,color:'#6ee7b7'}}>{formatCurrency(summary.total_credit)}</td>
                        <td style={{padding:'10px 12px',textAlign:'right',fontWeight:900,fontSize:13,...stickyRight('#1e1b4b',{borderLeft:'2px solid rgba(255,255,255,0.1)',boxShadow:'none'})}}>
                          <span style={{color:closingPos?'#fca5a5':'#6ee7b7'}}>{formatCurrency(Math.abs(closing))}</span>
                          <span style={{fontSize:8,color:'rgba(255,255,255,0.4)',display:'block',letterSpacing:'0.06em'}}>{closing>=0?'DR (WE OWE)':'CR (THEY OWE)'}</span>
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              )}
            </FloatCard>
            {ledger.total_entries > (ledger.page_size || 500) && <div className="flex flex-wrap justify-between items-center gap-3" data-testid="ledger-pagination">
              <span data-testid="ledger-page-count">Page {ledger.page} · {ledger.total_entries} entries</span>
              <div className="flex gap-3">
                <ScopedControl policy={{ action: 'local' }} data-testid="ledger-previous-page" disabled={ledger.page <= 1 || loading} onClick={() => loadLedger(appliedFilters.partyId, ledger.page - 1, appliedFilters.params)}>Previous</ScopedControl>
                <ScopedControl policy={{ action: 'local' }} data-testid="ledger-next-page" disabled={!ledger.has_more || loading} onClick={() => loadLedger(appliedFilters.partyId, ledger.page + 1, appliedFilters.params)}>Next</ScopedControl>
              </div>
            </div>}
          </>
        )}
      </div>
      {printRows && ledger && (
        <PrintSheet title={`Ledger · ${ledger.party.name}`} fileName={`Ledger_${ledger.party.name}`} background={T.pageBg} pageBg="#f1f5f9"
          onClose={() => setPrintRows(null)} testId="ledger-print" hide={['[data-testid^="export-"]']}>
          <div className="space-y-3" style={{ padding: '4px 24px' }}>
            <div data-print-keep="" className="space-y-3">{headerCard}{ledgerTop}</div>
            <SectionLabel text={`Transactions (${printRows.length})`} />
            <div style={{ background: '#fff', borderRadius: 16, border: '1px solid rgba(79,70,229,0.18)' }} data-testid="ledger-print-transactions">
              {printRows.length ? <LedgerEntries entries={printRows} print /> : <p style={{ padding: '36px 20px', textAlign: 'center', fontSize: 13, color: '#94a3b8', margin: 0 }}>No transactions for this period</p>}
            </div>
          </div>
        </PrintSheet>
      )}
    </div>
  );
};

export default LedgersPage;
