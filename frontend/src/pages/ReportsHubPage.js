import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search, BarChart3, Wallet, Package, IndianRupee, Building2, Users,
  ClipboardCheck, ChevronRight, Loader2, FileSpreadsheet, FileText, Truck, CreditCard, TrendingUp
} from 'lucide-react';
import { Input } from '../components/ui/input';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const SECTION_META = {
  quick_suppliers: { icon: Truck, color: 'from-orange-500 to-orange-700', bg: 'bg-orange-50 border-orange-200', label: 'Quick Reports' },
  quick_sites: { icon: Building2, color: 'from-sky-500 to-sky-700', bg: 'bg-sky-50 border-sky-200', label: 'Quick Reports' },
  quick_people: { icon: Users, color: 'from-violet-500 to-violet-700', bg: 'bg-violet-50 border-violet-200', label: 'Quick Reports' },
  quick_company: { icon: TrendingUp, color: 'from-teal-500 to-teal-700', bg: 'bg-teal-50 border-teal-200', label: 'Quick Reports' },
  quick_payments: { icon: CreditCard, color: 'from-rose-500 to-rose-700', bg: 'bg-rose-50 border-rose-200', label: 'Quick Reports' },
  financial: { icon: IndianRupee, color: 'from-teal-600 to-teal-800', bg: 'bg-teal-50 border-teal-200', label: 'Full Reports' },
  inventory_comp: { icon: Package, color: 'from-sky-600 to-sky-800', bg: 'bg-sky-50 border-sky-200', label: 'Full Reports' },
  projects: { icon: Building2, color: 'from-violet-600 to-violet-800', bg: 'bg-violet-50 border-violet-200', label: 'Full Reports' },
  parties: { icon: Users, color: 'from-orange-600 to-orange-800', bg: 'bg-orange-50 border-orange-200', label: 'Full Reports' },
  operations: { icon: ClipboardCheck, color: 'from-rose-600 to-rose-800', bg: 'bg-rose-50 border-rose-200', label: 'Full Reports' },
  expense: { icon: Wallet, color: 'from-amber-600 to-amber-800', bg: 'bg-amber-50 border-amber-200', label: 'Expense Reports' },
  inventory_new: { icon: Package, color: 'from-emerald-600 to-emerald-800', bg: 'bg-emerald-50 border-emerald-200', label: 'Inventory Reports' },
};

