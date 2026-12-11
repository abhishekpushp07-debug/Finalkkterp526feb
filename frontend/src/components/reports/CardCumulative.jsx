import React from 'react';
import { ChevronRight, Layers } from 'lucide-react';
import { formatDate } from '../../services/api';
import { formatReportMoney as formatCurrency } from '../../services/reportMoney';
import { ScopedControl } from '../access/ScopedControl';
import { ReportModal } from '../ReportModal.jsx';

const LOCAL = { action: 'local' };
const NOTE = 'Sirf dikhane ke liye: kisi kharcha, profit, ledger ya export ke jod mein nahi. Har party ka due alag (sirf jahan dena payment se zyada), phir type-wise jod. Supplier ka due nahi judta (woh uske bill mein pehle se hai). Ek party ka advance doosri ka due kam nahi karta. Lender: sirf byaaj baaki.';

const NONE = { total: 0, types: [], principal_info: 0 };
// A site with no party ledger up to that day owes nothing: kharcha + ₹0.
const dueOf = (info, siteId) => info && ((siteId ? info.sites[siteId] : info.company)?.due || NONE);

// Phase 3 (owner 2026-12-07 §9): Cumulative real kharcha = card ka Total Expense + har non-supplier individual ka due.
export const CardCumulativeBlock = ({ info, siteId = null, expense, onOpen, testId }) => {
  const due = dueOf(info, siteId);
  if (!due) return null;
  return (
    <ScopedControl as="button" policy={LOCAL} type="button" onClick={onOpen} data-testid={testId} data-print-keep=""
      className="mt-2 ml-2.5 block w-[calc(100%-10px)] min-w-0 rounded-xl border border-dashed border-slate-400 bg-white px-3 py-2.5 text-left transition-colors duration-150 hover:bg-slate-50">
      <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <Layers className="h-3 w-3 shrink-0 text-slate-500" />
        <span className="text-[9px] font-extrabold uppercase tracking-widest text-slate-600">Cumulative real kharcha</span>
        <span className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 text-[8px] font-extrabold uppercase tracking-wider text-slate-500">Sirf jaankari · jod mein nahi</span>
        <ChevronRight className="ml-auto h-3 w-3 shrink-0 text-slate-400" />
      </span>
      <span className="mt-1 flex flex-wrap items-baseline gap-x-2">
        <span className="text-sm font-extrabold text-slate-900 tabular-nums" data-testid={`${testId}-value`}>{formatCurrency(expense + due.total)}</span>
        <span className="text-[10px] text-slate-500 tabular-nums" data-testid={`${testId}-sum`}>= kharcha {formatCurrency(expense)} + due {formatCurrency(due.total)}</span>
      </span>
    </ScopedControl>
  );
};

const Row = ({ label, value, testId, strong }) => (
  <tr className="border-b border-slate-100 last:border-0">
    <td className={`py-2 pr-3 ${strong ? 'font-extrabold text-slate-900' : 'text-slate-700'}`}>{label}</td>
    <td className={`py-2 text-right tabular-nums ${strong ? 'font-extrabold text-slate-900' : 'font-bold text-slate-800'}`} data-testid={testId}>{formatCurrency(value)}</td>
  </tr>
);

// Drilldown: aaj ka kharcha, then each type's due in one line, then the cumulative. Mool baaki only as information.
export const CardCumulativeModal = ({ info, open, siteId = null, expense, title, onClose }) => {
  const due = dueOf(info, siteId);
  if (!open || !due) return null;
  return (
    <ReportModal open onClose={onClose} size="lg" drillArea="status" testId="card-cumulative-modal" title={`Cumulative real kharcha · ${title}`} subtitle={`Due: shuru se ${formatDate(info.as_of)} tak · ${NOTE}`}>
      <table className="w-full text-sm" data-testid="card-cumulative-lines">
        <tbody>
          <Row label="Aaj ka kharcha (Total Expense)" value={expense} testId="card-cumulative-expense" />
          {due.types.map(t => <Row key={t.party_type} label={`${t.label}: dena baaki`} value={t.due} testId={`card-cumulative-type-${t.party_type}`} />)}
          {!due.types.length && <tr><td colSpan={2} className="py-2 text-slate-500">Kisi non-supplier ka due nahi.</td></tr>}
          <Row label="= Cumulative real kharcha" value={expense + due.total} testId="card-cumulative-total" strong />
        </tbody>
      </table>
      <p className="mt-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 py-2 text-xs text-slate-600" data-testid="card-cumulative-principal">
        Lender mool baaki {formatCurrency(due.principal_info || 0)} · sirf jaankari, jod mein nahi
      </p>
    </ReportModal>
  );
};
