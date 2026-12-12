/**
 * DrilldownShared.js — Shared components and utilities for all KPI drilldown modals.
 * Every dedicated modal imports from here to maintain DRY.
 */
import React, { useState, useEffect, useCallback, useRef } from 'react';
import { X, Loader2, ChevronDown, ChevronUp, Search, Download } from 'lucide-react';
import { QuickRange, exportSummaryDetail, todayText } from './reports/rangeExportKit';
import { DRILL_CSS, ddGrid, ddMinWidth } from './reports/drillStyles';
import { FullscreenToggle } from './ui/fullscreen-toggle';
import { useRecentFirst, recentOrder } from '../hooks/useRecentFirst';
import { useDrillPage } from '../hooks/useDrillPage';
import { remember, remembered, visitKey } from '../services/visitMemo';
import { DrillBack, DrillStyleSwitch, UpdatingLine, drillPageProps } from './DrillPageParts';
import { RecentFirstButton } from './RecentFirstButton';

const API = process.env.REACT_APP_BACKEND_URL;

// ═══ FORMATTERS ═══
export const fmt = v => {
  if (v === null || v === undefined) return '₹0.00';
  if (typeof v === 'string') { const n = parseFloat(v); if (isNaN(n)) return v; if (v.includes('%')) return v; v = n; }
  if (typeof v !== 'number' || v === 0) return '₹0.00';
  const abs = Math.abs(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return v < 0 ? `-₹${abs}` : `₹${abs}`;
};

// ═══ STATUS TAG ═══
const RED = { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' };
const GREEN = { bg: '#f0fdf4', color: '#059669', border: '#bbf7d0' };
const AMBER = { bg: '#fffbeb', color: '#d97706', border: '#fde68a' };
const GREY = { bg: '#f8fafc', color: '#64748b', border: '#e2e8f0' };
const STATUS_MAP = {
  DUE: RED, OVERDUE: RED, CRITICAL: RED, IMMINENT: RED, LOSS: RED, 'OVER-BILLED': RED, 'INTEREST DUE': RED,
  ADVANCE: GREEN, PROFIT: GREEN, SAFE: GREEN, RECEIVED: GREEN, EFFICIENT: GREEN, RECENT: GREEN,
  NORMAL: AMBER, MATURING: AMBER, EXPIRING: AMBER, AGING: AMBER, PARTIAL: AMBER, TIGHT: AMBER, PENDING: AMBER,
  SETTLED: GREY,
};
export const getStatusStyle = label => STATUS_MAP[label] || GREY;

export const StatusTag = ({ label }) => {
  if (!label) return null;
  const s = getStatusStyle(label);
  return (
    <span data-testid="status-tag" style={{ fontSize: 12, fontWeight: 800, padding: '3px 10px', borderRadius: 20,
      background: s.bg, color: s.color, border: `1px solid ${s.border}`, letterSpacing: '0.05em', whiteSpace: 'nowrap' }}>
      {label}
    </span>
  );
};

// ═══ CUSTOM HOOK — useKpiDrilldown ═══
const kpiUrl = (type, from, to, extra, sites) => {
  let url = `${API}/api/simple-reports/kpi-drilldown?type=${type}`;
  if (from) url += `&date_from=${from}`;
  if (to) url += `&date_to=${to}`;
  if (extra.party_type) url += `&party_type=${extra.party_type}`;
  if (extra.source_key) url += `&source_key=${extra.source_key}`;
  if (sites.length) url += `&site_ids=${sites.join(',')}`;
  return url;
};
const openSmall = d => (d?.groups?.length <= 10 ? Object.fromEntries(d.groups.map(g => [g.key, true])) : null);

// Figures seen in this visit show at once; while new ones load the old stay, with a thin "updating" line.
export const useKpiDrilldown = (drilldownType, token, period, extraParams = {}) => {
  const [first] = useState(() => remembered(visitKey(kpiUrl(drilldownType, period?.from || '', period?.to || '', extraParams, []))) || null);
  const [data, setData] = useState(first);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState(() => openSmall(first) || {});
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');
  const [selSites, setSelSites] = useState([]);
  const [drill, setDrill] = useState(null);
  const [failed, setFailed] = useState('');
  const asked = useRef(0);

  // R-BUG-279/282: only the latest ask may fill the popup (a slower older answer is dropped); a refused ask keeps the figures and says so.
  const fetchData = useCallback(async () => {
    if (!drilldownType || !token) return;
    const url = kpiUrl(drilldownType, dateFrom, dateTo, extraParams, selSites);
    const key = visitKey(url);
    const hit = remembered(key);
    const mine = ++asked.current;
    if (hit) setData(hit);
    setLoading(true);
    setFailed('');
    try {
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
      const d = await res.json();
      if (mine !== asked.current) return;
      if (!res.ok) { setFailed(typeof d?.detail === 'string' ? d.detail : 'Figures nahi khule. Dobara kholiye.'); setLoading(false); return; }
      remember(key, d);
      setData(d);
      const exp = openSmall(d);
      if (exp) setExpanded(exp);
    } catch (e) { if (mine === asked.current) setFailed('Figures nahi khule. Dobara kholiye.'); }
    if (mine === asked.current) setLoading(false);
  }, [drilldownType, dateFrom, dateTo, selSites, token, extraParams.party_type, extraParams.source_key]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const toggle = key => setExpanded(p => ({ ...p, [key]: !p[key] }));
  const toggleSite = id => setSelSites(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);

  // Recent First (one choice for every KPI popup): rows newest date first on screen; _rows keeps the file order.
  const [newest] = useRecentFirst('kpi_popup');
  const dateKey = (data?.columns || []).find(c => c.type === 'date')?.key;
  const filteredGroups = (data?.groups || []).filter(g => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return g.label?.toLowerCase().includes(q) || g.rows?.some(r => Object.values(r).some(v => String(v).toLowerCase().includes(q)));
  }).map(g => (newest && dateKey && g.rows?.length > 1 ? { ...g, rows: recentOrder(g.rows, true, dateKey), _rows: g.rows } : g));

  return {
    data, loading: loading && !data, updating: loading && !!data, failed, search, setSearch, expanded, toggle, dateFrom, setDateFrom, dateTo, setDateTo,
    selSites, setSelSites, toggleSite, drill, setDrill, filteredGroups,
    config: data?.config || {}, grandTotals: data?.grand_totals || [], columns: data?.columns || [],
    sites: data?.filters?.sites || [], periodStr: data?.period ? `${data.period.from} → ${data.period.to}` : '',
  };
};

// ═══ MODAL SHELL ═══
export const OVERLAY = { position: 'fixed', inset: 0, zIndex: 9999, background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' };

const DrillCtx = React.createContext({ page: false, area: 'insights' });

// Opens as a full page with ‹ Back unless this area is switched back to the old popup.
export const ModalShell = ({ onClose, children, testId = 'drilldown-modal', after, area = 'insights' }) => {
  const page = useDrillPage(area, onClose);
  useEffect(() => {
    const h = e => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, [onClose]);

  return (
    <DrillCtx.Provider value={{ page, area }}>
      <div data-testid="drilldown-overlay" style={OVERLAY} onClick={onClose}>
        <style>{DRILL_CSS}</style>
        <div data-testid={testId} className="dd-sheet" data-fs-panel="" {...drillPageProps(page)} onClick={e => e.stopPropagation()}>
          {children}
        </div>
        {after}
      </div>
    </DrillCtx.Provider>
  );
};

// ═══ HEADER ═══
export const ModalHeader = ({ icon, title, subtitle, gradient, onClose, children, closeTestId = 'drilldown-close-btn', subtitleTestId }) => {
  const { page, area } = React.useContext(DrillCtx);
  return (
  <div style={{ background: `linear-gradient(135deg,${gradient.join(',')})`, padding: '16px 20px 12px', flexShrink: 0 }}>
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginBottom: 12 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
        <DrillBack page={page} onClose={onClose} testId={`${closeTestId}-back`} />
        <span style={{ fontSize: 26, lineHeight: 1 }}>{icon}</span>
        <div style={{ minWidth: 0 }}>
          <p data-testid="drilldown-title" style={{ fontSize: 18, fontWeight: 900, color: '#fff', margin: 0, lineHeight: 1.25 }}>{title}</p>
          <p data-testid={subtitleTestId} style={{ fontSize: 13, color: 'rgba(255,255,255,0.7)', margin: '3px 0 0' }}>{subtitle}</p>
        </div>
      </div>
      <div style={{ display: 'flex', gap: 8, flexShrink: 0 }}>
        <DrillStyleSwitch area={area} page={page} testId={`${closeTestId}-style`} />
        <FullscreenToggle tone="light" testId={`${closeTestId}-fullscreen`} />
        <button onClick={onClose} data-testid={closeTestId} aria-label="Close" className="drill-x" style={{ padding: 10, borderRadius: 12, background: 'rgba(255,255,255,0.18)', border: 'none', cursor: 'pointer', flexShrink: 0 }}>
          <X style={{ width: 18, height: 18, color: '#fff' }} />
        </button>
      </div>
    </div>
    {children}
  </div>
  );
};

// ═══ GRAND TOTAL CARDS ═══
export const GrandTotalCards = ({ totals }) => {
  if (!totals?.length) return null;
  return (
    <div data-testid="drilldown-grand-totals" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10, marginBottom: 12 }}>
      {totals.map((gt, i) => (
        <div key={i} style={{ background: 'rgba(255,255,255,0.12)', borderRadius: 12, padding: '10px 14px', border: '1px solid rgba(255,255,255,0.16)' }}>
          <p style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.65)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: '0 0 4px' }}>{gt.label}</p>
          <p style={{ fontSize: 20, fontWeight: 900, color: gt.type === 'currency' ? '#fde68a' : '#fff', margin: 0, fontVariantNumeric: 'tabular-nums' }}>
            {gt.type === 'currency' ? fmt(gt.value) : gt.value}
          </p>
        </div>
      ))}
    </div>
  );
};

