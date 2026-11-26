import React, { useState } from 'react';
import { Loader2, Send } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Switch } from '../ui/switch';
import { errText, fieldClass, lrApi } from './lrKit';

const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 });
const blank = c => ({ employee_user_id: c.employee_user_id || '', contact_name: c.contact_name || '', contact_phone: c.contact_phone || '',
  contact_email: c.contact_email || '', enabled: Boolean(c.enabled) });

const TodayLine = ({ day, testId }) => {
  if (!day) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs" data-testid={testId}>
      <span className="rounded-full bg-slate-900 px-2.5 py-1 font-bold text-white">Aaj: {qty(day.headcount)} log · {day.contractors.length} contractor</span>
      {day.missing.length
        ? <span className="rounded-full bg-rose-100 px-2.5 py-1 font-bold text-rose-700">Entry baaki: {day.missing.slice(0, 6).map(m => m.party_name).join(', ')}{day.missing.length > 6 ? ` aur ${day.missing.length - 6}` : ''}</span>
        : <span className="rounded-full bg-emerald-100 px-2.5 py-1 font-bold text-emerald-800">Koi contractor baaki nahi</span>}
    </div>
  );
};

export const HaazriContactRow = ({ site, people, today, canChange, onSaved }) => {
  const [v, setV] = useState(() => blank(site.contact));
  const [busy, setBusy] = useState('');
  const set = (k, val) => setV(prev => ({ ...prev, [k]: val }));
  const sid = site.site_id;
  const choices = people.filter(p => !p.site_ids.length || p.site_ids.includes(sid));
  const save = async () => {
    setBusy('save');
    try { const r = await lrApi.saveHaazriContact({ site_id: sid, ...v, employee_user_id: v.employee_user_id || null }); toast.success(r.message); onSaved(sid, r.contact); }
    catch (e) { toast.error(errText(e, 'Save nahi hua')); }
    finally { setBusy(''); }
  };
  const sendNow = async () => {
    setBusy('send');
    try {
      const r = await lrApi.haazriSendNow({ site_id: sid });
      const mails = (r.sent || []).flatMap(x => x.emails || []);
      toast.success(`Summary bhej di: app alert${mails.length ? ` + ${mails.length} email (${mails.map(m => m.status).join(', ')})` : ''}`);
      window.dispatchEvent(new Event('sitepe:haazri-alert-refresh'));
    } catch (e) { toast.error(errText(e, 'Summary nahi gayi')); }
    finally { setBusy(''); }
  };
  const saved = site.contact.site_id && site.contact.enabled;
  const dirty = JSON.stringify(v) !== JSON.stringify(blank(site.contact));
  return (
    <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid={`hz-site-${sid}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-base font-black text-slate-900">{site.site_name}</p>
        <label className="flex items-center gap-2 text-xs font-bold text-slate-600">Shaam ki summary
          <Switch checked={v.enabled} disabled={!canChange} onCheckedChange={val => set('enabled', val)} data-testid={`hz-enabled-${sid}`} /></label>
      </div>
      <TodayLine day={today} testId={`hz-today-${sid}`} />
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <label className="text-xs font-bold text-slate-600">Employee (app alert)<select className={fieldClass} value={v.employee_user_id} disabled={!canChange} onChange={e => set('employee_user_id', e.target.value)} data-testid={`hz-employee-${sid}`}>
          <option value="">Koi nahi</option>{choices.map(p => <option key={p.id} value={p.id}>{p.name}{p.is_owner ? ' (Owner)' : ''}{p.has_email ? ' · email' : ''}</option>)}</select></label>
        <label className="text-xs font-bold text-slate-600">Site contact ka naam<input className={fieldClass} value={v.contact_name} disabled={!canChange} maxLength={80} onChange={e => set('contact_name', e.target.value)} placeholder="Jaise Munshi Ramesh" data-testid={`hz-contact-name-${sid}`} /></label>
        <label className="text-xs font-bold text-slate-600">Site phone<input className={fieldClass} value={v.contact_phone} disabled={!canChange} inputMode="tel" maxLength={14} onChange={e => set('contact_phone', e.target.value)} placeholder="10 ank" data-testid={`hz-contact-phone-${sid}`} /></label>
        <label className="text-xs font-bold text-slate-600">Site email<input className={fieldClass} value={v.contact_email} disabled={!canChange} type="email" onChange={e => set('contact_email', e.target.value)} placeholder="app user hona zaroori nahi" data-testid={`hz-contact-email-${sid}`} /></label>
      </div>
      {canChange && (
        <div className="flex flex-wrap gap-2">
          <Button onClick={save} disabled={Boolean(busy)} className="rounded-full bg-amber-600 text-white hover:bg-amber-700" data-testid={`hz-save-${sid}`}>{busy === 'save' && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save</Button>
          <Button variant="outline" onClick={sendNow} disabled={Boolean(busy) || !saved || dirty} className="rounded-full" data-testid={`hz-send-now-${sid}`}>{busy === 'send' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}Abhi test bhejo</Button>
          {dirty && <span className="self-center text-xs font-semibold text-amber-700" data-testid={`hz-unsaved-${sid}`}>Badlav save nahi hua; test bhejne se pehle Save karein</span>}
          {!site.contact.site_id && !dirty && <span className="self-center text-xs text-slate-500" data-testid={`hz-not-set-${sid}`}>Abhi set nahi: is site ki summary nahi jati</span>}
        </div>
      )}
    </div>
  );
};
