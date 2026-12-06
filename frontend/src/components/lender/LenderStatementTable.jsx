import React from 'react';
import { Eye, FileSpreadsheet, FileText, ShieldAlert, ShieldCheck } from 'lucide-react';
import { ScopedControl } from '../access/ScopedControl';
import { money, signed } from './lenderFormat';

const neg = v => (v ? -v : 0);
const COLS = [
  ['Opening owed', l => l.opening.owed], ['Received', l => l.principal_drawn], ['Repaid', l => neg(l.principal_repaid)],
  ['Interest', l => l.interest_for_month], ['Interest paid', l => neg(l.interest_paid)], ['Closing owed', l => l.closing.owed],
];

const Seal = ({ loan, p = '' }) => loan.verified && loan.checks.passed
  ? <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[11px] font-bold text-emerald-700" data-testid={`lender-${p}check-${loan.loan_id}`}><ShieldCheck className="h-3 w-3" />Ties</span>
  : <span className="inline-flex items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-1.5 py-0.5 text-[11px] font-bold text-amber-700" data-testid={`lender-${p}check-${loan.loan_id}`}><ShieldAlert className="h-3 w-3" />{loan.verified ? 'Check' : 'Not certified'}</span>;

const Actions = ({ loan, onView, onDownload, p = '' }) => (
  <div className="flex items-center justify-end gap-1">
    <button type="button" onClick={() => onView(loan)} data-testid={`lender-${p}view-${loan.loan_id}`} className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-bold text-teal-700 hover:bg-teal-50"><Eye className="h-3.5 w-3.5" />View</button>
    <ScopedControl as="button" resource="finance.loan" action="export" type="button" onClick={() => onDownload('pdf', loan)} data-testid={`lender-${p}pdf-${loan.loan_id}`} className="tap-32 justify-center rounded-lg p-1.5 text-rose-700 hover:bg-rose-50" aria-label="PDF"><FileText className="h-4 w-4" /></ScopedControl>
    <ScopedControl as="button" resource="finance.loan" action="export" type="button" onClick={() => onDownload('excel', loan)} data-testid={`lender-${p}excel-${loan.loan_id}`} className="tap-32 justify-center rounded-lg p-1.5 text-emerald-700 hover:bg-emerald-50" aria-label="Excel"><FileSpreadsheet className="h-4 w-4" /></ScopedControl>
  </div>
);

const Who = ({ loan }) => (
  <div className="min-w-0">
    <p className="truncate font-bold text-slate-900">{loan.lender}</p>
    <p className="truncate text-xs text-slate-500">{loan.loan_no} · {loan.loan_name}{loan.site ? ` · ${loan.site}` : ''}</p>
  </div>
);

const MobileCard = ({ loan, onView, onDownload }) => (
  <li className="space-y-3 px-4 py-4" data-testid={`lender-card-${loan.loan_id}`}>
    <div className="flex items-start justify-between gap-2"><Who loan={loan} /><Seal loan={loan} p="m-" /></div>
    {loan.verified ? <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
      {COLS.map(([label, pick]) => <div key={label} className="min-w-0"><dt className="text-slate-500">{label}</dt><dd className={`font-mono font-bold tabular-nums ${signed(pick(loan))}`}>{money(pick(loan))}</dd></div>)}
    </dl> : <p className="text-xs text-amber-800">{loan.reason}</p>}
    <Actions loan={loan} onView={onView} onDownload={onDownload} p="m-" />
  </li>
);

export const LenderStatementTable = ({ loans, onView, onDownload }) => (
  <section className="overflow-hidden rounded-2xl border border-slate-200/90 bg-white" data-testid="lender-statement-table">
    <ul className="divide-y divide-slate-100 lg:hidden">{loans.map(l => <MobileCard key={l.loan_id} loan={l} onView={onView} onDownload={onDownload} />)}</ul>
    <div className="hidden overflow-x-auto lg:block">
      <table className="w-full text-sm">
        <thead className="bg-gradient-to-r from-teal-50 to-cyan-50/40 text-[10px] font-extrabold uppercase tracking-wider text-teal-800">
          <tr>
            <th className="px-4 py-3 text-left">Lender · Loan</th><th className="px-3 text-right">Rate</th>
            {COLS.map(([label]) => <th key={label} className="px-3 text-right">{label}</th>)}
            <th className="px-3 text-center">Check</th><th className="px-4 text-right">Statement</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {loans.map(l => (
            <tr key={l.loan_id} className="transition-colors hover:bg-teal-50/40" data-testid={`lender-row-${l.loan_id}`}>
              <td className="max-w-[16rem] px-4 py-3"><Who loan={l} /></td>
              <td className="px-3 text-right font-mono tabular-nums">{l.verified ? `${l.rate}%` : '—'}</td>
              {l.verified ? COLS.map(([label, pick]) => <td key={label} className={`whitespace-nowrap px-3 text-right font-mono tabular-nums ${signed(pick(l))} ${label === 'Closing owed' ? 'font-bold' : ''}`}>{money(pick(l))}</td>)
                : <td colSpan={COLS.length} className="px-3 text-xs text-amber-800">{l.reason}</td>}
              <td className="px-3 text-center"><Seal loan={l} /></td>
              <td className="px-4"><Actions loan={l} onView={onView} onDownload={onDownload} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  </section>
);
