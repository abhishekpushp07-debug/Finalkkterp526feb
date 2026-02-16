import React, { useState, useEffect } from 'react';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  Plus, Loader2, Building2, Eye, Lock, Unlock, X, ArrowLeft,
  Filter, Landmark, Shield, Link2, Download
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

const statusColors = { ACTIVE: 'bg-emerald-100 text-emerald-700', CLOSED: 'bg-slate-100 text-slate-600', MATURED: 'bg-blue-100 text-blue-700', BROKEN: 'bg-amber-100 text-amber-700', EXPIRED: 'bg-red-100 text-red-600', CLAIMED: 'bg-red-100 text-red-700' };

const FDPage = () => {
  const { sites } = useSite();
  const [fds, setFds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [banks, setBanks] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [showClose, setShowClose] = useState(null);
  const [filters, setFilters] = useState({ site_id: '', status: '' });
  const [form, setForm] = useState({ site_id: '', bank_account_id: '', fd_number: '', principal_amount: '', start_date: new Date().toISOString().slice(0, 10), maturity_date: '', interest_rate: '', notes: '' });
  const [closeForm, setCloseForm] = useState({ amount_received: '', interest_earned: '0', close_date: new Date().toISOString().slice(0, 10), interest_to_site: true });

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_id) params.site_id = filters.site_id;
      if (filters.status) params.status = filters.status;
      const r = await api.get('/api/fd-bg/fd', { params });
      setFds(r.data.fds || []);
    } catch { toast.error('Failed to load FDs'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); api.get('/api/bank-accounts').then(r => setBanks(r.data.accounts || [])).catch(() => {}); }, []);

  const createFD = async (e) => {
    e.preventDefault();
    if (!form.site_id || !form.bank_account_id || !form.fd_number || !form.principal_amount) { toast.error('Fill required fields'); return; }
    try {
      await api.post('/api/fd-bg/fd', { ...form, principal_amount: parseFloat(form.principal_amount), interest_rate: parseFloat(form.interest_rate) || null });
      toast.success('FD created'); setShowForm(false); load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const closeFD = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/fd-bg/fd/${showClose}/close`, { ...closeForm, amount_received: parseFloat(closeForm.amount_received), interest_earned: parseFloat(closeForm.interest_earned) || 0 });
      toast.success('FD closed'); setShowClose(null); load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const activeFDs = fds.filter(f => f.status === 'ACTIVE');
  const totalPrincipal = activeFDs.reduce((s, f) => s + (f.principal_amount || 0), 0);

  return (
    <div className="space-y-5" data-testid="fd-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-cyan-600 to-blue-700"><Landmark className="w-6 h-6 text-white" /></div>
          <div><h1 className="text-2xl font-bold text-slate-900">Fixed Deposits</h1><p className="text-sm text-slate-500">Asset tracking — NOT expense</p></div>
        </div>
        <Button onClick={() => setShowForm(true)} className="bg-cyan-600 hover:bg-cyan-700" data-testid="new-fd-btn"><Plus className="w-4 h-4 mr-2" />New FD</Button>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white border border-cyan-200 rounded-lg p-4"><p className="text-xs text-cyan-600 uppercase font-medium">Active FDs</p><p className="text-2xl font-bold text-cyan-800">{activeFDs.length}</p></div>
        <div className="bg-white border border-slate-200 rounded-lg p-4"><p className="text-xs text-slate-500 uppercase font-medium">Total Principal</p><p className="text-xl font-bold text-slate-900">{formatCurrency(totalPrincipal)}</p></div>
        <div className="bg-white border border-slate-200 rounded-lg p-4"><p className="text-xs text-slate-500 uppercase font-medium">Total FDs</p><p className="text-2xl font-bold text-slate-900">{fds.length}</p></div>
        <div className="bg-white border border-emerald-200 rounded-lg p-4"><p className="text-xs text-emerald-600 uppercase font-medium">Interest Earned</p><p className="text-xl font-bold text-emerald-700">{formatCurrency(fds.reduce((s, f) => s + (f.interest_earned || 0), 0))}</p></div>
      </div>

      <div className="flex gap-3 items-end bg-white border border-slate-200 rounded-xl p-4">
        <div><label className="text-xs text-slate-500 block mb-1">Site</label>
          <Select value={filters.site_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_id: v === 'all' ? '' : v }))}><SelectTrigger className="w-[160px] h-9"><SelectValue placeholder="All" /></SelectTrigger><SelectContent><SelectItem value="all">All Sites</SelectItem>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
        <div><label className="text-xs text-slate-500 block mb-1">Status</label>
          <Select value={filters.status || 'all'} onValueChange={v => setFilters(f => ({ ...f, status: v === 'all' ? '' : v }))}><SelectTrigger className="w-[130px] h-9"><SelectValue placeholder="All" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="ACTIVE">Active</SelectItem><SelectItem value="MATURED">Matured</SelectItem><SelectItem value="BROKEN">Broken</SelectItem></SelectContent></Select></div>
        <Button size="sm" className="h-9" onClick={load}><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>

      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-cyan-500" /></div> : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm" data-testid="fd-table">
            <thead><tr className="border-b bg-slate-50">
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500">FD No</th>
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500">Site</th>
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500">Bank</th>
              <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500">Principal</th>
              <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500">Maturity</th>
              <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500">Status</th>
              <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500">Action</th>
            </tr></thead>
            <tbody>{fds.length === 0 ? <tr><td colSpan={7} className="py-8 text-center text-slate-400">No FDs</td></tr> : fds.map((f, i) => (
              <tr key={f.id} className="border-b border-slate-100 hover:bg-slate-50" data-testid={`fd-row-${i}`}>
                <td className="py-3 px-4 font-mono text-cyan-700 font-medium">{f.fd_number}</td>
                <td className="py-3 px-4 text-slate-700">{f.site_name}</td>
                <td className="py-3 px-4 text-slate-600">{f.bank_name}</td>
                <td className="py-3 px-4 text-right font-semibold">{formatCurrency(f.principal_amount)}</td>
                <td className="py-3 px-4 text-slate-600">{formatDate(f.maturity_date)}</td>
                <td className="py-3 px-4 text-center"><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColors[f.status] || 'bg-slate-100'}`}>{f.status}</span></td>
                <td className="py-3 px-4 text-center">{f.status === 'ACTIVE' && <Button size="sm" variant="ghost" onClick={() => { setShowClose(f.id); setCloseForm(c => ({ ...c, amount_received: String(f.principal_amount) })); }} data-testid={`close-fd-${i}`}><Unlock className="w-4 h-4" /></Button>}</td>
              </tr>))}</tbody>
          </table>
        </div>
      )}

      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="fd-form-modal">
          <div className="bg-white rounded-xl border shadow-xl w-full max-w-md mx-4 p-6">
            <div className="flex justify-between mb-4"><h2 className="text-lg font-bold">Create FD</h2><button onClick={() => setShowForm(false)}><X className="w-5 h-5 text-slate-500" /></button></div>
            <form onSubmit={createFD} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Site *</label><Select value={form.site_id} onValueChange={v => setForm(f => ({ ...f, site_id: v }))}><SelectTrigger data-testid="fd-site"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
                <div><label className="text-xs text-slate-500 block mb-1">Bank *</label><Select value={form.bank_account_id} onValueChange={v => setForm(f => ({ ...f, bank_account_id: v }))}><SelectTrigger data-testid="fd-bank"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{banks.map(b => <SelectItem key={b.id} value={b.id}>{b.bank_name} - {b.account_name}</SelectItem>)}</SelectContent></Select></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">FD Number *</label><Input value={form.fd_number} onChange={e => setForm(f => ({ ...f, fd_number: e.target.value }))} data-testid="fd-number" /></div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Principal *</label><Input type="number" value={form.principal_amount} onChange={e => setForm(f => ({ ...f, principal_amount: e.target.value }))} data-testid="fd-principal" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Interest Rate %</label><Input type="number" step="0.01" value={form.interest_rate} onChange={e => setForm(f => ({ ...f, interest_rate: e.target.value }))} /></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Start Date *</label><Input type="date" value={form.start_date} onChange={e => setForm(f => ({ ...f, start_date: e.target.value }))} /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Maturity Date *</label><Input type="date" value={form.maturity_date} onChange={e => setForm(f => ({ ...f, maturity_date: e.target.value }))} data-testid="fd-maturity" /></div>
              </div>
              <div className="flex justify-end gap-3 pt-2"><Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button><Button type="submit" className="bg-cyan-600 hover:bg-cyan-700" data-testid="create-fd-btn">Create FD</Button></div>
            </form>
          </div>
        </div>
      )}

      {showClose && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="fd-close-modal">
          <div className="bg-white rounded-xl border shadow-xl w-full max-w-sm mx-4 p-6">
            <h2 className="text-lg font-bold mb-4">Close / Mature FD</h2>
            <form onSubmit={closeFD} className="space-y-3">
              <div><label className="text-xs text-slate-500 block mb-1">Amount Received *</label><Input type="number" value={closeForm.amount_received} onChange={e => setCloseForm(f => ({ ...f, amount_received: e.target.value }))} data-testid="close-amount" /></div>
              <div><label className="text-xs text-slate-500 block mb-1">Interest Earned</label><Input type="number" value={closeForm.interest_earned} onChange={e => setCloseForm(f => ({ ...f, interest_earned: e.target.value }))} data-testid="close-interest" /></div>
              <div><label className="text-xs text-slate-500 block mb-1">Close Date</label><Input type="date" value={closeForm.close_date} onChange={e => setCloseForm(f => ({ ...f, close_date: e.target.value }))} /></div>
              <div className="flex justify-end gap-3 pt-2"><Button type="button" variant="outline" onClick={() => setShowClose(null)}>Cancel</Button><Button type="submit" className="bg-cyan-600 hover:bg-cyan-700" data-testid="submit-close-btn">Close FD</Button></div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default FDPage;
