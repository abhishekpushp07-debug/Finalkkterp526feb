import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BookOpen, ChevronDown, ChevronRight, Lock, Power } from 'lucide-react';
import { Button } from '../ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { formatLedgerMoney as money } from '../ledger/ledgerFormat';

const paise = w => Math.round((w.current_balance || 0) * 100);
export const holdsCash = w => !w.balance_hidden && paise(w) !== 0;

// Cash lying in disabled wallets is shown on its own line, never inside a total.
export const DisabledCashLine = ({ wallets }) => {
  const cash = wallets.filter(w => !w.active && !w.balance_hidden).reduce((sum, w) => sum + paise(w), 0) / 100;
  if (!cash) return null;
  return (
    <p className="mt-2 flex items-center gap-2 rounded-lg border border-dashed border-slate-300 bg-white/70 px-3 py-2 text-sm text-slate-600" data-testid="disabled-wallets-line">
      <Power className="h-4 w-4 shrink-0 text-slate-400" />Disabled wallets: <span className="font-bold tabular-nums text-slate-800" data-testid="disabled-wallets-line-amount">{money(cash)}</span> (not in total)
    </p>
  );
};

export const DisableWalletDialog = ({ ask, busy, onClose, onConfirm }) => (
  <Dialog open={!!ask} onOpenChange={open => !open && onClose()}>
    <DialogContent className="max-w-md" data-testid="disable-wallet-dialog">
      <DialogHeader><DialogTitle>Disable {ask?.wallet.name}?</DialogTitle></DialogHeader>
      <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900" data-testid="disable-wallet-balance">
        {ask?.note || <>This wallet holds <span className="font-bold tabular-nums">{money(ask?.wallet.current_balance)}</span>.</>}
      </p>
      <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">
        <li>This money will not count in total cash. It is shown apart as "Disabled wallets (not in total)".</li>
        <li>No new entry can be made from or into this wallet until you Enable it.</li>
        <li>Its ledger and old entries stay exactly as they are.</li>
      </ul>
      <DialogFooter>
        <Button variant="outline" onClick={onClose} data-testid="disable-wallet-cancel">Cancel</Button>
        <Button onClick={onConfirm} disabled={busy} data-access-permission="finance.roznamcha.edit" className="bg-red-600 hover:bg-red-700" data-testid="disable-wallet-confirm">Disable</Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
);

export const DisabledWalletsSection = ({ wallets, busy, onEnable }) => {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const off = wallets.filter(w => !w.active);
  if (!off.length) return null;
  return (
    <section className="mt-6 overflow-hidden rounded-xl border border-slate-200 bg-white/80" data-testid="disabled-wallets-section">
      <button type="button" onClick={() => setOpen(o => !o)} aria-expanded={open}
        className="flex w-full items-center gap-2 px-4 py-3 text-left transition-colors hover:bg-slate-50" data-testid="disabled-wallets-toggle">
        {open ? <ChevronDown className="h-4 w-4 text-slate-400" /> : <ChevronRight className="h-4 w-4 text-slate-400" />}
        <span className="font-semibold text-slate-700" data-testid="disabled-wallets-count">Disabled wallets ({off.length})</span>
        <span className="ml-auto text-xs text-slate-500">Not in total · no new entries</span>
      </button>
      {open && <ul className="divide-y divide-slate-100 border-t border-slate-100" data-testid="disabled-wallets-list">
        {off.map(w => (
          <li key={w.id} className="flex flex-wrap items-center gap-3 px-4 py-3" data-testid={`disabled-wallet-${w.id}`}>
            <div className="min-w-0 flex-1">
              <p className="break-words font-medium text-slate-800">{w.name}</p>
              <p className="text-xs text-slate-500">{w.wallet_type}{w.owner_name ? ` · ${w.owner_name}` : ''}</p>
            </div>
            {w.balance_hidden
              ? <p className="flex items-center gap-1 text-xs font-semibold text-slate-400" data-testid={`disabled-wallet-balance-hidden-${w.id}`}><Lock className="h-3.5 w-3.5" />Balance chhupa hai</p>
              : <p className="text-sm font-bold tabular-nums text-slate-800" data-testid={`disabled-wallet-balance-${w.id}`}>{money(w.current_balance)}</p>}
            <Button size="sm" variant="outline" className="h-8 text-xs" onClick={() => navigate(`/roznamcha/ledger/${w.id}`)} data-testid={`disabled-wallet-ledger-${w.id}`}>
              <BookOpen className="mr-1 h-3.5 w-3.5" />Ledger
            </Button>
            <Button size="sm" className="h-8 bg-emerald-600 text-xs hover:bg-emerald-700" disabled={busy} onClick={() => onEnable(w)}
              data-access-permission="finance.roznamcha.edit" data-testid={`enable-wallet-${w.id}`}>Enable</Button>
          </li>
        ))}
      </ul>}
    </section>
  );
};
