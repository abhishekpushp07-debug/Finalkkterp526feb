import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { outstandingAPI, formatCurrency, formatDate } from '../services/api';
import {
  Loader2, Filter, TrendingUp, Plus, X, Search, Phone
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ServerSelect } from '../components/ServerSelect';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';

const RECEIVABLE_TYPE_OPTS = [
  { value: 'government', label: 'Government' },
  { value: 'supplier', label: 'Supplier' },
  { value: 'sub_contractor', label: 'Subcontractor' },
  { value: 'other', label: 'Other' },
];

const OutstandingReceivablesPage = () => {
  const { sites } = useSite();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState({ site_ids_arr: [], receivable_types_arr: [], date_from: '', date_to: '' });
  const [showForm, setShowForm] = useState(false);
  const [entries, setEntries] = useState([]);
  const [entryForm, setEntryForm] = useState({
    party_id: '', party_type: 'other', site_id: '', expected_amount: '', received_amount: '0',
    due_date: '', category: '', description: '', remarks: ''
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_ids_arr.length)          params.site_ids           = filters.site_ids_arr.join(',');
      if (filters.receivable_types_arr.length)   params.receivable_types   = filters.receivable_types_arr.join(',');
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to)   params.date_to   = filters.date_to;
      const res = await outstandingAPI.receivables(params);
      setData(res.data);
    } catch { toast.error('Failed to load receivables'); }
    finally { setLoading(false); }
  }, [filters]);

  useEffect(() => {
    load();
    outstandingAPI.receivableEntries({}).then(r => setEntries(r.data?.entries || [])).catch(() => {});
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const submitEntry = async (e) => {
    e.preventDefault();
    if (!entryForm.expected_amount || parseFloat(entryForm.expected_amount) <= 0) { toast.error('Expected amount is required'); return; }
    try {
      await outstandingAPI.createReceivableEntry({
        ...entryForm,
        expected_amount: parseFloat(entryForm.expected_amount),
        received_amount: parseFloat(entryForm.received_amount) || 0,
      });
      toast.success('Receivable entry created');
      setShowForm(false);
      setEntryForm({ party_id: '', party_type: 'other', site_id: '', expected_amount: '', received_amount: '0', due_date: '', category: '', description: '', remarks: '' });
      load();
      outstandingAPI.receivableEntries({}).then(r => setEntries(r.data?.entries || [])).catch(() => {});
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed to create entry'); }
  };

  const filteredData = (data?.data || []).filter(r =>
    !search || r.source?.toLowerCase().includes(search.toLowerCase()) || r.type?.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 30%,#f0f9ff 100%)' }} data-testid="outstanding-receivables-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" accent="#059669" shadow="5,150,105">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(5,150,105,0.3)' }}>
                <TrendingUp style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Outstanding Receivables</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>Expected − Received = Pending</p>
              </div>
            </div>
            <Button onClick={() => setShowForm(true)} style={{ background: 'linear-gradient(135deg,#059669,#16a34a)', color: '#fff', border: 'none', fontSize: 11, fontWeight: 700 }} data-testid="new-entry-btn">
              <Plus className="w-4 h-4 mr-1" />New Receivable
            </Button>
          </div>
        </FloatCard>

        {/* Filters */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
          style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px' }} data-testid="receivables-filters">
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
              <MultiSelectDropdown
                options={RECEIVABLE_TYPE_OPTS} selected={filters.receivable_types_arr}
                onChange={v => setFilters(f => ({ ...f, receivable_types_arr: v }))}
                placeholder="All Types" allLabel="All Types"
                data-testid="filter-type"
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
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 8, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>
          </div>
        </FloatCard>

      {/* Summary */}
      {data?.summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4" data-testid="receivables-summary">
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <p className="text-xs text-slate-500 uppercase font-medium">Total Entries</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">{data.summary.total_entries}</p>
          </div>
          <div className="bg-white border border-emerald-200 rounded-lg p-4">
            <p className="text-xs text-emerald-500 uppercase font-medium">Total Pending</p>
            <p className="text-2xl font-bold text-emerald-700 mt-1">{formatCurrency(data.summary.total_pending)}</p>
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
        <Input className="pl-10" placeholder="Search source or type..." value={search} onChange={e => setSearch(e.target.value)} data-testid="search-receivables" />
      </div>

      {/* Table */}
      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-emerald-500" /></div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="receivables-table">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Source</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Type</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Site</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Expected</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Received</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Pending</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Age</th>
                </tr>
              </thead>
              <tbody>
                {filteredData.length === 0 ? (
                  <tr><td colSpan={7} className="py-8 text-center text-slate-400">No outstanding receivables</td></tr>
                ) : filteredData.map((r, i) => (
                  <tr key={i} className="border-b border-slate-100 hover:bg-slate-50" data-testid={`receivable-row-${i}`}>
                    <td className="py-3 px-4 font-medium text-slate-800">{r.source}</td>
                    <td className="py-3 px-4">
                      <span className="inline-flex px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700">{r.type}</span>
                    </td>
                    <td className="py-3 px-4 text-slate-600">{r.site || '-'}</td>
                    <td className="py-3 px-4 text-right text-slate-700">{formatCurrency(r.expected)}</td>
                    <td className="py-3 px-4 text-right text-emerald-700">{formatCurrency(r.received)}</td>
                    <td className="py-3 px-4 text-right font-bold text-amber-700">{formatCurrency(r.pending)}</td>
                    <td className="py-3 px-4 text-center">
                      <span className={`text-xs font-medium ${r.age_days > 90 ? 'text-red-600' : r.age_days > 30 ? 'text-amber-600' : 'text-slate-600'}`}>
                        {r.age_days}d
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filteredData.length > 0 && (
            <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex justify-between">
              <span className="text-sm text-slate-600">{filteredData.length} entries</span>
              <span className="text-sm font-bold text-emerald-700">Total Pending: {formatCurrency(filteredData.reduce((s, r) => s + r.pending, 0))}</span>
            </div>
          )}
        </div>
      )}

      {/* New Receivable Entry Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="receivable-entry-modal">
          <div className="bg-white rounded-xl border border-slate-200 shadow-xl w-full max-w-lg mx-4 p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-slate-900">New Receivable Entry</h2>
              <button onClick={() => setShowForm(false)} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="close-modal-btn"><X className="w-5 h-5 text-slate-500" /></button>
            </div>
            <form onSubmit={submitEntry} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Party Type</label>
                  <Select value={entryForm.party_type} onValueChange={v => setEntryForm(f => ({ ...f, party_type: v }))}>
                    <SelectTrigger data-testid="entry-party-type"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {receivableTypes.map(rt => <SelectItem key={rt.value} value={rt.value}>{rt.label}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Party</label>
                  <ServerSelect
                    endpoint="/api/masters/smart/parties"
                    responseKey="parties"
                    subtitleKey="party_type"
                    value={entryForm.party_id}
                    onValueChange={v => setEntryForm(f => ({ ...f, party_id: v }))}
                    placeholder="Search party..."
                    testId="entry-party"
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Site</label>
                  <Select value={entryForm.site_id || 'none'} onValueChange={v => setEntryForm(f => ({ ...f, site_id: v === 'none' ? '' : v }))}>
                    <SelectTrigger data-testid="entry-site"><SelectValue placeholder="Select site..." /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="none">None</SelectItem>
                      {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Due Date</label>
                  <Input type="date" value={entryForm.due_date} onChange={e => setEntryForm(f => ({ ...f, due_date: e.target.value }))} data-testid="entry-due-date" />
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Expected Amount *</label>
                  <Input type="number" value={entryForm.expected_amount} onChange={e => setEntryForm(f => ({ ...f, expected_amount: e.target.value }))} placeholder="0" data-testid="entry-expected" />
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Received Amount</label>
                  <Input type="number" value={entryForm.received_amount} onChange={e => setEntryForm(f => ({ ...f, received_amount: e.target.value }))} placeholder="0" data-testid="entry-received" />
                </div>
              </div>
              <div>
                <label className="text-xs text-slate-500 block mb-1">Category</label>
                <Input value={entryForm.category} onChange={e => setEntryForm(f => ({ ...f, category: e.target.value }))} placeholder="e.g. Retention, Deposit" data-testid="entry-category" />
              </div>
              <div>
                <label className="text-xs text-slate-500 block mb-1">Description</label>
                <Input value={entryForm.description} onChange={e => setEntryForm(f => ({ ...f, description: e.target.value }))} placeholder="Description..." data-testid="entry-description" />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
                <Button type="submit" className="bg-emerald-600 hover:bg-emerald-700" data-testid="submit-entry-btn">Create Entry</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default OutstandingReceivablesPage;
