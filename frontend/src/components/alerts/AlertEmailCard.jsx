import React, { useCallback, useEffect, useState } from 'react';
import { Loader2, Mail, Send } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { apiError } from '../../services/driveApi';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Switch } from '../ui/switch';
import { whenText } from '../drive/driveFormat';

const STATUS = { sent: 'text-emerald-700', failed: 'text-red-700', sending: 'text-slate-500' };
const STATUS_TEXT = { sent: 'Pahunch gayi', failed: 'Nahi gayi', sending: 'Ja rahi hai' };

const Toggle = ({ label, sub, checked, onChange, testId }) => (
  <label className="flex items-start justify-between gap-4 rounded-xl border border-slate-200 px-4 py-3">
    <span className="min-w-0"><span className="block text-sm font-bold text-slate-900">{label}</span><span className="block text-xs text-slate-500">{sub}</span></span>
    <Switch checked={checked} onCheckedChange={onChange} data-testid={testId} />
  </label>
);

// Where the Monday team report, the weekly backup report and the backup-failed alert are mailed. Red alerts stay inside the app.
export const AlertEmailCard = () => {
  const [form, setForm] = useState(null);
  const [recent, setRecent] = useState([]);
  const [schedule, setSchedule] = useState('');
  const [busy, setBusy] = useState('');
  const load = useCallback(() => api.get('/api/owner-alerts/email').then((res) => {
    setForm({ email: res.data.email || '', monday_report: res.data.monday_report, backup_mail: res.data.backup_mail, monthly_book: res.data.monthly_book });
    setRecent(res.data.recent || []); setSchedule(res.data.schedule);
  }).catch(e => toast.error(apiError(e, 'Email setting load nahi hui'))), []);
  useEffect(() => { load(); }, [load]);

  const save = async () => {
    setBusy('save');
    try { const res = await api.put('/api/owner-alerts/email', { ...form, email: form.email.trim() || null }); toast.success(res.data.message); await load(); }
    catch (e) { toast.error(apiError(e, 'Email sahi likhiye')); } finally { setBusy(''); }
  };
  const test = async () => {
    setBusy('test');
    try { const res = await api.post('/api/owner-alerts/email/test', {}); toast.success(res.data.message); await load(); }
    catch (e) { toast.error(apiError(e, 'Test mail nahi gayi')); } finally { setBusy(''); }
  };

  if (!form) return <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-5 py-6 text-sm text-slate-500" data-testid="alert-email-loading"><Loader2 className="h-4 w-4 animate-spin" />Email setting aa rahi hai…</div>;
  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5" data-testid="alert-email-card">
      <div className="flex items-start gap-3">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-100 text-teal-700"><Mail className="h-5 w-5" /></span>
        <div>
          <h2 className="text-base font-black text-slate-900 md:text-lg">Owner ki email</h2>
          <p className="text-sm text-slate-500" data-testid="alert-email-schedule">{schedule}. Checked entry badalne ka red alert sirf app me dikhta hai, uski mail nahi jati.</p>
        </div>
      </div>
      <label className="block text-sm font-semibold text-slate-700">Email pata
        <Input type="email" value={form.email} placeholder="owner@company.com" data-testid="alert-email-input" className="mt-1"
          onChange={e => setForm(f => ({ ...f, email: e.target.value }))} />
      </label>
      <div className="grid gap-3 md:grid-cols-2">
        <Toggle label="Monday team report" sub="Har employee ka samay, entries, galtiyan aur score" checked={form.monday_report} testId="alert-email-monday-switch"
          onChange={v => setForm(f => ({ ...f, monday_report: v }))} />
        <Toggle label="Backup ki mail" sub="Hafte ka backup report, aur jis raat backup fail ho uska alert" checked={form.backup_mail} testId="alert-email-backup-switch"
          onChange={v => setForm(f => ({ ...f, backup_mail: v }))} />
        <Toggle label="Monthly Universal Report" sub="Har mahine ki 1 tareekh ko: saal ki ab tak ki poori report ka link" checked={form.monthly_book} testId="alert-email-monthly-switch"
          onChange={v => setForm(f => ({ ...f, monthly_book: v }))} />
      </div>
      <div className="flex flex-wrap gap-2">
        <Button onClick={save} disabled={Boolean(busy)} data-testid="alert-email-save" className="bg-teal-700 text-white hover:bg-teal-800">{busy === 'save' && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save</Button>
        <Button variant="outline" onClick={test} disabled={Boolean(busy) || !form.email.trim()} data-testid="alert-email-test">{busy === 'test' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}Test mail bhejiye</Button>
      </div>
      <div data-testid="alert-email-recent">
        <p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">Pichhli mail</p>
        {!recent.length && <p className="text-sm text-slate-500">Abhi tak koi mail nahi gayi.</p>}
        <ul className="divide-y divide-slate-100">
          {recent.map((m, i) => (
            <li key={`${m.at}-${i}`} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
              <span className="min-w-0"><b className="text-slate-900">{m.label}</b> <span className="text-slate-500">· {m.to} · {whenText(m.at)}</span>{m.error ? <span className="block text-xs text-red-700">{m.error}</span> : null}</span>
              <span className={`text-xs font-bold ${STATUS[m.status] || 'text-slate-500'}`}>{STATUS_TEXT[m.status] || m.status}</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
};
