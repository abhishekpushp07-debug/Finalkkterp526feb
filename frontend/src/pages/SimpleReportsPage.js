import { formatReportMoney } from '../services/reportMoney';
import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { Link } from 'react-router-dom';
import { useSite, useInactiveSites } from '../context/SiteContext';
import { InactiveChip, InactiveHeadingRow, SegmentSubtotalRow, useSiteSegment } from '../components/reports/InactiveSegment';
import { segmentRows, siteCellKey } from '../components/reports/siteSegments';
import { partyTypeAPI } from '../services/api';
import {
  Truck, Building2, Users, CreditCard, TrendingUp,
  ChevronRight, Loader2, Filter, FileSpreadsheet, FileText
, BarChart3 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, SectionLabel, PageWrapperWide, PALETTE } from '../components/Theme.jsx';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { searchItemOptions, partySearcher } from '../components/masters/masterSearch';
import { SupplierReportResult } from '../components/reports/SupplierReportResult';
import { SourcePositionReport } from '../components/reports/SourcePositionReport';
import { StaffSalaryAdvanceResult } from '../components/reports/StaffSalaryAdvanceResult';
import { SectionReportView } from '../components/reports/SectionReportView';
import { registerView } from '../components/reports/registerReportConfig';
import { FinanceReportsSection } from '../components/reports/FinanceReportsSection';
import { ProfitReportsSection } from '../components/reports/ProfitReportsSection';
import { ProgressReportsSection } from '../components/reports/ProgressReportsSection';
import { ControlReportsSection } from '../components/reports/ControlReportsSection';
import { useOpenParam } from '../hooks/useOpenParam';
import { todayIST } from '../utils/istDate';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });

const SourceReportLinks = () => {
  const { hasPermission } = useAuth();
  return <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 my-5" data-testid="source-report-links">{[['site-cost','site_cost','Purchase & fuel allocation']].filter(([,key]) => hasPermission(`reports.${key}.view`)).map(([path, key, title]) => <Link key={key} data-testid={`open-source-report-${path}`} to={`/reports/${path}`} className="flex items-center justify-between gap-3 border-y p-4 text-sm font-semibold text-teal-800 hover:bg-teal-50 transition-colors">{title}<ChevronRight size={16} /></Link>)}</div>;
};
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const ICONS = { suppliers: Truck, sites: Building2, people: Users, company: TrendingUp, payments: CreditCard };
const COLORS = { suppliers: 'from-orange-600 to-orange-800', sites: 'from-sky-600 to-sky-800', people: 'from-violet-600 to-violet-800', company: 'from-teal-600 to-teal-800', payments: 'from-rose-600 to-rose-800' };
const SECTION_PALS = { suppliers: PALETTE[2], sites: PALETTE[6], people: PALETTE[1], company: PALETTE[0], payments: PALETTE[4] };

// ── Helper: Labeled MultiSelectDropdown for sub-report filters ──
const MSD = ({ label, options, value, onChange, testId, placeholder = "All", onSearch }) => (
  <div style={{ minWidth: 160 }}>
    <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>{label}</label>
    <MultiSelectDropdown options={options} selected={value || []} onChange={onChange} onSearch={onSearch} placeholder={`All ${placeholder}`} allLabel={`All ${placeholder}`} data-testid={testId || `filter-${label.toLowerCase().replace(/\s+/g, '-')}`} />
  </div>
);
// Typing in a filter searches the whole master list, not only the first page.
const searchSuppliers = partySearcher({ types: ['supplier', 'subcontractor', 'labour_contractor'] });
const searchParties = partySearcher({ withType: true });

