import React, { useEffect, useState } from 'react';
import { AlertTriangle, BellRing, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '../ui/dialog';
import { Input } from '../ui/input';
import { Button } from '../ui/button';
import { formatLedgerMoney as money } from '../ledger/ledgerFormat';
import { errorText } from './factoryCashApi';

const EDIT = 'finance.roznamcha.edit';
const parse = text => (String(text).trim() === '' ? null : Number(text));
const valid = value => value === null || (Number.isFinite(value) && value >= 0);

// Top alert: "3 wallets me balance kam".
export const LowBanner = ({ wallets }) => {
  const low = wallets.filter(w => w.is_low);
  if (!low.length) return null;
  return (
    <div role="alert" className="mt-5 flex items-start gap-3 rounded-2xl border-2 border-red-300 bg-red-50 px-4 py-3" data-testid="wallet-low-banner">
      <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
      <div className="min-w-0">
        <p className="text-base font-black text-red-800" data-testid="wallet-low-count">{low.length} wallet{low.length > 1 ? 's' : ''} me balance kam</p>
        <p className="mt-0.5 text-sm text-red-700">{low.map(w => `${w.name} (${money(w.current_balance)})`).join(' · ')}</p>
      </div>
    </div>
  );
};

// Owner ki common limit: sab staff wallets par lagti hai. Khaali = koi common alert nahi.
export const CommonLimitPanel = ({ value, onSaved }) => {
  const [text, setText] = useState('');
  const [saving, setSaving] = useState(false);
  useEffect(() => { setText(value === null || value === undefined ? '' : String(value)); }, [value]);
  const save = async e => {
    e.preventDefault();
    const limit = parse(text);
    if (!valid(limit)) { toast.error('Limit sahi likhiye (0 ya usse zyada), ya khaali chhodiye'); return; }
    setSaving(true);
    try { toast.success((await axios.put('/api/roznamcha/low-limit', { limit })).data.message); onSaved(); }
    catch (err) { toast.error(errorText(err, 'Limit save nahi hui')); }
    finally { setSaving(false); }
  };
  return (
    <form onSubmit={save} data-access-permission={EDIT} className="mt-5 flex flex-wrap items-end gap-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="wallet-common-limit-form">
      <div className="flex min-w-[220px] flex-1 items-start gap-3">
        <div className="rounded-xl bg-red-50 p-2"><BellRing className="h-5 w-5 text-red-600" /></div>
        <div><p className="text-sm font-black text-slate-900">Wallet Low Alert · common limit</p>
          <p className="text-xs text-slate-500">Sab staff wallets par lagti hai. Kisi wallet ki alag limit us wallet ke card par likhiye. Khaali = koi alert nahi.</p></div>
      </div>
      <label className="text-xs font-semibold text-slate-600">Limit (₹)
        <Input type="number" min="0" step="0.01" inputMode="decimal" value={text} onChange={e => setText(e.target.value)} placeholder="Jaise 5000" className="mt-1 h-10 w-40 bg-white font-bold tabular-nums" data-testid="wallet-common-limit-input" />
      </label>
      <Button type="submit" disabled={saving} className="h-10 bg-slate-900 text-white hover:bg-slate-800" data-testid="wallet-common-limit-save">{saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Limit save karo'}</Button>
    </form>
  );
};

// Laal note on a wallet card + where its limit comes from.
export const LowNote = ({ wallet }) => {
  const limit = wallet.low_limit_effective;
  if (limit === null || limit === undefined) return null;
  if (wallet.is_low) return (
    <p className="mt-2 flex items-start gap-1.5 rounded-lg bg-red-100 px-2.5 py-1.5 text-xs font-bold text-red-800" data-testid={`wallet-low-note-${wallet.id}`}>
      <AlertTriangle className="mt-px h-3.5 w-3.5 shrink-0" />Balance kam hai: {money(wallet.current_balance)} bacha, limit {money(limit)}
    </p>
  );
  return <p className="mt-2 text-[11px] text-slate-400" data-testid={`wallet-limit-note-${wallet.id}`}>Low limit {money(limit)} ({wallet.low_limit_source === 'own' ? 'apni' : 'common'})</p>;
};

// Is wallet ki apni limit. Khaali = common limit chalegi.
export const WalletLimitDialog = ({ wallet, common, onClose, onSaved }) => {
  const [text, setText] = useState('');
  const [saving, setSaving] = useState(false);
  useEffect(() => { setText(wallet?.low_limit === null || wallet?.low_limit === undefined ? '' : String(wallet.low_limit)); }, [wallet]);
  if (!wallet) return null;
  const save = async e => {
    e.preventDefault();
    const limit = parse(text);
    if (!valid(limit)) { toast.error('Limit sahi likhiye (0 ya usse zyada), ya khaali chhodiye'); return; }
    setSaving(true);
    try { toast.success((await axios.put(`/api/roznamcha/wallets/${wallet.id}/low-limit`, { limit })).data.message); onSaved(); }
    catch (err) { toast.error(errorText(err, 'Limit save nahi hui')); }
    finally { setSaving(false); }
  };
  return (
    <Dialog open onOpenChange={v => { if (!v) onClose(); }}>
      <DialogContent className="max-w-sm" data-testid="wallet-limit-dialog">
        <DialogTitle>{wallet.name}: low limit</DialogTitle>
        <DialogDescription>Balance is limit se neeche jate hi card laal ho jayega.</DialogDescription>
        <form onSubmit={save} data-access-permission={EDIT} className="space-y-3">
          <Input type="number" min="0" step="0.01" inputMode="decimal" value={text} onChange={e => setText(e.target.value)} placeholder="Khaali = common limit" className="h-11 text-lg font-bold tabular-nums" data-testid="wallet-limit-input" autoFocus />
          <p className="text-xs text-slate-500" data-testid="wallet-limit-hint">
            {wallet.wallet_type === 'STAFF' && !wallet.is_factory_cash
              ? `Khaali chhodne par common limit chalegi${common === null || common === undefined ? ' (abhi common limit nahi likhi)' : `: ${money(common)}`}.`
              : 'Common limit sirf staff wallets par lagti hai; is wallet par alert chahiye to yahan limit likhiye.'}
          </p>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={onClose} data-testid="wallet-limit-cancel">Cancel</Button>
            <Button type="submit" disabled={saving} className="bg-slate-900 text-white hover:bg-slate-800" data-testid="wallet-limit-save">{saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Save'}</Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
};
