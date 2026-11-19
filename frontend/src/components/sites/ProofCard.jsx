import React from 'react';
import { CheckCircle2, ShieldAlert, ShieldCheck } from 'lucide-react';
import { fmtCount, fmtNumber } from './siteFormat';

const Tick = () => <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" aria-label="equal" />;
const TH = 'px-3 py-2 text-[10px] font-extrabold uppercase tracking-wider text-slate-500';
const TD = 'px-3 py-2 text-xs tabular-nums text-slate-800';

const Headline = ({ rows }) => (
  <div className="overflow-x-auto rounded-xl border border-emerald-200/80 bg-white">
    <table className="w-full min-w-[420px]" data-testid="site-proof-headline">
      <thead><tr className="bg-emerald-50/70 text-left"><th className={TH}>Number</th><th className={`${TH} text-right`}>Before</th><th className={`${TH} text-right`}>After</th><th className={TH} /></tr></thead>
      <tbody>{rows.map(row => (
        <tr key={row.label} className="border-t border-emerald-100" data-testid="site-proof-headline-row">
          <td className={`${TD} font-semibold`}>{row.label}</td>
          <td className={`${TD} text-right font-mono`}>{fmtNumber(row.before)}</td>
          <td className={`${TD} text-right font-mono`}>{fmtNumber(row.after)}</td>
          <td className={TD}>{row.before === row.after && <Tick />}</td>
        </tr>))}</tbody>
    </table>
  </div>
);

const Entries = ({ rows }) => (
  <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
    <table className="w-full min-w-[420px]" data-testid="site-proof-entries">
      <thead><tr className="bg-slate-50 text-left"><th className={TH}>Entries of this site</th><th className={`${TH} text-right`}>Count</th><th className={`${TH} text-right`}>Amount</th><th className={TH}>Unchanged</th></tr></thead>
      <tbody>{rows.map(row => (
        <tr key={row.key} className="border-t border-slate-100">
          <td className={`${TD} font-semibold`}>{row.label}</td>
          <td className={`${TD} text-right font-mono`}>{fmtCount(row.count)}</td>
          <td className={`${TD} text-right font-mono`}>{row.amount == null ? '—' : fmtNumber(row.amount)}</td>
          <td className={TD}>{row.equal ? <Tick /> : <span className="font-bold text-rose-700">Changed</span>}</td>
        </tr>))}</tbody>
    </table>
  </div>
);

const Differences = ({ rows }) => (
  <ul className="divide-y divide-rose-100 rounded-xl border border-rose-200 bg-white" data-testid="site-proof-differences">
    {rows.map((row, i) => (
      <li key={`${row.where}-${row.label}-${i}`} className="px-3 py-2 text-xs">
        <span className="block font-bold text-rose-800">{row.where}</span>
        <span className="block text-slate-700 [overflow-wrap:anywhere]">{row.label}: <span className="font-mono">{String(row.before)}</span> → <span className="font-mono">{String(row.after)}</span></span>
      </li>))}
  </ul>
);

export const ProofCard = ({ proof, stoppedNote }) => {
  if (!proof) return null;
  const ok = Boolean(proof.equal);
  return (
    <section data-testid="site-proof-card" data-equal={ok ? 'yes' : 'no'}
      className={`space-y-3 rounded-2xl border p-4 ${ok ? 'border-emerald-200 bg-emerald-50/60' : 'border-rose-200 bg-rose-50'}`}>
      <header className="flex items-start gap-3">
        <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${ok ? 'bg-emerald-600' : 'bg-rose-600'}`}>
          {ok ? <ShieldCheck className="h-5 w-5 text-white" /> : <ShieldAlert className="h-5 w-5 text-white" />}</span>
        <div className="min-w-0">
          <p className={`text-base font-black tracking-tight ${ok ? 'text-emerald-900' : 'text-rose-900'}`} data-testid="site-proof-title">
            {ok ? 'Before = After' : 'A number moved — nothing was changed'}</p>
          <p className="text-xs text-slate-600" data-testid="site-proof-summary">
            {fmtCount(proof.numbers_checked)} numbers across {fmtCount((proof.reports || []).length)} reports and {fmtCount((proof.entries || []).length)} entry types were compared just before and just after.
            {ok ? ' Every one is equal.' : ` ${stoppedNote || ''}`}</p>
        </div>
      </header>
      {!ok && (proof.differences || []).length > 0 && <Differences rows={proof.differences} />}
      {(proof.headline || []).length > 0 && <Headline rows={proof.headline} />}
      {(proof.reports || []).length > 0 && <div className="flex flex-wrap gap-1.5" data-testid="site-proof-reports">
        {proof.reports.map(report => (
          <span key={report.label} className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${report.equal ? 'border-emerald-200 bg-white text-emerald-800' : 'border-rose-300 bg-white text-rose-800'}`}>
            {report.equal && <CheckCircle2 className="h-3 w-3" />}{report.label} · {fmtCount(report.numbers)}</span>))}
      </div>}
      {(proof.entries || []).length > 0 && <Entries rows={proof.entries} />}
    </section>
  );
};
