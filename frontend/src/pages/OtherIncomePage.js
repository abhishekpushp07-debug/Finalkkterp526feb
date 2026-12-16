import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Plus, Loader2, TrendingUp, Trash2, Save, Pencil, ChevronRight, Filter, BarChart3 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { RejectedBadges } from '../components/RejectedBadge';
import { SectionReportView } from '../components/reports/SectionReportView';
import { registerView } from '../components/reports/registerReportConfig';
import { todayIST } from '../utils/istDate';
import { CheckStatusText } from '../components/checking/CheckStatusBadge';
import { useSearchParams } from 'react-router-dom';
import { IncomeBankPick, REFUND_FROM, RefundFyPick, isRefund } from '../components/income/IncomeBankPick';
import { RefundEdit } from '../components/income/RefundEdit';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const SOURCES = ["Service Income", "Rental Income", "Interest Income", "Consultation", "Commission Received", "Dividend", "Scrap Sale", "Staff ne salary lautayi", "Income Tax Refund", "GST Refund", "Other"];
const COMPANY = '__company';   // owner 10 Dec: the company's own income, counted only in the company's profit (no site)

const OtherIncomePage = () => {
  const { sites } = useSite();
  const { user, hasPermission } = useAuth();
  const canEdit = hasPermission('operations.other_income.edit') || hasPermission('other_income_edit');
  const [editId, setEditId] = useState(null);   // Pocket 4: an entry is corrected by Edit (goes back to Checking)
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const photos = useFormPhotos();
  const [form, setForm] = useState({ site_id: '', income_source: 'Service Income', received_from: '', income_date: todayIST(), payment_mode: 'cash', cash_amount: 0, bank_amount: 0, reference_no: '', remarks: '' });
  const [saving, setSaving] = useState(false);
  const [siteFilter, setSiteFilter] = useState([]);
  const [sourceFilter, setSourceFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [view, setView] = useState('entries'); // entries | reports
  const [params] = useSearchParams();
  useEffect(() => { const refund = REFUND_FROM[params.get('refund')]; if (refund) { setForm(f => ({ ...f, ...refund, refund_fy: params.get('fy') || '' })); setShowForm(true); } }, [params]);
  const bankIn = (form.payment_mode === 'bank' || form.payment_mode === 'both') && form.bank_amount > 0;
  // Entries already open newest first; Recent First off = from the oldest (server order).
  const [newest, toggleNewest] = useRecentFirst('other_income', true);
  const load = useCallback(() => {
    setLoading(true);
    const params = newest ? {} : { oldest_first: true };
    if (siteFilter.length) params.site_id = siteFilter.join(',');
    if (sourceFilter) params.income_source = sourceFilter;
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    api.get('/api/other-income/entries', { params }).then(r => setEntries(r.data?.entries || [])).catch(() => toast.error('Failed')).finally(() => setLoading(false));
  }, [siteFilter, sourceFilter, dateFrom, dateTo, newest]);
  useEffect(() => { load(); }, [load]);

  const handleSave = async () => {
    if (!form.site_id) { toast.error('Site ya Company chuniye'); return; }
    const cash = form.payment_mode === 'bank' ? 0 : form.cash_amount, bankAmt = form.payment_mode === 'cash' ? 0 : form.bank_amount;   // a hidden box never adds income
    if (cash + bankAmt <= 0) { toast.error('Amount must be > 0'); return; }
    if (bankIn && !form.bank_account_id) { toast.error('Paisa kis company bank mein aaya, chuniye'); return; }
    if (isRefund(form.income_source) && !form.refund_fy) { toast.error('Refund kis FY ka hai, chuniye'); return; }
    setSaving(true);
    try {
      // 1L.2: no own key. The shared save key (saveIntent) is made from these exact values and kept in this tab until a sure answer,
      // so a second tap, a retry or a page reload with the same entry replays the first save, never a second entry. Fixed field order.
      const body = { site_id: form.site_id === COMPANY ? '' : form.site_id, income_source: form.income_source, received_from: form.received_from, income_date: form.income_date,
        payment_mode: form.payment_mode, cash_amount: cash, bank_amount: bankAmt, bank_account_id: bankIn ? form.bank_account_id : null,
        reference_no: form.reference_no, remarks: form.remarks, refund_fy: isRefund(form.income_source) ? form.refund_fy : null };
      if (editId) {
        await api.put(`/api/other-income/entries/${editId}`, body);
        toast.success('Entry badli: dobara Checking me gayi');
      } else {
        const res = await api.post('/api/other-income/entries', body);
        toast.success('Income entry created');
        await photos.saveTo('other_income', res.data?.entry?.id);
      }
      setShowForm(false);
      load();
    } catch (e) {
      toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Failed'); }
    finally { setSaving(false); }
  };

  const startEdit = (e) => {
    setEditId(e.id);
    setForm({ site_id: e.site_id || COMPANY, income_source: e.income_source || 'Other', received_from: e.received_from || '', income_date: e.income_date, payment_mode: e.payment_mode || 'cash',
      cash_amount: e.cash_amount || 0, bank_amount: e.bank_amount || 0, bank_account_id: e.bank_account_id || '', reference_no: e.reference_no || '', remarks: e.remarks || '', refund_fy: e.refund_fy || '' });
    setShowForm(true);
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this entry?')) return;
    try { await api.delete(`/api/other-income/entries/${id}`); toast.success('Deleted'); }
    catch (err) { toast.error(err.response?.data?.detail || 'Delete nahi hua'); }   // R-BUG-243: say why
    load();
  };

  const total = entries.reduce((s, e) => s + (e.checked_status === 'rejected' ? 0 : (e.total_amount || 0)), 0);   // a final Rejected entry counts nowhere

  if (view === 'reports') return <OtherIncomeReports onBack={() => setView('entries')} sites={sites} />;

  return (
    <div className="space-y-5" data-testid="other-income-page">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600"><TrendingUp className="w-5 h-5 text-white" /></div>
          <div><h1 className="text-xl font-bold text-slate-900">Income from Other Source<RejectedBadges modules={['other_income']} /></h1><p className="text-sm text-slate-500">Service, Rental, FD Interest & other income sources</p></div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => setView('reports')} data-testid="income-reports-btn"><BarChart3 className="w-4 h-4 mr-1" />Reports</Button>
          <Button className="bg-emerald-600 hover:bg-emerald-700" onClick={() => { setEditId(null); setForm({ site_id: '', income_source: 'Service Income', received_from: '', income_date: todayIST(), payment_mode: 'cash', cash_amount: 0, bank_amount: 0, reference_no: '', remarks: '' }); setShowForm(true); }} data-testid="add-income-btn"><Plus className="w-4 h-4 mr-1" />Add Income</Button>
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
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4"><p className="text-xs text-emerald-600">Total Income</p><p className="text-xl font-bold text-emerald-700" data-testid="other-income-total">{formatCurrency(total)}</p></div>
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4"><p className="text-xs text-blue-600">Entries</p><p className="text-xl font-bold text-blue-700">{entries.length}</p></div>
        <div className="bg-purple-50 border border-purple-200 rounded-xl p-4"><p className="text-xs text-purple-600">Sources</p><p className="text-xl font-bold text-purple-700">{new Set(entries.map(e => e.income_source)).size}</p></div>
      </div>

      {/* Entries List */}
      <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={toggleNewest} testId="other-income-recent-first" /></div>
      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-800 text-white text-xs"><tr><th className="p-3 text-left">Date</th><th className="p-3">Entry No</th><th className="p-3">Site</th><th className="p-3">Source</th><th className="p-3">From</th><th className="p-3 text-right">Cash</th><th className="p-3 text-right">Bank</th><th className="p-3 text-right font-bold">Total</th><th className="p-3">Photos</th><th className="p-3"></th></tr></thead>
            <tbody>
              {entries.map(e => (
                <tr key={e.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="p-3 text-xs font-mono">{e.income_date}</td>
                  <td className="p-3 text-xs text-teal-700">{e.entry_no}<div><CheckStatusText status={e.checked_status} testId={`other-income-status-${e.id}`} /></div></td>
                  <td className="p-3 text-xs">{e.site_name}</td>
                  <td className="p-3 text-xs"><span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 text-[10px]">{e.income_source}</span>{e.refund_fy && <div className="mt-1 text-[10px] text-slate-500" data-testid={`oi-refund-fy-${e.id}`}>FY {e.refund_fy}</div>}</td>
                  <td className="p-3 text-xs">{e.received_from}</td>
                  <td className="p-3 text-right text-xs">{e.cash_amount > 0 ? formatCurrency(e.cash_amount) : '-'}</td>
                  <td className="p-3 text-right text-xs">{e.bank_amount > 0 ? formatCurrency(e.bank_amount) : '-'}</td>
                  <td className="p-3 text-right font-bold">{formatCurrency(e.total_amount)}</td>
                  <td className="p-3"><AttachmentHeartBadge entityType="other_income" entityId={e.id} count={e.attachments?.length || 0} title={`Income ${e.entry_no} photos`} /></td>
                  <td className="p-3 whitespace-nowrap"><RefundEdit entry={e} onSaved={load} />{canEdit && !isRefund(e.income_source) && !e.auto_source && <button type="button" onClick={() => startEdit(e)} data-testid={`other-income-edit-${e.id}`} title="Edit" className="tap-32 p-1 text-slate-400 hover:text-sky-700"><Pencil className="w-3.5 h-3.5" /></button>}{e.can_delete !== false && (e.checked_status || 'unchecked') === 'unchecked' && !e.ever_checked && <button onClick={() => handleDelete(e.id)} data-testid={`other-income-delete-${e.id}`} className="tap-32 p-1 text-slate-400 hover:text-red-500"><Trash2 className="w-3.5 h-3.5" /></button>}</td>
                </tr>
              ))}
              {entries.length === 0 && <tr><td colSpan={10} className="p-8 text-center text-slate-400">No income entries. Click "Add Income" to start.</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {/* Add Form Dialog */}
      <Dialog open={showForm} onOpenChange={setShowForm}>
        <DialogContent className="sm:max-w-lg max-h-[90dvh] overflow-y-auto">
          <DialogHeader><DialogTitle data-testid="other-income-form-title">{editId ? 'Edit Other Income' : 'Add Other Income'}</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-slate-500">Site *</label>
                <Select value={form.site_id || 'none'} onValueChange={v => setForm(f => ({ ...f, site_id: v === 'none' ? '' : v }))}>
                  <SelectTrigger><SelectValue placeholder="Select site" /></SelectTrigger>
                  <SelectContent>
                    {!user?.assigned_site_ids?.length && <SelectItem value={COMPANY} data-testid="oi-site-company">Company (kisi site ka nahi)</SelectItem>}
                    {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                  </SelectContent>
                </Select>
                {form.site_id === COMPANY && <p className="mt-1 text-[11px] text-slate-500" data-testid="oi-company-note">Sirf company ke munafe mein judegi, kisi site mein nahi</p>}</div>
              <div><label className="text-xs text-slate-500">Source *</label>
                <Select value={form.income_source} onValueChange={v => setForm(f => ({ ...f, income_source: v }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{SOURCES.map(s => <SelectItem key={s} value={s}>{s}</SelectItem>)}</SelectContent>
                </Select></div>
              {isRefund(form.income_source) && <RefundFyPick value={form.refund_fy || ''} onChange={v => setForm(f => ({ ...f, refund_fy: v }))} />}
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-slate-500">Received From</label><Input value={form.received_from} onChange={e => setForm(f => ({ ...f, received_from: e.target.value }))} placeholder="Person / Company" /></div>
              <div><label className="text-xs text-slate-500">Date *</label><Input type="date" entry value={form.income_date} onChange={e => setForm(f => ({ ...f, income_date: e.target.value }))} /></div>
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
              {(form.payment_mode === 'bank' || form.payment_mode === 'both') && <IncomeBankPick value={form.bank_account_id} onChange={v => setForm(f => ({ ...f, bank_account_id: v }))} />}
            </div>
            <div className="bg-slate-50 rounded-lg p-2 text-center"><span className="text-xs text-slate-500">Total: </span><span className="font-bold text-lg">{formatCurrency((form.payment_mode === 'bank' ? 0 : form.cash_amount) + (form.payment_mode === 'cash' ? 0 : form.bank_amount))}</span></div>
            <div><label className="text-xs text-slate-500">Reference / Remarks</label><Input value={form.remarks || ''} onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))} placeholder="Optional" /></div>
            {!editId && <FormPhotos photos={photos} siteId={form.site_id === COMPANY ? '' : form.site_id} />}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} data-testid="other-income-save-btn" className="bg-emerald-600 hover:bg-emerald-700">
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
    } catch (e) { toast.error(e.response?.data?.detail || `${rpt.name} could not be loaded`); }
    finally { setLoading(false); }
  }, [siteFilter, dateFrom, dateTo]);

  if (activeReport) {
    const view = registerView(data);
    return (
      <div className="space-y-4 min-w-0 max-w-full" data-testid="other-income-report-page">
        <div className="flex items-center gap-3 min-w-0">
          <Button variant="ghost" data-testid="other-income-report-back" onClick={() => { setActiveReport(null); setData(null); }}><ArrowLeft className="w-5 h-5" /></Button>
          <h2 className="text-lg font-bold [overflow-wrap:anywhere]" data-testid="other-income-report-title">{activeReport.name}</h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 bg-white border border-slate-200 rounded-xl p-3" data-testid="other-income-report-filters">
          <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={siteFilter} onChange={setSiteFilter} placeholder="All Sites" allLabel="All Sites" />
          <Input type="date" className="h-9" aria-label="From date" data-testid="other-income-report-from" value={dateFrom} onChange={e => setDateFrom(e.target.value)} />
          <div className="flex gap-2"><Input type="date" className="h-9" aria-label="To date" data-testid="other-income-report-to" value={dateTo} onChange={e => setDateTo(e.target.value)} /><Button size="sm" className="h-9" data-testid="other-income-report-apply" onClick={() => loadReport(activeReport)}>Apply</Button></div>
        </div>
        {loading ? <Loader2 className="w-6 h-6 animate-spin mx-auto" data-testid="other-income-report-loading" />
          : view ? <SectionReportView key={JSON.stringify(data.period) + activeReport.id} view={view} data={data} prefix="other-income" /> : null}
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
          <button key={r.id} data-testid={`other-income-report-card-${r.id}`} onClick={() => { setActiveReport(r); loadReport(r); }} className="text-left p-4 rounded-xl border bg-white hover:shadow-lg group">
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
