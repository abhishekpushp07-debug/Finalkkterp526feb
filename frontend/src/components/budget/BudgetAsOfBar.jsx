import React from 'react';
import { CalendarClock, Eye } from 'lucide-react';
import { ExportButtons, exportSummaryDetail } from '../reports/rangeExportKit';
import { todayIso } from './budgetKit';

const dayText = d => new Date(`${d}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });

export const monthColumns = readOnly => readOnly
  ? { till: 'Us din se pehle tak', today: 'Us din', special: 'Special Exp. (us din tak)', left: 'Budget Left (us din ka)' }
  : { till: 'Till Yesterday', today: 'Today', special: 'Special Exp.', left: 'Budget Left' };

const source = r => r.manual_head ? 'Special (haath se)'
  : (r.has_override_till_yesterday || r.has_override_today) ? 'Override (haath se)'
  : r.has_auto_support ? (r.special_expense ? 'Auto + Special (haath se)' : 'Auto') : 'Enter';

const exportMonth = (format, data) => {
  const c = monthColumns(data.read_only), t = data.totals;
  const head = ['#', 'Budget head', 'Type', 'Budget', c.till, c.today, c.special, c.left, 'Kahan se'];
  const rows = [...data.rows.map(r => [r.serial, r.category_name, r.category_type, r.budget_amount, r.exp_till_yesterday_final, r.exp_today_final, r.special_expense, r.budget_left, source(r)]),
    ['', 'GRAND TOTAL', '', t.total_budget, t.total_spent_till_yesterday, t.total_spent_today, t.total_special_expense, t.total_budget_left, '']];
  const view = data.read_only ? `Budget ${dayText(data.view_date)} ke din (sirf padhne ke liye)` : `Kharcha ${data.actuals_through || '-'} tak`;
  const ignored = data.overrides_ignored?.length ? ` · Override is view me nahi laga: ${data.overrides_ignored.join(', ')}` : '';
  return exportSummaryDetail(format, {
    filename: data.read_only ? `budget_as_of_${data.view_date}` : `budget_month_${data.month.slice(0, 7)}`,
    title: 'Mahine ka budget', period: data.month.slice(0, 7),
    note: `Mahina ${data.month.slice(0, 7)} · ${view}${ignored} · ${data.reconciliation_note}`,
    summary: { totals: [['Total budget', t.total_budget], [c.till, t.total_spent_till_yesterday], [c.today, t.total_spent_today],
      ['Planning row total', t.total_spent], [`${c.special} (alag column)`, t.total_special_expense], [c.left, t.total_budget_left]],
      head: ['Kya', 'Ginti'], rows: [['Heads', data.rows.length]] },
    detail: { head, rows, bold: new Set([rows.length - 1]) },
  });
};

const ReadOnlyNote = ({ data, onLive }) => (
  <div className="flex flex-wrap items-start justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3" role="status" data-testid="budget-asof-banner">
    <div className="flex items-start gap-3 text-amber-900">
      <Eye className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="space-y-1">
        <p className="text-sm font-bold" data-testid="budget-asof-banner-text">Aap {dayText(data.view_date)} ka budget dekh rahe hain · sirf padhne ke liye, edit band hain.</p>
        <p className="text-xs">Kharcha entry ki apni tareekh se, us din tak gina gaya hai.</p>
        {data.overrides_ignored?.length > 0 && (
          <p className="text-xs font-semibold" data-testid="budget-asof-override-note">
            Is mahine me {data.overrides_ignored.length} head par haath ka override laga hai ({data.overrides_ignored.join(', ')}). Override kisi tareekh se bandha nahi, isliye yahan apne aap ka number dikh raha hai.
          </p>
        )}
      </div>
    </div>
    <button type="button" onClick={onLive} data-testid="budget-asof-back-live" className="rounded-lg border border-amber-400 bg-white px-3 py-1.5 text-xs font-bold text-amber-900 transition-colors duration-150 hover:bg-amber-100">Aaj par wapas</button>
  </div>
);

// Month tab: read the budget on any past day, and take the month view as Excel / PDF.
export const BudgetAsOfBar = ({ asOf, onAsOf, data }) => {
  const today = data?.today || todayIso();   // the server's IST day, so the picker and the figures agree
  return (
  <div className="space-y-3">
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3" data-testid="budget-asof-bar">
      <label className="flex flex-wrap items-center gap-2 text-sm font-semibold text-slate-700">
        <CalendarClock className="h-4 w-4 text-teal-700" />
        Kis tareekh par dekhna hai
        <input type="date" value={asOf || today} max={today} onChange={e => onAsOf(!e.target.value || e.target.value >= today ? '' : e.target.value)}
          data-testid="budget-asof-date" className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm" />
      </label>
      <ExportButtons testId="budget-month-export" disabled={!data?.rows?.length} onExport={format => exportMonth(format, data)} />
    </div>
    {data?.read_only && <ReadOnlyNote data={data} onLive={() => onAsOf('')} />}
  </div>
  );
};
