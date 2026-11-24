// The forms of "Share with CA": what is shared (period, sites, download), the company's tax identity, a new link, a new sign-in.
import React, { useEffect, useState } from 'react';
import { Check, Copy, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { MultiSelectDropdown } from '../MultiSelectDropdown';
import { SERIF } from '../universal/BookBlocks';
import { dayFrom, problem, shareApi } from './caApi';

export const CARD = 'rounded-3xl border border-slate-200 bg-white p-4 sm:p-6';
export const INPUT = 'h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition-colors focus:border-teal-600';
export const SOLID = 'inline-flex items-center justify-center gap-2 rounded-full bg-[#101B3F] px-5 py-2.5 text-xs font-bold text-white transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50';
export const GHOST = 'inline-flex items-center justify-center gap-1.5 rounded-full border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50 disabled:opacity-50';

export const Field = ({ label, hint, children }) => (
  <label className="block min-w-0">
    <span className="mb-1 block text-xs font-bold text-slate-700">{label}{hint && <span className="ml-1 font-normal text-slate-400">{hint}</span>}</span>
    {children}
  </label>
);

export const CardHead = ({ title, about }) => (
  <div className="mb-4">
    <h3 className="text-lg font-bold text-slate-900" style={SERIF}>{title}</h3>
    {about && <p className="mt-1 max-w-3xl text-xs text-slate-600">{about}</p>}
  </div>
);

// What the CA may see: the period, the sites and whether files can be downloaded.
export const ScopeFields = ({ value, onChange, sites, prefix }) => (
  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
    <Field label="Period from"><input type="date" value={value.date_from} max={value.date_to || undefined} onChange={e => onChange({ ...value, date_from: e.target.value })} data-testid={`${prefix}-from`} className={INPUT} /></Field>
    <Field label="Period to"><input type="date" value={value.date_to} min={value.date_from || undefined} onChange={e => onChange({ ...value, date_to: e.target.value })} data-testid={`${prefix}-to`} className={INPUT} /></Field>
    <Field label="Sites">
      <div data-testid={`${prefix}-sites-field`}><MultiSelectDropdown options={sites} selected={value.site_ids} onChange={ids => onChange({ ...value, site_ids: ids })} placeholder="All sites" allLabel="All sites" data-testid={`${prefix}-sites`} /></div>
    </Field>
    <label className="flex h-10 cursor-pointer items-center gap-2 self-end rounded-lg border border-slate-300 bg-white px-3 text-sm font-semibold text-slate-800">
      <input type="checkbox" checked={value.download} onChange={e => onChange({ ...value, download: e.target.checked })} data-testid={`${prefix}-download`} className="h-4 w-4 accent-teal-700" />
      Can download PDF / Excel
    </label>
  </div>
);

export const TaxCard = () => {
  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { shareApi.settings().then(setForm).catch(() => setForm({ gstin: '', pan: '', legal_name: '', state: '' })); }, []);
  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { setForm(await shareApi.saveSettings({ gstin: form.gstin, pan: form.pan, legal_name: form.legal_name })); toast.success('Saved. The GST split and the book cover use it from now.'); }
    catch (err) { toast.error(await problem(err, 'This could not be saved')); } finally { setBusy(false); }
  };
  if (!form) return null;
  const set = key => e => setForm({ ...form, [key]: e.target.value });
  return (
    <form onSubmit={save} className={CARD} data-testid="ca-tax-card">
      <CardHead title="Company tax identity" about="Printed on the CA Master Book. The first two digits of the GSTIN decide the split: a bill from the same state is CGST + SGST, from another state it is IGST." />
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Company GSTIN"><input value={form.gstin} onChange={set('gstin')} maxLength={15} placeholder="09ABCDE1234F1Z5" data-testid="ca-tax-gstin" className={`${INPUT} uppercase`} /></Field>
        <Field label="PAN" hint="(read from the GSTIN if left empty)"><input value={form.pan} onChange={set('pan')} maxLength={10} placeholder="ABCDE1234F" data-testid="ca-tax-pan" className={`${INPUT} uppercase`} /></Field>
        <Field label="Name as on GST certificate" hint="(optional)"><input value={form.legal_name} onChange={set('legal_name')} maxLength={120} data-testid="ca-tax-legal-name" className={INPUT} /></Field>
        <div className="flex items-end justify-between gap-3">
          <p className="pb-2.5 text-xs text-slate-600" data-testid="ca-tax-state">{form.state ? `State: ${form.state}` : 'State: not known yet'}</p>
          <button type="submit" disabled={busy} data-testid="ca-tax-save" className={SOLID}>{busy && <Loader2 className="h-4 w-4 animate-spin" />}Save</button>
        </div>
      </div>
    </form>
  );
};

