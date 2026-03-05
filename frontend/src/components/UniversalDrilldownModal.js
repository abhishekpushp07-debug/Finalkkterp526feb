/**
 * UniversalDrilldownModal — Rich, themed, KPI-specific drilldown modal.
 * Matches the personality/quality of dedicated modals (Supplier, Party, Expense, Loan).
 * Each KPI type gets its own icon, gradient, grand-total layout, and detail treatment.
 */
import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { X, Loader2, ChevronDown, ChevronUp, Search, Download } from 'lucide-react';
import * as XLSX from 'xlsx';
import { saveAs } from 'file-saver';
import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';

const API = process.env.REACT_APP_BACKEND_URL;

// ─── Currency / Number formatting ────────────────────────────────
const fmt = v => {
  if (v === null || v === undefined) return '--';
  if (typeof v === 'string') {
    const n = parseFloat(v);
    if (isNaN(n)) return v;
    if (v.includes('%')) return v;
    v = n;
  }
  if (typeof v !== 'number') return String(v);
  const abs = Math.abs(v).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  return v < 0 ? `-₹${abs}` : `₹${abs}`;
};
const fmtPlain = v => {
  if (v === null || v === undefined || v === 0) return '0';
  const n = typeof v === 'string' ? parseFloat(v) : v;
  if (isNaN(n)) return String(v);
  return Math.abs(n).toLocaleString('en-IN', { maximumFractionDigits: 0 });
};

// ─── KPI Type Personality ────────────────────────────────────────
const TYPE_ICON = {
  revenue_gross: '📊', revenue_retention: '🔒', revenue_net: '💰',
  revenue_gst: '🏛️', revenue_tds: '🏛️', revenue_other_ded: '📋',
  cost_dk: '📋', cost_wallet: '👛', cost_salary: '👷',
  cost_p2: '🤝', cost_other: '💸', cost_total_expense: '🧾',
  profit_gross: '📈', profit_gross_pct: '📈', profit_net: '📈', profit_net_pct: '📈',
  payment_by_type: '💳', payment_all: '💳',
  dues_by_type: '⚠️',
  finance_fd: '🏦', finance_bg: '🛡️', finance_interest: '💹',
  analysis_bill_pct: '📉', income_total: '💵', income_by_source: '💵',
  material_rates: '🧱', salary_all: '👷',
};

