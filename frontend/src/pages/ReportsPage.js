import React, { useState, useEffect, useCallback } from 'react';
import { SourcePositionReport, downloadSourceReport } from '../components/reports/SourcePositionReport';
import { SupplierReportResult } from '../components/reports/SupplierReportResult';
import { SectionReportView } from '../components/reports/SectionReportView';
import { registerView } from '../components/reports/registerReportConfig';
import { useSite } from '../context/SiteContext';
import { reportsAPI, formatCurrency, formatDate } from '../services/api';
import { formatReportMoney } from '../services/reportMoney';
import { usePartyTypes } from '../hooks/useMasterTypes';
import { 
  BarChart3, TrendingUp, TrendingDown, DollarSign, FileText, 
  CreditCard, Wallet, Landmark, CheckCircle, AlertCircle,
  Filter, ChevronDown, ChevronUp, Download
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const REPORT_SECTIONS = [
  { id: 'dues-summary', label: 'Dues Summary', icon: DollarSign, color: 'bg-red-100 text-red-700' },
  { id: 'site-profit', label: 'Site-wise P&L', icon: TrendingUp, color: 'bg-emerald-100 text-emerald-700' },
  { id: 'bill-register', label: 'Bill Register', icon: FileText, color: 'bg-pink-100 text-pink-700' },
  { id: 'payment-register', label: 'Payment Register', icon: CreditCard, color: 'bg-sky-100 text-sky-700' },
  { id: 'expense-register', label: 'Expense Register', icon: Wallet, color: 'bg-yellow-100 text-yellow-700' },
  { id: 'party-outstanding', label: 'Party Outstanding', icon: DollarSign, color: 'bg-orange-100 text-orange-700' },
  { id: 'bank-book', label: 'Bank Book', icon: Landmark, color: 'bg-purple-100 text-purple-700' },
  { id: 'checking-summary', label: 'Checking Summary', icon: CheckCircle, color: 'bg-teal-100 text-teal-700' },
  { id: 'challan-register', label: 'Challan Register', icon: FileText, color: 'bg-indigo-100 text-indigo-700' },
];

const ReportsPage = () => {
  const { sites } = useSite();
  const [activeReport, setActiveReport] = useState('dues-summary');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ site_id: '', party_type: '', from_date: '', to_date: '' });
  const [expandedSections, setExpandedSections] = useState({});

  const loadReport = useCallback(async () => {
    setLoading(true);
    setData(null);
    try {
      const params = {};
      Object.entries(filters).forEach(([k, v]) => { if (v) params[k] = v; });
      let res;
      switch (activeReport) {
        case 'dues-summary': res = await reportsAPI.getDuesSummary(params); break;
        case 'site-profit': res = await reportsAPI.getSiteProfit(params); break;
        case 'bill-register': res = await reportsAPI.getBillRegister(params); break;
        case 'payment-register': res = await reportsAPI.getPaymentRegister(params); break;
        case 'expense-register': res = await reportsAPI.getExpenseRegister(params); break;
        case 'party-outstanding': res = await reportsAPI.getPartyOutstanding(params); break;
        case 'bank-book': res = await reportsAPI.getBankBook(params); break;
        case 'checking-summary': res = await reportsAPI.getCheckingSummary(); break;
        case 'challan-register': res = await reportsAPI.getChallanRegister(params); break;
        default: return;
      }
      setData(res.data);
    } catch (e) {
      toast.error('Failed to load report');
    } finally {
      setLoading(false);
    }
  }, [activeReport, filters]);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadReport(); }, [activeReport]);

  const toggleSection = (key) => setExpandedSections(prev => ({ ...prev, [key]: !prev[key] }));

  const renderDuesSummary = () => {
    if (!data?.data) return null;
    const grouped = {};
    data.data.forEach(r => {
      const t = r.party_type || 'other';
      if (!grouped[t]) grouped[t] = [];
      grouped[t].push(r);
    });
    return (
      <div className="space-y-4">
        <div className="glass-card p-4 bg-gradient-to-r from-red-50 to-pink-50 border-red-200">
          <div className="flex items-center justify-between">
            <span className="text-lg font-semibold text-slate-700">Total Outstanding</span>
            <span className="text-2xl font-bold text-red-700" data-testid="total-outstanding">{formatCurrency(data.total_outstanding)}</span>
          </div>
        </div>
        {Object.entries(grouped).map(([type, items]) => {
          const typeTotal = items.reduce((s, i) => s + i.outstanding, 0);
          const isOpen = expandedSections[type] !== false;
          return (
            <div key={type} className="glass-card overflow-hidden">
              <button onClick={() => toggleSection(type)} className="w-full flex items-center justify-between p-4 hover:bg-slate-50 transition-colors">
                <div className="flex items-center gap-3">
                  <span className="text-lg font-semibold text-slate-800 capitalize">{type.replace('_', ' ')}s</span>
                  <span className="text-sm text-slate-500">({items.length} parties)</span>
                </div>
                <div className="flex items-center gap-4">
                  <span className="text-lg font-bold text-red-600">{formatCurrency(typeTotal)}</span>
                  {isOpen ? <ChevronUp className="w-5 h-5 text-slate-400" /> : <ChevronDown className="w-5 h-5 text-slate-400" />}
                </div>
              </button>
              {isOpen && (
                <div className="overflow-x-auto">
                  <table className="w-full table-glossy">
                    <thead><tr><th>Party</th><th className="text-right">Billed</th><th className="text-right">Paid</th><th className="text-right">Outstanding</th></tr></thead>
                    <tbody>
                      {items.map(item => (
                        <tr key={item.party_id}>
                          <td className="font-medium text-slate-800">{item.party_name}</td>
                          <td className="text-right">{formatCurrency(item.total_billed)}</td>
                          <td className="text-right text-emerald-600">{formatCurrency(item.total_paid)}</td>
                          <td className="text-right font-bold text-red-600">{formatCurrency(item.outstanding)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          );
        })}
      </div>
    );
  };

  const renderSiteProfit = () => {
    if (!data?.sites) return null;
    if (!data.sites.length) return <div className="glass-card p-12 text-center" data-testid="site-profit-empty"><p className="text-slate-500">No data for selected filters</p></div>;
    return (
      <div className="space-y-4" data-testid="site-profit-report">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="glass-card p-4 text-center bg-gradient-to-r from-sky-50 to-blue-50">
            <p className="text-xs text-slate-500 uppercase">Total Revenue</p>
            <p className="text-xl font-bold text-sky-700" data-testid="site-profit-total-revenue">{formatReportMoney(data.total_revenue)}</p>
          </div>
          <div className="glass-card p-4 text-center bg-gradient-to-r from-red-50 to-pink-50">
            <p className="text-xs text-slate-500 uppercase">Total Cost</p>
            <p className="text-xl font-bold text-red-700" data-testid="site-profit-total-cost">{formatReportMoney(data.total_cost)}</p>
          </div>
          <div className="glass-card p-4 text-center bg-gradient-to-r from-emerald-50 to-green-50">
            <p className="text-xs text-slate-500 uppercase">Net Profit</p>
            <p data-testid="site-profit-total-profit" className={`text-xl font-bold ${data.total_profit >= 0 ? 'text-emerald-700' : 'text-red-700'}`}>
              {formatReportMoney(data.total_profit)}
            </p>
          </div>
        </div>
        {data.basis && <p className="text-xs text-slate-500" data-testid="site-profit-basis">{data.basis}</p>}
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full table-glossy">
              <thead><tr><th>Site</th><th>Project</th><th className="text-right">Bills</th><th className="text-right">Other Cost</th><th className="text-right">Total Cost</th><th className="text-right">Revenue</th><th className="text-right">Profit</th><th className="text-right">Margin</th></tr></thead>
              <tbody>
                {data.sites.map(s => (
                  <tr key={s.site_id} data-testid={`site-profit-row-${s.site_id}`} className={s.profit < 0 ? 'bg-red-50/50' : ''}>
                    <td className="font-medium text-slate-800">{s.site_name}</td>
                    <td className="text-sm text-slate-600">{s.project_name || '-'}</td>
                    <td className="text-right">{formatReportMoney(s.total_bills)}</td>
                    <td className="text-right">{formatReportMoney(s.other_cost)}</td>
                    <td className="text-right font-medium text-red-600">{formatReportMoney(s.total_cost)}</td>
                    <td className="text-right font-medium text-sky-600">{formatReportMoney(s.total_revenue)}</td>
                    <td className={`text-right font-bold ${s.profit >= 0 ? 'text-emerald-600' : 'text-red-600'}`}>{formatReportMoney(s.profit)}</td>
                    <td className="text-right">{s.margin}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  };

  const renderRegister = (items, dateField, amountField, extraCols = []) => {
    if (!items?.length) return <div className="glass-card p-12 text-center"><p className="text-slate-500">No data for selected filters</p></div>;
    return (
      <div className="glass-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full table-glossy">
            <thead>
              <tr>
                <th>Ref No</th>
                <th>Date</th>
                <th>Site</th>
                {extraCols.map(c => <th key={c.key}>{c.label}</th>)}
                <th className="text-right">Amount</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item, idx) => (
                <tr key={idx} className={item.checked_status === 'unchecked' ? 'unchecked-entry' : ''}>
                  <td className="font-medium text-slate-800">{item.bill_no || item.payment_no || item.expense_no || item.challan_no || '-'}</td>
                  <td>{formatDate(item[dateField])}</td>
                  <td>{item.site_name || '-'}</td>
                  {extraCols.map(c => <td key={c.key}>{c.render ? c.render(item) : (item[c.key] || '-')}</td>)}
                  <td className="text-right font-medium">{formatCurrency(item[amountField])}</td>
                  <td><span className={item.checked_status === 'unchecked' ? 'unchecked-badge' : 'checked-badge'}>{item.checked_status || '-'}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  };

  const renderPartyOutstanding = () => {
    if (!data?.data) return null;
    return (
      <div className="glass-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full table-glossy">
            <thead><tr><th>Party</th><th>Type</th><th className="text-right">Billed</th><th className="text-right">Paid</th><th className="text-right">Outstanding</th><th>Last Bill</th></tr></thead>
            <tbody>
              {data.data.map(r => (
                <tr key={r.party_id}>
                  <td className="font-medium text-slate-800">{r.party_name}</td>
                  <td><span className="px-2 py-0.5 rounded text-xs font-medium bg-slate-100 capitalize">{r.party_type?.replace('_', ' ')}</span></td>
                  <td className="text-right">{formatCurrency(r.total_billed)}</td>
                  <td className="text-right text-emerald-600">{formatCurrency(r.total_paid)}</td>
                  <td className="text-right font-bold text-red-600">{formatCurrency(r.outstanding)}</td>
                  <td>{r.last_bill_date ? formatDate(r.last_bill_date) : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  };

  const renderBankBook = () => {
    if (!data?.data) return null;
    return (
      <div className="space-y-4">
        {data.data.map(bank => (
          <div key={bank.bank_id} className="glass-card p-6">
            <h3 className="text-lg font-semibold text-slate-800 mb-4">{bank.bank_name} - A/C ...{bank.account_no.slice(-4)}</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="p-3 bg-slate-50 rounded-lg text-center">
                <p className="text-xs text-slate-500">Opening</p>
                <p className="text-lg font-bold text-slate-700">{formatCurrency(bank.opening_balance)}</p>
              </div>
              <div className="p-3 bg-emerald-50 rounded-lg text-center">
                <p className="text-xs text-slate-500">Credits</p>
                <p className="text-lg font-bold text-emerald-600">{formatCurrency(bank.total_credits)}</p>
              </div>
              <div className="p-3 bg-red-50 rounded-lg text-center">
                <p className="text-xs text-slate-500">Debits</p>
                <p className="text-lg font-bold text-red-600">{formatCurrency(bank.total_debits)}</p>
              </div>
              <div className="p-3 bg-sky-50 rounded-lg text-center border-2 border-sky-200">
                <p className="text-xs text-slate-500">Closing</p>
                <p className="text-lg font-bold text-sky-700">{formatCurrency(bank.closing_balance)}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    );
  };

  const renderCheckingSummary = () => {
    if (!data?.data) return null;
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {data.data.map(m => (
            <div key={m.module} className="glass-card p-6">
              <h3 className="text-sm font-semibold text-slate-500 uppercase tracking-wider mb-4 capitalize">{m.module}</h3>
              <div className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-slate-600">Total</span>
                  <span className="font-bold text-slate-800">{m.total}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-emerald-600">Checked</span>
                  <span className="font-bold text-emerald-600">{m.checked}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-red-600">Unchecked</span>
                  <span className="font-bold text-red-600">{m.unchecked}</span>
                </div>
                {m.rejected > 0 && (
                  <div className="flex justify-between">
                    <span className="text-orange-600">Rejected</span>
                    <span className="font-bold text-orange-600">{m.rejected}</span>
                  </div>
                )}
                <div className="pt-2 border-t">
                  <div className="w-full bg-slate-200 rounded-full h-2">
                    <div className="bg-emerald-500 h-2 rounded-full" style={{ width: `${m.check_rate}%` }} />
                  </div>
                  <p className="text-xs text-slate-500 mt-1">{m.check_rate}% verified</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  const renderContent = () => {
    if (loading) return <div className="glass-card p-16 flex items-center justify-center"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>;
    if (!data) return null;
    const view = registerView(data);
    if (view) return <SectionReportView key={JSON.stringify(data.period) + activeReport} view={view} data={data} prefix="register" showExport={false} />;
    if (data.basis === 'supplier-settlement-v164') return <SupplierReportResult data={data} />;
    if (data.report_contract === 'source-positions-v165') return <SourcePositionReport data={data} />;

    switch (activeReport) {
      case 'dues-summary': return renderDuesSummary();
      case 'site-profit': return renderSiteProfit();
      case 'bill-register': return (
        <div className="space-y-3">
          <div className="glass-card p-3 flex justify-between items-center">
            <span className="text-sm text-slate-500">{data.count} bills</span>
            <span className="text-lg font-bold text-pink-600">Total: {formatCurrency(data.total_amount)}</span>
          </div>
          {renderRegister(data.data, 'bill_date', 'total_amount', [{ key: 'party_name', label: 'Party' }, { key: 'bill_type', label: 'Type', render: (i) => <span className="capitalize text-xs">{i.bill_type?.replace('_', ' ')}</span> }])}
        </div>
      );
      case 'payment-register': return (
        <div className="space-y-3">
          <div className="glass-card p-3 grid grid-cols-3 gap-4 text-center">
            <div><p className="text-xs text-slate-500">Total</p><p className="font-bold">{formatCurrency(data.total_amount)}</p></div>
            <div><p className="text-xs text-slate-500">Cash</p><p className="font-bold text-emerald-600">{formatCurrency(data.cash_total)}</p></div>
            <div><p className="text-xs text-slate-500">Bank</p><p className="font-bold text-sky-600">{formatCurrency(data.bank_total)}</p></div>
          </div>
          {renderRegister(data.data, 'payment_date', 'amount', [{ key: 'party_name', label: 'Party' }, { key: 'is_cash', label: 'Mode', render: (i) => i.is_cash ? 'Cash' : 'Bank' }])}
        </div>
      );
      case 'expense-register': return (
        <div className="space-y-3">
          <div className="glass-card p-3 flex justify-between items-center">
            <span className="text-sm text-slate-500">{data.count} expenses</span>
            <span className="text-lg font-bold text-yellow-600">Total: {formatCurrency(data.total_amount)}</span>
          </div>
          {data.by_category && Object.keys(data.by_category).length > 0 && (
            <div className="glass-card p-4">
              <h3 className="text-sm font-semibold text-slate-600 mb-3">By Category</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {Object.entries(data.by_category).map(([cat, val]) => (
                  <div key={cat} className="p-2 bg-yellow-50 rounded-lg">
                    <p className="text-xs text-slate-500 truncate">{cat}</p>
                    <p className="font-bold text-slate-800">{formatCurrency(val.total)}</p>
                    <p className="text-xs text-slate-400">{val.count} entries</p>
                  </div>
                ))}
              </div>
            </div>
          )}
          {renderRegister(data.data, 'expense_date', 'amount', [{ key: 'category', label: 'Category' }, { key: 'description', label: 'Description' }])}
        </div>
      );
      case 'party-outstanding': return renderPartyOutstanding();
      case 'bank-book': return renderBankBook();
      case 'checking-summary': return renderCheckingSummary();
      case 'challan-register': return (
        <div className="space-y-3">
          <div className="glass-card p-3 flex justify-between items-center">
            <span className="text-sm text-slate-500">{data.count} challans</span>
            <span className="text-lg font-bold text-indigo-600">Total: {formatCurrency(data.total_amount)}</span>
          </div>
          {renderRegister(data.data, 'challan_date', 'total_amount', [{ key: 'party_name', label: 'Party' }, { key: 'status', label: 'Workflow', render: (i) => <span className={`capitalize text-xs px-2 py-0.5 rounded ${i.status === 'converted' ? 'bg-sky-100 text-sky-700' : 'bg-slate-100 text-slate-700'}`}>{i.status}</span> }])}
        </div>
      );
      default: return null;
    }
  };

  const needsDateFilter = !['checking-summary'].includes(activeReport);
  const needsSiteFilter = !['checking-summary', 'bank-book', 'party-outstanding'].includes(activeReport);
  const needsPartyTypeFilter = ['dues-summary', 'party-outstanding', 'bill-register', 'payment-register'].includes(activeReport);
  const canExport = ['bill-register', 'payment-register', 'challan-register', 'dues-summary', 'party-outstanding', 'site-profit'].includes(activeReport);

  const handleExport = async () => {
    try {
      toast.info('Generating Excel...');
      if (data?.report_contract === 'source-positions-v165' || data?.basis === 'supplier-settlement-v164') { await downloadSourceReport(data, 'excel', Boolean(registerView(data))); toast.success('Report downloaded!'); return; }
      const params = { report_type: activeReport };
      Object.entries(filters).forEach(([k, v]) => { if (v) params[k] = v; });
      const res = await reportsAPI.exportExcel(params);
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${activeReport}_${new Date().toISOString().slice(0,10)}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success('Report downloaded!');
    } catch (e) {
      toast.error('Failed to export report');
    }
  };

  const handleExportPdf = async () => {
    try {
      toast.info('Generating PDF...');
      if (data?.report_contract === 'source-positions-v165' || data?.basis === 'supplier-settlement-v164') { await downloadSourceReport(data, 'pdf', Boolean(registerView(data))); toast.success('PDF downloaded!'); return; }
      const params = { report_type: activeReport };
      Object.entries(filters).forEach(([k, v]) => { if (v) params[k] = v; });
      const res = await reportsAPI.exportPdf(params);
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${activeReport}_${new Date().toISOString().slice(0,10)}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success('PDF downloaded!');
    } catch (e) {
      toast.error('Failed to export PDF');
    }
  };

  return (
    <div className="min-h-screen min-w-0 max-w-full" data-testid="legacy-reports-page" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#f8fafc 100%)' }}>
      <div className="max-w-7xl min-w-0 mx-auto py-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-800" data-testid="reports-title">Reports Center</h1>
        <p className="text-slate-500 mt-1">Dynamic reports across all modules</p>
      </div>

      {/* Report Selector */}
      <div className="glass-card p-4">
        <div className="flex flex-wrap gap-2">
          {REPORT_SECTIONS.map(section => (
            <button
              key={section.id}
              onClick={() => { setActiveReport(section.id); setData(null); }}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${
                activeReport === section.id
                  ? `${section.color} shadow-md scale-105`
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
              data-testid={`report-tab-${section.id}`}
            >
              <section.icon className="w-4 h-4" />
              {section.label}
            </button>
          ))}
        </div>
      </div>

      {/* Filters */}
      {(needsDateFilter || needsSiteFilter || needsPartyTypeFilter) && (
        <div className="glass-card p-4">
          <div className="flex flex-wrap items-end gap-4">
            {needsSiteFilter && (
              <div className="w-48">
                <label className="text-xs text-slate-500 mb-1 block">Site</label>
                <Select value={filters.site_id || "all"} onValueChange={(v) => setFilters(f => ({ ...f, site_id: v === "all" ? "" : v }))}>
                  <SelectTrigger><SelectValue placeholder="All Sites" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Sites</SelectItem>
                    {sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            )}
            {needsPartyTypeFilter && (
              <div className="w-48">
                <label className="text-xs text-slate-500 mb-1 block">Party Type</label>
                <Select value={filters.party_type || "all"} onValueChange={(v) => setFilters(f => ({ ...f, party_type: v === "all" ? "" : v }))}>
                  <SelectTrigger><SelectValue placeholder="All Types" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Types</SelectItem>
                    <SelectItem value="supplier">Supplier</SelectItem>
                    <SelectItem value="subcontractor">Subcontractor</SelectItem>
                    <SelectItem value="labour_contractor">Labour Contractor</SelectItem>
                    <SelectItem value="staff">Staff</SelectItem>
                    <SelectItem value="lender">Lender</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            )}
            {needsDateFilter && (
              <>
                <div className="w-40">
                  <label className="text-xs text-slate-500 mb-1 block">From Date</label>
                  <Input type="date" value={filters.from_date} onChange={(e) => setFilters(f => ({ ...f, from_date: e.target.value }))} />
                </div>
                <div className="w-40">
                  <label className="text-xs text-slate-500 mb-1 block">To Date</label>
                  <Input type="date" value={filters.to_date} onChange={(e) => setFilters(f => ({ ...f, to_date: e.target.value }))} />
                </div>
              </>
            )}
            <Button onClick={loadReport} className="btn-glossy-primary" data-testid="apply-filters-btn">
              <Filter className="w-4 h-4 mr-2" />Apply
            </Button>
            {canExport && data && (
              <Button onClick={handleExport} variant="outline" className="text-emerald-600 border-emerald-200 hover:bg-emerald-50" data-testid="export-excel-btn">
                <Download className="w-4 h-4 mr-2" />Excel
              </Button>
            )}
            {canExport && data && (
              <Button onClick={handleExportPdf} variant="outline" className="text-red-600 border-red-200 hover:bg-red-50" data-testid="export-pdf-btn">
                <Download className="w-4 h-4 mr-2" />PDF
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Report Content */}
      {renderContent()}
      </div>
    </div>
  );
};

export default ReportsPage;
