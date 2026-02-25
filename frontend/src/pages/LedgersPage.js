import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { ledgerAPI, formatCurrency, formatDate } from '../services/api';
import {
  BookOpen, Search, ArrowUpRight, ArrowDownRight, Loader2,
  FileSpreadsheet, FileText, Filter, CalendarDays, X, TrendingUp, TrendingDown,
  ChevronRight, MapPin, Heart
} from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';
import { FloatCard, SectionLabel, PALETTE } from '../components/Theme.jsx';
import AttachmentViewer from '../components/AttachmentHeartBadge';
import { FF_THEME_LEDGERS_V1 } from '../utils/featureFlags';

// CSS token object — when flag ON, var(--sp-*); when OFF, hardcoded (zero visual diff)
const T = FF_THEME_LEDGERS_V1 ? {
  pageBg:        'var(--sp-page-bg)',
  cardBg:        'var(--sp-card-bg)',
  primary:       'var(--sp-color-primary)',
  textPrimary:   'var(--sp-text-primary)',
  textMuted:     'var(--sp-text-muted)',
  textSecondary: 'var(--sp-text-secondary)',
  surfaceMuted:  'var(--sp-surface-muted)',
} : {
  pageBg:        'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)',
  cardBg:        'linear-gradient(145deg,#ffffff,#f8fafc)',
  primary:       '#0d9488',
  textPrimary:   '#0f172a',
  textMuted:     '#94a3b8',
  textSecondary: '#64748b',
  surfaceMuted:  '#f1f5f9',
};

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

// ── Date range presets ────────────────────────────────────────────────────
const today = () => new Date().toISOString().slice(0, 10);
const pad = n => String(n).padStart(2, '0');
const fmtDate = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

const DATE_PRESETS = [
  {
    key: 'this_fy', label: 'This FY',
    get: () => {
      const now = new Date();
      const fyStart = now.getMonth() >= 3   // April or later
        ? new Date(now.getFullYear(), 3, 1)
        : new Date(now.getFullYear() - 1, 3, 1);
      return { from: fmtDate(fyStart), to: today() };
    },
  },
  {
    key: 'this_cy', label: 'This Year',
    get: () => ({ from: `${new Date().getFullYear()}-01-01`, to: today() }),
  },
  {
    key: 'last_2y', label: 'Last 2 Years',
    get: () => {
      const d = new Date();
      d.setFullYear(d.getFullYear() - 2);
      return { from: fmtDate(d), to: today() };
    },
  },
  {
    key: 'last_3y', label: 'Last 3 Years',
    get: () => {
      const d = new Date();
      d.setFullYear(d.getFullYear() - 3);
      return { from: fmtDate(d), to: today() };
    },
  },
  { key: 'all', label: 'All Time', get: () => ({ from: '', to: '' }) },
  { key: 'custom', label: 'Custom', get: () => null },
];

// ── Party category config ─────────────────────────────────────────────────
const PARTY_CATS = [
  { key: 'supplier',          label: 'Suppliers',       pal: PALETTE[0] },
  { key: 'subcontractor',     label: 'Subcontractors',  pal: PALETTE[1] },
  { key: 'labour_contractor', label: 'Labour',          pal: PALETTE[2] },
  { key: 'staff',             label: 'Staff',           pal: PALETTE[3] },
  { key: 'lender',            label: 'Lenders',         pal: PALETTE[5] },
];

