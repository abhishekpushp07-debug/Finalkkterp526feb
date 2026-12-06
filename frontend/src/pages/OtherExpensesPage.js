import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { InactiveBand, InactiveChip, useSiteSegment } from '../components/reports/InactiveSegment';
import { formatCurrency } from '../services/api';
import { Loader2, ChevronDown, ChevronUp, Filter, Wallet, TrendingDown, Building2, X, RefreshCw } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { todayIST } from '../utils/istDate';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const PRESETS = [
  { label: 'Past 1 Year', fn: () => { const n = new Date(); return { from: `${n.getFullYear()-1}-${String(n.getMonth()+1).padStart(2,'0')}-${String(n.getDate()).padStart(2,'0')}`, to: todayIST() }; }},
  { label: 'Past 2 Years', fn: () => { const n = new Date(); return { from: `${n.getFullYear()-2}-${String(n.getMonth()+1).padStart(2,'0')}-${String(n.getDate()).padStart(2,'0')}`, to: todayIST() }; }},
  { label: 'Past 3 Years', fn: () => { const n = new Date(); return { from: `${n.getFullYear()-3}-${String(n.getMonth()+1).padStart(2,'0')}-${String(n.getDate()).padStart(2,'0')}`, to: todayIST() }; }},
  { label: 'This FY', fn: () => { const n = new Date(); const fy = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear()-1; return { from: `${fy}-04-01`, to: todayIST() }; }},
];

const EXPENSE_TYPES = [
  { value: 'daily_kharch', label: 'Daily Kharch' },
  { value: 'loan_interest', label: 'Loan Interest' },
  { value: 'salary', label: 'Salary Expense' },
  { value: 'wallet_expense', label: 'Wallet / Roznamcha' },
  { value: 'p2_commission', label: 'P2 Commission' },
  { value: 'bg_charges', label: 'BG Charges' },
];

const TYPE_COLORS = {
  daily_kharch: { bg: 'bg-orange-50', border: 'border-orange-200', text: 'text-orange-700', accent: 'bg-orange-500' },
  loan_interest: { bg: 'bg-red-50', border: 'border-red-200', text: 'text-red-700', accent: 'bg-red-500' },
  salary: { bg: 'bg-blue-50', border: 'border-blue-200', text: 'text-blue-700', accent: 'bg-blue-500' },
  wallet_expense: { bg: 'bg-purple-50', border: 'border-purple-200', text: 'text-purple-700', accent: 'bg-purple-500' },
  p2_commission: { bg: 'bg-teal-50', border: 'border-teal-200', text: 'text-teal-700', accent: 'bg-teal-500' },
  bg_charges: { bg: 'bg-amber-50', border: 'border-amber-200', text: 'text-amber-700', accent: 'bg-amber-500' },
};

