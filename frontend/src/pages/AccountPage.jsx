// Settings > Account (everyone): sign out everywhere, and closing the account (Owner 2026-12-17, the same in the phone app).
import React, { useCallback, useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import api from '../services/managedAxios';
import { apiWords } from '../components/ownerApp/PhoneParts';
import { Alert, SignOutCard } from '../components/account/AccountParts';
import { CloseCompany, CloseMine } from '../components/account/CloseCards';
import { StaffAsks } from '../components/account/StaffAsks';
import { LookCard } from '../components/account/LookCard';

export default function AccountPage() {
  const { user } = useAuth();
  const owner = Boolean(user?.is_owner);
  const [state, setState] = useState(null), [error, setError] = useState('');
  const load = useCallback(async () => {
    try { setState((await api.get('/api/account/close')).data); } catch (e) { setError(apiWords(e, 'Account ki jaankari nahi aa saki.')); }
  }, []);
  useEffect(() => { load(); }, [load]);
  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-6 sm:px-6" data-testid="account-page">
      <header>
        <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700" data-testid="account-company">{state?.company ? `${state.company.name} · ${state.company.code}` : 'Account'}</p>
        <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="account-title">Account</h1>
        <p className="mt-1 max-w-2xl text-sm text-slate-500">{user?.name}: website aur SitePe phone app ka ek hi account. Jo yahan karenge wahi app me, aur app me kiya yahan.</p>
      </header>
      <Alert text={error} testId="account-error" />
      <LookCard />
      <SignOutCard />
      {state && (owner ? <CloseCompany state={state} onDone={setState} /> : <CloseMine state={state} onDone={setState} />)}
      {owner && <StaffAsks />}
    </div>
  );
}
