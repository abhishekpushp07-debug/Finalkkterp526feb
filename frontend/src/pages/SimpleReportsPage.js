import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  Truck, Building2, Users, CreditCard, TrendingUp,
  ArrowLeft, ChevronRight, Loader2, Filter, FileSpreadsheet, FileText
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';
import { FloatCard, SectionLabel, PageWrapperWide, PALETTE } from '../components/Theme.jsx';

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

  const toggle = (id) => {
    const next = selected.includes(id) ? selected.filter(v => v !== id) : [...selected, id];
    onChange(next);
  };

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
  <div className="bg-white border border-slate-200 rounded-lg p-4" data-testid={`tile-${label}`}>
    <p className="text-xs text-slate-500 uppercase tracking-wide">{label}</p>
    <p className="text-xl font-bold text-slate-900 mt-1">{isCurrency ? formatCurrency(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}</p>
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
    return (
      <div className="space-y-4" data-testid="simple-report-detail">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={() => { setReport(null); setReportData(null); }} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="back-btn"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
            <div className={`p-2 rounded-lg bg-gradient-to-br ${COLORS[section.id]}`}><Icon className="w-5 h-5 text-white" /></div>
            <div><h1 className="text-lg font-bold text-slate-900">{report.name}</h1><p className="text-xs text-slate-500">{section.name}</p></div>
          </div>
          {reportData && (
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => handleExport('excel')} data-testid="export-excel-btn"><FileSpreadsheet className="w-4 h-4 mr-1" />Excel</Button>
              <Button size="sm" variant="outline" onClick={() => handleExport('pdf')} data-testid="export-pdf-btn"><FileText className="w-4 h-4 mr-1" />PDF</Button>
            </div>
          )}
        </div>

        {/* Section-specific filters */}
        <div className="flex flex-wrap gap-3 items-end bg-white border rounded-lg p-3" data-testid="report-filters">
          {getFiltersForSection()}
          <Button size="sm" className="h-9" onClick={() => loadReport(report)} data-testid="apply-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
        </div>

        {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>
         : reportData ? (
          <div className="space-y-4">
            {/* 40-Point Analysis + Site Table (special layout) */}
            {reportData.kpis ? (
              <>
                {/* Period badge */}
                <div className="flex items-center gap-2 text-xs text-slate-500">
                  <span className="px-2 py-1 bg-slate-100 rounded">Period: {reportData.period?.from} to {reportData.period?.to}</span>
                  <span className="px-2 py-1 bg-slate-100 rounded">{reportData.site_count} Sites</span>
                </div>

                {/* Part A: 40 KPIs — collapsible after 4 */}
                <div>
                  <h3 className="text-sm font-bold text-slate-700 uppercase tracking-wide mb-3">Part A: 40-Point Company Analysis</h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
                    {(showAllKpis ? reportData.kpis : reportData.kpis.slice(0, 4)).map(k => (
                      <div key={k.no} className="flex items-center gap-3 p-3 bg-white border border-slate-200 rounded-lg hover:shadow-sm transition-shadow" data-testid={`kpi-${k.no}`}>
                        <span className="text-xs font-bold text-slate-400 w-6 text-right shrink-0">#{k.no}</span>
                        <div className="min-w-0 flex-1">
                          <p className="text-xs text-slate-500 truncate">{k.label}</p>
                          <p className={`text-sm font-bold ${k.type === 'currency' && k.value < 0 ? 'text-red-600' : k.color === 'green' ? 'text-emerald-600' : k.color === 'red' ? 'text-red-600' : 'text-slate-900'}`}>
                            {k.type === 'currency' ? `₹${Math.abs(k.value).toLocaleString('en-IN', {maximumFractionDigits: 0})}${k.value < 0 ? ' (-)' : ''}` : k.type === 'percent' ? `${k.value}%` : String(k.value)}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                  {reportData.kpis.length > 4 && (
                    <button type="button" onClick={() => setShowAllKpis(!showAllKpis)}
                      className="mt-2 w-full text-center py-2 text-sm font-medium text-teal-700 hover:text-teal-900 bg-teal-50 hover:bg-teal-100 rounded-lg transition-colors" data-testid="kpi-view-more">
                      {showAllKpis ? `Show Less (4 of ${reportData.kpis.length})` : `View More (${reportData.kpis.length - 4} more KPIs)`}
                    </button>
                  )}
                </div>

                {/* Part B: Site Summary Table */}
                <div>
                  <h3 className="text-sm font-bold text-slate-700 uppercase tracking-wide mb-3">Part B: Site Summary (12-Column)</h3>
                  <div className="bg-white border rounded-lg overflow-hidden">
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="bg-slate-800 text-white text-xs">
                            <th className="p-2 text-left">#</th>
                            <th className="p-2 text-left">Site Name</th>
                            <th className="p-2 text-right">Bill Value</th>
                            <th className="p-2 text-right">Payment to Parties</th>
                            <th className="p-2 text-right">Other Cost</th>
                            <th className="p-2 text-right">Site Transfer Net</th>
                            <th className="p-2 text-right font-bold">Total Cost</th>
                            <th className="p-2 text-right">Gross Received</th>
                            <th className="p-2 text-right">Income from Source</th>
                            <th className="p-2 text-right">Cheque Received</th>
                            <th className="p-2 text-right">Retention Money</th>
                            <th className="p-2 text-center">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {reportData.site_table?.map((s, i) => {
                            const tn = s.transfer_net_effect || 0;
                            const tnGreen = tn > 0;
                            const tnRed = tn < 0;
                            const tnAbs = Math.abs(tn);
                            const totalCost = (s.total_bill_value||0)+(s.non_supplier_cost||0)+(s.other_cost||0);
                            const income = (s.cheque_received||0)+(s.income_from_source||0)+(tnGreen?tn:0);
                            const expense = totalCost+(tnRed?tnAbs:0);
                            const status = income - expense;
                            return (
                            <tr key={s.site_id} className={`border-b border-slate-100 ${s.is_office?'bg-amber-50':i%2===0?'bg-white':'bg-slate-50/50'}`}>
                              <td className="p-2 text-slate-500">{s.sl_no}</td>
                              <td className="p-2 font-medium text-slate-800">{s.site_name}{s.is_office&&<span className="ml-1 text-xs px-1.5 py-0.5 bg-amber-200 text-amber-800 rounded">Office</span>}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(s.total_bill_value)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(s.non_supplier_cost)}</td>
                              <td className="p-2 text-right font-mono text-orange-700">{formatCurrency(s.other_cost)}</td>
                              <td className={`p-2 text-right font-mono font-semibold ${tnGreen?'text-emerald-600':tnRed?'text-red-600':''}`}>{formatCurrency(tn)}</td>
                              <td className="p-2 text-right font-mono font-bold">{formatCurrency(totalCost)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(s.gross_received)}</td>
                              <td className="p-2 text-right font-mono text-emerald-700">{formatCurrency(s.income_from_source)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(s.cheque_received)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(s.retention_money||0)}</td>
                              <td className="p-2 text-center"><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${status>=0?'bg-emerald-100 text-emerald-700':'bg-red-100 text-red-700'}`}>{formatCurrency(status)}</span></td>
                            </tr>);
                          })}
                          {/* Grand Total Row */}
                          {reportData.grand_totals && (() => {
                            const g = reportData.grand_totals;
                            const gtn = g.transfer_net_effect || 0;
                            const gtnGreen = gtn > 0;
                            const gtnRed = gtn < 0;
                            const gtnAbs = Math.abs(gtn);
                            const gTotalCost = (g.total_bill_value||0)+(g.non_supplier_cost||0)+(g.other_cost||0);
                            const gIncome = (g.cheque_received||0)+(g.income_from_source||0)+(gtnGreen?gtn:0);
                            const gStatus = gIncome - (gTotalCost+(gtnRed?gtnAbs:0));
                            return (
                            <tr className="bg-slate-800 text-white font-bold text-xs">
                              <td className="p-2" colSpan="2">GRAND TOTAL</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(g.total_bill_value)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(g.non_supplier_cost)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(g.other_cost)}</td>
                              <td className={`p-2 text-right font-mono ${gtnGreen?'text-emerald-300':gtnRed?'text-red-300':''}`}>{formatCurrency(gtn)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(gTotalCost)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(g.gross_received)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(g.income_from_source)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(g.cheque_received)}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(g.retention_money||0)}</td>
                              <td className="p-2 text-center"><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${gStatus>=0?'bg-emerald-900 text-emerald-300':'bg-red-900 text-red-300'}`}>{formatCurrency(gStatus)}</span></td>
                            </tr>);
                          })()}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Status Calculation Formula */}
                  <div className="mt-4 bg-slate-50 border border-slate-200 rounded-lg p-4">
                    <h4 className="text-xs font-bold text-slate-600 uppercase mb-2">Status Calculation Formula</h4>
                    <div className="space-y-2 text-xs text-slate-600">
                      <div className="p-2 bg-emerald-50 border border-emerald-200 rounded">
                        <p className="font-semibold text-emerald-800">If Site Transfer Net is GREEN (income to site):</p>
                        <p className="font-mono mt-1">Status = Income - Expense</p>
                        <p className="font-mono text-[10px] text-slate-500">Income = Cheque Received + Income from Source + Site Transfer Net</p>
                        <p className="font-mono text-[10px] text-slate-500">Expense = Total Cost</p>
                      </div>
                      <div className="p-2 bg-red-50 border border-red-200 rounded">
                        <p className="font-semibold text-red-800">If Site Transfer Net is RED (expense to site):</p>
                        <p className="font-mono mt-1">Status = Income - Expense</p>
                        <p className="font-mono text-[10px] text-slate-500">Income = Cheque Received + Income from Source</p>
                        <p className="font-mono text-[10px] text-slate-500">Expense = Total Cost + |Site Transfer Net| (absolute value)</p>
                      </div>
                      <p className="text-[10px] text-slate-400">Total Cost = Bill Value + Payment to Parties + Other Cost (Transfer Net is NOT included in Total Cost)</p>
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <>
                {/* Standard tiles + table rendering */}
                {reportData.tiles && (
                  <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                    {Object.entries(reportData.tiles).map(([k, v]) => <Tile key={k} label={k.replace(/_/g, ' ')} value={v} isCurrency={typeof v === 'number' && !k.includes('count') && !k.includes('days') && !k.includes('pct')} />)}
                  </div>
                )}
                {reportData.table && <div className="bg-white border rounded-lg overflow-hidden"><ReportTable data={reportData.table} /></div>}
              </>
            )}
          </div>
        ) : null}
      </div>
    );
  }

  // ── Section Detail ──
  if (section) {
    const Icon = ICONS[section.id] || TrendingUp;
    const pal = SECTION_PALS[section.id] || PALETTE[0];
    return (
      <PageWrapperWide data-testid="simple-section-detail">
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
      </PageWrapperWide>
    );
  }

  // ── Home ──
  if (!catalog) return <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: '#0d9488', animation: 'spin 1s linear infinite' }} /></div>;

  return (
    <PageWrapperWide data-testid="simple-reports-home">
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
    </PageWrapperWide>
  );
};

export default SimpleReportsPage;
