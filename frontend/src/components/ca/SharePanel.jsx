// Share with CA (Owner and Super Admin): the company's tax identity, secret links with an access code, and the CA's own sign-in.
import React, { useCallback, useEffect, useState } from 'react';
import { KeyRound, Link2, Loader2, Power, RefreshCw, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import { ResetPinDialog } from '../auth/ResetPinDialog';
import { fmt } from '../universal/bookFormat';
import { problem, shareApi } from './caApi';
import { CARD, CardHead, FreshSecret, GHOST, NewLinkForm, NewLoginForm, ScopeFields, SOLID, TaxCard } from './ShareForms';

const STATES = {
  on: ['Working', 'border-emerald-300 bg-emerald-50 text-emerald-800'], off: ['Switched off', 'border-slate-300 bg-slate-100 text-slate-600'],
  locked: ['Locked: wrong codes', 'border-red-300 bg-red-50 text-red-700'], expired: ['Expired', 'border-amber-300 bg-amber-50 text-amber-800'],
};
const Badge = ({ state, testId }) => <span className={`inline-flex whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${STATES[state][1]}`} data-testid={testId}>{STATES[state][0]}</span>;
const shared = (row, names) => `${fmt(row.date_from, 'date')} to ${fmt(row.date_to, 'date')} · ${row.site_ids.length ? row.site_ids.map(id => names[id] || 'a site').join(', ') : 'All sites'} · ${row.download ? 'view and download' : 'view only'}`;
const stamp = text => (text ? new Date(text).toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : 'never');

const LinkRow = ({ row, names, busy, onSwitch, onRenew }) => (
  <li className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 px-4 py-3" data-testid={`ca-link-${row.id}`}>
    <div className="min-w-0">
      <p className="flex flex-wrap items-center gap-2 text-sm font-bold text-slate-900"><span data-testid={`ca-link-name-${row.id}`}>{row.label}</span><Badge state={row.state} testId={`ca-link-state-${row.id}`} /></p>
      <p className="mt-0.5 text-xs text-slate-600">{shared(row, names)}</p>
      <p className="mt-0.5 text-[11px] text-slate-500" data-testid={`ca-link-use-${row.id}`}>Works till {fmt(row.expires_on, 'date')} · opened {row.opens} times · {row.downloads} downloads · last opened {stamp(row.last_opened_at)}</p>
    </div>
    <div className="flex flex-wrap gap-2">
      <button type="button" disabled={busy} onClick={() => onSwitch(row, row.state !== 'on')} data-testid={`ca-link-switch-${row.id}`} className={GHOST}><Power className="h-3.5 w-3.5" />{row.state === 'on' ? 'Switch off' : 'Switch on'}</button>
      <button type="button" disabled={busy} onClick={() => onRenew(row)} data-testid={`ca-link-renew-${row.id}`} className={GHOST}><RefreshCw className="h-3.5 w-3.5" />New link and code</button>
    </div>
  </li>
);

const LoginRow = ({ row, names, sites, busy, onSave, onResetPin }) => {
  const [edit, setEdit] = useState(null);
  const save = async (change) => { if (await onSave(row, change)) setEdit(null); };
  const scope = { date_from: row.date_from || '', date_to: row.date_to || '', site_ids: row.site_ids, download: row.download };
  return (
    <li className="rounded-2xl border border-slate-200 px-4 py-3" data-testid={`ca-login-${row.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 text-sm font-bold text-slate-900"><span data-testid={`ca-login-name-${row.id}`}>{row.name}</span><span className="font-mono text-xs font-semibold text-slate-500">{row.phone}</span><Badge state={row.state} testId={`ca-login-state-${row.id}`} /></p>
          <p className="mt-0.5 text-xs text-slate-600" data-testid={`ca-login-scope-${row.id}`}>{row.date_from ? shared(row, names) : 'No period shared yet'}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" disabled={busy} onClick={() => setEdit(edit ? null : scope)} data-testid={`ca-login-edit-${row.id}`} className={GHOST}>{edit ? 'Close' : 'Change period'}</button>
          {onResetPin && <button type="button" disabled={busy} onClick={() => onResetPin(row)} data-testid={`ca-login-reset-pin-${row.id}`} className={GHOST}><KeyRound className="h-3.5 w-3.5" />Reset PIN</button>}
          <button type="button" disabled={busy} onClick={() => save({ ...scope, active: row.state !== 'on' })} data-testid={`ca-login-switch-${row.id}`} className={GHOST}><Power className="h-3.5 w-3.5" />{row.state === 'on' ? 'Switch off' : 'Switch on'}</button>
        </div>
      </div>
      {edit && (
        <div className="mt-3 space-y-3 border-t border-slate-200 pt-3">
          <ScopeFields value={edit} onChange={setEdit} sites={sites} prefix={`ca-login-edit-${row.id}`} />
          <button type="button" disabled={busy} onClick={() => save({ ...edit, active: row.state === 'on' })} data-testid={`ca-login-save-${row.id}`} className={SOLID}>Save</button>
        </div>
      )}
    </li>
  );
};

export const SharePanel = ({ sites, defaults }) => {
  const { company, user } = useAuth();
  const [resetFor, setResetFor] = useState(null);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [fresh, setFresh] = useState(null);
  const [busy, setBusy] = useState(false);
  const names = Object.fromEntries(sites.map(s => [s.value, s.label]));
  const scope = { date_from: defaults.date_from, date_to: defaults.date_to, site_ids: [], download: true };

  const load = useCallback(() => shareApi.all().then(setData).catch(async e => setError(await problem(e, 'The shares could not be loaded'))), []);
  useEffect(() => { load(); }, [load]);

  const act = async (work, words) => {
    setBusy(true);
    try { const answer = await work(); if (words) toast.success(words); await load(); return answer || true; }
    catch (e) { toast.error(await problem(e, 'This could not be done. Please try again.')); return false; }
    finally { setBusy(false); }
  };
  const switchLink = (row, active) => act(() => shareApi.switchLink(row.id, active), active ? `${row.label}: link switched on` : `${row.label}: link switched off. It stops working at once.`);
  const renewLink = async (row) => {
    if (!window.confirm(`Make a new link and code for ${row.label}? The old link stops working at once.`)) return;
    const made = await act(() => shareApi.renewLink(row.id));
    if (made) setFresh(made);
  };
  const saveLogin = (row, change) => act(() => shareApi.changeLogin(row.id, change), `${row.name}: saved`);

  if (error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="ca-share-error">{error}</p>;
  if (!data) return <p className="flex items-center gap-2 py-12 text-sm text-slate-500" data-testid="ca-share-loading"><Loader2 className="h-4 w-4 animate-spin" />Opening…</p>;
  return (
    <section className="space-y-5" data-testid="ca-share-panel">
      <p className="flex items-start gap-2 rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-900" data-testid="ca-share-promise">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
        A CA sees only the Audit (CA) book, only for the period and sites you choose here, and can never change an entry. What is left out of Audit is never shown to a CA.
      </p>
      <TaxCard />

      <div className={CARD} data-testid="ca-links-card">
        <CardHead title={<span className="flex items-center gap-2"><Link2 className="h-5 w-5 text-teal-700" />Secret link with access code</span>}
          about="No account is needed. The CA opens the link, types the 6-digit code and reads the book. You can switch a link off at any time." />
        <NewLinkForm sites={sites} defaults={scope} onMade={(made) => { setFresh(made); load(); }} />
        {fresh && <div className="mt-4"><FreshSecret fresh={fresh} onDone={() => setFresh(null)} /></div>}
        <ul className="mt-4 space-y-2" data-testid="ca-links-list">
          {data.links.map(row => <LinkRow key={row.id} row={row} names={names} busy={busy} onSwitch={switchLink} onRenew={renewLink} />)}
          {!data.links.length && <li className="rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-500" data-testid="ca-links-empty">No link has been made yet.</li>}
        </ul>
      </div>

      <div className={CARD} data-testid="ca-logins-card">
        <CardHead title={<span className="flex items-center gap-2"><KeyRound className="h-5 w-5 text-teal-700" />CA's own sign-in (mobile number + PIN)</span>}
          about={`The CA signs in on the normal SitePe sign-in page with company code ${company?.code || ''}, this mobile number and a 4-digit PIN made at the first sign-in. The sign-in opens only the Audit (CA) book.`} />
        <NewLoginForm sites={sites} defaults={scope} onMade={(made) => { toast.success(`${made.login.name} can sign in now`); load(); }} />
        <ul className="mt-4 space-y-2" data-testid="ca-logins-list">
          {data.logins.map(row => <LoginRow key={row.id} row={row} names={names} sites={sites} busy={busy} onSave={saveLogin} onResetPin={user?.is_owner ? setResetFor : null} />)}
          {!data.logins.length && <li className="rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-500" data-testid="ca-logins-empty">No CA sign-in has been made yet.</li>}
        </ul>
      </div>
      <ResetPinDialog person={resetFor} onClose={() => setResetFor(null)} onDone={() => setResetFor(null)} />
    </section>
  );
};
