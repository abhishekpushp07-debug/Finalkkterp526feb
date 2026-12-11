import React, { useState } from 'react';
import { ArrowLeftRight, Banknote, Clock, Shield, Stamp, TrendingDown } from 'lucide-react';
import { fmt } from '../positionParts';
import { DateRow, ModalHeader, ModalShell } from '../DrilldownShared';
import { ExportButtons, exportSummaryDetail } from '../reports/rangeExportKit';
import { BodyNote, Spinner, usePeriodKpi } from './insightModalKit';

// Heads of the total, in the server's order. The optional ones show only when they carry an amount.
const HEADS = [
  { no: '2', key: 'bills', label: 'Bills (Excl. Transfer)', sub: 'Site-to-site transfer bills excluded · all active sites', color: '#7c3aed', shadow: '124,58,237', bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe)', icon: '🧾' },
  { no: '2a', key: 'supplier_advance_in_total', optional: true, label: 'Advance to Supplier (Not Yet Adjusted)', sub: 'Supplier ko bill aur challan se zyada diya paisa · bill aane par yeh advance hat jata hai', color: '#4338ca', shadow: '67,56,202', bg: 'linear-gradient(145deg,#eef2ff,#e0e7ff)', icon: <Banknote size={22} color="#4338ca" /> },
  { no: '2b', key: 'transfer_kharcha', optional: true, label: 'Site Transfer Kharcha', sub: 'Chuni hui sites ke bahar ki site se aaya maal (net) · do chuni hui sites ke beech ka transfer barabar ho jata hai', color: '#9f1239', shadow: '159,18,57', bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6)', icon: <ArrowLeftRight size={22} color="#9f1239" /> },
  { no: '3', key: 'payments_non_supplier', label: 'Non-supplier payments', sub: 'Supplier ke alawa har individual ko payment (bank, cash, wallet; contractor / subcontractor bhi; Payment + TDS poori rakam) · supplier ka payment kharcha nahi', color: '#0891b2', shadow: '8,145,178', bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe)', icon: '💸' },
  { no: '3a', key: 'advance', optional: true, label: 'Staff Advance (Diya − Wapsi)', sub: 'Staff ko diya advance usi din kharcha · wapas aaya usi din minus · salary se kata hissa salary me pehle se kam', color: '#be185d', shadow: '190,24,93', bg: 'linear-gradient(145deg,#fdf2f8,#fce7f3)', icon: <Clock size={22} color="#be185d" /> },
  { no: '3b', key: 'pc', optional: true, label: 'PC', sub: 'PC entries of the sites (sirf total) · rejected entries excluded', color: '#57534e', shadow: '87,83,78', bg: 'linear-gradient(145deg,#fafaf9,#e7e5e4)', icon: <Stamp size={22} color="#57534e" /> },
  { no: '4', key: 'p2_commission', label: 'P2 Commission', sub: 'P2 deals ka commission · cancel hui deal ka minus bhi isi me', color: '#ca8a04', shadow: '202,138,4', bg: 'linear-gradient(145deg,#fefce8,#fef9c3)', icon: '🤝' },
  { no: '5', key: 'interest', label: 'Interest Paid (Byaaj Diya)', sub: 'Loan payment ka byaaj hissa · reversal / lender refund minus · mool kabhi kharcha nahi', color: '#b45309', shadow: '180,83,9', bg: 'linear-gradient(145deg,#fffbeb,#fef3c7)', icon: '🏦' },
  { no: '6', key: 'daily_kharch', label: 'Daily Kharch', sub: 'Daily expense entries · non-salary · all active sites', color: '#ea580c', shadow: '234,88,12', bg: 'linear-gradient(145deg,#fff7ed,#ffedd5)', icon: '📋' },
  { no: '7', key: 'wallet', label: 'Wallet Kharch (Category)', sub: 'Wallet ka category kharch · wallet se party ko diya paisa payment hai, yahan nahi', color: '#0d9488', shadow: '13,148,136', bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', icon: '👛' },
  { no: '8', key: 'salary', label: 'Salary Kharcha (Paid + TDS Jama)', sub: 'Is period me di gayi salary + Salary TDS jo Govt ko jama hua · bani (earned) salary sirf baaki hai, kharcha nahi', color: '#059669', shadow: '5,150,105', bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7)', icon: '👷' },
  { no: '8a', key: 'bg_charges', optional: true, label: 'BG Charges', sub: 'Bank guarantee charges in the period', color: '#2563eb', shadow: '37,99,235', bg: 'linear-gradient(145deg,#eff6ff,#dbeafe)', icon: <Shield size={22} color="#2563eb" /> },
  { no: '8b', key: 'fd_loss', optional: true, label: 'FD Principal Loss', sub: 'Principal lost on FD closure in the period', color: '#475569', shadow: '71,85,105', bg: 'linear-gradient(145deg,#f8fafc,#e2e8f0)', icon: <TrendingDown size={22} color="#475569" /> },
  { no: '9', key: 'govt_expense', label: 'Govt Expense (TDS+GST+Other)', color: '#dc2626', shadow: '220,38,38', bg: 'linear-gradient(145deg,#fef2f2,#fde8e8)', icon: '🏛️' },
];
const GRADIENT = ['#7f1d1d', '#dc2626', '#ef4444'];
const isAggregate = k => k.drilldown_type === 'expense_aggregate';

// Special Expense (Budget, typed by hand): its own column beside the total, never inside it.
const SpecialBlock = ({ eb }) => (
  <div data-testid="expense-aggregate-special" style={{ borderRadius: 16, background: 'linear-gradient(145deg,#fffbeb,#fef3c7)', border: '1.5px solid #fcd34d', padding: '16px 18px', marginTop: 12 }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
      <div style={{ minWidth: 0 }}>
        <p style={{ fontSize: 15, fontWeight: 800, color: '#78350f', margin: 0 }}>Special Expense (Budget, alag se)</p>
        <p style={{ fontSize: 12, color: '#92400e', margin: '3px 0 0' }}>Budget page par haath se dala kharcha. Total Expense mein nahi juda.</p>
      </div>
      <p data-testid="expense-aggregate-special-value" style={{ fontSize: 19, fontWeight: 900, color: '#b45309', margin: 0, fontVariantNumeric: 'tabular-nums' }}>{fmt(eb.special_expense)}</p>
    </div>
    {(eb.special_heads || []).length > 0 && (
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 10 }}>
        {eb.special_heads.map(h => <span key={h.category_id} style={{ fontSize: 13, fontWeight: 700, padding: '4px 12px', borderRadius: 999, background: '#fde68a', color: '#78350f' }}>{h.name}: {fmt(h.amount)}</span>)}
      </div>
    )}
    <p data-testid="expense-aggregate-with-special" style={{ fontSize: 14, fontWeight: 800, color: '#78350f', margin: '12px 0 0' }}>Total Expense + Special Expense = {fmt(eb.total_with_special)}</p>
  </div>
);

