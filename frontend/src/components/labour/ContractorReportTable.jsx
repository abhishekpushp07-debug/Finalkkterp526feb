import React from 'react';
import { formatCurrency, formatDate } from '../../services/api';
import { money } from '../../utils/screenExcel';

const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 });
const servicesText = list => (list || []).map(b => `${b.service} ${qty(b.headcount)}`).join(', ') || '—';
const workDoneText = list => (list || []).map(w => `${w.service} ${qty(w.quantity)} ${w.unit || ''}`.trim()).join(', ') || '—';
const HEAD = ['Contractor', 'Site', 'Din', 'Haazri (log-din)', 'Service-wise haazri', 'Kaam hua', 'Kul rakam', 'Bill bana', 'Bill baaki'];
const RIGHT = new Set([2, 3, 6, 7, 8]);

export const reportSheet = data => [
  [`Contractor Haazri Report · ${data?.month || ''}`],
  HEAD.concat(['Man-din', 'Overtime', 'Entries', 'Bill baaki entries']),
  ...(data?.rows || []).map(r => [r.party_name, r.site_name, r.days, r.headcount, servicesText(r.by_service), workDoneText(r.work),
    money(r.amount), money(r.billed), money(r.unbilled), r.man_days, r.overtime, r.entries, r.unbilled_entries]),
  ['Kul', '', '', data?.totals?.headcount || 0, '', '', money(data?.totals?.amount), money(data?.totals?.billed), money(data?.totals?.unbilled),
    data?.totals?.man_days || 0, data?.totals?.overtime || 0, data?.totals?.entries || 0, data?.totals?.unbilled_entries || 0],
];

const PART_HEAD = ['Hissa', 'Tareeka', 'Entries', 'Haazri (log-din)', 'Kaam hua', 'Entries ki rakam', 'Fixed rakam', 'Bill bana', 'Baaki'];
const fixedMoney = p => p.method === 'fixed' && p.fixed_amount != null;     // only for the Owner / Super Admin / bill makers
const partCells = p => [p.fixed_amount, p.billed, fixedMoney(p) ? p.balance : p.unbilled].map((v, i) => (p.method === 'fixed' ? (fixedMoney(p) ? v : null) : i === 0 ? null : v));

export const partsSheet = data => [
  [`Contractor report hissa-wise · ${data?.month || ''}`],
  ['Contractor', 'Site', ...PART_HEAD, 'Is mahine kist', 'Tulna: haazri ke hisaab se', 'Tulna: kaam ke hisaab se'],
  ...(data?.rows || []).flatMap(r => (r.parts || []).map(p => [r.party_name, r.site_name, `${p.name}${p.status === 'closed' ? ' (band)' : ''}`, p.method_label, p.entries, p.headcount,
    workDoneText(p.work), money(p.amount), ...partCells(p).map(v => (v == null ? '' : money(v))),
    fixedMoney(p) ? money(p.month_kist) : '', fixedMoney(p) ? money(p.compare_attendance) : '', fixedMoney(p) ? money(p.compare_work) : ''])),
];

