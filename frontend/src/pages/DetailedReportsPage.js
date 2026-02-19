import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  FileText, Receipt, CreditCard, Wallet, TrendingUp, Package,
  ArrowLeft, ChevronRight, ChevronDown, Loader2, Filter,
  ChevronLeft, ArrowLeftRight, BookOpen, IndianRupee, BarChart3,
  CalendarDays, X, Search, Users
} from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';
import { FloatCard, SectionLabel, PALETTE, PageWrapperWide } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

// ── Report meta — icon + palette per report type ───────────────────────────
const REPORT_META = {
  bills:                { icon: Receipt,      palIdx: 4,  groupColor: '#e11d48' },
  payments:             { icon: CreditCard,   palIdx: 6,  groupColor: '#0284c7' },
  receipts:             { icon: TrendingUp,   palIdx: 3,  groupColor: '#059669' },
  challans:             { icon: FileText,     palIdx: 8,  groupColor: '#2563eb' },
  expenses:             { icon: Wallet,       palIdx: 2,  groupColor: '#d97706' },
  roznamcha:            { icon: BookOpen,     palIdx: 5,  groupColor: '#ca8a04' },
  salary_payments:      { icon: Users,        palIdx: 7,  groupColor: '#7c3aed' },
  other_income:         { icon: IndianRupee,  palIdx: 3,  groupColor: '#16a34a' },
  site_transfers:       { icon: ArrowLeftRight, palIdx: 9, groupColor: '#0d9488' },
  p2_deals:             { icon: BarChart3,    palIdx: 1,  groupColor: '#9333ea' },
  'inventory-transactions': { icon: Package, palIdx: 0,  groupColor: '#0d9488' },
};

// Date presets (Indian FY)
const today = () => new Date().toISOString().slice(0, 10);
const fmtD = d => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const DATE_PRESETS = [
  { key: 'this_fy',  label: 'This FY',     get: () => { const n=new Date(); const s=new Date(n.getMonth()>=3?n.getFullYear():n.getFullYear()-1,3,1); return {from:fmtD(s),to:today()}; } },
  { key: 'this_cy',  label: 'This Year',   get: () => ({from:`${new Date().getFullYear()}-01-01`,to:today()}) },
  { key: 'last_2y',  label: 'Last 2 Yrs', get: () => { const d=new Date(); d.setFullYear(d.getFullYear()-2); return {from:fmtD(d),to:today()}; } },
  { key: 'last_3y',  label: 'Last 3 Yrs', get: () => { const d=new Date(); d.setFullYear(d.getFullYear()-3); return {from:fmtD(d),to:today()}; } },
  { key: 'all',      label: 'All Time',   get: () => ({from:'',to:''}) },
  { key: 'custom',   label: 'Custom',     get: () => null },
];

const SKIP_KEYS = new Set(['id','company_id','project_id','site_id','party_id','created_by','updated_by','checked_by','bank_account_id','source_challan_id','transfer_id','attachments','staff_id','slip_id','source_site_id','destination_site_id','lender_party_id','lender_bank_id','loan_id']);
const MONEY_KEYS = new Set(['amount','total_amount','grand_total','subtotal','discount_amount','transport_charge','labour_charge','other_charge','gst_amount','tax_amount','net_amount','gross_amount','tds_deduction','gst_deduction','retention_deduction','other_deduction','bill_amount','commission_amount','net_receivable_amount','pending_amount','received_total','allocation_interest','allocation_principal','amount_total']);

