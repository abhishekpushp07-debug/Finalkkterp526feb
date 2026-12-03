// Settings > Client Portal > one client: its secret key. Shown once; Rotate keeps the old key 24 hours; Revoke stops everything now.
import React, { useState } from 'react';
import { Copy, KeyRound, Loader2, RefreshCw, ShieldOff } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { ConfirmYesNo } from '../ConfirmYesNo';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import api from '../../services/managedAxios';
import { words } from './clientApi';
import { when } from './portalWords';

const KeyRow = ({ k }) => (
  <li className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs" data-testid={`portal-key-${k.id}`}>
    <span className="font-mono font-bold text-slate-800">{k.prefix}…</span>
    <span className={k.live ? 'font-semibold text-emerald-700' : 'text-slate-400'} data-testid={`portal-key-state-${k.id}`}>
      {k.revoked_at ? `Band · ${when(k.revoked_at)}` : k.expires_at ? (k.live ? `Purani · ${when(k.expires_at)} tak chalegi` : 'Khatam') : 'Chalu'}
    </span>
    <span className="text-slate-500">Bani {when(k.created_at)}{k.last_used_at ? ` · Last use ${when(k.last_used_at)}` : ''}</span>
  </li>
);

export const KeyPanel = ({ client, onChanged }) => {
  const [busy, setBusy] = useState('');
  const [asking, setAsking] = useState(null);
  const [shown, setShown] = useState(null);
  const live = client.keys.some(k => k.live && !k.expires_at);
  const run = async action => {
    setBusy(action); setAsking(null);
    try {
      const res = await api.post(`/api/client-portal/admin/clients/${client.id}/keys/${action}`);
      if (res.data.key) setShown(res.data); else toast.success(res.data.message);
      onChanged();
    } catch (e) { toast.error(words(e, 'Key ka kaam nahi hua')); } finally { setBusy(''); }
  };
  const copy = async () => { try { await navigator.clipboard.writeText(shown.key); toast.success('Key copy ho gayi'); } catch { toast.error('Copy nahi hua: key ko select karke copy kijiye'); } };
  return (
    <div className="space-y-3" data-testid={`portal-keys-${client.id}`}>
      <div className="flex flex-wrap gap-2">
        {!live && <Button size="sm" onClick={() => run('create')} disabled={!!busy} className="bg-teal-700 hover:bg-teal-800" data-testid={`portal-key-create-${client.id}`}>
          {busy === 'create' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <KeyRound className="mr-2 h-4 w-4" />}Create key</Button>}
        {live && <Button size="sm" variant="outline" onClick={() => setAsking('rotate')} disabled={!!busy} data-testid={`portal-key-rotate-${client.id}`}>
          {busy === 'rotate' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <RefreshCw className="mr-2 h-4 w-4" />}Rotate</Button>}
        {client.keys.some(k => k.live) && <Button size="sm" variant="outline" onClick={() => setAsking('revoke')} disabled={!!busy} className="border-rose-200 text-rose-700 hover:bg-rose-50" data-testid={`portal-key-revoke-${client.id}`}>
          {busy === 'revoke' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <ShieldOff className="mr-2 h-4 w-4" />}Revoke</Button>}
      </div>
      {client.keys.length ? <ul className="space-y-2">{client.keys.map(k => <KeyRow key={k.id} k={k} />)}</ul>
        : <p className="text-xs text-slate-500" data-testid={`portal-keys-empty-${client.id}`}>Abhi koi key nahi. Key booking website ke server me secret ke roop me rakhi jaati hai, browser me kabhi nahi.</p>}
      <ConfirmYesNo open={asking === 'rotate'} title={`${client.name}: nayi key banaye?`} message="Nayi key ek hi baar dikhegi. Purani key 24 ghante aur chalegi, phir band. Booking website ke server me nayi key laga dijiye."
        yesLabel="Yes, rotate" noLabel="No" busy={busy === 'rotate'} onYes={() => run('rotate')} onNo={() => setAsking(null)} testId={`portal-rotate-confirm-${client.id}`} />
      <ConfirmYesNo open={asking === 'revoke'} title={`${client.name}: saari keys band kare?`} message="Har key turant band. Abhi khule portal bhi turant band ho jayenge. Dobara chalane ke liye nayi key banani padegi."
        yesLabel="Yes, revoke" noLabel="No" busy={busy === 'revoke'} onYes={() => run('revoke')} onNo={() => setAsking(null)} testId={`portal-revoke-confirm-${client.id}`} />
      <ReportModal open={!!shown} onClose={() => setShown(null)} title="Key bani · sirf ek baar dikhegi" palette={PALETTE[0]} size="md" testId="portal-key-reveal">
        <p className="text-sm text-slate-600">Abhi copy karke booking website ke server ke secret me rakhiye (jaise <code>SITEPE_CLIENT_KEY</code>). Yeh dobara nahi dikhegi, History me bhi nahi.</p>
        <pre className="mt-3 select-all whitespace-pre-wrap break-all rounded-xl bg-slate-900 p-4 font-mono text-sm text-emerald-300" data-testid="portal-key-value">{shown?.key}</pre>
        {shown?.old_key_until && <p className="mt-2 text-xs text-amber-700" data-testid="portal-key-old-until">Purani key {when(shown.old_key_until)} tak chalegi.</p>}
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="outline" onClick={copy} data-testid="portal-key-copy"><Copy className="mr-2 h-4 w-4" />Copy</Button>
          <Button onClick={() => setShown(null)} className="bg-teal-700 hover:bg-teal-800" data-testid="portal-key-done">Done, maine rakh li</Button>
        </div>
      </ReportModal>
    </div>
  );
};
