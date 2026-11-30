// Settings > Security (Owner only): set the Emergency Lock code and Open code. They are never shown again.
import React, { useCallback, useEffect, useState } from 'react';
import { Loader2, LockKeyhole, LockKeyholeOpen, ShieldAlert } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import api from '../services/managedAxios';
import { Button } from '../components/ui/button';
import { PinField } from '../components/auth/PinField';
import { CodeBox, apiWords, when } from '../components/ownerApp/PhoneParts';
import { OwnerOnlyCard } from './AndroidAppPage';

const EMPTY = { lock: '', lock2: '', open: '', open2: '', current: '', pin: '' };
const EVENT_WORDS = { lock: 'Company locked', open: 'Company opened', codes_set: 'Codes set', codes_changed: 'Codes changed' };
const FACTS = [
  [LockKeyhole, 'Lock code · 6 digits', 'Type it in the PIN box of the sign-in screen. Company code and phone are not needed. Every screen of this company turns white, for everyone, and the Android app shows only its first picture.'],
  [LockKeyholeOpen, 'Open code · 10 digits', 'Type it in the same PIN box. The company opens and everyone signs in again with their own PIN. Nothing is deleted or changed while it is locked.'],
  [ShieldAlert, 'Keep the Open code safe', 'The codes are never shown again, to anyone. There is no other way to open the company from inside the app. If the Open code is lost, opening needs manual work outside the app.'],
];

export default function SecurityPage() {
  const { user } = useAuth();
  const owner = Boolean(user?.is_owner);
  const [state, setState] = useState(null);
  const [form, setForm] = useState(EMPTY);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const put = key => value => setForm(f => ({ ...f, [key]: value }));

  const load = useCallback(async () => {
    if (!owner) return;
    try { setState((await api.get('/api/security/emergency')).data); }
    catch (e) { setError(apiWords(e, 'Security could not be loaded.')); }
  }, [owner]);
  useEffect(() => { load(); }, [load]);

  if (!owner) return <OwnerOnlyCard words="Only the company owner can open Security." testId="security-owner-only" />;
  const changing = Boolean(state?.codes_set) && !state?.set_again;
  const ready = form.lock.length === 6 && form.lock2.length === 6 && form.open.length === 10 && form.open2.length === 10 && form.pin.length === 4 && (!changing || form.current.length === 10);

  const save = async e => {
    e.preventDefault();
    if (busy || !ready) return;
    if (form.lock !== form.lock2) { setError('The two Lock codes do not match. Enter them again.'); return; }
    if (form.open !== form.open2) { setError('The two Open codes do not match. Enter them again.'); return; }
    setBusy(true); setError('');
    try {
      const res = await api.post('/api/security/emergency/codes', { pin: form.pin, lock_code: form.lock, confirm_lock_code: form.lock2,
        open_code: form.open, confirm_open_code: form.open2, ...(changing ? { current_open_code: form.current } : {}) });
      setState(res.data); setForm(EMPTY); toast.success(res.data.message);
    } catch (err) { setError(apiWords(err, 'The codes could not be saved. Try again.')); setForm(f => ({ ...f, pin: '' })); load(); }
    finally { setBusy(false); }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-8 px-4 py-6 sm:px-6" data-testid="security-page">
      <header>
        <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">Owner only</p>
        <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="security-title">Security</h1>
        <p className="mt-1 max-w-2xl text-sm text-slate-500">Emergency Lock: one code closes the whole company in a moment, another opens it. Until both codes are set here, sign-in works exactly as it does today.</p>
      </header>

      <div className="grid gap-3 sm:grid-cols-3" data-testid="security-facts">
        {FACTS.map(([Icon, title, text]) => (
          <div key={title} className="rounded-2xl border border-slate-200 bg-white p-4">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-50 text-teal-700"><Icon className="h-4 w-4" /></span>
            <p className="mt-3 text-sm font-extrabold text-slate-900">{title}</p>
            <p className="mt-1 text-xs leading-relaxed text-slate-500">{text}</p>
          </div>))}
      </div>

      <form onSubmit={save} className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="security-form">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-extrabold text-slate-900">{changing ? 'Change both codes' : 'Set both codes'}</h2>
          <span className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${state?.codes_set && !state?.set_again ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'}`} data-testid="security-status">
            {!state ? '…' : state.set_again ? 'Set the codes again' : state.codes_set ? `Codes set · ${when(state.set_at)}` : 'Not set · Emergency Lock is off'}
          </span>
        </div>
        {state?.set_again && <p className="mt-3 rounded-xl bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-800" data-testid="security-set-again">The server&apos;s secret key was changed, so the old codes no longer work. Set both codes again.</p>}
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <CodeBox label="Lock code" value={form.lock} onChange={put('lock')} size={6} testId="security-lock-code" />
          <CodeBox label="Lock code, once more" value={form.lock2} onChange={put('lock2')} size={6} testId="security-lock-code-confirm" />
          <CodeBox label="Open code" value={form.open} onChange={put('open')} size={10} testId="security-open-code" />
          <CodeBox label="Open code, once more" value={form.open2} onChange={put('open2')} size={10} testId="security-open-code-confirm" />
          {changing && <CodeBox label="Open code in use now" value={form.current} onChange={put('current')} size={10} testId="security-current-open-code" />}
        </div>
        <div className="mt-4"><PinField label="Your own (Owner) PIN, to confirm" value={form.pin} onChange={put('pin')} testId="security-owner-pin" /></div>
        {error && <p role="alert" className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800" data-testid="security-error">{error}</p>}
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" disabled={busy || !ready} className="bg-teal-700 hover:bg-teal-800" data-testid="security-save">
            {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}{changing ? 'Change codes' : 'Save codes'}
          </Button>
          <p className="text-xs text-slate-500" data-testid="security-tries">If a code is already in use you will be asked to choose a different one: {state?.tries_left_today ?? 3} such {state?.tries_left_today === 1 ? 'try' : 'tries'} left today.</p>
        </div>
      </form>

      <section data-testid="security-events">
        <h2 className="mb-3 text-sm font-extrabold text-slate-900">Lock and Open history</h2>
        {!(state?.events || []).length
          ? <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-500" data-testid="security-events-empty">Nothing yet.</p>
          : <ul className="divide-y divide-slate-100 rounded-2xl border border-slate-200 bg-white">
            {state.events.map((ev, i) => (
              <li key={`${ev.at}-${i}`} className="flex items-center justify-between gap-3 px-4 py-3 text-sm" data-testid={`security-event-${i}`}>
                <span className={`font-bold ${ev.kind === 'lock' ? 'text-rose-700' : ev.kind === 'open' ? 'text-emerald-700' : 'text-slate-700'}`}>{EVENT_WORDS[ev.kind] || ev.kind}</span>
                <span className="text-slate-500">{when(ev.at)}</span>
              </li>))}
          </ul>}
        <p className="mt-2 text-xs text-slate-400">Shown only here, only to the Owner.</p>
      </section>
    </div>
  );
}
