import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { InactiveChip, InactiveHeadingRow, SegmentSubtotalRow, useSiteSegment } from '../components/reports/InactiveSegment';
import { siteCellKey } from '../components/reports/siteSegments';
import { formatCurrency } from '../services/api';
import { formatReportMoney } from '../services/reportMoney';
import { SupplierReportResult } from '../components/reports/SupplierReportResult';
import { SourcePositionReport, downloadSourceReport } from '../components/reports/SourcePositionReport';
import { SectionReportView } from '../components/reports/SectionReportView';
import { registerView } from '../components/reports/registerReportConfig';
import { useOpenParam } from '../hooks/useOpenParam';
import {
  IndianRupee, Package, Building2, Users, ClipboardCheck,
  ChevronRight, ChevronDown, Download, Filter, ArrowLeft,
  TrendingUp, TrendingDown, BarChart3, FileSpreadsheet,
  FileText, AlertCircle, Loader2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ServerSelect } from '../components/ServerSelect';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import {
  PieChart, Pie, Cell, ResponsiveContainer, BarChart, CartesianGrid, XAxis, YAxis, Tooltip, Bar
} from 'recharts';
import { todayIST } from '../utils/istDate';

const API = '';
const COLORS = ['#0f766e', '#0369a1', '#7c3aed', '#c2410c', '#be185d', '#15803d', '#a16207', '#6d28d9'];

const SECTION_ICONS = {
  financial: IndianRupee,
  inventory: Package,
  projects: Building2,
  parties: Users,
  operations: ClipboardCheck,
};

const SECTION_COLORS = {
  financial: 'from-teal-600 to-teal-800',
  inventory: 'from-sky-600 to-sky-800',
  projects: 'from-violet-600 to-violet-800',
  parties: 'from-orange-600 to-orange-800',
  operations: 'from-rose-600 to-rose-800',
};

const SECTION_BG = {
  financial: 'bg-teal-50 border-teal-200',
  inventory: 'bg-sky-50 border-sky-200',
  projects: 'bg-violet-50 border-violet-200',
  parties: 'bg-orange-50 border-orange-200',
  operations: 'bg-rose-50 border-rose-200',
};

