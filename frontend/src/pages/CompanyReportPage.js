import React, { useState, useEffect, useCallback, useRef, Suspense, lazy } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { formatReportMoney as formatCurrency } from '../services/reportMoney';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { Filter, Calendar as CalIcon } from 'lucide-react';
import { ArrowLeft, BarChart3, Loader2, FileSpreadsheet, FileText, Building2,
         Calendar, Shield, X, Info, Database, Layers, TrendingUp, TrendingDown,
         ChevronRight, Receipt, CreditCard, Wallet, IndianRupee, ArrowLeftRight,
         Search, ScanSearch, Stamp, Lock, Download } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { SalaryBasisBridge } from '../components/reports/SalaryBasisBridge';
import { PrintSheet } from '../components/print/PrintSheet';
import { exportScreenExcel, money } from '../utils/screenExcel';
import { ScopedControl } from '../components/access/ScopedControl';
import { SourceRecordLink } from '../components/reports/SourcePositionReport';
import { SiteCardTracePanel } from '../components/reports/SiteCardTracePanel';
import { InactiveChip, InactiveSegmentHeading } from '../components/reports/InactiveSegment';
import { TransferPairs } from '../components/reports/TransferPairs';
import { CardFdBgBlock, CardFdBgList, fdBgSheet, useCardFdBg } from '../components/fdbg/CardFdBg';
import { FullscreenToggle } from '../components/ui/fullscreen-toggle';
import { canPermission } from '../services/pagePolicies';
import { downloadFile, errorMessage } from '../services/fileDownload';
import { todayIST } from '../utils/istDate';

// CS5-S4 P0: Lazy-load debug panels (not bundled unless ?debugSpec=1 or ?debugCoverage=1)
const _isDebug = typeof window !== 'undefined' && (() => { const p = new URLSearchParams(window.location.search); return p.get('debugSpec') === '1' || p.get('debugCoverage') === '1'; })();
const LazyDebugSpecPanel = _isDebug ? lazy(() => import('../components/debug/DebugSpecPanel').catch(() => ({ default: () => null }))) : () => null;
const LazyBuildCoverageReport = { fn: null };
if (_isDebug) { import('../utils/specCoverage').then(m => { LazyBuildCoverageReport.fn = m.buildCoverageReport; }).catch(() => {}); }

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// ── Endpoints: Current Status (alias for summary_v1) ──
const CURRENT_STATUS_ENDPOINT = '/api/dashboard/company-report/current_status_v1';
const FALLBACK_ENDPOINT = '/api/dashboard/company-report/summary_v1';
const REGISTRY_ENDPOINT = '/api/dashboard/company-report/current_status_registry_v1';
const REGISTRY_TIMEOUT_MS = 800;

// ── Local default spec: matches current UI exactly (fallback if registry unavailable) ──
const LOCAL_DEFAULT_SPEC = {
  card: { id: 'current_status', title: 'Current Status', subtitle: 'Site Summary · Drilldown', icon: 'ActivityPulse', theme_hint: 'status' },
  fields: [
    { key: 'total_bill_value', label_en: 'Bills', format: 'money', order: 10, clickable: true, drilldown_key: 'bill_value' },
    { key: 'non_supplier_cost', label_en: 'Non-supplier payments', format: 'money', order: 20, clickable: true, drilldown_key: 'non_supplier_cost' },
    { key: 'other_cost', label_en: 'Other cost', format: 'money', order: 30, clickable: true, drilldown_key: 'other_cost' },
    { key: 'pc_cost', label_en: 'PC', format: 'money', order: 35, clickable: true, drilldown_key: 'pc_cost' },
    { key: 'transfer_kharcha', label_en: 'Site transfer kharcha', format: 'money', order: 55, clickable: true, drilldown_key: 'transfer_kharcha' },
    { key: 'transfer_income', label_en: 'Site transfer income', format: 'money', order: 65, clickable: true, drilldown_key: 'transfer_income' },
    { key: 'total_cost', label_en: 'Total expense excl suppl', format: 'money', order: 50, clickable: true, drilldown_key: 'total_cost' },
    { key: 'supplier_payment', label_en: 'Supplier payment', format: 'money', order: 104, clickable: true, drilldown_key: 'supplier_payment', info_only: true },
    { key: 'advance_to_supplier', label_en: 'Advance to Supplier', format: 'money', order: 15, clickable: true, drilldown_key: 'advance_to_supplier', info_only: true },
    { key: 'total_expense', label_en: 'Total Expense', format: 'money', order: 60, clickable: true, drilldown_key: 'total_expense' },
    { key: 'gross_received', label_en: 'Gross Received', format: 'money', order: 70, clickable: true, drilldown_key: 'gross_received' },
    { key: 'cheque_received', label_en: 'Cheque Received', format: 'money', order: 80, clickable: true, drilldown_key: 'cheque_received' },
    { key: 'income_from_source', label_en: 'Other Income', format: 'money', order: 90, clickable: true, drilldown_key: 'income_from_source' },
    { key: 'status_value', label_en: 'Status', format: 'money', order: 100, clickable: false, drilldown_key: null },
  ],
};

// ── CS5-S3: Spec drift guard — strict version + hash check ──
const EXPECTED_SPEC_VERSION = '1.0.0';
const EXPECTED_BASE_SPEC_HASH = 'sha256:6e52ec7108f294311fd9ff20cb4ee4feafdf357e3cfc207547784bd800d69d07';

// ── CS5-S3: Tenant-safe registry cache (keyed by company, never localStorage) ──
const _registryCacheByTenant = {};
const _registryMetaByTenant = {};

function clearRegistryCache(tenantKey) {
  if (tenantKey) { delete _registryCacheByTenant[tenantKey]; delete _registryMetaByTenant[tenantKey]; }
  else { Object.keys(_registryCacheByTenant).forEach(k => delete _registryCacheByTenant[k]); Object.keys(_registryMetaByTenant).forEach(k => delete _registryMetaByTenant[k]); }
}

function getRegistryMeta(tenantKey) {
  return _registryMetaByTenant[tenantKey] || { used: false, hash: null, fetch_ms: null, source: 'local_default', tenant_key: tenantKey, expected_version: EXPECTED_SPEC_VERSION, expected_hash: EXPECTED_BASE_SPEC_HASH, received_hash: null, received_version: null };
}

async function fetchRegistrySafe(tenantKey) {
  if (!tenantKey) return;
  if (_registryCacheByTenant[tenantKey]) return; // already fetched for this tenant
  const t0 = performance.now();
  const baseMeta = { tenant_key: tenantKey, expected_version: EXPECTED_SPEC_VERSION, expected_hash: EXPECTED_BASE_SPEC_HASH };
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), REGISTRY_TIMEOUT_MS);
  try {
    const token = localStorage.getItem('token');
    const res = await fetch(`${API}${REGISTRY_ENDPOINT}`, {
      headers: { Authorization: token ? `Bearer ${token}` : '' },
      signal: ctrl.signal,
    });
    clearTimeout(timer);
    const d = await res.json();
    if (d.error || !d.effective_spec) {
      _registryMetaByTenant[tenantKey] = { ...baseMeta, used: false, hash: null, fetch_ms: Math.round(performance.now() - t0), source: 'disabled', received_hash: null, received_version: null };
      return;
    }
    const receivedHash = d.base_spec_hash || '';
    const receivedVersion = d.base_spec?.spec_version || d.effective_spec?.spec_version || '';
    if (receivedVersion !== EXPECTED_SPEC_VERSION || receivedHash !== EXPECTED_BASE_SPEC_HASH) {
      _registryMetaByTenant[tenantKey] = { ...baseMeta, used: false, hash: receivedHash.slice(0, 15), fetch_ms: Math.round(performance.now() - t0), source: 'mismatch', received_hash: receivedHash, received_version: receivedVersion };
      return;
    }
    _registryCacheByTenant[tenantKey] = d.effective_spec;
    _registryMetaByTenant[tenantKey] = { ...baseMeta, used: true, hash: receivedHash.slice(0, 15), fetch_ms: Math.round(performance.now() - t0), source: 'registry', received_hash: receivedHash, received_version: receivedVersion };
  } catch {
    clearTimeout(timer);
    _registryMetaByTenant[tenantKey] = { ...baseMeta, used: false, hash: null, fetch_ms: Math.round(performance.now() - t0), source: 'timeout', received_hash: null, received_version: null };
  }
}

