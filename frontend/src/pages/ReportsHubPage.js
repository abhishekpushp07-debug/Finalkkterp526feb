import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search, BarChart3, Wallet, Package, IndianRupee, Building2, Users,
  ClipboardCheck, ChevronRight, Loader2, FileSpreadsheet, FileText, Truck, CreditCard, TrendingUp
} from 'lucide-react';
import { Input } from '../components/ui/input';
import { toast } from 'sonner';
import axios from '../services/managedAxios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

import { FloatCard, SectionLabel, PageWrapperWide, PALETTE } from '../components/Theme.jsx';

const SECTION_META = {
  quick_suppliers: { icon: Truck },
  quick_sites:     { icon: Building2 },
  quick_people:    { icon: Users },
  quick_company:   { icon: TrendingUp },
  quick_payments:  { icon: CreditCard },
  financial:       { icon: IndianRupee },
  inventory_comp:  { icon: Package },
  projects:        { icon: Building2 },
  parties:         { icon: Users },
  operations:      { icon: ClipboardCheck },
  expense:         { icon: Wallet },
  inventory_new:   { icon: Package },
};

const SECTION_COLORS = {
  quick_suppliers: PALETTE[2],
  quick_sites:     PALETTE[6],
  quick_people:    PALETTE[1],
  quick_company:   PALETTE[0],
  quick_payments:  PALETTE[4],
  financial:       PALETTE[0],
  inventory_comp:  PALETTE[6],
  projects:        PALETTE[1],
  parties:         PALETTE[2],
  operations:      PALETTE[4],
  expense:         PALETTE[5],
  inventory_new:   PALETTE[3],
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

  if (loading) return <div style={{ display: 'flex', justifyContent: 'center', padding: '80px 0' }}><Loader2 style={{ width: 32, height: 32, color: '#0d9488', animation: 'spin 1s linear infinite' }} /></div>;

  return (
    <PageWrapperWide data-testid="reports-hub">
      {/* Header card */}
      <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
        <div style={{ padding: '20px' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, marginBottom: 16 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#14b8a6,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(20,184,166,0.35)' }}>
                <BarChart3 style={{ width: 20, height: 20, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }}>Reports Hub</h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>{allReports.length} reports across {Object.keys(stats).length} sections</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {Object.entries(stats).map(([group, count]) => (
                <span key={group} style={{ fontSize: 9, fontWeight: 800, padding: '3px 10px', borderRadius: 20, background: 'rgba(13,148,136,0.08)', color: '#0d9488', border: '1px solid rgba(13,148,136,0.15)' }}>
                  {group}: {count}
                </span>
              ))}
            </div>
          </div>

          {/* Search */}
          <div style={{ position: 'relative' }}>
            <Search style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', width: 16, height: 16, color: '#94a3b8' }} />
            <input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search all reports... (e.g. profit, stock, supplier, cash flow)"
              data-testid="reports-hub-search"
              style={{
                width: '100%', height: 42, paddingLeft: 40, paddingRight: search ? 80 : 16,
                fontSize: 13, border: '1px solid rgba(13,148,136,0.2)', borderRadius: 12,
                background: 'rgba(13,148,136,0.04)', outline: 'none', color: '#0f172a',
                boxSizing: 'border-box',
              }}
              onFocus={e => e.target.style.borderColor = '#0d9488'}
              onBlur={e => e.target.style.borderColor = 'rgba(13,148,136,0.2)'}
            />
            {search && <span style={{ position: 'absolute', right: 14, top: '50%', transform: 'translateY(-50%)', fontSize: 9, color: '#94a3b8', fontWeight: 700 }}>{filtered.length} results</span>}
          </div>
        </div>
      </FloatCard>

      {/* Results */}
      {Object.keys(grouped).length === 0 ? (
        <div style={{ textAlign: 'center', padding: '60px 0' }}>
          <BarChart3 style={{ width: 48, height: 48, margin: '0 auto 12px', color: '#cbd5e1' }} />
          <p style={{ color: '#64748b', fontSize: 14 }}>No reports match "{search}"</p>
          <button onClick={() => setSearch('')} style={{ fontSize: 12, color: '#0d9488', marginTop: 8, background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline' }}>Clear search</button>
        </div>
      ) : (
        Object.entries(grouped).map(([group, sections], gi) => {
          const groupPal = PALETTE[gi % PALETTE.length];
          return (
            <div key={group}>
              <SectionLabel text={group} />
              {Object.entries(sections).map(([sectionLabel, reports]) => {
                const secKey = reports[0]?.section;
                const pal = SECTION_COLORS[secKey] || PALETTE[0];
                const Icon = SECTION_META[secKey]?.icon || BarChart3;
                return (
                  <div key={sectionLabel} style={{ marginBottom: 20 }}>
                    {/* Section header */}
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
                      <div style={{ width: 26, height: 26, borderRadius: 8, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                        <Icon style={{ width: 14, height: 14, color: '#fff' }} />
                      </div>
                      <span style={{ fontSize: 12, fontWeight: 800, color: '#0f172a' }}>{sectionLabel}</span>
                      <span style={{ fontSize: 9, color: '#94a3b8', fontWeight: 700 }}>({reports.length})</span>
                    </div>

                    {/* Report cards grid */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 10 }}>
                      {reports.map(r => (
                        <FloatCard key={r.id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow} onClick={() => navigate(r.path)}
                          data-testid={`hub-report-${r.id}`}>
                          <div style={{ padding: '12px 14px', display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 8 }}>
                            <div style={{ flex: 1, minWidth: 0 }}>
                              <p style={{ fontSize: 11, fontWeight: 800, color: '#0f172a', margin: 0, lineHeight: 1.4 }}>{r.name}</p>
                              <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0', lineHeight: 1.4, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>{r.description}</p>
                            </div>
                            <ChevronRight style={{ width: 13, height: 13, color: pal.accent, flexShrink: 0, marginTop: 2 }} />
                          </div>
                        </FloatCard>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          );
        })
      )}
    </PageWrapperWide>
  );
};

export default ReportsHubPage;