// ═══ DATE ROW: quick buttons + From–To ═══
const DATE_LABEL = { fontSize: 12, fontWeight: 800, color: 'rgba(255,255,255,0.65)', letterSpacing: '0.08em' };
const DATE_INPUT = { fontSize: 13, fontWeight: 600, padding: '6px 10px', borderRadius: 8, border: '1px solid rgba(255,255,255,0.3)', background: 'rgba(255,255,255,0.14)', color: '#fff', outline: 'none', colorScheme: 'dark' };

export const DateRow = ({ dateFrom, dateTo, setDateFrom, setDateTo, testId = 'drilldown', updating, failed }) => (
  <>
  <div data-testid={`${testId}-date-row`} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10, flexWrap: 'wrap' }}>
    <QuickRange from={dateFrom} to={dateTo} onRange={(from, to) => { setDateFrom(from); setDateTo(to); }} testId={`${testId}-quick-range`} />
    <span style={DATE_LABEL}>FROM</span>
    <input data-testid={`${testId}-date-from`} type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} style={DATE_INPUT} />
    <span style={DATE_LABEL}>TO</span>
    <input data-testid={`${testId}-date-to`} type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} style={DATE_INPUT} />
  </div>
  <UpdatingLine show={updating} testId={`${testId}-updating`} />
  {failed && <p role="alert" data-testid={`${testId}-failed`} style={{ fontSize: 12, fontWeight: 700, color: '#fecaca', margin: '0 0 8px' }}>{failed}</p>}
  </>
);

