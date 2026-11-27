import React, { useCallback, useEffect, useState } from 'react';
import { Loader2, Mail, Plus, Send, X } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { apiError } from '../../services/driveApi';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { whenText } from '../drive/driveFormat';

const URL = `${process.env.REACT_APP_BACKEND_URL}/api/morning-mail`;
const CHIP = { pending: ['Confirm baaki', 'bg-amber-50 text-amber-800 border-amber-200'], active: ['Chalu', 'bg-emerald-50 text-emerald-700 border-emerald-200'],
  stopped: ['Band', 'bg-slate-100 text-slate-500 border-slate-200'] };
const KIND = { morning: 'Subah ki mail', morning_test: 'Test mail', morning_confirm: 'Confirm link' };
const SENT = { sent: ['Pahunch gayi', 'text-emerald-700'], failed: ['Nahi gayi', 'text-red-700'], sending: ['Ja rahi hai', 'text-slate-500'] };
const tid = email => email.replace(/[^a-z0-9]+/gi, '-');

const Person = ({ p, busy, onRemove }) => {
  const [word, tone] = CHIP[p.status] || CHIP.stopped;
  return <li className="flex items-center gap-3 px-4 py-3 min-w-0" data-testid={`morning-mail-person-${tid(p.email)}`}>
    <span className="min-w-0 flex-1">
      <span className="block text-sm font-semibold text-slate-900 [overflow-wrap:anywhere]">{p.email}</span>
      <span className="block text-xs text-slate-500">{p.status === 'stopped' ? `Band: ${whenText(p.stopped_at)} (${p.stopped_by || 'owner'})`
        : p.status === 'active' ? `Confirm: ${whenText(p.confirmed_at)}` : 'Us pate par confirm link gaya hai'}</span>
    </span>
    <span className={`shrink-0 rounded-full border px-2 py-0.5 text-[11px] font-bold ${tone}`} data-testid={`morning-mail-status-${tid(p.email)}`}>{word}</span>
    {p.status !== 'stopped' && <button type="button" disabled={!!busy} onClick={() => onRemove(p.email)} aria-label={`${p.email} hataiye`}
      data-testid={`morning-mail-remove-${tid(p.email)}`} className="shrink-0 rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 transition-colors duration-150 disabled:opacity-40">
      <X size={15} /></button>}
  </li>;
};

const Recent = ({ rows }) => (!rows.length ? null : <div className="space-y-1.5" data-testid="morning-mail-recent">
  <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Pichhli mails</p>
  {rows.map((m, i) => { const [word, tone] = SENT[m.status] || SENT.sending; return <p key={`${m.at}-${i}`} className="flex flex-wrap gap-x-2 text-xs text-slate-600" data-testid={`morning-mail-recent-${i}`}>
    <span className="font-semibold">{KIND[m.kind] || m.kind}</span><span>{m.to}</span><span>{whenText(m.at)}</span>
    <span className={`font-bold ${tone}`}>{word}{m.error ? `: ${m.error}` : ''}</span></p>; })}
</div>);

export const MorningMailDialog = ({ open, onOpenChange }) => {
  const [data, setData] = useState(null);
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState('');
  const load = useCallback(() => api.get(URL).then(r => setData(r.data)).catch(e => toast.error(apiError(e, 'Morning email load nahi hui'))), []);
  useEffect(() => { if (open) load(); }, [open, load]);
  const act = async (name, call) => {
    setBusy(name);
    try { const r = await call(); setData(r.data); toast[r.data.sent === false ? 'warning' : 'success'](r.data.message); return true; }
    catch (e) { toast.error(apiError(e, 'Kaam nahi hua')); return false; } finally { setBusy(''); }
  };
  const add = async () => { if (await act('add', () => api.post(`${URL}/recipients`, { email: email.trim() }))) setEmail(''); };
  const live = (data?.recipients || []).filter(p => p.status !== 'stopped');
  const full = live.length >= (data?.max || 3);
  return <Dialog open={open} onOpenChange={onOpenChange}>
    <DialogContent className="max-w-lg" data-testid="morning-mail-dialog">
      <DialogHeader>
        <DialogTitle className="flex items-center gap-2"><Mail size={18} className="text-rose-600" />Subah ka Control email</DialogTitle>
        <DialogDescription>{data?.schedule || 'Roz subah 7:00 baje (IST)'} · sirf ginti aur total; koi party naam, entry ya attachment nahi. Har pate par pehle confirm link jata hai.</DialogDescription>
      </DialogHeader>
      {!data ? <p className="flex items-center gap-2 py-6 text-sm text-slate-500" data-testid="morning-mail-loading"><Loader2 size={16} className="animate-spin" />Load ho raha hai</p> : <div className="space-y-4">
        {data.paused && <p role="alert" className="rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-sm font-semibold text-amber-900" data-testid="morning-mail-paused">
          Mail ruki hui hai: {data.paused}</p>}
        <ul className="rounded-xl border border-slate-200 divide-y divide-slate-100 overflow-hidden" data-testid="morning-mail-people">
          {data.recipients.length ? data.recipients.map(p => <Person key={p.email} p={p} busy={busy} onRemove={e => act('remove', () => api.post(`${URL}/recipients/remove`, { email: e }))} />)
            : <li className="px-4 py-3 text-sm text-slate-500" data-testid="morning-mail-empty">Abhi koi pata nahi. Zyada se zyada {data.max} pate jod sakte hain.</li>}
        </ul>
        <div className="flex gap-2">
          <Input type="email" value={email} onChange={e => setEmail(e.target.value)} disabled={full || !!busy} placeholder={full ? `${data.max} pate pure ho gaye` : 'owner@example.com'}
            onKeyDown={e => { if (e.key === 'Enter' && email.trim()) add(); }} data-testid="morning-mail-email-input" />
          <Button type="button" onClick={add} disabled={full || !email.trim() || !!busy} data-testid="morning-mail-add-button">
            {busy === 'add' ? <Loader2 size={15} className="animate-spin" /> : <Plus size={15} />}Jodo</Button>
        </div>
        <Button type="button" variant="outline" className="w-full" disabled={!live.some(p => p.status === 'active') || !!busy}
          onClick={() => act('test', () => api.post(`${URL}/test`, {}))} data-testid="morning-mail-test-button">
          {busy === 'test' ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />}Test email bhejo</Button>
        <Recent rows={data.recent || []} />
      </div>}
    </DialogContent>
  </Dialog>;
};