// ── Per-row lazy attachment resolver ────────────────────────────────────
// Resolves ref_no → entity _id on first click, then opens AttachmentViewer.
// Result is cached in component state — no duplicate fetches per row.
const LedgerEntryHeart = ({ entry }) => {
  const [resolvedId, setResolvedId] = useState(null);
  const [fetching, setFetching]     = useState(false);
  const [open, setOpen]             = useState(false);

  const resolve = async (e) => {
    e.stopPropagation();
    if (resolvedId) { setOpen(true); return; }
    if (!entry.ref_no || !entry.type) return;

    setFetching(true);
    try {
      const mod      = entry.type === 'bill' ? 'bills' : 'payments';
      const paramKey = entry.type === 'bill' ? 'bill_no' : 'payment_no';
      const r = await api.get(`/api/${mod}`, { params: { [paramKey]: entry.ref_no, limit: 1 } });
      const items    = r.data?.[mod] || [];
      const id       = items[0]?.id;
      if (id) { setResolvedId(id); setOpen(true); }
    } catch { /* silently swallow — no toast, non-critical UI */ }
    finally { setFetching(false); }
  };

  return (
    <>
      <button
        type="button"
        onClick={resolve}
        disabled={fetching}
        title="View attachments"
        data-testid={`ledger-heart-${entry.ref_no}`}
        style={{
          width: 28, height: 28, borderRadius: 8, border: 'none',
          cursor: fetching ? 'wait' : 'pointer',
          background: 'rgba(37,99,235,0.08)',
          display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
          transition: 'background 0.15s, transform 0.15s',
          flexShrink: 0,
        }}
        onMouseEnter={e => { if (!fetching) { e.currentTarget.style.background = 'rgba(37,99,235,0.18)'; e.currentTarget.style.transform = 'scale(1.1)'; } }}
        onMouseLeave={e => { e.currentTarget.style.background = 'rgba(37,99,235,0.08)'; e.currentTarget.style.transform = 'scale(1)'; }}
      >
        {fetching
          ? <Loader2 style={{ width: 12, height: 12, color: '#2563eb', animation: 'spin 1s linear infinite' }} />
          : <Heart style={{ width: 12, height: 12, color: '#2563eb' }} />
        }
      </button>
      {open && resolvedId && (
        <AttachmentViewer
          entityType={entry.type}
          entityId={resolvedId}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
};

// ── Tiny badge ────────────────────────────────────────────────────────────
const TypeBadge = ({ type }) => {
  const colors = {
    bill:    { bg: 'rgba(225,29,72,0.1)',   color: '#e11d48' },
    payment: { bg: 'rgba(5,150,105,0.1)',   color: '#059669' },
  };
  const c = colors[type] || { bg: '#f1f5f9', color: '#64748b' };
  return (
    <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20,
      background: c.bg, color: c.color, display: 'inline-flex', alignItems: 'center', gap: 3 }}>
      {type === 'bill'
        ? <ArrowUpRight style={{ width: 9, height: 9 }} />
        : <ArrowDownRight style={{ width: 9, height: 9 }} />}
      {type === 'bill' ? 'Bill' : 'Payment'}
    </span>
  );
};

// ── Summary KPI card ──────────────────────────────────────────────────────
const SummaryCard = ({ label, value, sub, pal, testId }) => (
  <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
    <div style={{ padding: '14px 16px' }} data-testid={testId}>
      <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>{label}</p>
      <p style={{ fontSize: 18, fontWeight: 900, color: pal.accent, margin: 0, letterSpacing: '-0.02em' }}>{formatCurrency(Math.abs(value || 0))}</p>
      {sub && <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0', fontWeight: 600 }}>{sub}</p>}
    </div>
  </FloatCard>
);

// ════════════════════════════════════════════════════════════════════════════
const LedgersPage = () => {
  const { sites } = useSite();

  // Party selection
  const [partyType, setPartyType]         = useState('supplier');
  const [parties, setParties]             = useState([]);
  const [partyLoading, setPartyLoading]   = useState(false);
  const [search, setSearch]               = useState('');
  const [selectedPartyId, setSelectedPartyId] = useState('');

  // Filters
  const [selectedSiteIds, setSelectedSiteIds] = useState([]);
  const [preset, setPreset]               = useState('this_fy');
  const [dateRange, setDateRange]         = useState(() => DATE_PRESETS[0].get());
  const [customFrom, setCustomFrom]       = useState('');
  const [customTo, setCustomTo]           = useState('');

  // Ledger data
  const [ledger, setLedger]               = useState(null);
  const [loading, setLoading]             = useState(false);
  const [exporting, setExporting]         = useState(false);

  // ── Party search — passes site filter so only parties with activity in selected sites show ──
  const searchParties = useCallback(async (q, type, siteIds) => {
    setPartyLoading(true);
    try {
      const params = { party_type: type, limit: 80 };
      if (q)                  params.search   = q;
      if (siteIds?.length)    params.site_ids = siteIds.join(',');
      const r = await api.get('/api/masters/smart/parties', { params });
      setParties(r.data?.parties || []);
    } catch { toast.error('Failed to load parties'); }
    finally { setPartyLoading(false); }
  }, []);

  // Re-load party list when category OR site filter changes
  useEffect(() => {
    setSearch('');
    setLedger(null);
    setSelectedPartyId('');
    searchParties('', partyType, selectedSiteIds);
  }, [partyType, selectedSiteIds]);  // eslint-disable-line react-hooks/exhaustive-deps

  // Debounced search — also passes current siteIds
  useEffect(() => {
    const t = setTimeout(() => searchParties(search, partyType, selectedSiteIds), 220);
    return () => clearTimeout(t);
  }, [search, partyType, selectedSiteIds]);  // eslint-disable-line react-hooks/exhaustive-deps

  // ── Preset selection ───────────────────────────────────────────────────
  const selectPreset = (key) => {
    setPreset(key);
    const p = DATE_PRESETS.find(d => d.key === key);
    if (key !== 'custom' && p) {
      const range = p.get();
      setDateRange(range);
    }
  };

  const effectiveDateRange = preset === 'custom'
    ? { from: customFrom, to: customTo }
    : dateRange;

  // ── Error state for ledger loading ────────────────────────────────────
  const [loadError, setLoadError] = useState(null);

  // Refs to avoid stale closures — always have latest dateRange + siteIds
  const dateRangeRef = React.useRef(effectiveDateRange);
  const siteIdsRef   = React.useRef(selectedSiteIds);
  useEffect(() => { dateRangeRef.current = effectiveDateRange; });
  useEffect(() => { siteIdsRef.current   = selectedSiteIds; });

  // ── Load ledger ────────────────────────────────────────────────────────
  const loadLedger = useCallback(async (partyId) => {
    if (!partyId) return;
    setLoading(true);
    setLoadError(null);
    setSelectedPartyId(partyId);
    try {
      const dr   = dateRangeRef.current;
      const sids = siteIdsRef.current;
      const params = {};
      if (dr?.from)    params.from_date = dr.from;
      if (dr?.to)      params.to_date   = dr.to;
      if (sids?.length) params.site_ids  = sids.join(',');
      const r = await ledgerAPI.getPartyLedger(partyId, params);
      setLedger(r.data);
    } catch (e) {
      const msg = e?.response?.data?.detail || 'Failed to load ledger';
      setLoadError(msg);
      toast.error(msg);
    } finally { setLoading(false); }
  }, []); // refs handle latest values — no stale closure

  const refresh = () => loadLedger(selectedPartyId);

  // ── Export ─────────────────────────────────────────────────────────────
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

  const activeCat = PARTY_CATS.find(c => c.key === partyType) || PARTY_CATS[0];
  const summary   = ledger?.summary || {};
  const closing   = summary.closing_balance || 0;
  const closingPos = closing >= 0;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" data-testid="ledgers-page"
      style={{ background: T.pageBg }}>
      <div className="max-w-7xl mx-auto px-4 py-6">

        {/* ── PAGE HEADER ─────────────────────────────────────────────── */}
        <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229"
          style={{ marginBottom: 20 }}>
          <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 14 }}>
            <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#4f46e5,#7c3aed)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(79,70,229,0.35)' }}>
              <BookOpen style={{ width: 20, height: 20, color: '#fff' }} />
            </div>
            <div>
              <h1 style={{ fontSize: 20, fontWeight: 900, color: T.textPrimary, margin: 0, letterSpacing: '-0.02em' }} data-testid="ledgers-title">
                Ledgers
              </h1>
              <p style={{ fontSize: 10, color: T.textMuted, margin: '3px 0 0' }}>
                Party-wise transaction ledger · Bills, payments & running balance
              </p>
            </div>
          </div>
        </FloatCard>

        <div style={{ display: 'grid', gridTemplateColumns: '220px 1fr', gap: 14, alignItems: 'start' }}>

          {/* ══ LEFT PANEL ══════════════════════════════════════════════ */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>

            {/* Category tabs */}
            <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
              <div style={{ padding: '14px 14px 10px' }}>
                <p style={{ fontSize: 9, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 10px' }}>
                  Party Category
                </p>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                  {PARTY_CATS.map(cat => {
                    const active = partyType === cat.key;
                    return (
                      <button key={cat.key}
                        onClick={() => setPartyType(cat.key)}
                        data-testid={`ledger-party-type-${cat.key}`}
                        style={{
                          width: '100%', textAlign: 'left', padding: '9px 12px',
                          borderRadius: 10, border: 'none', cursor: 'pointer',
                          background: active ? cat.pal.bg : 'transparent',
                          borderLeft: active ? `3px solid ${cat.pal.accent}` : '3px solid transparent',
                          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                          transition: 'all 0.15s',
                        }}>
                        <span style={{ fontSize: 12, fontWeight: active ? 800 : 600, color: active ? cat.pal.accent : '#475569' }}>
                          {cat.label}
                        </span>
                        {active && <ChevronRight style={{ width: 12, height: 12, color: cat.pal.accent }} />}
                      </button>
                    );
                  })}
                </div>
              </div>
            </FloatCard>

            {/* Search + Site filter */}
            <FloatCard bg={activeCat.pal.bg} accent={activeCat.pal.accent} shadow={activeCat.pal.shadow}>
              <div style={{ padding: '14px' }}>
                {/* Search */}
                <div style={{ position: 'relative', marginBottom: 12 }}>
                  <Search style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', width: 13, height: 13, color: '#94a3b8' }} />
                  <input
                    value={search} onChange={e => setSearch(e.target.value)}
                    placeholder={`Search ${activeCat.label.toLowerCase()}...`}
                    data-testid="ledger-search"
                    style={{ width: '100%', height: 36, paddingLeft: 32, paddingRight: 12, fontSize: 12, border: `1.5px solid rgba(${activeCat.pal.shadow},0.2)`, borderRadius: 10, background: 'rgba(255,255,255,0.7)', outline: 'none', boxSizing: 'border-box' }}
                    onFocus={e => e.target.style.borderColor = activeCat.pal.accent}
                    onBlur={e => e.target.style.borderColor = `rgba(${activeCat.pal.shadow},0.2)`}
                  />
                  {search && (
                    <button onClick={() => setSearch('')} style={{ position: 'absolute', right: 8, top: '50%', transform: 'translateY(-50%)', background: 'none', border: 'none', cursor: 'pointer' }}>
                      <X style={{ width: 12, height: 12, color: '#94a3b8' }} />
                    </button>
                  )}
                </div>

                {/* Site filter */}
                {sites && sites.length > 0 && (
                  <div style={{ marginBottom: 10 }}>
                    <p style={{ fontSize: 9, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 6px', display: 'flex', alignItems: 'center', gap: 4 }}>
                      <MapPin style={{ width: 9, height: 9 }} />
                      Site Filter
                      {selectedSiteIds.length > 0 && (
                        <span style={{ fontSize: 8, fontWeight: 900, padding: '1px 6px', borderRadius: 20, background: activeCat.pal.accent, color: '#fff', marginLeft: 4 }}>
                          Active
                        </span>
                      )}
                    </p>
                    {/* Site filter — horizontal scroll, no wrap */}
                    <div style={{ display: 'flex', alignItems: 'center', gap: 5, overflowX: 'auto', paddingBottom: 2, scrollbarWidth: 'none' }} data-testid="site-filter">
                      <button onClick={() => setSelectedSiteIds([])} data-testid="site-filter-all"
                        style={{ fontSize: 9, fontWeight: 700, padding: '3px 10px', borderRadius: 20, border: 'none', cursor: 'pointer', whiteSpace: 'nowrap', flexShrink: 0,
                          background: selectedSiteIds.length === 0 ? activeCat.pal.accent : 'rgba(255,255,255,0.7)',
                          color: selectedSiteIds.length === 0 ? '#fff' : '#64748b',
                          boxShadow: selectedSiteIds.length === 0 ? `0 2px 6px rgba(${activeCat.pal.shadow},0.3)` : 'none',
                        }}>
                        All
                      </button>
                      {(sites || []).map(s => (
                        <button key={s.id} onClick={() => setSelectedSiteIds(p => p.includes(s.id) ? p.filter(x => x !== s.id) : [...p, s.id])}
                          data-testid={`site-filter-${s.id}`}
                          style={{ fontSize: 9, fontWeight: 700, padding: '3px 10px', borderRadius: 20, border: 'none', cursor: 'pointer', whiteSpace: 'nowrap', flexShrink: 0,
                            background: selectedSiteIds.includes(s.id) ? activeCat.pal.accent : 'rgba(255,255,255,0.7)',
                            color: selectedSiteIds.includes(s.id) ? '#fff' : '#64748b',
                            boxShadow: selectedSiteIds.includes(s.id) ? `0 2px 6px rgba(${activeCat.pal.shadow},0.3)` : 'none',
                          }}>
                          {s.name}
                        </button>
                      ))}
                    </div>
                    {selectedSiteIds.length > 0 && (
                      <p style={{ fontSize: 9, color: activeCat.pal.accent, margin: '5px 0 0', fontWeight: 600 }}>
                        Showing {activeCat.label.toLowerCase()} with activity in selected site{selectedSiteIds.length > 1 ? 's' : ''}
                      </p>
                    )}
                  </div>
                )}

                {/* Party list */}
                <div style={{ maxHeight: 380, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 4 }}>
                  {partyLoading ? (
                    <div style={{ display: 'flex', justifyContent: 'center', padding: '20px 0' }}>
                      <Loader2 style={{ width: 20, height: 20, color: activeCat.pal.accent, animation: 'spin 1s linear infinite' }} />
                    </div>
                  ) : parties.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: '20px 8px' }}>
                      <p style={{ fontSize: 11, color: '#94a3b8', margin: '0 0 4px' }}>
                        {selectedSiteIds.length > 0
                          ? `No ${activeCat.label.toLowerCase()} found for selected site${selectedSiteIds.length > 1 ? 's' : ''}`
                          : `No ${activeCat.label.toLowerCase()} found`}
                      </p>
                      {selectedSiteIds.length > 0 && (
                        <button onClick={() => setSelectedSiteIds([])}
                          style={{ fontSize: 10, color: activeCat.pal.accent, background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline' }}>
                          Show all sites
                        </button>
                      )}
                    </div>
                  ) : parties.map(p => {
                    const isSelected = selectedPartyId === p.id;
                    return (
                      <button key={p.id} onClick={() => loadLedger(p.id)} data-testid={`party-${p.id}`}
                        style={{
                          width: '100%', textAlign: 'left', padding: '9px 12px', borderRadius: 10, border: 'none', cursor: 'pointer',
                          background: isSelected ? `rgba(${activeCat.pal.shadow},0.12)` : 'rgba(255,255,255,0.5)',
                          borderLeft: isSelected ? `3px solid ${activeCat.pal.accent}` : '3px solid transparent',
                          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                          transition: 'all 0.12s',
                        }}
                        onMouseEnter={e => { if (!isSelected) e.currentTarget.style.background = `rgba(${activeCat.pal.shadow},0.06)`; }}
                        onMouseLeave={e => { if (!isSelected) e.currentTarget.style.background = 'rgba(255,255,255,0.5)'; }}
                      >
                        <span style={{ fontSize: 12, fontWeight: isSelected ? 800 : 600, color: isSelected ? activeCat.pal.accent : '#1e293b', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {p.name}
                        </span>
                        {p.code && <span style={{ fontSize: 9, color: '#94a3b8', flexShrink: 0, marginLeft: 6 }}>{p.code}</span>}
                      </button>
                    );
                  })}
                </div>
              </div>
            </FloatCard>
          </div>

          {/* ══ RIGHT PANEL ═════════════════════════════════════════════ */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            {/* Date Range Presets + Export */}
            <FloatCard bg={T.cardBg} accent={T.primary} shadow="13,148,136">
              <div style={{ padding: '14px 16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
                  {/* Presets */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                    <CalendarDays style={{ width: 14, height: 14, color: '#0d9488', flexShrink: 0 }} />
                    {DATE_PRESETS.map(p => (
                      <button key={p.key} onClick={() => selectPreset(p.key)}
                        style={{ fontSize: 10, fontWeight: 800, padding: '5px 12px', borderRadius: 20, border: 'none', cursor: 'pointer',
                          background: preset === p.key ? '#0d9488' : 'rgba(13,148,136,0.07)',
                          color: preset === p.key ? '#fff' : '#0d9488',
                          boxShadow: preset === p.key ? '0 2px 8px rgba(13,148,136,0.3)' : 'none',
                          transition: 'all 0.15s' }}>
                        {p.label}
                      </button>
                    ))}
                  </div>

                  {/* Export + Apply */}
                  {ledger && (
                    <div style={{ display: 'flex', gap: 7, flexShrink: 0 }}>
                      <button onClick={refresh}
                        style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '6px 12px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)' }}>
                        <Filter style={{ width: 12, height: 12 }} />Apply
                      </button>
                      <button onClick={() => handleExport('excel')} disabled={exporting} data-testid="export-excel-btn"
                        style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '6px 12px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 8, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.2)', opacity: exporting ? 0.6 : 1 }}>
                        <FileSpreadsheet style={{ width: 12, height: 12 }} />Excel
                      </button>
                      <button onClick={() => handleExport('pdf')} disabled={exporting} data-testid="export-pdf-btn"
                        style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '6px 12px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.2)', opacity: exporting ? 0.6 : 1 }}>
                        <FileText style={{ width: 12, height: 12 }} />PDF
                      </button>
                    </div>
                  )}
                </div>

                {/* Custom date range */}
                {preset === 'custom' && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: 12, paddingTop: 12, borderTop: '1px solid rgba(13,148,136,0.1)' }}>
                    <span style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, flexShrink: 0 }}>From</span>
                    <input type="date" value={customFrom} onChange={e => setCustomFrom(e.target.value)}
                      data-testid="ledger-date-from"
                      style={{ height: 34, padding: '0 10px', fontSize: 12, border: '1.5px solid rgba(13,148,136,0.2)', borderRadius: 8, outline: 'none' }} />
                    <span style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, flexShrink: 0 }}>To</span>
                    <input type="date" value={customTo} onChange={e => setCustomTo(e.target.value)}
                      data-testid="ledger-date-to"
                      style={{ height: 34, padding: '0 10px', fontSize: 12, border: '1.5px solid rgba(13,148,136,0.2)', borderRadius: 8, outline: 'none' }} />
                    <button onClick={refresh}
                      style={{ height: 34, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#fff', background: '#0d9488', border: 'none', borderRadius: 8, cursor: 'pointer' }}>
                      Go
                    </button>
                  </div>
                )}

                {/* Show active date range */}
                {effectiveDateRange.from || effectiveDateRange.to ? (
                  <div style={{ marginTop: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
                    <span style={{ fontSize: 9, fontWeight: 700, color: '#0d9488', padding: '2px 8px', borderRadius: 20, background: 'rgba(13,148,136,0.08)' }}>
                      {effectiveDateRange.from || '—'} → {effectiveDateRange.to || 'Today'}
                    </span>
                  </div>
                ) : null}
              </div>
            </FloatCard>

            {/* Empty state */}
            {!ledger && !loading && (
              <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
                <div style={{ padding: '60px 20px', textAlign: 'center' }}>
                  <div style={{ width: 64, height: 64, borderRadius: 18, background: 'linear-gradient(135deg,#7c3aed,#6d28d9)', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 16px', boxShadow: '0 8px 24px rgba(124,58,237,0.3)' }}>
                    <BookOpen style={{ width: 28, height: 28, color: '#fff' }} />
                  </div>
                  <h2 style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: '0 0 8px' }}>Select a Party</h2>
                  <p style={{ fontSize: 12, color: '#94a3b8', margin: 0 }}>
                    Choose a {activeCat.label.toLowerCase().slice(0,-1)} from the left panel to view their ledger
                  </p>
                </div>
              </FloatCard>
            )}

            {/* Loading */}
            {loading && (
              <FloatCard bg={T.cardBg} accent={T.primary} shadow="13,148,136">
                <div style={{ padding: '60px 20px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12 }}>
                  <Loader2 style={{ width: 32, height: 32, color: '#0d9488', animation: 'spin 1s linear infinite' }} />
                  <p style={{ fontSize: 12, color: '#94a3b8', margin: 0 }}>Loading ledger…</p>
                </div>
              </FloatCard>
            )}

            {/* Error state */}
            {loadError && !loading && (
              <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
                <div style={{ padding: '40px 20px', textAlign: 'center' }}>
                  <p style={{ fontSize: 13, fontWeight: 700, color: '#e11d48', margin: '0 0 6px' }}>Failed to load ledger</p>
                  <p style={{ fontSize: 11, color: '#64748b', margin: '0 0 16px' }}>{loadError}</p>
                  <button onClick={refresh}
                    style={{ padding: '8px 20px', borderRadius: 8, background: '#e11d48', color: '#fff', border: 'none', cursor: 'pointer', fontSize: 12, fontWeight: 700 }}>
                    Retry
                  </button>
                </div>
              </FloatCard>
            )}

            {/* Ledger content */}
            {ledger && !loading && (
              <>
                {/* Party header */}
                <FloatCard bg={activeCat.pal.bg} accent={activeCat.pal.accent} shadow={activeCat.pal.shadow}>
                  <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', gap: 14 }}>
                    <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${activeCat.pal.accent},rgba(${activeCat.pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 12px rgba(${activeCat.pal.shadow},0.3)` }}>
                      <BookOpen style={{ width: 18, height: 18, color: '#fff' }} />
                    </div>
                    <div>
                      <h2 style={{ fontSize: 17, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="ledger-party-name">
                        {ledger.party.name}
                      </h2>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4 }}>
                        <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: `rgba(${activeCat.pal.shadow},0.12)`, color: activeCat.pal.accent, textTransform: 'capitalize' }}>
                          {ledger.party.party_type.replace(/_/g, ' ')}
                        </span>
                        {selectedSiteIds.length > 0 && (
                          <span style={{ fontSize: 9, fontWeight: 700, color: '#64748b' }}>· {selectedSiteIds.length} site(s) filtered</span>
                        )}
                        {ledger.entries?.length > 0 && (
                          <span style={{ fontSize: 9, fontWeight: 700, color: '#64748b' }}>· {ledger.entries.length} transactions</span>
                        )}
                      </div>
                    </div>
                  </div>
                </FloatCard>

                {/* Summary KPI cards */}
                <SectionLabel text="Account Summary" />
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }}>
                  <SummaryCard label="Opening Balance" value={summary.opening_balance}
                    sub={summary.opening_balance >= 0 ? 'Dr — We Owe' : 'Cr — They Owe'}
                    pal={PALETTE[6]} />
                  <SummaryCard label="Total Bills (Dr)" value={summary.total_debit}
                    sub="Purchases / services billed"
                    pal={PALETTE[4]} />
                  <SummaryCard label="Total Paid (Cr)" value={summary.total_credit}
                    sub="Payments made"
                    pal={PALETTE[3]} />
                  <FloatCard
                    bg={closingPos ? 'linear-gradient(145deg,#f0fdf4,#dcfce7)' : 'linear-gradient(145deg,#fff1f2,#ffe4e6)'}
                    accent={closingPos ? '#059669' : '#e11d48'}
                    shadow={closingPos ? '5,150,105' : '225,29,72'}>
                    <div style={{ padding: '14px 16px' }} data-testid="closing-balance">
                      <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>Closing Balance</p>
                      <p style={{ fontSize: 18, fontWeight: 900, color: closingPos ? '#059669' : '#e11d48', margin: 0, letterSpacing: '-0.02em' }}>
                        {formatCurrency(Math.abs(closing))}
                      </p>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginTop: 3 }}>
                        {closingPos
                          ? <TrendingDown style={{ width: 10, height: 10, color: '#e11d48' }} />
                          : <TrendingUp style={{ width: 10, height: 10, color: '#059669' }} />}
                        <p style={{ fontSize: 9, color: '#94a3b8', margin: 0, fontWeight: 600 }}>
                          {closing >= 0 ? 'Dr — We Owe Them' : 'Cr — They Owe Us'}
                        </p>
                      </div>
                    </div>
                  </FloatCard>
                </div>

                {/* Transaction Table */}
                <SectionLabel text={`Transactions (${ledger.entries?.length || 0})`} />
                <FloatCard bg={T.cardBg} accent="#4f46e5" shadow="79,70,229">
                  {!ledger.entries?.length ? (
                    <div style={{ padding: '40px 20px', textAlign: 'center' }}>
                      <p style={{ fontSize: 13, color: '#94a3b8' }}>No transactions found for this period</p>
                    </div>
                  ) : (
                    <div style={{ overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                        <thead>
                          <tr style={{ background: 'linear-gradient(90deg,rgba(79,70,229,0.07),rgba(79,70,229,0.03))' }}>
                            {['Date', 'Type', 'Ref No', 'Attach', 'Site', 'Description', 'Debit (Bills)', 'Credit (Paid)', 'Balance'].map((h, i) => (
                              <th key={i} style={{
                                padding: '10px 12px', fontSize: 9, fontWeight: 800, color: '#4f46e5',
                                textTransform: 'uppercase', letterSpacing: '0.12em',
                                textAlign: i >= 6 ? 'right' : 'left',
                                borderBottom: '2px solid rgba(79,70,229,0.1)',
                                whiteSpace: 'nowrap', position: 'sticky', top: 0,
                                background: 'rgba(238,242,255,0.98)',
                              }}>
                                {h}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {/* Opening row */}
                          <tr style={{ background: 'rgba(79,70,229,0.04)', borderBottom: '1px solid rgba(79,70,229,0.08)' }}>
                            <td colSpan={6} style={{ padding: '9px 12px', fontSize: 11, fontWeight: 700, color: '#4f46e5' }}>
                              Opening Balance
                            </td>
                            <td style={{ padding: '9px 12px', textAlign: 'right', fontSize: 11, fontWeight: 700, color: '#e11d48' }}>
                              {summary.opening_balance > 0 ? formatCurrency(summary.opening_balance) : '—'}
                            </td>
                            <td style={{ padding: '9px 12px', textAlign: 'right', fontSize: 11, fontWeight: 700, color: '#059669' }}>
                              {summary.opening_balance < 0 ? formatCurrency(Math.abs(summary.opening_balance)) : '—'}
                            </td>
                            <td style={{ padding: '9px 12px', textAlign: 'right', fontSize: 11, fontWeight: 800, color: '#0f172a' }}>
                              {formatCurrency(Math.abs(summary.opening_balance))}
                            </td>
                          </tr>

                          {/* Entries — using React.Fragment for remarks sub-row */}
                          {ledger.entries.map((entry, idx) => {
                            const rowBg = idx % 2 === 0 ? '#fff' : 'rgba(79,70,229,0.015)';
                            return (
                              <React.Fragment key={idx}>
                                <tr
                                  style={{ background: rowBg, borderBottom: entry.remarks ? 'none' : '1px solid rgba(79,70,229,0.05)', transition: 'background 0.1s' }}
                                  onMouseEnter={e => { e.currentTarget.style.background = 'rgba(79,70,229,0.04)'; if (e.currentTarget.nextElementSibling) e.currentTarget.nextElementSibling.style.background = 'rgba(79,70,229,0.04)'; }}
                                  onMouseLeave={e => { e.currentTarget.style.background = rowBg; if (e.currentTarget.nextElementSibling) e.currentTarget.nextElementSibling.style.background = rowBg; }}
                                >
                                  <td style={{ padding: '9px 12px', whiteSpace: 'nowrap', color: '#475569', fontSize: 11 }}>{formatDate(entry.date)}</td>
                                  <td style={{ padding: '9px 12px' }}><TypeBadge type={entry.type} /></td>
                                  <td style={{ padding: '9px 12px', fontWeight: 700, color: '#0f172a', fontSize: 11, whiteSpace: 'nowrap' }}>{entry.ref_no}</td>
                                  <td style={{ padding: '6px 12px' }}><LedgerEntryHeart entry={entry} /></td>
                                  <td style={{ padding: '9px 12px', fontSize: 10, color: '#64748b', whiteSpace: 'nowrap' }}>{entry.site_name || '—'}</td>
                                  <td style={{ padding: '9px 12px', maxWidth: 200 }}>
                                    <p style={{ fontSize: 11, color: '#1e293b', margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{entry.description}</p>
                                  </td>
                                  <td style={{ padding: '9px 12px', textAlign: 'right', fontWeight: 700, color: '#e11d48', fontFamily: 'monospace', fontSize: 12 }}>
                                    {entry.debit > 0 ? formatCurrency(entry.debit) : '—'}
                                  </td>
                                  <td style={{ padding: '9px 12px', textAlign: 'right', fontWeight: 700, color: '#059669', fontFamily: 'monospace', fontSize: 12 }}>
                                    {entry.credit > 0 ? formatCurrency(entry.credit) : '—'}
                                  </td>
                                  <td style={{ padding: '9px 12px', textAlign: 'right', fontWeight: 800, color: '#0f172a', fontFamily: 'monospace', fontSize: 12 }}>
                                    {formatCurrency(Math.abs(entry.balance))}
                                  </td>
                                </tr>
                                {/* Full-width note row — starts from col 1, full table width */}
                                {entry.remarks && (
                                  <tr style={{ background: rowBg, borderBottom: '1px solid rgba(79,70,229,0.05)' }}>
                                    <td colSpan={9} style={{ padding: '0 12px 8px 12px' }}>
                                      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 5 }}>
                                        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0, marginTop: 2 }}><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                                        <span style={{ fontSize: 10, color: '#64748b', lineHeight: 1.5, wordBreak: 'break-word' }}>{entry.remarks}</span>
                                      </div>
                                    </td>
                                  </tr>
                                )}
                              </React.Fragment>
                            );
                          })}

                          {/* Closing row — deep purple */}
                          <tr style={{ background: 'linear-gradient(135deg,#1e1b4b,#312e81)', borderTop: '2px solid rgba(255,255,255,0.1)' }}>
                            <td colSpan={6} style={{ padding: '10px 12px', fontSize: 11, fontWeight: 900, color: 'rgba(255,255,255,0.7)', letterSpacing: '0.05em' }}>
                              CLOSING BALANCE
                            </td>
                            <td style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, fontSize: 12, color: '#fca5a5' }}>
                              {formatCurrency(summary.total_debit)}
                            </td>
                            <td style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, fontSize: 12, color: '#6ee7b7' }}>
                              {formatCurrency(summary.total_credit)}
                            </td>
                            <td style={{ padding: '10px 12px', textAlign: 'right', fontWeight: 900, fontSize: 13 }}>
                              <span style={{ color: closingPos ? '#fca5a5' : '#6ee7b7' }}>
                                {formatCurrency(Math.abs(closing))}
                              </span>
                              <span style={{ fontSize: 8, color: 'rgba(255,255,255,0.4)', display: 'block', letterSpacing: '0.06em' }}>
                                {closing >= 0 ? 'DR (WE OWE)' : 'CR (THEY OWE)'}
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
      </div>
    </div>
  );
};

export default LedgersPage;