// Position reports (FD, BG, loans, rates) show today's position; a date range does not apply.
export const AsOnNote = ({ testId = 'drilldown-as-on' }) => (
  <p data-testid={testId} style={{ fontSize: 13, fontWeight: 700, color: 'rgba(255,255,255,0.85)', margin: '0 0 10px' }}>
    Aaj ki position · as on {todayText()} <span style={{ fontWeight: 500, color: 'rgba(255,255,255,0.6)' }}>(is report par taarikh ka filter nahi lagta)</span>
  </p>
);

// ═══ SEARCH BAR ═══
export const SearchBar = ({ search, setSearch, placeholder, testId = 'drilldown-search' }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 8, background: 'rgba(255,255,255,0.14)', borderRadius: 10, padding: '8px 12px', border: '1px solid rgba(255,255,255,0.25)', flex: '1 1 220px', minWidth: 0 }}>
    <Search style={{ width: 15, height: 15, color: 'rgba(255,255,255,0.7)', flexShrink: 0 }} />
    <input data-testid={testId} value={search} onChange={e => setSearch(e.target.value)} placeholder={placeholder || 'Search...'} className="placeholder:text-white/60" style={{ background: 'transparent', border: 'none', outline: 'none', color: '#fff', fontSize: 14, fontWeight: 500, flex: 1, minWidth: 0 }} />
    {search && <button onClick={() => setSearch('')} aria-label="Clear search" style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'rgba(255,255,255,0.7)', fontSize: 18, lineHeight: 1 }}>×</button>}
  </div>
);