const HeadCard = ({ head, pct }) => (
  <div data-testid={`expense-head-${head.key}`} style={{ borderRadius: 16, background: head.bg, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderLeft: '1px solid rgba(255,255,255,0.7)', borderRight: '1px solid rgba(255,255,255,0.3)', borderBottom: `3px solid rgba(${head.shadow},0.18)`, boxShadow: `0 4px 10px rgba(${head.shadow},0.09),0 1px 0 rgba(255,255,255,0.9) inset`, padding: '16px 18px' }}>
    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, marginBottom: 12 }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12, minWidth: 0 }}>
        <span style={{ fontSize: 22, display: 'inline-flex', lineHeight: 1.2 }}>{head.icon}</span>
        <div style={{ minWidth: 0 }}>
          <p style={{ fontSize: 15, fontWeight: 800, color: '#0f172a', margin: 0 }}>{head.no}. {head.label}</p>
          <p style={{ fontSize: 12, color: '#64748b', margin: '3px 0 0', lineHeight: 1.45 }}>{head.sub}</p>
        </div>
      </div>
      <div style={{ textAlign: 'right', flexShrink: 0 }}>
        <p data-testid={`expense-head-${head.key}-value`} style={{ fontSize: 19, fontWeight: 900, color: head.color, margin: 0, letterSpacing: '-0.01em', fontVariantNumeric: 'tabular-nums' }}>{fmt(head.value)}</p>
        <p style={{ fontSize: 12, color: '#64748b', margin: '3px 0 0' }}>{pct}% of total</p>
      </div>
    </div>
    <div style={{ height: 6, borderRadius: 3, background: `rgba(${head.shadow},0.10)`, overflow: 'hidden' }}>
      <div style={{ height: '100%', width: `${Math.max(0, Math.min(100, parseFloat(pct)))}%`, borderRadius: 3, background: `linear-gradient(90deg,${head.color},rgba(${head.shadow},0.5))`, transition: 'width 0.7s' }} />
    </div>
  </div>
);

