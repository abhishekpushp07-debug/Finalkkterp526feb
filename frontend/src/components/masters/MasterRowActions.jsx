// One Data Masters row: its History, and Delete behind the big Yes / No (owner rule 2026-12-01).
import React, { useState } from 'react';
import { Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { GlobalHistoryButton } from '../access/GlobalHistory';
import { ConfirmYesNo } from '../ConfirmYesNo';
import axios from '../../services/managedAxios';

export const MasterRowActions = ({ module, record, name, permission, canDelete, deletePath, lockedReason, onDeleted, testId }) => {
  const [ask, setAsk] = useState(false);
  const [busy, setBusy] = useState(false);
  const remove = async () => {
    setBusy(true);
    try {
      const res = await axios.delete(deletePath);
      toast.success(res.data?.message || 'Deleted');
      setAsk(false); onDeleted?.();
    } catch (e) { toast.error(e.response?.data?.detail || 'Delete failed'); setAsk(false); }
    finally { setBusy(false); }
  };
  return (
    <span className="inline-flex items-center gap-1" onClick={e => e.stopPropagation()} data-testid={`${testId}-actions`}>
      <GlobalHistoryButton module={module} recordId={record.id} testId={`${testId}-history`} />
      {canDelete && <Button size="icon" variant="ghost" data-access-permission={permission} aria-label={`Delete ${name}`} data-testid={`${testId}-delete`}
        onClick={e => { e.stopPropagation(); if (lockedReason) toast.error(lockedReason); else setAsk(true); }}><Trash2 className="w-4 h-4 text-rose-600" /></Button>}
      <ConfirmYesNo open={ask} busy={busy} title={`Delete ${name}?`} message="It will not come in new entries any more. Old entries keep its name and amounts. History keeps everything."
        yesLabel="Yes, delete" noLabel="No" onYes={remove} onNo={() => setAsk(false)} testId={`${testId}-confirm`} />
    </span>
  );
};
