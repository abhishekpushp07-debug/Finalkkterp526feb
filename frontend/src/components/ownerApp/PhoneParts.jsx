// Small parts of Settings > Android app and Settings > Security.
import React, { useEffect, useState } from 'react';
import { Loader2, Unlink } from 'lucide-react';
import { Button } from '../ui/button';
import { Switch } from '../ui/switch';

export const apiWords = (error, fallback) => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string' && detail) return detail;
  if (Array.isArray(detail) && detail.length) return detail.map(d => d?.msg || '').filter(Boolean).join(' ') || fallback;
  return fallback;
};

// Indian time on every screen, wherever the browser is.
export const when = value => (value ? new Date(value).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: true }) : '—');

// The 8-digit Link code: shown once, works once, for 10 minutes.
export const LinkCodeCard = ({ code, until, onClose }) => {
  const [left, setLeft] = useState(Math.max(0, Math.round((until - Date.now()) / 1000)));
  useEffect(() => {
    const timer = setInterval(() => setLeft(Math.max(0, Math.round((until - Date.now()) / 1000))), 1000);
    return () => clearInterval(timer);
  }, [until]);
  return (
    <div className="mt-5 rounded-2xl border border-teal-200 bg-teal-50/60 p-5" data-testid="link-code-card">
      <p className="text-[11px] font-bold uppercase tracking-wider text-teal-800">Link code</p>
      {left > 0
        ? <p className="mt-2 font-mono text-4xl font-black tracking-[0.2em] text-slate-900" data-testid="link-code-value">{code.slice(0, 4)} {code.slice(4)}</p>
        : <p className="mt-2 text-sm font-bold text-rose-700" data-testid="link-code-expired">This code has expired. Approve again for a new one.</p>}
      <p className="mt-2 text-xs text-slate-600" data-testid="link-code-left">
        {left > 0 ? `Works once, for ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')} more. ` : ''}
        On the phone: open the app, press and hold the picture for 2 seconds, then type this code. It is not shown again.
      </p>
      <Button variant="outline" size="sm" className="mt-3" onClick={onClose} data-testid="link-code-close">Done</Button>
    </div>
  );
};

export const PhoneRow = ({ phone, busy, onUnlink }) => {
  const linked = phone.status === 'linked';
  return (
    <li className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid={`linked-phone-${phone.id}`}>
      <div className="min-w-0">
        <p className="truncate text-sm font-extrabold text-slate-900" data-testid={`linked-phone-name-${phone.id}`}>{phone.name || 'Person'} <span className="font-semibold text-slate-500">· {phone.phone}</span></p>
        <p className="mt-0.5 text-xs text-slate-500" data-testid={`linked-phone-when-${phone.id}`}>
          {linked ? `Linked ${when(phone.linked_at)} · Last opened ${when(phone.last_opened_at)}` : `Approved ${when(phone.approved_at)} · code works till ${when(phone.code_expires_at)}`}
        </p>
        {!phone.person_active && <p className="mt-0.5 text-xs font-semibold text-rose-700">This person is not active on the website, so the app does not open.</p>}
      </div>
      <div className="flex items-center gap-3">
        <span className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${linked ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}`} data-testid={`linked-phone-status-${phone.id}`}>
          {linked ? 'Linked' : 'Waiting for code'}
        </span>
        <Button variant="outline" size="sm" disabled={busy} onClick={() => onUnlink(phone)} className="border-rose-200 text-rose-700 hover:bg-rose-50" data-testid={`linked-phone-unlink-${phone.id}`}>
          {busy ? <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" /> : <Unlink className="mr-1.5 h-3.5 w-3.5" />}{linked ? 'Unlink' : 'Cancel'}
        </Button>
      </div>
    </li>
  );
};

// A code box: digits only, never shown, and never offered to the browser's password keeper.
// A browser that cannot hide plain text this way gets a password box instead, so the digits are hidden everywhere.
const HIDES_TEXT = typeof CSS !== 'undefined' && Boolean(CSS.supports?.('-webkit-text-security', 'disc'));
// The Owner's company switch: Jaanch = only the form's own checks (no trial save through the website).
export const JaanchSwitch = ({ on, busy, onChange }) => (
  <section className="flex items-start justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5" data-testid="android-app-jaanch">
    <div className="min-w-0">
      <h2 className="text-sm font-extrabold text-slate-900">Jaanch: checks only</h2>
      <p className="mt-1 text-xs text-slate-500" data-testid="android-app-jaanch-words">{on
        ? 'On: the app only checks the form itself. The website\'s own figures and warnings come at Save.'
        : 'Off: Jaanch runs the website\'s own save as a trial and undoes it fully, so the app shows the website\'s figures before Save.'}</p>
    </div>
    <Switch checked={!!on} disabled={busy} onCheckedChange={onChange} aria-label="Jaanch: checks only" data-testid="android-app-jaanch-switch" />
  </section>
);

export const CodeBox = ({ label, value, onChange, size, testId }) => (
  <label className="block">
    <span className="mb-1 block text-xs font-bold text-slate-700">{label}</span>
    <input value={value} onChange={e => onChange(e.target.value.replace(/\D/g, '').slice(0, size))} inputMode="numeric" spellCheck={false}
      type={HIDES_TEXT ? 'text' : 'password'} autoComplete={HIDES_TEXT ? 'off' : 'new-password'}
      data-testid={testId} placeholder={`${size} digits`} style={{ WebkitTextSecurity: 'disc' }}
      className="h-11 w-full rounded-xl border border-slate-300 bg-white px-3 font-mono text-lg tracking-[0.3em] text-slate-900 outline-none transition-colors placeholder:font-sans placeholder:text-sm placeholder:tracking-normal focus:border-teal-600" />
    <span className="mt-1 block text-[11px] text-slate-400" data-testid={`${testId}-count`}>{value.length} of {size}</span>
  </label>
);