const ReportsHubPage = () => {
  const navigate = useNavigate();
  const [allReports, setAllReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const [comp, simple, expense, inv] = await Promise.all([
          api.get('/api/reports/catalog').catch(() => ({ data: { sections: [] } })),
          api.get('/api/simple-reports/catalog').catch(() => ({ data: { sections: [] } })),
          api.get('/api/expense-reports/catalog').catch(() => ({ data: { reports: [] } })),
          api.get('/api/inventory-reports/catalog').catch(() => ({ data: { reports: [] } })),
        ]);

        const reports = [];

        // Simple reports (25)
        const simpleKeyMap = { 'Suppliers': 'quick_suppliers', 'Sites / Projects': 'quick_sites', 'People / Individuals': 'quick_people', 'Company Profit & Summary': 'quick_company', 'Payments': 'quick_payments' };
        for (const sec of (simple.data.sections || [])) {
          const sKey = simpleKeyMap[sec.name] || 'quick_suppliers';
          for (const r of (sec.reports || [])) {
            reports.push({ id: `simple-${sec.name}-${r.id}`, name: r.name, description: r.description, section: sKey, sectionLabel: sec.name, group: 'Quick Reports', path: '/reports', endpoint: r.endpoint });
          }
        }

        // Comprehensive reports (60)
        const compKeyMap = { 'financial': 'financial', 'inventory': 'inventory_comp', 'projects': 'projects', 'parties': 'parties', 'operations': 'operations' };
        for (const sec of (comp.data.sections || [])) {
          const sKey = compKeyMap[sec.id] || sec.id;
          for (const r of (sec.reports || [])) {
            reports.push({ id: `comp-${sec.id}-${r.id}`, name: r.name, description: r.description, section: sKey, sectionLabel: sec.name, group: 'Full Reports (60)', path: '/reports/advanced', endpoint: r.endpoint });
          }
        }

        // Expense reports (10)
        for (const r of (expense.data.reports || [])) {
          reports.push({ id: `expense-${r.id}`, name: r.name, description: r.description, section: 'expense', sectionLabel: 'Expense Reports', group: 'Expense Reports', path: '/reports/expenses', endpoint: r.endpoint });
        }

        // Inventory reports (10)
        for (const r of (inv.data.reports || [])) {
          reports.push({ id: `inv-${r.id}`, name: r.name, description: r.description, section: 'inventory_new', sectionLabel: 'Inventory Reports', group: 'Inventory Reports', path: '/reports/inventory', endpoint: r.endpoint });
        }

        setAllReports(reports);
      } catch { toast.error('Failed to load reports'); }
      finally { setLoading(false); }
    };
    load();
  }, []);

  const filtered = useMemo(() => {
    if (!search.trim()) return allReports;
    const q = search.toLowerCase();
    return allReports.filter(r => 
      (r.name || '').toLowerCase().includes(q) || 
      (r.description || '').toLowerCase().includes(q) || 
      (r.sectionLabel || '').toLowerCase().includes(q) || 
      (r.group || '').toLowerCase().includes(q)
    );
  }, [allReports, search]);

  const grouped = useMemo(() => {
    const groups = {};
    for (const r of filtered) {
      if (!groups[r.group]) groups[r.group] = {};
      if (!groups[r.group][r.sectionLabel]) groups[r.group][r.sectionLabel] = [];
      groups[r.group][r.sectionLabel].push(r);
    }
    return groups;
  }, [filtered]);

  const stats = useMemo(() => {
    const g = {};
    for (const r of allReports) {
      g[r.group] = (g[r.group] || 0) + 1;
    }
    return g;
  }, [allReports]);

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-slate-400" /></div>;

  return (
    <div className="space-y-6" data-testid="reports-hub">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reports Hub</h1>
          <p className="text-sm text-slate-500 mt-1">{allReports.length} reports across {Object.keys(stats).length} sections — search anything</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {Object.entries(stats).map(([group, count]) => (
            <span key={group} className="text-xs px-3 py-1.5 rounded-full bg-slate-100 text-slate-600 font-medium">{group}: {count}</span>
          ))}
        </div>
      </div>

      {/* Search */}
      <div className="relative max-w-xl">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
        <Input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search all 105 reports... (e.g. profit, stock, supplier, cash)"
          className="pl-12 h-12 text-base border-slate-300 focus:border-sky-500"
          data-testid="reports-hub-search"
        />
        {search && (
          <span className="absolute right-4 top-1/2 -translate-y-1/2 text-xs text-slate-400">{filtered.length} results</span>
        )}
      </div>

      {/* Results */}
      {Object.keys(grouped).length === 0 ? (
        <div className="text-center py-16">
          <BarChart3 className="w-12 h-12 mx-auto text-slate-300 mb-3" />
          <p className="text-slate-500">No reports match "{search}"</p>
          <button onClick={() => setSearch('')} className="text-sm text-sky-600 mt-2 hover:underline">Clear search</button>
        </div>
      ) : (
        Object.entries(grouped).map(([group, sections]) => (
          <div key={group} className="space-y-4">
            <h2 className="text-lg font-bold text-slate-800 border-b border-slate-200 pb-2" data-testid={`hub-group-${group}`}>{group}</h2>
            {Object.entries(sections).map(([sectionLabel, reports]) => {
              const meta = SECTION_META[reports[0]?.section] || { icon: BarChart3, color: 'from-slate-500 to-slate-700', bg: 'bg-slate-50 border-slate-200' };
              const Icon = meta.icon;
              return (
                <div key={sectionLabel} className="space-y-2">
                  <div className="flex items-center gap-2 ml-1">
                    <div className={`w-6 h-6 rounded flex items-center justify-center bg-gradient-to-br ${meta.color}`}>
                      <Icon className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">{sectionLabel}</span>
                    <span className="text-xs text-slate-400">({reports.length})</span>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-2 ml-1">
                    {reports.map(r => (
                      <button
                        key={r.id}
                        onClick={() => navigate(r.path)}
                        className={`text-left p-3 rounded-lg border ${meta.bg} hover:shadow-md transition-all group`}
                        data-testid={`hub-report-${r.id}`}
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex-1 min-w-0">
                            <h3 className="font-medium text-slate-800 text-sm truncate">{r.name}</h3>
                            <p className="text-xs text-slate-500 mt-0.5 line-clamp-1">{r.description}</p>
                          </div>
                          <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-0.5 transition-transform flex-shrink-0 mt-0.5" />
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        ))
      )}
    </div>
  );
};

export default ReportsHubPage;
