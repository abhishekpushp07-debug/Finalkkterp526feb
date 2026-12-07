import React from 'react';
import { formatCurrency } from '../../services/api';

// Phase 2.1c: lines shown beside a drilldown, counted their own way today — never part of its total.
export const DrillSideLines = ({ lines, testId = 'partb-drill-side-lines' }) => !lines?.length ? null : (
  <div className="border-t border-slate-200 bg-slate-50 px-4 py-3" data-testid={testId}>
    <p className="mb-2 text-[10px] font-extrabold uppercase tracking-wider text-slate-500">Saath mein, alag (is jod mein nahi)</p>
    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
      {lines.map((line, i) => (
        <div key={line.label} className="flex items-baseline justify-between rounded-lg border border-slate-200 bg-white px-3 py-2" data-testid={`${testId}-${i}`}>
          <span className="text-xs font-semibold text-slate-600">{line.label}</span>
          <span className="font-mono text-sm font-bold text-slate-800">{line.amount == null ? 'Not available' : formatCurrency(line.amount)}</span>
        </div>
      ))}
    </div>
  </div>
);
