import React from 'react';
import { RotateCcw, FileCheck2 } from 'lucide-react';
import { Button } from '../ui/button';
import { LABEL, PARTS, pendingOf, rupee } from './receiptMath';

// TDS / GST / other already counted as kharcha; a refund is income when it comes, an IT adjustment changes nothing.
export const DeductionTracker = ({ position, canAct, onAction }) => {
  const pending = pendingOf(position);
  const open = PARTS.filter(k => pending[k] > 0);
  const retentionOpen = pending.retention > 0;
  if (!open.length && !retentionOpen) return null;
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3" data-testid="deduction-tracker">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-base md:text-lg font-bold text-slate-900">Open deductions</h2>
        <p className="text-xs text-slate-500 w-full">Already counted as kharcha. Close them when they come back or are adjusted.</p>
      </div>
      {open.length > 0 && <ul className="divide-y" data-testid="deduction-open-list">
        {open.map(k => <li key={k} className="flex justify-between py-2 text-sm" data-testid={`deduction-open-${k}`}><span>{LABEL[k]} deducted</span><b className="tabular-nums">{rupee(pending[k])}</b></li>)}
      </ul>}
      {canAct && <div className="flex flex-wrap gap-2">
        {open.length > 0 && <Button variant="outline" onClick={() => onAction({ mode: 'refund' })} data-testid="deduction-refund-btn"><RotateCcw size={15} className="mr-1.5" />Refund Received</Button>}
        <Button variant="outline" onClick={() => onAction({ mode: 'writeoff' })} data-testid="deduction-writeoff-btn"><FileCheck2 size={15} className="mr-1.5" />Adjusted in IT / Will not come</Button>
      </div>}
    </section>
  );
};