// ─── Status tag colors ───────────────────────────────────────────
const STATUS_MAP = {
  DUE:      { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' },
  OVERDUE:  { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' },
  CRITICAL: { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' },
  IMMINENT: { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' },
  LOSS:     { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' },
  ADVANCE:  { bg: '#f0fdf4', color: '#059669', border: '#bbf7d0' },
  PROFIT:   { bg: '#f0fdf4', color: '#059669', border: '#bbf7d0' },
  SAFE:     { bg: '#f0fdf4', color: '#059669', border: '#bbf7d0' },
  RECEIVED: { bg: '#f0fdf4', color: '#059669', border: '#bbf7d0' },
  EFFICIENT:{ bg: '#f0fdf4', color: '#059669', border: '#bbf7d0' },
  SETTLED:  { bg: '#f8fafc', color: '#64748b', border: '#e2e8f0' },
  NORMAL:   { bg: '#fffbeb', color: '#d97706', border: '#fde68a' },
  MATURING: { bg: '#fffbeb', color: '#d97706', border: '#fde68a' },
  EXPIRING: { bg: '#fffbeb', color: '#d97706', border: '#fde68a' },
  AGING:    { bg: '#fffbeb', color: '#d97706', border: '#fde68a' },
  PARTIAL:  { bg: '#fffbeb', color: '#d97706', border: '#fde68a' },
  TIGHT:    { bg: '#fffbeb', color: '#d97706', border: '#fde68a' },
  PENDING:  { bg: '#fffbeb', color: '#d97706', border: '#fde68a' },
  'OVER-BILLED': { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' },
  'INTEREST DUE': { bg: '#fef2f2', color: '#dc2626', border: '#fecaca' },
  RECENT:   { bg: '#f0fdf4', color: '#059669', border: '#bbf7d0' },
};
const getStatusStyle = label => STATUS_MAP[label] || { bg: '#f8fafc', color: '#64748b', border: '#e2e8f0' };

const StatusTag = ({ label }) => {
  if (!label) return null;
  const s = getStatusStyle(label);
  return (
    <span data-testid="status-tag" style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20,
      background: s.bg, color: s.color, border: `1px solid ${s.border}`, letterSpacing: '0.06em', whiteSpace: 'nowrap' }}>
      {label}
    </span>
  );
};

// ─── Export Utilities ─────────────────────────────────────────────
const buildSheetData = (config, columns, groups, grandTotals) => {
  const d = [];
  d.push({ type: 'colheader', values: columns.map(c => c.label) });
  groups.forEach(g => {
    const subVals = g.subtotals ? Object.entries(g.subtotals).map(([k,v]) => `${k}: ${v}`).join(' · ') : '';
    d.push({ type: 'supplier_header', values: [g.label, subVals, ...(new Array(Math.max(0, columns.length - 2)).fill(''))] });
    (g.rows || []).forEach(r => {
      d.push({ type: 'row', values: columns.map(c => {
        const v = r[c.key];
        return c.type === 'currency' ? fmtPlain(v) : String(v ?? '');
      })});
    });
  });
  if (grandTotals?.length) {
    d.push({ type: 'grandtotal', values: ['GRAND TOTAL', ...grandTotals.map(gt => gt.type === 'currency' ? fmtPlain(gt.value) : String(gt.value ?? '')), ...(new Array(Math.max(0, columns.length - 1 - grandTotals.length)).fill(''))] });
  }
  return d;
};

const doExportExcel = (sheetData, filename) => {
  const rows = sheetData.map(r => r.values);
  const ws = XLSX.utils.aoa_to_sheet(rows);
  ws['!cols'] = rows[0]?.map(() => ({ wch: 20 }));
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, 'Report');
  const buf = XLSX.write(wb, { bookType: 'xlsx', type: 'array' });
  saveAs(new Blob([buf], { type: 'application/octet-stream' }), `${filename}.xlsx`);
};

const doExportPDF = (sheetData, filename, title, period) => {
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });
  doc.setFontSize(16);
  doc.setTextColor(15, 118, 110);
  doc.text(title, 14, 15);
  if (period) { doc.setFontSize(9); doc.setTextColor(100, 116, 139); doc.text(`Period: ${period}`, 14, 21); }
  const head = sheetData.filter(r => r.type === 'colheader').map(r => r.values);
  const body = sheetData.filter(r => r.type !== 'colheader').map(r => r.values);
  autoTable(doc, {
    head, body, startY: period ? 25 : 20,
    styles: { fontSize: 8, cellPadding: 2 },
    headStyles: { fillColor: [15, 118, 110], textColor: [255, 255, 255], fontStyle: 'bold', fontSize: 8 },
    didParseCell: function(data) {
      if (data.section !== 'body') return;
      const row = sheetData.filter(r => r.type !== 'colheader')[data.row.index];
      if (!row) return;
      if (row.type === 'supplier_header') { data.cell.styles.fillColor = [240, 253, 250]; data.cell.styles.textColor = [15, 118, 110]; data.cell.styles.fontStyle = 'bold'; }
      else if (row.type === 'grandtotal') { data.cell.styles.fillColor = [15, 118, 110]; data.cell.styles.textColor = [255, 255, 255]; data.cell.styles.fontStyle = 'bold'; }
    },
  });
  doc.save(`${filename}.pdf`);
};


// ─── Drill Panel (row-level deep dive) ───────────────────────────
const DrillPanel = ({ row, columns, gradient, onClose }) => {
  if (!row) return null;
  const accentColor = gradient?.[0] || '#0f766e';
  return (
    <div data-testid="drill-panel-overlay" style={{ position: 'fixed', inset: 0, zIndex: 10001, background: 'rgba(15,23,42,0.6)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }} onClick={onClose}>
      <div onClick={e => e.stopPropagation()} style={{ width: '100%', maxWidth: 420, margin: '0 auto', maxHeight: '65vh', background: '#fff', borderRadius: '20px 20px 0 0', overflow: 'hidden', display: 'flex', flexDirection: 'column', animation: 'drillSlide 0.22s cubic-bezier(.4,0,.2,1)' }}>
        <div style={{ padding: '14px 20px 12px', background: `linear-gradient(135deg,${gradient?.[0] || '#0f766e'},${gradient?.[1] || '#059669'})`, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <p style={{ fontSize: 12, fontWeight: 900, color: '#fff', margin: 0 }}>Row Detail</p>
          <button onClick={onClose} data-testid="drill-close-btn" style={{ width: 24, height: 24, borderRadius: 6, background: 'rgba(255,255,255,0.15)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <X style={{ width: 12, height: 12, color: '#fff' }} />
          </button>
        </div>
        <div style={{ overflowY: 'auto', padding: 14 }}>
          {columns.map((col, i) => {
            const val = row[col.key];
            const displayVal = col.type === 'currency' && typeof val === 'number' ? fmt(val) : String(val ?? '--');
            const valColor = col.type === 'currency' ? accentColor : '#475569';
            return (
              <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '9px 12px', borderRadius: 10, background: i % 2 === 0 ? '#f8fafc' : '#fff', marginBottom: 4 }}>
                <p style={{ fontSize: 10, color: '#64748b', fontWeight: 600, margin: 0 }}>{col.label}</p>
                <p style={{ fontSize: 11, fontWeight: 800, color: valColor, margin: 0 }}>{displayVal}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};


// ═══════════════════════════════════════════════════════════════════
// MAIN COMPONENT
// ═══════════════════════════════════════════════════════════════════
const UniversalDrilldownModal = ({ kpi, onClose, token, period }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState({});
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');
  const [drill, setDrill] = useState(null);
  const [selSites, setSelSites] = useState([]);
  const [siteDropOpen, setSiteDropOpen] = useState(false);
  const [siteShowCount, setSiteShowCount] = useState(6);

  const drilldownType = kpi?.drilldown_type;
  const partyType = kpi?.drilldown_party_type || '';
  const sourceKey = kpi?.drilldown_source_key || '';
  const typeIcon = TYPE_ICON[drilldownType] || '📊';

  // ── Escape key handler ──
  useEffect(() => {
    const handleEsc = (e) => { if (e.key === 'Escape') { if (drill) setDrill(null); else onClose(); } };
    window.addEventListener('keydown', handleEsc);
    return () => window.removeEventListener('keydown', handleEsc);
  }, [drill, onClose]);

  // ── Fetch ──
  const fetchData = useCallback(async (siteFilter) => {
    if (!drilldownType || !token) return;
    setLoading(true);
    try {
      let url = `${API}/api/simple-reports/kpi-drilldown?type=${drilldownType}`;
      if (dateFrom) url += `&date_from=${dateFrom}`;
      if (dateTo) url += `&date_to=${dateTo}`;
      if (partyType) url += `&party_type=${partyType}`;
      if (sourceKey) url += `&source_key=${sourceKey}`;
      if (siteFilter?.length) url += `&site_ids=${siteFilter.join(',')}`;
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
      const d = await res.json();
      setData(d);
      // Auto-expand if few groups
      if (d.groups?.length <= 8) {
        const exp = {};
        d.groups.forEach(g => { exp[g.key] = true; });
        setExpanded(exp);
      }
    } catch (e) { console.error(e); }
    setLoading(false);
  }, [drilldownType, dateFrom, dateTo, partyType, sourceKey, token]);

  useEffect(() => { fetchData(selSites); }, [fetchData, selSites]);

  const config = data?.config || {};
  const grandTotals = data?.grand_totals || [];
  const columns = data?.columns || [];
  const allGroups = data?.groups || [];
  const sites = data?.filters?.sites || [];
  const periodStr = data?.period ? `${data.period.from} → ${data.period.to}` : '';
  const gradient = config.gradient || ['#1e293b', '#0f172a'];

  // ── Filtering ──
  const filteredGroups = useMemo(() => {
    if (!search.trim()) return allGroups;
    const q = search.toLowerCase();
    return allGroups.filter(g =>
      g.label?.toLowerCase().includes(q) ||
      g.rows?.some(r => Object.values(r).some(v => String(v).toLowerCase().includes(q)))
    );
  }, [allGroups, search]);

  const toggle = key => setExpanded(prev => ({ ...prev, [key]: !prev[key] }));
  const toggleSite = id => setSelSites(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);

  // ── Grand totals for filtered view ──
  const totalRows = filteredGroups.reduce((s, g) => s + (g.rows?.length || 0), 0);

  // ── Export ──
  const handleExport = (type) => {
    const sheet = buildSheetData(config, columns, filteredGroups, grandTotals);
    const filename = (config.title || 'kpi_report').replace(/[^a-zA-Z0-9]/g, '_').toLowerCase();
    if (type === 'excel') doExportExcel(sheet, filename);
    else doExportPDF(sheet, filename, config.title || 'KPI Report', periodStr);
  };

  if (!kpi) return null;

  const siteLabel = selSites.length === 0 ? 'All Sites' : `${selSites.length} Site${selSites.length > 1 ? 's' : ''}`;

  return (
    <div data-testid="universal-drilldown-overlay" style={{ position: 'fixed', inset: 0, zIndex: 9999, background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }} onClick={onClose}>
      <style>{`
        @keyframes drillSlideUp { from { transform: translateY(60px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
        @keyframes drillSlide { from { transform: translateY(60px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
      `}</style>

      <div data-testid="universal-drilldown-modal" onClick={e => e.stopPropagation()} style={{ width: '100%', maxWidth: 720, margin: '0 auto', maxHeight: '94vh', background: '#f8fafc', borderRadius: '24px 24px 0 0', display: 'flex', flexDirection: 'column', overflow: 'hidden', boxShadow: '0 -8px 48px rgba(0,0,0,0.2)', animation: 'drillSlideUp 0.28s cubic-bezier(.4,0,.2,1)' }}>

        {/* ═══ HEADER ═══ */}
        <div style={{ background: `linear-gradient(135deg,${gradient[0]},${gradient[1]})`, padding: '14px 18px 12px', flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <span style={{ fontSize: 22 }}>{typeIcon}</span>
              <div>
                <p data-testid="drilldown-title" style={{ fontSize: 14, fontWeight: 900, color: '#fff', margin: 0 }}>{config.title || kpi.label}</p>
                <p style={{ fontSize: 10, color: 'rgba(255,255,255,0.5)', margin: '2px 0 0' }}>KPI #{kpi.no} · {kpi.group}{periodStr ? ` · ${periodStr}` : ''}</p>
              </div>
            </div>
            <button onClick={onClose} data-testid="drilldown-close-btn" style={{ padding: 8, borderRadius: 10, background: 'rgba(255,255,255,0.15)', border: 'none', cursor: 'pointer' }}>
              <X style={{ width: 16, height: 16, color: '#fff' }} />
            </button>
          </div>

          {/* Grand Total Cards */}
          {grandTotals.length > 0 && (
            <div data-testid="drilldown-grand-totals" style={{ display: 'grid', gridTemplateColumns: `repeat(${Math.min(grandTotals.length, 4)}, 1fr)`, gap: 8, marginBottom: 10 }}>
              {grandTotals.map((gt, i) => (
                <div key={i} style={{ background: 'rgba(255,255,255,0.10)', borderRadius: 10, padding: '8px 10px', border: '1px solid rgba(255,255,255,0.12)' }}>
                  <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.5)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: '0 0 3px' }}>{gt.label}</p>
                  <p style={{ fontSize: gt.type === 'currency' ? 16 : 14, fontWeight: 900, color: gt.type === 'currency' ? '#fde68a' : '#fff', margin: 0, letterSpacing: '-0.01em' }}>
                    {gt.type === 'currency' ? fmt(gt.value) : gt.value}
                  </p>
                </div>
              ))}
            </div>
          )}

          {/* Date Range + Search + Site Filter */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 8 }}>
            <span style={{ fontSize: 9, fontWeight: 700, color: 'rgba(255,255,255,0.5)', letterSpacing: '0.05em' }}>FROM</span>
            <input data-testid="drilldown-date-from" type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} style={{ fontSize: 10, fontWeight: 600, padding: '4px 8px', borderRadius: 6, border: '1px solid rgba(255,255,255,0.25)', background: 'rgba(255,255,255,0.12)', color: '#fff', outline: 'none', colorScheme: 'dark' }} />
            <span style={{ fontSize: 9, fontWeight: 700, color: 'rgba(255,255,255,0.5)', letterSpacing: '0.05em' }}>TO</span>
            <input data-testid="drilldown-date-to" type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} style={{ fontSize: 10, fontWeight: 600, padding: '4px 8px', borderRadius: 6, border: '1px solid rgba(255,255,255,0.25)', background: 'rgba(255,255,255,0.12)', color: '#fff', outline: 'none', colorScheme: 'dark' }} />
          </div>

          <div style={{ display: 'flex', gap: 6 }}>
            {/* Search */}
            {config.search_placeholder && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, background: 'rgba(255,255,255,0.12)', borderRadius: 8, padding: '5px 10px', border: '1px solid rgba(255,255,255,0.2)', flex: 1 }}>
                <Search style={{ width: 12, height: 12, color: 'rgba(255,255,255,0.6)' }} />
                <input data-testid="drilldown-search" value={search} onChange={e => setSearch(e.target.value)} placeholder={config.search_placeholder} style={{ background: 'transparent', border: 'none', outline: 'none', color: '#fff', fontSize: 11, fontWeight: 500, flex: 1 }} />
                {search && <button onClick={() => setSearch('')} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'rgba(255,255,255,0.6)', fontSize: 13, lineHeight: 1 }}>×</button>}
              </div>
            )}

            {/* Site Filter Dropdown */}
            {sites.length > 0 && (
              <div style={{ position: 'relative' }}>
                <button data-testid="drilldown-site-filter" onClick={() => { setSiteDropOpen(!siteDropOpen); setSiteShowCount(6); }} style={{ fontSize: 10, fontWeight: 700, padding: '6px 10px', borderRadius: 8, border: '1px solid rgba(255,255,255,0.25)', background: selSites.length > 0 ? 'rgba(255,255,255,0.22)' : 'rgba(255,255,255,0.10)', color: '#fff', cursor: 'pointer', whiteSpace: 'nowrap', display: 'flex', alignItems: 'center', gap: 4 }}>
                  {siteLabel} <span style={{ fontSize: 8 }}>▾</span>
                </button>
                {siteDropOpen && (
                  <div style={{ position: 'absolute', top: '100%', right: 0, marginTop: 4, background: '#fff', borderRadius: 10, boxShadow: '0 8px 24px rgba(0,0,0,0.18)', border: '1px solid #e2e8f0', zIndex: 20, minWidth: 180, maxHeight: 240, overflowY: 'auto' }}>
                    <div onClick={() => { setSelSites([]); setSiteDropOpen(false); }} style={{ padding: '8px 12px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 8, borderBottom: '1px solid #f1f5f9', background: selSites.length === 0 ? '#f0fdfa' : '#fff' }}>
                      <div style={{ width: 14, height: 14, borderRadius: 3, border: `2px solid ${selSites.length === 0 ? gradient[0] : '#cbd5e1'}`, background: selSites.length === 0 ? gradient[0] : '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                        {selSites.length === 0 && <span style={{ color: '#fff', fontSize: 10, lineHeight: 1 }}>✓</span>}
                      </div>
                      <span style={{ fontSize: 11, fontWeight: 700, color: gradient[0] }}>All Sites</span>
                    </div>
                    {sites.slice(0, siteShowCount).map(s => {
                      const sel = selSites.includes(s.id);
                      return (
                        <div key={s.id} onClick={() => toggleSite(s.id)} style={{ padding: '7px 12px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 8, background: sel ? '#f0fdfa' : '#fff' }}
                          onMouseEnter={e => e.currentTarget.style.background = '#f8fafc'} onMouseLeave={e => e.currentTarget.style.background = sel ? '#f0fdfa' : '#fff'}>
                          <div style={{ width: 14, height: 14, borderRadius: 3, border: `2px solid ${sel ? gradient[0] : '#cbd5e1'}`, background: sel ? gradient[0] : '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                            {sel && <span style={{ color: '#fff', fontSize: 10, lineHeight: 1 }}>✓</span>}
                          </div>
                          <span style={{ fontSize: 10, fontWeight: 600, color: '#374151' }}>{s.name}</span>
                        </div>
                      );
                    })}
                    {sites.length > siteShowCount && (
                      <div onClick={() => setSiteShowCount(c => c + 6)} style={{ padding: '7px 12px', cursor: 'pointer', textAlign: 'center', borderTop: '1px solid #f1f5f9' }}>
                        <span style={{ fontSize: 10, fontWeight: 700, color: gradient[0] }}>Load More ({sites.length - siteShowCount} remaining)</span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
          {/* Export + Stats Row */}
          {!loading && data && filteredGroups.length > 0 && (
            <div data-testid="drilldown-export-bar" style={{ display: 'flex', gap: 6, alignItems: 'center', marginTop: 8 }}>
              <button data-testid="export-pdf-btn" onClick={(e) => { e.stopPropagation(); handleExport('pdf'); }} style={{ fontSize: 9, fontWeight: 700, padding: '4px 10px', borderRadius: 6, border: '1px solid rgba(255,255,255,0.25)', background: 'rgba(255,255,255,0.10)', color: '#fff', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 4 }}>
                <Download style={{ width: 10, height: 10 }} /> PDF
              </button>
              <button data-testid="export-excel-btn" onClick={(e) => { e.stopPropagation(); handleExport('excel'); }} style={{ fontSize: 9, fontWeight: 700, padding: '4px 10px', borderRadius: 6, border: '1px solid rgba(255,255,255,0.25)', background: 'rgba(255,255,255,0.10)', color: '#fff', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 4 }}>
                <Download style={{ width: 10, height: 10 }} /> Excel
              </button>
              <span style={{ fontSize: 9, color: 'rgba(255,255,255,0.45)', fontWeight: 600, marginLeft: 'auto' }}>
                {filteredGroups.length} group{filteredGroups.length !== 1 ? 's' : ''} · {totalRows} row{totalRows !== 1 ? 's' : ''}
              </span>
            </div>
          )}
          <div style={{ width: 36, height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.25)', margin: '10px auto 0' }} />
        </div>

        {/* ═══ SCROLLABLE BODY ═══ */}
        <div style={{ flex: 1, overflowY: 'auto' }}>
          {loading && (
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', padding: 60 }}>
              <Loader2 style={{ width: 28, height: 28, color: gradient[0], animation: 'spin 1s linear infinite' }} />
            </div>
          )}

          {!loading && filteredGroups.length === 0 && (
            <div style={{ textAlign: 'center', padding: '60px 20px', color: '#94a3b8' }}>
              <p style={{ fontSize: 32, margin: '0 0 8px' }}>—</p>
              <p style={{ fontSize: 13 }}>No data found for this period</p>
            </div>
          )}

          {!loading && filteredGroups.length > 0 && (
            <div style={{ padding: '10px 14px' }}>

              {/* Sticky Column Header */}
              {columns.length > 0 && (
                <div data-testid="drilldown-column-header" style={{ position: 'sticky', top: 0, zIndex: 10, background: gradient[0], borderRadius: 10, padding: '8px 8px', display: 'grid', gridTemplateColumns: `30px ${columns.map(c => c.width || '1fr').join(' ')}`, gap: 4, marginBottom: 8 }}>
                  <div style={{ fontSize: 8, fontWeight: 800, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '0 4px' }}>#</div>
                  {columns.map((col, i) => (
                    <div key={i} style={{ fontSize: 8, fontWeight: 800, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: (col.type === 'currency' || col.type === 'number') ? 'right' : 'left', padding: '0 4px' }}>{col.label}</div>
                  ))}
                </div>
              )}

              {/* Groups */}
              {filteredGroups.map((group, gi) => {
                const isOpen = expanded[group.key];
                const hasRows = group.rows && group.rows.length > 0;
                const subEntries = group.subtotals ? Object.entries(group.subtotals) : [];

                return (
                  <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ marginBottom: 8 }}>
                    {/* Group Header */}
                    <div onClick={() => hasRows && toggle(group.key)} style={{
                      background: `linear-gradient(90deg,${gradient[0]}08,${gradient[1]}04)`,
                      border: `1px solid ${gradient[0]}20`,
                      borderLeft: `3px solid ${group.status_label ? (getStatusStyle(group.status_label).color) : gradient[0]}`,
                      borderRadius: isOpen ? '8px 8px 0 0' : 8, padding: '10px 12px',
                      display: 'flex', alignItems: 'center', gap: 10, cursor: hasRows ? 'pointer' : 'default', transition: 'background 0.15s'
                    }}
                      onMouseEnter={e => { if (hasRows) e.currentTarget.style.background = `${gradient[0]}10`; }}
                      onMouseLeave={e => { e.currentTarget.style.background = `linear-gradient(90deg,${gradient[0]}08,${gradient[1]}04)`; }}>
                      {/* Index badge */}
                      <div style={{ width: 24, height: 24, borderRadius: 7, background: gradient[0], display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 10, fontWeight: 900, color: '#fff', flexShrink: 0 }}>
                        {gi + 1}
                      </div>
                      {/* Label + subtotals */}
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{group.label}</p>
                        {subEntries.length > 0 && (
                          <div style={{ display: 'flex', gap: 12, marginTop: 4, flexWrap: 'wrap' }}>
                            {subEntries.map(([k, v]) => (
                              <div key={k} style={{ display: 'flex', alignItems: 'baseline', gap: 3 }}>
                                <span style={{ fontSize: 9, fontWeight: 600, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.04em' }}>{k}</span>
                                <span style={{ fontSize: 11, color: gradient[0], fontWeight: 900 }}>{typeof v === 'number' ? fmt(v) : v}</span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                      {/* Status tag */}
                      {group.status_label && <StatusTag label={group.status_label} />}
                      {/* Expand button */}
                      {hasRows && (
                        <div style={{ width: 22, height: 22, borderRadius: 6, background: isOpen ? gradient[0] : 'transparent', border: `1px solid ${gradient[0]}40`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, transition: 'background 0.2s' }}>
                          {isOpen ? <ChevronUp style={{ width: 12, height: 12, color: '#fff' }} /> : <ChevronDown style={{ width: 12, height: 12, color: gradient[0] }} />}
                        </div>
                      )}
                    </div>

                    {/* Expanded Rows */}
                    {isOpen && hasRows && (
                      <div style={{ border: `1px solid ${gradient[0]}15`, borderTop: 'none', borderRadius: '0 0 8px 8px', overflow: 'hidden' }}>
                        {group.rows.map((row, ri) => (
                          <div key={ri} data-testid={`drilldown-row-${gi}-${ri}`}
                            onClick={() => setDrill(row)}
                            style={{ display: 'grid', gridTemplateColumns: `30px ${columns.map(c => c.width || '1fr').join(' ')}`, gap: 4, padding: '7px 8px', alignItems: 'center', cursor: 'pointer', background: ri % 2 === 0 ? '#fff' : '#fafafa', borderBottom: ri < group.rows.length - 1 ? '1px solid #f1f5f9' : 'none', transition: 'background 0.1s' }}
                            onMouseEnter={e => e.currentTarget.style.background = `${gradient[0]}08`}
                            onMouseLeave={e => e.currentTarget.style.background = ri % 2 === 0 ? '#fff' : '#fafafa'}>
                            <div style={{ fontSize: 9, color: '#94a3b8', padding: '0 4px' }}>{ri + 1}</div>
                            {columns.map((col, ci) => {
                              const val = row[col.key];
                              if (col.type === 'status') {
                                return <div key={ci} style={{ padding: '0 4px' }}><StatusTag label={val} /></div>;
                              }
                              const isCurrency = col.type === 'currency';
                              const isNum = col.type === 'number';
                              return (
                                <div key={ci} style={{ fontSize: 10, fontWeight: isCurrency ? 800 : 600, color: isCurrency ? '#0f172a' : '#475569', textAlign: (isCurrency || isNum) ? 'right' : 'left', padding: '0 4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                  {isCurrency && typeof val === 'number' ? fmt(val) : String(val ?? '')}
                                </div>
                              );
                            })}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}

              {/* ═══ RECONCILIATION FOOTER ═══ */}
              {grandTotals.length > 0 && (
                <div data-testid="drilldown-reconciliation" style={{ borderRadius: 14, background: '#0f172a', padding: '14px 16px', border: '2px solid #1e293b', marginTop: 12 }}>
                  <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 6px' }}>Summary · {config.title}</p>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
                    {grandTotals.map((gt, i) => (
                      <div key={i}>
                        <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.45)', margin: '0 0 2px' }}>{gt.label}</p>
                        <p style={{ fontSize: 14, fontWeight: 900, color: gt.type === 'currency' ? '#fde68a' : '#fff', margin: 0, fontFamily: '"SF Mono","Fira Code",monospace' }}>
                          {gt.type === 'currency' ? fmt(gt.value) : gt.value}
                        </p>
                      </div>
                    ))}
                  </div>
                  <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.25)', margin: '8px 0 0', fontFamily: 'monospace' }}>
                    {filteredGroups.length} groups · {totalRows} rows · {selSites.length > 0 ? `${selSites.length} sites filtered` : 'All sites'}
                  </p>
                </div>
              )}

              <p style={{ textAlign: 'center', fontSize: 8, color: '#cbd5e1', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '12px 0 4px' }}>
                {periodStr} · {kpi.group}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Drill Panel */}
      {drill && <DrillPanel row={drill} columns={columns} gradient={gradient} onClose={() => setDrill(null)} />}

      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
};

export default UniversalDrilldownModal;
