import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { partyAPI, siteAPI } from '../services/api';
import { SmartPartySelector } from '../components/SmartSelectors';
import { formatLedgerMoney as formatCurrency } from '../components/ledger/ledgerFormat';
import {
  Plus, Wallet, Edit, ToggleLeft, ToggleRight, Loader2, Building2, User, MapPin, Send, DollarSign, BellRing, Lock, ShieldCheck
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { FactoryCashPanel } from '../components/wallet/FactoryCashPanel';
import { RenameWalletDialog } from '../components/wallet/RenameWalletDialog';
import { errorText } from '../components/wallet/factoryCashApi';
import { FullscreenToggle } from '../components/ui/fullscreen-toggle';
import { CommonLimitPanel, LowBanner, LowNote, WalletLimitDialog } from '../components/wallet/WalletLowAlert';
import { WalletAccessDialog } from '../components/wallet/WalletAccessDialog';
import { DisabledWalletsSection, DisabledCashLine, DisableWalletDialog, holdsCash } from '../components/wallet/DisabledWallets';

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
  const [renaming, setRenaming] = useState(null);
  const [limitOf, setLimitOf] = useState(null);
  const [commonLimit, setCommonLimit] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [boss, setBoss] = useState(false);
  const [showAccess, setShowAccess] = useState(false);
  const [disabling, setDisabling] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get('/api/roznamcha/wallets', { params: { include_inactive: true } });
      setWallets(res.data.wallets || []);
      setCommonLimit(res.data.common_low_limit ?? null);
      setBoss(Boolean(res.data.can_manage_access));
    } catch { toast.error('Failed to load wallets'); }
    finally { setLoading(false); setRefreshKey(k => k + 1); }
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

  const sendToggle = async (w, withBalance = false) => {
    setBusy(true);
    try {
      const res = await api.put(`/api/roznamcha/wallets/${w.id}/toggle`, null, { params: withBalance ? { with_balance: true } : {} });
      toast.success(`${w.name} ${res.data.active ? 'enabled' : 'disabled'}`);
      setDisabling(null);
      load();
    } catch (err) {
      const text = errorText(err, 'Failed to toggle wallet');
      if (boss && !withBalance && err.response?.status === 409 && text.startsWith('This wallet holds')) setDisabling({ wallet: w, note: text });
      else toast.error(text);
    } finally { setBusy(false); }
  };

  // Owner / Super Admin see the balance first when the wallet still holds cash; everyone else follows the empty-wallet rule.
  const toggleWallet = (id) => {
    const w = wallets.find(x => x.id === id);
    if (w.active && boss && !w.is_factory_cash && holdsCash(w)) setDisabling({ wallet: w });
    else sendToggle(w);
  };

  const chooseForCash = async (id) => {
    try {
      const res = await api.put(`/api/roznamcha/wallets/${id}/factory-cash`);
      toast.success(res.data.message);
      load();
    } catch (err) { toast.error(errorText(err, 'Could not set the Factory Cash Wallet')); }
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
        <div className="flex flex-wrap justify-end gap-2">
          {boss && <Button variant="outline" onClick={() => setShowAccess(true)} className="border-indigo-300 text-indigo-700 hover:bg-indigo-50" data-testid="wallet-access-btn">
            <ShieldCheck className="w-4 h-4 mr-2" />Wallet Access
          </Button>}
          <Button onClick={() => setShowForm(true)} className="bg-indigo-600 hover:bg-indigo-700" data-testid="new-wallet-btn">
            <Plus className="w-4 h-4 mr-2" />New Wallet
          </Button>
        </div>
      </div>

      <LowBanner wallets={wallets} />
      {boss && <FactoryCashPanel refreshKey={refreshKey} onChanged={load} />}
      {boss && <CommonLimitPanel value={commonLimit} onSaved={load} />}
      {!boss && !loading && <p className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-white/80 px-4 py-3 text-sm text-slate-600" data-testid="wallet-access-note">
        <Lock className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />Yahan sirf woh wallet dikhte hain jo Owner / Super Admin ne aapko diye hain. Balance sirf wahan dikhta hai jahan unhone allow kiya hai.
      </p>}

      {/* Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-5">
        {['STAFF', 'SITE', 'OFFICE'].map(type => {
          const tw = wallets.filter(w => w.wallet_type === type && w.active);
          const Icon = typeIcons[type];
          return (
            <div key={type} className={`border rounded-xl p-4 ${typeColors[type]}`} data-testid={`wallet-summary-${type}`}>
              <div className="flex items-center gap-2 mb-2"><Icon className="w-5 h-5" /><span className="font-semibold text-sm">{type} Wallets</span></div>
              <p className="text-2xl font-bold">{tw.length}</p>
              <p className="text-xs mt-1" data-testid={`wallet-summary-balance-${type}`}>{tw.some(w => !w.balance_hidden) || !tw.length
                ? `Total Balance: ${formatCurrency(tw.filter(w => !w.balance_hidden).reduce((s, w) => s + (w.current_balance || 0), 0))}${tw.some(w => w.balance_hidden) ? ' (jo dikhta hai)' : ''}`
                : 'Balance chhupa hai'}</p>
            </div>
          );
        })}
      </div>
      <DisabledCashLine wallets={wallets} />

      {/* Wallets List */}
      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-indigo-500" /></div>
      ) : wallets.length === 0 ? (
        <div className="text-center py-16 bg-white border border-slate-200 rounded-xl">
          <Wallet className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          {boss ? <>
            <p className="text-slate-500 font-medium">No wallets created yet</p>
            <p className="text-sm text-slate-400 mt-1 mb-4">Create your first wallet to start recording Roznamcha entries</p>
            <Button onClick={() => setShowForm(true)} className="bg-indigo-600 hover:bg-indigo-700" data-testid="empty-add-wallet-btn">
              <Plus className="w-4 h-4 mr-2" />Create First Wallet
            </Button>
          </> : <>
            <p className="text-slate-600 font-medium" data-testid="no-wallet-given">Aapko abhi koi wallet nahi diya gaya hai</p>
            <p className="text-sm text-slate-400 mt-1">Owner ya Super Admin se kahiye ki Wallet Access me aapke wallet tick karein.</p>
          </>}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-5">
          {wallets.filter(w => w.active).map(w => {
            const Icon = typeIcons[w.wallet_type] || Wallet;
            return (
              <div key={w.id} data-low={w.is_low ? 'true' : 'false'} className={`border rounded-xl p-5 hover:shadow-md transition-shadow ${w.is_low ? 'bg-red-50 border-red-400 ring-2 ring-red-300' : 'bg-white'} ${!w.active ? 'opacity-50' : ''} ${w.is_factory_cash && !w.is_low ? 'ring-2 ring-amber-400' : ''}`} data-testid={`wallet-card-${w.id}`}>
                <div className="flex items-center justify-between mb-3 cursor-pointer" onClick={() => w.active && navigate(`/roznamcha/ledger/${w.id}`)}>
                  <div className="flex items-center gap-2 flex-wrap">
                    <div className={`p-1.5 rounded-lg ${typeColors[w.wallet_type]?.split(' ')[0] || 'bg-slate-100'}`}><Icon className="w-4 h-4" /></div>
                    <span className="text-xs font-medium uppercase text-slate-400">{w.wallet_type}</span>
                    {w.is_factory_cash && <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-100 text-amber-800" data-testid={`factory-cash-badge-${w.id}`}>FACTORY CASH</span>}
                  </div>
                  <div className={`flex items-center gap-1 ${w.balance_hidden ? 'hidden' : ''}`}>
                    <button onClick={(e) => { e.stopPropagation(); setLimitOf(w); }} data-access-permission="finance.roznamcha.edit" className={`tap-32 justify-center p-1 ${w.low_limit !== null && w.low_limit !== undefined ? 'text-red-500' : 'text-slate-400'} hover:text-red-600`} aria-label="Low limit" title="Low balance limit" data-testid={`wallet-limit-btn-${w.id}`}>
                      <BellRing className="w-4 h-4" />
                    </button>
                    <button onClick={(e) => { e.stopPropagation(); setRenaming(w); }} data-access-permission="finance.roznamcha.edit" className="tap-32 justify-center p-1 text-slate-400 hover:text-slate-600" aria-label="Rename wallet" data-testid={`rename-wallet-${w.id}`}>
                      <Edit className="w-4 h-4" />
                    </button>
                    <button onClick={(e) => { e.stopPropagation(); toggleWallet(w.id); }} data-access-permission="finance.roznamcha.edit" className="tap-32 justify-center text-slate-400 hover:text-slate-600" aria-label="Disable" title="Disable" data-testid={`toggle-wallet-${w.id}`}>
                      {w.active ? <ToggleRight className="w-6 h-6 text-emerald-500" /> : <ToggleLeft className="w-6 h-6" />}
                    </button>
                  </div>
                </div>
                <div className="cursor-pointer" onClick={() => w.active && navigate(`/roznamcha/ledger/${w.id}`)}>
                  <h3 className="font-semibold text-slate-800 text-lg break-words">{w.name}</h3>
                  <p data-testid={`wallet-status-${w.id}`} className="text-xs text-slate-500">{w.active ? 'Active' : 'Inactive'}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{w.owner_name}</p>
                  <div className="mt-3 pt-3 border-t border-slate-100 flex justify-between items-end">
                    {w.balance_hidden ? (
                      <p className="flex items-center gap-1.5 text-sm font-semibold text-slate-400" data-testid={`wallet-balance-hidden-${w.id}`}><Lock className="h-4 w-4" />Balance chhupa hai</p>
                    ) : <>
                      <div>
                        <p className="text-xs text-slate-500">Balance</p>
                        <p className={`text-xl font-bold ${w.current_balance >= 0 && !w.is_low ? 'text-slate-900' : 'text-red-600'}`} data-testid={`wallet-balance-${w.id}`}>{formatCurrency(w.current_balance)}</p>
                      </div>
                      <p className="text-xs text-slate-400">Opening: {formatCurrency(w.opening_balance)}</p>
                    </>}
                  </div>
                  <LowNote wallet={w} />
                </div>
                {/* Quick Action Buttons */}
                {w.active && (
                  <div className="mt-3 pt-3 border-t border-slate-100 flex gap-2">
                    <Button size="sm" variant="outline" className="flex-1 h-8 text-xs border-indigo-200 text-indigo-700 hover:bg-indigo-50"
                      data-access-permission="finance.roznamcha.create" onClick={() => navigate(`/roznamcha/ledger/${w.id}?action=transfer`)} data-testid={`quick-transfer-${w.id}`}>
                      <Send className="w-3.5 h-3.5 mr-1" />Transfer
                    </Button>
                    <Button size="sm" className="flex-1 h-8 text-xs bg-red-600 hover:bg-red-700"
                      data-access-permission="finance.roznamcha.create" onClick={() => navigate(`/roznamcha/ledger/${w.id}?action=expense`)} data-testid={`quick-expense-${w.id}`}>
                      <DollarSign className="w-3.5 h-3.5 mr-1" />Spend
                    </Button>
                  </div>
                )}
                {w.active && w.wallet_type === 'OFFICE' && !w.is_factory_cash && (
                  <Button size="sm" variant="outline" className="mt-2 w-full h-8 text-xs border-amber-300 text-amber-800 hover:bg-amber-50"
                    data-access-permission="finance.roznamcha.edit" onClick={() => chooseForCash(w.id)} data-testid={`use-for-cash-${w.id}`}>
                    Use for cash payments
                  </Button>
                )}
              </div>
            );
          })}
        </div>
      )}

      {!loading && <DisabledWalletsSection wallets={wallets} busy={busy} onEnable={sendToggle} />}

      {/* Create Form Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm" data-testid="wallet-form-modal">
          <div data-fs-panel="" className="relative bg-white rounded-xl border shadow-xl w-full max-w-md mx-4 p-6">
            <FullscreenToggle className="absolute right-3 top-3" testId="wallet-form-fullscreen" />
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
                {form.wallet_type === 'STAFF' ? <SmartPartySelector partyType="staff" value={form.owner_id} testId="owner-select" placeholder="Staff khojiye..."
                  onChange={v => setForm(f => ({ ...f, owner_id: v || '' }))} onPartySelect={p => p && setForm(f => ({ ...f, name: f.name || p.name }))} /> :
                <Select value={form.owner_id} onValueChange={v => { const opt = ownerOptions().find(o => o.id === v); setForm(f => ({ ...f, owner_id: v, name: f.name || opt?.name || '' })); }}>
                  <SelectTrigger data-testid="owner-select"><SelectValue placeholder="Select..." /></SelectTrigger>
                  <SelectContent>
                    {ownerOptions().map(o => <SelectItem key={o.id} value={o.id}>{o.name}</SelectItem>)}
                  </SelectContent>
                </Select>}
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
      <RenameWalletDialog wallet={renaming} onClose={() => setRenaming(null)} onSaved={() => { setRenaming(null); load(); }} />
      <WalletLimitDialog wallet={limitOf} common={commonLimit} onClose={() => setLimitOf(null)} onSaved={() => { setLimitOf(null); load(); }} />
      <WalletAccessDialog open={showAccess} onClose={() => setShowAccess(false)} />
      <DisableWalletDialog ask={disabling} busy={busy} onClose={() => setDisabling(null)} onConfirm={() => sendToggle(disabling.wallet, true)} />
      </div>
    </div>
  );
};

export default WalletSetupPage;