// ── Single field cell ──────────────────────────────────────────────────────
const FieldCell = ({ label, value, pal }) => {
  if (value === null || value === undefined || value === '') return null;
  const isMoney = MONEY_KEYS.has(label);
  const displayVal = isMoney && typeof value === 'number'
    ? formatCurrency(value)
    : typeof value === 'boolean' ? (value ? 'Yes' : 'No')
    : String(value);
  return (
    <div style={{ padding: '6px 0' }}>
      <p style={{ fontSize: 8, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 2px', fontWeight: 700 }}>
        {label.replace(/_/g, ' ')}
      </p>
      <p style={{ fontSize: 12, fontWeight: isMoney ? 800 : 600, color: isMoney ? (pal?.accent || '#0f172a') : '#1e293b', margin: 0 }}>
        {displayVal}
      </p>
    </div>
  );
};

// ── Transaction Card ───────────────────────────────────────────────────────
const TxnCard = ({ card, reportId }) => {
  const [expanded, setExpanded] = useState(false);
  const meta = REPORT_META[reportId] || REPORT_META.bills;
  const pal = PALETTE[meta.palIdx] || PALETTE[0];
  const Icon = meta.icon;

  const fields = Object.entries(card).filter(([k]) => !SKIP_KEYS.has(k));
  const mainFields = fields.filter(([, v]) => !Array.isArray(v) && typeof v !== 'object');
  const lineItems = card.line_items || card.items || [];

  const refNo  = card.challan_no || card.bill_no || card.payment_no || card.expense_no || card.receipt_no || card.transfer_no || card.pay_no || card.deal_no || card.txn_no || card.id?.slice(0,8) || '';
  const date   = card.challan_date || card.bill_date || card.payment_date || card.expense_date || card.receipt_date || card.transfer_date || card.payment_date || card.deal_date || card.income_date || card.txn_date || '';
  const amount = card.grand_total || card.total_amount || card.amount || card.net_amount || card.bill_amount || 0;
  const party  = card.party_name || card.staff_name || card.source_site_name || card.counterparty_name || '';
  const site   = card.site_name || (card.source_site_name && card.destination_site_name ? `${card.source_site_name} → ${card.destination_site_name}` : '') || '';
  const isUnchecked = card.checked_status === 'unchecked';

  return (
    <div style={{
      borderRadius: 14,
      background: '#fff',
      borderLeft: `4px solid ${pal.accent}`,
      borderTop: '1px solid rgba(0,0,0,0.06)',
      borderRight: '1px solid rgba(0,0,0,0.06)',
      borderBottom: `2px solid rgba(${pal.shadow},0.15)`,
      boxShadow: `0 2px 8px rgba(${pal.shadow},0.08)`,
      overflow: 'hidden',
      transition: 'box-shadow 0.15s',
    }}
    onMouseEnter={e => e.currentTarget.style.boxShadow = `0 4px 16px rgba(${pal.shadow},0.15)`}
    onMouseLeave={e => e.currentTarget.style.boxShadow = `0 2px 8px rgba(${pal.shadow},0.08)`}
    >
      {/* Card header — clickable to expand */}
      <button type="button" onClick={() => setExpanded(!expanded)}
        style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', background: 'none', border: 'none', cursor: 'pointer', textAlign: 'left' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, flex: 1, minWidth: 0 }}>
          <div style={{ width: 36, height: 36, borderRadius: 10, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, boxShadow: `0 3px 8px rgba(${pal.shadow},0.25)` }}>
            <Icon style={{ width: 16, height: 16, color: '#fff' }} />
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: 0 }}>{refNo}</p>
            <p style={{ fontSize: 10, color: '#64748b', margin: '2px 0 0', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {date && formatDate(date)}
              {site && <span> · {site}</span>}
              {party && <span> · {party}</span>}
            </p>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0, marginLeft: 12 }}>
          <div style={{ textAlign: 'right' }}>
            <p style={{ fontSize: 14, fontWeight: 900, color: pal.accent, margin: 0, letterSpacing: '-0.01em' }}>
              {typeof amount === 'number' ? formatCurrency(amount) : amount}
            </p>
            {card.checked_status && (
              <span style={{ fontSize: 8, fontWeight: 800, padding: '1px 7px', borderRadius: 20,
                background: isUnchecked ? 'rgba(217,119,6,0.1)' : 'rgba(5,150,105,0.1)',
                color: isUnchecked ? '#d97706' : '#059669' }}>
                {card.checked_status}
              </span>
            )}
          </div>
          {expanded
            ? <ChevronDown style={{ width: 14, height: 14, color: '#94a3b8' }} />
            : <ChevronRight style={{ width: 14, height: 14, color: '#94a3b8' }} />}
        </div>
      </button>

      {/* Expanded details */}
      {expanded && (
        <div style={{ padding: '12px 16px 16px', borderTop: `1px solid rgba(${pal.shadow},0.08)`, background: `rgba(${pal.shadow},0.02)` }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))', gap: '8px 12px' }}>
            {mainFields.map(([k, v]) => <FieldCell key={k} label={k} value={v} pal={pal} />)}
          </div>

          {/* Line items table */}
          {lineItems.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <p style={{ fontSize: 9, fontWeight: 800, color: pal.accent, textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 8px' }}>
                Line Items ({lineItems.length})
              </p>
              <div style={{ overflowX: 'auto', borderRadius: 10, border: `1px solid rgba(${pal.shadow},0.12)` }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11 }}>
                  <thead>
                    <tr style={{ background: `rgba(${pal.shadow},0.06)` }}>
                      {Object.keys(lineItems[0]).filter(k => !k.startsWith('_') && k !== 'item_id' && k !== 'id').map(k => (
                        <th key={k} style={{ padding: '7px 10px', fontSize: 8, fontWeight: 800, color: pal.accent, textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: MONEY_KEYS.has(k) ? 'right' : 'left', whiteSpace: 'nowrap' }}>
                          {k.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {lineItems.map((li, i) => (
                      <tr key={i} style={{ background: i % 2 === 0 ? '#fff' : `rgba(${pal.shadow},0.02)`, borderTop: `1px solid rgba(${pal.shadow},0.06)` }}>
                        {Object.entries(li).filter(([k]) => !k.startsWith('_') && k !== 'item_id' && k !== 'id').map(([k, v]) => (
                          <td key={k} style={{ padding: '7px 10px', color: MONEY_KEYS.has(k) ? pal.accent : '#1e293b', fontWeight: MONEY_KEYS.has(k) ? 700 : 500, textAlign: MONEY_KEYS.has(k) ? 'right' : 'left' }}>
                            {typeof v === 'number' && MONEY_KEYS.has(k) ? formatCurrency(v) : String(v ?? '')}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

// ── MAIN PAGE ──────────────────────────────────────────────────────────────
const DetailedReportsPage = () => {
  const { sites } = useSite();
  const [catalog, setCatalog]           = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [cards, setCards]               = useState([]);
  const [summary, setSummary]           = useState(null);
  const [loading, setLoading]           = useState(false);
  const [pagination, setPagination]     = useState({ page: 1, total: 0, pages: 0 });

  // Filters
  const [selectedSites, setSelectedSites] = useState([]);
  const [preset, setPreset]             = useState('this_fy');
  const [dateRange, setDateRange]       = useState(() => DATE_PRESETS[0].get());
  const [customFrom, setCustomFrom]     = useState('');
  const [customTo, setCustomTo]         = useState('');
  const [partySearch, setPartySearch]   = useState('');
  const [checkedFilter, setCheckedFilter] = useState('all');

  useEffect(() => {
    api.get('/api/detailed-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load'));
  }, []);

  const effectiveDates = preset === 'custom'
    ? { from: customFrom, to: customTo }
    : dateRange || { from: '', to: '' };

  const loadCards = useCallback(async (rpt, page = 1) => {
    if (!rpt) return;
    setLoading(true);
    try {
      const params = { page, limit: 25 };
      if (selectedSites.length) params.sites = selectedSites.join(',');
      if (effectiveDates.from)  params.date_from = effectiveDates.from;
      if (effectiveDates.to)    params.date_to   = effectiveDates.to;
      if (checkedFilter !== 'all') params.checked = checkedFilter;
      if (partySearch) params.parties = partySearch;
      const res = await api.get(`/api/detailed-reports${rpt.endpoint}`, { params });
      setCards(res.data.cards || []);
      setSummary(res.data.summary || null);
      setPagination({ page: res.data.page || 1, total: res.data.total || 0, pages: res.data.pages || 1 });
    } catch { toast.error('Failed to load'); }
    finally { setLoading(false); }
  }, [selectedSites, effectiveDates, checkedFilter, partySearch]);

  const openReport = (rpt) => { setActiveReport(rpt); setCards([]); setSummary(null); };
  useEffect(() => { if (activeReport) loadCards(activeReport); }, [activeReport, loadCards]);

  const selectPreset = (key) => {
    setPreset(key);
    if (key !== 'custom') {
      const p = DATE_PRESETS.find(d => d.key === key);
      if (p) setDateRange(p.get());
    }
  };

  if (!catalog) return (
    <div style={{ display: 'flex', justifyContent: 'center', padding: '60px 0' }}>
      <Loader2 style={{ width: 28, height: 28, color: '#0d9488', animation: 'spin 1s linear infinite' }} />
    </div>
  );

  // ── Report detail view ────────────────────────────────────────────────────
  if (activeReport) {
    const meta = REPORT_META[activeReport.id] || REPORT_META.bills;
    const pal  = PALETTE[meta.palIdx] || PALETTE[0];
    const Icon = meta.icon;

    return (
      <PageWrapperWide data-testid="detailed-report-view">
        {/* Header */}
        <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <button onClick={() => { setActiveReport(null); setCards([]); setSummary(null); }}
                style={{ padding: 8, borderRadius: 10, background: 'rgba(255,255,255,0.7)', border: 'none', cursor: 'pointer' }}>
                <ArrowLeft style={{ width: 15, height: 15, color: '#64748b' }} />
              </button>
              <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 12px rgba(${pal.shadow},0.3)` }}>
                <Icon style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 17, fontWeight: 900, color: '#0f172a', margin: 0 }}>{activeReport.name}</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>
                  {activeReport.description} · {pagination.total} records
                  {summary?.total_amount > 0 && <> · Total: <strong>{formatCurrency(summary.total_amount)}</strong></>}
                </p>
              </div>
            </div>

            {/* Summary KPIs */}
            {summary && (
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                <div style={{ padding: '7px 14px', background: 'rgba(255,255,255,0.6)', borderRadius: 10, border: `1px solid rgba(${pal.shadow},0.15)` }}>
                  <p style={{ fontSize: 8, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 2px', fontWeight: 700 }}>Count</p>
                  <p style={{ fontSize: 14, fontWeight: 900, color: pal.accent, margin: 0 }}>{summary.count?.toLocaleString('en-IN')}</p>
                </div>
                {summary.total_amount > 0 && (
                  <div style={{ padding: '7px 14px', background: 'rgba(255,255,255,0.6)', borderRadius: 10, border: `1px solid rgba(${pal.shadow},0.15)` }}>
                    <p style={{ fontSize: 8, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 2px', fontWeight: 700 }}>Total Amount</p>
                    <p style={{ fontSize: 14, fontWeight: 900, color: pal.accent, margin: 0 }}>{formatCurrency(summary.total_amount)}</p>
                  </div>
                )}
                {summary.total_commission > 0 && (
                  <div style={{ padding: '7px 14px', background: 'rgba(255,255,255,0.6)', borderRadius: 10, border: `1px solid rgba(${pal.shadow},0.15)` }}>
                    <p style={{ fontSize: 8, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 2px', fontWeight: 700 }}>Commission</p>
                    <p style={{ fontSize: 14, fontWeight: 900, color: '#7c3aed', margin: 0 }}>{formatCurrency(summary.total_commission)}</p>
                  </div>
                )}
                {summary.total_pending > 0 && (
                  <div style={{ padding: '7px 14px', background: 'rgba(255,255,255,0.6)', borderRadius: 10, border: `1px solid rgba(${pal.shadow},0.15)` }}>
                    <p style={{ fontSize: 8, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 2px', fontWeight: 700 }}>Pending</p>
                    <p style={{ fontSize: 14, fontWeight: 900, color: '#e11d48', margin: 0 }}>{formatCurrency(summary.total_pending)}</p>
                  </div>
                )}
              </div>
            )}
          </div>
        </FloatCard>

        {/* Filters */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '14px 16px', display: 'flex', flexDirection: 'column', gap: 10 }}>
            {/* Date presets */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
              <CalendarDays style={{ width: 13, height: 13, color: '#0d9488', flexShrink: 0 }} />
              {DATE_PRESETS.map(p => (
                <button key={p.key} onClick={() => selectPreset(p.key)}
                  style={{ fontSize: 10, fontWeight: 800, padding: '4px 12px', borderRadius: 20, border: 'none', cursor: 'pointer',
                    background: preset === p.key ? '#0d9488' : 'rgba(13,148,136,0.07)',
                    color: preset === p.key ? '#fff' : '#0d9488',
                    boxShadow: preset === p.key ? '0 2px 6px rgba(13,148,136,0.25)' : 'none' }}>
                  {p.label}
                </button>
              ))}
            </div>

            {/* Custom dates + other filters */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }}>
              {preset === 'custom' && (
                <>
                  <div><label style={{ fontSize: 9, color: '#94a3b8', display: 'block', marginBottom: 4 }}>From</label>
                    <input type="date" value={customFrom} onChange={e => setCustomFrom(e.target.value)}
                      style={{ height: 34, padding: '0 10px', fontSize: 11, border: '1.5px solid rgba(13,148,136,0.2)', borderRadius: 8, outline: 'none' }} /></div>
                  <div><label style={{ fontSize: 9, color: '#94a3b8', display: 'block', marginBottom: 4 }}>To</label>
                    <input type="date" value={customTo} onChange={e => setCustomTo(e.target.value)}
                      style={{ height: 34, padding: '0 10px', fontSize: 11, border: '1.5px solid rgba(13,148,136,0.2)', borderRadius: 8, outline: 'none' }} /></div>
                </>
              )}

              {/* Site filter */}
              <div>
                <label style={{ fontSize: 9, color: '#94a3b8', display: 'block', marginBottom: 4 }}>Sites</label>
                <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap' }}>
                  <button onClick={() => setSelectedSites([])}
                    style={{ fontSize: 10, fontWeight: 700, padding: '4px 10px', borderRadius: 20, border: 'none', cursor: 'pointer',
                      background: selectedSites.length === 0 ? pal.accent : '#f1f5f9', color: selectedSites.length === 0 ? '#fff' : '#64748b' }}>
                    All
                  </button>
                  {(sites||[]).map(s => (
                    <button key={s.id} onClick={() => setSelectedSites(p => p.includes(s.id) ? p.filter(x=>x!==s.id) : [...p, s.id])}
                      style={{ fontSize: 10, fontWeight: 700, padding: '4px 10px', borderRadius: 20, border: 'none', cursor: 'pointer',
                        background: selectedSites.includes(s.id) ? pal.accent : '#f1f5f9', color: selectedSites.includes(s.id) ? '#fff' : '#64748b' }}>
                      {s.name}
                    </button>
                  ))}
                </div>
              </div>

              {/* Checked filter */}
              <div>
                <label style={{ fontSize: 9, color: '#94a3b8', display: 'block', marginBottom: 4 }}>Status</label>
                <div style={{ display: 'flex', gap: 5 }}>
                  {['all','checked','unchecked'].map(v => (
                    <button key={v} onClick={() => setCheckedFilter(v)}
                      style={{ fontSize: 10, fontWeight: 800, padding: '4px 10px', borderRadius: 20, border: 'none', cursor: 'pointer', textTransform: 'capitalize',
                        background: checkedFilter===v ? pal.accent : '#f1f5f9', color: checkedFilter===v ? '#fff' : '#64748b' }}>
                      {v}
                    </button>
                  ))}
                </div>
              </div>

              <button onClick={() => loadCards(activeReport)}
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 34, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>

            {/* Active period display */}
            {(effectiveDates.from || effectiveDates.to) && (
              <p style={{ fontSize: 9, color: '#0d9488', fontWeight: 700, margin: 0 }}>
                📅 {effectiveDates.from || 'Start'} → {effectiveDates.to || 'Today'}
              </p>
            )}
          </div>
        </FloatCard>

        {/* Cards */}
        <SectionLabel text={`${activeReport.name} — ${pagination.total} Records`} />
        {loading ? (
          <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}>
            <Loader2 style={{ width: 28, height: 28, color: pal.accent, animation: 'spin 1s linear infinite' }} />
          </div>
        ) : cards.length === 0 ? (
          <FloatCard bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
            <div style={{ textAlign: 'center', padding: '48px 20px' }}>
              <Icon style={{ width: 40, height: 40, color: pal.accent, margin: '0 auto 12px', opacity: 0.4 }} />
              <p style={{ fontSize: 13, color: '#94a3b8' }}>No transactions found for this period</p>
            </div>
          </FloatCard>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {cards.map((card, i) => (
              <TxnCard key={card.id || i} card={card} reportId={activeReport.id} />
            ))}
          </div>
        )}

        {/* Pagination */}
        {pagination.pages > 1 && (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
            <div style={{ padding: '12px 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <button disabled={pagination.page <= 1} onClick={() => loadCards(activeReport, pagination.page - 1)}
                style={{ padding: '6px 14px', borderRadius: 8, fontSize: 11, fontWeight: 700, cursor: 'pointer', background: pagination.page<=1?'#f1f5f9':'rgba(13,148,136,0.08)', color: pagination.page<=1?'#94a3b8':'#0d9488', border: 'none' }}>
                ← Prev
              </button>
              <span style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>
                Page {pagination.page} of {pagination.pages} · {pagination.total} total
              </span>
              <button disabled={pagination.page >= pagination.pages} onClick={() => loadCards(activeReport, pagination.page + 1)}
                style={{ padding: '6px 14px', borderRadius: 8, fontSize: 11, fontWeight: 700, cursor: 'pointer', background: pagination.page>=pagination.pages?'#f1f5f9':'rgba(13,148,136,0.08)', color: pagination.page>=pagination.pages?'#94a3b8':'#0d9488', border: 'none' }}>
                Next →
              </button>
            </div>
          </FloatCard>
        )}
      </PageWrapperWide>
    );
  }

  // ── Home — report catalog ──────────────────────────────────────────────────
  const groups = {};
  (catalog.reports || []).forEach(r => {
    const g = r.group || 'Other';
    if (!groups[g]) groups[g] = [];
    groups[g].push(r);
  });

  const GROUP_PALS = {
    'Core Financial': PALETTE[4],
    'Expenses':       PALETTE[2],
    'Income':         PALETTE[3],
    'Operations':     PALETTE[0],
    'Inventory':      PALETTE[9],
  };

  return (
    <PageWrapperWide data-testid="detailed-reports-home">
      {/* Header */}
      <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
        <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 14 }}>
          <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#14b8a6,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(20,184,166,0.35)' }}>
            <FileText style={{ width: 20, height: 20, color: '#fff' }} />
          </div>
          <div>
            <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }}>
              Detailed Transaction Reports
            </h1>
            <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>
              Every field of every transaction · {catalog.reports?.length || 0} report types · Full line-item detail
            </p>
          </div>
        </div>
      </FloatCard>

      {/* Report groups */}
      {Object.entries(groups).map(([groupName, reports]) => {
        const gPal = GROUP_PALS[groupName] || PALETTE[0];
        return (
          <div key={groupName}>
            <SectionLabel text={groupName} />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 14 }}>
              {reports.map(rpt => {
                const meta = REPORT_META[rpt.id] || REPORT_META.bills;
                const pal  = PALETTE[meta.palIdx] || PALETTE[0];
                const Icon = meta.icon;
                return (
                  <FloatCard key={rpt.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow} onClick={() => openReport(rpt)}
                    data-testid={`detailed-card-${rpt.id}`}>
                    <div style={{ padding: '16px' }}>
                      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 12 }}>
                        <div style={{ width: 36, height: 36, borderRadius: 10, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 3px 8px rgba(${pal.shadow},0.25)` }}>
                          <Icon style={{ width: 16, height: 16, color: '#fff' }} />
                        </div>
                        <ChevronRight style={{ width: 14, height: 14, color: pal.accent }} />
                      </div>
                      <p style={{ fontSize: 13, fontWeight: 900, color: '#0f172a', margin: '0 0 4px' }}>{rpt.name}</p>
                      <p style={{ fontSize: 10, color: '#94a3b8', margin: 0, lineHeight: 1.5 }}>{rpt.description}</p>
                    </div>
                  </FloatCard>
                );
              })}
            </div>
          </div>
        );
      })}
    </PageWrapperWide>
  );
};

export default DetailedReportsPage;