const api = axios.create({ baseURL: API });
const needsParty = report => Boolean(report?.requires_party || report?.endpoint?.includes('{party_id}'));
api.interceptors.request.use(config => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ── Summary Card ─────────────────────────────
const COUNT_KEY = /(count|_sites$|_projects$|_parties$|_suppliers$|_items$|_staff$|_loans$|_entries$|_transactions$|_days$|_months$|pct|percent|margin)/;
const MONEY_KEY = /(amount|value|cost|paid|billed|outstanding|income|expense|profit|balance|flow|debit|credit|tax|retention|budget|actual|variance|revenue|receipt|total_|gross|salary|interest|spent|received|bills|work_order)/;
const isMoneyKey = k => !COUNT_KEY.test(k) && MONEY_KEY.test(k);
const TABLE_COUNT_KEY = /(count|qty|quantity|_no$|number|days|months|pct|percent|margin|gst_rate|tax_rate|sites$|projects$|items$|entries$|rank|year)/;
const TABLE_MONEY_KEY = /(amount|value|cost|paid|billed|outstanding|income|expense|profit|balance|debit|credit|rate|budget|actual|revenue|receipt|bills|payments|kharch|roznamcha|commission|charges|loss|salary|interest|material|labour|subcontract|other|total|spent|received|due|advance|work_order|retention|tax|gross|net)/;
const isTableMoneyKey = k => !TABLE_COUNT_KEY.test(k) && TABLE_MONEY_KEY.test(k);
const SummaryCard = ({ label, value, prefix = '₹', isCurrency = true }) => (
  <div className="bg-white border border-slate-200 rounded-lg p-4" data-testid={`summary-card-${label.toLowerCase().replace(/\s+/g, '-')}`}>
    <p className="text-xs text-slate-500 uppercase tracking-wide font-medium">{label}</p>
    <p className="text-lg font-bold text-slate-900 mt-1">
      {isCurrency ? formatReportMoney(value || 0) : (typeof value === 'number' ? value.toLocaleString('en-IN') : value)}
    </p>
  </div>
);

// ── Data Table ───────────────────────────────
const DataTable = ({ data: given, name = null, maxRows = 20 }) => {
  const seg = useSiteSegment(name, Array.isArray(given) ? given : null);
  const data = seg ? seg.rows : given;
  if (!data || !Array.isArray(data) || data.length === 0) return <p className="text-sm text-slate-400 py-4">No data available</p>;
  const keys = Object.keys(data[0]).filter(k => !k.startsWith('_') && k !== 'id' && !k.endsWith('_id'));
  const display = data.slice(0, maxRows);
  const siteKey = siteCellKey(keys), whole = seg && seg.split > 0 && data.length <= maxRows;
  const amount = (k, v) => (isTableMoneyKey(k) ? formatReportMoney(v || 0) : /pct|percent|margin/.test(k) ? `${v.toLocaleString('en-IN')}%` : v.toLocaleString('en-IN'));

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="report-data-table">
        <thead>
          <tr className="border-b border-slate-200">
            {keys.map(k => (
              <th key={k} className="text-left py-2 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                {k.replace(/_/g, ' ')}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {display.map((row, i) => (
            <React.Fragment key={i}>
            {seg && i === seg.split && <>{whole && <SegmentSubtotalRow label={seg.activeLabel} rows={data.slice(0, seg.split)} keys={keys} format={amount} testId="report-data-table-active-total" />}
              <InactiveHeadingRow colSpan={keys.length} testId="report-data-table-inactive-heading" /></>}
            <tr data-site-status={seg ? (i >= seg.split ? 'inactive' : 'active') : undefined} className="border-b border-slate-100 hover:bg-slate-50">
              {keys.map(k => (
                <td key={k} className="py-2 px-3 text-slate-700 whitespace-nowrap">
                  {typeof row[k] === 'number' ? amount(k, row[k]) : String(row[k] ?? '')}
                  {seg && i >= seg.split && k === siteKey && <InactiveChip status="inactive" testId={`report-data-table-inactive-chip-${i}`} />}
                </td>
              ))}
            </tr>
            {whole && i === data.length - 1 && <SegmentSubtotalRow label="Inactive sites" rows={data.slice(seg.split)} keys={keys} format={amount} testId="report-data-table-inactive-total" />}
            </React.Fragment>
          ))}
        </tbody>
      </table>
      {data.length > maxRows && <p className="text-xs text-slate-400 mt-2 px-3">Showing {maxRows} of {data.length} rows</p>}
    </div>
  );
};

// ── Section Renderer ─────────────────────────
const ReportSection = ({ title, data }) => {
  const [open, setOpen] = useState(true);
  if (!data || (typeof data === 'object' && !Array.isArray(data) && Object.keys(data).length === 0)) return null;
  if (Array.isArray(data) && data.length === 0) return null;

  // Check if all values are objects (nested structure like by_type)
  const isNestedObject = (obj) => {
    if (typeof obj !== 'object' || Array.isArray(obj)) return false;
    return Object.values(obj).every(v => typeof v === 'object' && v !== null && !Array.isArray(v));
  };

  // Convert nested object to array for DataTable
  const flattenNestedObject = (obj) => {
    return Object.entries(obj).map(([key, value]) => ({
      type: key.replace(/_/g, ' '),
      ...value
    }));
  };

  return (
    <div className="mb-4" data-testid={`report-section-${title}`}>
      <button onClick={() => setOpen(!open)} className="flex items-center gap-2 w-full text-left py-2 px-1 hover:bg-slate-50 rounded">
        {open ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}
        <span className="text-sm font-semibold text-slate-700 uppercase tracking-wide">{title.replace(/_/g, ' ')}</span>
      </button>
      {open && (
        <div className="mt-1 pl-1">
          {Array.isArray(data) ? (
            typeof data[0] === 'string' ? (
              <ul className="space-y-1">{data.map((item, i) => <li key={i} className="text-sm text-slate-600 flex items-start gap-2"><span className="text-teal-600 mt-0.5">•</span>{item}</li>)}</ul>
            ) : <DataTable data={data} name={title} />
          ) : typeof data === 'object' ? (
            isNestedObject(data) ? (
              <DataTable data={flattenNestedObject(data)} />
            ) : (
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
                {Object.entries(data).map(([k, v]) => (
                  <SummaryCard key={k} label={k.replace(/_/g, ' ')} value={v} isCurrency={typeof v === 'number' && isMoneyKey(k)} />
                ))}
              </div>
            )
          ) : <p className="text-sm text-slate-600">{String(data)}</p>}
        </div>
      )}
    </div>
  );
};

