// Salary Phase 2 (B2): small parts of the Bank salary file screen (Axis / SBI). Account numbers are only ever the last 4 digits here.
import React from 'react';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { download, fileName } from '../reports/PartyStatementButton';

export const MODE_LABEL = { I: 'Axis-to-Axis', N: 'NEFT', R: 'RTGS', SBI: 'SBI-to-SBI', NEFT: 'NEFT', RTGS: 'RTGS' };
export const PART_LABEL = { xls: 'Axis Excel (.xls)', sbi: 'SBI-to-SBI (.txt)', neft: 'Other banks NEFT (.txt)' };
const TONE = {
  waiting: ['bg-amber-100 text-amber-800', 'Wait'], open: ['bg-amber-100 text-amber-800', 'Bank file me — wait'],
  paid: ['bg-emerald-100 text-emerald-800', 'Paid'], done: ['bg-emerald-100 text-emerald-800', 'Done'],
  failed: ['bg-rose-100 text-rose-800', 'Failed'], cancelled: ['bg-slate-100 text-slate-600', 'Cancelled'],
};
export const words = (e, fallback) => (typeof e?.response?.data?.detail === 'string' ? e.response.data.detail : fallback);

export const StatusChip = ({ status, testId }) => {
  const [tone, label] = TONE[status] || TONE.waiting;
  return <span className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-semibold ${tone}`} data-testid={testId}>{label}</span>;
};

export const downloadPart = async (api, file, part) => {
  const r = await api.get(`/api/salary-v2/bank-files/${file.id}/download`, { params: { part }, responseType: 'blob' });
  download(new File([r.data], fileName(r.headers['content-disposition']), { type: r.headers['content-type'] }));
};

export const ReadyRow = ({ row, on, onToggle }) => (
  <label className="flex cursor-pointer items-center gap-3 px-3 py-2.5 transition-colors duration-150 hover:bg-amber-50/60" data-testid={`bank-ready-${row.slip_id}`}>
    <input type="checkbox" checked={on} onChange={() => onToggle(row.slip_id)} className="h-4 w-4 accent-amber-600" data-testid={`bank-pick-${row.slip_id}`} />
    <span className="min-w-0 flex-1">
      <span className="block truncate text-sm font-semibold text-slate-900">{row.staff_name}</span>
      <span className="block truncate text-[11px] text-slate-500">{row.bank_name || 'Bank'} {row.account} · {row.ifsc} · {MODE_LABEL[row.mode] || row.mode}</span>
    </span>
    <span className="whitespace-nowrap text-sm font-bold text-slate-900" data-testid={`bank-amount-${row.slip_id}`}>{formatLedgerMoney(row.amount)}</span>
  </label>
);

export const LeftList = ({ rows }) => (rows.length ? (
  <details className="rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2" data-testid="bank-left">
    <summary className="cursor-pointer text-xs font-semibold text-slate-700">{rows.length} slips file me nahi ja sakti (wajah ke saath)</summary>
    <ul className="mt-2 divide-y divide-slate-200 text-xs">
      {rows.map(r => (
        <li key={r.slip_id} className="flex flex-wrap items-center justify-between gap-2 py-1.5" data-testid={`bank-left-${r.slip_id}`}>
          <span className="min-w-0 font-medium text-slate-800">{r.staff_name} · {formatLedgerMoney(r.amount)}</span>
          {r.waiting ? <StatusChip status="open" /> : <span className="text-rose-700">{r.reason}</span>}
        </li>
      ))}
    </ul>
  </details>
) : null);
