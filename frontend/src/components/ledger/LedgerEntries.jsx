import React, { useState, useEffect } from 'react';
import { ExternalLink } from 'lucide-react';
import { ScopedControl } from '../access/ScopedControl';
import { LedgerSourceDetails, ledgerSourcePath } from './LedgerSourceDetails';
import { formatDate } from '../../services/api';
import { formatLedgerMoney as formatCurrency } from './ledgerFormat';
import { AttachmentHeartBadge } from '../AttachmentHeartBadge';
import { TdsChip } from '../payments/TdsChip';

const OPENING_LABELS = { opening_salary_arrears: 'Opening salary arrears', opening_staff_advance: 'Opening staff advance',
  opening_loan_principal: 'Opening loan principal', opening_loan_interest_due: 'Opening interest payable', opening_loan_interest_credit: 'Opening prepaid interest' };
const TYPE_LABELS = { bill: 'Invoice', payment: 'Payment',
  payment_reversal: 'Payment reversal', withholding: 'Individual TDS withheld · noncash', retention_release: 'Retention release · noncash',
  tax_remittance: 'Individual TDS deposited', challan: 'Challan', challan_unbilled: 'Challan · bill baaki', salary_due: 'Salary entitlement', salary_payment: 'Salary payment',
  salary_payment_reversal: 'Salary payment reversal', advance: 'Advance paid', advance_refund: 'Advance refund',
  advance_refund_reversal: 'Advance refund reversal', advance_recovery: 'Advance recovered · noncash',
  advance_recovery_reversal: 'Advance recovery reversal · noncash', salary_recovery: 'Salary recovery · noncash',
  salary_recovery_reversal: 'Salary recovery reversal · noncash', loan_drawdown: 'Loan received', loan_drawdown_reversal: 'Drawdown reversal',
  interest_accrual: 'Interest accrued', loan_payment: 'Loan repayment', loan_payment_reversal: 'Repayment reversal', loan_interest_refund: 'Interest refund',
  payment_tds: 'Individual TDS deposited', payment_tds_reversal: 'Individual TDS reversal', salary_tds: 'Salary · Individual TDS deposited', salary_tds_reversal: 'Salary · Individual TDS reversal' };
const CASH_TYPES = ['payment', 'salary_payment', 'advance', 'advance_refund', 'loan_payment', 'loan_interest_refund'];
export const typeLabel = type => OPENING_LABELS[type] || (type?.startsWith('opening') ? 'Opening position' : TYPE_LABELS[type] || type?.replace(/_/g, ' '));
// Kharcha Pocket 2: yellow = a supplier's challan whose bill is not made yet (in his baaki); red = not checked yet.
const TONE_ROW = entry => (entry.unbilled_challan ? 'bg-yellow-50' : '');
const Unchecked = ({ entry, tid }) => (entry.checked_status === 'unchecked'
  ? <span className="ml-1 inline-block rounded-full bg-rose-50 px-2 py-0.5 text-[10px] font-bold text-rose-700 ring-1 ring-rose-200" data-testid={`${tid}-unchecked-${entry.row_id}`}>Unchecked</span> : null);
export const LedgerColours = ({ entries, tid }) => (entries.some(e => e.unbilled_challan || e.checked_status === 'unchecked')
  ? <p className="flex flex-wrap gap-x-4 gap-y-1 px-3 py-2 text-[11px] text-slate-600" data-testid={`${tid}-colours`}>
    <span><b className="rounded bg-rose-50 px-1 text-rose-700">Laal</b> = abhi unchecked</span>
    <span><b className="rounded bg-yellow-100 px-1 text-yellow-800">Peela</b> = challan jiska bill abhi nahi bana (baaki mein juda)</span>
    <span className="text-slate-500">Final Rejected = ginti mein nahi</span></p> : null);
const balanceLabel = amount => `${formatCurrency(Math.abs(amount))}${amount > 0 ? ' Dr' : amount < 0 ? ' Cr' : ''}`;
const PaidFrom = ({ entry, tid }) => (entry.paid_from ? <span className="block text-[11px] font-semibold text-emerald-700" data-testid={`${tid}-paid-from-${entry.row_id}`}>Kis bank se: {entry.paid_from}</span> : null);

