import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { formatCurrency, formatDate } from '../../../../services/api';
import { STATUS } from './scReportKit';

// tone only when there is something to see; a zero stays plain.
const Cell = ({ label, value, tone = 'text-slate-900', on = true, testId }) => (
  <div className="min-w-0 rounded-lg bg-slate-50 px-2.5 py-2" data-testid={testId}>
    <p className="truncate text-[10px] font-bold uppercase tracking-wide text-slate-500">{label}</p>
    <p className={`truncate text-sm font-extrabold tabular-nums ${on ? tone : 'text-slate-400'}`}>{value}</p>
  </div>
);

const Kaam = ({ t }) => (t.kaam.length || t.haazri.length) ? (
  <div className="space-y-1.5" data-testid={`sc-report-kaam-${t.id}`}>
    {t.kaam.map(k => (
      <div key={`${k.item_name}-${k.unit}`} className="text-xs">
        <div className="flex justify-between gap-2"><span className="truncate font-semibold text-slate-700"><span className="mr-1 rounded bg-sky-100 px-1 text-[10px] font-bold text-sky-800">Kaam</span>{k.item_name}</span>
          <span className="whitespace-nowrap tabular-nums text-slate-700">{k.qty} {k.unit}{k.qty !== k.qty_to_date && <span className="text-slate-400"> · ab tak {k.qty_to_date}</span>}{k.plan_pct != null && <b className={k.over ? 'text-rose-700' : 'text-slate-900'}> · {k.plan_pct}% plan</b>}</span></div>
        {k.plan_pct != null && <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-200"><div className={`h-full rounded-full ${k.over ? 'bg-rose-500' : 'bg-emerald-500'}`} style={{ width: `${Math.min(100, k.plan_pct)}%` }} /></div>}
      </div>
    ))}
    {t.haazri.map(h => (
      <div key={h.item_name} className="flex justify-between gap-2 text-xs"><span className="truncate font-semibold text-slate-700"><span className="mr-1 rounded bg-violet-100 px-1 text-[10px] font-bold text-violet-800">Haazri</span>{h.item_name}</span>
        <span className="whitespace-nowrap tabular-nums text-slate-700">{h.days} din{h.overtime ? ` + OT ${h.overtime}` : ''}</span></div>
    ))}
  </div>
) : <p className="text-xs text-slate-400">Is period me koi entry nahi.</p>;

const Bills = ({ t }) => {
  const [open, setOpen] = useState(false);
  if (!t.bills.length) return <p className="text-xs text-slate-400">Abhi tak koi bill nahi.</p>;
  return (
    <div>
      <button type="button" onClick={() => setOpen(!open)} className="flex items-center gap-1 text-xs font-bold text-emerald-800 hover:underline" data-testid={`sc-report-bills-toggle-${t.id}`}>
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}{t.bills.length} bill{t.bills.length > 1 ? 's' : ''}</button>
      {open && <div className="mt-1.5 divide-y divide-slate-100 rounded-lg border border-slate-100" data-testid={`sc-report-bills-${t.id}`}>
        {t.bills.map(b => (
          <div key={b.id} className={`flex flex-wrap items-center justify-between gap-2 px-2.5 py-1.5 text-xs ${b.in_period ? '' : 'opacity-60'}`}>
            <span><Link to={`/bills/${b.id}`} className="font-bold text-emerald-800 hover:underline" data-testid={`sc-report-bill-${t.id}-${b.id}`}>{b.bill_no}</Link>
              <span className="ml-1.5 text-slate-500">{formatDate(b.bill_date)}{!b.in_period && ' · period se pehle'}{b.shared && ' · kai subcontracts (hissa)'}{b.checked_status !== 'checked' && ' · Checking baaki'}</span></span>
            <span className="tabular-nums text-slate-700">{formatCurrency(b.bill_net)}{b.retention_held > 0 && <span className="ml-1.5 text-amber-700">· roka {formatCurrency(b.retention_held)}</span>}</span>
          </div>
        ))}
      </div>}
    </div>
  );
};

// One theka in the report: kimat, kaam / haazri (period), money (period + as of To), bina-bill entries and its bills.
export const ThekaReportCard = ({ t }) => {
  const m = t.money;
  return (
    <div className="min-w-0 space-y-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm" data-testid={`sc-report-theka-${t.id}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate text-[11px] font-semibold text-slate-500">{t.site_name}{t.start_date && ` · ${formatDate(t.start_date)} se`}</p>
          <p className="truncate text-base font-black text-slate-900">{t.work_name}</p>
        </div>
        <div className="shrink-0 text-right">
          <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${t.status === 'active' ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'}`}>{STATUS[t.status] || t.status}</span>
          <p className="mt-1 text-sm font-black tabular-nums text-slate-900" data-testid={`sc-report-kimat-${t.id}`}>{formatCurrency(t.kimat.total)}</p>
          <p className="text-[10px] text-slate-500">Fixed {formatCurrency(t.kimat.fixed)} + plan {formatCurrency(t.kimat.by_plan)}</p>
        </div>
      </div>
      <Kaam t={t} />
      <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
        <Cell label="Bill (kaam + Fixed)" value={formatCurrency(m.billed_gross)} on={m.billed_gross !== 0} testId={`sc-report-gross-${t.id}`} />
        <Cell label="Katauti" value={formatCurrency(m.katauti)} tone="text-rose-700" on={m.katauti !== 0} testId={`sc-report-katauti-${t.id}`} />
        <Cell label="GST" value={formatCurrency(m.gst)} on={m.gst !== 0} testId={`sc-report-gst-${t.id}`} />
        <Cell label="Bill (net)" value={formatCurrency(m.bill_net)} tone="text-emerald-800" on={m.bill_net !== 0} testId={`sc-report-net-${t.id}`} />
        <Cell label="Retention roka" value={formatCurrency(m.retention_held)} tone="text-amber-700" on={m.retention_held !== 0} testId={`sc-report-held-${t.id}`} />
        <Cell label="Ab tak bill" value={formatCurrency(m.billed_gross_to_date)} on={m.billed_gross_to_date !== 0} testId={`sc-report-todate-${t.id}`} />
        <Cell label="Baaki" value={m.baaki == null ? '—' : formatCurrency(m.baaki)} tone={m.baaki < 0 ? 'text-rose-700' : 'text-slate-900'} testId={`sc-report-baaki-${t.id}`} />
        <Cell label="Bina-bill entries" value={`${formatCurrency(t.unbilled.amount)} (${t.unbilled.count})`} tone="text-amber-700" on={t.unbilled.count > 0} testId={`sc-report-unbilled-${t.id}`} />
      </div>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <Bills t={t} />
        {t.entries > 0 && <p className="text-[11px] text-slate-500" data-testid={`sc-report-entries-${t.id}`}>{t.entries} entries · Haazri {formatCurrency(t.entry_amount.haazri)} · Kaam {formatCurrency(t.entry_amount.kaam)}</p>}
      </div>
    </div>
  );
};
