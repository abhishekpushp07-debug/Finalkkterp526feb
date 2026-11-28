import React, { useEffect, useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import { ledgerAPI } from '../../services/api';
import { isSettlementParty } from '../ledger/settlementParty';
import { rupees } from './TdsChip';

// Information only: TDS already cut on this party's bills and not yet deposited goes through the bill's "Deposit TDS".
export const BillTdsNote = ({ partyId, partyType }) => {
  const [due, setDue] = useState(0);
  useEffect(() => {
    let alive = true;
    setDue(0);
    if (!partyId || !isSettlementParty(partyType)) return undefined;
    ledgerAPI.getPartyLedger(partyId, { page_size: 1 })
      .then(r => alive && setDue(Number(r.data?.summary?.withholding_due) || 0))
      .catch(() => {});
    return () => { alive = false; };
  }, [partyId, partyType]);
  if (due <= 0) return null;
  return (
    <div className="mt-4 flex items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" data-testid="bill-tds-note">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <span>Is party ke bill par {rupees(due)} Individual TDS pehle se kata hai, Govt me jama karna baaki. Woh bill page ke 'Deposit Individual TDS' se jama hota hai; yahan Individual TDS kaatne se do baar katega.</span>
    </div>
  );
};
