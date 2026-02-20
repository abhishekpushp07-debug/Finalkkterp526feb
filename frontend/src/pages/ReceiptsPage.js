import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { receiptAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Landmark, ChevronDown, ChevronUp, Download, Calendar, BarChart2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';

// ── Palette (matching CompanyReport style) ────────────────────────────────────
const SITE_PALETTES = [
  { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#d1fae5)', accent: '#0d9488', shadow: '13,148,136', num: '#0d9488' },
  { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe,#ddd6fe)', accent: '#7c3aed', shadow: '124,58,237', num: '#7c3aed' },
  { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fef3c7)', accent: '#ea580c', shadow: '234,88,12',  num: '#ea580c' },
  { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#d1fae5)', accent: '#059669', shadow: '5,150,105',  num: '#059669' },
  { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fce7f3)', accent: '#e11d48', shadow: '225,29,72',  num: '#e11d48' },
  { bg: 'linear-gradient(145deg,#fefce8,#fef9c3,#fde68a)', accent: '#ca8a04', shadow: '202,138,4',  num: '#ca8a04' },
];

const GRAND_PAL = {
  bg: 'linear-gradient(145deg,#f0fdfa,#e0f2fe,#ccfbf1)',
  accent: '#0d9488', shadow: '13,148,136',
};

const today = () => new Date().toISOString().slice(0, 10);
const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };
const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ from_date: fyStart(), to_date: today() }) },
  { label: 'This Month', get: () => ({ from_date: monthStart(), to_date: today() }) },
  { label: 'All Time',   get: () => ({ from_date: '', to_date: '' }) },
];

// ── Data field mini-card ──────────────────────────────────────────────────────
const FieldCard = ({ label, value, accent, shadow, clickable = false }) => (
  <div style={{
    padding: '10px 12px', borderRadius: 10,
    background: `rgba(${shadow},0.05)`,
    border: `1px solid rgba(${shadow},0.1)`,
    cursor: clickable ? 'pointer' : 'default',
  }}>
    <p style={{ fontSize: 9, fontWeight: 800, color: accent, textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', display: 'flex', alignItems: 'center', gap: 3 }}>
      {label}
      {clickable && <span style={{ fontSize: 8 }}>›</span>}
    </p>
    <p style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }}>{value}</p>
  </div>
);

// ── Status badge ──────────────────────────────────────────────────────────────
const StatusBadge = ({ value }) => {
  const isNeg = value < 0;
  return (
    <div style={{
      display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 2,
    }}>
      <p style={{ fontSize: 9, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0 }}>NET STATUS</p>
      <div style={{
        padding: '5px 14px', borderRadius: 20,
        background: isNeg ? 'rgba(225,29,72,0.1)' : 'rgba(5,150,105,0.1)',
        border: `1px solid ${isNeg ? 'rgba(225,29,72,0.2)' : 'rgba(5,150,105,0.2)'}`,
      }}>
        <span style={{ fontSize: 16, fontWeight: 900, color: isNeg ? '#e11d48' : '#059669', letterSpacing: '-0.02em' }}>
          {formatCurrency(Math.abs(value))}
        </span>
      </div>
    </div>
  );
};

// ── Aggregate helper ──────────────────────────────────────────────────────────
const sumField = (arr, key) => arr.reduce((a, r) => a + (r[key] || 0), 0);

