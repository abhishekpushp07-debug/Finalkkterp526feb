import React from 'react';
import { FileSpreadsheet, FileText, ShieldAlert, ShieldCheck } from 'lucide-react';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '../ui/dialog';
import { ScopedControl } from '../access/ScopedControl';
import { dayBase, fmtDate, money, signed } from './lenderFormat';

const Box = ({ label, value, sub, tone = 'text-slate-900', testId }) => (
  <div className="min-w-0 rounded-xl border border-slate-200 bg-white px-3 py-2.5">
    <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
    <p className={`mt-0.5 break-words font-mono text-sm font-bold tabular-nums ${tone}`} data-testid={testId}>{value}</p>
    {sub && <p className="text-[11px] text-slate-500">{sub}</p>}
  </div>
);

const Th = ({ children, left }) => <th className={`px-3 py-2 ${left ? 'text-left' : 'text-right'}`}>{children}</th>;
const Td = ({ children, left, className = '' }) => <td className={`whitespace-nowrap px-3 py-2 ${left ? 'text-left' : 'text-right font-mono tabular-nums'} ${className}`}>{children}</td>;
const Table = ({ testId, head, children }) => (
  <div className="max-w-full overflow-x-auto rounded-xl border border-slate-200 bg-white">
    <table className="w-full text-xs" data-testid={testId}>
      <thead className="bg-teal-50/70 text-[10px] font-extrabold uppercase tracking-wider text-teal-800"><tr>{head}</tr></thead>
      <tbody className="divide-y divide-slate-100">{children}</tbody>
    </table>
  </div>
);

const Balances = ({ loan }) => (
  <Table testId="lender-preview-balances" head={<><Th left>Balance</Th><Th>Opening</Th><Th>Closing</Th></>}>
    {[['Principal', 'principal'], ['Unpaid interest', 'interest_unpaid'], ['Prepaid interest credit', 'prepaid_interest']].map(([label, key]) => (
      <tr key={key}><Td left>{label}</Td><Td>{money(loan.opening[key])}</Td><Td>{money(loan.closing[key])}</Td></tr>
    ))}
    <tr className="bg-slate-50 font-bold"><Td left>Total owed</Td><Td>{money(loan.opening.owed)}</Td><Td className="text-rose-700">{money(loan.closing.owed)}</Td></tr>
  </Table>
);

const Movements = ({ loan }) => loan.movements.length ? (
  <Table testId="lender-preview-movements" head={<><Th left>Date</Th><Th left>Entry</Th><Th>Principal</Th><Th>Interest</Th><Th>Amount</Th></>}>
    {loan.movements.map((m, i) => (
      <tr key={`${m.date}-${i}`} className={m.info ? 'text-slate-500' : ''}>
        <Td left>{fmtDate(m.date)}</Td><Td left className="whitespace-normal">{m.entry}</Td>
        <Td className={signed(m.principal)}>{money(m.principal)}</Td><Td className={signed(m.interest)}>{money(m.interest)}</Td><Td className={signed(m.amount)}>{money(m.amount)}</Td>
      </tr>
    ))}
  </Table>
) : <p className="rounded-xl border border-dashed border-slate-200 bg-white px-4 py-3 text-xs text-slate-500" data-testid="lender-preview-no-movements">No money moved on this loan this month.</p>;

const InterestWorking = ({ loan }) => {
  const base = dayBase(loan.day_count);
  return (
    <Table testId="lender-preview-interest-working" head={<><Th left>From → To</Th><Th>Days</Th><Th>Principal</Th><Th>Rate</Th><Th left>Working</Th><Th>Interest</Th></>}>
      {loan.interest_working.map(s => (
        <tr key={s.from}>
          <Td left>{fmtDate(s.from)} → {fmtDate(s.to)}</Td><Td>{s.days}</Td><Td>{money(s.principal)}</Td><Td>{s.rate}%</Td>
          <Td left className="font-mono text-slate-500">{money(s.principal)} × {s.rate}% × {s.days}/{base}</Td><Td className="font-bold text-amber-700">{money(s.interest)}</Td>
        </tr>
      ))}
      {!!loan.interest_rounding && <tr className="text-slate-500"><Td left>Rounding / dated adjustment</Td><Td /><Td /><Td /><Td left /><Td>{money(loan.interest_rounding)}</Td></tr>}
      <tr className="bg-amber-50/70 font-bold"><Td left>Interest for the month</Td><Td>{loan.interest_working.reduce((n, s) => n + s.days, 0)}</Td><Td /><Td /><Td left /><Td className="text-amber-800">{money(loan.interest_for_month)}</Td></tr>
    </Table>
  );
};