// ── Card palette: light vibrant backgrounds + matching accent/shadow colours ──
const KPI_PALETTE = [
  { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7)', accent: '#16a34a', shadow: '34,197,94'  },  // emerald
  { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe)', accent: '#2563eb', shadow: '59,130,246' },  // blue
  { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe)', accent: '#7c3aed', shadow: '124,58,237' }, // violet
  { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7)', accent: '#d97706', shadow: '245,158,11' }, // amber
  { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', accent: '#0d9488', shadow: '20,184,166' }, // teal
  { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6)', accent: '#e11d48', shadow: '244,63,94'  }, // rose
  { bg: 'linear-gradient(145deg,#fdf4ff,#fae8ff)', accent: '#a21caf', shadow: '192,38,211' }, // fuchsia
  { bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe)', accent: '#0284c7', shadow: '14,165,233' }, // sky
];

const SITE_PALETTE = [
  { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#e0e7ff)', accent: '#3b82f6', shadow: '59,130,246' },
  { bg: 'linear-gradient(145deg,#fdf4ff,#fae8ff,#ede9fe)', accent: '#9333ea', shadow: '147,51,234' },
  { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fef3c7)', accent: '#ea580c', shadow: '234,88,12'  },
  { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#d1fae5)', accent: '#059669', shadow: '5,150,105'  },
  { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fce7f3)', accent: '#e11d48', shadow: '225,29,72'  },
  { bg: 'linear-gradient(145deg,#fefce8,#fef9c3,#fef3c7)', accent: '#ca8a04', shadow: '202,138,4'  },
];

// ── The elevated card ── rounded corners, light bg, strong 3D float shadow ──
const FloatCard = ({ children, bg, accent, shadow, className = '', style = {}, onClick }) => (
  <div
    className={className}
    data-print-keep=""
    onClick={onClick}
    style={{
      position: 'relative',
      borderRadius: 18,
      background: bg,
      // TOP highlight = bright edge, gives the raised-surface look
      borderTop: '1.5px solid rgba(255,255,255,0.95)',
      borderLeft: '1px solid rgba(255,255,255,0.7)',
      borderRight: '1px solid rgba(255,255,255,0.4)',
      // BOTTOM edge = depth shadow, makes it look thick/elevated
      borderBottom: `3px solid rgba(${shadow},0.22)`,
      // Box shadow = the card physically floating above the page
      boxShadow: [
        `0 2px 4px rgba(${shadow},0.10)`,
        `0 8px 20px rgba(${shadow},0.14)`,
        `0 20px 48px rgba(${shadow},0.10)`,
        `0 1px 0 rgba(255,255,255,0.9) inset`,
      ].join(','),
      overflow: 'hidden',
      transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
      cursor: onClick ? 'pointer' : 'default',
      ...style,
    }}
    onMouseEnter={e => {
      e.currentTarget.style.transform = 'translateY(-4px) scale(1.012)';
      e.currentTarget.style.boxShadow = [
        `0 4px 8px rgba(${shadow},0.13)`,
        `0 16px 36px rgba(${shadow},0.20)`,
        `0 32px 64px rgba(${shadow},0.12)`,
        `0 1px 0 rgba(255,255,255,0.9) inset`,
      ].join(',');
    }}
    onMouseLeave={e => {
      e.currentTarget.style.transform = 'translateY(0) scale(1)';
      e.currentTarget.style.boxShadow = [
        `0 2px 4px rgba(${shadow},0.10)`,
        `0 8px 20px rgba(${shadow},0.14)`,
        `0 20px 48px rgba(${shadow},0.10)`,
        `0 1px 0 rgba(255,255,255,0.9) inset`,
      ].join(',');
    }}
  >
    {/* subtle inner gloss streak at top */}
    <div style={{
      position: 'absolute', top: 0, left: 0, right: 0, height: 48, pointerEvents: 'none',
      background: 'linear-gradient(180deg,rgba(255,255,255,0.55) 0%,transparent 100%)',
      borderRadius: '18px 18px 0 0',
    }} />
    {/* accent colour shimmer top-right */}
    <div style={{
      position: 'absolute', top: 0, right: 0, width: 100, height: 100, pointerEvents: 'none',
      background: `radial-gradient(circle at top right, rgba(${shadow},0.12) 0%, transparent 70%)`,
    }} />
    <div style={{ position: 'relative', zIndex: 2 }}>{children}</div>
  </div>
);

// ── Group colour map ─────────────────────────────────────────────────────────
const GROUP_STYLES = {
  Revenue:   { accent: '#059669', shadow: '5,150,105',   bg: 'linear-gradient(135deg,#f0fdf4,#dcfce7)',   icon: '💰' },
  Bills:     { accent: '#dc2626', shadow: '220,38,38',   bg: 'linear-gradient(135deg,#fff1f2,#ffe4e6)',   icon: '🧾' },
  Payments:  { accent: '#2563eb', shadow: '37,99,235',   bg: 'linear-gradient(135deg,#eff6ff,#dbeafe)',   icon: '💸' },
  Cost:      { accent: '#d97706', shadow: '217,119,6',   bg: 'linear-gradient(135deg,#fffbeb,#fef3c7)',   icon: '📊' },
  Profit:    { accent: '#7c3aed', shadow: '124,58,237',  bg: 'linear-gradient(135deg,#f5f3ff,#ede9fe)',   icon: '📈' },
  Dues:      { accent: '#e11d48', shadow: '225,29,72',   bg: 'linear-gradient(135deg,#fff1f2,#ffe4e6)',   icon: '⏳' },
  Salary:    { accent: '#0891b2', shadow: '8,145,178',   bg: 'linear-gradient(135deg,#f0f9ff,#e0f2fe)',   icon: '👷' },
  Analysis:  { accent: '#0d9488', shadow: '13,148,136',  bg: 'linear-gradient(135deg,#f0fdfa,#ccfbf1)',   icon: '🔍' },
  Finance:   { accent: '#ca8a04', shadow: '202,138,4',   bg: 'linear-gradient(135deg,#fefce8,#fef9c3)',   icon: '🏦' },
  Income:    { accent: '#16a34a', shadow: '22,163,74',   bg: 'linear-gradient(135deg,#f0fdf4,#dcfce7)',   icon: '✨' },
  Materials: { accent: '#9333ea', shadow: '147,51,234',  bg: 'linear-gradient(135deg,#fdf4ff,#fae8ff)',   icon: '🧱' },
  Suppliers: { accent: '#0f766e', shadow: '15,118,110',  bg: 'linear-gradient(135deg,#f0fdfa,#ccfbf1)',   icon: '🏭' },
  Parties:   { accent: '#4f46e5', shadow: '79,70,229',   bg: 'linear-gradient(135deg,#eef2ff,#e0e7ff)',   icon: '👥' },
  Loans:     { accent: '#b45309', shadow: '180,83,9',    bg: 'linear-gradient(135deg,#fffbeb,#fef3c7)',   icon: '🏦' },
  Expense:   { accent: '#dc2626', shadow: '220,38,38',   bg: 'linear-gradient(135deg,#fff1f2,#ffe4e6)',   icon: '📊' },
};

// ── Party Individual Aggregate Modal (KPI #35) ───────────────────────────────
const PARTY_TYPE_STYLES = {
  supplier:   { color: '#0f766e', bg: 'linear-gradient(90deg,#f0fdfa,#e6fffa)', border: '#ccfbf1', icon: '🏭' },
  staff:      { color: '#7c3aed', bg: 'linear-gradient(90deg,#f5f3ff,#ede9fe)', border: '#ddd6fe', icon: '👷' },
  lender:     { color: '#ca8a04', bg: 'linear-gradient(90deg,#fefce8,#fef9c3)', border: '#fde047', icon: '🏦' },
  contractor: { color: '#0891b2', bg: 'linear-gradient(90deg,#f0f9ff,#e0f2fe)', border: '#bae6fd', icon: '🔧' },
  labour:     { color: '#ea580c', bg: 'linear-gradient(90deg,#fff7ed,#ffedd5)', border: '#fed7aa', icon: '🪚' },
  default:    { color: '#475569', bg: 'linear-gradient(90deg,#f8fafc,#f1f5f9)', border: '#e2e8f0', icon: '👤' },
};
const getPTStyle = pt => PARTY_TYPE_STYLES[pt?.toLowerCase()] || PARTY_TYPE_STYLES.default;

// ── Shared hooks + components for Concurrent reports ─────────────────────────
// useCallback already imported at top

const useConcurrentData = (endpoint, period) => {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(false);
  const [selSites, setSelSites] = useState([]);

  const fetchData = useCallback((siteList) => {
    setLoading(true);
    const a = axios.create({ baseURL: '' });
    a.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
    const siteParam = siteList.length > 0 ? siteList.join(',') : 'all';
    const params = `?site_ids=${siteParam}${period ? `&date_from=${period.from}&date_to=${period.to}` : ''}`;
    a.get(`/api/simple-reports/company/${endpoint}${params}`)
      .then(r => setData(r.data)).catch(() => setData(null)).finally(() => setLoading(false));
  }, [endpoint, period]);

  useEffect(() => { fetchData([]); }, [fetchData]);

  const toggleSite = sid => { const next = selSites.includes(sid) ? selSites.filter(s => s !== sid) : [...selSites, sid]; setSelSites(next); fetchData(next); };
  const selectAll  = ()  => { setSelSites([]); fetchData([]); };
  return { data, loading, selSites, toggleSite, selectAll };
};

const RemarksTagC = ({ r }) => {
  const m = { DUE: ['#fef2f2','#dc2626','#fecaca'], ADVANCE: ['#f0fdf4','#059669','#bbf7d0'], SETTLED: ['#f8fafc','#64748b','#e2e8f0'] };
  const [bg, txt, bdr] = m[r] || m.SETTLED;
  return <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 7px', borderRadius: 20, background: bg, color: txt, border: `1px solid ${bdr}`, letterSpacing: '0.06em' }}>{r}</span>;
};

const SiteFilterBar = ({ allSites, selSites, toggleSite, selectAll }) => (
  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, padding: '10px 14px', background: 'rgba(255,255,255,0.08)', borderRadius: 10, marginBottom: 10 }}>
    <button onClick={selectAll} style={{ fontSize: 9, fontWeight: 800, padding: '4px 10px', borderRadius: 20, border: '1px solid rgba(255,255,255,0.4)', background: selSites.length === 0 ? 'rgba(255,255,255,0.3)' : 'transparent', color: '#fff', cursor: 'pointer', letterSpacing: '0.07em' }}>ALL</button>
    {(allSites || []).map(s => (
      <button key={s.id} onClick={() => toggleSite(s.id)} style={{ fontSize: 9, fontWeight: 700, padding: '4px 10px', borderRadius: 20, border: '1px solid rgba(255,255,255,0.3)', background: selSites.includes(s.id) ? 'rgba(255,255,255,0.3)' : 'transparent', color: selSites.includes(s.id) ? '#fff' : 'rgba(255,255,255,0.65)', cursor: 'pointer' }}>{s.name}</button>
    ))}
  </div>
);

const ConcTableHdr = ({ color }) => (
  <div style={{ background: color, padding: '8px 14px', display: 'grid', gridTemplateColumns: '30px 1fr 105px 105px 105px 70px', gap: 2, borderRadius: 10, marginBottom: 8 }}>
    {['#','Name / Site','Bill Value','Paid','Status','Remark'].map((h,i) => (
      <p key={i} style={{ fontSize: 9, fontWeight: 800, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0, textAlign: i>1&&i<5?'right':'left', padding: '0 3px' }}>{h}</p>
    ))}
  </div>
);

const GrandBanner = ({ gt, fmt, color, title }) => (
  <div style={{ borderRadius: 14, overflow: 'hidden', border: `2px solid ${color}`, marginBottom: 12 }}>
    <div style={{ background: color, padding: '8px 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <p style={{ fontSize: 11, fontWeight: 900, color: '#fff', margin: 0, textTransform: 'uppercase', letterSpacing: '0.1em' }}>{title}</p>
      <span style={{ fontSize: 10, color: 'rgba(255,255,255,0.7)' }}>Grand Total</span>
    </div>
    <div style={{ background: '#f8fafc', padding: '12px 16px', display: 'grid', gridTemplateColumns: '1fr 110px 110px 110px 70px', gap: 2, alignItems: 'center' }}>
      <p style={{ fontSize: 11, fontWeight: 700, color: '#64748b', margin: 0 }}>All · All Sites</p>
      <p style={{ fontSize: 13, fontWeight: 900, color: '#7c3aed', margin: 0, textAlign: 'right' }}>{fmt(gt.bill_total)}</p>
      <p style={{ fontSize: 13, fontWeight: 900, color: '#0891b2', margin: 0, textAlign: 'right' }}>{fmt(gt.pay_total)}</p>
      <p style={{ fontSize: 14, fontWeight: 900, color: gt.status<0?'#dc2626':gt.status>0?'#059669':'#64748b', margin: 0, textAlign: 'right' }}>{fmt(gt.status)}</p>
      <div style={{ textAlign: 'center' }}><RemarksTagC r={gt.remarks} /></div>
    </div>
  </div>
);

const DrillPanel = ({ drill, onClose, color, titleKey, typeKey }) => {
  const fmt = v => v===0?'₹0.00':(v<0?`-₹${Math.abs(v).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`:`₹${v.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`);
  if (!drill) return null;
  return (
    <div style={{ position:'fixed',inset:0,zIndex:10000,background:'rgba(15,23,42,0.6)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end' }} onClick={onClose}>
      <div data-fs-panel="" onClick={e=>e.stopPropagation()} style={{ width:'100%',maxWidth:420,margin:'0 auto',maxHeight:'65vh',background:'#fff',borderRadius:'20px 20px 0 0',overflow:'hidden',display:'flex',flexDirection:'column',animation:'slideUp 0.22s cubic-bezier(.4,0,.2,1)' }}>
        <div style={{ padding:'14px 20px 12px',background:'linear-gradient(135deg,#f0fdfa,#ccfbf1)',borderBottom:'1px solid #ccfbf1',display:'flex',justifyContent:'space-between',alignItems:'flex-start' }}>
          <div>
            <p style={{ fontSize:13,fontWeight:900,color,margin:'0 0 2px' }}>{drill[titleKey]}</p>
            {typeKey && <span style={{ fontSize:9,fontWeight:800,padding:'1px 7px',borderRadius:12,background:`${color}18`,color,textTransform:'uppercase' }}>{drill[typeKey]}</span>}
          </div>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="dark" testId="company-popup-fullscreen-1" /><button onClick={onClose} style={{ padding:6,borderRadius:8,background:'rgba(0,0,0,0.06)',border:'none',cursor:'pointer' }}><X style={{ width:14,height:14,color:'#64748b' }}/></button></div>
        </div>
        <div style={{ overflowY:'auto',padding:16 }}>
          {[['Total Bill Value',fmt(drill.bill_total),'#7c3aed'],['Total Payments',fmt(drill.pay_total),'#0891b2'],['Status',fmt(drill.status),drill.status<0?'#dc2626':'#059669'],['Remark',drill.remarks,drill.remarks==='DUE'?'#dc2626':'#059669']].map(([l,v,c],i)=>(
            <div key={i} style={{ display:'flex',justifyContent:'space-between',padding:'9px 12px',borderRadius:10,background:i%2===0?'#f8fafc':'#fff',marginBottom:5 }}>
              <p style={{ fontSize:11,color:'#64748b',fontWeight:600,margin:0 }}>{l}</p><p style={{ fontSize:12,fontWeight:800,color:c,margin:0 }}>{v}</p>
            </div>
          ))}
          <div style={{ padding:'10px 12px',borderRadius:10,background:'#f0fdfa',border:'1px solid #ccfbf1',marginTop:6 }}>
            <p style={{ fontSize:10,color,fontWeight:700,margin:'0 0 4px',textTransform:'uppercase',letterSpacing:'0.08em' }}>Reconciliation</p>
            <p style={{ fontFamily:'monospace',fontSize:11,color:'#475569',margin:0 }}>Status = {fmt(drill.pay_total)} − {fmt(drill.bill_total)} = {fmt(drill.status)}</p>
          </div>
        </div>
      </div>
    </div>
  );
};

// ── Concurrent Supplier Modal ─────────────────────────────────────────────────
const ConcurrentSupplierModal = ({ onClose, period }) => {
  const { data, loading, selSites, toggleSite, selectAll } = useConcurrentData('concurrent-suppliers', period);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState({});
  const [drill, setDrill] = useState(null);
  const COLOR = '#0f766e';
  const fmt = v => v===0?'₹0.00':(v<0?`-₹${Math.abs(v).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`:`₹${v.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`);
  const filtered = (data?.suppliers||[]).filter(s=>!search||s.supplier_name.toLowerCase().includes(search.toLowerCase()));

  return (
    <div style={{ position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end' }} onClick={onClose}>
      <div data-fs-panel="" onClick={e=>e.stopPropagation()} style={{ width:'100%',maxWidth:680,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)' }}>
        <div style={{ background:`linear-gradient(135deg,${COLOR},#0891b2)`,padding:'18px 20px 12px',flexShrink:0 }}>
          <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8 }}>
            <div style={{ display:'flex',alignItems:'center',gap:10 }}>
              <span style={{ fontSize:20 }}>🏭</span>
              <div><p style={{ fontSize:14,fontWeight:900,color:'#fff',margin:0 }}>Concurrent Supplier</p><p style={{ fontSize:10,color:'rgba(255,255,255,0.5)',margin:'2px 0 0' }}>KPI #36 · {data?.period?.from} → {data?.period?.to} · {filtered.length} suppliers</p></div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="company-popup-fullscreen-2" /><button onClick={onClose} style={{ padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer' }}><X style={{ width:16,height:16,color:'#fff' }}/></button></div>
          </div>
          <SiteFilterBar allSites={data?.all_sites||[]} selSites={selSites} toggleSite={toggleSite} selectAll={selectAll} />
          <div style={{ display:'flex',alignItems:'center',gap:8,background:'rgba(255,255,255,0.12)',borderRadius:9,padding:'6px 12px',border:'1px solid rgba(255,255,255,0.2)' }}>
            <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search supplier…" style={{ background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:12,flex:1 }}/>
            {search&&<button onClick={()=>setSearch('')} style={{ background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:14 }}>×</button>}
          </div>
          <div style={{ width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'10px auto 0' }}/>
        </div>
        <div style={{ flex:1,overflowY:'auto',padding:'12px 16px' }}>
          {loading&&<div style={{ display:'flex',justifyContent:'center',padding:40 }}><Loader2 style={{ width:26,height:26,color:COLOR,animation:'spin 1s linear infinite' }}/></div>}
          {!loading&&data&&(
            <>
              {data.grand_total&&<GrandBanner gt={data.grand_total} fmt={fmt} color={COLOR} title="Grand Total — All Suppliers"/>}
              <ConcTableHdr color={COLOR}/>
              {filtered.length===0&&<p style={{ textAlign:'center',color:'#94a3b8',fontSize:13,padding:24 }}>No suppliers found</p>}
              {filtered.map(sup=>{
                const isExp=expanded[sup.supplier_id];
                return(
                  <div key={sup.supplier_id} style={{ marginBottom:6,borderRadius:10,overflow:'hidden',border:'1px solid #e2e8f0' }}>
                    <div onClick={()=>setDrill(sup)} style={{ display:'grid',gridTemplateColumns:'30px 1fr 105px 105px 105px 70px',gap:2,padding:'10px 14px',alignItems:'center',background:'#fff',cursor:'pointer' }}
                      onMouseEnter={e=>e.currentTarget.style.background='#f0fdfa'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                      <p style={{ fontSize:10,color:'#94a3b8',margin:0,padding:'0 3px' }}>{sup.serial}</p>
                      <div style={{ padding:'0 4px' }}>
                        <p style={{ fontSize:12,fontWeight:700,color:'#0f172a',margin:0 }}>{sup.supplier_name}</p>
                        <button onClick={e=>{e.stopPropagation();setExpanded(p=>({...p,[sup.supplier_id]:!isExp}));}} style={{ fontSize:9,color:COLOR,background:'none',border:'none',cursor:'pointer',padding:0,fontWeight:700 }}>
                          {isExp?'▲ collapse':`▼ ${sup.site_breakdown?.length||0} site(s)`}
                        </button>
                      </div>
                      <p style={{ fontSize:11,fontWeight:700,color:'#7c3aed',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sup.bill_total)}</p>
                      <p style={{ fontSize:11,fontWeight:700,color:'#0891b2',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sup.pay_total)}</p>
                      <p style={{ fontSize:11,fontWeight:800,color:sup.status<0?'#dc2626':sup.status>0?'#059669':'#94a3b8',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sup.status)}</p>
                      <div style={{ padding:'0 3px' }}><RemarksTagC r={sup.remarks}/></div>
                    </div>
                    {isExp&&(sup.site_breakdown||[]).map((sr,ri)=>(
                      <div key={sr.site_id} style={{ display:'grid',gridTemplateColumns:'30px 1fr 105px 105px 105px 70px',gap:2,padding:'7px 14px',alignItems:'center',background:ri%2===0?'#f8fafc':'#fff',borderTop:'1px solid #f1f5f9' }}>
                        <p style={{ fontSize:8,color:'#cbd5e1',margin:0 }}>↳</p>
                        <p style={{ fontSize:10,color:'#475569',margin:0,padding:'0 4px',fontStyle:'italic' }}>{sr.site_name}</p>
                        <p style={{ fontSize:10,color:'#7c3aed',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sr.bill_total)}</p>
                        <p style={{ fontSize:10,color:'#0891b2',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sr.pay_total)}</p>
                        <p style={{ fontSize:10,color:sr.status<0?'#dc2626':sr.status>0?'#059669':'#94a3b8',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sr.status)}</p>
                        <div style={{ padding:'0 3px' }}><RemarksTagC r={sr.remarks}/></div>
                      </div>
                    ))}
                  </div>
                );
              })}
              <p style={{ textAlign:'center',fontSize:9,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.12em',padding:'12px 0 4px' }}>Status = Payment − Bill · Excludes transfer bills</p>
            </>
          )}
        </div>
      </div>
      {drill&&<DrillPanel drill={drill} onClose={()=>setDrill(null)} color={COLOR} titleKey="supplier_name" typeKey={null}/>}
    </div>
  );
};

// ── Concurrent Party Modal ────────────────────────────────────────────────────
const ConcurrentPartyModal = ({ onClose, period }) => {
  const { data, loading, selSites, toggleSite, selectAll } = useConcurrentData('concurrent-parties', period);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState({});
  const [drill, setDrill] = useState(null);
  const COLOR = '#4f46e5';
  const fmt = v => v===0?'₹0.00':(v<0?`-₹${Math.abs(v).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`:`₹${v.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`);
  const getPTC = pt => ({ supplier:'#0f766e',staff:'#7c3aed',lender:'#ca8a04',contractor:'#0891b2',labour:'#ea580c' }[pt?.toLowerCase()]||'#475569');
  const filtered = (data?.parties||[]).filter(p=>!search||p.party_name.toLowerCase().includes(search.toLowerCase()));

  return (
    <div style={{ position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end' }} onClick={onClose}>
      <div data-fs-panel="" onClick={e=>e.stopPropagation()} style={{ width:'100%',maxWidth:680,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)' }}>
        <div style={{ background:`linear-gradient(135deg,${COLOR},#7c3aed)`,padding:'18px 20px 12px',flexShrink:0 }}>
          <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8 }}>
            <div style={{ display:'flex',alignItems:'center',gap:10 }}>
              <span style={{ fontSize:20 }}>👥</span>
              <div><p style={{ fontSize:14,fontWeight:900,color:'#fff',margin:0 }}>Concurrent Party</p><p style={{ fontSize:10,color:'rgba(255,255,255,0.5)',margin:'2px 0 0' }}>KPI #37 · {data?.period?.from} → {data?.period?.to} · {filtered.length} parties</p></div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="company-popup-fullscreen-3" /><button onClick={onClose} style={{ padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer' }}><X style={{ width:16,height:16,color:'#fff' }}/></button></div>
          </div>
          <SiteFilterBar allSites={data?.all_sites||[]} selSites={selSites} toggleSite={toggleSite} selectAll={selectAll} />
          <div style={{ display:'flex',alignItems:'center',gap:8,background:'rgba(255,255,255,0.12)',borderRadius:9,padding:'6px 12px',border:'1px solid rgba(255,255,255,0.2)' }}>
            <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search party name…" style={{ background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:12,flex:1 }}/>
            {search&&<button onClick={()=>setSearch('')} style={{ background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:14 }}>×</button>}
          </div>
          <div style={{ width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'10px auto 0' }}/>
        </div>
        <div style={{ flex:1,overflowY:'auto',padding:'12px 16px' }}>
          {loading&&<div style={{ display:'flex',justifyContent:'center',padding:40 }}><Loader2 style={{ width:26,height:26,color:COLOR,animation:'spin 1s linear infinite' }}/></div>}
          {!loading&&data&&(
            <>
              {data.grand_total&&<GrandBanner gt={data.grand_total} fmt={fmt} color={COLOR} title="Grand Total — All Parties"/>}
              <ConcTableHdr color={COLOR}/>
              {filtered.length===0&&<p style={{ textAlign:'center',color:'#94a3b8',fontSize:13,padding:24 }}>No parties found</p>}
              {filtered.map(pty=>{
                const isExp=expanded[pty.party_id];
                const ptc=getPTC(pty.party_type);
                return(
                  <div key={pty.party_id} style={{ marginBottom:6,borderRadius:10,overflow:'hidden',border:'1px solid #e2e8f0' }}>
                    <div onClick={()=>setDrill(pty)} style={{ display:'grid',gridTemplateColumns:'30px 1fr 105px 105px 105px 70px',gap:2,padding:'10px 14px',alignItems:'center',background:'#fff',cursor:'pointer' }}
                      onMouseEnter={e=>e.currentTarget.style.background='#f5f3ff'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                      <p style={{ fontSize:10,color:'#94a3b8',margin:0,padding:'0 3px' }}>{pty.serial}</p>
                      <div style={{ padding:'0 4px' }}>
                        <p style={{ fontSize:12,fontWeight:700,color:'#0f172a',margin:0 }}>{pty.party_name}</p>
                        <div style={{ display:'flex',alignItems:'center',gap:5 }}>
                          <span style={{ fontSize:8,fontWeight:800,padding:'1px 6px',borderRadius:12,background:`${ptc}18`,color:ptc,textTransform:'uppercase' }}>{pty.party_type}</span>
                          <button onClick={e=>{e.stopPropagation();setExpanded(p=>({...p,[pty.party_id]:!isExp}));}} style={{ fontSize:9,color:COLOR,background:'none',border:'none',cursor:'pointer',padding:0,fontWeight:700 }}>
                            {isExp?'▲':`▼ ${pty.site_breakdown?.length||0} site(s)`}
                          </button>
                        </div>
                      </div>
                      <p style={{ fontSize:11,fontWeight:700,color:'#7c3aed',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(pty.bill_total)}</p>
                      <p style={{ fontSize:11,fontWeight:700,color:'#0891b2',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(pty.pay_total)}</p>
                      <p style={{ fontSize:11,fontWeight:800,color:pty.status<0?'#dc2626':pty.status>0?'#059669':'#94a3b8',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(pty.status)}</p>
                      <div style={{ padding:'0 3px' }}><RemarksTagC r={pty.remarks}/></div>
                    </div>
                    {isExp&&(pty.site_breakdown||[]).map((sr,ri)=>(
                      <div key={sr.site_id} style={{ display:'grid',gridTemplateColumns:'30px 1fr 105px 105px 105px 70px',gap:2,padding:'7px 14px',alignItems:'center',background:ri%2===0?'#f8fafc':'#fff',borderTop:'1px solid #f1f5f9' }}>
                        <p style={{ fontSize:8,color:'#cbd5e1',margin:0 }}>↳</p>
                        <p style={{ fontSize:10,color:'#475569',margin:0,padding:'0 4px',fontStyle:'italic' }}>{sr.site_name}</p>
                        <p style={{ fontSize:10,color:'#7c3aed',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sr.bill_total)}</p>
                        <p style={{ fontSize:10,color:'#0891b2',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sr.pay_total)}</p>
                        <p style={{ fontSize:10,color:sr.status<0?'#dc2626':sr.status>0?'#059669':'#94a3b8',margin:0,textAlign:'right',padding:'0 3px' }}>{fmt(sr.status)}</p>
                        <div style={{ padding:'0 3px' }}><RemarksTagC r={sr.remarks}/></div>
                      </div>
                    ))}
                  </div>
                );
              })}
              <p style={{ textAlign:'center',fontSize:9,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.12em',padding:'12px 0 4px' }}>Status = Payment − Bill · Excludes transfer bills</p>
            </>
          )}
        </div>
      </div>
      {drill&&<DrillPanel drill={drill} onClose={()=>setDrill(null)} color={COLOR} titleKey="party_name" typeKey="party_type"/>}
    </div>
  );
};

// ── Loan Aggregate Modal (KPI #40) ────────────────────────────────────────────
const LoanAggregateModal = ({ kpi, onClose }) => {
  const loans = kpi?.loan_summaries || [];
  const [search, setSearch] = useState('');
  const filtered = loans.filter(l => !search || l.loan_name.toLowerCase().includes(search.toLowerCase()) || l.lender_name.toLowerCase().includes(search.toLowerCase()));
  const fmt = v => v === 0 ? '₹0.00' : (v < 0 ? `-₹${Math.abs(v).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}` : `₹${v.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`);
  const pct = (a, b) => b > 0 ? (a/b*100).toFixed(1)+'%' : '—';

  const totalOutstanding = loans.reduce((s,l)=>s+l.principal_outstanding,0);
  const totalDue         = loans.reduce((s,l)=>s+l.interest_due_unpaid,0);
  const totalAccrued     = loans.reduce((s,l)=>s+l.total_interest_accrued,0);

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <div data-fs-panel="" onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:680,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>

        {/* Header */}
        <div style={{background:'linear-gradient(135deg,#78350f,#b45309,#d97706)',padding:'18px 20px 14px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:10}}>
            <div style={{display:'flex',alignItems:'center',gap:10}}>
              <span style={{fontSize:22}}>🏦</span>
              <div>
                <p style={{fontSize:14,fontWeight:900,color:'#fff',margin:0}}>Loan Aggregate Report</p>
                <p style={{fontSize:10,color:'rgba(255,255,255,0.5)',margin:'2px 0 0'}}>KPI #40 · {filtered.length} active loan{filtered.length!==1?'s':''}</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="company-popup-fullscreen-4" /><button onClick={onClose} style={{padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer'}}><X style={{width:16,height:16,color:'#fff'}}/></button></div>
          </div>

          {/* Summary strip */}
          <div style={{display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:8,marginBottom:10}}>
            {[['Total Loans',loans.length,'#fff'],['Outstanding',fmt(totalOutstanding),'#fde68a'],['Int Due',fmt(totalDue),'#fca5a5']].map(([l,v,c],i)=>(
              <div key={i} style={{background:'rgba(255,255,255,0.10)',borderRadius:10,padding:'8px 10px'}}>
                <p style={{fontSize:9,color:'rgba(255,255,255,0.5)',textTransform:'uppercase',letterSpacing:'0.08em',margin:'0 0 3px'}}>{l}</p>
                <p style={{fontSize:13,fontWeight:900,color:c,margin:0}}>{v}</p>
              </div>
            ))}
          </div>

          {/* Search */}
          <div style={{display:'flex',alignItems:'center',gap:8,background:'rgba(255,255,255,0.12)',borderRadius:9,padding:'6px 12px',border:'1px solid rgba(255,255,255,0.2)'}}>
            <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search loan or lender…" style={{background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:12,flex:1}}/>
            {search&&<button onClick={()=>setSearch('')} style={{background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:14}}>×</button>}
          </div>
          <div style={{width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'10px auto 0'}}/>
        </div>

        {/* Loan cards */}
        <div style={{flex:1,overflowY:'auto',padding:'12px 16px',display:'flex',flexDirection:'column',gap:14}}>
          {filtered.length===0&&<p style={{textAlign:'center',color:'#94a3b8',fontSize:13,padding:32}}>No loans found</p>}

          {filtered.map((loan,li)=>{
            const GRAD = ['linear-gradient(145deg,#fffbeb,#fef3c7)','linear-gradient(145deg,#f0fdfa,#ccfbf1)','linear-gradient(145deg,#eff6ff,#dbeafe)','linear-gradient(145deg,#f5f3ff,#ede9fe)'];
            const ACCENTS = ['#b45309','#0d9488','#2563eb','#7c3aed'];
            const SHADOWS = ['180,83,9','13,148,136','37,99,235','124,58,237'];
            const acc = ACCENTS[li%ACCENTS.length];
            const shd = SHADOWS[li%SHADOWS.length];
            const isOverdue = loan.interest_due_unpaid > 0;

            const rows12 = [
              {l:'Loan No.',         v:loan.loan_no,                         c:'#475569'},
              {l:'Lender',           v:`${loan.lender_name} (${loan.lender_type})`, c:'#0f172a'},
              {l:'Start Date',       v:loan.start_date,                      c:'#475569'},
              {l:'Interest Rate',    v:`${loan.interest_rate}% p.a.`,        c:acc},
              {l:'Frequency',        v:loan.interest_frequency,              c:'#475569'},
              {l:'Principal',        v:fmt(loan.principal_amount),           c:'#0f172a'},
              {l:'Disbursed',        v:fmt(loan.principal_disbursed),        c:'#2563eb'},
              {l:'Outstanding',      v:fmt(loan.principal_outstanding),      c:'#dc2626'},
              {l:'Interest Accrued', v:fmt(loan.total_interest_accrued),     c:acc},
              {l:'Interest Due',     v:fmt(loan.interest_due_unpaid),        c: isOverdue?'#dc2626':'#059669'},
              {l:'Interest Paid',    v:fmt(loan.interest_paid_total),        c:'#059669'},
              {l:'Next Due Date',    v:loan.next_due_date||'—',              c: isOverdue?'#dc2626':'#475569'},
            ];

            return (
              <div key={loan.loan_id} style={{
                borderRadius:16,background:GRAD[li%GRAD.length],
                borderTop:'1.5px solid rgba(255,255,255,0.9)',
                borderLeft:'1px solid rgba(255,255,255,0.7)',
                borderRight:'1px solid rgba(255,255,255,0.3)',
                borderBottom:`3px solid rgba(${shd},0.20)`,
                boxShadow:`0 4px 12px rgba(${shd},0.10),0 8px 24px rgba(${shd},0.07),0 1px 0 rgba(255,255,255,0.9) inset`,
                overflow:'hidden',
              }}>
                {/* Card header */}
                <div style={{padding:'14px 16px 10px',borderBottom:`1px solid rgba(${shd},0.10)`}}>
                  <div style={{display:'flex',alignItems:'flex-start',justifyContent:'space-between'}}>
                    <div style={{display:'flex',alignItems:'center',gap:10}}>
                      <div style={{width:36,height:36,borderRadius:10,background:`linear-gradient(135deg,${acc},rgba(${shd},0.7))`,display:'flex',alignItems:'center',justifyContent:'center',fontSize:16,flexShrink:0,boxShadow:`0 4px 10px rgba(${shd},0.3)`}}>🏦</div>
                      <div>
                        <p style={{fontSize:13,fontWeight:900,color:'#0f172a',margin:0}}>{loan.loan_name}</p>
                        <p style={{fontSize:10,color:'#64748b',margin:'2px 0 0'}}>{loan.lender_name} · {loan.interest_rate}% p.a. {loan.interest_frequency}</p>
                      </div>
                    </div>
                    <div style={{textAlign:'right'}}>
                      {isOverdue&&<span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'#fef2f2',color:'#dc2626',border:'1px solid #fecaca',display:'block',marginBottom:4}}>INTEREST DUE</span>}
                      <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'#f0fdf4',color:'#059669',border:'1px solid #bbf7d0'}}>{loan.status.toUpperCase()}</span>
                    </div>
                  </div>
                </div>

                {/* 12 data grid */}
                <div style={{padding:'12px 16px',display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:'10px 12px'}}>
                  {rows12.map((row,ri)=>(
                    <div key={ri} style={ri<9?{paddingBottom:8,borderBottom:`1px solid rgba(${shd},0.08)`}:{}}>
                      <p style={{fontSize:9,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.08em',margin:'0 0 2px',fontWeight:600}}>{row.l}</p>
                      <p style={{fontSize:11,fontWeight:800,color:row.c,margin:0,lineHeight:1.3}}>{row.v}</p>
                    </div>
                  ))}
                </div>

                {/* Progress bar: interest paid vs accrued */}
                {loan.total_interest_accrued > 0 && (
                  <div style={{padding:'0 16px 12px'}}>
                    <div style={{display:'flex',justifyContent:'space-between',marginBottom:4}}>
                      <p style={{fontSize:9,color:'#94a3b8',margin:0}}>Interest paid vs accrued</p>
                      <p style={{fontSize:9,fontWeight:700,color:acc,margin:0}}>{pct(loan.interest_paid_total, loan.total_interest_accrued)}</p>
                    </div>
                    <div style={{height:5,borderRadius:3,background:`rgba(${shd},0.12)`,overflow:'hidden'}}>
                      <div style={{height:'100%',width:pct(loan.interest_paid_total, loan.total_interest_accrued),borderRadius:3,background:`linear-gradient(90deg,${acc},rgba(${shd},0.6))`,transition:'width 0.6s'}}/>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
          <p style={{textAlign:'center',fontSize:9,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.12em',paddingBottom:4}}>Active loans · Loan Module v2</p>
        </div>
      </div>
    </div>
  );
};

// ── Expense Aggregate Modal (KPI #41) ─────────────────────────────────────────
const ExpenseAggregateModal = ({ kpi, onClose }) => {
  const eb = kpi?.expense_breakdown || {};
  const fmt = v => v===0?'₹0.00':(v<0?`-₹${Math.abs(v).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`:`₹${v.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}`);
  const total = eb.total || 0;
  const pct = v => total > 0 ? (v/total*100).toFixed(1) : '0.0';

  const categories = [
    {no:2, label:'Bills (Excl. Transfer)',        sub:'Site-to-site transfer bills excluded · all active sites',  value:eb.bills||0,                  color:'#7c3aed', shadow:'124,58,237',  bg:'linear-gradient(145deg,#f5f3ff,#ede9fe)', icon:'🧾'},
    {no:3, label:'Payments — Non-Supplier',       sub:'Contractor, labour, staff etc. · supplier excluded (in bills)', value:eb.payments_non_supplier||0,  color:'#0891b2', shadow:'8,145,178',  bg:'linear-gradient(145deg,#f0f9ff,#e0f2fe)', icon:'💸'},
    {no:4, label:'P2 Commission',                 sub:'Active P2 deals · commission_amount',                       value:eb.p2_commission||0,          color:'#ca8a04', shadow:'202,138,4',  bg:'linear-gradient(145deg,#fefce8,#fef9c3)', icon:'🤝'},
    {no:5, label:'Interest Accrued',              sub:'Active loans · accrual basis · period_end in range',        value:eb.interest||0,               color:'#b45309', shadow:'180,83,9',   bg:'linear-gradient(145deg,#fffbeb,#fef3c7)', icon:'🏦'},
    {no:6, label:'Daily Kharch',                  sub:'Daily expense entries · non-salary · all active sites',     value:eb.daily_kharch||0,           color:'#ea580c', shadow:'234,88,12',  bg:'linear-gradient(145deg,#fff7ed,#ffedd5)', icon:'📋'},
    {no:7, label:'Wallet / Roznamcha',            sub:'Roznamcha expense entries · all active sites',              value:eb.wallet||0,                 color:'#0d9488', shadow:'13,148,136', bg:'linear-gradient(145deg,#f0fdfa,#ccfbf1)', icon:'👛'},
    {no:8, label:'Salary Expense',                sub:'Salary di + Salary TDS jama · all staff · in period',              value:eb.salary||0,                 color:'#059669', shadow:'5,150,105',  bg:'linear-gradient(145deg,#f0fdf4,#dcfce7)', icon:'👷'},
  ];

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <div data-fs-panel="" onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:680,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>

        {/* Header with total */}
        <div style={{background:'linear-gradient(135deg,#7f1d1d,#dc2626,#ef4444)',padding:'18px 20px 14px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:10}}>
            <div style={{display:'flex',alignItems:'center',gap:10}}>
              <span style={{fontSize:22}}>📊</span>
              <div>
                <p style={{fontSize:14,fontWeight:900,color:'#fff',margin:0}}>Aggregate All Expense</p>
                <p style={{fontSize:10,color:'rgba(255,255,255,0.5)',margin:'2px 0 0'}}>KPI #41 · {eb.period?.from} → {eb.period?.to}</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="company-popup-fullscreen-5" /><button onClick={onClose} style={{padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer'}}><X style={{width:16,height:16,color:'#fff'}}/></button></div>
          </div>

          {/* Total Expense — hero */}
          <div style={{background:'rgba(255,255,255,0.12)',borderRadius:14,padding:'14px 16px',border:'1px solid rgba(255,255,255,0.2)',marginBottom:10}}>
            <p style={{fontSize:10,color:'rgba(255,255,255,0.6)',textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 4px'}}>1. Total Expense (Sum of 2 to 8)</p>
            <p style={{fontSize:26,fontWeight:900,color:'#fff',margin:0,letterSpacing:'-0.02em'}}>{fmt(total)}</p>
            <p style={{fontSize:10,color:'rgba(255,255,255,0.4)',margin:'4px 0 0'}}>Bills + Payments + P2 + Interest + Kharch + Wallet + Salary</p>
          </div>
          <div style={{width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'0 auto'}}/>
        </div>

        {/* Expense category cards */}
        <div style={{flex:1,overflowY:'auto',padding:'12px 16px',display:'flex',flexDirection:'column',gap:10}}>
          {categories.map(cat=>(
            <div key={cat.no} style={{
              borderRadius:14,background:cat.bg,
              borderTop:'1.5px solid rgba(255,255,255,0.9)',
              borderLeft:'1px solid rgba(255,255,255,0.7)',
              borderRight:'1px solid rgba(255,255,255,0.3)',
              borderBottom:`3px solid rgba(${cat.shadow},0.18)`,
              boxShadow:`0 4px 10px rgba(${cat.shadow},0.09),0 1px 0 rgba(255,255,255,0.9) inset`,
              padding:'12px 14px',
            }}>
              <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
                <div style={{display:'flex',alignItems:'center',gap:8}}>
                  <span style={{fontSize:18}}>{cat.icon}</span>
                  <div>
                    <p style={{fontSize:12,fontWeight:800,color:'#0f172a',margin:0}}>{cat.no}. {cat.label}</p>
                    <p style={{fontSize:9,color:'#94a3b8',margin:'2px 0 0'}}>{cat.sub}</p>
                  </div>
                </div>
                <div style={{textAlign:'right'}}>
                  <p style={{fontSize:16,fontWeight:900,color:cat.color,margin:0,letterSpacing:'-0.01em'}}>{fmt(cat.value)}</p>
                  <p style={{fontSize:9,color:'#94a3b8',margin:'2px 0 0'}}>{pct(cat.value)}% of total</p>
                </div>
              </div>
              {/* Progress bar */}
              <div style={{height:5,borderRadius:3,background:`rgba(${cat.shadow},0.10)`,overflow:'hidden'}}>
                <div style={{height:'100%',width:`${Math.min(100,parseFloat(pct(cat.value)))}%`,borderRadius:3,background:`linear-gradient(90deg,${cat.color},rgba(${cat.shadow},0.5))`,transition:'width 0.7s'}}/>
              </div>
            </div>
          ))}

          {/* Grand reconciliation */}
          <div style={{borderRadius:14,background:'#0f172a',padding:'14px 16px',border:'2px solid #1e293b'}}>
            <p style={{fontSize:9,color:'rgba(255,255,255,0.4)',textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 6px'}}>Reconciliation Check</p>
            <div style={{display:'flex',justifyContent:'space-between',alignItems:'center'}}>
              <p style={{fontSize:11,color:'rgba(255,255,255,0.6)',margin:0,fontFamily:'monospace'}}>
                Sum(2→8) = {fmt(categories.reduce((s,c)=>s+c.value,0))}
              </p>
              <span style={{fontSize:10,fontWeight:800,padding:'3px 10px',borderRadius:20,
                background: Math.abs(categories.reduce((s,c)=>s+c.value,0)-total)<1?'rgba(5,150,105,0.2)':'rgba(220,38,38,0.2)',
                color: Math.abs(categories.reduce((s,c)=>s+c.value,0)-total)<1?'#34d399':'#f87171',
                border: Math.abs(categories.reduce((s,c)=>s+c.value,0)-total)<1?'1px solid rgba(52,211,153,0.3)':'1px solid rgba(248,113,133,0.3)'}}>
                {Math.abs(categories.reduce((s,c)=>s+c.value,0)-total)<1?'✅ MATCHES TOTAL':'❌ MISMATCH'}
              </span>
            </div>
          </div>

          {/* 9th info card — excluded supplier payments */}
          {(eb.supplier_payments_excl||0) > 0 && (
            <div style={{borderRadius:14,background:'linear-gradient(145deg,#f8fafc,#f1f5f9)',border:'1.5px dashed #cbd5e1',padding:'12px 14px'}}>
              <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:6}}>
                <div style={{display:'flex',alignItems:'center',gap:8}}>
                  <span style={{fontSize:16}}>ℹ️</span>
                  <div>
                    <p style={{fontSize:12,fontWeight:800,color:'#475569',margin:0}}>Supplier Payments (Info Only)</p>
                    <p style={{fontSize:9,color:'#94a3b8',margin:'2px 0 0'}}>Excluded from Total Expense — already counted in Bills above</p>
                  </div>
                </div>
                <p style={{fontSize:15,fontWeight:900,color:'#64748b',margin:0}}>{fmt(eb.supplier_payments_excl)}</p>
              </div>
              <div style={{height:4,borderRadius:2,background:'#e2e8f0',overflow:'hidden'}}>
                <div style={{height:'100%',width:'100%',borderRadius:2,background:'repeating-linear-gradient(90deg,#94a3b8 0,#94a3b8 8px,transparent 8px,transparent 16px)'}}/>
              </div>
              <p style={{fontSize:9,color:'#94a3b8',margin:'6px 0 0',textAlign:'center',fontStyle:'italic'}}>Supplier payments are the cash settlement of supplier bills — showing both would double-count the expense</p>
            </div>
          )}
          <p style={{textAlign:'center',fontSize:9,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.12em',paddingBottom:4}}>All active sites · {eb.period?.from} – {eb.period?.to}</p>
        </div>
      </div>
    </div>
  );
};


const PartyAggModal = ({ onClose, period }) => {
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [search,  setSearch]  = useState('');
  const [selPT,   setSelPT]   = useState('all');
  const [drill,   setDrill]   = useState(null);
  const [expanded, setExpanded] = useState({}); // { partyTypeKey: bool }

  useEffect(() => {
    const a = axios.create({ baseURL: '' });
    a.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
    const params = period ? `?date_from=${period.from}&date_to=${period.to}` : '';
    a.get(`/api/simple-reports/company/party-individual-aggregate${params}`)
      .then(r => {
        setData(r.data);
        // Expand all by default
        const exp = {};
        (r.data?.party_types || []).forEach(pt => { exp[pt.party_type] = true; });
        setExpanded(exp);
      })
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [period]);

  const fmt = v => {
    if (v === 0) return '₹0.00';
    const abs = Math.abs(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return v < 0 ? `-₹${abs}` : `₹${abs}`;
  };

  const RTag = ({ r }) => {
    const m = { DUE: ['#fef2f2','#dc2626','#fecaca'], ADVANCE: ['#f0fdf4','#059669','#bbf7d0'], SETTLED: ['#f8fafc','#64748b','#e2e8f0'] };
    const [bg, txt, bdr] = m[r] || m.SETTLED;
    return <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: bg, color: txt, border: `1px solid ${bdr}`, letterSpacing: '0.06em' }}>{r}</span>;
  };

  const filteredTypes = (data?.party_types || [])
    .filter(pt => selPT === 'all' || pt.party_type === selPT)
    .map(pt => ({
      ...pt,
      individuals: pt.individuals.filter(ind =>
        !search || ind.party_name.toLowerCase().includes(search.toLowerCase())
      ),
    }))
    .filter(pt => pt.individuals.length > 0);

  const allTypes = data?.party_types?.map(pt => pt.party_type) || [];

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 9999, background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }}
      onClick={onClose}>
      <div data-fs-panel="" onClick={e => e.stopPropagation()} style={{
        width: '100%', maxWidth: 680, margin: '0 auto', maxHeight: '94vh',
        background: '#f8fafc', borderRadius: '24px 24px 0 0',
        display: 'flex', flexDirection: 'column', overflow: 'hidden',
        boxShadow: '0 -8px 48px rgba(0,0,0,0.2)',
        animation: 'slideUp 0.28s cubic-bezier(.4,0,.2,1)',
      }}>
        {/* ── Header ── */}
        <div style={{ background: 'linear-gradient(135deg,#1e1b4b,#312e81)', padding: '18px 20px 14px', flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <span style={{ fontSize: 20 }}>👥</span>
              <div>
                <p style={{ fontSize: 14, fontWeight: 900, color: '#fff', margin: 0 }}>Individual Aggregate Report</p>
                <p style={{ fontSize: 10, color: 'rgba(255,255,255,0.5)', margin: '2px 0 0', letterSpacing: '0.08em' }}>
                  KPI #35 · {data?.period?.from} → {data?.period?.to} · All Party Types
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="company-popup-fullscreen-6" /><button onClick={onClose} style={{ padding: 8, borderRadius: 10, background: 'rgba(255,255,255,0.12)', border: 'none', cursor: 'pointer' }}>
              <X style={{ width: 16, height: 16, color: '#fff' }} />
            </button></div>
          </div>

          {/* Search + Party type filter */}
          <div style={{ display: 'flex', gap: 8, marginBottom: 10 }}>
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: 8, background: 'rgba(255,255,255,0.12)', borderRadius: 10, padding: '7px 12px', border: '1px solid rgba(255,255,255,0.2)' }}>
              <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
              <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search party name…"
                style={{ background: 'transparent', border: 'none', outline: 'none', color: '#fff', fontSize: 12, flex: 1 }} />
              {search && <button onClick={() => setSearch('')} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'rgba(255,255,255,0.6)', fontSize: 14 }}>×</button>}
            </div>
            <select value={selPT} onChange={e => setSelPT(e.target.value)}
              style={{ background: 'rgba(255,255,255,0.12)', border: '1px solid rgba(255,255,255,0.2)', borderRadius: 10, color: '#fff', fontSize: 11, fontWeight: 700, padding: '7px 10px', outline: 'none', cursor: 'pointer' }}>
              <option value="all" style={{ background: '#1e1b4b' }}>All Types</option>
              {allTypes.map(pt => <option key={pt} value={pt} style={{ background: '#1e1b4b' }}>{pt.charAt(0).toUpperCase() + pt.slice(1)}</option>)}
            </select>
          </div>

          {/* Party type chips */}
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            {allTypes.map(pt => {
              const s = getPTStyle(pt);
              return (
                <button key={pt} onClick={() => setSelPT(selPT === pt ? 'all' : pt)}
                  style={{ fontSize: 9, fontWeight: 800, padding: '3px 10px', borderRadius: 20, border: `1px solid ${selPT === pt ? s.color : 'rgba(255,255,255,0.25)'}`, background: selPT === pt ? s.color : 'rgba(255,255,255,0.1)', color: selPT === pt ? '#fff' : 'rgba(255,255,255,0.7)', cursor: 'pointer', letterSpacing: '0.06em', textTransform: 'uppercase' }}>
                  {s.icon} {pt}
                </button>
              );
            })}
          </div>
          <div style={{ width: 36, height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.2)', margin: '12px auto 0' }} />
        </div>

        {/* ── Column header ── */}
        <div style={{ background: '#1e1b4b', padding: '8px 16px', flexShrink: 0 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '32px 1fr 100px 100px 100px 72px', gap: 2 }}>
            {['#', 'Party / Site', 'Bill Value', 'Paid', 'Status', 'Remark'].map((h, i) => (
              <p key={i} style={{ fontSize: 9, fontWeight: 800, color: 'rgba(255,255,255,0.7)', textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0, textAlign: i > 1 && i < 5 ? 'right' : 'left', padding: '0 4px' }}>{h}</p>
            ))}
          </div>
        </div>

        {/* ── Scrollable content ── */}
        <div style={{ flex: 1, overflowY: 'auto' }}>
          {loading && <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}><Loader2 style={{ width: 26, height: 26, color: '#312e81', animation: 'spin 1s linear infinite' }} /></div>}

          {!loading && data && (
            <div style={{ padding: '10px 14px' }}>
              {filteredTypes.length === 0 && (
                <p style={{ textAlign: 'center', color: '#94a3b8', fontSize: 13, padding: 32 }}>No matching parties</p>
              )}

              {filteredTypes.map(ptData => {
                const pts = getPTStyle(ptData.party_type);
                const isOpen = expanded[ptData.party_type] !== false;

                return (
                  <div key={ptData.party_type} style={{ marginBottom: 12 }}>
                    {/* Party Type Section Header */}
                    <div style={{ background: pts.bg, border: `1.5px solid ${pts.border}`, borderRadius: 12, padding: '10px 14px', display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer', marginBottom: isOpen ? 0 : 0 }}
                      onClick={() => setExpanded(p => ({ ...p, [ptData.party_type]: !isOpen }))}>
                      <span style={{ fontSize: 16 }}>{pts.icon}</span>
                      <p style={{ fontSize: 13, fontWeight: 900, color: pts.color, margin: 0, flex: 1, textTransform: 'capitalize' }}>{ptData.party_type}</p>
                      <span style={{ fontSize: 10, color: '#94a3b8' }}>{ptData.individuals.length} individual{ptData.individuals.length !== 1 ? 's' : ''}</span>
                      <span style={{ fontSize: 14, color: pts.color, marginLeft: 4 }}>{isOpen ? '▼' : '▶'}</span>
                    </div>

                    {isOpen && (
                      <div style={{ border: `1px solid ${pts.border}`, borderTop: 'none', borderRadius: '0 0 12px 12px', overflow: 'hidden', marginBottom: 2 }}>

                        {/* Individuals */}
                        {ptData.individuals.map((ind, ii) => (
                          <div key={ind.party_id}>
                            {/* Individual name sub-header */}
                            <div style={{ background: `rgba(${pts.color.slice(1).match(/.{2}/g).map(x=>parseInt(x,16)).join(',')},0.06)`, padding: '7px 14px', display: 'flex', alignItems: 'center', gap: 8, borderTop: ii > 0 ? `1px solid ${pts.border}` : 'none' }}>
                              <div style={{ width: 22, height: 22, borderRadius: 6, background: pts.color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 10, fontWeight: 900, color: '#fff', flexShrink: 0 }}>
                                {ind.party_name.charAt(0).toUpperCase()}
                              </div>
                              <p style={{ fontSize: 11, fontWeight: 800, color: pts.color, margin: 0, flex: 1 }}>{ind.party_name}</p>
                              <span style={{ fontSize: 9, color: '#94a3b8' }}>{ind.rows.length} site{ind.rows.length !== 1 ? 's' : ''}</span>
                            </div>

                            {/* Site rows */}
                            {ind.rows.map((row, ri) => (
                              <div key={row.site_id}
                                onClick={() => setDrill({ partyName: ind.party_name, partyType: ptData.party_type, ...row })}
                                style={{
                                  display: 'grid', gridTemplateColumns: '32px 1fr 100px 100px 100px 72px', gap: 2,
                                  padding: '8px 14px', alignItems: 'center', cursor: 'pointer',
                                  background: ri % 2 === 0 ? '#fff' : '#fafafa',
                                  borderBottom: ri < ind.rows.length - 1 ? '1px solid #f1f5f9' : 'none',
                                }}
                                onMouseEnter={e => e.currentTarget.style.background = `rgba(${pts.color.slice(1).match(/.{2}/g).map(x=>parseInt(x,16)).join(',')},0.05)`}
                                onMouseLeave={e => e.currentTarget.style.background = ri % 2 === 0 ? '#fff' : '#fafafa'}
                              >
                                <p style={{ fontSize: 9, color: '#94a3b8', margin: 0, padding: '0 4px' }}>{row.serial}</p>
                                <div style={{ padding: '0 4px' }}>
                                  <p style={{ fontSize: 11, fontWeight: 600, color: '#475569', margin: 0 }}>{row.site_name}</p>
                                  <p style={{ fontSize: 9, color: '#94a3b8', margin: '1px 0 0' }}>tap for details →</p>
                                </div>
                                <p style={{ fontSize: 11, fontWeight: 700, color: '#7c3aed', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(row.bill_total)}</p>
                                <p style={{ fontSize: 11, fontWeight: 700, color: '#0891b2', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(row.pay_total)}</p>
                                <p style={{ fontSize: 11, fontWeight: 700, color: row.status < 0 ? '#dc2626' : row.status > 0 ? '#059669' : '#94a3b8', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(row.status)}</p>
                                <div style={{ padding: '0 4px' }}><RTag r={row.remarks} /></div>
                              </div>
                            ))}

                            {/* Individual subtotal */}
                            <div style={{ display: 'grid', gridTemplateColumns: '32px 1fr 100px 100px 100px 72px', gap: 2, padding: '7px 14px', alignItems: 'center', background: `rgba(${pts.color.slice(1).match(/.{2}/g).map(x=>parseInt(x,16)).join(',')},0.08)`, borderTop: '1.5px dashed ' + pts.border }}>
                              <p style={{ fontSize: 9, color: pts.color, margin: 0, fontWeight: 900, padding: '0 4px' }}>∑</p>
                              <p style={{ fontSize: 10, fontWeight: 800, color: pts.color, margin: 0, padding: '0 4px', textTransform: 'uppercase', letterSpacing: '0.07em' }}>{ind.party_name}</p>
                              <p style={{ fontSize: 11, fontWeight: 900, color: '#7c3aed', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(ind.subtotal.bill_total)}</p>
                              <p style={{ fontSize: 11, fontWeight: 900, color: '#0891b2', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(ind.subtotal.pay_total)}</p>
                              <p style={{ fontSize: 11, fontWeight: 900, color: ind.subtotal.status < 0 ? '#dc2626' : ind.subtotal.status > 0 ? '#059669' : '#94a3b8', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(ind.subtotal.status)}</p>
                              <div style={{ padding: '0 4px' }}><RTag r={ind.subtotal.remarks} /></div>
                            </div>
                          </div>
                        ))}

                        {/* Party type subtotal */}
                        <div style={{ display: 'grid', gridTemplateColumns: '32px 1fr 100px 100px 100px 72px', gap: 2, padding: '10px 14px', alignItems: 'center', background: pts.bg, borderTop: `2px solid ${pts.border}` }}>
                          <p style={{ fontSize: 12, color: pts.color, margin: 0, fontWeight: 900, padding: '0 4px' }}>Σ</p>
                          <p style={{ fontSize: 11, fontWeight: 900, color: pts.color, margin: 0, padding: '0 4px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>{ptData.party_type} Total</p>
                          <p style={{ fontSize: 11, fontWeight: 900, color: '#7c3aed', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(ptData.type_subtotal.bill_total)}</p>
                          <p style={{ fontSize: 11, fontWeight: 900, color: '#0891b2', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(ptData.type_subtotal.pay_total)}</p>
                          <p style={{ fontSize: 11, fontWeight: 900, color: ptData.type_subtotal.status < 0 ? '#dc2626' : ptData.type_subtotal.status > 0 ? '#059669' : '#94a3b8', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(ptData.type_subtotal.status)}</p>
                          <div style={{ padding: '0 4px' }}><RTag r={ptData.type_subtotal.remarks} /></div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}

              {/* Grand Total */}
              {data.grand_total && !search && selPT === 'all' && (
                <div style={{ marginTop: 8, borderRadius: 14, overflow: 'hidden', border: '2px solid #312e81' }}>
                  <div style={{ background: '#1e1b4b', padding: '8px 16px' }}>
                    <p style={{ fontSize: 11, fontWeight: 900, color: '#fff', margin: 0, textTransform: 'uppercase', letterSpacing: '0.12em' }}>Grand Total — All Parties</p>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '32px 1fr 100px 100px 100px 72px', gap: 2, padding: '12px 14px', alignItems: 'center', background: 'linear-gradient(90deg,#f5f3ff,#ede9fe)' }}>
                    <div />
                    <p style={{ fontSize: 11, fontWeight: 900, color: '#312e81', margin: 0, padding: '0 4px' }}>All Party Types · All Sites</p>
                    <p style={{ fontSize: 11, fontWeight: 900, color: '#7c3aed', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(data.grand_total.bill_total)}</p>
                    <p style={{ fontSize: 11, fontWeight: 900, color: '#0891b2', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(data.grand_total.pay_total)}</p>
                    <p style={{ fontSize: 12, fontWeight: 900, color: data.grand_total.status < 0 ? '#dc2626' : data.grand_total.status > 0 ? '#059669' : '#94a3b8', margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(data.grand_total.status)}</p>
                    <div style={{ padding: '0 4px' }}><RTag r={data.grand_total.remarks} /></div>
                  </div>
                </div>
              )}

              <p style={{ textAlign: 'center', fontSize: 9, color: '#cbd5e1', textTransform: 'uppercase', letterSpacing: '0.12em', padding: '14px 0 4px' }}>
                Status = Payment − Bill &nbsp;·&nbsp; Excludes site-to-site transfer bills
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Row drilldown */}
      {drill && (
        <div style={{ position: 'fixed', inset: 0, zIndex: 10000, background: 'rgba(15,23,42,0.6)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }}
          onClick={() => setDrill(null)}>
          <div data-fs-panel="" onClick={e => e.stopPropagation()} style={{
            width: '100%', maxWidth: 420, margin: '0 auto', maxHeight: '65vh',
            background: '#fff', borderRadius: '20px 20px 0 0', overflow: 'hidden',
            display: 'flex', flexDirection: 'column',
            animation: 'slideUp 0.22s cubic-bezier(.4,0,.2,1)',
          }}>
            {(() => {
              const dpts = getPTStyle(drill.partyType);
              return (
                <>
                  <div style={{ padding: '16px 20px 12px', background: dpts.bg, borderBottom: `1px solid ${dpts.border}` }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div>
                        <p style={{ fontSize: 11, fontWeight: 800, color: dpts.color, margin: '0 0 2px', textTransform: 'capitalize' }}>{dpts.icon} {drill.partyType}</p>
                        <p style={{ fontSize: 13, fontWeight: 900, color: '#0f172a', margin: '0 0 2px' }}>{drill.partyName}</p>
                        <p style={{ fontSize: 10, color: '#64748b', margin: 0 }}>{drill.site_name} · Row #{drill.serial}</p>
                      </div>
                      <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="dark" testId="company-popup-fullscreen-1" /><button onClick={() => setDrill(null)} style={{ padding: 6, borderRadius: 8, background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer' }}>
                        <X style={{ width: 14, height: 14, color: '#64748b' }} />
                      </button></div>
                    </div>
                    <div style={{ width: 32, height: 3, borderRadius: 2, background: 'rgba(0,0,0,0.1)', margin: '10px auto 0' }} />
                  </div>
                  <div style={{ overflowY: 'auto', padding: 16 }}>
                    {[
                      { label: 'Party Type',    value: drill.partyType?.charAt(0).toUpperCase() + drill.partyType?.slice(1), color: dpts.color },
                      { label: 'Individual',    value: drill.partyName,      color: '#0f172a' },
                      { label: 'Site',          value: drill.site_name,      color: '#475569' },
                      { label: 'Total Bill Value',      value: fmt(drill.bill_total), color: '#7c3aed' },
                      { label: 'Total Payments Made',   value: fmt(drill.pay_total),  color: '#0891b2' },
                      { label: 'Status (Paid − Billed)',value: fmt(drill.status),     color: drill.status < 0 ? '#dc2626' : drill.status > 0 ? '#059669' : '#94a3b8' },
                      { label: 'Remark',        value: drill.remarks,        color: drill.remarks === 'DUE' ? '#dc2626' : drill.remarks === 'ADVANCE' ? '#059669' : '#64748b' },
                    ].map((item, i) => (
                      <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '9px 12px', borderRadius: 10, background: i % 2 === 0 ? '#f8fafc' : '#fff', marginBottom: 5 }}>
                        <p style={{ fontSize: 11, color: '#64748b', fontWeight: 600, margin: 0 }}>{item.label}</p>
                        <p style={{ fontSize: 12, fontWeight: 800, color: item.color, margin: 0 }}>{item.value}</p>
                      </div>
                    ))}
                    <div style={{ padding: '10px 12px', borderRadius: 10, background: dpts.bg, border: `1px solid ${dpts.border}`, marginTop: 6 }}>
                      <p style={{ fontSize: 10, color: dpts.color, fontWeight: 700, margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Reconciliation</p>
                      <p style={{ fontFamily: 'monospace', fontSize: 11, color: '#475569', margin: 0, lineHeight: 1.7 }}>
                        Status = {fmt(drill.pay_total)} (paid) − {fmt(drill.bill_total)} (billed) = {fmt(drill.status)}
                      </p>
                    </div>
                  </div>
                </>
              );
            })()}
          </div>
        </div>
      )}
    </div>
  );
};


const SupplierAggModal = ({ onClose, period }) => {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch]   = useState('');
  const [drill, setDrill]     = useState(null); // { supplierName, siteName, row }

  useEffect(() => {
    const api2 = axios.create({ baseURL: '' });
    api2.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
    const params = period ? `?date_from=${period.from}&date_to=${period.to}` : '';
    api2.get(`/api/simple-reports/company/supplier-aggregate${params}`)
      .then(r => setData(r.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [period]);

  const fmt = v => {
    if (v === 0) return '₹0.00';
    const abs = Math.abs(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return v < 0 ? `-₹${abs}` : `₹${abs}`;
  };

  const filtered = data?.suppliers?.filter(s =>
    !search || s.supplier_name.toLowerCase().includes(search.toLowerCase())
  ) || [];

  const colW  = [36, 0, 110, 110, 110, 76]; // px widths; 0 = flex
  const hdBg  = '#0f766e';
  const hdTxt = '#fff';

  const RemarksTag = ({ r }) => {
    const map = { DUE: ['#fef2f2','#dc2626','#fecaca'], ADVANCE: ['#f0fdf4','#059669','#bbf7d0'], SETTLED: ['#f8fafc','#64748b','#e2e8f0'] };
    const [bg, txt, bdr] = map[r] || map.SETTLED;
    return <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: bg, color: txt, border: `1px solid ${bdr}`, letterSpacing: '0.06em' }}>{r}</span>;
  };

  const ColHd = ({ children, right }) => (
    <div style={{ fontSize: 9, fontWeight: 800, color: hdTxt, textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: right ? 'right' : 'left', padding: '0 6px' }}>
      {children}
    </div>
  );

  const Cell = ({ children, right, bold, color, small }) => (
    <div style={{ fontSize: small ? 9 : 11, fontWeight: bold ? 800 : 500, color: color || '#1e293b', textAlign: right ? 'right' : 'left', padding: '0 6px', lineHeight: 1.3 }}>
      {children}
    </div>
  );

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 9999, background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }}
      onClick={onClose}>
      <div data-fs-panel="" onClick={e => e.stopPropagation()} style={{
        width: '100%', maxWidth: 680, margin: '0 auto', maxHeight: '94vh',
        background: '#f8fafc', borderRadius: '24px 24px 0 0',
        display: 'flex', flexDirection: 'column', overflow: 'hidden',
        boxShadow: '0 -8px 48px rgba(0,0,0,0.2)',
        animation: 'slideUp 0.28s cubic-bezier(.4,0,.2,1)',
      }}>

        {/* Header */}
        <div style={{ background: 'linear-gradient(135deg,#0f766e,#0891b2)', padding: '18px 20px 14px', flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <span style={{ fontSize: 20 }}>🏭</span>
              <div>
                <p style={{ fontSize: 14, fontWeight: 900, color: '#fff', margin: 0 }}>Supplier Aggregate Report</p>
                <p style={{ fontSize: 10, color: 'rgba(255,255,255,0.6)', margin: '2px 0 0', letterSpacing: '0.08em' }}>
                  KPI #34 · {data?.period?.from} → {data?.period?.to} · {filtered.length} suppliers
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="company-popup-fullscreen-7" /><button onClick={onClose} style={{ padding: 8, borderRadius: 10, background: 'rgba(255,255,255,0.15)', border: 'none', cursor: 'pointer' }}>
              <X style={{ width: 16, height: 16, color: '#fff' }} />
            </button></div>
          </div>
          {/* Search */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, background: 'rgba(255,255,255,0.15)', borderRadius: 10, padding: '7px 12px', border: '1px solid rgba(255,255,255,0.25)' }}>
            <svg width="13" height="13" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.7)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            <input value={search} onChange={e => setSearch(e.target.value)}
              placeholder="Search supplier…"
              style={{ background: 'transparent', border: 'none', outline: 'none', color: '#fff', fontSize: 12, fontWeight: 500, flex: 1, '::placeholder': { color: 'rgba(255,255,255,0.5)' } }} />
            {search && <button onClick={() => setSearch('')} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'rgba(255,255,255,0.7)', fontSize: 14, lineHeight: 1 }}>×</button>}
          </div>
          {/* Drag handle */}
          <div style={{ width: 36, height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.25)', margin: '12px auto 0' }} />
        </div>

        {/* Content */}
        <div style={{ flex: 1, overflowY: 'auto' }}>
          {loading && (
            <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
              <Loader2 style={{ width: 28, height: 28, color: '#0f766e', animation: 'spin 1s linear infinite' }} />
            </div>
          )}

          {!loading && data && (
            <div style={{ padding: '12px 16px' }}>
              {/* Sticky col headers */}
              <div style={{ position: 'sticky', top: 0, zIndex: 10, background: hdBg, borderRadius: 12, padding: '10px 8px', display: 'grid', gridTemplateColumns: '36px 1fr 110px 110px 110px 76px', gap: 2, marginBottom: 10 }}>
                <ColHd>#</ColHd>
                <ColHd>Supplier / Site</ColHd>
                <ColHd right>Bill Value</ColHd>
                <ColHd right>Paid</ColHd>
                <ColHd right>Status</ColHd>
                <ColHd>Remark</ColHd>
              </div>

              {/* Supplier sections */}
              {filtered.length === 0 && (
                <p style={{ textAlign: 'center', color: '#94a3b8', fontSize: 13, padding: 32 }}>No suppliers found</p>
              )}

              {filtered.map((sup, si) => (
                <div key={sup.supplier_id} style={{ marginBottom: 10 }}>
                  {/* Supplier name header band */}
                  <div style={{ background: 'linear-gradient(90deg,#f0fdfa,#e6fffa)', border: '1px solid #ccfbf1', borderRadius: '10px 10px 0 0', padding: '8px 14px', display: 'flex', alignItems: 'center', gap: 8 }}>
                    <div style={{ width: 26, height: 26, borderRadius: 7, background: '#0f766e', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 900, color: '#fff', flexShrink: 0 }}>
                      {sup.supplier_name.charAt(0).toUpperCase()}
                    </div>
                    <p style={{ fontSize: 12, fontWeight: 800, color: '#0f766e', margin: 0 }}>{sup.supplier_name}</p>
                    <span style={{ fontSize: 9, color: '#94a3b8', marginLeft: 'auto' }}>{sup.rows.length} site{sup.rows.length !== 1 ? 's' : ''}</span>
                  </div>

                  {/* Site rows */}
                  <div style={{ border: '1px solid #e2e8f0', borderTop: 'none', borderRadius: '0 0 10px 10px', overflow: 'hidden' }}>
                    {sup.rows.map((row, ri) => (
                      <div key={row.site_id}
                        onClick={() => setDrill({ supplierName: sup.supplier_name, ...row })}
                        style={{
                          display: 'grid', gridTemplateColumns: '36px 1fr 110px 110px 110px 76px', gap: 2,
                          padding: '9px 8px', alignItems: 'center', cursor: 'pointer',
                          background: ri % 2 === 0 ? '#fff' : '#fafafa',
                          borderBottom: ri < sup.rows.length - 1 ? '1px solid #f1f5f9' : 'none',
                          transition: 'background 0.15s',
                        }}
                        onMouseEnter={e => e.currentTarget.style.background = '#f0fdfa'}
                        onMouseLeave={e => e.currentTarget.style.background = ri % 2 === 0 ? '#fff' : '#fafafa'}
                      >
                        <Cell small color="#94a3b8">{row.serial}</Cell>
                        <div style={{ padding: '0 6px' }}>
                          <p style={{ fontSize: 11, fontWeight: 600, color: '#475569', margin: 0 }}>{row.site_name}</p>
                          <p style={{ fontSize: 9, color: '#94a3b8', margin: '1px 0 0' }}>tap for details →</p>
                        </div>
                        <Cell right bold color="#7c3aed">{fmt(row.bill_total)}</Cell>
                        <Cell right bold color="#0891b2">{fmt(row.pay_total)}</Cell>
                        <Cell right bold color={row.status < 0 ? '#dc2626' : row.status > 0 ? '#059669' : '#94a3b8'}>{fmt(row.status)}</Cell>
                        <div style={{ padding: '0 6px' }}><RemarksTag r={row.remarks} /></div>
                      </div>
                    ))}

                    {/* Supplier subtotal */}
                    <div style={{
                      display: 'grid', gridTemplateColumns: '36px 1fr 110px 110px 110px 76px', gap: 2,
                      padding: '9px 8px', alignItems: 'center',
                      background: 'linear-gradient(90deg,#f0fdf4,#fafafa)',
                      borderTop: '2px solid #d1fae5',
                    }}>
                      <Cell small color="#059669">∑</Cell>
                      <div style={{ padding: '0 6px' }}>
                        <p style={{ fontSize: 10, fontWeight: 800, color: '#059669', margin: 0, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Subtotal</p>
                      </div>
                      <Cell right bold color="#7c3aed">{fmt(sup.subtotal.bill_total)}</Cell>
                      <Cell right bold color="#0891b2">{fmt(sup.subtotal.pay_total)}</Cell>
                      <Cell right bold color={sup.subtotal.status < 0 ? '#dc2626' : sup.subtotal.status > 0 ? '#059669' : '#94a3b8'}>{fmt(sup.subtotal.status)}</Cell>
                      <div style={{ padding: '0 6px' }}><RemarksTag r={sup.subtotal.remarks} /></div>
                    </div>
                  </div>
                </div>
              ))}

              {/* Grand Total */}
              {data.grand_total && !search && (
                <div style={{ marginTop: 8, borderRadius: 14, overflow: 'hidden', border: '2px solid #0f766e' }}>
                  <div style={{ background: '#0f766e', padding: '8px 16px' }}>
                    <p style={{ fontSize: 11, fontWeight: 900, color: '#fff', margin: 0, textTransform: 'uppercase', letterSpacing: '0.12em' }}>Grand Total</p>
                  </div>
                  <div style={{
                    display: 'grid', gridTemplateColumns: '36px 1fr 110px 110px 110px 76px', gap: 2,
                    padding: '12px 8px', alignItems: 'center', background: '#f0fdfa',
                  }}>
                    <div />
                    <Cell bold color="#0f766e">All Suppliers · All Sites</Cell>
                    <Cell right bold color="#7c3aed">{fmt(data.grand_total.bill_total)}</Cell>
                    <Cell right bold color="#0891b2">{fmt(data.grand_total.pay_total)}</Cell>
                    <Cell right bold color={data.grand_total.status < 0 ? '#dc2626' : data.grand_total.status > 0 ? '#059669' : '#94a3b8'} style={{ fontSize: 14 }}>
                      {fmt(data.grand_total.status)}
                    </Cell>
                    <div style={{ padding: '0 6px' }}><RemarksTag r={data.grand_total.remarks} /></div>
                  </div>
                </div>
              )}

              <p style={{ textAlign: 'center', fontSize: 9, color: '#cbd5e1', textTransform: 'uppercase', letterSpacing: '0.12em', padding: '16px 0 4px' }}>
                Status = Payment − Bill &nbsp;·&nbsp; Excludes internal site-to-site transfers
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Row drilldown panel */}
      {drill && (
        <div style={{ position: 'fixed', inset: 0, zIndex: 10000, background: 'rgba(15,23,42,0.6)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }}
          onClick={() => setDrill(null)}>
          <div data-fs-panel="" onClick={e => e.stopPropagation()} style={{
            width: '100%', maxWidth: 480, margin: '0 auto', maxHeight: '70vh',
            background: '#fff', borderRadius: '20px 20px 0 0', overflow: 'hidden',
            display: 'flex', flexDirection: 'column',
            animation: 'slideUp 0.22s cubic-bezier(.4,0,.2,1)',
          }}>
            <div style={{ padding: '16px 20px 12px', background: 'linear-gradient(135deg,#f0fdf4,#dcfce7)', borderBottom: '1px solid #d1fae5' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <p style={{ fontSize: 12, fontWeight: 800, color: '#0f766e', margin: '0 0 2px' }}>{drill.supplierName}</p>
                  <p style={{ fontSize: 10, color: '#64748b', margin: 0 }}>{drill.site_name} · Row #{drill.serial}</p>
                </div>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="dark" testId="company-popup-fullscreen-2" /><button onClick={() => setDrill(null)} style={{ padding: 6, borderRadius: 8, background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer' }}>
                  <X style={{ width: 14, height: 14, color: '#64748b' }} />
                </button></div>
              </div>
              <div style={{ width: 32, height: 3, borderRadius: 2, background: 'rgba(0,0,0,0.1)', margin: '10px auto 0' }} />
            </div>
            <div style={{ overflowY: 'auto', padding: 16 }}>
              {[
                { label: 'Supplier', value: drill.supplierName, color: '#0f766e' },
                { label: 'Site',     value: drill.site_name,    color: '#475569' },
                { label: 'Total Bill Value',     value: fmt(drill.bill_total),  color: '#7c3aed' },
                { label: 'Total Payments Made',  value: fmt(drill.pay_total),   color: '#0891b2' },
                { label: 'Status (Paid − Billed)',value: fmt(drill.status),     color: drill.status < 0 ? '#dc2626' : drill.status > 0 ? '#059669' : '#94a3b8' },
                { label: 'Remark',  value: drill.remarks,       color: drill.remarks === 'DUE' ? '#dc2626' : drill.remarks === 'ADVANCE' ? '#059669' : '#64748b' },
              ].map((item, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 12px', borderRadius: 10, background: i % 2 === 0 ? '#f8fafc' : '#fff', marginBottom: 6 }}>
                  <p style={{ fontSize: 11, color: '#64748b', fontWeight: 600, margin: 0 }}>{item.label}</p>
                  <p style={{ fontSize: 12, fontWeight: 800, color: item.color, margin: 0 }}>{item.value}</p>
                </div>
              ))}
              <div style={{ padding: '10px 12px', borderRadius: 10, background: '#f0fdfa', border: '1px solid #ccfbf1', marginTop: 6 }}>
                <p style={{ fontSize: 10, color: '#0f766e', fontWeight: 700, margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Reconciliation</p>
                <p style={{ fontFamily: 'monospace', fontSize: 11, color: '#475569', margin: 0, lineHeight: 1.7 }}>
                  Status = {fmt(drill.pay_total)} (paid) − {fmt(drill.bill_total)} (billed) = {fmt(drill.status)}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ── KPI Drilldown Modal ───────────────────────────────────────────────────────
const KpiModal = ({ kpi, onClose }) => {
  if (!kpi) return null;
  const gs = GROUP_STYLES[kpi.group] || GROUP_STYLES.Analysis;
  const d  = kpi.details || {};
  const isNeg = kpi.type === 'currency' && kpi.value < 0;
  const valColor = isNeg ? '#dc2626' : gs.accent;
  const displayVal = kpi.type === 'currency'
    ? formatCurrency(kpi.value)
    : kpi.type === 'percent' ? `${kpi.value}%`
    : String(kpi.value);

  const Section = ({ icon, title, children, accent }) => (
    <div style={{ borderRadius: 14, overflow: 'hidden', border: `1px solid rgba(${gs.shadow},0.14)`, marginBottom: 12 }}>
      <div style={{ padding: '10px 16px', background: `rgba(${gs.shadow},0.07)`, display: 'flex', alignItems: 'center', gap: 8 }}>
        <span style={{ fontSize: 14 }}>{icon}</span>
        <p style={{ fontSize: 11, fontWeight: 800, color: accent || gs.accent, textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0 }}>{title}</p>
      </div>
      <div style={{ padding: '12px 16px', background: '#fff' }}>{children}</div>
    </div>
  );

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 9999,
      background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)',
      display: 'flex', alignItems: 'flex-end', justifyContent: 'center',
      padding: '0 0 0 0',
    }} onClick={onClose}>
      <div data-fs-panel=""
        onClick={e => e.stopPropagation()}
        style={{
          width: '100%', maxWidth: 520, maxHeight: '90vh',
          background: '#f8fafc', borderRadius: '24px 24px 0 0',
          overflow: 'hidden', display: 'flex', flexDirection: 'column',
          boxShadow: '0 -8px 48px rgba(0,0,0,0.18)',
          animation: 'slideUp 0.28s cubic-bezier(.4,0,.2,1)',
        }}
      >
        <style>{`@keyframes slideUp { from { transform: translateY(60px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }`}</style>

        {/* ── Modal Header ── */}
        <div style={{ padding: '20px 20px 16px', background: gs.bg, borderBottom: `2px solid rgba(${gs.shadow},0.12)`, flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
            <div style={{ flex: 1, paddingRight: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                <span style={{ fontSize: 16 }}>{gs.icon}</span>
                <span style={{ fontSize: 10, fontWeight: 800, color: gs.accent, textTransform: 'uppercase', letterSpacing: '0.12em' }}>{kpi.group}</span>
                <span style={{ fontSize: 10, color: '#94a3b8', background: '#f1f5f9', padding: '1px 7px', borderRadius: 20, fontWeight: 700 }}>#{kpi.no}</span>
              </div>
              <p style={{ fontSize: 14, fontWeight: 900, color: '#0f172a', margin: '0 0 8px', lineHeight: 1.3 }}>{kpi.label}</p>
              <p style={{ fontSize: 22, fontWeight: 900, color: valColor, margin: 0, letterSpacing: '-0.02em' }}>{displayVal}</p>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="dark" testId="company-popup-fullscreen-8" /><button onClick={onClose} style={{ padding: 8, borderRadius: 10, background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer', flexShrink: 0 }}>
              <X style={{ width: 16, height: 16, color: '#64748b' }} />
            </button></div>
          </div>
          {/* Drag handle */}
          <div style={{ width: 36, height: 4, borderRadius: 2, background: 'rgba(0,0,0,0.12)', margin: '12px auto 0' }} />
        </div>

        {/* ── Scrollable content ── */}
        <div style={{ overflowY: 'auto', flex: 1, padding: '16px' }}>

          {/* What is this */}
          {d.note && (
            <Section icon="💡" title="What is this?">
              <p style={{ fontSize: 13, color: '#475569', lineHeight: 1.6, margin: 0 }}>{d.note}</p>
            </Section>
          )}

          {/* Formula */}
          {d.formula && (
            <Section icon="🧮" title="Formula">
              <div style={{ fontFamily: 'monospace', fontSize: 12, color: gs.accent, background: `rgba(${gs.shadow},0.06)`, padding: '10px 12px', borderRadius: 8, lineHeight: 1.7 }}>
                {d.formula}
              </div>
            </Section>
          )}

          {/* Data Source */}
          {d.data_source && (
            <Section icon="🗄️" title="Data Source">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Database style={{ width: 14, height: 14, color: gs.accent, flexShrink: 0 }} />
                <p style={{ fontSize: 13, color: '#475569', margin: 0 }}>{d.data_source}</p>
              </div>
            </Section>
          )}

          {/* Extra sections (formula breakdown, etc.) */}
          {(d.extra_sections || []).map((sec, si) => (
            <Section key={si} icon="📋" title={sec.title}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                {(sec.rows || []).map((row, ri) => {
                  const isTotal = row.label?.startsWith('=') || row.label?.startsWith('TOTAL') || row.label?.includes('TOTAL') || row.label?.includes('PROFIT') || row.label?.includes('EXPENSE');
                  const rVal = typeof row.value === 'number'
                    ? (Math.abs(row.value) > 1 || row.value === 0 ? formatCurrency(row.value) : row.value)
                    : String(row.value);
                  const rColor = typeof row.value === 'number'
                    ? (row.value < 0 ? '#dc2626' : row.value > 0 ? '#059669' : '#94a3b8')
                    : gs.accent;
                  return (
                    <div key={ri} style={{
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                      padding: '8px 10px', borderRadius: 8,
                      background: isTotal ? `rgba(${gs.shadow},0.08)` : 'transparent',
                      borderTop: isTotal ? `1px solid rgba(${gs.shadow},0.15)` : 'none',
                      marginTop: isTotal ? 6 : 0,
                    }}>
                      <p style={{ fontSize: 12, color: isTotal ? '#0f172a' : '#64748b', fontWeight: isTotal ? 800 : 500, margin: 0 }}>{row.label?.replace(/^= /, '')}</p>
                      <p style={{ fontSize: 13, fontWeight: 800, color: isTotal ? gs.accent : rColor, margin: 0 }}>{rVal}</p>
                    </div>
                  );
                })}
              </div>
            </Section>
          ))}

          {/* Site Breakdown */}
          {(d.site_breakdown || []).length > 0 && (
            <Section icon="🏗️" title="Site-wise Breakdown">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {d.site_breakdown.map((s, si) => {
                  const total = d.site_breakdown.reduce((a, b) => a + (b.value || 0), 0);
                  const pct = total !== 0 ? Math.abs(Math.round((s.value / total) * 100)) : 0;
                  const sColor = (s.value || 0) < 0 ? '#dc2626' : gs.accent;
                  return (
                    <div key={si}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                        <p style={{ fontSize: 12, fontWeight: 700, color: '#374151', margin: 0 }}>{s.site}</p>
                        <p style={{ fontSize: 13, fontWeight: 900, color: sColor, margin: 0 }}>{formatCurrency(s.value || 0)}</p>
                      </div>
                      {/* Progress bar */}
                      <div style={{ height: 5, borderRadius: 3, background: '#f1f5f9', overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${pct}%`, borderRadius: 3, background: `rgba(${gs.shadow},0.5)`, transition: 'width 0.6s' }} />
                      </div>
                    </div>
                  );
                })}
                {/* Reconciliation */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 10px', borderRadius: 8, background: `rgba(${gs.shadow},0.08)`, marginTop: 8, borderTop: `1px solid rgba(${gs.shadow},0.15)` }}>
                  <p style={{ fontSize: 11, fontWeight: 800, color: '#0f172a', margin: 0, textTransform: 'uppercase', letterSpacing: '0.08em' }}>✓ Total</p>
                  <p style={{ fontSize: 13, fontWeight: 900, color: gs.accent, margin: 0 }}>
                    {formatCurrency(d.site_breakdown.reduce((a, b) => a + (b.value || 0), 0))}
                  </p>
                </div>
              </div>
            </Section>
          )}

          {/* Filters applied */}
          <Section icon="🔎" title="Filters Applied">
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {['All Active Sites', `Period: ${d.formula ? '(current FY)' : ''}`, 'Excludes: Site-to-Site Transfer Bills'].map((tag, ti) => (
                <span key={ti} style={{ fontSize: 10, padding: '3px 9px', borderRadius: 20, background: `rgba(${gs.shadow},0.10)`, color: gs.accent, fontWeight: 700 }}>{tag}</span>
              ))}
            </div>
          </Section>

        </div>
      </div>
    </div>
  );
};

// ── Part B Drilldown Modal ────────────────────────────────────────────────────
const FIELD_ICONS = {
  bill_value: Receipt, non_supplier_cost: CreditCard, other_cost: Wallet,
  gross_received: IndianRupee, cheque_received: IndianRupee, income_from_source: TrendingUp,
  transfer_net: ArrowLeftRight, retention_money: Shield,
  p2_receivables: TrendingUp, bg_amount: Shield, interest_accrued: Layers,
  total_cost: Wallet, pc_cost: Stamp, supplier_payment: CreditCard, advance_to_supplier: CreditCard,
  transfer_kharcha: ArrowLeftRight, transfer_income: ArrowLeftRight,
};
const FIELD_COLORS = {
  bill_value: { accent: '#7c3aed', shadow: '124,58,237', grad: 'linear-gradient(135deg,#7c3aed,#6d28d9)' },
  non_supplier_cost: { accent: '#0891b2', shadow: '8,145,178', grad: 'linear-gradient(135deg,#0891b2,#0284c7)' },
  other_cost: { accent: '#d97706', shadow: '217,119,6', grad: 'linear-gradient(135deg,#d97706,#b45309)' },
  gross_received: { accent: '#059669', shadow: '5,150,105', grad: 'linear-gradient(135deg,#059669,#16a34a)' },
  cheque_received: { accent: '#0284c7', shadow: '2,132,199', grad: 'linear-gradient(135deg,#0284c7,#0369a1)' },
  income_from_source: { accent: '#16a34a', shadow: '22,163,74', grad: 'linear-gradient(135deg,#16a34a,#15803d)' },
  transfer_net: { accent: '#f59e0b', shadow: '245,158,11', grad: 'linear-gradient(135deg,#f59e0b,#d97706)' },
  retention_money: { accent: '#64748b', shadow: '100,116,139', grad: 'linear-gradient(135deg,#64748b,#475569)' },
  p2_receivables: { accent: '#7c3aed', shadow: '124,58,237', grad: 'linear-gradient(135deg,#7c3aed,#6d28d9)' },
  bg_amount: { accent: '#ca8a04', shadow: '202,138,4', grad: 'linear-gradient(135deg,#ca8a04,#a16207)' },
  interest_accrued: { accent: '#e11d48', shadow: '225,29,72', grad: 'linear-gradient(135deg,#e11d48,#be123c)' },
  total_cost: { accent: '#475569', shadow: '71,85,105', grad: 'linear-gradient(135deg,#475569,#334155)' },
  pc_cost: { accent: '#57534e', shadow: '87,83,78', grad: 'linear-gradient(135deg,#57534e,#44403c)' },
  supplier_payment: { accent: '#64748b', shadow: '100,116,139', grad: 'linear-gradient(135deg,#64748b,#475569)' },
  advance_to_supplier: { accent: '#64748b', shadow: '100,116,139', grad: 'linear-gradient(135deg,#64748b,#475569)' },
  total_expense: { accent: '#7f1d1d', shadow: '127,29,29', grad: 'linear-gradient(135deg,#7f1d1d,#991b1b)' },
  transfer_kharcha: { accent: '#b45309', shadow: '180,83,9', grad: 'linear-gradient(135deg,#b45309,#92400e)' },
  transfer_income: { accent: '#047857', shadow: '4,120,87', grad: 'linear-gradient(135deg,#047857,#065f46)' },
};

const TraceButton = ({ testId, onClick }) => (
  <div><button type="button" data-testid={testId} onClick={onClick} title="Check every number on this card against its entries"
    style={{ marginTop: 6, display: 'inline-flex', alignItems: 'center', gap: 4, padding: '4px 10px', borderRadius: 8, fontSize: 10, fontWeight: 800,
      color: '#0f766e', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', cursor: 'pointer' }}>
    <ScanSearch style={{ width: 12, height: 12 }} />Trace
  </button></div>
);

const PartBDrillModal = ({ field, siteId, siteName, period, onClose }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => {
    const params = { field };
    if (siteId) params.site_id = siteId;
    if (period?.from) params.date_from = period.from;
    if (period?.to)   params.date_to   = period.to;
    api.get('/api/simple-reports/company/partb-drilldown', { params })
      .then(r => setData(r.data))
      .catch(() => toast.error('Failed to load drilldown'))
      .finally(() => setLoading(false));
  }, [field, siteId, period]);

  const fc = FIELD_COLORS[field] || FIELD_COLORS.bill_value;
  const Icon = FIELD_ICONS[field] || Receipt;
  const meta = data?.meta || {};
  const rows = (data?.rows || []).filter(r => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return Object.values(r).some(v => String(v).toLowerCase().includes(q));
  });

  const MONEY_KEYS = new Set(['amount','gross','net','tds','gst','retention','sent','received',
    'total_value','total_paid','total_amount','interest','paid','bill','commission',
    'net_receivable','pending','received_total']);
  // Raw IDs stay in exports and source links, not in the reading view.
  const columns = (meta.columns || []).filter(c => !/^(id|.+_id)$/.test(c));

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') { e.stopPropagation(); onClose(); } };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [onClose]);

  return (
    <div style={{ position:'fixed',inset:0,zIndex:10001,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end' }}
      onClick={onClose}>
      <div data-fs-panel="" onClick={e=>e.stopPropagation()} style={{
        width:'100%',maxWidth:720,margin:'0 auto',maxHeight:'90vh',
        background:'#f8fafc',borderRadius:'24px 24px 0 0',
        display:'flex',flexDirection:'column',overflow:'hidden',
        boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',
        animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)',
      }}>
        <style>{`@keyframes slideUp{from{transform:translateY(60px);opacity:0}to{transform:translateY(0);opacity:1}}`}</style>

        {/* Header */}
        <div style={{ background: fc.grad, padding:'18px 20px 14px', flexShrink:0 }}>
          <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:10 }}>
            <div style={{ display:'flex',alignItems:'center',gap:10 }}>
              <div style={{ width:36,height:36,borderRadius:10,background:'rgba(255,255,255,0.2)',display:'flex',alignItems:'center',justifyContent:'center' }}>
                <Icon style={{ width:18,height:18,color:'#fff' }}/>
              </div>
              <div>
                <p style={{ fontSize:14,fontWeight:900,color:'#fff',margin:0 }}>{meta.label || field}</p>
                {meta.info_only && <p data-testid="partb-drill-info-only" style={{ fontSize:10,fontWeight:800,color:'#fde68a',margin:'2px 0 0' }}>Sirf jaankari: kisi total, Status ya profit me nahi judta</p>}
                <p style={{ fontSize:9,color:'rgba(255,255,255,0.6)',margin:'2px 0 0',letterSpacing:'0.08em' }}>
                  {siteName || 'All Sites'} · {meta.period?.from} → {meta.period?.to}
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="company-popup-fullscreen-9" /><button onClick={onClose} style={{ padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer' }}>
              <X style={{ width:16,height:16,color:'#fff' }}/>
            </button></div>
          </div>

          {/* Formula + Total */}
          <div style={{ background:'rgba(255,255,255,0.12)',borderRadius:12,padding:'12px 14px',border:'1px solid rgba(255,255,255,0.2)' }}>
            <p style={{ fontSize:9,color:'rgba(255,255,255,0.5)',textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 4px' }}>Formula</p>
            <p style={{ fontSize:11,color:'rgba(255,255,255,0.85)',fontFamily:'monospace',margin:'0 0 8px',lineHeight:1.5 }}>{meta.formula}</p>
            {meta.total !== null && meta.total !== undefined && (
              <div style={{ display:'flex',alignItems:'baseline',gap:8 }}>
                <span style={{ fontSize:9,color:'rgba(255,255,255,0.5)',textTransform:'uppercase',letterSpacing:'0.1em' }}>Total</span>
                <span style={{ fontSize:22,fontWeight:900,color:'#fff',letterSpacing:'-0.02em' }}>{formatCurrency(meta.total)}</span>
                <span style={{ fontSize:9,color:'rgba(255,255,255,0.4)' }}>({data?.count || 0} entries)</span>
              </div>
            )}
          </div>

          {/* Search */}
          <div style={{ position:'relative',marginTop:10 }}>
            <Search style={{ position:'absolute',left:10,top:'50%',transform:'translateY(-50%)',width:13,height:13,color:'rgba(255,255,255,0.5)' }}/>
            <input value={search} onChange={e=>setSearch(e.target.value)}
              placeholder="Search entries..." data-testid="partb-drill-search"
              className="placeholder:text-white/80"
              style={{ width:'100%',height:34,paddingLeft:30,paddingRight:12,fontSize:12,background:'rgba(15,23,42,0.18)',border:'1px solid rgba(255,255,255,0.35)',borderRadius:8,color:'#fff',outline:'none',boxSizing:'border-box' }}
            />
          </div>
          <div style={{ width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'12px auto 0' }}/>
        </div>

        {/* Table */}
        <div style={{ flex:1,minHeight:0,minWidth:0,overflow:'auto',WebkitOverflowScrolling:'touch' }} data-testid="partb-drill-scroll">
          {loading ? (
            <div style={{ display:'flex',justifyContent:'center',padding:'48px 0' }}>
              <Loader2 style={{ width:28,height:28,color:fc.accent,animation:'spin 1s linear infinite' }}/>
            </div>
          ) : rows.length === 0 ? (
            <div style={{ textAlign:'center',padding:'40px 20px',color:'#94a3b8',fontSize:13 }}>
              {search ? `No entries matching "${search}"` : 'No transactions found for this period'}
            </div>
          ) : (
            <table style={{ width:'100%',minWidth:Math.max(360,columns.length*96),borderCollapse:'collapse',fontSize:11 }} data-testid="partb-drill-table">
              <thead>
                <tr style={{ background:`rgba(${fc.shadow},0.06)`,position:'sticky',top:0 }}>
                  {columns.map((col,i)=>(
                    <th key={i} style={{
                      padding:'8px 12px',fontSize:8,fontWeight:800,color:fc.accent,
                      textTransform:'uppercase',letterSpacing:'0.12em',
                      textAlign: MONEY_KEYS.has(col) ? 'right' : 'left',
                      borderBottom:`2px solid rgba(${fc.shadow},0.12)`,
                      whiteSpace:'nowrap',background:'rgba(248,250,252,0.98)',
                    }}>
                      {col.replace(/_/g,' ')}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, ri) => (
                  <tr key={ri}
                    style={{ background: ri%2===0?'#fff':`rgba(${fc.shadow},0.015)`, borderBottom:`1px solid rgba(${fc.shadow},0.05)` }}
                    onMouseEnter={e=>e.currentTarget.style.background=`rgba(${fc.shadow},0.04)`}
                    onMouseLeave={e=>e.currentTarget.style.background=ri%2===0?'#fff':`rgba(${fc.shadow},0.015)`}>
                    {columns.map((col,ci)=>{
                      const val = row[col];
                      const isMoney = MONEY_KEYS.has(col);
                      const isStatus = col === 'status';
                      return (
                        <td key={ci} style={{ padding:'9px 12px', textAlign:isMoney?'right':'left', whiteSpace: isMoney?'nowrap':'normal' }}>
                          {(col === 'source' || col === 'counterpart') && row.open_url ? (
                            <Link to={row.open_url} data-testid={`reference-transfer-${field}-${ri}`} style={{ color:'#0369a1',fontWeight:700,textDecoration:'underline' }}>{String(val ?? '—')}</Link>
                          ) : col === 'source' && row.source_type ? <SourceRecordLink type={row.source_type} id={row.source_id} testId={`reference-source-${field}-${ri}`} /> : isMoney ? (
                            <span data-testid={`reference-amount-${field}-${ri}`} style={{ fontWeight:700,color: val<0?'#b91c1c':val>0?'#0f172a':'#94a3b8',fontFamily:'monospace' }}>{val == null ? 'Not available' : formatCurrency(val)}</span>
                          ) : isStatus ? (
                            <span style={{ fontSize:8,fontWeight:800,padding:'2px 8px',borderRadius:20,
                              background: val==='checked'?'rgba(5,150,105,0.1)':'rgba(245,158,11,0.1)',
                              color: val==='checked'?'#059669':'#d97706' }}>{val}</span>
                          ) : (
                            <span style={{ color:'#1e293b' }}>{String(val??'—')}</span>
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
              {/* Total row */}
              {meta.total !== null && meta.total !== undefined && (
                <tfoot>
                  <tr style={{ background:'linear-gradient(135deg,#1e1b4b,#312e81)',borderTop:'2px solid rgba(255,255,255,0.1)' }}>
                    {columns.map((col,i)=>{
                      const isMoney = MONEY_KEYS.has(col);
                      // Find the primary money column to show the grand total
                      const primaryMoneyCol = columns.find(c => MONEY_KEYS.has(c));
                      if (i === 0) return <td key={i} style={{ padding:'9px 12px',fontWeight:900,color:'rgba(255,255,255,0.6)',fontSize:9,letterSpacing:'0.08em' }}>GRAND TOTAL</td>;
                      if (isMoney && col === primaryMoneyCol) return <td key={i} style={{ padding:'9px 12px',textAlign:'right',fontWeight:900,color:'#fff',fontSize:13,fontFamily:'monospace' }}>{formatCurrency(meta.total)}</td>;
                      return <td key={i} style={{ padding:'9px 12px' }}></td>;
                    })}
                  </tr>
                </tfoot>
              )}
            </table>
          )}
        </div>
      </div>
    </div>
  );
};

// ── CS5-S4: Spec Coverage Guard Panel (debug-only, inline) ──
const CG = {
  panel: { background: '#0f172a', borderRadius: 12, border: '1px solid #1e293b', fontFamily: 'ui-monospace, monospace', fontSize: 10, position: 'relative', zIndex: 9999, overflow: 'hidden' },
  head: { padding: '8px 14px', background: '#1e293b', display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer', userSelect: 'none' },
  title: { fontSize: 10, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.08em', textTransform: 'uppercase' },
  body: { padding: '10px 14px', display: 'flex', flexDirection: 'column', gap: 10 },
  sec: { background: '#1e293b', borderRadius: 8, padding: '8px 10px' },
  secT: { fontSize: 8, fontWeight: 800, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 4 },
  row: { display: 'flex', justifyContent: 'space-between', padding: '2px 0', borderBottom: '1px solid rgba(255,255,255,0.03)' },
  lbl: { color: '#64748b', fontSize: 9 },
  val: { color: '#e2e8f0', fontSize: 9, fontWeight: 600, textAlign: 'right', maxWidth: '65%', wordBreak: 'break-all' },
  tag: (c) => ({ display: 'inline-block', padding: '1px 6px', borderRadius: 4, fontSize: 8, fontWeight: 700, color: c, background: `${c}15`, border: `1px solid ${c}30`, marginRight: 3, marginBottom: 2 }),
  badge: (ok) => ({ display: 'inline-block', padding: '2px 10px', borderRadius: 12, fontSize: 10, fontWeight: 900, color: ok ? '#059669' : '#dc2626', background: ok ? '#f0fdf4' : '#fff1f2', border: `1px solid ${ok ? '#bbf7d0' : '#fecaca'}`, letterSpacing: '0.06em' }),
};

const CGRow = ({ l, v, vc }) => <div style={CG.row}><span style={CG.lbl}>{l}</span><span style={{ ...CG.val, ...(vc ? { color: vc } : {}) }}>{v}</span></div>;

const CoverageGuardPanel = ({ report, tenantKey, effectiveSource, registryDebug }) => {
  const [open, setOpen] = useState(true);
  const r = report;
  const c = r.counts || {};
  return (
    <div style={CG.panel} data-testid="coverage-guard-panel">
      <div style={CG.head} onClick={() => setOpen(o => !o)} data-testid="coverage-guard-header">
        <span style={CG.title}>CS5-S4 Spec Coverage Guard</span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={CG.badge(r.status === 'OK')} data-testid="coverage-guard-status">{r.status}</span>
          <span style={{ color: '#475569', fontSize: 12 }}>{open ? '\u25BC' : '\u25B6'}</span>
        </span>
      </div>
      {open && (
        <div style={CG.body}>
          {/* Section 1: Spec Source */}
          <div style={CG.sec}>
            <p style={CG.secT}>1. Spec Source</p>
            <CGRow l="Tenant" v={tenantKey || 'n/a'} />
            <CGRow l="Used Spec Source" v={effectiveSource} vc={effectiveSource === 'REGISTRY' ? '#059669' : '#d97706'} />
            <CGRow l="Expected Version" v={EXPECTED_SPEC_VERSION} />
            <CGRow l="Expected Hash" v={EXPECTED_BASE_SPEC_HASH.slice(0, 28) + '...'} />
            {registryDebug && <CGRow l="Received Version" v={registryDebug.received_version || 'n/a'} vc={registryDebug.received_version === EXPECTED_SPEC_VERSION ? '#059669' : '#dc2626'} />}
            {registryDebug && <CGRow l="Received Hash" v={(registryDebug.received_hash || 'n/a').slice(0, 28) + '...'} vc={registryDebug.received_hash === EXPECTED_BASE_SPEC_HASH ? '#059669' : '#dc2626'} />}
          </div>
          {/* Section 2: Response Identifiers */}
          <div style={CG.sec}>
            <p style={CG.secT}>2. Response Identifiers</p>
            <CGRow l="Response Version" v={r.observed?.version || 'n/a'} />
            <CGRow l="Active Sites" v={r.observed?.activeSites ?? 'n/a'} />
            <CGRow l="Drilldown Fields" v={r.observed?.hasDrilldownFields ? 'present' : 'missing'} vc={r.observed?.hasDrilldownFields ? '#059669' : '#dc2626'} />
            <CGRow l="Drilldown Base" v={r.observed?.hasDrilldownBase ? 'present' : 'missing'} vc={r.observed?.hasDrilldownBase ? '#059669' : '#dc2626'} />
          </div>
          {/* Section 3: Coverage Summary */}
          <div style={CG.sec}>
            <p style={CG.secT}>3. Coverage Summary</p>
            <CGRow l="Spec Fields Expected" v={String(c.expectedTotals || 0)} />
            <CGRow l="Response Totals Observed" v={String(c.observedTotals || 0)} />
            <CGRow l="Response Row Fields" v={String(c.observedRow || 0)} />
            <CGRow l="Total Missing" v={String(c.missingTotal || 0)} vc={(c.missingTotal || 0) > 0 ? '#dc2626' : '#059669'} />
            <CGRow l="Type Anomalies" v={String(c.anomalyTotal || 0)} vc={(c.anomalyTotal || 0) > 0 ? '#d97706' : '#059669'} />
          </div>
          {/* Section 4: Missing / Extra Fields */}
          {(r.missing?.totals?.length > 0 || r.missing?.row?.length > 0 || r.missing?.meta?.length > 0) && (
            <div style={CG.sec}>
              <p style={CG.secT}>4. Missing Fields</p>
              {r.missing.totals?.length > 0 && <><p style={{ fontSize: 8, color: '#64748b', marginBottom: 2 }}>Totals:</p>{r.missing.totals.slice(0, 10).map(f => <span key={f} style={CG.tag('#dc2626')}>{f}</span>)}{r.missing.totals.length > 10 && <span style={CG.tag('#64748b')}>+{r.missing.totals.length - 10}</span>}</>}
              {r.missing.row?.length > 0 && <><p style={{ fontSize: 8, color: '#64748b', marginTop: 4, marginBottom: 2 }}>Row:</p>{r.missing.row.slice(0, 10).map(f => <span key={f} style={CG.tag('#dc2626')}>{f}</span>)}{r.missing.row.length > 10 && <span style={CG.tag('#64748b')}>+{r.missing.row.length - 10}</span>}</>}
              {r.missing.meta?.length > 0 && <><p style={{ fontSize: 8, color: '#64748b', marginTop: 4, marginBottom: 2 }}>Meta:</p>{r.missing.meta.map(f => <span key={f} style={CG.tag('#dc2626')}>{f}</span>)}</>}
            </div>
          )}
          {(r.extra?.totals?.length > 0 || r.extra?.row?.length > 0) && (
            <div style={CG.sec}>
              <p style={CG.secT}>5. Extra Fields (not in spec)</p>
              {r.extra.totals?.length > 0 && <><p style={{ fontSize: 8, color: '#64748b', marginBottom: 2 }}>Totals:</p>{r.extra.totals.slice(0, 10).map(f => <span key={f} style={CG.tag('#d97706')}>{f}</span>)}</>}
              {r.extra.row?.length > 0 && <><p style={{ fontSize: 8, color: '#64748b', marginTop: 4, marginBottom: 2 }}>Row:</p>{r.extra.row.slice(0, 10).map(f => <span key={f} style={CG.tag('#d97706')}>{f}</span>)}</>}
            </div>
          )}
          {/* Section 6: Type Anomalies */}
          {r.typeAnomalies?.length > 0 && (
            <div style={CG.sec}>
              <p style={CG.secT}>6. Type Anomalies</p>
              {r.typeAnomalies.slice(0, 10).map((a, i) => <CGRow key={i} l={a.path} v={`${a.anomaly} (${a.type}: ${a.value})`} vc="#d97706" />)}
              {r.typeAnomalies.length > 10 && <CGRow l="" v={`+${r.typeAnomalies.length - 10} more`} vc="#64748b" />}
            </div>
          )}
          {/* Section 7: Per-Row Spot Check */}
          <div style={CG.sec}>
            <p style={CG.secT}>7. Row Spot-Check</p>
            {['row0', 'row1', 'officeRow'].map(label => {
              const s = r.samples?.[label];
              if (!s) return <CGRow key={label} l={label} v="n/a" vc="#64748b" />;
              const checks = Object.entries(s.checks || {});
              const allPresent = checks.every(([, c2]) => c2.present);
              const allNumeric = checks.every(([, c2]) => c2.numeric);
              return (
                <div key={label} style={{ marginBottom: 6 }}>
                  <CGRow l={`${label} (${s.site_name}${s.is_office ? ' [office]' : ''})`} v={allPresent && allNumeric ? 'ALL OK' : 'WARN'} vc={allPresent && allNumeric ? '#059669' : '#d97706'} />
                  {(!allPresent || !allNumeric) && checks.filter(([, c2]) => !c2.present || !c2.numeric || c2.hasAnomaly).slice(0, 5).map(([k, c2]) => (
                    <CGRow key={k} l={`  ${k}`} v={`present:${c2.present} num:${c2.numeric} val:${c2.coerced}`} vc="#d97706" />
                  ))}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

const CompanyReportPage = () => {
  const navigate = useNavigate();
  const { company, user } = useAuth();
  const canSeePc = canPermission(user, 'finance.pc.view');
  const { sites } = useSite();
  const [data, setData]           = useState(null);
  const rawMetaRef = useRef(null); // CS5-S4: capture raw response meta for coverage guard
  const [loading, setLoading]     = useState(true);
  const [selectedKpi, setSelectedKpi] = useState(null);
  const [showAllKpis, setShowAll] = useState(false);
  const [showSupplierAgg, setShowSupplierAgg] = useState(false);
  const [partBDrill, setPartBDrill] = useState(null);
  const [ruleBusy, setRuleBusy] = useState(false);
  const [ruleV26Busy, setRuleV26Busy] = useState(false);
  const [printing, setPrinting] = useState(false);
  const [showPartyAgg, setShowPartyAgg] = useState(false);
  const [showConcurrentSup, setShowConcurrentSup] = useState(false);
  const [showConcurrentParty, setShowConcurrentParty] = useState(false);
  const [loanAggKpi, setLoanAggKpi] = useState(null);
  const [expenseAggKpi, setExpenseAggKpi] = useState(null);
  const [showSiteSummary, setShowSiteSummary] = useState(false);  // Part B modal
  const [trace, setTrace] = useState(null);  // { siteId, siteName } — site card trace panel
  const [fdBgOpen, setFdBgOpen] = useState(null);  // { siteId, title } — FD / BG behind a card's information block
  const closeTrace = useCallback(() => setTrace(null), []);
  const companyName = company?.name || 'Company';
  const fdBg = useCardFdBg(data?.applied_sites, !!data && canPermission(user, 'finance.fd_bg.view'));

  // ── Advanced Filters ─────────────────────────────────────────────────────
  const today = () => todayIST();
  const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
  const [filterSites, setFilterSites] = useState([]);  // [] = all sites
  const [filterFrom,  setFilterFrom]  = useState('');
  const [filterTo,    setFilterTo]    = useState('');
  const [filterPartyTypes, setFilterPartyTypes] = useState([]);  // [] = all party types
  const [dateExpanded, setDateExpanded] = useState(false);

  // Toggle site filter for Part B modal
  const toggleSiteFilter = (siteId) => {
    setFilterSites(prev => 
      prev.includes(siteId) 
        ? prev.filter(id => id !== siteId) 
        : [...prev, siteId]
    );
  };

  const PARTY_TYPE_OPTS = [
    { value: 'supplier', label: 'Suppliers' },
    { value: 'subcontractor', label: 'Subcontractors' },
    { value: 'labour_contractor', label: 'Labour / Contractors' },
    { value: 'staff', label: 'Staff' },
  ];

  const fetchData = useCallback(async (siteIds = filterSites, from = filterFrom, to = filterTo, partyTypes = filterPartyTypes) => {
    setLoading(true);
    const csParams = { site_id: siteIds.length ? siteIds.join(',') : 'all' };
    if (from) csParams.from_date = from;
    if (to) csParams.to_date = to;
    if (partyTypes.length === 1) csParams.party_type = partyTypes[0];

    let d = null;
    // Primary: current_status_v1
    try {
      const res = await api.get(CURRENT_STATUS_ENDPOINT, { params: csParams });
      if (!res.data.error) d = res.data;
    } catch { /* primary failed */ }
    // Fallback: summary_v1
    if (!d) {
      try {
        const res = await api.get(FALLBACK_ENDPOINT, { params: csParams });
        if (!res.data.error) d = res.data;
      } catch { /* fallback failed */ }
    }

    if (d) {
      rawMetaRef.current = { version: d.version, meta: d.meta, filters: d.filters }; // CS5-S4: capture for coverage
      setData({
        grand_totals: d.company_totals || {},
        site_table: (d.site_table || []).map((s, i) => ({ ...s, sl_no: s.sl_no || i + 1 })),
        period: { from: d.filters?.from_date || from, to: d.filters?.to_date || to },
        kpis: [],
        drilldown_fields: d.drilldown_fields || [],
        drilldown_base: d.drilldown_base || '',
        applied_sites: siteIds,
      });
    } else {
      toast.error('Unable to load. Try again.');
      setData(null);
    }
    setLoading(false);
  }, [filterSites, filterFrom, filterTo, filterPartyTypes]);

  const DATE_PRESETS = [
    { label: 'This FY',    from: fyStart(), to: today() },
    { label: 'This Month', from: (() => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; })(), to: today() },
    { label: 'All Time',   from: '', to: '' },
  ];

  useEffect(() => { fetchData([], '', '', []); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // CS5-S3: Tenant-safe registry fetch + spec drift guard (non-blocking)
  const [registryDebug, setRegistryDebug] = useState(null);
  const tenantKey = company?.id || company?.code || null;
  const debugSpec = typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('debugSpec') === '1';
  useEffect(() => {
    if (!tenantKey) { clearRegistryCache(); return; }
    fetchRegistrySafe(tenantKey).then(() => {
      const params = new URLSearchParams(window.location.search);
      if (params.get('debugSpec') === '1' || params.get('debugRegistry') === '1') {
        setRegistryDebug(getRegistryMeta(tenantKey));
      }
    });
  }, [tenantKey]); // re-run on tenant change

  // CS5-S4: Compute effective spec/source for debug panel
  const effectiveSpec = (tenantKey && _registryCacheByTenant[tenantKey]) || LOCAL_DEFAULT_SPEC;
  const effectiveSource = (tenantKey && _registryCacheByTenant[tenantKey]) ? 'REGISTRY' : 'LOCAL';
  const receivedMeta = registryDebug && registryDebug.received_hash ? { specVersion: registryDebug.received_version, baseSpecHash: registryDebug.received_hash } : null;

  // CS5-S4: Spec Coverage Guard (debug-only, non-blocking)
  const debugCoverage = typeof window !== 'undefined' && (new URLSearchParams(window.location.search).get('debugCoverage') === '1' || new URLSearchParams(window.location.search).get('debugSpec') === '1');
  const [coverageReport, setCoverageReport] = useState(null);
  useEffect(() => {
    if (!debugCoverage || !data) { setCoverageReport(null); return; }
    try {
      if (!LazyBuildCoverageReport.fn) { setCoverageReport(null); return; }
      const report = LazyBuildCoverageReport.fn({ spec: effectiveSpec, data, rawMeta: rawMetaRef.current });
      setCoverageReport(report);
    } catch { setCoverageReport(null); }
  }, [debugCoverage, data, effectiveSpec]);

  // Auto-show Part-B in Current Status mode (no Part-A kpis available)
  useEffect(() => {
    if (data && (!data.kpis || data.kpis.length === 0) && data.site_table?.length > 0) {
      setShowSiteSummary(true);
    }
  }, [data]);

  // Pehle / Baad sheet: old and new number of every tab under the one-rupee-one-tab rule, with the reason of each difference.
  const downloadRuleChange = async () => {
    setRuleBusy(true);
    try {
      await downloadFile('/api/simple-reports/company/rule-change/excel', { date_from: data?.period?.from, date_to: data?.period?.to }, 'Pehle_Baad.xlsx');
      toast.success('Pehle / Baad sheet download ho gayi');
    } catch (e) { toast.error(await errorMessage(e, 'Pehle / Baad sheet download nahi hui')); }
    finally { setRuleBusy(false); }
  };

  // Naya niyam (26 Nov guideline): what every tab would show, before the live card changes.
  const downloadRuleV26 = async () => {
    setRuleV26Busy(true);
    try {
      await downloadFile('/api/simple-reports/company/rule-v26/excel', { date_from: data?.period?.from, date_to: data?.period?.to }, 'Pehle_Baad_Naya_Niyam.xlsx');
      toast.success('Naya niyam · Pehle / Baad sheet download ho gayi');
    } catch (e) { toast.error(await errorMessage(e, 'Naya niyam sheet download nahi hui')); }
    finally { setRuleV26Busy(false); }
  };

  // Excel: one row per card in the screen's order (Grand Total, then every site), columns in the card's own line order.
  const exportExcel = async () => {
    if (!data) return;
    const t = data.grand_totals || {};
    const sitesShown = data.site_table || [];
    const withSalary = t.calculation_basis === 'earned_source_cost_v162' || t.salary_earned !== undefined;
    const lines = [['Status', r => r.status_value], ['Bill Value', r => r.total_bill_value], ['Advance to Supplier (sirf jaankari)', r => r.advance_to_supplier],
      ['Non-supplier payments', r => r.non_supplier_cost],
      ['Other cost', (r, grand) => (grand ? r.company_other_cost || r.other_cost : r.other_cost)], ['PC', r => r.pc_cost], ['Total expense excl suppl', r => r.total_cost],
      ['Site transfer kharcha', r => r.transfer_kharcha], ['Total Expense', r => r.total_expense], ['Site transfer income', r => r.transfer_income],
      ['Gross Received', r => r.gross_received],
      ['Income from Source', r => r.income_from_source], ['Cheque Received', r => r.cheque_received], ['Retention Money', r => r.retention_money],
      ['Retention Outstanding', r => r.retention_outstanding], ['P2 Receivables', (r, grand) => (grand ? r.p2_receivables : null)],
      ['BG Amount', (r, grand) => (grand ? r.bg_amount : null)], ['Interest Accrued', (r, grand) => (grand ? r.total_interest_accrued : null)],
      ['Supplier payment (sirf jaankari)', r => r.supplier_payment],
      ...(withSalary ? [['Salary earned', r => r.salary_earned], ['Salary paid', r => r.salary_paid], ['Salary basis difference', r => r.salary_basis_difference],
        ['Status · cash-salary comparison', r => r.cash_salary_status_value]] : [])];
    const card = (no, name, row, grand) => [no, name, ...lines.map(([, pick]) => { const value = pick(row, grand); return value === null ? '' : money(value); })];
    try {
      await exportScreenExcel(`Current_Status_${data.period?.from || 'all'}_to_${data.period?.to || 'today'}`, [{ name: 'Current Status', rows: [
        ['Current Status', companyName], ['Period', `${data.period?.from || 'All dates'} to ${data.period?.to || 'today'}`], [],
        ['Recognised Income', money((t.effective_revenue || 0) + (t.income_from_source || 0))], ['Total Expense', money(t.total_expense)],
        ['Current Status', money(t.status_value)], ['Active Sites', sitesShown.length], [],
        ['#', 'Card', ...lines.map(([label]) => label)],
        card('', `Grand Total · ${sitesShown.length} sites`, t, true),
        ...sitesShown.map((s, i) => card(s.sl_no || i + 1, `${s.site_name}${s.is_office ? ' (Office)' : ''}${s.site_status === 'inactive' ? ' (Inactive)' : ''}`, s, false)),
      ] }, ...(fdBg && fdBg.company.fd.count + fdBg.company.bg.count > 0 ? [fdBgSheet(fdBg, `Grand Total · ${sitesShown.length} sites`, sitesShown)] : [])]);
      toast.success('Excel download ho gayi');
    } catch { toast.error('Excel nahi bani. Dobara dabaiye.'); }
  };

  const exportPDF = () => { if (data) setPrinting(true); };

  // ── SKELETON UI: Show instantly while data loads ──
  if (loading) {
    return (
      <div className="min-h-screen min-w-0 max-w-full" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="company-report-page">
        <div className="max-w-2xl mx-auto px-4 py-6 space-y-6">
          {/* Header Skeleton */}
          <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 18, padding: 20, boxShadow: '0 2px 8px rgba(0,0,0,0.05)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 36, height: 36, borderRadius: 10, background: '#f1f5f9' }} />
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(90deg, #ccfbf1 25%, #f0fdfa 50%, #ccfbf1 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              <div style={{ flex: 1 }}>
                <div style={{ width: 100, height: 12, borderRadius: 6, background: 'linear-gradient(90deg, #ccfbf1 25%, #f0fdfa 50%, #ccfbf1 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 6 }} />
                <div style={{ width: 160, height: 20, borderRadius: 8, background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              </div>
            </div>
          </div>
          
          {/* Summary Cards Skeleton */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
            {[1,2,3,4].map(i => (
              <div key={i} style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 16, padding: 16, height: 90 }}>
                <div style={{ width: '60%', height: 10, borderRadius: 4, background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 10 }} />
                <div style={{ width: '80%', height: 24, borderRadius: 6, background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              </div>
            ))}
          </div>
          
          {/* KPI Cards Skeleton */}
          <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em' }}>PART A · 40-POINT ANALYSIS</p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 14 }}>
            {[1,2,3,4,5,6,7,8].map(i => (
              <div key={i} style={{ background: 'linear-gradient(145deg,#f0fdf4,#dcfce7)', borderRadius: 16, padding: 14, height: 100 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 10 }}>
                  <div style={{ width: '70%', height: 12, borderRadius: 4, background: 'linear-gradient(90deg, rgba(5,150,105,0.15) 25%, rgba(5,150,105,0.25) 50%, rgba(5,150,105,0.15) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
                  <div style={{ width: 20, height: 20, borderRadius: 6, background: 'linear-gradient(90deg, rgba(5,150,105,0.3) 25%, rgba(5,150,105,0.4) 50%, rgba(5,150,105,0.3) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
                </div>
                <div style={{ width: '50%', height: 20, borderRadius: 6, background: 'linear-gradient(90deg, rgba(5,150,105,0.2) 25%, rgba(5,150,105,0.3) 50%, rgba(5,150,105,0.2) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              </div>
            ))}
          </div>
          
          {/* Part B Button Skeleton */}
          <div style={{ background: 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)', borderRadius: 16, padding: 18, opacity: 0.7 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'rgba(255,255,255,0.2)' }} />
              <div>
                <div style={{ width: 150, height: 16, borderRadius: 6, background: 'rgba(255,255,255,0.3)', marginBottom: 6 }} />
                <div style={{ width: 100, height: 10, borderRadius: 4, background: 'rgba(255,255,255,0.2)' }} />
              </div>
            </div>
          </div>
        </div>
        <style>{`@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }`}</style>
      </div>
    );
  }
  if (!data) return <div className="text-center py-20 text-slate-400">Failed to load report</div>;

  const kpis      = data.kpis || [];
  const displayed = showAllKpis ? kpis : kpis.slice(0, 8);
  const totalSites= data.site_table?.length || 0;
  const g         = data.grand_totals || {};
  const gtn       = g.transfer_net_effect || 0;
  const gtc       = (g.non_supplier_cost||0)+(g.other_cost||0);
  const gInc      = (g.effective_revenue||0)+(g.income_from_source||0)+(g.transfer_income !== undefined ? g.transfer_income : (gtn>0?gtn:0));
  const gExp      = (g.total_expense||0)+(g.transfer_kharcha !== undefined ? 0 : (gtn<0?Math.abs(gtn):0));
  const gStatus   = g.status_value ?? 0;

  const Label = ({ text }) => (
    <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.12em', textTransform: 'uppercase', marginBottom: 20 }}>
      {text}
    </p>
  );

  // Card tabs. sum = a jod (grey); info = sirf jaankari (dashed, never in any total); lock = names hidden without a PC right.
  const TAB_TONE = {
    plain: { border: '1px solid rgba(13,148,136,0.15)', bg: 'rgba(13,148,136,0.03)', hover: 'rgba(13,148,136,0.08)', label: '#0d9488' },
    sum: { border: '1px solid #cbd5e1', bg: '#eef2f6', hover: '#e2e8f0', label: '#475569' },
    info: { border: '1px dashed #94a3b8', bg: '#f8fafc', hover: '#f1f5f9', label: '#64748b' },
  };
  const MetricGrid = ({ rows, textColor = '#1e293b', onDrill, testId = 'company-metric' }) => (
    <div className="grid grid-cols-2 sm:grid-cols-3 min-w-0" style={{ gap: '10px 10px' }}>
      {rows.map((d, j) => {
        const clickable = !!(onDrill && d.field);
        const tone = TAB_TONE[d.info ? 'info' : d.sum ? 'sum' : 'plain'];
        const content = (
          <>
            {d.info && <p data-testid={`${testId}-${d.field}-info-tag`} style={{ fontSize: 8, fontWeight: 800, color: '#64748b', letterSpacing: '0.08em', textTransform: 'uppercase', margin: '0 0 3px' }}>Sirf jaankari</p>}
            <div style={{ display: 'flex', alignItems: 'center', gap: 3, marginBottom: 3 }}>
              <p style={{ fontSize: 9, overflowWrap: 'anywhere', color: clickable ? tone.label : '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.09em', fontWeight: clickable ? 700 : 600, margin: 0 }}>{d.l}</p>
              {d.lock && <Lock data-testid={`${testId}-${d.field}-lock`} aria-label="Sirf total" style={{ width: 9, height: 9, color: '#78716c', flexShrink: 0 }} />}
              {clickable && <ChevronRight style={{ width: 8, height: 8, color: tone.label, flexShrink: 0 }} />}
            </div>
            <p data-testid={`${testId}-${d.field}-value`} style={{ fontSize: 12, fontWeight: 800, overflowWrap: 'anywhere', color: d.c || textColor, margin: 0 }}>{d.disp !== undefined ? d.disp : formatCurrency(d.v)}</p>
            {d.coverage?.missing_history_count > 0 && <p data-testid={`${testId}-${d.field}-missing-history`} style={{ fontSize: 10, overflowWrap: 'anywhere', color: '#b45309', margin: '3px 0 0' }}>{formatCurrency(d.coverage.verified_amount)} verified · {d.coverage.missing_history_count} sources with missing history</p>}
          </>
        );
        if (clickable) {
          return (
            <button data-testid={`${testId}-${d.field}`} key={j} type="button" onClick={() => onDrill(d.field)}
              style={{
                padding: '8px 10px', borderRadius: 10, border: tone.border,
                background: tone.bg, cursor: 'pointer', textAlign: 'left',
                transition: 'background-color 0.15s', width: '100%', minWidth: 0,
              }}
              onMouseEnter={e => { e.currentTarget.style.background = tone.hover; }}
              onMouseLeave={e => { e.currentTarget.style.background = tone.bg; }}
            >
              {content}
            </button>
          );
        }
        return (
          <div key={j} style={{ padding: '8px 10px', ...(j < 6 ? { borderBottom: '1px solid rgba(0,0,0,0.06)' } : {}) }}>
            {content}
          </div>
        );
      })}
    </div>
  );

  // The same blocks are drawn on the screen and on the print page, so the PDF can never show a different card or number.
  const headerCard = (
        <FloatCard
          bg="linear-gradient(145deg,#ffffff,#f8fafc)"
          accent="#0d9488"
          shadow="20,184,166"
        >
          <div style={{ padding: '20px' }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, marginBottom: 20 }}>
              {/* Left: back + icon + title */}
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <button
                  onClick={() => navigate('/dashboard')}
                  style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', color: '#64748b', cursor: 'pointer' }}
                >
                  <ArrowLeft style={{ width: 15, height: 15 }} />
                </button>

                <div style={{
                  width: 44, height: 44, borderRadius: 12, flexShrink: 0,
                  background: 'linear-gradient(135deg,#14b8a6,#0891b2)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  boxShadow: '0 4px 14px rgba(20,184,166,0.35), 0 1px 0 rgba(255,255,255,0.6) inset',
                }}>
                  <BarChart3 style={{ width: 20, height: 20, color: '#fff' }} />
                </div>

                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5, marginBottom: 2 }}>
                    <Building2 style={{ width: 11, height: 11, color: '#0d9488' }} />
                    <span style={{ fontSize: 10, fontWeight: 700, color: '#0d9488', letterSpacing: '0.1em', textTransform: 'uppercase' }}>{companyName}</span>
                  </div>
                  <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', letterSpacing: '-0.02em', lineHeight: 1 }}>Current Status</h1>
                  <p style={{ fontSize: 10, color: '#94a3b8', marginTop: 3 }}>Site Summary · Drilldown</p>
                </div>
              </div>

              {/* Right: period + export */}
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <div style={{ textAlign: 'right', marginRight: 4 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 4, color: '#94a3b8', fontSize: 9, marginBottom: 3, textTransform: 'uppercase', letterSpacing: '0.1em' }}>
                    <Calendar style={{ width: 10, height: 10 }} />Period
                  </div>
                  <p style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>{data.period?.from} → {data.period?.to}</p>
                </div>

                {[{ lbl: 'Excel', icon: <FileSpreadsheet style={{ width: 13, height: 13 }} />, fn: exportExcel, clr: '5,150,105',   txt: '#059669' },
                  { lbl: 'PDF',   icon: <FileText       style={{ width: 13, height: 13 }} />, fn: exportPDF, clr: '124,58,237',  txt: '#7c3aed' }].map(btn => (
                  <ScopedControl as="button" type="button" policy={{ action: 'export', resource: 'reports.dashboard' }} key={btn.lbl} onClick={btn.fn} data-testid={`company-export-${btn.lbl.toLowerCase()}`} style={{
                    display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px',
                    fontSize: 11, fontWeight: 700, color: btn.txt, borderRadius: 10, cursor: 'pointer',
                    background: `rgba(${btn.clr},0.08)`,
                    border: `1px solid rgba(${btn.clr},0.25)`,
                    boxShadow: `0 2px 8px rgba(${btn.clr},0.12), 0 1px 0 rgba(255,255,255,0.8) inset`,
                  }}>{btn.icon}{btn.lbl}</ScopedControl>
                ))}
              </div>
            </div>

            {/* Summary row */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: 12, paddingTop: 16, borderTop: '1px solid #f1f5f9' }}>
              {[
                { label: 'Recognised Income', value: formatCurrency((g.effective_revenue||0)+(g.income_from_source||0)), color: '#059669', shadow: '5,150,105',
                  sub: g.total_other_income > 0 ? `incl. ${formatCurrency(g.total_other_income || 0)} other income` : null },
                { label: 'Total Expense', value: formatCurrency(g.total_expense ?? 0), color: '#dc2626', shadow: '220,38,38',
                  sub: `Bills + payments + other + transfer kharcha (supplier advance sirf jaankari)` },
                { label: 'Current Status', value: formatCurrency(gStatus), color: gStatus>=0?'#059669':'#dc2626', shadow: gStatus>=0?'5,150,105':'220,38,38',
                  sub: 'Recognised income + transfer income − expense' },
                { label: 'Active Sites', value: String(totalSites), color: '#0284c7', shadow: '2,132,199', sub: null },
              ].map((item, i) => (
                <div key={i} style={{
                  padding: '12px 14px', borderRadius: 12,
                  background: `rgba(${item.shadow},0.05)`,
                  border: `1px solid rgba(${item.shadow},0.12)`,
                  boxShadow: `0 2px 8px rgba(${item.shadow},0.08), 0 1px 0 rgba(255,255,255,0.9) inset`,
                }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 4 }}>{item.label}</p>
                  <p style={{ fontSize: 17, fontWeight: 900, color: item.color, letterSpacing: '-0.02em' }}>{item.value}</p>
                  {item.sub && <p style={{ fontSize: 8, color: '#94a3b8', margin: '3px 0 0', fontStyle: 'italic' }}>{item.sub}</p>}
                </div>
              ))}
            </div>
          </div>
        </FloatCard>
  );
  const g2 = data.grand_totals || {};
  const gSt2 = g2.status_value ?? 0;
  const siteSummaryCards = (showSiteSummary || printing) && (
      <>
                  {/* Grand Total Card */}
                  <FloatCard
                    bg="linear-gradient(145deg,#ffffff,#f0fdfa)"
                    accent="#0d9488"
                    shadow="20,184,166"
                  >
                    <div style={{ padding: '20px' }}>
                      <div style={{ position: 'absolute', left: 0, top: 20, bottom: 20, width: 4, borderRadius: '0 4px 4px 0', background: 'linear-gradient(180deg,#14b8a6,#0891b2)' }} />
                      
                      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, marginBottom: 18, paddingLeft: 10 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                          <div style={{
                            width: 42, height: 42, borderRadius: 11, flexShrink: 0,
                            background: 'linear-gradient(135deg,#14b8a6,#0891b2)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            boxShadow: '0 4px 14px rgba(20,184,166,0.35)',
                          }}>
                            <BarChart3 style={{ width: 19, height: 19, color: '#fff' }} />
                          </div>
                          <div>
                            <p style={{ fontSize: 15, fontWeight: 900, color: '#0f172a' }}>{companyName}</p>
                            <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginTop: 2 }}>Grand Total · {data.site_table.length} sites · {data.period?.from}–{data.period?.to}</p>
                          </div>
                        </div>

                        <div style={{ textAlign: 'right' }}>
                          <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 6 }}>Net Status</p>
                          <div style={{
                            display: 'inline-block', padding: '7px 14px', borderRadius: 10,
                            background: gSt2>=0 ? '#f0fdf4' : '#fff1f2',
                            border: `1px solid ${gSt2>=0 ? '#bbf7d0' : '#fecdd3'}`,
                            boxShadow: `0 2px 8px rgba(${gSt2>=0?'5,150,105':'220,38,38'},0.12)`,
                            fontSize: 14, fontWeight: 900, whiteSpace: 'nowrap',
                            color: gSt2>=0 ? '#059669' : '#dc2626',
                          }} data-testid="company-grand-net-status">{formatCurrency(gSt2)}</div>
                          {data.applied_sites?.length
                            ? <p data-testid="site-trace-grand-filter-note" style={{ fontSize: 11, fontWeight: 600, color: '#475569', marginTop: 6 }}>Trace: open a site card below</p>
                            : <TraceButton testId="site-trace-btn-grand" onClick={() => setTrace({ siteId: null, siteName: 'All Sites · Grand Total' })} />}
                        </div>
                      </div>

                      <div style={{ paddingLeft: 10 }}>
                        <MetricGrid testId="company-grand"
                          onDrill={(field) => setPartBDrill({ field, siteId: null, siteName: 'All Sites' })}
                          rows={[
                            { l:'Bill Value',             v:g2.total_bill_value,                                        c:'#7c3aed', field:'bill_value' },
                            { l:'Advance to Supplier',    v:g2.advance_to_supplier||0,                                  c:'#6d28d9', field:'advance_to_supplier', info:true },
                            { l:'Non-supplier payments',  v:g2.non_supplier_cost,                                       c:'#0891b2', field:'non_supplier_cost' },
                            { l:'Other cost',             v:g2.company_other_cost||g2.other_cost,                       c:'#d97706', field:'other_cost' },
                            { l:'PC',                     v:g2.pc_cost||0,                                              c:'#57534e', field:'pc_cost', lock:!canSeePc },
                            { l:'Total expense excl suppl', v:g2.total_cost||0,                                         c:'#475569', field:'total_cost', sum:true },
                            { l:'Site transfer kharcha',  v:g2.transfer_kharcha||0,                                     c:'#b45309', field:'transfer_kharcha' },
                            { l:'Total Expense',          v:g2.total_expense||0,                                        c:'#dc2626', field:'total_expense' },
                            { l:'Site transfer income',   v:g2.transfer_income||0,                                      c:'#047857', field:'transfer_income' },
                            { l:'Gross Received',         v:g2.gross_received,                                          c:'#059669', field:'gross_received' },
                            { l:'Income from Source',     v:g2.income_from_source,                                      c:'#16a34a', field:'income_from_source' },
                            { l:'Cheque Received',        v:g2.cheque_received,                                         c:'#0284c7', field:'cheque_received' },
                            { l:'Retention Money',        v:g2.retention_money,                                         c:'#94a3b8', field:'retention_money' },
                            { l:'Retention Outstanding',  v:g2.retention_outstanding, c:'#64748b', field:'retention_outstanding', coverage:g2.retention_outstanding_coverage },
                            { l:'P2 Receivables',         v:g2.p2_receivables,                                          c:'#7c3aed', field:'p2_receivables' },
                            { l:'BG Amount',              v:g2.bg_amount,                                               c:'#ca8a04', field:'bg_amount' },
                            { l:'Interest Accrued',       v:g2.total_interest_accrued, coverage:g2.interest_accrued_coverage, c:'#e11d48', field:'interest_accrued' },
                            { l:'Supplier payment',       v:g2.supplier_payment||0,                                     c:'#64748b', field:'supplier_payment', info:true },
                          ]}
                        />
                      </div>
                      <CardFdBgBlock info={fdBg} testId="company-grand-fdbg" onOpen={() => setFdBgOpen({ siteId: null, title: `${companyName} · Grand Total` })} />
                    </div>
                  </FloatCard>

                  <SalaryBasisBridge totals={g2} testId="company-salary-basis" />
                  {/* Individual site cards */}
                  <div style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 16 }}>
                    {data.site_table.map((s, i) => {
                      const tc  = s.total_cost    || 0;
                      const totalExpAll = s.total_expense || 0;
                      const st  = s.status_value !== undefined ? s.status_value : 0;
                      const pal = SITE_PALETTE[i % SITE_PALETTE.length];

                      return (
                        <React.Fragment key={s.site_id}>
                        {s.site_status === 'inactive' && data.site_table[i - 1]?.site_status !== 'inactive' && <InactiveSegmentHeading totals={g2} />}
                        <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
                          <div style={{ padding: '18px' }}>
                            <div style={{ position: 'absolute', left: 0, top: 16, bottom: 16, width: 4, borderRadius: '0 4px 4px 0', background: pal.accent }} />

                            <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 14, paddingLeft: 10 }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                                <div style={{
                                  width: 36, height: 36, borderRadius: 10, flexShrink: 0,
                                  background: pal.accent,
                                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                                  fontSize: 13, fontWeight: 900, color: '#fff',
                                  boxShadow: `0 4px 12px rgba(${pal.shadow},0.35)`,
                                }}>{s.sl_no || i+1}</div>
                                <div>
                                  <p style={{ fontSize: 14, fontWeight: 900, color: '#0f172a' }}>{s.site_name}<InactiveChip status={s.site_status} /></p>
                                  {s.is_office && (
                                    <span style={{ fontSize: 9, padding: '2px 7px', borderRadius: 5, background: `rgba(${pal.shadow},0.12)`, color: pal.accent, fontWeight: 700 }}>Office</span>
                                  )}
                                </div>
                              </div>

                              <div style={{ textAlign: 'right' }}>
                                <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 5 }}>Status</p>
                                <div style={{
                                  display: 'inline-block', padding: '6px 12px', borderRadius: 9,
                                  background: st>=0 ? '#f0fdf4' : '#fff1f2',
                                  border: `1px solid ${st>=0 ? '#bbf7d0' : '#fecdd3'}`,
                                  fontSize: 13, fontWeight: 900,
                                  color: st>=0 ? '#059669' : '#dc2626',
                                }}>{formatCurrency(st)}</div>
                                <TraceButton testId={`site-trace-btn-${s.site_id}`} onClick={() => setTrace({ siteId: s.site_id, siteName: s.site_name })} />
                              </div>
                            </div>

                            <SalaryBasisBridge totals={s} testId={`site-salary-basis-${s.site_id}`} />
                            <div style={{ paddingLeft: 10 }}>
                              <MetricGrid testId={`company-site-${s.site_id}`}
                                onDrill={(field) => setPartBDrill({ field, siteId: s.site_id, siteName: s.site_name })}
                                rows={[
                                  { l:'Bill Value',         v:s.total_bill_value,     c:'#7c3aed', field:'bill_value' },
                                  { l:'Advance to Supplier', v:s.advance_to_supplier||0, c:'#6d28d9', field:'advance_to_supplier', info:true },
                                  { l:'Non-supplier payments', v:s.non_supplier_cost, c:'#0891b2', field:'non_supplier_cost' },
                                  { l:'Other cost',         v:s.other_cost,           c:'#d97706', field:'other_cost' },
                                  { l:'PC',                 v:s.pc_cost||0,           c:'#57534e', field:'pc_cost', lock:!canSeePc },
                                  { l:'Total expense excl suppl', v:tc,               c:'#475569', field:'total_cost', sum:true },
                                  { l:'Site transfer kharcha', v:s.transfer_kharcha||0, c:'#b45309', field:'transfer_kharcha' },
                                  { l:'Total Expense',      v:totalExpAll,            c:'#dc2626', field:'total_expense' },
                                  { l:'Site transfer income', v:s.transfer_income||0, c:'#047857', field:'transfer_income' },
                                  { l:'Gross Received',     v:s.gross_received,       c:'#059669', field:'gross_received' },
                                  { l:'Income from Source', v:s.income_from_source,   c:'#16a34a', field:'income_from_source' },
                                  { l:'Cheque Received',    v:s.cheque_received,      c:'#0284c7', field:'cheque_received' },
                                  { l:'Retention Money',    v:s.retention_money,      c:'#94a3b8', field:'retention_money' },
                                  { l:'Retention Outstanding', v:s.retention_outstanding, c:'#64748b', field:'retention_outstanding', coverage:s.retention_outstanding_coverage },
                                  { l:'Supplier payment',   v:s.supplier_payment||0,   c:'#64748b', field:'supplier_payment', info:true },
                                ]}
                              />
                            </div>
                            <TransferPairs pairs={s.transfer_pairs} siteId={s.site_id} period={data.period} testId={`site-transfer-pairs-${s.site_id}`} />
                            <CardFdBgBlock info={fdBg} siteId={s.site_id} testId={`company-site-${s.site_id}-fdbg`} onOpen={() => setFdBgOpen({ siteId: s.site_id, title: s.site_name })} />
                          </div>
                        </FloatCard>
                        </React.Fragment>
                      );
                    })}
                  </div>

                  {/* Formula Card */}
                  <FloatCard
                    bg="linear-gradient(145deg,#f8fafc,#f1f5f9)"
                    accent="#64748b"
                    shadow="100,116,139"
                    style={{ marginTop: 16 }}
                  >
                    <div style={{ padding: '16px' }}>
                      <p style={{ fontSize: 10, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', display: 'flex', alignItems: 'center', gap: 6, marginBottom: 12 }}>
                        <Shield style={{ width: 12, height: 12 }} />Status Formula
                      </p>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(220px,1fr))', gap: 10 }}>
                        <div style={{ padding: 10, borderRadius: 10, background: '#f0fdf4', border: '1px solid #bbf7d0' }}>
                          <p style={{ fontSize: 9, fontWeight: 700, color: '#059669', marginBottom: 4 }}>Status</p>
                          <p data-testid="status-formula" style={{ fontFamily: 'monospace', fontSize: 9, color: '#16a34a', lineHeight: 1.6 }}>Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense</p>
                        </div>
                        <div style={{ padding: 10, borderRadius: 10, background: '#fff1f2', border: '1px solid #fecdd3' }}>
                          <p style={{ fontSize: 9, fontWeight: 700, color: '#dc2626', marginBottom: 4 }}>Total Expense</p>
                          <p data-testid="total-expense-formula" style={{ fontFamily: 'monospace', fontSize: 9, color: '#dc2626', lineHeight: 1.6 }}>Bill Value + Total expense excl suppl + Site transfer kharcha · Advance to Supplier sirf jaankari</p>
                        </div>
                      </div>
                      <p data-testid="transfer-rule-note" style={{ fontSize: 10, color: '#64748b', lineHeight: 1.6, margin: '10px 0 0' }}>
                        Site transfer har site ke saath alag ginta hai: zyada aaya = kharcha, zyada bheja = Site transfer income (Income from Source nahi). Company card par dikhayi gayi sites ke beech ka transfer cancel hota hai.
                      </p>
                    </div>
                  </FloatCard>
      </>
  );

  return (
    // Light neutral page background so light cards contrast and float
    <div
      className="min-h-screen min-w-0 max-w-full"
      style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }}
      data-testid="company-report-page"
    >
      {/* KPI Drilldown Modal */}
      {selectedKpi && <KpiModal kpi={selectedKpi} onClose={() => setSelectedKpi(null)} />}
      {/* Supplier Aggregate Modal */}
      {showSupplierAgg && <SupplierAggModal onClose={() => setShowSupplierAgg(false)} period={data?.period} />}
      {/* Party Individual Aggregate Modal */}
      {showPartyAgg && <PartyAggModal onClose={() => setShowPartyAgg(false)} period={data?.period} />}
      {/* Concurrent Supplier + Party Modals */}
      {showConcurrentSup && <ConcurrentSupplierModal onClose={() => setShowConcurrentSup(false)} period={data?.period} />}
      {showConcurrentParty && <ConcurrentPartyModal onClose={() => setShowConcurrentParty(false)} period={data?.period} />}
      {loanAggKpi    && <LoanAggregateModal  kpi={loanAggKpi}    onClose={() => setLoanAggKpi(null)} />}
      {expenseAggKpi && <ExpenseAggregateModal kpi={expenseAggKpi} onClose={() => setExpenseAggKpi(null)} />}
      {/* Part B Drilldown Modal */}
      {partBDrill && (
        <PartBDrillModal
          field={partBDrill.field}
          siteId={partBDrill.siteId}
          siteName={partBDrill.siteName}
          period={data?.period}
          onClose={() => setPartBDrill(null)}
        />
      )}
      <div className="max-w-2xl mx-auto px-4 py-6 space-y-8">
        {/* CS5-S4: Spec Governance Debug Panel (lazy, only with ?debugSpec=1) */}
        {debugSpec && (
          <Suspense fallback={null}>
            <LazyDebugSpecPanel
              enabled={debugSpec}
              tenantKey={tenantKey}
              effectiveSpec={effectiveSpec}
              effectiveSource={effectiveSource}
              expected={{ specVersion: EXPECTED_SPEC_VERSION, baseSpecHash: EXPECTED_BASE_SPEC_HASH }}
              received={receivedMeta}
              nowIso={() => new Date().toISOString()}
              responseIdentity={rawMetaRef.current}
            />
          </Suspense>
        )}
        {/* CS5-S4: Spec Coverage Guard Panel (with ?debugCoverage=1 or ?debugSpec=1) */}
        {debugCoverage && coverageReport && <CoverageGuardPanel report={coverageReport} tenantKey={tenantKey} effectiveSource={effectiveSource} registryDebug={registryDebug} />}
        {/* CS5-S3: Compact debug indicator (with ?debugSpec=1 or ?debugRegistry=1, kept for quick glance) */}
        {registryDebug && !debugSpec && (
          <div data-testid="registry-debug" style={{ fontSize: 9, color: '#94a3b8', fontFamily: 'monospace', padding: '4px 8px', background: 'rgba(148,163,184,0.08)', borderRadius: 6, lineHeight: 1.6 }}>
            tenant:{registryDebug.tenant_key || 'n/a'} usedSpecSource:{registryDebug.source} fetch_ms:{registryDebug.fetch_ms}<br/>
            expected_v:{registryDebug.expected_version} received_v:{registryDebug.received_version || 'n/a'}<br/>
            expected_hash:{(registryDebug.expected_hash || '').slice(0,22)}... received_hash:{(registryDebug.received_hash || '').slice(0,22) || 'n/a'}...
          </div>
        )}

        {/* ═══ HEADER ══════════════════════════════════════════════════ */}
        {headerCard}

        {/* ── Advanced Filters: Site + Date ──────────────────────────── */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 16px' }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }}>
              <div style={{ minWidth: 200 }}>
                <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Site Filter</label>
                <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={filterSites} onChange={setFilterSites} placeholder="All Sites" allLabel="All Sites" data-testid="company-filter-site" />
              </div>
              {/* Party Type filter — narrows 40-point KPI to specific vendor categories */}
              <div style={{ minWidth: 220 }}>
                <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Party Type</label>
                <MultiSelectDropdown options={PARTY_TYPE_OPTS} selected={filterPartyTypes} onChange={setFilterPartyTypes} placeholder="All Vendor Types" allLabel="All Vendor Types" data-testid="company-filter-party-type" />
              </div>
              <button onClick={() => setDateExpanded(e => !e)} style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: dateExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)', alignSelf: 'flex-end' }}>
                <CalIcon style={{ width: 12, height: 12 }} />Date {dateExpanded ? '▲' : '▼'}
              </button>
              <button onClick={() => fetchData(filterSites, filterFrom, filterTo, filterPartyTypes)} data-testid="company-apply-filters" style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)', alignSelf: 'flex-end' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>
            {dateExpanded && (
              <div style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid #f1f5f9', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
                <div style={{ display: 'flex', gap: 6 }}>
                  {DATE_PRESETS.map(p => {
                    const active = filterFrom === p.from && filterTo === p.to;
                    return (<button key={p.label} onClick={() => { setFilterFrom(p.from); setFilterTo(p.to); }} style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', border: 'none', background: active ? '#7c3aed' : '#f1f5f9', color: active ? '#fff' : '#64748b' }}>{p.label}</button>);
                  })}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>From</label>
                  <input type="date" value={filterFrom} onChange={e => setFilterFrom(e.target.value)} data-testid="company-filter-from" style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                  <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>To</label>
                  <input type="date" value={filterTo} onChange={e => setFilterTo(e.target.value)} data-testid="company-filter-to" style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                </div>
                <button onClick={() => { setFilterSites([]); setFilterFrom(''); setFilterTo(''); setFilterPartyTypes([]); fetchData([], '', '', []); }} style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', border: 'none', background: 'rgba(13,148,136,0.08)', color: '#0d9488' }}>Reset</button>
              </div>
            )}
          </div>
        </FloatCard>

        {/* ═══ PART A — 40-Point KPI CARDS ════════════════════════════ */}
        {kpis.length > 0 && (
        <div>
          <Label text="Part A · 40-Point Analysis" />

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: '18px 14px' }}>
            {displayed.map((k, idx) => {
              const gs = GROUP_STYLES[k.group] || {};
              const pal = KPI_PALETTE[idx % KPI_PALETTE.length];
              const isNeg = k.type === 'currency' && k.value < 0;
              const cardAccent = gs.accent || pal.accent;
              const cardBg = gs.bg || pal.bg;
              const cardShadow = pal.shadow;
              const valColor = isNeg ? '#dc2626' : cardAccent;
              const displayVal = k.type === 'currency'
                ? formatCurrency(k.value)
                : k.type === 'percent' ? `${k.value}%` : String(k.value);

              return (
                <FloatCard key={k.no} bg={cardBg} accent={cardAccent} shadow={cardShadow}
                  style={{ cursor: 'pointer' }}
                  onClick={() => {
                    if (k.drilldown_type === 'supplier_aggregate') { setShowSupplierAgg(true); }
                    else if (k.drilldown_type === 'party_individual_aggregate') { setShowPartyAgg(true); }
                    else if (k.drilldown_type === 'concurrent_suppliers') { setShowConcurrentSup(true); }
                    else if (k.drilldown_type === 'concurrent_parties') { setShowConcurrentParty(true); }
                    else if (k.drilldown_type === 'loan_aggregate') { setLoanAggKpi(k); }
                    else if (k.drilldown_type === 'expense_aggregate') { setExpenseAggKpi(k); }
                    else { setSelectedKpi(k); }
                  }}>
                  <div style={{ padding: '14px' }}>
                    {/* Badge row */}
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 6, marginBottom: 10 }}>
                      <p style={{ fontSize: 10, fontWeight: 600, color: '#475569', lineHeight: 1.4, flex: 1 }}>{k.label}</p>
                      {/* Number badge — small filled pill */}
                      <span style={{
                        flexShrink: 0, minWidth: 20, height: 20, borderRadius: 6, padding: '0 5px',
                        background: cardAccent, color: '#fff', fontSize: 9, fontWeight: 900,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        boxShadow: `0 2px 6px rgba(${cardShadow},0.35)`,
                      }}>{k.no}</span>
                    </div>
                    <p style={{ fontSize: 16, fontWeight: 900, color: valColor, letterSpacing: '-0.02em', lineHeight: 1 }}>
                      {displayVal}
                    </p>
                    {/* Tap hint */}
                    <p style={{ fontSize: 9, color: `rgba(${cardShadow},0.5)`, marginTop: 6, fontWeight: 600 }}>Tap for details →</p>
                  </div>
                </FloatCard>
              );
            })}
          </div>

          {kpis.length > 8 && (
            <FloatCard
              bg="linear-gradient(145deg,#f8fafc,#f1f5f9)"
              accent="#0d9488"
              shadow="20,184,166"
              style={{ marginTop: 16, textAlign: 'center' }}
              onClick={() => setShowAll(!showAllKpis)}
            >
              <div style={{ padding: '11px', fontSize: 11, fontWeight: 800, color: '#0d9488', letterSpacing: '0.1em', textTransform: 'uppercase' }}>
                {showAllKpis ? '▲ Show Less' : `▼ View All ${kpis.length} KPIs`}
              </div>
            </FloatCard>
          )}
        </div>
        )}

        {/* ═══ PART B — Site Summary Button ═══════════════════════════════════ */}
        {data.site_table?.length > 0 && (
          <div style={{ marginTop: 24, marginBottom: 16 }}>
            <button data-testid="company-open-site-summary"
              onClick={() => setShowSiteSummary(true)}
              style={{
                width: '100%',
                padding: '18px 24px',
                background: 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)',
                border: 'none',
                borderRadius: 16,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                boxShadow: '0 4px 20px rgba(13, 148, 136, 0.3)',
                transition: 'all 0.2s ease',
              }}
              onMouseEnter={e => e.currentTarget.style.transform = 'translateY(-2px)'}
              onMouseLeave={e => e.currentTarget.style.transform = 'translateY(0)'}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                <div style={{
                  width: 44, height: 44, borderRadius: 12,
                  background: 'rgba(255,255,255,0.2)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                }}>
                  <BarChart3 style={{ width: 22, height: 22, color: '#fff' }} />
                </div>
                <div style={{ textAlign: 'left' }}>
                  <p style={{ fontSize: 16, fontWeight: 900, color: '#fff', margin: 0 }}>
                    {kpis.length > 0 ? 'Part B · Site Summary' : 'Current Status · Detailed View'}
                  </p>
                  <p style={{ fontSize: 11, color: 'rgba(255,255,255,0.7)', margin: '4px 0 0' }}>
                    {data.site_table.length} Sites · Grand Total · Drilldown
                  </p>
                </div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{
                  padding: '6px 12px',
                  background: 'rgba(255,255,255,0.2)',
                  borderRadius: 8,
                  fontSize: 12,
                  fontWeight: 800,
                  color: '#fff',
                }}>
                  VIEW
                </span>
                <ChevronRight style={{ width: 20, height: 20, color: 'rgba(255,255,255,0.8)' }} />
              </div>
            </button>
          </div>
        )}

        {/* ═══ PART B — Site Summary Modal ═══════════════════════════════════ */}
        {showSiteSummary && data.site_table?.length > 0 && (() => {
          const g2   = data.grand_totals || {};
          const gtn2 = g2.transfer_net_effect || 0;
          const gtc2 = g2.total_cost || ((g2.non_supplier_cost||0)+(g2.other_cost||0));
          const gInc2= (g2.effective_revenue||0)+(g2.income_from_source||0)+(g2.transfer_income !== undefined ? g2.transfer_income : (gtn2>0?gtn2:0));
          const gExp2= (g2.total_expense||0)+(g2.transfer_kharcha !== undefined ? 0 : (gtn2<0?Math.abs(gtn2):0));

          return (
            <div 
              style={{ 
                position: 'fixed', inset: 0, zIndex: 10000,
                background: 'rgba(15, 23, 42, 0.6)', 
                backdropFilter: 'blur(8px)',
                display: 'flex', alignItems: 'flex-end',
                animation: 'fadeIn 0.2s ease',
              }}
              onClick={() => setShowSiteSummary(false)}
            >
              <style>{`
                @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
                @keyframes slideUp { from { transform: translateY(100%); } to { transform: translateY(0); } }
              `}</style>
              <div data-fs-panel="" role="dialog" aria-modal="true" aria-label="Current Status site summary" data-testid="current-status-modal"
                onClick={e => e.stopPropagation()}
                style={{
                  width: '100%',
                  maxWidth: 900,
                  maxHeight: '90vh',
                  margin: '0 auto',
                  background: 'linear-gradient(160deg, #f8fafc 0%, #f1f5f9 50%, #e2e8f0 100%)',
                  borderRadius: '24px 24px 0 0',
                  overflow: 'hidden',
                  display: 'flex',
                  flexDirection: 'column',
                  boxShadow: '0 -8px 40px rgba(0,0,0,0.25)',
                  animation: 'slideUp 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                }}
              >
                {/* Modal Header */}
                <div style={{
                  background: 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)',
                  padding: '20px 24px',
                  flexShrink: 0,
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 14, minWidth: 0 }}>
                      <div style={{
                        width: 44, height: 44, borderRadius: 12, flexShrink: 0,
                        background: 'rgba(255,255,255,0.2)',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                      }}>
                        <BarChart3 style={{ width: 22, height: 22, color: '#fff' }} />
                      </div>
                      <div>
                        <p style={{ fontSize: 18, fontWeight: 900, color: '#fff', margin: 0 }}>
                          {kpis.length > 0 ? 'Part B · Site Summary' : 'Current Status · Site Summary'}
                        </p>
                        <p style={{ fontSize: 11, color: 'rgba(255,255,255,0.7)', margin: '4px 0 0' }}>
                          {companyName} · {data.site_table.length} Sites · {data.period?.from} → {data.period?.to}
                        </p>
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap', justifyContent: 'flex-end', marginLeft: 'auto' }}>
                      {/* Same Excel / PDF as the page header: this popup covers those two buttons */}
                      {[['excel', 'Excel', FileSpreadsheet, exportExcel], ['pdf', 'PDF', FileText, exportPDF]].map(([key, label, Icon, run]) => (
                        <ScopedControl as="button" type="button" policy={{ action: 'export', resource: 'reports.dashboard' }} key={key} onClick={run} data-testid={`company-modal-export-${key}`}
                          title={`Current Status ${label} · screen jaisa`} style={{ height: 40, padding: '0 12px', borderRadius: 10, background: 'rgba(255,255,255,0.15)', border: '1px solid rgba(255,255,255,0.3)',
                            color: '#fff', fontSize: 11, fontWeight: 800, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                          <Icon style={{ width: 14, height: 14 }} />{label}
                        </ScopedControl>
                      ))}
                      <button type="button" onClick={downloadRuleChange} disabled={ruleBusy} data-testid="rule-change-download-btn" title="Naye kharcha niyam se har tab ka purana aur naya number (Excel)"
                        style={{ height: 40, padding: '0 12px', borderRadius: 10, background: 'rgba(255,255,255,0.15)', border: '1px solid rgba(255,255,255,0.3)', color: '#fff', fontSize: 11, fontWeight: 800, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6, whiteSpace: 'nowrap' }}>
                        {ruleBusy ? <Loader2 style={{ width: 14, height: 14, animation: 'spin 1s linear infinite' }} /> : <Download style={{ width: 14, height: 14 }} />}Pehle / Baad
                      </button>
                      <button type="button" onClick={downloadRuleV26} disabled={ruleV26Busy} data-testid="rule-v26-download-btn" title="26 Nov guideline: naye niyam se har tab ka purana aur naya number, wajah ke saath (Excel). Card abhi nahi badla."
                        style={{ height: 40, padding: '0 12px', borderRadius: 10, background: 'rgba(255,255,255,0.22)', border: '1px solid rgba(255,255,255,0.45)', color: '#fff', fontSize: 11, fontWeight: 800, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6, whiteSpace: 'nowrap' }}>
                        {ruleV26Busy ? <Loader2 style={{ width: 14, height: 14, animation: 'spin 1s linear infinite' }} /> : <Download style={{ width: 14, height: 14 }} />}Naya niyam · Pehle / Baad
                      </button>
                      <FullscreenToggle tone="light" testId="company-popup-fullscreen-1" /><button aria-label="Close site summary" data-testid="company-modal-close"
                      onClick={() => setShowSiteSummary(false)}
                      style={{
                        width: 40, height: 40, borderRadius: 10,
                        background: 'rgba(255,255,255,0.15)',
                        border: 'none', cursor: 'pointer',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                      }}
                    >
                      <X style={{ width: 20, height: 20, color: '#fff' }} />
                    </button></div>
                  </div>
                  
                </div>

                {/* Modal Content - Scrollable */}
                <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px', WebkitOverflowScrolling: 'touch' }}>
                  <div data-testid="company-modal-filters" style={{ background: 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)', borderRadius: 14, padding: 2, marginBottom: 16 }}>
                  {/* Filters scroll with the cards so small screens keep room for them */}
                  <div style={{ 
                    display: 'flex', 
                    flexWrap: 'wrap', 
                    gap: 10,
                    padding: '14px 16px',
                    background: 'rgba(255,255,255,0.12)',
                    borderRadius: 12,
                    alignItems: 'flex-end',
                  }}>
                    {/* Site Filter Dropdown */}
                    <div style={{ minWidth: 180 }} data-testid="company-modal-site-filter">
                      <label style={{ fontSize: 10, color: 'rgba(255,255,255,0.7)', fontWeight: 700, display: 'block', marginBottom: 4 }}>Site Filter</label>
                      <MultiSelectDropdown 
                        options={(sites || []).map(s => ({ value: s.id, label: s.name }))} 
                        selected={filterSites} 
                        onChange={setFilterSites} 
                        placeholder="All Sites" 
                        allLabel="All Sites"
                        className="bg-white rounded-md"
                        data-testid="company-modal-site-select"
                      />
                    </div>
                    
                    {/* Date Range Filter */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 6, width: '100%', maxWidth: 360, minWidth: 0 }}>
                      <div>
                        <label style={{ fontSize: 10, color: 'rgba(255,255,255,0.7)', fontWeight: 700, display: 'block', marginBottom: 4 }}>From</label>
                        <input 
                          type="date" 
                          data-testid="company-modal-from"
                          value={filterFrom} 
                          onChange={e => setFilterFrom(e.target.value)} 
                          style={{ width: '100%', minWidth: 0, height: 36, padding: '0 10px', fontSize: 11, border: '1px solid rgba(255,255,255,0.3)', borderRadius: 8, outline: 'none', background: 'rgba(255,255,255,0.95)' }}
                        />
                      </div>
                      <div>
                        <label style={{ fontSize: 10, color: 'rgba(255,255,255,0.7)', fontWeight: 700, display: 'block', marginBottom: 4 }}>To</label>
                        <input 
                          type="date" 
                          data-testid="company-modal-to"
                          value={filterTo} 
                          onChange={e => setFilterTo(e.target.value)} 
                          style={{ width: '100%', minWidth: 0, height: 36, padding: '0 10px', fontSize: 11, border: '1px solid rgba(255,255,255,0.3)', borderRadius: 8, outline: 'none', background: 'rgba(255,255,255,0.95)' }}
                        />
                      </div>
                    </div>
                    
                    {/* Apply Button */}
                    <button data-testid="company-modal-apply"
                      onClick={() => fetchData(filterSites, filterFrom, filterTo, filterPartyTypes)}
                      style={{ 
                        height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700,
                        color: '#fff', borderRadius: 8, cursor: 'pointer',
                        background: 'rgba(255,255,255,0.2)', border: '1px solid rgba(255,255,255,0.4)',
                        display: 'flex', alignItems: 'center', gap: 6,
                      }}
                    >
                      <Filter style={{ width: 12, height: 12 }} /> Apply
                    </button>
                    
                    {/* Reset Button */}
                    <button 
                      onClick={() => { setFilterSites([]); setFilterFrom(''); setFilterTo(''); }}
                      style={{ 
                        height: 36, padding: '0 12px', fontSize: 10, fontWeight: 700,
                        color: 'rgba(255,255,255,0.8)', borderRadius: 8, cursor: 'pointer',
                        background: 'transparent', border: '1px solid rgba(255,255,255,0.25)',
                      }}
                    >
                      Reset
                    </button>
                  </div>
                  </div>
                  
                  {siteSummaryCards}
                </div>
              </div>
            </div>
          );
        })()}
        {trace && (
          <SiteCardTracePanel siteId={trace.siteId} siteName={trace.siteName} period={data?.period} onClose={closeTrace}
            onDrill={field => setPartBDrill({ field, siteId: trace.siteId, siteName: trace.siteName })} />
        )}
        {fdBgOpen && fdBg && <CardFdBgList info={fdBg} siteId={fdBgOpen.siteId} title={fdBgOpen.title} onClose={() => setFdBgOpen(null)} />}


        <p style={{ textAlign: 'center', fontSize: 9, color: '#cbd5e1', textTransform: 'uppercase', letterSpacing: '0.15em', paddingBottom: 8 }}>
          {companyName} · {new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · Site Pe
        </p>
      </div>
      {printing && (
        <PrintSheet title="Current Status" fileName={`Current_Status_${data.period?.from || 'all'}_to_${data.period?.to || 'today'}`}
          background="linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)" pageBg="#f1f5f9" onClose={() => setPrinting(false)} testId="current-status-print"
          hide={['[data-testid^="company-export-"]', 'button:has(> .lucide-arrow-left)', '[data-testid^="site-trace-btn"]', '[data-testid="site-trace-grand-filter-note"]']}>
          <div style={{ padding: '4px 24px' }}>
            {headerCard}
            <div style={{ marginTop: 20 }}>{siteSummaryCards}</div>
            <p style={{ textAlign: 'center', fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.15em', margin: '20px 0 0' }}>
              {companyName} · {new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · Site Pe
            </p>
          </div>
        </PrintSheet>
      )}
    </div>
  );
};

export default CompanyReportPage;
