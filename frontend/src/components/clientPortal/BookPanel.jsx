// Settings > Client Portal > one client: the client's Universal Book (owner rule 2026-12-03): last month's book of only the client's
// sites, its own PDF and its own mail (to the Monthly pack's email), also in the client's portal.
import React, { useCallback, useEffect, useState } from 'react';
import { BookOpen, Download, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Switch } from '../ui/switch';
import api from '../../services/managedAxios';
import { words } from './clientApi';
import { when } from './portalWords';

const MAIL = { sent: 'Mail gayi', failed: 'Mail nahi gayi', sending: 'Mail ja rahi hai' };
const STATE = { ready: 'Taiyar', making: 'Ban rahi hai', failed: 'Nahi bani' };

const BookRow = ({ base, r }) => {
  const [busy, setBusy] = useState(false);
  const get = async () => {
    setBusy(true);
    try {
      const res = await api.get(`${base}/books/${r.id}/pdf`, { responseType: 'blob' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(res.data); a.download = `Universal_Report_${r.month}.pdf`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    } catch (e) { toast.error(words(e, 'Download nahi hua')); } finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-700" data-testid={`book-row-${r.id}`}>
      <div className="min-w-0">
        <p className="font-bold text-slate-900">{r.month_words} · {STATE[r.status] || r.status}{r.status === 'ready' ? ` · ${r.pages} pages` : ''}</p>
        <p data-testid={`book-row-info-${r.id}`}>{when(r.made_at)} · {r.by}{r.status === 'ready' ? ` · ${r.sites.join(', ')} · checks ${r.checks.passed ?? 0}/${r.checks.total ?? 0} tie` : ''}{r.error ? ` · ${r.error}` : ''}</p>
        {r.visible === false && !r.replaced && r.status === 'ready' && <p className="font-semibold text-rose-700" data-testid={`book-row-hidden-${r.id}`}>Client ko abhi nahi dikh rahi (book Off hai ya site badli).</p>}
        {r.status === 'ready' && <p className={r.mail?.status === 'failed' ? 'font-semibold text-rose-700' : ''} data-testid={`book-row-mail-${r.id}`}>{r.mail ? `${MAIL[r.mail.status] || r.mail.status} · ${r.mail.to}` : 'Mail nahi bheji'} · link {r.opens} baar khula{r.failed.length ? ` · nahi padhe: ${r.failed.join(', ')}` : ''}</p>}
      </div>
      {r.status === 'ready' && <Button size="sm" variant="outline" onClick={get} disabled={busy} data-testid={`book-row-download-${r.id}`}>{busy ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Download className="mr-1 h-4 w-4" />}PDF</Button>}
    </div>
  );
};

export const BookPanel = ({ client, onChanged }) => {
  const base = `/api/client-portal/admin/clients/${client.id}`;
  const [list, setList] = useState([]);
  const [busy, setBusy] = useState('');
  const [watch, setWatch] = useState(null);
  const load = useCallback(() => api.get(`${base}/books`).then(r => setList(r.data.books)).catch(() => setList([])), [base]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {   // after "make": every 5 s until the new book is made, at most 3 minutes
    if (!watch) return undefined;
    let tries = 0;
    const timer = setInterval(async () => {
      tries += 1;
      const rows = await api.get(`${base}/books`).then(r => r.data.books).catch(() => null);
      if (rows) setList(rows);
      const top = rows?.[0];
      if ((top && top.id !== watch.before && top.status !== 'making' && (top.mail || top.status === 'failed' || !client.portal.book.enabled)) || tries >= 36) setWatch(null);
    }, 5000);
    return () => clearInterval(timer);
  }, [watch, base, client.portal.book.enabled]);
  const run = async (kind, call) => {
    setBusy(kind);
    try { toast.success((await call()).data.message); onChanged(); if (kind === 'make') setWatch({ before: list[0]?.id || '' }); }
    catch (e) { toast.error(words(e, 'Nahi hua')); } finally { setBusy(''); }
  };
  const shown = list.filter(r => !r.replaced);
  return (
    <div className="space-y-3" data-testid={`book-panel-${client.id}`}>
      <label className="flex items-center gap-2 text-sm text-slate-700"><Switch checked={client.portal.book.enabled} disabled={!!busy} onCheckedChange={v => run('save', () => api.put(`${base}/book`, { enabled: v }))} data-testid={`book-switch-${client.id}`} />Universal Book {client.portal.book.enabled ? 'On' : 'Off'}</label>
      <Button variant="outline" onClick={() => run('make', () => api.post(`${base}/books/make`))} disabled={!!busy || !!watch || !client.sites.length} data-testid={`book-make-${client.id}`}>{busy === 'make' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <BookOpen className="mr-2 h-4 w-4" />}Pichhle mahine ki book abhi banaye</Button>
      {watch && <p className="flex items-center text-xs text-slate-500" data-testid={`book-making-${client.id}`}><Loader2 className="mr-1 h-3 w-3 animate-spin" />Book ban rahi hai...</p>}
      <div className="space-y-2" data-testid={`book-list-${client.id}`}>
        {shown.length ? shown.map(r => <BookRow key={r.id} base={base} r={r} />) : <p className="text-xs text-slate-400" data-testid={`book-list-empty-${client.id}`}>Abhi koi book nahi bani.</p>}
      </div>
    </div>
  );
};
