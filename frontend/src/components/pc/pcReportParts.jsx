import React, { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { formatCurrency, formatDate } from '../../services/api';
import { cashText, StatusChip } from './pcKit';

const TH = 'px-4 py-3 text-left text-xs font-bold uppercase tracking-wider text-slate-500';
const Card = ({ title, children, testId }) => (
  <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid={testId}>
    {title && <p className="border-b border-slate-100 bg-slate-50 px-4 py-2.5 text-xs font-extrabold uppercase tracking-wider text-slate-600">{title}</p>}
    <div className="overflow-x-auto">{children}</div>
  </section>
);
const Empty = ({ cols, text = 'Is period me koi PC entry nahi.' }) => <tr><td colSpan={cols} className="px-4 py-10 text-center text-slate-500" data-testid="pc-report-empty">{text}</td></tr>;

const EntryTable = ({ rows, hide = [], testId }) => {
  const cols = [['Date', r => formatDate(r.pc_date)], ['PC No', r => r.pc_no], ['Site', r => r.site_name], ['Officer', r => r.officer_name],
    ['Amount', r => formatCurrency(r.amount), true], ['Cash', r => cashText(r.is_cash)], ['Given by', r => r.given_by || '—'], ['Remarks', r => r.remarks || '—'],
    ['Checking', r => <StatusChip status={r.checked_status} />], ['Kisne bhari', r => r.created_by_name || '—']].filter(([h]) => !hide.includes(h));
  return (
    <table className="w-full min-w-[820px] text-sm" data-testid={testId}>
      <thead className="bg-slate-50"><tr>{cols.map(([h, , right]) => <th key={h} className={`${TH} ${right ? 'text-right' : ''}`}>{h}</th>)}</tr></thead>
      <tbody>
        {rows.map(r => (
          <tr key={r.id} className={`border-b border-slate-100 last:border-0 ${r.checked_status === 'rejected' ? 'opacity-60' : ''}`} data-testid={`pc-report-entry-${r.id}`}>
            {cols.map(([h, cell, right]) => <td key={h} className={`px-4 py-2.5 ${right ? `whitespace-nowrap text-right font-bold tabular-nums ${r.amount < 0 ? 'text-rose-700' : 'text-slate-900'}` : 'text-slate-700'}`}>{cell(r)}</td>)}
          </tr>
        ))}
        {!rows.length && <Empty cols={cols.length} />}
      </tbody>
    </table>
  );
};

export const RegisterView = ({ data }) => <Card testId="pc-report-register"><EntryTable rows={data.rows} testId="pc-register-table" /></Card>;

const Inner = ({ item, hide, prefix }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="border-t border-slate-100">
      <button type="button" onClick={() => setOpen(o => !o)} data-testid={`${prefix}-inner-${item.id}`}
        className="flex w-full items-center justify-between gap-3 bg-slate-50/60 px-4 py-2.5 pl-9 text-left hover:bg-teal-50/60">
        <span className="flex min-w-0 items-center gap-2 text-sm font-semibold text-slate-800">{open ? <ChevronDown className="h-4 w-4 shrink-0" /> : <ChevronRight className="h-4 w-4 shrink-0" />}<span className="truncate">{item.name}</span>
          <span className="shrink-0 text-xs font-normal text-slate-500">{item.entries} entries</span></span>
        <span className="shrink-0 font-bold tabular-nums text-slate-900">{formatCurrency(item.total)}</span>
      </button>
      {open && <div className="overflow-x-auto border-t border-slate-100"><EntryTable rows={item.rows} hide={hide} /></div>}
    </div>
  );
};

const Group = ({ group, innerLabel, hide, prefix }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid={`${prefix}-group-${group.id}`}>
      <button type="button" onClick={() => setOpen(o => !o)} data-testid={`${prefix}-group-toggle-${group.id}`}
        className="grid w-full grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 px-4 py-3.5 text-left transition-colors hover:bg-teal-50/50">
        <span className="flex min-w-0 items-center gap-2">{open ? <ChevronDown className="h-5 w-5 shrink-0 text-teal-700" /> : <ChevronRight className="h-5 w-5 shrink-0 text-slate-400" />}
          <span className="min-w-0"><span className="block truncate text-base font-black text-slate-900">{group.name}</span>
            <span className="block text-xs text-slate-500">{group.entries} entries · {group.inner_count} {innerLabel} · aakhri baar {formatDate(group.last_date)}</span></span></span>
        <span className="text-right"><span className="block text-lg font-black tabular-nums text-slate-900" data-testid={`${prefix}-group-total-${group.id}`}>{formatCurrency(group.total)}</span>
          <span className="block text-xs text-slate-500">Cash {formatCurrency(group.cash)} · Cash nahi {formatCurrency(group.non_cash)}</span></span>
      </button>
      {open && group.inner.map(item => <Inner key={item.id} item={item} hide={hide} prefix={prefix} />)}
    </div>
  );
};