// ── Grand Total Card ──────────────────────────────────────────────────────────
const GrandTotalCard = ({ receipts, sites, period, companyName }) => {
  const total_gross   = sumField(receipts, 'gross_amount');
  const total_tds     = sumField(receipts, 'tds_deduction');
  const total_gst     = sumField(receipts, 'gst_deduction');
  const total_net     = sumField(receipts, 'net_amount');
  const total_count   = receipts.length;
  const unchecked     = receipts.filter(r => r.checked_status === 'unchecked').length;
  const site_count    = new Set(receipts.map(r => r.site_id).filter(Boolean)).size;

  return (
    <div style={{
      background: GRAND_PAL.bg,
      borderRadius: 20,
      borderTop: '1.5px solid rgba(255,255,255,0.9)',
      borderLeft: '4px solid #0d9488',
      borderRight: '1px solid rgba(255,255,255,0.3)',
      borderBottom: `3px solid rgba(${GRAND_PAL.shadow},0.18)`,
      boxShadow: `0 4px 8px rgba(${GRAND_PAL.shadow},0.10),0 16px 36px rgba(${GRAND_PAL.shadow},0.14)`,
      overflow: 'hidden',
    }} data-testid="grand-total-card">
      {/* Card header */}
      <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div style={{ width: 46, height: 46, borderRadius: 12, background: 'linear-gradient(135deg,#0d9488,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 14px rgba(${GRAND_PAL.shadow},0.3)` }}>
            <BarChart2 style={{ width: 20, height: 20, color: '#fff' }} />
          </div>
          <div>
            <p style={{ fontSize: 10, fontWeight: 800, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 2px' }}>{companyName}</p>
            <p style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Govt Receipts</p>
            <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>
              GRAND TOTAL · {site_count} SITE{site_count !== 1 ? 'S' : ''} · {period}
            </p>
          </div>
        </div>
        <StatusBadge value={total_net} />
      </div>

      {/* Data grid */}
      <div style={{ padding: '0 20px 16px', display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
        <FieldCard label="Total Receipts"  value={`${total_count} receipts`} accent={GRAND_PAL.accent} shadow={GRAND_PAL.shadow} />
        <FieldCard label="Gross Received"  value={formatCurrency(total_gross)} accent={GRAND_PAL.accent} shadow={GRAND_PAL.shadow} clickable />
        <FieldCard label="TDS Deducted"    value={formatCurrency(total_tds)}  accent="#e11d48" shadow="225,29,72" clickable />
        <FieldCard label="GST Deducted"    value={formatCurrency(total_gst)}  accent="#e11d48" shadow="225,29,72" clickable />
        <FieldCard label="Net Received"    value={formatCurrency(total_net)}  accent="#059669" shadow="5,150,105" clickable />
        <FieldCard label="Unchecked"       value={`${unchecked} pending`}     accent="#ca8a04" shadow="202,138,4" />
      </div>
    </div>
  );
};

// ── Site Card ─────────────────────────────────────────────────────────────────
const SiteCard = ({ siteReceipts, siteName, siteNo, pal }) => {
  const [expanded, setExpanded] = useState(false);
  const gross   = sumField(siteReceipts, 'gross_amount');
  const tds     = sumField(siteReceipts, 'tds_deduction');
  const gst     = sumField(siteReceipts, 'gst_deduction');
  const net     = sumField(siteReceipts, 'net_amount');
  const count   = siteReceipts.length;
  const unchecked = siteReceipts.filter(r => r.checked_status === 'unchecked').length;
  const isNeg = net < 0;

  return (
    <div style={{
      background: pal.bg,
      borderRadius: 20,
      borderTop: '1.5px solid rgba(255,255,255,0.9)',
      borderLeft: `4px solid ${pal.accent}`,
      borderRight: '1px solid rgba(255,255,255,0.3)',
      borderBottom: `3px solid rgba(${pal.shadow},0.18)`,
      boxShadow: `0 4px 8px rgba(${pal.shadow},0.08),0 16px 36px rgba(${pal.shadow},0.12)`,
      overflow: 'hidden',
    }} data-testid={`site-card-${siteNo}`}>

      {/* Card header */}
      <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          {/* Site number badge */}
          <div style={{
            width: 38, height: 38, borderRadius: 12, flexShrink: 0,
            background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: `0 4px 12px rgba(${pal.shadow},0.3)`,
          }}>
            <span style={{ fontSize: 14, fontWeight: 900, color: '#fff' }}>{siteNo}</span>
          </div>
          <div>
            <p style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{siteName}</p>
            <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0', fontWeight: 600 }}>
              {count} receipt{count !== 1 ? 's' : ''}
              {unchecked > 0 && <span style={{ color: '#ca8a04', fontWeight: 700 }}> · {unchecked} unchecked</span>}
            </p>
          </div>
        </div>
        {/* Status */}
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 4 }}>
          <p style={{ fontSize: 9, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0 }}>STATUS</p>
          <div style={{
            padding: '4px 14px', borderRadius: 20,
            background: isNeg ? 'rgba(225,29,72,0.1)' : `rgba(${pal.shadow},0.1)`,
            border: `1px solid ${isNeg ? 'rgba(225,29,72,0.25)' : `rgba(${pal.shadow},0.25)`}`,
          }}>
            <span style={{ fontSize: 14, fontWeight: 900, color: isNeg ? '#e11d48' : pal.accent, letterSpacing: '-0.02em' }}>
              {formatCurrency(net)}
            </span>
          </div>
        </div>
      </div>

      {/* Data grid */}
      <div style={{ padding: '0 20px 16px', display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
        <FieldCard label="Gross Received" value={formatCurrency(gross)} accent={pal.accent} shadow={pal.shadow} clickable />
        <FieldCard label="TDS Deducted"   value={formatCurrency(tds)}   accent="#e11d48" shadow="225,29,72" clickable />
        <FieldCard label="GST Deducted"   value={formatCurrency(gst)}   accent="#e11d48" shadow="225,29,72" clickable />
        <FieldCard label="Net Received"   value={formatCurrency(net)}   accent="#059669" shadow="5,150,105" clickable />
        <FieldCard label="Receipts"       value={`${count}`}            accent={pal.accent} shadow={pal.shadow} />
        <FieldCard label="Unchecked"      value={`${unchecked}`}        accent="#ca8a04" shadow="202,138,4" />
      </div>

      {/* Expandable receipt list */}
      {count > 0 && (
        <div style={{ borderTop: `1px solid rgba(${pal.shadow},0.1)` }}>
          <button onClick={() => setExpanded(!expanded)}
            style={{ width: '100%', padding: '10px 20px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, fontSize: 10, fontWeight: 700, color: pal.accent, background: 'none', border: 'none', cursor: 'pointer' }}>
            {expanded ? <ChevronUp style={{ width: 12, height: 12 }} /> : <ChevronDown style={{ width: 12, height: 12 }} />}
            {expanded ? 'Hide Receipts' : `View ${count} Receipt${count > 1 ? 's' : ''}`}
          </button>
          {expanded && (
            <div style={{ padding: '0 16px 16px', overflow: 'auto' }}>
              <table style={{ width: '100%', fontSize: 11, borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: `rgba(${pal.shadow},0.06)` }}>
                    {['Receipt No','Date','RA Bill','Gross','TDS','GST','Net','Check'].map((h, i) => (
                      <th key={i} style={{ padding: '6px 10px', fontSize: 9, fontWeight: 800, color: pal.accent, textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: i > 2 ? 'right' : 'left', borderBottom: `1.5px solid rgba(${pal.shadow},0.12)` }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {siteReceipts.map((r, i) => (
                    <tr key={i} style={{ borderBottom: `1px solid rgba(${pal.shadow},0.06)` }}>
                      <td style={{ padding: '7px 10px', fontFamily: 'monospace', fontSize: 10, fontWeight: 600, color: '#334155' }}>{r.receipt_no}</td>
                      <td style={{ padding: '7px 10px', color: '#64748b', fontSize: 10 }}>{formatDate(r.receipt_date)}</td>
                      <td style={{ padding: '7px 10px', color: '#64748b', fontSize: 10 }}>{r.ra_bill_no || '-'}</td>
                      <td style={{ padding: '7px 10px', textAlign: 'right', fontWeight: 600, color: '#0f172a' }}>{formatCurrency(r.gross_amount)}</td>
                      <td style={{ padding: '7px 10px', textAlign: 'right', color: '#e11d48', fontSize: 10 }}>{formatCurrency(r.tds_deduction)}</td>
                      <td style={{ padding: '7px 10px', textAlign: 'right', color: '#e11d48', fontSize: 10 }}>{formatCurrency(r.gst_deduction)}</td>
                      <td style={{ padding: '7px 10px', textAlign: 'right', fontWeight: 700, color: '#059669' }}>{formatCurrency(r.net_amount)}</td>
                      <td style={{ padding: '7px 10px' }}>
                        <span style={{ fontSize: 9, padding: '2px 6px', borderRadius: 20, background: r.checked_status === 'checked' ? 'rgba(5,150,105,0.1)' : 'rgba(202,138,4,0.1)', color: r.checked_status === 'checked' ? '#059669' : '#ca8a04', fontWeight: 700 }}>
                          {r.checked_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

// ════════════════════════════════════════════════════════════════════════════════
const ReceiptsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [allReceipts, setAllReceipts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useState({
    site_ids: [],
    checked_status: '',
    from_date: fyStart(),
    to_date: today(),
  });

  useEffect(() => { loadReceipts(); }, [filters]);  // eslint-disable-line react-hooks/exhaustive-deps

  const loadReceipts = async () => {
    setLoading(true);
    try {
      const params = { limit: 500 };
      if (filters.site_ids.length) params.site_id = filters.site_ids.join(',');
      if (filters.checked_status)  params.checked_status = filters.checked_status;
      if (filters.from_date)       params.from_date = filters.from_date;
      if (filters.to_date)         params.to_date   = filters.to_date;
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const response = await receiptAPI.getReceipts(params);
      setAllReceipts(response.data.receipts || []);
    } catch { toast.error('Failed to load receipts'); }
    finally { setLoading(false); }
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], checked_status: '', from_date: fyStart(), to_date: today() });
  };

  // ── Group receipts by site ──────────────────────────────────────────────────
  const siteGroups = useMemo(() => {
    const groups = {};
    allReceipts.forEach(r => {
      const key = r.site_id || 'unknown';
      if (!groups[key]) groups[key] = { name: r.site_name || key, receipts: [] };
      groups[key].receipts.push(r);
    });
    return Object.entries(groups).map(([id, g]) => ({ id, name: g.name, receipts: g.receipts }));
  }, [allReceipts]);

  // ── Period display ──────────────────────────────────────────────────────────
  const period = filters.from_date && filters.to_date
    ? `${filters.from_date} → ${filters.to_date}`
    : filters.from_date ? `From ${filters.from_date}` : 'All Time';

  const handleCSV = () => {
    if (!allReceipts.length) return;
    const rows = [['Receipt No','Date','Site','RA Bill','Gross','TDS','GST','Net','Status']];
    allReceipts.forEach(r => rows.push([r.receipt_no, r.receipt_date, r.site_name, r.ra_bill_no, r.gross_amount, r.tds_deduction, r.gst_deduction, r.net_amount, r.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v||''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `govt_receipts_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const activeFilterCount = [filters.site_ids.length > 0, !!filters.checked_status, !!(filters.from_date || filters.to_date)].filter(Boolean).length;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#e0f2fe 50%,#f0f9ff 100%)' }} data-testid="receipts-page">
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-5">

        {/* ── Page Header ─────────────────────────────────────────────────── */}
        <div style={{
          background: 'linear-gradient(145deg,#ffffff,#f0fdfa)',
          borderRadius: 20, borderTop: '1.5px solid rgba(255,255,255,0.9)',
          borderBottom: '3px solid rgba(13,148,136,0.15)',
          boxShadow: '0 4px 8px rgba(13,148,136,0.08),0 16px 36px rgba(13,148,136,0.10)',
          padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(5,150,105,0.3)' }}>
              <Landmark style={{ width: 18, height: 18, color: '#fff' }} />
            </div>
            <div>
              <p style={{ fontSize: 10, fontWeight: 800, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 1px' }}>Government Receipts</p>
              <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="receipts-title">
                Card Summary · {allReceipts.length} total
              </h1>
              {activeFilterCount > 0 && <p style={{ fontSize: 9, color: '#0d9488', fontWeight: 700, margin: '2px 0 0' }}>{activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</p>}
            </div>
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            <button onClick={handleCSV} disabled={!allReceipts.length} data-testid="export-csv-btn"
              style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 10, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', opacity: allReceipts.length ? 1 : 0.5 }}>
              <Download style={{ width: 13, height: 13 }} />CSV
            </button>
            {hasPermission('receipt_create') && (
              <button onClick={() => navigate('/receipts/new')} data-testid="new-receipt-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#059669,#16a34a)', border: 'none', boxShadow: '0 4px 12px rgba(5,150,105,0.3)' }}>
                <Plus style={{ width: 13, height: 13 }} />New Receipt
              </button>
            )}
          </div>
        </div>

        {/* ── Filters ─────────────────────────────────────────────────────── */}
        <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 16, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '3px solid rgba(13,148,136,0.10)', boxShadow: '0 2px 4px rgba(13,148,136,0.06)', overflow: 'visible', padding: '14px 16px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
            <MultiSelectDropdown
              options={sites.map(s => ({ value: s.id, label: s.name }))}
              selected={filters.site_ids}
              onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
              placeholder="All Sites" allLabel="All Sites"
              data-testid="filter-site"
            />
            <select
              value={filters.checked_status || 'all'}
              onChange={e => setFilters(f => ({ ...f, checked_status: e.target.value === 'all' ? '' : e.target.value }))}
              data-testid="filter-checked"
              style={{ height: 36, paddingLeft: 10, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, background: '#fff', color: '#334155', outline: 'none' }}>
              <option value="all">All Status</option>
              <option value="unchecked">Unchecked</option>
              <option value="checked">Checked</option>
            </select>
            <button onClick={() => setFiltersExpanded(e => !e)} data-testid="toggle-advanced-filters"
              style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: filtersExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)' }}>
              <Calendar style={{ width: 12, height: 12 }} />Date {filtersExpanded ? '▲' : '▼'}
            </button>
            <button onClick={loadReceipts} data-testid="apply-filters-btn"
              style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 8, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.2)' }}>
              Apply
            </button>
          </div>
          {filtersExpanded && (
            <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f1f5f9', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
              <div style={{ display: 'flex', gap: 6 }}>
                {DATE_PRESETS.map(p => {
                  const preset = p.get();
                  const active = filters.from_date === preset.from_date && filters.to_date === preset.to_date;
                  return (
                    <button key={p.label} onClick={() => setFilters(f => ({ ...f, ...preset }))}
                      data-testid={`date-preset-${p.label.replace(' ', '-').toLowerCase()}`}
                      style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: active ? '#7c3aed' : '#f1f5f9', color: active ? '#fff' : '#64748b', border: 'none' }}>
                      {p.label}
                    </button>
                  );
                })}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>From</label>
                <input type="date" value={filters.from_date} onChange={e => setFilters(f => ({ ...f, from_date: e.target.value }))}
                  data-testid="filter-from-date"
                  style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>To</label>
                <input type="date" value={filters.to_date} onChange={e => setFilters(f => ({ ...f, to_date: e.target.value }))}
                  data-testid="filter-to-date"
                  style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
              </div>
              <button onClick={resetFilters} data-testid="reset-filters-btn"
                style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', color: '#059669', border: 'none' }}>
                Reset
              </button>
            </div>
          )}
        </div>

        {/* ── Loading ──────────────────────────────────────────────────────── */}
        {loading && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '60px 0', gap: 12 }}>
            <div style={{ width: 32, height: 32, borderRadius: '50%', border: '3px solid rgba(13,148,136,0.2)', borderTopColor: '#0d9488', animation: 'spin 0.8s linear infinite' }} />
            <p style={{ fontSize: 13, color: '#94a3b8' }}>Loading receipts…</p>
          </div>
        )}

        {/* ── Empty state ──────────────────────────────────────────────────── */}
        {!loading && allReceipts.length === 0 && (
          <div style={{ background: 'linear-gradient(145deg,#f0fdfa,#e0f2fe)', borderRadius: 20, padding: '60px 20px', textAlign: 'center', border: '1px solid rgba(13,148,136,0.1)' }}>
            <div style={{ width: 60, height: 60, borderRadius: 16, background: 'linear-gradient(135deg,#0d9488,#059669)', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 16px', boxShadow: '0 8px 24px rgba(13,148,136,0.25)' }}>
              <Landmark style={{ width: 26, height: 26, color: '#fff' }} />
            </div>
            <h3 style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: '0 0 6px' }}>No Receipts Found</h3>
            <p style={{ fontSize: 12, color: '#94a3b8', margin: 0 }}>
              {activeFilterCount > 0 ? 'Try adjusting your filters' : 'No government receipts recorded yet'}
            </p>
            {hasPermission('receipt_create') && (
              <button onClick={() => navigate('/receipts/new')}
                style={{ marginTop: 16, padding: '8px 20px', borderRadius: 20, fontSize: 11, fontWeight: 700, color: '#fff', background: 'linear-gradient(135deg,#059669,#16a34a)', border: 'none', cursor: 'pointer' }}>
                + Add First Receipt
              </button>
            )}
          </div>
        )}

        {/* ── Grand Total Card ──────────────────────────────────────────────── */}
        {!loading && allReceipts.length > 0 && (
          <>
            <GrandTotalCard receipts={allReceipts} sites={sites} period={period} companyName="Mkt" />

            {/* ── Site-wise Cards ─────────────────────────────────────────── */}
            <p style={{ fontSize: 9, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 4px' }}>Site Breakdown</p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {siteGroups.map((sg, idx) => (
                <SiteCard
                  key={sg.id}
                  siteReceipts={sg.receipts}
                  siteName={sg.name}
                  siteNo={idx + 1}
                  pal={SITE_PALETTES[idx % SITE_PALETTES.length]}
                />
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default ReceiptsPage;
