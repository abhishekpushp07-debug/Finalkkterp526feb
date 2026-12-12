import React, { useState } from 'react';
import { Edit2, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { Button } from '../ui/button';
import { EditSlipDialog } from './EditSlipDialog';
import { editableSlip } from './SlipActions';

const why = s => (s.cancelled ? "Yeh slip cancel hai: 'Make again' se nayi banaiye."
  : s.bank_file_wait ? `Yeh slip Bank file ${s.bank_file_wait} me hai — wait.`
    : s.is_locked ? 'Slip locked hai. Pehle unlock kijiye.'
      : 'Yeh slip poori paid hai, isliye badli nahi jaati. Agle mahine ki slip me adjustment line se kijiye.');

// Edit slip from any salary list (Payroll Run result, auto-made slips, Salary Register): opens the slip as it is now; the save sends it to Checking again.
export const SlipEditButton = ({ slipId, testId, onDone, className = '' }) => {
  const [slip, setSlip] = useState(null);
  const [opening, setOpening] = useState(false);
  const open = async () => {
    setOpening(true);
    try {
      const fresh = (await api.get(`/api/salary-v2/slips/${slipId}`)).data.slip;
      if (editableSlip(fresh)) setSlip(fresh); else toast.error(why(fresh));
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Slip nahi khuli'); }
    finally { setOpening(false); }
  };
  const saved = async () => {
    setSlip(null);
    const fresh = await api.get(`/api/salary-v2/slips/${slipId}`).then(r => r.data.slip).catch(() => null);
    onDone?.(fresh);
  };
  // A click or key inside the button or its dialog never reaches the row under it (report rows open their source on a tap).
  return (
    <span className={`inline-flex ${className}`} onClick={e => e.stopPropagation()} onKeyDown={e => e.stopPropagation()}>
      <Button size="sm" variant="ghost" className="h-7 px-2 text-xs text-amber-700" onClick={open} disabled={opening}
        data-access-permission="finance.salary.edit" data-testid={testId}>
        {opening ? <Loader2 className="mr-1 h-3 w-3 animate-spin" /> : <Edit2 className="mr-1 h-3 w-3" />}Edit
      </Button>
      {slip && <EditSlipDialog api={api} slip={slip} onClose={() => setSlip(null)} onDone={saved} />}
    </span>
  );
};
