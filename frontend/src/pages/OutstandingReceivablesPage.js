import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { outstandingAPI, formatCurrency, partyTypeAPI } from '../services/api';
import { Loader2, Filter, TrendingUp, Plus, X, Search } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { SmartPartySelector } from '../components/SmartSelectors';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';
import { FullscreenToggle } from '../components/ui/fullscreen-toggle';
import { GovtBoxes, GovtBillsDialog } from '../components/receivables/GovtBills';

const OutstandingReceivablesPage = () => {
  const { sites } = useSite();
  const [data, setData] = useState(null);
  const [govtPick, setGovtPick] = useState(null);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState({ site_ids_arr: [], receivable_types_arr: [], date_from: '', date_to: '' });
  const [showForm, setShowForm] = useState(false);
  const [entries, setEntries] = useState([]);
  const [entryForm, setEntryForm] = useState({
    party_id: '', party_type: 'other', site_id: '', expected_amount: '', received_amount: '0',
    due_date: '', category: '', description: '', remarks: ''
  });
  const [RECEIVABLE_TYPE_OPTS, setReceivableTypeOpts] = useState([]);

  useEffect(() => {
    partyTypeAPI.list().then(r => {
      const types = (r.data?.party_types || []).map(pt => ({ value: pt.code, label: pt.label }));
      if (types.length) setReceivableTypeOpts(types);
    }).catch(() => {});
  }, []);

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
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>Expected − Received = Pending · Govt: gross not yet certified + retention not yet back (TDS / GST / Other cuts are kharcha)</p>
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
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }} data-testid="receivables-summary">
            <FloatCard bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" accent="#059669" shadow="5,150,105">
              <div style={{ padding: '12px 14px' }}>
                <p style={{ fontSize: 9, color: '#059669', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 4px' }}>Total Pending</p>
                <p style={{ fontSize: 18, fontWeight: 900, color: '#059669', margin: 0 }}>{formatCurrency(data.summary.total_pending)}</p>
              </div>
            </FloatCard>
            <FloatCard bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" accent="#64748b" shadow="100,116,139">
              <div style={{ padding: '12px 14px' }}>
                <p style={{ fontSize: 9, color: '#64748b', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 4px' }}>Total Entries</p>
                <p style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>{data.summary.total_entries}</p>
              </div>
            </FloatCard>
            {(data.by_type || []).map(bt => (
              <FloatCard key={bt.type} bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#059669" shadow="5,150,105">
                <div style={{ padding: '12px 14px' }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 4px' }}>{bt.type} ({bt.count})</p>
                  <p style={{ fontSize: 14, fontWeight: 900, color: '#059669', margin: 0 }}>{formatCurrency(bt.pending)}</p>
                </div>
              </FloatCard>
            ))}
          </div>
        )}
        <GovtBoxes boxes={data?.govt?.boxes} onPick={setGovtPick} />
        <GovtBillsDialog pick={govtPick} bills={data?.govt?.bills} onClose={() => setGovtPick(null)} onSaved={load} />

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input className="pl-10" placeholder="Search source or type..." value={search} onChange={e => setSearch(e.target.value)} data-testid="search-receivables" />
        </div>

        {/* Table */}
        {loading ? (
          <div style={{ display: 'flex', justifyContent: 'center', padding: '60px 0' }}>
            <Loader2 style={{ width: 32, height: 32, color: '#059669', animation: 'spin 1s linear infinite' }} />
          </div>
        ) : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#059669" shadow="5,150,105">
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }} data-testid="receivables-table">
                <thead>
                  <tr style={{ background: 'rgba(5,150,105,0.06)' }}>
                    {['Source','Type','Site','Expected','Received','Pending','Age'].map((h, i) => (
                      <th key={i} style={{ padding: '10px 14px', fontSize: 9, fontWeight: 800, color: '#059669', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: i > 2 ? 'right' : 'left', borderBottom: '2px solid rgba(5,150,105,0.1)', whiteSpace: 'nowrap' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredData.length === 0 ? (
                    <tr><td colSpan={7} style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>No outstanding receivables</td></tr>
                  ) : filteredData.map((r, i) => (
                    <tr key={i} style={{ borderBottom: '1px solid rgba(5,150,105,0.06)' }} data-testid={`receivable-row-${i}`}>
                      <td style={{ padding: '10px 14px', fontWeight: 600, color: '#334155' }}>{r.source}</td>
                      <td style={{ padding: '10px 14px' }}>
                        <span style={{ padding: '2px 8px', borderRadius: 20, fontSize: 10, fontWeight: 700, background: 'rgba(5,150,105,0.08)', color: '#059669' }}>{r.type}</span>
                      </td>
                      <td style={{ padding: '10px 14px', color: '#64748b' }}>{r.site || '-'}</td>
                      <td style={{ padding: '10px 14px', textAlign: 'right', color: '#334155' }}>{formatCurrency(r.expected)}</td>
                      <td style={{ padding: '10px 14px', textAlign: 'right', color: '#059669' }}>{formatCurrency(r.received)}</td>
                      <td style={{ padding: '10px 14px', textAlign: 'right', fontWeight: 700, color: '#ca8a04' }}>{r.type === 'Government'
                        ? <button type="button" className="underline decoration-dotted" onClick={() => setGovtPick({ key: 'pending', title: `Govt pending · ${r.site}`, siteId: r.site_id })} data-testid={`govt-pending-${i}`}>{formatCurrency(r.pending)}</button>
                        : formatCurrency(r.pending)}</td>
                      <td style={{ padding: '10px 14px', textAlign: 'right' }}>
                        <span style={{ fontSize: 10, fontWeight: 700, color: r.age_days > 90 ? '#e11d48' : r.age_days > 30 ? '#ca8a04' : '#64748b' }}>
                          {r.age_days}d
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {filteredData.length > 0 && (
              <div style={{ padding: '10px 16px', borderTop: '1px solid rgba(5,150,105,0.08)', display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#64748b' }}>
                <span>{filteredData.length} entries</span>
                <span style={{ fontWeight: 800, color: '#059669' }}>Total Pending: {formatCurrency(filteredData.reduce((s, r) => s + r.pending, 0))}</span>
              </div>
            )}
          </FloatCard>
        )}

      {/* New Receivable Entry Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="receivable-entry-modal">
          <div data-fs-panel="" className="bg-white rounded-xl border border-slate-200 shadow-xl w-full max-w-lg mx-4 p-6 max-h-[90dvh] overflow-y-auto overscroll-contain">            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-slate-900">New Receivable Entry</h2>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="dark" testId="receivable-entry-fullscreen-1" /><button onClick={() => setShowForm(false)} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="close-modal-btn"><X className="w-5 h-5 text-slate-500" /></button></div>
            </div>
            <form onSubmit={submitEntry} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Party Type</label>
                  <Select value={entryForm.party_type} onValueChange={v => setEntryForm(f => ({ ...f, party_type: v }))}>
                    <SelectTrigger data-testid="entry-party-type"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {RECEIVABLE_TYPE_OPTS.map(rt => <SelectItem key={rt.value} value={rt.value}>{rt.label}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <label className="text-xs text-slate-500 block mb-1">Party</label>
                  <SmartPartySelector
                    value={entryForm.party_id}
                    onChange={v => setEntryForm(f => ({ ...f, party_id: v || '' }))}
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
    </div>
  );
};

export default OutstandingReceivablesPage;
