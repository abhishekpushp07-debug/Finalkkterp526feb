import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Plus, Loader2, TrendingUp, Edit2, Trash2, Save, X, ChevronRight, ChevronDown, Filter, BarChart3 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { ReportModal } from '../components/ReportModal.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const SOURCES = ["Service Income", "Rental Income", "Interest Income", "Consultation", "Commission Received", "Dividend", "Scrap Sale", "Other"];

const OtherIncomePage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ site_id: '', income_source: 'Service Income', received_from: '', income_date: new Date().toISOString().slice(0, 10), payment_mode: 'cash', cash_amount: 0, bank_amount: 0, reference_no: '', remarks: '' });
  const [saving, setSaving] = useState(false);
  const [siteFilter, setSiteFilter] = useState([]);
  const [sourceFilter, setSourceFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [showFilters, setShowFilters] = useState(false);
  const [view, setView] = useState('entries'); // entries | reports

  const load = useCallback(() => {
    setLoading(true);
    const params = {};
    if (siteFilter.length) params.site_id = siteFilter.join(',');
    if (sourceFilter) params.income_source = sourceFilter;
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    api.get('/api/other-income/entries', { params }).then(r => setEntries(r.data?.entries || [])).catch(() => toast.error('Failed')).finally(() => setLoading(false));
  }, [siteFilter, sourceFilter, dateFrom, dateTo]);
  useEffect(() => { load(); }, [load]);

  const handleSave = async () => {
    if (!form.site_id) { toast.error('Select site'); return; }
    if (form.cash_amount + form.bank_amount <= 0) { toast.error('Amount must be > 0'); return; }
    setSaving(true);
    try {
      await api.post('/api/other-income/entries', form);
      toast.success('Income entry created');
      setShowForm(false);
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this entry?')) return;
    await api.delete(`/api/other-income/entries/${id}`);
    toast.success('Deleted'); load();
  };

  const total = entries.reduce((s, e) => s + (e.total_amount || 0), 0);
  const siteName = (id) => (sites || []).find(s => s.id === id)?.name || id;

  if (view === 'reports') return <OtherIncomeReports onBack={() => setView('entries')} sites={sites} />;

  return (
    <div className="space-y-5" data-testid="other-income-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600"><TrendingUp className="w-5 h-5 text-white" /></div>
          <div><h1 className="text-xl font-bold text-slate-900">Income from Other Source</h1><p className="text-sm text-slate-500">Service, Rental, FD Interest & other income sources</p></div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => setView('reports')} data-testid="income-reports-btn"><BarChart3 className="w-4 h-4 mr-1" />Reports</Button>
          <Button className="bg-emerald-600 hover:bg-emerald-700" onClick={() => { setForm({ site_id: '', income_source: 'Service Income', received_from: '', income_date: new Date().toISOString().slice(0, 10), payment_mode: 'cash', cash_amount: 0, bank_amount: 0, reference_no: '', remarks: '' }); setShowForm(true); }} data-testid="add-income-btn"><Plus className="w-4 h-4 mr-1" />Add Income</Button>
        </div>
      </div>

      {/* Filters */}
      <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 16, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '3px solid rgba(5,150,105,0.1)', boxShadow: '0 2px 4px rgba(5,150,105,0.06)', overflow: 'visible', padding: '12px 14px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
          <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={siteFilter} onChange={setSiteFilter} placeholder="All Sites" allLabel="All Sites" />
          <MultiSelectDropdown options={SOURCES.map(s => ({ value: s, label: s }))} selected={sourceFilter ? [sourceFilter] : []} onChange={v => setSourceFilter(v.length === 1 ? v[0] : '')} placeholder="All Sources" allLabel="All Sources" />
          <input type="date" className="h-9" value={dateFrom} onChange={e => setDateFrom(e.target.value)} placeholder="From"
            style={{ height: 36, paddingLeft: 10, fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
          <input type="date" className="h-9" value={dateTo} onChange={e => setDateTo(e.target.value)} placeholder="To"
            style={{ height: 36, paddingLeft: 10, fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
          <button onClick={load} style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 8, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.2)' }}>
            <Filter style={{ width: 12, height: 12 }} />Apply
          </button>
        </div>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4"><p className="text-xs text-emerald-600">Total Income</p><p className="text-xl font-bold text-emerald-700">{formatCurrency(total)}</p></div>
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4"><p className="text-xs text-blue-600">Entries</p><p className="text-xl font-bold text-blue-700">{entries.length}</p></div>
        <div className="bg-purple-50 border border-purple-200 rounded-xl p-4"><p className="text-xs text-purple-600">Sources</p><p className="text-xl font-bold text-purple-700">{new Set(entries.map(e => e.income_source)).size}</p></div>
      </div>

      {/* Entries List */}
      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-800 text-white text-xs"><tr><th className="p-3 text-left">Date</th><th className="p-3">Entry No</th><th className="p-3">Site</th><th className="p-3">Source</th><th className="p-3">From</th><th className="p-3 text-right">Cash</th><th className="p-3 text-right">Bank</th><th className="p-3 text-right font-bold">Total</th><th className="p-3"></th></tr></thead>
            <tbody>
              {entries.map(e => (
                <tr key={e.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="p-3 text-xs font-mono">{e.income_date}</td>
                  <td className="p-3 text-xs text-teal-700">{e.entry_no}</td>
                  <td className="p-3 text-xs">{e.site_name}</td>
                  <td className="p-3 text-xs"><span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 text-[10px]">{e.income_source}</span></td>
                  <td className="p-3 text-xs">{e.received_from}</td>
                  <td className="p-3 text-right text-xs">{e.cash_amount > 0 ? formatCurrency(e.cash_amount) : '-'}</td>
                  <td className="p-3 text-right text-xs">{e.bank_amount > 0 ? formatCurrency(e.bank_amount) : '-'}</td>
                  <td className="p-3 text-right font-bold">{formatCurrency(e.total_amount)}</td>
                  <td className="p-3"><button onClick={() => handleDelete(e.id)} className="p-1 text-slate-400 hover:text-red-500"><Trash2 className="w-3.5 h-3.5" /></button></td>
                </tr>
              ))}
              {entries.length === 0 && <tr><td colSpan={9} className="p-8 text-center text-slate-400">No income entries. Click "Add Income" to start.</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {/* Add Form Dialog */}
      <Dialog open={showForm} onOpenChange={setShowForm}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader><DialogTitle>Add Other Income</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-slate-500">Site *</label>
                <Select value={form.site_id || 'none'} onValueChange={v => setForm(f => ({ ...f, site_id: v === 'none' ? '' : v }))}>
                  <SelectTrigger><SelectValue placeholder="Select site" /></SelectTrigger>
                  <SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
                </Select></div>
              <div><label className="text-xs text-slate-500">Source *</label>
                <Select value={form.income_source} onValueChange={v => setForm(f => ({ ...f, income_source: v }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{SOURCES.map(s => <SelectItem key={s} value={s}>{s}</SelectItem>)}</SelectContent>
                </Select></div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-slate-500">Received From</label><Input value={form.received_from} onChange={e => setForm(f => ({ ...f, received_from: e.target.value }))} placeholder="Person / Company" /></div>
              <div><label className="text-xs text-slate-500">Date *</label><Input type="date" value={form.income_date} onChange={e => setForm(f => ({ ...f, income_date: e.target.value }))} /></div>
            </div>
            <div><label className="text-xs text-slate-500">Payment Mode</label>
              <Select value={form.payment_mode} onValueChange={v => setForm(f => ({ ...f, payment_mode: v }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="cash">Cash</SelectItem><SelectItem value="bank">Bank / Account</SelectItem><SelectItem value="both">Both (Cash + Bank)</SelectItem></SelectContent>
              </Select></div>
            <div className="grid grid-cols-2 gap-3">
              {(form.payment_mode === 'cash' || form.payment_mode === 'both') && (
                <div><label className="text-xs text-slate-500">Cash Amount</label><Input type="number" value={form.cash_amount || ''} onChange={e => setForm(f => ({ ...f, cash_amount: parseFloat(e.target.value) || 0 }))} /></div>
              )}
              {(form.payment_mode === 'bank' || form.payment_mode === 'both') && (
                <div><label className="text-xs text-slate-500">Bank Amount</label><Input type="number" value={form.bank_amount || ''} onChange={e => setForm(f => ({ ...f, bank_amount: parseFloat(e.target.value) || 0 }))} /></div>
              )}
            </div>
            <div className="bg-slate-50 rounded-lg p-2 text-center"><span className="text-xs text-slate-500">Total: </span><span className="font-bold text-lg">{formatCurrency(form.cash_amount + form.bank_amount)}</span></div>
            <div><label className="text-xs text-slate-500">Reference / Remarks</label><Input value={form.remarks || ''} onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))} placeholder="Optional" /></div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="bg-emerald-600 hover:bg-emerald-700">
              {saving ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : <Save className="w-4 h-4 mr-1" />}Save
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

// ═══ REPORTS VIEW ═══
const OtherIncomeReports = ({ onBack, sites }) => {
  const [activeReport, setActiveReport] = useState(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [siteFilter, setSiteFilter] = useState([]);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const reports = [
    { id: 1, name: 'Source-wise Income', endpoint: '/api/other-income/reports/source-wise', desc: 'Income grouped by source type' },
    { id: 2, name: 'All Source Income Summary', endpoint: '/api/other-income/reports/all-source', desc: 'Total income overview with site + source breakdown' },
    { id: 3, name: 'Other Income Ledger', endpoint: '/api/other-income/reports/ledger', desc: 'Detailed entry-wise income list' },
  ];

  const loadReport = useCallback(async (rpt) => {
    setLoading(true); setData(null);
    const params = {};
    if (siteFilter.length) params.site_id = siteFilter.join(',');
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    try {
      const r = await api.get(rpt.endpoint, { params });
      setData(r.data);
    } catch { toast.error('Failed'); }
    finally { setLoading(false); }
  }, [siteFilter, dateFrom, dateTo]);

  if (activeReport) {
    return (
      <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }}>
        <div className="flex items-center gap-3">
          <Button variant="ghost" onClick={() => { setActiveReport(null); setData(null); }}><ArrowLeft className="w-5 h-5" /></Button>
          <h2 className="text-lg font-bold">{activeReport.name}</h2>
        </div>
        <div className="grid grid-cols-3 gap-3">
          <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={siteFilter} onChange={setSiteFilter} placeholder="All Sites" allLabel="All Sites" />
          <Input type="date" className="h-9" value={dateFrom} onChange={e => setDateFrom(e.target.value)} />
          <div className="flex gap-2"><Input type="date" className="h-9" value={dateTo} onChange={e => setDateTo(e.target.value)} /><Button size="sm" className="h-9" onClick={() => loadReport(activeReport)}>Apply</Button></div>
        </div>
        {loading ? <Loader2 className="w-6 h-6 animate-spin mx-auto" /> : data ? (
          <div className="space-y-3">
            {data.tiles && <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">{Object.entries(data.tiles).map(([k, v]) => (
              <div key={k} className="bg-white border rounded-lg p-3"><p className="text-[10px] text-slate-500 uppercase">{k.replace(/_/g, ' ')}</p><p className="text-base font-bold">{typeof v === 'number' ? (k.includes('income') || k.includes('amount') ? formatCurrency(v) : v) : v}</p></div>
            ))}</div>}
            {data.data && <div className="bg-white border rounded-xl overflow-auto"><table className="w-full text-sm"><thead className="bg-slate-800 text-white text-xs"><tr>{Object.keys(data.data[0] || {}).filter(k => k !== 'id' && k !== 'sites').map(k => <th key={k} className="p-2 text-left whitespace-nowrap">{k.replace(/_/g, ' ')}</th>)}</tr></thead><tbody>{data.data.map((r, i) => <tr key={i} className="border-b hover:bg-slate-50">{Object.entries(r).filter(([k]) => k !== 'id' && k !== 'sites').map(([k, v]) => <td key={k} className="p-2 text-xs">{typeof v === 'number' ? (k.includes('amount') || k.includes('total') || k.includes('cash') || k.includes('bank') ? formatCurrency(v) : v) : v}</td>)}</tr>)}</tbody></table></div>}
            {data.by_site && <div className="bg-white border rounded-xl p-4"><h3 className="text-sm font-bold mb-2">By Site</h3>{data.by_site.map((s, i) => <div key={i} className="flex justify-between py-1 border-b border-slate-50"><span className="text-xs">{s.site}</span><span className="text-xs font-bold">{formatCurrency(s.amount)}</span></div>)}</div>}
            {data.by_source && <div className="bg-white border rounded-xl p-4"><h3 className="text-sm font-bold mb-2">By Source</h3>{data.by_source.map((s, i) => <div key={i} className="flex justify-between py-1 border-b border-slate-50"><span className="text-xs">{s.source}</span><span className="text-xs font-bold">{formatCurrency(s.amount)}</span></div>)}</div>}
          </div>
        ) : null}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <Button variant="ghost" onClick={onBack}><ArrowLeft className="w-5 h-5" /></Button>
        <h2 className="text-lg font-bold">Other Income Reports</h2>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {reports.map(r => (
          <button key={r.id} onClick={() => { setActiveReport(r); loadReport(r); }} className="text-left p-4 rounded-xl border bg-white hover:shadow-lg group">
            <div className="flex justify-between mb-2"><span className="text-xs text-slate-400">#{r.id}</span><ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" /></div>
            <h3 className="font-semibold text-sm">{r.name}</h3>
            <p className="text-xs text-slate-500 mt-1">{r.desc}</p>
          </button>
        ))}
      </div>
    </div>
  );
};

export default OtherIncomePage;
