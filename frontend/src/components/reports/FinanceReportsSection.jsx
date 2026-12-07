import React from 'react';
import { Landmark, HandCoins, ShieldCheck } from 'lucide-react';
import { ReportLinksSection } from './ReportLinksSection';

// Batch12: every bank / loan / FD-BG report in one place; each opens its elite view on the owning page.
const GROUPS = [
  { id: 'bank', title: 'Bank', icon: Landmark, accent: 'text-sky-700 bg-sky-50 border-sky-200', reports: [
    ['L07', 'Bank Book', 'Every bank entry with running balance', '/reports/old?open=bank-book'],
    ['R02', 'Company Bank Book', 'One bank, opening to closing', '/reports/bank-book'],
    ['F10', 'Bank Reconciliation', 'Opening + in − out = closing, bank-wise', '/reports/advanced?open=financial/10']] },
  { id: 'loans', title: 'Loans & Interest', icon: HandCoins, accent: 'text-amber-700 bg-amber-50 border-amber-200', reports: [
    ['Q15', 'Lender & Interest', 'Principal, interest earned, paid and due', '/reports?open=people/lender-interest'],
    ['D11', 'Loans — detailed', 'Draws, repayments and schedule', '/reports/detailed?open=loans'],
    ['R01', 'Earned Loan Interest', 'Interest bana vs diya (kharcha = diya), loan by loan', '/reports/loan-interest'],
    ['LS01', 'Monthly Lender Statements', 'Month-wise PDF / Excel, day-wise interest', '/loans/statements']] },
  { id: 'fdbg', title: 'FD & Bank Guarantee', icon: ShieldCheck, accent: 'text-teal-700 bg-teal-50 border-teal-200', reports: [
    ['D12', 'FD / BG — detailed', 'All FDs, BGs, releases and charges', '/reports/detailed?open=fd-bg'],
    ['G01', 'FD Summary', 'Funded principal, lien and free amount', '/reports/fd-bg?open=1'],
    ['G02', 'FD Maturity', 'Open FDs by maturity date', '/reports/fd-bg?open=2'],
    ['G03', 'FD Ledger', 'Principal released, interest, loss, cash', '/reports/fd-bg?open=3'],
    ['G04', 'BG Summary', 'Active exposure and FD lien', '/reports/fd-bg?open=4'],
    ['G05', 'BG Charges', 'Commission, other charges and GST', '/reports/fd-bg?open=5'],
    ['G06', 'FD linked to BG', 'Which FD backs which guarantee', '/reports/fd-bg?open=6']] },
];

export const FinanceReportsSection = () => <ReportLinksSection prefix="finance" eyebrow="Finance" title={<>Bank, Loans, FD &amp; BG</>}
  note="minus rows = reversals / refunds" groups={GROUPS} />;
