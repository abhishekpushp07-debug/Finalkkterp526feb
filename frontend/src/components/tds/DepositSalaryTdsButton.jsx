// The "Deposit Salary TDS" button (TDS Register and Salary Slips open the same box). Shown to whoever can deposit Individual TDS and can see Salary.
import React, { useState } from 'react';
import { Landmark } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { canPermission } from '../../services/pagePolicies';
import { Button } from '../ui/button';
import { DepositSalaryTdsDialog } from './DepositSalaryTdsDialog';

export const canDepositSalaryTds = user => canPermission(user, 'operations.supplier_settlements.create') && canPermission(user, 'finance.salary.view');
export const canCancelSalaryTds = user => !!user && !user.ca_only && (!!user.is_owner || !!user.is_super_admin);

export const DepositSalaryTdsButton = ({ month = '', onDone, className = '' }) => {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  if (!canDepositSalaryTds(user)) return null;
  return (
    <>
      <Button type="button" onClick={() => setOpen(true)} data-access-permission="operations.supplier_settlements.create" data-testid="deposit-salary-tds-open"
        className={`h-10 gap-2 rounded-full bg-[#0B3B4A] px-5 text-sm font-bold text-white transition-transform duration-150 hover:-translate-y-0.5 hover:bg-[#0d4a5c] ${className}`}>
        <Landmark className="h-4 w-4" />Deposit Salary TDS
      </Button>
      {open && <DepositSalaryTdsDialog month={month} onClose={() => setOpen(false)} onDone={() => { setOpen(false); onDone?.(); }} />}
    </>
  );
};
