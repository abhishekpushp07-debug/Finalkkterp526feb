// Settings > Account (Owner): staff asks to close their accounts. Approve = that account closes now; the Owner's own PIN confirms.
import React, { useCallback, useEffect, useState } from 'react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { Button } from '../ui/button';
import { PinField } from '../auth/PinField';
import { apiWords, when } from '../ownerApp/PhoneParts';
import { Alert, Card } from './AccountParts';

const Row = ({ ask, i, pin, busy, onDecide }) => (
  <li className="flex flex-wrap items-center justify-between gap-3 px-4 py-3" data-testid={`account-staff-ask-${i}`}>
    <div>
      <p className="text-sm font-bold text-slate-900" data-testid={`account-staff-ask-${i}-name`}>{ask.user_name || 'Staff'}</p>
      <p className="text-xs text-slate-500">{when(ask.asked_at)}{ask.asked_via === 'app' ? ' · app se' : ''}{ask.reason ? ` · "${ask.reason}"` : ''}</p>
    </div>
    <div className="flex gap-2">
      <Button variant="outline" disabled={busy || pin.length !== 4} onClick={() => onDecide(ask, 'decline')} data-testid={`account-staff-ask-${i}-decline`}>Mana karo</Button>
      <Button disabled={busy || pin.length !== 4} onClick={() => onDecide(ask, 'approve')} className="bg-rose-700 hover:bg-rose-800" data-testid={`account-staff-ask-${i}-approve`}>Manzoor, band karo</Button>
    </div>
  </li>
);

export const StaffAsks = () => {
  const [asks, setAsks] = useState(null);
  const [pin, setPin] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    try { setAsks((await api.get('/api/account/close/requests')).data.asks); } catch (err) { setError(apiWords(err, 'Maang nahi aa saki.')); }
  }, []);
  useEffect(() => { load(); }, [load]);
  const decide = async (ask, verdict) => {
    setBusy(true); setError('');
    try {
      setAsks((await api.post(`/api/account/close/requests/${ask.id}/${verdict}`, { pin })).data.asks);
      toast.success(verdict === 'approve' ? `${ask.user_name} ka account band ho gaya.` : 'Maang mana ho gayi.');
    } catch (err) { setError(apiWords(err, 'Abhi nahi ho saka.')); } finally { setBusy(false); setPin(''); }
  };
  return (
    <Card title="Staff ki account band karne ki maang" testId="account-staff-asks"
      words="Manzoor karte hi us vyakti ka account band: sign in nahi, har session aur juda phone band. Unki entries hisaab me rehti hain.">
      {!asks?.length
        ? <p className="rounded-xl border border-dashed border-slate-300 px-4 py-6 text-center text-sm text-slate-500" data-testid="account-staff-asks-empty">{asks ? 'Koi maang nahi.' : '…'}</p>
        : <>
          <PinField label="Apna (Owner) PIN, manzoor / mana karne ke liye" value={pin} onChange={setPin} testId="account-staff-asks-pin" />
          <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200">
            {asks.map((ask, i) => <Row key={ask.id} ask={ask} i={i} pin={pin} busy={busy} onDecide={decide} />)}
          </ul>
        </>}
      <Alert text={error} testId="account-staff-asks-error" />
    </Card>);
};
