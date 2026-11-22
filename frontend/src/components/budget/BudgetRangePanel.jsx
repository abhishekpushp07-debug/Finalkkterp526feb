import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { ExportButtons, exportSummaryDetail } from '../reports/rangeExportKit';
import { BudgetPeriod, money, monthRange, SumTile } from './budgetKit';

const COLS = [
  ['budget_amount', 'Budget'], ['auto_spent', 'Auto kharcha'], ['special_expense', 'Special Expense (alag)'],
  ['total_with_special', 'Kul kharcha'], ['budget_left', 'Budget bacha'],
];

const exportRange = (format, data) => {
  const head = ['#', 'Budget head', 'Type', ...COLS.map(c => c[1])];
  const rows = [...data.rows.map(r => [r.serial, r.category_name, r.manual_head ? 'Special (haath se)' : r.category_type, ...COLS.map(c => r[c[0]])]),
    ['', 'TOTAL', '', data.totals.total_budget, data.totals.total_auto_spent, data.totals.total_special_expense, data.totals.total_with_special, data.totals.total_budget_left]];
  return exportSummaryDetail(format, {
    filename: `budget_${data.date_from}_to_${data.date_to}`, title: 'Budget vs kharcha (date range)', period: `${data.date_from} to ${data.date_to}`, note: `Period: ${data.date_from} to ${data.date_to} · ${data.note}`,
    summary: { totals: [['Total budget', data.totals.total_budget], ['Auto kharcha', data.totals.total_auto_spent], ['Special Expense (alag column)', data.totals.total_special_expense], ['Budget bacha', data.totals.total_budget_left]],
      head: ['Kya', 'Amount'], rows: [['Months counted', data.months_counted], ['Heads', data.rows.length]] },
    detail: { head, rows, bold: new Set([rows.length - 1]) },
  });
};

// Budget against spend between any two dates; Special Expense sits in its own column.
export const BudgetRangePanel = () => {
  const [[from, to], setRange] = useState(monthRange);
  const [state, setState] = useState({ data: null, loading: false });
  useEffect(() => {
    if (from > to) return undefined;
    let live = true;
    setState(s => ({ ...s, loading: true }));
    axios.get('/api/budget/range', { params: { date_from: from, date_to: to } })
      .then(res => live && setState({ data: res.data, loading: false }))
      .catch(err => { if (live) { setState({ data: null, loading: false }); toast.error(err.response?.data?.detail || 'Budget range load nahi hua'); } });
    return () => { live = false; };
  }, [from, to]);
  const { data, loading } = state;
  const t = data?.totals;
  return (
    <div className="space-y-5" data-testid="budget-range-panel">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="budget-range-period" />
        <ExportButtons testId="budget-range-export" disabled={!data?.rows?.length} onExport={format => exportRange(format, data)} />
      </div>
      {t && (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <SumTile label="Total budget" value={money(t.total_budget)} tone="teal" sub={`${data.months_counted} mahine ka budget`} testId="budget-range-total-budget" />
          <SumTile label="Auto kharcha" value={money(t.total_auto_spent)} testId="budget-range-total-auto" />
          <SumTile label="Special Expense (alag)" value={money(t.total_special_expense)} tone="amber" testId="budget-range-total-special" />
          <SumTile label="Budget bacha" value={money(t.total_budget_left)} tone={t.total_budget_left < 0 ? 'red' : 'green'} testId="budget-range-total-left" />
        </div>
      )}
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {loading ? <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : data && (
          <table className="w-full min-w-[900px] text-sm" data-testid="budget-range-table">
            <thead className="sticky top-0 bg-slate-50 text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3 text-left">#</th><th className="px-4 py-3 text-left">Budget head</th>
                {COLS.map(([key, title]) => <th key={key} className={`px-4 py-3 text-right ${key === 'special_expense' ? 'bg-amber-50 text-amber-800' : ''}`}>{title}</th>)}
              </tr>
            </thead>
            <tbody>
              {data.rows.map(r => (
                <tr key={r.category_id} className="border-b border-slate-100" data-testid={`budget-range-row-${r.category_id}`}>
                  <td className="px-4 py-3 text-slate-400">{r.serial}</td>
                  <td className="px-4 py-3"><p className="font-semibold text-slate-900">{r.category_name}</p><p className="text-xs text-slate-500">{r.manual_head ? 'Special Expense head' : r.category_type}</p></td>
                  {COLS.map(([key]) => (
                    <td key={key} className={`px-4 py-3 text-right font-bold tabular-nums ${key === 'special_expense' ? 'bg-amber-50/70 text-amber-800' : key === 'budget_left' && r.budget_left < 0 ? 'text-red-700' : 'text-slate-800'}`}>
                      {key === 'special_expense' && !r.manual_head && !r.special_expense ? '—' : money(r[key])}
                    </td>
                  ))}
                </tr>
              ))}
              <tr className="bg-slate-950 font-black text-white" data-testid="budget-range-total-row">
                <td className="px-4 py-3" colSpan={2}>TOTAL</td>
                <td className="px-4 py-3 text-right tabular-nums">{money(t.total_budget)}</td>
                <td className="px-4 py-3 text-right tabular-nums">{money(t.total_auto_spent)}</td>
                <td className="px-4 py-3 text-right tabular-nums text-amber-300">{money(t.total_special_expense)}</td>
                <td className="px-4 py-3 text-right tabular-nums">{money(t.total_with_special)}</td>
                <td className={`px-4 py-3 text-right tabular-nums ${t.total_budget_left < 0 ? 'text-red-300' : 'text-emerald-300'}`}>{money(t.total_budget_left)}</td>
              </tr>
            </tbody>
          </table>
        )}
      </div>
      {data?.note && <p className="text-sm text-slate-500" data-testid="budget-range-note">{data.note}</p>}
    </div>
  );
};
