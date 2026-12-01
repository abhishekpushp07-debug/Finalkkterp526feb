// FD / BG Delete: first the reason, then the big Yes / No. The entry leaves every list and total but stays in history.
import React, { useEffect, useState } from 'react';
import { ReportModal, ReportModalBtn } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import { ConfirmYesNo } from '../ConfirmYesNo';

export const DeleteWithReason = ({ open, what, name, onClose, onDelete, testId }) => {
  const [reason, setReason] = useState('');
  const [ask, setAsk] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setReason(''); setAsk(false); setBusy(false); } }, [open]);
  const ready = reason.trim().length >= 3;
  const yes = async () => {
    setBusy(true);
    const done = await onDelete(reason.trim());
    setBusy(false); setAsk(false);
    if (done) onClose();
  };
  return (
    <>
      <ReportModal open={open} onClose={onClose} title={`Delete ${what} ${name || ''}`} subtitle="It leaves every list and total, but stays in history and goes to Checking"
        palette={PALETTE[4]} size="sm" testId={testId}
        footer={<>
          <ReportModalBtn label="Cancel" variant="secondary" palette={PALETTE[4]} onClick={onClose} testId={`${testId}-cancel`} />
          <ReportModalBtn label="Delete" variant="primary" palette={PALETTE[4]} disabled={!ready} onClick={() => setAsk(true)} testId={`${testId}-next`} />
        </>}>
        <label className="block text-xs text-slate-500 mb-1" htmlFor={`${testId}-reason`}>Reason for delete *</label>
        <textarea id={`${testId}-reason`} value={reason} onChange={e => setReason(e.target.value)} rows={3} maxLength={500}
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-rose-500" placeholder="Why is this entry being deleted?" data-testid={`${testId}-reason`} />
        {!ready && <p className="mt-1 text-[11px] text-slate-400">Write at least 3 letters.</p>}
      </ReportModal>
      <ConfirmYesNo open={open && ask} busy={busy} title={`Delete ${what} ${name || ''}?`}
        message={`Reason: ${reason.trim()}. It leaves every list and total. It stays in history and goes to Checking.`}
        yesLabel="Yes, delete" noLabel="No" onYes={yes} onNo={() => setAsk(false)} testId={`${testId}-confirm`} />
    </>
  );
};
