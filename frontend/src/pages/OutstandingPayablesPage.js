import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { outstandingAPI, partyAPI, formatCurrency } from '../services/api';
import {
  Loader2, Filter, AlertTriangle, ChevronDown, ChevronRight, Phone, Building2, Search
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';

const partyTypes = [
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
  const [filters, setFilters] = useState({ site_ids: '', party_types: '', date_from: '', date_to: '' });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_ids) params.site_ids = filters.site_ids;
      if (filters.party_types) params.party_types = filters.party_types;
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const res = await outstandingAPI.payables(params);
      setData(res.data);
    } catch { toast.error('Failed to load payables'); }
    finally { setLoading(false); }
  }, [filters]);

  useEffect(() => { load(); }, []);

  const filteredData = (data?.data || []).filter(r =>
    !search || r.party_name?.toLowerCase().includes(search.toLowerCase()) || r.party_type?.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6" data-testid="outstanding-payables-page">
      <div className="flex items-center gap-3">
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-red-500 to-rose-600">
          <AlertTriangle className="w-6 h-6 text-white" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Outstanding Payables</h1>
          <p className="text-sm text-slate-500">Universal view - all party types</p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-xl p-4" data-testid="payables-filters">
        <div>
          <label className="text-xs text-slate-500 block mb-1">Party Type</label>
          <Select value={filters.party_types || 'all'} onValueChange={v => setFilters(f => ({ ...f, party_types: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[160px] h-9" data-testid="filter-party-type"><SelectValue placeholder="All Types" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              {partyTypes.map(pt => <SelectItem key={pt.value} value={pt.value}>{pt.label}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">Site</label>
          <Select value={filters.site_ids || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_ids: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[180px] h-9" data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">From</label>
          <Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} data-testid="filter-date-from" />
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">To</label>
          <Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} data-testid="filter-date-to" />
        </div>
        <Button size="sm" className="h-9" onClick={load} data-testid="apply-filters-btn">
          <Filter className="w-4 h-4 mr-1" />Apply
        </Button>
      </div>

      {/* Summary Tiles */}
      {data?.summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4" data-testid="payables-summary">
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <p className="text-xs text-slate-500 uppercase font-medium">Total Parties</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">{data.summary.total_parties}</p>
          </div>
          <div className="bg-white border border-red-200 rounded-lg p-4">
            <p className="text-xs text-red-500 uppercase font-medium">Total Pending</p>
            <p className="text-2xl font-bold text-red-700 mt-1">{formatCurrency(data.summary.total_pending)}</p>
          </div>
          {(data.by_type || []).map(bt => (
            <div key={bt.type} className="bg-white border border-slate-200 rounded-lg p-4">
              <p className="text-xs text-slate-500 uppercase font-medium">{bt.type} ({bt.count})</p>
              <p className="text-lg font-bold text-slate-900 mt-1">{formatCurrency(bt.pending)}</p>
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
        <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-red-500" /></div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="payables-table">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Party</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Type</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Sites</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Billed</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Paid</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Pending</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Age (days)</th>
                </tr>
              </thead>
              <tbody>
                {filteredData.length === 0 ? (
                  <tr><td colSpan={7} className="py-8 text-center text-slate-400">No outstanding payables</td></tr>
                ) : filteredData.map((r, i) => (
                  <tr key={i} className="border-b border-slate-100 hover:bg-slate-50" data-testid={`payable-row-${i}`}>
                    <td className="py-3 px-4">
                      <p className="font-medium text-slate-800">{r.party_name}</p>
                      {r.phone && <p className="text-xs text-slate-400 flex items-center gap-1 mt-0.5"><Phone className="w-3 h-3" />{r.phone}</p>}
                    </td>
                    <td className="py-3 px-4">
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700">
                        {r.party_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-600 text-xs max-w-[200px] truncate">{r.sites}</td>
                    <td className="py-3 px-4 text-right text-slate-700">{formatCurrency(r.total_billed)}</td>
                    <td className="py-3 px-4 text-right text-emerald-700">{formatCurrency(r.total_paid)}</td>
                    <td className="py-3 px-4 text-right font-bold text-red-700">{formatCurrency(r.pending)}</td>
                    <td className="py-3 px-4 text-center">
                      <span className={`text-xs font-medium ${r.oldest_pending_days > 90 ? 'text-red-600' : r.oldest_pending_days > 30 ? 'text-amber-600' : 'text-slate-600'}`}>
                        {r.oldest_pending_days}d
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filteredData.length > 0 && (
            <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex justify-between">
              <span className="text-sm text-slate-600">{filteredData.length} parties</span>
              <span className="text-sm font-bold text-red-700">Total: {formatCurrency(filteredData.reduce((s, r) => s + r.pending, 0))}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default OutstandingPayablesPage;
