import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { Send, Loader2, ArrowRight, Wallet } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { todayIST } from '../utils/istDate';
import { RejectedNote } from '../components/checking/CheckStatusBadge';
import { TransferPhotos, saveTransferPhotos } from '../components/wallet/TransferPhotos';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const RoznamchaTransferPage = () => {
  const navigate = useNavigate();
  const editId = useSearchParams()[0].get('edit');   // ?edit=<transfer id> corrects a transfer (both sides)
  const [editing, setEditing] = useState(null);
  const [wallets, setWallets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [photos, setPhotos] = useState([]);
  const [form, setForm] = useState({
    from_wallet_id: '', to_wallet_id: '', amount: '',
    entry_date: todayIST(), narration: ''
  });

  useEffect(() => {
    if (!editId) return;
    api.get(`/api/roznamcha/transfer/${editId}`).then(({ data: { transfer: t } }) => {
      setEditing(t);
      setForm({ from_wallet_id: t.from_wallet_id, to_wallet_id: t.to_wallet_id, amount: t.amount, entry_date: t.entry_date, narration: t.narration, correction_reason: '' });
    }).catch(err => toast.error(err.response?.data?.detail || 'Transfer could not be loaded'));
  }, [editId]);

  useEffect(() => {
    api.get('/api/roznamcha/wallets').then(r => { setWallets(r.data.wallets || []); setLoading(false); }).catch(() => { toast.error('Failed to load wallets'); setLoading(false); });
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.from_wallet_id || !form.to_wallet_id || !form.amount) { toast.error('Fill all required fields'); return; }
    if (form.from_wallet_id === form.to_wallet_id) { toast.error('Cannot transfer to same wallet'); return; }
    setSubmitting(true);
    try {
      if (editId) {
        const res = await api.put(`/api/roznamcha/transfer/${editId}`, { ...form, amount: parseFloat(form.amount) });
        toast.success(res.data.message);
        navigate(`/roznamcha/ledger/${form.from_wallet_id}`);
        return;
      }
      const res = await api.post('/api/roznamcha/transfer', { ...form, amount: parseFloat(form.amount) });
      toast.success(res.data.message);
      const sent = await saveTransferPhotos(res.data.entry_ids, photos);
      if (sent?.failed) toast.warning(`${sent.success} photo save hui, ${sent.failed} nahi — wallet ledger se dobara jodiye`);
      setForm({ from_wallet_id: '', to_wallet_id: '', amount: '', entry_date: todayIST(), narration: '' }); setPhotos([]);
      const r = await api.get('/api/roznamcha/wallets'); setWallets(r.data.wallets || []);
    } catch (err) { toast.error(err.response?.data?.detail || 'Transfer failed'); }
    finally { setSubmitting(false); }
  };

  const srcWallet = wallets.find(w => w.id === form.from_wallet_id);
  const dstWallet = wallets.find(w => w.id === form.to_wallet_id);
  const activeWallets = wallets.filter(w => w.active || (editing && [editing.from_wallet_id, editing.to_wallet_id].includes(w.id)));

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-indigo-500" /></div>;

  return (
    <div className="max-w-2xl mx-auto space-y-4" style={{ paddingTop: 24 }} data-testid="roznamcha-transfer-page">
      <div className="flex items-center gap-3">
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600"><Send className="w-6 h-6 text-white" /></div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{editId ? `Edit Transfer ${editing?.entry_no || ''}` : 'Quick Transfer'}</h1>
          <p className="text-sm text-slate-500">Move cash between wallets (NOT an expense)</p>
        </div>
      </div>
      {editing?.statuses?.includes('rejected') && <RejectedNote status="rejected" testId="transfer-edit-rejected-note" fix="Edit karke (dono taraf saath)" />}

      <form onSubmit={handleSubmit} className="space-y-5">
        <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-3 items-end">
            <div className="sm:col-span-2 min-w-0 relative">
              <label className="text-xs text-slate-500 block mb-1">From Wallet *</label>
              <Select value={form.from_wallet_id} onValueChange={v => setForm(f => ({ ...f, from_wallet_id: v }))}>
                <SelectTrigger data-testid="from-wallet"><SelectValue placeholder="Select source..." /></SelectTrigger>
                <SelectContent>{activeWallets.map(w => <SelectItem data-testid={`cash-source-option-${w.id}`} key={w.id} value={w.id}>{w.name} ({w.wallet_type})</SelectItem>)}</SelectContent>
              </Select>
              {srcWallet && !srcWallet.balance_hidden && <p data-testid="cash-source-balance" className="text-xs text-slate-400 mt-1">Balance: {formatCurrency(srcWallet.current_balance)}</p>}
            </div>
            <div className="hidden sm:flex justify-center pb-2"><ArrowRight className="w-6 h-6 text-indigo-400" /></div>
            <div className="sm:col-span-2 min-w-0 relative">
              <label className="text-xs text-slate-500 block mb-1">To Wallet *</label>
              <Select value={form.to_wallet_id} onValueChange={v => setForm(f => ({ ...f, to_wallet_id: v }))}>
                <SelectTrigger data-testid="to-wallet"><SelectValue placeholder="Select destination..." /></SelectTrigger>
                <SelectContent>{activeWallets.filter(w => w.id !== form.from_wallet_id).map(w => <SelectItem data-testid={`cash-destination-option-${w.id}`} key={w.id} value={w.id}>{w.name} ({w.wallet_type})</SelectItem>)}</SelectContent>
              </Select>
              {dstWallet && !dstWallet.balance_hidden && <p data-testid="cash-destination-balance" className="text-xs text-slate-400 mt-1">Balance: {formatCurrency(dstWallet.current_balance)}</p>}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-slate-500 block mb-1">Amount *</label>
              <Input type="number" value={form.amount} onChange={e => setForm(f => ({ ...f, amount: e.target.value }))} placeholder="0" className="text-lg" data-testid="transfer-amount" />
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Date *</label>
              <Input type="date" entry value={form.entry_date} onChange={e => setForm(f => ({ ...f, entry_date: e.target.value }))} className="text-lg" data-testid="transfer-date" />
            </div>
          </div>

          <div>
            <label className="text-xs text-slate-500 block mb-1">Note / Narration</label>
            <Input value={form.narration} onChange={e => setForm(f => ({ ...f, narration: e.target.value }))} placeholder="e.g. Cash given for site expenses" data-testid="transfer-narration" />
          </div>
          <TransferPhotos editing={editing} files={photos} setFiles={setPhotos} />
          {editId && <div>
            <label className="text-xs text-slate-500 block mb-1">Correction reason {editing?.checked && <span className="text-red-600">*</span>}</label>
            <Input value={form.correction_reason || ''} onChange={e => setForm(f => ({ ...f, correction_reason: e.target.value }))} placeholder="Kya badla aur kyon" data-testid="transfer-correction-reason" />
            <p className="text-xs text-slate-500 mt-1" data-testid="transfer-edit-note">Dono taraf (bhejne wala aur paane wala wallet) saath badlenge aur dobara Checking mein jayenge.</p>
          </div>}
        </div>

        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-sm text-amber-800">
          <strong>Note:</strong> Wallet transfers are NOT company expenses. This only moves cash from one wallet to another. To record an actual expense, use the "Spend (Expense)" button in the wallet ledger.
        </div>

        <div className="flex justify-end gap-3">
          <Button data-testid="cash-transfer-cancel" type="button" variant="outline" onClick={() => navigate('/roznamcha/wallets')}>Cancel</Button>
          <Button type="submit" disabled={submitting} className="bg-indigo-600 hover:bg-indigo-700" data-testid="submit-transfer-btn">
            {submitting ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Send className="w-4 h-4 mr-2" />}
            {editId ? 'Save Changes' : 'Execute Transfer'}
          </Button>
        </div>
      </form>

      {activeWallets.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-slate-700 mb-3">Wallet Balances</h3>
          <div className="space-y-2">
            {activeWallets.map(w => (
              <div key={w.id} className="flex flex-wrap gap-2 items-center justify-between py-1.5 px-2 rounded hover:bg-slate-50 cursor-pointer" onClick={() => navigate(`/roznamcha/ledger/${w.id}`)} data-testid={`wallet-bal-${w.id}`}>
                <div className="flex min-w-0 flex-wrap items-center gap-2">
                  <Wallet className="w-4 h-4 text-slate-400" />
                  <span className="text-sm text-slate-700 break-all">{w.name}</span>
                  <span className="text-xs text-slate-400">({w.wallet_type})</span>
                </div>
                {w.balance_hidden ? <span className="text-xs font-semibold text-slate-400" data-testid={`wallet-bal-hidden-${w.id}`}>Balance chhupa hai</span>
                  : <span className={`text-sm font-semibold ${w.current_balance >= 0 ? 'text-slate-900' : 'text-red-600'}`}>{formatCurrency(w.current_balance)}</span>}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default RoznamchaTransferPage;
