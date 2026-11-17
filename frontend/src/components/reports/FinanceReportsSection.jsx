import React from 'react';
import { Link } from 'react-router-dom';
import { Landmark, HandCoins, ShieldCheck, ChevronRight } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { canVisitPage } from '../../services/pagePolicies';

// Batch12: every bank / loan / FD-BG report in one place; each opens its elite view on the owning page.
const GROUPS = [
  { id: 'bank', title: 'Bank', icon: Landmark, accent: 'text-sky-700 bg-sky-50 border-sky-200', reports: [
    ['L07', 'Bank Book', 'Every bank entry with running balance', '/reports/old?open=bank-book'],
    ['R02', 'Company Bank Book', 'One bank account, dated opening to closing', '/reports/bank-book'],
    ['F10', 'Bank Reconciliation', 'Opening + in − out = closing, bank-wise', '/reports/advanced?open=financial/10']] },
  { id: 'loans', title: 'Loans & Interest', icon: HandCoins, accent: 'text-amber-700 bg-amber-50 border-amber-200', reports: [
    ['Q15', 'Lender & Interest', 'Principal, interest earned, paid and due', '/reports?open=people/lender-interest'],
    ['D11', 'Loans — detailed', 'Drawdowns, repayments, reversals, schedule', '/reports/detailed?open=loans'],
    ['R01', 'Earned Loan Interest', 'Interest cost vs cash, loan by loan', '/reports/loan-interest']] },
  { id: 'fdbg', title: 'FD & Bank Guarantee', icon: ShieldCheck, accent: 'text-teal-700 bg-teal-50 border-teal-200', reports: [
    ['D12', 'FD / BG — detailed', 'All FDs, BGs, releases and charges', '/reports/detailed?open=fd-bg'],
    ['G01', 'FD Summary', 'Funded principal, lien and free amount', '/reports/fd-bg?open=1'],
    ['G02', 'FD Maturity', 'Open FDs by maturity date', '/reports/fd-bg?open=2'],
    ['G03', 'FD Ledger', 'Principal released, interest, loss, cash', '/reports/fd-bg?open=3'],
    ['G04', 'BG Summary', 'Active exposure and FD lien', '/reports/fd-bg?open=4'],
    ['G05', 'BG Charges', 'Commission, other charges and GST', '/reports/fd-bg?open=5'],
    ['G06', 'FD linked to BG', 'Which FD backs which guarantee', '/reports/fd-bg?open=6']] },
];

const ReportRow = ({ code, name, hint, to }) => (
  <li>
    <Link to={to} data-testid={`finance-report-${code}`}
      className="group flex items-center gap-3 px-4 py-3 min-w-0 hover:bg-slate-50 transition-colors duration-150 focus-visible:outline-none focus-visible:bg-slate-50">
      <span className="font-mono text-[10px] font-bold tracking-wider text-slate-500 border border-slate-200 rounded px-1.5 py-0.5 shrink-0">{code}</span>
      <span className="min-w-0 flex-1">
        <span className="block text-sm font-semibold text-slate-900 truncate">{name}</span>
        <span className="block text-xs text-slate-500 truncate">{hint}</span>
      </span>
      <ChevronRight size={16} className="text-slate-400 shrink-0 transition-transform duration-150 group-hover:translate-x-0.5" />
    </Link>
  </li>
);

export const FinanceReportsSection = () => {
  const { user } = useAuth();
  const groups = GROUPS.map(g => ({ ...g, reports: g.reports.filter(r => canVisitPage(user, r[3])) })).filter(g => g.reports.length);
  if (!groups.length) return null;
  return (
    <section className="my-5 bg-white border border-slate-200/90 rounded-2xl overflow-hidden" data-testid="finance-reports-section">
      <header className="flex flex-wrap items-end justify-between gap-2 px-5 pt-5 pb-4 border-b border-slate-200/90">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">Finance</p>
          <h2 className="text-base md:text-lg font-extrabold tracking-tight text-slate-900">Bank, Loans, FD &amp; BG</h2>
        </div>
        <p className="text-xs text-slate-500" data-testid="finance-reports-count">{groups.reduce((n, g) => n + g.reports.length, 0)} reports · minus rows = reversals / refunds</p>
      </header>
      <div className="grid grid-cols-1 lg:grid-cols-3 divide-y lg:divide-y-0 lg:divide-x divide-slate-200/90">
        {groups.map(({ id, title, icon: Icon, accent, reports }) => (
          <div key={id} className="min-w-0" data-testid={`finance-group-${id}`}>
            <h3 className="flex items-center gap-2 px-4 pt-4 pb-2 text-xs font-bold uppercase tracking-wider text-slate-700">
              <span className={`inline-flex items-center justify-center w-7 h-7 rounded-lg border ${accent}`}><Icon size={15} /></span>{title}
            </h3>
            <ul className="pb-2">{reports.map(([code, name, hint, to]) => <ReportRow key={code} code={code} name={name} hint={hint} to={to} />)}</ul>
          </div>
        ))}
      </div>
    </section>
  );
};
