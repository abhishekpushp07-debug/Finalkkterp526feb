import React, { useState } from 'react';
import { fmt } from '../positionParts';
import { AsOnNote, ModalHeader, ModalShell, SearchBar } from '../DrilldownShared';
import { ExportButtons, exportSummaryDetail, todayText } from '../reports/rangeExportKit';
import { BodyNote } from './insightModalKit';

const GRADIENT = ['#78350f', '#b45309', '#d97706'];
const LOOKS = [
  { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7)', accent: '#b45309', shadow: '180,83,9' },
  { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', accent: '#0d9488', shadow: '13,148,136' },
  { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe)', accent: '#2563eb', shadow: '37,99,235' },
  { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe)', accent: '#7c3aed', shadow: '124,58,237' },
];
const share = (a, b) => (b > 0 ? `${(a / b * 100).toFixed(1)}%` : '—');
const sumOf = (loans, key) => loans.reduce((s, l) => s + (l[key] || 0), 0);

const loanExport = (loans, no) => ({
  filename: 'loan_aggregate_report', title: `Loan Aggregate Report (KPI #${no})`, note: `Position as on ${todayText()}`,
  summary: {
    totals: [['Active loans', loans.length], ['Total principal', sumOf(loans, 'principal_amount')], ['Principal outstanding', sumOf(loans, 'principal_outstanding')], ['Interest due (unpaid)', sumOf(loans, 'interest_due_unpaid')]],
    head: ['Loan', 'Lender', 'Outstanding', 'Interest due', 'Next due date', 'Status'],
    rows: loans.map(l => [l.loan_name, l.lender_name, l.principal_outstanding, l.interest_due_unpaid, l.next_due_date || '', (l.status || '').toUpperCase()]),
  },
  detail: {
    head: ['Loan No.', 'Loan', 'Lender', 'Lender type', 'Start date', 'Rate % p.a.', 'Frequency', 'Principal', 'Disbursed', 'Outstanding', 'Interest accrued', 'Interest due', 'Interest paid', 'Next due date', 'Status'],
    rows: loans.map(l => [l.loan_no, l.loan_name, l.lender_name, l.lender_type, l.start_date, l.interest_rate, l.interest_frequency, l.principal_amount, l.principal_disbursed, l.principal_outstanding,
      l.total_interest_accrued, l.interest_due_unpaid, l.interest_paid_total, l.next_due_date || '', (l.status || '').toUpperCase()]),
  },
});

const Chip = ({ color, bg, border, children }) => <span style={{ fontSize: 12, fontWeight: 800, padding: '3px 10px', borderRadius: 20, background: bg, color, border: `1px solid ${border}`, whiteSpace: 'nowrap' }}>{children}</span>;

const LoanCard = ({ loan, look }) => {
  const due = loan.interest_due_unpaid > 0;
  const facts = [
    ['Loan No.', loan.loan_no, '#475569'], ['Lender', `${loan.lender_name} (${loan.lender_type})`, '#0f172a'], ['Start Date', loan.start_date, '#475569'],
    ['Interest Rate', `${loan.interest_rate}% p.a.`, look.accent], ['Frequency', loan.interest_frequency, '#475569'], ['Principal', fmt(loan.principal_amount), '#0f172a'],
    ['Mool liya', fmt(loan.principal_disbursed), '#2563eb'], ['Mool wapas', fmt(Math.max(0, (loan.principal_disbursed || 0) - (loan.principal_outstanding || 0))), '#475569'],
    ['Mool baaki', fmt(loan.principal_outstanding), '#dc2626'], ['Byaaj bana', fmt(loan.total_interest_accrued), look.accent],
    ['Byaaj diya (= kharcha)', fmt(loan.interest_paid_total), '#059669'], ['Byaaj baaki', fmt(loan.interest_due_unpaid), due ? '#dc2626' : '#059669'], ['Next Due Date', loan.next_due_date || '—', due ? '#dc2626' : '#475569'],
  ];
  const paidShare = share(loan.interest_paid_total, loan.total_interest_accrued);
  return (
    <div data-testid={`loan-card-${loan.loan_id}`} style={{ borderRadius: 18, background: look.bg, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: `3px solid rgba(${look.shadow},0.20)`, boxShadow: `0 4px 12px rgba(${look.shadow},0.10),0 8px 24px rgba(${look.shadow},0.07)`, overflow: 'hidden' }}>
      <div style={{ padding: '16px 18px 12px', borderBottom: `1px solid rgba(${look.shadow},0.12)`, display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
        <div style={{ minWidth: 0 }}>
          <p style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0, overflowWrap: 'anywhere' }}>{loan.loan_name}</p>
          <p style={{ fontSize: 13, color: '#64748b', margin: '3px 0 0' }}>{loan.lender_name} · {loan.interest_rate}% p.a. {loan.interest_frequency}</p>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 5, flexShrink: 0 }}>
          {due && <Chip color="#dc2626" bg="#fef2f2" border="#fecaca">INTEREST DUE</Chip>}
          <Chip color="#059669" bg="#f0fdf4" border="#bbf7d0">{loan.status?.toUpperCase()}</Chip>
        </div>
      </div>
      <div style={{ padding: '14px 18px', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(128px, 1fr))', gap: '14px 16px' }}>
        {facts.map(([label, value, color]) => (
          <div key={label}>
            <p style={{ fontSize: 12, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.07em', margin: '0 0 3px', fontWeight: 700 }}>{label}</p>
            <p style={{ fontSize: 14, fontWeight: 800, color, margin: 0, lineHeight: 1.3, overflowWrap: 'anywhere' }}>{value}</p>
          </div>
        ))}
      </div>
      {loan.total_interest_accrued > 0 && (
        <div style={{ padding: '0 18px 16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 5 }}>
            <p style={{ fontSize: 12, color: '#64748b', margin: 0 }}>Interest paid vs accrued</p><p style={{ fontSize: 12, fontWeight: 800, color: look.accent, margin: 0 }}>{paidShare}</p>
          </div>
          <div style={{ height: 6, borderRadius: 3, background: `rgba(${look.shadow},0.12)`, overflow: 'hidden' }}><div style={{ height: '100%', width: paidShare, borderRadius: 3, background: `linear-gradient(90deg,${look.accent},rgba(${look.shadow},0.6))`, transition: 'width 0.6s' }} /></div>
        </div>
      )}
    </div>
  );
};

// Loan Aggregate: every active loan with its position today.
export const LoanAggregateModal = ({ kpi, onClose }) => {
  const loans = kpi?.loan_summaries || [];
  const [search, setSearch] = useState('');
  const q = search.trim().toLowerCase();
  const filtered = loans.filter(l => !q || l.loan_name.toLowerCase().includes(q) || l.lender_name.toLowerCase().includes(q));
  const tiles = [['Total Loans', loans.length, '#fff'], ['Total Principal', fmt(sumOf(loans, 'principal_amount')), '#bfdbfe'], ['Outstanding', fmt(sumOf(loans, 'principal_outstanding')), '#fde68a'], ['Interest Due', fmt(sumOf(loans, 'interest_due_unpaid')), '#fecaca']];   // W-32: Total Principal = the Active Loans card

  return (
    <ModalShell onClose={onClose} testId="loan-aggregate-modal">
      <ModalHeader icon="🏦" title="Loan Aggregate Report" subtitle={`KPI #${kpi?.no} · ${filtered.length} active loan${filtered.length !== 1 ? 's' : ''}`} gradient={GRADIENT} onClose={onClose} closeTestId="modal-close-btn">
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10, marginBottom: 12 }}>
          {tiles.map(([label, value, color]) => (
            <div key={label} style={{ background: 'rgba(255,255,255,0.12)', borderRadius: 12, padding: '10px 14px', border: '1px solid rgba(255,255,255,0.16)' }}>
              <p style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.65)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: '0 0 4px' }}>{label}</p>
              <p style={{ fontSize: 20, fontWeight: 900, color, margin: 0 }}>{value}</p>
            </div>
          ))}
        </div>
        <AsOnNote testId="loan-aggregate-as-on" />
        <div style={{ display: 'flex' }}><SearchBar search={search} setSearch={setSearch} placeholder="Search loan or lender…" testId="loan-aggregate-search" /></div>
      </ModalHeader>
      <div className="dd-scroll dd-body">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
          <p data-testid="loan-aggregate-count" style={{ fontSize: 14, fontWeight: 700, color: '#92400e', margin: 0 }}>{filtered.length} loan{filtered.length !== 1 ? 's' : ''}</p>
          <ExportButtons testId="loan-aggregate-export" disabled={!filtered.length} onExport={format => exportSummaryDetail(format, loanExport(filtered, kpi?.no))} />
        </div>
        <p data-testid="loan-aggregate-kharcha-note" style={{ fontSize: 13, fontWeight: 700, color: '#9f1239', margin: '0 0 12px' }}>Kharcha sirf byaaj diya. Mool lena ya lautana kabhi kharcha nahi.</p>
        {filtered.length === 0 && <BodyNote testId="loan-aggregate-empty">No loans found</BodyNote>}
        <div className="dd-cards">{filtered.map((loan, i) => <LoanCard key={loan.loan_id} loan={loan} look={LOOKS[i % LOOKS.length]} />)}</div>
        <p style={{ textAlign: 'center', fontSize: 12, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '14px 0 4px', margin: 0 }}>Active loans · Loan Module v2</p>
      </div>
    </ModalShell>
  );
};
