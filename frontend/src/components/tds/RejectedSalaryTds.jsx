// Rejected Salary TDS deposits / cancels: they count nowhere (the register and its totals leave them out); listed here only to Edit.
import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { inr } from '../reports/reportFormat';
import { canCancelSalaryTds, canDepositSalaryTds } from './DepositSalaryTdsButton';

export const RejectedSalaryTds = ({ rows, onEdit }) => {
  const { user } = useAuth();
  if (!rows?.length) return null;
  const may = r => (r.kind === 'Cancel' ? canCancelSalaryTds(user) : canDepositSalaryTds(user));
  return (
    <section className="rounded-2xl border border-red-200 bg-red-50/60 p-4" data-testid="salary-tds-rejected-box">
      <h3 className="text-sm font-bold text-red-800">Rejected — hisaab me nahi gine jaate</h3>
      <p className="mt-1 text-xs text-red-700">Inki rakam bank, TDS baaki aur register me nahi judti. Sudhaar ke liye Edit kariye; Edit ke baad yeh dobara Checking me jayenge.</p>
      <ul className="mt-3 divide-y divide-red-100">
        {rows.map(r => (
          <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-2 text-sm" data-testid={`salary-tds-rejected-${r.id}`}>
            <span className="min-w-0 text-slate-800">
              <b>{r.deposit_no}</b> · {r.kind === 'Cancel' ? `Cancel of ${r.reverses_deposit_no}` : 'Deposit'} · {r.date} · {r.staff}
              {r.rejected_reason && <span className="block text-xs text-red-700">Reject reason: {r.rejected_reason}</span>}
            </span>
            <span className="flex items-center gap-3">
              <b className="tabular-nums text-slate-500 line-through" data-testid={`salary-tds-rejected-amount-${r.id}`}>{inr(Math.abs(r.amount))}</b>
              {may(r) && <button type="button" onClick={() => onEdit(r)} data-access-permission="operations.supplier_settlements.create" data-testid={`salary-tds-rejected-edit-${r.id}`}
                className="rounded-full border border-red-300 bg-white px-3 py-1 text-[11px] font-bold text-red-800 transition-colors duration-150 hover:bg-red-100">Edit</button>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
};
