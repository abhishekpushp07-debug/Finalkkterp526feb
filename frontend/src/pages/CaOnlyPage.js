// What a CA's own sign-in opens instead of the app: only the Audit (CA) book, for the period and sites the Owner shared.
import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { CaDesk } from '../components/ca/CaDesk';
import { appSource, problem, shareApi } from '../components/ca/caApi';

export default function CaOnlyPage() {
  const { logout } = useAuth();
  const [desk, setDesk] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let live = true;
    shareApi.lens().then(d => live && setDesk({ ...d, label: d.name })).catch(async (e) => { const words = await problem(e, 'The audit book could not be opened. Please try again.'); if (live) setError(words); });
    return () => { live = false; };
  }, []);

  if (desk?.lens) return <CaDesk source={appSource} desk={desk} onExit={logout} exitLabel="Sign out" />;
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-50 px-4 text-center" data-testid="ca-only-wait">
      {error ? <p role="alert" className="max-w-md rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="ca-only-error">{error}</p> : <Loader2 className="h-6 w-6 animate-spin text-slate-400" />}
      {error && <button type="button" onClick={logout} data-testid="ca-only-signout" className="rounded-full border border-slate-300 bg-white px-4 py-2 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50">Sign out</button>}
    </div>
  );
}
