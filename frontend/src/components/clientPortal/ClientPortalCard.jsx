// Settings > Client Portal > one client: On / Off, ticked client-ready reports, Downloads, website address, key, Check, preview.
import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Eye, Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Checkbox } from '../ui/checkbox';
import { Input } from '../ui/input';
import { Switch } from '../ui/switch';
import { ConfirmYesNo } from '../ConfirmYesNo';
import api from '../../services/managedAxios';
import { words } from './clientApi';
import { CheckPanel } from './CheckPanel';
import { KeyPanel } from './KeyPanel';
import { ClientLogoPanel } from './ClientLogoPanel';
import { MonthlyPackPanel } from './MonthlyPackPanel';
import { BookPanel } from './BookPanel';
import { STATE_WORDS, openLink, when } from './portalWords';

const Ticks = ({ groups, value, onChange, testId }) => (
  <div className="grid gap-3 sm:grid-cols-2" data-testid={testId}>
    {groups.map(g => (
      <div key={g.key} className="rounded-xl border border-slate-200 p-3">
        <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-500">{g.name}</p>
        {g.reports.map(r => (
          <label key={r.id} className={`flex items-start gap-2 py-1 text-sm ${r.state === 'ready' ? 'cursor-pointer text-slate-800' : 'cursor-not-allowed text-slate-400'}`}>
            <Checkbox checked={value.includes(r.id)} disabled={r.state !== 'ready'} data-testid={`${testId}-${r.id}`}
              onCheckedChange={on => onChange(on ? [...value, r.id] : value.filter(x => x !== r.id))} />
            <span className="min-w-0"><span className="font-medium">{r.name}</span>
              {r.state !== 'ready' && <span className="block text-[11px]">{STATE_WORDS[r.state]}</span>}
              {r.state === 'ready' && r.levels.length > 0 && <span className="block text-[11px] text-slate-500">Andar: {r.levels.join(', ')}</span>}
            </span>
          </label>
        ))}
      </div>
    ))}
  </div>
);

const Section = ({ title, hint, children }) => (
  <div className="space-y-2 border-t border-slate-100 pt-4">
    <p className="text-sm font-extrabold text-slate-900">{title}</p>
    {hint && <p className="text-xs text-slate-500">{hint}</p>}
    {children}
  </div>
);