const copy = async (text, words) => {
  try { await navigator.clipboard.writeText(text); toast.success(words); } catch { toast.message(text); }
};

// Shown once, right after a link is made or renewed: the link and its access code.
export const FreshSecret = ({ fresh, onDone }) => {
  const link = `${window.location.origin}/ca/${fresh.token}`;
  return (
    <div className="rounded-2xl border border-[#D9B66B] bg-[#FBF6E9] px-4 py-4" data-testid="ca-share-fresh">
      <p className="text-sm font-bold text-slate-900">Send these two to {fresh.share.label}. The access code is shown only now.</p>
      <div className="mt-3 grid gap-3 lg:grid-cols-[minmax(0,1fr)_auto]">
        <div className="flex min-w-0 items-center gap-2">
          <input readOnly value={link} onFocus={e => e.target.select()} data-testid="ca-share-fresh-link" className={`${INPUT} font-mono text-xs`} />
          <button type="button" onClick={() => copy(link, 'Link copied')} data-testid="ca-share-copy-link" className={GHOST}><Copy className="h-3.5 w-3.5" />Copy link</button>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-lg bg-[#101B3F] px-4 py-2 font-mono text-lg font-bold tracking-[0.3em] text-white" data-testid="ca-share-fresh-code">{fresh.code}</span>
          <button type="button" onClick={() => copy(fresh.code, 'Access code copied')} data-testid="ca-share-copy-code" className={GHOST}><Copy className="h-3.5 w-3.5" />Copy code</button>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs text-slate-600">Send the link and the code in two separate messages. Five wrong codes lock the link until you switch it on again.</p>
        <button type="button" onClick={onDone} data-testid="ca-share-fresh-done" className={GHOST}><Check className="h-3.5 w-3.5" />I have noted them</button>
      </div>
    </div>
  );
};

export const NewLinkForm = ({ sites, defaults, onMade }) => {
  const [form, setForm] = useState({ label: '', expires_on: dayFrom(30), ...defaults });
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { onMade(await shareApi.createLink(form)); setForm(now => ({ ...now, label: '' })); }
    catch (err) { toast.error(await problem(err, 'The link could not be made')); } finally { setBusy(false); }
  };
  return (
    <form onSubmit={submit} className="space-y-3" data-testid="ca-link-form">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2"><Field label="CA's name"><input value={form.label} onChange={e => setForm({ ...form, label: e.target.value })} maxLength={60} placeholder="e.g. CA Sharma & Co" data-testid="ca-link-label" className={INPUT} /></Field></div>
        <Field label="Link works till"><input type="date" value={form.expires_on} min={dayFrom(0)} max={dayFrom(366)} onChange={e => setForm({ ...form, expires_on: e.target.value })} data-testid="ca-link-expires" className={INPUT} /></Field>
      </div>
      <ScopeFields value={form} onChange={setForm} sites={sites} prefix="ca-link" />
      <button type="submit" disabled={busy} data-testid="ca-link-create" className={SOLID}>{busy && <Loader2 className="h-4 w-4 animate-spin" />}Make secret link</button>
    </form>
  );
};

export const NewLoginForm = ({ sites, defaults, onMade }) => {
  const [form, setForm] = useState({ name: '', phone: '', ...defaults });
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { onMade(await shareApi.createLogin(form)); setForm(now => ({ ...now, name: '', phone: '' })); }
    catch (err) { toast.error(await problem(err, 'The sign-in could not be made')); } finally { setBusy(false); }
  };
  return (
    <form onSubmit={submit} className="space-y-3" data-testid="ca-login-form">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2"><Field label="CA's name"><input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} maxLength={60} placeholder="e.g. CA Verma" data-testid="ca-login-name" className={INPUT} /></Field></div>
        <Field label="CA's mobile number"><input value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value.replace(/\D/g, '').slice(0, 10) })} inputMode="numeric" placeholder="10 digits" data-testid="ca-login-phone" className={INPUT} /></Field>
      </div>
      <ScopeFields value={form} onChange={setForm} sites={sites} prefix="ca-login" />
      <button type="submit" disabled={busy} data-testid="ca-login-create" className={SOLID}>{busy && <Loader2 className="h-4 w-4 animate-spin" />}Make CA sign-in</button>
    </form>
  );
};
