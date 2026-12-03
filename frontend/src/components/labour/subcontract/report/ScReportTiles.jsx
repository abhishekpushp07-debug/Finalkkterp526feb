import React from 'react';
import { formatCurrency } from '../../../../services/api';
import { SumTile } from '../../../budget/budgetKit';
import { ledgerTotals, thekaTotals } from './scReportKit';

// Top line of what is on screen: theka money first, then the contractors' own ledger position.
export const ScReportTiles = ({ contractors, period }) => {
  const thekas = contractors.flatMap(c => c.thekas);
  const t = thekaTotals(thekas);
  const l = ledgerTotals(contractors);
  const span = period.from ? `${period.from} se ${period.to}` : `Shuru se ${period.to} tak`;
  return (
    <div className="space-y-3" data-testid="sc-report-tiles">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <SumTile label="Subcontract ki kimat" value={formatCurrency(t.kimat)} sub={`${thekas.length} subcontracts · ${contractors.length} subcontractor`} testId="sc-report-kimat" />
        <SumTile label="Bill (net)" value={formatCurrency(t.bill_net)} tone="teal" sub={`Kaam + Fixed ${formatCurrency(t.billed_gross)} · ${span}`} testId="sc-report-bill" />
        <SumTile label="Retention roka" value={formatCurrency(t.retention_held)} tone="amber" sub={`${period.to} tak · abhi dena nahi`} testId="sc-report-retention" />
        <SumTile label="Baaki (kimat − ab tak bill)" value={formatCurrency(t.baaki)} tone="green" sub={`Bina-bill entries ${formatCurrency(t.unbilled)} (${t.unbilled_count})`} testId="sc-report-baaki" />
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <SumTile label="Katauti" value={formatCurrency(t.katauti)} sub={`GST ${formatCurrency(t.gst)}`} testId="sc-report-katauti" />
        <SumTile label="Subcontractor paid" value={formatCurrency(l.paid)} sub={`${span} · ledger se`} testId="sc-report-paid" />
        <SumTile label="Payable now" value={formatCurrency(l.payable_now)} tone="red" sub={`Advance ${formatCurrency(l.advance)}`} testId="sc-report-payable" />
        <SumTile label="Subcontractor balance" value={formatCurrency(l.balance)} sub={`Sab bills ${formatCurrency(l.billed)} · ${period.to} tak`} testId="sc-report-balance" />
      </div>
    </div>
  );
};