export const ClientPortalCard = ({ client, groups, companyOn, onChanged }) => {
  const [form, setForm] = useState(client.portal);
  const [busy, setBusy] = useState('');
  const [askOff, setAskOff] = useState(false);
  useEffect(() => { setForm(client.portal); }, [client.portal]);
  const names = Object.fromEntries(groups.flatMap(g => g.reports.map(r => [r.id, r.name])));
  const dirty = ['enabled', 'downloads', 'website'].some(k => form[k] !== client.portal[k]) || [...form.reports].sort().join() !== [...client.portal.reports].sort().join();
  const save = async (next = form) => {
    setBusy('save'); setAskOff(false);
    try {
      const res = await api.put(`/api/client-portal/admin/clients/${client.id}/portal`, { enabled: next.enabled, reports: next.reports, downloads: next.downloads, website: next.website || '' });
      toast.success(res.data.message); onChanged();
    } catch (e) { toast.error(words(e, 'Save nahi hua')); } finally { setBusy(''); }
  };
  const preview = async () => {
    setBusy('preview');
    try { openLink((await api.post(`/api/client-portal/admin/clients/${client.id}/preview`)).data.url); }
    catch (e) { toast.error(words(e, 'Preview nahi khula')); } finally { setBusy(''); }
  };
  const flip = on => (on ? setForm({ ...form, enabled: true }) : setAskOff(true));
  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5" data-testid={`portal-client-${client.id}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="text-base font-black text-slate-900" data-testid={`portal-client-name-${client.id}`}>{client.name}</h2>
          <p className="text-xs text-slate-500">Portal par: {client.portal_name} · {client.individuals} Individual{client.status !== 'active' ? ' · Client Closed (portal band)' : ''}{client.last_open ? ` · Last open ${when(client.last_open.at)}${client.last_open.staff_name ? ` (${client.last_open.staff_name}${client.last_open.role ? ` · ${client.last_open.role}` : ''})` : ''}` : ''}</p>
          <div className="mt-2 flex flex-wrap gap-1.5" data-testid={`portal-client-sites-${client.id}`}>
            {client.sites.length ? client.sites.map(s => <span key={s.id} className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">{s.name}{s.inactive ? ' · Band' : ''}</span>)
              : <span className="text-xs font-semibold text-amber-700">Koi site nahi. <Link to="/settings/sites" className="underline" data-testid={`portal-client-add-site-${client.id}`}>Site par Client company lagaiye</Link></span>}
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm font-bold text-slate-800">
          <Switch checked={!!form.enabled} onCheckedChange={flip} data-testid={`portal-client-switch-${client.id}`} />{form.enabled ? 'On' : 'Off'}
        </label>
      </div>
      {form.enabled && !companyOn && <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800" data-testid={`portal-client-company-off-${client.id}`}>Company ka Client Portal switch Off hai: yeh client abhi nahi khol payega.</p>}
      <Section title="Reports" hint="Sirf client-ready reports tick hoti hain. Client ko sirf apni sites ka data dikhega.">
        <Ticks groups={groups} value={form.reports} onChange={reports => setForm({ ...form, reports })} testId={`portal-ticks-${client.id}`} />
      </Section>
      <Section title="Downloads and website">
        <label className="flex items-center gap-2 text-sm text-slate-700"><Switch checked={!!form.downloads} onCheckedChange={v => setForm({ ...form, downloads: v })} data-testid={`portal-downloads-${client.id}`} />Downloads (Excel / PDF) {form.downloads ? 'On' : 'Off'}</label>
        <Input value={form.website || ''} maxLength={200} onChange={e => setForm({ ...form, website: e.target.value })} placeholder="https://abcrealty.com (portal sirf isi website ke andar khulega)" data-testid={`portal-website-${client.id}`} />
      </Section>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => save()} disabled={!dirty || !!busy} className="bg-teal-700 hover:bg-teal-800" data-testid={`portal-save-${client.id}`}>{busy === 'save' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}Save</Button>
        <Button variant="outline" onClick={preview} disabled={!!busy || !client.sites.length} data-testid={`portal-preview-${client.id}`}>{busy === 'preview' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Eye className="mr-2 h-4 w-4" />}View as client</Button>
      </div>
      <Section title="Logo" hint="Client ke portal ke upar uska logo (rang SitePe wale hi rahte hain). JPG / PNG / WebP, 3 MB tak."><ClientLogoPanel client={client} onChanged={onChanged} /></Section>
      <Section title="Monthly pack" hint="Har mahine ki 1 tareekh ko pichhle mahine ki PDF: tick ki hui reports, chuni hui sites. Mail me sirf download link (30 din); pack portal me bhi rehta hai."><MonthlyPackPanel client={client} onChanged={onChanged} /></Section>
      <Section title="Universal Book" hint="Har mahine pichhle mahine ki Universal Report, sirf is client ki sites ki: Current Status, site pages, stock, Work Programme, purchases, dues aur party pages. Alag PDF, alag mail (Monthly pack wale email par), portal me bhi."><BookPanel client={client} onChanged={onChanged} /></Section>
      <Section title="Secret key" hint="Booking website ka server is key se ek-baar ka link maangta hai (5 minute). Key browser me kabhi nahi jaati."><KeyPanel client={client} onChanged={onChanged} /></Section>
      <Section title="Check and log" hint="Har raat aur report badalne par apne aap bhi chalta hai."><CheckPanel client={client} names={names} onChanged={onChanged} /></Section>
      <ConfirmYesNo open={askOff} title={`${client.name} ka portal band kare?`} message="Client ka portal turant band ho jayega, khule page bhi. Settings aur key waise hi rahengi."
        yesLabel="Yes, Off" noLabel="No" busy={busy === 'save'} onYes={() => save({ ...form, enabled: false })} onNo={() => setAskOff(false)} testId={`portal-off-confirm-${client.id}`} />
    </section>
  );
};
