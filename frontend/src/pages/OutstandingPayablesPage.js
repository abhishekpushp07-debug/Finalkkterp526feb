import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { outstandingAPI, formatCurrency } from '../services/api';
import { Loader2, Filter, AlertTriangle, Phone, Search, Download } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';

const API = process.env.REACT_APP_BACKEND_URL;

const PARTY_TYPE_OPTS = [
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
    <div className="space-y-4 sm:space-y-6" data-testid="outstanding-payables-page">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-3">
          <div className="p-2 sm:p-2.5 rounded-xl bg-gradient-to-br from-red-500 to-rose-600">
            <AlertTriangle className="w-5 h-5 sm:w-6 sm:h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900">Outstanding Payables</h1>
            <p className="text-xs sm:text-sm text-slate-500">Universal view - all party types</p>
          </div>
        </div>
        <Button size="sm" variant="outline" onClick={handleExportCSV} disabled={!filteredData.length} data-testid="export-csv-btn">
          <Download className="w-4 h-4 mr-1" /> CSV
        </Button>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-2 sm:flex sm:flex-wrap gap-2 sm:gap-3 items-end bg-white border border-slate-200 rounded-xl p-3 sm:p-4" data-testid="payables-filters">
        <div>
          <label className="text-xs text-slate-500 block mb-1">Party Type</label>
          <Select value={filters.party_types || 'all'} onValueChange={v => setFilters(f => ({ ...f, party_types: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-full sm:w-[160px] h-9" data-testid="filter-party-type"><SelectValue placeholder="All Types" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              {partyTypes.map(pt => <SelectItem key={pt.value} value={pt.value}>{pt.label}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">Site</label>
          <Select value={filters.site_ids || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_ids: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-full sm:w-[180px] h-9" data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">From</label>
          <Input type="date" className="h-9" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} data-testid="filter-date-from" />
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">To</label>
          <Input type="date" className="h-9" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} data-testid="filter-date-to" />
        </div>
        <Button size="sm" className="h-9 col-span-2 sm:col-span-1" onClick={load} data-testid="apply-filters-btn">
          <Filter className="w-4 h-4 mr-1" />Apply
        </Button>
      </div>

      {/* Summary Tiles */}
      {data?.summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4" data-testid="payables-summary">
          <div className="bg-white border border-slate-200 rounded-lg p-3 sm:p-4">
            <p className="text-xs text-slate-500 uppercase font-medium">Total Parties</p>
            <p className="text-xl sm:text-2xl font-bold text-slate-900 mt-1">{data.summary.total_parties}</p>
          </div>
          <div className="bg-white border border-red-200 rounded-lg p-3 sm:p-4">
            <p className="text-xs text-red-500 uppercase font-medium">Total Pending</p>
            <p className="text-xl sm:text-2xl font-bold text-red-700 mt-1">{formatCurrency(data.summary.total_pending)}</p>
          </div>
          {(data.by_type || []).slice(0, 4).map(bt => (
            <div key={bt.type} className="bg-white border border-slate-200 rounded-lg p-3 sm:p-4">
              <p className="text-xs text-slate-500 uppercase font-medium truncate">{bt.type} ({bt.count})</p>
              <p className="text-base sm:text-lg font-bold text-slate-900 mt-1">{formatCurrency(bt.pending)}</p>
            </div>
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
        <ResponsiveTable
          columns={columns}
          data={filteredData}
          keyField="party_id"
          emptyMessage="No outstanding payables"
          testIdPrefix="payables"
          footer={filteredData.length > 0 && (
            <div className="flex justify-between text-sm">
              <span className="text-slate-600">{filteredData.length} parties</span>
              <span className="font-bold text-red-700">Total: {formatCurrency(filteredData.reduce((s, r) => s + r.pending, 0))}</span>
            </div>
          )}
        />
      )}
    </div>
  );
};

export default OutstandingPayablesPage;
