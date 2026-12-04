import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronDown, ChevronRight, Loader2, Tags } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { useSite, siteLabel } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { BudgetPeriod, monthRange, SumTile } from '../components/budget/budgetKit';
import { ExportButtons, exportSummaryDetail } from '../components/reports/rangeExportKit';
import { ReportShell } from '../components/ReportShell.jsx';
import { PALETTE } from '../components/Theme.jsx';

const TH = 'px-4 py-3 text-left text-xs font-bold uppercase tracking-wider text-slate-500';
const STATUS = { checked: 'Checked', rejected: 'Rejected', flagged: '2nd Opinion', unchecked: 'Unchecked' };
const ENTRY_HEAD = ['Category', 'Date', 'Kahan se', 'Ref', 'Wallet', 'Naam', 'Site', 'Amount', 'Remarks', 'Checking'];
const entryRow = (category, r) => [category, r.date, r.source, r.ref || '', r.wallet, r.paid_to, r.site_name, r.amount, r.remarks, STATUS[r.checked_status] || r.checked_status];

const exportReport = (format, data, period) => {
  const cats = data.categories;
  const pay = data.payments;
  return exportSummaryDetail(format, {
    filename: `Category_Kharch_Report_${period.replace(/\s+/g, '_')}`, title: 'Category Kharch Report (Daily Kharch + Wallet Spend)', period,
    summary: { totals: [['Kharch total', data.totals.total], ['Daily Kharch', data.totals.daily_kharch], ['Wallet Spend', data.totals.wallet_spend], ['Entries', data.totals.entries],
      ...(pay.entries ? [['Payment (wallet se individual ko; total me nahi)', pay.total]] : [])],
      head: ['Category', 'Daily Kharch', 'Wallet Spend', 'Total', 'Entries'],
      rows: [...cats.map(c => [c.category, c.daily_kharch, c.wallet_spend, c.total, c.entries]), ['TOTAL', data.totals.daily_kharch, data.totals.wallet_spend, data.totals.total, data.totals.entries],
        ...(pay.entries ? [['Payment (alag; total me nahi)', '', pay.total, pay.total, pay.entries]] : [])],
      bold: new Set([cats.length]) },
    detail: { head: ENTRY_HEAD, rows: [...cats.flatMap(c => c.rows.map(r => entryRow(c.category, r))), ...pay.rows.map(r => entryRow('Payment (total me nahi)', r))] },
  });
};

