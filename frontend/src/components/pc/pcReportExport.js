import { exportSummaryDetail } from '../reports/rangeExportKit';
import { cashText, statusText } from './pcKit';

const TITLES = { register: 'PC Register', 'site-wise': 'Site-wise PC', 'officer-wise': 'Officer-wise PC', summary: 'PC Summary' };
const ENTRY_HEAD = ['Date', 'PC No', 'Site', 'Officer', 'Amount', 'Cash', 'Given by', 'Remarks', 'Checking', 'Kisne bhari'];
const entryRow = r => [r.pc_date, r.pc_no, r.site_name, r.officer_name, r.amount, cashText(r.is_cash), r.given_by || '', r.remarks || '', statusText(r.checked_status), r.created_by_name || ''];
const totalsOf = t => [['PC total', t.total], ['Cash', t.cash], ['Cash nahi', t.non_cash], ['Entries', t.entries], ...(t.rejected ? [['Reject (total me nahi)', t.rejected_total]] : [])];

const groupParts = (data, outer, inner) => ({
  summary: { totals: totalsOf(data.totals), head: [outer, 'Total', 'Cash', 'Cash nahi', 'Entries', `${inner}s`, 'Aakhri tareekh'],
    rows: [...data.groups.map(g => [g.name, g.total, g.cash, g.non_cash, g.entries, g.inner_count, g.last_date]),
      ['TOTAL', data.totals.total, data.totals.cash, data.totals.non_cash, data.totals.entries, '', '']], bold: new Set([data.groups.length]) },
  detail: { head: [outer, inner, ...ENTRY_HEAD.filter(h => !['Site', 'Officer'].includes(h))],
    rows: data.groups.flatMap(g => g.inner.flatMap(i => i.rows.map(r => [g.name, i.name, r.pc_date, r.pc_no, r.amount, cashText(r.is_cash), r.given_by || '', r.remarks || '', statusText(r.checked_status), r.created_by_name || '']))) },
});

const PARTS = {
  register: data => {
    const by = {};
    data.rows.forEach(r => { const k = statusText(r.checked_status); by[k] = by[k] || [0, 0]; by[k][0] += 1; by[k][1] += r.amount; });
    return { summary: { totals: totalsOf(data.totals), head: ['Checking status', 'Entries', 'Amount'], rows: Object.entries(by).map(([k, [n, amt]]) => [k, n, amt]) },
      detail: { head: ENTRY_HEAD, rows: data.rows.map(entryRow) } };
  },
  'site-wise': data => groupParts(data, 'Site', 'Officer'),
  'officer-wise': data => groupParts(data, 'Officer', 'Site'),
  summary: data => ({
    summary: { totals: totalsOf(data.totals), head: ['Site', ...data.months, 'Total'],
      rows: [...data.site_month.map(s => [s.site, ...data.months.map(m => s.months[m] || 0), s.total]),
        ['TOTAL', ...data.months.map(m => data.month_totals[m] || 0), data.totals.total]], bold: new Set([data.site_month.length]) },
    detail: { head: ['Hissa', 'Naam', 'Amount', 'Entries'], rows: [
      ...data.top_officers.map(o => ['Sabse zyada rakam wale officers', o.name, o.total, o.entries]),
      ...data.cash_split.map(o => ['Cash vs Cash nahi', o.name, o.total, o.entries]),
      ...data.given_by.map(o => ['Given by', o.name, o.total, o.entries]),
      ...data.checking.map(o => ['Checking', o.name, o.total, o.entries])] },
  }),
};

export const pcReportTitle = kind => TITLES[kind];

// Same numbers as the screen: the caller passes the export copy of the report (its download is written in history).
export const exportPcReport = (format, kind, data) => {
  const { date_from: from, date_to: to } = data.filters;
  return exportSummaryDetail(format, { filename: `${TITLES[kind]}_${from || 'shuru'}_to_${to || 'aaj'}`, title: TITLES[kind],
    period: `${from || 'shuru se'} to ${to || 'aaj tak'}`, ...PARTS[kind](data) });
};
