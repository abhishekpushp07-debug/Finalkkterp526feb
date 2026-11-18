import React from 'react';
import { TrendingUp, Receipt, Waves } from 'lucide-react';
import { ReportLinksSection } from './ReportLinksSection';

// Batch13: company profit, expenses (kharcha) and cash flow; each opens its elite view on the owning page.
const GROUPS = [
  { id: 'profit', title: 'Profit', icon: TrendingUp, accent: 'text-emerald-700 bg-emerald-50 border-emerald-200', reports: [
    ['Q17', 'Gross Profit', 'Revenue − cost (before interest), site-wise', '/reports?open=company/gross-profit'],
    ['Q18', 'Net Profit', 'Revenue + other income − every cost', '/reports?open=company/net-profit'],
    ['F07', 'Profitability', 'Profit and margin by site and month', '/reports/advanced?open=financial/7'],
    ['F01', 'Financial Summary', 'Profit, money and positions side by side', '/reports/advanced?open=financial/1'],
    ['Q21', 'Detailed Company Analysis', 'Insights cards + why they differ from profit', '/reports?open=company/detailed-analysis', { companyWide: true }]] },
  { id: 'expenses', title: 'Kharcha (Expenses)', icon: Receipt, accent: 'text-orange-700 bg-orange-50 border-orange-200', reports: [
    ['E01', 'Total Expense Summary', 'Every cost type, one total', '/reports/expenses?open=1'],
    ['E02', 'Site-wise Comparison', 'Cost by original site', '/reports/expenses?open=2'],
    ['E03', 'Category Breakdown', 'Cost by category', '/reports/expenses?open=3'],
    ['E04', 'Monthly Trend', 'Cost month by month', '/reports/expenses?open=4'],
    ['E05', 'Cash vs Accrual', 'Cost vs money actually paid', '/reports/expenses?open=5'],
    ['E06', 'Top Expenses', 'Largest cost entries', '/reports/expenses?open=6'],
    ['E07', 'Party-wise Expense', 'Cost by party', '/reports/expenses?open=7'],
    ['E08', 'Verification Status', 'Checked vs not checked cost', '/reports/expenses?open=8'],
    ['E09', 'Daily Report', 'Cost day by day', '/reports/expenses?open=9'],
    ['F05', 'Expenses Analysis', 'Type, site, month and top entries', '/reports/advanced?open=financial/5'],
    ['D05', 'Other Expenses — detailed', 'Every cost entry, filter by type', '/reports/detailed?open=other-expenses'],
    ['L05', 'Expense Register', 'Every kind of cost, dated', '/reports/old?open=expense-register']] },
  { id: 'cash', title: 'Cash Flow', icon: Waves, accent: 'text-sky-700 bg-sky-50 border-sky-200', reports: [
    ['Q16', 'Company Money Summary', 'Bank, cash, dues, deposits, guarantees', '/reports?open=company/money-summary'],
    ['Q19', 'Where Money Went', 'Money out by purpose', '/reports?open=company/where-money-went'],
    ['Q20', 'Cashflow Simple', 'Opening + in − out = closing, account-wise', '/reports?open=company/cashflow'],
    ['F06', 'Cash Flow Statement', 'Operating, FD, loans and other flows', '/reports/advanced?open=financial/6']] },
];

export const ProfitReportsSection = () => <ReportLinksSection prefix="profit" eyebrow="Profit, Kharcha & Cash Flow" title="Company profit, expenses and money"
  note="profit ≠ cash · minus rows = reversals" groups={GROUPS} />;
