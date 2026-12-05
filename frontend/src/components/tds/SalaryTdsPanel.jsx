// "Salary TDS" tab of the TDS Register: slip-wise lines (staff, month, cut, deposited, to deposit), the deposits of the period,
// the "Deposit Salary TDS" button and, for the Owner / Super Admin, "Cancel deposit".
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { SortableTable } from '../reports/SortableTable';
import { inr } from '../reports/reportFormat';
import { SALARY_COLS, SALARY_DEPOSIT_COLS } from './tdsColumns';
import { DepositSalaryTdsButton, canCancelSalaryTds, canDepositSalaryTds } from './DepositSalaryTdsButton';
import { CancelSalaryTdsDialog } from './CancelSalaryTdsDialog';
import { EditSalaryTdsDialog } from './EditSalaryTdsDialog';
import { RejectedSalaryTds } from './RejectedSalaryTds';
import { salaryTdsApi } from '../../services/salaryTds';

export const SalaryTdsPanel = ({ data, onChanged }) => {
  const { user } = useAuth();
  const [cancelling, setCancelling] = useState(null);
  const [editing, setEditing] = useState(null);
  const [rejected, setRejected] = useState([]);
  const loadRejected = useCallback(() => { salaryTdsApi.rejected().then(setRejected).catch(() => setRejected([])); }, []);
  useEffect(() => { loadRejected(); }, [loadRejected, data]);
  const editColumn = useMemo(() => (canDepositSalaryTds(user) ? [{
    key: 'edit', label: '', total: false,
    render: r => (r.kind === 'Deposit' && !r.cancelled
      ? <button type="button" onClick={() => setEditing(r)} data-access-permission="operations.supplier_settlements.create" data-testid={`edit-salary-tds-${r.id}`}
        className="whitespace-nowrap rounded-full border border-slate-300 px-3 py-1 text-[11px] font-bold text-[#0B3B4A] transition-colors duration-150 hover:bg-slate-50">Edit</button> : null),
  }] : []), [user]);
  const depositColumns = useMemo(() => (canCancelSalaryTds(user) ? [...SALARY_DEPOSIT_COLS, ...editColumn, {
    key: 'cancel', label: '', total: false,
    render: r => (r.kind === 'Deposit' && !r.cancelled
      ? <button type="button" onClick={() => setCancelling(r)} data-access-permission="operations.supplier_settlements.create" data-testid={`cancel-salary-tds-${r.id}`}
        className="whitespace-nowrap rounded-full border border-red-200 px-3 py-1 text-[11px] font-bold text-red-700 transition-colors duration-150 hover:bg-red-50">Cancel deposit</button> : null),
  }] : [...SALARY_DEPOSIT_COLS, ...editColumn]), [user, editColumn]);
  return (
    <div className="space-y-5" data-testid="tds-salary-panel">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="max-w-2xl text-xs text-slate-500" data-testid="tds-salary-note">
          Staff ki slip par kata Salary TDS, salary mahine ke aakhri din se gina jaata hai. Period ke ant tak jama karna baaki:{' '}
          <b className="text-slate-800" data-testid="tds-salary-to-deposit">{inr(data.tiles.salary_to_deposit)}</b>
        </p>
        <DepositSalaryTdsButton onDone={onChanged} />
      </div>
      <SortableTable id="tds-salary" rows={data.from_salary} columns={SALARY_COLS} emptyText="Is period ki kisi slip par Salary TDS nahi kata." />
      <h3 className="pt-2 text-sm font-bold text-slate-800">Salary TDS deposits in this period (challan-wise)</h3>
      <SortableTable id="tds-salary-deposits" rows={data.salary_deposits} columns={depositColumns} emptyText="Is period me koi Salary TDS jama nahi hua." />
      <RejectedSalaryTds rows={rejected} onEdit={setEditing} />
      {editing && <EditSalaryTdsDialog deposit={editing} onClose={() => setEditing(null)} onDone={() => { setEditing(null); onChanged?.(); }} />}
      {cancelling && <CancelSalaryTdsDialog deposit={cancelling} onClose={() => setCancelling(null)} onDone={() => { setCancelling(null); onChanged?.(); }} />}
    </div>
  );
};
