import React from 'react';
import { HandCoins } from 'lucide-react';
import { Button } from '../ui/button';
import { num, pendingOf, rupee, settled } from './receiptMath';

const Stat = ({ id, label, value, tone }) => (
  <div className="min-w-0"><p className="text-xs text-slate-500">{label}</p><p className={`font-bold tabular-nums break-words ${tone}`} data-testid={`retention-${id}`}>{rupee(value)}</p></div>
);

// Retention held by govt: comes back in one or many parts; each part is income on the day it comes.
export const RetentionTracker = ({ receipt, position, canAct, onAction }) => {
  const total = num(receipt.retention_deduction);
  if (!total) return null;
  const received = settled(position.events, 'retention', ['collection', 'collection_reversal']);
  const closed = settled(position.events, 'retention', ['writeoff', 'writeoff_reversal']);
  const pending = pendingOf(position).retention;
  const done = Math.min(100, Math.round(((received + closed) / total) * 100));
  return (
    <section className="rounded-2xl border border-amber-200 bg-amber-50/50 p-5 space-y-4" data-testid="retention-tracker">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-base md:text-lg font-bold text-slate-900">{receipt.retention_kind === 'security' ? 'Security Deposit' : 'Retention'}</h2>
        <span className={`text-xs font-bold rounded-full px-2.5 py-1 ${pending > 0 ? 'bg-amber-200 text-amber-900' : 'bg-emerald-100 text-emerald-800'}`} data-testid="retention-status">
          {pending > 0 ? `${rupee(pending)} still with govt` : 'Fully settled'}
        </span>
        {canAct && pending > 0 && (
          <Button className="ml-auto bg-emerald-700 hover:bg-emerald-800 text-white" onClick={() => onAction({ mode: 'retention' })} data-testid="retention-received-btn">
            <HandCoins size={16} className="mr-1.5" />Retention mil gaya
          </Button>
        )}
      </div>
      <div className="h-2.5 rounded-full bg-amber-100 overflow-hidden" role="progressbar" aria-valuenow={done} aria-valuemin={0} aria-valuemax={100} data-testid="retention-progress">
        <div className="h-full bg-emerald-600 transition-[width] duration-500" style={{ width: `${done}%` }} />
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Stat id="total" label="Held on receipt date" value={total} tone="text-slate-900" />
        <Stat id="received" label="Received = income" value={received} tone="text-emerald-700" />
        <Stat id="closed" label="Closed, will not come" value={closed} tone="text-slate-600" />
        <Stat id="pending" label="Pending" value={pending} tone="text-amber-800" />
      </div>
    </section>
  );
};
