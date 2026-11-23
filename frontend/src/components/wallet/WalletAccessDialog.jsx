import React, { useCallback, useEffect, useState } from 'react';
import { ChevronDown, Eye, Loader2, Lock, ShieldCheck, Wallet } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Checkbox } from '../ui/checkbox';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '../ui/dialog';
import { walletApi, errorText } from './factoryCashApi';

const TYPE = { STAFF: 'Staff', SITE: 'Site', OFFICE: 'Office' };
const same = (a, b) => a.length === b.length && a.every(x => b.includes(x));

// One person: which wallets they may use, and for which of those the balance shows.
const PersonRow = ({ person, wallets, open, onToggle, onSaved }) => {
  const [use, setUse] = useState(person.wallet_ids);
  const [balance, setBalance] = useState(person.balance_wallet_ids);
  const [saving, setSaving] = useState(false);
  useEffect(() => { setUse(person.wallet_ids); setBalance(person.balance_wallet_ids); }, [person]);
  const dirty = !same(use, person.wallet_ids) || !same(balance, person.balance_wallet_ids);
  const own = id => person.own_wallet_ids.includes(id);

  const tickUse = (id, on) => {
    setUse(list => on ? [...new Set([...list, id])] : list.filter(x => x !== id));
    // their own wallet shows its balance as soon as it is given; taking a wallet away takes its balance away too
    setBalance(list => on ? (own(id) ? [...new Set([...list, id])] : list) : list.filter(x => x !== id));
  };
  const tickBalance = (id, on) => {
    setBalance(list => on ? [...new Set([...list, id])] : list.filter(x => x !== id));
    if (on) setUse(list => [...new Set([...list, id])]);
  };
  const save = async () => {
    setSaving(true);
    try {
      const res = await walletApi.put(`/api/wallet-access/${person.user_id}`, { wallet_ids: use, balance_wallet_ids: balance });
      toast.success(res.data.message);
      onSaved();
    } catch (err) { toast.error(errorText(err, 'Wallet access save nahi hua')); }
    finally { setSaving(false); }
  };

  return (
    <div className={`rounded-xl border ${open ? 'border-indigo-300 bg-indigo-50/40' : 'border-slate-200 bg-white'}`} data-testid={`wallet-access-person-${person.user_id}`}>
      <button type="button" onClick={onToggle} className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left" data-testid={`wallet-access-open-${person.user_id}`}>
        <span className="min-w-0">
          <span className="block truncate text-sm font-semibold text-slate-900">{person.name}</span>
          <span className="block text-xs text-slate-500">{person.phone}</span>
        </span>
        <span className="flex shrink-0 items-center gap-2">
          <span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${person.wallet_ids.length ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}`} data-testid={`wallet-access-count-${person.user_id}`}>
            {person.wallet_ids.length ? `${person.wallet_ids.length} wallet · ${person.balance_wallet_ids.length} balance` : 'Koi wallet nahi'}
          </span>
          <ChevronDown className={`h-4 w-4 text-slate-400 transition-transform ${open ? 'rotate-180' : ''}`} />
        </span>
      </button>
      {open && (
        <div className="border-t border-indigo-100 px-4 pb-4 pt-3">
          <div className="mb-2 flex flex-wrap gap-2">
            <Button type="button" size="sm" variant="outline" className="h-7 text-xs" onClick={() => setUse(wallets.map(w => w.id))} data-testid={`wallet-access-all-${person.user_id}`}>Sab wallet</Button>
            <Button type="button" size="sm" variant="outline" className="h-7 text-xs" onClick={() => { setUse([]); setBalance([]); }} data-testid={`wallet-access-none-${person.user_id}`}>Koi nahi</Button>
          </div>
          <div className="grid grid-cols-[1fr_auto_auto] items-center gap-x-4 gap-y-1 text-sm">
            <span className="text-[11px] font-bold uppercase tracking-wide text-slate-400">Wallet</span>
            <span className="text-[11px] font-bold uppercase tracking-wide text-slate-400">Use kare</span>
            <span className="text-[11px] font-bold uppercase tracking-wide text-slate-400">Balance dekhe</span>
            {wallets.map(w => (
              <React.Fragment key={w.id}>
                <span className={`min-w-0 py-1.5 ${w.active === false ? 'opacity-50' : ''}`}>
                  <span className="break-words font-medium text-slate-800">{w.name}</span>
                  <span className="ml-1.5 text-[11px] text-slate-400">{TYPE[w.wallet_type] || w.wallet_type}{w.active === false ? ' · band' : ''}</span>
                  {own(w.id) && <span className="ml-1.5 rounded bg-sky-100 px-1.5 py-0.5 text-[10px] font-bold text-sky-800" data-testid={`wallet-access-own-${person.user_id}-${w.id}`}>APNA</span>}
                </span>
                <span className="flex justify-center"><Checkbox checked={use.includes(w.id)} onCheckedChange={v => tickUse(w.id, Boolean(v))} aria-label={`${w.name} use`} data-testid={`wallet-access-use-${person.user_id}-${w.id}`} /></span>
                <span className="flex justify-center"><Checkbox checked={balance.includes(w.id)} onCheckedChange={v => tickBalance(w.id, Boolean(v))} aria-label={`${w.name} balance`} data-testid={`wallet-access-balance-${person.user_id}-${w.id}`} /></span>
              </React.Fragment>
            ))}
          </div>
          {!wallets.length && <p className="text-xs text-slate-500">Abhi koi staff / site wallet nahi bana.</p>}
          <div className="mt-3 flex items-center justify-between gap-3">
            <p className="text-xs text-slate-500" data-testid={`wallet-access-summary-${person.user_id}`}>{use.length} wallet use karega · {balance.length} ka balance dekhega</p>
            <Button type="button" size="sm" disabled={!dirty || saving} onClick={save} className="bg-indigo-600 hover:bg-indigo-700" data-testid={`wallet-access-save-${person.user_id}`}>
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Save'}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};

// Owner / Super Admin: who may use which wallet and whose balance they may see.
export const WalletAccessDialog = ({ open, onClose, onChanged }) => {
  const [data, setData] = useState(null);
  const [openId, setOpenId] = useState(null);
  const load = useCallback(() => walletApi.get('/api/wallet-access').then(r => setData(r.data))
    .catch(err => { toast.error(errorText(err, 'Wallet access load nahi hua')); onClose(); }), [onClose]);
  useEffect(() => { if (open) { setData(null); load(); } }, [open, load]);

  const staff = (data?.people || []).filter(p => !p.sees_all);
  const bosses = (data?.people || []).filter(p => p.sees_all);
  return (
    <Dialog open={open} onOpenChange={o => !o && onClose()}>
      <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto" data-testid="wallet-access-dialog">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2"><ShieldCheck className="h-5 w-5 text-indigo-600" />Wallet Access</DialogTitle>
          <DialogDescription>Kaun kaunsa wallet use karega, aur kiska balance dekhega. Jo tick nahi, woh us vyakti ko dikhega hi nahi.</DialogDescription>
        </DialogHeader>
        {!data ? <div className="flex justify-center py-10"><Loader2 className="h-7 w-7 animate-spin text-indigo-500" /></div> : (
          <div className="space-y-3">
            <div className="space-y-1.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600" data-testid="wallet-access-rules">
              <p className="flex items-start gap-2"><Eye className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />Sab wallet aur sab balance dekhte hain: {bosses.map(b => b.name).join(', ') || 'Owner'} (Owner / Super Admin).</p>
              <p className="flex items-start gap-2"><Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />{data.factory_wallet ? `${data.factory_wallet.name} (Factory Cash)` : 'Factory Cash Wallet'} sirf Owner / Super Admin ko dikhta hai. Baaki log cash entry kar sakte hain; balance kabhi nahi dikhega.</p>
              <p className="flex items-start gap-2"><Wallet className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-600" />Bina balance wale wallet se bhi entry hoti hai; rakam zyada ho to bas itna dikhega ki balance se zyada hai.</p>
            </div>
            {!staff.length && <p className="rounded-xl border border-dashed border-slate-300 p-4 text-center text-sm text-slate-500" data-testid="wallet-access-empty">Abhi koi aur approved vyakti nahi hai.</p>}
            {staff.map(p => <PersonRow key={p.user_id} person={p} wallets={data.wallets} open={openId === p.user_id}
              onToggle={() => setOpenId(id => id === p.user_id ? null : p.user_id)} onSaved={() => { load(); onChanged?.(); }} />)}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};