export const GroupView = ({ data, kind }) => {
  const site = kind === 'site-wise';
  if (!data.groups.length) return <Card testId="pc-report-groups-empty"><table className="w-full"><tbody><Empty cols={1} /></tbody></table></Card>;
  return <div className="space-y-3" data-testid={`pc-report-${kind}`}>{data.groups.map(g => <Group key={g.id} group={g} prefix={site ? 'pc-site' : 'pc-officer'}
    innerLabel={site ? 'officers' : 'sites'} hide={site ? ['Site', 'Officer'] : ['Officer', 'Site']} />)}</div>;
};

const SplitTable = ({ title, rows, testId, head = 'Naam' }) => (
  <Card title={title} testId={testId}>
    <table className="w-full text-sm">
      <thead className="bg-slate-50"><tr><th className={TH}>{head}</th><th className={`${TH} text-right`}>Entries</th><th className={`${TH} text-right`}>Amount</th></tr></thead>
      <tbody>
        {rows.map(r => <tr key={r.id || r.name} className="border-b border-slate-100 last:border-0"><td className="px-4 py-2.5 font-semibold text-slate-800">{r.name}</td>
          <td className="px-4 py-2.5 text-right tabular-nums text-slate-600">{r.entries}</td><td className="whitespace-nowrap px-4 py-2.5 text-right font-bold tabular-nums text-slate-900">{formatCurrency(r.total)}</td></tr>)}
        {!rows.length && <Empty cols={3} text="Koi entry nahi." />}
      </tbody>
    </table>
  </Card>
);

export const SummaryView = ({ data }) => (
  <div className="space-y-4" data-testid="pc-report-summary">
    <Card title="Site × Mahina" testId="pc-summary-matrix">
      <table className="w-full text-sm" style={{ minWidth: 260 + data.months.length * 120 }}>
        <thead className="bg-slate-50"><tr><th className={TH}>Site</th>{data.months.map(m => <th key={m} className={`${TH} text-right`}>{m}</th>)}<th className={`${TH} text-right`}>Total</th></tr></thead>
        <tbody>
          {data.site_month.map(s => (
            <tr key={s.site_id} className="border-b border-slate-100" data-testid={`pc-summary-site-${s.site_id}`}>
              <td className="px-4 py-2.5 font-semibold text-slate-800">{s.site}</td>
              {data.months.map(m => <td key={m} className="whitespace-nowrap px-4 py-2.5 text-right tabular-nums text-slate-700">{s.months[m] ? formatCurrency(s.months[m]) : '—'}</td>)}
              <td className="whitespace-nowrap px-4 py-2.5 text-right font-black tabular-nums text-slate-900">{formatCurrency(s.total)}</td>
            </tr>
          ))}
          {!data.site_month.length ? <Empty cols={data.months.length + 2} /> : (
            <tr className="bg-teal-50 font-black"><td className="px-4 py-2.5 text-teal-900">TOTAL</td>
              {data.months.map(m => <td key={m} className="whitespace-nowrap px-4 py-2.5 text-right tabular-nums text-teal-900">{formatCurrency(data.month_totals[m] || 0)}</td>)}
              <td className="whitespace-nowrap px-4 py-2.5 text-right tabular-nums text-teal-900" data-testid="pc-summary-grand-total">{formatCurrency(data.totals.total)}</td></tr>
          )}
        </tbody>
      </table>
    </Card>
    <div className="grid gap-4 lg:grid-cols-2">
      <SplitTable title="Sabse zyada rakam wale officers" rows={data.top_officers} head="Officer" testId="pc-summary-top-officers" />
      <SplitTable title="Cash vs Cash nahi" rows={data.cash_split} testId="pc-summary-cash" />
      <SplitTable title="Given by ke hisaab se" rows={data.given_by} head="Given by" testId="pc-summary-given-by" />
      <SplitTable title="Checked vs Unchecked" rows={data.checking} head="Status" testId="pc-summary-checking" />
    </div>
  </div>
);