// ═══ EXPORT BAR (inside header gradient) ═══
const headLabel = key => String(key).replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

// Summary = header totals + one line per group; Detail = every row on screen, with its group.
export const buildSummaryDetail = (columns, groups, totals = []) => {
  const subKeys = [...new Set(groups.flatMap(g => Object.keys(g.subtotals || {})))];
  const cell = v => (typeof v === 'number' ? v : String(v ?? ''));
  return {
    summary: { totals: totals.map(t => [t.label, t.value]), head: ['Group', ...subKeys.map(headLabel), 'Entries', 'Status'],
      rows: groups.map(g => [g.label, ...subKeys.map(k => cell(g.subtotals?.[k])), g.rows?.length || 0, g.status_label || '']) },
    detail: { head: ['Group', ...columns.map(c => c.label)], rows: groups.flatMap(g => (g._rows || g.rows || []).map(r => [g.label, ...columns.map(c => cell(r[c.key]))])) },
  };
};

const HEAD_BTN = { fontSize: 13, fontWeight: 700, padding: '7px 14px', borderRadius: 9, border: '1px solid rgba(255,255,255,0.3)', background: 'rgba(255,255,255,0.14)', color: '#fff', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 };

export const ExportBar = ({ columns, groups, config, periodStr, totals }) => {
  const [newest, toggleNewest] = useRecentFirst('kpi_popup');
  const totalRows = groups.reduce((s, g) => s + (g.rows?.length || 0), 0);
  const handleExport = (type) => exportSummaryDetail(type, {
    filename: (config.title || 'report').replace(/[^a-zA-Z0-9]/g, '_').toLowerCase(), title: config.title || 'Report', period: periodStr,
    ...buildSummaryDetail(columns, groups, totals),
  });
  // The buttons stay even when the list is empty (position reports with nothing active): the file then says so.
  if (!columns.length) return null;
  return (
    <div data-testid="drilldown-export-bar" style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 10, flexWrap: 'wrap' }}>
      <button type="button" data-testid="export-pdf-btn" onClick={e => { e.stopPropagation(); handleExport('pdf'); }} style={HEAD_BTN}>
        <Download style={{ width: 14, height: 14 }} /> PDF
      </button>
      <button type="button" data-testid="export-excel-btn" onClick={e => { e.stopPropagation(); handleExport('excel'); }} style={HEAD_BTN}>
        <Download style={{ width: 14, height: 14 }} /> Excel
      </button>
      <span data-testid="drilldown-row-count" style={{ fontSize: 13, color: 'rgba(255,255,255,0.7)', fontWeight: 600, marginLeft: 'auto' }}>
        {groups.length} group{groups.length !== 1 ? 's' : ''} · {totalRows} row{totalRows !== 1 ? 's' : ''}
      </span>
      {columns.some(c => c.type === 'date') && <RecentFirstButton on={newest} onToggle={toggleNewest} testId="drilldown-recent-first" />}
    </div>
  );
};

// ═══ TABLE: header stays on top, # and first column stay on the left ═══
const numeric = col => col.type === 'currency' || col.type === 'number';
const HEAD_CELL = { fontSize: 12, fontWeight: 800, color: 'rgba(255,255,255,0.9)', textTransform: 'uppercase', letterSpacing: '0.07em', padding: '0 8px' };

export const ColumnHeader = ({ columns, gradient }) => {
  if (!columns.length) return null;
  return (
    <div data-testid="drilldown-column-header" style={{ position: 'sticky', top: 0, zIndex: 10, background: gradient[0], borderRadius: 10, padding: '11px 8px', display: 'grid', gridTemplateColumns: ddGrid(columns), minWidth: ddMinWidth(columns), marginBottom: 10 }}>
      <div style={HEAD_CELL}>#</div>
      {columns.map((col, i) => <div key={i} style={{ ...HEAD_CELL, textAlign: numeric(col) ? 'right' : 'left' }}>{col.label}</div>)}
    </div>
  );
};

