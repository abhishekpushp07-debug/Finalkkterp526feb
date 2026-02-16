import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  Plus, Loader2, Eye, X, Filter, Shield, Link2, DollarSign, Download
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

const CHARGE_TYPES = ["COMMISSION", "STAMP", "SWIFT", "PROCESSING", "GST", "OTHER"];
const statusColors = { ACTIVE: 'bg-emerald-100 text-emerald-700', CLOSED: 'bg-slate-100 text-slate-600', EXPIRED: 'bg-red-100 text-red-600', CLAIMED: 'bg-red-100 text-red-700' };

const BGPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [bgs, setBgs] = useState([]);
  const [fds, setFds] = useState([]);
  const [banks, setBanks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [showCharge, setShowCharge] = useState(null);
  const [showDetail, setShowDetail] = useState(null);
  const [detailData, setDetailData] = useState(null);
  const [filters, setFilters] = useState({ site_id: '', status: '' });
  const [form, setForm] = useState({ site_id: '', bg_number: '', bank_account_id: '', beneficiary_name: '', bg_amount: '', issue_date: new Date().toISOString().slice(0, 10), expiry_date: '', linked_fd_id: '', notes: '' });
  const [chargeForm, setChargeForm] = useState({ charge_date: new Date().toISOString().slice(0, 10), charge_type: 'COMMISSION', amount: '', gst_amount: '0', payment_reference: '', remarks: '' });

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_id) params.site_id = filters.site_id;
      if (filters.status) params.status = filters.status;
      const [bgR, fdR, bankR] = await Promise.all([
        api.get('/api/fd-bg/bg', { params }),
        api.get('/api/fd-bg/fd', { params: { status: 'ACTIVE' } }),
        api.get('/api/bank-accounts'),
      ]);
      setBgs(bgR.data.bgs || []);
      setFds(fdR.data.fds || []);
      setBanks(bankR.data.accounts || []);
    } catch { toast.error('Failed to load'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const createBG = async (e) => {
    e.preventDefault();
    if (!form.site_id || !form.bg_number || !form.bank_account_id || !form.bg_amount) { toast.error('Fill required fields'); return; }
    try {
      await api.post('/api/fd-bg/bg', { ...form, bg_amount: parseFloat(form.bg_amount), linked_fd_id: form.linked_fd_id || null });
      toast.success('BG created'); setShowForm(false); load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const addCharge = async (e) => {
    e.preventDefault();
    if (!chargeForm.amount) { toast.error('Amount required'); return; }
    try {
      await api.post(`/api/fd-bg/bg/${showCharge}/charges`, { ...chargeForm, amount: parseFloat(chargeForm.amount), gst_amount: parseFloat(chargeForm.gst_amount) || 0 });
      toast.success('Charge added'); setShowCharge(null); load();
      if (showDetail) loadDetail(showDetail);
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const loadDetail = async (bgId) => {
    try {
      const r = await api.get(`/api/fd-bg/bg/${bgId}`);
      setDetailData(r.data);
      setShowDetail(bgId);
    } catch { toast.error('Failed to load detail'); }
  };

  const closeBG = async (bgId) => {
    if (!window.confirm('Close this BG?')) return;
    try { await api.post(`/api/fd-bg/bg/${bgId}/close`); toast.success('BG closed'); load(); setShowDetail(null); } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const activeBGs = bgs.filter(b => b.status === 'ACTIVE');
  const totalCharges = bgs.reduce((s, b) => s + (b.total_charges || 0), 0);
  const filteredFDs = fds.filter(f => !form.site_id || f.site_id === form.site_id);

  return (
    <div className="space-y-5" data-testid="bg-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-violet-600 to-purple-700"><Shield className="w-6 h-6 text-white" /></div>
          <div><h1 className="text-2xl font-bold text-slate-900">Bank Guarantees</h1><p className="text-sm text-slate-500">BG tracking — charges ARE site expenses</p></div>
        </div>
        <Button onClick={() => setShowForm(true)} className="bg-violet-600 hover:bg-violet-700" data-testid="new-bg-btn"><Plus className="w-4 h-4 mr-2" />New BG</Button>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white border border-violet-200 rounded-lg p-4"><p className="text-xs text-violet-600 uppercase font-medium">Active BGs</p><p className="text-2xl font-bold text-violet-800">{activeBGs.length}</p></div>
        <div className="bg-white border border-slate-200 rounded-lg p-4"><p className="text-xs text-slate-500 uppercase font-medium">Total BG Amount</p><p className="text-xl font-bold text-slate-900">{formatCurrency(activeBGs.reduce((s, b) => s + (b.bg_amount || 0), 0))}</p></div>
        <div className="bg-white border border-red-200 rounded-lg p-4"><p className="text-xs text-red-500 uppercase font-medium">Total Charges</p><p className="text-xl font-bold text-red-700">{formatCurrency(totalCharges)}</p></div>
        <div className="bg-white border border-slate-200 rounded-lg p-4"><p className="text-xs text-slate-500 uppercase font-medium">Total BGs</p><p className="text-2xl font-bold text-slate-900">{bgs.length}</p></div>
      </div>

      <div className="flex gap-3 items-end bg-white border border-slate-200 rounded-xl p-4">
        <div><label className="text-xs text-slate-500 block mb-1">Site</label><Select value={filters.site_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_id: v === 'all' ? '' : v }))}><SelectTrigger className="w-[160px] h-9"><SelectValue placeholder="All" /></SelectTrigger><SelectContent><SelectItem value="all">All Sites</SelectItem>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
        <div><label className="text-xs text-slate-500 block mb-1">Status</label><Select value={filters.status || 'all'} onValueChange={v => setFilters(f => ({ ...f, status: v === 'all' ? '' : v }))}><SelectTrigger className="w-[130px] h-9"><SelectValue placeholder="All" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="ACTIVE">Active</SelectItem><SelectItem value="CLOSED">Closed</SelectItem></SelectContent></Select></div>
        <Button size="sm" className="h-9" onClick={load}><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>

      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-violet-500" /></div> : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm" data-testid="bg-table">
            <thead><tr className="border-b bg-slate-50">
              <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">BG No</th>
              <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Site</th>
              <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Bank</th>
              <th className="text-right py-3 px-3 text-xs font-semibold text-slate-500">BG Amount</th>
              <th className="text-right py-3 px-3 text-xs font-semibold text-slate-500">Charges</th>
              <th className="text-left py-3 px-3 text-xs font-semibold text-slate-500">Expiry</th>
              <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">FD</th>
              <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">Status</th>
              <th className="text-center py-3 px-3 text-xs font-semibold text-slate-500">Actions</th>
            </tr></thead>
            <tbody>{bgs.length === 0 ? <tr><td colSpan={9} className="py-8 text-center text-slate-400">No BGs</td></tr> : bgs.map((b, i) => (
              <tr key={b.id} className="border-b border-slate-100 hover:bg-slate-50" data-testid={`bg-row-${i}`}>
                <td className="py-3 px-3 font-mono text-violet-700 font-medium">{b.bg_number}</td>
                <td className="py-3 px-3 text-slate-700">{b.site_name}</td>
                <td className="py-3 px-3 text-slate-600">{b.bank_name}</td>
                <td className="py-3 px-3 text-right font-semibold">{formatCurrency(b.bg_amount)}</td>
                <td className="py-3 px-3 text-right text-red-600">{formatCurrency(b.total_charges)}</td>
                <td className="py-3 px-3 text-slate-600">{formatDate(b.expiry_date)}</td>
                <td className="py-3 px-3 text-center">{b.linked_fd_id ? <Link2 className="w-4 h-4 text-cyan-500 mx-auto" /> : '-'}</td>
                <td className="py-3 px-3 text-center"><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColors[b.status] || 'bg-slate-100'}`}>{b.status}</span></td>
                <td className="py-3 px-3 text-center flex gap-1 justify-center">
                  <Button size="sm" variant="ghost" onClick={() => loadDetail(b.id)}><Eye className="w-4 h-4" /></Button>
                  {b.status === 'ACTIVE' && <Button size="sm" variant="ghost" onClick={() => setShowCharge(b.id)} data-testid={`add-charge-${i}`}><DollarSign className="w-4 h-4 text-red-500" /></Button>}
                </td>
              </tr>))}</tbody>
          </table>
        </div>
      )}

      {/* Create BG Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="bg-form-modal">
          <div className="bg-white rounded-xl border shadow-xl w-full max-w-lg mx-4 p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between mb-4"><h2 className="text-lg font-bold">Create BG</h2><button onClick={() => setShowForm(false)}><X className="w-5 h-5 text-slate-500" /></button></div>
            <form onSubmit={createBG} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Site *</label><Select value={form.site_id} onValueChange={v => setForm(f => ({ ...f, site_id: v }))}><SelectTrigger data-testid="bg-site"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
                <div><label className="text-xs text-slate-500 block mb-1">Bank *</label><Select value={form.bank_account_id} onValueChange={v => setForm(f => ({ ...f, bank_account_id: v }))}><SelectTrigger data-testid="bg-bank"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{banks.map(b => <SelectItem key={b.id} value={b.id}>{b.bank_name}</SelectItem>)}</SelectContent></Select></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">BG Number *</label><Input value={form.bg_number} onChange={e => setForm(f => ({ ...f, bg_number: e.target.value }))} data-testid="bg-number" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">BG Amount *</label><Input type="number" value={form.bg_amount} onChange={e => setForm(f => ({ ...f, bg_amount: e.target.value }))} data-testid="bg-amount" /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Beneficiary</label><Input value={form.beneficiary_name} onChange={e => setForm(f => ({ ...f, beneficiary_name: e.target.value }))} /></div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Issue Date</label><Input type="date" value={form.issue_date} onChange={e => setForm(f => ({ ...f, issue_date: e.target.value }))} /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Expiry Date *</label><Input type="date" value={form.expiry_date} onChange={e => setForm(f => ({ ...f, expiry_date: e.target.value }))} data-testid="bg-expiry" /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Linked FD (optional)</label>
                <Select value={form.linked_fd_id || 'none'} onValueChange={v => setForm(f => ({ ...f, linked_fd_id: v === 'none' ? '' : v }))}>
                  <SelectTrigger data-testid="bg-linked-fd"><SelectValue placeholder="None" /></SelectTrigger>
                  <SelectContent><SelectItem value="none">None</SelectItem>{filteredFDs.map(f => <SelectItem key={f.id} value={f.id}>{f.fd_number} - {formatCurrency(f.principal_amount)}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="flex justify-end gap-3 pt-2"><Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button><Button type="submit" className="bg-violet-600 hover:bg-violet-700" data-testid="create-bg-btn">Create BG</Button></div>
            </form>
          </div>
        </div>
      )}

      {/* Add Charge Modal */}
      {showCharge && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="charge-modal">
          <div className="bg-white rounded-xl border shadow-xl w-full max-w-sm mx-4 p-6">
            <h2 className="text-lg font-bold mb-1">Add BG Charge</h2>
            <p className="text-xs text-red-500 mb-4">This is a SITE EXPENSE and impacts P&L.</p>
            <form onSubmit={addCharge} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Type *</label><Select value={chargeForm.charge_type} onValueChange={v => setChargeForm(f => ({ ...f, charge_type: v }))}><SelectTrigger data-testid="charge-type"><SelectValue /></SelectTrigger><SelectContent>{CHARGE_TYPES.map(t => <SelectItem key={t} value={t}>{t}</SelectItem>)}</SelectContent></Select></div>
                <div><label className="text-xs text-slate-500 block mb-1">Date</label><Input type="date" value={chargeForm.charge_date} onChange={e => setChargeForm(f => ({ ...f, charge_date: e.target.value }))} /></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Amount *</label><Input type="number" value={chargeForm.amount} onChange={e => setChargeForm(f => ({ ...f, amount: e.target.value }))} data-testid="charge-amount" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">GST</label><Input type="number" value={chargeForm.gst_amount} onChange={e => setChargeForm(f => ({ ...f, gst_amount: e.target.value }))} /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Reference</label><Input value={chargeForm.payment_reference} onChange={e => setChargeForm(f => ({ ...f, payment_reference: e.target.value }))} /></div>
              <div className="flex justify-end gap-3 pt-2"><Button type="button" variant="outline" onClick={() => setShowCharge(null)}>Cancel</Button><Button type="submit" className="bg-red-600 hover:bg-red-700" data-testid="submit-charge-btn">Add Charge</Button></div>
            </form>
          </div>
        </div>
      )}

      {/* BG Detail Modal */}
      {showDetail && detailData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="bg-detail-modal">
          <div className="bg-white rounded-xl border shadow-xl w-full max-w-2xl mx-4 p-6 max-h-[85vh] overflow-y-auto">
            <div className="flex justify-between mb-4">
              <div><h2 className="text-lg font-bold">{detailData.bg.bg_number}</h2><p className="text-sm text-slate-500">{detailData.bg.site_name} &middot; {detailData.bg.bank_name}</p></div>
              <div className="flex gap-2">
                {detailData.bg.status === 'ACTIVE' && <>
                  <Button size="sm" variant="outline" onClick={() => { setShowCharge(showDetail); }}>Add Charge</Button>
                  <Button size="sm" variant="outline" className="text-red-600" onClick={() => closeBG(showDetail)}>Close BG</Button>
                </>}
                <button onClick={() => setShowDetail(null)}><X className="w-5 h-5 text-slate-500" /></button>
              </div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
              <div className="bg-slate-50 rounded-lg p-3"><p className="text-xs text-slate-500">BG Amount</p><p className="font-bold">{formatCurrency(detailData.bg.bg_amount)}</p></div>
              <div className="bg-red-50 rounded-lg p-3"><p className="text-xs text-red-500">Total Charges</p><p className="font-bold text-red-700">{formatCurrency(detailData.bg.total_charges)}</p></div>
              <div className="bg-slate-50 rounded-lg p-3"><p className="text-xs text-slate-500">Linked FD</p><p className="font-bold">{detailData.linked_fd ? detailData.linked_fd.fd_number : 'None'}</p></div>
              <div className="bg-slate-50 rounded-lg p-3"><p className="text-xs text-slate-500">Status</p><p className="font-bold">{detailData.bg.status}</p></div>
            </div>
            <h3 className="font-semibold text-slate-700 mb-2">Charges ({detailData.charges.length})</h3>
            {detailData.charges.length === 0 ? <p className="text-sm text-slate-400">No charges yet</p> : (
              <table className="w-full text-sm">
                <thead><tr className="border-b"><th className="text-left py-2 px-2 text-xs text-slate-500">Date</th><th className="text-left py-2 px-2 text-xs text-slate-500">Type</th><th className="text-right py-2 px-2 text-xs text-slate-500">Amount</th><th className="text-right py-2 px-2 text-xs text-slate-500">GST</th><th className="text-right py-2 px-2 text-xs text-slate-500">Total</th></tr></thead>
                <tbody>{detailData.charges.map((c, i) => (
                  <tr key={c.id} className="border-b border-slate-100"><td className="py-2 px-2">{formatDate(c.charge_date)}</td><td className="py-2 px-2">{c.charge_type}</td><td className="py-2 px-2 text-right">{formatCurrency(c.amount)}</td><td className="py-2 px-2 text-right">{formatCurrency(c.gst_amount)}</td><td className="py-2 px-2 text-right font-semibold">{formatCurrency(c.total_amount)}</td></tr>
                ))}</tbody>
              </table>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default BGPage;
