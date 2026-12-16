import React, { useState } from 'react';
import { Ban } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import { useFinancialSave, financialError } from '../../hooks/useFinancialSave';
import { formatDate } from '../../services/api';
import { formatReportMoney as money } from '../../services/reportMoney';
import { todayIST } from '../../utils/istDate';

// A collection is cancelled by a dated minus entry, and that entry goes to Checking. A Rejected one is fixed by Edit, not cancelled.
export const CollectionCancel = ({ receipt, cancelRejected, onDone }) => {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ date: '', reason: '' });
  const [saving, setSaving] = useState(false);
  const save = useFinancialSave();

  const openCancel = () => { setForm({ date: [todayIST(), receipt.receipt_date].sort().at(-1), reason: '' }); setOpen(true); };
  const cancelCollection = async (e) => {
    e.preventDefault();
    if (form.reason.trim().length < 3) { toast.error('Cancel karne ki wajah likhiye'); return; }
    if (saving) return;
    setSaving(true);
    try {
      await save(`/api/p2/receipts/${receipt.id}/cancel`, { action: 'cancel_collection', date: form.date, reason: form.reason.trim() });
      toast.success('Collection cancel ho gayi; minus entry Checking me gayi');
      setOpen(false);
      onDone();
    } catch (err) { toast.error(financialError(err, 'Collection cancel nahi ho payi')); }
    finally { setSaving(false); }
  };

  if (receipt.reverses_receipt_id) return <span className="text-xs font-semibold text-red-700" data-testid={`p2-receipt-cancel-entry-${receipt.id}`}>Cancel entry: {receipt.reverses_receipt_no}{receipt.checked_status === 'rejected' ? ' · Rejected (counts nowhere)' : ''}</span>;
  if (receipt.reversal_date) return <span className="text-xs font-semibold text-slate-500" data-testid={`p2-receipt-cancelled-${receipt.id}`}>Cancelled {formatDate(receipt.reversal_date)}</span>;
  if (receipt.checked_status === 'rejected') return <span className="text-xs font-semibold text-red-700" data-testid={`p2-receipt-rejected-${receipt.id}`}>Rejected: cancel nahi, Edit kariye</span>;
  if (cancelRejected) return <span className="text-xs font-semibold text-amber-800" data-testid={`p2-receipt-cancel-rejected-${receipt.id}`}>Cancel Rejected: cancel entry Edit kariye</span>;
  return (
    <>
      <Button type="button" variant="outline" size="sm" onClick={openCancel} className="h-8 border-red-200 text-red-600 hover:bg-red-50" data-testid={`p2-receipt-cancel-btn-${receipt.id}`}>
        <Ban className="mr-1 h-3.5 w-3.5" />Cancel
      </Button>
      <ReportModal open={open} onClose={() => setOpen(false)} title="Collection cancel" subtitle={`${receipt.receipt_no} · ${money(receipt.amount_received)}`}
        palette={PALETTE[3]} size="sm" testId="p2-collection-cancel-modal">
        <form onSubmit={cancelCollection} className="space-y-4" data-testid="p2-collection-cancel-form">
          <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900" data-testid="p2-collection-cancel-note">
            Purani entry jyon-ki-tyon rahegi. Isi rakam ki minus entry banegi, paisa usi {receipt.mode === 'cash' ? 'cash wallet' : 'bank'} se kam hoga, aur woh entry Checking me jayegi.
          </p>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Cancel ki tareekh *</label>
            <Input required type="date" entry min={receipt.receipt_date} value={form.date} onChange={e => setForm(f => ({ ...f, date: e.target.value }))} data-testid="p2-collection-cancel-date" />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Wajah *</label>
            <Input required minLength={3} maxLength={500} value={form.reason} placeholder="Jaise: rakam galat likhi gayi" onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} data-testid="p2-collection-cancel-reason" />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="outline" disabled={saving} onClick={() => setOpen(false)} data-testid="p2-collection-cancel-dismiss">Rehne do</Button>
            <Button type="submit" disabled={saving} className="bg-red-600 hover:bg-red-700" data-testid="p2-collection-cancel-submit">{saving ? 'Saving…' : 'Collection cancel karo'}</Button>
          </div>
        </form>
      </ReportModal>
    </>
  );
};
