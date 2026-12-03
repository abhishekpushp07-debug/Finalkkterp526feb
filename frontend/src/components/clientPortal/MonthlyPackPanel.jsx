// Settings > Client Portal > one client: Monthly Client Pack (owner rule 2026-12-03): last month's PDF of the ticked reports,
// mailed as a download link (no figures) on the 1st and kept in the client's portal.
import React, { useCallback, useEffect, useState } from 'react';
import { Download, Loader2, Save, Send } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Checkbox } from '../ui/checkbox';
import { Input } from '../ui/input';
import { Switch } from '../ui/switch';
import api from '../../services/managedAxios';
import { words } from './clientApi';
import { when } from './portalWords';
import { PackSummary } from './PackSummary';

const MAIL = { sent: 'Mail gayi', failed: 'Mail nahi gayi', sending: 'Mail ja rahi hai' };

const PackRow = ({ client, p }) => {
  const [busy, setBusy] = useState(false);
  const get = async () => {
    setBusy(true);
    try {
      const r = await api.get(`/api/client-portal/admin/clients/${client.id}/packs/${p.id}/pdf`, { responseType: 'blob' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(r.data); a.download = `Monthly_pack_${p.month}.pdf`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    } catch (e) { toast.error(words(e, 'Download nahi hua')); } finally { setBusy(false); }
  };
  const mail = p.mail ? `${MAIL[p.mail.status] || p.mail.status} · ${p.mail.to}${p.mail.error ? ` · ${p.mail.error}` : ''}` : 'Mail nahi bheji';
  return (
    <div className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-3 py-2 text-xs ${p.replaced ? 'border-slate-100 bg-slate-50 text-slate-500' : 'border-slate-200 text-slate-700'}`} data-testid={`pack-row-${p.id}`}>
      <div className="min-w-0">
        <p className="font-bold text-slate-900">{p.month_words} · {p.status === 'ready' ? 'Taiyar' : p.status === 'making' ? 'Ban raha hai' : 'Nahi bana'}{p.replaced ? ' · purana' : ''}</p>
        <p data-testid={`pack-row-info-${p.id}`}>{when(p.made_at)} · {p.by}{p.status === 'ready' ? ` · ${p.reports.length} reports · ${p.sites.join(', ')}` : ''}{p.error ? ` · ${p.error}` : ''}</p>
        {p.status === 'ready' && <p className={p.mail?.status === 'failed' ? 'font-semibold text-rose-700' : ''} data-testid={`pack-row-mail-${p.id}`}>{mail} · link {p.opens} baar khula{p.skipped.length ? ` · chhoda: ${p.skipped.join('; ')}` : ''}</p>}
      </div>
      {p.status === 'ready' && <Button size="sm" variant="outline" onClick={get} disabled={busy} data-testid={`pack-row-download-${p.id}`}>{busy ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Download className="mr-1 h-4 w-4" />}PDF</Button>}
    </div>
  );
};

export const MonthlyPackPanel = ({ client, onChanged }) => {
  const saved = client.portal.pack;
  const [form, setForm] = useState(saved);
  const [busy, setBusy] = useState('');
  const [list, setList] = useState([]);
  const [watch, setWatch] = useState(null);
  const [old, setOld] = useState(false);
  const base = `/api/client-portal/admin/clients/${client.id}`;
  const load = useCallback(() => api.get(`${base}/packs`).then(r => setList(r.data.packs)).catch(() => setList([])), [base]);
  useEffect(() => { setForm(saved); }, [saved]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {   // after "make": every 5 s until the new pack is made (and mailed), at most 2 minutes
    if (!watch) return undefined;
    let tries = 0;
    const timer = setInterval(async () => {
      tries += 1;
      const rows = await api.get(`${base}/packs`).then(r => r.data.packs).catch(() => null);
      if (rows) setList(rows);
      const top = rows?.[0];
      const done = top && top.id !== watch.before && top.status !== 'making' && (top.mail || top.status === 'failed' || !saved.enabled);
      if (done || tries >= 24) setWatch(null);
    }, 5000);
    return () => clearInterval(timer);
  }, [watch, base, saved.enabled]);
  const dirty = form.enabled !== saved.enabled || form.email !== saved.email || [...form.sites].sort().join() !== [...saved.sites].sort().join();
  const run = async (kind, call) => {
    setBusy(kind);
    try { toast.success((await call()).data.message); onChanged(); if (kind === 'make') setWatch({ before: list[0]?.id || '' }); else load(); }
    catch (e) { toast.error(words(e, 'Nahi hua')); } finally { setBusy(''); }
  };
  const tick = (id, on) => setForm({ ...form, sites: on ? [...form.sites, id] : form.sites.filter(x => x !== id) });
  return (
    <div className="space-y-3" data-testid={`pack-panel-${client.id}`}>
      <label className="flex items-center gap-2 text-sm text-slate-700"><Switch checked={!!form.enabled} onCheckedChange={v => setForm({ ...form, enabled: v })} data-testid={`pack-switch-${client.id}`} />Monthly pack {form.enabled ? 'On' : 'Off'}</label>
      <Input type="email" value={form.email} maxLength={200} onChange={e => setForm({ ...form, email: e.target.value })} placeholder="client@company.com (is pate par har mahine link jayega)" data-testid={`pack-email-${client.id}`} />
      <div className="flex flex-wrap gap-3" data-testid={`pack-sites-${client.id}`}>
        {client.sites.map(s => (
          <label key={s.id} className="flex items-center gap-2 text-sm text-slate-700"><Checkbox checked={form.sites.includes(s.id)} onCheckedChange={on => tick(s.id, on)} data-testid={`pack-site-${client.id}-${s.id}`} />{s.name}</label>
        ))}
        <span className="text-[11px] text-slate-500">Koi site na chune = client ki saari sites.</span>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => run('save', () => api.put(`${base}/pack`, form))} disabled={!dirty || !!busy} className="bg-teal-700 hover:bg-teal-800" data-testid={`pack-save-${client.id}`}>{busy === 'save' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}Save</Button>
        <Button variant="outline" onClick={() => run('make', () => api.post(`${base}/packs/make`))} disabled={!!busy || dirty || !client.sites.length} data-testid={`pack-make-${client.id}`}>{busy === 'make' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}Pichhle mahine ka pack abhi banaye</Button>
      </div>
      {(() => { const top = list.find(p => p.status === 'ready' && !p.replaced && p.summary?.length); return top ? <PackSummary client={client} p={top} /> : null; })()}
      <div className="space-y-2" data-testid={`pack-list-${client.id}`}>
        {watch && <p className="flex items-center text-xs text-slate-500" data-testid={`pack-making-${client.id}`}><Loader2 className="mr-1 h-3 w-3 animate-spin" />Pack ban raha hai...</p>}
        {list.length ? list.filter(p => old || !p.replaced).map(p => <PackRow key={p.id} client={client} p={p} />) : <p className="text-xs text-slate-400" data-testid={`pack-list-empty-${client.id}`}>Abhi koi pack nahi bana.</p>}
        {list.some(p => p.replaced) && <button type="button" className="text-xs font-semibold text-teal-700 underline" onClick={() => setOld(!old)} data-testid={`pack-show-old-${client.id}`}>{old ? 'Purane pack chhupaye' : `Purane pack dikhaye (${list.filter(p => p.replaced).length})`}</button>}
      </div>
    </div>
  );
};
