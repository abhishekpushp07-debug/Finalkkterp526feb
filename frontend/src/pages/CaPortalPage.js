// The CA's secret link (/ca/<link>): type the access code, then read the Audit (CA) book. No SitePe account is involved.
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Gem, Loader2, Lock } from 'lucide-react';
import { CaDesk } from '../components/ca/CaDesk';
import { BAND } from '../components/ca/MasterBook';
import { SERIF } from '../components/universal/BookBlocks';
import { portalApi, portalSource, problem } from '../components/ca/caApi';

const AGAIN = 'Type the access code to open the book again.';

const CodeForm = ({ busy, error, onOpen }) => {
  const [code, setCode] = useState('');
  const submit = (e) => { e.preventDefault(); if (code.length === 6 && !busy) onOpen(code); };
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#101B3F] px-4 py-10" style={BAND} data-testid="ca-portal-gate">
      <form onSubmit={submit} className="w-full max-w-sm rounded-3xl bg-white px-6 py-8 shadow-2xl" data-testid="ca-portal-form">
        <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-[#9A7A32]"><Gem className="h-4 w-4 fill-[#6E9CF4] text-[#2A52C4]" />SitePe · Audit (CA)</p>
        <h1 className="mt-3 text-2xl font-bold tracking-tight text-slate-900" style={SERIF}>Open the audit book</h1>
        <p className="mt-2 text-sm text-slate-600">Type the 6-digit access code the company gave you with this link.</p>
        <label className="mt-6 block">
          <span className="mb-1 block text-xs font-bold text-slate-700">Access code</span>
          <input value={code} onChange={e => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} inputMode="numeric" autoComplete="one-time-code" autoFocus placeholder="••••••" data-testid="ca-portal-code"
            className="h-14 w-full rounded-xl border border-slate-300 bg-white text-center font-mono text-2xl font-bold tracking-[0.5em] text-slate-900 outline-none transition-colors focus:border-teal-600" />
        </label>
        {error && <p role="alert" className="mt-3 rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-800" data-testid="ca-portal-error">{error}</p>}
        <button type="submit" disabled={busy || code.length !== 6} data-testid="ca-portal-open"
          className="mt-5 flex h-12 w-full items-center justify-center gap-2 rounded-full bg-[#101B3F] text-sm font-bold text-white transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50">
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Lock className="h-4 w-4" />}Open the book
        </button>
        <p className="mt-4 text-center text-[11px] text-slate-500">Read-only. Nothing you do here can change the company's entries.</p>
      </form>
    </div>
  );
};

export default function CaPortalPage() {
  const { token } = useParams();
  const storeKey = `ca-session:${token}`;
  const [session, setSession] = useState(() => window.sessionStorage.getItem(storeKey) || '');
  const [desk, setDesk] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const close = useCallback((words = '') => {
    window.sessionStorage.removeItem(storeKey);
    setSession(''); setDesk(null); setError(words && !/^Open the link again/.test(words) ? words : AGAIN);
  }, [storeKey]);

  // A page reload keeps the session of this tab; the server says whether the link still works.
  useEffect(() => {
    if (!session || desk) return undefined;
    let live = true;
    portalApi.desk(session).then(d => live && setDesk(d)).catch(async (e) => { const words = await problem(e, ''); if (live) close(words); });
    return () => { live = false; };
  }, [session, desk, close]);

  const source = useMemo(() => (session ? portalSource(session, close) : null), [session, close]);
  const open = async (code) => {
    setBusy(true); setError('');
    try {
      const answer = await portalApi.open(token, code);
      window.sessionStorage.setItem(storeKey, answer.session);
      setDesk(answer); setSession(answer.session);
    } catch (e) { setError(await problem(e, 'The book could not be opened. Check your internet and try again.')); }
    finally { setBusy(false); }
  };

  if (!session) return <CodeForm busy={busy} error={error} onOpen={open} />;
  if (!desk) return <div className="flex min-h-screen items-center justify-center bg-slate-50" data-testid="ca-portal-loading"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div>;
  return <CaDesk source={source} desk={desk} onExit={() => close('')} exitLabel="Close" />;
}