const Entries = ({ rows, testId }) => (
  <div className="overflow-x-auto border-t border-slate-100">
    <table className="w-full min-w-[900px] text-sm" data-testid={testId}>
      <thead className="bg-slate-50"><tr>{['Date', 'Kahan se', 'Ref', 'Wallet', 'Naam', 'Site', 'Amount', 'Remarks', 'Checking'].map(h => <th key={h} className={`${TH} ${h === 'Amount' ? 'text-right' : ''}`}>{h}</th>)}</tr></thead>
      <tbody>
        {rows.map(r => (
          <tr key={`${r.source}-${r.source_id}`} className="border-b border-slate-100 last:border-0" data-testid={`kharch-entry-${r.source_id}`}>
            <td className="whitespace-nowrap px-4 py-2.5 tabular-nums text-slate-700">{formatDate(r.date)}</td>
            <td className="whitespace-nowrap px-4 py-2.5"><span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${r.source === 'Daily Kharch' ? 'bg-orange-100 text-orange-800' : 'bg-teal-100 text-teal-800'}`}>{r.source}</span></td>
            <td className="whitespace-nowrap px-4 py-2.5"><Link to={r.link} className="font-semibold text-teal-700 underline-offset-2 hover:underline" data-testid={`kharch-entry-link-${r.source_id}`}>{r.ref || 'Kholo'}</Link>{r.reversal && <span className="ml-1 text-[10px] font-bold text-rose-600">REVERSE</span>}</td>
            <td className="px-4 py-2.5 text-slate-700">{r.wallet || '—'}</td>
            <td className="px-4 py-2.5 font-semibold text-slate-800">{r.paid_to || '—'}</td>
            <td className="px-4 py-2.5 text-slate-700">{r.site_name || '—'}</td>
            <td className={`whitespace-nowrap px-4 py-2.5 text-right font-bold tabular-nums ${r.amount < 0 ? 'text-rose-700' : 'text-slate-900'}`}>{formatCurrency(r.amount)}</td>
            <td className="max-w-[220px] truncate px-4 py-2.5 text-slate-600" title={r.remarks}>{r.remarks || '—'}</td>
            <td className="whitespace-nowrap px-4 py-2.5 text-xs font-semibold text-slate-600">{STATUS[r.checked_status] || r.checked_status}</td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

const CategoryRow = ({ cat }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid={`kharch-cat-${cat.key}`}>
      <button type="button" onClick={() => setOpen(o => !o)} data-testid={`kharch-cat-toggle-${cat.key}`}
        className="grid w-full grid-cols-[1fr_auto] items-center gap-3 px-4 py-3.5 text-left transition-colors hover:bg-orange-50/50 sm:grid-cols-[1fr_9rem_9rem_9rem]">
        <span className="flex min-w-0 items-center gap-2">{open ? <ChevronDown className="h-5 w-5 shrink-0 text-orange-700" /> : <ChevronRight className="h-5 w-5 shrink-0 text-slate-400" />}
          <span className="min-w-0"><span className="block truncate text-base font-black text-slate-900">{cat.category}{!cat.in_master && <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold text-slate-500">purani</span>}</span>
            <span className="block text-xs text-slate-500">{cat.entries} entries<span className="sm:hidden"> · Daily {formatCurrency(cat.daily_kharch)} · Wallet {formatCurrency(cat.wallet_spend)}</span></span></span></span>
        <span className="hidden text-right tabular-nums text-slate-700 sm:block" data-testid={`kharch-cat-daily-${cat.key}`}>{formatCurrency(cat.daily_kharch)}</span>
        <span className="hidden text-right tabular-nums text-slate-700 sm:block" data-testid={`kharch-cat-wallet-${cat.key}`}>{formatCurrency(cat.wallet_spend)}</span>
        <span className="text-right text-lg font-black tabular-nums text-slate-900" data-testid={`kharch-cat-total-${cat.key}`}>{formatCurrency(cat.total)}</span>
      </button>
      {open && <>
        <div className="flex flex-wrap gap-2 border-t border-slate-100 bg-slate-50/60 px-4 py-3" data-testid={`kharch-cat-sites-${cat.key}`}>
          {cat.sites.map(s => <span key={s.site_id || 'none'} className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-700">{s.site_name}: <b className="tabular-nums text-slate-900">{formatCurrency(s.total)}</b> <span className="text-slate-400">({s.entries})</span></span>)}
        </div>
        <Entries rows={cat.rows} testId={`kharch-cat-entries-${cat.key}`} />
      </>}
    </div>
  );
};

export default function CategoryKharchReportPage() {
  const { sites } = useSite();
  const [[from, to], setRange] = useState(monthRange);
  const [pick, setPick] = useState({ sites: [], wallets: [], categories: [] });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showPay, setShowPay] = useState(false);
  const setOne = key => value => setPick(p => ({ ...p, [key]: value }));

  const load = useCallback(async () => {
    if (from > to) return;
    setLoading(true);
    const csv = (key, list) => (list.length ? { [key]: list.join(',') } : {});
    try { setData((await axios.get('/api/daily-kharch/report', { params: { date_from: from, date_to: to, ...csv('site_ids', pick.sites), ...csv('wallet_ids', pick.wallets), ...csv('category_ids', pick.categories) } })).data); }
    catch (e) { toast.error(e.response?.data?.detail || 'Category Kharch Report load nahi hui'); }
    finally { setLoading(false); }
  }, [from, to, pick]);
  useEffect(() => { load(); }, [load]);

  const totals = data?.totals || {};
  const pay = data?.payments || { rows: [], entries: 0, total: 0 };
  return (
    <ReportShell inset wide title="Category Kharch Report" subtitle="Daily Kharch aur Wallet Spend, ek hi category list me saath-saath" palette={PALETTE[2]}
      breadcrumbs={['Reports', 'Category Kharch Report']} testId="category-kharch-report" icon={Tags}
      actions={<ExportButtons testId="kharch-report-export" disabled={loading || !data || (!data.categories.length && !pay.entries)} onExport={format => exportReport(format, data, `${from} to ${to}`)} />}>
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="kharch-report-filters">
        <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="kharch-report-period" />
        <div className="grid gap-2 sm:grid-cols-3">
          <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: siteLabel(s) }))} selected={pick.sites} onChange={setOne('sites')} placeholder="Sab sites" allLabel="Sab sites" data-testid="kharch-report-sites" />
          <MultiSelectDropdown options={(data?.wallet_options || []).map(w => ({ value: w.id, label: w.name }))} selected={pick.wallets} onChange={setOne('wallets')} placeholder="Sab wallets" allLabel="Sab wallets" data-testid="kharch-report-wallets" />
          <MultiSelectDropdown options={(data?.category_options || []).map(c => ({ value: c.key, label: c.name }))} selected={pick.categories} onChange={setOne('categories')} placeholder="Sab categories" allLabel="Sab categories" data-testid="kharch-report-categories" />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <SumTile label="Kharch total" value={formatCurrency(totals.total || 0)} tone="amber" sub={`${from} se ${to}`} testId="kharch-report-total" />
        <SumTile label="Daily Kharch" value={formatCurrency(totals.daily_kharch || 0)} testId="kharch-report-daily" />
        <SumTile label="Wallet Spend" value={formatCurrency(totals.wallet_spend || 0)} tone="teal" testId="kharch-report-wallet" />
        <SumTile label="Entries" value={totals.entries ?? '—'} testId="kharch-report-entries" />
      </div>

      {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : <>
        <div className="hidden grid-cols-[1fr_9rem_9rem_9rem] gap-3 px-4 text-[11px] font-extrabold uppercase tracking-wider text-slate-500 sm:grid">
          <span>Category · kholne ke liye tap kijiye</span><span className="text-right">Daily Kharch</span><span className="text-right">Wallet Spend</span><span className="text-right">Total</span>
        </div>
        <div className="space-y-3" data-testid="kharch-report-categories-list">
          {(data?.categories || []).map(cat => <CategoryRow key={cat.key} cat={cat} />)}
          {!data?.categories?.length && <p className="rounded-2xl border border-slate-200 bg-white px-4 py-12 text-center text-sm text-slate-500" data-testid="kharch-report-empty">Is period me koi kharch nahi mila.</p>}
        </div>

        {pay.entries > 0 && (
          <div className="overflow-hidden rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50" data-testid="kharch-report-payments">
            <button type="button" onClick={() => setShowPay(o => !o)} data-testid="kharch-report-payments-toggle" className="flex w-full flex-wrap items-center justify-between gap-3 px-4 py-3.5 text-left">
              <span className="flex min-w-0 items-center gap-2">{showPay ? <ChevronDown className="h-5 w-5 shrink-0 text-slate-500" /> : <ChevronRight className="h-5 w-5 shrink-0 text-slate-400" />}
                <span className="min-w-0"><span className="block text-base font-black text-slate-700">Payment (wallet se individual ko) <span className="ml-1 rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-600">Kharch total me nahi</span></span>
                  <span className="block text-xs text-slate-500">{pay.entries} entries · {pay.note}</span></span></span>
              <span className="text-lg font-black tabular-nums text-slate-600" data-testid="kharch-report-payments-total">{formatCurrency(pay.total)}</span>
            </button>
            {showPay && <Entries rows={pay.rows} testId="kharch-report-payments-entries" />}
          </div>
        )}
        {data?.basis && <p className="text-xs text-slate-500" data-testid="kharch-report-basis">{data.basis}</p>}
      </>}
    </ReportShell>
  );
}