// The deal's parts under a contractor × site line: the month's record of each part; a Fixed part also shows its whole-deal money.
const PartLines = ({ r }) => (
  <tr className="border-b border-slate-100 bg-slate-50/60" data-testid={`lr-report-parts-${r.party_id}-${r.site_id}`}>
    <td colSpan={9} className="px-4 pb-3 pt-1">
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="w-full min-w-[900px] text-xs">
          <thead className="bg-slate-50 text-left font-bold uppercase tracking-wider text-slate-500">
            <tr>{PART_HEAD.map((h, i) => <th key={h} className={`px-3 py-2 ${[2, 3, 5, 6, 7, 8].includes(i) ? 'text-right' : ''}`}>{h}</th>)}</tr>
          </thead>
          <tbody>
            {r.parts.map(p => (
              <tr key={p.part_id || 'none'} className="border-t border-slate-100 align-top" data-testid={`lr-report-part-${r.party_id}-${r.site_id}-${p.part_id || 'none'}`}>
                <td className="px-3 py-2 font-bold text-slate-900">{p.name}{p.status === 'closed' && <span className="ml-1 rounded-full bg-slate-200 px-1.5 py-0.5 text-[10px] text-slate-600">Band</span>}
                  {fixedMoney(p) && <p className="text-[11px] font-normal text-slate-500">Tulna (sirf jaankari): haazri ke hisaab se {formatCurrency(p.compare_attendance)} · kaam ke hisaab se {formatCurrency(p.compare_work)} · Fixed {formatCurrency(p.fixed_amount)}{p.month_kist ? ` · is mahine kist ${formatCurrency(p.month_kist)}` : ''}</p>}</td>
                <td className="whitespace-nowrap px-3 py-2 text-slate-700">{p.method_label}</td>
                <td className="px-3 py-2 text-right tabular-nums">{p.entries}</td>
                <td className="px-3 py-2 text-right tabular-nums">{qty(p.headcount)}</td>
                <td className="px-3 py-2 text-slate-700">{workDoneText(p.work)}</td>
                <td className="whitespace-nowrap px-3 py-2 text-right font-bold tabular-nums">{formatCurrency(p.amount)}</td>
                {partCells(p).map((v, i) => <td key={i} className="whitespace-nowrap px-3 py-2 text-right tabular-nums">{v == null ? '—' : formatCurrency(v)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </td>
  </tr>
);

const ReportRow = ({ r }) => (
  <tr className="border-b border-slate-100 align-top last:border-0" data-testid={`lr-report-row-${r.party_id}-${r.site_id}`}>
    <td className="px-4 py-3 font-bold text-slate-900">{r.party_name}<p className="text-[11px] font-medium text-slate-500">Aakhri entry {formatDate(r.last_date)}</p></td>
    <td className="px-4 py-3 text-slate-700">{r.site_name}</td>
    <td className="px-4 py-3 text-right font-bold tabular-nums" data-testid={`lr-report-days-${r.party_id}-${r.site_id}`}>{r.days}</td>
    <td className="px-4 py-3 text-right tabular-nums" data-testid={`lr-report-heads-${r.party_id}-${r.site_id}`}>
      <span className="font-bold text-slate-900">{qty(r.headcount)}</span>
      <p className="text-[11px] text-slate-500">{qty(r.man_days)} man-din{r.overtime ? ` · ${qty(r.overtime)} OT` : ''} · ausat {qty(r.avg_headcount)}/din</p>
    </td>
    <td className="px-4 py-3 text-slate-700">{servicesText(r.by_service)}</td>
    <td className="px-4 py-3 text-slate-700" data-testid={`lr-report-work-${r.party_id}-${r.site_id}`}>{workDoneText(r.work)}</td>
    <td className="whitespace-nowrap px-4 py-3 text-right font-bold tabular-nums">{formatCurrency(r.amount)}</td>
    <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-emerald-700" data-testid={`lr-report-billed-${r.party_id}-${r.site_id}`}>{formatCurrency(r.billed)}</td>
    <td className={`whitespace-nowrap px-4 py-3 text-right font-black tabular-nums ${r.unbilled > 0 ? 'text-rose-700' : 'text-slate-400'}`} data-testid={`lr-report-unbilled-${r.party_id}-${r.site_id}`}>
      {formatCurrency(r.unbilled)}{r.unbilled_entries ? <p className="text-[11px] font-medium text-slate-500">{r.unbilled_entries} entry</p> : null}
    </td>
  </tr>
);

export const ContractorReportTable = ({ data }) => {
  const rows = data?.rows || [];
  const t = data?.totals || {};
  return (
    <table className="w-full min-w-[1150px] text-sm" data-testid="lr-report-table">
      <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
        <tr>{HEAD.map((h, i) => <th key={h} className={`px-4 py-3 ${RIGHT.has(i) ? 'text-right' : ''}`}>{h}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map(r => <React.Fragment key={`${r.party_id}-${r.site_id}`}><ReportRow r={r} />{r.parts?.length > 0 && <PartLines r={r} />}</React.Fragment>)}
        {!rows.length && <tr><td colSpan={9} className="px-4 py-12 text-center text-slate-500" data-testid="lr-report-empty">Is mahine koi register entry nahi.</td></tr>}
      </tbody>
      {rows.length > 0 && (
        <tfoot className="border-t-2 border-slate-300 bg-amber-50/60 font-black text-slate-900" data-testid="lr-report-total-row">
          <tr>
            <td className="px-4 py-3" colSpan={3}>Kul · {t.contractors} contractor · {t.sites} site</td>
            <td className="px-4 py-3 text-right tabular-nums">{qty(t.headcount)}</td>
            <td className="px-4 py-3" colSpan={2}>{qty(t.man_days)} man-din{t.overtime ? ` · ${qty(t.overtime)} OT` : ''}</td>
            <td className="px-4 py-3 text-right tabular-nums">{formatCurrency(t.amount)}</td>
            <td className="px-4 py-3 text-right tabular-nums text-emerald-700">{formatCurrency(t.billed)}</td>
            <td className={`px-4 py-3 text-right tabular-nums ${t.unbilled > 0 ? 'text-rose-700' : 'text-slate-400'}`}>{formatCurrency(t.unbilled)}</td>
          </tr>
        </tfoot>
      )}
    </table>
  );
};