const OtherExpensesPage = () => {
  const { sites } = useSite();
  const [siteIds, setSiteIds] = useState([]);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [expTypes, setExpTypes] = useState([]);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const [expandedTypes, setExpandedTypes] = useState({});
  const siteSegment = useSiteSegment('by_site', data?.by_site);

  const load = useCallback(async () => {
    setLoading(true);
    const params = {};
    if (siteIds.length) params.site_id = siteIds.join(',');
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    if (expTypes.length) params.expense_types = expTypes.join(',');
    try {
      const r = await api.get('/api/other-expenses/summary', { params });
      setData(r.data);
    } catch { toast.error('Failed to load'); }
    finally { setLoading(false); }
  }, [siteIds, dateFrom, dateTo, expTypes]);

  useEffect(() => { load(); }, [load]);

  const applyPreset = (preset) => {
    const { from, to } = preset.fn();
    setDateFrom(from); setDateTo(to);
  };

  const toggleType = (type) => setExpandedTypes(p => ({ ...p, [type]: !p[type] }));
  const activeFilters = (siteIds.length ? 1 : 0) + (dateFrom ? 1 : 0) + (dateTo ? 1 : 0) + (expTypes.length ? 1 : 0);

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#fff7ed 0%,#fed7aa 30%,#f8fafc 100%)' }} data-testid="other-expenses-page">
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">      <div className="flex items-center gap-3">
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-red-500 to-orange-600"><Wallet className="w-6 h-6 text-white" /></div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Other Expenses</h1>
          <p className="text-sm text-slate-500">All non-supplier costs: Kharch, Interest, Salary, Wallet, P2, BG</p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">Sites</label>
            <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={siteIds} onChange={setSiteIds} placeholder="All Sites" allLabel="All Sites (incl. Office)" />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">Expense Types</label>
            <MultiSelectDropdown options={EXPENSE_TYPES} selected={expTypes} onChange={setExpTypes} placeholder="All Types" allLabel="All Types" />
          </div>
        </div>
        <button type="button" onClick={() => setShowFilters(!showFilters)} className="flex items-center gap-2 text-sm text-slate-500 hover:text-slate-700">
          <Filter className="w-3.5 h-3.5" /><span>Date & Period Filters</span>
          {activeFilters > 0 && <span className="px-1.5 py-0.5 rounded-full bg-teal-100 text-teal-700 text-[10px] font-bold">{activeFilters}</span>}
          {showFilters ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </button>
        {showFilters && (
          <div className="space-y-3 pt-2 border-t border-slate-100">
            <div className="flex flex-wrap gap-2">
              {PRESETS.map(p => (
                <button key={p.label} type="button" onClick={() => applyPreset(p)} className="px-3 py-1.5 text-xs font-medium bg-slate-100 hover:bg-teal-100 text-slate-700 hover:text-teal-800 rounded-lg transition-colors">{p.label}</button>
              ))}
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div><label className="text-[10px] text-slate-500">Custom From</label><Input type="date" className="h-8 text-xs" value={dateFrom} onChange={e => setDateFrom(e.target.value)} /></div>
              <div><label className="text-[10px] text-slate-500">Custom To</label><Input type="date" className="h-8 text-xs" value={dateTo} onChange={e => setDateTo(e.target.value)} /></div>
              <div className="flex items-end gap-2">
                <Button size="sm" className="h-8 text-xs bg-teal-600" onClick={load}><RefreshCw className="w-3 h-3 mr-1" />Apply</Button>
                <Button size="sm" variant="ghost" className="h-8 text-xs" onClick={() => { setDateFrom(''); setDateTo(''); setExpTypes([]); setSiteIds([]); }}><X className="w-3 h-3 mr-1" />Clear</Button>
              </div>
            </div>
          </div>
        )}
      </div>

      {loading ? <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-red-400" /></div> : data ? (
        <>
          {/* Grand Total KPI */}
          <div className="bg-gradient-to-r from-red-500 to-orange-500 rounded-2xl p-6 text-white">
            <p className="text-sm opacity-80">Total Other Expenses</p>
            <p className="text-4xl font-bold mt-1">{formatCurrency(data.tiles?.grand_total || 0)}</p>
            <div className="flex gap-6 mt-3 text-sm opacity-90">
              <span>{data.tiles?.expense_categories || 0} categories</span>
              <span>Top: {data.tiles?.top_category} ({formatCurrency(data.tiles?.top_category_amount || 0)})</span>
            </div>
          </div>

          {/* By Type KPI Cards */}
          <div className="space-y-3">
            <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wide">Expense Breakdown by Type</h2>
            {data.by_type?.map(t => {
              const color = TYPE_COLORS[t.type] || TYPE_COLORS.daily_kharch;
              const detail = data.details?.[t.type] || {};
              const expanded = expandedTypes[t.type];
              const pct = data.tiles?.grand_total > 0 ? Math.round(t.total / data.tiles.grand_total * 100) : 0;
              return (
                <div key={t.type} className={`rounded-xl border ${color.border} ${color.bg} overflow-hidden`}>
                  <button type="button" onClick={() => toggleType(t.type)} className="w-full p-4 flex items-center justify-between">
                    <div className="flex min-w-0 items-center gap-3">
                      <div className={`w-10 h-10 shrink-0 rounded-lg ${color.accent} flex items-center justify-center`}><TrendingDown className="w-5 h-5 text-white" /></div>
                      <div className="min-w-0 break-words text-left">
                        <h3 className={`font-bold text-sm ${color.text}`}>{t.label}</h3>
                        <p className="text-[10px] text-slate-500">{detail.source || ''} — {t.count} entries</p>
                      </div>
                    </div>
                    <div className="flex shrink-0 items-center gap-2 sm:gap-4">
                      <div className="text-right">
                        <p className={`text-lg font-bold ${color.text}`}>{formatCurrency(t.total)}</p>
                        <p className="text-[10px] text-slate-400">{pct}% of total</p>
                      </div>
                      {/* Progress bar */}
                      <div className="hidden w-16 h-2 bg-white/60 rounded-full overflow-hidden sm:block"><div className={`h-full ${color.accent} rounded-full`} style={{ width: `${pct}%` }} /></div>
                      {expanded ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
                    </div>
                  </button>
                  {expanded && (
                    <div className="px-4 pb-4 space-y-2">
                      {detail.by_site && (
                        <div>
                          <p className="text-[10px] text-slate-500 uppercase font-semibold mb-1">Site-wise</p>
                          <div className="flex flex-wrap gap-2">
                            {detail.by_site.map((s, i) => (
                              <div key={i} className="px-3 py-1.5 bg-white rounded-lg border border-slate-200">
                                <p className="text-[10px] text-slate-500">{s.site}</p>
                                <p className="text-sm font-bold text-slate-800">{formatCurrency(s.amount)}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                      {detail.by_category && (
                        <div>
                          <p className="text-[10px] text-slate-500 uppercase font-semibold mb-1">Category-wise</p>
                          <div className="flex flex-wrap gap-2">
                            {detail.by_category.map((c, i) => (
                              <div key={i} className="px-3 py-1.5 bg-white rounded-lg border border-slate-200">
                                <p className="text-[10px] text-slate-500">{c.category}</p>
                                <p className="text-sm font-bold">{formatCurrency(c.amount)}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                      {detail.by_lender && (
                        <div>
                          <p className="text-[10px] text-slate-500 uppercase font-semibold mb-1">Lender-wise</p>
                          <div className="flex flex-wrap gap-2">
                            {detail.by_lender.map((l, i) => (
                              <div key={i} className="px-3 py-1.5 bg-white rounded-lg border border-slate-200">
                                <p className="text-[10px] text-slate-500">{l.lender}</p>
                                <p className="text-sm font-bold">{formatCurrency(l.amount)}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Site Summary */}
          {data.by_site?.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wide mb-3 flex items-center gap-2">
                <Building2 className="w-4 h-4" />Site-wise Total Other Expenses
              </h2>
              <div className="space-y-2">
                {(siteSegment?.rows || data.by_site).map((s, i) => {
                  const pct = data.tiles?.grand_total > 0 ? Math.round(s.total / data.tiles.grand_total * 100) : 0;
                  const off = siteSegment && i >= siteSegment.split;
                  return (
                    <React.Fragment key={i}>
                    {siteSegment && i === siteSegment.split && <InactiveBand testId="other-expenses-inactive-heading" />}
                    <div className="flex items-center gap-3" data-site-status={siteSegment ? (off ? 'inactive' : 'active') : undefined}>
                      <span className="text-sm font-medium text-slate-700 w-32 truncate" title={s.site}>{s.site}</span>
                      {off && <InactiveChip status="inactive" testId={`other-expenses-inactive-chip-${i}`} />}
                      <div className="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-gradient-to-r from-red-400 to-orange-400 rounded-full flex items-center justify-end pr-2" style={{ width: `${Math.max(pct, 5)}%` }}>
                          <span className="text-[10px] text-white font-bold">{pct}%</span>
                        </div>
                      </div>
                      <span className="text-sm font-bold text-slate-800 w-28 text-right">{formatCurrency(s.total)}</span>
                    </div>
                    </React.Fragment>
                  );
                })}
              </div>
            </div>
          )}
        </>
      ) : null}
      </div>
    </div>
  );
};

export default OtherExpensesPage;
