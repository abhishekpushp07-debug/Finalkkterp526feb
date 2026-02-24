import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  Truck, Building2, Users, CreditCard, TrendingUp,
  ArrowLeft, ChevronRight, Loader2, Filter, FileSpreadsheet, FileText
, BarChart3 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';
import { FloatCard, SectionLabel, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const ICONS = { suppliers: Truck, sites: Building2, people: Users, company: TrendingUp, payments: CreditCard };
const COLORS = { suppliers: 'from-orange-600 to-orange-800', sites: 'from-sky-600 to-sky-800', people: 'from-violet-600 to-violet-800', company: 'from-teal-600 to-teal-800', payments: 'from-rose-600 to-rose-800' };
const SECTION_PALS = { suppliers: PALETTE[2], sites: PALETTE[6], people: PALETTE[1], company: PALETTE[0], payments: PALETTE[4] };

// ── Multi Select with search ──
const MultiSelect = ({ label, options, value, onChange, placeholder = "All" }) => {
  const [search, setSearch] = useState('');
  const [open, setOpen] = useState(false);
  const filtered = options.filter(o => o.label.toLowerCase().includes(search.toLowerCase()));
  const selected = value || [];
  const allSelected = selected.length === 0;  // empty = "All"

  const toggle = (id) => {
    const next = selected.includes(id) ? selected.filter(v => v !== id) : [...selected, id];
    onChange(next);
  };

  const selectAll = () => onChange([]);  // empty array = all selected

  return (
    <div className="relative">
      <label className="text-xs text-slate-500 block mb-1">{label}</label>
      <button type="button" onClick={() => setOpen(!open)} className="w-full h-9 px-3 text-left text-sm border rounded-md bg-white flex items-center justify-between" data-testid={`filter-${label.toLowerCase().replace(/\s+/g,'-')}`}>
        <span className="truncate text-slate-700">{selected.length === 0 ? placeholder : `${selected.length} selected`}</span>
        <ChevronRight className={`w-3 h-3 text-slate-400 transition-transform ${open ? 'rotate-90' : ''}`} />
      </button>
      {open && (
        <div className="absolute z-50 mt-1 w-full bg-white border rounded-lg shadow-lg max-h-56 overflow-hidden">
          <div className="p-2 border-b"><Input className="h-7 text-xs" placeholder="Search..." value={search} onChange={e => setSearch(e.target.value)} /></div>
          <div className="overflow-y-auto max-h-44 p-1">
            {/* Select All */}
            <label className="flex items-center gap-2 px-2 py-1.5 hover:bg-teal-50 rounded cursor-pointer text-sm font-semibold text-teal-700">
              <input type="checkbox" checked={allSelected} onChange={selectAll} className="rounded border-slate-300 accent-teal-600" />
              <span>Select All</span>
            </label>
            {selected.length > 0 && <button onClick={() => onChange([])} className="text-xs text-sky-600 px-2 py-1 hover:bg-sky-50 w-full text-left rounded">Clear all</button>}
            {filtered.map(o => (
              <label key={o.value} className="flex items-center gap-2 px-2 py-1.5 hover:bg-slate-50 rounded cursor-pointer text-sm">
                <input type="checkbox" checked={selected.includes(o.value)} onChange={() => toggle(o.value)} className="rounded border-slate-300" />
                <span className="truncate">{o.label}</span>
              </label>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

// ── Tile ──
const Tile = ({ label, value, isCurrency = true }) => (
  <div style={{ background: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', borderRadius: 12, padding: '12px 14px', border: '1px solid rgba(13,148,136,0.15)' }} data-testid={`tile-${label}`}>
    <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>{label}</p>
    <p style={{ fontSize: 15, fontWeight: 900, color: '#0d9488', margin: 0, letterSpacing: '-0.02em' }}>{isCurrency ? formatCurrency(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p>
  </div>
);

// ── Report Table (unchecked = RED) ──
const ReportTable = ({ data, maxRows = 200 }) => {
  if (!data?.length) return <p className="text-sm text-slate-400 py-4 text-center">No data</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_'));
  const moneyKeys = new Set(['bills','paid','due','amount','received','net','unchecked','material','labour','subcontract','other','total','revenue','direct_cost','gross_profit','salary_paid','advance_given','advance_pending','bill','payment','due_after','principal','interest_due','remaining','bank_paid','cash_paid','total_paid','unchecked_paid','total_due','paid_period','remaining_due','largest','value','avg_rate','money_in','money_out','net_cash','office_expense','interest','net_profit','gp_pct','avg_payment','suppliers_due','labour_due','subcontract_due','total_due']);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="report-table">
        <thead><tr className="border-b border-slate-200 bg-slate-50">
          {keys.map(k => <th key={k} className="text-left py-2 px-3 text-xs font-semibold text-slate-500 uppercase whitespace-nowrap">{k.replace(/_/g, ' ')}</th>)}
        </tr></thead>
        <tbody>
          {data.slice(0, maxRows).map((row, i) => {
            const isUnchecked = row.status === 'unchecked' || row.checked === 'unchecked';
            return (
              <tr key={i} className={`border-b border-slate-100 ${isUnchecked ? 'bg-red-50 text-red-800' : 'hover:bg-slate-50'}`}>
                {keys.map(k => (
                  <td key={k} className={`py-2 px-3 whitespace-nowrap ${k === 'status' || k === 'checked' ? (row[k] === 'unchecked' ? 'font-bold text-red-600' : 'text-green-700') : ''}`}>
                    {typeof row[k] === 'number' ? (moneyKeys.has(k) ? formatCurrency(row[k]) : row[k].toLocaleString('en-IN')) : String(row[k] ?? '')}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
      {data.length > maxRows && <p className="text-xs text-slate-400 mt-2 px-3">Showing {maxRows} of {data.length}</p>}
    </div>
  );
};

// ══════════════════════════════════════════════════════
// MAIN COMPONENT
// ══════════════════════════════════════════════════════
const SimpleReportsPage = () => {
  const { user } = useAuth();
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [section, setSection] = useState(null);
  const [report, setReport] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showAllKpis, setShowAllKpis] = useState(false);
  const [parties, setParties] = useState([]);
  const [items, setItems] = useState([]);
  const [banks, setBanks] = useState([]);
  const [paymentTypes, setPaymentTypes] = useState([]);

  // Filters state
  const [filters, setFilters] = useState({
    date_from: '', date_to: '',
    site_ids: [], supplier_ids: [], party_ids: [], item_ids: [],
    party_type: [], payment_types: [], bank_ids: [],
    checked: 'all', limit: 50
  });

  useEffect(() => {
    api.get('/api/simple-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load'));
    api.get('/api/parties').then(r => setParties(r.data?.parties || [])).catch(() => {});
    api.get('/api/items').then(r => setItems(r.data?.items || [])).catch(() => {});
    api.get('/api/bank-accounts').then(r => setBanks(r.data?.accounts || [])).catch(() => {});
    api.get('/api/payment-types').then(r => setPaymentTypes(r.data?.payment_types || [])).catch(() => {});
  }, []);

  const loadReport = useCallback(async (rpt) => {
    if (!rpt) return;
    setLoading(true); setReportData(null);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      if (filters.site_ids.length) params.site_ids = filters.site_ids.join(',');
      if (filters.supplier_ids.length) params.supplier_ids = filters.supplier_ids.join(',');
      if (filters.party_ids.length) params.party_ids = filters.party_ids.join(',');
      if (filters.item_ids.length) params.item_ids = filters.item_ids.join(',');
      if (filters.party_type.length) params.party_type = filters.party_type.join(',');
      if (filters.payment_types.length) params.payment_types = filters.payment_types.join(',');
      if (filters.bank_ids.length) params.bank_ids = filters.bank_ids.join(',');
      if (filters.checked !== 'all') params.checked = filters.checked;
      if (filters.limit !== 50) params.limit = filters.limit;
      const res = await api.get(`/api/simple-reports${rpt.endpoint}`, { params });
      setReportData(res.data);
    } catch { toast.error('Failed to load report'); }
    finally { setLoading(false); }
  }, [filters]);

  const openReport = (sec, rpt) => { setSection(sec); setReport(rpt); setFilters(f => ({...f, site_ids: [], supplier_ids: [], party_ids: [], item_ids: [], party_type: [], payment_types: [], bank_ids: [], checked: 'all'})); setTimeout(() => loadReport(rpt), 0); };

  const handleExport = async (format) => {
    if (!reportData || !report) return;
    try {
      const res = await api.post('/api/export/report', { report_name: report.name, data: reportData, format }, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a'); a.href = url;
      a.download = `${report.name.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0,10)}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click(); window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.toUpperCase()}`);
    } catch { toast.error('Export failed'); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { if (report) loadReport(report); }, []);

  const siteOptions = (sites || []).map(s => ({ value: s.id, label: s.name }));
  const supplierOptions = parties.filter(p => ['supplier','subcontractor','labour_contractor'].includes(p.party_type)).map(p => ({ value: p.id, label: p.name }));
  const partyOptions = parties.map(p => ({ value: p.id, label: `${p.name} (${(p.party_type||'').replace('_',' ')})` }));
  const itemOptions = items.map(i => ({ value: i.id, label: i.name }));
  const bankOptions = banks.map(b => ({ value: b.id, label: `${b.bank_name} - ${(b.account_no||'').slice(-4)}` }));
  const ptOptions = paymentTypes.map(p => ({ value: p.code, label: p.name }));
  const partyTypeOpts = [{ value: 'supplier', label: 'Supplier' }, { value: 'subcontractor', label: 'Subcontractor' }, { value: 'labour_contractor', label: 'Labour' }, { value: 'staff', label: 'Staff' }, { value: 'lender', label: 'Lender' }];

  // Section-specific filters
  const getFiltersForSection = () => {
    if (!section) return null;
    const sid = section.id;
    const common = (
      <>
        <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-36" value={filters.date_from} onChange={e => setFilters(f => ({...f, date_from: e.target.value}))} /></div>
        <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-36" value={filters.date_to} onChange={e => setFilters(f => ({...f, date_to: e.target.value}))} /></div>
      </>
    );
    const siteFilter = <MultiSelect label="Sites" options={siteOptions} value={filters.site_ids} onChange={v => setFilters(f => ({...f, site_ids: v}))} />;
    const checkedFilter = (
      <div>
        <label className="text-xs text-slate-500 block mb-1">Status</label>
        <Select value={filters.checked} onValueChange={v => setFilters(f => ({...f, checked: v}))}>
          <SelectTrigger className="h-9 w-32"><SelectValue /></SelectTrigger>
          <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="checked">Checked</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem></SelectContent>
        </Select>
      </div>
    );

    if (sid === 'suppliers') return <>{common}{siteFilter}<MultiSelect label="Suppliers" options={supplierOptions} value={filters.supplier_ids} onChange={v => setFilters(f => ({...f, supplier_ids: v}))} /><MultiSelect label="Items" options={itemOptions} value={filters.item_ids} onChange={v => setFilters(f => ({...f, item_ids: v}))} />{checkedFilter}</>;
    if (sid === 'sites') return <>{common}{siteFilter}<MultiSelect label="Items" options={itemOptions} value={filters.item_ids} onChange={v => setFilters(f => ({...f, item_ids: v}))} />{checkedFilter}</>;
    if (sid === 'people') return <>{common}<MultiSelect label="Party Type" options={partyTypeOpts} value={filters.party_type} onChange={v => setFilters(f => ({...f, party_type: v}))} /><MultiSelect label="Parties" options={partyOptions} value={filters.party_ids} onChange={v => setFilters(f => ({...f, party_ids: v}))} />{siteFilter}{checkedFilter}</>;
    if (sid === 'company') return <>{common}{siteFilter}{checkedFilter}</>;
    if (sid === 'payments') return <>{common}{siteFilter}<MultiSelect label="Payment Types" options={ptOptions} value={filters.payment_types} onChange={v => setFilters(f => ({...f, payment_types: v}))} /><MultiSelect label="Party Types" options={partyTypeOpts} value={filters.party_type} onChange={v => setFilters(f => ({...f, party_type: v}))} /><MultiSelect label="Parties" options={partyOptions} value={filters.party_ids} onChange={v => setFilters(f => ({...f, party_ids: v}))} /><MultiSelect label="Banks" options={bankOptions} value={filters.bank_ids} onChange={v => setFilters(f => ({...f, bank_ids: v}))} />{checkedFilter}{report?.id === 'recent' && (
        <div><label className="text-xs text-slate-500 block mb-1">Show</label>
          <Select value={String(filters.limit)} onValueChange={v => setFilters(f => ({...f, limit: parseInt(v)}))}>
            <SelectTrigger className="h-9 w-24"><SelectValue /></SelectTrigger>
            <SelectContent><SelectItem value="50">50</SelectItem><SelectItem value="100">100</SelectItem><SelectItem value="200">200</SelectItem><SelectItem value="500">500</SelectItem></SelectContent>
          </Select>
        </div>
      )}</>;
    return common;
  };

  // ── Report Detail ──
  if (report && section) {
    const Icon = ICONS[section.id] || TrendingUp;
    const pal = SECTION_PALS[section.id] || PALETTE[0];
    return (
      <ReportShell title="Simple Reports" palette={PALETTE[0]} breadcrumbs={['Reports', 'Simple Reports']} icon={BarChart3} data-testid="simple-report-detail">
        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={pal.accent} shadow={pal.shadow}>
          <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <button onClick={() => { setReport(null); setReportData(null); }} style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }} data-testid="back-btn"><ArrowLeft style={{ width: 15, height: 15, color: '#64748b' }} /></button>
              <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 14px rgba(${pal.shadow},0.3)` }}>
                <Icon style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{report.name}</h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{section.name}</p>
              </div>
            </div>
            {reportData && (
              <div style={{ display: 'flex', gap: 8 }}>
                <button onClick={() => handleExport('excel')} data-testid="export-excel-btn" style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 10, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.25)' }}>
                  <FileSpreadsheet style={{ width: 13, height: 13 }} />Excel
                </button>
                <button onClick={() => handleExport('pdf')} data-testid="export-pdf-btn" style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 10, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.25)' }}>
                  <FileText style={{ width: 13, height: 13 }} />PDF
                </button>
              </div>
            )}
          </div>
        </FloatCard>

        {/* ReportFilterPanel — Site (global across all sections) + Date + section-specific extras */}
        <ReportFilterPanel
          sites={sites || []}
          selectedSites={filters.site_ids}
          onSitesChange={v => setFilters(f => ({...f, site_ids: v}))}
          showParty={false}
          showDate={true}
          dateFrom={filters.date_from || ''}
          dateTo={filters.date_to || ''}
          onDateFromChange={v => setFilters(f => ({...f, date_from: v}))}
          onDateToChange={v => setFilters(f => ({...f, date_to: v}))}
          onApply={() => loadReport(report)}
          palette={pal}
          testId="simple-report-filter-panel"
          extraFilters={
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }}>
              {getFiltersForSection()}
            </div>
          }
        />

        {loading ? (
          <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}>
            <Loader2 style={{ width: 28, height: 28, color: pal.accent, animation: 'spin 1s linear infinite' }} />
          </div>
        ) : reportData ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {/* 40-Point Analysis + Site Table (special layout) */}
            {reportData.kpis ? (
              <>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <span style={{ fontSize: 9, fontWeight: 800, padding: '3px 10px', borderRadius: 20, background: 'rgba(13,148,136,0.08)', color: '#0d9488' }}>Period: {reportData.period?.from} → {reportData.period?.to}</span>
                  <span style={{ fontSize: 9, fontWeight: 800, padding: '3px 10px', borderRadius: 20, background: 'rgba(37,99,235,0.08)', color: '#2563eb' }}>{reportData.site_count} Sites</span>
                </div>

                {/* Part A: 40 KPIs */}
                <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
                  <div style={{ padding: '14px 16px 10px', borderBottom: '1px solid rgba(13,148,136,0.08)' }}>
                    <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: 0 }}>Part A · 40-Point Company Analysis</p>
                  </div>
                  <div style={{ padding: '14px 16px' }}>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 10 }}>
                      {(showAllKpis ? reportData.kpis : reportData.kpis.slice(0, 8)).map((k, ki) => {
                        const kPal = PALETTE[ki % PALETTE.length];
                        const valColor = k.type === 'currency' && k.value < 0 ? '#dc2626' : kPal.accent;
                        const displayVal = k.type === 'currency' ? `₹${Math.abs(k.value||0).toLocaleString('en-IN',{maximumFractionDigits:0})}${k.value<0?' (-)':''}` : k.type === 'percent' ? `${k.value}%` : String(k.value);
                        return (
                          <div key={k.no} style={{ background: kPal.bg, borderRadius: 12, padding: '10px 12px', border: `1px solid rgba(${kPal.shadow},0.15)` }} data-testid={`kpi-${k.no}`}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 }}>
                              <p style={{ fontSize: 10, color: '#64748b', margin: 0, lineHeight: 1.4, flex: 1 }}>{k.label}</p>
                              <span style={{ fontSize: 9, fontWeight: 900, padding: '1px 5px', borderRadius: 5, background: kPal.accent, color: '#fff', flexShrink: 0, marginLeft: 4 }}>#{k.no}</span>
                            </div>
                            <p style={{ fontSize: 14, fontWeight: 900, color: valColor, margin: 0, letterSpacing: '-0.02em' }}>{displayVal}</p>
                          </div>
                        );
                      })}
                    </div>
                    {reportData.kpis.length > 8 && (
                      <button type="button" onClick={() => setShowAllKpis(!showAllKpis)}
                        style={{ width: '100%', textAlign: 'center', marginTop: 12, padding: '8px', fontSize: 11, fontWeight: 700, color: '#0d9488', background: 'rgba(13,148,136,0.06)', borderRadius: 8, border: 'none', cursor: 'pointer' }} data-testid="kpi-view-more">
                        {showAllKpis ? `Show Less` : `View More (${reportData.kpis.length - 8} more KPIs)`}
                      </button>
                    )}
                  </div>
                </FloatCard>

                {/* Part B: Site Summary Table */}
                <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#1e1b4b" shadow="30,27,75">
                  <div style={{ padding: '14px 16px 10px', borderBottom: '1px solid rgba(30,27,75,0.08)' }}>
                    <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: 0 }}>Part B · Site Summary (12-Column)</p>
                  </div>
                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', fontSize: 11, borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ background: 'linear-gradient(135deg,#1e1b4b,#312e81)' }}>
                          {['#','Site','Bill Value','Pmts/Parties','Other Cost','Transfer Net','Total Cost','Gross Received','Income/Src','Cheque Recv','Retention','Status'].map((h, i) => (
                            <th key={i} style={{ padding: '8px 10px', fontSize: 8, fontWeight: 900, color: 'rgba(255,255,255,0.85)', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: i > 1 ? 'right' : 'left', whiteSpace: 'nowrap', borderBottom: '2px solid rgba(255,255,255,0.1)' }}>{h}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {reportData.site_table?.map((s, i) => {
                          const tn = s.transfer_net_effect || 0;
                          const totalCost = (s.total_bill_value||0)+(s.non_supplier_cost||0)+(s.other_cost||0);
                          const income = (s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
                          const status = income - (totalCost+(tn<0?Math.abs(tn):0));
                          return (
                            <tr key={s.site_id} style={{ background: s.is_office ? 'rgba(217,119,6,0.04)' : i % 2 === 0 ? '#fff' : 'rgba(13,148,136,0.02)', borderBottom: '1px solid rgba(13,148,136,0.06)' }}>
                              <td style={{ padding: '8px 10px', color: '#94a3b8', fontWeight: 600 }}>{s.sl_no}</td>
                              <td style={{ padding: '8px 10px', fontWeight: 700, color: '#0f172a' }}>{s.site_name}{s.is_office && <span style={{ marginLeft: 4, fontSize: 8, padding: '1px 5px', background: 'rgba(217,119,6,0.15)', color: '#d97706', borderRadius: 4 }}>Office</span>}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatCurrency(s.total_bill_value)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatCurrency(s.non_supplier_cost)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', color: '#d97706' }}>{formatCurrency(s.other_cost)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 700, color: tn > 0 ? '#059669' : tn < 0 ? '#dc2626' : '#94a3b8' }}>{formatCurrency(tn)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 700 }}>{formatCurrency(totalCost)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatCurrency(s.gross_received)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', color: '#059669' }}>{formatCurrency(s.income_from_source)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatCurrency(s.cheque_received)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatCurrency(s.retention_money||0)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right' }}><span style={{ fontSize: 10, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: status >= 0 ? 'rgba(5,150,105,0.1)' : 'rgba(220,38,38,0.1)', color: status >= 0 ? '#059669' : '#dc2626' }}>{formatCurrency(status)}</span></td>
                            </tr>
                          );
                        })}
                        {reportData.grand_totals && (() => {
                          const g = reportData.grand_totals;
                          const gtn = g.transfer_net_effect || 0;
                          const gTotalCost = (g.total_bill_value||0)+(g.non_supplier_cost||0)+(g.other_cost||0);
                          const gIncome = (g.cheque_received||0)+(g.income_from_source||0)+(gtn>0?gtn:0);
                          const gStatus = gIncome - (gTotalCost+(gtn<0?Math.abs(gtn):0));
                          return (
                            <tr style={{ background: 'linear-gradient(135deg,#1e1b4b,#312e81)', borderTop: '2px solid rgba(255,255,255,0.1)' }}>
                              <td style={{ padding: '9px 10px', color: 'rgba(255,255,255,0.5)', fontWeight: 900, fontSize: 8 }} colSpan="2">GRAND TOTAL</td>
                              {[g.total_bill_value,g.non_supplier_cost,g.other_cost,gtn,gTotalCost,g.gross_received,g.income_from_source,g.cheque_received,g.retention_money||0].map((v,i) => (
                                <td key={i} style={{ padding: '9px 10px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, fontSize: 11, color: i===3?(v>0?'#6ee7b7':v<0?'#fca5a5':'rgba(255,255,255,0.6)'):'#fff' }}>{formatCurrency(v)}</td>
                              ))}
                              <td style={{ padding: '9px 10px', textAlign: 'right' }}><span style={{ fontSize: 10, fontWeight: 900, padding: '2px 8px', borderRadius: 20, background: gStatus >= 0 ? 'rgba(52,211,153,0.2)' : 'rgba(248,113,113,0.2)', color: gStatus >= 0 ? '#6ee7b7' : '#fca5a5' }}>{formatCurrency(gStatus)}</span></td>
                            </tr>
                          );
                        })()}
                      </tbody>
                    </table>
                  </div>
                </FloatCard>
              </>
            ) : (
              <>
                {/* Standard tiles + table rendering */}
                {reportData.tiles && (
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))', gap: 10 }}>
                    {Object.entries(reportData.tiles).map(([k, v], ti) => {
                      const tPal = PALETTE[ti % PALETTE.length];
                      const isCur = typeof v === 'number' && !k.includes('count') && !k.includes('days') && !k.includes('pct');
                      return (
                        <FloatCard key={k} bg={tPal.bg} accent={tPal.accent} shadow={tPal.shadow} data-testid={`tile-${k}`}>
                          <div style={{ padding: '12px 14px' }}>
                            <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px' }}>{k.replace(/_/g, ' ')}</p>
                            <p style={{ fontSize: 15, fontWeight: 900, color: tPal.accent, margin: 0, letterSpacing: '-0.02em' }}>{isCur ? formatCurrency(v||0) : (typeof v === 'number' ? v.toLocaleString('en-IN') : v)}</p>
                          </div>
                        </FloatCard>
                      );
                    })}
                  </div>
                )}
                {reportData.table && (
                  <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
                    <div style={{ overflowX: 'auto' }}><ReportTable data={reportData.table} /></div>
                  </FloatCard>
                )}
              </>
            )}
          </div>
        ) : null}
      </ReportShell>
    );
  }

  // ── Section Detail ──
  if (section) {
    const Icon = ICONS[section.id] || TrendingUp;
    const pal = SECTION_PALS[section.id] || PALETTE[0];
    return (
      <ReportShell title="Simple Reports" palette={PALETTE[0]} breadcrumbs={['Reports', 'Simple Reports']} icon={BarChart3} data-testid="simple-section-detail">
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={pal.accent} shadow={pal.shadow}>
          <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
            <button onClick={() => setSection(null)} style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }}><ArrowLeft style={{ width: 15, height: 15, color: '#64748b' }} /></button>
            <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 14px rgba(${pal.shadow},0.3)` }}>
              <Icon style={{ width: 18, height: 18, color: '#fff' }} />
            </div>
            <div>
              <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>{section.name}</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{section.reports.length} reports available</p>
            </div>
          </div>
        </FloatCard>
        <SectionLabel text="Available Reports" />
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 12 }}>
          {section.reports.map((r, ri) => {
            const rPal = PALETTE[ri % PALETTE.length];
            return (
              <FloatCard key={r.id} bg={rPal.bg} accent={rPal.accent} shadow={rPal.shadow} onClick={() => openReport(section, r)}
                data-testid={`report-${r.id}`}>
                <div style={{ padding: '14px 16px' }}>
                  <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: '0 0 4px', lineHeight: 1.4 }}>{r.name}</p>
                  {r.description && <p style={{ fontSize: 9, color: '#94a3b8', margin: 0, lineHeight: 1.4 }}>{r.description}</p>}
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', marginTop: 10, gap: 4 }}>
                    <span style={{ fontSize: 9, fontWeight: 700, color: rPal.accent }}>Open</span>
                    <ChevronRight style={{ width: 12, height: 12, color: rPal.accent }} />
                  </div>
                </div>
              </FloatCard>
            );
          })}
        </div>
      </ReportShell>
    );
  }

  // ── Home ──
  if (!catalog) return <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: '#0d9488', animation: 'spin 1s linear infinite' }} /></div>;

  return (
    <ReportShell title="Simple Reports" palette={PALETTE[0]} breadcrumbs={['Reports', 'Simple Reports']} icon={BarChart3} data-testid="simple-reports-home">
      {/* Header */}
      <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
        <div style={{ padding: '20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#14b8a6,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(20,184,166,0.35)' }}>
              <TrendingUp style={{ width: 20, height: 20, color: '#fff' }} />
            </div>
            <div>
              <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }}>Quick Reports</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>Simple, fast reports for day-to-day insights</p>
            </div>
          </div>
        </div>
      </FloatCard>
      <SectionLabel text="Report Categories" />
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 14 }}>
        {catalog.sections.map((sec, si) => {
          const Icon = ICONS[sec.id] || TrendingUp;
          const pal = SECTION_PALS[sec.id] || PALETTE[si % PALETTE.length];
          return (
            <FloatCard key={sec.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow} onClick={() => setSection(sec)}
              data-testid={`section-${sec.id}`}>
              <div style={{ padding: '16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                  <div style={{ width: 38, height: 38, borderRadius: 10, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 10px rgba(${pal.shadow},0.25)` }}>
                    <Icon style={{ width: 18, height: 18, color: '#fff' }} />
                  </div>
                  <span style={{ fontSize: 22, fontWeight: 900, color: pal.accent, letterSpacing: '-0.03em' }}>{sec.reports.length}</span>
                </div>
                <h2 style={{ fontSize: 13, fontWeight: 900, color: '#0f172a', margin: '0 0 8px' }}>{sec.name}</h2>
                {sec.reports.slice(0, 3).map(r => <p key={r.id} style={{ fontSize: 10, color: '#64748b', margin: '0 0 3px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.name}</p>)}
                {sec.reports.length > 3 && <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0' }}>+{sec.reports.length - 3} more</p>}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', marginTop: 12, gap: 4 }}>
                  <span style={{ fontSize: 11, fontWeight: 700, color: pal.accent }}>View All</span>
                  <ChevronRight style={{ width: 13, height: 13, color: pal.accent }} />
                </div>
              </div>
            </FloatCard>
          );
        })}
      </div>
    </ReportShell>
  );
};

export default SimpleReportsPage;