const Bridge = ({ loan }) => {
  const parts = [['Opening owed', loan.opening.owed], ['+ Received', loan.principal_drawn], ['− Principal repaid', -loan.principal_repaid],
    ['+ Interest', loan.interest_for_month], ['+ Carried forward', loan.interest_carried_forward], ['− Interest paid', -loan.interest_paid]];
  const ok = loan.checks.passed;
  return (
    <div className={`rounded-xl border px-4 py-3 ${ok ? 'border-emerald-200 bg-emerald-50' : 'border-amber-200 bg-amber-50'}`} data-testid="lender-preview-seal">
      <p className={`flex items-center gap-2 text-sm font-extrabold ${ok ? 'text-emerald-800' : 'text-amber-800'}`}>{ok ? <ShieldCheck className="h-4 w-4" /> : <ShieldAlert className="h-4 w-4" />}{ok ? 'Principal and total owed tie exactly to the paise' : 'Does not tie — please review'}</p>
      <p className="mt-2 flex min-w-0 flex-wrap gap-x-3 gap-y-1 break-all font-mono text-[11px] text-slate-700">
        {parts.filter(([, v], i) => i === 0 || v).map(([l, v]) => <span key={l}>{l} {money(Math.abs(v))}</span>)}
        <span className="font-bold">= Closing owed {money(loan.closing.owed)}</span>
      </p>
    </div>
  );
};

export const LenderPreviewDialog = ({ loan, month, onClose, onDownload }) => (
  <Dialog open={!!loan} onOpenChange={open => !open && onClose()}>
    <DialogContent className="max-h-[92vh] max-w-4xl overflow-y-auto overflow-x-hidden bg-slate-50 p-0 [&>*]:min-w-0 [&>button]:text-white" data-testid="lender-statement-preview-modal">
      {loan && <>
        <div className="min-w-0 bg-gradient-to-r from-teal-700 via-cyan-700 to-indigo-700 px-4 pb-5 pt-6 pr-12 text-white sm:px-6">
          <p className="text-[11px] font-bold uppercase tracking-wider text-teal-100">Lender statement · {month.label}</p>
          <DialogTitle className="mt-1 text-xl font-black text-white" data-testid="lender-preview-title">{loan.lender}</DialogTitle>
          <DialogDescription className="break-words text-teal-50">{loan.loan_no} · {loan.loan_name}{loan.site ? ` · ${loan.site}` : ''} · {fmtDate(month.period.from)} → {fmtDate(month.period.to)}</DialogDescription>
        </div>
        <div className="min-w-0 space-y-5 p-4 sm:p-6">
          {!loan.verified && <p className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">{loan.reason}</p>}
          {loan.verified && <>
            <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
              <Box label="Principal base" value={money(loan.opening.principal)} sub={`Approved ${money(loan.approved_principal)}`} />
              <Box label="Current rate" value={`${loan.rate}% a year`} sub={`${loan.day_count} · ${loan.frequency}`} />
              <Box label="Interest this month" value={money(loan.interest_for_month)} tone="text-amber-700" sub={loan.next_due_date ? `Next due ${fmtDate(loan.next_due_date)}` : null} testId="lender-preview-interest" />
              <Box label="Cash paid to lender" value={money(loan.cash_paid)} tone="text-emerald-700" sub={`Principal ${money(loan.principal_repaid)} + interest ${money(loan.interest_paid)}`} />
            </div>
            <section className="space-y-2"><h3 className="text-sm font-extrabold text-slate-900">Opening → closing</h3><Balances loan={loan} /></section>
            <section className="space-y-2"><h3 className="text-sm font-extrabold text-slate-900">Money in & out (dated)</h3><Movements loan={loan} /></section>
            <section className="space-y-2">
              <h3 className="text-sm font-extrabold text-slate-900">Day-wise interest working</h3>
              <p className="text-xs text-slate-500">Interest = Principal × Rate × Days ÷ {dayBase(loan.day_count)}. A new line starts whenever the principal or the rate changes.</p>
              <InterestWorking loan={loan} />
            </section>
            <Bridge loan={loan} />
          </>}
          <div className="flex flex-wrap justify-end gap-2">
            <ScopedControl as="button" resource="finance.loan" action="export" type="button" onClick={() => onDownload('pdf', loan)} data-testid="lender-preview-pdf-btn"
              className="inline-flex items-center gap-2 rounded-lg border border-rose-200 bg-white px-4 py-2 text-sm font-bold text-rose-700 hover:bg-rose-50"><FileText className="h-4 w-4" />PDF</ScopedControl>
            <ScopedControl as="button" resource="finance.loan" action="export" type="button" onClick={() => onDownload('excel', loan)} data-testid="lender-preview-excel-btn"
              className="inline-flex items-center gap-2 rounded-lg border border-emerald-200 bg-white px-4 py-2 text-sm font-bold text-emerald-700 hover:bg-emerald-50"><FileSpreadsheet className="h-4 w-4" />Excel</ScopedControl>
          </div>
        </div>
      </>}
    </DialogContent>
  </Dialog>
);