// print: the paper copy — always the table, no links, its own test ids.
export const LedgerEntries = ({ entries = [], print = false }) => {
  const [expanded, setExpanded] = useState(null);
  const [desktop, setDesktop] = useState(() => print || window.matchMedia('(min-width: 768px)').matches);
  useEffect(() => {
    if (print) return undefined;
    const query = window.matchMedia('(min-width: 768px)');
    const change = () => setDesktop(query.matches);
    query.addEventListener('change', change);
    return () => query.removeEventListener('change', change);
  }, [print]);
  const tid = print ? 'ledger-print' : 'ledger';
  const rows = entries.map((entry, index) => ({ ...entry, row_id: entry.row_id || `${entry.entity_type}:${entry.entity_id}:${entry.type}:${index}` }));
  const reference = (entry, mobile) => print ? <span className="break-all">{entry.ref_no}</span> : <div className="flex flex-wrap items-center gap-2 min-w-0">
    <span className="break-all" data-testid={`ledger-${mobile ? 'mobile-' : ''}reference-${entry.row_id}`}>{entry.ref_no}</span>
    {entry.entity_id && <ScopedControl policy={{ action: 'navigate' }} navigationTarget={ledgerSourcePath(entry)}
      type="button" aria-label={`View source ${entry.ref_no}`} data-testid={`ledger-${mobile ? 'mobile-' : ''}ref-${entry.row_id}`}
      onClick={() => setExpanded(expanded === entry.row_id ? null : entry.row_id)} className="text-teal-700 p-1 hover:bg-teal-50 rounded">
      <ExternalLink size={14} /></ScopedControl>}
    {(['bill', 'challan', 'challan_unbilled'].includes(entry.type) || (CASH_TYPES.includes(entry.type) && entry.entity_type === 'payment')) && <ScopedControl as="span" policy={{ action: 'navigate' }} navigationTarget={ledgerSourcePath(entry)}>
      <AttachmentHeartBadge entityType={entry.entity_type} entityId={entry.entity_id} count={0} size="sm" />
    </ScopedControl>}
  </div>;
  return <>
    <LedgerColours entries={rows} tid={tid} />
    {desktop ? <table className="w-full table-fixed text-xs" data-testid={`${tid}-entries-table`}>
      <thead><tr className="text-left bg-slate-50">{['Date', 'Reference', 'Type', 'Site', 'Source / event', 'Debit', 'Credit', 'Balance'].map(label => <th key={label} className="p-3 break-words">{label}</th>)}</tr></thead>
      <tbody>{rows.map(entry => <React.Fragment key={entry.row_id}>
        <tr className={`border-t align-top ${TONE_ROW(entry)}`} data-testid={`${tid}-row-${entry.row_id}`}>
          <td className="p-3">{formatDate(entry.date)}</td><td className="p-3">{reference(entry, false)}</td>
          <td className="p-3 break-words" data-testid={`${tid}-type-${entry.row_id}`}>{typeLabel(entry.type)}<Unchecked entry={entry} tid={tid} />{entry.payment_kind && <div className="mt-1"><TdsChip kind={entry.payment_kind} testId={`${tid}-tds-chip-${entry.row_id}`} /></div>}</td>
          <td className="p-3 break-words">{entry.site_name}</td><td className="p-3 [overflow-wrap:anywhere]">{entry.description}{entry.effect_amount != null ? ` · ${formatCurrency(entry.effect_amount)}` : ''}<PaidFrom entry={entry} tid={tid} /></td>
          <td className="p-3 text-right [overflow-wrap:anywhere]" data-testid={`${tid}-debit-${entry.row_id}`}>{entry.debit ? formatCurrency(entry.debit) : '—'}</td>
          <td className="p-3 text-right [overflow-wrap:anywhere]" data-testid={`${tid}-credit-${entry.row_id}`}>{entry.credit ? formatCurrency(entry.credit) : '—'}</td>
          <td className="p-3 text-right font-semibold [overflow-wrap:anywhere]" data-testid={`${tid}-balance-${entry.row_id}`}>{balanceLabel(entry.balance)}</td>
        </tr>
        {entry.remarks && <tr className={TONE_ROW(entry)}><td colSpan={8} className="px-3 pb-2 text-xs text-slate-500 break-words" data-testid={`${tid}-remarks-${entry.row_id}`}>{entry.remarks}</td></tr>}
        {expanded === entry.row_id && <tr><td colSpan={8}><LedgerSourceDetails entry={entry} onClose={() => setExpanded(null)} /></td></tr>}
      </React.Fragment>)}</tbody>
    </table> : <div className="divide-y" data-testid="ledger-mobile-entries">{rows.map(entry => <section key={entry.row_id} className={`p-4 text-sm ${TONE_ROW(entry)}`} data-testid={`ledger-mobile-row-${entry.row_id}`}>
      <div className="flex flex-wrap justify-between gap-2 mb-2"><span>{formatDate(entry.date)}</span><span className="flex flex-wrap items-center gap-1.5" data-testid={`ledger-mobile-type-${entry.row_id}`}>{typeLabel(entry.type)}<Unchecked entry={entry} tid="ledger-mobile" />{entry.payment_kind && <TdsChip kind={entry.payment_kind} testId={`ledger-mobile-tds-chip-${entry.row_id}`} />}</span></div>
      {reference(entry, true)}<p className="text-xs text-slate-500 my-2 break-words">{entry.site_name} · {entry.description}{entry.effect_amount != null ? ` · ${formatCurrency(entry.effect_amount)}` : ''}<PaidFrom entry={entry} tid="ledger-mobile" /></p>
      {entry.remarks && <p className="text-xs text-slate-500 my-2 break-words" data-testid={`ledger-mobile-remarks-${entry.row_id}`}>{entry.remarks}</p>}
      <dl className="grid grid-cols-3 gap-2 text-xs">{[['debit', entry.debit], ['credit', entry.credit], ['balance', entry.balance]].map(([key, value]) => <div key={key} className="min-w-0"><dt className="capitalize text-slate-500">{key}</dt><dd className="font-semibold [overflow-wrap:anywhere]" data-testid={`ledger-mobile-${key}-${entry.row_id}`}>{key === 'balance' ? balanceLabel(value) : formatCurrency(value)}</dd></div>)}</dl>
      {expanded === entry.row_id && <LedgerSourceDetails entry={entry} onClose={() => setExpanded(null)} />}
    </section>)}</div>}
  </>;
};