// ── Tile ──
const Tile = ({ label, value, isCurrency = true }) => (
  <div style={{ background: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', borderRadius: 12, padding: '12px 14px', border: '1px solid rgba(13,148,136,0.15)' }} data-testid={`tile-${label}`}>
    <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>{label}</p>
    <p style={{ fontSize: 15, fontWeight: 900, color: '#0d9488', margin: 0, letterSpacing: '-0.02em' }}>{isCurrency ? formatReportMoney(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p>
  </div>
);

// ── Report Table (unchecked = RED) ──
const ReportTable = ({ data: given, maxRows = 200, countsOnly = false }) => {
  const seg = useSiteSegment(null, given);
  const data = seg ? seg.rows : given;
  if (!data?.length) return <p className="text-sm text-slate-400 py-4 text-center">No data</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_') && k !== 'id' && !k.endsWith('_id'));
  const siteKey = siteCellKey(keys);
  const moneyKeys = new Set(['bills','paid','due','amount','received','net','unchecked','material','labour','subcontract','other','total','revenue','direct_cost','gross_profit','salary_paid','advance_given','advance_pending','bill','payment','due_after','principal','interest_due','remaining','bank_paid','cash_paid','total_paid','unchecked_paid','total_due','paid_period','remaining_due','largest','value','avg_rate','money_in','money_out','net_cash','office_expense','interest','net_profit','gp_pct','avg_payment','suppliers_due','labour_due','subcontract_due','total_due','other_due','payable_now','held_retention','withholding_due','unapplied_advance']);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="report-table">
        <thead><tr className="border-b border-slate-200 bg-slate-50">
          {keys.map(k => <th key={k} className="text-left py-2 px-3 text-xs font-semibold text-slate-500 uppercase whitespace-nowrap">{k.replace(/_/g, ' ')}</th>)}
        </tr></thead>
        <tbody>
          {data.slice(0, maxRows).map((row, i) => {
            const isUnchecked = row.status === 'unchecked' || row.checked === 'unchecked';
            const off = seg && i >= seg.split;
            const amount = (k, v) => (moneyKeys.has(k) && !countsOnly ? formatReportMoney(v) : v.toLocaleString('en-IN'));
            return (
              <React.Fragment key={i}>
              {seg && i === seg.split && <>{seg.split > 0 && <SegmentSubtotalRow label={seg.activeLabel} rows={data.slice(0, seg.split)} keys={keys} format={amount} testId="report-table-active-total" />}
                <InactiveHeadingRow colSpan={keys.length} testId="report-table-inactive-heading" /></>}
              <tr data-site-status={seg ? (off ? 'inactive' : 'active') : undefined} className={`border-b border-slate-100 ${isUnchecked ? 'bg-red-50 text-red-800' : 'hover:bg-slate-50'}`}>
                {keys.map(k => (
                  <td key={k} className={`py-2 px-3 whitespace-nowrap ${k === 'status' || k === 'checked' ? (row[k] === 'unchecked' ? 'font-bold text-red-600' : 'text-green-700') : ''}`}>
                    {typeof row[k] === 'number' ? amount(k, row[k]) : String(row[k] ?? '')}{off && k === siteKey && <InactiveChip status="inactive" testId={`report-table-inactive-chip-${i}`} />}
                  </td>
                ))}
              </tr>
              {seg && seg.split > 0 && i === data.length - 1 && <SegmentSubtotalRow label="Inactive sites" rows={data.slice(seg.split)} keys={keys} format={amount} testId="report-table-inactive-total" />}
              </React.Fragment>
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
  const inactiveSites = useInactiveSites();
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
  const [dynPartyTypes, setDynPartyTypes] = useState([]);

  // Filters state
  const [filters, setFilters] = useState({
    date_from: '', date_to: '',
    site_ids: [], supplier_ids: [], party_ids: [], item_ids: [],
    party_type: [], payment_types: [], bank_ids: [],
    checked: 'all', limit: 50
  });

  useEffect(() => {
    api.get('/api/simple-reports/catalog').then(r => setCatalog(r.data)).catch(() => toast.error('Failed to load'));
    api.get('/api/parties', { params: { limit: 200 } }).then(r => setParties(r.data?.data || r.data?.parties || [])).catch(() => {});
    api.get('/api/items', { params: { limit: 200 } }).then(r => setItems(r.data?.data || r.data?.items || [])).catch(() => {});
    api.get('/api/bank-accounts').then(r => setBanks(r.data?.accounts || [])).catch(() => {});
    api.get('/api/payment-types').then(r => setPaymentTypes(r.data?.payment_types || [])).catch(() => {});
    partyTypeAPI.list().then(r => setDynPartyTypes(r.data?.party_types || [])).catch(() => {});
  }, []);

  const loadReport = useCallback(async (rpt, appliedFilters) => {
    if (!rpt) return;
    const selected = appliedFilters || filters;
    setLoading(true); setReportData(null);
    try {
      const params = {};
      if (selected.date_from) params.date_from = selected.date_from;
      if (selected.date_to) params.date_to = selected.date_to;
      if (selected.site_ids.length) params.site_ids = selected.site_ids.join(',');
      if (selected.supplier_ids.length) params.supplier_ids = selected.supplier_ids.join(',');
      if (selected.party_ids.length) params.party_ids = selected.party_ids.join(',');
      if (selected.item_ids.length) params.item_ids = selected.item_ids.join(',');
      if (selected.party_type.length) params.party_type = params.party_types = selected.party_type.join(',');
      if (selected.payment_types.length) params.payment_types = selected.payment_types.join(',');
      if (selected.bank_ids.length) params.bank_ids = selected.bank_ids.join(',');
      if (selected.checked !== 'all') params.checked = selected.checked;
      if (selected.limit !== 50) params.limit = selected.limit;
      const res = await api.get(`/api/simple-reports${rpt.endpoint}`, { params });
      setReportData(res.data);
    } catch (error) { toast.error(error.response?.data?.detail || 'Failed to load report'); }
    finally { setLoading(false); }
  }, [filters]);

  const openReport = (sec, rpt) => {
    const fresh = {...filters, site_ids: [], supplier_ids: [], party_ids: [], item_ids: [], party_type: [], payment_types: [], bank_ids: [], checked: 'all'};
    setSection(sec); setReport(rpt); setFilters(fresh); loadReport(rpt, fresh);
  };
  useOpenParam(catalog, id => {
    const [sid, rid] = id.split('/');
    const sec = catalog.sections.find(s => s.id === sid);
    const rpt = sec?.reports.find(r => r.id === rid);
    if (rpt) openReport(sec, rpt);
  });

  const handleExport = async (format) => {
    if (!reportData || !report) return;
    try {
      const res = await api.post('/api/export/report', { report_name: report.name, data: reportData, format }, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a'); a.href = url;
      a.download = `${report.name.replace(/\s+/g, '_')}_${todayIST()}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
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
  const partyTypeOpts = dynPartyTypes.map(pt => ({ value: pt.code, label: pt.label }));

  // Section-specific EXTRA filters (site + date handled by ReportFilterPanel above)
  const getFiltersForSection = () => {
    if (!section) return null;
    const sid = section.id;
    const hidden = new Set(report?.hidden_filters || []);
    const checkedFilter = hidden.has('checked') ? null : (
      <div style={{ minWidth: 130 }}>
        <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Status</label>
        <Select value={filters.checked} onValueChange={v => setFilters(f => ({...f, checked: v}))}>
          <SelectTrigger className="h-9 w-32" data-testid="filter-checked"><SelectValue /></SelectTrigger>
          <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="checked">Checked</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem></SelectContent>
        </Select>
      </div>
    );
    if (sid === 'suppliers') return <><MSD label="Suppliers" options={supplierOptions} onSearch={searchSuppliers} value={filters.supplier_ids} onChange={v => setFilters(f => ({...f, supplier_ids: v}))} testId="filter-suppliers" placeholder="Suppliers" />{!hidden.has('items') && <MSD label="Items" options={itemOptions} onSearch={searchItemOptions} value={filters.item_ids} onChange={v => setFilters(f => ({...f, item_ids: v}))} testId="filter-items" placeholder="Items" />}{checkedFilter}</>;
    if (sid === 'sites') return <>{!hidden.has('items') && <MSD label="Items" options={itemOptions} onSearch={searchItemOptions} value={filters.item_ids} onChange={v => setFilters(f => ({...f, item_ids: v}))} testId="filter-items-sites" placeholder="Items" />}{checkedFilter}</>;
    if (sid === 'people') return <>{!hidden.has('party_type') && <MSD label="Party Type" options={partyTypeOpts} value={filters.party_type} onChange={v => setFilters(f => ({...f, party_type: v}))} testId="filter-party-type" placeholder="Party Types" />}<MSD label="Parties" options={partyOptions} onSearch={searchParties} value={filters.party_ids} onChange={v => setFilters(f => ({...f, party_ids: v}))} testId="filter-parties" placeholder="Parties" />{checkedFilter}</>;
    if (sid === 'company') return <>{checkedFilter}</>;
    if (sid === 'payments') return <>
      <MSD label="Payment Types" options={ptOptions} value={filters.payment_types} onChange={v => setFilters(f => ({...f, payment_types: v}))} testId="filter-payment-types" placeholder="Payment Types" />
      <MSD label="Party Types" options={partyTypeOpts} value={filters.party_type} onChange={v => setFilters(f => ({...f, party_type: v}))} testId="filter-party-types" placeholder="Party Types" />
      <MSD label="Parties" options={partyOptions} onSearch={searchParties} value={filters.party_ids} onChange={v => setFilters(f => ({...f, party_ids: v}))} testId="filter-parties-pay" placeholder="Parties" />
      <MSD label="Banks" options={bankOptions} value={filters.bank_ids} onChange={v => setFilters(f => ({...f, bank_ids: v}))} testId="filter-banks" placeholder="Banks" />
      {checkedFilter}
      {report?.id === 'recent' && (
        <div style={{ minWidth: 100 }}>
          <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Show</label>
          <Select value={String(filters.limit)} onValueChange={v => setFilters(f => ({...f, limit: parseInt(v)}))}>
            <SelectTrigger className="h-9 w-24"><SelectValue /></SelectTrigger>
            <SelectContent><SelectItem value="50">50</SelectItem><SelectItem value="100">100</SelectItem><SelectItem value="200">200</SelectItem><SelectItem value="500">500</SelectItem></SelectContent>
          </Select>
        </div>
      )}
    </>;
    return null;
  };

  // ── Report Detail ──
  if (report && section) {
    const Icon = ICONS[section.id] || TrendingUp;
    const pal = SECTION_PALS[section.id] || PALETTE[0];
    return (
      <ReportShell inset wide={Boolean(registerView(reportData))} title="Simple Reports" palette={PALETTE[0]} breadcrumbs={['Reports', 'Simple Reports', section.name]} icon={BarChart3} onBack={() => { setReport(null); setReportData(null); }} data-testid="simple-report-detail">
        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent={pal.accent} shadow={pal.shadow}>
          <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 40, height: 40, borderRadius: 12, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 14px rgba(${pal.shadow},0.3)` }}>
                <Icon style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{report.name}</h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{section.name}</p>
              </div>
            </div>
            {reportData && !registerView(reportData) && (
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
          selectedParty={(filters.party_ids && filters.party_ids.length === 1) ? filters.party_ids[0] : ''}
          onPartyChange={v => setFilters(f => ({...f, party_ids: v ? [v] : []}))}
          partyLabel={section?.id === 'payments' ? 'Party / Supplier' : 'Party'}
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
            {registerView(reportData) ? <SectionReportView key={JSON.stringify(reportData.period) + report.id} view={registerView(reportData)} data={reportData} prefix="register" /> : reportData.report_contract === 'source-positions-v165' ? <SourcePositionReport key={JSON.stringify(reportData.period)} data={reportData} /> : reportData.report_name === 'Staff Salary & Advance' ? <StaffSalaryAdvanceResult key={JSON.stringify(reportData.period)} data={reportData} /> : reportData.basis === 'supplier-settlement-v164' ? <SupplierReportResult key={JSON.stringify(reportData.period) + reportData.table.length} data={reportData} /> : reportData.kpis ? (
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
                        const displayVal = k.type === 'currency' ? `${formatReportMoney(Math.abs(k.value||0))}${k.value<0?' (-)':''}` : k.type === 'percent' ? `${k.value}%` : String(k.value);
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
                    <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: 0 }}>Part B · Site Summary (14-Column)</p>
                  </div>
                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', fontSize: 11, borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ background: 'linear-gradient(135deg,#1e1b4b,#312e81)' }}>
                          {['#','Site','Bill Value','Adv. Supplier (jaankari)','Non-supplier Pmts','Other Cost','PC','Transfer (inc − kh)','Total Expense','Gross Received','Income/Src','Cheque Recv','Retention','Status'].map((h, i) => (
                            <th key={i} style={{ padding: '8px 10px', fontSize: 8, fontWeight: 900, color: 'rgba(255,255,255,0.85)', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: i > 1 ? 'right' : 'left', whiteSpace: 'nowrap', borderBottom: '2px solid rgba(255,255,255,0.1)' }}>{h}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {(segmentRows('site_table', reportData.site_table, inactiveSites)?.rows || reportData.site_table)?.map((s, i, list) => {
                          const off = inactiveSites.ids.has(s.site_id);
                          const tn = s.transfer_net_effect || 0;   // site transfer income − site transfer kharcha
                          const totalCost = s.total_expense || 0;   // same Total Expense and Status as the Current Status card
                          const status = s.status_value || 0;
                          return (
                            <React.Fragment key={s.site_id}>
                            {off && !inactiveSites.ids.has(list[i - 1]?.site_id) && <InactiveHeadingRow colSpan={14} testId="analysis-site-inactive-heading" />}
                            <tr data-site-status={off ? 'inactive' : 'active'} style={{ background: off ? '#f8fafc' : s.is_office ? 'rgba(217,119,6,0.04)' : i % 2 === 0 ? '#fff' : 'rgba(13,148,136,0.02)', borderBottom: '1px solid rgba(13,148,136,0.06)' }}>
                              <td style={{ padding: '8px 10px', color: '#94a3b8', fontWeight: 600 }}>{i + 1}</td>
                              <td style={{ padding: '8px 10px', fontWeight: 700, color: '#0f172a' }}>{s.site_name}<InactiveChip status={off ? 'inactive' : 'active'} testId={`analysis-site-inactive-chip-${s.site_id}`} />{s.is_office && <span style={{ marginLeft: 4, fontSize: 8, padding: '1px 5px', background: 'rgba(217,119,6,0.15)', color: '#d97706', borderRadius: 4 }}>Office</span>}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatReportMoney(s.total_bill_value)}</td>
                              <td data-testid={`analysis-site-adv-supplier-${s.site_id}`} style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatReportMoney(s.advance_to_supplier || 0)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatReportMoney(s.non_supplier_cost)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', color: '#d97706' }}>{formatReportMoney(s.other_cost)}</td>
                              <td data-testid={`analysis-site-pc-${s.site_id}`} style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', color: '#57534e' }}>{formatReportMoney(s.pc_cost||0)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 700, color: tn > 0 ? '#059669' : tn < 0 ? '#dc2626' : '#94a3b8' }}>{formatReportMoney(tn)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 700 }}>{formatReportMoney(totalCost)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatReportMoney(s.gross_received)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace', color: '#059669' }}>{formatReportMoney(s.income_from_source)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatReportMoney(s.cheque_received)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right', fontFamily: 'monospace' }}>{formatReportMoney(s.retention_money||0)}</td>
                              <td style={{ padding: '8px 10px', textAlign: 'right' }}><span style={{ fontSize: 10, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: status >= 0 ? 'rgba(5,150,105,0.1)' : 'rgba(220,38,38,0.1)', color: status >= 0 ? '#059669' : '#dc2626' }}>{formatReportMoney(status)}</span></td>
                            </tr>
                            </React.Fragment>
                          );
                        })}
                        {reportData.grand_totals && (() => {
                          const g = reportData.grand_totals;
                          const rows = reportData.site_table || [];
                          const gtn = rows.reduce((t, r) => t + (r.transfer_net_effect || 0), 0);   // transfers between the shown sites cancel
                          const gTotalCost = g.total_expense || 0;   // company card: incl. interest / unallocated salary, inside transfers cancel
                          const gStatus = g.net_profit ?? rows.reduce((t, r) => t + (r.status_value || 0), 0);
                          return (
                            <tr style={{ background: 'linear-gradient(135deg,#1e1b4b,#312e81)', borderTop: '2px solid rgba(255,255,255,0.1)' }}>
                              <td style={{ padding: '9px 10px', color: 'rgba(255,255,255,0.5)', fontWeight: 900, fontSize: 8 }} colSpan="2">GRAND TOTAL</td>
                              {[g.total_bill_value,g.advance_to_supplier||0,g.non_supplier_cost,g.other_cost,g.pc_cost||0,gtn,gTotalCost,g.gross_received,g.income_from_source,g.cheque_received,g.retention_money||0].map((v,i) => (
                                <td key={i} style={{ padding: '9px 10px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, fontSize: 11, color: i===5?(v>0?'#6ee7b7':v<0?'#fca5a5':'rgba(255,255,255,0.6)'):'#fff' }}>{formatReportMoney(v)}</td>
                              ))}
                              <td style={{ padding: '9px 10px', textAlign: 'right' }}><span style={{ fontSize: 10, fontWeight: 900, padding: '2px 8px', borderRadius: 20, background: gStatus >= 0 ? 'rgba(52,211,153,0.2)' : 'rgba(248,113,113,0.2)', color: gStatus >= 0 ? '#6ee7b7' : '#fca5a5' }}>{formatReportMoney(gStatus)}</span></td>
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
                            <p style={{ fontSize: 15, fontWeight: 900, color: tPal.accent, margin: 0, letterSpacing: '-0.02em' }}>{isCur ? formatReportMoney(v||0) : (typeof v === 'number' ? v.toLocaleString('en-IN') : v)}</p>
                          </div>
                        </FloatCard>
                      );
                    })}
                  </div>
                )}
                {reportData.table && (
                  <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
                    <div style={{ overflowX: 'auto' }}><ReportTable data={reportData.table} countsOnly={report?.id === 'unchecked-control'} /></div>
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
      <ReportShell inset title={section.name} subtitle={`${section.reports.length} reports available`} palette={pal} breadcrumbs={['Reports', 'Simple Reports', section.name]} icon={Icon} onBack={() => setSection(null)} data-testid="simple-section-detail">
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
  if (!catalog) return <div><ControlReportsSection /><FinanceReportsSection /><ProfitReportsSection /><ProgressReportsSection /><SourceReportLinks /><p className="text-sm text-slate-500" data-testid="report-categories-unavailable">Other report categories unavailable.</p></div>;

  return (
    <ReportShell inset title="Simple Reports" palette={PALETTE[0]} breadcrumbs={['Reports', 'Simple Reports']} icon={BarChart3} data-testid="simple-reports-home">
      <ControlReportsSection />
      <FinanceReportsSection />
      <ProfitReportsSection />
      <ProgressReportsSection />
      <SourceReportLinks />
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
