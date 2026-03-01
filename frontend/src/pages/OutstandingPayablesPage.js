import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { outstandingAPI, formatCurrency, partyTypeAPI } from '../services/api';
import { Loader2, Filter, AlertTriangle, Phone, Search, Download } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';

const API = process.env.REACT_APP_BACKEND_URL;

const PARTY_TYPE_OPTS_DEFAULT = [
  { value: 'supplier', label: 'Supplier' },
  { value: 'labour', label: 'Labour' },
  { value: 'sub_contractor', label: 'Subcontractor' },
  { value: 'staff', label: 'Staff' },
  { value: 'transporter', label: 'Transporter' },
  { value: 'bg_charge', label: 'BG Charges' },
  { value: 'other', label: 'Other' },
];

const OutstandingPayablesPage = () => {
  const { sites } = useSite();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState({ site_ids_arr: [], party_types_arr: [], date_from: '', date_to: '' });
  const [PARTY_TYPE_OPTS, setPartyTypeOpts] = useState(PARTY_TYPE_OPTS_DEFAULT);

  useEffect(() => {
    partyTypeAPI.list().then(r => {
      const types = (r.data?.party_types || []).map(pt => ({ value: pt.code, label: pt.label }));
      if (types.length) setPartyTypeOpts([...types, { value: 'bg_charge', label: 'BG Charges' }, { value: 'other', label: 'Other' }]);
    }).catch(() => {});
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_ids_arr.length)   params.site_ids    = filters.site_ids_arr.join(',');
      if (filters.party_types_arr.length) params.party_types = filters.party_types_arr.join(',');
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to)   params.date_to   = filters.date_to;
      const res = await outstandingAPI.payables(params);
      setData(res.data);
    } catch { toast.error('Failed to load payables'); }
    finally { setLoading(false); }
  }, [filters]);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, []);

  const filteredData = (data?.data || []).filter(r =>
    !search || r.party_name?.toLowerCase().includes(search.toLowerCase()) || r.party_type?.toLowerCase().includes(search.toLowerCase())
  );

  const handleExportCSV = () => {
    if (!filteredData.length) return;
    const headers = ['Party Name', 'Type', 'Sites', 'Billed', 'Paid', 'Pending', 'Age (days)'];
    const rows = filteredData.map(r => [r.party_name, r.party_type, r.sites, r.total_billed, r.total_paid, r.pending, r.oldest_pending_days]);
    const csv = [headers, ...rows].map(r => r.map(v => `"${v}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `outstanding_payables_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success('CSV exported');
  };

  const columns = [
    {
      key: 'party_name', label: 'Party', priority: 1,
      render: (r) => (
        <div>
          <p className="font-medium text-slate-800">{r.party_name}</p>
          {r.phone && <p className="text-xs text-slate-400 flex items-center gap-1 mt-0.5"><Phone className="w-3 h-3" />{r.phone}</p>}
        </div>
      )
    },
    {
      key: 'pending', label: 'Pending', priority: 1, align: 'right',
      render: (r) => <span className="font-bold text-red-700">{formatCurrency(r.pending)}</span>
    },
    {
      key: 'party_type', label: 'Type', priority: 2,
      render: (r) => <span className="inline-flex px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700">{r.party_type}</span>
    },
    { key: 'sites', label: 'Sites', priority: 3, render: (r) => <span className="text-xs text-slate-600 truncate max-w-[200px] block">{r.sites}</span> },
    { key: 'total_billed', label: 'Billed', priority: 2, align: 'right', render: (r) => <span className="text-slate-700">{formatCurrency(r.total_billed)}</span> },
    { key: 'total_paid', label: 'Paid', priority: 2, align: 'right', render: (r) => <span className="text-emerald-700">{formatCurrency(r.total_paid)}</span> },
    {
      key: 'oldest_pending_days', label: 'Age', priority: 3, align: 'center',
      render: (r) => <span className={`text-xs font-medium ${r.oldest_pending_days > 90 ? 'text-red-600' : r.oldest_pending_days > 30 ? 'text-amber-600' : 'text-slate-600'}`}>{r.oldest_pending_days}d</span>
    },
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#fff1f2 0%,#fce7f3 50%,#fff7ed 100%)' }} data-testid="outstanding-payables-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#e11d48,#be123c)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(225,29,72,0.3)' }}>
                <AlertTriangle style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Outstanding Payables</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>Universal view — all party types</p>
              </div>
            </div>
            <Button size="sm" variant="outline" onClick={handleExportCSV} disabled={!filteredData.length} data-testid="export-csv-btn">
              <Download className="w-4 h-4 mr-1" />CSV
            </Button>
          </div>
        </FloatCard>

        {/* Filters */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
          style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px' }} data-testid="payables-filters">
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
              <MultiSelectDropdown
                options={PARTY_TYPE_OPTS} selected={filters.party_types_arr}
                onChange={v => setFilters(f => ({ ...f, party_types_arr: v }))}
                placeholder="All Party Types" allLabel="All Types"
                data-testid="filter-party-type"
              />
              <MultiSelectDropdown
                options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
                selected={filters.site_ids_arr}
                onChange={v => setFilters(f => ({ ...f, site_ids_arr: v }))}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-site"
              />
              <input type="date" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))}
                data-testid="filter-date-from"
                style={{ height: 36, paddingLeft: 10, fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
              <input type="date" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))}
                data-testid="filter-date-to"
                style={{ height: 36, paddingLeft: 10, fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
              <button onClick={load} data-testid="apply-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#e11d48', borderRadius: 8, cursor: 'pointer', background: 'rgba(225,29,72,0.08)', border: '1px solid rgba(225,29,72,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>
          </div>
        </FloatCard>

        {/* Summary Tiles */}
        {data?.summary && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }} data-testid="payables-summary">
            <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
              <div style={{ padding: '12px 14px' }}>
                <p style={{ fontSize: 9, color: '#e11d48', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 4px' }}>Total Pending</p>
                <p style={{ fontSize: 18, fontWeight: 900, color: '#e11d48', margin: 0 }}>{formatCurrency(data.summary.total_pending)}</p>
              </div>
            </FloatCard>
            <FloatCard bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" accent="#64748b" shadow="100,116,139">
              <div style={{ padding: '12px 14px' }}>
                <p style={{ fontSize: 9, color: '#64748b', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 4px' }}>Total Parties</p>
                <p style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>{data.summary.total_parties}</p>
              </div>
            </FloatCard>
            {(data.by_type || []).slice(0, 4).map(bt => (
              <FloatCard key={bt.type} bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
                <div style={{ padding: '12px 14px' }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 4px' }}>{bt.type} ({bt.count})</p>
                  <p style={{ fontSize: 14, fontWeight: 900, color: '#0f172a', margin: 0 }}>{formatCurrency(bt.pending)}</p>
                </div>
              </FloatCard>
            ))}
          </div>
        )}

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input className="pl-10" placeholder="Search party name..." value={search} onChange={e => setSearch(e.target.value)} data-testid="search-payables" />
        </div>

        {/* Table */}
        {loading ? (
          <SkeletonTable rows={6} cols={5} />
        ) : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#e11d48" shadow="225,29,72">
            <ResponsiveTable
              columns={columns}
              data={filteredData}
              keyField="party_id"
              emptyMessage="No outstanding payables"
              testIdPrefix="payables"
              footer={filteredData.length > 0 && (
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 14px', fontSize: 11, borderTop: '1px solid rgba(225,29,72,0.08)' }}>
                  <span style={{ color: '#64748b' }}>{filteredData.length} parties</span>
                  <span style={{ fontWeight: 800, color: '#e11d48' }}>Total: {formatCurrency(filteredData.reduce((s, r) => s + r.pending, 0))}</span>
                </div>
              )}
            />
          </FloatCard>
        )}
      </div>
    </div>
  );
};

export default OutstandingPayablesPage;
