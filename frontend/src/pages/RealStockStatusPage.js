import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatRate } from '../services/api';
import {
  ArrowLeft, Package, Loader2, ChevronDown, ChevronUp, Filter, X,
  ArrowUpRight, ArrowDownLeft,
  Warehouse, DollarSign, ArrowLeftRight, BarChart3, RefreshCw,
  Search, Check, ChevronsUpDown
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { PartyPurchases } from '../components/reports/PartyPurchases';
import { toast } from 'sonner';
import axios from '../services/managedAxios';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });


// ── ItemMultiPicker: from COMPANY master, filtered by selected sites when provided ──
const ItemMultiPicker = ({ selectedIds, onChange, siteIds = [] }) => {
  const [open, setOpen]       = useState(false);
  const [query, setQuery]     = useState('');
  const [items, setItems]     = useState([]);
  const [loading, setLoading] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const h = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, []);

  const load = useCallback(async (q = '') => {
    setLoading(true);
    try {
      const params = {};
      if (q) params.search = q;
      if (siteIds.length) params.site_ids = siteIds.join(',');
      const r = await api.get('/api/inventory/items-company', { params });
      setItems(r.data?.items || []);
    } catch { setItems([]); } finally { setLoading(false); }
  }, [siteIds]);

  // Reload items whenever site selection changes or picker opens
  useEffect(() => { if (open) load(''); }, [open, load]);
  useEffect(() => { load(''); }, [siteIds, load]); // refresh on site change (clears stale items)
  useEffect(() => {
    if (!open) return;
    const t = setTimeout(() => load(query), 300);
    return () => clearTimeout(t);
  }, [query, open, load]);

  const toggle = id => onChange(selectedIds.includes(id) ? selectedIds.filter(x => x !== id) : [...selectedIds, id]);
  const isAll = selectedIds.length === 0;
  const names = items.filter(i => selectedIds.includes(i.item_id)).map(i => i.item_name);

  return (
    <div ref={ref} className="relative">
      <button type="button" data-testid="rss-item-filter"
        onClick={() => setOpen(o => !o)}
        className="flex h-9 w-full items-center justify-between rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm hover:border-teal-400 text-left transition">
        <div className="flex items-center gap-1 flex-1 min-w-0 overflow-hidden">
          {isAll
            ? <span className="text-muted-foreground">All Items</span>
            : <>
                {names.slice(0, 2).map(n => <span key={n} className="shrink-0 bg-teal-100 text-teal-800 text-xs font-semibold px-2 py-0.5 rounded-full">{n}</span>)}
                {selectedIds.length > 2 && <span className="text-xs text-slate-500 shrink-0">+{selectedIds.length - 2}</span>}
              </>
          }
        </div>
        <div className="flex items-center gap-1 shrink-0 ml-1">
          {!isAll && <button type="button" onClick={e => { e.stopPropagation(); onChange([]); }}><X className="h-3.5 w-3.5 text-muted-foreground hover:text-red-500" /></button>}
          <ChevronsUpDown className="h-4 w-4 text-muted-foreground" />
        </div>
      </button>

      {open && (
        <div className="absolute w-full min-w-[280px] rounded-md border bg-white shadow-lg" style={{ zIndex: 9999, top: '100%', marginTop: 4 }}>
          <div className="p-2 border-b">
            <div className="relative">
              <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <input autoFocus type="text"
                className="w-full h-8 pl-7 pr-2 text-sm border rounded-sm focus:outline-none focus:ring-1 focus:ring-teal-500"
                placeholder="Search items..." value={query}
                onChange={e => setQuery(e.target.value)}
                onKeyDown={e => e.key === 'Escape' && setOpen(false)} />
            </div>
          </div>
          {/* Select All first */}
          <div className="px-1.5 py-1 border-b">
            <button type="button" onClick={() => { onChange([]); setOpen(false); }}
              className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-sm font-semibold transition ${isAll ? 'bg-teal-600 text-white' : 'hover:bg-slate-50 text-slate-700'}`}>
              <div className={`w-4 h-4 rounded border-2 flex items-center justify-center shrink-0 ${isAll ? 'border-white bg-white' : 'border-slate-300'}`}>
                {isAll && <Check className="w-2.5 h-2.5 text-teal-600" />}
              </div>
              Select All Items
              <span className={`ml-auto text-xs ${isAll ? 'text-teal-100' : 'text-slate-400'}`}>{items.length} total</span>
            </button>
          </div>
          <div className="max-h-52 overflow-y-auto p-1">
            {loading
              ? <div className="py-4 flex justify-center"><Loader2 className="h-5 w-5 animate-spin text-teal-500" /></div>
              : items.length === 0
                ? <p className="py-3 text-center text-xs text-muted-foreground">{query ? `No items matching "${query}"` : 'No items found'}</p>
                : items.map(item => {
                    const checked = selectedIds.includes(item.item_id);
                    return (
                      <button key={item.item_id} type="button" onClick={() => toggle(item.item_id)}
                        className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-sm transition ${checked ? 'bg-teal-50 text-teal-800' : 'hover:bg-slate-50 text-slate-700'}`}>
                        <div className={`w-4 h-4 rounded border-2 flex items-center justify-center shrink-0 ${checked ? 'border-teal-500 bg-teal-500' : 'border-slate-300'}`}>
                          {checked && <Check className="w-2.5 h-2.5 text-white" />}
                        </div>
                        <span className="flex-1 text-left font-medium truncate">{item.item_name}</span>
                        <span className="text-xs text-slate-400 shrink-0">{item.unit}</span>
                      </button>
                    );
                  })
            }
          </div>
          <div className="border-t px-3 py-1.5 bg-slate-50 flex items-center justify-between">
            <p className="text-[10px] text-slate-400">Company database · {items.length} items</p>
            {selectedIds.length > 0 && <span className="text-[10px] font-bold text-teal-700 bg-teal-100 px-2 py-0.5 rounded-full">{selectedIds.length} selected</span>}
          </div>
        </div>
      )}
    </div>
  );
};


