import React from 'react';
import { ArrowRight, Landmark, Scissors, Hourglass } from 'lucide-react';
import { LABEL, PARTS, classes, num, otherParts, rupee, split } from './receiptMath';

const TONES = { slate: 'text-slate-900', rose: 'text-rose-700', emerald: 'text-emerald-700', amber: 'text-amber-700' };
const Figure = ({ id, label, value, tone = 'slate', hint }) => (
  <div className="min-w-0" data-testid={`breakdown-${id}`}>
    <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
    <p className={`text-xl md:text-2xl font-extrabold tabular-nums break-words ${TONES[tone]}`} data-testid={`breakdown-${id}-value`}>{rupee(value)}</p>
    {hint && <p className="text-xs text-slate-500">{hint}</p>}
  </div>
);

const Note = ({ id, icon: Icon, tone, title, body, value }) => (
  <div className={`rounded-xl border p-4 min-w-0 ${tone}`} data-testid={`breakdown-${id}-note`}>
    <p className="flex items-center gap-2 text-sm font-bold"><Icon size={15} />{title}<span className="ml-auto tabular-nums">{rupee(value)}</span></p>
    <p className="text-xs mt-1 opacity-80">{body}</p>
  </div>
);

// Shows what the government paid (cheque) and what it cut (cross), and how each part hits profit.
export const ReceiptBreakdown = ({ source }) => {
  const s = split(source);
  const named = otherParts(source);
  const cuts = PARTS.filter(k => num(source[`${k}_deduction`])).map(k => `${LABEL[k]} ${rupee(source[`${k}_deduction`])}${k === 'other' && named ? ` (${named})` : ''}`).join(' · ');
  return (
    <section className="rounded-2xl border border-emerald-200 bg-white/90 p-5 space-y-5" data-testid="receipt-breakdown">
      <div className="grid grid-cols-1 sm:grid-cols-[1fr_auto_1fr_auto_1fr] items-center gap-3">
        <Figure id="gross" label="Govt bill (gross)" value={s.gross} hint={num(source.expected_amount) > s.gross ? `Full bill ${rupee(source.expected_amount)} · ${rupee(num(source.expected_amount) - s.gross)} still to come` : ''} />
        <ArrowRight size={18} className="hidden sm:block text-slate-300" />
        <Figure id="cut" label="Cut by govt (cross)" value={s.cut} tone="rose" hint={[cuts, s.retention ? `Retention ${rupee(s.retention)}` : '', s.held ? `inme Time Extension rok ${rupee(s.held)}` : ''].filter(Boolean).join(' · ') || 'Nothing cut'} />
        <ArrowRight size={18} className="hidden sm:block text-slate-300" />
        <Figure id="cheque" label="Cheque amount (to bank)" value={s.cheque} tone="emerald" />
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3" data-testid="breakdown-classes">{classes(source).map(([id, title, hint, value, tone]) => <div key={id} className={`rounded-xl border p-3 min-w-0 ${tone}`} data-testid={`breakdown-class-${id}`}>
        <p className="text-[11px] font-bold uppercase tracking-wider">{title}</p><p className="text-lg font-extrabold tabular-nums break-words" data-testid={`breakdown-class-${id}-value`}>{rupee(value)}</p><p className="text-xs opacity-80 break-words">{hint}</p></div>)}</div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <Note id="kharcha" icon={Scissors} tone="bg-rose-50 border-rose-100 text-rose-900" value={s.kharcha} title="Tax Credit + Non-refundable = kharcha"
          body="Counted as expense on the receipt date. If any of it comes back later, record it as a refund — it becomes income that day." />
        <Note id="retention" icon={Hourglass} tone="bg-amber-50 border-amber-100 text-amber-900" value={s.retention + s.held} title={s.held ? 'Refundable (Retention + Time Extension rok) — held by govt' : 'Refundable (Security Deposit / Retention) — held by govt'}
          body="Not income yet. When it comes (all at once or in parts), press “Retention Received” — it becomes income on that date." />
      </div>
      <p className="flex flex-wrap items-center gap-2 text-sm text-slate-600" data-testid="breakdown-effect">
        <Landmark size={15} className="text-emerald-700" />Profit effect on receipt date: income {rupee(s.income)} − kharcha {rupee(s.kharcha)} =
        <b className="text-emerald-700 tabular-nums">{rupee(s.cheque)}</b>
      </p>
    </section>
  );
};
