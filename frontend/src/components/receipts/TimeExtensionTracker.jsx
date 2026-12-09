import React from 'react';
import { Ban, HandCoins } from 'lucide-react';
import { Button } from '../ui/button';
import { heldOf, pendingOf, rupee, settled } from './receiptMath';

// Owner 9 Dec: a Time Extension held back by the department — comes back (income that day) or never (zabt: no profit change).
export const TimeExtensionTracker = ({ receipt, position, canAct, onAction }) => {
  const total = heldOf(receipt);
  if (!total) return null;
  const back = settled(position.events, 'time_extension', ['collection', 'collection_reversal']);
  const lost = settled(position.events, 'time_extension', ['writeoff', 'writeoff_reversal']);
  const pending = pendingOf(position).time_extension;
  const stat = (id, label, value, tone) => (
    <div className="min-w-0"><p className="text-xs text-slate-500">{label}</p><p className={`font-bold tabular-nums break-words ${tone}`} data-testid={`te-held-${id}`}>{rupee(value)}</p></div>
  );
  return (
    <section className="rounded-2xl border border-orange-200 bg-orange-50/50 p-5 space-y-4" data-testid="te-held-tracker">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-base md:text-lg font-bold text-slate-900">Time Extension rok</h2>
        <span className="text-xs text-slate-600" data-testid="te-held-due">Wapsi: {receipt.time_extension_due_date || 'pata nahi'}</span>
        {canAct && pending > 0 && <div className="ml-auto flex flex-wrap gap-2">
          <Button className="bg-emerald-700 hover:bg-emerald-800 text-white" onClick={() => onAction({ mode: 'retention', component: 'time_extension' })} data-testid="te-held-back-btn"><HandCoins size={16} className="mr-1.5" />Rok wapas mila</Button>
          <Button variant="outline" onClick={() => onAction({ mode: 'writeoff', component: 'time_extension' })} data-testid="te-held-lost-btn"><Ban size={15} className="mr-1.5" />Wapas nahi aayega (zabt)</Button>
        </div>}
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {stat('total', 'Rok liya (receipt date)', total, 'text-slate-900')}
        {stat('back', 'Wapas mila = income', back, 'text-emerald-700')}
        {stat('lost', 'Zabt (munafa nahi badla)', lost, 'text-slate-600')}
        {stat('pending', 'Rok baaki', pending, 'text-orange-800')}
      </div>
    </section>
  );
};