// ═══ THEME — matches Company Report exactly ═══════════════════════
const KPI_SECTIONS = [
  { accent: '#0d9488', shadow: '13,148,136',  bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#d1fae5)' },  // teal  — Stock Qty
  { accent: '#7c3aed', shadow: '124,58,237',  bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe,#ddd6fe)' },  // violet — Stock Value
  { accent: '#e11d48', shadow: '225,29,72',   bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fce7f3)' },  // rose  — Sent
  { accent: '#059669', shadow: '5,150,105',   bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#d1fae5)' },  // green — Received
  { accent: '#d97706', shadow: '217,119,6',   bg: 'linear-gradient(145deg,#fffbeb,#fef3c7,#fde68a)' },  // amber — Net
  { accent: '#0284c7', shadow: '2,132,199',   bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe,#bae6fd)' },  // sky   — Movement
];

const FloatCard = ({ children, bg, accent, shadow, style = {}, onClick }) => {
  const [hovered, setHovered] = useState(false);
  return (
    <div
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        background: bg,
        borderRadius: 16,
        borderTop: '1.5px solid rgba(255,255,255,0.9)',
        borderLeft: '1px solid rgba(255,255,255,0.7)',
        borderRight: '1px solid rgba(255,255,255,0.3)',
        borderBottom: `3px solid rgba(${shadow},0.22)`,
        boxShadow: hovered
          ? `0 4px 8px rgba(${shadow},0.13),0 16px 36px rgba(${shadow},0.20),0 32px 64px rgba(${shadow},0.12),0 1px 0 rgba(255,255,255,0.9) inset`
          : `0 2px 4px rgba(${shadow},0.10),0 8px 20px rgba(${shadow},0.14),0 20px 48px rgba(${shadow},0.10),0 1px 0 rgba(255,255,255,0.9) inset`,
        transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
        transform: hovered ? 'translateY(-2px)' : 'none',
        overflow: 'hidden',
        cursor: onClick ? 'pointer' : 'default',
        ...style,
      }}
    >
      {children}
    </div>
  );
};

const SectionLabel = ({ text }) => (
  <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.12em', textTransform: 'uppercase', marginBottom: 16, marginTop: 4 }}>
    {text}
  </p>
);

// ═══ EXPANDABLE KPI SECTION ═══════════════════════════════════════
const KpiSection = ({ title, icon: Icon, themeIdx, children, visible = true, badge, defaultExpanded = true }) => {
  const [expanded, setExpanded] = useState(defaultExpanded);
  const [showAll, setShowAll]   = useState(false);
  if (!visible) return null;
  const t = KPI_SECTIONS[themeIdx] || KPI_SECTIONS[0];
  const items = React.Children.toArray(children);
  const displayed = showAll ? items : items.slice(0, 3);

  return (
    <FloatCard bg={t.bg} accent={t.accent} shadow={t.shadow}>
      <button type="button" onClick={() => setExpanded(!expanded)}
        style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 16px', background: 'none', border: 'none', cursor: 'pointer' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ padding: 8, borderRadius: 10, background: 'rgba(255,255,255,0.7)', boxShadow: `0 2px 6px rgba(${t.shadow},0.18)` }}>
            <Icon style={{ width: 16, height: 16, color: t.accent }} />
          </div>
          <span style={{ fontSize: 13, fontWeight: 800, color: '#0f172a' }}>{title}</span>
          {badge && <span style={{ fontSize: 11, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: `rgba(${t.shadow},0.12)`, color: t.accent }}>{badge}</span>}
        </div>
        {expanded
          ? <ChevronUp style={{ width: 15, height: 15, color: '#94a3b8' }} />
          : <ChevronDown style={{ width: 15, height: 15, color: '#94a3b8' }} />}
      </button>
      {expanded && (
        <div style={{ padding: '0 12px 12px', display: 'flex', flexDirection: 'column', gap: 8 }}>
          {displayed}
          {items.length > 3 && (
            <button type="button" onClick={() => setShowAll(!showAll)}
              style={{ width: '100%', textAlign: 'center', fontSize: 11, fontWeight: 700, color: t.accent, padding: '8px', background: 'rgba(255,255,255,0.5)', borderRadius: 8, border: 'none', cursor: 'pointer' }}>
              {showAll ? 'Show Less' : `View All ${items.length} Items`}
            </button>
          )}
        </div>
      )}
    </FloatCard>
  );
};

// ═══ ITEM ROW (expandable site list) ══════════════════════════════
const ItemRow = ({ item, unit, mainValue, mainLabel, sites, siteKey, themeIdx }) => {
  const [exp, setExp] = useState(false);
  const t = KPI_SECTIONS[themeIdx] || KPI_SECTIONS[0];
  return (
    <div style={{ background: '#fff', borderRadius: 12, border: '1px solid rgba(0,0,0,0.06)', boxShadow: '0 1px 4px rgba(0,0,0,0.05)', overflow: 'hidden' }}>
      <button type="button" onClick={() => setExp(!exp)}
        style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '11px 14px', background: 'none', border: 'none', cursor: 'pointer' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Package style={{ width: 14, height: 14, color: '#94a3b8' }} />
          <span style={{ fontSize: 12, fontWeight: 700, color: '#1e293b' }}>{item}</span>
          {unit && <span style={{ fontSize: 9, color: '#94a3b8', background: '#f1f5f9', padding: '1px 6px', borderRadius: 4 }}>{unit}</span>}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ textAlign: 'right' }}>
            <p style={{ fontSize: 9, color: '#94a3b8', margin: 0 }}>{mainLabel}</p>
            <p style={{ fontSize: 13, fontWeight: 900, color: t.accent, margin: 0, letterSpacing: '-0.01em' }}>{mainValue}</p>
          </div>
          {sites && sites.length > 1 && (exp
            ? <ChevronUp style={{ width: 13, height: 13, color: '#94a3b8' }} />
            : <ChevronDown style={{ width: 13, height: 13, color: '#94a3b8' }} />)}
        </div>
      </button>
      {exp && sites?.length > 0 && (
        <div style={{ borderTop: '1px solid #f1f5f9', padding: '8px 14px 10px', display: 'flex', flexDirection: 'column', gap: 4 }}>
          {sites.map((s, i) => (
            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
              <span style={{ fontSize: 11, color: '#64748b' }}>{s.site || s.name}</span>
              <span style={{ fontSize: 11, fontWeight: 700, color: '#1e293b' }}>
                {typeof s[siteKey] === 'number' ? (siteKey === 'value' ? formatCurrency(s[siteKey]) : s[siteKey].toLocaleString('en-IN')) : s[siteKey]}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// ═══ TRANSFER ROW ══════════════════════════════════════════════════
const DEEP_PURPLE = 'linear-gradient(135deg,#1e1b4b,#312e81)';
const TransferRow = ({ item, qty, value, isTotal, toSites, fromSites, themeIdx }) => {
  const [exp, setExp] = useState(false);
  const t = KPI_SECTIONS[themeIdx] || KPI_SECTIONS[0];
  const sites = toSites || fromSites || [];
  return (
    <div style={{
      background: isTotal ? DEEP_PURPLE : '#fff',
      borderRadius: 12,
      border: isTotal ? '1px solid rgba(49,46,129,0.3)' : '1px solid rgba(0,0,0,0.06)',
      boxShadow: isTotal ? '0 4px 12px rgba(49,46,129,0.25)' : '0 1px 4px rgba(0,0,0,0.05)',
      overflow: 'hidden'
    }}>
      <button type="button" onClick={() => sites.length > 0 && setExp(!exp)}
        style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '11px 14px', background: 'none', border: 'none', cursor: sites.length > 0 ? 'pointer' : 'default' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {isTotal ? <BarChart3 style={{ width: 14, height: 14, color: 'rgba(255,255,255,0.8)' }} /> : <Package style={{ width: 14, height: 14, color: '#94a3b8' }} />}
          <span style={{ fontSize: 12, fontWeight: isTotal ? 900 : 700, color: isTotal ? '#fff' : '#1e293b' }}>{item}</span>
          {sites.length > 0 && !isTotal && <span style={{ fontSize: 9, color: '#94a3b8' }}>({sites.length} sites)</span>}
        </div>
        <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
          {qty !== undefined && <div style={{ textAlign: 'right' }}>
            <p style={{ fontSize: 9, color: isTotal ? 'rgba(255,255,255,0.55)' : '#94a3b8', margin: 0 }}>Qty</p>
            <p style={{ fontSize: 11, fontWeight: 700, color: isTotal ? '#e0e7ff' : '#1e293b', margin: 0 }}>{typeof qty === 'number' ? qty.toLocaleString('en-IN') : qty}</p>
          </div>}
          <div style={{ textAlign: 'right' }}>
            <p style={{ fontSize: 9, color: isTotal ? 'rgba(255,255,255,0.55)' : '#94a3b8', margin: 0 }}>Value</p>
            <p style={{ fontSize: 13, fontWeight: 900, color: isTotal ? '#fff' : '#1e293b', margin: 0 }}>{formatCurrency(value)}</p>
          </div>
        </div>
      </button>
      {exp && sites.length > 0 && (
        <div style={{ borderTop: '1px solid #f1f5f9', padding: '8px 14px 10px', display: 'flex', flexDirection: 'column', gap: 4, background: '#fff' }}>
          {sites.map((s, i) => (
            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
              <span style={{ fontSize: 11, color: '#64748b' }}>{toSites ? 'To' : 'From'}: {s.site}</span>
              <span style={{ fontSize: 11, fontWeight: 700, color: '#1e293b' }}>{s.qty?.toLocaleString('en-IN')} — {formatCurrency(s.value)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// ═══ NET EFFECT ROW ════════════════════════════════════════════════
const NetEffectRow = ({ item, sent, received, net, effect, isTotal, themeIdx }) => {
  const t = KPI_SECTIONS[themeIdx] || KPI_SECTIONS[0];
  return (
    <div style={{ background: isTotal ? `rgba(${t.shadow},0.06)` : '#fff', borderRadius: 12, border: '1px solid rgba(0,0,0,0.06)', padding: '11px 14px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
        <span style={{ fontSize: 12, fontWeight: isTotal ? 900 : 700, color: '#1e293b' }}>{item}</span>
        <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20,
          background: effect === 'Income' ? 'rgba(5,150,105,0.1)' : effect === 'Expense' ? 'rgba(220,38,38,0.1)' : '#f1f5f9',
          color: effect === 'Income' ? '#059669' : effect === 'Expense' ? '#dc2626' : '#64748b' }}>
          {effect === 'Income' ? '▲ ' : effect === 'Expense' ? '▼ ' : '— '}{effect}
        </span>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 4 }}>
        <div><p style={{ fontSize: 9, color: '#94a3b8', margin: '0 0 2px' }}>Sent</p><p style={{ fontSize: 11, fontWeight: 700, color: '#dc2626', margin: 0 }}>{formatCurrency(sent)}</p></div>
        <div><p style={{ fontSize: 9, color: '#94a3b8', margin: '0 0 2px' }}>Received</p><p style={{ fontSize: 11, fontWeight: 700, color: '#059669', margin: 0 }}>{formatCurrency(received)}</p></div>
        <div><p style={{ fontSize: 9, color: '#94a3b8', margin: '0 0 2px' }}>Net</p><p style={{ fontSize: 12, fontWeight: 900, color: net >= 0 ? '#059669' : '#dc2626', margin: 0 }}>{formatCurrency(Math.abs(net))}</p></div>
      </div>
    </div>
  );
};

// ═══ ITEM DETAIL CARD (premium style, themed by index) ══════════
const ITEM_THEMES = [
  { accent: '#0d9488', shadow: '13,148,136',  bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)',  grad: 'linear-gradient(135deg,#14b8a6,#0891b2)' },
  { accent: '#7c3aed', shadow: '124,58,237',  bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe)',  grad: 'linear-gradient(135deg,#7c3aed,#6d28d9)' },
  { accent: '#059669', shadow: '5,150,105',   bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7)',  grad: 'linear-gradient(135deg,#059669,#16a34a)' },
  { accent: '#0284c7', shadow: '2,132,199',   bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe)',  grad: 'linear-gradient(135deg,#0284c7,#0369a1)' },
  { accent: '#d97706', shadow: '217,119,6',   bg: 'linear-gradient(145deg,#fffbeb,#fef3c7)',  grad: 'linear-gradient(135deg,#f59e0b,#d97706)' },
  { accent: '#e11d48', shadow: '225,29,72',   bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6)',  grad: 'linear-gradient(135deg,#e11d48,#be123c)' },
];
const ItemDetailCard = ({ card, idx = 0 }) => {
  const t = ITEM_THEMES[idx % ITEM_THEMES.length];
  return (
    <FloatCard bg={t.bg} accent={t.accent} shadow={t.shadow}>
      <div style={{ padding: '14px 16px 10px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: `1px solid rgba(${t.shadow},0.1)` }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ padding: '7px', borderRadius: 10, background: t.grad, boxShadow: `0 4px 10px rgba(${t.shadow},0.3)` }}>
            <Package style={{ width: 16, height: 16, color: '#fff' }} />
          </div>
          <div>
            <p style={{ fontSize: 13, fontWeight: 900, color: '#0f172a', margin: 0 }}>{card.item}</p>
            {card.unit && <span style={{ fontSize: 9, color: t.accent, background: `rgba(${t.shadow},0.1)`, padding: '1px 7px', borderRadius: 20, fontWeight: 700 }}>{card.unit}</span>}
          </div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 2px' }}>Stock Value</p>
          <p style={{ fontSize: 17, fontWeight: 900, color: t.accent, margin: 0, letterSpacing: '-0.02em' }}>{formatCurrency(card.total_value)}</p>
        </div>
      </div>

      <div style={{ padding: '12px 16px', display: 'flex', flexDirection: 'column', gap: 14 }}>
        {/* Total Bought */}
        <div>
          <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 700, margin: '0 0 8px' }}>Total Bought (Selected Sites)</p>
          <div style={{ display: 'flex', gap: 16 }}>
            <div><p style={{ fontSize: 9, color: '#94a3b8', margin: '0 0 2px' }}>Quantity</p><p style={{ fontSize: 14, fontWeight: 800, color: '#0f172a', margin: 0 }}>{card.total_bought_qty?.toLocaleString('en-IN')} {card.unit}</p></div>
            <div><p style={{ fontSize: 9, color: '#94a3b8', margin: '0 0 2px' }}>Value</p><p style={{ fontSize: 14, fontWeight: 800, color: '#0f172a', margin: 0 }}>{formatCurrency(card.total_bought_value)}</p></div>
            <div><p style={{ fontSize: 9, color: '#94a3b8', margin: '0 0 2px' }}>Avg Rate</p><p style={{ fontSize: 14, fontWeight: 800, color: '#0f172a', margin: 0 }}>{formatRate(card.avg_rate)}/{card.unit}</p></div>
          </div>
        </div>

        {/* Site-wise Quantity */}
        <div>
          <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 700, margin: '0 0 8px' }}>Site-wise Present Quantity</p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {card.sites_qty?.map((s, i) => (
              <div key={i} style={{ padding: '6px 12px', background: `rgba(${t.shadow},0.07)`, border: `1px solid rgba(${t.shadow},0.2)`, borderRadius: 10 }}>
                <p style={{ fontSize: 9, color: t.accent, margin: '0 0 2px' }}>{s.site}</p>
                <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0 }}>{s.qty.toLocaleString('en-IN')} {card.unit}</p>
              </div>
            ))}
            {/* Total chip — deep purple */}
            <div style={{ padding: '6px 12px', background: DEEP_PURPLE, borderRadius: 10, boxShadow: '0 2px 8px rgba(49,46,129,0.3)' }}>
              <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.55)', margin: '0 0 2px' }}>Total</p>
              <p style={{ fontSize: 12, fontWeight: 900, color: '#fff', margin: 0 }}>{card.total_qty.toLocaleString('en-IN')} {card.unit}</p>
            </div>
          </div>
        </div>

        {/* Site-wise Value */}
        <div>
          <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 700, margin: '0 0 8px' }}>Site-wise Present Value</p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {card.sites_value?.map((s, i) => (
              <div key={i} style={{ padding: '6px 12px', background: 'rgba(124,58,237,0.07)', border: '1px solid rgba(124,58,237,0.2)', borderRadius: 10 }}>
                <p style={{ fontSize: 9, color: '#7c3aed', margin: '0 0 2px' }}>{s.site}</p>
                <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0 }}>{formatCurrency(s.value)}</p>
              </div>
            ))}
            {/* Total chip — deep purple */}
            <div style={{ padding: '6px 12px', background: DEEP_PURPLE, borderRadius: 10, boxShadow: '0 2px 8px rgba(49,46,129,0.3)' }}>
              <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.55)', margin: '0 0 2px' }}>Total</p>
              <p style={{ fontSize: 12, fontWeight: 900, color: '#fff', margin: 0 }}>{formatCurrency(card.total_value)}</p>
            </div>
          </div>
        </div>
      </div>
    </FloatCard>
  );
};

// ═══ MAIN PAGE ═══
const RealStockStatusPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [siteIds, setSiteIds] = useState([]);
  const [itemIds, setItemIds] = useState([]);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const params = { only_positive: true };
      if (siteIds.length) params.site_ids = siteIds.join(',');
      if (itemIds.length) params.item_ids = itemIds.join(',');
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      const r = await api.get('/api/wp-reports/real-stock-status', { params });
      setData(r.data);
    } catch { toast.error('Failed to load report'); }
    finally { setLoading(false); }
  }, [siteIds, itemIds, dateFrom, dateTo]);

  useEffect(() => { loadReport(); }, [loadReport]);

  const activeFilters = (siteIds.length ? 1 : 0) + (itemIds.length ? 1 : 0) + (dateFrom ? 1 : 0) + (dateTo ? 1 : 0);

  return (
    <div
      className="-m-4 sm:-m-6 min-h-screen"
      style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }}
      data-testid="real-stock-status-page"
    >
      <div className="max-w-2xl mx-auto px-4 py-6 space-y-6">

        {/* ═══ HEADER ═══ */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#d97706" shadow="217,119,6">
          <div style={{ padding: '18px 20px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <button onClick={() => navigate(-1)}
                style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', color: '#64748b', cursor: 'pointer' }}>
                <ArrowLeft style={{ width: 15, height: 15 }} />
              </button>
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#f59e0b,#d97706)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(217,119,6,0.35)' }}>
                <Warehouse style={{ width: 20, height: 20, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }}>Real Stock Status</h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>Live stock position · transfers · valuation</p>
              </div>
            </div>
          </div>
        </FloatCard>

        {/* ═══ FILTERS ═══ */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136" style={{ overflow: 'visible' }}>
          <div style={{ padding: '16px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 10 }}>
              <div>
                <label style={{ fontSize: 10, fontWeight: 700, color: '#64748b', display: 'block', marginBottom: 6 }}>Site</label>
                <MultiSelectDropdown
                  options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
                  selected={siteIds} onChange={setSiteIds}
                  placeholder="All Sites" allLabel="All Sites"
                />
              </div>
              <div>
                <label style={{ fontSize: 10, fontWeight: 700, color: '#64748b', display: 'block', marginBottom: 6 }}>Items</label>
                <ItemMultiPicker selectedIds={itemIds} onChange={setItemIds} siteIds={siteIds} />
              </div>
            </div>

            <button type="button" onClick={() => setShowAdvanced(!showAdvanced)}
              style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: '#64748b', background: 'none', border: 'none', cursor: 'pointer', padding: 0 }}>
              <Filter style={{ width: 13, height: 13 }} />
              <span>Advanced Filters</span>
              {activeFilters > 0 && <span style={{ fontSize: 9, fontWeight: 800, padding: '1px 7px', borderRadius: 20, background: 'rgba(13,148,136,0.12)', color: '#0d9488' }}>{activeFilters}</span>}
              {showAdvanced ? <ChevronUp style={{ width: 13, height: 13 }} /> : <ChevronDown style={{ width: 13, height: 13 }} />}
            </button>

            {showAdvanced && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 10, paddingTop: 12, marginTop: 10, borderTop: '1px solid #f1f5f9' }}>
                <div><label style={{ fontSize: 9, color: '#94a3b8' }}>Date From</label><Input type="date" className="h-8 text-xs mt-1" value={dateFrom} onChange={e => setDateFrom(e.target.value)} /></div>
                <div><label style={{ fontSize: 9, color: '#94a3b8' }}>Date To</label><Input type="date" className="h-8 text-xs mt-1" value={dateTo} onChange={e => setDateTo(e.target.value)} /></div>
                <div style={{ display: 'flex', alignItems: 'flex-end', gap: 6, gridColumn: 'span 2' }}>
                  <Button size="sm" className="h-8 text-xs bg-teal-600" onClick={loadReport}><RefreshCw style={{ width: 12, height: 12, marginRight: 4 }} />Apply</Button>
                  <Button size="sm" variant="ghost" className="h-8 text-xs" onClick={() => { setDateFrom(''); setDateTo(''); }}><X style={{ width: 12, height: 12, marginRight: 4 }} />Clear</Button>
                </div>
              </div>
            )}

            {data?.filters_applied && (siteIds.length > 0 || dateFrom || dateTo) && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 }}>
                {siteIds.length > 0 && <span style={{ fontSize: 9, fontWeight: 700, padding: '2px 8px', borderRadius: 20, background: 'rgba(37,99,235,0.08)', color: '#2563eb' }}>Sites: {data.filters_applied.sites?.join(', ')}</span>}
                {data.filters_applied.single_site && <span style={{ fontSize: 9, fontWeight: 700, padding: '2px 8px', borderRadius: 20, background: 'rgba(124,58,237,0.08)', color: '#7c3aed' }}>Single site — Transfer KPIs visible</span>}
                {dateFrom && <span style={{ fontSize: 9, fontWeight: 700, padding: '2px 8px', borderRadius: 20, background: 'rgba(217,119,6,0.08)', color: '#d97706' }}>From: {dateFrom}</span>}
                {dateTo && <span style={{ fontSize: 9, fontWeight: 700, padding: '2px 8px', borderRadius: 20, background: 'rgba(217,119,6,0.08)', color: '#d97706' }}>To: {dateTo}</span>}
              </div>
            )}
          </div>
        </FloatCard>

        {/* ═══ LOADING ═══ */}
        {loading && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}>
            <Loader2 style={{ width: 32, height: 32, color: '#d97706', animation: 'spin 1s linear infinite' }} />
          </div>
        )}

        {/* ═══ KPI SECTIONS ═══ */}
        {!loading && data && (
          <>
            <SectionLabel text="Part A · Stock Position" />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(1,1fr)', gap: 16 }}>
              {/* Stock Quantity */}
              <KpiSection title="Stock Quantity" icon={Package} themeIdx={0}
                badge={`${data.kpi_quantity?.length || 0} items`}>
                {(data.kpi_quantity || []).map((item, i) => (
                  <ItemRow key={i} item={item.item} unit={item.unit}
                    mainValue={`${item.total_qty.toLocaleString('en-IN')} ${item.unit}`}
                    mainLabel="Total Qty" sites={item.sites} siteKey="qty" themeIdx={0} />
                ))}
              </KpiSection>

              {/* Stock Value */}
              <KpiSection title="Stock Value" icon={DollarSign} themeIdx={1}
                badge={formatCurrency(data.total_stock_value)}>
                {(data.kpi_value || []).map((item, i) => (
                  <ItemRow key={i} item={item.item} unit={item.unit}
                    mainValue={formatCurrency(item.total_value)}
                    mainLabel="Total Value" sites={item.sites} siteKey="value" themeIdx={1} />
                ))}
              </KpiSection>
            </div>

            {/* Transfer KPIs (single-site only) */}
            {(data.kpi_transfer_sent || data.kpi_transfer_received || data.kpi_net_effect) && (
              <>
                <SectionLabel text="Part B · Site Transfers" />
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(1,1fr)', gap: 16 }}>
                  {data.kpi_transfer_sent && (
                    <KpiSection title={`Transfers Sent${data.filters_applied?.single_site_name ? ` (From ${data.filters_applied.single_site_name})` : ''}`}
                      icon={ArrowUpRight} themeIdx={2}
                      badge={formatCurrency(data.kpi_transfer_sent.total_value)}>
                      {(data.kpi_transfer_sent?.items || []).map((item, i) => (
                        <TransferRow key={i} item={item.item} qty={item.qty} value={item.value} toSites={item.to_sites} themeIdx={2} />
                      ))}
                      <TransferRow item="Total Sent" value={data.kpi_transfer_sent.total_value} isTotal themeIdx={2} />
                    </KpiSection>
                  )}

                  {data.kpi_transfer_received && (
                    <KpiSection title={`Transfers Received${data.filters_applied?.single_site_name ? ` (To ${data.filters_applied.single_site_name})` : ''}`}
                      icon={ArrowDownLeft} themeIdx={3}
                      badge={formatCurrency(data.kpi_transfer_received.total_value)}>
                      {(data.kpi_transfer_received?.items || []).map((item, i) => (
                        <TransferRow key={i} item={item.item} qty={item.qty} value={item.value} fromSites={item.from_sites} themeIdx={3} />
                      ))}
                      <TransferRow item="Total Received" value={data.kpi_transfer_received.total_value} isTotal themeIdx={3} />
                    </KpiSection>
                  )}

                  {data.kpi_net_effect && (
                    <KpiSection title="Net Transfer Effect" icon={ArrowLeftRight} themeIdx={4}>
                      {(data.kpi_net_effect?.items || []).map((item, i) => (
                        <NetEffectRow key={i} item={item.item} sent={item.sent_value} received={item.received_value}
                          net={item.net} effect={item.effect} isTotal={item.is_total} themeIdx={4} />
                      ))}
                    </KpiSection>
                  )}
                </div>
              </>
            )}

            {/* Stock Movement */}
            <SectionLabel text="Part C · Stock Movement" />
            <KpiSection title="Stock Movement" icon={RefreshCw} themeIdx={5}
              badge={`${data.kpi_movement?.length || 0} items`}>
              {(data.kpi_movement || []).map((item, i) => (
                <div key={i} style={{ background: '#fff', borderRadius: 12, border: '1px solid rgba(0,0,0,0.06)', padding: '11px 14px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Package style={{ width: 14, height: 14, color: '#94a3b8' }} />
                      <span style={{ fontSize: 12, fontWeight: 700, color: '#1e293b' }}>{item.item}</span>
                      <span style={{ fontSize: 9, color: '#94a3b8', background: '#f1f5f9', padding: '1px 6px', borderRadius: 4 }}>{item.unit}</span>
                    </div>
                    <span style={{ fontSize: 11, fontWeight: 800, color: item.net_qty >= 0 ? '#059669' : '#dc2626' }}>
                      Net: {item.net_qty > 0 ? '+' : ''}{item.net_qty.toLocaleString('en-IN')}
                    </span>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                    <div style={{ background: 'rgba(5,150,105,0.07)', borderRadius: 8, padding: '7px 10px' }}>
                      <p style={{ fontSize: 9, color: '#059669', margin: '0 0 2px', fontWeight: 700 }}>Inward</p>
                      <p style={{ fontSize: 11, fontWeight: 800, color: '#059669', margin: 0 }}>{item.inward_qty.toLocaleString('en-IN')} · {formatCurrency(item.inward_value)}</p>
                    </div>
                    <div style={{ background: 'rgba(220,38,38,0.07)', borderRadius: 8, padding: '7px 10px' }}>
                      <p style={{ fontSize: 9, color: '#dc2626', margin: '0 0 2px', fontWeight: 700 }}>Outward</p>
                      <p style={{ fontSize: 11, fontWeight: 800, color: '#dc2626', margin: 0 }}>{item.outward_qty.toLocaleString('en-IN')} · {formatCurrency(item.outward_value)}</p>
                    </div>
                  </div>
                </div>
              ))}
            </KpiSection>

            {/* Item Detail Cards */}
            {data.item_cards?.length > 0 && (
              <>
                <SectionLabel text={`Part D · Item Details (${data.item_cards.length})`} />
                <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                {data.item_cards.map((card, i) => <ItemDetailCard key={i} card={card} idx={i} />)}
                </div>
              </>
            )}

            {/* Party-wise purchased material: same receipts as "Total Bought", same filters */}
            <SectionLabel text="Part E · Party-wise Purchases" />
            <PartyPurchases siteIds={siteIds} itemIds={itemIds} dateFrom={dateFrom} dateTo={dateTo} />
          </>
        )}
      </div>
    </div>
  );
};

export default RealStockStatusPage;