// ── Mini Bar Chart ───────────────────────────
const MiniChart = ({ data, xKey = 'month', yKey = 'amount' }) => {
  if (!data || !Array.isArray(data) || data.length === 0) return null;
  return (
    <div className="h-48 mt-2" data-testid="report-chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
          <YAxis tick={{ fontSize: 11 }} tickFormatter={v => v >= 100000 ? `${(v/100000).toFixed(1)}L` : v >= 1000 ? `${(v/1000).toFixed(0)}K` : v} />
          <Tooltip formatter={v => formatCurrency(v)} />
          {Object.keys(data[0]).filter(k => k !== xKey && typeof data[0][k] === 'number').slice(0, 3).map((key, i) => (
            <Bar key={key} dataKey={key} fill={COLORS[i % COLORS.length]} radius={[4, 4, 0, 0]} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};


// ══════════════════════════════════════════════
// MAIN COMPONENT
// ══════════════════════════════════════════════

const ReportsCenterPage = () => {
  const { user } = useAuth();
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [activeSection, setActiveSection] = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingCatalog, setLoadingCatalog] = useState(true);
  const [filters, setFilters] = useState({ period: 'fy', site_id: '', from_date: '', to_date: '' });
  const [partyId, setPartyId] = useState('');

  useEffect(() => {
    api.get('/api/reports/catalog').then(r => { setCatalog(r.data); setLoadingCatalog(false); }).catch(() => { toast.error('Failed to load reports catalog'); setLoadingCatalog(false); });
  }, []);

  const loadReport = useCallback(async (report, quiet = false) => {
    if (!report) return;
    if (!quiet) { setLoading(true); setReportData(null); }
    try {
      let endpoint = report.endpoint;
      const params = {};
      if (needsParty(report)) {
        if (!partyId) { toast.error('Select a party first'); setLoading(false); return; }
        if (endpoint.includes('{party_id}')) endpoint = endpoint.replace('{party_id}', partyId);
        else params.party_id = partyId;
      } else if (report.party_optional && partyId) params.party_id = partyId;
      if (filters.period && !filters.from_date && !filters.to_date) params.period = filters.period;
      if (filters.site_id && filters.site_id !== 'all') params.site_id = filters.site_id;
      if (filters.from_date) params.from_date = filters.from_date;
      if (filters.to_date) params.to_date = filters.to_date;
      const res = await api.get(`/api/reports${endpoint}`, { params });
      setReportData(res.data);
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : detail?.[0]?.msg || 'Failed to load report');
    } finally {
      setLoading(false);
    }
  }, [filters, partyId]);

  const handleExport = async (format) => {
    if (!activeReport || !activeSection) return;
    try {
      if (reportData?.report_contract === 'source-positions-v165' || reportData?.basis === 'supplier-settlement-v164') {
        await downloadSourceReport(reportData, format, activeSection.id === 'inventory' || activeReport.endpoint === '/parties/rate-comparison' || Boolean(registerView(reportData)));
        toast.success('Report exported');
        return;
      }
      const slug = activeReport.endpoint.split('/').pop();
      const res = await api.get(`/api/reports/export/${activeSection.id}/${slug}`, {
        params: { format, period: filters.period, site_id: (filters.site_id && filters.site_id !== 'all') ? filters.site_id : undefined, from_date: filters.from_date || undefined, to_date: filters.to_date || undefined, party_id: needsParty(activeReport) ? partyId || undefined : undefined },
        responseType: 'blob'
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `${activeSection.id}_${slug}_${todayIST()}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.toUpperCase()}`);
    } catch {
      toast.error('Export failed');
    }
  };

  const selectReport = (section, report) => {
    setActiveSection(section);
    setActiveReport(report);
    if (!needsParty(report) || partyId) loadReport(report);
  };
  useOpenParam(catalog, id => {
    const [sid, rid] = id.split('/');
    const sec = catalog.sections?.find(s => s.id === sid);
    const rpt = sec?.reports.find(r => String(r.id) === rid);
    if (rpt) selectReport(sec, rpt);
  });

  const goBack = () => {
    if (activeReport) { setActiveReport(null); setReportData(null); }
    else if (activeSection) { setActiveSection(null); }
  };

  // ── Loading ──
  if (loadingCatalog) return (
    <div className="flex items-center justify-center h-64" data-testid="reports-loading">
      <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
    </div>
  );

  // ── Report Detail View ──
  if (activeReport && activeSection) {
    const Icon = SECTION_ICONS[activeSection.id] || BarChart3;
    return (
      <div className="space-y-4" data-testid="report-detail-view">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4 min-w-0">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <button onClick={goBack} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="report-back-btn">
              <ArrowLeft className="w-5 h-5 text-slate-600" />
            </button>
            <div className={`p-2 rounded-lg bg-gradient-to-br ${SECTION_COLORS[activeSection.id]}`}>
              <Icon className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">{activeReport.name}</h1>
              <p className="text-xs text-slate-500">{activeSection.name} &middot; {activeReport.description}</p>
            </div>
          </div>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" onClick={() => handleExport('excel')} data-testid="export-excel-btn">
              <FileSpreadsheet className="w-4 h-4 mr-1" /> Excel
            </Button>
            <Button size="sm" variant="outline" onClick={() => handleExport('pdf')} data-testid="export-pdf-btn">
              <FileText className="w-4 h-4 mr-1" /> PDF
            </Button>
          </div>
        </div>

        {/* ReportFilterPanel — Site + Party (if required) + Date */}
        <ReportFilterPanel
          sites={sites || []}
          selectedSites={filters.site_id && filters.site_id !== 'all' ? [filters.site_id] : []}
          onSitesChange={v => { if (v.length > 1) { toast.info('This report shows one site or all sites'); return; } setFilters(f => ({ ...f, site_id: v.length === 1 ? v[0] : 'all' })); }}
          showParty={activeReport.requires_party || activeReport.party_optional}
          selectedParty={partyId}
          onPartyChange={setPartyId}
          partyLabel="Party / Supplier"
          showDate={true}
          dateFrom={filters.from_date}
          dateTo={filters.to_date}
          onDateFromChange={v => setFilters(f => ({ ...f, from_date: v }))}
          onDateToChange={v => setFilters(f => ({ ...f, to_date: v }))}
          onApply={() => loadReport(activeReport)}
          palette={PALETTE[0]}
          testId="reports-center-filter-panel"
          extraFilters={
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>{filters.from_date || filters.to_date ? 'Period (dates set)' : 'Period'}</label>
              <Select value={filters.from_date || filters.to_date ? 'custom' : filters.period} onValueChange={v => setFilters(f => ({ ...f, period: v }))} disabled={Boolean(filters.from_date || filters.to_date)}>
                <SelectTrigger className="w-[160px] h-9" data-testid="reports-center-period"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {(filters.from_date || filters.to_date) && <SelectItem value="custom">Custom dates</SelectItem>}
                  <SelectItem value="fy">Financial Year</SelectItem>
                  <SelectItem value="year">Calendar Year</SelectItem>
                  <SelectItem value="quarter">Quarter</SelectItem>
                  <SelectItem value="month">This Month</SelectItem>
                  <SelectItem value="week">Last 7 Days</SelectItem>
                  <SelectItem value="today">Today</SelectItem>
                </SelectContent>
              </Select>
            </div>
          }
        />

        {/* Report Content */}
        {loading ? (
          <div className="flex items-center justify-center h-48"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>
        ) : registerView(reportData) ? (
          <SectionReportView key={JSON.stringify(reportData.period) + activeReport.id} view={registerView(reportData)} data={reportData} prefix="register" showExport={false} onRefresh={() => loadReport(activeReport, true)} />
        ) : reportData?.report_contract === 'source-positions-v165' ? (
          <SourcePositionReport key={JSON.stringify(reportData.period)} data={reportData} tableToggle={activeSection.id === 'inventory'} />
        ) : reportData?.basis === 'supplier-settlement-v164' ? (
          <SupplierReportResult key={JSON.stringify(reportData.period)} data={reportData} />
        ) : reportData ? (
          <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-4" data-testid="report-content">
            {reportData.period && (
              <p className="text-xs text-slate-400">Period: {reportData.period.from} to {reportData.period.to}</p>
            )}
            {reportData.sections && Object.entries(reportData.sections).map(([key, value]) => {
              if (key === 'monthly_trend' && Array.isArray(value) && value.length > 0) {
                return (
                  <div key={key}>
                    <ReportSection title={key} data={null} />
                    <MiniChart data={value} />
                  </div>
                );
              }
              return <ReportSection key={key} title={key} data={value} />;
            })}
          </div>
        ) : (
          <div className="flex items-center justify-center h-48 text-slate-400" data-testid="report-empty-state"><AlertCircle className="w-5 h-5 mr-2" /> {activeReport.requires_party && !partyId ? 'Select a party, then Apply' : 'No data'}</div>
        )}
      </div>
    );
  }

  // ── Section Detail View ──
  if (activeSection) {
    const Icon = SECTION_ICONS[activeSection.id] || BarChart3;
    return (
      <div className="space-y-4" data-testid="section-detail-view">
        <div className="flex items-center gap-3">
          <button onClick={goBack} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="section-back-btn">
            <ArrowLeft className="w-5 h-5 text-slate-600" />
          </button>
          <div className={`p-2.5 rounded-lg bg-gradient-to-br ${SECTION_COLORS[activeSection.id]}`}>
            <Icon className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">{activeSection.name}</h1>
            <p className="text-sm text-slate-500">{activeSection.description} &middot; {activeSection.reports.length} reports</p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {activeSection.reports.map(report => (
            <button
              key={report.id}
              onClick={() => selectReport(activeSection, report)}
              className={`text-left p-4 rounded-lg border ${SECTION_BG[activeSection.id]} hover:shadow-md transition-all group`}
              data-testid={`report-card-${report.id}`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono text-slate-400">#{report.id}</span>
                <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
              </div>
              <h3 className="font-semibold text-slate-800 text-sm">{report.name}</h3>
              <p className="text-xs text-slate-500 mt-1 line-clamp-2">{report.description}</p>
            </button>
          ))}
        </div>
      </div>
    );
  }

  // ── Section Overview (Home) ──
  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#ccfbf1 50%,#f8fafc 100%)' }} data-testid="reports-center-home">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Reports Center</h1>
        <p className="text-sm text-slate-500 mt-1">60 comprehensive reports across 5 categories</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {catalog?.sections?.map(section => {
          const Icon = SECTION_ICONS[section.id] || BarChart3;
          return (
            <button
              key={section.id}
              onClick={() => setActiveSection(section)}
              className="text-left group rounded-xl overflow-hidden border border-slate-200 bg-white hover:shadow-lg transition-all"
              data-testid={`section-card-${section.id}`}
            >
              <div className={`bg-gradient-to-r ${SECTION_COLORS[section.id]} p-5`}>
                <div className="flex items-center justify-between">
                  <Icon className="w-8 h-8 text-white/90" />
                  <span className="text-2xl font-bold text-white/90">{section.reports.length}</span>
                </div>
                <h2 className="text-lg font-bold text-white mt-3">{section.name}</h2>
              </div>
              <div className="p-4">
                <p className="text-sm text-slate-500 mb-3">{section.description}</p>
                <div className="space-y-1">
                  {section.reports.slice(0, 3).map(r => (
                    <p key={r.id} className="text-xs text-slate-600 truncate">
                      <span className="text-slate-400 font-mono mr-1">#{r.id}</span> {r.name}
                    </p>
                  ))}
                  {section.reports.length > 3 && (
                    <p className="text-xs text-slate-400 font-medium">+{section.reports.length - 3} more reports</p>
                  )}
                </div>
                <div className="flex items-center justify-end mt-3 text-sm font-medium text-slate-600 group-hover:text-slate-900">
                  View All <ChevronRight className="w-4 h-4 ml-1 group-hover:translate-x-1 transition-transform" />
                </div>
              </div>
            </button>
          );
        })}
      </div>
      </div>
    </div>
  );
};

export default ReportsCenterPage;
