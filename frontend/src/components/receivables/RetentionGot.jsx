import React, { useState } from 'react';
import { HandCoins } from 'lucide-react';
import { toast } from 'sonner';
import { receiptAPI } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { todayIST } from '../../utils/istDate';
import { ReceiptAction } from '../ReceiptAction';
import { pendingOf } from '../receipts/receiptMath';

// Owner 1K.2: "Retention mil gaya" on each retention line of Outstanding; same entry as the receipt page (goes to Checking).
export const RetentionGot = ({ bill, onSaved }) => {
  const { hasPermission } = useAuth();
  const [open, setOpen] = useState(null);
  if (!(bill.refundable > 0.004) || !(hasPermission('finance.receipt.create') || hasPermission('receipt_create'))) return null;
  const start = async e => {
    e.stopPropagation();
    try { const p = (await receiptAPI.position(bill.id)).data; setOpen({ events: p.events || [], pending: pendingOf(p) }); }
    catch (err) { toast.error(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Retention load nahi hui'); }
  };
  return <>
    <button type="button" onClick={start} data-testid={`retention-got-${bill.id}`}
      className="inline-flex items-center gap-1 rounded-full bg-emerald-700 px-2.5 py-1 text-[11px] font-bold text-white transition-colors hover:bg-emerald-800">
      <HandCoins size={12} />Retention mil gaya</button>
    {open && <span onClick={e => e.stopPropagation()}><ReceiptAction receipt={{ id: bill.id, receipt_date: bill.date, bank_account_id: '' }} action={{ mode: 'retention', earned: bill.retention_basis === 'earned' && bill.source_type === 'opening' }}
      asOf={todayIST()} events={open.events} pending={open.pending} onClose={() => setOpen(null)} onSaved={() => { toast.success('Retention darj hui, Checking me gayi'); onSaved?.(); }} /></span>}
  </>;
};
