import React from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../ui/button';
import { eventEffect, eventName, rupee } from './receiptMath';

const EFFECT_TONE = { Income: 'bg-emerald-100 text-emerald-800', 'Income reversed': 'bg-rose-100 text-rose-800', 'No profit change': 'bg-slate-100 text-slate-700', 'Receipt undone': 'bg-rose-100 text-rose-800' };

// Every dated event on the receipt (retention / refund received, closed, reversed), newest last.
export const ReceiptEvents = ({ events, canReverse, onReverse }) => {
  const reversed = new Set(events.map(e => e.reverses_event_id).filter(Boolean));
  if (!events.length) return <p className="text-sm text-slate-500" data-testid="receipt-events-empty">No retention / refund recorded yet.</p>;
  return (
    <ul className="divide-y rounded-2xl border bg-white" data-testid="receipt-events">
      {events.map(e => {
        const effect = eventEffect(e);
        const minus = e.kind.endsWith('reversal');
        return (
          <li key={e.id} className={`p-4 flex flex-wrap justify-between gap-3 text-sm ${minus ? 'bg-rose-50/40' : ''}`} data-testid={`receipt-event-${e.id}`}>
            <div className="min-w-0 space-y-1">
              <p className="font-semibold text-slate-900 break-words" data-testid={`receipt-event-name-${e.id}`}>{e.date} · {eventName(e)}
                {reversed.has(e.id) && <span className="ml-2 text-[11px] font-bold rounded-full px-2 py-0.5 bg-slate-200 text-slate-600" data-testid={`receipt-event-reversed-${e.id}`}>Reversed</span>}</p>
              <p className="text-xs text-slate-500 break-words">{e.reason} · Ref {e.reference}</p>
              <Link className="text-teal-700 underline text-xs" data-testid={`receipt-event-source-${e.id}`} to={`/receipts/${e.mirror_receipt_id}`}>Cash / accounting entry</Link>
            </div>
            <div className="text-right space-y-1">
              <p className={`font-bold tabular-nums ${minus ? 'text-rose-700' : ''}`} data-testid={`receipt-event-amount-${e.id}`}>{rupee(e.kind === 'receipt_reversal' ? e.cash_amount : e.amount)}</p>
              <span className={`inline-block text-[11px] font-bold rounded-full px-2 py-0.5 ${EFFECT_TONE[effect]}`} data-testid={`receipt-event-effect-${e.id}`}>{effect}</span>
              {canReverse && ['collection', 'writeoff'].includes(e.kind) && !reversed.has(e.id) && (
                <div><Button size="sm" variant="ghost" data-testid={`receipt-reverse-event-${e.id}`} onClick={() => onReverse(e)}>Reverse</Button></div>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
};