// Aggregate All Expense: every expense head of the period, adding up to Total Expense.
export const ExpenseAggregateModal = ({ kpi, onClose }) => {
  const base = kpi?.expense_breakdown?.period || {};
  const [dateFrom, setDateFrom] = useState(base.from || '');
  const [dateTo, setDateTo] = useState(base.to || '');
  const same = dateFrom === base.from && dateTo === base.to;
  const badRange = !dateFrom || !dateTo || dateFrom > dateTo;
  const fetched = usePeriodKpi(isAggregate, dateFrom, dateTo, same || badRange);
  const eb = badRange ? null : (same ? kpi : fetched.kpi)?.expense_breakdown;
  const total = eb?.total || 0;
  const pct = v => (total > 0 ? (v / total * 100).toFixed(1) : '0.0');
  const govtSub = `Govt TDS: ${fmt(eb?.govt_expense_tds || 0)} · GST: ${fmt(eb?.govt_expense_gst || 0)} · Other: ${fmt(eb?.govt_expense_other || 0)} · Retention excluded`;
  const heads = HEADS.map(h => ({ ...h, sub: h.sub || govtSub, value: eb?.[h.key] || 0 })).filter(h => !h.optional || h.value);
  const sum = heads.reduce((s, h) => s + h.value, 0);
  const matches = Math.abs(sum - total) < 1;

  const hasSpecial = eb?.special_expense !== undefined;
  const specialHeads = hasSpecial ? eb.special_heads || [] : [];
  const exportFile = format => {
    const rows = [
      ...heads.flatMap(h => [[h.no, h.label, h.sub, h.value, `${pct(h.value)}%`],
        ...(h.key === 'govt_expense' ? [['Govt TDS deduction', eb.govt_expense_tds], ['GST deduction', eb.govt_expense_gst], ['Other deductions', eb.govt_expense_other]].map(([label, value]) => ['', `   ${label}`, 'Part of Govt Expense', value || 0, '']) : [])]),
      ['1', 'TOTAL EXPENSE', 'Sum of all heads above', total, '100%'],
      ...(eb.supplier_payments_excl > 0 ? [['', 'Supplier Payments (info only)', 'Not in total: already counted in Bills', eb.supplier_payments_excl, '']] : []),
    ].map(r => [...r, '']);
    // Special Expense stays in its own last column; it is never part of Total Expense.
    const specialRows = hasSpecial ? [...specialHeads.map(h => ['S', h.name, 'Special Expense (Budget, haath se)', '', '', h.amount]),
      ['S', 'SPECIAL EXPENSE TOTAL', 'Total Expense mein nahi juda', '', '', eb.special_expense], ['', 'TOTAL EXPENSE + SPECIAL EXPENSE', 'Sirf dekhne ke liye', eb.total_with_special, '', '']] : [];
    return exportSummaryDetail(format, {
      filename: `aggregate_expense_${dateFrom}_to_${dateTo}`, title: `Aggregate All Expense (KPI #${kpi?.no})`, period: `${dateFrom} to ${dateTo}`,
      summary: { totals: [['Total Expense', total], ...(hasSpecial ? [['Special Expense (alag se)', eb.special_expense], ['Total with Special Expense', eb.total_with_special]] : []), ['Expense heads', heads.length], ['Check', matches ? 'Sum of heads matches total' : 'Sum of heads does not match total']],
        head: ['No', 'Expense head', 'Amount', '% of total', 'Special Expense (alag)'],
        rows: [...heads.map(h => [h.no, h.label, h.value, `${pct(h.value)}%`, '']), ...specialHeads.map(h => ['S', h.name, '', '', h.amount]), ['1', 'TOTAL EXPENSE', total, '100%', hasSpecial ? eb.special_expense : '']],
        bold: new Set([heads.length + specialHeads.length]) },
      detail: { head: ['No', 'Expense head', 'What is counted', 'Amount', '% of total', 'Special Expense (alag)'], rows: [...rows, ...specialRows], bold: new Set([rows.findIndex(r => r[1] === 'TOTAL EXPENSE'), ...(hasSpecial ? [rows.length + specialRows.length - 2] : [])]) },
    });
  };

  return (
    <ModalShell onClose={onClose} testId="expense-aggregate-modal">
      <ModalHeader icon="📊" title="Aggregate All Expense" subtitle={`KPI #${kpi?.no} · ${dateFrom} → ${dateTo}`} subtitleTestId="expense-aggregate-period" gradient={GRADIENT} onClose={onClose} closeTestId="modal-close-btn">
        <DateRow dateFrom={dateFrom} dateTo={dateTo} setDateFrom={setDateFrom} setDateTo={setDateTo} updating={fetched.loading && !!eb} />
        <div style={{ background: 'rgba(255,255,255,0.12)', borderRadius: 14, padding: '14px 18px', border: '1px solid rgba(255,255,255,0.2)' }}>
          <p style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.7)', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px' }}>1. Total Expense (Sum of 2 to 9)</p>
          <p data-testid="expense-aggregate-total" style={{ fontSize: 32, fontWeight: 900, color: '#fff', margin: 0, letterSpacing: '-0.02em', fontVariantNumeric: 'tabular-nums' }}>{eb ? fmt(total) : '—'}</p>
          <p style={{ fontSize: 12, color: 'rgba(255,255,255,0.6)', margin: '4px 0 0' }}>Bills + Payments + P2 + Interest + Kharch + Wallet + Salary + Govt Expense</p>
        </div>
      </ModalHeader>
      <div className="dd-scroll dd-body">
        {badRange && <BodyNote testId="expense-aggregate-range-error" color="#b45309">From taarikh, To taarikh se pehle honi chahiye.</BodyNote>}
        {fetched.loading && !eb && <Spinner color="#dc2626" testId="expense-aggregate-loading" />}
        {!badRange && !fetched.loading && !eb && <BodyNote testId="expense-aggregate-error" color="#dc2626">Is period ka data load nahi hua. Taarikh badal kar dobara dekhiye.</BodyNote>}
        {eb && <>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
            <p data-testid="expense-aggregate-count" style={{ fontSize: 14, fontWeight: 700, color: '#475569', margin: 0 }}>{heads.length} expense heads</p>
            <ExportButtons testId="expense-aggregate-export" disabled={fetched.loading} onExport={exportFile} />
          </div>
          <div className="dd-cards">{heads.map(head => <HeadCard key={head.key} head={head} pct={pct(head.value)} />)}</div>
          <div style={{ borderRadius: 16, background: '#0f172a', padding: '16px 18px', border: '2px solid #1e293b', marginTop: 12 }}>
            <p style={{ fontSize: 12, color: 'rgba(255,255,255,0.55)', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 8px' }}>Reconciliation Check</p>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
              <p style={{ fontSize: 15, color: 'rgba(255,255,255,0.75)', margin: 0, fontFamily: 'monospace' }}>Sum(2→9) = {fmt(sum)}</p>
              <span data-testid="expense-aggregate-check" style={{ fontSize: 13, fontWeight: 800, padding: '5px 14px', borderRadius: 20, background: matches ? 'rgba(5,150,105,0.2)' : 'rgba(220,38,38,0.2)', color: matches ? '#34d399' : '#f87171' }}>
                {matches ? 'MATCHES TOTAL' : 'MISMATCH'}
              </span>
            </div>
          </div>
          {hasSpecial && <SpecialBlock eb={eb} />}
          {(eb.supplier_payments_excl || 0) > 0 && (
            <div data-testid="expense-aggregate-supplier-info" style={{ borderRadius: 16, background: 'linear-gradient(145deg,#f8fafc,#f1f5f9)', border: '1.5px dashed #cbd5e1', padding: '14px 18px', marginTop: 12, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
              <div>
                <p style={{ fontSize: 15, fontWeight: 800, color: '#475569', margin: 0 }}>Supplier Payments (Info Only)</p>
                <p style={{ fontSize: 12, color: '#64748b', margin: '3px 0 0' }}>Excluded from Total — already counted in Bills</p>
              </div>
              <p style={{ fontSize: 18, fontWeight: 900, color: '#64748b', margin: 0 }}>{fmt(eb.supplier_payments_excl)}</p>
            </div>
          )}
          <p style={{ textAlign: 'center', fontSize: 12, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '14px 0 4px', margin: 0 }}>All active sites · {dateFrom} – {dateTo}</p>
        </>}
      </div>
    </ModalShell>
  );
};
