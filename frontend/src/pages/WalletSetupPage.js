import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { partyAPI, siteAPI, formatCurrency } from '../services/api';
import {
  Plus, Wallet, Edit, ToggleLeft, ToggleRight, Loader2, Building2, User, MapPin, Send, DollarSign
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const typeIcons = { STAFF: User, SITE: MapPin, OFFICE: Building2 };
const typeColors = { STAFF: 'bg-blue-100 text-blue-700 border-blue-200', SITE: 'bg-emerald-100 text-emerald-700 border-emerald-200', OFFICE: 'bg-purple-100 text-purple-700 border-purple-200' };

const WalletSetupPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [wallets, setWallets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [parties, setParties] = useState([]);
  const [form, setForm] = useState({ wallet_type: 'STAFF', owner_id: '', name: '', opening_balance: '0' });

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get('/api/roznamcha/wallets', { params: { include_inactive: true } });
      setWallets(res.data.wallets || []);
    } catch { toast.error('Failed to load wallets'); }
    finally { setLoading(false); }
  };

  useEffect(() => {
    load();
    partyAPI.getParties('staff', undefined, { limit: 200 }).then(r => setParties(r.data?.data || r.data?.parties || [])).catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.owner_id || !form.name) { toast.error('Fill all required fields'); return; }
    try {
      await api.post('/api/roznamcha/wallets', { ...form, opening_balance: parseFloat(form.opening_balance) || 0 });
      toast.success('Wallet created');
      setShowForm(false);
      setForm({ wallet_type: 'STAFF', owner_id: '', name: '', opening_balance: '0' });
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed to create wallet'); }
  };

  const toggleWallet = async (id) => {
    try {
      await api.put(`/api/roznamcha/wallets/${id}/toggle`);
      toast.success('Wallet toggled');
      load();
    } catch { toast.error('Failed to toggle wallet'); }
  };

  const ownerOptions = () => {
    if (form.wallet_type === 'STAFF') return parties.map(p => ({ id: p.id, name: p.name }));
    if (form.wallet_type === 'SITE') return (sites || []).map(s => ({ id: s.id, name: s.name }));
    return [{ id: 'office', name: 'Office' }];
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#ccfbf1 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="wallet-setup-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600">
            <Wallet className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Wallet Setup</h1>
            <p className="text-sm text-slate-500">Manage cash wallets for staff, sites & office</p>
          </div>
        </div>
        <Button onClick={() => setShowForm(true)} className="bg-indigo-600 hover:bg-indigo-700" data-testid="new-wallet-btn">
          <Plus className="w-4 h-4 mr-2" />New Wallet
        </Button>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {['STAFF', 'SITE', 'OFFICE'].map(type => {
          const tw = wallets.filter(w => w.wallet_type === type && w.active);
          const Icon = typeIcons[type];
          return (
            <div key={type} className={`border rounded-xl p-4 ${typeColors[type]}`} data-testid={`wallet-summary-${type}`}>
              <div className="flex items-center gap-2 mb-2"><Icon className="w-5 h-5" /><span className="font-semibold text-sm">{type} Wallets</span></div>
              <p className="text-2xl font-bold">{tw.length}</p>
              <p className="text-xs mt-1">Total Balance: {formatCurrency(tw.reduce((s, w) => s + (w.current_balance || 0), 0))}</p>
            </div>
          );
        })}
      </div>

      {/* Wallets List */}
      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-indigo-500" /></div>
      ) : wallets.length === 0 ? (
        <div className="text-center py-16 bg-white border border-slate-200 rounded-xl">
          <Wallet className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <p className="text-slate-500 font-medium">No wallets created yet</p>
          <p className="text-sm text-slate-400 mt-1 mb-4">Create your first wallet to start recording Roznamcha entries</p>
          <Button onClick={() => setShowForm(true)} className="bg-indigo-600 hover:bg-indigo-700" data-testid="empty-add-wallet-btn">
            <Plus className="w-4 h-4 mr-2" />Create First Wallet
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {wallets.map(w => {
            const Icon = typeIcons[w.wallet_type] || Wallet;
            return (
              <div key={w.id} className={`bg-white border rounded-xl p-5 hover:shadow-md transition-shadow ${!w.active ? 'opacity-50' : ''}`} data-testid={`wallet-card-${w.id}`}>
                <div className="flex items-center justify-between mb-3 cursor-pointer" onClick={() => w.active && navigate(`/roznamcha/ledger/${w.id}`)}>
                  <div className="flex items-center gap-2">
                    <div className={`p-1.5 rounded-lg ${typeColors[w.wallet_type]?.split(' ')[0] || 'bg-slate-100'}`}><Icon className="w-4 h-4" /></div>
                    <span className="text-xs font-medium uppercase text-slate-400">{w.wallet_type}</span>
                  </div>
                  <button onClick={(e) => { e.stopPropagation(); toggleWallet(w.id); }} data-access-permission="finance.roznamcha.edit" className="text-slate-400 hover:text-slate-600" data-testid={`toggle-wallet-${w.id}`}>
                    {w.active ? <ToggleRight className="w-6 h-6 text-emerald-500" /> : <ToggleLeft className="w-6 h-6" />}
                  </button>
                </div>
                <div className="cursor-pointer" onClick={() => w.active && navigate(`/roznamcha/ledger/${w.id}`)}>
                  <h3 className="font-semibold text-slate-800 text-lg break-words">{w.name}</h3>
                  <p data-testid={`wallet-status-${w.id}`} className="text-xs text-slate-500">{w.active ? 'Active' : 'Inactive'}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{w.owner_name}</p>
                  <div className="mt-3 pt-3 border-t border-slate-100 flex justify-between items-end">
                    <div>
                      <p className="text-xs text-slate-500">Balance</p>
                      <p className={`text-xl font-bold ${w.current_balance >= 0 ? 'text-slate-900' : 'text-red-600'}`}>{formatCurrency(w.current_balance)}</p>
                    </div>
                    <p className="text-xs text-slate-400">Opening: {formatCurrency(w.opening_balance)}</p>
                  </div>
                </div>
                {/* Quick Action Buttons */}
                {w.active && (
                  <div className="mt-3 pt-3 border-t border-slate-100 flex gap-2">
                    <Button size="sm" variant="outline" className="flex-1 h-8 text-xs border-indigo-200 text-indigo-700 hover:bg-indigo-50"
                      onClick={() => navigate(`/roznamcha/ledger/${w.id}?action=transfer`)} data-testid={`quick-transfer-${w.id}`}>
                      <Send className="w-3.5 h-3.5 mr-1" />Transfer
                    </Button>
                    <Button size="sm" className="flex-1 h-8 text-xs bg-red-600 hover:bg-red-700"
                      onClick={() => navigate(`/roznamcha/ledger/${w.id}?action=expense`)} data-testid={`quick-expense-${w.id}`}>
                      <DollarSign className="w-3.5 h-3.5 mr-1" />Spend
                    </Button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Create Form Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="wallet-form-modal">
          <div className="bg-white rounded-xl border shadow-xl w-full max-w-md mx-4 p-6">
            <h2 className="text-lg font-bold text-slate-900 mb-4">Create Wallet</h2>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-xs text-slate-500 block mb-1">Wallet Type *</label>
                <Select value={form.wallet_type} onValueChange={v => setForm(f => ({ ...f, wallet_type: v, owner_id: '' }))}>
                  <SelectTrigger data-testid="wallet-type-select"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="STAFF">Staff</SelectItem>
                    <SelectItem value="SITE">Site</SelectItem>
                    <SelectItem value="OFFICE">Office</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-xs text-slate-500 block mb-1">{form.wallet_type === 'STAFF' ? 'Staff' : form.wallet_type === 'SITE' ? 'Site' : 'Office'} *</label>
                <Select value={form.owner_id} onValueChange={v => { const opt = ownerOptions().find(o => o.id === v); setForm(f => ({ ...f, owner_id: v, name: f.name || opt?.name || '' })); }}>
                  <SelectTrigger data-testid="owner-select"><SelectValue placeholder="Select..." /></SelectTrigger>
                  <SelectContent>
                    {ownerOptions().map(o => <SelectItem key={o.id} value={o.id}>{o.name}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-xs text-slate-500 block mb-1">Wallet Name *</label>
                <Input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} placeholder="e.g. Mr Pappu Cash" data-testid="wallet-name" />
              </div>
              <div>
                <label className="text-xs text-slate-500 block mb-1">Opening Balance</label>
                <Input type="number" value={form.opening_balance} onChange={e => setForm(f => ({ ...f, opening_balance: e.target.value }))} data-testid="opening-balance" />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
                <Button type="submit" className="bg-indigo-600 hover:bg-indigo-700" data-testid="create-wallet-btn">Create</Button>
              </div>
            </form>
          </div>
        </div>
      )}
      </div>
    </div>
  );
};

export default WalletSetupPage;
