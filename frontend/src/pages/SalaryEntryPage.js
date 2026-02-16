import React, { useState, useEffect, useCallback } from 'react';
import { useSite } from '../context/SiteContext';
import { partyAPI, salaryAPI, formatCurrency, formatDate } from '../services/api';
import {
  DollarSign, Loader2, Plus, X, MapPin, User, Calendar, Building2,
  Filter, Search, ChevronDown, Download
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const SalaryEntryPage = () => {
  const { sites } = useSite();
  const [staffList, setStaffList] = useState([]);
  const [banks, setBanks] = useState([]);
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [siteResolution, setSiteResolution] = useState(null);
  const [totalEntries, setTotalEntries] = useState(0);
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState({
    salary_month: new Date().toISOString().slice(0, 7),
    site_id: '',
    staff_party_id: '',
  });

  const now = new Date();
  const [form, setForm] = useState({
    staff_party_id: '',
    amount: '',
    salary_month: now.toISOString().slice(0, 7),
    payment_date: now.toISOString().slice(0, 10),
    payment_mode: 'bank',
    bank_account_id: '',
    remarks: '',
    override_site_id: '',
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [staffRes, bankRes, entriesRes] = await Promise.all([
        partyAPI.getParties('staff'),
        api.get('/api/bank-accounts'),
        salaryAPI.getEntries({
          salary_month: filters.salary_month || undefined,
          site_id: filters.site_id || undefined,
          staff_party_id: filters.staff_party_id || undefined,
        }),
      ]);
      setStaffList(staffRes.data?.parties?.filter(p => p.status === 'active') || []);
      setBanks(bankRes.data?.accounts || []);
      setEntries(entriesRes.data?.entries || []);
      setTotalEntries(entriesRes.data?.total || 0);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  }, [filters]);

  useEffect(() => { loadData(); }, [loadData]);

  const handleStaffChange = async (staffId) => {
    setForm(f => ({ ...f, staff_party_id: staffId }));
    setSiteResolution(null);
    if (!staffId) return;
    try {
      const res = await salaryAPI.getSiteResolution(staffId);
      setSiteResolution(res.data);
    } catch { setSiteResolution(null); }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.staff_party_id) { toast.error('Select a staff member'); return; }
    if (!form.amount || parseFloat(form.amount) <= 0) { toast.error('Enter a valid amount'); return; }
    if (!form.salary_month) { toast.error('Select salary month'); return; }
    if (!form.payment_date) { toast.error('Enter payment date'); return; }

    setSaving(true);
    try {
      const payload = {
        staff_party_id: form.staff_party_id,
        amount: parseFloat(form.amount),
        salary_month: form.salary_month,
        payment_date: form.payment_date,
        payment_mode: form.payment_mode,
        bank_account_id: form.bank_account_id || null,
        is_cash: form.payment_mode === 'cash',
        remarks: form.remarks || null,
        override_site_id: form.override_site_id || null,
      };
      const res = await salaryAPI.createEntry(payload);
      toast.success(`Salary recorded - ${res.data?.payment_no || ''} (Site: ${res.data?.site_resolution || 'auto'})`);
      setShowForm(false);
      setForm({
        staff_party_id: '', amount: '', salary_month: now.toISOString().slice(0, 7),
        payment_date: now.toISOString().slice(0, 10), payment_mode: 'bank',
        bank_account_id: '', remarks: '', override_site_id: '',
      });
      setSiteResolution(null);
      loadData();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create salary entry');
    } finally { setSaving(false); }
  };

  const filteredEntries = entries.filter(e =>
    !search || e.staff_name?.toLowerCase().includes(search.toLowerCase()) ||
    e.salary_no?.toLowerCase().includes(search.toLowerCase())
  );

  const monthTotal = filteredEntries.reduce((s, e) => s + (e.amount || 0), 0);

  const resolutionColor = {
    staff_assigned: 'text-emerald-700 bg-emerald-50',
    office_default: 'text-amber-700 bg-amber-50',
    admin_override: 'text-purple-700 bg-purple-50',
    none: 'text-red-700 bg-red-50',
  };

  return (
    <div className="space-y-4 sm:space-y-6" data-testid="salary-entry-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 sm:p-2.5 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600">
            <DollarSign className="w-5 h-5 sm:w-6 sm:h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900" data-testid="salary-page-title">Salary Entry</h1>
            <p className="text-xs sm:text-sm text-slate-500">Record staff salary payments with auto site resolution</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={() => {
            if (!filteredEntries.length) return;
            const rows = [['Salary No','Staff','Month','Amount','Site','Resolution','Mode','Date']];
            filteredEntries.forEach(e => rows.push([e.salary_no, e.staff_name, e.salary_month, e.amount, e.site_name, e.site_resolution, e.payment_mode, e.payment_date]));
            const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
            const blob = new Blob([csv], { type: 'text/csv' });
            const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `salary_${filters.salary_month || 'all'}.csv`; a.click();
            toast.success('CSV exported');
          }} disabled={!filteredEntries.length} data-testid="export-csv-btn"><Download className="w-4 h-4 mr-1" />CSV</Button>
          <Button onClick={() => setShowForm(true)} className="bg-indigo-600 hover:bg-indigo-700" data-testid="new-salary-btn">
            <Plus className="w-4 h-4 mr-1" /> New Salary
          </Button>
        </div>
      </div>

      {/* New Salary Form Modal */}
      {showForm && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm z-50 flex items-center justify-center p-4" data-testid="salary-form-modal">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between p-5 border-b border-slate-200">
              <h2 className="text-lg font-bold text-slate-800">Record Salary Payment</h2>
              <button onClick={() => { setShowForm(false); setSiteResolution(null); }} className="p-1.5 hover:bg-slate-100 rounded-lg">
                <X className="w-5 h-5 text-slate-500" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="p-5 space-y-4">
              {/* Staff Selection */}
              <div>
                <label className="text-sm font-medium text-slate-700 block mb-1.5">Staff Member *</label>
                <Select value={form.staff_party_id} onValueChange={handleStaffChange}>
                  <SelectTrigger className="h-10" data-testid="select-staff">
                    <SelectValue placeholder="Select staff member" />
                  </SelectTrigger>
                  <SelectContent>
                    {staffList.map(s => (
                      <SelectItem key={s.id} value={s.id}>
                        <span className="flex items-center gap-2">
                          <User className="w-3.5 h-3.5 text-slate-400" />
                          {s.name}
                        </span>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Site Resolution Display */}
              {siteResolution && (
                <div className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${resolutionColor[siteResolution.source] || 'bg-slate-50 text-slate-700'}`} data-testid="site-resolution">
                  <MapPin className="w-4 h-4" />
                  <span className="font-medium">Posts to: {siteResolution.site_name}</span>
                  <span className="text-xs opacity-70">({siteResolution.source?.replace('_', ' ')})</span>
                </div>
              )}

              {/* Amount + Month */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-sm font-medium text-slate-700 block mb-1.5">Amount *</label>
                  <Input type="number" min="1" step="0.01" placeholder="0.00" value={form.amount}
                    onChange={e => setForm(f => ({ ...f, amount: e.target.value }))}
                    data-testid="input-amount" className="h-10" />
                </div>
                <div>
                  <label className="text-sm font-medium text-slate-700 block mb-1.5">Salary Month *</label>
                  <Input type="month" value={form.salary_month}
                    onChange={e => setForm(f => ({ ...f, salary_month: e.target.value }))}
                    data-testid="input-salary-month" className="h-10" />
                </div>
              </div>

              {/* Payment Date + Mode */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-sm font-medium text-slate-700 block mb-1.5">Payment Date *</label>
                  <Input type="date" value={form.payment_date}
                    onChange={e => setForm(f => ({ ...f, payment_date: e.target.value }))}
                    data-testid="input-payment-date" className="h-10" />
                </div>
                <div>
                  <label className="text-sm font-medium text-slate-700 block mb-1.5">Payment Mode</label>
                  <Select value={form.payment_mode} onValueChange={v => setForm(f => ({ ...f, payment_mode: v }))}>
                    <SelectTrigger className="h-10" data-testid="select-payment-mode"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="bank">Bank Transfer</SelectItem>
                      <SelectItem value="cash">Cash</SelectItem>
                      <SelectItem value="upi">UPI</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Bank Account */}
              {form.payment_mode === 'bank' && (
                <div>
                  <label className="text-sm font-medium text-slate-700 block mb-1.5">Bank Account</label>
                  <Select value={form.bank_account_id} onValueChange={v => setForm(f => ({ ...f, bank_account_id: v }))}>
                    <SelectTrigger className="h-10" data-testid="select-bank"><SelectValue placeholder="Select bank" /></SelectTrigger>
                    <SelectContent>
                      {banks.map(b => (
                        <SelectItem key={b.id} value={b.id}>{b.bank_name} - {b.account_no}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}

              {/* Override Site (admin) */}
              <div>
                <label className="text-sm font-medium text-slate-700 block mb-1.5">Override Site (Admin)</label>
                <Select value={form.override_site_id || 'auto'} onValueChange={v => setForm(f => ({ ...f, override_site_id: v === 'auto' ? '' : v }))}>
                  <SelectTrigger className="h-10" data-testid="select-override-site"><SelectValue placeholder="Auto-resolve" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="auto">Auto-resolve (recommended)</SelectItem>
                    {(sites || []).map(s => (
                      <SelectItem key={s.id} value={s.id}>{s.name}{s.is_office ? ' (Office)' : ''}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Remarks */}
              <div>
                <label className="text-sm font-medium text-slate-700 block mb-1.5">Remarks</label>
                <Input placeholder="Optional notes..." value={form.remarks}
                  onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))}
                  data-testid="input-remarks" className="h-10" />
              </div>

              {/* Submit */}
              <div className="flex gap-3 pt-2">
                <Button type="button" variant="outline" className="flex-1" onClick={() => { setShowForm(false); setSiteResolution(null); }}>Cancel</Button>
                <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700" disabled={saving} data-testid="submit-salary-btn">
                  {saving ? <Loader2 className="w-4 h-4 mr-1 animate-spin" /> : <DollarSign className="w-4 h-4 mr-1" />}
                  Record Salary
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="grid grid-cols-2 sm:flex sm:flex-wrap gap-2 sm:gap-3 items-end bg-white border border-slate-200 rounded-xl p-3 sm:p-4" data-testid="salary-filters">
        <div>
          <label className="text-xs text-slate-500 block mb-1">Salary Month</label>
          <Input type="month" className="h-9" value={filters.salary_month}
            onChange={e => setFilters(f => ({ ...f, salary_month: e.target.value }))}
            data-testid="filter-month" />
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">Site</label>
          <Select value={filters.site_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_id: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-full sm:w-[180px] h-9" data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">Staff</label>
          <Select value={filters.staff_party_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, staff_party_id: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-full sm:w-[180px] h-9" data-testid="filter-staff"><SelectValue placeholder="All Staff" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Staff</SelectItem>
              {staffList.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <Button size="sm" className="h-9" onClick={loadData} data-testid="apply-salary-filters">
          <Filter className="w-4 h-4 mr-1" /> Apply
        </Button>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-4" data-testid="salary-summary">
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <p className="text-xs text-slate-500 uppercase font-medium">Entries</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{totalEntries}</p>
        </div>
        <div className="bg-white border border-indigo-200 rounded-lg p-4">
          <p className="text-xs text-indigo-500 uppercase font-medium">Month Total</p>
          <p className="text-2xl font-bold text-indigo-700 mt-1">{formatCurrency(monthTotal)}</p>
        </div>
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <p className="text-xs text-slate-500 uppercase font-medium">Month</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{filters.salary_month || 'All'}</p>
        </div>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
        <Input className="pl-10" placeholder="Search by staff name or salary no..." value={search}
          onChange={e => setSearch(e.target.value)} data-testid="search-salary" />
      </div>

      {/* Table */}
      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-indigo-500" /></div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="salary-table">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Salary No</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Staff</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Month</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Amount</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Site</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Resolution</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Payment</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Date</th>
                </tr>
              </thead>
              <tbody>
                {filteredEntries.length === 0 ? (
                  <tr><td colSpan={8} className="py-12 text-center text-slate-400">No salary entries found</td></tr>
                ) : filteredEntries.map((e, i) => (
                  <tr key={e.id || i} className="border-b border-slate-100 hover:bg-slate-50" data-testid={`salary-row-${i}`}>
                    <td className="py-3 px-4 font-mono text-xs text-indigo-600">{e.salary_no}</td>
                    <td className="py-3 px-4">
                      <p className="font-medium text-slate-800">{e.staff_name}</p>
                    </td>
                    <td className="py-3 px-4 text-slate-600">{e.salary_month}</td>
                    <td className="py-3 px-4 text-right font-bold text-slate-900">{formatCurrency(e.amount)}</td>
                    <td className="py-3 px-4">
                      <span className="flex items-center gap-1 text-slate-600">
                        <MapPin className="w-3.5 h-3.5 text-slate-400" />
                        {e.site_name}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${resolutionColor[e.site_resolution] || 'bg-slate-100 text-slate-600'}`}>
                        {e.site_resolution?.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-600 capitalize">{e.payment_mode}</td>
                    <td className="py-3 px-4 text-slate-500 text-xs">{formatDate(e.payment_date)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filteredEntries.length > 0 && (
            <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex justify-between">
              <span className="text-sm text-slate-600">{filteredEntries.length} entries</span>
              <span className="text-sm font-bold text-indigo-700">Total: {formatCurrency(monthTotal)}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default SalaryEntryPage;