export const TableRow = ({ row, index, columns, onClick, testId }) => (
  <div data-testid={testId} onClick={onClick} className={onClick ? 'dd-hover' : undefined}
    style={{ display: 'grid', gridTemplateColumns: ddGrid(columns), padding: '10px 8px', alignItems: 'center', cursor: onClick ? 'pointer' : 'default', background: index % 2 === 0 ? '#fff' : '#f8fafc', borderBottom: '1px solid #eef2f7' }}>
    <div style={{ fontSize: 12, color: '#94a3b8', padding: '0 8px' }}>{index + 1}</div>
    {columns.map((col, ci) => {
      const val = row[col.key];
      if (col.type === 'status') return <div key={ci} style={{ padding: '0 8px' }}><StatusTag label={val} /></div>;
      const money = col.type === 'currency';
      return (
        <div key={ci} style={{ fontSize: 13, fontWeight: money ? 800 : 600, color: money ? '#0f172a' : '#475569', textAlign: numeric(col) ? 'right' : 'left', padding: '0 8px', overflowWrap: 'anywhere', fontVariantNumeric: 'tabular-nums' }}>
          {money && typeof val === 'number' ? fmt(val) : String(val ?? '')}
        </div>
      );
    })}
  </div>
);

export const GroupAccordion = ({ groups, columns, gradient, expanded, toggle, onRowClick }) => (
  <div style={{ minWidth: ddMinWidth(columns) }}>
    {groups.map((group, gi) => {
      const isOpen = expanded[group.key];
      const hasRows = group.rows?.length > 0;
      const subEntries = group.subtotals ? Object.entries(group.subtotals) : [];
      const statusColor = group.status_label ? getStatusStyle(group.status_label).color : gradient[0];
      return (
        <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ marginBottom: 10 }}>
          <div className="dd-pin dd-hover" onClick={() => hasRows && toggle(group.key)} style={{
            background: `color-mix(in srgb, ${gradient[0]} 6%, #fff)`, border: `1px solid color-mix(in srgb, ${gradient[0]} 22%, #fff)`, borderLeft: `4px solid ${statusColor}`,
            borderRadius: isOpen ? '10px 10px 0 0' : 10, padding: '12px 14px', display: 'flex', alignItems: 'center', gap: 12, cursor: hasRows ? 'pointer' : 'default',
          }}>
            <div style={{ width: 30, height: 30, borderRadius: 9, background: gradient[0], display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, fontWeight: 900, color: '#fff', flexShrink: 0 }}>{gi + 1}</div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <p style={{ fontSize: 15, fontWeight: 800, color: '#0f172a', margin: 0, overflowWrap: 'anywhere' }}>{group.label}</p>
              {subEntries.length > 0 && (
                <div style={{ display: 'flex', gap: 16, marginTop: 4, flexWrap: 'wrap' }}>
                  {subEntries.map(([k, v]) => (
                    <div key={k} style={{ display: 'flex', alignItems: 'baseline', gap: 5 }}>
                      <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.04em' }}>{k}</span>
                      <span style={{ fontSize: 14, color: gradient[0], fontWeight: 900 }}>{typeof v === 'number' ? fmt(v) : v}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
            {group.status_label && <StatusTag label={group.status_label} />}
            {hasRows && (
              <div style={{ width: 28, height: 28, borderRadius: 8, background: isOpen ? gradient[0] : 'transparent', border: `1px solid ${gradient[0]}66`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                {isOpen ? <ChevronUp style={{ width: 15, height: 15, color: '#fff' }} /> : <ChevronDown style={{ width: 15, height: 15, color: gradient[0] }} />}
              </div>
            )}
          </div>
          {isOpen && hasRows && (
            <div style={{ border: '1px solid #e2e8f0', borderTop: 'none', borderRadius: '0 0 10px 10px', overflow: 'clip' }}>
              {group.rows.map((row, ri) => <TableRow key={ri} row={row} index={ri} columns={columns} testId={`drilldown-row-${gi}-${ri}`} onClick={() => onRowClick?.(row)} />)}
            </div>
          )}
        </div>
      );
    })}
  </div>
);

// ═══ DRILL PANEL ═══
export const DrillPanel = props => (props.row ? <OpenDrillPanel {...props} /> : null);

const OpenDrillPanel = ({ row, columns, gradient, onClose }) => {
  const { area } = React.useContext(DrillCtx);
  const page = useDrillPage(area, onClose);
  return (
    <div data-testid="drill-panel-overlay" style={{ ...OVERLAY, zIndex: 10001, background: 'rgba(15,23,42,0.6)' }} onClick={onClose}>
      <div className="dd-panel" data-fs-panel="" {...drillPageProps(page)} data-testid="drill-panel" onClick={e => e.stopPropagation()}>
        <div style={{ padding: '16px 20px 14px', background: `linear-gradient(135deg,${gradient[0]},${gradient[1]})`, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}><DrillBack page={page} onClose={onClose} testId="drill-panel-back" /><p style={{ fontSize: 16, fontWeight: 900, color: '#fff', margin: 0 }}>Row Detail</p></div>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><DrillStyleSwitch area={area} page={page} testId="drill-panel-style" /><FullscreenToggle tone="light" testId="drill-panel-fullscreen" /><button onClick={onClose} aria-label="Close" className="drill-x" style={{ width: 32, height: 32, borderRadius: 9, background: 'rgba(255,255,255,0.18)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><X style={{ width: 16, height: 16, color: '#fff' }} /></button></div>
        </div>
        <div style={{ overflowY: 'auto', padding: 16 }}>
          {columns.map((col, i) => {
            const val = row[col.key];
            const display = col.type === 'currency' && typeof val === 'number' ? fmt(val) : String(val ?? '--');
            return (
              <div key={i} style={{ display: 'flex', justifyContent: 'space-between', gap: 16, padding: '11px 14px', borderRadius: 10, background: i % 2 === 0 ? '#f8fafc' : '#fff', marginBottom: 4 }}>
                <p style={{ fontSize: 13, color: '#64748b', fontWeight: 600, margin: 0 }}>{col.label}</p>
                <p style={{ fontSize: 14, fontWeight: 800, color: col.type === 'currency' ? gradient[0] : '#334155', margin: 0, textAlign: 'right', overflowWrap: 'anywhere' }}>{display}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

// ═══ RECONCILIATION FOOTER ═══
export const ReconFooter = ({ grandTotals, config, filteredGroups, selSites }) => {
  if (!grandTotals?.length) return null;
  const totalRows = filteredGroups.reduce((s, g) => s + (g.rows?.length || 0), 0);
  return (
    <div data-testid="drilldown-reconciliation" className="dd-pin" style={{ borderRadius: 14, background: '#0f172a', padding: '16px 18px', border: '2px solid #1e293b', marginTop: 14 }}>
      <p style={{ fontSize: 12, color: 'rgba(255,255,255,0.55)', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 8px' }}>Summary · {config.title}</p>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 20 }}>
        {grandTotals.map((gt, i) => (
          <div key={i}>
            <p style={{ fontSize: 12, color: 'rgba(255,255,255,0.55)', margin: '0 0 2px' }}>{gt.label}</p>
            <p style={{ fontSize: 17, fontWeight: 900, color: gt.type === 'currency' ? '#fde68a' : '#fff', margin: 0, fontFamily: '"SF Mono","Fira Code",monospace' }}>
              {gt.type === 'currency' ? fmt(gt.value) : gt.value}
            </p>
          </div>
        ))}
      </div>
      <p style={{ fontSize: 12, color: 'rgba(255,255,255,0.4)', margin: '10px 0 0', fontFamily: 'monospace' }}>
        {filteredGroups.length} groups · {totalRows} rows · {selSites?.length > 0 ? `${selSites.length} sites filtered` : 'All sites'}
      </p>
    </div>
  );
};

// ═══ LOADING / EMPTY STATE ═══
export const LoadingState = ({ gradient }) => (
  <div data-testid="drilldown-loading" style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', padding: 60 }}>
    <Loader2 style={{ width: 32, height: 32, color: gradient[0], animation: 'spin 1s linear infinite' }} />
  </div>
);
export const EmptyState = () => (
  <div data-testid="drilldown-empty" style={{ textAlign: 'center', padding: '60px 20px', color: '#94a3b8' }}>
    <p style={{ fontSize: 32, margin: '0 0 8px' }}>—</p>
    <p style={{ fontSize: 15 }}>Is period mein koi entry nahi mili</p>
  </div>
);
